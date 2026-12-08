"""Ticket 3.41. One line in the "Recruiting now" panel for European countries.

"Trials in Europe are also listed on the EU register." The words "the EU
register" are a link. Moonlight does NOT read the EU register: the link is
only a door.

The address is never written in the page. It comes from the API, in the
"recruiting" block, as "eu_register_url" (same pattern as the trial rows),
and the page builds the <a> in its script. If the answer has no such key, no
line shows.

Saved answers only. The browser never reaches the network: every request is
answered here. The countries are the names trials.sqlite itself uses.
"""

import json
import pathlib
import shutil
import sqlite3
import subprocess

import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient

from moonlight import api, trials

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE_FILE = ROOT / "web" / "index.html"
TRIALS_FILE = ROOT / "tests" / "fixtures" / "trials_2026-11-30.sqlite"

EU_URL = "https://euclinicaltrials.eu/"
LINE = "Trials in Europe are also listed on the EU register."
CAUTION = "Not every trial is listed. This is not advice to join one."

# Kashish's list of 30: the EU and EEA countries the register covers.
EU30 = ["Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia",
        "Finland", "France", "Germany", "Greece", "Hungary", "Iceland", "Ireland", "Italy",
        "Latvia", "Liechtenstein", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Norway",
        "Poland", "Portugal", "Romania", "Slovakia", "Slovenia", "Spain", "Sweden"]
# trials.sqlite has no trial in Liechtenstein today, so it has no spelling there.
NOT_IN_THE_FILE_TODAY = ["Liechtenstein"]


def file_countries():
    con = sqlite3.connect("file:%s?mode=ro" % TRIALS_FILE, uri=True)
    try:
        names = set()
        for (raw,) in con.execute("SELECT countries FROM studies"):
            names.update(json.loads(raw))
        return sorted(names)
    finally:
        con.close()


@pytest.fixture(scope="module")
def names_in_the_file():
    return file_countries()


# ----------------------------------------------------------------- the list

def test_there_are_30_and_29_are_spelled_in_the_file_exactly_as_listed(names_in_the_file):
    assert len(EU30) == 30 and len(set(EU30)) == 30
    missing = [name for name in EU30 if name not in names_in_the_file]
    assert missing == NOT_IN_THE_FILE_TODAY


# ----------------------------------------------------------------- the API

def test_the_address_is_one_constant_in_trials_next_to_study_url():
    assert trials.EU_REGISTER_URL == EU_URL


def _ask(recruiting_file):
    api.forget_answers()
    base = {"disease": {"id": "D", "name": "d"}, "approved": [], "new_clues": []}

    class Fake:
        checked = api._today().isoformat()

        def recruiting_for(self, disease_id, today=None):
            return [{"nct_id": "NCT1", "title": "t", "phases": ["Phase 2"], "countries": ["Germany"],
                     "url": "https://clinicaltrials.gov/study/NCT1#contacts-and-locations"}]

    file = Fake() if recruiting_file else None
    with patch.object(api, "_trials", file), patch.object(api, "_build_clues", return_value=dict(base)), \
            patch.object(api, "remembered_version", return_value=None):
        response = TestClient(api.app).get("/api/clues", params={"disease_id": "D"})
    assert response.status_code == 200
    return response.json()


def test_the_recruiting_block_carries_the_address():
    assert _ask(True)["recruiting"]["eu_register_url"] == EU_URL


def test_no_recruiting_block_means_no_address_anywhere():
    answer = _ask(False)
    assert answer["recruiting"] is None
    assert "eu_register_url" not in answer


# ----------------------------------------------------------------- the page text

def test_the_page_never_writes_the_address_or_target_in_its_text():
    page = PAGE_FILE.read_text()
    # Ticket HOME1: the home page's row holds two outside links; only those exact anchors are taken out.
    row = '<a href="https://doi.org/10.5281/zenodo.24960362" target="_blank" rel="noopener noreferrer">Data (Zenodo)</a><a href="https://mcp.moonlightclues.com/" target="_blank" rel="noopener noreferrer">For AI assistants</a>'
    assert page.count(row) == 1
    page = page.replace(row, "", 1)
    assert "euclinicaltrials" not in page.lower()
    assert "http" not in page.lower().replace("https://cloud.umami.is/script.js", "")
    assert "target=" not in page
    assert "eu_register_url" in page  # it reads the address from the answer


