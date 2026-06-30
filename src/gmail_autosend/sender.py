"""Core Gmail SMTP sender.

Generalized from the proven sender in ``airbnb_reservation_app/emailer.py``:
stdlib ``smtplib`` over Gmail SMTP (587 / STARTTLS) authenticated with a Gmail
**app password**. Adds HTML+text bodies, multiple recipients, cc/bcc and
attachments. No third-party dependencies.
"""
from __future__ import annotations

import mimetypes
import re
import smtplib
from email.message import EmailMessage
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Union

from .errors import EmailDeliveryError

GMAIL_SMTP_HOST = "smtp.gmail.com"
GMAIL_SMTP_PORT = 587
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

Recipients = Union[str, Iterable[str], None]
AttachmentList = Optional[Sequence[Union[str, Path]]]


def validate_email(email: str, *, field_name: str = "Email address") -> str:
    """Validate and normalize a single email address."""
    normalized = (email or "").strip()
    if not normalized:
        raise EmailDeliveryError(f"{field_name} is required.")
    if not EMAIL_PATTERN.match(normalized):
        raise EmailDeliveryError(f"{field_name} is not valid: {email!r}")
    return normalized


def _normalize_recipients(value: Recipients, *, field_name: str) -> List[str]:
    if value is None:
        return []
    items = [value] if isinstance(value, str) else list(value)
    return [validate_email(item, field_name=field_name) for item in items]


def _add_attachment(message: EmailMessage, path: Union[str, Path]) -> None:
    path = Path(path)
    if not path.exists() or not path.is_file():
        raise EmailDeliveryError(f"Attachment not found: {path}")
    ctype, encoding = mimetypes.guess_type(path.name)
    if ctype is None or encoding is not None:
        ctype = "application/octet-stream"
    maintype, _, subtype = ctype.partition("/")
    message.add_attachment(
        path.read_bytes(),
        maintype=maintype or "application",
        subtype=subtype or "octet-stream",
        filename=path.name,
    )


def send_email(
    *,
    sender: str,
    to: Recipients = None,
    subject: str,
    text_body: str,
    html_body: Optional[str] = None,
    attachments: AttachmentList = None,
    cc: Recipients = None,
    bcc: Recipients = None,
    app_password: str,
    host: str = GMAIL_SMTP_HOST,
    port: int = GMAIL_SMTP_PORT,
    timeout: float = 30.0,
) -> None:
    """Send an email through Gmail SMTP.

    ``text_body`` is always set as the plain-text part. If ``html_body`` is
    given, the message becomes multipart/alternative (text + HTML) so clients
    that cannot render HTML still show the text. Raises ``EmailDeliveryError``
    on any validation or delivery failure. The app password is never logged.
    """
    sender = validate_email(sender, field_name="Sender Gmail")
    to_list = _normalize_recipients(to, field_name="Recipient email")
    cc_list = _normalize_recipients(cc, field_name="Cc email")
    bcc_list = _normalize_recipients(bcc, field_name="Bcc email")
    if not (to_list or cc_list or bcc_list):
        raise EmailDeliveryError("At least one recipient (to, cc or bcc) is required.")

    password = (app_password or "").strip()
    if not password:
        raise EmailDeliveryError("Gmail app password is required.")

    message = EmailMessage()
    message["Subject"] = subject or ""
    message["From"] = sender
    if to_list:
        message["To"] = ", ".join(to_list)
    if cc_list:
        message["Cc"] = ", ".join(cc_list)
    # Bcc recipients are intentionally omitted from headers.

    message.set_content(text_body or "")
    if html_body:
        message.add_alternative(html_body, subtype="html")

    for attachment in attachments or []:
        _add_attachment(message, attachment)

    all_recipients = to_list + cc_list + bcc_list

    try:
        with smtplib.SMTP(host, port, timeout=timeout) as smtp:
            smtp.starttls()
            smtp.login(sender, password)
            smtp.send_message(message, from_addr=sender, to_addrs=all_recipients)
    except smtplib.SMTPAuthenticationError as exc:
        raise EmailDeliveryError(
            "Gmail rejected the sign-in. Use a Gmail app password "
            "(Google Account -> Security -> App passwords), not your normal Gmail password."
        ) from exc
    except (smtplib.SMTPException, OSError) as exc:
        raise EmailDeliveryError(f"Email sending failed: {exc}") from exc
