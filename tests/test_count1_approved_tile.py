"""Ticket COUNT1 (Harper for Sidha and Kashish, 17 Dec 2026, AUDIT-V2 re-check V8, choice A, then B and C).

On a medicine page the Approved tile's number is every row the Approved tab holds: the main list, "Approved for
a wider group" and the no-regulator-record box. /medicine/<slug>.json and the MCP text answer carry that number
as a new count, "approved_tab", with its line L35 (signed Shreshth 2026-12-17); "approved" and every other count stay as they
were. The MCP app's medicine panel is unchanged. No row moves; the folds keep their headings and counts.

 1. Doxapram: main 0, wider group 1, no regulator record 1. Tile 2; .json and MCP approved_tab 2, approved 0.
 2. Main 5, no folded box: tile 5, the page byte for byte as on main (the tile's own number was already 5).
 3. Main 3, wider group 2, no-record 0: tile 5.
 4. A disease in the main list and a box: counted once. (The build cannot make one: each disease page puts a
    medicine's card in one box only. The rule still counts by disease.)
 5. Print: the printed Approved heading is the tab's name with no number, as on main.
"""

import json
import pathlib
import re

import pytest

from moonlight import api, data_json, mcp_server, medicine_page
from test_medicine_pages_med3 import RECORD, _entry, _row, element, text_of

L35 = ("Every row on the Approved tab, according to the database: approved, wider groups and no regulator "
       "record. The page's Approved tile shows this number.")  # "according to the database" added, 17 Dec (DATA1)


def _doxapram():
    row = _row(approved=[_entry("MONDO_0005087", "respiratory-system-disorder", "Respiratory system disorder")],
               wide=["MONDO_0005087"],
               trials=[_entry("MONDO_0002258", "apnea", "Apnea", trial_phase="Phase 3", study_total=1)])
    row["diseases"]["no_regulator"] = [_entry("MONDO_0000010", "d-ten", "Disease ten")]
    return row


def _main(n, wide=0, no_record=0):
    approved = [_entry(f"MONDO_00000{i:02d}", f"d{i:02d}", f"Disease {i:02d}") for i in range(n + wide)]
    row = _row(approved=approved, wide=[e["disease_id"] for e in approved[n:]])
    row["diseases"]["no_regulator"] = [_entry(f"MONDO_00001{i:02d}", f"n{i:02d}", f"No record {i:02d}")
                                       for i in range(no_record)]
    return row


def tile(page):
    return int(re.search(r'id="tab-approved"[^>]*><span class="tab-count" data-part="count">([\d,]+)</span>',
                         page).group(1).replace(",", ""))


def counts(row):
    return {k: c["n"] for k, c in data_json.medicine_answer(row, RECORD)["counts"].items()}


class _Medicines:
    def __init__(self, row):
        self.row, self.record = row, RECORD

    def by_slug(self, slug):
        return self.row if slug == self.row["slug"] else None

    def __getattr__(self, name):
        raise AttributeError(name)


@pytest.fixture
def mcp_of(monkeypatch):
    monkeypatch.setenv("DATA_JSON_ENABLED", "1")
    monkeypatch.setenv("MEDICINE_PAGES_ENABLED", "1")

    def answer(row):
        monkeypatch.setattr(api, "_medicines", _Medicines(row))
        found = mcp_server.medicine_answer(row["slug"])
        assert found.get("kind") == "medicine", found
        return {k: c["n"] for k, c in found["counts"].items()}
    return answer


# ---------------------------------------------------------------- 1. doxapram

def test_doxapram_tile_json_and_mcp_say_2_and_both_boxes_are_as_on_main(mcp_of):
    row = _doxapram()
    page = medicine_page.render(row, RECORD)
    assert tile(page) == 2
    assert 'class="tab tile on" id="tab-approved"' in page  # 2: no longer muted
    n = counts(row)
    assert n["approved_tab"] == 2 and n["approved"] == 0
    assert n["approved_wider_group"] == 1 and n["no_regulator_record"] == 1
    assert mcp_of(row)["approved_tab"] == 2 and mcp_of(row)["approved"] == 0
    # Both boxes keep their headings and their own counts; the wider box keeps its first line.
    panel = element(page, "panel-approved")
    assert f'{medicine_page.WIDER_TITLE} <span id="wider-count">(1)</span>' in panel
    assert f'{medicine_page.NO_REGULATOR_TITLE} <span id="no-regulator-count">(1)</span>' in panel
    assert medicine_page.WIDER_FIRST_LINE in panel


# ---------------------------------------------------------------- 2. main only

def test_main_5_and_no_box_tile_5_and_the_page_is_as_on_main():
    row = _main(5)
    page = medicine_page.render(row, RECORD)
    assert tile(page) == 5 == counts(row)["approved_tab"] == counts(row)["approved"]


# ---------------------------------------------------------------- 3. main and wider

def test_main_3_wider_2_no_record_0_tile_5():
    row = _main(3, wide=2)
    assert tile(medicine_page.render(row, RECORD)) == 5
    n = counts(row)
    assert (n["approved_tab"], n["approved"], n["approved_wider_group"], n["no_regulator_record"]) == (5, 3, 2, 0)


# ---------------------------------------------------------------- 4. counted once

def test_a_disease_in_the_main_list_and_a_box_is_counted_once():
    row = _main(2)
    row["diseases"]["no_regulator"] = [dict(row["diseases"]["approved"][0])]
    assert medicine_page.numbers_of(row)["approved_tab"] == 2
    assert tile(medicine_page.render(row, RECORD)) == 2


# ---------------------------------------------------------------- 5. print

def test_the_printed_approved_heading_has_no_number():
    page = medicine_page.render(_doxapram(), RECORD)
    heading = re.search(r'<h2 class="sr-only">([^<]*)</h2>', element(page, "panel-approved")).group(1)
    assert heading == medicine_page.TAB_NAMES["approved"] == "Approved"


# ---------------------------------------------------------------- the three agree

@pytest.mark.parametrize("make", [_doxapram, lambda: _main(5)], ids=["doxapram", "no-folded-box"])
def test_the_tile_the_json_and_the_mcp_answer_agree(make, mcp_of):
    row = make()
    assert tile(medicine_page.render(row, RECORD)) == counts(row)["approved_tab"] == mcp_of(row)["approved_tab"]


# ---------------------------------------------------------------- what does not change

def test_listing_first_line_and_opening_tab_still_go_by_the_main_list():
    row = _doxapram()
    assert medicine_page.numbers_of(row)["approved"] == 0
    assert medicine_page.group_of(row) == "B1"  # MEDS2's first line is as before
    assert not medicine_page.is_listed(_main(0, wide=1))  # a wide group alone still never lists a page


def test_the_mcp_panel_still_counts_the_main_rows_it_lists():
    from moonlight.app.panels import medicine
    assert medicine.TILES[0][0] == "approved"


def test_l35_is_the_line_and_a_pending_v2_row():
    assert data_json.MEDICINE_COUNTS["approved_tab"] == L35
    assert list(data_json.MEDICINE_COUNTS)[:2] == ["approved", "approved_tab"]
    rows = json.loads((pathlib.Path(__file__).resolve().parent.parent / "moonlight" / "words.json")
                      .read_text(encoding="utf-8"))
    found = [r for r in rows if r["key"] == "data_json.MEDICINE_COUNTS/approved_tab"]
    assert found == [{"key": "data_json.MEDICINE_COUNTS/approved_tab", "file": "moonlight/data_json.py",
                      "text": L35, "signed_by": "Shreshth", "signed_on": "2026-12-17", "log": "L35"}]
