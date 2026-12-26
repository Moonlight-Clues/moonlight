"""Ticket FTR3 (23 Dec 2026). The footer's links end in "Dataset" alone, and the /investors gate has a Research section.

Shreshth: "Change the footer to only Dataset and have our latest V2.0 dataset hyperlinked. Then in the investor page, we
can have a section titled Research and link both our papers."

A. No page's footer has a Paper link; each has one Dataset link, to the V2.0 dataset's DOI. /api/version follows it.
B. The gate (public): label "Research" and two links, after the catalog and before the record. One order at every width:
   catalog, research, record, readers, film. On a desktop, research sits under the catalog, beside the stills.
The browser test opens the gate at 320, 390, 899, 900 and 1280. No network.
"""
import html
import json
import pathlib
import re
import shutil
import subprocess

import pytest

import test_home3 as home3  # its tiny site, drawn by the real app
import test_home4 as home4
from test_home4 import built, site  # noqa: F401  (fixtures)

from moonlight import api, investors, site_chrome, version

pytestmark = home4.pytestmark
ROOT = pathlib.Path(__file__).resolve().parent.parent
DATASET = "https://doi.org/10.5281/zenodo.25391311"
LABEL = "Research"
CHECKED = ("We checked 4,631 of Moonlight’s “Approved” cards against official medicine labels.",
           "https://doi.org/10.5281/zenodo.24549100")
RETRACED = ("We retraced a 2006 treatment for a rare diabetes in babies through public data.",
            "https://doi.org/10.5281/zenodo.25537562")
CELLS = ["c-catalog", "c-research", "c-record", "c-stills", "c-direction", "c-readers", "c-engineering", "c-filmhead",
         "c-film"]  # c-direction: ticket INV5


# ---- A. the footer -------------------------------------------------------------------------------------------------

def test_five_kinds_of_page_have_one_dataset_link_and_no_paper_link(site):  # noqa: F811
    client = site(science=True, medicines=True)
    disease = "/disease/" + api._pages.slug_of("MONDO_0004979")
    medicine = re.search(r'href="(/medicine/[^"]+)"', home3._home(client.get("/").text)).group(1)
    for address in ("/", disease, medicine, "/protein/erbb2", "/diseases"):
        got = client.get(address)
        assert got.status_code == 200, address
        footer = got.text[got.text.index('<footer class="site-footer">'):]
        footer = footer[:footer.index("</footer>")]
        assert re.findall(r'<a [^>]*href="([^"]*)"[^>]*>Dataset</a>', footer) == [DATASET], address
        assert "Paper" not in footer and "paper" not in footer and version.PAPER_URL not in footer, address
        assert ' · <a href="/privacy">Privacy</a> · <a id="data-link"' in footer, address
    assert client.get("/api/version").json()["data_url"] == DATASET


def test_the_dataset_address_moved_and_the_paper_address_did_not():
    assert version.DATA_URL == DATASET
    assert version.PAPER_URL == CHECKED[1]
    assert investors.CATALOG_URL == "https://datasetcatalog.nlm.nih.gov/dataset?q=0003538636"  # the NLM line stays


def test_the_footers_script_and_css_know_no_paper_link():
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    assert "paper-link" not in page and "paper-data" not in page and "paper_url" not in page
    assert page.count('data.textContent = "Dataset"') == 1
    assert "Paper" not in site_chrome.footer("0123456789ab", version.PAPER_URL, "26.12")


# ---- B. the gate ---------------------------------------------------------------------------------------------------

def test_the_gate_has_research_with_both_links_in_order():
    text = investors.gate_html()
    section = re.search(r'<section class="cell c-research">.*?</section>', text, re.S).group(0)
    assert re.findall(r'<p class="label">([^<]*)</p>', section) == [LABEL]
    links = re.findall(r'<a class="catalog paper" href="([^"]*)" rel="noopener noreferrer">(.*?)</a>', section)
    assert [(html.unescape(words), href) for href, words in links] == [CHECKED, RETRACED]
    assert section.count("<a ") == 2


def test_the_gates_one_order():
    assert re.findall(r'class="cell (?:follow )?(c-[a-z]+)"', investors.gate_html()) == CELLS


