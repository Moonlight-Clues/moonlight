"""Ticket CLUE20 (MAIN 17, 26 Dec 2026). Wrong-way clues left out on Brugada syndrome.

Safety fix under the V2.0 freeze. Hand list and tests only. No network.
The 52 pairs CLUE19 read as the wrong way on SCN5A, the L-type calcium
channel / CACNA1C, HCN4 (ivabradine) and amiodarone, on Brugada syndrome
MONDO_0015263.

Left shown: every other New clue on this page. The gabapentinoids,
quinidine, and the cannot-tell rows are not added.
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
BRUGADA = "MONDO_0015263"
# Ticket order. (medicine id, disease id, source)
PAIRS = [
    ("CHEMBL184412", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/34742919/"),
    ("CHEMBL1086", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL220492", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/34742919/"),
    ("CHEMBL1077896", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL750", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/34742919/"),
    ("CHEMBL744", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/34742919/"),
    ("CHEMBL315985", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL558", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL1194", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL1404", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/34742919/"),
    ("CHEMBL3989949", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/34742919/"),
    ("CHEMBL698", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL1201754", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/34742919/"),
    ("CHEMBL900", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/34742919/"),
    ("CHEMBL1201336", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL1093", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL1179047", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL1087", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL1200", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL1095", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/34742919/"),
    ("CHEMBL861", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/34742919/"),
    ("CHEMBL856", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/34742919/"),
    ("CHEMBL492", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL1075", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL918", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/34742919/"),
    ("CHEMBL1196", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL1762", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL1201242", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL1195", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL1201217", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL1197", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL1491", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL193", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL6966", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
    ("CHEMBL23", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL1484", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL1480", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL1237132", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL1428", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL1008", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL1648", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL2111097", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL250270", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL452076", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL475534", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL473159", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL1726", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL1275868", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL43064", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL460291", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL471737", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/29959160/"),
    ("CHEMBL633", BRUGADA, "https://pubmed.ncbi.nlm.nih.gov/19716089/"),
]
KEYS = {"medicine_id", "disease_id", "date", "source"}
PREVIOUS_LAST = ("CHEMBL4297507", "MONDO_0007964")  # delgocitinib, CLUE18


def rows():
    return json.loads(LEFT_OUT.read_text(encoding="utf-8"))


def test_the_52_pairs_are_on_the_list_and_the_total_is_591():
    assert len(PAIRS) == 52 and len({p[:2] for p in PAIRS}) == 52
    present = {(r["medicine_id"], r["disease_id"]) for r in rows()}
    missing = [p[:2] for p in PAIRS if p[:2] not in present]
    assert missing == []
    assert len(rows()) == 591


def test_the_rows_are_on_the_list_in_the_files_shape():
    assert len(PAIRS) == 52 and len({p[:2] for p in PAIRS}) == 52
    got = [r for r in rows() if (r["medicine_id"], r["disease_id"]) in {p[:2] for p in PAIRS}]
    assert [(r["medicine_id"], r["disease_id"], r["source"]) for r in got] == PAIRS
    assert all(set(r) == KEYS and r["date"] == "2026-12-26" for r in got)
    assert [(r["medicine_id"], r["disease_id"], r["source"]) for r in rows()[-52:]] == PAIRS
    assert (rows()[-53]["medicine_id"], rows()[-53]["disease_id"]) == PREVIOUS_LAST
    assert len(rows()) == 591  # the newest ticket holds the total


def test_the_engine_reads_each_pair():
    assert {p[:2] for p in PAIRS} <= engine.left_out_by_hand()
    assert {p[0] for p in PAIRS} <= engine.pushes_wrong_way(BRUGADA)
