"""Ticket D2-I (MAIN 7). Three small things on the disease page.

1. A listed page whose main Approved list is empty, with a card in the red
   box or the no-regulator box, had no meta description and no
   og:description (title_and_description sent None: the old "No medicine is
   listed as approved" words would be untrue there). Now it has one that says
   only what is true: how many medicines are in trials, and where that comes
   from. It says nothing about approvals. Other shapes are word for word as
   they were. (New words: Kashish signs before they go live.)
2. "Also called": spinal muscular atrophy has none. This pins that nothing is
   dropped between the Open Targets copy and the page, and that an empty list
   draws the empty, hidden line and no words.
3. The New clues tab's number is in the server HTML (the tab label only; no
   card, no name, no point). It is the main clues, the same number the
   browser writes: the clues above the folded opposite-way box.

No network. The pages file is built by P4's own build from the saved cut of
the 26.09 copy, as in tests/test_tab_counts_g16.py, whose fixtures this file
reuses.
"""

import copy
import json
import re
import sqlite3

import pytest

import test_disease_page_p6 as p6
from test_tab_counts_g16 import (APPROVED, ASTHMA, BROWSER, PARKINSON, SLUGS, WIDTHS,  # noqa: F401
                                 _both, built, drawn, rows, site)
from moonlight import api, disease_page, fetch, ot_copy
from moonlight.disease_page import LISTED, title_and_description

P4 = p6.P4
text_of, element, opening_tag = p6.text_of, p6.element, p6.opening_tag

pytestmark = [pytest.mark.salt_parents, pytest.mark.wider_labels, pytest.mark.pmda_summaries,
              pytest.mark.approval_years]

HPAH_SLUG = "heritable-pulmonary-arterial-hypertension"
NOT_TRUE_HERE = "No medicine is listed as approved"


def _meta(page, name, attribute="name"):
    found = re.search(rf'<meta {attribute}="{name}" content="([^"]*)">', page)
    return found.group(1) if found else None


@pytest.fixture
def pages(built):
    return disease_page.Pages.open(built["pages"])


def shaped(pages, **changes):
    """Heritable PAH's real row, with the numbers a shape needs."""
    row = copy.deepcopy(pages.by_slug(HPAH_SLUG))
    row.update(level=LISTED, approved_main=0, approved_red=0, approved_no_regulator=0, approved_narrower=0,
               approved_wider=0, trials_tab=57)
    row.update(changes)
    return row


# ---------------------------------------------------------------- 1. the meta description

@pytest.mark.parametrize("red,no_regulator", [(1, 0), (0, 1), (2, 3)])
@pytest.mark.parametrize("narrower,wider", [(0, 0), (25, 0), (0, 4), (25, 4)])
def test_a_listed_page_with_only_box_approvals_has_a_description(pages, red, no_regulator, narrower, wider):
    row = shaped(pages, approved_red=red, approved_no_regulator=no_regulator, approved_narrower=narrower,
                 approved_wider=wider)
    row["name"] = row["facts"]["disease"]["name"] = "inflammatory bowel disease"
    _, description = title_and_description(row)
    assert description == ("57 medicines in trials for inflammatory bowel disease, according to Open Targets and "
                           "ClinicalTrials.gov. Not medical advice.")
    assert NOT_TRUE_HERE not in description          # the old words stay untrue here
    assert "approved" not in description.lower()     # and the new ones claim nothing about approvals
    assert "clue" not in description.lower()


def test_one_medicine_in_trials_reads_singular(pages):
    _, description = title_and_description(shaped(pages, approved_no_regulator=1, trials_tab=1))
    assert description == disease_page.W209_ONE.format(name="heritable pulmonary arterial hypertension")
    assert description.startswith("1 medicine in trials for ")
    assert " medicines " not in description


def test_the_page_writes_both_tags_with_the_same_words(built, pages):
    page = disease_page.render(shaped(pages, approved_no_regulator=3, approved_narrower=25), pages.record)
    description = _meta(page, "description")
    assert description and description == _meta(page, "og:description", "property")
    assert page.count('<meta name="description"') == 1 and page.count('<meta property="og:description"') == 1
    assert '<meta property="og:url" content="https://moonlightclues.com/disease/heritable-pulmonary-arterial-hypertension">' in page
    assert '<meta property="og:type" content="website">' in page
    assert '<meta property="og:site_name" content="Moonlight">' in page
    assert "og:image" not in page and "utm_" not in page
    # TITLE1: the old title was 74 characters. The name and the site suffix stay.
    assert "<title>Heritable pulmonary arterial hypertension | Moonlight</title>" in page
    assert _meta(page, "robots") == "index"


