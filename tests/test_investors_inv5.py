"""Ticket INV5 (MAIN 18, 26 Dec 2026). The /investors gate has a Direction section, and the page behind the password can
carry one more line, today_direction, from page.json.

A. The gate: "Direction" and its lead, directly after The record and its stills. Ticket INV6 replaced the match figure
   with the Direction Map's size, and put Leads after Direction, before The readers. On a desktop Direction is a row
   of its own across both columns, so the stills stay beside research and the film beside the readers.
B. The page: today_direction is optional. A string is drawn under the accuracy figure, first word big, the rest under
   it. Without it the page is byte for byte as before, and an old page.json still loads. Its words are never in the repo.
The browser test opens the gate at 390, 768, 900 and 1440. No network.
"""
import html
import json
import pathlib
import re
import shutil
import subprocess

import pytest

from moonlight import investors

ROOT = pathlib.Path(__file__).resolve().parent.parent
LABEL = "Direction"
LEAD = ("Some diseases come from a protein doing too much, others from too little. A medicine that pushes the wrong way "
        "can make things worse.")
BIG = "28,998"
REST = "pairs of gene and disease in the Moonlight Direction Map, each read up, down or cannot tell."
CELLS = ["c-catalog", "c-research", "c-record", "c-stills", "c-direction", "c-leads", "c-readers", "c-engineering",
         "c-filmhead", "c-film"]  # c-leads: ticket INV6
MADE_UP = "42 made-up words <here>."


def _said(markup):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def _direction(text):
    return re.search(r'<section class="cell c-direction">.*?</section>\n', text, re.S).group(0)


def _words(**more):
    words = dict.fromkeys(investors.PAGE_KEYS, "Fake.")
    words.update({k: ["Fake one.", "Fake two."] for k in investors.PAGE_LISTS})
    words.update({"today_counts": "1 a \u00b7 2 b", "today_checked": "3 c", "today_accuracy": "95% Fake words.",
                  "deck_file": "deck.pdf", "study_file": "study.pdf"})
    words.update(more)
    return words


# ---- A. the gate ---------------------------------------------------------------------------------------------------

def test_the_section_says_the_tickets_words_exactly():
    section = _direction(investors.gate_html())
    assert _said(section) == " ".join((LABEL, LEAD, BIG, REST))
    assert re.findall(r'<p class="label">([^<]*)</p>', section) == [LABEL]
    assert "<a " not in section and "dataset" not in section.lower()


def test_it_comes_directly_after_the_record_and_nothing_else_on_the_gate_changes():
    text = investors.gate_html()
    assert re.findall(r'class="cell (?:follow )?(c-[a-z]+)"', text) == CELLS
    assert text.count('<p class="label">' + LABEL + "</p>") == 1


def test_words_json_holds_the_four_texts_signed():
    rows = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    for name, text, signed_on in (("LABEL", LABEL, "2026-12-26"), ("LEAD", LEAD, "2026-12-26"),
                                  ("REST", REST, "2026-12-28")):
        key = "investors.DIRECTION_" + name
        assert getattr(investors, "DIRECTION_" + name) == text
        assert rows[key] == {"key": key, "file": "moonlight/investors.py", "text": text, "signed_by": "Shreshth",
                             "signed_on": signed_on}
    assert investors.DIRECTION_BIG == BIG


# ---- B. the page behind the password -------------------------------------------------------------------------------

@pytest.mark.parametrize("closed", [False, True])
def test_the_page_draws_today_direction_under_the_accuracy_figure(closed):
    without = investors.page_html(_words(), closed, None)
    page = investors.page_html(_words(today_direction=MADE_UP), closed, None)
    block = '<div class="checked direction"><b>42</b><span>made-up words &lt;here&gt;.</span></div>'
    assert page.count(block) == 1 and page.replace(block, "") == without
    accuracy = page.index('<div class="checked accuracy">')
    assert page.index(block) == page.index("</div>", accuracy) + len("</div>")


@pytest.mark.parametrize("value", ["", "   ", None, 7, ["42 words"]])
def test_a_missing_empty_or_odd_value_draws_nothing(value):
    assert investors.page_html(_words(today_direction=value), False, None) == investors.page_html(_words(), False, None)


def test_an_old_page_json_and_a_new_one_both_load(monkeypatch, tmp_path):
    assert "today_direction" not in investors.PAGE_KEYS
    monkeypatch.setenv(investors.PRIVATE_DIR_SETTING, str(tmp_path))
    for words in (_words(), _words(today_direction=MADE_UP)):
        (tmp_path / "page.json").write_text(json.dumps(words), encoding="utf-8")
        investors.clear_cache()
        assert investors.page_words() == words
    investors.clear_cache()


# ---- the browser ---------------------------------------------------------------------------------------------------

BROWSER = r"""
const {chromium} = require("playwright");
const GATE = require("fs").readFileSync(process.argv[1], "utf8");
(async () => {
  const browser = await chromium.launch(), out = {};
  for (const w of [390, 768, 900, 1440]) {
    const page = await browser.newPage({viewport: {width: w, height: 900}});
    await page.route("**/*", r => r.request().url() === "https://moonlightclues.test/investors"
      ? r.fulfill({contentType: "text/html; charset=utf-8", body: GATE}) : r.abort());
    await page.goto("https://moonlightclues.test/investors", {waitUntil: "domcontentloaded"});
    out[w] = await page.evaluate(() => {
      const cells = {};
      document.querySelectorAll(".rows .cell").forEach(e => { const r = e.getBoundingClientRect();
        cells[e.classList[e.classList.length - 1]] = {l: r.left, r: r.right, t: r.top, b: r.bottom}; });
      return {cells, docWidth: document.documentElement.scrollWidth};
    });
    await page.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""


@pytest.fixture(scope="module")
def gate(tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    file = tmp_path_factory.mktemp("inv5") / "gate.html"
    file.write_text(investors.gate_html(), encoding="utf-8")
    run = subprocess.run([node, "-e", BROWSER, str(file)], capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


@pytest.mark.parametrize("width", ["390", "768"])
def test_browser_one_column_runs_in_order(gate, width):
    cells = gate[width]["cells"]
    assert gate[width]["docWidth"] == int(width) and list(cells) == CELLS
    tops = [c["t"] for c in cells.values()]
    assert tops == sorted(tops) and len(set(tops)) == len(tops)


@pytest.mark.parametrize("width", ["900", "1440"])
def test_browser_desktop_direction_is_a_full_row_and_the_stills_and_film_stay_in_line(gate, width):
    c = gate[width]["cells"]
    assert gate[width]["docWidth"] == int(width)
    d = c["c-direction"]
    assert abs(d["l"] - c["c-catalog"]["l"]) < 1 and abs(d["r"] - c["c-record"]["r"]) < 1
    assert abs(d["t"] - c["c-stills"]["b"]) < 1 and abs(d["t"] - c["c-research"]["b"]) < 1
    assert abs(c["c-stills"]["t"] - c["c-research"]["t"]) < 1
    assert abs(c["c-leads"]["t"] - d["b"]) < 1
    assert abs(c["c-readers"]["t"] - c["c-leads"]["b"]) < 1 and abs(c["c-filmhead"]["t"] - c["c-leads"]["b"]) < 1
    assert abs(c["c-film"]["t"] - c["c-filmhead"]["b"]) < 1 and abs(c["c-film"]["l"] - c["c-stills"]["l"]) < 1
