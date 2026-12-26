"""Ticket CLUE5 (MAIN 17, 23 Dec 2026). Wrong-way New clues on six diseases are left out by hand.

Safety fix under the V2.0 freeze, ordered in MAIN 17. Hand list and tests only. No network.

  A. Malignant hyperthermia of anesthesia MONDO_0018493: twenty CACNA1S blockers. GeneReviews NBK1146
     says calcium channel blockers must not be used with dantrolene.
  B. Congenital hypothyroidism MONDO_0018612: three TPO blockers. The TPO case series says TPO loss
     causes the disease and levothyroxine is the treatment.
  C. Kennedy disease MONDO_0010735: ten androgens. The SBMA guideline says testosterone must not be used.
  D. Complete androgen insensitivity MONDO_0021023: nine androgens. The case report says the androgen
     receptor is completely broken. Oxymetholone was already left out here by CLUE1.
  F. Pseudohypoparathyroidism MONDO_0019992: abaloparatide. The PHP review says PTH/PTHrP signaling
     is impaired and treatment is activated vitamin D.

Group E (afamelanotide on oculocutaneous albinism) is not added: PMC1180688 does not say what was claimed.
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
MH, CH, KENNEDY, CAIS, OCA, PHP = (
    "MONDO_0018493", "MONDO_0018612", "MONDO_0010735", "MONDO_0021023", "MONDO_0018910", "MONDO_0019992")
SRC_MH = "https://www.ncbi.nlm.nih.gov/books/NBK1146/"
SRC_CH = "https://pmc.ncbi.nlm.nih.gov/articles/PMC13711255/"
SRC_KENNEDY = "https://pmc.ncbi.nlm.nih.gov/articles/PMC12479135/"
SRC_CAIS = "https://pmc.ncbi.nlm.nih.gov/articles/PMC12188037/"
SRC_PHP = "https://pmc.ncbi.nlm.nih.gov/articles/PMC7305568/"
# (medicine id, disease id, source)
PAIRS = [
    ("CHEMBL1491", MH, SRC_MH),
    ("CHEMBL1275868", MH, SRC_MH),
    ("CHEMBL1008", MH, SRC_MH),
    ("CHEMBL452076", MH, SRC_MH),
    ("CHEMBL43064", MH, SRC_MH),
    ("CHEMBL1237132", MH, SRC_MH),
    ("CHEMBL23", MH, SRC_MH),
    ("CHEMBL184412", MH, SRC_MH),
    ("CHEMBL1480", MH, SRC_MH),
    ("CHEMBL1648", MH, SRC_MH),
    ("CHEMBL460291", MH, SRC_MH),
    ("CHEMBL250270", MH, SRC_MH),
    ("CHEMBL2111097", MH, SRC_MH),
    ("CHEMBL1484", MH, SRC_MH),
    ("CHEMBL193", MH, SRC_MH),
    ("CHEMBL1428", MH, SRC_MH),
    ("CHEMBL1726", MH, SRC_MH),
    ("CHEMBL475534", MH, SRC_MH),
    ("CHEMBL473159", MH, SRC_MH),
    ("CHEMBL6966", MH, SRC_MH),
    ("CHEMBL508102", CH, SRC_CH),
    ("CHEMBL1515", CH, SRC_CH),
    ("CHEMBL1518", CH, SRC_CH),
    ("CHEMBL1479", KENNEDY, SRC_KENNEDY),
    ("CHEMBL1200623", KENNEDY, SRC_KENNEDY),
    ("CHEMBL1445", KENNEDY, SRC_KENNEDY),
    ("CHEMBL1395", KENNEDY, SRC_KENNEDY),
    ("CHEMBL757", KENNEDY, SRC_KENNEDY),
    ("CHEMBL1200412", KENNEDY, SRC_KENNEDY),
    ("CHEMBL1200436", KENNEDY, SRC_KENNEDY),
    ("CHEMBL1200585", KENNEDY, SRC_KENNEDY),
    ("CHEMBL2079587", KENNEDY, SRC_KENNEDY),
    ("CHEMBL386630", KENNEDY, SRC_KENNEDY),
    ("CHEMBL1479", CAIS, SRC_CAIS),
    ("CHEMBL1200623", CAIS, SRC_CAIS),
    ("CHEMBL1445", CAIS, SRC_CAIS),
    ("CHEMBL1395", CAIS, SRC_CAIS),
    ("CHEMBL757", CAIS, SRC_CAIS),
    ("CHEMBL1200412", CAIS, SRC_CAIS),
    ("CHEMBL1200436", CAIS, SRC_CAIS),
    ("CHEMBL2079587", CAIS, SRC_CAIS),
    ("CHEMBL386630", CAIS, SRC_CAIS),
    ("CHEMBL3301581", PHP, SRC_PHP),
]
# Rows already on the list for these medicines, before this ticket.
OLDER = {
    ("CHEMBL1395", "MONDO_0008315"),  # methyltestosterone, prostate, 25 Nov
    ("CHEMBL1200585", CAIS),  # oxymetholone, CLUE1
    ("CHEMBL1008", "MONDO_0007163"),  # bepridil, CLUE2
    ("CHEMBL473159", "MONDO_0007163"),  # phloroglucinol, CLUE2
    ("CHEMBL1008", "MONDO_0008457"),  # bepridil, SCA6, CLUE10
    ("CHEMBL508102", "MONDO_0005420"),  # carbimazole, hypothyroidism, CLUE10
    ("CHEMBL1515", "MONDO_0005420"),  # methimazole, hypothyroidism, CLUE10
    ("CHEMBL1479", "MONDO_0005082"),  # danazol, prostate adenocarcinoma, CLUE18
    ("CHEMBL1200623", "MONDO_0005082"),  # ethylestrenol, prostate adenocarcinoma, CLUE18
    ("CHEMBL1445", "MONDO_0005082"),  # fluoxymesterone, prostate adenocarcinoma, CLUE18
    ("CHEMBL1395", "MONDO_0005082"),  # methyltestosterone, prostate adenocarcinoma, CLUE18
    ("CHEMBL757", "MONDO_0005082"),  # nandrolone, prostate adenocarcinoma, CLUE18
    ("CHEMBL1200412", "MONDO_0005082"),  # nandrolone phenpropionate, prostate adenocarcinoma, CLUE18
    ("CHEMBL1200436", "MONDO_0005082"),  # oxandrolone, prostate adenocarcinoma, CLUE18
    ("CHEMBL1200585", "MONDO_0005082"),  # oxymetholone, prostate adenocarcinoma, CLUE18
    ("CHEMBL2079587", "MONDO_0005082"),  # stanozolol, prostate adenocarcinoma, CLUE18
    ("CHEMBL386630", "MONDO_0005082"),  # testosterone, prostate adenocarcinoma, CLUE18
}
# Still shown on MONDO_0018493 (23 Dec 2026 live /api/clues): TRPV1, and the three CACNA1S
# gabapentinoids whose direction is unknown, so they were not in the twenty.
TRPV1_STAY = ("CHEMBL112", "CHEMBL294199")
MH_STAY = TRPV1_STAY + ("CHEMBL940", "CHEMBL1059", "CHEMBL1628502")
# Group E left out: afamelanotide stays on oculocutaneous albinism.
AFAMELANOTIDE = "CHEMBL441738"


def rows():
    return json.loads(LEFT_OUT.read_text(encoding="utf-8"))


def test_the_forty_three_rows_are_on_the_list_in_the_files_shape():
    assert len(PAIRS) == 43 and len({p[:2] for p in PAIRS}) == 43
    got = [r for r in rows() if (r["medicine_id"], r["disease_id"]) in {p[:2] for p in PAIRS}]
    assert [(r["medicine_id"], r["disease_id"], r["source"]) for r in got] == PAIRS
    assert all(set(r) == {"medicine_id", "disease_id", "date", "source"} and r["date"] == "2026-12-23" for r in got)
    # CLUE6 holds the total now, as CLUE5 held it after CLUE4.


def test_the_engine_reads_each_pair():
    assert {p[:2] for p in PAIRS} <= engine.left_out_by_hand()


def test_none_of_these_medicines_is_left_out_on_any_other_disease_by_this_ticket():
    pairs = engine.left_out_by_hand()
    named = {p[:2] for p in PAIRS}
    medicines = {p[0] for p in PAIRS} | {AFAMELANOTIDE}
    extra = [(m, d) for m, d in pairs if m in medicines and (m, d) not in named and (m, d) not in OLDER]
    extra = [(m, d) for m, d in extra if d != "MONDO_0015263"]  # CLUE20 left these medicines out on Brugada syndrome.
    assert extra == []
    assert (AFAMELANOTIDE, OCA) not in pairs


def test_the_trpv1_clues_stay_on_malignant_hyperthermia():
    pairs = engine.left_out_by_hand()
    assert not [m for m in TRPV1_STAY if (m, MH) in pairs]
    assert not [m for m in MH_STAY if (m, MH) in pairs]


def test_propylthiouracil_is_still_approved_on_graves_disease():
    assert "CHEMBL1518" in {entry.medicine_id for entry in engine.added_by_hand("MONDO_0005364")}
