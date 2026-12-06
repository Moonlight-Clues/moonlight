"""Ticket OT2 (MAIN 9, 6 Dec: hand lists follow their disease, a safety ruling).

The hand-list files are not edited. When they are read, an entry keyed by a disease id 26.12 retired
applies to that id's successor (moonlight/moved_addresses.json). An entry whose id is now a
measurement, or was retired with no successor, applies nowhere. This covers confirmed.json,
corrections.json, trials_hidden.json and trial_link_drops.json. No network.
"""

import importlib.util
import json
import pathlib

import pytest

from moonlight import api, engine, hand_list_moves

ROOT = pathlib.Path(__file__).resolve().parent.parent
HERE = ROOT / "moonlight"
TAFAMIDIS, OLD_HATTR, NEW_HATTR = "CHEMBL2103837", "EFO_0700065", "MONDO_0007100"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ------------------------------------------------------------------ the rule

def test_a_merged_id_reads_as_its_successor():
    assert hand_list_moves.disease_for_hand_lists(OLD_HATTR) == NEW_HATTR
    assert hand_list_moves.disease_for_hand_lists("HP_0002381") == "MONDO_0000598"  # aphasia


def test_a_measurement_or_an_id_with_no_successor_applies_nowhere():
    assert hand_list_moves.disease_for_hand_lists("EFO_0803536") is None   # now a measurement
    assert hand_list_moves.disease_for_hand_lists("HP_0007476") is None    # no successor


def test_any_other_id_is_itself():
    assert hand_list_moves.disease_for_hand_lists("MONDO_0005301") == "MONDO_0005301"
    assert hand_list_moves.disease_for_hand_lists("not-an-id-at-all") == "not-an-id-at-all"


def test_the_hand_list_files_are_not_edited():
    """The ruling: entries keep their old ids in the files; only reading moves them."""
    confirmed = json.loads((HERE / "confirmed.json").read_text(encoding="utf-8"))
    assert any(e.get("id") == "C-296" and e["disease_id"] == OLD_HATTR for e in confirmed)
    drops = json.loads((HERE / "trial_link_drops.json").read_text(encoding="utf-8"))
    assert any(e.get("id") == "L-479" and e["disease_id"] == "HP_0002381" for e in drops)


# ------------------------------------------------------------------ confirmed.json (C-296)

def test_c_296_tafamidis_is_confirmed_on_its_successor_and_not_on_the_old_id():
    labels = engine.confirmed_by_label()
    assert (TAFAMIDIS, NEW_HATTR) in labels
    assert (TAFAMIDIS, OLD_HATTR) not in labels


def test_c_296_marks_a_main_approved_tafamidis_card_on_the_successor_page_as_confirmed():
    card = engine.ApprovedMedicine(id=TAFAMIDIS, name="Tafamidis", forms=("Tafamidis",), clue=None,
                                   listed_sources=())
    marked = engine.confirm_by_label([card], NEW_HATTR)
    assert marked[0].confirmed_from_label and marked[0].confirmed_from_label.startswith("https://dailymed")


# ------------------------------------------------------------------ corrections.json (C-195)

def test_c_195_on_the_measurement_applies_nowhere():
    notes = engine._corrections_with_notes()
    assert ("CHEMBL1447", "EFO_0803536") not in notes
    assert ("CHEMBL1447", "MONDO_0005301") not in notes  # a measurement's entry does not follow its address


def test_a_correction_on_a_merged_id_follows_it(monkeypatch):
    entry = {"medicine_id": "CHEMBL9", "disease_id": OLD_HATTR, "date": "2026-12-06",
             "note": engine.CORRECTION_NOTES[0]}
    monkeypatch.setattr(engine, "_read_corrections", lambda: [entry])
    assert set(engine._corrections_with_notes()) == {("CHEMBL9", NEW_HATTR)}


# ------------------------------------------------------------------ trials_hidden.json

def test_a_hidden_trial_on_a_merged_id_is_hidden_on_the_successor_page(tmp_path):
    hidden = tmp_path / "trials_hidden.json"
    hidden.write_text(json.dumps([
        {"disease_id": OLD_HATTR, "nct_id": "NCT00000001", "source": "test"},
        {"disease_id": "EFO_0803536", "nct_id": "NCT00000002", "source": "test"}]), encoding="utf-8")
    found = api.read_hidden_trials(hidden)
    assert "NCT00000001" in found[NEW_HATTR]
    assert OLD_HATTR not in found
    assert not any("NCT00000002" in ncts for ncts in found.values())  # the measurement's entry applies nowhere


def test_the_real_hidden_list_has_no_entry_left_on_a_moved_id():
    found = api.read_hidden_trials()
    assert not set(found) & {"EFO_0803536", OLD_HATTR}


# ------------------------------------------------------------------ trial_link_drops.json

def test_every_link_drop_on_a_merged_id_drops_the_link_on_the_successor():
    t2 = _load("build_trials")
    drops = t2.drops_for_this_release(t2.read_link_drops())
    keys = {(d["disease_id"], d["nct_id"]) for d in drops}
    on_moved = {"L-206": ("MONDO_0004842", "NCT05413096"), "L-321": ("MONDO_0020076", "NCT00588666"),
                "L-453": ("MONDO_0005972", "NCT06699433"), "L-479": ("MONDO_0000598", "NCT06140940"),
                "L-554": ("MONDO_0006873", "NCT07125196"), "L-555": ("MONDO_0006873", "NCT07702916")}
    for entry_id, pair in on_moved.items():
        assert pair in keys, entry_id
    assert not any(d["disease_id"] in ("HP_0002381", "EFO_1001904", "EFO_0004251", "EFO_1001474", "EFO_0008572")
                   for d in drops)


# ------------------------------------------------------------------ the list for Kashish

def test_the_report_lists_every_entry_on_a_moved_id_and_whether_it_applies():
    rows = hand_list_moves.report()
    by_entry = {(r["list"], r["entry"]): r for r in rows}
    assert by_entry[("confirmed.json", "C-296")]["successor"] == NEW_HATTR
    assert by_entry[("confirmed.json", "C-296")]["applied"] is True
    assert by_entry[("corrections.json", "C-195")]["applied"] is False
    assert by_entry[("trial_link_drops.json", "L-479")]["successor"] == "MONDO_0000598"
    hidden = [r for r in rows if r["list"] == "trials_hidden.json"]
    assert len(hidden) == 3 and not any(r["applied"] for r in hidden)  # all three on EFO_0803536
    assert len(rows) == 1 + 1 + 3 + 6
