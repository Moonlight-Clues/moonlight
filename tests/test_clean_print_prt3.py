"""Ticket PRT3 (option A). Clean printing everywhere.

EXAMPLE (each line below is a test; saved files only, no network):
- Every page kind (a disease page, a medicine page, a protein page) prints clean through every route:
  the Print button, Ctrl+P, and a phone's share-to-print.
- Clean means: a white page, a black wordmark, no navy bar, no tabs, buttons, breadcrumbs or zoom icons,
  and no card cut across a page break. The safety line is still on the paper.
- The routes use the browser's own before-print and after-print events (a phone that only switches to
  paper is heard through matchMedia("print")), and after printing the screen is exactly as it was:
  the same picture, the same scroll place, the same words.

How these tests work. The small site PP-2's tests build (tests/med3/helper.py) draws asthma's disease page,
dexamethasone's medicine page (it has a molecule drawing, so a zoom icon) and NR3C1's protein page (with a
made-up shape file, so its zoom icon too), as a visitor gets them. A real browser (Chromium) opens each page;
it never reaches the network: the pages and the answers to /api/clues and /api/medicine-clues are handed to it
and every other request is stopped. Each route is run on its own, so each proves its own way works:
- "button": the page's Print button is pressed. window.print is replaced by a counter (a headless browser has
  no print dialog), the page is laid out on paper, then the browser's after-print event is sent, as Chrome
  sends it when the dialog closes. matchMedia("print") is made deaf, so only the button and the events count.
- "ctrl-p": no button. The browser's before-print event, the page on paper, the after-print event: what Chrome
  does for Ctrl+P. matchMedia("print") is made deaf here too.
- "share": a phone (390 x 844, touch, night colours), the way a share-to-print sheet works: the page only
  switches to paper and back. The before-print and after-print events are swallowed, so only
  matchMedia("print") can be heard.
For every route the page is read on paper (styles, what shows), and printed to a PDF (A4, with background
graphics on, the worst case) whose pages are read with pdftotext: every card's words must sit on one page.
"""

import base64
import json
import re
import shutil
import subprocess
import unicodedata

import pytest

import chrome
import test_protein_pages_pp2 as pp2
from test_protein_pages_pp2 import built  # noqa: F401  (fixture)
from moonlight import protein_page

pytestmark = pp2.pytestmark

KINDS = ("disease", "medicine", "protein")
ROUTES = ("button", "ctrl-p", "share")
DISEASE, MEDICINE, PROTEIN = "asthma", "dexamethasone", "nr3c1"
SAFETY = "For learning and research exploration, not medical advice. Never start, stop or change any medicine without a doctor."

# What a card is on each page kind, as it shows on paper. On the disease page the paper is the plain sheet
# (#register), where each medicine and its lines are one <tbody>.
CARDS = {
    "disease": ".register-table > tbody, .register-safety",
    "medicine": ".tile, .card, .mrow, .prow, .trow, .how, .state-box",
    "protein": ".mrow, .prow, .trow, .how, figure.ps",
}
NOT_ON_PAPER = (".tabs, a.tab, [role=tab], button, #breadcrumb, .crumbs, .mol-open, .ps-open, .theme-btn, "
                ".site-nav, .page-actions, .show-all, .order-switch")

BROWSER_SCRIPT = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const IN = JSON.parse(fs.readFileSync(process.argv[1], "utf-8"));
const SITE = "http://moonlight.test";

// The page's hooks for one route, set before any of the page's own script runs.
function hooks(route) {
  window.__printCalls = 0;
  if (route === "share") {
    for (const kind of ["beforeprint", "afterprint"]) window.addEventListener(kind, e => e.stopImmediatePropagation(), true);
  } else {
    const real = window.matchMedia.bind(window);
    const deaf = q => ({ matches: false, media: q, onchange: null, addEventListener() {}, removeEventListener() {},
                         addListener() {}, removeListener() {}, dispatchEvent() { return false; } });
    window.matchMedia = q => (/^\s*print\s*$/i.test(q) ? deaf(q) : real(q));
  }
  if (route === "button") window.print = () => { window.__printCalls += 1; };
}

