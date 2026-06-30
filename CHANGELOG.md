# Changelog

## v1.0.0 — 2026-06-30
- Initial release.
- `send_email()` core: Gmail SMTP (587/STARTTLS) with app password; plain text,
  optional HTML (multipart/alternative), attachments, to/cc/bcc. Stdlib-only.
- Credential providers: `EnvCredentialProvider` (`GMAIL_APP_PASSWORD`),
  `DpapiFileCredentialProvider` (Windows DPAPI, compatible with the
  airbnb-reservation-app `secrets.json` format), `StaticCredentialProvider`.
- `render_outlook_safe()` — Outlook/mobile-friendly HTML renderer.
- `gmail-autosend` CLI.
- Generalized from `airbnb_reservation_app/emailer.py`.
