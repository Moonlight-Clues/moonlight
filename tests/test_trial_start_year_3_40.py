"""Ticket 3.40. Each trial row shows the year the trial started.

Kashish signed this on 28 Nov 2026 (her sheet, Q1: Yes).

  * trials.py sends "start_year" for each trial row: on a card's trial rows
    (for_card) and on each row of the "Recruiting now" list (recruiting_for).
    The year comes from the existing start_key rule on studies.start_date, and
    from nowhere else. No usable date (missing, too early, far future, not a
    date): start_year is None, and the page shows nothing. Never a guess.
  * The page shows "Started 2024" after the phase, in the phase's own text
    (same size, same colour). No phase: "Started 2024" alone.
  * The guide's picture of a trial row has the same year.
  * The order of rows does not change. No row is wider than a 390 px screen.

No network. Small trials files are built with scripts/build_trials.py's writer.
"""

import copy
import datetime
import json
import pathlib
import re
import shutil
import subprocess

import pytest

from moonlight import api
from moonlight import trials as trials_module

import test_trials_r1 as r1
import test_trials_t3 as t3
from test_trial_rows_t4 import base, given, trial as t4_trial, MAIN  # noqa: F401  (base is a fixture)

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE_FILE = ROOT / "web" / "index.html"
PAGE = PAGE_FILE.read_text(encoding="utf-8")
TODAY = datetime.date(2026, 11, 29)
LINK = "https://clinicaltrials.gov/study/"

# start_date as stored -> the year that must be sent (None: nothing is sent)
STARTS = {
    "NCT00000001": ("2024-03-15", 2024),
    "NCT00000002": ("2019-07", 2019),          # a missing day is fine
    "NCT00000003": ("2012", 2012),             # so is a missing month
    "NCT00000004": (None, None),               # no date at all
    "NCT00000005": ("1890-01-01", None),       # before 1950
    "NCT00000006": ("2090-01-01", None),       # more than 10 years ahead
    "NCT00000007": ("not a date", None),
    "NCT00000008": ("2035-06", 2035),          # ahead, but inside 10 years: a known date
}


# ------------------------------------------------------------- trials.py

def card_file(tmp_path):
    rows = [t3.study(nct, start) for nct, (start, _) in STARTS.items()]
    return t3.open_file(t3.make_file(tmp_path / "card.sqlite", rows))


def test_card_rows_carry_the_start_year_from_the_start_key_rule(tmp_path):
    found = card_file(tmp_path)
    links = {LINK + nct for nct in STARTS}
    shown, total = found.for_card(links, ["Sirolimus"], today=TODAY, limit=20)
    assert total == len(STARTS)
    assert {row["nct_id"]: row["start_year"] for row in shown} == {
        nct: year for nct, (_, year) in STARTS.items()}


def test_the_year_is_the_year_of_start_key_never_anything_else(tmp_path):
    found = card_file(tmp_path)
    shown, _ = found.for_card({LINK + nct for nct in STARTS}, ["Sirolimus"], today=TODAY, limit=20)
    for row in shown:
        day = trials_module.start_key(STARTS[row["nct_id"]][0], TODAY)
        assert row["start_year"] == (day.year if day else None)
        assert row["start_year"] is None or isinstance(row["start_year"], int)


def test_card_row_order_is_still_newest_first_unknown_last(tmp_path):
    found = card_file(tmp_path)
    shown, _ = found.for_card({LINK + nct for nct in STARTS}, ["Sirolimus"], today=TODAY, limit=20)
    # known dates newest first, then the unknown ones by higher NCT number first
    assert [row["nct_id"] for row in shown] == [
        "NCT00000008", "NCT00000001", "NCT00000002", "NCT00000003",
        "NCT00000007", "NCT00000006", "NCT00000005", "NCT00000004"]


def recruiting_file(tmp_path):
    rows = [r1.report(nct, "MONDO_A") for nct in STARTS]
    studies = [r1.study(nct, start) for nct, (start, _) in STARTS.items()]
    return r1.opened(r1.build(tmp_path, studies, rows))


def test_recruiting_rows_carry_the_start_year_from_the_start_key_rule(tmp_path):
    found = recruiting_file(tmp_path).recruiting_for("MONDO_A", today=TODAY)
    assert len(found) == len(STARTS)
    assert {row["nct_id"]: row["start_year"] for row in found} == {
        nct: year for nct, (_, year) in STARTS.items()}


