"""Ticket D2-H. The ClinicalTrials.gov-only box counts medicines first, trials second,
and the three tab labels never wrap. Checked at 360 and 390 px in a real browser.
Saved answers only. No network."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / "web" / "index.html").read_text(encoding="utf-8")

BROWSER = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const FONT = process.argv[3];  // "" keeps the page's own font; a name forces that family on the tabs
const PAGE = fs.readFileSync(process.argv[1], "utf-8").replace("</head>",
  FONT ? "<style>.tab,.tab *{font-family:'" + FONT + "' !important}</style></head>" : "</head>");
const ANSWER = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const SITE = "http://moonlight.test";
(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const width of [360, 390]) {
    const context = await browser.newContext({ viewport: { width, height: 800 } });
    const page = await context.newPage();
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
    out[width] = await page.evaluate(() => {
      // worst case: every tab holds a four-figure count
      document.querySelectorAll('.tabs [data-part="count"]').forEach(c => { c.textContent = '(1,234)'; });
      const tabs = [...document.querySelectorAll(".tabs .tab")].map(tab => {
        const line = parseFloat(getComputedStyle(tab).lineHeight);
        const range = document.createRange(); range.selectNodeContents(tab);
        const rows = new Set([...range.getClientRects()].map(r => Math.round(r.top)));
        return { size: parseFloat(getComputedStyle(tab).fontSize), text: tab.innerText.replace(/\s+/g, " ").trim(), rows: rows.size,
                 over: tab.scrollWidth > tab.clientWidth + 1 };
      });
      return {
        tabs,
        summary: document.querySelector("#ctgov-only-box summary").innerText.replace(/\s+/g, " ").trim(),
        shifted: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
      };
    });
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(problem => { console.error(problem); process.exit(1); });
"""


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    cards = [{"name": f"Listed drug {i}"} for i in range(1, 301)]
    answer = {
        "disease": {"id": "MONDO_CF", "name": "Cystic fibrosis"},
        "about_disease": {"description": "", "source": None, "also_called": []},
        "rule_text": "Ordered.", "approved": [], "being_studied": [], "new_clues": [],
        "left_out": {"not_approved": 0, "unclear_link": 0},
        "ctgov_only": {"trials": 420, "note": "n", "line": "Found only on ClinicalTrials.gov.",
                       "cards": cards},
    }
    path = tmp_path_factory.mktemp("d2h") / "answer.json"
    path.write_text(json.dumps(answer), encoding="utf-8")
    seen = {}
    # The machine that runs the tests may have a narrower system font than a visitor's phone or CI's
    # runner, so the tabs are also measured in DejaVu Sans, one of the widest common sans fonts.
    for font in ("", "DejaVu Sans"):
        run = subprocess.run([node, "-e", BROWSER, str(ROOT / "web" / "index.html"), str(path), font],
                             capture_output=True, text=True, timeout=120, cwd=str(ROOT))
        assert run.returncode == 0, run.stderr[-3000:]
        for width, result in json.loads(run.stdout).items():
            seen[(width, font)] = result
    return seen


WIDTHS = [(w, f) for w in ("360", "390") for f in ("", "DejaVu Sans")]


@pytest.mark.parametrize("width", ["360", "390"])
def test_the_box_counts_medicines_first_and_trials_second(seen, width):
    summary = seen[(width, "")]["summary"]
    assert "(300 medicines, 420 trials)" in summary
    assert seen[(width, "")]["shifted"] is False


@pytest.mark.parametrize("width,font", WIDTHS)
def test_the_tab_labels_stay_on_one_line(seen, width, font):
    assert seen[(width, font)]["shifted"] is False
    for tab in seen[(width, font)]["tabs"]:
        assert tab["rows"] == 1, tab
        assert tab["over"] is False, tab
        assert tab["size"] >= 12, tab  # fitting must not be done by shrinking the label


def test_one_medicine_is_singular():
    assert '"1 medicine"' in PAGE
