"""Ticket R6. Refresh the trial file, and show "By invitation" trials (D7).

Kashish decided D7 on 28 Nov 2026: "Not yet recruiting" stays out; "By
invitation" is shown, because a patient's doctor can ask.

  1. recruiting_for also takes studies whose overallStatus is
     ENROLLING_BY_INVITATION. NOT_YET_RECRUITING stays out.
  2. Each item says which it is ("status": the registry's own word). The
     API's recruiting block gives the recruiting count and the by-invitation
     count separately, per country and in total.
  3. Recruiting trials come first, newest start first as before; then the
     by-invitation trials, newest start first.
  4. The big number, the first sentence and the country picker's counts stay
     the RECRUITING count only ("total" and each country's "count").

No network. Small files are built with scripts/build_trials.py's own writer,
through ticket R1's test helpers.
"""

import datetime
import json
import pathlib
import sqlite3
import zlib

from moonlight import api, trials
from tests.test_trials_r1 import bt, build, opened, report, study

TODAY = datetime.date(2026, 11, 30)
R, INV = "RECRUITING", "ENROLLING_BY_INVITATION"


# ------------------------------------------------- 1-3. trials.recruiting_for

def test_example_by_invitation_comes_after_recruiting_and_not_yet_stays_out(tmp_path):
    rows = [report(f"NCT0000000{n}", "MONDO_A") for n in range(1, 8)]
    studies = [
        study("NCT00000001", "2020-01-01", status=R),
        study("NCT00000002", "2025-06-01", status=INV, locations=["Peru"]),
        study("NCT00000003", "2023-03-01", status=R),
        study("NCT00000004", "2018-01-01", status=INV),
        study("NCT00000005", "2026-01-01", status="NOT_YET_RECRUITING"),
        study("NCT00000006", None, status=INV),               # unknown date: last of its group
        study("NCT00000007", "2024-01-01", status="Enrolling by invitation"),  # not the exact word
    ]
    found = opened(build(tmp_path, studies, rows)).recruiting_for("MONDO_A", today=TODAY)
    assert [(item["nct_id"], item["status"]) for item in found] == [
        ("NCT00000003", R), ("NCT00000001", R),
        ("NCT00000002", INV), ("NCT00000004", INV), ("NCT00000006", INV)]
    assert found[2] == {"nct_id": "NCT00000002", "title": "A study NCT00000002",
                        "phases": ["PHASE2"], "countries": ["Peru"],
                        "url": "https://clinicaltrials.gov/study/NCT00000002#contacts-and-locations",
                        "start_year": 2025, "status": INV}


def test_a_newer_by_invitation_trial_never_goes_above_an_older_recruiting_one(tmp_path):
    rows = [report("NCT00000001", "MONDO_A"), report("NCT00000002", "MONDO_A")]
    studies = [study("NCT00000001", "1999-01-01", status=R),
               study("NCT00000002", "2026-11-01", status=INV)]
    found = opened(build(tmp_path, studies, rows)).recruiting_for("MONDO_A", today=TODAY)
    assert [item["status"] for item in found] == [R, INV]


# ------------------------------------------------------- 2, 4. the API block

class Fake:
    def __init__(self, checked, items):
        self.checked, self._items = checked, items

    def recruiting_for(self, disease_id, today=None):
        return list(self._items)


def trial(nct, status, *countries):
    return {"nct_id": nct, "title": nct, "phases": ["Phase 2"], "countries": list(countries),
            "url": f"https://clinicaltrials.gov/study/{nct}#contacts-and-locations",
            "start_year": 2024, "status": status}


def test_example_the_block_counts_recruiting_and_by_invitation_apart():
    items = [trial("NCT4", R, "United States", "Canada"), trial("NCT3", R, "United States"),
             trial("NCT2", INV, "United States", "Peru"), trial("NCT1", INV)]
    got = api._recruiting("D", Fake(TODAY.isoformat(), items), today=TODAY)
    assert got == {
        "checked": "2026-11-30",
        "total": 2,                 # recruiting only: the big number and the first sentence
        "by_invitation_total": 2,
        "countries": [
            {"name": "Canada", "count": 1, "by_invitation_count": 0},
            {"name": "Peru", "count": 0, "by_invitation_count": 1},
            {"name": "United States", "count": 2, "by_invitation_count": 1},
        ],
        "trials": items}


def test_only_by_invitation_trials_gives_a_recruiting_total_of_zero():
    got = api._recruiting("D", Fake(TODAY.isoformat(), [trial("NCT1", INV, "Peru")]), today=TODAY)
    assert got["total"] == 0 and got["by_invitation_total"] == 1
    assert got["countries"] == [{"name": "Peru", "count": 0, "by_invitation_count": 1}]


def test_no_trials_gives_zero_and_zero():
    got = api._recruiting("D", Fake(TODAY.isoformat(), []), today=TODAY)
    assert (got["total"], got["by_invitation_total"], got["countries"]) == (0, 0, [])


# ------------------------------------------- PART 1. the refreshed real file

REAL_FILE = pathlib.Path(__file__).resolve().parent.parent / "moonlight" / "trials.sqlite"
PAH = "MONDO_0015924"


def _statuses():
    con = sqlite3.connect(f"file:{REAL_FILE}?mode=ro", uri=True)
    try:
        zdict = con.execute("SELECT zdict FROM meta").fetchone()[0]
        counts = {}
        for (blob,) in con.execute("SELECT study FROM studies"):
            d = zlib.decompressobj(zdict=zdict)
            status = json.loads(d.decompress(blob) + d.flush())[
                "protocolSection"].get("statusModule", {}).get("overallStatus")
            counts[status] = counts.get(status, 0) + 1
        return counts
    finally:
        con.close()


def test_real_file_is_one_read_and_under_the_builders_limit():
    assert REAL_FILE.stat().st_size < bt.MAX_BYTES
    con = sqlite3.connect(f"file:{REAL_FILE}?mode=ro", uri=True)
    try:
        run_date, data, countries_date, countries_data = con.execute(
            "SELECT run_date, ctgov_data_timestamp, countries_read_date, "
            "countries_data_timestamp FROM meta").fetchone()
    finally:
        con.close()
    assert run_date == countries_date == "2026-11-30"
    assert data == countries_data


def test_real_file_totals_after_the_30_nov_read():
    counts = _statuses()
    assert counts["RECRUITING"] == 14518           # 14,527 before the refresh
    assert counts["ENROLLING_BY_INVITATION"] == 497


def test_real_file_pah_united_states():
    file = trials.Trials.open()
    try:
        got = api._recruiting(PAH, file, today=TODAY)
    finally:
        file.close()
    assert (got["checked"], got["total"], got["by_invitation_total"]) == ("2026-11-30", 34, 3)
    us = [c for c in got["countries"] if c["name"] == "United States"]
    assert us == [{"name": "United States", "count": 21, "by_invitation_count": 2}]
