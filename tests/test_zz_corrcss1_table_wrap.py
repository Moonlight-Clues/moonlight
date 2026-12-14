"""Ticket CORRCSS1. /corrections table: Correction and Source columns must not break inside a word.

At 1440 and 390 px wide, every Correction cell is at most two lines tall, every Source cell is
one line, and the page has no sideways scroll. Desktop-only column widths (min-width 701px).
At 390 px, cell sizes match main's phone layout. CSS only in corrections_page.py. No network.
"""

import json
import re
import shutil
import subprocess

import pytest

from moonlight import corrections_page

_STYLE = corrections_page._STYLE  # pinned layout rules, not the page words


def _main_style():
    """The live sheet with CORRCSS1's desktop block removed (main's table CSS only)."""
    start = _STYLE.index("@media(min-width:701px)")
    end = _STYLE.index("@media(max-width:700px)")
    return _STYLE[:start] + _STYLE[end:]


def test_the_correction_and_source_columns_are_not_anywhere():
    desk = re.search(r"@media\(min-width:701px\)\{(.*)\}\n@media\(max-width:700px\)", _STYLE, re.S).group(1)
    assert "overflow-wrap:anywhere" not in desk.split("td.ident")[0].split("td.source")[0]
    assert re.search(r"td\.ident\{[^}]*overflow-wrap:normal", desk)
    assert re.search(r"td\.source\{[^}]*white-space:nowrap", desk)
    assert re.search(r"td\.disease\{[^}]*overflow-wrap:break-word", desk)