# ----------------------------------------------------------------- in a real browser

def trial(n, countries):
    nct = "NCT%08d" % n
    return {"nct_id": nct, "title": "Trial number %d" % n, "phases": ["PHASE2"], "countries": sorted(countries),
            "url": "https://clinicaltrials.gov/study/%s#contacts-and-locations" % nct}


def recruiting(trials_list, eu_url=EU_URL):
    counts = {}
    for item in trials_list:
        for name in set(item["countries"]):
            counts[name] = counts.get(name, 0) + 1
    block = {"checked": "2026-11-26", "total": len(trials_list),
             "countries": [{"name": n, "count": counts[n]} for n in sorted(counts)],
             "trials": trials_list}
    if eu_url is not None:
        block["eu_register_url"] = eu_url
    return block


def page_answer(disease_id, rec):
    return {
        "disease": {"id": disease_id, "name": "pah"},
        "about_disease": {"also_called": [], "description": ""},
        "rule_text": "Connections worth reading about, never treatments.",
        "approved": [], "narrower": [], "wider_group": [], "wrong_approvals_box": [], "no_regulator_box": [],
        "new_clues": [],
        "being_studied": [{"id": "CHEMBL_T", "medicine": "Udenafil", "forms": ["Udenafil"],
                           "proteins": [{"symbol": "GENE1", "direction": "down", "points": 40}],
                           "reports": 2, "source": "https://example.test/t", "trial_phase": "Phase 2"}],
        "more_in_trials": [], "new_in_trials": [], "opposite_way_box": [], "wrong_way_line": "",
        "left_out": {"not_approved": 0, "unclear_link": 0},
        "recruiting": rec,
    }


def build_answers(every_name):
    one_each = [trial(i, [name]) for i, name in enumerate(every_name, start=1)]
    one_each.append(trial(9000, ["Liechtenstein"]))
    answers = {
        "everyone": page_answer("MONDO_0000001", recruiting(one_each)),
        "nourl": page_answer("MONDO_0000002", recruiting([trial(1, ["Germany", "United States"])], None)),
        "emptyurl": page_answer("MONDO_0000003", recruiting([trial(1, ["Germany", "United States"])], "")),
        "pair": page_answer("MONDO_0000004", recruiting([trial(1, ["Germany", "United States"]),
                                                          trial(2, ["Switzerland", "United Kingdom"])])),
    }
    return answers


BROWSER_SCRIPT = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[1], "utf-8");
const ANSWERS = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const WIDTH = Number(process.argv[3]);
const SHOT = process.argv[4] || "";
const SITE = "http://moonlight.test";
const BY_ID = {};
for (const answer of Object.values(ANSWERS)) BY_ID[answer.disease.id] = answer;

function read() {
  const line = document.getElementById("recruiting-eu");
  const caution = document.getElementById("recruiting-caution");
  const shown = Boolean(line) && line.getClientRects().length > 0;
  const link = line ? line.querySelector("a") : null;
  const css = (el, p) => getComputedStyle(el)[p];
  return {
    inDom: Boolean(line),
    shown,
    text: shown ? line.textContent : null,
    linkWords: shown && link ? link.textContent : null,
    linkCount: line ? line.querySelectorAll("a").length : 0,
    href: link ? link.getAttribute("href") : null,
    target: link ? link.getAttribute("target") : null,
    rel: link ? link.getAttribute("rel") : null,
    umamiAttrs: link ? [...link.attributes].map(a => a.name).filter(n => n.startsWith("data-")) : [],
    directlyAbove: shown && line.nextElementSibling === caution,
    above: shown ? line.getBoundingClientRect().bottom <= caution.getBoundingClientRect().top + 0.5 : null,
    cautionText: caution.textContent,
    cautionShown: caution.getClientRects().length > 0,
    sameStyle: shown ? ["fontSize", "lineHeight", "letterSpacing", "fontWeight", "color", "marginTop", "marginBottom"]
      .map(p => css(line, p) === css(caution, p)) : null,
    sameFont: shown ? css(line, "fontFamily") === css(caution, "fontFamily") : null,
    linkColor: shown && link ? css(link, "color") : null,
    lineColor: shown ? css(line, "color") : null,
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
    address: location.search + location.hash,
  };
}

