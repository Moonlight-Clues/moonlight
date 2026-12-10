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


def test_the_build_does_not_fetch_and_does_not_keep_own_names_or_observational_studies():
    source = (ROOT / "scripts" / "build_trial_synonyms.py").read_text(encoding="utf-8")
    assert "fetch_conditions" not in source
    assert "OBSERVATIONAL" not in source
    assert "clinicaltrials.gov" not in source
    assert "orphanet_ids" in source
    assert "eligible_rows" in source
    assert not hasattr(trial_synonyms, "unshared_own_names")


def test_an_orphanet_cross_reference_is_required():
    assert trial_synonyms.has_orphanet_xref(["DOID:1", "Orphanet:2073"]) is True
    assert trial_synonyms.has_orphanet_xref(["Orphanet_2073"]) is False
    assert trial_synonyms.has_orphanet_xref([]) is False
    assert trial_synonyms.has_orphanet_xref(None) is False


def test_the_block_list_uses_the_pinned_spellings():
    written = [entry["synonym"] for entry in trial_synonyms.blocked_synonyms()]
    assert "Usage, Drug" in written
    assert "Usage Drug" not in written
    assert "metabolic disorder" in written
    assert "Metabolic disorders" in written
    assert "FTD" in written and "FTLD" in written
    assert "wound" in written and "eczema" in written and "indigestion" in written
    for entry in trial_synonyms.blocked_synonyms():
        assert entry["why"].strip()
        assert "\n" not in entry["why"]
    assert trial_synonyms.synonym_is_blocked("Usage, Drug")
    assert trial_synonyms.synonym_is_blocked("usage, drug")
    assert not trial_synonyms.synonym_is_blocked("narcolepsy type 1")


def test_five_conditions_stay_direct_and_six_go_on_the_separate_line():
    assert trial_synonyms.is_among_others(5) is False
    assert trial_synonyms.is_among_others(6) is True
    assert trial_synonyms.CONDITION_LINE == 5
    assert trial_synonyms.MAX_NEW_LINKS == 20


# Locked from the offline build: pinned Open Targets 26.12, the pinned trials
# file of 2026-12-07, and the report's conditions cache read with no network.
# A link is kept only for a disease with an Orphanet: cross-reference, and a
# blocked synonym is never a link. The 20-link cap still applies. Of the
# report's kept links, 2095 are that rare-disease share at any status. The
# page shows the 386 of those that the pinned file says are recruiting or
# by invitation.
LOCKED = {"new_links": 386, "rare_kept_links": 2095, "diseases_gaining": 176,
          "trials_at_most_5_conditions": 224, "trials_more_than_5_conditions": 132,
          "report_pairs_new_kept": 25875, "listed_diseases": 3108, "shared_synonyms": 968}


def test_the_report_file_is_unchanged_and_the_links_match_its_rare_cut():
    text = SUMMARY.read_text(encoding="utf-8")
    assert f"New links the job would keep (the CSV): {REPORT_KEPT}" in text
    data = json.loads(LINKS.read_text(encoding="utf-8"))
    assert data["orphanet_xref"] == "Orphanet:"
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
    assert not any(link["disease_id"] == "MONDO_0010543" for link in links)
    assert not any(link["nct_id"] == "NCT05554835" for link in links)
    assert not any(link["nct_id"] == "NCT06878066" for link in links)
    assert not any(link["disease_id"] == "EFO_0000551" for link in links)
    blocked = trial_synonyms.blocked_keys()
    assert not any(trial_synonyms._clean(link["synonym"]) in blocked for link in links)
    # Narcolepsy-cataplexy (Orphanet:2073). The trial studies narcolepsy, and
    # its six conditions are narcolepsy labels plus nightmare. Not a complication
    # listed on a trial about something else.
    wide = [link for link in links
            if link["nct_id"] == "NCT06383806" and link["disease_id"] == "MONDO_0016158"]
    assert len(wide) == 1 and wide[0]["condition_count"] == 6 and wide[0]["status"] == "RECRUITING"
    assert wide[0]["synonym"] == "narcolepsy type 1"
    for link in links:
        assert "study_type" not in link and "kind" not in link
