"""Outlook-safe HTML email rendering.

Outlook on Windows renders with the Word engine, which ignores ``<style>``
blocks, external CSS, flexbox/grid/float and most modern CSS. This renderer
sticks to the rules that actually work everywhere:

* table-based layout with ``role="presentation"``
* all CSS inline
* a fixed ~600px centered container (with an MSO conditional wrapper)
* web-safe fonts; fluid width and >=14px text for mobile

Always pair the returned HTML with a plain-text body when calling
:func:`gmail_autosend.send_email` (pass it as ``text_body``).
"""
from __future__ import annotations

from html import escape
from typing import Iterable, Optional, Sequence, Tuple

Rows = Optional[Sequence[Tuple[str, str]]]
Bullets = Optional[Sequence[str]]
Links = Optional[Sequence[Tuple[str, str]]]

_FONT = "'Segoe UI', Arial, Helvetica, sans-serif"


def render_outlook_safe(
    *,
    title: str,
    summary: Optional[str] = None,
    rows: Rows = None,
    bullets: Bullets = None,
    footer_links: Links = None,
    preheader: Optional[str] = None,
    accent: str = "#1b5e9b",
) -> str:
    """Render an Outlook/mobile-friendly HTML email.

    Args:
        title: heading shown in the colored bar.
        summary: one short paragraph under the title.
        rows: ``(label, value)`` pairs rendered as a "what changed" table.
        bullets: list of strings rendered as a bulleted list.
        footer_links: ``(text, url)`` pairs rendered as footer links.
        preheader: hidden inbox-preview text.
        accent: header background color.
    """
    accent = escape(accent, quote=True)
    blocks = []

    if preheader:
        blocks.append(
            '<div style="display:none;max-height:0;overflow:hidden;'
            'mso-hide:all;font-size:1px;line-height:1px;color:#ffffff;">'
            f"{escape(preheader)}</div>"
        )

    # Header bar
    blocks.append(
        f'<tr><td style="background:{accent};padding:20px 24px;border-radius:6px 6px 0 0;">'
        f'<h1 style="margin:0;font-family:{_FONT};font-size:20px;line-height:26px;'
        f'color:#ffffff;font-weight:600;">{escape(title)}</h1></td></tr>'
    )

    body_parts = []
    if summary:
        body_parts.append(
            f'<p style="margin:0 0 16px 0;font-family:{_FONT};font-size:15px;'
            f'line-height:22px;color:#222222;">{escape(summary)}</p>'
        )

    if rows:
        cells = []
        for label, value in rows:
            cells.append(
                '<tr>'
                f'<td style="padding:6px 12px 6px 0;font-family:{_FONT};font-size:13px;'
                f'line-height:18px;color:#666666;vertical-align:top;white-space:nowrap;">'
                f'{escape(str(label))}</td>'
                f'<td style="padding:6px 0;font-family:{_FONT};font-size:14px;'
                f'line-height:20px;color:#222222;vertical-align:top;">'
                f'{escape(str(value))}</td>'
                '</tr>'
            )
        body_parts.append(
            '<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
            'width="100%" style="border-collapse:collapse;margin:0 0 16px 0;">'
            + "".join(cells)
            + "</table>"
        )

    if bullets:
        items = []
        for bullet in bullets:
            items.append(
                '<tr>'
                f'<td style="padding:3px 8px 3px 0;font-family:{_FONT};font-size:14px;'
                f'line-height:20px;color:{accent};vertical-align:top;">&bull;</td>'
                f'<td style="padding:3px 0;font-family:{_FONT};font-size:14px;'
                f'line-height:20px;color:#222222;vertical-align:top;">{escape(str(bullet))}</td>'
                '</tr>'
            )
        body_parts.append(
            '<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
            'width="100%" style="border-collapse:collapse;margin:0 0 16px 0;">'
            + "".join(items)
            + "</table>"
        )

    blocks.append(
        '<tr><td style="background:#ffffff;padding:22px 24px;">'
        + ("".join(body_parts) or "&nbsp;")
        + "</td></tr>"
    )

    # Footer
    footer_inner = ""
    if footer_links:
        rendered = []
        for text, url in footer_links:
            rendered.append(
                f'<a href="{escape(str(url), quote=True)}" '
                f'style="color:{accent};text-decoration:underline;">{escape(str(text))}</a>'
            )
        footer_inner = " &nbsp;|&nbsp; ".join(rendered) + "<br>"
    blocks.append(
        '<tr><td style="background:#f4f4f4;padding:16px 24px;border-radius:0 0 6px 6px;'
        f'font-family:{_FONT};font-size:12px;line-height:18px;color:#888888;">'
        f"{footer_inner}This is an automated message sent by gmail-autosend."
        "</td></tr>"
    )

    inner_table = (
        '<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
        'width="600" style="width:600px;max-width:600px;border-collapse:collapse;">'
        + "".join(b for b in blocks if not b.startswith("<div"))
        + "</table>"
    )
    hidden_preheader = "".join(b for b in blocks if b.startswith("<div"))

    return f"""<!DOCTYPE html>
<html lang="en" xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta http-equiv="X-UA-Compatible" content="IE=edge">
<!--[if mso]><style>table,td{{font-family:Arial,Helvetica,sans-serif !important;}}</style><![endif]-->
</head>
<body style="margin:0;padding:0;background:#eaeaea;">
{hidden_preheader}
<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="background:#eaeaea;">
<tr><td align="center" style="padding:16px;">
<!--[if mso]><table role="presentation" cellpadding="0" cellspacing="0" border="0" width="600"><tr><td><![endif]-->
{inner_table}
<!--[if mso]></td></tr></table><![endif]-->
</td></tr>
</table>
</body>
</html>"""
