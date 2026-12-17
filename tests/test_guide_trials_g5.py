"""Ticket G5. The guide's "On the In trials tab" part.

A still picture of the Recruiting now panel goes in the guide, directly
before the trial-row picture (ticket T11), under one small heading that
covers both pictures. The picture uses the panel's own classes, shows
"NCT number" instead of real numbers, and holds nothing that can be
clicked: no link, no address, no working button or picker.

The four new sentences (W23 to W26) wait for Kashish's signature. The
live Recruiting now panel on a disease page must not change at all.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from moonlight import api

from test_api import guide_of, plain

ROOT = Path(__file__).resolve().parent.parent
PAGE_FILE = ROOT / "web" / "index.html"
LIVE_FILE = ROOT / "fixtures" / "guide_trials_g5" / "live_panel_before.json"

HEADING = "On the In trials tab"
LABEL = "Example of the Recruiting now panel"
W23 = "Recruiting now lists trials looking for people today, newest first."
W24 = "The big number counts only trials that are recruiting. Pick a country to see trials there."
W25 = "'By invitation only' means the trial team chooses who joins. Your doctor can ask them."
W26 = "Being listed is not advice to join a trial. Talk to your doctor first."
FACT = "21 trials are recruiting in the United States. 2 more are by invitation only."
INVITE = "By invitation only. Your doctor can ask the trial team."
OLD_LINES = (
    "Each row is one trial on ClinicalTrials.gov. Tap it to open the trial.",
    "Status says where the trial is now. 'Finished' means it ended, not that the medicine worked.",
    "Role says whether this medicine was the one tested or was used for comparison.",
)


@pytest.fixture(scope="module")
def page():
    return TestClient(api.app).get("/").text


@pytest.fixture(scope="module")
def guide(page):
    return guide_of(page)


def picture_of(guide):
    """The new picture's own markup: from its opening tag to its matching </div>."""
    start = guide.index('<div class="guide-recruiting"')
    depth, at = 0, start
    for tag in re.finditer(r"</?div\b", guide[start:]):
        depth += -1 if tag.group().startswith("</") else 1
        if depth == 0:
            at = start + tag.start()
            return guide[start:guide.index(">", at) + 1]
    raise AssertionError("the picture's div is never closed")


# ---- the words, once each, in order, before the trial-row picture ----

def test_the_heading_and_w23_to_w26_appear_once_each_in_order_before_the_trial_row_picture(guide):
    words = plain(guide)
    for line in (HEADING, W23, W24, W25, W26):
        assert words.count(line) == 1, line
    assert guide.count('<div class="guide-trial">') == 1
    places = [guide.index(mark) for mark in (
        ">%s</h3>" % HEADING, 'class="guide-recruiting"', W23, W24, W25, W26, '<div class="guide-trial">')]
    assert places == sorted(places)
    assert len(set(places)) == len(places)


def test_one_heading_covers_both_pictures_and_the_old_lines_are_untouched(guide):
    assert re.findall(r"<h3[^>]*>%s</h3>" % HEADING, guide) != []
    assert guide.count(HEADING) == 1
    trial_part = guide[guide.index('<div class="guide-trial">'):]
    old = re.findall(r'<p class="guide-trial-line">(.*?)</p>', trial_part)[:3]
    assert tuple(old) == OLD_LINES
    # The heading is the part's only new heading: the guide's h1/h2 list is the same.
    assert HEADING not in "".join(re.findall(r"(?s)<h[12][^>]*>(.*?)</h[12]>", guide))


def test_w23_sits_right_under_the_picture(guide):
    picture = picture_of(guide)
    after = guide[guide.index(picture) + len(picture):]
    assert plain(after).startswith(W23)


# ---- the picture is a picture ----

def test_the_picture_has_the_agreed_words_and_nothing_made_up(guide):
    picture = picture_of(guide)
    words = plain(picture)
    assert 'role="img"' in picture and 'aria-label="%s"' % LABEL in picture
    assert '<span class="r-number" aria-hidden="true">21</span>' in picture
    assert FACT in words
    assert re.search(r'<[^>]*class="r-select"[^>]*>\s*United States\s*<', picture)
    assert words.count("Phase 3 · Started 2024") == 1
    assert words.count(INVITE) == 1
    assert words.count("NCT number") == 2
    assert re.search(r"NCT\d", picture) is None
    assert picture.count('class="r-row"') == 2
    assert 'class="r-invite"' in picture
    assert re.search(r"\sid=", picture) is None  # no id repeated from the live panel
    assert 'aria-hidden="true"' in picture


