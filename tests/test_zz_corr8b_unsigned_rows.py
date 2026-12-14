"""Ticket CORR8b (MAIN 13, Shreshth 14 Dec). Seven hand-list rows plus C-590.

2 diagnostic card notes on asthma (signed Shreshth 2026-12-14). 4 narrower_hand rows
(cromolyn on atopic conjunctivitis; 3 myocarditis steroids, unsigned). 1 wider_labels row.
Imiglucerase on thrombocytopenia is C-590 (red box). C-581..C-589 reserved for CORR8c.

No network. Homepage untouched.
"""

import json
import pathlib
import subprocess

import pytest

from hand_ids import IDENTITY, hand_list_entries, own_in_order
from moonlight.engine import narrower_by_hand, wider_labels_by_hand

pytestmark = [pytest.mark.card_notes, pytest.mark.wider_labels]

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOON = ROOT / "moonlight"
SNAPSHOT = ROOT / "fixtures" / "hand_lists_snapshot.json"
CARD_DAY = "2026-12-14"
NARROWER_DAY = "2026-12-13"
WIDER_DAY = "2026-12-13"
CORRECTION_DAY = "2026-12-14"
SET = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
HOME_PATHS = ("web/", "moonlight/home_page.py", "moonlight/site_chrome.py")
WRONG_DISEASE = "This looks like a mistake in the database. The official label is for a different disease."

DIAGNOSTIC_NOTES = (
    ("CHEMBL689", "MONDO_0004979", SET + "5387a4fb-b894-4cba-88a3-a947217d34da",
     "This approval is for a diagnostic test: mannitol bronchial challenge, not asthma treatment."),
    ("CHEMBL978", "MONDO_0004979", SET + "e8983096-65e6-41f2-8b6f-bbf0a7227307",
     "This approval is for a diagnostic test: methacholine challenge, not asthma treatment."),
)

NARROWER = (
    ("CHEMBL428880", "MONDO_0005642",
     "vernal keratoconjunctivitis, vernal conjunctivitis, and vernal keratitis",
     SET + "9616c0b9-c22a-4b0a-b379-376fa51beb05",
     "vernal keratoconjunctivitis, vernal conjunctivitis, and vernal keratitis"),
    ("CHEMBL384467", "MONDO_0004496", "acute rheumatic carditis",
     SET + "320747b3-5cf1-4e0c-b670-c6a9e72a8845", "acute rheumatic carditis"),
    ("CHEMBL131", "MONDO_0004496", "acute rheumatic carditis",
     SET + "863ad743-eec0-46f0-beba-c1556384c636", "acute rheumatic carditis"),
    ("CHEMBL635", "MONDO_0004496", "acute rheumatic carditis",
     SET + "0016c77a-64fa-45a1-8721-4fd3a826a885", "acute rheumatic carditis"),
)

WIDER = (
    ("CHEMBL53463", "MONDO_0016982", "soft tissue sarcoma",
     SET + "1c153e9e-4cf2-4ac7-9cf9-16f9b48d7dce"),
)

CORRECTION_590 = (
    "C-590", "CHEMBL1201632", "HP_0001873",
    SET + "df60f030-866b-4374-a31f-8ae3f6b45c38",
)

HAND_LIST_PAIRS = (
    tuple((medicine, disease) for medicine, disease, *_ in DIAGNOSTIC_NOTES)
    + tuple((medicine, disease) for medicine, disease, *_ in NARROWER)
    + tuple((medicine, disease) for medicine, disease, *_ in WIDER)
)

LISTS_TOUCHED = frozenset({"card_notes", "narrower_hand", "wider_labels", "corrections"})
ALLOWED_DIFF = frozenset({
    "moonlight/api.py",  # ticket FIXLIVE1 (MAIN 13, 14 Dec)
    "moonlight/trials_page.py",  # ticket FIXLIVE1 (MAIN 13, 14 Dec)
    "moonlight/card_notes.json",
    "moonlight/narrower_hand.json",
    "moonlight/wider_labels.json",
    "moonlight/names.json",
    "moonlight/corrections.json",
    "fixtures/hand_lists_snapshot.json",
    "tests/test_zz_corr8b_unsigned_rows.py",
    "tests/test_zz_combo2_combination_notes.py",
    "tests/test_zz_corr5_wrong_and_narrower.py",
    "tests/test_zz_corr7_kit_rows.py",
    "tests/test_night_view_nv1.py",
    "tests/shape3/off_before.json",
})