async function open(browser, umami, eu) {
  const context = await browser.newContext({ viewport: { width: WIDTH, height: 900 } });
  const page = await context.newPage();
  page.setDefaultTimeout(15000);
  const errors = [];
  page.on("pageerror", problem => errors.push(String(problem)));
  await context.route("**/*", route => {
    const url = route.request().url();
    if (url.includes("umami")) { umami.push(route.request().method() + " " + url + " " + (route.request().postData() || "")); return route.abort(); }
    if (url.startsWith("https://euclinicaltrials.eu")) {
      eu.push(url);
      return route.fulfill({ contentType: "text/html; charset=utf-8", body: "<!doctype html><title>EU</title>" });
    }
    if (url === SITE + "/" || url.startsWith(SITE + "/?"))
      return route.fulfill({ contentType: "text/html; charset=utf-8", body: PAGE });
    if (url.startsWith(SITE + "/api/clues?")) {
      const id = new URL(url).searchParams.get("disease_id");
      return route.fulfill({ contentType: "application/json", body: JSON.stringify(BY_ID[id]) });
    }
    if (url.startsWith(SITE + "/api/version"))
      return route.fulfill({ contentType: "application/json", body: JSON.stringify({fingerprint: "0123456789ab"}) });
    if (url.startsWith("https://clinicaltrials.gov/"))
      return route.fulfill({ contentType: "text/html; charset=utf-8", body: "<!doctype html><title>Trial</title>" });
    return route.abort();
  });
  return { context, page, errors };
}

async function gotoTab(page, key) {
  await page.goto(SITE + "/?disease=" + ANSWERS[key].disease.id + "&tab=trials");
  await page.waitForSelector("#found", { state: "visible" });
  await page.waitForTimeout(250);
}

