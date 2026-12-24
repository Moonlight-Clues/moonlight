"""Ticket CLUE11 (MAIN 17, 24 Dec 2026). One wrong-way New clue left out on epilepsy with myoclonic atonic seizures.

Safety fix under the V2.0 freeze. Hand list and tests only. No network.
Gene2Phenotype G2P00319 records SLC6A1 with this disease, loss of function, confidence definitive.
Tiagabine's label says it blocks GABA uptake, which raises GABA signalling at SLC6A1.

  Tiagabine CHEMBL1027 on epilepsy with myoclonic atonic seizures MONDO_0014633.

Left shown: every other New clue on this page, and tiagabine on every other disease.
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
TIAGABINE, EMAS = "CHEMBL1027", "MONDO_0014633"
SRC = "https://www.ebi.ac.uk/gene2phenotype/lgd/G2P00319"
# (medicine id, disease id, source)
PAIRS = [("CHEMBL1027", EMAS, SRC)]
# Rows already on the list for this medicine, before this ticket.
OLDER = set()
# Other New clues on this page, and this ticket adds none of them.
STAY = [
    (EMAS, "CHEMBL79"),  # lidocaine
    (EMAS, "CHEMBL741"),  # lamotrigine
]


def rows():
    return json.loads(LEFT_OUT.read_text(encoding="utf-8"))


def test_the_rows_are_on_the_list_in_the_files_shape():
    assert len(PAIRS) == 1 and len({p[:2] for p in PAIRS}) == 1
    got = [r for r in rows() if (r["medicine_id"], r["disease_id"]) in {p[:2] for p in PAIRS}]
    assert [(r["medicine_id"], r["disease_id"], r["source"]) for r in got] == PAIRS
    assert all(set(r) == {"medicine_id", "disease_id", "date", "source"} and r["date"] == "2026-12-24" for r in got)
    assert len(rows()) == 73 + 50 + 14 + 14 + 43 + 16 + 10 + 23 + 21 + 22 + 1  # the newest ticket holds the total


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
    assert not [pair for pair in STAY if (pair[1], pair[0]) in pairs]
