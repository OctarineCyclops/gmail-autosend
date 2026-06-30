"""Command-line interface for gmail-autosend.

Examples::

    # password from GMAIL_APP_PASSWORD (default) -- ideal for CI / GitHub Actions
    gmail-autosend --from me@gmail.com --to you@example.com \\
        --subject "Build done" --text "All green."

    # HTML body from a file, with a plain-text fallback, on local Windows
    gmail-autosend --from me@gmail.com --to you@example.com \\
        --subject "Update" --html-file body.html --text-file body.txt \\
        --dpapi-file secrets.json
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import List, Optional, Sequence

from .credentials import DpapiFileCredentialProvider, EnvCredentialProvider
from .errors import CredentialError, EmailDeliveryError
from .sender import send_email


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gmail-autosend",
        description="Send email via Gmail SMTP using an app password.",
    )
    parser.add_argument("--from", dest="sender", required=True, help="Sender Gmail address.")
    parser.add_argument("--to", action="append", default=[], metavar="ADDR",
                        help="Recipient (repeatable).")
    parser.add_argument("--cc", action="append", default=[], metavar="ADDR",
                        help="Cc recipient (repeatable).")
    parser.add_argument("--bcc", action="append", default=[], metavar="ADDR",
                        help="Bcc recipient (repeatable).")
    parser.add_argument("--subject", default="", help="Subject line.")

    text = parser.add_mutually_exclusive_group()
    text.add_argument("--text", help="Plain-text body.")
    text.add_argument("--text-file", type=Path, help="Read plain-text body from a file.")

    html = parser.add_mutually_exclusive_group()
    html.add_argument("--html", help="HTML body.")
    html.add_argument("--html-file", type=Path, help="Read HTML body from a file.")

    parser.add_argument("--attach", action="append", default=[], type=Path, metavar="PATH",
                        help="Attachment file (repeatable).")

    cred = parser.add_mutually_exclusive_group()
    cred.add_argument("--env-var", default="GMAIL_APP_PASSWORD", metavar="NAME",
                      help="Env var holding the app password (default: GMAIL_APP_PASSWORD).")
    cred.add_argument("--dpapi-file", type=Path, metavar="PATH",
                      help="Windows DPAPI-encrypted JSON secret file to read the password from.")

    parser.add_argument("--host", default="smtp.gmail.com")
    parser.add_argument("--port", type=int, default=587)
    return parser


def _read_body(inline: Optional[str], path: Optional[Path], *, what: str) -> Optional[str]:
    if path is not None:
        if not path.exists():
            raise EmailDeliveryError(f"{what} file not found: {path}")
        return path.read_text(encoding="utf-8")
    return inline


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        if not (args.to or args.cc or args.bcc):
            raise EmailDeliveryError("At least one --to / --cc / --bcc recipient is required.")

        text_body = _read_body(args.text, args.text_file, what="Text body") or ""
        html_body = _read_body(args.html, args.html_file, what="HTML body")

        if args.dpapi_file is not None:
            provider = DpapiFileCredentialProvider(args.dpapi_file)
        else:
            provider = EnvCredentialProvider(args.env_var)
        app_password = provider.get_password()

        send_email(
            sender=args.sender,
            to=args.to,
            cc=args.cc,
            bcc=args.bcc,
            subject=args.subject,
            text_body=text_body,
            html_body=html_body,
            attachments=args.attach,
            app_password=app_password,
            host=args.host,
            port=args.port,
        )
    except (EmailDeliveryError, CredentialError) as exc:
        print(f"gmail-autosend: {exc}", file=sys.stderr)
        return 1

    recipients = ", ".join(args.to + args.cc + args.bcc)
    print(f"Sent: {args.subject!r} -> {recipients}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
