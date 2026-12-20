"""Ticket INV3 (MAIN 16, 20 Dec 2026). The page behind the password, seen by Shreshth on a real phone.

1. Space under the gold "when" line, as under the section labels (16 px on a phone, 20 px on a desktop).
2. Clear space between "Moonlight is live ..." and the four counts, at every width.
3. 601 stays the big number; the line under it is new words (page.json's today_checked).
4. 95% is a headline number like 601, with no shaded box; the line under it ends with the study link.
5. The round's lines all in one weight and size.
6. Both "Book an investor call" buttons gold.
7. On a desktop the page sits in the site's own centred column (1016 px), the wordmark and the back link aligned to
   it (moved here from INV2 by MAIN 16). The wordmark is 35 px on a desktop, as on the gate (MAIN 16).

The page's words live only in the private page.json, never in this public repo (INV1). So the layout is tested with
made-up words, and the exact new words are checked by their sha256 against a local copy of the private folder, when
INVESTORS_PRIVATE_CHECK_DIR points at one. The browser test measures the gaps at 360, 390 and 1440, and the column at
1280, 1440 and 1920. No network.
"""

import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess

import pytest

from moonlight import investors

ROOT = pathlib.Path(__file__).resolve().parent.parent
BOOK = "https://booking.example.invalid/fake"


def _words(**changes):
    w = dict.fromkeys(investors.PAGE_KEYS, "Fake.")
    w.update({k: ["Fake one.", "Fake two.", "Fake three.", "Fake four.", "Fake five."] for k in investors.PAGE_LISTS})
    w.update({"name": "Moonlight", "top_open": "Fake round \u00b7 open", "cover": "Fake cover line for the page.",
              "today_live": "Fake live line that runs long enough to wrap onto a second line on a phone.",
              "today_counts": "11 alpha \u00b7 22 beta \u00b7 33 gamma \u00b7 44 delta",
              "today_checked": "55 fake corrections so far, made in public.",
              "today_accuracy": "66% Fake share of facts that match their source.", "study_link": "Read the fake study.",
              "pays_intro_amount": "We are raising $9.", "book_button": "Fake book", "book_under": "Fake under book.",
              "deck_file": "deck.pdf", "study_file": "study.pdf"})
    w.update(changes)
    return w


def _today(text):
    return re.search(r'<section class="today sec first">(.*?)</section>', text, re.S).group(1)


# ---- 3 and 4: the two headline figures -----------------------------------------------------------------------

def test_corrections_figure_is_big_with_its_line_under_it():
    today = _today(investors.page_html(_words(), False, BOOK))
    assert '<div class="checked"><b>55</b><span>fake corrections so far, made in public.</span></div>' in today


def test_accuracy_figure_is_a_headline_number_with_no_box_and_the_study_link():
    today = _today(investors.page_html(_words(), False, BOOK))
    assert ('<div class="checked accuracy"><b>66%</b><span>Fake share of facts that match their source. '
            '<a href="/investors/study.pdf">Read the fake study</a>.</span></div>') in today
    assert 'class="note"' not in today and ".note" not in investors.PAGE_STYLE  # the shaded box is gone
    # The same size and style as the corrections figure: one rule for both.
    assert ".checked b{font-family:var(--head);font-size:56px;font-weight:700;" in investors.PAGE_STYLE
    assert "accuracy" not in re.sub(r"\.checked\.accuracy", "", investors.PAGE_STYLE)


def test_accuracy_without_a_leading_figure_is_one_plain_line():
    today = _today(investors.page_html(_words(today_accuracy="About two in three facts match."), False, BOOK))
    assert ('<p class="study">About two in three facts match. <a href="/investors/study.pdf">Read the fake study</a>.'
            '</p>') in today
    assert "<b>About</b>" not in today


# ---- 5 and 6 ----------------------------------------------------------------------------------------------

def test_round_lines_are_all_alike():
    text = investors.page_html(_words(), False, BOOK)
    rounds = re.search(r'<ul class="round">(.*?)</ul>', text).group(1)
    assert rounds == "".join("<li>Fake {}.</li>".format(n) for n in ("one", "two", "three", "four", "five"))
    assert "li.strong" not in investors.PAGE_STYLE and "li.last" not in investors.PAGE_STYLE


def test_both_booking_buttons_are_gold_and_the_line_under_the_lower_one_stays():
    text = investors.page_html(_words(), False, BOOK)
    buttons = re.findall(r'<a class="btn ([a-z]+)" href="{}"'.format(re.escape(BOOK)), text)
    assert buttons == ["gold", "gold"]
    assert ('<a class="btn gold" href="{}" target="_blank" rel="noopener noreferrer">Fake book</a>'
            '<p class="under">Fake under book.</p>').format(BOOK) in text
    assert "btn navy" not in text and ".btn.navy" not in investors.PAGE_STYLE


# ---- 1 and 2: the gaps, in a browser ------------------------------------------------------------------------