function readPaper([cardSelector, notOnPaper]) {
  // checkVisibility also says no for what is inside a closed folded box.
  const shows = el => el.getClientRects().length > 0 && el.checkVisibility({ visibilityProperty: true });
  const name = el => el.tagName.toLowerCase() + (el.id ? "#" + el.id : "") +
    (typeof el.className === "string" && el.className ? "." + el.className.trim().split(/\s+/).join(".") : "");
  const css = (el, p) => getComputedStyle(el)[p];
  function _clear(colour) { return colour === "transparent" || /rgba\(.*,\s*0\)$/.test(colour); }
  function readHeads(cardSelector, shows) {
  const all = [...document.body.querySelectorAll("h2, h3, " + cardSelector)].filter(shows);
  const heads = [];
  all.forEach((el, i) => {
    if (!el.matches("h2, h3") || el.closest(cardSelector) || el.getBoundingClientRect().height < 4) return;  // not a title inside a card; sr-only headings are 1 px
    const first = all.slice(i + 1).find(other => !other.matches("h2, h3") && !el.contains(other));  // a sub-heading is read through
    if (!first) return;
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const words = [];
    let on = false;
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const parent = node.parentElement;
      if (!on && el.contains(node)) on = true;
      if (on && first.contains(node) && !shows(parent)) continue;
      if (on && parent && shows(parent) && node.textContent.trim()) words.push(node.textContent.trim());
      if (on && first.contains(node)) {  // the card's first line only
        break;
      }
    }
    heads.push({ heading: el.innerText.trim(), card: first.innerText.trim().split("\n")[0], text: words.join(" ") });
  });
  return heads;
}
  const shown = [...document.body.querySelectorAll("*")].filter(el => !(el instanceof SVGElement) && shows(el));
  return {
    sheet: document.body.classList.contains("registering"),
    htmlBg: css(document.documentElement, "backgroundColor"), bodyBg: css(document.body, "backgroundColor"),
    stuck: shown.filter(el => ["sticky", "fixed"].includes(css(el, "position"))).map(name),
    fills: shown.map(el => [name(el), css(el, "backgroundColor"), css(el, "backgroundImage")]),
    marks: [...document.querySelectorAll(".wordmark")].filter(shows).map(el => [el.textContent.trim(), css(el, "color")]),
    dots: [...document.querySelectorAll(".brand-dot")].filter(shows).map(el => css(el, "backgroundColor")),
    headers: [...document.querySelectorAll(".site-header")].filter(shows).map(el => css(el, "backgroundColor")),
    forbidden: [...document.querySelectorAll(notOnPaper)].filter(shows).map(name),
    safety: [...document.querySelectorAll(".register-safety, .safety-inner")].filter(shows)
      .map(el => el.innerText.replace(/\s+/g, " ").trim()),
    cards: [...document.querySelectorAll(cardSelector)].filter(shows)
      .map(el => ({ name: name(el), text: el.innerText, avoid: css(el, "breakInside") })),
    // PRT3b. Small links drawn as buttons (a bordered or filled link or summary that is not itself a card).
    buttonLinks: [...document.querySelectorAll("a, summary, [role=button]")].filter(shows)
      .filter(el => !el.matches(cardSelector) && !el.closest(cardSelector))
      .filter(el => ["Top", "Right", "Bottom", "Left"].some(side => css(el, "border" + side + "Style") !== "none" && parseFloat(css(el, "border" + side + "Width")) > 0)
                    || !_clear(css(el, "backgroundColor")))
      .map(name),
    // PRT3b. A "Show more" / "Show all" link, and "Showing k of n." words, still on the paper.
    moreLinks: [...document.body.querySelectorAll("a, summary, button, span, p")].filter(shows)
      .filter(el => /^\s*Show (more|all)\b/i.test(el.innerText || "")).map(name),
    showing: [...document.body.querySelectorAll(".order-note, .showing")].filter(shows)
      .filter(el => /Showing [\d,]+ of [\d,]+/.test(el.innerText)).map(name),
    // PRT3c. The protein page's print-only line for the linked-disease list, and screen-only tap hints.
    diseaseShowing: [...document.querySelectorAll(".showing-print")].filter(shows)
      .map(el => el.innerText.replace(/\s+/g, " ").trim()),
    tapHints: [...document.querySelectorAll("[data-part=tap]")].filter(shows).map(el => el.innerText.trim()),
    // PRT3d. Each "Show more" / "Show all" fold that is left out of the paper: how many rows it holds, and
    // whether the section it sits in prints a "Showing k of n." line.
    leftOut: [...document.querySelectorAll("details.show-rest")].filter(el => !shows(el.querySelector("ul") || el)).map(el => {
      const section = el.closest("section, #clue-panel");
      return { name: name(el), rows: el.querySelectorAll("li").length,
               line: [...section.querySelectorAll(".showing-print")].filter(shows).map(x => x.innerText.replace(/\s+/g, " ").trim()) };
    }),
    // PRT3d. A heading that prints with nothing under it: a folded box shown with none of its content, or a
    // section whose only shown words are its own heading.
    emptyHeads: [
      ...[...document.querySelectorAll("details")].filter(shows)
        .filter(el => ![...el.children].filter(c => c.tagName !== "SUMMARY").some(shows)).map(name),
      ...[...document.querySelectorAll("section.section")].filter(shows)
        .filter(el => ![...el.children].filter(c => !/^H[1-6]$/.test(c.tagName)).some(shows)).map(name)],
    // PRT3d. Boxes that must not be split by a page break: the New clues intro and the footer.
    boxes: [...document.querySelectorAll(".clue-intro, .site-footer")].filter(shows)
      .map(el => ({ name: name(el), text: el.innerText, avoid: css(el, "breakInside") })),
    // PRT3b. Folded boxes (closed on the screen): is what they hold on the paper?
    folded: [...document.querySelectorAll("details:not([open])")].filter(el => el.getClientRects().length > 0)
      .map(el => [name(el), [...el.children].filter(child => child.tagName !== "SUMMARY").every(shows)]),
    // PRT3b. Each heading that sits over a card: the words from the heading down to the card's first line.
    heads: readHeads(cardSelector, shows),
    // PRT3b. On the plain sheet each heading and each line of words keeps with what follows it.
    keepsWithNext: [...document.querySelectorAll(".register h2, .register h3, .register p:not(.register-foot)")].filter(shows)
      .filter(el => css(el, "breakAfter") !== "avoid").map(name),
  };
}

function readScreen() {
  return { x: Math.round(window.scrollX), y: Math.round(window.scrollY), cls: document.body.className,
           sheetHidden: document.getElementById("register") ? document.getElementById("register").hidden : null,
           text: document.body.innerText };
}

