"""Ticket CORR8b (MAIN 13). Twenty-three unsigned hand-list rows from CORR8 proposal.csv.

15 combination card notes (card_notes.json), like COMBO1/COMBO2's five-field rows, naming
the product and the ingredient that carries the approval. 2 diagnostic card notes on asthma
(NEW words, UNSIGNED). 5 move-to-narrower rows (narrower_hand.json, CORR4/NARROW1 shape).
1 move-to-wider row (wider_labels.json, ticket 2.63 shape). No C-numbers. No signed_by.
Eight "Read label first" and seven "Your call" rows wait for MAIN 13 in the same PR later.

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
THE_DAY = "2026-12-13"
SET = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
HOME_PATHS = ("web/", "moonlight/home_page.py", "moonlight/site_chrome.py")

# (medicine_id, disease_id, source, note): fifteen combination card notes.
COMBINATION = (
    ("CHEMBL1503", "MONDO_0005578", SET + "baa47781-7151-4c75-a9a2-d2eac0a7d55e",
     "This approval is for VIMOVO. Naproxen carries the arthritis approval."),
    ("CHEMBL139", "MONDO_0005412", SET + "1cdede45-4e2b-490a-bd22-eca5315af316",
     "This approval is for ARTHROTEC. Misoprostol protects the stomach; diclofenac treats arthritis."),
    ("CHEMBL1491", "MONDO_0005439", SET + "909fad96-a941-443a-a39f-4f93607410fb",
     "This approval is for Caduet. Atorvastatin carries the cholesterol approval."),
    ("CHEMBL25", "HP_0003394", SET + "03cdc2f8-78d1-11dc-8314-0800200c9a66",
     "This approval is for Soma Compound. Carisoprodol carries the muscle-relaxant approval."),
    ("CHEMBL154", "MONDO_0004247", SET + "baa47781-7151-4c75-a9a2-d2eac0a7d55e",
     "This approval is for VIMOVO. Naproxen does not treat ulcers."),
    ("CHEMBL1503", "MONDO_0003937", SET + "baa47781-7151-4c75-a9a2-d2eac0a7d55e",
     "This approval is for VIMOVO. Naproxen carries the arthritis approval."),
    ("CHEMBL24", "MONDO_0005098", SET + "4c7b43e9-d6f1-45e6-5699-5f5f2d075449",
     "This approval is for TENORETIC. The label is for hypertension, not stroke."),
    ("CHEMBL1684", "MONDO_0005098", SET + "d2d226ea-1624-47ee-82bf-e9660b75029f",
     "This approval is for a blood-pressure combination. The label is for hypertension, not stroke."),
    ("CHEMBL1055", "MONDO_0005098", SET + "4c7b43e9-d6f1-45e6-5699-5f5f2d075449",
     "This approval is for TENORETIC. The label is for hypertension, not stroke."),
    ("CHEMBL435", "MONDO_0005098", SET + "0d3a966f-f937-05a8-a90f-5aa52ebbd613",
     "This approval is for ZESTORETIC. The label is for hypertension, not stroke."),
    ("CHEMBL1237", "MONDO_0005098", SET + "0d3a966f-f937-05a8-a90f-5aa52ebbd613",
     "This approval is for ZESTORETIC. The label is for hypertension, not stroke."),
    ("CHEMBL521606", "MONDO_0005098", SET + "d2d226ea-1624-47ee-82bf-e9660b75029f",
     "This approval is for a blood-pressure combination. The label is for hypertension, not stroke."),
    ("CHEMBL1215", "EFO_0010072", SET + "1f172d58-4050-424b-9743-130d8e618fe8",
     "This approval is for a cold-and-pain combination. Phenylephrine is the decongestant."),
    ("CHEMBL1684", "MONDO_0011057", SET + "d2d226ea-1624-47ee-82bf-e9660b75029f",
     "This approval is for a blood-pressure combination. The label is for hypertension, not stroke."),
    ("CHEMBL139", "MONDO_0004247", SET + "1cdede45-4e2b-490a-bd22-eca5315af316",
     "This approval is for ARTHROTEC. Misoprostol protects the stomach; diclofenac treats arthritis."),
)

# (medicine_id, disease_id, source, note): two diagnostic card notes, UNSIGNED wording.
DIAGNOSTIC_NOTES = (
    ("CHEMBL689", "MONDO_0004979", SET + "5387a4fb-b894-4cba-88a3-a947217d34da",
     "This approval is for a diagnostic test: mannitol bronchial challenge, not asthma treatment."),
    ("CHEMBL978", "MONDO_0004979", SET + "e8983096-65e6-41f2-8b6f-bbf0a7227307",
     "This approval is for a diagnostic test: methacholine challenge, not asthma treatment."),
)

CARD_NOTE_ROWS = COMBINATION + DIAGNOSTIC_NOTES

# (medicine_id, disease_id, subtype, source, quote): five narrower rows, no signed_by.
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
    ("CHEMBL1201632", "HP_0001873", "Type 1 or Type 3 Gaucher disease",
     SET + "df60f030-866b-4374-a31f-8ae3f6b45c38", "Type 1 or Type 3 Gaucher disease"),
)

# (medicine_id, disease_id, group, label): one wider row.
WIDER = (
    ("CHEMBL53463", "MONDO_0016982", "soft tissue sarcoma",
     SET + "1c153e9e-4cf2-4ac7-9cf9-16f9b48d7dce"),
)

ALL_PAIRS = tuple((medicine, disease) for medicine, disease, *_rest in CARD_NOTE_ROWS) + tuple(
    (medicine, disease) for medicine, disease, *_rest in NARROWER) + tuple(
    (medicine, disease) for medicine, disease, *_rest in WIDER)

LISTS_TOUCHED = frozenset({"card_notes", "narrower_hand", "wider_labels"})
ALLOWED_DIFF = frozenset({
    "moonlight/card_notes.json",
    "moonlight/narrower_hand.json",
    "moonlight/wider_labels.json",
    "moonlight/names.json",
    "fixtures/hand_lists_snapshot.json",
    "tests/test_zz_corr8b_unsigned_rows.py",
    "tests/test_zz_combo2_combination_notes.py",
    "tests/test_zz_corr5_wrong_and_narrower.py",
    "tests/test_zz_corr7_kit_rows.py",
})


def _rows(name):
    return json.loads((MOON / f"{name}.json").read_text(encoding="utf-8"))


def _card_notes_tail():
    return _rows("card_notes")[-len(CARD_NOTE_ROWS):]


def test_every_corr8b_pair_appears_once_and_only_these_lists_grew():
    assert len(ALL_PAIRS) == 23
    assert len(set(ALL_PAIRS)) == 23
    for pair in ALL_PAIRS:
        hits = sum(1 for name in LISTS_TOUCHED
                   for entry in hand_list_entries(name)
                   if (entry["medicine_id"], entry["disease_id"]) == pair)
        assert hits == 1, pair


def test_fifteen_combination_and_two_diagnostic_card_notes_are_appended_unsigned():
    tail = _card_notes_tail()
    assert len(tail) == 17
    assert [(row["medicine_id"], row["disease_id"], row["source"], row["note"]) for row in tail] == list(
        CARD_NOTE_ROWS)
    for row in tail:
        assert row["date"] == THE_DAY
        assert set(row) == {"medicine_id", "disease_id", "date", "source", "note"}
        assert "signed_by" not in row


def test_combo_notes_name_a_product_and_start_like_lbl1():
    for _medicine, _disease, _source, note in COMBINATION:
        assert note.startswith("This approval is for ")
        assert note.endswith(".")


def test_five_narrower_rows_are_unsigned_and_read_back():
    for medicine, disease, subtype, source, quote in NARROWER:
        hit = [entry for entry in narrower_by_hand()
               if (entry.medicine_id, entry.disease_id) == (medicine, disease)]
        assert len(hit) == 1
    rows = own_in_order("narrower_hand", [(m, d) for m, d, *_ in NARROWER])
    for row, (_m, _d, subtype, source, quote) in zip(rows, NARROWER):
        assert set(row.keys()) == {"medicine_id", "disease_id", "subtype", "source", "date", "quote"}
        assert row["date"] == THE_DAY
        assert row["subtype"] == subtype
        assert row["source"] == source
        assert row["quote"] == quote
        assert "signed_by" not in row


def test_the_wider_row_is_unsigned():
    rows = own_in_order("wider_labels", [(WIDER[0][0], WIDER[0][1])])
    assert len(rows) == 1
    row = rows[0]
    medicine, disease, group, label = WIDER[0]
    assert row == {
        "medicine_id": medicine,
        "disease_id": disease,
        "group": group,
        "date": THE_DAY,
        "label": label,
    }
    entry = [one for one in wider_labels_by_hand() if (one.medicine_id, one.disease_id) == (medicine, disease)]
    assert len(entry) == 1 and entry[0].group == group


def test_no_other_hand_list_file_changed():
    diff = subprocess.run(
        ["git", "diff", "origin/main", "--name-only", "moonlight/", "fixtures/hand_lists_snapshot.json"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout.splitlines()
    assert set(diff) <= ALLOWED_DIFF


def test_the_snapshot_matches_the_file_identities_in_order():
    pinned = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    for name in LISTS_TOUCHED:
        now = [tuple(entry[field] for field in IDENTITY[name]) for entry in hand_list_entries(name)]
        assert now == [tuple(entry[field] for field in IDENTITY[name]) for entry in pinned[name]]


def test_the_homepage_is_untouched():
    diff = subprocess.run(
        ["git", "diff", "origin/main", "--", *HOME_PATHS],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout
    assert diff == ""