"""Ticket BTN1. The protein page's Print and New search match the medicine page.

On a phone (540 px and below) the medicine page's top pair are underlined links.
From 541 px up they are boxed buttons. That is one screen rule, on
.page-actions.top-actions. The protein page carries that class, so the same
rule covers it. Its own sheet does not draw the pair, so it cannot put the box
back on a phone or underline it on a wide screen.

At 340 px and below the pair wraps under the crumbs. A medicine page then gives
the crumbs 44 px of room, because the MEDICINE label sits right under them.
The protein page's PROTEIN label sits in the same place, so it takes the same room.

Disease pages are not given a new selector. The words stay "Print this page"
and "New search". Printing is out of scope: on paper the pair is already hidden.
"""

import re

from moonlight import disease_page, protein_page

# The medicine page's phone rule, as it stands (disease_page.NEW_CSS). One block.
PHONE_RULE = re.compile(
    r"@media\(max-width:540px\)\{\s*"
    r"\.page-actions\.top-actions\{position:absolute;top:4px;right:0;margin:0;gap:14px;"
    r"flex-direction:row;flex-wrap:nowrap;z-index:1\}\s*"
    r"\.page-actions\.top-actions \.print-line\{display:block\}\s*"
    r"\.page-actions\.top-actions \.ghost-btn\{display:block;min-height:0;height:auto;"
    r"padding:13px 2px;border:0;border-radius:0;background:none;\s*"
    r"font:inherit;font-size:12px;line-height:18px;font-weight:700;"
    r"color:var\(--teal-text,#287D7C\);text-decoration:underline;\s*"
    r"text-decoration-thickness:1px;text-underline-offset:3px;cursor:pointer\}\s*"
    r"\}",
    re.S,
)


def test_the_words_stay_print_this_page_and_new_search():
    actions = protein_page._actions()
    assert protein_page.PRINT == disease_page.PRINT == "Print this page"
    assert protein_page.NEW_SEARCH == disease_page.NEW_SEARCH == "New search"
    assert f'id="print-page" hidden>{protein_page.PRINT}</button>' in actions
    assert f'<a class="ghost-btn new-search" href="/">{protein_page.NEW_SEARCH}</a>' in actions


def test_the_protein_pair_carries_the_medicine_page_phone_class():
    actions = protein_page._actions()
    assert '<div class="page-actions top-actions" id="page-actions">' in actions
    # The class is the whole of the copy: the rule below is what strips the box.
    assert PHONE_RULE.search(disease_page.NEW_CSS)


def test_the_box_comes_off_only_at_540_and_below():
    """From 541 px up the phone rule does not apply, so the shared boxed button remains."""
    css = disease_page.NEW_CSS
    assert PHONE_RULE.search(css)
    outside = PHONE_RULE.sub("", css)
    assert "border:0" not in outside
    assert ".page-actions.top-actions .ghost-btn{display:block" not in outside
    assert ".prot-head" not in PHONE_RULE.search(css).group(0)


def test_the_protein_sheet_does_not_draw_the_pair():
    """An id rule on the pair would beat the phone rule and keep the box at every width."""
    css = protein_page.PROTEIN_CSS
    assert ".ghost-btn" not in css
    assert "#found>.page-actions" not in css
    assert ".page-actions.top" not in css


def test_at_340_the_protein_label_gets_the_same_room_as_the_medicine_label():
    css = protein_page.PROTEIN_CSS
    assert re.search(
        r"@media\(max-width:340px\)\{\s*"
        r"body:has\(\.top-actions\):has\(\.prot-head\) \.crumbs\{margin-bottom:44px\}\s*"
        r"\}",
        css,
    )
    # The medicine page's own 44 px rule is untouched, and it is not a print rule.
    assert re.search(
        r"@media\(max-width:340px\)\{\s*"
        r"\.page-actions\.top-actions\{top:48px;right:auto;left:0\}",
        disease_page.NEW_CSS,
    )
    assert "@media print" not in css.split("margin-bottom:44px")[0].split("@media")[-1]


def test_on_paper_the_pair_stays_hidden():
    assert "@media print{#clue-box,.page-actions{display:none!important}}" in protein_page.PROTEIN_CSS