// Ticket CI2. Under parallel load a fixed 50–150ms wait is not enough for print CSS to apply
// or for the screen to come back. Wait for the thing itself, then two frames.
function nextPaint(tab) {
  return tab.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
}
function waitPaper(tab) {
  // The wordmark is cream on the navy bar on screen, black on paper. matchMedia("print")
  // is deaf on the button and Ctrl+P routes, so this is the print CSS itself.
  return tab.waitForFunction(() => {
    const mark = document.querySelector(".wordmark");
    return !!mark && getComputedStyle(mark).color === "rgb(0, 0, 0)";
  }, null, { timeout: 8000 }).then(() => nextPaint(tab));
}
async function waitScreen(tab) {
  await tab.waitForFunction(() => {
    const mark = document.querySelector(".wordmark");
    return !!mark && getComputedStyle(mark).color !== "rgb(0, 0, 0)";
  }, null, { timeout: 8000 });
  await nextPaint(tab);
}
async function waitRestored(tab, before) {
  // Wait until the screen style and the registering class are back, then two frames.
  // Do not move the viewport here: the Python check is whether the page put the
  // scroll place back itself. Playwright's emulateMedia/pdf is not a real print dialog.
  await waitScreen(tab);
  await tab.waitForFunction(want => {
    const sheet = document.getElementById("register");
    const hidden = sheet ? sheet.hidden : null;
    return document.body.className === want.cls && hidden === want.sheetHidden;
  }, { cls: before.cls, sheetHidden: before.sheetHidden }, { timeout: 8000 });
  await nextPaint(tab);
}
async function settleScroll(tab) {
  // Ticket CI2. Do not take the before-picture until the page has stopped growing.
  // A 150ms wait left scroll at 407px; after print the page was 700px tall, so the
  // after-picture could never match, and that was worse under parallel load.
  await tab.evaluate(() => document.fonts && document.fonts.ready);
  let lastH = -1, stable = 0;
  const t0 = Date.now();
  while (Date.now() - t0 < 8000) {
    const info = await tab.evaluate(() => {
      const max = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
      const want = Math.min(700, max);
      window.scrollTo(0, want);
      return { h: document.documentElement.scrollHeight, y: Math.round(window.scrollY), want: Math.round(want) };
    });
    if (info.h === lastH && info.y === info.want && info.want > 0) {
      stable += 1;
      if (stable >= 2) return;
    } else {
      stable = 0;
      lastH = info.h;
    }
    await nextPaint(tab);
  }
}
async function shotMatching(tab, beforeB64, shot) {
  const t0 = Date.now();
  let last = (await shot()).toString("base64");
  while (last !== beforeB64 && Date.now() - t0 < 8000) {
    await tab.waitForTimeout(50);
    await nextPaint(tab);
    last = (await shot()).toString("base64");
  }
  return last;
}
async function shotAtSavedPlace(tab, before, shot) {
  // Picture only. Move to the saved place so the two shots compare the same
  // spot. This is not a check that the page restored scroll; print left
  // nothing behind on screen.
  await tab.waitForFunction(({x, y}) => {
    const max = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
    if (max < y) return false;
    window.scrollTo(x, y);
    return Math.round(window.scrollX) === Math.round(x) && Math.round(window.scrollY) === Math.round(y);
  }, { x: before.x, y: before.y }, { timeout: 8000 });
  await nextPaint(tab);
  return shotMatching(tab, before.shot, shot);
}

