"""Ticket 3.74. A long medicine name never breaks without a hyphen, on any font.

Seen on GitHub's runner (DejaVu Sans): "Dexbrompheniramine" in the rheumatoid
arthritis mistakes box broke as "Dexbromphenirami / ne", with no hyphen. The
2.67 test counts lines only, so it could not see the missing hyphen. Chromium
never hyphenates a word that starts with a capital letter.

Kashish's decision, 3 Dec 2026: a name too wide for its card is made smaller
so it stays on one line, never below 85% of the normal size. If it still does
not fit at 85%, it wraps to two lines as before (decision A, 2 Dec).

What this test measures, in a real browser at 390 px, for every card title on
every tab and in every folded box:
- a title on one line is at 85% of the normal size or more;
- a title that wraps only where a hyphen (or a space) is shown is fine;
- a title that breaks a word with no hyphen is at exactly 85% and on two lines;
- nothing sticks out of its card.

How it tells the two kinds of break apart: the title is copied into a twin box
of the same width, font, size and language that is not allowed emergency breaks
(overflow-wrap: normal). In the twin, a word can only break where a hyphen is
drawn (the browser's hyphenation, a soft hyphen or a real "-"). If the twin
breaks at the same letters without spilling out, every break in the card shows
a hyphen. If the twin spills out, or breaks somewhere else, the card broke the
word with no hyphen.

Three fonts:
- "normal": the machine's own fonts, the site font not loaded (as every other
  browser test here);
- "dejavu": the same, with the machine's sans-serif fonts swapped for DejaVu
  Sans by a fontconfig file written in the test's own temporary folder;
- "site": the site's own font (web/fonts), served to the page.

Saved answers only (rheumatoid arthritis, fixtures/). A copy puts the long name
on the first card of New clues and of each In trials place, and a made-up name
too long to fit even at 85% on the second card of New clues and of the two
folded In trials boxes. No network.
"""
import copy
import json
import os
import pathlib
import shutil
import subprocess

import pytest

from test_red_warnings_2_62 import page as saved_page_2_62

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE_FILE = ROOT / "web" / "index.html"
FONT_FILE = ROOT / "web" / "fonts" / "space-grotesk-latin-wght-normal.woff2"
LONG_NAME = "Dexbrompheniramine"
TOO_LONG = "Dexbrompheniraminezolimabine"  # made up: too wide even at 85% while the record count sat beside the name
# Ticket D2-D (decision 7): the count moved to the card's foot, so the name has the whole row and
# TOO_LONG now fits on one line. This longer made-up name is the one that still wraps.
STILL_TOO_LONG = "Dexbrompheniraminezolimabinetartrate"
FLOOR = 0.85
RA = "MONDO_0008383"
FONTS = ["normal", "dejavu", "site"]

DEJAVU_CONF = """<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "fonts.dtd">
<fontconfig>
  <include ignore_missing="yes">/etc/fonts/fonts.conf</include>
  <match target="pattern">
    <test qual="any" name="family"><string>system-ui</string></test>
    <edit name="family" mode="assign" binding="strong"><string>DejaVu Sans</string></edit>
  </match>
  <match target="pattern">
    <test qual="any" name="family"><string>sans-serif</string></test>
    <edit name="family" mode="prepend" binding="strong"><string>DejaVu Sans</string></edit>
  </match>
  <match target="pattern">
    <test qual="any" name="family"><string>Inter</string></test>
    <edit name="family" mode="assign" binding="strong"><string>DejaVu Sans</string></edit>
  </match>
</fontconfig>
"""

BROWSER_SCRIPT = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[1], "utf-8");
const ANSWERS = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const FONT = process.argv[3];  // a woff2 path, or "" for no site font
const SHOTS = process.argv[4];
const LONG = process.argv[5];
const WIDTH = Number(process.argv[6] || 390);  // phone width in px
const SITE = "http://moonlight.test";

