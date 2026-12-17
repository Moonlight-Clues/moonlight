"""Ticket 3.42. After "Show all" in the box of medicines found only on
ClinicalTrials.gov, keyboard focus goes to the first newly shown item,
as ticket R4 already does in the other three places.
Ticket HOME4: "Show all" is now r2_style's "Show {k} more", 10 at a time; the
page is web/index.html as disease_page.py serves it (tests/served_steps.py),
whose r2_style script focuses the first new card's link.

Saved answers only. The browser never reaches the network.
"""

import json
import pathlib
import shutil
import subprocess

import pytest

import served_steps

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIRST = 10  # ticket HOME4 (was 20)
TOTAL = 25

BROWSER = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[1], "utf-8");
const ANSWER = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const SITE = "http://moonlight.test";

(async () => {
  const browser = await chromium.launch();
  const out = {};
  try {
    const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", problem => errors.push(String(problem)));
    await context.route("**/*", route => {
      const url = route.request().url();
      if (url === SITE + "/" || url.startsWith(SITE + "/?"))
        return route.fulfill({ contentType: "text/html; charset=utf-8", body: PAGE });
      if (url.startsWith(SITE + "/api/clues?"))
        return route.fulfill({ contentType: "application/json", body: JSON.stringify(ANSWER) });
      if (url.startsWith(SITE + "/api/version"))
        return route.fulfill({ contentType: "application/json", body: '{"fingerprint":"0123456789ab","revision":"local"}' });
      return route.abort();
    });
    await page.goto(SITE + "/?disease=" + ANSWER.disease.id + "&tab=trials");
    await page.waitForSelector("#found", { state: "visible" });
    out.buttonText = await page.textContent("#ctgov-only-rest > summary");
    await page.focus("#ctgov-only-rest > summary");
    await page.keyboard.press("Enter");
    out.focus = await page.evaluate(() => {
      const el = document.activeElement;
      const list = document.getElementById("ctgov-only-cards");
      const card = el.closest("#ctgov-only-cards > .card");  // ticket HOME4: the card or its first link
      const name = card && card.querySelector('[data-slot="medicine-name"]');
      return {
        tag: el.tagName,
        inList: Boolean(card),
        index: [...list.children].indexOf(card),
        name: name ? name.textContent : null,
        visible: el.checkVisibility(),
      };
    });
    out.shown = await page.evaluate(() =>
      [...document.querySelectorAll("#ctgov-only-cards > .card")].filter(c => c.checkVisibility()).length);
    out.next = await page.evaluate(() => (e => e ? e.textContent : null)(document.querySelector("#ctgov-only-rest > summary")));
    out.errors = errors;
  } finally {
    await browser.close();
  }
  process.stdout.write(JSON.stringify(out));
})().catch(problem => { process.stderr.write(String(problem && problem.stack || problem)); process.exit(1); });
"""


def _answer():
    return {
        "disease": {"id": "MONDO_T342", "name": "Example disease"},
        "about_disease": {"description": "", "source": None, "also_called": []},
        "rule_text": "Ordered.",
        "approved": [],
        "being_studied": [],
        "new_clues": [],
        "left_out": {"not_approved": 0, "unclear_link": 0},
        "ctgov_only": {
            "trials": TOTAL, "note": "note", "line": "line",
            "cards": [{"name": f"Listed drug {i}"} for i in range(1, TOTAL + 1)],
        },
    }


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    answer = tmp_path_factory.mktemp("t342") / "answer.json"
    answer.write_text(json.dumps(_answer()), encoding="utf-8")
    run = subprocess.run(
        [node, "-e", BROWSER, str(served_steps.page_file(answer.parent)), str(answer)],
        capture_output=True, text=True, timeout=120, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


def test_focus_after_show_all_in_the_ctgov_only_box(seen):
    assert seen["errors"] == []
    assert seen["buttonText"] == "Show 10 more"
    f = seen["focus"]
    assert f["tag"] != "BODY"
    assert f["inList"] and f["index"] == FIRST and f["visible"]
    assert f["name"] == "Listed drug %d" % (FIRST + 1)
    assert seen["shown"] == 2 * FIRST and seen["next"] == "Show %d more" % (TOTAL - 2 * FIRST)