def test_every_other_shape_keeps_its_words_exactly(pages):
    name = "heritable pulmonary arterial hypertension"
    # SEO2: an empty main list names the disease. Trials lead. The wider-group words end with a period.
    # SEO2b: this sentence is over 155 characters, so that clause is left out.
    assert title_and_description(shaped(pages, approved_wider=13, trials_tab=1))[1] == (
        "1 medicine in trials for heritable pulmonary arterial hypertension. "
        "No medicine is listed as approved for this exact name in Open Targets. "
        "Not medical advice.")
    assert title_and_description(shaped(pages))[1] == (
        "57 medicines in trials for heritable pulmonary arterial hypertension. "
        "No medicine is listed as approved for this exact name in Open Targets. Not medical advice.")
    assert title_and_description(shaped(pages, approved_main=11, trials_tab=79))[1] == (
        f"11 medicines approved for {name} and 79 in trials, according to Open Targets and ClinicalTrials.gov. "
        "Not medical advice.")
    assert title_and_description(shaped(pages, approved_main=1, trials_tab=4))[1] == (
        f"1 medicine approved for {name} and 4 in trials, according to Open Targets and ClinicalTrials.gov. "
        "Not medical advice.")
    # A page with a main approval is not touched even when it has boxes too.
    assert title_and_description(shaped(pages, approved_main=2, approved_red=1, approved_no_regulator=1))[1] \
        .startswith("2 medicines approved for ")


def test_a_kept_but_unlisted_page_still_has_no_description(pages):
    for boxes in ({}, {"approved_no_regulator": 3}, {"approved_red": 1}):
        row = shaped(pages, level="unlisted", **boxes)
        assert title_and_description(row)[1] is None


def test_every_listed_shape_with_nothing_on_the_main_list_now_has_a_description(pages):
    """The whole shape space: no listed page, whatever its boxes, is left without a description."""
    for red in (0, 1):
        for no_regulator in (0, 1):
            for narrower in (0, 1):
                for wider in (0, 1):
                    for main in (0, 1, 2):
                        row = shaped(pages, approved_main=main, approved_red=red, approved_no_regulator=no_regulator,
                                     approved_narrower=narrower, approved_wider=wider)
                        assert title_and_description(row)[1], (main, red, no_regulator, narrower, wider)


# ---------------------------------------------------------------- 2. "Also called"

@pytest.fixture
def from_the_copy(built, monkeypatch):
    """fetch's door as the page build has it: the disease record from the copy."""
    monkeypatch.setenv(ot_copy.FILE_ENV, str(built["cut"]))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_post_json", P4.answer_from_copy)
    monkeypatch.setattr(fetch, "_send", P4.refuse_http)
    yield sqlite3.connect(built["cut"])
    ot_copy.forget()


def test_the_build_keeps_every_exact_name_of_every_disease_in_the_copy(from_the_copy):
    with_names = without = 0
    for disease_id, name, exact in from_the_copy.execute("select id, name, exact from disease"):
        wanted = [t for t in json.loads(exact or "[]") if " ".join(t.lower().split()) != " ".join(name.lower().split())]
        shown = api._about_json(fetch.fetch_disease(disease_id))["also_called"]
        assert shown == wanted, disease_id  # same names, same spelling, same order; none dropped
        with_names, without = with_names + bool(shown), without + (not shown)
    assert with_names >= 100 and without >= 10  # the test saw both kinds


def test_only_the_exact_group_is_also_called(from_the_copy):
    """Occupational asthma has related names in the copy and no exact ones: Open Targets' own grouping stands."""
    related = json.loads(from_the_copy.execute("select related from disease where id = 'MONDO_0022742'").fetchone()[0])
    assert related  # the copy has related names for it
    assert api._about_json(fetch.fetch_disease("MONDO_0022742"))["also_called"] == []


def test_the_build_hands_all_four_groups_over_as_they_are():
    row = ("X", "n", "d", json.dumps(["a", "b"]), json.dumps(["c"]), json.dumps([]), json.dumps(["e"]))
    assert P4._relations(row) == [{"relation": "hasExactSynonym", "terms": ["a", "b"]},
                                  {"relation": "hasRelatedSynonym", "terms": ["c"]},
                                  {"relation": "hasBroadSynonym", "terms": ["e"]}]
    assert P4._relations(("X", "n", "d", "[]", "[]", "[]", "[]")) == []  # spinal muscular atrophy: four empty lists


def test_no_names_draws_the_empty_hidden_line_and_no_words():
    html = disease_page._about({"description": "A motor neuron disease.", "source": "Open Targets",
                                "also_called": []})
    assert '<p id="disease-also-called" class="also-called" hidden></p>' in html
    assert "Also called" not in html
    named = disease_page._about({"description": "x", "also_called": ["A", "B"]})
    assert '<p id="disease-also-called" class="also-called">Also called: A; B</p>' in named


# ---------------------------------------------------------------- 3. the New clues number

def _main_clues(site, disease_id):
    """The number the browser writes: the new clues above the folded opposite-way box."""
    answer = site.get("/api/clues", params={"disease_id": disease_id}).json()
    boxed = set(answer.get("opposite_way_box") or [])
    return len([c for c in answer["new_clues"] if c["id"] not in boxed]), len(answer["new_clues"])


def _tab_number(page):
    return re.search(r'id="tab-clues".*?<span class="tab-count" data-part="count">([^<]*)</span>', page, re.S).group(1)


