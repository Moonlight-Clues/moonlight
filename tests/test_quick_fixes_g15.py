"""Ticket G15. Four quick fixes on the disease page.

1. A count of 1 uses the singular ("1 medicine in trials for it").
2. The "Forms:" line is not shown when its only form is the card's own name
   (any capitals). It is shown unchanged when it adds a form.
3. On a phone, these have at least 44 px of tap height: "Source record",
   "How to read a card", "Show more", "Print this page", the order switch,
   the protein filter chips and the footer links. The text keeps its size.
4. The not-found and "Did you mean" pages have the same header, the same
   safety line and the same fonts as a disease page.

No network. The pages are drawn by the same fixtures ticket P6 uses
(tests/test_disease_page_p6.py). The browser checks open the drawn pages in
Chromium (node and playwright), every request but the page and the font
refused, at 360 px and 390 px wide.
"""

import json
import pathlib
import re
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient

from moonlight import api, disease_page, fetch, ot_copy, trials

import test_disease_page_p6 as p6
from test_disease_page_p6 import built  # noqa: F401  (the fixture)

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE_FILE = ROOT / "web" / "index.html"
PAGE = PAGE_FILE.read_text(encoding="utf-8")
FONT = ROOT / "web" / "fonts" / "space-grotesk-latin-wght-normal.woff2"

pytestmark = p6.pytestmark
WIDTHS = [360, 390]
TAP = 44


# ------------------------------------------------------------ 1. grammar

def _row(approved, trials_tab, proteins_total=25, wider=0, red=0, none=0):
    return {"approved_main": approved, "approved_wider": wider, "approved_red": red,
            "approved_no_regulator": none, "trials_tab": trials_tab, "proteins_total": proteins_total,
            "proteins": [{"symbol": "X"}] * min(proteins_total, 3)}


def _tiles_text(row):
    return p6.text_of(disease_page._tiles(row, ""))


def test_one_medicine_approved_and_one_in_trials_use_the_singular():
    assert _tiles_text(_row(1, 1)).startswith("1 medicine approved for it 1 medicine in trials for it ")


def test_one_protein_uses_the_singular():
    assert _tiles_text(_row(3, 4, proteins_total=1)).endswith("1 protein linked to it")


@pytest.mark.parametrize("n", [0, 2, 11, 1234])
def test_every_other_count_keeps_the_plural(n):
    text = _tiles_text(_row(n, n, proteins_total=n or 25))
    assert f"{n:,} medicines approved for it {n:,} medicines in trials for it " in text + " "
    if n:
        assert text.endswith(f"{n:,} proteins linked to it")


def test_the_wider_group_tile_has_no_noun_to_change():
    assert "14 approved for a wider group 1 medicine in trials for it" in _tiles_text(_row(0, 1, wider=14))


