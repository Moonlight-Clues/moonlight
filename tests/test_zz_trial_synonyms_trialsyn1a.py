"""Ticket TRIALSYN1a. scripts/trial_synonyms_report.py on made-up names only.
No network, no real file: the register's conditions are plain dicts."""

import csv
import pathlib
import socket
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import trial_synonyms_report as t  # noqa: E402

# Made-up diseases. D1 and D2 both claim "bluefin fever"; D3's "flu" is too short;
# D4's synonym is the own name of D5; D1 also has an accented synonym.
ROWS = [
    {"id": "X_1", "name": "Zorbitis", "exactSynonyms": ["Zorb Syndrome", "Bluefin Fever", "Flu", "Ménière Zorb"]},
    {"id": "X_2", "name": "Quillosis", "exactSynonyms": ["bluefin fever", "Quill Disease"]},
    {"id": "X_3", "name": "Plenk Disease", "exactSynonyms": ["Flu", "plenk", "Plenk Disease"]},
    {"id": "X_4", "name": "Ravelitis", "exactSynonyms": ["Marl Syndrome"]},
    {"id": "X_5", "name": "Marl Syndrome", "exactSynonyms": []},
    {"id": "X_6", "name": "Unlisted Thing", "exactSynonyms": ["Hidden Name"]},
]
LISTED = {"X_1", "X_2", "X_3", "X_4", "X_5"}
NAMES = {row["id"]: row["name"] for row in ROWS}


def test_a_short_synonym_is_dropped():
    assert "flu" not in t.clean_synonyms(ROWS[0])
    assert t.clean_synonyms({"exactSynonyms": ["abcd", "abcde", " ABCDE "]}) == {"abcde": "abcde"}


def test_the_job_rule_cleans_accents_and_case():
    assert t.clean_synonyms(ROWS[0])["meniere zorb"] == "Ménière Zorb"


def test_only_exact_synonyms_are_read():
    row = {"id": "X_9", "name": "Nine", "exactSynonyms": ["exact name"], "relatedSynonyms": ["related one"],
           "broadSynonyms": ["broad one"], "narrowSynonyms": ["narrow one"]}
    index, shared = t.synonym_index([row], {"X_9"})
    assert set(index) == {"exact name"} and not shared


def test_a_shared_synonym_is_listed_and_linked_to_nobody():
    index, shared = t.synonym_index(ROWS, LISTED)
    assert shared["bluefin fever"] == ["X_1", "X_2"]
    assert "bluefin fever" not in index
    matches = t.synonym_matches({"NCT1": ["Bluefin fever"]}, index)
    assert matches == []


def test_a_synonym_that_is_another_diseases_own_name_is_shared_too():
    index, shared = t.synonym_index(ROWS, LISTED)
    assert shared["marl syndrome"] == ["X_4", "X_5"]
    assert "marl syndrome" not in index


def test_a_synonym_that_is_only_its_own_name_is_not_a_second_claim():
    index, shared = t.synonym_index(ROWS, LISTED)
    assert "plenk disease" not in shared and "plenk disease" not in index
    assert "plenk" in index  # 5 characters is kept


def test_an_unlisted_disease_gets_no_link_but_still_counts_for_sharing():
    index, _ = t.synonym_index(ROWS, LISTED)
    assert "hidden name" not in index
    more = ROWS + [{"id": "X_7", "name": "Seven", "exactSynonyms": ["hidden name"]}]
    index, shared = t.synonym_index(more, LISTED)
    assert shared["hidden name"] == ["X_6", "X_7"] and "hidden name" not in index


def test_matches_keep_the_condition_as_written_and_the_synonym_as_written():
    index, _ = t.synonym_index(ROWS, LISTED)
    found = t.synonym_matches({"NCT1": ["MENIERE ZORB", "something else"], "NCT2": None}, index)
    assert found == [("X_1", "NCT1", "MENIERE ZORB", "Ménière Zorb")]


def test_a_short_condition_never_matches():
    index, _ = t.synonym_index(ROWS, LISTED)
    assert t.synonym_matches({"NCT1": ["flu", "Flu"]}, index) == []


def test_new_links_leave_out_exact_name_matches_and_links_the_file_has():
    matches = [("X_1", "NCT1", "zorb syndrome", "Zorb Syndrome"),
               ("X_1", "NCT2", "zorb syndrome", "Zorb Syndrome"),
               ("X_1", "NCT3", "zorb syndrome", "Zorb Syndrome"),
               ("X_1", "NCT4", "zorb syndrome", "Zorb Syndrome")]
    register = {"NCT1": {"status": "RECRUITING"}, "NCT2": {"status": "COMPLETED"},
                "NCT3": {"status": "COMPLETED"}, "NCT4": {"status": "COMPLETED"}}
    rows, counts = t.new_matches(matches, exact={("X_1", "NCT1")}, in_file={("X_1", "NCT2")},
                                 register=register, trials_in_file={"NCT3"})
    assert [r[1] for r in rows] == ["NCT3"]  # NCT1 exact, NCT2 already linked, NCT4 completed and not in file
    assert counts["pairs_matched"] == 4 and counts["pairs_already_exact_name"] == 1
    assert counts["pairs_beyond_exact_name"] == 3 and counts["pairs_new"] == 2
    assert counts["pairs_new_kept"] == 1 and counts["pairs_new_not_kept"] == 1
    assert counts["diseases_gaining"] == 1 and counts["trials_gaining"] == 1


def test_a_recruiting_trial_outside_the_file_is_kept():
    rows, counts = t.new_matches([("X_1", "NCT9", "c", "s")], [], [], {"NCT9": {"status": "RECRUITING"}}, set())
    assert counts["pairs_new_kept"] == 1 and rows


