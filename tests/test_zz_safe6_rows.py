"""Ticket SAFE6 (MAIN 17, 23 Dec 2026). Four bone medicines on five narrower diseases.

Shreshth's written yes under the V2.0 freeze, given in MAIN 17. Same shape as SAFE5:
corrections.json rows, the "different disease" sentence, and the same label links.
No network.

SAFE5 moved the four cards on MONDO_0021165 (Paget disease, the cancer) into the
red box. That parent-page correction does not reach other pages. Today the four
still show on four child pages in "approved for a wider group", and on
adenocarcinoma (MONDO_0004970) in "approved for a narrower disease", except
CHEMBL923 and CHEMBL924 which C-487 and C-488 already put in adenocarcinoma's
red box. Those two pairs are not written twice.

  C-629..C-646  corrections.json: each showing pair that had no row goes in the red box.
  C-627 (calcitonin human)    held, as in SAFE5. No row.
"""

import json
import pathlib

import pytest

from moonlight import corrections_page, engine

MOON = pathlib.Path(__file__).resolve().parent.parent / "moonlight"
DM = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
THE_DAY = "2026-12-23"

PAGET_CANCER = "MONDO_0021165"
PAGET_OF_BONE = "MONDO_0005382"
ADENOCARCINOMA = "MONDO_0004970"
CHILDREN = ("MONDO_0008177", "MONDO_0002649", "MONDO_0002648", "MONDO_0002655")
DISEASES = CHILDREN + (ADENOCARCINOMA,)

# medicine id -> the label SAFE5 read
LABELS = {
    "CHEMBL924": DM + "3c79ff9c-a6f4-405d-b19c-7e473a61dedc",  # zoledronic acid
    "CHEMBL923": DM + "24ed00e0-25e2-49a8-97fc-66c1b417dc0b",  # risedronic acid
    "CHEMBL870": DM + "14e931fd-2c5f-4d90-b7db-5980706f4a56",  # alendronic acid
    "CHEMBL871":  # etidronic acid
        "https://www.pmda.go.jp/PmdaSearch/iyakuDetail/ResultDataSetPDF/400093_3999010F1025_2_23",
}
FOUR = list(LABELS)
CALCITONIN_HUMAN = "CHEMBL4594248"
ALREADY = {("CHEMBL923", ADENOCARCINOMA): "C-487", ("CHEMBL924", ADENOCARCINOMA): "C-488"}

# id: (medicine id, disease id). Disease order as the ticket lists them, then
# medicine order as SAFE5 wrote them. The two pairs already on the file are skipped.
ROWS = {}
_next = 629
for disease in DISEASES:
    for medicine in FOUR:
        if (medicine, disease) in ALREADY:
            continue
        ROWS[f"C-{_next}"] = (medicine, disease)
        _next += 1


def _rows(name):
    return json.loads((MOON / f"{name}.json").read_text(encoding="utf-8"))


def _card(medicine_id):
    return engine.ApprovedMedicine(id=medicine_id, name=medicine_id, forms=(medicine_id,), clue=None,
                                   listed_sources=())


def test_the_eighteen_rows_end_the_file():
    assert list(ROWS) == [f"C-{n}" for n in range(629, 647)]
    assert _rows("corrections")[-35:-17] == [  # SAFE7's fourteen and SAFE9's three follow them
        {"id": cid, "medicine_id": medicine, "disease_id": disease, "date": THE_DAY,
         "note": engine.SECOND_NOTE, "label": LABELS[medicine]}
        for cid, (medicine, disease) in ROWS.items()]


def test_the_two_adenocarcinoma_pairs_keep_their_older_rows():
    by_pair = {(row["medicine_id"], row["disease_id"]): row["id"] for row in _rows("corrections")}
    for pair, cid in ALREADY.items():
        assert by_pair[pair] == cid
    pairs = [(row["medicine_id"], row["disease_id"]) for row in _rows("corrections")]
    assert len(pairs) == len(set(pairs))


def test_calcitonin_human_and_c627_are_untouched():
    ids = [row["id"] for row in _rows("corrections")]
    assert "C-627" not in ids
    for row in _rows("corrections"):
        assert row["medicine_id"] != CALCITONIN_HUMAN
        if row["disease_id"] in DISEASES:
            assert row["medicine_id"] != CALCITONIN_HUMAN


@pytest.mark.parametrize("disease", CHILDREN)
def test_each_child_page_puts_the_four_in_the_red_box(disease):
    words = engine.warning_words(disease)
    assert words == {medicine: engine.SECOND_NOTE for medicine in FOUR}
    cards = [_card(medicine) for medicine in FOUR]
    box = engine.wrong_approvals_box([], disease, wider_group=cards)
    assert {card.id for card in box} == set(FOUR)
    assert CALCITONIN_HUMAN not in words


@pytest.mark.corr8  # C-487 and C-488 are CORR8a rows; older tests set those aside
def test_adenocarcinoma_puts_alendronic_and_etidronic_in_the_red_box():
    words = engine.warning_words(ADENOCARCINOMA)
    for medicine in FOUR:
        assert words[medicine] == engine.SECOND_NOTE
    cards = [_card(medicine) for medicine in FOUR]
    box = engine.wrong_approvals_box([], ADENOCARCINOMA, narrower=cards)
    assert {card.id for card in box} == set(FOUR)
    assert CALCITONIN_HUMAN not in words


def test_bone_paget_disease_and_the_cancer_page_keep_their_own_rows():
    """SAFE5's four rows stay on the cancer page. Bone Paget disease still has none."""
    assert not set(FOUR) & set(engine.warning_words(PAGET_OF_BONE))
    cancer = engine.warning_words(PAGET_CANCER)
    assert {medicine: cancer[medicine] for medicine in FOUR} == {
        medicine: engine.SECOND_NOTE for medicine in FOUR}
    for row in _rows("corrections"):
        assert not (row["medicine_id"] in FOUR and row["disease_id"] == PAGET_OF_BONE), row["id"]


@pytest.mark.parametrize("cid", list(ROWS))
def test_every_row_shows_on_the_corrections_page(cid):
    shown = {row.correction_id: row for row in corrections_page.rows() if row.correction_id}
    assert shown[cid].shows == engine.SECOND_NOTE and shown[cid].date == THE_DAY
