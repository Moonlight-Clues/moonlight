"""Ticket CORR3. /corrections and each page's "Hand corrections on this page: n" count two more hand lists:
source_overrides.json (Source record link changed) and card_notes.json (Note added to the card).

A row shows its date, disease, medicine and the new link. A card-note row also shows the note. The internal
"note" and "evidence_file" of source_overrides.json are never shown. Neither list has permanent ids, so
no row says "Correction C-...". The two headings are UNSIGNED, on Kashish's sheet.

Named to sort last. Made-up lists, saved fixtures; no network.
"""

import importlib.util
import json
import pathlib
from unittest.mock import patch

import pytest

from moonlight import corrections_page

ROOT = pathlib.Path(__file__).resolve().parent.parent
NEW_LINK = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00000000-0000-4000-8000-00000000000b"
NOTE_LINK = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=00000000-0000-4000-8000-00000000000c"
INTERNAL = "Dead link swapped for the same product's current label, INTERNAL-WORDS."
CARD_NOTE = "This label covers two salts, CARD-NOTE-WORDS."
NAMES = {"CHEMBL9990001": "MADEUPINE", "CHEMBL9990002": "OTHERINE", "MONDO_9990001": "made-up disease"}
LISTS = {
    "source_overrides": [{"medicine_id": "CHEMBL9990001", "disease_id": "MONDO_9990001", "url": NEW_LINK,
                          "date": "2026-12-05", "note": INTERNAL, "evidence_file": "corr3_secret_file.md"}],
    "card_notes": [{"medicine_id": "CHEMBL9990002", "disease_id": "*", "date": "2026-12-09",
                    "source": NOTE_LINK, "note": CARD_NOTE}],
}


@pytest.fixture
def lists():
    data = json.loads(json.dumps(LISTS))

    def read(name):
        return NAMES if name == "names" else data.get(name)

    with patch.object(corrections_page, "_read", side_effect=read):
        yield data


def test_the_two_headings_are_the_drafted_words():
    assert corrections_page.SOURCE_CHANGED_LINE == "Source record link changed"
    assert corrections_page.NOTE_ADDED_LINE == "Note added to the card"


def test_a_source_override_row_shows_date_disease_medicine_and_the_new_link(lists):
    row, = [r for r in corrections_page.rows() if r.medicine == "Madeupine"]
    assert (row.date, row.disease, row.source) == ("2026-12-05", "made-up disease", NEW_LINK)
    assert row.lines == ("Source record link changed",)
    assert row.correction_id is None and row.report is None


def test_a_card_note_row_shows_its_note_and_is_for_every_page(lists):
    row, = [r for r in corrections_page.rows() if r.medicine == "Otherine"]
    assert (row.date, row.disease, row.source) == ("2026-12-09", "All pages", NOTE_LINK)
    assert row.lines == ("Note added to the card", CARD_NOTE)


def test_the_internal_note_and_evidence_file_are_never_shown(lists):
    page = corrections_page.page_html()
    assert INTERNAL not in page and "INTERNAL-WORDS" not in page and "corr3_secret_file" not in page
    assert CARD_NOTE in page and "Source record link changed" in page and "Note added to the card" in page
    assert NEW_LINK in page and NOTE_LINK in page
    for row in corrections_page.rows():
        assert INTERNAL not in row.shows and "corr3_secret_file" not in repr(row)


def test_no_id_is_shown_for_a_row_without_a_name(lists):
    lists["source_overrides"][0]["medicine_id"] = "CHEMBL9990003"
    with pytest.raises(ValueError, match="CHEMBL9990003"):
        corrections_page.rows()


def test_a_row_without_an_https_link_stops_the_build(lists):
    lists["source_overrides"][0]["url"] = "http://example.org/x"
    with pytest.raises(ValueError, match="no https link"):
        corrections_page.rows()
    lists["source_overrides"][0]["url"] = NEW_LINK
    del lists["card_notes"][0]["source"]
    with pytest.raises(ValueError, match="no https link"):
        corrections_page.rows()


def test_the_real_lists_are_all_on_the_page_and_name_every_id():
    real = {n: json.loads((ROOT / "moonlight" / f"{n}.json").read_text(encoding="utf-8"))
            for n in ("source_overrides", "card_notes")}
    shown = corrections_page.rows()
    for name, link in (("source_overrides", "url"), ("card_notes", "source")):
        for entry in real[name]:
            assert any(r.date == entry["date"] and r.source == entry[link] for r in shown), (name, entry)
    page = corrections_page.page_html()
    for entry in real["source_overrides"]:
        assert entry["note"] not in page and entry["evidence_file"] not in page
    for entry in real["card_notes"]:
        assert entry["note"] in page


def _script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_names_are_built_from_the_two_lists_too():
    assert {"source_overrides.json", "card_notes.json"} <= set(_script("build_names").ROOT_LISTS)


def test_a_disease_pages_count_adds_both_lists(tmp_path):
    pages = _script("build_pages")
    files = {"corrections": [{"disease_id": "MONDO_1", "medicine_id": "CHEMBL1"}],
             "source_overrides": [{"disease_id": "MONDO_1", "medicine_id": "CHEMBL2"},
                                  {"disease_id": "MONDO_2", "medicine_id": "CHEMBL2"}],
             "card_notes": [{"disease_id": "MONDO_1", "medicine_id": "CHEMBL3"},
                            {"disease_id": "*", "medicine_id": "CHEMBL4"}],
             "label_lines": []}  # ticket SAFE8: a fourth list is counted
    with patch.object(pages, "_read_list", side_effect=files.__getitem__):
        counts = pages._corrections_by_disease()
        assert counts == {"MONDO_1": 3, "MONDO_2": 1}
        # a note for every page counts on a page where that medicine's card is, and only there
        assert pages._corrections_here("MONDO_1", {"approved": [{"id": "CHEMBL4"}]}, counts) == 4
        assert pages._corrections_here("MONDO_1", {"approved": [{"id": "CHEMBL9"}]}, counts) == 3
        assert pages._corrections_here("MONDO_2", {"narrower": [{"id": "CHEMBL4"}]}, counts) == 2


def test_a_medicine_pages_count_adds_both_lists():
    medicines = _script("build_medicines")
    held = [{"medicine_id": "CHEMBL1"}, {"medicine_id": "CHEMBL2"}]
    files = {"corrections": [held[0]], "source_overrides": [held[0], held[1]],
             "card_notes": [{"medicine_id": "CHEMBL1", "disease_id": "*"}],
             "label_lines": []}  # ticket SAFE8: a fourth list is counted
    with patch.object(medicines, "_read_list", side_effect=files.__getitem__):
        every = medicines._hand_corrections()
    assert sum(1 for c in every if c["medicine_id"] == "CHEMBL1") == 3
    assert sum(1 for c in every if c["medicine_id"] == "CHEMBL2") == 1
