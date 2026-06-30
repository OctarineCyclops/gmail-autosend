# gmail-autosend

Reusable **Gmail auto-send agent** — one place to send email from any of my
projects. Sends through Gmail SMTP (587 / STARTTLS) using a Gmail **app
password**. The core has **no third-party dependencies** (Python stdlib only).

> Built by generalizing the proven sender in `airbnb-reservation-app/emailer.py`.
> Reuse this for any project that needs to send email — don't reimplement it.

## Install

```bash
pip install git+https://github.com/OctarineCyclops/gmail-autosend@v1
```

## Quick start (library)

```python
from gmail_autosend import send_email, EnvCredentialProvider, render_outlook_safe

html = render_outlook_safe(
    title="Nscale profile updated",
    summary="Quarterly routine refreshed the Nscale profile.",
    rows=[("Section", "Recent Developments"), ("Date", "2026-09-30")],
    bullets=["Added $2B Series C", "Microsoft GB300 capacity expanded"],
    footer_links=[("View profile", "https://github.com/.../nscale.md")],
)

send_email(
    sender="me@gmail.com",
    to="me@example.com",
    subject="Nscale profile updated — 2026-09-30",
    text_body="Nscale profile updated. See the link in the HTML version.",
    html_body=html,
    app_password=EnvCredentialProvider().get_password(),  # reads GMAIL_APP_PASSWORD
)
```

## Quick start (CLI)

```bash
# Password from GMAIL_APP_PASSWORD env (ideal for GitHub Actions / cron)
export GMAIL_APP_PASSWORD="abcd efgh ijkl mnop"
gmail-autosend --from me@gmail.com --to you@example.com \
    --subject "Build done" --text "All green." --html-file body.html

# Local Windows desktop: read a DPAPI-encrypted secret file instead
gmail-autosend --from me@gmail.com --to you@example.com \
    --subject "Update" --text-file body.txt --dpapi-file secrets.json
```

## Credentials

A Gmail **app password** is required (Google Account → Security → 2-Step
Verification → App passwords). Your normal Gmail password will be rejected.

| Provider | Source | Use where |
|----------|--------|-----------|
| `EnvCredentialProvider` | `GMAIL_APP_PASSWORD` env var | GitHub Actions, cloud, cron, CI |
| `DpapiFileCredentialProvider` | Windows DPAPI-encrypted JSON file | local Windows desktop |
| `StaticCredentialProvider` | explicit string | tests / callers holding the secret |

The DPAPI file format matches `airbnb-reservation-app`'s `secrets.json`
(`{"gmail_app_password": "<base64 DPAPI blob>"}`). Create one with:

```python
from gmail_autosend import DpapiFileCredentialProvider
DpapiFileCredentialProvider.save("secrets.json", "abcd efgh ijkl mnop")  # Windows only
```

## API

`send_email(*, sender, to=None, subject, text_body, html_body=None,
attachments=None, cc=None, bcc=None, app_password, host="smtp.gmail.com",
port=587, timeout=30)` — raises `EmailDeliveryError` on any validation or
delivery failure. The app password is never logged. `bcc` recipients are sent
via the envelope only (no `Bcc` header).

`render_outlook_safe(*, title, summary=None, rows=None, bullets=None,
footer_links=None, preheader=None, accent="#1b5e9b")` — returns Outlook/mobile
friendly HTML. Always pair it with a plain-text `text_body`.

## Develop / test

```bash
pip install -e ".[dev]"
pytest        # smtplib is mocked — no real email is sent
```

## Security

- Never commit `secrets.json`, `.env`, or app passwords (see `.gitignore`).
- Prefer a **dedicated app password per project** so any one can be revoked
  independently.