def test_first_takes_ids_or_names_and_goes_first():
    assert t.first_ids(["X_2", "  zorbitis ", "nothing"], NAMES) == {"X_2", "X_1"}
    rows = [("X_1", "N1", "c", "s"), ("X_2", "N2", "c", "s"), ("X_3", "N3", "c", "s")]
    ordered = t.order_rows(rows, {"X_3"}, NAMES)
    assert [r[0] for r in ordered] == ["X_3", "X_2", "X_1"]
    assert ordered[0] == ("X_3", "Plenk Disease", "N3", "c", "s")


def test_first_file_is_read_with_comments(tmp_path):
    file = tmp_path / "first.txt"
    file.write_text("X_2  # a comment\n\nZorbitis\n", encoding="utf-8")
    assert t.read_first([str(file), "X_5"]) == ["X_2", "Zorbitis", "X_5"]


def test_the_opening_tab_reading():
    assert t.opening_tab(3, 5) == "approved"
    assert t.opening_tab(0, 2) == "trials"
    assert t.opening_tab(0, 0) == "empty"
    pages = {"X_1": {"approved_main": 0, "trials_tab": 0}, "X_2": {"approved_main": 0, "trials_tab": 4},
             "X_3": {"approved_main": 2, "trials_tab": 0}}
    out = t.pages_that_would_open_on_trials({"X_1", "X_2", "X_3", "X_9"}, pages)
    assert out == {"approved_empty": ["X_1", "X_2"], "already_open_on_trials": ["X_2"], "not_listed": ["X_9"]}


def test_the_summary_has_counts_and_no_percent_sign():
    index, shared = t.synonym_index(ROWS, LISTED)
    counts = {k: 1 for k in ("pairs_matched", "pairs_already_exact_name", "pairs_beyond_exact_name",
                              "pairs_beyond_exact_name_already_in_file", "pairs_new", "pairs_new_not_kept",
                              "pairs_new_kept", "rows_new_kept", "diseases_gaining", "trials_gaining")}
    opening = {"approved_empty": ["X_1"], "already_open_on_trials": [], "not_listed": []}
    text = t.summary_text(counts, shared, NAMES, opening, {"X_1"}, ["nothing"], 1, "26.12", "2026-12-07", 5, 3, 1)
    assert "%" not in text
    assert "bluefin fever: X_1 (Zorbitis), X_2 (Quillosis)" in text
    assert "not found: nothing" in text and "FIRST1" in text


def test_the_csv_has_the_five_columns(tmp_path):
    out = tmp_path / "a" / "x.csv"
    t.write_csv(out, [("X_1", "Zorbitis", "NCT1", "Zorb Syndrome", "Zorb Syndrome")])
    rows = list(csv.reader(out.open(encoding="utf-8")))
    assert rows[0] == ["disease_id", "disease_name", "trial_id", "condition", "synonym"] and len(rows) == 2


def test_nothing_here_opens_a_network_connection(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("network used")
    monkeypatch.setattr(socket, "create_connection", refuse)
    index, shared = t.synonym_index(ROWS, LISTED)
    t.new_matches(t.synonym_matches({"NCT1": ["zorb syndrome"]}, index), [], [], {"NCT1": {"status": "RECRUITING"}}, set())


def test_top_synonyms_count_distinct_trials_and_rank_by_it():
    rows = [("X_1", "N1", "c", "Zorb Syndrome"), ("X_1", "N2", "c2", "Zorb Syndrome"),
            ("X_1", "N2", "c3", "Zorb Syndrome"),  # same trial again: still one
            ("X_2", "N3", "c", "Quill Disease"), ("X_2", "N4", "c", "Quill Disease"),
            ("X_2", "N5", "c", "Quill Disease"), ("X_3", "N6", "c", "Plenk")]
    top = t.top_synonyms(rows, NAMES)
    assert top == [("Quill Disease", "X_2", "Quillosis", 3), ("Zorb Syndrome", "X_1", "Zorbitis", 2),
                   ("Plenk", "X_3", "Plenk Disease", 1)]
    assert t.top_synonyms(rows, NAMES, n=1) == top[:1]


def test_the_sample_is_the_same_for_the_same_seed_and_has_no_repeats():
    rows = [("X_1", f"N{i:03d}", "c", "s") for i in range(200)]
    a, b = t.sample_rows(rows, 50, seed=7), t.sample_rows(list(reversed(rows)), 50, seed=7)
    assert a == b and len(a) == 50 and len(set(a)) == 50
    assert a != t.sample_rows(rows, 50, seed=8)
    assert t.sample_rows(rows[:3], 50, seed=7) == sorted(rows[:3])


def test_the_summary_shows_the_top_list_and_the_sample_without_a_percent_sign():
    index, shared = t.synonym_index(ROWS, LISTED)
    counts = {k: 1 for k in ("pairs_matched", "pairs_already_exact_name", "pairs_beyond_exact_name",
                              "pairs_beyond_exact_name_already_in_file", "pairs_new", "pairs_new_not_kept",
                              "pairs_new_kept", "rows_new_kept", "diseases_gaining", "trials_gaining")}
    opening = {"approved_empty": [], "already_open_on_trials": [], "not_listed": []}
    text = t.summary_text(counts, shared, NAMES, opening, set(), [], 0, "26.12", "2026-12-07", 5, 3, 1,
                          top=[("Zorb Syndrome", "X_1", "Zorbitis", 2)],
                          sample=[("X_1", "NCT1", "a | b", "Zorb Syndrome")], seed=7)
    assert "1. Zorb Syndrome: X_1 Zorbitis, 2" in text
    assert "Seed 7" in text and "| X_1 Zorbitis | NCT1 | a \\| b | Zorb Syndrome |" in text
    assert "PR 384" in text and "%" not in text