def test_recruiting_row_order_is_still_newest_first_unknown_last(tmp_path):
    found = recruiting_file(tmp_path).recruiting_for("MONDO_A", today=TODAY)
    assert [row["nct_id"] for row in found] == [
        "NCT00000008", "NCT00000001", "NCT00000002", "NCT00000003",
        "NCT00000007", "NCT00000006", "NCT00000005", "NCT00000004"]


def test_the_api_passes_the_recruiting_year_on(tmp_path):
    file = recruiting_file(tmp_path)
    answer = api._recruiting("MONDO_A", file, today=datetime.date(2026, 11, 27))
    assert {row["nct_id"]: row["start_year"] for row in answer["trials"]} == {
        nct: year for nct, (_, year) in STARTS.items()}


def test_the_api_passes_each_card_rows_year_on(tmp_path, monkeypatch):
    file = card_file(tmp_path)
    monkeypatch.setattr(api, "_trials", file)
    card = {"id": "C1", "medicine": "Sirolimus", "forms": []}
    api._add_trials([card], {"C1": {LINK + nct for nct in STARTS}}, "a disease")
    assert len(card["studies"]) == 3  # up to 3, as before
    assert [row["start_year"] for row in card["studies"]] == [2035, 2024, 2019]


def test_the_year_is_not_read_from_the_study_json_only_from_the_start_date_column(tmp_path):
    """The year must come from studies.start_date. A study whose JSON says
    another start date than the column does shows the column's year."""
    nct, blob = t3.study("NCT00000001", "2001-01-01")
    rows = [(nct, blob)]
    path = t3.make_file(tmp_path / "x.sqlite", rows)
    import sqlite3
    con = sqlite3.connect(path)
    con.execute("UPDATE studies SET start_date = '2015-05-05' WHERE nct_id = 'NCT00000001'")
    con.commit()
    con.close()
    shown, _ = t3.open_file(path).for_card({LINK + "NCT00000001"}, ["Sirolimus"], today=TODAY)
    assert shown[0]["start_year"] == 2015


# ------------------------------------------------------------- the page text

def test_the_one_new_word_is_in_the_page_once_in_the_code():
    assert PAGE.count('"Started "') == 1  # one small function; the card row and the Recruiting now row both use it


def test_the_page_does_not_guess_a_year():
    code = PAGE[PAGE.index("function phaseAndStarted"):PAGE.index("/* The trial rows a card shows")]
    assert "start_year" in code
    assert "Date" not in code and "getFullYear" not in code  # nothing computed from a clock


# ------------------------------------------------------------- the guide's picture

def test_the_guide_picture_has_the_same_year():
    start = PAGE.index('<div class="guide-trial">')
    picture = PAGE[start:PAGE.index("</div>", start)]
    assert picture.count('class="study-row"') == 1
    assert '<span class="phase-t">Phase 3 · Started 2012</span>' in picture
    assert '<span class="sr2">Finished 2016 · Was tested</span>' in picture
    assert "href" not in picture and "http" not in picture


# ------------------------------------------------------------- a real browser

BROWSER_SCRIPT = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[1], "utf-8");
const ANSWERS = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const SHOTS = process.argv[3];
const SITE = "http://moonlight.test";
const BY_ID = {};
for (const answer of Object.values(ANSWERS)) BY_ID[answer.disease.id] = answer;

function read() {
  const text = el => el.textContent.replace(/\s+/g, " ").trim();
  const shownEl = el => el.getClientRects().length > 0;
  const small = el => el ? {text: text(el), size: getComputedStyle(el).fontSize,
                            color: getComputedStyle(el).color, weight: getComputedStyle(el).fontWeight} : null;
  const widest = rows => Math.max(0, ...rows.map(r => r.getBoundingClientRect().right));
  const cardRows = [...document.querySelectorAll("#studied-cards .study-row")];
  // Ticket HOME4: the rows past 10 wait in "Show {k} more" steps inside the list (opened above with every <details>).
  const recRows = [...document.querySelectorAll("#recruiting-list .r-row")].filter(shownEl);
  return {
    card: cardRows.map(row => ({nct: text(row.querySelector(".nct")), phase: small(row.querySelector(".phase-t")),
                                line: text(row.querySelector(".sr2")), html: row.outerHTML})),
    rec: recRows.map(row => ({nct: text(row.querySelector(".r-nct")), phase: small(row.querySelector(".r-phase")),
                              top: text(row.querySelector(".r-top")), html: row.outerHTML})),
    sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth,
    screen: document.documentElement.clientWidth,
    widestCardRow: widest(cardRows), widestRecRow: widest(recRows),
    overflowing: [...document.querySelectorAll(".study-row, .r-row, .sr1, .r-top")]
      .filter(el => el.scrollWidth > el.clientWidth + 1).length,
  };
}

