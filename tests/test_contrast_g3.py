"""Ticket G3. Every piece of text on the page is readable: WCAG AA contrast.

Shreshth's decision A (3 Dec 2026): a new, darker teal, #2F7778, for TEXT only
(--teal-text). docs/reports/CONTRAST_G2.md found which text failed. This test measures all
of it, so no teal text can slip back below the line.

EXAMPLE. At 390 px, on the home page, the guide, and the PAH page (all three
tabs, every folded box open, "Show more" open, the Recruiting now list open,
every Report form open), every visible text run is at least 4.5 to 1 against
its real background, or 3 to 1 for large text (24 px, or 18.66 px and bold). The pathway arrows
(aria-hidden "→" glyphs) are graphics and count at 3 to 1, as docs/reports/CONTRAST_G2.md says.

How a run is measured: Chromium gives each text node's computed colour; the
background is stacked from the element's parents (alpha and opacity included).
A disabled control is exempt, as WCAG says. Text over an image or gradient is
reported as a failure, so none can hide.

Saved answer only (fixtures/card_tidy_3_68). A real browser, no network.
The shared teal (--teal), arrows, borders, backgrounds and the navy guide band
are not changed by this ticket: the second half of this file pins that.
"""

import json
import pathlib
import re
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE_FILE = ROOT / "web" / "index.html"
PAGE = PAGE_FILE.read_text(encoding="utf-8")
ANSWER_FILE = ROOT / "fixtures" / "card_tidy_3_68" / "pah_clues_live.json"

BROWSER = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[1], "utf-8");
const ANSWER = fs.readFileSync(process.argv[2], "utf-8");
const SITE = "http://moonlight.test";

// Runs inside the page. Returns every visible text run with its contrast.
function measureAll(screen) {
  const parse = text => {
    const m = text.match(/rgba?\(([^)]+)\)/);
    if (!m) return null;
    const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);
    return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 };
  };
  const over = (top, under) => ({
    r: top.r * top.a + under.r * (1 - top.a),
    g: top.g * top.a + under.g * (1 - top.a),
    b: top.b * top.a + under.b * (1 - top.a), a: 1 });
  const lum = c => {
    const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b);
  };
  const ratio = (a, b) => {
    const x = lum(a), y = lum(b);
    return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
  };
  const hex = c => "#" + [c.r, c.g, c.b].map(v => Math.round(v).toString(16).padStart(2, "0")).join("").toUpperCase();

  const runs = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const words = node.nodeValue.replace(/\s+/g, " ").trim();
    if (!words) continue;
    const el = node.parentElement;
    if (!el || el.closest("script,style,noscript,template,svg,option")) continue;
    // Visible: it has a box on screen and no ancestor hides it.
    const range = document.createRange();
    range.selectNodeContents(node);
    const boxes = [...range.getClientRects()].filter(b => b.width > 0 && b.height > 0);
    if (!boxes.length) continue;
    let hidden = false;
    for (let up = el; up; up = up.parentElement) {
      const s = getComputedStyle(up);
      if (s.display === "none" || s.visibility === "hidden" || up.hidden) { hidden = true; break; }
    }
    if (hidden) continue;
    // A disabled control is exempt from the contrast rule.
    const control = el.closest("button,input,select,textarea,fieldset");
    if (control && control.disabled) continue;

    // Background: stack the ancestors from the top of the page down.
    const chain = [];
    for (let up = el; up; up = up.parentElement) chain.unshift(up);
    // Each level is a group: result = opacity * (its own background over the level above)
    // + (1 - opacity) * the level above. B[i] is the plain background after level i.
    // The text pixel goes up through the same groups, innermost first.
    let image = false;
    const B = [{ r: 255, g: 255, b: 255, a: 1 }], O = [];
    for (const up of chain) {
      const s = getComputedStyle(up);
      const bg = parse(s.backgroundColor), o = parseFloat(s.opacity);
      if (s.backgroundImage && s.backgroundImage !== "none") image = true;
      const above = B[B.length - 1];
      const own = bg && bg.a > 0 ? over(bg, above) : above;
      B.push(over({ ...own, a: o }, above));
      O.push(o);
    }
    const back = B[B.length - 1];
    const style = getComputedStyle(el);
    const colour = parse(style.color);
    const lastAbove = B[B.length - 2];
    const innerOwn = (() => {
      const bg = parse(style.backgroundColor);
      return bg && bg.a > 0 ? over(bg, lastAbove) : lastAbove;
    })();
    let text = over(colour, innerOwn);
    for (let i = chain.length - 1; i >= 0; i--) text = over({ ...text, a: O[i] }, B[i]);
    const size = parseFloat(style.fontSize), weight = parseInt(style.fontWeight, 10) || 400;
    const large = size >= 24 || (size >= 18.66 && weight >= 700);
    // A hidden-from-readers arrow glyph is a graphic, not a word: 3 to 1 (docs/reports/CONTRAST_G2.md row 9).
    const arrow = /^[→←↑↓]+$/.test(words) && !!el.closest('[aria-hidden="true"]');
    const needs = large || arrow ? 3 : 4.5;
    const got = ratio(text, back);
    runs.push({ screen, words: words.slice(0, 50), tag: el.tagName.toLowerCase(),
                cls: (el.className && el.className.baseVal === undefined ? el.className : "").slice(0, 40),
                text: hex(text), back: hex(back), size, weight, needs,
                ratio: Math.round(got * 100) / 100, image, fails: got < needs || image });
  }
  return runs;
}

