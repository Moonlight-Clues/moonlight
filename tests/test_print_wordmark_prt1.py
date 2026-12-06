"""Ticket PRT1. The disease print sheet starts with the site's wordmark and tagline.

EXAMPLE (each line below is a test; saved files only, no network):
- The sheet (#register in web/index.html) holds the header's own wordmark and tagline, at the top of the
  sheet, above the disease name. They are the header's own markup: the sheet's source types no word of them
  (the script copies them when the sheet is drawn, as it copies the safety line).
- It shows on screen in the sheet view, and on paper on the first page only (the sheet's repeating parts are
  the foot line only, so the wordmark cannot come back on page two).
- Nothing else on the sheet changes: the safety box, the table, the foot line and "Back to results" stay;
  "Back to results" still does not print.
- Nothing overflows the sheet view at 320 and 390 px.

How these tests work: as tests/test_print_page.py does. The page and the answer to /api/clues for type 2
diabetes (a sheet of several pages) are handed to a real browser; every other request is stopped.
"""

import json
import pathlib
import shutil
import subprocess

import pytest

import test_print_page as tp

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE_FILE = ROOT / "web" / "index.html"

BROWSER_SCRIPT = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[1], "utf-8");
const ANSWER = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const PDF = process.argv[3];
const SITE = "http://moonlight.test";

function readSheet() {
  const words = el => (el ? el.textContent.replace(/\s+/g, " ").trim() : null);
  const header = document.querySelector(".site-header");
  const sheet = document.getElementById("register");
  const cell = sheet.querySelector(".register-sheet > tbody > tr > td");
  const box = el => { const r = el.getBoundingClientRect(); return {left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width}; };
  const mark = sheet.querySelector(".wordmark"), tag = sheet.querySelector(".tagline"), h1 = sheet.querySelector("h1");
  const back = document.getElementById("register-back");
  return {
    headerMark: words(header.querySelector(".wordmark")), headerTag: words(header.querySelector(".tagline")),
    headerHref: header.querySelector(".wordmark").getAttribute("href"),
    mark: words(mark), tag: words(tag), href: mark && mark.getAttribute("href"),
    markBox: mark && box(mark), tagBox: tag && box(tag), h1Box: box(h1), h1: words(h1),
    firstInCell: mark ? cell.firstElementChild.contains(mark) : false,
    inFoot: !!sheet.querySelector("tfoot .wordmark, thead .wordmark"),
    count: sheet.querySelectorAll(".wordmark").length,
    sheetSource: document.documentElement.outerHTML.length,
    hasSafety: !!sheet.querySelector(".register-safety"), hasTable: !!sheet.querySelector("#register-clues"),
    foot: words(sheet.querySelector(".register-foot")), backScreen: getComputedStyle(back.parentElement).display,
    scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth,
    sheetScroll: sheet.scrollWidth, sheetClient: sheet.clientWidth,
  };
}

