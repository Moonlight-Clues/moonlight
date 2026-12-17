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
import shutil
import sqlite3
import subprocess
import urllib.parse
import zlib

import pytest

import served_steps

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

REAL_FILE = pathlib.Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "trials_2026-11-30.sqlite"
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


def test_real_file_pah_united_states(no_hidden_trials):
    file = trials.Trials.open()
    try:
        got = api._recruiting(PAH, file, today=TODAY)
    finally:
        file.close()
    assert (got["checked"], got["total"], got["by_invitation_total"]) == ("2026-11-30", 34, 3)
    us = [c for c in got["countries"] if c["name"] == "United States"]
    assert us == [{"name": "United States", "count": 21, "by_invitation_count": 2}]


# ----------------------------------------------- the 14-day rule, new date

def test_the_14_day_rule_still_works_with_the_new_date():
    file = trials.Trials.open()
    try:
        assert file.checked == "2026-11-30"
        assert api._recruiting(PAH, file, today=datetime.date(2026, 12, 14)) is not None
        assert api._recruiting(PAH, file, today=datetime.date(2026, 12, 15)) is None
    finally:
        file.close()


def test_no_not_yet_recruiting_trial_in_the_real_pah_and_psc_lists():
    file = trials.Trials.open()
    try:
        for disease_id in (PAH, "MONDO_0018646"):
            for item in file.recruiting_for(disease_id, today=TODAY):
                assert file._study(item["nct_id"])["protocolSection"]["statusModule"][
                    "overallStatus"] == item["status"] in (R, INV)
    finally:
        file.close()


# -------------------------------------------------- the page (W20, W21, W22)

PAGE_FILE = pathlib.Path(__file__).resolve().parent.parent / "web" / "index.html"
PAH_FILE = pathlib.Path(__file__).resolve().parent.parent / "fixtures" / "recruiting_r6" / "pah.json"
W20 = "By invitation only. Your doctor can ask the trial team."
W22 = ("Recruiting now. Trials the registry lists as recruiting or by invitation only. "
       "Not every trial is listed, and this is not advice to join one.")


def block(items, checked="2026-11-30"):
    """The API's recruiting block for these items, worked out here."""
    counts, totals = {}, [0, 0]
    for item in items:
        kind = 1 if item["status"] == INV else 0
        totals[kind] += 1
        for name in set(item["countries"]):
            counts.setdefault(name, [0, 0])[kind] += 1
    return {"checked": checked, "total": totals[0], "by_invitation_total": totals[1],
            "countries": [{"name": n, "count": c[0], "by_invitation_count": c[1]}
                          for n, c in sorted(counts.items())],
            "trials": items}


def answer(disease_id, rec):
    return {"disease": {"id": disease_id, "name": "pah"},
            "about_disease": {"also_called": [], "description": ""},
            "rule_text": "Connections worth reading about, never treatments.",
            "approved": [], "narrower": [], "wider_group": [], "wrong_approvals_box": [],
            "no_regulator_box": [], "new_clues": [], "being_studied": [], "more_in_trials": [],
            "new_in_trials": [], "opposite_way_box": [], "wrong_way_line": "",
            "left_out": {"not_approved": 0, "unclear_link": 0}, "recruiting": rec}


def answers():
    pah = json.loads(PAH_FILE.read_text(encoding="utf-8"))
    one = block([trial("NCT00000003", R, "United States"), trial("NCT00000002", R, "Peru"),
                 trial("NCT00000001", INV, "United States", "Peru")])
    none = block([trial("NCT00000005", R, "United States")])
    return {"pah": answer(PAH, pah), "one": answer("MONDO_0000001", one),
            "none": answer("MONDO_0000002", none)}


PAGE_SCRIPT = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[1], "utf-8");
const ANSWERS = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const SITE = "http://moonlight.test";
const BY_ID = {};
for (const answer of Object.values(ANSWERS)) BY_ID[answer.disease.id] = answer;

function read() {
  const pick = document.getElementById("recruiting-country");
  const width = document.documentElement.clientWidth;
  return {
    number: document.getElementById("recruiting-number").textContent,
    fact: document.getElementById("recruiting-fact").textContent,
    picked: pick.value,
    options: [...pick.options].map(o => o.textContent),
    button: document.getElementById("recruiting-toggle").textContent,
    rows: [...document.querySelectorAll("#recruiting-rows > li")].map(li => ({
      nct: li.querySelector(".r-nct").textContent,
      lines: [...li.querySelector(".r-row").children].map(el => el.className + "=" + el.textContent),
      invite: li.querySelector(".r-invite") ? li.querySelector(".r-invite").textContent : null,
      right: Math.max(...[li, ...li.querySelectorAll("*")].map(el => el.getBoundingClientRect().right)),
    })),
    width, scrollWidth: document.documentElement.scrollWidth,
  };
}

