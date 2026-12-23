"""Ticket CLUE4 (MAIN 17, 22 Dec 2026). Fourteen insulin medicines are left out of congenital isolated hyperinsulinism.

Shreshth's written yes under the V2.0 freeze, given in MAIN 17. Hand list and tests only. No network.
MONDO_0019010 is too much insulin, and the fourteen reach it as New clues through INSR. On permanent neonatal
diabetes MONDO_0100164, insulin is the standard treatment, so the same fourteen stay shown there.
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
HYPERINSULINISM, NDM_PERMANENT = "MONDO_0019010", "MONDO_0100164"
SOURCE = "https://pmc.ncbi.nlm.nih.gov/articles/PMC3659902/"
INSULINS = ['CHEMBL1201496', 'CHEMBL1201664', 'CHEMBL2107869', 'CHEMBL2104391', 'CHEMBL1201497', 'CHEMBL1201613', 'CHEMBL1201631', 'CHEMBL4594581', 'CHEMBL1201538', 'CHEMBL1201611', 'CHEMBL1201539', 'CHEMBL1201629', 'CHEMBL1201630', 'CHEMBL1201540']
# Still shown on MONDO_0019010 (22 Dec 2026): diazoxide, minoxidil, pinacidil, glucagon, glucagon hydrochloride,
# metreleptin, revumenib. The count there goes 21 to 7.
STAY = ['CHEMBL181', 'CHEMBL802', 'CHEMBL1159', 'CHEMBL5314341', 'CHEMBL5314342', 'CHEMBL2107857', 'CHEMBL4650827']


def rows():
    return json.loads(LEFT_OUT.read_text(encoding="utf-8"))


def test_the_fourteen_rows_are_on_the_list_in_the_files_shape():
    assert len(INSULINS) == 14 and len(set(INSULINS)) == 14
    got = [r for r in rows() if r.get("source") == SOURCE and r["medicine_id"] in INSULINS]
    assert [(r["medicine_id"], r["disease_id"]) for r in got] == [(m, HYPERINSULINISM) for m in INSULINS]
    assert all(set(r) == {"medicine_id", "disease_id", "date", "source"} and r["date"] == "2026-12-22" for r in got)
    assert len(rows()) == 73 + 50 + 14 + 14  # the newest ticket holds the total


def test_the_engine_reads_each_pair():
    pairs = engine.left_out_by_hand()
    assert {(m, HYPERINSULINISM) for m in INSULINS} <= pairs


def test_the_same_fourteen_are_still_shown_on_permanent_neonatal_diabetes():
    pairs = engine.left_out_by_hand()
    assert not [m for m in INSULINS if (m, NDM_PERMANENT) in pairs]


def test_the_seven_others_are_still_shown_on_hyperinsulinism():
    assert len(STAY) == 7
    pairs = engine.left_out_by_hand()
    assert not [m for m in STAY if (m, HYPERINSULINISM) in pairs]
