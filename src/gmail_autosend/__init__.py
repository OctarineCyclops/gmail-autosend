"""gmail-autosend — reusable Gmail auto-send agent.

Send HTML/text/attachment email through Gmail SMTP using a Gmail app password.
Stdlib-only core; pluggable credential providers.

Typical use::

    from gmail_autosend import send_email, EnvCredentialProvider

    send_email(
        sender="me@gmail.com",
        to="you@example.com",
        subject="Hello",
        text_body="Plain text fallback",
        html_body="<p>Rich text</p>",
        app_password=EnvCredentialProvider().get_password(),
    )
"""
from __future__ import annotations

from .credentials import (
    CredentialProvider,
    DpapiFileCredentialProvider,
    EnvCredentialProvider,
    StaticCredentialProvider,
)
from .errors import CredentialError, EmailDeliveryError, GmailAutosendError
from .html import render_outlook_safe
from .sender import GMAIL_SMTP_HOST, GMAIL_SMTP_PORT, send_email, validate_email

__version__ = "1.0.0"

__all__ = [
    "send_email",
    "validate_email",
    "render_outlook_safe",
    "GMAIL_SMTP_HOST",
    "GMAIL_SMTP_PORT",
    "CredentialProvider",
    "EnvCredentialProvider",
    "DpapiFileCredentialProvider",
    "StaticCredentialProvider",
    "GmailAutosendError",
    "EmailDeliveryError",
    "CredentialError",
    "__version__",
]
