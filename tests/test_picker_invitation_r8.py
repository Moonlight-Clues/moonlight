"""Ticket R8. By-invitation-only countries in the picker (Recruiting now panel).

In R6 the country picker kept only countries with at least one recruiting
trial, so someone in a country with only by-invitation trials could not pick
their own country. Now:

  1. The picker lists every country with recruiting + by-invitation >= 1,
     in the same order as before.
  2. A chosen country with 0 recruiting and >= 1 by invitation says (W32):
     "No trials are recruiting in [the] X. 1 is by invitation only." (or
     "N are by invitation only."), then "Checked on ...".
  3. W33: such a country's option reads "X (by invitation only)".

Not changed: the gold number and the All countries line count recruiting
only; the default pick; the row order; W20 and W21; the panel stays hidden
when the whole disease has no recruiting trial; nothing about the country
goes to the address, storage or analytics.

No network. The saved fixtures/recruiting_r6/pah.json is the real PAH block.
"""

import json
import pathlib
import shutil
import subprocess
import urllib.parse

import pytest

from tests.test_by_invitation_r6 import INV, PAGE_FILE, PAH, PAH_FILE, R, W20, answer, block, trial

PAH_BLOCK = json.loads(PAH_FILE.read_text(encoding="utf-8"))
ONLY_INVITED = [c for c in PAH_BLOCK["countries"] if c["count"] == 0 and c["by_invitation_count"] >= 1]
RECRUITING = [c for c in PAH_BLOCK["countries"] if c["count"] >= 1]
PICKER = [c for c in PAH_BLOCK["countries"] if c["count"] + c["by_invitation_count"] >= 1]
SHOT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "ticket_R8_peru_by_invitation_390.png"


def small():
    """A made-up disease: Peru has one by-invitation trial and nothing recruiting; the United Kingdom has two
    (so the plural, and 'the'); Canada has one recruiting trial."""
    return block([trial("NCT00000004", R, "United States", "Canada"),
                  trial("NCT00000003", INV, "Peru"),
                  trial("NCT00000002", INV, "United Kingdom"),
                  trial("NCT00000001", INV, "United Kingdom")])


def answers():
    usinv = block([trial("NCT00000006", R, "Canada"), trial("NCT00000005", INV, "United States")])
    return {"pah": answer(PAH, PAH_BLOCK), "small": answer("MONDO_0000009", small()),
            "usinv": answer("MONDO_0000008", usinv)}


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
  const pick = document.getElementById("recruiting-country");
  return {
    number: document.getElementById("recruiting-number").textContent,
    fact: document.getElementById("recruiting-fact").textContent,
    picked: pick.value,
    options: [...pick.options].map(o => ({ value: o.value, text: o.textContent })),
    rows: [...document.querySelectorAll("#recruiting-rows > li")].map(li => ({
      nct: li.querySelector(".r-nct").textContent,
      invite: li.querySelector(".r-invite") ? li.querySelector(".r-invite").textContent : null,
    })),
    width: document.documentElement.clientWidth, scrollWidth: document.documentElement.scrollWidth,
  };
}

