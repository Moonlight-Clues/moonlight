"""Ticket CLUE1 (MAIN 17, 22 Dec 2026). Nine unsafe New clues are left out by hand (two, then seven).

Shreshth's written yes under the V2.0 freeze, given in MAIN 17. Hand list and tests only.

  Lecanemab CHEMBL3833321 on Cerebral amyloid angiopathy MONDO_0005620.
  Caplacizumab CHEMBL2109624 on Von Willebrand disease type 2B MONDO_0015629.
  Second group (seven more, nine in all): three on Laron syndrome, one on complete androgen insensitivity,
  two on chronic primary adrenal insufficiency, one on congenital hypothyroidism.

No network. The page counts (group 1 before: 10 and 26, after: 9 and 25) are checked on the built pages, not here.
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
NEW = [
    {"medicine_id": "CHEMBL3833321", "disease_id": "MONDO_0005620", "date": "2026-12-22"},
    {"medicine_id": "CHEMBL2109624", "disease_id": "MONDO_0015629", "date": "2026-12-22"},
    # second group (MAIN 17): medicines that act through the protein the disease has broken
    {"medicine_id": "CHEMBL4298185", "disease_id": "MONDO_0009877", "date": "2026-12-22"},
    {"medicine_id": "CHEMBL3707290", "disease_id": "MONDO_0009877", "date": "2026-12-22"},
    {"medicine_id": "CHEMBL4297830", "disease_id": "MONDO_0009877", "date": "2026-12-22"},
    {"medicine_id": "CHEMBL1200585", "disease_id": "MONDO_0021023", "date": "2026-12-22"},
    {"medicine_id": "CHEMBL2103784", "disease_id": "MONDO_0015129", "date": "2026-12-22"},
    {"medicine_id": "CHEMBL1201609", "disease_id": "MONDO_0015129", "date": "2026-12-22"},
    {"medicine_id": "CHEMBL1201533", "disease_id": "MONDO_0018612", "date": "2026-12-22"},
]


def rows():
    return json.loads(LEFT_OUT.read_text(encoding="utf-8"))


def test_the_nine_rows_are_on_the_list_in_the_files_shape():
    # Ticket CLUE2 (same day) adds 50 rows of its own; this test counts CLUE1's rows only.
    mine = [r for r in rows() if "CLUE2" not in r.get("source", "")]
    got = [r for r in mine if r["date"] == "2026-12-22"]
    assert [{k: v for k, v in r.items() if k != "source"} for r in got] == NEW
    assert len(mine) == 73


def test_the_engine_reads_them_as_left_out_and_only_those_pairs():
    pairs = engine.left_out_by_hand()
    for r in NEW:
        assert (r["medicine_id"], r["disease_id"]) in pairs
    # the same medicines stay on every other disease: the rule is per pair
    assert ("CHEMBL3833321", "MONDO_0015629") not in pairs
    assert ("CHEMBL2109624", "MONDO_0005620") not in pairs



def test_other_pairs_of_the_same_medicines_and_diseases_stay():
    pairs = engine.left_out_by_hand()
    # the same disease keeps its older rows, and a medicine is left out only on the disease named
    assert ("CHEMBL295698", "MONDO_0015129") in pairs
    assert ("CHEMBL2103784", "MONDO_0009877") not in pairs
    assert ("CHEMBL1201533", "MONDO_0015129") not in pairs
