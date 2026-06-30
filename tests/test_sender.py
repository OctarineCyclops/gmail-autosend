import smtplib

import pytest

from gmail_autosend import EmailDeliveryError, send_email


class FakeSMTP:
    instances: list = []

    def __init__(self, host, port, timeout=None):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.started_tls = False
        self.login_args = None
        self.sent = []
        FakeSMTP.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def starttls(self):
        self.started_tls = True

    def login(self, user, password):
        self.login_args = (user, password)

    def send_message(self, message, from_addr=None, to_addrs=None):
        self.sent.append((message, from_addr, to_addrs))


@pytest.fixture
def fake_smtp(monkeypatch):
    FakeSMTP.instances = []
    monkeypatch.setattr("gmail_autosend.sender.smtplib.SMTP", FakeSMTP)
    return FakeSMTP


def _send(**overrides):
    kwargs = dict(
        sender="me@gmail.com",
        to="you@example.com",
        subject="Hi",
        text_body="hello",
        app_password="app-pass",
    )
    kwargs.update(overrides)
    send_email(**kwargs)


def test_plain_text_send(fake_smtp):
    _send()
    assert len(fake_smtp.instances) == 1
    smtp = fake_smtp.instances[0]
    assert smtp.host == "smtp.gmail.com" and smtp.port == 587
    assert smtp.started_tls is True
    assert smtp.login_args == ("me@gmail.com", "app-pass")
    message, from_addr, to_addrs = smtp.sent[0]
    assert message["From"] == "me@gmail.com"
    assert message["To"] == "you@example.com"
    assert message["Subject"] == "Hi"
    assert from_addr == "me@gmail.com"
    assert to_addrs == ["you@example.com"]
    assert message.get_content_type() == "text/plain"


def test_html_makes_multipart_alternative(fake_smtp):
    _send(html_body="<p>hello</p>")
    message = fake_smtp.instances[0].sent[0][0]
    assert message.get_content_type() == "multipart/alternative"
    subtypes = {part.get_content_subtype() for part in message.iter_parts()}
    assert {"plain", "html"} <= subtypes


def test_cc_and_bcc_go_to_envelope_not_headers(fake_smtp):
    _send(cc="cc@example.com", bcc="bcc@example.com")
    message, _, to_addrs = fake_smtp.instances[0].sent[0]
    assert "you@example.com" in to_addrs
    assert "cc@example.com" in to_addrs
    assert "bcc@example.com" in to_addrs
    assert message["Cc"] == "cc@example.com"
    assert message["Bcc"] is None


def test_multiple_recipients_as_list(fake_smtp):
    _send(to=["a@example.com", "b@example.com"])
    message, _, to_addrs = fake_smtp.instances[0].sent[0]
    assert to_addrs == ["a@example.com", "b@example.com"]
    assert message["To"] == "a@example.com, b@example.com"


def test_attachment_creates_mixed_and_includes_file(fake_smtp, tmp_path):
    attachment = tmp_path / "note.txt"
    attachment.write_text("data", encoding="utf-8")
    _send(attachments=[attachment])
    message = fake_smtp.instances[0].sent[0][0]
    assert message.get_content_type() == "multipart/mixed"
    names = [part.get_filename() for part in message.iter_attachments()]
    assert "note.txt" in names


def test_missing_attachment_raises(fake_smtp, tmp_path):
    with pytest.raises(EmailDeliveryError, match="Attachment not found"):
        _send(attachments=[tmp_path / "missing.txt"])


def test_invalid_recipient_raises_before_connecting(fake_smtp):
    with pytest.raises(EmailDeliveryError, match="not valid"):
        _send(to="not-an-email")
    assert fake_smtp.instances == []


def test_missing_password_raises(fake_smtp):
    with pytest.raises(EmailDeliveryError, match="app password is required"):
        _send(app_password="   ")
    assert fake_smtp.instances == []


def test_no_recipients_raises(fake_smtp):
    with pytest.raises(EmailDeliveryError, match="recipient"):
        _send(to=None)


def test_auth_error_maps_to_friendly_message(monkeypatch):
    class AuthFailSMTP(FakeSMTP):
        def login(self, user, password):
            raise smtplib.SMTPAuthenticationError(535, b"bad creds")

    monkeypatch.setattr("gmail_autosend.sender.smtplib.SMTP", AuthFailSMTP)
    with pytest.raises(EmailDeliveryError, match="app password"):
        _send()
