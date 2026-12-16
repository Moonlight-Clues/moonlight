"""Ticket EA7b (MAIN 14, from AUDIT-EA1): the expanded access list, folded and tidied. No new words.

EXAMPLE (the ticket's items, each a test below; no network; the browser checks are in
tests/test_expanded_access_browser_ea7b.py):
1. Each department is a closed fold: name and count in the bar, rows inside; inside a fold, the row's diseases that
   belong to that department come first; a chip tap or /expanded-access/{department} opens its fold.
2. While the filter has text, counts show matches only (the script); clear restores.
3. Below 768 px each value carries its caption, the signed HEADS words.
4. Every link in a row is 44 px tall.
5. No floating Top button; "↑ Top" stays in each bar.
6. Chips A to Z, Other last.
7. "and {n} more" is a fold that opens the rest inline.
8. Several "who it covers" values, one per line, no semicolons.
9. A disease with no page is muted.
10. In a box, "Showing {k} of {n}." only when rows are hidden.
11. In a box, the page's own disease in each row is muted.
12. /corrections keeps its stacked cards up to 1000 px (MAIN 14, PR 551 round 2; was 900).
"""
import dataclasses
import re

from moonlight import corrections_page
from moonlight import departments as dep
from moonlight import expanded_access as ea
from moonlight import expanded_access_box as box
from moonlight import expanded_access_page as eap
from tests.test_expanded_access_box_ea2 import _entry
from tests.test_expanded_access_ea1 import _listed_site, _site


def _page():
    data = ea.current()
    site = _listed_site(data)
    return data, site, eap.page(data, site)


def _one(treatments=("a1",), conditions=("thing",), disease_ids=(), names=None, access=("individual",), nct="NCT00000001"):
    entry = _entry(nct, disease_ids, names, treatments=treatments, access=access)
    return dataclasses.replace(entry, conditions=tuple(conditions))


# ---------------------------------------------------------------- 1. folds

def test_each_department_is_a_closed_fold_with_its_name_and_count_in_the_bar():
    data, site, page = _page()
    for slug, name, entries in eap.sections(data, site):
        sec = re.search(rf'<section class="ea-sec" id="{slug}".*?</section>', page, re.S).group(0)
        assert '<details class="ea-fold" data-ea-fold>' in sec and "<details class=\"ea-fold\" data-ea-fold open" not in sec
        bar = re.search(r"<summary class=\"ea-sec-head\">(.*?)</summary>", sec, re.S).group(1)
        assert f'<h2 id="{slug}-h">{name}</h2>' in bar
        assert f'<b data-ea-n>{len(entries)}</b>' in bar
        assert sec.count('class="ea-row"') == len(entries)
        assert sec.index("</summary>") < sec.index('class="ea-row"')


def test_inside_a_fold_the_diseases_of_that_department_come_first():
    entry = _one(disease_ids=("D1", "D2", "D3"), names=("one", "two", "three"))
    site = _site(None, {"D1": ("d1", "One"), "D2": ("d2", "Two"), "D3": ("d3", "Three")},
                 {"D1": ("cardiology",), "D2": ("neurology",), "D3": ("neurology", "cardiology")})
    neuro = eap.row(entry, site, "neurology")
    assert neuro.index(">Two<") < neuro.index(">Three<") < neuro.index(">One<")
    cardio = eap.row(entry, site, "cardiology")
    assert cardio.index(">One<") < cardio.index(">Three<") < cardio.index(">Two<")


def test_the_script_opens_a_fold_from_its_address_or_its_chip():
    assert 'location.hash' in eap.SCRIPT and "hashchange" in eap.SCRIPT and ".open=true" in eap.SCRIPT


# ---------------------------------------------------------------- 2. the filter

def test_the_filter_counts_matches_hides_empty_chips_and_sections_opens_folds_and_restores_on_clear():
    s = eap.SCRIPT
    for part in ("data-ea-n", "data-ea-chip", "ea-q", "data-ea-big", "data-ea-temp"):
        assert part in s, part
    _, _, page = _page()
    assert 'data-ea-big' in page and 'data-one="' in page


def test_while_filtering_the_results_sit_directly_under_what_this_does_not_mean():
    """MAIN 14, PR 551 round: "What this does not mean" never moves below the results; they lift to sit under it."""
    assert re.search(r"\.ea-q>\.ea-sec\{order:1\}", eap.CSS)
    assert re.search(r"\.ea-q>\.ea-note\{order:2\}", eap.CSS)
    assert not re.search(r"\.ea-q>\.ea-not[,{]", eap.CSS)   # it keeps its place, straight after the filter's band


# ---------------------------------------------------------------- 3. captions

def test_each_value_carries_its_signed_caption_shown_only_below_768():
    entry = _one()
    drawn = eap.row(entry, _site(None))
    caps = re.findall(r'<span class="ea-cap">([^<]*)</span>', drawn)
    assert tuple(caps) == eap.HEADS
    assert re.search(r"@media\(min-width:768px\)\{[^@]*\.ea-cap\{display:none\}", eap.CSS)
    assert "min-width:760px" not in eap.CSS


