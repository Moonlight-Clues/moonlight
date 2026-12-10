"""Ticket TRIALSYN1. The rare-synonym cut, checked against the report's own rules.

A synonym that adds 20 new links is kept. One that adds 21 is not. Five
conditions stay with the direct list; more than five go on the separate line.
The committed links file is checked against those rules and against the counts
written in its header.
"""

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import trial_synonyms_report as report  # noqa: E402

from moonlight import trial_synonyms

LINKS = pathlib.Path(__file__).resolve().parents[1] / "moonlight" / "trial_synonym_links.json"
SUMMARY = pathlib.Path(__file__).resolve().parents[1] / "docs" / "reports" / "trial_synonyms_summary.md"
# The report's own kept-new-link total, interventional, every synonym. This
# ticket does not change that report. The rare cut is a part of it.
REPORT_KEPT = "25852"


def _row(disease, nct, synonym):
    return (disease, nct, synonym, synonym)


def test_twenty_new_links_are_kept_and_twenty_one_are_not():
    rows = [_row("D", f"NCT{i:08d}", "rare name") for i in range(20)]
    rows += [_row("D", f"NCT{i:08d}", "common name") for i in range(21)]
    kept = trial_synonyms.rare_rows(rows)
    synonyms = {row[3] for row in kept}
    assert synonyms == {"rare name"}
    assert len(kept) == 20


def test_a_shared_name_is_not_an_own_name_link_and_a_short_one_is_dropped():
    rows = [
        {"id": "MONDO_A", "name": "Barth syndrome", "exactSynonyms": ["Barth syndrome", "BTHS"]},
        {"id": "MONDO_B", "name": "Something else", "exactSynonyms": ["Shared long name"]},
        {"id": "MONDO_C", "name": "Shared long name", "exactSynonyms": []},
        {"id": "MONDO_D", "name": "Flu", "exactSynonyms": []},
    ]
    listed = {"MONDO_A", "MONDO_B", "MONDO_C", "MONDO_D"}

    def normalize(text):
        return (text or "").casefold()

    index = trial_synonyms.unshared_own_names(rows, listed, normalize)
    assert index["barth syndrome"] == {"MONDO_A": "Barth syndrome"}
    assert "shared long name" not in index  # B lists it and it is C's own name
    assert "flu" not in index  # under 5 characters
    assert "bths" not in index


def test_five_conditions_stay_direct_and_six_go_on_the_separate_line():
    assert trial_synonyms.is_among_others(5) is False
    assert trial_synonyms.is_among_others(6) is True
    assert trial_synonyms.CONDITION_LINE == 5
    assert trial_synonyms.MAX_NEW_LINKS == 20


# Locked from the local build: Open Targets 26.12, the pinned trials file of
# 2026-12-07, and a ClinicalTrials.gov conditions read on 2026-12-10.
# The report's 7 December cache kept 25852. This read kept 25875.
LOCKED = {"new_links": 9415, "diseases_gaining": 1807,
          "trials_at_most_5_conditions": 6174, "trials_more_than_5_conditions": 1284,
          "new_links_synonym": 4833, "new_links_own_name": 4582,
          "observational_links": 6574, "interventional_links": 2841,
          "report_pairs_new_kept": 25875, "listed_diseases": 3108, "shared_synonyms": 968}


def test_the_report_file_is_unchanged_and_the_links_match_its_rare_cut():
    text = SUMMARY.read_text(encoding="utf-8")
    assert f"New links the job would keep (the CSV): {REPORT_KEPT}" in text
    data = json.loads(LINKS.read_text(encoding="utf-8"))
    counts = data["counts"]
    links = data["links"]
    for key, expected in LOCKED.items():
        assert counts[key] == expected, key
    # Every synonym on the page adds at most 20 distinct trials in this file.
    by_synonym = {}
    for link in links:
        by_synonym.setdefault((link["synonym"], link["disease_id"]), set()).add(link["nct_id"])
        assert link["status"] in ("RECRUITING", "ENROLLING_BY_INVITATION")
        assert link["condition_count"] >= 1
        assert (link["condition_count"] > 5) == (link["condition_count"] > trial_synonyms.CONDITION_LINE)
    assert all(len(ncts) <= 20 for ncts in by_synonym.values())
    pairs = {(link["disease_id"], link["nct_id"]) for link in links}
    assert counts["new_links"] == len(pairs)
    assert counts["diseases_gaining"] == len({d for d, _n in pairs})
    assert counts["trials_gaining"] == len({n for _d, n in pairs})
    at_most, more = set(), set()
    for link in links:
        (more if trial_synonyms.is_among_others(link["condition_count"]) else at_most).add(link["nct_id"])
    assert counts["trials_at_most_5_conditions"] == len(at_most)
    assert counts["trials_more_than_5_conditions"] == len(more)
    # The 20-link sample is the report's own sampler, so a second run can check it.
    sample_rows = [(s["disease_id"], s["nct_id"], s["condition"], s["synonym"]) for s in data["sample"]]
    source = [(link["disease_id"], link["nct_id"], link["condition"], link["synonym"]) for link in links]
    assert sample_rows == report.sample_rows(source, 20, data["sample_seed"])
    barth = [link for link in links if link["nct_id"] == "NCT05554835" and link["disease_id"] == "MONDO_0010543"]
    assert len(barth) == 1
    assert barth[0]["condition_count"] > 5
    assert barth[0]["status"] == "RECRUITING"
