"""Ticket BTN1. The protein page's top Print / New search pair matches the medicine page's:
on a phone (540 px and below) two small underlined text links on the crumb line's own right
side; boxed buttons from 541 px up. The ruling: the protein page copies the medicine page's
540 px phone rule. Disease pages are untouched, no wording changes, screen only.
"""

import re

import pytest

from moonlight import protein_page
from test_protein_pages_pp2 import built, helper, site  # noqa: F401  (the same small built site PP-2 uses)

pytestmark = helper.MARKS


def test_the_protein_css_carries_the_medicine_page_s_540px_phone_rule():
    rule = re.search(r"@media\(max-width:540px\)\{\s*#found>\.page-actions\.top\{.*?\n\}",
                     protein_page.PROTEIN_CSS, re.S).group(0)
    # the pair sits on the crumb line's own right side, as on the medicine and disease pages
    assert "position:absolute" in rule and "top:4px" in rule and "right:0" in rule
    assert "gap:14px" in rule and "flex-wrap:nowrap" in rule
    # each of the pair is a small underlined text link: no box, no height of its own
    button = re.search(r"#found>\.page-actions\.top \.ghost-btn\{.*?\}", rule, re.S).group(0)
    for prop in ("min-height:0", "height:auto", "border:0", "background:none", "font-size:12px",
                 "text-decoration:underline", "text-decoration-thickness:1px",
                 "text-underline-offset:3px"):
        assert prop in button, prop
    assert "border-bottom" not in rule


def test_the_rendered_protein_page_ships_the_rule(site):  # noqa: F811  (the fixture)
    page = site.get("/protein/nr3c1").text
    assert "#found>.page-actions.top{position:absolute;top:4px;right:0" in page
    # the desktop rule stays: boxed buttons from 541 px up
    assert ("#found>.page-actions.top,#found>.page-actions.top .print-line{display:flex"
            ";flex-direction:row;flex-wrap:wrap") in page
    # the words of the pair are unchanged, and Print still waits for scripts
    assert f'id="print-page" hidden>{protein_page.PRINT}</button>' in page
    assert f'<a class="ghost-btn new-search" href="/">{protein_page.NEW_SEARCH}</a>' in page