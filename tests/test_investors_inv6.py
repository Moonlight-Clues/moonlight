"""Ticket INV6 (28 Dec 2026). The /investors gate drops the 2,528 match figure, shows the Direction Map's size,
and gains a Leads diagram. The page behind the password draws today_direction as a big number and can show one
worked lead. Words signed by Shreshth, 28 Dec 2026. Tests use placeholder words only. No network.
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
SIGNED = {"signed_by": "Shreshth", "signed_on": "2026-12-28"}
SIGNED_INV7 = {"signed_by": "Shreshth", "signed_on": "2026-12-29"}
INV7_KEYS = {"investors.DIRECTION_REST", "investors.LEADS_LABEL", "investors.LEADS_STEPS/1/1"}

LEAD = ("Some diseases come from a protein doing too much, others from too little. A medicine that pushes the wrong way "
        "can make things worse.")
BIG = "28,998"
REST = "pairs of gene and disease in the Moonlight Direction Map. 11,861 carry a direction."
LEADS_LABEL = "Rapid prototyping for new therapies"
STEPS = (
    ("Genes", "Which genes are involved?"),
    ("Direction", "Impact on protein (up or down)"),
    ("Medicines", "Which ones push that way?"),
    ("Trials", "Has it been tried in people?"),
    ("Worth testing?", "What we are building."),
)
LEADS_SMALL = "Moonlight answers the first four today."
GONE = (
    "Where specialists have recorded the answer, ours matched theirs 2,528 times out of 2,556.",
    "Counted 25 December 2026: our AI reading against published expert records.",
    "We retraced a 2006 treatment for a rare diabetes in babies through public data.",
    "Our tech lead is also designing her own programming language, tungsten.w.",
    "2,528",
    "2,556",
)
CELLS = ["c-catalog", "c-research", "c-record", "c-stills", "c-direction", "c-leads", "c-readers",
         "c-engineering", "c-filmhead", "c-film"]
MADE_UP = "42 made-up words <here>."
LEAD_HEADING = "Fake lead heading"
LEAD_PARAS = ["Fake lead paragraph <one>.", "Fake body paragraph two.", "Fake body paragraph three."]


def _said(markup):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def _section(text, name):
    return re.search(r'<section class="cell {}">.*?</section>\n'.format(name), text, re.S).group(0)


def _words(**more):
    words = dict.fromkeys(investors.PAGE_KEYS, "Fake.")
    words.update({k: ["Fake one.", "Fake two."] for k in investors.PAGE_LISTS})
    words.update({"today_heading": "Fake today", "today_counts": "1 a \u00b7 2 b", "today_checked": "3 c",
                  "today_accuracy": "95% Fake words.", "who_heading": "Fake who", "who": "Fake team.",
                  "deck_file": "deck.pdf", "study_file": "study.pdf"})
    words.update(more)
    return words


# ---- A. the public gate --------------------------------------------------------------------------------------------

def test_direction_keeps_the_lead_and_shows_the_map_size_in_the_record_style():
    section = _section(investors.gate_html(), "c-direction")
    assert _said(section) == " ".join(("Direction", LEAD, BIG, REST))
    assert investors.DIRECTION_LEAD == LEAD
    assert investors.DIRECTION_BIG == BIG
    assert investors.DIRECTION_REST == REST
    assert '<p class="big"><b>{}</b><br><span>{}</span></p>'.format(BIG, html.escape(REST)) in section
    assert "readers" not in section
    for gone in GONE:
        assert gone not in investors.gate_html()
    assert not hasattr(investors, "DIRECTION_MATCH")
    assert not hasattr(investors, "DIRECTION_SMALL")


def test_leads_comes_straight_after_direction():
    text = investors.gate_html()
    assert re.findall(r'class="cell (?:follow )?(c-[a-z]+)"', text) == CELLS
    direction = text.index('<section class="cell c-direction">')
    leads = text.index('<section class="cell c-leads">')
    readers = text.index('<section class="cell c-readers">')
    assert direction < leads < readers
    after_direction = text[text.index("</section>", direction) + len("</section>"):leads]
    assert after_direction.strip() == ""


def test_leads_is_five_stacked_boxes_with_arrows_and_the_muted_line():
    section = _section(investors.gate_html(), "c-leads")
    assert re.findall(r'<p class="label">([^<]*)</p>', section) == [LEADS_LABEL]
    boxes = re.findall(r'<div class="lead-box(?: last)?"><b>(.*?)</b><span>(.*?)</span></div>', section)
    assert [(html.unescape(a), html.unescape(b)) for a, b in boxes] == list(STEPS)
    assert section.count('class="lead-box"') == 4
    assert section.count('class="lead-box last"') == 1
    assert section.count('class="lead-arrow"') == 4
    assert section.index("Worth testing?") > section.index("Trials")
    assert '<p class="small">{}</p>'.format(html.escape(LEADS_SMALL)) in section
    assert "<script" not in section and "<img" not in section and "<svg" not in section
    assert "alt=" not in section


def test_desktop_leads_are_one_row_across_the_full_width():
    css = investors.GATE_STYLE
    phone = css[:css.index("@media (min-width:900px){")]
    desk = css[css.index("@media (min-width:900px){"):]
    assert ".leads{display:flex;flex-direction:column;align-items:stretch;gap:0;max-width:420px}" in phone
    assert "flex-direction:row" not in phone[phone.index(".leads{"):phone.index(".stills{")]
    assert ".leads{flex-direction:row;align-items:stretch;max-width:none;width:100%}" in desk
    assert ".lead-box{flex:1 1 0;min-width:0}" in desk
    assert ".lead-box.last{padding:13px 15px}" in desk
    assert ".lead-arrow{align-self:center;margin:0 6px;border-top:6px solid transparent;" \
           "border-bottom:6px solid transparent;border-left:8px solid var(--muted);border-right:0}" in desk


def test_leads_uses_the_existing_panel_and_gold_only():
    css = investors.GATE_STYLE
    box = re.search(r"\.lead-box\{[^}]+\}", css).group(0)
    last = re.search(r"\.lead-box\.last\{[^}]+\}", css).group(0)
    last_word = re.search(r"\.lead-box\.last b\{[^}]+\}", css).group(0)
    assert "var(--paper)" in box or "var(--hero)" in box
    assert "background:transparent" in last or "background:none" in last
    assert "var(--gold)" in last
    assert "var(--gold)" in last_word
    leads_css = "".join(re.findall(r"[^{}]*lead[^{]*\{[^}]*\}", css))
    colours = set(re.findall(r"#[0-9A-Fa-f]{3,8}", leads_css))
    assert colours <= {"#F5B942"}, colours


def test_research_and_engineering_drop_the_removed_lines():
    text = investors.gate_html()
    research = _section(text, "c-research")
    engineering = _section(text, "c-engineering")
    assert investors.RESEARCH_CHECKED in html.unescape(research)
    assert research.count("<a ") == 1
    assert "retraced" not in research.lower()
    assert investors.ENGINEERING_OT in html.unescape(engineering)
    assert engineering.count("<a ") == 1
    assert "tungsten" not in engineering.lower()
    assert not hasattr(investors, "RESEARCH_RETRACED")
    assert not hasattr(investors, "ENGINEERING_LANG")


def test_words_json_holds_the_new_texts_signed_and_the_old_rows_are_gone():
    rows = {r["key"]: r for r in json.loads(WORDS.read_text(encoding="utf-8"))}
    expected = {
        "investors.DIRECTION_BIG": BIG,
        "investors.DIRECTION_REST": REST,
        "investors.LEADS_LABEL": LEADS_LABEL,
        "investors.LEADS_SMALL": LEADS_SMALL,
    }
    for i, (word, line) in enumerate(STEPS):
        expected["investors.LEADS_STEPS/{}/0".format(i)] = word
        expected["investors.LEADS_STEPS/{}/1".format(i)] = line
    for key, text in expected.items():
        if key == "investors.DIRECTION_BIG":
            assert investors.DIRECTION_BIG == text
            continue  # a figure alone is not a WORDS1 live word
        signed = SIGNED_INV7 if key in INV7_KEYS else SIGNED
        assert rows[key] == {"key": key, "file": "moonlight/investors.py", "text": text, **signed}
    for gone in ("investors.DIRECTION_MATCH", "investors.DIRECTION_SMALL", "investors.RESEARCH_RETRACED",
                 "investors.ENGINEERING_LANG"):
        assert gone not in rows
    assert rows["investors.DIRECTION_LEAD"]["text"] == LEAD


def test_the_gate_csp_headers_and_closed_date_are_unchanged():
    assert investors.CLOSES_AT.isoformat() == "2027-02-06T18:30:00+00:00"
    gate = investors.gate_html()
    assert "umami" not in gate.lower() and "analytics" not in gate.lower()
    assert "connect-src 'self' https://alphafold.ebi.ac.uk;" in gate
    page = investors.page_html(_words(), False, None)
    assert "connect-src 'self';" in page and "alphafold" not in page


# ---- B. the page behind the password -------------------------------------------------------------------------------

@pytest.mark.parametrize("closed", [False, True])
def test_today_direction_is_a_big_number_with_a_line_under_it(closed):
    without = investors.page_html(_words(), closed, None)
    page = investors.page_html(_words(today_direction=MADE_UP), closed, None)
    block = '<div class="checked direction"><b>42</b><span>made-up words &lt;here&gt;.</span></div>'
    assert page.count(block) == 1 and page.replace(block, "") == without
    accuracy = page.index('<div class="checked accuracy">')
    assert page.index(block) == page.index("</div>", accuracy) + len("</div>")
    assert ".checked b{font-family:var(--head);font-size:56px;font-weight:700;" in investors.PAGE_STYLE


@pytest.mark.parametrize("closed", [False, True])
def test_lead_section_sits_between_today_and_who_when_both_keys_are_present(closed):
    without = investors.page_html(_words(), closed, None)
    page = investors.page_html(_words(lead_heading=LEAD_HEADING, lead=LEAD_PARAS), closed, None)
    block = (
        '<section class="sec lead"><p class="label">{}</p><p class="say">{}</p>'
        '<p class="body">{}</p><p class="body">{}</p></section>\n'
    ).format(html.escape(LEAD_HEADING), html.escape(LEAD_PARAS[0]), html.escape(LEAD_PARAS[1]),
             html.escape(LEAD_PARAS[2]))
    assert page.count(block) == 1 and page.replace(block, "") == without
    today = page.index('<section class="today sec first">')
    lead = page.index(block)
    who = page.index('<p class="label">Fake who</p>')
    assert today < lead < who


@pytest.mark.parametrize("more", [
    {},
    {"lead_heading": LEAD_HEADING},
    {"lead": LEAD_PARAS},
    {"lead_heading": "", "lead": LEAD_PARAS},
    {"lead_heading": LEAD_HEADING, "lead": []},
    {"lead_heading": LEAD_HEADING, "lead": "Fake."},
    {"lead_heading": 7, "lead": LEAD_PARAS},
])
def test_without_both_lead_keys_the_page_is_byte_for_byte_as_before(more):
    assert investors.page_html(_words(**more), False, None) == investors.page_html(_words(), False, None)
    assert investors.page_html(_words(**more), True, None) == investors.page_html(_words(), True, None)


def test_lead_keys_are_optional_and_an_old_page_json_still_loads(monkeypatch, tmp_path):
    assert "lead_heading" not in investors.PAGE_KEYS and "lead" not in investors.PAGE_KEYS
    assert "lead" not in investors.PAGE_LISTS
    monkeypatch.setenv(investors.PRIVATE_DIR_SETTING, str(tmp_path))
    for words in (_words(), _words(today_direction=MADE_UP),
                  _words(lead_heading=LEAD_HEADING, lead=LEAD_PARAS)):
        (tmp_path / "page.json").write_text(json.dumps(words), encoding="utf-8")
        investors.clear_cache()
        assert investors.page_words() == words
    investors.clear_cache()


def test_placeholder_words_only_no_private_figure_in_this_file():
    src = pathlib.Path(__file__).read_text(encoding="utf-8")
    assert "Fake lead heading" in src and "42 made-up words" in src
    assert "today_direction" in src


# ---- the browser ---------------------------------------------------------------------------------------------------

BROWSER = r"""
const {chromium} = require("playwright");
const GATE = require("fs").readFileSync(process.argv[1], "utf8");
(async () => {
  const browser = await chromium.launch(), out = {};
  for (const w of [390, 1440]) {
    const page = await browser.newPage({viewport: {width: w, height: 900}});
    await page.route("**/*", r => r.request().url() === "https://moonlightclues.test/investors"
      ? r.fulfill({contentType: "text/html; charset=utf-8", body: GATE}) : r.abort());
    await page.goto("https://moonlightclues.test/investors", {waitUntil: "domcontentloaded"});
    out[w] = await page.evaluate(() => {
      const cells = {};
      document.querySelectorAll(".rows .cell").forEach(e => { const r = e.getBoundingClientRect();
        cells[e.classList[e.classList.length - 1]] = {l: r.left, r: r.right, t: r.top, b: r.bottom}; });
      const boxes = [...document.querySelectorAll(".c-leads .lead-box")].map(e => {
        const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
        return {l: r.left, r: r.right, t: r.top, b: r.bottom, w: r.width, fill: s.backgroundColor,
                border: s.borderTopColor, word: getComputedStyle(e.querySelector("b")).color};
      });
      const arrows = [...document.querySelectorAll(".c-leads .lead-arrow")].map(e => {
        const s = getComputedStyle(e);
        return {left: s.borderLeftColor, top: s.borderTopColor, leftW: s.borderLeftWidth, topW: s.borderTopWidth};
      });
      const leads = document.querySelector(".c-leads .leads").getBoundingClientRect();
      const note = document.querySelector(".c-leads .small").getBoundingClientRect();
      return {cells, boxes, arrows, leads: {l: leads.left, r: leads.right, t: leads.top, b: leads.bottom},
              note: {t: note.top, b: note.bottom},
              docWidth: document.documentElement.scrollWidth, scriptsOff: true};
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
    file = tmp_path_factory.mktemp("inv6") / "gate.html"
    file.write_text(investors.gate_html(), encoding="utf-8")
    run = subprocess.run([node, "-e", BROWSER, str(file)], capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


@pytest.mark.parametrize("width", ["390", "1440"])
def test_browser_leads_boxes_and_the_last_is_gold(gate, width):
    m = gate[width]
    assert m["docWidth"] == int(width)
    cells = m["cells"]
    assert list(cells) == CELLS
    assert cells["c-leads"]["t"] >= cells["c-direction"]["b"] - 1
    assert cells["c-readers"]["t"] >= cells["c-leads"]["b"] - 1
    boxes = m["boxes"]
    assert len(boxes) == 5 and len(m["arrows"]) == 4
    for box in boxes[:4]:
        assert box["fill"] != "rgba(0, 0, 0, 0)"
    assert boxes[4]["fill"] in ("rgba(0, 0, 0, 0)", "transparent")
    assert boxes[4]["border"] in ("rgb(245, 185, 66)", "#F5B942")
    assert boxes[4]["word"] in ("rgb(245, 185, 66)", "#F5B942")
    assert m["note"]["t"] >= m["leads"]["b"] - 1


def test_browser_phone_leads_boxes_stack(gate):
    boxes = gate["390"]["boxes"]
    tops = [b["t"] for b in boxes]
    assert tops == sorted(tops) and all(boxes[i]["b"] <= boxes[i + 1]["t"] + 1 for i in range(4))
    for arrow in gate["390"]["arrows"]:
        assert float(arrow["topW"].replace("px", "")) > float(arrow["leftW"].replace("px", ""))


@pytest.mark.parametrize("width", ["1440"])
def test_browser_desktop_leads_is_a_full_row_after_direction(gate, width):
    m = gate[width]
    c = m["cells"]
    leads = c["c-leads"]
    assert abs(leads["l"] - c["c-catalog"]["l"]) < 1 and abs(leads["r"] - c["c-record"]["r"]) < 1
    assert abs(leads["t"] - c["c-direction"]["b"]) < 1
    assert abs(c["c-readers"]["t"] - leads["b"]) < 1
    boxes = m["boxes"]
    assert abs(m["leads"]["l"] - leads["l"]) < 2 and abs(m["leads"]["r"] - leads["r"]) < 2
    widths = [b["w"] for b in boxes]
    assert max(widths) - min(widths) < 2
    tops = [b["t"] for b in boxes]
    assert max(tops) - min(tops) < 2
    lefts = [b["l"] for b in boxes]
    assert lefts == sorted(lefts) and all(boxes[i]["r"] <= boxes[i + 1]["l"] + 1 for i in range(4))
    for arrow in m["arrows"]:
        assert float(arrow["leftW"].replace("px", "")) > float(arrow["topW"].replace("px", ""))
