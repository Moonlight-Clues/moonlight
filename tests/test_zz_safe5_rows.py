"""Ticket SAFE5 (MAIN 17, 22 Dec 2026). Bone medicines on a cancer page.

Shreshth's written yes under the V2.0 freeze, given in MAIN 17. No network.

Two different diseases share the name Paget:
  MONDO_0021165 "Paget disease" is a cancer.
  MONDO_0005382 "Bone Paget disease" is what the five labels name.

  C-624, C-625, C-626, C-628  corrections.json: four cards on the cancer page go in the red box.
  C-627 (calcitonin human)    held: it has no current official label. No row.
"""

import json
import pathlib

import pytest

from moonlight import corrections_page, engine

MOON = pathlib.Path(__file__).resolve().parent.parent / "moonlight"
DM = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
THE_DAY = "2026-12-22"

PAGET_CANCER = "MONDO_0021165"
PAGET_OF_BONE = "MONDO_0005382"

# id: (medicine id, the label that was read)
ROWS = {
    "C-624": ("CHEMBL924", DM + "3c79ff9c-a6f4-405d-b19c-7e473a61dedc"),  # zoledronic acid
    "C-625": ("CHEMBL923", DM + "24ed00e0-25e2-49a8-97fc-66c1b417dc0b"),  # risedronic acid
    "C-626": ("CHEMBL870", DM + "14e931fd-2c5f-4d90-b7db-5980706f4a56"),  # alendronic acid
    "C-628": ("CHEMBL871",  # etidronic acid
              "https://www.pmda.go.jp/PmdaSearch/iyakuDetail/ResultDataSetPDF/400093_3999010F1025_2_23"),
}
CALCITONIN_HUMAN = "CHEMBL4594248"
FOUR = [medicine for medicine, _label in ROWS.values()]
FIVE = FOUR + [CALCITONIN_HUMAN]


def _rows(name):
    return json.loads((MOON / f"{name}.json").read_text(encoding="utf-8"))


def _card(medicine_id):
    return engine.ApprovedMedicine(id=medicine_id, name=medicine_id, forms=(medicine_id,), clue=None,
                                   listed_sources=())


def test_the_four_rows_end_the_file():
    rows = _rows("corrections")
    start = [row["id"] for row in rows].index("C-624")
    assert rows[start:start + 4] == [
        {"id": cid, "medicine_id": medicine, "disease_id": PAGET_CANCER, "date": THE_DAY,
         "note": engine.SECOND_NOTE, "label": label}
        for cid, (medicine, label) in ROWS.items()]  # SAFE6's eighteen follow them


def test_the_cancer_page_puts_the_four_in_the_red_box_and_nothing_else():
    words = engine.warning_words(PAGET_CANCER)
    assert words == {medicine: engine.SECOND_NOTE for medicine in FOUR}
    cards = [_card(medicine) for medicine in FOUR]
    assert {card.id for card in engine.wrong_approvals_box(cards, PAGET_CANCER)} == set(FOUR)


def test_bone_paget_disease_is_a_different_page_and_has_no_correction():
    """The two ids must never be confused: what is wrong on the cancer page is right on the bone page."""
    assert PAGET_CANCER != PAGET_OF_BONE
    assert not set(FIVE) & set(engine.warning_words(PAGET_OF_BONE))
    assert engine.wrong_approvals_box([_card(medicine) for medicine in FIVE], PAGET_OF_BONE) == []
    for row in _rows("corrections"):
        assert not (row["medicine_id"] in FIVE and row["disease_id"] == PAGET_OF_BONE), row["id"]


@pytest.mark.parametrize("cid", list(ROWS))
def test_every_row_shows_on_the_corrections_page(cid):
    shown = {row.correction_id: row for row in corrections_page.rows() if row.correction_id}
    assert shown[cid].shows == engine.SECOND_NOTE and shown[cid].date == THE_DAY
