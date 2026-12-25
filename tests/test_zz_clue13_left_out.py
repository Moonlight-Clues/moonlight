"""Ticket CLUE13 (MAIN 17, 25 Dec 2026). Wrong-way clues left out on four too-much pages.

Safety fix under the V2.0 freeze. Hand list and tests only. No network.
Eight insulin-raising tablets that close KCNJ11 (with ABCC8, the same channel) and raise
insulin release, on familial hyperinsulinism, hyperinsulinemic hypoglycemia and
hyperinsulinism. Thyrotropin alfa, which stimulates the thyroid through TSHR, on
hyperthyroidism.

  Gliclazide CHEMBL427216, glimepiride CHEMBL1481, glipizide CHEMBL1073,
    glyburide CHEMBL472, mitiglinide CHEMBL471498, nateglinide CHEMBL783,
    repaglinide CHEMBL1272, tolazamide CHEMBL817
  on familial hyperinsulinism MONDO_0017182,
     hyperinsulinemic hypoglycemia MONDO_0005803,
     hyperinsulinism MONDO_0002177.
  Thyrotropin alfa CHEMBL1201533 on hyperthyroidism MONDO_0004425.

Left shown: acetohexamide, chlorpropamide and tolbutamide (no current DailyMed, EMA or
PMDA label), bovine thyrotropin (no current DailyMed, EMA or PMDA label), diazoxide,
minoxidil and pinacidil, and every other New clue on these pages. The same eight tablets
stay left out on congenital isolated hyperinsulinism MONDO_0019010 from CLUE3.
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
FAMILIAL = "MONDO_0017182"
HH = "MONDO_0005803"
HI = "MONDO_0002177"
HYPERTHYROID = "MONDO_0004425"
SRC_FAMILIAL = "https://medlineplus.gov/genetics/condition/congenital-hyperinsulinism/"
SRC_HH = "https://api-evsrest.nci.nih.gov/api/v1/concept/ncit/C131425?include=full"
SRC_HI = "https://api-evsrest.nci.nih.gov/api/v1/concept/ncit/C113104?include=full"
SRC_HYPERTHYROID = "https://medlineplus.gov/hyperthyroidism.html"
# Ticket order, without the three tablets that have no current DailyMed, EMA or PMDA label.
INSULIN = [
    "CHEMBL427216",  # gliclazide
    "CHEMBL1481",    # glimepiride
    "CHEMBL1073",    # glipizide
    "CHEMBL472",     # glyburide
    "CHEMBL471498",  # mitiglinide
    "CHEMBL783",     # nateglinide
    "CHEMBL1272",    # repaglinide
    "CHEMBL817",     # tolazamide
]
# (medicine id, disease id, source)
PAIRS = (
    [(m, FAMILIAL, SRC_FAMILIAL) for m in INSULIN]
    + [(m, HH, SRC_HH) for m in INSULIN]
    + [(m, HI, SRC_HI) for m in INSULIN]
    + [("CHEMBL1201533", HYPERTHYROID, SRC_HYPERTHYROID)]
)
# Rows already on the list for these medicines, before this ticket.
OLDER = {
    ("CHEMBL427216", "MONDO_0019010"),
    ("CHEMBL1481", "MONDO_0019010"),
    ("CHEMBL1073", "MONDO_0019010"),
    ("CHEMBL472", "MONDO_0019010"),
    ("CHEMBL471498", "MONDO_0019010"),
    ("CHEMBL783", "MONDO_0019010"),
    ("CHEMBL1272", "MONDO_0019010"),
    ("CHEMBL817", "MONDO_0019010"),
    ("CHEMBL1201533", "MONDO_0005364"),
    ("CHEMBL1201533", "MONDO_0018612"),
}
# No current DailyMed, EMA or PMDA label: left shown.
NO_LABEL = ["CHEMBL1589", "CHEMBL498", "CHEMBL782", "CHEMBL1201532"]
# Ticket: do not touch these on any page.
UNTOUCHED = ["CHEMBL181", "CHEMBL802", "CHEMBL1159"]  # diazoxide, minoxidil, pinacidil
PAGES = (FAMILIAL, HH, HI, HYPERTHYROID)


def rows():
    return json.loads(LEFT_OUT.read_text(encoding="utf-8"))


def test_the_rows_are_on_the_list_in_the_files_shape():
    assert len(PAIRS) == 25 and len({p[:2] for p in PAIRS}) == 25
    got = [r for r in rows() if (r["medicine_id"], r["disease_id"]) in {p[:2] for p in PAIRS}]
    assert [(r["medicine_id"], r["disease_id"], r["source"]) for r in got] == PAIRS
    assert all(set(r) == {"medicine_id", "disease_id", "date", "source"} and r["date"] == "2026-12-25" for r in got)
    # CLUE15 holds the total now, as CLUE13 held it after CLUE12B.


def test_the_engine_reads_each_pair():
    assert {p[:2] for p in PAIRS} <= engine.left_out_by_hand()


def test_none_of_these_medicines_is_left_out_on_any_other_disease_by_this_ticket():
    pairs = engine.left_out_by_hand()
    named = {p[:2] for p in PAIRS}
    medicines = {p[0] for p in PAIRS}
    extra = [(m, d) for m, d in pairs if m in medicines and (m, d) not in named and (m, d) not in OLDER]
    assert extra == []


def test_the_groups_this_ticket_did_not_add_stay_shown():
    pairs = engine.left_out_by_hand()
    stay = [(d, m) for d in PAGES for m in NO_LABEL + UNTOUCHED]
    # CLUE15 left thyrotropin out on hyperthyroidism; it still stays on the other pages.
    stay = [pair for pair in stay if pair != (HYPERTHYROID, "CHEMBL1201532")]
    # CLUE18 left the three no-label tablets out on familial hyperinsulinism.
    stay = [pair for pair in stay if pair not in {
        (FAMILIAL, "CHEMBL1589"), (FAMILIAL, "CHEMBL498"), (FAMILIAL, "CHEMBL782")}]
    assert not [pair for pair in stay if (pair[1], pair[0]) in pairs]


def test_familial_hyperinsulinism_page():
    pairs = engine.left_out_by_hand()
    assert all((m, FAMILIAL) in pairs for m in INSULIN)
    # CLUE18 left acetohexamide, chlorpropamide and tolbutamide out here.
    assert all((m, FAMILIAL) in pairs for m in ("CHEMBL1589", "CHEMBL498", "CHEMBL782"))
    assert not [(m, FAMILIAL) in pairs for m in UNTOUCHED + ["CHEMBL1201532"] if (m, FAMILIAL) in pairs]
    assert ("CHEMBL1201533", FAMILIAL) not in pairs


def test_hyperinsulinemic_hypoglycemia_page():
    pairs = engine.left_out_by_hand()
    assert all((m, HH) in pairs for m in INSULIN)
    assert not [(m, HH) in pairs for m in NO_LABEL + UNTOUCHED if (m, HH) in pairs]
    assert ("CHEMBL1201533", HH) not in pairs


def test_hyperinsulinism_page():
    pairs = engine.left_out_by_hand()
    assert all((m, HI) in pairs for m in INSULIN)
    assert not [(m, HI) in pairs for m in NO_LABEL + UNTOUCHED if (m, HI) in pairs]
    assert ("CHEMBL1201533", HI) not in pairs


def test_hyperthyroidism_page():
    pairs = engine.left_out_by_hand()
    assert ("CHEMBL1201533", HYPERTHYROID) in pairs
    assert ("CHEMBL1201532", HYPERTHYROID) in pairs  # CLUE15
    assert not [(m, HYPERTHYROID) in pairs for m in INSULIN + UNTOUCHED if (m, HYPERTHYROID) in pairs]
