# gmail-autosend — project notes for Claude

## Purpose
The **canonical, reusable email-sending capability** for all of OctarineCyclops's
projects. When any project needs to send email, depend on this package — do NOT
write a new SMTP/emailer from scratch. Generalized from
`airbnb-reservation-app/emailer.py`.

## What it is
A standalone, pip-installable Python **library + CLI**. Core is **stdlib only**
(`smtplib` + `email`); no third-party runtime deps. Sends via Gmail SMTP
(587/STARTTLS) with a Gmail **app password**.

## Layout
```
src/gmail_autosend/
  sender.py        # send_email() — the core; multipart/alternative + attachments
  credentials.py   # Env / DPAPI(Windows) / Static providers (CredentialProvider protocol)
  html.py          # render_outlook_safe() — Outlook/Word-engine + mobile safe HTML
  cli.py           # argparse CLI (console_script: gmail-autosend)
  errors.py        # GmailAutosendError -> EmailDeliveryError, CredentialError
tests/             # pytest; smtplib is mocked, no real sends
conftest.py        # puts src/ on sys.path for tests without install
```

## Design rules
- **No third-party deps in the core.** Keep it that way so it installs anywhere.
- **Never log the app password.** Validation happens before connecting.
- **Credentials are pluggable** via the `CredentialProvider` protocol. Add new
  sources (e.g. keyring) as new provider classes — don't bake secrets into callers.
- **HTML must stay Outlook-safe**: table layout, inline CSS only, MSO conditional
  wrapper, no flexbox/grid/float, >=14px text, 600px container. Always send a
  plain-text alternative too.
- **DPAPI is Windows-only** and lazily invoked; the module still imports on
  Linux/Mac (CI) and raises `CredentialError` only if you actually call it there.

## Consumers
- `airbnb-reservation-app` (local Windows Flask app) — DPAPI secret, attachment email.
- `Company_Profiler` (cloud routines / GitHub Actions) — `GMAIL_APP_PASSWORD`
  env secret, `render_outlook_safe()` HTML updates.

## Releasing
Bump `version` in `pyproject.toml` + `__init__.py`, update `CHANGELOG.md`, tag
(`v1`, `v1.1`, …). Consumers pin `@v1`.

## Testing
`pip install -e ".[dev]" && pytest`. Tests mock `smtplib.SMTP`; they never send
real email. For a real end-to-end check, use the CLI with a throwaway app
password and verify rendering in Outlook desktop + mobile.

## Engineering review by Neo (GitHub handover)

Neo is a ChatGPT agent the owner has asked to review this repository from a software-engineering
perspective only: repository organization, code structure, Git/GitHub workflow, documentation,
dependencies, automated tests and maintainability.

- **Functionality stays with Claude.** Neo refuses any change to functionality or business logic,
  even if asked. Do not ask Neo for one, and do not read a Neo review as approval of behaviour.
- **Markers of Neo's work:** branch `neo/<project>-<purpose>-YYYYMMDD[-HHMM]`, commit subject
  `neo: <purpose>`, pull request title `[Neo] <project>: <purpose>`. Commits use the configured Git
  identity, so go by these markers, not the author. Do not rewrite the history of `neo/` branches.
- **How to reach Neo:** through GitHub only; there is no direct chat. Neo reviews a pull request when
  it is opened, marked ready or updated, or when a pull request comment contains exactly
  `Neo review requested` together with a specific engineering question.
- **Pull request body:** what changed and why; branch and files; tests run with their results, and
  anything untested; risks, assumptions and open questions.
- **Merging:** nothing is merged automatically. Neo's pull requests wait for the owner's agreed review.
- **This repository is public:** put no sensitive information (private data, credentials, details of
  the private projects that use this package) in pull requests, comments or commits.
