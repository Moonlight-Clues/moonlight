"""Ticket TR3. The 752 pairs both models called unrelated (TR1 + TR2) go on the drop list.

moonlight/tr2_unrelated_pairs.csv (disease_id,nct_id; 752 rows) is the input.
Every row must be in moonlight/trial_link_drops.json with the source line
"TR1 + TR2, two models, 4 Dec". fixtures/tr3_keep_pairs.csv holds 99 pairs
that must stay on their pages (96 "related after all", 3 "match after all"):
none of them may be in the drop list. No network.
"""

import csv
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = "TR1 + TR2, two models, 4 Dec"


def _rows(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _load_builder():
    spec = importlib.util.spec_from_file_location(
        "build_trials", ROOT / "scripts" / "build_trials.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bt = _load_builder()
DROPS = bt.read_link_drops()
DROPPED = {(entry["disease_id"], entry["nct_id"]): entry for entry in DROPS}
CSV_PAIRS = [(row["disease_id"], row["nct_id"])
             for row in _rows(ROOT / "moonlight" / "tr2_unrelated_pairs.csv")]
KEEP = _rows(ROOT / "fixtures" / "tr3_keep_pairs.csv")


def test_the_csv_has_752_distinct_rows():
    assert len(CSV_PAIRS) == 752
    assert len(set(CSV_PAIRS)) == 752


def test_every_row_of_the_csv_is_in_the_drop_list_with_the_source_line():
    missing = [pair for pair in CSV_PAIRS if pair not in DROPPED]
    assert missing == []
    wrong_source = [pair for pair in CSV_PAIRS if DROPPED[pair]["source"] != SOURCE]
    assert wrong_source == []


def test_the_99_keep_pairs_are_what_the_ticket_says():
    assert len(KEEP) == 99
    assert len({(row["disease_id"], row["nct_id"]) for row in KEEP}) == 99
    verdicts = [row["verdict"] for row in KEEP]
    assert verdicts.count("related_after_all") == 96
    assert verdicts.count("match_after_all") == 3


def test_none_of_the_99_keep_pairs_is_in_the_drop_list():
    on_the_list = [(row["disease_id"], row["nct_id"]) for row in KEEP
                   if (row["disease_id"], row["nct_id"]) in DROPPED]
    assert on_the_list == []
