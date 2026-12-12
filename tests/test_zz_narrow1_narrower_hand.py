"""Ticket NARROW1. Approvals whose label names a narrower form go in the narrower box,
behind NARROWER_HAND_LIST_ENABLED, off unless set.

moonlight/narrower_hand.json is a hand list (append-only): one row per card, with
the medicine, the disease, the subtype in the label's own words, the DailyMed label,
the date it was read and a quote of 15 words or fewer.

With the switch off, the list is never read and every page is the one main draws.
With it on, a listed card leaves the main Approved list for the folded box
"Approved for a narrower disease", labelled with its subtype, and no longer counts
as approved for this disease (the Approved number drops).

The glaucoma page is drawn from tests/fixtures/narrow1/glaucoma.sqlite.xz, a cut of
the pinned Open Targets 26.12 copy (moonlight/ot_pin.json) holding glaucoma
(MONDO_0005041) and what its page reads. No network.
"""

import json
import lzma
import os
import pathlib
import re
import sqlite3
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_ot2_pinned_pages_26_12 as ot2  # noqa: E402

from moonlight import api, disease_page, engine, fetch, ot_copy, trials, version  # noqa: E402
from moonlight.engine import (NARROWER_HAND_SETTING, ApprovedMedicine, Tabs,  # noqa: E402
                              move_to_narrower, narrower_by_hand, narrower_hand_label)

pytestmark = helper.MARKS

ROOT = pathlib.Path(__file__).resolve().parent.parent
CUT = ROOT / "tests" / "fixtures" / "narrow1" / "glaucoma.sqlite.xz"
LIST = ROOT / "moonlight" / "narrower_hand.json"
GLAUCOMA = "MONDO_0005041"
SLUG = "glaucoma"
TIMOLOL = "CHEMBL499"
GLAUCOMA_ROWS = {"CHEMBL1051": "open-angle glaucoma",  # latanoprost
                 "CHEMBL1201237": "chronic open-angle glaucoma",  # levobunolol
                 "CHEMBL499": "open-angle glaucoma",  # timolol
                 "CHEMBL218490": "open-angle glaucoma"}  # dorzolamide
# Ticket CORR6 (MAIN 13, 12 Dec 2026). Box words MAIN 13 chose that are not the label's own words.
MAIN13_WORDED = {("CHEMBL701", "MONDO_0002545"),  # baclofen: "spasticity from spinal cord injury or disease"
                 ("CHEMBL41", "MONDO_0004985"),  # fluoxetine: the box must say "with olanzapine"
                 ("CHEMBL1628227", "MONDO_0004985"),  # doxepin: Shreshth's words, 12 Dec 2026
                 ("CHEMBL2105395", "EFO_1000096"),  # ospemifene: Shreshth's words, 12 Dec 2026
                 ("CHEMBL70927", "MONDO_0011382")}  # deferiprone: MAIN 13's words in ticket CORR7, 12 Dec 2026
VIEWS = ("", "?tab=approved&order=az", "?tab=trials")
COUNT_COLUMNS = ("approved_rows", "approved_main", "approved_red_main", "approved_narrower",
                 "approved_wider", "approved_red", "approved_no_regulator", "trials_tab", "level")


def _rows():
    return json.loads(LIST.read_text(encoding="utf-8"))


def _timolol_only():
    return [row for row in _rows() if (row["medicine_id"], row["disease_id"]) == (TIMOLOL, GLAUCOMA)]


def _card(card_id, name):
    return ApprovedMedicine(id=card_id, name=name, forms=((card_id, name),), clue=None, listed_sources=())


def _tabs(approved, narrower=()):
    return Tabs(approved=list(approved), being_studied=[], new_clues=[], left_out={},
                narrower=list(narrower))


# ---------------------------------------------------------------- the list and the switch

def test_the_switch_is_off_unless_it_is_set(monkeypatch):
    monkeypatch.delenv(NARROWER_HAND_SETTING, raising=False)
    assert NARROWER_HAND_SETTING == "NARROWER_HAND_LIST_ENABLED"
    assert engine.narrower_hand_on() is False
    for value in ("1", "true", "on", "yes"):
        monkeypatch.setenv(NARROWER_HAND_SETTING, value)
        assert engine.narrower_hand_on() is True
    monkeypatch.setenv(NARROWER_HAND_SETTING, "0")
    assert engine.narrower_hand_on() is False


