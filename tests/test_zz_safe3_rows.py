"""Ticket SAFE3 (MAIN 17, 22 Dec 2026). Safety rows on four hand lists.

Shreshth's written yes under the V2.0 freeze, given in MAIN 17. Hand lists and tests only. No code change, no new
sentences. No network.

  C-603..C-607  corrections.json: five cards go in the red box, with a sentence already on the list.
  C-608, C-609  approvals.json: two missing approvals join the main Approved list (C-609 "limited").
  C-610..C-613  limits.json: four cards of major depressive disorder say their label covers only some people.
  card_notes.json: two cards say their approval is for a combination.
  names.json: the ids above that had no name.
"""

import json
import pathlib

import pytest

from moonlight import corrections_page, engine

pytestmark = pytest.mark.card_notes  # the real moonlight/card_notes.json (conftest.py empties it otherwise)

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOON = ROOT / "moonlight"
DM = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
COB = "https://www.accessdata.fda.gov/drugsatfda_docs/label/2026/216158Orig1s005lbl.pdf"
THE_DAY = "2026-12-22"
COMBO = engine.COMBINATION_NOTE
DIFF = engine.SECOND_NOTE
MDD = "MONDO_0002009"
SCHIZOPHRENIA = "MONDO_0005090"
BIPOLAR = "MONDO_0004985"
ANXIETY = "MONDO_0005618"
OLANZAPINE_NOTE = "This approval is for a combination: olanzapine and fluoxetine."
XANOMELINE_NOTE = "This approval is for a combination: xanomeline and trospium chloride."

# id: (medicine id, disease id, note, label)
CORRECTIONS = {
    "C-603": ("CHEMBL426084", SCHIZOPHRENIA, COMBO, DM + "32ffddd1-4e2b-45d9-9b36-bb730167ec80"),
    "C-604": ("CHEMBL426084", BIPOLAR, COMBO, DM + "32ffddd1-4e2b-45d9-9b36-bb730167ec80"),
    "C-605": ("CHEMBL2070241", ANXIETY, DIFF, DM + "9146ae05-918b-483e-b86d-933485ce36eb"),
    "C-606": ("CHEMBL231068", ANXIETY, DIFF, DM + "3819daf3-e935-2c53-c527-e1d57922f394"),
    "C-607": ("CHEMBL231068", BIPOLAR, DIFF, DM + "3819daf3-e935-2c53-c527-e1d57922f394"),
}
# id: (medicine id, name, disease id, label, limited)
APPROVALS = {
    "C-608": ("CHEMBL21536", "Xanomeline", SCHIZOPHRENIA, COB, False),
    "C-609": ("CHEMBL3306803", "Lumateperone", MDD, DM + "db730b06-6351-47fd-8183-e61e61bbead5", True),
}
# id: (medicine id, disease id, label)
LIMITS = {
    "C-610": ("CHEMBL2105760", MDD, DM + "2d301358-6291-4ec1-bd87-37b4ad9bd850"),
    "C-611": ("CHEMBL1112", MDD, DM + "0424faf3-202f-438a-b65e-2a228790b8f9"),
    "C-612": ("CHEMBL716", MDD, DM + "2a74e8a0-b2fd-4d7f-8bf8-72148b1d3ae7"),
    "C-613": ("CHEMBL395091", MDD, "https://www.ema.europa.eu/en/medicines/human/EPAR/spravato"),
}
# (medicine id, disease id, source, note)
NOTES = (
    ("CHEMBL715", MDD, DM + "0e986037-41c9-431e-b007-0e7764523fdd", OLANZAPINE_NOTE),
    ("CHEMBL21536", SCHIZOPHRENIA, COB, XANOMELINE_NOTE),
)
NEW_NAMES = {
    "CHEMBL426084": "SAMIDORPHAN", "CHEMBL2070241": "BREMELANOTIDE", "CHEMBL231068": "FLIBANSERIN",
    "CHEMBL21536": "XANOMELINE", "CHEMBL3306803": "LUMATEPERONE", "CHEMBL2105760": "BREXPIPRAZOLE",
    "CHEMBL1112": "ARIPIPRAZOLE", "CHEMBL716": "QUETIAPINE", "CHEMBL395091": "ESKETAMINE",
    "CHEMBL715": "OLANZAPINE", SCHIZOPHRENIA: "schizophrenia", BIPOLAR: "bipolar disorder",
    ANXIETY: "anxiety disorder", MDD: "major depressive disorder",
}


def _rows(name):
    return json.loads((MOON / f"{name}.json").read_text(encoding="utf-8"))


def _card(medicine_id, source=None):
    """A card as the database gives it: its Source record is the given label."""
    name = NEW_NAMES[medicine_id]
    return engine.ApprovedMedicine(id=medicine_id, name=name, forms=(name,), clue=None,
                                   listed_sources=(source,) if source else ())


def _tabs(cards):
    return engine.Tabs(approved=list(cards), being_studied=[], new_clues=[], left_out={})


