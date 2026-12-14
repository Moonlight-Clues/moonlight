"""Ticket CORR1. Nine hand-list rows, each checked against the label it cites.

Four corrections use the sentence already on the corrections list: the official
label is for a different disease. Five confirmed rows point at a label that
names the disease, so a card that had no regulator record can show that label.
No new public sentence. No network. The ids are the next free ones on 10 Dec 2026
(C-378 through C-386).
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
CORRECTIONS = ROOT / "moonlight" / "corrections.json"
CONFIRMED = ROOT / "moonlight" / "confirmed.json"
NAMES = ROOT / "moonlight" / "names.json"
THE_DAY = "2026-12-10"
NOTE = engine.SECOND_NOTE

CORRECTION_ROWS = (
    ("C-378", "CHEMBL4297843", "MONDO_0011871",
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=82e7921a-1e84-4988-9799-0ad7d19b2a75"),
    ("C-379", "CHEMBL582", "MONDO_0005306",
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=4817df03-05a2-4e85-bec2-a06f9d57d0b8"),
    ("C-380", "CHEMBL1503", "MONDO_0005306",
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b6761f84-53ac-4745-a8c8-1e5427d7e179"),
    ("C-381", "CHEMBL1422", "MONDO_0005068",
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=194c3718-5eb5-4cf5-85d0-2bb1ed8293b8"),
)
CONFIRMED_ROWS = (
    ("C-382", "CHEMBL423", "MONDO_0005041",
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a73519d5-546c-4377-92ed-0d4be2685d60"),
    ("C-383", "CHEMBL2364612", "MONDO_0005041",
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=60ce7900-a677-4fc2-88d0-1603baa9dbd4"),
    ("C-384", "CHEMBL3833384", "MONDO_0001475",
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2dc62c46-bb10-4a62-a459-d3eeeb6dd82f"),
    ("C-385", "CHEMBL4298176", "MONDO_0007606",
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0d5cec96-b02b-4f1d-bc66-51e62ce04e3c"),
    ("C-386", "CHEMBL2107885", "MONDO_0005068",
     "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e7b63b16-d911-478b-a445-b690a1360b48"),
)
# Rows this ticket leaves out. A correction or a confirmed approval for one of
# these pairs would say something the label does not, or would move a page
# another ticket owns.
LEFT_OUT = (
    ("CHEMBL1160819", "MONDO_0005010"),  # ammonia N-13, a scan of the heart
    ("CHEMBL2110557", "MONDO_0005010"),  # rubidium chloride
    ("CHEMBL1200727", "MONDO_0005010"),  # rubidium chloride Rb-82
    ("CHEMBL6067977", "MONDO_0005010"),  # technetium Tc-99m sestamibi
    ("CHEMBL1200535", "MONDO_0005010"),  # thallous chloride Tl-201
    ("CHEMBL932", "MONDO_0005010"),  # dipyridamole injection, a stress agent
    ("CHEMBL1491", "MONDO_0005068"),  # amlodipine on myocardial infarction
    ("CHEMBL1200374", "MONDO_0006512"),  # exemestane
    ("CHEMBL1444", "MONDO_0006512"),  # letrozole
    ("CHEMBL1237122", "EFO_1001491"),  # carboprost
    ("CHEMBL679", "MONDO_0005041"),  # epinephrine on glaucoma
    ("CHEMBL413", "MONDO_0024296"),  # sirolimus on vascular neoplasm
    ("CHEMBL413", "MONDO_0007203"),  # sirolimus on blue rubber bleb nevus
)


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_the_four_corrections_use_the_existing_sentence_and_the_label_read():
    rows = _load(CORRECTIONS)
    by_id = {row["id"]: row for row in rows}
    for cid, medicine, disease, label in CORRECTION_ROWS:
        assert by_id[cid] == {
            "id": cid, "medicine_id": medicine, "disease_id": disease,
            "date": THE_DAY, "note": NOTE, "label": label,
        }
        assert engine.warning_words(disease)[medicine] == NOTE


def test_the_five_confirmed_rows_point_at_the_label_that_names_the_disease():
    rows = _load(CONFIRMED)
    by_id = {row["id"]: row for row in rows}
    labels = engine.confirmed_by_label()
    for cid, medicine, disease, label in CONFIRMED_ROWS:
        assert by_id[cid] == {
            "id": cid, "medicine_id": medicine, "disease_id": disease,
            "date": THE_DAY, "label": label,
        }
        assert labels[(medicine, disease)] == label


def test_every_new_id_has_a_name_and_no_pair_is_written_twice():
    names = _load(NAMES)
    pairs = []
    for cid, medicine, disease, _label in CORRECTION_ROWS + CONFIRMED_ROWS:
        assert names[medicine] and names[disease]
        pairs.append((medicine, disease))
    assert len(pairs) == len(set(pairs))
    for path in (CORRECTIONS, CONFIRMED):
        found = [(row["medicine_id"], row["disease_id"]) for row in _load(path)]
        assert len(found) == len(set(found))


def test_the_rows_left_out_are_not_on_either_list():
    from corr8_restore import without_corr5_and_corr8

    held = {(row["medicine_id"], row["disease_id"]) for row in without_corr5_and_corr8(_load(CORRECTIONS))}
    held |= {(row["medicine_id"], row["disease_id"]) for row in _load(CONFIRMED)}
    assert not set(LEFT_OUT) & held
