"""Ticket CLUE3 (MAIN 17, 22 Dec 2026). 14 clues that push the KCNJ11 / ABCC8 channel the wrong way are left out.

Shreshth's written yes under the V2.0 freeze, given in MAIN 17. Hand list and tests only. No network.
KCNJ11 and ABCC8 form one channel. Where it is stuck open (permanent neonatal diabetes MONDO_0100164), the three
medicines that open it push the wrong way. Where it is lost (congenital isolated hyperinsulinism MONDO_0019010),
the eleven that close it and raise insulin do.
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
NDM_PERMANENT, HYPERINSULINISM, NDM = "MONDO_0100164", "MONDO_0019010", "MONDO_0016391"
# (medicine id, disease id, source)
PAIRS = [
    ("CHEMBL181", "MONDO_0100164", "https://www.ncbi.nlm.nih.gov/books/NBK1447/"),
    ("CHEMBL802", "MONDO_0100164", "https://www.ncbi.nlm.nih.gov/books/NBK1447/"),
    ("CHEMBL1159", "MONDO_0100164", "https://www.ncbi.nlm.nih.gov/books/NBK1447/"),
    ("CHEMBL1589", "MONDO_0019010", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3659902/"),
    ("CHEMBL498", "MONDO_0019010", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3659902/"),
    ("CHEMBL427216", "MONDO_0019010", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3659902/"),
    ("CHEMBL1481", "MONDO_0019010", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3659902/"),
    ("CHEMBL1073", "MONDO_0019010", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3659902/"),
    ("CHEMBL472", "MONDO_0019010", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3659902/"),
    ("CHEMBL471498", "MONDO_0019010", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3659902/"),
    ("CHEMBL783", "MONDO_0019010", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3659902/"),
    ("CHEMBL1272", "MONDO_0019010", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3659902/"),
    ("CHEMBL817", "MONDO_0019010", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3659902/"),
    ("CHEMBL782", "MONDO_0019010", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3659902/"),
]
# The 16 New clues on Neonatal diabetes mellitus MONDO_0016391 on 22 Dec 2026 (live read, /api/clues): ten
# main-box clues on KCNJ11 and ABCC8 (direction down), three on IL2RA, three in the opposite-way box.
NDM_CLUES = ['CHEMBL1073', 'CHEMBL1159', 'CHEMBL1201438', 'CHEMBL1201439', 'CHEMBL1201550', 'CHEMBL1272', 'CHEMBL1481', 'CHEMBL1589', 'CHEMBL181', 'CHEMBL427216', 'CHEMBL471498', 'CHEMBL498', 'CHEMBL782', 'CHEMBL783', 'CHEMBL802', 'CHEMBL817']
# The 24 New clues on MONDO_0100164 that stay: the closers, and the rest.
PERMANENT_STAY = ['CHEMBL1073', 'CHEMBL1201496', 'CHEMBL1201497', 'CHEMBL1201538', 'CHEMBL1201539', 'CHEMBL1201540', 'CHEMBL1201611', 'CHEMBL1201613', 'CHEMBL1201629', 'CHEMBL1201630', 'CHEMBL1201631', 'CHEMBL1201664', 'CHEMBL1272', 'CHEMBL1481', 'CHEMBL1589', 'CHEMBL2104391', 'CHEMBL2107869', 'CHEMBL427216', 'CHEMBL4594581', 'CHEMBL471498', 'CHEMBL498', 'CHEMBL782', 'CHEMBL783', 'CHEMBL817']
OPENERS_ON_HYPERINSULINISM = ("CHEMBL181", "CHEMBL802", "CHEMBL1159")


def rows():
    return json.loads(LEFT_OUT.read_text(encoding="utf-8"))


def test_the_fourteen_rows_are_on_the_list_in_the_files_shape():
    assert len(PAIRS) == 14 and len({p[:2] for p in PAIRS}) == 14
    got = [r for r in rows() if (r["medicine_id"], r["disease_id"]) in {p[:2] for p in PAIRS}]
    assert [(r["medicine_id"], r["disease_id"], r["source"]) for r in got] == PAIRS
    assert all(set(r) == {"medicine_id", "disease_id", "date", "source"} and r["date"] == "2026-12-22" for r in got)
    assert len(rows()) == 73 + 50 + 14  # the newest ticket holds the total


def test_the_engine_reads_each_pair():
    assert {p[:2] for p in PAIRS} <= engine.left_out_by_hand()


def test_the_16_clues_on_neonatal_diabetes_mellitus_are_still_shown():
    assert len(NDM_CLUES) == 16
    pairs = engine.left_out_by_hand()
    assert not [m for m in NDM_CLUES if (m, NDM) in pairs]
    assert not [p for p in pairs if p[1] == NDM]


def test_the_closers_and_the_rest_on_permanent_neonatal_diabetes_are_still_shown():
    assert len(PERMANENT_STAY) == 24
    pairs = engine.left_out_by_hand()
    assert not [m for m in PERMANENT_STAY if (m, NDM_PERMANENT) in pairs]


def test_the_three_openers_are_still_shown_on_hyperinsulinism():
    pairs = engine.left_out_by_hand()
    assert not [m for m in OPENERS_ON_HYPERINSULINISM if (m, HYPERINSULINISM) in pairs]
    assert all((m, NDM_PERMANENT) in pairs for m in OPENERS_ON_HYPERINSULINISM)  # but they are left out on the other