(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const width of [320, 390]) {
    const context = await browser.newContext({ viewport: { width, height: 844 } });
    const page = await context.newPage();
    await page.addInitScript(() => { window.print = () => {}; });
    await context.route("**/*", route => {
      const url = route.request().url();
      if (url === SITE + "/" || url.startsWith(SITE + "/?"))
        return route.fulfill({ contentType: "text/html; charset=utf-8", body: PAGE });
      if (url.startsWith(SITE + "/api/clues?"))
        return route.fulfill({ contentType: "application/json", body: JSON.stringify(ANSWER) });
      return route.abort();
    });
    await page.goto(SITE + "/?disease=" + ANSWER.disease.id);
    await page.waitForSelector("#found", { state: "visible" });
    const source = await page.evaluate(() => document.getElementById("register").outerHTML);
    await page.click("#print-page");
    await page.waitForTimeout(200);
    const screen = await page.evaluate(readSheet);
    screen.sourceBeforeDrawing = source;
    if (width === 390) {
      await page.emulateMedia({ media: "print" });
      screen.printBack = await page.evaluate(() => getComputedStyle(document.getElementById("register-back").parentElement).display);
      await page.pdf({ path: PDF, format: "A4", margin: { top: "10mm", bottom: "10mm", left: "10mm", right: "10mm" } });
    }
    out[width] = screen;
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(problem => { console.error(problem); process.exit(1); });
"""


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    if not shutil.which("pdftotext"):
        pytest.skip("needs pdftotext to read the printed pages")
    folder = tmp_path_factory.mktemp("prt1")
    answer_file, pdf = folder / "answer.json", folder / "sheet.pdf"
    answer_file.write_text(json.dumps(tp.answers_from_saved_files()["t2d"]), encoding="utf-8")
    run = subprocess.run([node, "-e", BROWSER_SCRIPT, str(PAGE_FILE), str(answer_file), str(pdf)],
                         capture_output=True, text=True, timeout=240, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    result = json.loads(run.stdout)
    result["pages"] = [subprocess.run(["pdftotext", "-f", str(n), "-l", str(n), "-raw", str(pdf), "-"],
                                      capture_output=True, text=True, check=True).stdout
                       for n in range(1, 40) if _has_page(pdf, n)]
    return result


def _has_page(pdf, n):
    run = subprocess.run(["pdftotext", "-f", str(n), "-l", str(n), str(pdf), "-"], capture_output=True, text=True)
    return run.returncode == 0


def test_the_sheet_has_the_headers_own_wordmark_and_tagline(seen):
    sheet = seen["390"]
    assert sheet["mark"] and sheet["mark"] == sheet["headerMark"]
    assert sheet["tag"] and sheet["tag"] == sheet["headerTag"]
    assert sheet["href"] == sheet["headerHref"]
    assert sheet["count"] == 1


def test_it_is_at_the_top_of_the_sheet_above_the_disease_name(seen):
    sheet = seen["390"]
    assert sheet["firstInCell"]
    assert sheet["markBox"]["bottom"] <= sheet["tagBox"]["top"] + 1
    assert sheet["tagBox"]["bottom"] <= sheet["h1Box"]["top"] + 1
    assert not sheet["inFoot"]  # not in a part that repeats on every page


def test_the_sheets_source_types_no_word_of_it(seen):
    source = seen["390"]["sourceBeforeDrawing"]
    assert "Moonlight" not in source.replace("moonlightclues.com", "")
    assert "open-source explorer" not in source


def test_the_rest_of_the_sheet_is_as_it_was(seen):
    sheet = seen["390"]
    assert sheet["hasSafety"] and sheet["hasTable"]
    assert sheet["foot"].startswith("moonlightclues.com")
    assert sheet["backScreen"] != "none"      # on screen the button is there
    assert seen["390"]["printBack"] == "none"  # on paper it still is not


@pytest.mark.parametrize("width", ["320", "390"])
def test_nothing_overflows_the_sheet_view(seen, width):
    sheet = seen[width]
    assert sheet["scrollWidth"] <= sheet["innerWidth"]
    assert sheet["sheetScroll"] <= sheet["sheetClient"]
    assert sheet["markBox"]["right"] <= sheet["innerWidth"] and sheet["tagBox"]["right"] <= sheet["innerWidth"]
    assert sheet["markBox"]["left"] >= 0


def test_on_paper_it_is_on_the_first_page_only_above_the_disease_name(seen):
    pages = seen["pages"]
    assert len(pages) >= 2, "the type 2 diabetes sheet should run over more than one page"
    first = pages[0]
    assert "Moonlight" in first and sheet_tag(seen) in first.replace("\n", " ")
    assert first.index("Moonlight") < first.index(seen["390"]["h1"])
    for later in pages[1:]:
        assert "Moonlight\n" not in later and sheet_tag(seen) not in later.replace("\n", " ")


def sheet_tag(seen):
    return seen["390"]["tag"]