function measure() {
  const out = [];
  for (const title of document.querySelectorAll('.card [data-slot="medicine-name"]')) {
    if (!title.checkVisibility()) continue;
    const box = title.closest("h3") || title;
    const tops = el => {
      const range = document.createRange();
      range.selectNodeContents(el);
      return [...range.getClientRects()].map(r => Math.round(r.top));
    };
    // letters on each line (a drawn hyphen is not a letter of the text, so it is not counted)
    const linesOf = el => {
      const lines = [];
      const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
      let last = null, cur = "";
      for (let node = walker.nextNode(); node; node = walker.nextNode()) {
        for (let i = 0; i < node.length; i++) {
          const r = document.createRange();
          r.setStart(node, i); r.setEnd(node, i + 1);
          const rect = r.getBoundingClientRect();
          if (!rect.width && !rect.height) { cur += node.data[i]; continue; }
          const top = Math.round(rect.top);
          if (last !== null && top !== last) { lines.push(cur); cur = ""; }
          cur += node.data[i]; last = top;
        }
      }
      lines.push(cur);
      return lines;
    };
    const lines = linesOf(title);
    let twinLines = null, twinSpills = null;
    if (lines.length > 1) {
      const twin = box.cloneNode(true);
      const s = getComputedStyle(box);
      twin.style.cssText = "position:absolute;left:0;top:0;visibility:hidden;margin:0;padding:0;border:0;box-sizing:content-box";
      twin.style.width = box.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight) + "px";
      twin.style.overflowWrap = "normal";
      twin.style.wordBreak = "normal";
      twin.lang = box.closest("[lang]") ? box.closest("[lang]").lang : "";
      box.parentNode.appendChild(twin);
      const twinTitle = twin.matches('[data-slot="medicine-name"]') ? twin : twin.querySelector('[data-slot="medicine-name"]');
      twinLines = linesOf(twinTitle);
      twinSpills = twin.scrollWidth > twin.clientWidth + 0.5;
      twin.remove();
    }
    const inline = title.style.fontSize;
    title.style.fontSize = "";
    const normalSize = parseFloat(getComputedStyle(title).fontSize);
    title.style.fontSize = inline;
    out.push({
      name: title.textContent,
      size: parseFloat(getComputedStyle(title).fontSize),
      normalSize,
      lines,
      twinLines,
      twinSpills,
      spills: box.scrollWidth > box.clientWidth + 0.5,
      font: getComputedStyle(title).fontFamily,
    });
  }
  return out;
}

async function oneSearch(browser, name, answer) {
  const context = await browser.newContext({ viewport: { width: WIDTH, height: 844 }, deviceScaleFactor: 2 });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", problem => errors.push(String(problem)));
  await context.route("**/*", route => {
    const url = route.request().url();
    if (url === SITE + "/" || url.startsWith(SITE + "/?"))
      return route.fulfill({ contentType: "text/html; charset=utf-8", body: PAGE });
    if (url.startsWith(SITE + "/api/clues?"))
      return route.fulfill({ contentType: "application/json", body: JSON.stringify(answer) });
    if (url.startsWith(SITE + "/api/explain?"))
      return route.fulfill({ status: 404, contentType: "application/json", body: "{}" });
    if (FONT && url.startsWith(SITE + "/fonts/"))
      return route.fulfill({ contentType: "font/woff2", body: fs.readFileSync(FONT) });
    return route.abort();
  });
  await page.goto(SITE + "/?disease=MONDO_TEST");
  await page.waitForSelector("#found", { state: "visible" });
  await page.evaluate(() => document.fonts.ready);
  const out = { errors, titles: [], siteFontLoaded: await page.evaluate(() => document.fonts.check('22px "Space Grotesk"')) };
  for (const tab of ["tab-clues", "tab-trials", "tab-approved"]) {
    await page.click("#" + tab);
    await page.evaluate(() => {
      for (const box of document.querySelectorAll("details")) if (!box.hidden) box.open = true;
    });
    for (const button of await page.locator('button[id$="show-all"]').all())
      if (await button.isVisible()) await button.click();
    await page.waitForTimeout(200);
    for (const title of await page.evaluate(measure)) out.titles.push({ tab, ...title });
    if (SHOTS && name === "ra" && tab === "tab-approved")
      await page.locator("#wrong-cards > .card", { hasText: LONG }).first()
        .screenshot({ path: SHOTS + "/ra_wrong_box.png" });
  }
  await context.close();
  return out;
}

