"""Pluggable credential providers for the Gmail app password.

The same agent runs in very different places, so where the app password comes
from is pluggable:

* :class:`EnvCredentialProvider` — read from an environment variable
  (``GMAIL_APP_PASSWORD``). Use in GitHub Actions / cloud / CI.
* :class:`DpapiFileCredentialProvider` — read a Windows DPAPI-encrypted JSON
  file (compatible with ``airbnb_reservation_app/secrets_store.py``). Windows
  desktop only.
* :class:`StaticCredentialProvider` — an explicit string (tests, or callers
  that already hold the password).
"""
from __future__ import annotations

import base64
import ctypes
import json
import os
import sys
from ctypes import POINTER, Structure, c_char, c_uint
from pathlib import Path
from typing import Protocol, Union, runtime_checkable

from .errors import CredentialError


@runtime_checkable
class CredentialProvider(Protocol):
    """Anything that can produce a Gmail app password string."""

    def get_password(self) -> str:  # pragma: no cover - interface only
        ...


class StaticCredentialProvider:
    """Return a password supplied directly. Useful for tests and callers that
    already hold the secret."""

    def __init__(self, password: str) -> None:
        self._password = password

    def get_password(self) -> str:
        password = (self._password or "").strip()
        if not password:
            raise CredentialError("No app password was provided.")
        return password


class EnvCredentialProvider:
    """Read the app password from an environment variable (default
    ``GMAIL_APP_PASSWORD``)."""

    def __init__(self, var_name: str = "GMAIL_APP_PASSWORD") -> None:
        self._var_name = var_name

    def get_password(self) -> str:
        value = os.environ.get(self._var_name, "")
        if not value.strip():
            raise CredentialError(
                f"Environment variable {self._var_name} is not set or is empty."
            )
        return value.strip()


# --------------------------------------------------------------------------- #
# Windows DPAPI helpers (lazy — only touch the Windows API when actually used)
# --------------------------------------------------------------------------- #
class _DATA_BLOB(Structure):
    _fields_ = [("cbData", c_uint), ("pbData", POINTER(c_char))]


def _require_windows() -> None:
    if sys.platform != "win32":
        raise CredentialError(
            "DPAPI credential storage is only available on Windows. "
            "Use EnvCredentialProvider (GMAIL_APP_PASSWORD) off Windows."
        )


def _blob_from_bytes(data: bytes) -> "_DATA_BLOB":
    buffer = ctypes.create_string_buffer(data, len(data))
    return _DATA_BLOB(len(data), ctypes.cast(buffer, POINTER(c_char)))


def _dpapi_protect(data: bytes) -> bytes:
    _require_windows()
    in_blob = _blob_from_bytes(data)
    out_blob = _DATA_BLOB()
    if not ctypes.windll.crypt32.CryptProtectData(
        ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out_blob)
    ):
        raise CredentialError("Could not securely encrypt the Gmail app password (DPAPI).")
    raw = ctypes.cast(out_blob.pbData, POINTER(c_char * out_blob.cbData)).contents.raw
    ctypes.windll.kernel32.LocalFree(out_blob.pbData)
    return raw


def _dpapi_unprotect(data: bytes) -> bytes:
    _require_windows()
    in_blob = _blob_from_bytes(data)
    out_blob = _DATA_BLOB()
    if not ctypes.windll.crypt32.CryptUnprotectData(
        ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out_blob)
    ):
        raise CredentialError("Could not decrypt the stored Gmail app password (DPAPI).")
    raw = ctypes.cast(out_blob.pbData, POINTER(c_char * out_blob.cbData)).contents.raw
    ctypes.windll.kernel32.LocalFree(out_blob.pbData)
    return raw


class DpapiFileCredentialProvider:
    """Read a Windows DPAPI-encrypted Gmail app password from a JSON file.

    File format (compatible with ``airbnb_reservation_app/secrets_store.py``)::

        {"gmail_app_password": "<base64 of the DPAPI-protected blob>"}

    The encrypted blob is bound to the Windows user account and machine; it
    cannot be decrypted by another user or on another machine. Windows-only.
    """

    def __init__(self, path: Union[str, Path], key: str = "gmail_app_password") -> None:
        self._path = Path(path)
        self._key = key

    def get_password(self) -> str:
        if not self._path.exists():
            raise CredentialError(f"Secret file not found: {self._path}")
        try:
            payload = json.loads(self._path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise CredentialError(f"Secret file is not valid JSON: {self._path}") from exc
        encoded = payload.get(self._key, "")
        if not encoded:
            raise CredentialError(f"Secret file has no '{self._key}' entry: {self._path}")
        protected = base64.b64decode(encoded.encode("ascii"))
        return _dpapi_unprotect(protected).decode("utf-8")

    @staticmethod
    def save(
        path: Union[str, Path], password: str, *, key: str = "gmail_app_password"
    ) -> None:
        """Encrypt ``password`` with DPAPI and write it to ``path`` as JSON."""
        protected = _dpapi_protect(password.encode("utf-8"))
        payload = {key: base64.b64encode(protected).decode("ascii")}
        Path(path).write_text(json.dumps(payload, indent=2), encoding="utf-8")
