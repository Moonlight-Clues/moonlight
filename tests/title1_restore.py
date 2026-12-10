"""Ticket TITLE1. Put the old document title back into a drawn disease page, so older pin hashes still hold.

TITLE1 shortens a title over 60 characters by dropping boilerplate the title already had. The site suffix
" | Moonlight" counts toward that 60. restore(page) rebuilds the longer title from the page's own disease
name and Approved count, and writes it back into <title> and og:title when the page is showing the shortened
one. A page this ticket did not shorten is returned as it is. It is the newest change's undo, so it is
applied first, before CHG1, CORR3, UI3, CORR2a, FIRST1 and LBL1.
"""

import html
import re

from moonlight import disease_page

H1 = re.compile(r'<h1 id="disease-title">([^<]*)</h1>')
APPROVED = re.compile(
    r'<a class="tab(?: on)?" id="tab-approved"[^>]*>.*?'
    r'<span class="tab-count" data-part="count">\((\d+)\)</span>',
    re.S)
TITLE = re.compile(r"<title>([^<]*)</title>")
UNLISTED = '<p class="unlisted">'


def restore(page: str) -> str:
    """The page with its document title as it was before TITLE1."""
    names = [html.unescape(name) for name in H1.findall(page) if name]
    if len(names) != 1:
        return page
    name = names[0]
    if UNLISTED in page:
        old = f"{name} | {disease_page.BRAND}"
    else:
        approved = APPROVED.search(page)
        if not approved:
            return page
        stem = disease_page.W137 if int(approved.group(1)) >= 1 else disease_page.W205
        old = stem.format(name=name) + f" | {disease_page.BRAND}"
    found = TITLE.search(page)
    if not found:
        return page
    current = html.unescape(found.group(1))
    new = disease_page.shorten_title(old, name)
    if current != new or current == old:
        return page
    escaped_new, escaped_old = html.escape(new, quote=True), html.escape(old, quote=True)
    page = page.replace(f"<title>{escaped_new}</title>", f"<title>{escaped_old}</title>", 1)
    page = page.replace(
        f'<meta property="og:title" content="{escaped_new}">',
        f'<meta property="og:title" content="{escaped_old}">',
        1)
    return page