(async () => {
  const browser = await chromium.launch();
  const out = { errors: [], umami: [], addresses: [] };
  try {
    const context = await browser.newContext({ viewport: { width: 390, height: 900 }, deviceScaleFactor: SHOT ? 2 : 1 });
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
    const choose = async (name, open) => {
      await page.selectOption("#recruiting-country", { value: name });
      if (open && await page.$eval("#recruiting-list", el => el.hidden)) await page.click("#recruiting-toggle");
      const more = await page.$("#recruiting-show-all");
      if (more) await more.click();
      return page.evaluate(read);
    };
    await go("pah");
    out.pahDefault = await page.evaluate(read);
    out.pahPicked = {};
    for (const name of ["United States", ""].concat(JSON.parse(process.argv[4]))) out.pahPicked[name] = await choose(name, true);
    out.pahAddress = page.url();
    await go("small");
    out.smallDefault = await page.evaluate(read);
    out.smallPicked = {};
    for (const name of ["Peru", "United Kingdom", "Canada", ""]) out.smallPicked[name] = await choose(name, true);
    await choose("Peru", true);
    out.smallAddress = page.url();
    await go("usinv");
    out.usinvDefault = await page.evaluate(read);
    out.storage = await page.evaluate(() => JSON.stringify([Object.entries(localStorage), Object.entries(sessionStorage)]));
    out.visit = await page.evaluate(() => JSON.stringify(
      window.moonlightVisit("event", { website: "w", screen: "390x900", language: "en" })));
    if (SHOT) {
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
    run = subprocess.run([node, "-e", PAGE_SCRIPT, str(PAGE_FILE), str(path), shot,
                          json.dumps([c["name"] for c in ONLY_INVITED])],
                         capture_output=True, text=True, timeout=240)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    return run_page(tmp_path_factory.mktemp("r8"))


def w32(place, invited):
    return ("No trials are recruiting in %s. %s Checked on 30 November 2026."
            % (place, "1 is by invitation only." if invited == 1 else "%d are by invitation only." % invited))


def test_page_has_no_errors(seen):
    assert seen["errors"] == []


def test_the_saved_pah_fixture_has_four_by_invitation_only_countries():
    assert len(ONLY_INVITED) == 4
    assert all(c["by_invitation_count"] >= 1 for c in ONLY_INVITED)


def test_example_the_four_by_invitation_only_countries_are_in_the_picker_w33(seen):
    options = {o["value"]: o["text"] for o in seen["pahDefault"]["options"]}
    for c in ONLY_INVITED:
        assert options[c["name"]] == c["name"] + " (by invitation only)"


def test_picker_lists_every_country_with_a_trial_in_the_same_order_as_before(seen):
    got = seen["pahDefault"]["options"]
    expected = [{"value": c["name"],
                 "text": "%s (by invitation only)" % c["name"] if c["count"] == 0
                 else "%s (%d)" % (c["name"], c["count"])} for c in PICKER]
    assert got == expected + [{"value": "", "text": "All countries (34)"}]
    assert len(PICKER) == len(RECRUITING) + 4
    # The order is the API's order (A to Z): the recruiting countries keep their places.
    names = [o["value"] for o in got[:-1]]
    assert [n for n in names if n in {c["name"] for c in RECRUITING}] == [c["name"] for c in RECRUITING]


def test_example_picking_a_by_invitation_only_country_says_w32_and_lists_only_its_invitation_rows(seen):
    for c in ONLY_INVITED:
        got = seen["pahPicked"][c["name"]]
        assert got["fact"] == w32(c["name"], c["by_invitation_count"]), c["name"]
        mine = [t["nct_id"] for t in PAH_BLOCK["trials"] if c["name"] in t["countries"]]
        assert [r["nct"] for r in got["rows"]] == mine
        assert len(mine) == c["by_invitation_count"]
        assert all(r["invite"] == W20 for r in got["rows"])
        assert got["number"] == "0"  # the gold number counts recruiting trials only


def test_w32_never_says_zero_trials_or_one_more(seen):
    for got in list(seen["pahPicked"].values()) + list(seen["smallPicked"].values()):
        if got["fact"].startswith("No trials are recruiting"):
            assert "0 trials" not in got["fact"] and "more" not in got["fact"]


def test_w32_peru_one_and_the_united_kingdom_two_keep_the_word_the(seen):
    assert seen["smallPicked"]["Peru"]["fact"] == w32("Peru", 1)
    assert seen["smallPicked"]["Peru"]["fact"].startswith("No trials are recruiting in Peru. 1 is by invitation only.")
    assert seen["smallPicked"]["United Kingdom"]["fact"] == w32("the United Kingdom", 2)
    assert [o["text"] for o in seen["smallDefault"]["options"] if o["value"] in ("Peru", "United Kingdom")] == [
        "Peru (by invitation only)", "United Kingdom (by invitation only)"]


def test_the_gold_number_and_the_all_countries_line_count_recruiting_only(seen):
    got = seen["pahPicked"][""]
    assert got["number"] == "34"  # All countries: the recruiting total
    assert got["fact"] == ("34 trials are recruiting in %d countries. 3 more are by invitation only. "
                           "Checked on 30 November 2026." % len(RECRUITING))
    small_all = seen["smallPicked"][""]
    assert small_all["number"] == "1"
    assert len([c for c in small()["countries"] if c["count"] >= 1]) == 2  # N: United States and Canada only
    assert small_all["fact"] == "1 trial is recruiting in 2 countries. 3 more are by invitation only. Checked on 30 November 2026."


def test_united_states_is_still_21_recruiting_with_2_more_by_invitation(seen):
    assert seen["pahDefault"]["picked"] == "United States"
    assert seen["pahDefault"]["fact"] == ("21 trials are recruiting in the United States. "
                                          "2 more are by invitation only. Checked on 30 November 2026.")
    assert seen["pahPicked"]["United States"]["fact"] == seen["pahDefault"]["fact"]
    assert seen["pahDefault"]["number"] == "21"  # the gold number follows the pick, recruiting only


def test_the_default_pick_is_united_states_when_it_has_a_recruiting_trial_else_all_countries(seen):
    assert seen["smallDefault"]["picked"] == "United States"
    # Here the United States has only a by-invitation trial: it is in the picker, but not the default.
    got = seen["usinvDefault"]
    assert got["picked"] == ""
    assert {"value": "United States", "text": "United States (by invitation only)"} in got["options"]
    assert got["fact"] == ("No trial is recruiting in the United States. 1 trial is recruiting in 1 country. "
                           "1 more is by invitation only. Checked on 30 November 2026.")


def test_a_recruiting_country_keeps_its_old_line(seen):
    assert seen["smallPicked"]["Canada"]["fact"] == "1 trial is recruiting in Canada. Checked on 30 November 2026."


def test_at_390_there_is_no_sideways_scroll(seen):
    for group in ("pahPicked", "smallPicked"):
        for name, got in seen[group].items():
            assert got["scrollWidth"] == got["width"] == 390, (group, name)
    for key in ("pahDefault", "smallDefault"):
        assert seen[key]["scrollWidth"] == seen[key]["width"] == 390


def test_nothing_about_the_country_goes_to_the_address_storage_or_analytics(seen):
    names = {c["name"] for c in PAH_BLOCK["countries"]} | {"Peru", "invitation"}
    for sent in seen["umami"] + [seen["visit"], seen["pahAddress"], seen["smallAddress"], seen["storage"]]:
        assert not any(word in sent or urllib.parse.quote(word) in sent for word in names), sent


def test_the_panel_stays_hidden_when_the_whole_disease_has_no_recruiting_trial():
    text = PAGE_FILE.read_text(encoding="utf-8")
    assert "data && data.total >= 1 &&" in text