async function oneSearch(browser, answer) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", problem => errors.push(String(problem)));
  await context.route("**/*", route => {
    const url = route.request().url();
    if (url === SITE + "/" || url.startsWith(SITE + "/?"))
      return route.fulfill({ contentType: "text/html; charset=utf-8", body: PAGE });
    if (url.startsWith(SITE + "/api/clues?"))
      return route.fulfill({ contentType: "application/json", body: JSON.stringify(answer) });
    if (url.startsWith(SITE + "/api/version"))
      return route.fulfill({ contentType: "application/json", body: JSON.stringify({fingerprint: "0123456789ab"}) });
    return route.abort();
  });
  await page.goto(SITE + "/?disease=" + answer.disease.id + "&tab=trials");
  await page.waitForSelector("#found", { state: "visible" });
  await page.click("#tab-trials");
  await page.evaluate(() => document.querySelectorAll("#panel-trials details").forEach(d => { d.open = true; }));
  const open = await page.$("#recruiting-toggle");
  if (open && await open.isVisible()) await open.click();
  await page.waitForTimeout(400);
  const out = await page.evaluate(read);
  if (SHOTS && answer.shots) {
    const card = await page.$("#studied-cards > .card");
    if (card) { const slot = await card.$('[data-slot="studies"]'); if (slot) await slot.screenshot({ path: SHOTS + "/card.png" }); }
    const list = await page.$("#recruiting-panel");
    if (list && await list.isVisible()) await list.screenshot({ path: SHOTS + "/recruiting.png" });
  }
  await context.close();
  return { errors, ...out };
}