def test_the_picture_uses_the_panels_own_classes(guide, page):
    picture = picture_of(guide)
    used = set(re.findall(r'class="(r-[a-z]+|recruiting)"', picture))
    assert {"recruiting", "r-head", "r-bar", "r-name", "r-dot", "r-number", "r-fact", "r-pick", "r-label",
            "r-select", "r-list", "r-rows", "r-row", "r-top", "r-nct", "r-phase", "r-invite"} <= used
    for name in used:
        assert "." + name in page.split("</style>")[0]  # the page's own styles define it


def test_nothing_in_the_picture_can_be_clicked(guide):
    picture = picture_of(guide)
    low = picture.lower()
    assert re.search(r"<a\b", picture, re.I) is None
    assert "href" not in low
    assert "http" not in low
    assert "target=" not in low
    for tag in ("<button", "<select", "<input", "<textarea", "<form", "<label", "<summary", "<details"):
        assert tag not in low, tag
    assert "onclick" not in low and "tabindex" not in low and "contenteditable" not in low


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
  await page.waitForSelector("#guide:not([hidden])");
  const seen = await page.evaluate(() => {
    const $ = s => document.querySelector(s);
    const pic = $(".guide-recruiting");
    if (!pic) return { missing: true };
    const heading = [...document.querySelectorAll("#guide h3")].find(h => h.textContent === "On the In trials tab");
    const box = el => { const r = el.getBoundingClientRect(); return { top: r.top, bottom: r.bottom, left: r.left, right: r.right, width: r.width, height: r.height }; };
    const probe = document.createElement("i");
    probe.style.color = "var(--gold)";
    document.body.append(probe);
    const gold = getComputedStyle(probe).color;
    probe.remove();
    const lines = [...document.querySelectorAll("#guide p")].filter(p => p.textContent.startsWith("Recruiting now lists"));
    const trial = $("#guide-card .guide-trial");
    const number = pic.querySelector(".r-number");
    const rows = [...pic.querySelectorAll(".r-row")];
    return {
      missing: false,
      sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth,
      picScroll: pic.scrollWidth > pic.clientWidth,
      pic: box(pic),
      heading: heading ? box(heading) : null,
      w23: lines.length ? box(lines[0]) : null,
      trial: box(trial),
      viewport: document.documentElement.clientWidth,
      shown: pic.getClientRects().length > 0,
      numberColor: getComputedStyle(number).color,
      gold,
      numberText: number.textContent,
      clickable: pic.querySelectorAll("a, button, select, input, [tabindex]").length,
      rows: rows.map(r => ({ tag: r.tagName, text: r.textContent.replace(/\s+/g, " ").trim(), cursor: getComputedStyle(r).cursor })),
      pick: pic.querySelector(".r-select").textContent.trim(),
      fontOverflow: [...pic.querySelectorAll("*")].filter(el => el.getBoundingClientRect().right > document.documentElement.clientWidth + 0.5).length,
    };
  });
  seen.errors = errors;
  console.log(JSON.stringify(seen));
  await browser.close();
})().catch(problem => { console.error(problem); process.exit(1); });
"""


def have_browser():
    node = shutil.which("node")
    return bool(node) and subprocess.run(
        [node, "-e", "require('playwright')"], capture_output=True).returncode == 0


@pytest.fixture(scope="module")
def seen_at_390():
    if not have_browser():
        pytest.skip("needs node with playwright to open a real browser")
    run = subprocess.run([shutil.which("node"), "-e", BROWSER_SCRIPT, str(PAGE_FILE)],
                         capture_output=True, text=True, timeout=120, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    seen = json.loads(run.stdout)
    assert seen["errors"] == []
    return seen


def test_browser_the_part_shows_at_390_with_no_sideways_scroll(seen_at_390):
    s = seen_at_390
    assert s["missing"] is False and s["shown"] is True
    assert s["sideways"] is False and s["picScroll"] is False
    assert s["fontOverflow"] == 0
    assert 0 <= s["pic"]["left"] and s["pic"]["right"] <= s["viewport"]
    assert s["heading"] is not None
    assert s["heading"]["bottom"] <= s["pic"]["top"] + 1
    assert s["pic"]["bottom"] <= s["w23"]["top"] + 1
    assert s["w23"]["bottom"] <= s["trial"]["top"]


def test_browser_the_picture_looks_like_the_panel_and_is_still(seen_at_390):
    s = seen_at_390
    assert s["numberText"] == "21" and s["numberColor"] == s["gold"]
    assert s["pick"] == "United States"
    assert s["clickable"] == 0
    assert len(s["rows"]) == 2
    assert "Phase 3 · Started 2024" in s["rows"][0]["text"] and s["rows"][0]["text"].startswith("NCT number")
    assert INVITE in s["rows"][1]["text"] and s["rows"][1]["text"].startswith("NCT number")
    assert all(r["tag"] == "DIV" and r["cursor"] != "pointer" for r in s["rows"])


# ---- the live panel on a disease page is unchanged ----

LIVE_SCRIPT = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[1], "utf-8");
const ANSWER = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const SITE = "http://moonlight.test";
const PARTS = [".recruiting", ".r-head", ".r-bar", ".r-name", ".r-name h2", ".r-dot", ".r-number", ".r-fact",
  ".r-controls", ".r-pick", ".r-label", ".r-select", ".r-toggle", ".r-caution", ".r-list", ".r-rows", ".r-row",
  ".r-top", ".r-nct", ".r-phase", ".r-title", ".r-invite", ".r-countries", ".r-link", ".show-all"];
const PROPS = ["display", "color", "backgroundColor", "fontSize", "fontWeight", "lineHeight", "margin", "padding",
  "borderTopWidth", "borderRadius", "width", "height", "minHeight", "textDecorationLine", "flex"];

(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 390, height: 900 } });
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
      return route.fulfill({ contentType: "application/json", body: JSON.stringify({fingerprint: "0123456789ab"}) });
    return route.abort();
  });
  await page.goto(SITE + "/?disease=" + ANSWER.disease.id + "&tab=trials");
  await page.waitForSelector("#found", { state: "visible" });
  await page.waitForTimeout(250);
  const read = () => page.evaluate(([parts, props]) => {
    const panel = document.getElementById("recruiting-panel");
    const styles = {};
    for (const sel of parts) {
      const el = panel.matches(sel) ? panel : panel.querySelector(sel);
      if (!el) { styles[sel] = null; continue; }
      const cs = getComputedStyle(el), r = el.getBoundingClientRect();
      styles[sel] = Object.fromEntries(props.map(p => [p, cs[p]]).concat([["_w", Math.round(r.width)], ["_h", Math.round(r.height)]]));
    }
    const rules = [...document.styleSheets].filter(s => !(s.ownerNode && s.ownerNode.id === "night")).flatMap(  /* NV1: the night sheet is its own */ s => [...s.cssRules])
      .filter(r => r.type === 1 && /^\.(recruiting|r-)/.test(r.selectorText)).map(r => r.cssText);
    // Kashish's decision B, 2 Dec 2026: every shown part sits fully inside the panel,
    // with no overflow or clipping. Each copy of a part is checked against the panel and
    // against every box between it and the panel, and must not overflow its own box.
    const inside = {};
    const edge = 0.5;  // half a pixel for rounding
    for (const sel of parts) {
      const all = [...(panel.matches(sel) ? [panel] : []), ...panel.querySelectorAll(sel)];
      const problems = [];
      let shown = 0;
      for (const el of all) {
        if (!el.getClientRects().length) continue;  // not shown in this state
        if (!el.checkVisibility()) continue;  // ticket HOME4: waiting in a closed "Show {k} more" step, not drawn
        shown++;
        const r = el.getBoundingClientRect();
        const text = el.textContent.replace(/\s+/g, " ").trim().slice(0, 40);
        if (el.clientWidth && el.scrollWidth > el.clientWidth + 1)
          problems.push(`overflows its own box sideways (${el.scrollWidth} > ${el.clientWidth}): ${text}`);
        // Downwards, the text area of a big number with a tight line height reaches past
        // its line (the "21"): shown in full, so it counts only where a box clips it.
        const clips = box => getComputedStyle(box).overflowX !== "visible" || getComputedStyle(box).overflowY !== "visible";
        if (clips(el) && el.clientHeight && el.scrollHeight > el.clientHeight + 1)
          problems.push(`clipped downwards in its own box (${el.scrollHeight} > ${el.clientHeight}): ${text}`);
        const outside = (a, b) => a.left < b.left - edge || a.right > b.right + edge || a.top < b.top - edge || a.bottom > b.bottom + edge;
        const textRects = [];
        const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
        for (let t = walk.nextNode(); t; t = walk.nextNode()) {
          // Ticket HOME4: rows waiting in a closed "Show {k} more" step are not drawn (Chromium still gives them boxes).
          if (!t.parentElement.checkVisibility()) continue;
          const range = document.createRange(); range.selectNodeContents(t);
          textRects.push(...[...range.getClientRects()].filter(q => q.width && q.height));
        }
        for (let box = el; box; box = box.parentElement) {
          const b = box.getBoundingClientRect();
          const name = box === panel ? "the panel" : box.className || box.tagName;
          if (box !== el && outside(r, b)) problems.push(`box sticks out of ${name}: ${text}`);
          if ((box === panel || clips(box)) && textRects.some(q => outside(q, b)))
            problems.push(`text sticks out of ${name}${box === panel ? "" : " (which clips)"}: ${text}`);
          if (box === panel) break;
        }
      }
      inside[sel] = { shown, problems };
    }
    const pr = panel.getBoundingClientRect();
    const panelInPage = pr.left >= -edge && pr.right <= document.documentElement.clientWidth + edge
      && document.documentElement.scrollWidth <= document.documentElement.clientWidth;
    return { html: panel.outerHTML, hidden: panel.hidden, styles, rules, inside, panelInPage };
  }, [PARTS, PROPS]);
  const out = { errors, closed: await read() };
  await page.click("#recruiting-toggle");
  await page.waitForTimeout(150);
  out.opened = await read();
  console.log(JSON.stringify(out));
  await browser.close();
})().catch(problem => { console.error(problem); process.exit(1); });
"""