def test_every_row_is_written_the_right_way():
    rows = _rows()
    assert rows, "narrower_hand.json is empty"
    # CORR6 (MAIN 13, 12 Dec 2026): a row may also carry who signed its box words and when, both or neither.
    assert {tuple(sorted(row)) for row in rows} <= {
        ("date", "disease_id", "medicine_id", "quote", "source", "subtype"),
        ("date", "disease_id", "medicine_id", "quote", "signed_by", "signed_on", "source", "subtype")}
    pairs = [(row["medicine_id"], row["disease_id"]) for row in rows]
    assert len(pairs) == len(set(pairs))
    for row in rows:
        assert row["source"].startswith("https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="), row
        assert 1 <= len(row["quote"].split()) <= 15, row
        # The subtype is the label's own words, so it sits in the quote (the quote may be in capitals).
        # Ticket CORR6: MAIN 13 wrote the box words for two rows itself; those two are skipped here.
        if (row["medicine_id"], row["disease_id"]) in MAIN13_WORDED:
            continue
        assert row["subtype"].casefold() in row["quote"].casefold(), row
    assert len(narrower_by_hand()) == len(rows)


@pytest.mark.parametrize("bad", [
    {"medicine_id": "CHEMBL_A", "disease_id": "D", "subtype": "x", "source": "https://dailymed.nlm.nih.gov/a",
     "date": "2026-12-11"},  # no quote
    {"medicine_id": "CHEMBL_A", "disease_id": "D", "subtype": "x", "source": "https://example.org/a",
     "date": "2026-12-11", "quote": "x"},  # not DailyMed
    {"medicine_id": "CHEMBL_A", "disease_id": "D", "subtype": "x", "source": "https://dailymed.nlm.nih.gov/a",
     "date": "2026-12-11", "quote": " ".join(["word"] * 16)},  # a quote over 15 words
    {"medicine_id": "CHEMBL_A", "disease_id": "D", "subtype": "x", "source": "https://dailymed.nlm.nih.gov/a",
     "date": "11 Dec", "quote": "x"},  # not a real date
])
def test_a_row_not_written_the_right_way_is_refused(monkeypatch, bad):
    monkeypatch.setattr(engine, "_read_narrower_hand", lambda: [bad])
    with pytest.raises(ValueError):
        narrower_by_hand()


def test_the_same_card_twice_is_refused(monkeypatch):
    row = _timolol_only()[0]
    monkeypatch.setattr(engine, "_read_narrower_hand", lambda: [row, dict(row)])
    with pytest.raises(ValueError):
        narrower_by_hand()


def test_switch_off_the_list_is_never_read_and_tabs_come_back_as_they_were(monkeypatch):
    monkeypatch.delenv(NARROWER_HAND_SETTING, raising=False)

    def never():
        raise AssertionError("narrower_hand.json was read with the switch off")
    monkeypatch.setattr(engine, "_read_narrower_hand", never)
    tabs = _tabs([_card(TIMOLOL, "TIMOLOL")])
    assert move_to_narrower(tabs, GLAUCOMA) is tabs


def test_switch_on_a_listed_card_moves_with_its_subtype_and_the_box_stays_a_to_z(monkeypatch):
    monkeypatch.setenv(NARROWER_HAND_SETTING, "1")
    monkeypatch.setattr(engine, "_read_narrower_hand", _timolol_only)
    child = ApprovedMedicine(id="CHEMBL_Z", name="ZETA", forms=(("CHEMBL_Z", "ZETA"),), clue=None, listed_sources=(),
                             label=engine.child_label(["open-angle glaucoma"]))
    tabs = _tabs([_card("CHEMBL_A", "ALPHA"), _card(TIMOLOL, "TIMOLOL")], [child])
    moved = move_to_narrower(tabs, GLAUCOMA)
    assert [card.id for card in moved.approved] == ["CHEMBL_A"]
    assert [card.id for card in moved.narrower] == [TIMOLOL, "CHEMBL_Z"]
    assert moved.narrower[0].label == narrower_hand_label("open-angle glaucoma")
    assert moved.narrower[1] is child
    # Another disease's page is not touched.
    assert move_to_narrower(tabs, "MONDO_0000001") is tabs


def test_the_label_names_the_subtype():
    assert narrower_hand_label("open-angle glaucoma") == (
        "The database lists it as approved for this disease, "
        "but its label names a narrower form: open-angle glaucoma.")


# ---------------------------------------------------------------- the glaucoma page

def _build(folder, setting, rows=None, as_main=False):
    """pages.sqlite for glaucoma. setting is the switch's value (None: not set).
    rows replaces the hand list. as_main: move_to_narrower does nothing, as on main."""
    import conftest
    cut = folder / "cut.sqlite"
    cut.write_bytes(lzma.decompress(CUT.read_bytes()))
    out = folder / "pages.sqlite"
    try:
        with pytest.MonkeyPatch.context() as mp:
            if setting is None:
                mp.delenv(NARROWER_HAND_SETTING, raising=False)
            else:
                mp.setenv(NARROWER_HAND_SETTING, setting)
            if rows is not None:
                mp.setattr(engine, "_read_narrower_hand", lambda: rows)
            if as_main:
                mp.setattr(api, "move_to_narrower", lambda tabs, disease_id: tabs)
            mp.setattr(fetch, "_post_json", fetch._post_json)
            mp.setattr(fetch, "_send", fetch._send)
            mp.setenv(ot_copy.FILE_ENV, str(cut))
            mp.setattr(conftest, "_years_on", True)
            helper.P4.build(cut, out, [(GLAUCOMA, SLUG)], workers=1, log=lambda line: None)
    finally:
        helper.P4.stop_app()
        ot_copy.forget()
        api.forget_answers()
    return cut, out