# ---------------------------------------------------------------- 4. 44 px links

def test_every_link_in_a_row_is_44px_tall():
    assert re.search(r"\.ea-row a\{[^}]*min-height:44px", eap.CSS)
    assert re.search(r"\.ea-more>summary\{[^}]*min-height:44px[^}]*border-radius:999px", eap.CSS)  # like Show all


# ---------------------------------------------------------------- 5. no floating button

def test_no_floating_top_button_and_each_bar_keeps_its_top_link():
    data, site, page = _page()
    assert "ea-fab" not in page and not hasattr(eap, "FAB_SCRIPT")
    assert page.count('<a class="ea-top" href="#ea-chips"><span aria-hidden="true">↑</span> Top</a>') == len(
        eap.sections(data, site))


# ---------------------------------------------------------------- 6. chips A to Z

def test_chips_go_a_to_z_with_other_last():
    data, site, page = _page()
    names = re.findall(r'<a class="ea-chip" href="#[^"]+"><b>([^<]+)</b>', page)
    named = [n for n in names if n != eap.OTHER]
    assert named == sorted(named, key=str.casefold) and len(names) == len(eap.sections(data, site))
    if eap.OTHER in names:
        assert names[-1] == eap.OTHER


def test_the_folds_follow_the_chips_a_to_z_with_other_last():
    """MAIN 14, PR 551 round: the folds in the chips' order."""
    data, site, page = _page()
    chips = re.findall(r'<a class="ea-chip" href="#([^"]+)">', page)
    folds = re.findall(r'<section class="ea-sec" id="([^"]+)"', page)
    assert folds == chips == [slug for slug, _, _ in eap.sections(data, site)]


# ---------------------------------------------------------------- 7. and n more

def test_and_n_more_is_a_fold_with_the_rest_inside():
    drawn = eap.row(_one(treatments=("a1", "b2", "c3", "d4")), _site(None))
    fold = re.search(r'<details class="ea-more"><summary>and 2 more</summary>(.*?)</details>', drawn, re.S)
    assert fold and "c3" in fold.group(1) and "d4" in fold.group(1)
    assert drawn.index("b2") < drawn.index("<details")


# ---------------------------------------------------------------- 8. who, one per line

def test_several_who_values_are_one_per_line_with_no_semicolon():
    entry = _one(access=("individual", "treatment"))
    who = re.search(r'<div class="ea-who">(.*?)</div>', eap.row(entry, _site(None))).group(1)
    assert ";" not in who
    assert who.count('<span class="ea-who-one">') == 2
    assert re.search(r"\.ea-who-one\{display:block", eap.CSS)


# ---------------------------------------------------------------- 9. a disease with no page

def test_a_disease_with_no_page_is_muted():
    entry = _one(conditions=("unplaced thing",))
    dis = re.search(r'<div class="ea-dis">(.*?)</div>', eap.row(entry, _site(None))).group(1)
    assert '<span class="ea-nolink">Unplaced thing</span>' in dis
    assert re.search(r"\.ea-nolink\{color:var\(--muted\)", eap.CSS)


def test_a_record_naming_no_disease_keeps_its_line_under_its_caption():
    """EA7a's signed "Not given in the record" (merged first), under the Disease caption."""
    dis = re.search(r'<div class="ea-dis">(.*?)</div>', eap.row(_one(conditions=()), _site(None))).group(1)
    assert dis == '<span class="ea-cap">Disease</span><span class="ea-gap">Not given in the record</span>'


# ---------------------------------------------------------------- 10 and 11. the box

def _entries(n, disease_id="MONDO_X"):
    return [_one(disease_ids=(disease_id, "MONDO_Y"), names=("x name", "y name"), nct=f"NCT0000{i:04d}")
            for i in range(n)]


def _here(disease_id="MONDO_X"):
    return box.Here("disease", (disease_id,), "X name", {"MONDO_Y": ("y", "Y name")}, {})


def test_showing_k_of_n_only_while_rows_are_hidden():
    drawn = box.box(_entries(8), _here(), "2026-12-15")
    assert "Showing 3 of 8." in drawn and "Showing 8 of 8." not in drawn and "eab-done" not in box.CSS
    assert "Showing" not in box.box(_entries(3), _here(), "2026-12-15")


def test_in_a_box_the_page_own_disease_is_muted():
    cell = box.disease_cell(_entries(1)[0], _here())
    assert cell.startswith('<span class="eab-own">X name</span>; <a href="/disease/y">Y name</a>')
    assert re.search(r"\.eab-own\{color:var\(--muted\)", box.CSS)


# ---------------------------------------------------------------- 12. /corrections

def test_corrections_keeps_its_stacked_cards_up_to_1000px():
    style = corrections_page._STYLE
    assert "@media(max-width:1000px){" in style and "@media(min-width:1001px){" in style
    assert "900px" not in style and "901px" not in style
    assert "700px" not in style and "701px" not in style