(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const name of Object.keys(ANSWERS)) out[name] = await oneSearch(browser, ANSWERS[name]);
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(problem => { console.error(problem); process.exit(1); });
"""


def rec_row(n, year, phases=("PHASE2",), countries=("United States",)):
    nct = "NCT%08d" % n
    return {"nct_id": nct, "title": "Trial number %d" % n, "phases": list(phases),
            "countries": sorted(countries), "start_year": year,
            "url": LINK + nct + "#contacts-and-locations"}


def recruiting(rows):
    return {"checked": "2026-11-26", "total": len(rows),
            "countries": [{"name": "United States", "count": len(rows)}], "trials": rows}


def card_row(nct, year, phases=("PHASE3",), **kw):
    row = t4_trial(nct, phases=phases, **kw)
    row["start_year"] = year
    return row


@pytest.fixture(scope="module")
def answers(base):  # noqa: F811
    cards = [card_row("NCT00000011", 2024, phases=("PHASE1", "PHASE2")),
             card_row("NCT00000012", None, status="Finished", end="Ended 2019", phases=("PHASE2",)),
             card_row("NCT00000013", 2011, phases=[], role="Role not stated")]
    one = given(base, [MAIN], cards, total=3)
    # a card-row year, a missing year, and a row with no phase
    one["disease"] = {"id": "MONDO_0000040", "name": "pah"}
    one["recruiting"] = recruiting([
        rec_row(1, 2025, phases=("PHASE2", "PHASE3")), rec_row(2, None),
        rec_row(3, 2019, phases=[]), rec_row(4, 2024, phases=("EARLY_PHASE1",))])
    one["shots"] = True
    # An old answer from before this ticket: no start_year key on any row. Nothing is shown.
    old = copy.deepcopy(one)
    old["disease"] = {"id": "MONDO_0000041", "name": "pah"}
    for row in old["being_studied"][0]["studies"] + old["recruiting"]["trials"]:
        row.pop("start_year")
    old["shots"] = False
    # 21 rows, as in the ticket's example, with the longest phase words there are
    twenty_one = copy.deepcopy(one)
    twenty_one["disease"] = {"id": "MONDO_0000042", "name": "pah"}
    twenty_one["recruiting"] = recruiting([
        rec_row(n, 2000 + n if n % 4 else None,
                phases=[("PHASE1", "PHASE2"), ("EARLY_PHASE1",), ("PHASE2", "PHASE3"), ()][n % 4],
                countries=("United States", "United Kingdom", "Netherlands", "Philippines"))
        for n in range(1, 22)])
    twenty_one["shots"] = False
    return {"one": one, "old": old, "pah21": twenty_one}


@pytest.fixture(scope="module")
def seen(answers, tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    folder = tmp_path_factory.mktemp("start_year_3_40")
    (folder / "answers.json").write_text(json.dumps(answers), encoding="utf-8")
    run = subprocess.run([node, "-e", BROWSER_SCRIPT, str(PAGE_FILE), str(folder / "answers.json"), ""],
                         capture_output=True, text=True, timeout=300, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    out = json.loads(run.stdout)
    for name in answers:
        assert out[name]["errors"] == [], name
    return out


def test_card_rows_show_started_after_the_phase_and_nothing_when_there_is_no_year(seen):
    rows = seen["one"]["card"]
    assert [row["phase"]["text"] if row["phase"] else None for row in rows] == [
        "Phase 1/2 · Started 2024", "Phase 2", "Started 2011"]
    assert rows[1]["nct"] == "NCT00000012" and "Started" not in rows[1]["html"]


def test_recruiting_rows_show_started_after_the_phase_and_nothing_when_there_is_no_year(seen):
    tops = [row["phase"]["text"] if row["phase"] else None for row in seen["one"]["rec"]]
    assert tops == ["Phase 2/3 \u00b7 Started 2025", "Phase 2", "Started 2019",
                    "Early Phase 1 \u00b7 Started 2024"]


def test_an_answer_with_no_start_year_key_shows_exactly_what_it_showed_before(seen):
    assert "Started" not in json.dumps(seen["old"]["card"]) and "Started" not in json.dumps(seen["old"]["rec"])
    assert [row["phase"]["text"] for row in seen["old"]["card"] if row["phase"]] == ["Phase 1/2", "Phase 2"]


def test_the_year_has_the_phase_texts_size_colour_and_weight(seen):
    for row in seen["one"]["card"][:1] + seen["one"]["rec"][:1]:
        assert row["phase"]["size"] == "12px" and row["phase"]["weight"] == "700"
        assert row["phase"]["color"] == "rgb(75, 85, 99)" or row["phase"]["color"].startswith("rgb(")
    # same element, so the same colour as the rows that show a phase and no year
    assert seen["one"]["card"][0]["phase"]["color"] == seen["one"]["card"][1]["phase"]["color"]
    assert seen["one"]["rec"][0]["phase"]["color"] == seen["one"]["rec"][1]["phase"]["color"]


def test_the_21_pah_style_rows_each_end_with_started_and_a_year_or_nothing(seen):
    rows = seen["pah21"]["rec"]
    assert len(rows) == 21  # ticket HOME4: 10, then the steps, all opened by the script above
    for n, row in enumerate(rows, start=1):
        ends_with_year = re.search(r"Started \d{4}$", row["top"])
        assert bool(ends_with_year) == bool(n % 4), row["top"]
        if n % 4 == 0:
            assert "Started" not in row["top"]


@pytest.mark.parametrize("name", ["one", "old", "pah21"])
def test_at_390_px_no_row_is_wider_than_the_screen(seen, name):
    one = seen[name]
    assert one["screen"] == 390 and one["sideways"] is False
    assert one["widestCardRow"] <= 390 and one["widestRecRow"] <= 390
    assert one["overflowing"] == 0


def test_the_order_of_rows_does_not_change(seen, answers):
    for name in ("one", "old"):
        assert [r["nct"] for r in seen[name]["card"]] == [r["nct_id"] for r in answers[name]["being_studied"][0]["studies"]]
        assert [r["nct"] for r in seen[name]["rec"]] == [r["nct_id"] for r in answers[name]["recruiting"]["trials"]]
    assert [r["nct"] for r in seen["pah21"]["rec"]] == [
        r["nct_id"] for r in answers["pah21"]["recruiting"]["trials"]][:len(seen["pah21"]["rec"])]


# ------------------------------------------------------------- nothing sent to analytics

def test_analytics_still_gets_no_trial_number_disease_or_country():
    start = PAGE.index("window.moonlightVisit")
    code = PAGE[start:PAGE.index("</script>", start)]
    for word in ("start_year", "nct_id", "NCT", "disease", "country", "Started", "recruiting"):
        assert word not in code
