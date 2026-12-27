# Engineering notes

## Environment
Reference environment: CPython 3.14.5 on Windows. Other platforms and versions are not covered. The runtime uses only the standard library. Test dependencies are pinned in `requirements-test.txt`; a fresh install from these pins has not been verified.

The build backend is declared in `pyproject.toml` as `setuptools>=61.0`. Exact isolated build dependencies are not pinned. No package build is needed to run the tests.

Manual setup, with the virtual environment outside the repository:

```powershell
python -m venv ../venvs/gmail-autosend
../venvs/gmail-autosend/Scripts/python.exe -m pip install -r requirements-test.txt
```

## Offline tests
```powershell
../venvs/gmail-autosend/Scripts/python.exe scripts/run_offline_tests.py --list
../venvs/gmail-autosend/Scripts/python.exe scripts/run_offline_tests.py
```
The runner copies an explicit list of files to a temporary directory and requires exactly 29 tests to pass against the local source. SMTP is mocked in every test that sends. Credential tests include a Windows DPAPI round trip with synthetic values. The network guard is in-process only and is not a sandbox.

Passing tests are not evidence of live authentication or delivery, or of a successful package build. The CI workflow has not run yet.

## Runtime (description only)
The library source is in `src/gmail_autosend`, with a command line interface in `cli.py`. Sending requires your own account credentials, for example `user@example.com`, and network access.

## Data
Keep credentials, message contents, recipient lists and generated files out of Git. Use only synthetic placeholders in tests and documentation.

## Review and handover
Neo's engineering remit here is documentation, dependency pins and offline test/CI infrastructure, with independent review. Library behavior stays unchanged, with no live operations. For Git review handover, see [CLAUDE.md](CLAUDE.md).
