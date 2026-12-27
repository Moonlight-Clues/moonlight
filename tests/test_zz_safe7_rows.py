"""Ticket SAFE7 (MAIN 17, 24 Dec 2026). Wrongly Approved cards whose current label is for another disease.

Shreshth's written yes under the V2.0 freeze, given in MAIN 17. Same shape as SAFE6:
corrections.json rows, the "different disease" sentence, and the label that was opened.
No network.

Only kind 1 is written. A card whose past label named the disease, whose label treats a
side effect, a scan, or care around the disease, or whose label was not found, is left
for Kashish and has no row.

  C-647..C-660  corrections.json: fourteen cards go in the red box.
  Mycophenolic acid on multiple sclerosis is not written: SAFE2 left that pair
  out, and the card's linked label is Tascenso ODT, fingolimod, which names MS.
  Penicillamine on movement disorder, sodium chloride on non-allergic rhinitis
  and atropine on Parkinson disease are not written: unsure, or a label still
  names the disease.
"""

import json
import pathlib

import pytest

from moonlight import corrections_page, engine

MOON = pathlib.Path(__file__).resolve().parent.parent / "moonlight"
DM = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
PMDA = "https://www.pmda.go.jp/PmdaSearch/iyakuDetail/ResultDataSetPDF/"
THE_DAY = "2026-12-24"

# id: (medicine id, disease id, the label that was opened)
ROWS = {
    "C-647": ("CHEMBL2103737", "MONDO_0011438", DM + "d56fcc8d-bd64-46ab-b0c0-2124bd745a6b"),  # hydroxocobalamin, acne
    "C-648": ("CHEMBL692", "MONDO_0005271", DM + "5e84a72c-868d-396b-e053-2991aa0a5787"),  # glycerin, allergic disease
    "C-649": ("CHEMBL1194325", "MONDO_0004979", PMDA + "231099_2259713G1023_2_04"),  # aclidinium, asthma
    "C-650": ("CHEMBL87493", "MONDO_0014960", DM + "e88f360e-33ad-4cd6-b2de-5ef885857c5d"),  # fenfluramine, PEBAT
    "C-651": ("CHEMBL1200522", "EFO_0003963", DM + "00280745-908b-468f-e063-6294a90aa12f"),  # avobenzone, freckles
    "C-652": ("CHEMBL1201147", "EFO_0003963", DM + "683cb489-e4e1-44ab-9543-614d42b08edd"),  # octocrylene, freckles
    "C-653": ("CHEMBL4297700", "MONDO_0006592", DM + "26b88358-871f-4c80-9d80-b2fb16477f81"),  # bimekizumab, parapsoriasis
    "C-654": ("CHEMBL940", "MONDO_0005391", DM + "021329d0-7d32-4fd8-81bf-a8b0d8b49e43"),  # gabapentin, restless legs syndrome
    "C-655": ("CHEMBL2005186", "MONDO_1010185", DM + "102e4ef4-7f84-4e34-8df1-479c24d1575d"),  # belumosudil, transplant rejection
    "C-656": ("CHEMBL1789941", "MONDO_1010185", DM + "f1c82580-87ae-11e0-bc84-0002a5d5c51b"),  # ruxolitinib, transplant rejection
    "C-657": ("CHEMBL3833377", "MONDO_0010200", DM + "323340a5-b493-42cd-87c6-9398cd06554e"),  # zinc gluconate, Wilson disease
    "C-658": ("CHEMBL3988900", "MONDO_0010200", PMDA + "470006_2649710S1036_2_02"),  # zinc oxide, Wilson disease
    "C-659": ("CHEMBL384467", "HP_0000559", DM + "35e47fcd-e020-43e5-8322-41f8060d220d"),  # dexamethasone, corneal scarring
    "C-660": ("CHEMBL131", "HP_0000559", DM + "00a5aa88-e361-4ea7-8922-530c738b726e"),  # prednisolone, corneal scarring
}

# Cards left for Kashish. None of these pairs is written.
LEFT_OUT = {
    ("CHEMBL573", "MONDO_0011438"),  # niacin, acne: the lipid label names atherosclerotic vascular disease
    ("CHEMBL3990033", "MONDO_0005311"),  # inclisiran, atherosclerosis: the label names atherosclerotic cardiovascular disease
    ("CHEMBL1201836", "MONDO_0004948"),  # ofatumumab, CLL: retired Arzerra label
    ("CHEMBL118", "MONDO_0021055"),  # celecoxib, FAP: retired 2009 label
    ("CHEMBL36", "MONDO_0005136"),  # pyrimethamine, malaria: retired label
    ("CHEMBL866", "MONDO_0005301"),  # mycophenolic acid, MS: SAFE2 left this pair out
    ("CHEMBL1430", "MONDO_0005395"),  # penicillamine, movement disorder: Wilson disease can show as one
    ("CHEMBL1200574", "EFO_0009364"),  # sodium chloride, non-allergic rhinitis: D-129 names rhinitis
    ("CHEMBL517712", "MONDO_0005180"),  # atropine, Parkinson disease: a DailyMed label names parkinsonism
}


def _rows(name):
    return json.loads((MOON / f"{name}.json").read_text(encoding="utf-8"))


def _card(medicine_id):
    return engine.ApprovedMedicine(id=medicine_id, name=medicine_id, forms=(medicine_id,), clue=None,
                                   listed_sources=())


def test_the_fourteen_rows_end_the_file():
    assert list(ROWS) == [f"C-{n}" for n in range(647, 661)]
    assert _rows("corrections")[-17:-3] == [  # SAFE9's three follow them
        {"id": cid, "medicine_id": medicine, "disease_id": disease, "date": THE_DAY,
         "note": engine.SECOND_NOTE, "label": label}
        for cid, (medicine, disease, label) in ROWS.items()]


def test_no_pair_is_written_twice():
    pairs = [(row["medicine_id"], row["disease_id"]) for row in _rows("corrections")]
    assert len(pairs) == len(set(pairs))


def test_the_cards_left_for_kashish_have_no_row():
    pairs = {(row["medicine_id"], row["disease_id"]) for row in _rows("corrections")}
    assert not pairs & LEFT_OUT


@pytest.mark.parametrize("cid", list(ROWS))
def test_each_page_puts_the_card_in_the_red_box(cid):
    medicine, disease, _label = ROWS[cid]
    assert engine.warning_words(disease)[medicine] == engine.SECOND_NOTE
    box = engine.wrong_approvals_box([_card(medicine)], disease)
    assert {card.id for card in box} == {medicine}


@pytest.mark.parametrize("cid", list(ROWS))
def test_every_row_shows_on_the_corrections_page(cid):
    shown = {row.correction_id: row for row in corrections_page.rows() if row.correction_id}
    assert shown[cid].shows == engine.SECOND_NOTE and shown[cid].date == THE_DAY
    assert shown[cid].source == ROWS[cid][2]