(async () => {
  const browser = await chromium.launch();
  const out = { errors: [], umami: [] };
  try {
    const context = await browser.newContext({ viewport: { width: 390, height: 900 } });
    const page = await context.newPage();
    page.on("pageerror", problem => out.errors.push(String(problem)));
    await context.route("**/*", route => {
      const request = route.request(), url = request.url();
      if (url.includes("umami")) { out.umami.push(url + " " + (request.postData() || "")); return route.abort(); }
      if (url === SITE + "/" || url.startsWith(SITE + "/?"))
        return route.fulfill({ contentType: "text/html; charset=utf-8", body: PAGE });
      if (url.startsWith(SITE + "/api/clues?"))
        return route.fulfill({ contentType: "application/json",
          body: JSON.stringify(BY_ID[new URL(url).searchParams.get("disease_id")]) });
      if (url.startsWith(SITE + "/api/version"))
        return route.fulfill({ contentType: "application/json", body: JSON.stringify({fingerprint: "0123456789ab"}) });
      return route.abort();
    });
    const go = async key => {
      await page.goto(SITE + "/?disease=" + ANSWERS[key].disease.id + "&tab=trials");
      await page.waitForSelector("#recruiting-panel", { state: "visible" });
      await page.waitForTimeout(200);
    };
    for (const key of ["pah", "one", "none"]) {
      await go(key);
      out[key + "Closed"] = await page.evaluate(read);
      // Ticket 3.48: a list of 3 rows or fewer starts open, so tap only if it is still shut.
      if (await page.$eval("#recruiting-list", el => el.hidden)) await page.click("#recruiting-toggle");
      out[key + "Open"] = await page.evaluate(read);
      await page.selectOption("#recruiting-country", { value: "" });
      out[key + "All"] = await page.evaluate(read);
      // Ticket HOME4: every "Show {k} more" (was one "Show all"); r2_style's script moves the rows into the list.
      let stepped = false;
      for (let s; (s = await page.$("#recruiting-list details.r2-more > summary"));) { await s.click(); stepped = true; }
      if (stepped) out[key + "All"] = await page.evaluate(read);
    }
    await go("pah");
    await page.selectOption("#recruiting-country", { value: "Germany" });
    out.pahGermany = await page.evaluate(read);
    // What the analytics hook would send now, after the panel was used.
    out.visit = await page.evaluate(() => JSON.stringify(
      window.moonlightVisit("event", { website: "w", screen: "390x900", language: "en" })));
  } finally {
    await browser.close();
  }
  process.stdout.write(JSON.stringify(out));
})().catch(problem => { process.stderr.write(String(problem && problem.stack || problem)); process.exit(1); });
"""


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    path = tmp_path_factory.mktemp("r6") / "answers.json"
    path.write_text(json.dumps(answers()))
    run = subprocess.run([node, "-e", PAGE_SCRIPT, str(served_steps.page_file(path.parent)), str(path)],
                         capture_output=True, text=True, timeout=240)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def pah_block():
    return json.loads(PAH_FILE.read_text(encoding="utf-8"))


def test_the_saved_pah_block_is_what_the_api_gives_from_the_real_file(no_hidden_trials):
    file = trials.Trials.open()
    try:
        got = api._recruiting(PAH, file, today=TODAY)
    finally:
        file.close()
    assert {**got, "eu_register_url": trials.EU_REGISTER_URL} == pah_block()


def test_page_has_no_errors(seen):
    assert seen["errors"] == []


def test_example_pah_united_states_count_line_w21(seen):
    closed = seen["pahClosed"]
    assert closed["picked"] == "United States"
    assert closed["number"] == "21"  # recruiting only
    assert closed["fact"] == ("21 trials are recruiting in the United States. "
                              "2 more are by invitation only. Checked on 30 November 2026.")


def test_example_pah_list_recruiting_rows_then_by_invitation_rows_w20(seen):
    rows = seen["pahOpen"]["rows"]
    rec = pah_block()
    us = [t for t in rec["trials"] if "United States" in t["countries"]]
    assert [r["nct"] for r in rows] == [t["nct_id"] for t in us][:10]  # ticket HOME4: 10 (was 20)
    statuses = [t["status"] for t in us]
    assert statuses == [R] * 21 + [INV] * 2
    assert len(rows) == 10  # ticket HOME4: the first 10, then "Show {k} more" (was the first 20)
    pah_all = seen["pahAll"]["rows"]
    invited = [r for r in pah_all if r["invite"] is not None]
    assert [r["nct"] for r in invited] == [t["nct_id"] for t in rec["trials"] if t["status"] == INV]
    assert all(r["invite"] == W20 for r in invited)
    assert all(r["invite"] is None for r in pah_all if r not in invited)
    # The W20 line sits right under the title.
    for r in invited:
        names = [line.split("=")[0] for line in r["lines"]]
        assert names[names.index("r-title") + 1] == "r-invite"


def test_pah_all_countries_line_and_picker_counts_stay_recruiting_only(seen):
    rec = pah_block()
    recruiting_countries = [c for c in rec["countries"] if c["count"] >= 1]
    got = seen["pahAll"]
    assert got["number"] == "34"
    assert got["fact"] == ("34 trials are recruiting in %d countries. 3 more are by invitation only. "
                           "Checked on 30 November 2026." % len(recruiting_countries))
    # Ticket R8: the picker also lists the by-invitation-only countries (W33); the counts stay recruiting only.
    assert got["options"] == ["%s (%d)" % (c["name"], c["count"]) if c["count"] >= 1
                              else "%s (by invitation only)" % c["name"]
                              for c in rec["countries"] if c["count"] + c["by_invitation_count"] >= 1] + \
        ["All countries (34)"]
    assert len(got["rows"]) == 37  # every row is listed, recruiting first
    assert got["button"] == "Hide the trials"


def test_one_more_is_by_invitation_only(seen):
    assert seen["oneClosed"]["fact"] == ("1 trial is recruiting in the United States. "
                                         "1 more is by invitation only. Checked on 30 November 2026.")
    assert seen["oneAll"]["fact"] == ("2 trials are recruiting in 2 countries. "
                                      "1 more is by invitation only. Checked on 30 November 2026.")
    assert [r["invite"] for r in seen["oneOpen"]["rows"]] == [None, W20]


def test_none_by_invitation_leaves_the_line_as_today(seen):
    assert seen["noneClosed"]["fact"] == ("1 trial is recruiting in the United States. "
                                          "Checked on 30 November 2026.")
    assert seen["noneAll"]["fact"] == "1 trial is recruiting in 1 country. Checked on 30 November 2026."


def test_a_country_with_recruiting_but_no_by_invitation_has_no_middle_sentence(seen):
    # Germany has recruiting PAH trials and one by-invitation trial (NCT03683186).
    rec = pah_block()
    germany = next(c for c in rec["countries"] if c["name"] == "Germany")
    got = seen["pahGermany"]["fact"]
    middle = {0: "", 1: "1 more is by invitation only. "}.get(
        germany["by_invitation_count"], "%d more are by invitation only. " % germany["by_invitation_count"])
    trials_words = "1 trial is" if germany["count"] == 1 else "%d trials are" % germany["count"]
    assert got == "%s recruiting in Germany. %sChecked on 30 November 2026." % (trials_words, middle)


def test_at_390_no_row_is_wider_than_the_screen(seen):
    for key in ("pahOpen", "pahAll", "oneOpen", "noneOpen"):
        got = seen[key]
        assert got["scrollWidth"] == got["width"] == 390, key
        assert all(r["right"] <= got["width"] for r in got["rows"]), key


def test_analytics_receive_no_trial_disease_or_country(seen):
    rec = pah_block()
    words = {t["nct_id"] for t in rec["trials"]} | {c["name"] for c in rec["countries"]} | \
        {PAH, "MONDO_0000001", "MONDO_0000002", "pah", "invitation", "NCT"}
    for sent in seen["umami"] + [seen["visit"]]:
        assert not any(word in sent or urllib.parse.quote(word) in sent for word in words), sent


def test_the_guide_line_is_w22():
    text = PAGE_FILE.read_text(encoding="utf-8")
    assert ("<li><div><b>Recruiting now.</b> <span>Trials the registry lists as recruiting or by "
            "invitation only. Not every trial is listed, and this is not advice to join one."
            "</span></div></li>") in text
    assert "Trials the registry lists as recruiting. Not" not in text
