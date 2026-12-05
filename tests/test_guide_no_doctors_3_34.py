"""Ticket 3.34. The guide loses its "For doctors" fold and gains one line.

Decision: Shreshth, 28 Nov 2026.
a. The fold "For doctors: how far to trust each part" is gone, with its nine
   lines, the line "Moonlight is not a prescribing reference." and the style
   only it used.
b. The fold "Where the facts come from" stays, word for word.
c. One new line, always visible, under the "can" and "cannot" boxes:
   "Missing a medicine? It may be withdrawn somewhere, or not recorded yet."
   14/1.45, #566877, 12 px above it.

Static checks read the page file. The browser checks open the real page in
Chromium (through node and playwright, like the other guide tests) with every
request except the page itself refused, so nothing touches the network.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from test_condensed_guide import FACTS, FACTS_TITLE, fold, lines_of

ROOT = Path(__file__).resolve().parent.parent
PAGE_FILE = ROOT / "web" / "index.html"
PAGE = PAGE_FILE.read_text(encoding="utf-8")
GUIDE = PAGE[PAGE.index('<section id="guide"'):PAGE.index("<!-- end of the guide -->")]

SAFETY_LINE = ("For learning and research exploration, not medical advice. "
               "Never start, stop or change any medicine without a doctor.")
MISSING = "Missing a medicine? It may be withdrawn somewhere, or not recorded yet."
MISSING_TAG = '<p class="guide-missing">%s</p>' % MISSING
MISSING_STYLE = ".guide-missing{margin:12px 0 0;color:var(--muted);font-size:14px;line-height:1.45}"


# ---- a. the fold for doctors is gone ----

def test_the_words_for_doctors_and_prescribing_reference_are_nowhere_in_the_page():
    assert "For doctors" not in PAGE
    assert "prescribing reference" not in PAGE


def test_the_fold_its_title_mark_and_its_only_style_are_gone():
    assert "guide-doctors-title" not in PAGE
    assert "not-reference" not in PAGE  # the class and its style rule


def test_the_safety_line_is_still_there_word_for_word():
    assert PAGE.count(SAFETY_LINE) == 1


# ---- b. one fold is left, unchanged ----

def test_the_guide_has_one_fold_and_it_is_where_the_facts_come_from():
    assert GUIDE.count("<details") == 1
    assert GUIDE.count("<summary") == 1
    assert '<summary id="guide-facts-title">%s</summary>' % FACTS_TITLE in re.sub(r'<svg class="tri".*?</svg>', "", GUIDE)


def test_where_the_facts_come_from_keeps_its_seven_lines_word_for_word():
    _, inside = fold(GUIDE, FACTS_TITLE)
    assert lines_of(inside) == FACTS
    assert len(FACTS) == 7


# ---- c. the new line ----

def test_the_new_line_is_written_once_straight_under_the_two_boxes():
    assert PAGE.count(MISSING) == 1
    limits = GUIDE[GUIDE.index('<section aria-labelledby="guide-limits-title">'):]
    limits = limits[:limits.index("</section>") + len("</section>")]
    # The two boxes close, then the line, then the section ends.
    assert re.search(r"</ul></div>\s*</div>\s*%s\s*</section>$" % re.escape(MISSING_TAG), limits)


def test_the_new_line_is_outside_every_fold_and_comes_before_the_one_fold():
    at = GUIDE.index(MISSING_TAG)
    assert at < GUIDE.index("<details")
    assert GUIDE.count("<details", 0, at) == GUIDE.count("</details>", 0, at)


def test_the_new_line_has_its_own_style_14_on_1_45_muted_12_px_above():
    assert "--muted:#566877;" in PAGE
    assert PAGE.count(MISSING_STYLE) == 1


# ---- in a real browser ----

BROWSER_SCRIPT = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[1], "utf-8");
const SITE = "http://moonlight.test";

(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", problem => errors.push(String(problem)));
  await context.route("**/*", route => {
    const url = route.request().url();
    if (url === SITE + "/" || url.startsWith(SITE + "/?"))
      return route.fulfill({ contentType: "text/html; charset=utf-8", body: PAGE });
    return route.abort();
  });
  await page.goto(SITE + "/?guide=1");
  await page.waitForSelector("#guide", { state: "visible" });
  await page.waitForTimeout(200);
  const out = await page.evaluate(() => {
    const line = document.querySelector("#guide .guide-missing");
    const pair = document.querySelector("#guide .pair");
    const style = getComputedStyle(line);
    const folds = [...document.querySelectorAll("#guide details")];
    const box = line.getBoundingClientRect();
    return {
      text: line.innerText.trim(),
      fontSize: style.fontSize,
      lineHeight: style.lineHeight,
      color: style.color,
      marginTop: style.marginTop,
      gapAbove: box.top - pair.getBoundingClientRect().bottom,
      shown: box.height > 0 && style.display !== "none" && style.visibility !== "hidden",
      foldTitles: folds.map(d => d.querySelector("summary").innerText.trim()),
      foldsShut: folds.every(d => !d.open),
      lineBeforeFold: !!(line.compareDocumentPosition(folds[0]) & Node.DOCUMENT_POSITION_FOLLOWING),
      sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth,
    };
  });
  out.errors = errors;
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(problem => { console.error(problem); process.exit(1); });
"""


@pytest.fixture(scope="module")
def seen():
    node = shutil.which("node")
    if not node or subprocess.run(
            [node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    run = subprocess.run([node, "-e", BROWSER_SCRIPT, str(PAGE_FILE)],
                         capture_output=True, text=True, timeout=240, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


def test_browser_390_the_new_line_is_shown_without_opening_anything(seen):
    assert seen["errors"] == []
    assert seen["text"] == MISSING
    assert seen["shown"]
    assert seen["foldsShut"]


def test_browser_390_the_new_line_is_14_on_1_45_in_566877_with_12_px_above(seen):
    assert seen["fontSize"] == "14px"
    assert abs(float(seen["lineHeight"].rstrip("px")) - 14 * 1.45) < 0.05
    assert seen["color"] == "rgb(86, 104, 119)"  # #566877
    assert seen["marginTop"] == "12px"
    assert abs(seen["gapAbove"] - 12) < 0.5


def test_browser_390_under_the_line_is_one_fold_where_the_facts_come_from(seen):
    assert seen["foldTitles"] == [FACTS_TITLE]
    assert seen["lineBeforeFold"]
    assert not seen["sideways"]
