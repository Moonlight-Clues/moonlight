"""Ticket ADD1. The links on /add sit tidily; /add's counting sentence is /privacy's own.
Saved files only; the browser test opens the page from a string, never the network."""

import json
import re
import shutil
import subprocess

import pytest

from moonlight import add_page, privacy_page

SCRIPT = r"""
const { chromium } = require("playwright");
const PAGE = JSON.parse(process.argv[1]);
(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const width of [390, 1440]) {
    const context = await browser.newContext({ viewport: { width, height: 900 } });
    const page = await context.newPage();
    await page.route("**/*", route => route.request().url().startsWith("data:") ? route.continue() : route.abort());
    await page.setContent(PAGE, { waitUntil: "domcontentloaded" });
    out[width] = await page.evaluate(() => {
      const box = el => el.getBoundingClientRect().height;
      const pick = sel => [...document.querySelectorAll(sel)].map(box);
      const row = name => [...document.querySelectorAll(".add-sources li")]
        .filter(li => li.querySelector("b").textContent.trim() === name).map(box);
      const bad = [...document.querySelectorAll("a")].filter(a => {
        const s = getComputedStyle(a);
        return s.display === "inline-flex" && s.minHeight === "44px";
      }).length;
      return {
        privacy: pick('a[href="/privacy"]'), cite: pick('a[href$="CITATION.cff"]'),
        mail: pick('a[href^="mailto:"]'), ct: row("ClinicalTrials.gov"), chembl: row("ChEMBL"), bad,
      };
    });
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""


@pytest.fixture(scope="module")
def seen():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    page = add_page.render(proteins_on=True)
    run = subprocess.run([node, "-e", SCRIPT, json.dumps(page)], capture_output=True, text=True, timeout=300)
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


def test_count_line_is_the_privacy_sentence():
    assert add_page.COUNT_LINE == privacy_page.AGENT_RECORDS + " " + privacy_page.AGENT_NOT_STORED
    assert add_page.COUNT_LINE == (
        "Each call an assistant makes through the MCP address is counted with one line: which tool was used, "
        "a two-letter country code, whether it worked, how long it took, and the day. "
        "When an assistant app opens a session, that is counted once, with the name the app gives itself when it "
        "is short and plain (letters, digits, dots and dashes), a two-letter country code and the day. "  # COUNT2
        "We never record the words asked, your address or any account.")
    assert add_page.COUNT_LINE.replace("'", "&#x27;") in add_page.render() or add_page.COUNT_LINE in add_page.render()


def test_only_the_three_link_lines_get_the_add_link_class():
    page = add_page.render()
    assert len(re.findall(r'<p class="add-link">', page)) == 3
    for href in ('/privacy', 'CITATION.cff', 'mailto:'):
        assert re.search(r'<p class="add-link"><a href="[^"]*' + re.escape(href), page)


@pytest.mark.parametrize("width", ["390", "1440"])
@pytest.mark.parametrize("key", ["privacy", "cite", "mail"])
def test_each_lone_link_box_is_at_least_44px_tall(seen, width, key):
    heights = seen[width][key]
    assert heights, key
    assert all(h >= 44 for h in heights), heights


@pytest.mark.parametrize("width", ["390", "1440"])
def test_clinicaltrials_row_is_no_taller_than_chembl_plus_2px(seen, width):
    ct, chembl = seen[width]["ct"], seen[width]["chembl"]
    assert ct and chembl
    assert ct[0] <= chembl[0] + 2


@pytest.mark.parametrize("width", ["390", "1440"])
def test_no_link_is_an_inline_flex_44px_box(seen, width):
    assert seen[width]["bad"] == 0


def test_style_has_no_inline_flex_link_rule():
    css = add_page.render()
    assert not re.search(r"\.add-(?:block|sources small) a\{[^}]*inline-flex", css)
