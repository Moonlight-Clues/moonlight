"""Ticket ENG1 (MAIN 17, 25 Dec 2026). The public /investors gate has an Engineering section.

Directly after The readers and before the film: a gold label "Engineering" in the same style as "The catalog"
and "Research", then four plain lines and no large figures. Lines 1 and 2 are plain text, not links. Lines 3
and 4 are links in the Research lines' style. Every other section of the gate, and the page behind the
password, stay as they were. No network.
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
WORDS = ROOT / "moonlight" / "words.json"

LABEL = "Engineering"
LINE1 = "12,100 automated tests pass before any change is merged."
LINE2 = ("Moonlight is being rewritten in Rust. Each Rust answer is checked against the old one, "
         "letter for letter, before it is accepted.")
LINE3 = "Our tech lead\u2019s reports to Open Targets led to a fix in its 26.12 release."
LINE3_URL = "https://community.opentargets.org/t/2106/6"
LINE4 = "Our tech lead is also designing her own programming language, tungsten.w."
LINE4_URL = "https://github.com/kashishdugar2017/tungsten-w"
SIGNED = {"signed_by": "Shreshth", "signed_on": "2026-12-25"}

# The gate's cells before this ticket, in order. Engineering is inserted after The readers.
CELLS_BEFORE = ["c-catalog", "c-research", "c-record", "c-stills", "c-readers", "c-filmhead", "c-film"]
CELLS_AFTER = ["c-catalog", "c-research", "c-record", "c-stills", "c-direction", "c-readers", "c-engineering",
               "c-filmhead", "c-film"]  # c-direction: ticket INV5


def _gate():
    return investors.gate_html(counts={"diseases": 3111, "medicines": 2818, "proteins": 998})  # ticket POLISH1


def _cells(text):
    return re.findall(r'<(?:section|div) class="cell (?:follow )?(c-[a-z]+)"', text)


def _section(text, name):
    starts = [(m.start(), m.group(1), m.group(0).startswith("<section"))
              for m in re.finditer(r'<(?:section|div) class="cell (?:follow )?(c-[a-z]+)"', text)]
    for i, (at, cell, is_section) in enumerate(starts):
        if cell != name:
            continue
        end = starts[i + 1][0] if i + 1 < len(starts) else text.index("</div>\n</main>", at)
        chunk = text[at:end]
        close = "</section>" if is_section else "</div>"
        return chunk[:chunk.rindex(close) + len(close)]
    raise AssertionError(name)


def test_the_five_words_are_the_tickets_exactly():
    assert investors.ENGINEERING_LABEL == LABEL
    assert investors.ENGINEERING_TESTS == LINE1
    assert investors.ENGINEERING_RUST == LINE2
    assert investors.ENGINEERING_OT == LINE3
    assert investors.ENGINEERING_OT_URL == LINE3_URL
    assert investors.ENGINEERING_LANG == LINE4
    assert investors.ENGINEERING_LANG_URL == LINE4_URL


def test_words_json_holds_the_five_texts_signed():
    rows = {r["key"]: r for r in json.loads(WORDS.read_text(encoding="utf-8"))}
    for name, text in (("ENGINEERING_LABEL", LABEL), ("ENGINEERING_TESTS", LINE1),
                       ("ENGINEERING_RUST", LINE2), ("ENGINEERING_OT", LINE3),
                       ("ENGINEERING_LANG", LINE4)):
        row = rows["investors." + name]
        assert row == {"key": "investors." + name, "file": "moonlight/investors.py", "text": text, **SIGNED}


def test_engineering_comes_directly_after_the_readers_and_before_the_film():
    text = _gate()
    assert _cells(text) == CELLS_AFTER
    readers = text.index('<section class="cell c-readers">')
    engineering = text.index('<section class="cell c-engineering">')
    film = text.index('<section class="cell c-filmhead">')
    assert readers < engineering < film
    between = text[readers:engineering]
    assert between.count('<section class="cell ') == 1  # nothing sits between The readers and Engineering
    after_readers = text[text.index("</section>", readers) + len("</section>"):engineering]
    assert after_readers.strip() == ""


def test_the_label_the_four_lines_and_the_two_links_in_order():
    section = _section(_gate(), "c-engineering")
    assert re.findall(r'<p class="label">([^<]*)</p>', section) == [LABEL]
    assert "big" not in section  # four plain lines, no large figures
    # Lines 1 and 2: plain text, not links.
    plains = re.findall(r'<p class="eng-line">([^<]*)</p>', section)
    assert [html.unescape(p) for p in plains] == [LINE1, LINE2]
    for line in (LINE1, LINE2):
        assert html.escape(line) in section
        assert not re.search(r'<a\b[^>]*>[^<]*' + re.escape(html.escape(line)), section)
    # Lines 3 and 4: links in the Research lines' style.
    links = re.findall(r'<a class="catalog paper" href="([^"]*)" rel="noopener noreferrer">(.*?)</a>', section)
    assert [(html.unescape(words), href) for href, words in links] == [(LINE3, LINE3_URL), (LINE4, LINE4_URL)]
    assert section.count("<a ") == 2
    # The four lines in the order the ticket gives.
    positions = [section.index(html.escape(line)) for line in (LINE1, LINE2, LINE3, LINE4)]
    assert positions == sorted(positions)


def test_lines_one_and_two_are_not_inside_an_anchor():
    section = _section(_gate(), "c-engineering")
    stripped = re.sub(r"<a\b[^>]*>.*?</a>", "", section, flags=re.S)
    assert html.escape(LINE1) in stripped
    assert html.escape(LINE2) in stripped
    assert html.escape(LINE3) not in stripped
    assert html.escape(LINE4) not in stripped


def test_the_engineering_label_matches_the_catalog_and_research_labels():
    text = _gate()
    labels = re.findall(r'<p class="label">([^<]*)</p>', text)
    assert LABEL in labels
    assert investors.CATALOG_LABEL in labels and investors.RESEARCH_LABEL in labels
    css = investors.GATE_STYLE
    assert ".label{margin:0;font-family:var(--head);font-size:14px;font-weight:700;letter-spacing:1.5px;" \
           "text-transform:uppercase;color:var(--gold)}" in css


def test_engineering_reuses_research_link_styles_and_adds_no_new_colour_or_type_size():
    css = investors.GATE_STYLE
    assert ".catalog.paper{font-size:18px}" in css
    assert ".rows .catalog{min-height:44px}" in css
    # The plain lines use the Research lines' size, weight and face, and no underline (they are not links).
    rule = re.search(r"\.eng-line\{[^}]+\}", css)
    assert rule, "plain Engineering lines need the Research lines' type"
    body = rule.group(0)
    assert "font-size:18px" in body and "font-weight:500" in body and "var(--head)" in body
    assert "var(--text)" in body and "underline" not in body
    # No new colour: the Engineering rules name only tokens the gate already uses.
    eng_css = "".join(re.findall(r"[^{}]*eng[^{]*\{[^}]*\}", css))
    colours = set(re.findall(r"#[0-9A-Fa-f]{3,8}", eng_css))
    assert not colours, colours


def test_every_other_section_is_unchanged():
    text = _gate()
    catalog = html.unescape(_section(text, "c-catalog"))
    assert investors.CATALOG_LABEL in catalog and investors.CATALOG_LINE in catalog
    assert investors.CATALOG_URL in catalog
    research = html.unescape(_section(text, "c-research"))
    assert investors.RESEARCH_LABEL in research
    assert investors.RESEARCH_CHECKED in research
    assert investors.RESEARCH_RETRACED in research
    assert investors.RESEARCH_CHECKED_URL in research and investors.RESEARCH_RETRACED_URL in research
    record = html.unescape(_section(text, "c-record"))
    assert investors.RECORD_LABEL in record and "6,927 pages:" in record
    stills = html.unescape(_section(text, "c-stills"))
    for still in investors.STILLS:
        assert still["href"] in stills and still["name"] in stills
    readers = html.unescape(_section(text, "c-readers"))
    assert investors.READERS_LABEL in readers and investors.READERS_BIG in readers
    assert investors.READERS_REST in readers and investors.READERS_SMALL in readers
    filmhead = html.unescape(_section(text, "c-filmhead"))
    assert investors.FILM_LABEL in filmhead and investors.FILM_TITLE in filmhead
    film = html.unescape(_section(text, "c-film"))
    assert investors.FILM_ALT in film
    # The password door, the protein caption and the footer are still the gate's own.
    assert investors.DOOR_TITLE in text and investors.FOOT_LINK in text
    assert investors.PROTEIN_LABEL in text
    # Engineering's words do not leak into any other section.
    for name in CELLS_BEFORE:
        other = html.unescape(_section(text, name))
        assert LABEL not in other
        assert LINE1 not in other and LINE2 not in other
        assert LINE3_URL not in other and LINE4_URL not in other


def test_the_page_behind_the_password_is_unchanged():
    words = dict.fromkeys(investors.PAGE_KEYS, "Fake.")
    words.update({k: ["Fake one.", "Fake two."] for k in investors.PAGE_LISTS})
    words.update({"name": "Moonlight", "today_counts": "1 a \u00b7 2 b", "today_checked": "3 c",
                  "pays_intro_amount": "We raise $1.", "deck_file": "deck.pdf", "study_file": "study.pdf"})
    for closed in (False, True):
        page = investors.page_html(words, closed, None)
        assert LABEL not in page
        assert LINE1 not in page and LINE2 not in page
        assert LINE3 not in page and LINE4 not in page
        assert LINE3_URL not in page and LINE4_URL not in page
        assert "c-engineering" not in page


# ---- desktop: the film title sits on the video, as on main -------------------------------------------------------

BROWSER = r"""
const {chromium} = require("playwright");
const GATE = require("fs").readFileSync(process.argv[1], "utf8");
(async () => {
  const browser = await chromium.launch(), out = {};
  for (const w of [1280, 1440, 1920]) {
    const page = await browser.newPage({viewport: {width: w, height: 900}});
    await page.route("**/*", r => r.request().url() === "https://moonlightclues.test/investors"
      ? r.fulfill({contentType: "text/html; charset=utf-8", body: GATE}) : r.abort());
    await page.goto("https://moonlightclues.test/investors", {waitUntil: "domcontentloaded"});
    out[w] = await page.evaluate(() => {
      const filmhead = document.querySelector(".c-filmhead").getBoundingClientRect();
      const title = document.querySelector(".film-title").getBoundingClientRect();
      const video = document.querySelector(".c-film .film").getBoundingClientRect();
      const readers = document.querySelector(".c-readers").getBoundingClientRect();
      const engineering = document.querySelector(".c-engineering").getBoundingClientRect();
      return {filmheadBottom: filmhead.bottom, videoTop: video.top, titleBottom: title.bottom,
              gap: video.top - filmhead.bottom, videoLeft: video.left, engineeringRight: engineering.right,
              readersLeft: readers.left, engineeringLeft: engineering.left,
              engineeringTop: engineering.top, readersBottom: readers.bottom,
              docWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth};
    });
    await page.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""


@pytest.fixture(scope="module")
def desktop(tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    file = tmp_path_factory.mktemp("eng1") / "gate.html"
    file.write_text(investors.gate_html(), encoding="utf-8")
    run = subprocess.run([node, "-e", BROWSER, str(file)], capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


@pytest.mark.parametrize("width", ["1280", "1440", "1920"])
def test_browser_desktop_film_title_sits_on_the_video(desktop, width):
    m = desktop[width]
    assert abs(m["videoTop"] - m["filmheadBottom"]) <= 1, m
    # The title itself sits on the video: a stretched filmhead cell would hide a 150 px hole under the words.
    assert m["videoTop"] - m["titleBottom"] <= 40, m
    assert m["docWidth"] <= m["innerWidth"]
    assert abs(m["engineeringLeft"] - m["readersLeft"]) < 1
    assert m["engineeringTop"] >= m["readersBottom"] - 1
    assert m["engineeringRight"] <= m["videoLeft"] - 39, m

