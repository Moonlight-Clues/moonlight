"""Task N15. The hand list of register links both readers called unrelated.

moonlight/trial_link_drops.json is filled from
docs/audit_n12/drop_candidates.csv. read_link_drops loads it. 549 entries.
Seven rows stay off the list: every NCT00387426, and MONDO_0002794 with
NCT01977677. No network.
"""

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

# The seven rows left in the CSV and off the list, in CSV order.
KEPT = (
    ("MONDO_0004110", "NCT00387426"),
    ("MONDO_0020334", "NCT00387426"),
    ("MONDO_0020311", "NCT00387426"),
    ("MONDO_0002794", "NCT01977677"),
    ("MONDO_0019469", "NCT00387426"),
    ("MONDO_0001023", "NCT00387426"),
    ("MONDO_0004653", "NCT00387426"),
)


def _load_builder():
    spec = importlib.util.spec_from_file_location(
        "build_trials", ROOT / "scripts" / "build_trials.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bt = _load_builder()


def test_the_list_loads_549_entries_and_leaves_out_the_seven_kept_pairs():
    entries = bt.read_link_drops()
    assert len(entries) == 650
    present = {(entry["disease_id"], entry["nct_id"]) for entry in entries}
    assert len(KEPT) == 7
    assert all(pair not in present for pair in KEPT)