SCRIPT = r"""
const { chromium } = require("playwright");
const fs = require("fs");
(async () => {
  const prHtml = fs.readFileSync(process.argv[1], "utf8");
  const mainHtml = fs.readFileSync(process.argv[2], "utf8");
  const out = {};
  const browser = await chromium.launch();
  const lineOf = el => {
    const s = getComputedStyle(el);
    const lh = parseFloat(s.lineHeight);
    const line = lh && !Number.isNaN(lh) ? lh : parseFloat(s.fontSize) * 1.55;
    return el.getBoundingClientRect().height / line;
  };
  const noMidWordBreak = td => {
    const st = getComputedStyle(td);
    if (st.overflowWrap === "anywhere" || st.wordBreak === "break-all") return false;
    const walker = document.createTreeWalker(td, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      const t = node.textContent;
      const re = /\S+/g;
      let m;
      while ((m = re.exec(t))) {
        const len = m[0].length;
        if (len < 2) continue;
        const r = document.createRange();
        r.setStart(node, m.index);
        r.setEnd(node, m.index + len);
        const tops = new Set([...r.getClientRects()].map(x => Math.round(x.top)));
        if (tops.size > 1) return false;
      }
    }
    return true;
  };
  const cellSizes = () => [...document.querySelectorAll("tr.row")].map(tr =>
    [...tr.querySelectorAll("td")].map(td => ({
      w: Math.round(td.getBoundingClientRect().width),
      h: Math.round(td.getBoundingClientRect().height),
    })));
  for (const width of [1440, 390]) {
    const measure = async (html) => {
      const page = await browser.newPage({ viewport: { width, height: 900 } });
      await page.route("**/*", route => route.abort());
      await page.setContent(html, { waitUntil: "load" });
      return page.evaluate(({ width }) => {
        const lineOf = el => {
          const s = getComputedStyle(el);
          const lh = parseFloat(s.lineHeight);
          const line = lh && !Number.isNaN(lh) ? lh : parseFloat(s.fontSize) * 1.55;
          return el.getBoundingClientRect().height / line;
        };
        const noMidWordBreak = td => {
          const st = getComputedStyle(td);
          if (st.overflowWrap === "anywhere" || st.wordBreak === "break-all") return false;
          const cellW = td.clientWidth - parseFloat(st.paddingLeft) - parseFloat(st.paddingRight);
          const probe = document.createElement("span");
          probe.style.cssText = "position:absolute;left:-9999px;visibility:hidden;white-space:nowrap";
          probe.style.font = st.font;
          td.appendChild(probe);
          const walker = document.createTreeWalker(td, NodeFilter.SHOW_TEXT);
          let node;
          while ((node = walker.nextNode())) {
            const t = node.textContent;
            const re = /\S+/g;
            let m;
            while ((m = re.exec(t))) {
              const word = m[0];
              if (word.length < 4 || /[^A-Za-z0-9]/.test(word)) continue;
              probe.textContent = word;
              const wordW = probe.getBoundingClientRect().width;
              const r = document.createRange();
              r.setStart(node, m.index);
              r.setEnd(node, m.index + word.length);
              const tops = new Set([...r.getClientRects()].map(x => Math.round(x.top)));
              if (tops.size > 1 && wordW <= cellW + 1) return false;
            }
          }
          td.removeChild(probe);
          return true;
        };
        const cellSizes = () => [...document.querySelectorAll("tr.row")].map(tr =>
          [...tr.querySelectorAll("td")].map(td => ({
            w: Math.round(td.getBoundingClientRect().width),
            h: Math.round(td.getBoundingClientRect().height),
          })));
        const ident = [...document.querySelectorAll("td.ident")].filter(td => td.querySelector(".cid"));
        const source = [...document.querySelectorAll("td.source a")];
        const nameCells = [...document.querySelectorAll("td.disease, td.medicine")];
        const multiWord = nameCells.filter(td => /\s/.test(td.textContent));
        const doc = document.documentElement;
        return {
          identLines: ident.map(td => [...td.querySelectorAll(".cid, .from")].reduce((s, el) => s + lineOf(el), 0)),
          sourceLines: source.map(a => lineOf(a)),
          nameLines: nameCells.map(lineOf),
          nameStyles: nameCells.slice(0, 5).map(td => ({
            overflowWrap: getComputedStyle(td).overflowWrap,
            wordBreak: getComputedStyle(td).wordBreak,
          })),
          nameMidWordOk: multiWord.map(noMidWordBreak),
          scrollWidth: doc.scrollWidth,
          clientWidth: doc.clientWidth,
          identStyles: ident.slice(0, 3).map(td => getComputedStyle(td).overflowWrap),
          sourceStyles: source.slice(0, 3).map(a => ({
            overflowWrap: getComputedStyle(a.closest("td.source")).overflowWrap,
            whiteSpace: getComputedStyle(a.closest("td.source")).whiteSpace,
          })),
          cells: cellSizes(),
          cellScrollOk: [...document.querySelectorAll("tr.row td")].every(
            td => td.scrollWidth <= td.clientWidth + 1),
          rowOverlap: [...document.querySelectorAll("tr.row")].map(tr => {
            const boxes = [...tr.querySelectorAll("td")].map(td => td.getBoundingClientRect());
            for (let i = 0; i < boxes.length - 1; i++) {
              if (boxes[i].right > boxes[i + 1].left + 0.5) return true;
            }
            return false;
          }),
          width,
        };
      }, { width });
    };
    const pr = await measure(prHtml);
    const main = await measure(mainHtml);
    out[width] = { pr, main };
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
    body = corrections_page.page_html()
    pr_path = tmp_path / "corrections_pr.html"
    main_path = tmp_path / "corrections_main.html"
    pr_path.write_text(body, encoding="utf-8")
    main_path.write_text(body.replace(corrections_page._STYLE, _main_style()), encoding="utf-8")
    run = subprocess.run([_node(), "-e", SCRIPT, str(pr_path), str(main_path)], capture_output=True, text=True,
                         timeout=180)
    assert run.returncode == 0, run.stderr[-4000:]
    return json.loads(run.stdout)


@pytest.mark.parametrize("width", [1440, 390])
def test_correction_cells_are_at_most_two_lines_and_source_one_line(tmp_path, width):
    seen = _measure(tmp_path)[str(width)]["pr"]
    assert seen["identLines"], "expected at least one Correction cell with an id"
    assert all(lines <= 2.05 for lines in seen["identLines"]), max(seen["identLines"])
    assert all(lines <= 1.05 for lines in seen["sourceLines"]), max(seen["sourceLines"])
    if width == 1440:
        assert all(w != "anywhere" for w in seen["identStyles"])
        for s in seen["sourceStyles"]:
            assert s["overflowWrap"] != "anywhere"
            assert s["whiteSpace"] == "nowrap"


@pytest.mark.parametrize("width", [1440, 390])
def test_no_sideways_scroll(tmp_path, width):
    seen = _measure(tmp_path)[str(width)]["pr"]
    assert seen["scrollWidth"] == seen["clientWidth"] == width


def test_at_1440_disease_and_medicine_cells_do_not_break_inside_words(tmp_path):
    seen = _measure(tmp_path)["1440"]["pr"]
    for st in seen["nameStyles"]:
        assert st["overflowWrap"] in ("break-word", "normal")
        assert st["wordBreak"] in ("normal", "")
    assert seen["nameMidWordOk"], "expected multi-word Disease/Medicine cells"
    assert all(seen["nameMidWordOk"])
    assert max(seen["nameLines"]) <= 7.05, max(seen["nameLines"])


def test_at_1440_every_cell_holds_its_content_and_cells_do_not_overlap(tmp_path):
    seen = _measure(tmp_path)["1440"]["pr"]
    assert seen["cellScrollOk"]
    assert not any(seen["rowOverlap"]), seen["rowOverlap"].count(True)


def test_at_390_phone_cell_sizes_match_main(tmp_path):
    pair = _measure(tmp_path)["390"]
    assert pair["pr"]["cells"] == pair["main"]["cells"]
    assert len(pair["pr"]["cells"]) > 10