(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 390, height: 844 },
                                             isMobile: true, hasTouch: true });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", problem => errors.push(String(problem)));
  await context.route("**/*", route => {
    const url = route.request().url();
    if (url === SITE + "/" || url.startsWith(SITE + "/?"))
      return route.fulfill({ contentType: "text/html; charset=utf-8", body: PAGE });
    if (url.startsWith(SITE + "/api/clues?"))
      return route.fulfill({ contentType: "application/json", body: ANSWER });
    return route.abort();
  });
  const runs = [];

  // 1. Home.
  await page.goto(SITE + "/");
  await page.waitForTimeout(400);
  runs.push(...await page.evaluate(measureAll, "home"));

  // 2. The guide.
  await page.goto(SITE + "/?guide=1");
  await page.waitForSelector("#guide", { state: "visible" });
  await page.waitForTimeout(400);
  await page.evaluate(() => document.querySelectorAll("#guide details").forEach(d => { d.open = true; }));
  runs.push(...await page.evaluate(measureAll, "guide"));

  // 3. The PAH page, all three tabs.
  await page.goto(SITE + "/?disease=MONDO_0015924");
  await page.waitForSelector("#found", { state: "visible" });
  await page.waitForTimeout(400);
  const about = page.locator("#about-more");
  if (await about.isVisible()) await about.click();
  for (const tab of ["approved", "trials", "clues"]) {
    await page.click("#tab-" + tab);
    await page.waitForSelector("#panel-" + tab, { state: "visible" });
    const toggle = page.locator("#recruiting-toggle");
    if (tab === "trials" && await toggle.isVisible() && (await toggle.getAttribute("aria-expanded")) !== "true")
      await toggle.click();
    // Every folded box, every card's trials and every Report form, open.
    await page.evaluate(tab => {
      const panel = document.getElementById("panel-" + tab);
      panel.querySelectorAll("details").forEach(d => { if (!d.hidden) d.open = true; });
      panel.querySelectorAll('button.show-all')
        .forEach(b => { if (b.getClientRects().length) b.click(); });
      panel.querySelectorAll('[data-part="report-open"]').forEach(b => { if (b.getClientRects().length) b.click(); });
    }, tab);
    await page.waitForTimeout(500);
    runs.push(...await page.evaluate(measureAll, "pah-" + tab));
  }
  await browser.close();
  console.log(JSON.stringify({ errors, runs }));
})().catch(problem => { console.error(problem); process.exit(1); });
"""


def _node_or_skip():
    node = shutil.which("node")
    if not node or subprocess.run(
            [node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


def measure(page_file=PAGE_FILE):
    node = _node_or_skip()
    run = subprocess.run([node, "-e", BROWSER, str(page_file), str(ANSWER_FILE)],
                         capture_output=True, text=True, timeout=300, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    out = json.loads(run.stdout)
    assert out["errors"] == []
    return out["runs"]


@pytest.fixture(scope="module")
def runs():
    return measure()


def _fail_lines(runs, screen=None):
    return ["%s | %s | %s.%s | %s on %s | %s px w%s | %.2f needs %s%s" % (
        r["screen"], r["words"], r["tag"], r["cls"], r["text"], r["back"], r["size"],
        r["weight"], r["ratio"], r["needs"], " | IMAGE" if r["image"] else "")
        for r in runs if r["fails"] and (screen is None or r["screen"] == screen)]


# ---- the measurement itself looks at the whole page ----

def test_the_measurement_really_saw_every_screen_and_many_runs(runs):
    seen = {}
    for r in runs:
        seen[r["screen"]] = seen.get(r["screen"], 0) + 1
    assert set(seen) == {"home", "guide", "pah-approved", "pah-trials", "pah-clues"}
    assert seen["home"] > 10 and seen["guide"] > 100
    assert all(seen[s] > 200 for s in ("pah-approved", "pah-trials", "pah-clues")), seen


def test_the_pah_screens_hold_the_links_and_labels_the_ticket_is_about(runs):
    words = " ".join(r["words"] for r in runs if r["screen"].startswith("pah-"))
    for needed in ("Report", "Source record", "NCT", "protein", "Show"):
        assert needed.lower() in words.lower(), needed
    classes = {r["cls"] for r in runs}
    for needed in ("report-link", "source-link", "nct", "all-studies", "eyebrow", "about-more"):
        assert any(needed in c for c in classes), needed


# ---- the rule ----

@pytest.mark.parametrize("screen", ["home", "guide", "pah-approved", "pah-trials", "pah-clues"])
def test_every_visible_text_run_passes_wcag_aa(runs, screen):
    failing = _fail_lines(runs, screen)
    assert not failing, "%d runs below the line:\n%s" % (
        len(failing), "\n".join(sorted(set(failing))))


# ---- what the ticket must not touch ----

def test_the_shared_teal_is_still_429d9a_and_the_new_colour_is_text_only():
    assert "--teal:#429D9A" in PAGE
    assert re.search(r"--teal-text:#2F7778\b", PAGE)
    # --teal-text is used for text colour only, never for a border or background.
    for line in PAGE.splitlines():
        for use in re.finditer(r"([a-z-]+)\s*:[^;{}]*var\(--teal-text\)", line):
            assert use.group(1) == "color", line.strip()


def test_arrows_borders_backgrounds_the_send_button_and_the_guide_band_keep_the_shared_teal():
    for needle in (
        ".path-arrow{color:var(--teal);",
        ".chain .arrow{color:var(--teal);",
        ".report-send{border:1px solid var(--teal);background:var(--teal);color:#fff}",
        ".card{background:var(--paper);border:1px solid var(--line);border-left:4px solid var(--teal);",
        ".chain .diamond{background:var(--teal);",
    ):
        assert needle in PAGE, needle
