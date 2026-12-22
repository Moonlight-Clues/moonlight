"""Ticket CLUE1 (MAIN 17, 22 Dec 2026). Two unsafe New clues are left out by hand.

Shreshth's written yes under the V2.0 freeze, given in MAIN 17. Hand list and tests only.

  Lecanemab CHEMBL3833321 on Cerebral amyloid angiopathy MONDO_0005620.
  Caplacizumab CHEMBL2109624 on Von Willebrand disease type 2B MONDO_0015629.

No network. The page counts (before: 10 and 26; after: 9 and 25) are checked on the built pages, not here.
"""

import json
import pathlib

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEFT_OUT = ROOT / "moonlight" / "left_out.json"
NEW = [
    {"medicine_id": "CHEMBL3833321", "disease_id": "MONDO_0005620", "date": "2026-12-22"},
    {"medicine_id": "CHEMBL2109624", "disease_id": "MONDO_0015629", "date": "2026-12-22"},
]


def rows():
    return json.loads(LEFT_OUT.read_text(encoding="utf-8"))


def test_the_two_rows_are_on_the_list_in_the_files_shape():
    got = [r for r in rows() if r["date"] == "2026-12-22"]
    assert [{k: v for k, v in r.items() if k != "source"} for r in got] == NEW
    assert len(rows()) == 66


def test_the_engine_reads_them_as_left_out_and_only_those_pairs():
    pairs = engine.left_out_by_hand()
    for r in NEW:
        assert (r["medicine_id"], r["disease_id"]) in pairs
    # the same medicines stay on every other disease: the rule is per pair
    assert ("CHEMBL3833321", "MONDO_0015629") not in pairs
    assert ("CHEMBL2109624", "MONDO_0005620") not in pairs

