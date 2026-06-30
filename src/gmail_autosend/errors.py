"""Exception types for gmail-autosend."""
from __future__ import annotations


class GmailAutosendError(RuntimeError):
    """Base class for all gmail-autosend errors."""


class EmailDeliveryError(GmailAutosendError):
    """Raised when composing or sending an email fails."""


class CredentialError(GmailAutosendError):
    """Raised when a Gmail app password cannot be obtained from a provider."""