def take_live_snapshot(tmp_dir):
    from test_recruiting_panel_r3 import build_answers
    answer = build_answers()["pah"]
    path = Path(tmp_dir) / "pah_answer.json"
    path.write_text(json.dumps(answer))
    run = subprocess.run([shutil.which("node"), "-e", LIVE_SCRIPT, str(PAGE_FILE), str(path)],
                         capture_output=True, text=True, timeout=120, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


def test_browser_the_live_recruiting_panel_on_a_disease_page_is_unchanged(tmp_path):
    if not have_browser():
        pytest.skip("needs node with playwright to open a real browser")
    now = take_live_snapshot(tmp_path)
    assert now["errors"] == []
    before = json.loads(LIVE_FILE.read_text())
    for state in ("closed", "opened"):
        assert now[state]["hidden"] is False
        assert now[state]["html"] == before[state]["html"]
        assert now[state]["rules"] == before[state]["rules"]
        # Kashish's decision A (recruiting panel), 2 Dec 2026: colours, font sizes, font
        # weights, line heights, margins, padding and borders stay exact; height and width
        # may differ from the snapshot by up to 10% (fonts differ between computers).
        # Kashish's decision B, 2 Dec 2026: widths are not compared at all; heights keep
        # the 10% allowance; every other style stays exact. In place of widths, every part
        # must sit fully inside the panel (test below).
        assert now[state]["styles"].keys() == before[state]["styles"].keys()
        for part, was in before[state]["styles"].items():
            is_now = now[state]["styles"][part]
            if was is None or is_now is None:  # a part not on the page: still not there
                assert is_now == was, (state, part)
                continue
            assert is_now.keys() == was.keys(), (state, part)
            for prop, old in was.items():
                if prop in WIDTH_PROPS:
                    continue  # decision B: widths not compared
                if prop in HEIGHT_PROPS:
                    assert within_ten_percent(is_now[prop], old), (state, part, prop, is_now[prop], old)
                else:
                    assert is_now[prop] == old, (state, part, prop, is_now[prop], old)


WIDTH_PROPS = {"_w", "width"}  # measured box width and computed width: not compared (decision B)
HEIGHT_PROPS = {"_h", "height"}  # measured box height and computed height: up to 10% (decision A)
MUST_BE_CHECKED = {"closed": [".recruiting", ".r-name h2", ".r-number"],
                   "opened": [".recruiting", ".r-name h2", ".r-number", ".r-phase", ".r-nct", ".r-row"]}


def test_browser_every_part_of_the_live_recruiting_panel_sits_inside_it_with_no_overflow(tmp_path):
    """Kashish's decision B, 2 Dec 2026: every part (.r-number, .r-name h2, .r-phase,
    .r-nct and the rest) sits fully inside the panel, with no overflow or clipping,
    in every state (closed and opened)."""
    if not have_browser():
        pytest.skip("needs node with playwright to open a real browser")
    now = take_live_snapshot(tmp_path)
    assert now["errors"] == []
    for state in ("closed", "opened"):
        assert now[state]["panelInPage"], state  # the panel itself is not cut off or sideways
        for part in MUST_BE_CHECKED[state]:
            assert now[state]["inside"][part]["shown"] > 0, (state, part)  # really measured
        for part, seen in now[state]["inside"].items():
            assert seen["problems"] == [], (state, part, seen["problems"])


def within_ten_percent(now, before):
    """Numbers or "123.4px" strings: within 10% of the snapshot. Anything else ("auto"): exact."""
    def number(value):
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str) and value.endswith("px"):
            try:
                return float(value[:-2])
            except ValueError:
                return None
        return None
    a, b = number(now), number(before)
    if a is None or b is None:
        return now == before
    return abs(a - b) <= 0.10 * abs(b)


if __name__ == "__main__":  # python tests/test_guide_trials_g5.py: save the live panel as it is now
    import sys, tempfile
    sys.path.insert(0, str(ROOT / "tests"))
    with tempfile.TemporaryDirectory() as tmp:
        snap = take_live_snapshot(tmp)
    snap.pop("errors")
    LIVE_FILE.parent.mkdir(parents=True, exist_ok=True)
    LIVE_FILE.write_text(json.dumps(snap, indent=1, sort_keys=True) + "\n")
    print("saved", LIVE_FILE)
