"""Ticket BTN1 (MAIN 9 ruling 1). On a phone (540 px and below) the protein page's Print and New search
are underlined links on the crumb line, the same as the medicine page's. From 541 px they stay boxed
buttons, as on the medicine page. Saved CSS only, no network."""

import re

from moonlight import disease_page, protein_page

CSS = protein_page.PROTEIN_CSS


def phone_block(css):
    start = css.index("@media(max-width:540px){")
    depth, i = 0, css.index("{", start)
    for j in range(i, len(css)):
        depth += css[j] == "{"
        depth -= css[j] == "}"
        if depth == 0:
            return css[i + 1:j]
    raise AssertionError("unclosed media block")


def test_phone_rule_exists_and_is_the_medicine_pages_rule():
    block = phone_block(CSS)
    # Same numbers as disease_page's UI2 phone rule (which the medicine page uses).
    for piece in ("position:absolute", "top:4px", "right:0", "gap:14px", "flex-wrap:nowrap",
                  "padding:13px 2px", "border:0", "background:none", "font-size:12px", "line-height:18px",
                  "font-weight:700", "color:var(--teal-text,#287D7C)", "text-decoration:underline",
                  "text-decoration-thickness:1px", "text-underline-offset:3px"):
        assert piece in block, piece
    assert "min-height:0" in block


def test_phone_rule_is_inside_the_540_query_only():
    outside = CSS.replace(phone_block(CSS), "")
    assert "position:absolute" not in outside
    assert "page-actions.top .ghost-btn{display:block" not in outside


def test_desktop_rules_are_as_they_were():
    assert ("#found>.page-actions.top,#found>.page-actions.top .print-line{display:flex;flex-direction:row;"
            "flex-wrap:wrap;gap:8px;align-items:center;justify-content:flex-start;margin:12px 0 4px}") in CSS
    assert "#found>.page-actions.top .ghost-btn{flex:none}" in CSS


def test_narrow_phone_gets_its_own_row_and_room_under_the_crumbs():
    m = re.search(r"@media\(max-width:340px\)\{(.*?)\n\}", CSS, re.S)
    assert m, "no 340 px block"
    assert "top:48px" in m.group(1) and "left:0" in m.group(1)
    assert "margin-bottom:44px" in m.group(1)
