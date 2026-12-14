"""Ticket CORRCSS1. /corrections table: Correction and Source columns must not break inside a word.

At 1440 and 390 px wide, every Correction cell is at most two lines tall, every Source cell is
one line, and the page has no sideways scroll. CSS only in corrections_page.py. No network.
"""

import json
import re
import shutil
import subprocess

import pytest

from moonlight import corrections_page

_STYLE = corrections_page._STYLE  # pinned layout rules, not the page words


def test_the_correction_and_source_columns_are_not_anywhere():
    assert "overflow-wrap:anywhere" not in _STYLE.split("td.ident")[0].split("td.source")[0]
    assert re.search(r"td\.ident\{[^}]*overflow-wrap:normal", _STYLE)
    assert re.search(r"td\.source\{[^}]*white-space:nowrap", _STYLE)


SCRIPT = r"""
const { chromium } = require("playwright");
const fs = require("fs");
(async () => {
  const html = fs.readFileSync(process.argv[1], "utf8");
  const out = {};
  const browser = await chromium.launch();
  for (const width of [1440, 390]) {
    const page = await browser.newPage({ viewport: { width, height: 900 } });
    await page.route("**/*", route => route.abort());
    await page.setContent(html, { waitUntil: "load" });
    out[width] = await page.evaluate(() => {
      const lineOf = el => {
        const s = getComputedStyle(el);
        const lh = parseFloat(s.lineHeight);
        const line = lh && !Number.isNaN(lh) ? lh : parseFloat(s.fontSize) * 1.55;
        return el.getBoundingClientRect().height / line;
      };
      const ident = [...document.querySelectorAll("td.ident")].filter(td => td.querySelector(".cid"));
      const source = [...document.querySelectorAll("td.source a")];
      const doc = document.documentElement;
      return {
        identLines: ident.map(td => {
          const parts = [...td.querySelectorAll(".cid, .from")];
          return parts.reduce((sum, el) => sum + lineOf(el), 0);
        }),
        sourceLines: source.map(a => lineOf(a)),
        scrollWidth: doc.scrollWidth,
        clientWidth: doc.clientWidth,
        identStyles: ident.slice(0, 3).map(td => getComputedStyle(td).overflowWrap),
        sourceStyles: source.slice(0, 3).map(a => ({
          overflowWrap: getComputedStyle(a.closest("td.source")).overflowWrap,
          whiteSpace: getComputedStyle(a.closest("td.source")).whiteSpace,
        })),
      };
    });
    await page.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""


def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


def _measure(tmp_path):
    path = tmp_path / "corrections.html"
    path.write_text(corrections_page.page_html(), encoding="utf-8")
    run = subprocess.run([_node(), "-e", SCRIPT, str(path)], capture_output=True, text=True, timeout=180)
    assert run.returncode == 0, run.stderr[-4000:]
    return json.loads(run.stdout)


@pytest.mark.parametrize("width", [1440, 390])
def test_correction_cells_are_at_most_two_lines_and_source_one_line(tmp_path, width):
    seen = _measure(tmp_path)[str(width)]
    assert seen["identLines"], "expected at least one Correction cell with an id"
    assert all(lines <= 2.05 for lines in seen["identLines"]), max(seen["identLines"])
    assert all(lines <= 1.05 for lines in seen["sourceLines"]), max(seen["sourceLines"])
    assert all(w != "anywhere" for w in seen["identStyles"])
    for s in seen["sourceStyles"]:
        assert s["overflowWrap"] != "anywhere"
        assert s["whiteSpace"] == "nowrap"


@pytest.mark.parametrize("width", [1440, 390])
def test_no_sideways_scroll(tmp_path, width):
    seen = _measure(tmp_path)[str(width)]
    assert seen["scrollWidth"] == seen["clientWidth"] == width