def test_the_print_register_says_one_new_clue_in_the_singular():
    assert '"Showing the first " + first.length + " of " + data.new_clues.length' not in PAGE
    assert 'newClueWords' in PAGE
    code = PAGE[PAGE.index("function newClueWords"):]
    code = code[:code.index("\n  }\n") + 4]
    node = shutil.which("node")
    if not node:
        pytest.skip("needs node")
    run = ("const f=%s;console.log(JSON.stringify([f(1,1),f(4,4),f(10,55),f(0,0)]))" %
           code.replace("function newClueWords", "function"))
    out = subprocess.run([node, "-e", run], capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == [
        "Showing the first 1 of 1 new clue. Being first on the list does not mean best.",
        "Showing the first 4 of 4 new clues. Being first on the list does not mean best.",
        "Showing the first 10 of 55 new clues. Being first on the list does not mean best.",
        "Showing the first 0 of 0 new clues. Being first on the list does not mean best."]


# ------------------------------------------------------------ 2. the Forms line

def _card(name, forms):
    return {"medicine": name, "forms": forms, "reports": 3}


def test_a_forms_line_that_only_repeats_the_name_is_not_drawn():
    for name, forms in (("Sildenafil", ["Sildenafil"]), ("Sildenafil", ["sildenafil"]),
                        ("SILDENAFIL", ["Sildenafil"]), ("Sildenafil", [" Sildenafil "])):
        assert 'class="forms"' not in disease_page._top(_card(name, forms)), (name, forms)


def test_a_forms_line_that_adds_a_form_is_drawn_unchanged():
    top = disease_page._top(_card("Sildenafil", ["Sildenafil", "Sildenafil Citrate"]))
    assert '<p class="forms" data-slot="forms">Forms: Sildenafil, Sildenafil Citrate</p>' in top
    top = disease_page._top(_card("Sildenafil", ["Sildenafil Citrate"]))
    assert '<p class="forms" data-slot="forms">Forms: Sildenafil Citrate</p>' in top


def test_the_card_name_is_read_from_either_key():
    assert 'class="forms"' not in disease_page._top({"name": "Bosentan", "forms": ["bosentan"]})


def _forms_function():
    start = PAGE.index("function formsLine")
    return PAGE[start:PAGE.index("\n  }\n", start) + 4]


def test_the_page_script_makes_the_same_choice_for_every_card():
    node = shutil.which("node")
    if not node:
        pytest.skip("needs node")
    code = _forms_function().replace("function formsLine", "function")
    run = ("const f=%s;console.log(JSON.stringify([f('Sildenafil',['Sildenafil']),f('Sildenafil',['sildenafil']),"
           "f('Sildenafil',['Sildenafil','Sildenafil Citrate']),f('Doxapram',['Doxapram','Doxapram Hydrochloride'])]))"
           % code)
    out = subprocess.run([node, "-e", run], capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == ["", "", "Forms: Sildenafil, Sildenafil Citrate",
                               "Forms: Doxapram, Doxapram Hydrochloride"]
    # the places that wrote "Forms: " now ask the one function
    assert 'textContent = "Forms: "' not in PAGE.replace(_forms_function(), "")
    assert PAGE.count('drawForms(el') == 3  # the definition and the two card builders


# ------------------------------------------------------------ the drawn pages

@pytest.fixture(scope="module")
def drawn(built, tmp_path_factory):
    """The real pages as the server draws them, from the P6 fixtures."""
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv(ot_copy.FILE_ENV, str(built["cut"]))
        ot_copy.forget()
        mp.setattr(fetch, "_post_json", p6._door_for_today(built["cut"]))
        mp.setattr(fetch, "_send", p6.P4.refuse_http)
        mp.setattr(api, "_pages", disease_page.Pages.open(built["pages"]))
        mp.setattr(api, "_trials", trials.Trials.open())
        mp.setattr(api, "_today", lambda: p6.TODAY)
        mp.delenv(api.REDIRECT_SETTING, raising=False)
        client = TestClient(api.app, follow_redirects=False)
        pages = {
            "disease": client.get("/disease/pulmonary-arterial-hypertension").text,
            "not_found": client.get("/disease/no-such-disease-xyz").text,
            "did_you_mean": client.get("/disease/pik3ca-related-overgrowth-spectrum").text,
            "spa": PAGE,
        }
        statuses = (client.get("/disease/no-such-disease-xyz").status_code,
                    client.get("/disease/pik3ca-related-overgrowth-spectrum").status_code)
        ot_copy.forget()
        api.forget_answers()
    assert statuses == (404, 200)
    return pages


def test_no_card_on_the_drawn_disease_page_repeats_its_name_in_forms(drawn):
    page = drawn["disease"]
    cards = re.findall(r'<h3 data-slot="medicine-name"[^>]*>([^<]*)</h3><p class="forms" data-slot="forms">'
                       r'Forms: ([^<]*)</p>', page)
    assert cards, "the page should still have cards with a Forms line"
    for name, forms in cards:
        assert [f.strip().lower() for f in forms.split(", ")] != [name.strip().lower()], name


# ------------------------------------------------------------ browser checks

MEASURE = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const pages = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const FONT = fs.readFileSync(process.argv[3]);
const SITE = "http://moonlight.test";

// Show an element the page script would show: take "hidden" off it and its parents.
const SHOW = `(el) => { for (let n = el; n && n !== document.body; n = n.parentElement) {
  n.hidden = false; n.removeAttribute("hidden"); } }`;

async function run(browser, name, width) {
  const context = await browser.newContext({ viewport: { width, height: 800 } });
  const page = await context.newPage();
  await context.route("**/*", route => {
    const url = route.request().url();
    if (url.endsWith(".woff2")) return route.fulfill({ contentType: "font/woff2", body: FONT });
    if (url === SITE + "/page") return route.fulfill({ contentType: "text/html; charset=utf-8", body: pages[name] });
    return route.abort();
  });
  await page.goto(SITE + "/page");
  await page.waitForTimeout(400);
  return page.evaluate(`(async () => {
    const show = ${SHOW};
    const out = { taps: {}, fonts: {}, header: null, safety: null, overflow: false };
    const add = (label, nodes) => {
      for (const el of nodes) {
        if (!el) continue;
        show(el);
        const box = el.getBoundingClientRect();
        (out.taps[label] = out.taps[label] || []).push(
          { h: Math.round(box.height * 10) / 10, size: getComputedStyle(el).fontSize, text: el.textContent.trim().slice(0, 30) });
      }
    };
    const $$ = (s) => [...document.querySelectorAll(s)];
    if (${JSON.stringify(name)} === "spa") {
      // the parts the page script draws: put one of each in place, from the page's own templates
      const filters = document.getElementById("filters");
      const chip = document.createElement("button");
      chip.className = "chip filter"; chip.type = "button"; chip.textContent = "PDE5A";
      filters.append(chip);
      const found = document.getElementById("found");
      const card = document.getElementById("card-template").content.firstElementChild.cloneNode(true);
      const src = card.querySelector('[data-slot="source"]');
      src.textContent = "Source record"; src.href = "https://example.org/";
      found.append(card);
      add("filter chip", [chip]);
      add("source record", [src]);
      add("order switch", $$("#order-switch button"));
    } else {
      add("source record", $$("a.source-link").slice(0, 3));
      add("order switch", $$("#order-switch button"));
    }
    add("show more", $$("#about-more"));
    add("print", $$("#print-page, #print-page-top"));  // R2-STYLE (MAIN 14): one Print button, under the summary
    add("how to read a card", $$(".card-help a"));
    add("footer link", $$(".site-footer a"));
    add("new search", $$("a.new-search"));
    add("did you mean", $$(".dym a"));
    await document.fonts.ready;
    const font = (el) => el ? getComputedStyle(el).fontFamily : null;
    const loaded = document.fonts.check('700 20px "Space Grotesk"');
    out.fonts = { body: font(document.body), button: font($$(".ghost-btn")[0]), h1: font($$("h1")[0]),
                  wordmark: font($$(".wordmark")[0]), loaded };
    const header = document.querySelector(".site-header");
    const safety = document.querySelector('[data-slot="safety-line"]');
    out.header = header && { text: header.innerText.replace(/\\s+/g, " ").trim(), shown: header.offsetHeight > 0,
      bg: getComputedStyle(header).backgroundColor, link: (header.querySelector("a.wordmark") || {}).getAttribute
      ? header.querySelector("a.wordmark").getAttribute("href") : null };
    out.safety = safety && { text: safety.innerText.replace(/\\s+/g, " ").trim(), shown: safety.offsetHeight > 0,
      bg: getComputedStyle(safety).backgroundColor, position: getComputedStyle(safety).position };
    out.overflow = document.documentElement.scrollWidth > window.innerWidth;
    return out;
  })()`);
}

(async () => {
  const browser = await chromium.launch();
  const result = {};
  for (const name of Object.keys(pages)) for (const width of [360, 390]) {
    result[name + "@" + width] = await run(browser, name, width);
  }
  await browser.close();
  console.log(JSON.stringify(result));
})().catch(error => { console.error(error); process.exit(1); });
"""


@pytest.fixture(scope="module")
def measured(drawn, tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    folder = tmp_path_factory.mktemp("g15")
    (folder / "pages.json").write_text(json.dumps(drawn), encoding="utf-8")
    (folder / "measure.js").write_text(MEASURE, encoding="utf-8")
    run = subprocess.run([node, str(folder / "measure.js"), str(folder / "pages.json"), str(FONT)],
                         capture_output=True, text=True, timeout=300)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


# What must be tapped on each page, and the size its text has today (it must not change).
TAP_WANTED = {
    "spa": {"show more": "13px", "print": "12px", "how to read a card": "12px", "order switch": "12px",
            "filter chip": "12px", "source record": "12px", "footer link": None},
    "disease": {"show more": "13px", "print": "12px", "how to read a card": "12px", "source record": "12px",
                "footer link": None},
    "not_found": {"footer link": None, "new search": None},
    "did_you_mean": {"footer link": None, "new search": None, "did you mean": None},
}


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("name", list(TAP_WANTED))
def test_every_listed_tap_target_is_at_least_44_px_tall(measured, name, width):
    seen = measured[f"{name}@{width}"]["taps"]
    for label, size in TAP_WANTED[name].items():
        if name == "disease" and label == "show more" and label not in seen:
            continue  # the page only offers it when the words are long; checked on the other page
        assert label in seen, f"{label} not found on {name}"
        for one in seen[label]:
            assert one["h"] >= TAP, f"{label} ({one['text']!r}) is {one['h']} px tall on {name} at {width}"
            if size:
                assert one["size"] == size, f"{label}: text size changed to {one['size']}"


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("name", ["not_found", "did_you_mean"])
def test_the_small_pages_do_not_scroll_sideways(measured, name, width):
    assert measured[f"{name}@{width}"]["overflow"] is False


# ------------------------------------------------------------ 4. the small pages

@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("name", ["not_found", "did_you_mean"])
def test_the_small_pages_carry_the_same_header_and_safety_line(measured, name, width):
    small, disease = measured[f"{name}@{width}"], measured[f"disease@{width}"]
    assert small["header"] == disease["header"] and small["header"]["shown"]
    assert small["header"]["link"] == "/"
    assert small["safety"] == disease["safety"] and small["safety"]["shown"]
    assert small["safety"]["text"] == p6.SAFETY
    assert small["safety"]["position"] == "sticky"


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("name", ["not_found", "did_you_mean"])
def test_the_small_pages_use_the_same_fonts_as_the_rest_of_the_site(measured, name, width):
    small, disease, spa = measured[f"{name}@{width}"]["fonts"], measured[f"disease@{width}"]["fonts"], \
        measured[f"spa@{width}"]["fonts"]
    assert small == disease
    for key in ("body", "button", "h1", "wordmark"):
        assert small[key] == spa[key], key
    assert small["loaded"] is True
    assert "Space Grotesk" in small["h1"] and "system-ui" in small["body"]
    # a button takes the body font, not the browser's own button font
    assert small["button"] == small["body"]


# ------------------------------------------------------------ D2-A: an empty forms list draws no Forms line

def test_an_empty_or_missing_forms_list_draws_no_forms_line_on_the_server():
    for card in ({"medicine": "Sildenafil", "forms": []}, {"medicine": "Sildenafil", "forms": None},
                 {"medicine": "Sildenafil"}):
        assert 'class="forms"' not in disease_page._top(card), card
        assert "Forms:" not in disease_page._top(card), card


def test_an_empty_forms_list_draws_no_forms_line_in_the_page_script():
    node = shutil.which("node")
    if not node:
        pytest.skip("needs node")
    code = _forms_function().replace("function formsLine", "function")
    run = "const f=%s;console.log(JSON.stringify([f('Sildenafil',[]),f('Sildenafil',['Sildenafil Citrate'])]))" % code
    out = subprocess.run([node, "-e", run], capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == ["", "Forms: Sildenafil Citrate"]


# ------------------------------------------------------------ Ticket D2-H: the 0 tile

import itertools  # noqa: E402


def test_inflammatory_bowel_disease_gets_the_zero_tile_when_only_a_warning_box_holds_cards():
    """IBD: Approved (0), an empty main list, but a red-warning card sits in its folded box.
    The page used to leave the "0 medicines approved for it" tile out; fragile X and
    heritable PAH (no such box) showed it."""
    text = _tiles_text(_row(0, 5, red=1))
    assert text.startswith("0 medicines approved for it "), text


@pytest.mark.parametrize("wider,red,none", list(itertools.product([0, 14], [0, 2], [0, 1])))
def test_every_empty_main_list_gets_the_zero_tile_whatever_the_folded_boxes_hold(wider, red, none):
    tiles = _tiles_text(_row(0, 1, wider=wider, red=red, none=none))
    assert tiles.startswith("0 medicines approved for it "), tiles
    assert ("14 approved for a wider group" in tiles) is bool(wider)