(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const name of Object.keys(ANSWERS)) out[name] = await oneSearch(browser, name, ANSWERS[name]);
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(problem => { console.error(problem); process.exit(1); });
"""


@pytest.fixture(scope="module")
def answers():
    ra = saved_page_2_62(RA)
    assert "CHEMBL1201287" in ra["wrong_approvals_box"]  # Dexbrompheniramine, the real card
    long_name = copy.deepcopy(ra)
    for place in ("new_clues", "being_studied", "more_in_trials", "new_in_trials"):
        long_name[place][0]["medicine"] = LONG_NAME
        long_name[place][0]["forms"] = [LONG_NAME]
        if place != "being_studied":  # that list's cards are wider: the made-up name fits there at 88%
            long_name[place][1]["medicine"] = TOO_LONG
            long_name[place][1]["forms"] = [TOO_LONG]
            long_name[place][2]["medicine"] = STILL_TOO_LONG
            long_name[place][2]["forms"] = [STILL_TOO_LONG]
    return {"ra": ra, "long": long_name}


def has_dejavu():
    match = shutil.which("fc-match")
    if not match:
        return False
    run = subprocess.run([match, "-f", "%{family}", "DejaVu Sans"], capture_output=True, text=True)
    return "DejaVu Sans" in run.stdout


def run_browser(font, width, answers, tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run(
            [node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    folder = tmp_path_factory.mktemp(f"long_names_{font}_{width}")
    env = dict(os.environ)
    if font == "dejavu":
        if not has_dejavu():
            pytest.skip("needs the DejaVu Sans font installed")
        conf = folder / "fonts.conf"
        conf.write_text(DEJAVU_CONF, encoding="utf-8")
        env["FONTCONFIG_FILE"] = str(conf)
    answers_file = folder / "answers.json"
    answers_file.write_text(json.dumps(answers), encoding="utf-8")
    shots = os.environ.get("MOONLIGHT_SHOTS", "") if width == 390 else ""  # a folder, to keep the 390 px picture
    if shots:
        shots = str(pathlib.Path(shots) / font)
        pathlib.Path(shots).mkdir(parents=True, exist_ok=True)
    run = subprocess.run(
        [node, "-e", BROWSER_SCRIPT, str(PAGE_FILE), str(answers_file),
         str(FONT_FILE) if font == "site" else "", shots, LONG_NAME, str(width)],
        capture_output=True, text=True, timeout=300, cwd=str(ROOT), env=env)
    assert run.returncode == 0, run.stderr[-3000:]
    out = json.loads(run.stdout)
    for name in answers:
        assert out[name]["errors"] == [], name
        assert out[name]["siteFontLoaded"] == (font == "site"), name
    return font, out


@pytest.fixture(scope="module", params=FONTS)
def seen(request, answers, tmp_path_factory):
    return run_browser(request.param, 390, answers, tmp_path_factory)


@pytest.fixture(scope="module", params=FONTS)
def seen_360(request, answers, tmp_path_factory):
    return run_browser(request.param, 360, answers, tmp_path_factory)


def broken_without_hyphen(title):
    if len(title["lines"]) == 1:
        return False
    return title["twinSpills"] or title["twinLines"] != title["lines"]


def follows_kashish_rule(title):
    """Decision of 3 Dec 2026 (and decision A, 2 Dec)."""
    if title["spills"]:
        return False
    at_floor = abs(title["size"] - title["normalSize"] * FLOOR) < 0.05
    if title["size"] < title["normalSize"] * FLOOR - 0.05:
        return False  # never below 85%
    if broken_without_hyphen(title):
        return at_floor and len(title["lines"]) <= 2
    return True


def test_browser_dexbrompheniramine_in_the_rheumatoid_arthritis_mistakes_box_is_one_line_at_85_percent_or_more(seen):
    font, out = seen
    cards = [t for t in out["ra"]["titles"] if t["name"] == LONG_NAME]
    assert cards, font
    for title in cards:
        assert len(title["lines"]) == 1, (font, title)
        assert title["size"] >= title["normalSize"] * FLOOR - 0.05, (font, title)
        assert not title["spills"], (font, title)


def test_browser_dexbrompheniramine_on_new_clues_and_in_trials_follows_kashish_rule(seen):
    """One line at 85% or more; where even 85% is too wide (New clues under
    DejaVu, beside the rank), two lines at exactly 85% (decision A)."""
    font, out = seen
    cards = [t for t in out["long"]["titles"] if t["name"] == LONG_NAME]
    assert len(cards) >= 5, (font, len(cards))  # four places it was put, and the real mistakes card
    for title in cards:
        assert follows_kashish_rule(title), (font, title)
        assert len(title["lines"]) <= 2, (font, title)
    assert [t["tab"] for t in cards if len(t["lines"]) > 1] in ([], ["tab-clues"]), font


def test_browser_a_made_up_name_that_used_to_wrap_on_new_clues_now_fits_on_one_line(seen):
    """Ticket D2-D: with the record count in the card's foot, a New clues name has the whole row.
    This test used to be ..._too_long_at_85_percent_stays_at_85_percent_and_wraps_to_two_lines.
    Card names are set in Space Grotesk, which the site ships: in that font ("site") the name fits on
    one line. In a system font (the font did not load; widths differ by device) one line cannot be
    promised, so that case is pinned by the test below. In Trials the cards never had the count beside
    the name, so there the name still wraps."""
    font, out = seen
    clues = [t for t in out["long"]["titles"] if t["name"] == TOO_LONG and t["tab"] == "tab-clues"]
    assert len(clues) == 1, (font, len(clues))
    for title in clues:
        assert title["size"] >= title["normalSize"] * FLOOR - 0.05, (font, title)
        assert not title["spills"], (font, title)
        if font == "site":
            assert len(title["lines"]) == 1, (font, title)
    others = [t for t in out["long"]["titles"] if t["name"] == TOO_LONG and t["tab"] != "tab-clues"]
    assert len(others) == 2, (font, len(others))
    for title in others:
        assert abs(title["size"] - title["normalSize"] * FLOOR) < 0.05, (font, title)
        assert len(title["lines"]) == 2, (font, title)
        assert not title["spills"], (font, title)


def test_browser_in_any_font_the_name_is_never_cut_off_wraps_to_at_most_two_lines_at_360_px(seen_360):
    """Ticket D2-D (decision 7, option C): what can be promised whatever the device's font is."""
    font, out = seen_360
    cards = [t for t in out["long"]["titles"] if t["name"] in (LONG_NAME, TOO_LONG)]
    assert len(cards) >= 8, (font, len(cards))
    for title in cards:
        assert not title["spills"], (font, title)
        assert len(title["lines"]) <= 2, (font, title)
        assert follows_kashish_rule(title), (font, title)


def test_browser_a_longer_made_up_name_stays_at_85_percent_and_wraps_to_two_lines(seen):
    """The hyphen rule stays tested: a name too wide even at 85% keeps 85% and wraps to two lines."""
    font, out = seen
    cards = [t for t in out["long"]["titles"] if t["name"] == STILL_TOO_LONG]
    assert len(cards) == 3, (font, len(cards))
    for title in cards:
        assert abs(title["size"] - title["normalSize"] * FLOOR) < 0.05, (font, title)
        assert len(title["lines"]) == 2, (font, title)
        assert not title["spills"], (font, title)


def test_browser_a_short_name_keeps_the_normal_size(seen):
    font, out = seen
    short = [t for t in out["ra"]["titles"] if len(t["name"]) <= 8]
    assert short, font
    assert [t["name"] for t in short if t["size"] != t["normalSize"]] == [], font


def test_browser_every_card_title_on_the_page_follows_kashish_rule(seen):
    font, out = seen
    for answer in ("ra", "long"):
        titles = out[answer]["titles"]
        assert len(titles) > 100, (font, answer)
        bad = [(t["tab"], t["name"], t["size"], t["lines"], t["twinLines"])
               for t in titles if not follows_kashish_rule(t)]
        assert bad == [], (font, answer)
