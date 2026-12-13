"""Ticket LBL1b. The whole bipolar II disorder page shows LBL1's two card notes, each with its own label.

LBL1 put two hand notes (moonlight/card_notes.json) on cards of the wider-group box of the bipolar II page:
fluoxetine ("This approval is for a combination: olanzapine and fluoxetine.") and lithium citrate ("This label
covers lithium carbonate and lithium citrate."). The other tests draw one card at a time. This one draws the
whole page through the real route, /disease/bipolar-ii-disorder, and reads the two cards out of it.

The site is the small built site of tests/test_mcp_server_ag3.py (its `built` fixture and its _site(), with
every outside request refused), with the live switches at 1: HOME_V2, HOME_SKY, MEDICINE_PAGES, PROTEIN_PAGES,
ONE_SEARCH and AGENTS_PAGE. That small site holds 18 other diseases, not bipolar II, so the page's row is
added to a copy of its pages.sqlite, made by the build's own functions (scripts/build_pages.py) from the saved
answers of ticket LBL1 (fixtures/lbl1/answers/, see tests/lbl1_saved.py). Not all 20,905 pages are built. No
network. The file sorts last (zz) so CI's four-part split of the tests does not move.
"""

import json
import pathlib
import re
import shutil
import sqlite3
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)
import lbl1_saved as saved  # noqa: E402
from test_mcp_server_ag3 import _site, built  # noqa: E402,F401  (built: the module fixture, by name)

from moonlight import add_page, api, disease_page, home_page, mcp_server, ot_copy, site_chrome  # noqa: E402

pytestmark = [*helper.MARKS, pytest.mark.card_notes]  # the real moonlight/card_notes.json

P4 = helper.load_script("build_pages")
SLUG = "bipolar-ii-disorder"
COMBINATION = "This approval is for a combination: olanzapine and fluoxetine."
LITHIUM = "This label covers lithium carbonate and lithium citrate."
LITHIUM_LABEL = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=1a04cc23-61fa-455b-9718-2cdcf54036e0"
SWITCHES = (home_page.SETTING, home_page.SKY_SETTING, api.MEDICINE_PAGES_SETTING,
            site_chrome.PROTEIN_PAGES_SETTING, site_chrome.ONE_SEARCH_SETTING, add_page.SETTING)


def _with_bipolar_ii(built, folder):
    """A copy of the built site's pages.sqlite with one more row: bipolar II, made the way the build makes it."""
    answer = saved.page_answer(saved.BIPOLAR_II)
    facts = P4.facts_of(answer)
    counts = P4.counts_of(facts)
    counts["clues_main"] = P4.clues_main_of(answer)
    counts["clues_opposite"] = P4.clues_opposite_of(answer)
    row = {"id": saved.BIPOLAR_II, "slug": SLUG, "level": P4.level_of(saved.BIPOLAR_II, counts),
           "name": facts["disease"]["name"], "release": ot_copy.release(), "corrections": 0, **counts,
           "proteins_total": 0, "facts": facts, "proteins": []}
    out = folder / "pages_with_bipolar_ii.sqlite"
    shutil.copy(built["pages"], out)
    lite = sqlite3.connect(out)
    lite.execute("insert into page values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
        row["id"], row["slug"], row["level"], row["name"], row["release"], row["corrections"],
        row["approved_rows"], row["approved_main"], row["approved_red_main"], row["approved_narrower"],
        row["approved_wider"], row["approved_red"], row["approved_no_regulator"], row["trials_tab"],
        row["clues_main"], row["clues_opposite"], row["proteins_total"],
        json.dumps(row["facts"], ensure_ascii=False, separators=(",", ":")),
        json.dumps(row["proteins"], ensure_ascii=False, separators=(",", ":"))))
    lite.commit()
    lite.close()
    return out


@pytest.fixture
def page(built, monkeypatch, tmp_path):
    client = _site(built, monkeypatch)
    for setting in SWITCHES:
        monkeypatch.setenv(setting, "1")
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(_with_bipolar_ii(built, tmp_path)))
    api.forget_answers()
    response = client.get(f"/disease/{SLUG}")
    assert response.status_code == 200, response.text
    yield response.text
    ot_copy.forget()
    mcp_server.forget()
    api.forget_answers()
    monkeypatch.undo()
    mcp_server.refresh()


def cards(html):
    """Every Approved-tab card of the page, as the text of its <article>."""
    return re.findall(r'<article class="card" data-slot="card".*?</article>', html, flags=re.S)


def one_card(html, name):
    found = [one for one in cards(html) if re.search(rf">\s*{re.escape(name)}\s*<", one)]
    assert len(found) == 1, (name, len(found))
    return found[0]


def notes_of(card):
    return re.findall(r'<p class="proof-note" data-slot="hand-note">([^<]*)</p>', card)


def source_links(card):
    return re.findall(r'<a class="source-link" data-slot="source" href="([^"]*)"', card)


def test_the_whole_bipolar_ii_page_shows_the_fluoxetine_note_with_its_own_label(page):
    card = one_card(page, "Fluoxetine")
    assert notes_of(card) == [COMBINATION]
    assert source_links(card) == [saved.COMBINATION_LABEL]


def test_the_whole_bipolar_ii_page_shows_the_lithium_citrate_note_with_its_own_label(page):
    card = one_card(page, "Lithium Citrate")
    assert notes_of(card) == [LITHIUM]
    assert source_links(card) == [LITHIUM_LABEL]


def test_the_two_notes_are_the_page_s_only_card_notes(page):
    assert sorted(re.findall(r'data-slot="hand-note">([^<]*)<', page)) == sorted([COMBINATION, LITHIUM])
