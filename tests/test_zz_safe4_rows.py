"""Ticket SAFE4 (MAIN 17, 22 Dec 2026). Eight wrong approvals and one wrong correction.

Shreshth's written yes under the V2.0 freeze, new sentence included, given in MAIN 17. No network.

  C-614..C-621  corrections.json: eight cards go in the red box, three with the new "different medicine" sentence.
  C-537         taken off corrections.json (Europe still approves idelalisib). The number is never used again.
  C-622, C-623  limits.json: idelalisib's label covers only some people.
"""

import json
import pathlib

import pytest

from moonlight import corrections_page, engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOON = ROOT / "moonlight"
DM = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
WILZIN = "https://www.ema.europa.eu/en/medicines/human/EPAR/wilzin"
ZYDELIG = "https://www.ema.europa.eu/en/medicines/human/EPAR/zydelig"
THE_DAY = "2026-12-22"
M = "This looks like a mistake in the database. The official label is for a different medicine."
D = engine.SECOND_NOTE
IDELALISIB = "CHEMBL2216870"

# id: (medicine id, disease id, note, label)
CORRECTIONS = {
    "C-614": ("CHEMBL55643", "MONDO_0010200", M, WILZIN),
    "C-615": ("CHEMBL3989727", "MONDO_0010200", M, WILZIN),
    "C-616": ("CHEMBL1447", "MONDO_0005301", M,
              "https://www.accessdata.fda.gov/drugsatfda_docs/label/2021/214962Orig2lbl.pdf"),
    "C-617": ("CHEMBL1621597", "HP_0001742", D, DM + "05c56190-e346-4674-a4f8-049ce632ce2d"),
    "C-618": ("CHEMBL902", "HP_0100749", D, DM + "05c03fd8-abc8-47f7-868c-895b9a38c5b3"),
    "C-619": ("CHEMBL1493", "MONDO_0100338", D, DM + "4c4470d2-4e62-4cce-af3c-113b6be7d986"),
    "C-620": ("CHEMBL389621", "MONDO_0005249", D, DM + "2596b87c-de70-4bfa-b2fc-cc5ad47093ce"),
    "C-621": ("CHEMBL2068884", "MP_0001914", D, DM + "36e56b56-33c0-49e5-ddab-b55da19cae58"),
}
# id: disease id
LIMITS = {"C-622": "MONDO_0017594", "C-623": "MONDO_0018908"}


def _rows(name):
    return json.loads((MOON / f"{name}.json").read_text(encoding="utf-8"))


def _card(medicine_id):
    return engine.ApprovedMedicine(id=medicine_id, name=medicine_id, forms=(medicine_id,), clue=None,
                                   listed_sources=())


def test_corrections_c614_to_c621_are_together():
    every = _rows("corrections")
    start = [row["id"] for row in every].index("C-614")
    rows = every[start:start + 8]
    assert rows == [{"id": cid, "medicine_id": medicine, "disease_id": disease, "date": THE_DAY,
                     "note": note, "label": label}
                    for cid, (medicine, disease, note, label) in CORRECTIONS.items()]


def test_c537_is_gone_and_its_number_is_not_used_again():
    for name in ("corrections", "approvals", "limits", "confirmed", "withdrawals"):
        assert "C-537" not in [row.get("id") for row in _rows(name)], name


def test_limits_c622_and_c623_end_the_file():
    assert _rows("limits")[-2:] == [
        {"id": cid, "medicine_id": IDELALISIB, "disease_id": disease, "date": THE_DAY, "label": ZYDELIG}
        for cid, disease in LIMITS.items()]


def test_the_new_sentence_is_on_the_three_rows_and_no_others():
    assert [row["id"] for row in _rows("corrections") if row["note"] == M] == ["C-614", "C-615", "C-616"]


@pytest.mark.parametrize("cid", list(CORRECTIONS))
def test_a_corrected_card_sits_in_the_red_box_with_its_sentence(cid):
    medicine, disease, note, _label = CORRECTIONS[cid]
    assert engine.warning_words(disease)[medicine] == note
    assert [card.id for card in engine.wrong_approvals_box([_card(medicine)], disease)] == [medicine]


@pytest.mark.parametrize("disease", list(LIMITS.values()))
def test_an_idelalisib_card_on_the_main_list_has_no_red_warning_and_the_limit_line(disease):
    card = _card(IDELALISIB)
    tabs = engine.Tabs(approved=[card], being_studied=[], new_clues=[], left_out={})
    assert IDELALISIB not in engine.warning_words(disease)
    assert engine.limit_notes(tabs, disease) == {IDELALISIB: engine.LIMITED_LINE}


def test_every_row_shows_on_the_corrections_page():
    shown = {row.correction_id: row for row in corrections_page.rows() if row.correction_id}
    assert "C-537" not in shown
    for cid, (_medicine, _disease, note, _label) in CORRECTIONS.items():
        assert shown[cid].shows == note and shown[cid].date == THE_DAY
    for cid in LIMITS:
        assert shown[cid].date == THE_DAY
