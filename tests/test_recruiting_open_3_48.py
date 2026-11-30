"""Ticket 3.48. Short Recruiting now lists open by themselves.

Desk rows 83 and 84: two Meniere's trials were reported missing or hard to
find, though both are in the Recruiting now panel. The list used to start
shut, so a two-trial list took 2 taps and 2 scrolls on a phone. Now:

  1. When the list for the current pick (a country, or All countries) holds
     3 rows or fewer, counting recruiting AND by-invitation rows, it starts
     open and the toggle says "Hide" (as when opened by hand).
  2. With more than 3 rows it starts shut, as before.
  3. When the person changes country, the same rule is applied to the new
     pick, unless they have already opened or shut the list by hand for this
     disease, in which case it stays as they set it.
  4. None of this goes to the address, storage or analytics.

Not changed: the gold number, the count line, W20 to W22, W32 and W33, the
row order, "Show all", focus after "Show all", the 20-row first view.

No network. fixtures/recruiting_3_48/meniere.json is the real Meniere's
block (MONDO_0007972) read from the saved trials file; the edge counts use
small made-up diseases.
"""

import json
import pathlib
import shutil
import subprocess
import urllib.parse

import pytest

from tests.test_by_invitation_r6 import INV, PAGE_FILE, R, answer, block, trial

ROOT = pathlib.Path(__file__).resolve().parent.parent
MENIERE_FILE = ROOT / "fixtures" / "recruiting_3_48" / "meniere.json"
MENIERE = json.loads(MENIERE_FILE.read_text(encoding="utf-8"))
SHOT = ROOT / "docs" / "ticket_3.48_meniere_390.png"
US = "United States"


def nct(n):
    return "NCT0000%04d" % n


def many(first, count, status, *countries):
    return [trial(nct(first + i), status, *countries) for i in range(count)]


def diseases():
    """Made-up diseases. The United States is the default pick in each (it has a recruiting trial)."""
    return {
        # 2 rows in the United States.
        "two": block(many(1, 2, R, US)),
        # 3 rows: 2 recruiting + 1 by invitation. The by-invitation row counts.
        "three": block(many(10, 2, R, US) + many(20, 1, INV, US)),
        # 4 rows: 3 recruiting + 1 by invitation.
        "four": block(many(30, 3, R, US) + many(40, 1, INV, US)),
        # A long pick (United States, 5 rows) and short ones (Canada 2 rows, Peru 1 by-invitation row).
        "mix": block(many(50, 5, R, US) + many(60, 2, R, "Canada") + many(70, 1, INV, "Peru")),
        # A short pick first (United States, 2 rows), then a long one (Canada, 5 rows).
        "short_first": block(many(80, 2, R, US) + many(90, 5, R, "Canada") + many(100, 2, R, "Peru")),
        "meniere": MENIERE,
    }


def answers():
    return {key: answer("MONDO_00000%02d" % n, rec) for n, (key, rec) in enumerate(diseases().items(), 1)}


PAGE_SCRIPT = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[1], "utf-8");
const ANSWERS = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const SHOT = process.argv[3] || "";
const SITE = "http://moonlight.test";
const BY_ID = {};
for (const answer of Object.values(ANSWERS)) BY_ID[answer.disease.id] = answer;

function read() {
  const toggle = document.getElementById("recruiting-toggle");
  return {
    picked: document.getElementById("recruiting-country").value,
    number: document.getElementById("recruiting-number").textContent,
    fact: document.getElementById("recruiting-fact").textContent,
    listHidden: document.getElementById("recruiting-list").hidden,
    toggle: toggle.textContent,
    expanded: toggle.getAttribute("aria-expanded"),
    rows: [...document.querySelectorAll("#recruiting-rows > li")].map(li => li.querySelector(".r-nct").textContent),
    showAll: Boolean(document.getElementById("recruiting-show-all")),
    width: document.documentElement.clientWidth, scrollWidth: document.documentElement.scrollWidth,
  };
}