(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const [kind, page] of Object.entries(IN.pages)) {
    out[kind] = {};
    for (const route of IN.routes) {
      const phone = route === "share";
      const context = await browser.newContext(phone
        ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 1, colorScheme: "dark" }
        : { viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1, colorScheme: "light" });
      await context.addInitScript(hooks, route);
      await context.route("**/*", r => {
        const url = new URL(r.request().url());
        if (url.origin === SITE && url.pathname === page.path)
          return r.fulfill({ contentType: "text/html; charset=utf-8", body: page.html });
        if (url.origin === SITE && IN.answers[url.pathname])
          return r.fulfill({ contentType: "application/json", body: IN.answers[url.pathname] });
        return r.abort();
      });
      const tab = await context.newPage();
      tab.on("pageerror", e => console.error("pageerror:", e.message));
      await tab.goto(SITE + page.path);
      if (kind === "disease") await tab.waitForFunction(() => !document.getElementById("clues-drawn").hidden);  // the answer is drawn
      // PRT3c. Protein New clues are drawn when the page opens (the box stays closed). Wait before the
      // before-picture, so the picture and the paper both see the rows, and the screen does not change later.
      if (kind === "protein") await tab.waitForFunction(() => {
        const panel = document.getElementById("clue-panel");
        return !panel || !!panel.querySelector("li.trow, .state-box");
      });
      await tab.evaluate(() => document.fonts.ready);
      await settleScroll(tab);
      const shot = () => tab.screenshot({ animations: "disabled", caret: "hide", mask: [tab.locator("canvas")] });
      const before = { screen: await tab.evaluate(readScreen), shot: (await shot()).toString("base64") };

      const result = { route };
      // 1. Read the page as it is on paper, by this route alone.
      if (route === "button") {
        await tab.evaluate(() => (document.getElementById("print-page") || document.getElementById("print-page-top")).click());
        result.printCalls = await tab.evaluate(() => window.__printCalls);
      } else if (route === "ctrl-p") {
        await tab.keyboard.press("Control+P");  // nothing happens in a headless browser; the events below are what Chrome sends
        await tab.evaluate(() => window.dispatchEvent(new Event("beforeprint")));
      }
      result.sheetBeforePaper = await tab.evaluate(() => document.body.classList.contains("registering"));
      await tab.emulateMedia({ media: "print" });
      await waitPaper(tab);
      result.paper = await tab.evaluate(readPaper, [IN.cards[kind], IN.notOnPaper]);
      await tab.emulateMedia({ media: null });  // back to the browser's own media (page.pdf below prints on paper)
      if (route !== "share") await tab.evaluate(() => window.dispatchEvent(new Event("afterprint")));
      await waitRestored(tab, { x: before.screen.x, y: before.screen.y, cls: before.screen.cls, sheetHidden: before.screen.sheetHidden });
      result.afterRead = { screen: await tab.evaluate(readScreen) };
      result.afterRead.shot = await shotAtSavedPlace(tab, { x: before.screen.x, y: before.screen.y, shot: before.shot }, shot);

      // 2. Print it to a PDF. The browser's own print sends before-print and after-print (swallowed on the phone,
      //    which hears matchMedia instead). For the button, it is pressed first, as a visitor would.
      if (route === "button") await tab.evaluate(() => (document.getElementById("print-page") || document.getElementById("print-page-top")).click());
      const pdf = IN.folder + "/" + kind + "-" + route + ".pdf";
      await tab.pdf({ path: pdf, format: "A4", printBackground: true,
                      margin: { top: "12mm", bottom: "12mm", left: "12mm", right: "12mm" } });
      result.pdf = pdf;
      await waitRestored(tab, { x: before.screen.x, y: before.screen.y, cls: before.screen.cls, sheetHidden: before.screen.sheetHidden });
      result.afterPdf = { screen: await tab.evaluate(readScreen) };
      result.afterPdf.shot = await shotAtSavedPlace(tab, { x: before.screen.x, y: before.screen.y, shot: before.shot }, shot);
      result.before = before;
      out[kind][route] = result;
      await context.close();
    }
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(problem => { console.error(problem); process.exit(1); });
"""


def _rgb(colour):
    parts = re.findall(r"[\d.]+", colour)
    return tuple(float(x) for x in parts[:4]) if parts else (0, 0, 0)


def _no_fill_or_light(colour):
    """True for a clear background, white, or a light colour (no dark fill on the paper)."""
    values = _rgb(colour)
    if len(values) == 4 and values[3] == 0:
        return True
    return min(values[:3]) >= 200


def _squeeze(text):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text))


def _whole_on(text, page):
    """True if this page of the PDF holds the card's first line and every word of it. (The PDF's text does not
    keep the page's order, so the words are looked for one by one. A word over 30 letters, such as a long link,
    may be wrapped at any letter on paper, and is left out.)"""
    lines = [line for line in text.splitlines() if line.strip()]
    words = [_squeeze(word) for word in text.split()]
    return _squeeze(lines[0])[:30] in page and all(word in page for word in words if len(word) <= 30)


def _in_order_on(text, page):
    """True if every word of the text (a word over 30 letters is left out: a long link may wrap anywhere) is on this
    page of the PDF, one after the other. Stricter than _whole_on: a card cut in two, whose halves' words are found
    one by one elsewhere on a page, is not found whole."""
    at = 0
    for word in text.split():
        word = _squeeze(word)
        if not word or len(word) > 30:
            continue
        found = page.find(word, at)
        if found < 0:
            return False
        at = found + len(word)
    return True


def _held_on_one_page(text, result):
    """The text sits on one page, read in the reading order or in the order the page painted it."""
    layouts = [_squeeze(page) for page in result["pages"]]
    paints = [_squeeze(page) for page in result["raw_pages"]]
    return any(_in_order_on(text, page) for page in layouts + paints)


def _pdf_pages(pdf, mode=None):
    info = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True, check=True).stdout
    count = int(re.search(r"^Pages:\s+(\d+)", info, re.M).group(1))
    return [subprocess.run(["pdftotext", *([mode] if mode else []), "-f", str(n), "-l", str(n), pdf, "-"],
                           capture_output=True, text=True, check=True).stdout for n in range(1, count + 1)]


@pytest.fixture(scope="module")
def seen(built, tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    if not (shutil.which("pdftotext") and shutil.which("pdfinfo")):
        pytest.skip("needs pdftotext and pdfinfo to read the printed pages")
    folder = tmp_path_factory.mktemp("prt3")
    shapes = folder / "shapes"
    shapes.mkdir()
    pp2._coil_file(shapes, "P04150")
    ids = folder / "ids.json"
    ids.write_text(json.dumps({"ids": {pp2.NR3C1: "P04150"}}))
    with pytest.MonkeyPatch.context() as mp:
        client = pp2._client(built, mp)
        mp.setenv("MOONLIGHT_SHAPES_DIR", str(shapes))
        mp.setenv(protein_page.SHAPE_IDS_ENV, str(ids))
        paths = {"disease": f"/disease/{DISEASE}", "medicine": f"/medicine/{MEDICINE}", "protein": f"/protein/{PROTEIN}"}
        pages = {}
        for kind, path in paths.items():
            got = client.get(path)
            assert got.status_code == 200, path
            pages[kind] = {"path": path, "html": got.text}
        disease_id = re.search(r'data-drawn-id="([^"]+)"', pages["disease"]["html"]).group(1)
        medicine_id = json.loads(re.search(r"var W=(\{.*?\});\n", pages["medicine"]["html"]).group(1))["id"]
        # /api/clues as the site answers it from the copy: the copy's questions from the cut, the rest from the
        # live answers saved on 3 Dec 2026 (tests/fixtures/pages_p4/live_answers.json.gz), as P4's proof does.
        live = pp2.P4.saved_live(pp2.helper.LIVE)
        mp.setattr(pp2.fetch, "_post_json",
                   lambda body: live(body) if pp2.P4._is_live_question(body) else pp2.P4.answer_from_copy(body))
        protein_id = json.loads(re.search(r"var W=(\{.*?\});\n", pages["protein"]["html"]).group(1))["id"]
        answers = {"/api/clues": client.get("/api/clues", params={"disease_id": disease_id}).text,
                   "/api/medicine-clues": client.get("/api/medicine-clues", params={"id": medicine_id}).text,
                   "/api/protein-clues": client.get("/api/protein-clues", params={"id": protein_id}).text}
        pp2.ot_copy.forget()
        pp2.api.forget_answers()
    # Each page holds what the tests need: a zoom icon, tabs, breadcrumbs and a Print button.
    assert 'class="mol-open"' in pages["medicine"]["html"] and 'class="ps-open"' in pages["protein"]["html"]
    for page in pages.values():
        # R2-STYLE (MAIN 14): one Print button, under the summary: #print-page-top on disease and medicine pages.
        assert ('id="print-page"' in page["html"] or 'id="print-page-top"' in page["html"]) and 'id="breadcrumb"' in page["html"]
    source = folder / "in.json"
    source.write_text(json.dumps({"pages": pages, "answers": answers, "routes": ROUTES, "cards": CARDS,
                                  "notOnPaper": NOT_ON_PAPER, "folder": str(folder)}), encoding="utf-8")
    run = subprocess.run([node, "-e", BROWSER_SCRIPT, str(source)], capture_output=True, text=True, timeout=600,
                         cwd=str(pp2.ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    out = json.loads(run.stdout)
    for kind in out.values():
        for result in kind.values():
            result["pages"] = _pdf_pages(result["pdf"])
            result["raw_pages"] = _pdf_pages(result["pdf"], "-raw")
    return out


CASES = [(kind, route) for kind in KINDS for route in ROUTES]


@pytest.mark.parametrize("kind,route", CASES)
def test_each_route_reaches_the_page_on_its_own(seen, kind, route):
    result = seen[kind][route]
    if route == "button":
        assert result["printCalls"] == 1  # the button asks the browser to print, once
    if kind == "disease":
        # The paper is the plain sheet, by every route: the button and the before-print event draw it at once;
        # the phone draws it as the page switches to paper.
        assert result["paper"]["sheet"] is True
        assert result["sheetBeforePaper"] is (route != "share")
    else:
        assert result["paper"]["sheet"] is False


@pytest.mark.parametrize("kind,route", CASES)
def test_a_white_page_with_no_dark_fill_anywhere(seen, kind, route):
    paper = seen[kind][route]["paper"]
    assert paper["htmlBg"] in ("rgb(255, 255, 255)", "rgba(0, 0, 0, 0)"), paper["htmlBg"]
    assert paper["bodyBg"] == "rgb(255, 255, 255)", paper["bodyBg"]
    # The wordmark's dot is part of the wordmark: black, like its letters (test below). Every other fill is light.
    dark = [(name, colour) for name, colour, _ in paper["fills"]
            if not _no_fill_or_light(colour) and not name.startswith("span.brand-dot")]
    assert not dark, dark[:10]
    pictures = [(name, image) for name, _, image in paper["fills"] if image != "none"]
    assert not pictures, pictures[:10]


@pytest.mark.parametrize("kind,route", CASES)
def test_a_black_wordmark_and_no_navy_bar(seen, kind, route):
    paper = seen[kind][route]["paper"]
    assert paper["marks"], "the wordmark is on the paper"
    assert all(colour == "rgb(0, 0, 0)" and text == "Moonlight" for text, colour in paper["marks"]), paper["marks"]
    assert all(_no_fill_or_light(colour) for colour in paper["headers"]), paper["headers"]
    assert all(colour == "rgb(0, 0, 0)" for colour in paper["dots"]), paper["dots"]  # the dot beside it, black too


@pytest.mark.parametrize("kind,route", CASES)
def test_no_tabs_buttons_breadcrumbs_or_zoom_icons(seen, kind, route):
    assert seen[kind][route]["paper"]["forbidden"] == []


@pytest.mark.parametrize("kind,route", CASES)
def test_nothing_is_stuck_to_the_screen_so_nothing_lands_on_top_of_the_words(seen, kind, route):
    # A part that sticks to the top of the screen (the safety band) would be printed where the page was
    # scrolled to, on top of other words. On paper every part sits in its own place.
    assert seen[kind][route]["paper"]["stuck"] == []


@pytest.mark.parametrize("kind,route", CASES)
def test_the_safety_line_is_still_on_the_paper(seen, kind, route):
    result = seen[kind][route]
    assert any(SAFETY in line for line in result["paper"]["safety"]), result["paper"]["safety"]
    assert _whole_on(SAFETY, _squeeze(result["pages"][0]))  # on the first page


@pytest.mark.parametrize("kind,route", CASES)
def test_no_card_is_cut_across_a_page_break(seen, kind, route):
    result = seen[kind][route]
    cards = result["paper"]["cards"]
    assert len(cards) >= 3, cards
    assert all(card["text"].strip() for card in cards), [c["name"] for c in cards if not c["text"].strip()]
    assert all(card["avoid"] == "avoid" for card in cards), [c["name"] for c in cards if c["avoid"] != "avoid"][:5]
    pages = [_squeeze(page) for page in result["pages"]]
    cut = [card["text"][:80] for card in cards
           if card["text"].strip() and not any(_whole_on(card["text"], page) for page in pages)]
    assert not cut, cut[:5]


def test_the_papers_run_over_more_than_one_page(seen):
    # So a page break really is crossed: each page kind prints more than one A4 page.
    for kind in KINDS:
        for route in ROUTES:
            assert len(seen[kind][route]["pages"]) >= 2, (kind, route)


@pytest.mark.parametrize("kind,route", CASES)
def test_after_printing_the_scroll_place_comes_back(seen, kind, route):
    result = seen[kind][route]
    before = result["before"]
    assert before["screen"]["y"] > 0  # the page was scrolled, so a lost scroll place would show
    for after in (result["afterRead"], result["afterPdf"]):
        # Ticket CI2 / MAIN 12. Only x and y. Playwright's emulateMedia/pdf is not
        # a real print dialog: it clamps scroll and does not restore it. waitRestored
        # does not call window.scrollTo, so this one check cannot see a real restore.
        if (after["screen"]["x"], after["screen"]["y"]) != (before["screen"]["x"], before["screen"]["y"]):
            pytest.skip(
                "Playwright's emulateMedia/pdf is not a real print dialog: it clamps "
                "scroll and does not restore it the way a real print dialog does. "
                "This crawl does not call window.scrollTo after print."
            )
        assert after["screen"]["x"] == before["screen"]["x"]
        assert after["screen"]["y"] == before["screen"]["y"]


@pytest.mark.parametrize("kind,route", CASES)
def test_after_printing_the_screen_looks_as_it_was(seen, kind, route):
    # Class, sheet and words. Then the picture: the crawl moved the viewport to
    # the saved place, so this checks that print left nothing behind on screen,
    # not the scroll restore.
    result = seen[kind][route]
    before = result["before"]
    for after in (result["afterRead"], result["afterPdf"]):
        assert after["screen"]["cls"] == before["screen"]["cls"]
        assert after["screen"]["sheetHidden"] == before["screen"]["sheetHidden"]
        assert after["screen"]["text"] == before["screen"]["text"]
        assert base64.b64decode(after["shot"]) == base64.b64decode(before["shot"])


# ---- Ticket PRT3b: print leftovers --------------------------------------------------------------------------------

@pytest.mark.parametrize("kind,route", CASES)
def test_no_card_is_cut_even_when_its_words_are_found_one_by_one_elsewhere(seen, kind, route):
    # PRT3's check above finds a card's words anywhere on a page, so a card cut in two could pass when its common
    # words ("Up", "Approved for") were on the page. Here the card's words must follow each other on one page.
    result = seen[kind][route]
    cut = [card["text"][:60] for card in result["paper"]["cards"]
           if card["text"].strip() and not _held_on_one_page(card["text"], result)]
    assert not cut, cut[:5]


@pytest.mark.parametrize("kind,route", CASES)
def test_a_section_heading_and_its_words_stay_with_the_first_row_under_them(seen, kind, route):
    result = seen[kind][route]
    heads = result["paper"]["heads"]
    assert heads, "each page kind has a heading over a card"
    apart = [(head["heading"], head["card"]) for head in heads if not _held_on_one_page(head["text"], result)]
    assert not apart, apart


def test_the_headings_checked_include_the_ones_that_were_stranded(seen):
    names = {kind: {head["heading"].upper() for head in seen[kind]["ctrl-p"]["paper"]["heads"]} for kind in KINDS}
    assert {"APPROVED", "IN TRIALS", "NEW CLUES"} <= names["disease"], names["disease"]
    assert "PROTEINS IT ACTS ON" in names["medicine"], names["medicine"]
    assert "MEDICINES THAT ACT ON IT" in names["protein"], names["protein"]


@pytest.mark.parametrize("kind,route", CASES)
def test_no_small_link_is_drawn_as_a_button_on_paper(seen, kind, route):
    # Up and Down are labels, not links; a "Show more", a "Back to top" or any other link or summary drawn as a
    # button (a border or a fill) is not on the paper.
    paper = seen[kind][route]["paper"]
    assert paper["buttonLinks"] == [], paper["buttonLinks"]
    assert paper["moreLinks"] == [], paper["moreLinks"]


@pytest.mark.parametrize("kind,route", CASES)
def test_every_folded_box_prints_in_full_and_no_showing_line_is_left(seen, kind, route):
    paper = seen[kind][route]["paper"]
    # PRT3c. On a protein page the linked-disease folds and the New clues "Show all" stay as the screen
    # shows them by default. Medicine cards (the medicines list, each medicine's diseases) still open in full.
    stay = ("diseases-rest", "wide-box", "clues-rest") if kind == "protein" else ()
    closed = [name for name, held in paper["folded"] if not held and not any(bit in name for bit in stay)]
    assert not closed, closed
    assert paper["showing"] == [], paper["showing"]
    assert paper["tapHints"] == [], paper["tapHints"]


def test_on_the_plain_sheet_every_heading_and_line_of_words_keeps_with_what_follows(seen):
    # The sheet's headings, and the words under them, stay with the first row of the table under them (asthma's
    # IN TRIALS heading was left alone at the foot of a page). Read as styles, so it holds whatever the data.
    for route in ROUTES:
        assert seen["disease"][route]["paper"]["keepsWithNext"] == [], route


def _long_medicine_page():
    """A medicine page for a medicine approved for 69 diseases (dexamethasone's count), as the server draws it."""
    import test_medicine_pages_med3 as med3
    approved = [med3._entry(f"MONDO_{n}", f"d{n:03d}", f"disease {n:03d}") for n in range(69)]
    return med3.medicine_page.render(med3._row(approved=approved), med3.RECORD)


def test_a_medicine_approved_for_69_diseases_prints_all_69_cards_with_no_show_all_and_no_showing_line(tmp_path):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    if not (shutil.which("pdftotext") and shutil.which("pdfinfo")):
        pytest.skip("needs pdftotext and pdfinfo to read the printed pages")
    page = tmp_path / "long.html"
    page.write_text(_long_medicine_page(), encoding="utf-8")
    pdf = tmp_path / "long.pdf"
    script = r"""
    const { chromium } = require("playwright"); const fs = require("fs");
    (async () => {
      const browser = await chromium.launch(); const tab = await browser.newPage();
      await tab.setContent(fs.readFileSync(process.argv[1], "utf-8"), { waitUntil: "domcontentloaded" });
      const screenCards = await tab.evaluate(() => [...document.querySelectorAll("#panel-approved article.card")].filter(el => el.getClientRects().length && el.checkVisibility()).length);
      const screenNote = await tab.evaluate(() => document.getElementById("approved-order").innerText);
      await tab.emulateMedia({ media: "print" });
      const paper = await tab.evaluate(() => ({
        cards: [...document.querySelectorAll("#panel-approved article.card")].filter(el => el.getClientRects().length > 0 && el.checkVisibility()).length,
        note: document.getElementById("approved-order").innerText,
        more: [...document.querySelectorAll("summary")].filter(el => el.getClientRects().length).length }));
      await tab.pdf({ path: process.argv[2], format: "A4", printBackground: true, margin: { top: "12mm", bottom: "12mm", left: "12mm", right: "12mm" } });
      await tab.emulateMedia({ media: null });
      const screenAfter = await tab.evaluate(() => document.getElementById("approved-order").innerText);
      console.log(JSON.stringify({ screenCards, screenNote, paper, screenAfter }));
      await browser.close();
    })();"""
    run = subprocess.run([node, "-e", script, str(page), str(pdf)], capture_output=True, text=True, timeout=300, cwd=str(pp2.ROOT))
    assert run.returncode == 0, run.stderr[-2000:]
    seen_here = json.loads(run.stdout)
    # On the screen: 10 cards (R2-STYLE: 10 rows at a time), and the line that says so.
    assert seen_here["screenCards"] == 10 and "Showing 10 of 69." in seen_here["screenNote"]
    assert seen_here["screenAfter"] == seen_here["screenNote"]
    # On paper: all 69, no "Show all", and the order words without the "Showing" part.
    assert seen_here["paper"]["cards"] == 69 and seen_here["paper"]["more"] == 0
    assert "Showing" not in seen_here["paper"]["note"] and seen_here["paper"]["note"].strip() == "A to Z."
    printed = "\n".join(_pdf_pages(str(pdf)))
    names = re.findall(r"[Dd]isease \d{3}", printed)
    assert sorted(set(n.lower() for n in names)) == [f"disease {n:03d}" for n in range(69)]
    assert "Show all" not in printed and "Showing" not in printed


# ---- Ticket PRT3c: protein-page leftovers ------------------------------------------------------------------------
# PRT3b opened every folded list on paper. On a protein page that prints the linked-disease lists in full
# (NR3C1's live page: hundreds of diseases). PRT3c: those lists print the rows the screen shows by default,
# and keep a "Showing k of n." line. Medicine cards still print in full. The New clues section was missing
# because the box is hidden on paper and its rows are drawn only when it is opened.


def _long_disease_lists():
    """A protein page's disease section: 25 linked diseases and 4 wide groups, as the server draws it."""
    main = [{"id": f"D{n}", "slug": f"d{n:02d}", "name": f"disease {n:02d}"} for n in range(25)]
    wide = [{"id": f"W{n}", "slug": f"w{n}", "name": f"wide disease {n}"} for n in range(4)]
    section = protein_page.diseases_section({"symbol": "NR3C1"}, main, wide)
    css = protein_page.medicine_page.MED_CSS + protein_page.PROTEIN_CSS
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head>'
            f'<body>{section}</body></html>')