def test_gap_rules_are_in_the_style():
    css = investors.PAGE_STYLE
    assert ".top .words{display:flex;flex-direction:column;gap:16px}" in css
    assert ".today .counts{margin-top:12px}" in css
    assert "@media (max-width:899px){.today>div{display:flex;flex-direction:column;gap:16px}" in css


def test_desktop_column_rule_is_in_the_style():
    css = investors.PAGE_STYLE
    assert ":root{--edge:max(32px,calc((100% - 1016px) / 2))}" in css
    assert ".mark{font-size:35px}.mark i{width:7px;height:7px;margin-bottom:5px}" in css
    assert ".mark{font-size:44px}" not in css
    assert "80px 72px" not in css and "margin:0 80px" not in css and "padding:0 80px" not in css


BROWSER = r"""
const {chromium} = require("playwright");
const fs = require("fs");
const PAGE = fs.readFileSync(process.argv[1], "utf8");
(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const w of [360, 390, 1280, 1440, 1920]) {
    const page = await browser.newPage({viewport: {width: w, height: 900}});
    await page.route("**/*", r => r.request().url().startsWith("https://moonlightclues.test/")
      ? r.fulfill({contentType: "text/html; charset=utf-8", body: PAGE}) : r.abort());
    await page.goto("https://moonlightclues.test/investors");
    out[w] = await page.evaluate(() => {
      const box = s => document.querySelector(s).getBoundingClientRect();
      const labelGap = box(".today .say").top - box(".today .label").bottom;
      const lefts = [".band .mark a", ".top .words", ".today", ".money", ".acts .btn", ".fine"]
        .map(s => Math.round(box(s).left));
      const rights = [".band .back", ".top .act .btn", ".today", ".money", ".fine"].map(s => Math.round(box(s).right));
      return {whenGap: box(".top h1").top - box(".top .when").bottom, labelGap,
              countsGap: box(".today .counts li").top - box(".today .say").bottom,
              lefts, rights, mark: parseFloat(getComputedStyle(document.querySelector(".band .mark")).fontSize), scroll: document.documentElement.scrollWidth, vw: innerWidth};
    });
    await page.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""


_MEASURED = {}


def _measure(tmp_path):
    if "out" not in _MEASURED:
        node = shutil.which("node")
        if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
            pytest.skip("needs node with playwright to open a real browser")
        page = tmp_path / "page.html"
        page.write_text(investors.page_html(_words(), False, BOOK), encoding="utf-8")
        run = subprocess.run([node, "-e", BROWSER, str(page)], capture_output=True, text=True, timeout=180)
        assert run.returncode == 0, run.stderr[-2000:]
        _MEASURED["out"] = json.loads(run.stdout)
    return _MEASURED["out"]


@pytest.mark.parametrize("width", ["360", "390", "1440"])
def test_browser_gaps(width, tmp_path):
    got = _measure(tmp_path)[width]
    assert abs(got["whenGap"] - got["labelGap"]) < 1, got  # the gold line spaced as the section labels
    assert got["countsGap"] >= got["labelGap"] + 8, got    # clear space before the number grid
    assert got["scroll"] <= got["vw"], got                 # nothing wider than the screen


@pytest.mark.parametrize("width", ["1280", "1440", "1920"])
def test_browser_desktop_column(width, tmp_path):
    got = _measure(tmp_path)[width]
    w = int(width)
    edge = max(32, (w - 1016) / 2)
    assert all(abs(x - edge) <= 1 for x in got["lefts"]), got          # the wordmark and everything else start at the column
    assert all(abs(x - (w - edge)) <= 1 for x in got["rights"]), got   # and end at its right edge, the back link too
    assert got["mark"] == 35, got                                       # the wordmark at the gate's size


# ---- the exact new words, in the private page.json -----------------------------------------------------------

# sha256 of the exact words Shreshth approved for INV3 (20 Dec 2026). The words themselves stay out of the repo.
NEW_WORDS = {
    "today_checked": "63a8b62cfb6d05d5e11f17bf03763b061a946964392ea695546b12d13f8d5a43",
    "today_accuracy": "629f249775f70e0374ce9ccca9729e3d7a94a052aef1ee976f5e403ae4b4c639",
    "study_link": "ff92790d5fad587e2bb16b8f110fb71ab2de33410a9536f4bc742ad53f2df30f",
}
CHECK_DIR = os.environ.get("INVESTORS_PRIVATE_CHECK_DIR", "").strip()


@pytest.mark.skipif(not CHECK_DIR, reason="set INVESTORS_PRIVATE_CHECK_DIR to a local copy of the private folder")
def test_private_page_json_holds_the_new_words_exactly():
    words = json.loads((pathlib.Path(CHECK_DIR) / "page.json").read_text(encoding="utf-8"))
    for key, digest in NEW_WORDS.items():
        assert hashlib.sha256(words[key].encode("utf-8")).hexdigest() == digest, key
    today = _today(investors.page_html(words, False, BOOK))
    assert "<b>601</b>" in today and "<b>95%</b>" in today and 'class="note"' not in today
