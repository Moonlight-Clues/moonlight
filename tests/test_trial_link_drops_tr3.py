"""Ticket TR3. The TR1 + TR2 pairs go on the drop list, but only the register ones.

moonlight/tr2_unrelated_pairs.csv has 752 pairs. The drop list only works on
register-name links (linked_by = register_condition); an Open Targets link is
never dropped by it. So 101 pairs go on the list, and 651 Open Targets pairs
stay off it ("not dropped here; TR3b"). fixtures/ holds the split:
tr3_register_pairs.csv (101), tr3_open_targets_pairs.csv (651) and
tr3_keep_pairs.csv (99 pairs that must stay on their pages: 96 "related after
all", 3 "match after all"). No network.
"""

import csv
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = "TR1 + TR2, two models, 4 Dec"


def _rows(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _pairs(path):
    return [(row["disease_id"], row["nct_id"]) for row in _rows(path)]


def _load_builder():
    spec = importlib.util.spec_from_file_location(
        "build_trials", ROOT / "scripts" / "build_trials.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bt = _load_builder()
DROPS = bt.read_link_drops()
DROPPED = {(entry["disease_id"], entry["nct_id"]): entry for entry in DROPS}
ALL_752 = _pairs(ROOT / "moonlight" / "tr2_unrelated_pairs.csv")
REGISTER = _pairs(ROOT / "fixtures" / "tr3_register_pairs.csv")
OPEN_TARGETS = _pairs(ROOT / "fixtures" / "tr3_open_targets_pairs.csv")
KEEP = _rows(ROOT / "fixtures" / "tr3_keep_pairs.csv")


def test_the_752_split_into_101_register_and_651_open_targets():
    assert len(ALL_752) == 752 and len(set(ALL_752)) == 752
    assert len(REGISTER) == 101 and len(OPEN_TARGETS) == 651
    assert set(REGISTER) | set(OPEN_TARGETS) == set(ALL_752)
    assert not set(REGISTER) & set(OPEN_TARGETS)


def test_every_register_pair_is_in_the_drop_list_with_the_source_line():
    assert [pair for pair in REGISTER if pair not in DROPPED] == []
    assert [pair for pair in REGISTER if DROPPED[pair]["source"] != SOURCE] == []


def test_the_drop_list_is_the_549_old_entries_plus_the_101():
    assert len(DROPS) == 650
    assert [entry["id"] for entry in DROPS][-1] == "L-650"
    new = [entry for entry in DROPS if entry["source"] == SOURCE]
    assert [(e["disease_id"], e["nct_id"]) for e in new] == REGISTER


def test_no_open_targets_pair_from_data_tr2_is_in_the_drop_list():
    assert [pair for pair in OPEN_TARGETS if pair in DROPPED] == []


def test_the_99_keep_pairs_are_what_the_ticket_says():
    assert len(KEEP) == 99
    assert len({(row["disease_id"], row["nct_id"]) for row in KEEP}) == 99
    verdicts = [row["verdict"] for row in KEEP]
    assert verdicts.count("related_after_all") == 96
    assert verdicts.count("match_after_all") == 3


def test_none_of_the_99_keep_pairs_is_in_the_drop_list():
    assert [(row["disease_id"], row["nct_id"]) for row in KEEP
            if (row["disease_id"], row["nct_id"]) in DROPPED] == []
