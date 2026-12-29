"""Ticket INV7 (29 Dec 2026). Words-only change on the public /investors gate.

Five strings change: the cover, the protein caption (live and still), the Direction Map rest line,
the Leads label, and the Direction box text. PROTEIN_CREDIT, the Readers, Engineering and Research
blocks, every other number, the layout and the colours stay as they are. Nothing behind the password
changes. Tests use placeholder words only. No network.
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
SIGNED = {"signed_by": "Shreshth", "signed_on": "2026-12-29"}

COVER = "New uses for existing medicines, found at speed in the world\u2019s medical data."
PROTEIN_LINE = ("ERBB2 (HER2), a receptor tyrosine kinase. Turn it. "
                "Gold marks Asp845, the catalytic residue of its kinase domain.")
PROTEIN_LINE_STILL = ("ERBB2 (HER2), a receptor tyrosine kinase. "
                      "Gold marks Asp845, the catalytic residue of its kinase domain.")
DIRECTION_REST = "pairs of gene and disease in the Moonlight Direction Map. 11,861 carry a direction."
LEADS_LABEL = "Rapid prototyping for new therapies"
DIRECTION_STEP = "Impact on protein (up or down)"
CREDIT = ("Shape from AlphaFold DB, EMBL-EBI. CC BY 4.0. Picture drawn by Moonlight. "
          "Active site from UniProt.")
STEPS = (
    ("Genes", "Which genes are involved?"),
    ("Direction", DIRECTION_STEP),
    ("Medicines", "Which ones push that way?"),
    ("Trials", "Has it been tried in people?"),
    ("Worth testing?", "What we are building."),
)


def _said(markup):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def _section(text, name):
    return re.search(r'<section class="cell {}">.*?</section>\n'.format(name), text, re.S).group(0)


def test_the_five_gate_strings_are_the_tickets_words_exactly():
    assert investors.GATE_COVER == COVER
    assert "\u2019" in investors.GATE_COVER and "'" not in investors.GATE_COVER
    assert investors.PROTEIN_LINE == PROTEIN_LINE
    assert investors.PROTEIN_LINE_STILL == PROTEIN_LINE_STILL
    assert "Turn it." in investors.PROTEIN_LINE
    assert "Turn it." not in investors.PROTEIN_LINE_STILL
    assert investors.DIRECTION_REST == DIRECTION_REST
    assert investors.LEADS_LABEL == LEADS_LABEL
    assert investors.LEADS_STEPS == STEPS
    assert investors.PROTEIN_CREDIT == CREDIT
    assert investors.DIRECTION_BIG == "28,998"
    assert investors.READERS_BIG == "1,187,793"
    assert investors.ENGINEERING_TESTS == "12,100 automated tests pass before any change is merged."
    assert investors.RESEARCH_CHECKED.startswith("We checked 4,631 of Moonlight")


def test_the_gate_renders_the_new_words_and_keeps_the_credit():
    text = investors.gate_html()
    cover = re.search(r'<section class="cover"><p>(.*?)</p></section>', text, re.S).group(1)
    assert html.unescape(cover) == COVER
    hero = text[text.index('<div class="hero"'):text.index('<section class="door"')]
    assert html.escape(PROTEIN_LINE) in hero
    assert html.escape(PROTEIN_LINE_STILL) in hero
    assert html.escape(CREDIT) in text
    direction = _section(text, "c-direction")
    assert DIRECTION_REST in html.unescape(direction)
    assert "28,998" in direction
    leads = _section(text, "c-leads")
    assert re.findall(r'<p class="label">([^<]*)</p>', leads) == [LEADS_LABEL]
    boxes = re.findall(r'<div class="lead-box(?: last)?"><b>(.*?)</b><span>(.*?)</span></div>', leads)
    assert [(html.unescape(a), html.unescape(b)) for a, b in boxes] == list(STEPS)
    assert "Up or down?" not in leads
    readers = _said(_section(text, "c-readers"))
    engineering = _said(_section(text, "c-engineering"))
    research = _said(_section(text, "c-research"))
    assert investors.READERS_REST in readers and investors.READERS_SMALL in readers
    assert investors.ENGINEERING_RUST in engineering and investors.ENGINEERING_OT in engineering
    assert investors.RESEARCH_CHECKED in research


def test_words_json_holds_the_five_changed_texts_signed():
    rows = {r["key"]: r for r in json.loads(WORDS.read_text(encoding="utf-8"))}
    expected = {
        "investors.GATE_COVER": COVER,
        "investors.PROTEIN_LINE": PROTEIN_LINE,
        "investors.PROTEIN_LINE_STILL": PROTEIN_LINE_STILL,
        "investors.DIRECTION_REST": DIRECTION_REST,
        "investors.LEADS_LABEL": LEADS_LABEL,
        "investors.LEADS_STEPS/1/1": DIRECTION_STEP,
    }
    for key, text in expected.items():
        assert rows[key] == {"key": key, "file": "moonlight/investors.py", "text": text, **SIGNED}
    assert rows["investors.PROTEIN_CREDIT"]["text"] == CREDIT


BROWSER = r"""
const {chromium} = require("playwright");
const GATE = require("fs").readFileSync(process.argv[1], "utf8");
(async () => {
  const browser = await chromium.launch(), out = {};
  for (const w of [390, 900]) {
    const page = await browser.newPage({viewport: {width: w, height: 900}});
    const errors = [];
    page.on("pageerror", e => errors.push(String(e)));
    await page.route("**/*", r => r.request().url() === "https://moonlightclues.test/investors"
      ? r.fulfill({contentType: "text/html; charset=utf-8", body: GATE}) : r.abort());
    await page.goto("https://moonlightclues.test/investors", {waitUntil: "domcontentloaded"});
    out[w] = await page.evaluate(() => {
      const boxes = [...document.querySelectorAll(".c-leads .lead-box")].map(e => {
        const r = e.getBoundingClientRect();
        return {l: r.left, r: r.right, t: r.top, b: r.bottom, w: r.width,
                text: e.innerText};
      });
      const leads = document.querySelector(".c-leads .leads").getBoundingClientRect();
      return {boxes, leads: {l: leads.left, r: leads.right, t: leads.top, b: leads.bottom},
              docWidth: document.documentElement.scrollWidth};
    });
    out[w].errors = errors;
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
    file = tmp_path_factory.mktemp("inv7") / "gate.html"
    file.write_text(investors.gate_html(), encoding="utf-8")
    run = subprocess.run([node, "-e", BROWSER, str(file)], capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


def test_browser_leads_one_row_from_900_and_stacked_on_a_phone(gate):
    phone = gate["390"]
    desk = gate["900"]
    assert phone["errors"] == [] and desk["errors"] == []
    assert phone["docWidth"] == 390 and desk["docWidth"] == 900
    assert len(phone["boxes"]) == 5 and len(desk["boxes"]) == 5
    assert any(DIRECTION_STEP in b["text"] for b in phone["boxes"])
    assert any(DIRECTION_STEP in b["text"] for b in desk["boxes"])
    tops = [b["t"] for b in phone["boxes"]]
    assert tops == sorted(tops) and all(phone["boxes"][i]["b"] <= phone["boxes"][i + 1]["t"] + 1 for i in range(4))
    desk_tops = [b["t"] for b in desk["boxes"]]
    assert max(desk_tops) - min(desk_tops) < 2
    lefts = [b["l"] for b in desk["boxes"]]
    assert lefts == sorted(lefts) and all(desk["boxes"][i]["r"] <= desk["boxes"][i + 1]["l"] + 1 for i in range(4))
    widths = [b["w"] for b in desk["boxes"]]
    assert max(widths) - min(widths) < 2