def _rows(name):
    return json.loads((MOON / f"{name}.json").read_text(encoding="utf-8"))


def test_seven_hand_list_pairs_and_c590_appear_once():
    assert len(HAND_LIST_PAIRS) == 7
    assert len(set(HAND_LIST_PAIRS)) == 7
    for pair in HAND_LIST_PAIRS:
        hits = sum(1 for name in ("card_notes", "narrower_hand", "wider_labels")
                   for entry in hand_list_entries(name)
                   if (entry["medicine_id"], entry["disease_id"]) == pair)
        assert hits == 1, pair
    cid, medicine, disease, _label = CORRECTION_590
    hits = [row for row in _rows("corrections")
            if row["id"] == cid and row["medicine_id"] == medicine and row["disease_id"] == disease]
    assert len(hits) == 1


def test_two_signed_diagnostic_card_notes_are_appended():
    tail = _rows("card_notes")[-2:]
    assert [(row["medicine_id"], row["disease_id"], row["source"], row["note"]) for row in tail] == list(
        DIAGNOSTIC_NOTES)
    for row in tail:
        assert row["date"] == CARD_DAY
        assert set(row) == {"medicine_id", "disease_id", "date", "source", "note"}


def test_four_narrower_rows_are_unsigned_and_read_back():
    rows = own_in_order("narrower_hand", [(m, d) for m, d, *_ in NARROWER])
    for row, (_m, _d, subtype, source, quote) in zip(rows, NARROWER):
        assert set(row.keys()) == {"medicine_id", "disease_id", "subtype", "source", "date", "quote"}
        assert row["date"] == NARROWER_DAY
        assert row["subtype"] == subtype
        assert row["source"] == source
        assert row["quote"] == quote
        assert "signed_by" not in row
    assert len([e for e in narrower_by_hand()
                if (e.medicine_id, e.disease_id) in {(m, d) for m, d, *_ in NARROWER}]) == 4


def test_the_wider_row_is_unsigned():
    rows = own_in_order("wider_labels", [(WIDER[0][0], WIDER[0][1])])
    medicine, disease, group, label = WIDER[0]
    assert rows[0] == {
        "medicine_id": medicine,
        "disease_id": disease,
        "group": group,
        "date": WIDER_DAY,
        "label": label,
    }
    entry = [one for one in wider_labels_by_hand() if (one.medicine_id, one.disease_id) == (medicine, disease)]
    assert len(entry) == 1 and entry[0].group == group


def test_imiglucerase_on_thrombocytopenia_is_c590_red_box():
    cid, medicine, disease, label = CORRECTION_590
    row = [one for one in _rows("corrections") if one["id"] == cid][0]
    assert row == {
        "id": cid,
        "medicine_id": medicine,
        "disease_id": disease,
        "date": CORRECTION_DAY,
        "note": WRONG_DISEASE,
        "label": label,
    }


def test_imiglucerase_is_not_on_the_narrower_list():
    assert not [one for one in narrower_by_hand()
                if (one.medicine_id, one.disease_id) == ("CHEMBL1201632", "HP_0001873")]


def test_no_extra_moonlight_files_changed_against_merge_base():
    base = subprocess.run(
        ["git", "merge-base", "origin/main", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout.strip()
    diff = subprocess.run(
        ["git", "diff", base, "--name-only", "moonlight/", "fixtures/hand_lists_snapshot.json"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout.splitlines()
    assert set(diff) <= ALLOWED_DIFF


def test_the_snapshot_matches_the_file_identities_in_order():
    pinned = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    for name in LISTS_TOUCHED:
        now = [tuple(entry[field] for field in IDENTITY[name]) for entry in hand_list_entries(name)]
        assert now == [tuple(entry[field] for field in IDENTITY[name]) for entry in pinned[name]]


def test_the_homepage_is_untouched():
    base = subprocess.run(
        ["git", "merge-base", "origin/main", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout.strip()
    diff = subprocess.run(
        ["git", "diff", base, "--", *HOME_PATHS],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout
    assert diff == ""