def _added(disease):
    """The main Approved list of a page whose database records nothing."""
    return engine.sort_into_tabs({}, [], by_hand=engine.added_by_hand(disease), disease_id=disease)


# ---------------------------------------------------------------- the rows as written

def test_corrections_c603_to_c607_end_the_file():
    rows = _rows("corrections")
    assert [row["id"] for row in rows[-52:-47]] == list(CORRECTIONS)  # SAFE9's three, SAFE4's eight, SAFE5's four, SAFE6's eighteen and SAFE7's fourteen follow them
    for row, (cid, (medicine, disease, note, label)) in zip(rows[-52:-47], CORRECTIONS.items()):
        assert row == {"id": cid, "medicine_id": medicine, "disease_id": disease, "date": THE_DAY,
                       "note": note, "label": label}


def test_approvals_c608_and_c609_end_the_file():
    rows = _rows("approvals")
    assert [row["id"] for row in rows[-2:]] == list(APPROVALS)
    for row, (cid, (medicine, name, disease, label, limited)) in zip(rows[-2:], APPROVALS.items()):
        expected = {"id": cid, "medicine_id": medicine, "name": name, "disease_id": disease, "date": THE_DAY,
                    "label": label}
        if limited:
            expected["limited"] = True
        assert row == expected


def test_limits_c610_to_c613_end_the_file():
    rows = _rows("limits")
    assert [row["id"] for row in rows[-6:-2]] == list(LIMITS)  # SAFE4's two follow them
    for row, (cid, (medicine, disease, label)) in zip(rows[-6:-2], LIMITS.items()):
        assert row == {"id": cid, "medicine_id": medicine, "disease_id": disease, "date": THE_DAY,
                       "label": label}


def test_the_two_card_notes_end_the_file():
    assert _rows("card_notes")[-2:] == [
        {"medicine_id": medicine, "disease_id": disease, "date": THE_DAY, "source": source, "note": note}
        for medicine, disease, source, note in NOTES]


def test_every_id_has_its_name_and_the_file_stays_in_order():
    names = _rows("names")
    for one, name in NEW_NAMES.items():
        assert names[one] == name, one
    assert list(names) == sorted(names)


def test_the_app_reads_every_list_and_draws_the_corrections_page():
    """What api._check_hand_lists does before it serves a page: a missing name stops it here."""
    engine.limits_by_hand()  # also reads approvals, and refuses a pair in both
    engine.card_notes_by_hand()
    engine.wider_labels_by_hand()  # refuses a pair that corrections.json also holds
    corrections_page.page_html()


# ---------------------------------------------------------------- each card in the right box

@pytest.mark.parametrize("cid", list(CORRECTIONS))
def test_a_corrected_card_sits_in_the_red_box_with_its_sentence(cid):
    medicine, disease, note, _label = CORRECTIONS[cid]
    assert engine.warning_words(disease)[medicine] == engine.RED_WORDS[note]
    assert [card.id for card in engine.wrong_approvals_box([_card(medicine)], disease)] == [medicine]


@pytest.mark.parametrize("cid", list(APPROVALS))
def test_a_missing_approval_is_on_the_main_list_with_its_lines(cid):
    medicine, name, disease, label, limited = APPROVALS[cid]
    (card,) = [card for card in _added(disease).approved if card.id == medicine]
    assert card.name == name and card.source_record == label
    assert card.proof_note == engine.ADDED_LINE
    assert card.limit_note == (engine.LIMITED_LINE if limited else None)
    assert engine.wrong_approvals_box([card], disease) == []
    assert engine.no_regulator_box([card], disease) == []


@pytest.mark.parametrize("cid", list(LIMITS))
def test_a_limited_card_stays_on_the_main_list_and_says_so(cid):
    medicine, disease, label = LIMITS[cid]
    card = _card(medicine, label)
    assert engine.limit_notes(_tabs([card]), disease) == {medicine: engine.LIMITED_LINE}
    assert engine.wrong_approvals_box([card], disease) == []
    assert engine.limit_notes(_tabs([card]), SCHIZOPHRENIA) == {}


def test_the_olanzapine_card_says_it_is_a_combination():
    medicine, disease, source, note = NOTES[0]
    assert engine.card_notes(_tabs([_card(medicine, source)]), disease) == {medicine: note}


def test_the_xanomeline_card_says_it_is_a_combination():
    medicine, disease, _source, note = NOTES[1]
    assert engine.card_notes(_added(disease), disease)[medicine] == note


# ---------------------------------------------------------------- /corrections shows every row

def test_every_row_shows_on_the_corrections_page():
    shown = {row.correction_id: row for row in corrections_page.rows() if row.correction_id}
    for cid, (_m, _d, note, label) in CORRECTIONS.items():
        assert shown[cid].shows == engine.RED_WORDS[note] and shown[cid].date == THE_DAY
    for cid in list(APPROVALS) + list(LIMITS):
        assert shown[cid].date == THE_DAY
    notes = [row for row in corrections_page.rows() if row.date == THE_DAY and not row.correction_id]
    for _m, _d, _s, note in NOTES:
        assert sum(note in row.shows for row in notes) == 1, note