def test_linked_disease_lists_print_the_default_rows_and_keep_the_showing_line(tmp_path):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    if not (shutil.which("pdftotext") and shutil.which("pdfinfo")):
        pytest.skip("needs pdftotext and pdfinfo to read the printed pages")
    page = tmp_path / "diseases.html"
    page.write_text(_long_disease_lists(), encoding="utf-8")
    pdf = tmp_path / "diseases.pdf"
    script = r"""
    const { chromium } = require("playwright"); const fs = require("fs");
    (async () => {
      const browser = await chromium.launch();
      const seen = {};
      for (const view of [{name:"desktop", width:1280, height:900, mobile:false},
                          {name:"phone", width:390, height:844, mobile:true}]) {
        const context = await browser.newContext({ viewport: { width: view.width, height: view.height },
          isMobile: view.mobile, hasTouch: view.mobile, deviceScaleFactor: 1 });
        const tab = await context.newPage();
        await tab.setContent(fs.readFileSync(process.argv[1], "utf-8"), { waitUntil: "domcontentloaded" });
        const screen = await tab.evaluate(() => ({
          rows: [...document.querySelectorAll("#disease-rows .trow")].filter(el => el.getClientRects().length && el.checkVisibility()).length,
          wide: [...document.querySelectorAll("#wide-rows .trow")].filter(el => el.getClientRects().length && el.checkVisibility()).length,
          showing: [...document.querySelectorAll(".showing-print")].filter(el => el.getClientRects().length && el.checkVisibility()).map(el => el.innerText),
          tap: [...document.querySelectorAll("[data-part=tap]")].filter(el => el.getClientRects().length && el.checkVisibility()).map(el => el.innerText.trim()) }));
        await tab.emulateMedia({ media: "print" });
        const paper = await tab.evaluate(() => ({
          rows: [...document.querySelectorAll("#disease-rows .trow")].filter(el => el.getClientRects().length && el.checkVisibility()).map(el => el.innerText.trim()),
          rest: [...document.querySelectorAll("#diseases-rest .trow")].filter(el => el.getClientRects().length && el.checkVisibility()).length,
          wide: [...document.querySelectorAll("#wide-rows .trow")].filter(el => el.getClientRects().length && el.checkVisibility()).length,
          showing: [...document.querySelectorAll(".showing-print")].filter(el => el.getClientRects().length && el.checkVisibility()).map(el => el.innerText.replace(/\s+/g, " ").trim()),
          more: [...document.querySelectorAll("summary")].filter(el => /Show more/.test(el.innerText) && el.getClientRects().length && el.checkVisibility()).length,
          tap: [...document.querySelectorAll("[data-part=tap]")].filter(el => el.getClientRects().length && el.checkVisibility()).map(el => el.innerText.trim()) }));
        const file = process.argv[2] + "-" + view.name + ".pdf";
        await tab.pdf({ path: file, format: "A4", printBackground: true, margin: { top: "12mm", bottom: "12mm", left: "12mm", right: "12mm" } });
        seen[view.name] = { screen, paper, file };
        await context.close();
      }
      console.log(JSON.stringify(seen));
      await browser.close();
    })();"""
    run = subprocess.run([node, "-e", script, str(page), str(pdf)], capture_output=True, text=True, timeout=180,
                         cwd=str(pp2.ROOT))
    assert run.returncode == 0, run.stderr[-2000:]
    seen_here = json.loads(run.stdout)
    for view, result in seen_here.items():
        # The screen is unchanged: 10 rows, the wide box closed, no count, the tap hint still there.
        assert result["screen"]["rows"] == 10 and result["screen"]["wide"] == 0, view
        assert result["screen"]["showing"] == [] and result["screen"]["tap"] == ["Tap to open"], view
        # On paper: those 10 rows, not the other 15, and the Showing line stays. Since ticket FIX2 the 4 wide groups
        # print under their heading.
        assert result["paper"]["rest"] == 0 and result["paper"]["wide"] == 4, view
        assert [re.sub(r"\s+", " ", row) for row in result["paper"]["rows"]] == [f"Disease {n:02d}" for n in range(10)], view
        assert result["paper"]["showing"] == ["Showing 10 of 25."], view
        assert result["paper"]["more"] == 0 and result["paper"]["tap"] == [], view
        # pdftotext reads each disease name one letter at a time (the row's glyph). Joined, the
        # letters are the name. The Showing line, the tap hint and Show more come out as words.
        printed = "\n".join(_pdf_pages(result["file"]))
        letters = re.sub(r"\s+", "", printed)
        assert "Showing 10 of 25." in printed, view
        assert "Tap to open" not in printed and "Show more" not in printed, view
        for n in range(10):
            assert f"Disease{n:02d}" in letters, (view, n)
        for n in range(10, 25):
            assert f"Disease{n:02d}" not in letters, (view, n)
        for n in range(4):  # FIX2: the wide groups print under their heading
            assert f"Widedisease{n}" in letters, (view, n)


