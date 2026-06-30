import base64
import json
import sys

import pytest

from gmail_autosend import (
    CredentialError,
    DpapiFileCredentialProvider,
    EnvCredentialProvider,
    StaticCredentialProvider,
)


def test_static_provider_returns_stripped():
    assert StaticCredentialProvider("  secret  ").get_password() == "secret"


def test_static_provider_empty_raises():
    with pytest.raises(CredentialError):
        StaticCredentialProvider("   ").get_password()


def test_env_provider_reads_variable(monkeypatch):
    monkeypatch.setenv("GMAIL_APP_PASSWORD", "  envpass ")
    assert EnvCredentialProvider().get_password() == "envpass"


def test_env_provider_missing_raises(monkeypatch):
    monkeypatch.delenv("GMAIL_APP_PASSWORD", raising=False)
    with pytest.raises(CredentialError, match="not set"):
        EnvCredentialProvider().get_password()


def test_env_provider_custom_var(monkeypatch):
    monkeypatch.setenv("MY_PW", "x")
    assert EnvCredentialProvider("MY_PW").get_password() == "x"


def test_dpapi_file_not_found(tmp_path):
    with pytest.raises(CredentialError, match="not found"):
        DpapiFileCredentialProvider(tmp_path / "nope.json").get_password()


def test_dpapi_invalid_json(tmp_path):
    path = tmp_path / "secrets.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(CredentialError, match="not valid JSON"):
        DpapiFileCredentialProvider(path).get_password()


def test_dpapi_missing_key(tmp_path):
    path = tmp_path / "secrets.json"
    path.write_text(json.dumps({"other": "x"}), encoding="utf-8")
    with pytest.raises(CredentialError, match="no 'gmail_app_password'"):
        DpapiFileCredentialProvider(path).get_password()


def test_dpapi_decrypt_path(tmp_path):
    # A well-formed file whose blob is not a valid DPAPI blob: off Windows this
    # raises "only available on Windows"; on Windows decryption fails. Either
    # way the caller gets a CredentialError.
    path = tmp_path / "secrets.json"
    blob = base64.b64encode(b"not-a-real-dpapi-blob").decode("ascii")
    path.write_text(json.dumps({"gmail_app_password": blob}), encoding="utf-8")
    with pytest.raises(CredentialError):
        DpapiFileCredentialProvider(path).get_password()


@pytest.mark.skipif(sys.platform != "win32", reason="DPAPI is Windows-only")
def test_dpapi_round_trip_on_windows(tmp_path):
    path = tmp_path / "secrets.json"
    DpapiFileCredentialProvider.save(path, "round-trip-pass")
    assert DpapiFileCredentialProvider(path).get_password() == "round-trip-pass"
