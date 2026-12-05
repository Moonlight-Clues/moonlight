"""Ticket G19. A hand list of register-name trial links to leave out.

moonlight/trial_link_drops.json: entries {id, disease_id, nct_id, reason,
source, date}. scripts/build_trials.py leaves out a register-name link
(linked_by = 1) that is on the list. An Open Targets link is never dropped by
it. If a dropped link was the only reason a trial was added to the file, the
trial is left out too. The file starts empty. No network.
"""

import importlib.util
import json
import pathlib
import sqlite3

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE = ROOT / "moonlight" / "trial_link_drops.json"


def _load_builder():
    spec = importlib.util.spec_from_file_location("build_trials", ROOT / "scripts" / "build_trials.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bt = _load_builder()

D1, D2 = "MONDO_0000001", "MONDO_0000002"
OT_TRIAL, ADDED_ONLY, ADDED_TWICE = "NCT00000001", "NCT00000002", "NCT00000003"


def _entry(n, disease, nct, **over):
    row = {"id": f"L-{n:03d}", "disease_id": disease, "nct_id": nct,
           "reason": "The trial is about another condition.",
           "source": "https://clinicaltrials.gov/study/" + nct, "date": "2026-12-03"}
    row.update(over)
    return row


def _write(tmp_path, entries):
    path = tmp_path / "drops.json"
    path.write_text(json.dumps(entries), encoding="utf-8")
    return path


# ---------------------------------------------------------------- the real file

def test_the_file_loads_and_is_well_formed():
    entries = bt.read_link_drops()
    assert [entry["id"] for entry in entries] == [f"L-{number:03d}" for number in range(1, 651)]
    pairs = [(entry["disease_id"], entry["nct_id"]) for entry in entries]
    assert len(pairs) == len(set(pairs))


# ---------------------------------------------------------------- the loader

def test_a_good_list_is_read_in_file_order(tmp_path):
    rows = [_entry(1, D1, ADDED_ONLY), _entry(2, D2, OT_TRIAL)]
    assert bt.read_link_drops(_write(tmp_path, rows)) == rows


@pytest.mark.parametrize("bad", [
    {"reason": ""}, {"reason": "  "}, {"source": ""}, {"source": None},
    {"date": "2026-13-45"}, {"date": ""}, {"id": ""}, {"nct_id": "nct1"},
    {"disease_id": ""},
])
def test_a_bad_entry_is_refused(tmp_path, bad):
    with pytest.raises(ValueError):
        bt.read_link_drops(_write(tmp_path, [_entry(1, D1, ADDED_ONLY, **bad)]))


@pytest.mark.parametrize("missing", ["reason", "source", "id", "date", "nct_id", "disease_id"])
def test_a_missing_field_is_refused(tmp_path, missing):
    row = _entry(1, D1, ADDED_ONLY)
    del row[missing]
    with pytest.raises(ValueError):
        bt.read_link_drops(_write(tmp_path, [row]))


def test_an_extra_field_is_refused(tmp_path):
    with pytest.raises(ValueError):
        bt.read_link_drops(_write(tmp_path, [_entry(1, D1, ADDED_ONLY, doctor="x")]))


def test_the_same_pair_twice_is_refused(tmp_path):
    rows = [_entry(1, D1, ADDED_ONLY), _entry(2, D1, ADDED_ONLY)]
    with pytest.raises(ValueError):
        bt.read_link_drops(_write(tmp_path, rows))


def test_the_same_id_twice_is_refused(tmp_path):
    rows = [_entry(1, D1, ADDED_ONLY), _entry(1, D2, ADDED_ONLY)]
    with pytest.raises(ValueError):
        bt.read_link_drops(_write(tmp_path, rows))


def test_the_same_trial_for_two_diseases_is_fine(tmp_path):
    rows = [_entry(1, D1, ADDED_ONLY), _entry(2, D2, ADDED_ONLY)]
    assert len(bt.read_link_drops(_write(tmp_path, rows))) == 2


def test_a_list_that_is_not_a_list_is_refused(tmp_path):
    with pytest.raises(ValueError):
        bt.read_link_drops(_write(tmp_path, {"a": 1}))


# ---------------------------------------------------------------- the rule

def _links():
    """Register links kept by keep_register_links, and the trials it added."""
    kept = [(D1, OT_TRIAL), (D1, ADDED_ONLY), (D1, ADDED_TWICE), (D2, ADDED_TWICE)]
    return kept, [ADDED_ONLY, ADDED_TWICE]


def test_a_listed_link_is_gone_from_the_built_links():
    kept, extra = _links()
    kept, extra = bt.drop_register_links(kept, extra, [_entry(1, D1, OT_TRIAL)])
    links = bt.all_links([], kept)
    assert (D1, OT_TRIAL, bt.LINK_REGISTER_CONDITION) not in links


def test_a_trial_added_only_by_a_dropped_link_is_left_out_too():
    kept, extra = _links()
    kept, extra = bt.drop_register_links(kept, extra, [_entry(1, D1, ADDED_ONLY)])
    assert ADDED_ONLY not in extra
    assert all(nct != ADDED_ONLY for _, nct in kept)


def test_a_trial_added_by_two_links_stays_while_one_remains():
    kept, extra = _links()
    kept, extra = bt.drop_register_links(kept, extra, [_entry(1, D1, ADDED_TWICE)])
    assert ADDED_TWICE in extra and (D2, ADDED_TWICE) in kept
    kept, extra = bt.drop_register_links(kept, extra, [_entry(2, D2, ADDED_TWICE)])
    assert ADDED_TWICE not in extra


def test_an_open_targets_link_with_the_same_pair_stays():
    kept, extra = _links()
    kept, extra = bt.drop_register_links(kept, extra, [_entry(1, D1, OT_TRIAL)])
    links = bt.all_links([(D1, OT_TRIAL)], kept)
    assert (D1, OT_TRIAL, bt.LINK_OPEN_TARGETS) in links
    # and the trial is not an added one, so it stays in the file
    assert OT_TRIAL not in extra


def test_an_empty_list_changes_nothing():
    kept, extra = _links()
    assert bt.drop_register_links(kept, extra, []) == (kept, extra)


# ---------------------------------------------------------------- the built file

META = {"run_date": "2026-12-01", "ot_release": "26.09", "ot_source": "s",
        "ctgov_api_version": "2", "ctgov_data_timestamp": "t", "compression": "c",
        "counts": "{}", "countries_read_date": "2026-12-01",
        "countries_data_timestamp": "t", "countries_counts": None}


def _rows(*ncts):
    return [(nct, "2020-01-01", "2020-02-01", b"x", "[]") for nct in ncts]


def _write_file(path, kept, extra, drops, open_targets=()):
    kept, extra = bt.drop_register_links(kept, extra, drops)
    links = bt.all_links(open_targets, kept)
    bt.write_rows(path, _rows(OT_TRIAL, *extra), b"zdict", dict(META), links)
    return path


def _links_in(path):
    con = sqlite3.connect(str(path))
    try:
        return (con.execute("SELECT disease_id, nct_id, linked_by FROM study_diseases "
                            "ORDER BY 1, 2").fetchall(),
                [r[0] for r in con.execute("SELECT nct_id FROM studies ORDER BY 1")])
    finally:
        con.close()


def test_a_listed_link_is_absent_from_the_built_file(tmp_path):
    kept, extra = _links()
    out = _write_file(tmp_path / "a.sqlite", kept, extra, [_entry(1, D1, ADDED_ONLY)])
    links, studies = _links_in(out)
    assert all((d, n) != (D1, ADDED_ONLY) for d, n, _ in links)
    assert ADDED_ONLY not in studies


def test_an_open_targets_link_with_the_same_pair_stays_in_the_built_file(tmp_path):
    kept, extra = _links()
    out = _write_file(tmp_path / "b.sqlite", kept, extra, [_entry(1, D1, OT_TRIAL)],
                      open_targets=[(D1, OT_TRIAL)])
    links, studies = _links_in(out)
    assert (D1, OT_TRIAL, bt.LINK_CODES[bt.LINK_OPEN_TARGETS]) in links
    assert OT_TRIAL in studies


def test_an_empty_list_gives_a_byte_identical_file(tmp_path):
    kept, extra = _links()
    plain = tmp_path / "plain.sqlite"
    links = bt.all_links([(D1, OT_TRIAL)], kept)
    bt.write_rows(plain, _rows(OT_TRIAL, *extra), b"zdict", dict(META), links)
    through = _write_file(tmp_path / "through.sqlite", kept, extra, [],
                          open_targets=[(D1, OT_TRIAL)])
    assert plain.read_bytes() == through.read_bytes()


# ---------------------------------------------------------------- the guard

def test_the_list_is_under_the_append_only_guard():
    import sys
    sys.path.insert(0, str(ROOT / "tests"))
    from hand_ids import IDENTITY, hand_list_entries
    assert IDENTITY["trial_link_drops"] == ("disease_id", "nct_id")
    entries = hand_list_entries("trial_link_drops")
    assert len(entries) == 650
    snapshot = json.loads((ROOT / "fixtures" / "hand_lists_snapshot.json").read_text(encoding="utf-8"))
    assert snapshot["trial_link_drops"] == [
        {"disease_id": entry["disease_id"], "nct_id": entry["nct_id"]} for entry in entries]