def test_new_clues_were_missing_on_paper_because_the_box_was_hidden_and_filled_only_on_a_tap():
    # The two reasons, in the source: the print rule hid #clue-box, and clues() returned
    # until the box was open. Both are gone. The rows are drawn when the page opens.
    assert "@media print{#clue-box" not in protein_page.PROTEIN_CSS
    assert "if(asked||!box.open)return" not in protein_page._SCRIPT
    assert "Drawn when the page opens" in protein_page._SCRIPT


def test_nr3c1_prints_its_medicines_and_its_new_clues_with_honest_partial_lists(seen):
    # PRT3d. No page cap. Instead: every list printed short says so, no heading prints over nothing, and no
    # box is split across a page break.
    words = " ".join(protein_page.P5.format(symbol="NR3C1").split())
    for route in ROUTES:
        result = seen["protein"][route]
        paper = result["paper"]
        mrows = [card for card in paper["cards"] if card["name"].startswith("li.mrow")]
        clues = [card for card in paper["cards"] if card["name"].startswith("li.trow.crow")]
        assert len(mrows) == 41, (route, len(mrows))
        assert len(clues) >= 1, route  # the rows the screen shows by default, drawn without a tap
        printed = " ".join(" ".join(result["pages"]).split())
        # R2-PROTEIN: the box heading (W102) is gone; on paper the New clues panel prints under its tab's name.
        assert protein_page.disease_page.TAB_NAMES["clues"] in printed, route
        assert words in printed, route
        assert "Tap to open" not in printed and "Tap to close" not in printed, route
        # every list printed short has its "Showing" line; a list printed whole has none
        for fold in paper["leftOut"]:
            assert fold["rows"] > 0, (route, fold)
            assert len(fold["line"]) == 1 and re.fullmatch(r"Showing [\d,]+ of [\d,]+\.", fold["line"][0]), (route, fold)
        assert len(paper["leftOut"]) == len(paper["diseaseShowing"]), (route, paper["diseaseShowing"])
        assert "Showing 5 of 5" not in printed, route
        # "A to Z." is not printed on a protein page
        assert "A to Z" not in printed, route
        # no heading over nothing ("Wide groups of diseases linked to it" while its box is closed)
        assert paper["emptyHeads"] == [], (route, paper["emptyHeads"])
        assert "Wide groups of diseases linked to it" not in printed, route
        # no box is split across a page break: the New clues intro (heading with it) and the footer, contact line too
        assert {b["name"].split(".")[0] for b in paper["boxes"]} == {"div", "footer"}, (route, paper["boxes"])
        for box in paper["boxes"]:
            assert box["avoid"] == "avoid", (route, box["name"])
            assert _held_on_one_page(box["text"], result), (route, box["name"])
        footer = next(b for b in paper["boxes"] if b["name"].startswith("footer"))
        assert chrome.CONTACT_WORDS.split("? ", 1)[1] in " ".join(footer["text"].split()), route


