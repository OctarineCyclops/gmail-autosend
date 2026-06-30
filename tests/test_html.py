from gmail_autosend import render_outlook_safe


def test_returns_full_html_document():
    html = render_outlook_safe(title="Nscale updated")
    assert html.startswith("<!DOCTYPE html>")
    assert "Nscale updated" in html
    assert "width:600px" in html
    assert "if mso" in html  # Outlook conditional present


def test_escapes_user_content():
    html = render_outlook_safe(
        title="<script>alert(1)</script>",
        summary="A & B < C",
    )
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html
    assert "A &amp; B &lt; C" in html


def test_renders_rows_bullets_and_links():
    html = render_outlook_safe(
        title="Update",
        rows=[("Section", "Finances"), ("Period", "Q3")],
        bullets=["First development", "Second development"],
        footer_links=[("View profile", "https://example.com/x")],
    )
    assert "Section" in html and "Finances" in html
    assert "First development" in html and "Second development" in html
    assert 'href="https://example.com/x"' in html
    assert "View profile" in html


def test_preheader_hidden_block():
    html = render_outlook_safe(title="T", preheader="sneak peek")
    assert "sneak peek" in html
    assert "display:none" in html