(async () => {
  const browser = await chromium.launch();
  const out = { errors: [], umami: [], addresses: [] };
  try {
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: SHOT ? 2 : 1 });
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
    const pick = async name => { await page.selectOption("#recruiting-country", { value: name }); return page.evaluate(read); };
    const tap = async () => { await page.click("#recruiting-toggle"); return page.evaluate(read); };

    for (const key of ["two", "three", "four", "meniere"]) { await go(key); out[key] = await page.evaluate(read); }

    // Long -> short -> long -> All countries, no taps by hand.
    await go("mix");
    out.mix = { start: await page.evaluate(read) };
    out.mix.canada = await pick("Canada");
    out.mix.peru = await pick("Peru");
    out.mix.us = await pick("United States");
    out.mix.all = await pick("");

    // Short -> long with no taps: the long one is shut.
    await go("short_first");
    out.shortFirst = { start: await page.evaluate(read) };
    out.shortFirst.canada = await pick("Canada");
    out.shortFirst.peru = await pick("Peru");

    // Shut by hand on a short list, then change country (short and long): stays shut.
    await go("short_first");
    out.handShut = { tapped: await tap() };
    out.handShut.peru = await pick("Peru");
    out.handShut.canada = await pick("Canada");
    out.handShut.us = await pick("United States");

    // Opened by hand on a long list, then change country (short): stays open; and a long one.
    await go("mix");
    out.handOpen = { tapped: await tap() };
    out.handOpen.canada = await pick("Canada");
    out.handOpen.us = await pick("United States");
    out.handOpen.tappedAgain = await tap();   // the toggle still works both ways
    out.handOpen.canadaAfterShut = await pick("Canada");

    // A new disease starts fresh: the hand choice is not carried over.
    await go("short_first");
    out.fresh = await page.evaluate(read);

    out.address = page.url();
    out.storage = await page.evaluate(() => JSON.stringify([Object.entries(localStorage), Object.entries(sessionStorage)]));
    out.visit = await page.evaluate(() => JSON.stringify(
      window.moonlightVisit("event", { website: "w", screen: "390x844", language: "en" })));

    if (SHOT) {
      await go("meniere");
      await page.locator("#recruiting-panel").scrollIntoViewIfNeeded();
      await page.screenshot({ path: SHOT, fullPage: false });
    }
  } finally {
    await browser.close();
  }
  process.stdout.write(JSON.stringify(out));
})().catch(problem => { process.stderr.write(String(problem && problem.stack || problem)); process.exit(1); });
"""


def run_page(tmp_path, shot=""):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    path = tmp_path / "answers.json"
    path.write_text(json.dumps(answers()))
    run = subprocess.run([node, "-e", PAGE_SCRIPT, str(PAGE_FILE), str(path), shot],
                         capture_output=True, text=True, timeout=240)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    return run_page(tmp_path_factory.mktemp("o348"))


def is_open(got, rows):
    assert got["listHidden"] is False
    assert got["expanded"] == "true"
    assert got["toggle"].startswith("Hide the trial")
    assert len(got["rows"]) == rows


def is_shut(got):
    assert got["listHidden"] is True
    assert got["expanded"] == "false"
    assert got["toggle"].startswith("See the trial")
    assert got["rows"] == []


def test_page_has_no_errors(seen):
    assert seen["errors"] == []


def test_the_saved_meniere_fixture_has_two_united_states_rows():
    rows = [t for t in MENIERE["trials"] if US in t["countries"]]
    assert [t["nct_id"] for t in rows] == ["NCT05582837", "NCT03587701"]


# ------------------------------------------------------------ the counts

def test_example_a_two_row_list_starts_open(seen):
    is_open(seen["two"], 2)
    assert seen["two"]["toggle"] == "Hide the trials"


def test_a_three_row_list_starts_open_counting_by_invitation_rows(seen):
    is_open(seen["three"], 3)
    assert seen["three"]["fact"].startswith("2 trials are recruiting in the United States. 1 more is by invitation only.")


def test_a_four_row_list_starts_shut(seen):
    is_shut(seen["four"])
    assert seen["four"]["toggle"] == "See the trials"
    assert seen["four"]["number"] == "3"  # 3 recruiting + 1 by invitation: the gold number is recruiting only


def test_a_long_list_still_starts_shut_and_a_one_row_list_says_the_trial(seen):
    is_shut(seen["mix"]["start"])
    is_open(seen["mix"]["peru"], 1)
    assert seen["mix"]["peru"]["toggle"] == "Hide the trial"


def test_example_meniere_shows_both_rows_with_no_tap(seen):
    got = seen["meniere"]
    assert got["picked"] == US
    is_open(got, 2)
    assert got["rows"] == ["NCT05582837", "NCT03587701"]
    assert got["number"] == "2"
    assert got["fact"] == "2 trials are recruiting in the United States. Checked on 30 November 2026."


# ------------------------------------------------------ changing country

def test_switching_from_a_long_pick_to_a_short_one_opens_it(seen):
    mix = seen["mix"]
    is_shut(mix["start"])
    is_open(mix["canada"], 2)
    is_open(mix["peru"], 1)       # a by-invitation-only country: 1 row
    is_shut(mix["us"])            # back to the long pick: the rule shuts it again
    is_shut(mix["all"])           # All countries: 8 rows


def test_switching_from_a_short_pick_to_a_long_one_shuts_it(seen):
    got = seen["shortFirst"]
    is_open(got["start"], 2)
    is_shut(got["canada"])
    is_open(got["peru"], 2)


def test_a_list_the_person_shut_by_hand_stays_shut_after_a_country_change(seen):
    got = seen["handShut"]
    is_open(seen["shortFirst"]["start"], 2)
    is_shut(got["tapped"])
    for key in ("peru", "canada", "us"):
        is_shut(got[key])


def test_a_list_the_person_opened_by_hand_stays_open_after_a_country_change(seen):
    got = seen["handOpen"]
    is_open(got["tapped"], 5)
    is_open(got["canada"], 2)
    is_open(got["us"], 5)
    is_shut(got["tappedAgain"])
    is_shut(got["canadaAfterShut"])


def test_a_new_disease_starts_by_the_rule_not_by_the_last_hand_choice(seen):
    is_open(seen["fresh"], 2)


# ----------------------------------------------------- what must not change

def test_the_count_line_row_order_and_show_all_are_as_before(seen):
    four = seen["four"]
    assert four["fact"] == "3 trials are recruiting in the United States. 1 more is by invitation only. Checked on 30 November 2026."
    assert seen["mix"]["all"]["number"] == "7"
    assert seen["mix"]["all"]["showAll"] is False  # 8 rows, under the 20-row first view
    assert seen["handOpen"]["tapped"]["rows"] == [nct(50 + i) for i in range(5)]


def test_at_390_there_is_no_sideways_scroll(seen):
    def walk(value):
        if isinstance(value, dict):
            if "scrollWidth" in value:
                yield value
            for v in value.values():
                yield from walk(v)
    states = list(walk(seen))
    assert len(states) >= 20
    for got in states:
        assert got["scrollWidth"] == got["width"] == 390


def test_nothing_goes_to_the_address_storage_or_analytics(seen):
    words = {"Canada", "Peru", "Hide", "open"}
    assert seen["address"].endswith("tab=trials")
    for sent in seen["umami"] + [seen["visit"], seen["address"], seen["storage"]]:
        assert not any(w in sent or urllib.parse.quote(w) in sent for w in words), sent
    assert seen["storage"] == "[[],[]]"


def test_the_short_list_limit_is_one_named_number():
    page = PAGE_FILE.read_text(encoding="utf-8")
    assert page.count("RECRUITING_SHORT") >= 2
    assert "const RECRUITING_SHORT = 3;" in page