@pytest.fixture(scope="module")
def main_pages(tmp_path_factory):
    return _build(tmp_path_factory.mktemp("narrow1-main"), None, as_main=True)


@pytest.fixture(scope="module")
def off_pages(tmp_path_factory):
    return _build(tmp_path_factory.mktemp("narrow1-off"), None)


@pytest.fixture(scope="module")
def one_pages(tmp_path_factory):
    return _build(tmp_path_factory.mktemp("narrow1-one"), "1", rows=_timolol_only())


@pytest.fixture(scope="module")
def on_pages(tmp_path_factory):
    return _build(tmp_path_factory.mktemp("narrow1-on"), "1")


def _row(built):
    lite = sqlite3.connect(built[1])
    lite.row_factory = sqlite3.Row
    try:
        return dict(lite.execute("select * from page where id = ?", (GLAUCOMA,)).fetchone())
    finally:
        lite.close()


def _page(built, monkeypatch, view=""):
    cut, pages = built
    monkeypatch.delenv(NARROWER_HAND_SETTING, raising=False)
    monkeypatch.setenv(ot_copy.FILE_ENV, str(cut))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_send", helper.P4.refuse_http)
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(pages))
    monkeypatch.setattr(api, "_trials", trials.Trials.open())
    monkeypatch.setattr(api, "_today", lambda: ot2.TODAY)
    monkeypatch.setattr(version, "FINGERPRINT", helper.FIXED_FINGERPRINT)
    site = TestClient(api.app, follow_redirects=False)
    try:
        answer = site.get(f"/disease/{SLUG}{view}")
    finally:
        ot_copy.forget()
        api.forget_answers()
    assert answer.status_code == 200, view
    return answer.text


def _approved_number(html):
    found = re.search(r'id="tab-approved".*?<span class="tab-count" data-part="count">\((\d+)\)</span>', html)
    assert found, "no Approved number"
    return int(found.group(1))


def _box(html, box_id):
    at = html.index(f'id="{box_id}"')
    return html[at:html.index("</details>", at)]


def test_switch_off_the_glaucoma_page_is_byte_for_byte_the_one_main_draws(main_pages, off_pages, monkeypatch):
    main_row, off_row = _row(main_pages), _row(off_pages)
    assert off_row == main_row
    for view in VIEWS:
        assert _page(off_pages, monkeypatch, view) == _page(main_pages, monkeypatch, view), view


def test_switch_on_timolol_moves_into_the_narrower_box_and_the_approved_number_drops_by_one(
        off_pages, one_pages, monkeypatch):
    off_row, one_row = _row(off_pages), _row(one_pages)
    assert one_row["approved_main"] == off_row["approved_main"] - 1
    assert one_row["approved_narrower"] == off_row["approved_narrower"] + 1
    off_facts, one_facts = json.loads(off_row["facts"]), json.loads(one_row["facts"])
    assert TIMOLOL in [card["id"] for card in off_facts["approved"]]
    assert TIMOLOL not in [card["id"] for card in one_facts["approved"]]
    assert TIMOLOL in [card["id"] for card in one_facts["narrower"]]
    off_html, one_html = _page(off_pages, monkeypatch), _page(one_pages, monkeypatch)
    assert _approved_number(one_html) == _approved_number(off_html) - 1
    box = _box(one_html, "narrower-box")
    assert "Timolol" in box or "TIMOLOL" in box
    assert narrower_hand_label("open-angle glaucoma") in box
    assert narrower_hand_label("open-angle glaucoma") not in _box(off_html, "narrower-box")


def test_switch_on_every_glaucoma_row_moves_with_its_own_subtype(off_pages, on_pages):
    off_row, on_row = _row(off_pages), _row(on_pages)
    on_facts = json.loads(on_row["facts"])
    narrower = {card["id"]: card for card in on_facts["narrower"]}
    assert set(GLAUCOMA_ROWS) <= set(narrower)
    assert not set(GLAUCOMA_ROWS) & {card["id"] for card in on_facts["approved"]}
    for card_id, subtype in GLAUCOMA_ROWS.items():
        assert narrower_hand_label(subtype) in json.dumps(narrower[card_id], ensure_ascii=False), card_id
    assert on_row["approved_main"] == off_row["approved_main"] - len(GLAUCOMA_ROWS)
    assert on_row["approved_narrower"] == off_row["approved_narrower"] + len(GLAUCOMA_ROWS)
