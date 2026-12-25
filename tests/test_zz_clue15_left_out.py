"""Ticket CLUE15 (MAIN 17, 25 Dec 2026). Wrong-way clues left out on six pages.

Safety fix under the V2.0 freeze. Hand list and tests only. No network.
Five cardiac glycosides that inhibit ATP1A3, on syndromic genetic deafness,
optic nerve disorder and optic atrophy. Thyrotropin, which stimulates the
thyroid through TSHR, on hyperthyroidism. Eight JAK inhibitors on
post-transplant lymphoproliferative disease. Seven of those JAK inhibitors
on melanoma susceptibility 2.

  Digoxin CHEMBL1751, digitoxin CHEMBL254219, acetyldigitoxin CHEMBL3545057,
    deslanoside CHEMBL1614, lanatoside C CHEMBL506569
  on syndromic genetic deafness Orphanet_90642,
     optic nerve disorder MONDO_0002135,
     optic atrophy MONDO_0003608.
  Thyrotropin CHEMBL1201532 on hyperthyroidism MONDO_0004425.
  Ruxolitinib CHEMBL1789941, tofacitinib CHEMBL221959, upadacitinib CHEMBL3622821,
    filgotinib CHEMBL3301607, ritlecitinib CHEMBL4085457, delgocitinib CHEMBL4297507,
    peficitinib CHEMBL3137308, deuruxolitinib CHEMBL4594381
  on post-transplant lymphoproliferative disease MONDO_0019088.
  The same JAK inhibitors except delgocitinib, on melanoma susceptibility 2
    MONDO_0007964.

Left shown: delgocitinib CHEMBL4297507 on MONDO_0007964, and every other
New clue on these pages. Digoxin stays shown on alternating hemiplegia
MONDO_0016241.
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
DEAFNESS = "Orphanet_90642"
OPTIC_NERVE = "MONDO_0002135"
OPTIC_ATROPHY = "MONDO_0003608"
HYPERTHYROID = "MONDO_0004425"
PTLD = "MONDO_0019088"
MELANOMA = "MONDO_0007964"
AHC = "MONDO_0016241"
SRC_ATP1A3 = "https://pubmed.ncbi.nlm.nih.gov/30409907/"
SRC_TSHR = "https://www.ebi.ac.uk/gene2phenotype/lgd/G2P01423"
SRC_PTLD = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=68e3d6b2-7838-4d2d-a417-09d919b43e13"
SRC_RUXOLITINIB = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f1c82580-87ae-11e0-bc84-0002a5d5c51b"
SRC_TOFACITINIB = SRC_PTLD
SRC_UPADACITINIB = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2966aec7-2ef0-923c-d8ff-fe1a957bf095"
SRC_FILGOTINIB = "https://www.ema.europa.eu/en/documents/product-information/jyseleca-epar-product-information_en.pdf"
SRC_RITLECITINIB = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=6b2f9446-fb23-4741-b73a-5a2f993733c3"
SRC_PEFICITINIB = "https://pins.japic.or.jp/pdf/newPINS/00068023.pdf"
SRC_DEURUXOLITINIB = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a603f231-d09e-4bad-ad5e-b55f865da095"
GLYCOSIDES = [
    "CHEMBL1751",     # digoxin
    "CHEMBL254219",   # digitoxin
    "CHEMBL3545057",  # acetyldigitoxin
    "CHEMBL1614",     # deslanoside
    "CHEMBL506569",   # lanatoside C
]
JAK_PTLD = [
    "CHEMBL1789941",  # ruxolitinib
    "CHEMBL221959",   # tofacitinib
    "CHEMBL3622821",  # upadacitinib
    "CHEMBL3301607",  # filgotinib
    "CHEMBL4085457",  # ritlecitinib
    "CHEMBL4297507",  # delgocitinib
    "CHEMBL3137308",  # peficitinib
    "CHEMBL4594381",  # deuruxolitinib
]
JAK_MELANOMA = [
    ("CHEMBL1789941", SRC_RUXOLITINIB),
    ("CHEMBL221959", SRC_TOFACITINIB),
    ("CHEMBL3622821", SRC_UPADACITINIB),
    ("CHEMBL3301607", SRC_FILGOTINIB),
    ("CHEMBL4085457", SRC_RITLECITINIB),
    ("CHEMBL3137308", SRC_PEFICITINIB),
    ("CHEMBL4594381", SRC_DEURUXOLITINIB),
]
DELGOCITINIB = "CHEMBL4297507"
# Ticket order. (medicine id, disease id, source)
PAIRS = (
    [(m, DEAFNESS, SRC_ATP1A3) for m in GLYCOSIDES]
    + [(m, OPTIC_NERVE, SRC_ATP1A3) for m in GLYCOSIDES]
    + [(m, OPTIC_ATROPHY, SRC_ATP1A3) for m in GLYCOSIDES]
    + [("CHEMBL1201532", HYPERTHYROID, SRC_TSHR)]
    + [(m, PTLD, SRC_PTLD) for m in JAK_PTLD]
    + [(m, MELANOMA, src) for m, src in JAK_MELANOMA]
)
# Rows already on the list for these medicines, before this ticket.
OLDER = {
    ("CHEMBL1201532", "MONDO_0005364"),  # thyrotropin, Graves disease, 25 Nov
    ("CHEMBL4085457", "MONDO_0010421"),  # ritlecitinib, X-linked agammaglobulinemia, CLUE9
}
PAGES = (DEAFNESS, OPTIC_NERVE, OPTIC_ATROPHY, HYPERTHYROID, PTLD, MELANOMA)
KEYS = {"medicine_id", "disease_id", "date", "source"}


def rows():
    return json.loads(LEFT_OUT.read_text(encoding="utf-8"))


def test_the_rows_are_on_the_list_in_the_files_shape():
    assert len(PAIRS) == 31 and len({p[:2] for p in PAIRS}) == 31
    got = [r for r in rows() if (r["medicine_id"], r["disease_id"]) in {p[:2] for p in PAIRS}]
    assert [(r["medicine_id"], r["disease_id"], r["source"]) for r in got] == PAIRS
    assert all(set(r) == KEYS and r["date"] == "2026-12-25" for r in got)
    assert [(r["medicine_id"], r["disease_id"], r["source"]) for r in rows()[-31:]] == PAIRS
    assert (rows()[-32]["medicine_id"], rows()[-32]["disease_id"]) == ("CHEMBL1201533", HYPERTHYROID)
    assert len(rows()) == 349  # the newest ticket holds the total
    assert (DELGOCITINIB, MELANOMA) not in {(r["medicine_id"], r["disease_id"]) for r in rows()}


def test_the_engine_reads_each_pair():
    assert {p[:2] for p in PAIRS} <= engine.left_out_by_hand()
    for disease, medicines in (
        (DEAFNESS, GLYCOSIDES),
        (OPTIC_NERVE, GLYCOSIDES),
        (OPTIC_ATROPHY, GLYCOSIDES),
        (HYPERTHYROID, ["CHEMBL1201532"]),
        (PTLD, JAK_PTLD),
        (MELANOMA, [m for m, _ in JAK_MELANOMA]),
    ):
        assert set(medicines) <= engine.pushes_wrong_way(disease)


def test_none_of_these_medicines_is_left_out_on_any_other_disease_by_this_ticket():
    pairs = engine.left_out_by_hand()
    named = {p[:2] for p in PAIRS}
    medicines = {p[0] for p in PAIRS}
    extra = [(m, d) for m, d in pairs if m in medicines and (m, d) not in named and (m, d) not in OLDER]
    assert extra == []


def test_delgocitinib_stays_shown_on_melanoma_susceptibility_2():
    pairs = engine.left_out_by_hand()
    assert (DELGOCITINIB, MELANOMA) not in pairs
    assert DELGOCITINIB not in engine.pushes_wrong_way(MELANOMA)
    assert (DELGOCITINIB, PTLD) in pairs


def test_digoxin_stays_shown_on_alternating_hemiplegia():
    pairs = engine.left_out_by_hand()
    assert ("CHEMBL1751", AHC) not in pairs
    assert not [(m, AHC) in pairs for m in GLYCOSIDES if (m, AHC) in pairs]


def test_each_named_page_holds_only_this_ticket_s_new_pairs():
    pairs = engine.left_out_by_hand()
    named = {p[:2] for p in PAIRS}
    older_on_pages = {("CHEMBL1201533", HYPERTHYROID)}  # CLUE13
    extra = [(m, d) for m, d in pairs if d in PAGES and (m, d) not in named and (m, d) not in older_on_pages]
    assert extra == []