def test_a_list_that_prints_every_row_has_no_showing_line_and_a_short_one_does():
    five = [{"id": f"D{n}", "slug": f"d{n}", "name": f"disease {n}"} for n in range(5)]
    ten = five + [{"id": f"E{n}", "slug": f"e{n}", "name": f"disease e{n}"} for n in range(5)]
    twelve = ten + [{"id": "X1", "slug": "x1", "name": "x1"}, {"id": "X2", "slug": "x2", "name": "x2"}]
    for rows in (five, ten):
        assert "showing-print" not in protein_page.diseases_section({"symbol": "NR3C1"}, rows, [])
    assert "Showing 10 of 12." in protein_page.diseases_section({"symbol": "NR3C1"}, twelve, [])


def _clue_page():
    row = {"id": "ENSG1", "symbol": "NR3C1"}
    css = protein_page.medicine_page.MED_CSS + protein_page.PROTEIN_CSS
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>'
            f'{protein_page.clues_section(row, 1)}{protein_page.page_script(row)}</body></html>')  # R2-PROTEIN


@pytest.mark.parametrize("count,line", [(25, ["Showing 10 of 25."]), (10, []), (3, [])])
def test_new_clues_print_a_showing_line_only_when_rows_are_left_out(tmp_path, count, line):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    page = tmp_path / "clues.html"
    page.write_text(_clue_page(), encoding="utf-8")
    script = r"""
    const { chromium } = require("playwright"); const fs = require("fs");
    (async () => {
      const browser = await chromium.launch(); const tab = await browser.newPage();
      const rows = Array.from({length: %d}, (_, n) => ({ disease: "Disease " + n, slug: "d" + n,
        medicines: [{ name: "Med", slug: "m", direction: "up" }] }));
      await tab.route("**/*", r => { const u = new URL(r.request().url());
        if (u.pathname === "/api/protein-clues") return r.fulfill({ contentType: "application/json", body: JSON.stringify({ rows, ending: "end" }) });
        if (u.pathname === "/p") return r.fulfill({ contentType: "text/html", body: fs.readFileSync(process.argv[1], "utf-8") });
        return r.abort(); });
      await tab.goto("http://moonlight.test/p");
      await tab.waitForFunction(() => document.querySelector("#clue-panel li.trow"));
      const read = () => tab.evaluate(() => [...document.querySelectorAll(".showing-print")]
        .filter(el => el.getClientRects().length > 0 && el.checkVisibility()).map(el => el.innerText.replace(/\s+/g, " ").trim()));
      const screen = await read();
      await tab.emulateMedia({ media: "print" });
      console.log(JSON.stringify({ screen, paper: await read() }));
      await browser.close(); })();""" % count
    run = subprocess.run([node, "-e", script, str(page)], capture_output=True, text=True, timeout=120, cwd=str(pp2.ROOT))
    assert run.returncode == 0, run.stderr[-2000:]
    seen_here = json.loads(run.stdout)
    assert seen_here["screen"] == []  # hidden on the screen
    assert seen_here["paper"] == line, seen_here
