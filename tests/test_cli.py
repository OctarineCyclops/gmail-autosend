import pytest

from gmail_autosend import cli


@pytest.fixture
def captured_send(monkeypatch):
    calls = {}

    def fake_send_email(**kwargs):
        calls.update(kwargs)

    monkeypatch.setattr("gmail_autosend.cli.send_email", fake_send_email)
    return calls


def test_basic_send_uses_env_password(captured_send, monkeypatch):
    monkeypatch.setenv("GMAIL_APP_PASSWORD", "envpass")
    rc = cli.main(["--from", "a@b.com", "--to", "c@d.com", "--subject", "S", "--text", "hi"])
    assert rc == 0
    assert captured_send["sender"] == "a@b.com"
    assert captured_send["to"] == ["c@d.com"]
    assert captured_send["subject"] == "S"
    assert captured_send["text_body"] == "hi"
    assert captured_send["app_password"] == "envpass"


def test_missing_recipient_returns_1(captured_send, monkeypatch):
    monkeypatch.setenv("GMAIL_APP_PASSWORD", "envpass")
    rc = cli.main(["--from", "a@b.com", "--subject", "S", "--text", "hi"])
    assert rc == 1
    assert captured_send == {}  # send_email never called


def test_missing_env_password_returns_1(captured_send, monkeypatch):
    monkeypatch.delenv("GMAIL_APP_PASSWORD", raising=False)
    rc = cli.main(["--from", "a@b.com", "--to", "c@d.com", "--text", "hi"])
    assert rc == 1
    assert captured_send == {}


def test_reads_html_and_text_files(captured_send, monkeypatch, tmp_path):
    monkeypatch.setenv("GMAIL_APP_PASSWORD", "envpass")
    html = tmp_path / "b.html"
    html.write_text("<p>hi</p>", encoding="utf-8")
    text = tmp_path / "b.txt"
    text.write_text("hi text", encoding="utf-8")
    rc = cli.main([
        "--from", "a@b.com", "--to", "c@d.com", "--subject", "S",
        "--html-file", str(html), "--text-file", str(text),
    ])
    assert rc == 0
    assert captured_send["html_body"] == "<p>hi</p>"
    assert captured_send["text_body"] == "hi text"


def test_repeatable_recipients(captured_send, monkeypatch):
    monkeypatch.setenv("GMAIL_APP_PASSWORD", "envpass")
    rc = cli.main([
        "--from", "a@b.com", "--to", "c@d.com", "--to", "e@f.com",
        "--cc", "g@h.com", "--text", "hi",
    ])
    assert rc == 0
    assert captured_send["to"] == ["c@d.com", "e@f.com"]
    assert captured_send["cc"] == ["g@h.com"]