def test_words_json_holds_the_three_texts_signed():
    rows = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    for name, text in (("RESEARCH_LABEL", LABEL), ("RESEARCH_CHECKED", CHECKED[0]), ("RESEARCH_RETRACED", RETRACED[0])):
        row = rows["investors." + name]
        assert row == {"key": "investors." + name, "file": "moonlight/investors.py", "text": text,
                       "signed_by": "Shreshth", "signed_on": "2026-12-23"}


BROWSER = r"""
const {chromium} = require("playwright");
const GATE = require("fs").readFileSync(process.argv[1], "utf8");
(async () => {
  const browser = await chromium.launch(), out = {};
  for (const w of [320, 390, 899, 900, 1280]) {
    const page = await browser.newPage({viewport: {width: w, height: 900}});
    await page.route("**/*", r => r.request().url() === "https://moonlightclues.test/investors"
      ? r.fulfill({contentType: "text/html; charset=utf-8", body: GATE}) : r.abort());
    await page.goto("https://moonlightclues.test/investors", {waitUntil: "domcontentloaded"});
    out[w] = await page.evaluate(() => {
      const R = e => { const r = e.getBoundingClientRect(); return {l: r.left, r: r.right, t: r.top, b: r.bottom, h: r.height}; };
      const cells = {};
      document.querySelectorAll(".rows .cell").forEach(e => { cells[e.classList[e.classList.length - 1]] = R(e); });
      return {cells, docWidth: document.documentElement.scrollWidth,
              links: [...document.querySelectorAll("a")].map(a => ({text: a.textContent, ...R(a)})),
              fields: [...document.querySelectorAll("input,button")].map(R),
              papers: [...document.querySelectorAll(".c-research a")].map(a => { const s = getComputedStyle(a), c =
                getComputedStyle(document.querySelector(".c-catalog a")); return {size: s.fontSize, same: ["color", "fontFamily",
                "fontWeight", "textDecorationLine", "textDecorationColor", "textUnderlineOffset"].every(k => s[k] === c[k])}; })};
    });
    out[w].keys = [];
    for (let i = 0; i < 40; i++) {
      await page.keyboard.press("Tab");
      const at = await page.evaluate(() => { const c = document.activeElement.closest(".cell"); return c && c.classList[c.classList.length - 1]; });
      if (at && out[w].keys[out[w].keys.length - 1] !== at) out[w].keys.push(at);
      if (at === "c-film") break;
    }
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
    file = tmp_path_factory.mktemp("ftr3") / "gate.html"
    file.write_text(investors.gate_html(), encoding="utf-8")
    run = subprocess.run([node, "-e", BROWSER, str(file)], capture_output=True, text=True, timeout=200)
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


@pytest.mark.parametrize("width", ["320", "390", "899", "900", "1280"])
def test_browser_links_are_44_px_tall_and_nothing_scrolls_sideways(gate, width):
    m = gate[width]
    assert m["docWidth"] == int(width)
    for link in m["links"]:
        assert link["h"] >= 44, link
        for field in m["fields"]:  # a tall tap area never lies over the password field or a button
            assert (link["b"] <= field["t"] or link["t"] >= field["b"] or link["r"] <= field["l"]
                    or link["l"] >= field["r"]), (link, field)
    assert m["papers"] == [{"size": "18px", "same": True}] * 2
    assert m["keys"] == ["c-catalog", "c-research", "c-stills", "c-engineering", "c-film"]  # the keyboard's order


@pytest.mark.parametrize("width", ["320", "390", "899"])
def test_browser_phone_research_is_between_the_catalog_and_the_record(gate, width):
    cells = gate[width]["cells"]
    assert list(cells) == CELLS
    tops = [c["t"] for c in cells.values()]
    assert tops == sorted(tops) and len(set(tops)) == len(tops)


@pytest.mark.parametrize("width", ["900", "1280"])
def test_browser_desktop_research_is_under_the_catalog_beside_the_stills(gate, width):
    c = gate[width]["cells"]
    assert c["c-research"]["l"] == c["c-catalog"]["l"] and c["c-research"]["t"] >= c["c-catalog"]["b"] - 1
    # Its line stops 40 px short of the first still, so the two never touch.
    assert abs(c["c-research"]["t"] - c["c-stills"]["t"]) < 1 and c["c-research"]["r"] <= c["c-stills"]["l"] - 39
    assert abs(c["c-catalog"]["t"] - c["c-record"]["t"]) < 1
    assert c["c-readers"]["t"] >= max(c["c-research"]["b"], c["c-stills"]["b"]) - 1
