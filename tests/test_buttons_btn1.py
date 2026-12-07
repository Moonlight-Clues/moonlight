"""Ticket BTN1: protein Print / New search matches the medicine page.

On phones (540 px and below) both show underlined links; from 541 px up both
show boxed buttons. Disease pages are untouched. No wording change. Screen
only (printing is out of scope).
"""

from moonlight import disease_page, protein_page


def test_protein_top_pair_goes_plain_links_on_phones_like_medicine():
    css = protein_page.PROTEIN_CSS
    assert "@media(max-width:540px)" in css
    phone = css.split("@media(max-width:540px)", 1)[1]
    assert ".page-actions.top" in phone
    for snippet in ("border:0", "background:none", "text-decoration:underline"):
        assert snippet in phone, snippet


def test_medicine_phone_rule_still_there_and_disease_untouched():
    assert "@media(max-width:540px)" in disease_page.NEW_CSS
    assert ".page-actions.top-actions" in disease_page.NEW_CSS


def test_no_wording_change():
    html = protein_page._actions()
    assert disease_page.PRINT in html and disease_page.NEW_SEARCH in html
    assert 'id="print-page"' in html and 'href="/"' in html


def test_print_still_hidden_on_paper():
    assert "@media print" in protein_page.PROTEIN_CSS
    assert ".page-actions" in protein_page.PROTEIN_CSS