(async () => {
  const browser = await chromium.launch();
  const out = { errors: [] };
  try {
    const umami = [], eu = [];
    const { context, page, errors } = await open(browser, umami, eu);

    // Every country in the picker, one by one, and All countries.
    await gotoTab(page, "everyone");
    out.start = await page.evaluate(read);
    out.each = {};
    const values = await page.evaluate(() => [...document.getElementById("recruiting-country").options].map(o => o.value));
    for (const value of values) {
      await page.selectOption("#recruiting-country", { value });
      const r = await page.evaluate(read);
      out.each[value] = { shown: r.shown, text: r.text, href: r.href, linkWords: r.linkWords };
    }

    // Missing or empty address: no line at all, for any country.
    for (const key of ["nourl", "emptyurl"]) {
      await gotoTab(page, key);
      out[key] = {};
      for (const value of ["Germany", "United States", ""]) {
        await page.selectOption("#recruiting-country", { value });
        const r = await page.evaluate(read);
        out[key][value || "all"] = { shown: r.shown, inDom: r.inDom, text: r.text, links: r.linkCount };
      }
    }

    // Germany, opened and closed, with the line's looks and links.
    await gotoTab(page, "pair");
    await page.selectOption("#recruiting-country", { value: "Germany" });
    out.germany = await page.evaluate(read);
    out.europeOnlyChange = [];
    for (const value of ["Switzerland", "United Kingdom", "United States", "", "Germany"]) {
      await page.selectOption("#recruiting-country", { value });
      const r = await page.evaluate(read);
      out.europeOnlyChange.push({ value, shown: r.shown });
    }
    await page.click("#recruiting-toggle");
    out.germanyOpen = await page.evaluate(read);
    await page.click("#recruiting-toggle");

    // The link is not a load: nothing asked the EU site anything so far.
    out.euRequestsBeforeClick = eu.length;
    const umamiBefore = umami.length;
    const addressBefore = await page.evaluate(() => location.href);
    const [popup] = await Promise.all([context.waitForEvent("page"), page.click("#recruiting-eu a")]);
    out.popupUrl = popup.url();
    await popup.close();
    out.umamiAfterClick = umami.slice(umamiBefore);
    out.addressSame = addressBefore === await page.evaluate(() => location.href);
    out.stillOnPage = await page.evaluate(() => location.pathname);

    if (SHOT) {
      await page.selectOption("#recruiting-country", { value: "Germany" });
      await page.locator("#recruiting-panel").screenshot({ path: SHOT });
    }
    out.errors.push(...errors);
  } finally {
    await browser.close();
  }
  process.stdout.write(JSON.stringify(out));
})().catch(problem => { process.stderr.write(String(problem && problem.stack || problem)); process.exit(1); });
"""


@pytest.fixture(scope="module", params=[390, 1280], ids=["390px", "1280px"])
def seen(request, tmp_path_factory, names_in_the_file):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    path = tmp_path_factory.mktemp("t341") / "answers.json"
    path.write_text(json.dumps(build_answers(names_in_the_file)))
    run = subprocess.run([node, "-e", BROWSER_SCRIPT, str(PAGE_FILE), str(path), str(request.param)],
                         capture_output=True, text=True, timeout=240)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_no_page_errors(seen):
    assert seen["errors"] == []


def test_germany_shows_the_line_with_the_exact_words(seen):
    g = seen["germany"]
    assert g["shown"] and g["text"] == LINE


def test_the_link_is_the_three_words_and_only_them(seen):
    g = seen["germany"]
    assert g["linkCount"] == 1 and g["linkWords"] == "the EU register"
    assert g["href"] == EU_URL


def test_the_link_opens_in_a_new_tab_safely(seen):
    g = seen["germany"]
    assert g["target"] == "_blank" and g["rel"] == "noopener noreferrer"


def test_the_line_is_directly_above_the_caution_which_is_unchanged(seen):
    g = seen["germany"]
    assert g["directlyAbove"] and g["above"]
    assert g["cautionText"] == CAUTION and g["cautionShown"]


def test_the_line_is_styled_like_the_caution_with_no_new_colour(seen):
    g = seen["germany"]
    assert all(g["sameStyle"]) and g["sameFont"]
    assert g["linkColor"] == g["lineColor"]  # the link uses the line's own colour


def test_no_sideways_scroll(seen):
    assert seen["germany"]["scrollWidth"] <= seen["germany"]["clientWidth"]
    assert seen["germanyOpen"]["scrollWidth"] <= seen["germanyOpen"]["clientWidth"]


def test_exactly_the_30_countries_show_it_and_no_other(seen, names_in_the_file):
    shown = sorted(name for name, r in seen["each"].items() if r["shown"])
    picker = set(seen["each"]) - {""}
    assert shown == sorted(name for name in EU30 if name in picker)
    assert set(EU30) <= picker  # Liechtenstein is in the picker here (the test's own trial) and shows
    assert len(shown) == 30
    for name in picker - set(EU30):
        assert not seen["each"][name]["shown"], name
    for name in shown:
        assert seen["each"][name]["text"] == LINE and seen["each"][name]["href"] == EU_URL


def test_the_near_misses_do_not_show_it(seen):
    for name in ("United Kingdom", "Switzerland", "United States", "Turkey (Türkiye)", "Russia",
                 "Ukraine", "Netherlands Antilles", "Serbia", "Albania", "Faroe Islands", "Holy See"):
        assert not seen["each"][name]["shown"], name


def test_all_countries_does_not_show_it(seen):
    assert seen["each"][""]["shown"] is False
    assert seen["start"]["shown"] is False  # the page opens on the United States


def test_pair_scene_follows_the_picked_country(seen):
    assert seen["europeOnlyChange"] == [
        {"value": "Switzerland", "shown": False}, {"value": "United Kingdom", "shown": False},
        {"value": "United States", "shown": False}, {"value": "", "shown": False},
        {"value": "Germany", "shown": True}]


@pytest.mark.parametrize("key", ["nourl", "emptyurl"])
def test_no_address_in_the_answer_means_no_line_at_all(seen, key):
    for place, r in seen[key].items():
        assert r["shown"] is False and r["links"] == 0 and not r["text"], (key, place)


def test_a_link_is_not_a_load(seen):
    assert seen["euRequestsBeforeClick"] == 0  # loading, picking, opening the list: nothing asked the EU site


def test_clicking_it_opens_the_register_and_sends_analytics_nothing(seen):
    assert seen["popupUrl"].startswith(EU_URL)
    assert seen["germany"]["umamiAttrs"] == []  # no data-umami-event or any other data- attribute
    assert seen["umamiAfterClick"] == []
    assert seen["addressSame"] and seen["stillOnPage"] == "/"
