"""Ticket CLUE2 (MAIN 17, 22 Dec 2026). 50 clues that push a lost protein further down are left out by hand.

Shreshth's written yes under the V2.0 freeze, given in MAIN 17. Hand list and tests only. No network.
Gene2Phenotype or Orphanet states each disease is a loss of function in the named protein.
Macimorelin (two diseases) and protirelin are diagnostic agents, never treatments.
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
PAIRS = [
    ("CHEMBL1580", "MONDO_0007064"),
    ("CHEMBL109", "MONDO_0010083"),
    ("CHEMBL1561", "MONDO_0009290"),
    ("CHEMBL476960", "MONDO_0009290"),
    ("CHEMBL235668", "MONDO_0017575"),
    ("CHEMBL1008", "MONDO_0007163"),
    ("CHEMBL473159", "MONDO_0007163"),
    ("CHEMBL4594608", "MONDO_0800027"),
    ("CHEMBL477772", "MONDO_0800027"),
    ("CHEMBL3813873", "MONDO_0800027"),
    ("CHEMBL576982", "MONDO_0800027"),
    ("CHEMBL535", "MONDO_0800027"),
    ("CHEMBL2403108", "MONDO_0015780"),
    ("CHEMBL601719", "MONDO_0015780"),
    ("CHEMBL932", "MONDO_0018852"),
    ("CHEMBL628", "MONDO_0018852"),
    ("CHEMBL629", "MONDO_0011479"),
    ("CHEMBL1113", "MONDO_0011479"),
    ("CHEMBL894", "MONDO_0011479"),
    ("CHEMBL3301621", "MONDO_0011479"),
    ("CHEMBL169901", "MONDO_0011479"),
    ("CHEMBL72", "MONDO_0011479"),
    ("CHEMBL1118", "MONDO_0011479"),
    ("CHEMBL827", "MONDO_0011479"),
    ("CHEMBL1492500", "MONDO_0011479"),
    ("CHEMBL1628227", "MONDO_0011479"),
    ("CHEMBL1175", "MONDO_0011479"),
    ("CHEMBL11", "MONDO_0011479"),
    ("CHEMBL99946", "MONDO_0011479"),
    ("CHEMBL21731", "MONDO_0011479"),
    ("CHEMBL781", "MONDO_0011479"),
    ("CHEMBL1201201", "MONDO_0011479"),
    ("CHEMBL796", "MONDO_0011479"),
    ("CHEMBL259209", "MONDO_0011479"),
    ("CHEMBL445", "MONDO_0011479"),
    ("CHEMBL900", "MONDO_0011479"),
    ("CHEMBL1201208", "MONDO_0011479"),
    ("CHEMBL668", "MONDO_0011479"),
    ("CHEMBL14370", "MONDO_0011479"),
    ("CHEMBL4301162", "MONDO_0011479"),
    ("CHEMBL1201776", "MONDO_0011479"),
    ("CHEMBL644", "MONDO_0011479"),
    ("CHEMBL637", "MONDO_0011479"),
    ("CHEMBL306700", "MONDO_0011479"),
    ("CHEMBL1201620", "MONDO_0009877"),
    ("CHEMBL1201621", "MONDO_0009877"),
    ("CHEMBL1201515", "MONDO_0009877"),
    ("CHEMBL278623", "MONDO_0015892"),
    ("CHEMBL278623", "MONDO_0019992"),
    ("CHEMBL1472", "MONDO_0018612"),
]


def rows():
    return json.loads(LEFT_OUT.read_text(encoding="utf-8"))


def test_the_fifty_rows_are_on_the_list_in_the_files_shape():
    assert len(PAIRS) == 50 and len(set(PAIRS)) == 50
    got = [r for r in rows() if r.get("source") == "DECISIONS.md 2026-12-22 CLUE2"]
    assert [(r["medicine_id"], r["disease_id"]) for r in got] == PAIRS
    assert all(set(r) == {"medicine_id", "disease_id", "date", "source"} and r["date"] == "2026-12-22" for r in got)
    assert len(rows()) == 73 + 50


def test_the_engine_reads_each_pair_and_a_medicine_is_left_out_only_on_the_disease_named():
    pairs = engine.left_out_by_hand()
    assert set(PAIRS) <= pairs
    assert ("CHEMBL278623", "MONDO_0018612") not in pairs  # macimorelin: only its two diseases
    assert ("CHEMBL1472", "MONDO_0015892") not in pairs  # protirelin: only congenital hypothyroidism
    assert ("CHEMBL1201533", "MONDO_0018612") in pairs  # CLUE1's row stays