def test_the_pages_file_holds_the_main_clue_count_and_nothing_else_about_clues(built, rows, site):
    lite = sqlite3.connect(built["pages"])
    columns = [r[1] for r in lite.execute("pragma table_info(page)")]
    lite.close()
    # Ticket MCP2 (decision: Shreshth, 12 Dec 2026, to be confirmed by Kashish): the folded box's number is stored too.
    assert [c for c in columns if "clue" in c] == ["clues_main", "clues_opposite"]
    assert not [c for c in columns if "point" in c or "score" in c]
    for disease_id, row in rows.items():
        main, everything = _main_clues(site, disease_id)
        assert row["clues_main"] == main, disease_id
        assert row["clues_opposite"] == everything - main, disease_id
        assert main <= everything
    assert any(row["clues_main"] for row in rows.values()) and any(
        _main_clues(site, i)[0] < _main_clues(site, i)[1] for i in rows)  # a page with a folded box was seen


@pytest.mark.parametrize("disease_id", list(SLUGS))
def test_the_server_tab_says_how_many_new_clues(site, disease_id):
    main, _ = _main_clues(site, disease_id)
    for url in ("/disease/" + SLUGS[disease_id], "/disease/" + SLUGS[disease_id] + "?tab=clues"):
        _, page = p6.get(site, url)
        assert _tab_number(page) == f"({main})"
        assert text_of(element(page, "tab-clues")) == f"New clues ({main})"


def test_the_clue_cards_and_names_are_still_not_in_the_server_html(site):
    _, page = p6.get(site, "/disease/pulmonary-arterial-hypertension?tab=clues")
    panel = element(page, "panel-clues")
    assert "<article" not in panel and "data-nosnippet" in opening_tag(page, "panel-clues")
    assert p6.W206 in panel and p6.text_of(p6.strip_inert(panel)) == ""
    words = re.findall(r'(?s)<title>(.*?)</title>|<meta [^>]*content="([^"]*)"', page[:page.index("</head>")])
    # Title and meta tags say nothing of clues. SEO2's og:url is the canonical address,
    # and the site name inside that address is not the word "clues".
    assert words and not [w for pair in words for w in pair
                          if "clue" in w.lower().replace("moonlightclues", "")]


def test_the_server_and_the_browser_say_the_same_number(site, drawn):
    for disease_id in BROWSER:
        _, page = p6.get(site, "/disease/" + SLUGS[disease_id])
        for one in _both(drawn, disease_id):
            assert one["errors"] == []
            assert one["counts"]["clues"] == _tab_number(page), disease_id


def test_a_pages_file_made_before_this_ticket_still_draws_with_the_old_empty_number(pages):
    row = copy.deepcopy(pages.by_slug(HPAH_SLUG))
    row.pop("clues_main", None)
    page = disease_page.render(row, pages.record)
    assert _tab_number(page) == ""
    assert _tab_number(disease_page.render(dict(row, clues_main=0), pages.record)) == "(0)"


# ---------------------------------------------------------------- 4. the ClinicalTrials.gov-only box count

def _only_box_summary(cards, trials):
    facts = {"ctgov_only": {"trials": trials, "note": "n", "line": "Found only on ClinicalTrials.gov.",
                            "cards": [{"name": f"Listed drug {i}"} for i in range(cards)]}}
    panel, _ = disease_page.trials_panel(facts, "Cystic fibrosis", True)
    summary = text_of(re.search(r'(?s)<details class="wider-box" id="ctgov-only-box".*?<summary>(.*?)</summary>',
                                panel).group(1))
    return summary.replace("( ", "(").replace(" )", ")")  # text_of spaces the tags apart


def test_the_server_box_counts_medicines_first_and_trials_second_as_the_browser_does():
    assert _only_box_summary(300, 420).endswith("(300 medicines, 420 trials)")  # cystic fibrosis
    assert _only_box_summary(1, 1).endswith("(1 medicine, 1 trial)")
    assert _only_box_summary(1, 5).endswith("(1 medicine, 5 trials)")
    assert _only_box_summary(2, 2).endswith("(2 medicines, 2 trials)")


def test_the_server_box_count_is_written_in_the_html_not_left_for_the_script():
    facts = {"ctgov_only": {"trials": 420, "note": "n", "line": "x", "cards": [{"name": "A"}] * 300}}
    panel, _ = disease_page.trials_panel(facts, "Cystic fibrosis", True)
    assert '<span id="ctgov-only-trials">300 medicines, 420 trials</span>' in panel


def test_no_medicine_in_the_box_leaves_it_hidden_and_empty():
    panel, _ = disease_page.trials_panel({"ctgov_only": {"trials": 0, "cards": []}}, "X", True)
    assert '<span id="ctgov-only-trials"></span>' in panel and 'id="ctgov-only-box" hidden' in panel


def test_a_description_never_says_zero_medicines_in_trials(pages):
    row = shaped(pages, approved_no_regulator=2, trials_tab=0)
    description = title_and_description(row)[1]
    assert description is None or "0 medicines" not in description
