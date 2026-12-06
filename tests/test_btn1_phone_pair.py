"""Ticket BTN1. The protein page's Print / New search pair, under the title, matches the medicine
page's own pair at every width: two underlined text links on a phone (540 px and below) and two
boxed buttons from 541 px up.

Measured in a real browser at 320, 360, 390 and 540 (phone) and at 541 and 768 (desktop), day and
night, on the small site PP-2's tests build. The protein page's pair is compared field by field
with the medicine page's pair at the same width, so the two can never drift apart; the words are
Kashish's, unchanged. Needs node with playwright, skipped without it, as AF-3's test does.
"""

import json
import shutil
import subprocess

import pytest

from test_protein_pages_pp2 import _client, built, helper  # noqa: F401  (the same small built site)

pytestmark = helper.MARKS

ROOT = helper.ROOT
FONT = ROOT / "web" / "fonts" / "space-grotesk-latin-wght-normal.woff2"
PAGES = {"medicine": "/medicine/binimetinib", "protein": "/protein/nr3c1"}
PHONE = (320, 360, 390, 540)
DESKTOP = (541, 768)
MODES = ("day", "night")
WIDTHS = PHONE + DESKTOP

MEASURE = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const pages = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const FONT = fs.readFileSync(process.argv[3]);
const WIDTHS = JSON.parse(process.argv[4]);
const SITE = "http://moonlight.test";
const READ = `(() => {
  const css = (el, p) => getComputedStyle(el)[p];
  const look = (el) => {
    const box = el.getBoundingClientRect();
    return { text: el.textContent.trim(), size: css(el, "fontSize"), weight: css(el, "fontWeight"),
      family: css(el, "fontFamily"), line: css(el, "lineHeight"), color: css(el, "color"),
      deco: css(el, "textDecorationLine"), thickness: css(el, "textDecorationThickness"),
      offset: css(el, "textUnderlineOffset"), border: css(el, "borderBottomWidth"),
      borderTop: css(el, "borderTopWidth"), background: css(el, "backgroundColor"),
      radius: css(el, "borderTopLeftRadius"), height: Math.round(box.height * 10) / 10,
      left: Math.round(box.left), top: Math.round(box.top), bottom: Math.round(box.bottom) };
  };
  const found = document.querySelector("#found");
  const foundBox = found.getBoundingClientRect();
  const pair = found.querySelector(".page-actions");
  const head = found.querySelector(".med-head, .prot-head").getBoundingClientRect();
  const box = pair.getBoundingClientRect();
  return { print: look(pair.querySelector("button")), search: look(pair.querySelector("a.new-search")),
           pairs: found.querySelectorAll(".page-actions").length,
           position: css(pair, "position"), top: Math.round(box.top),
           fromFoundTop: Math.round(box.top - foundBox.top), left: Math.round(box.left),
           fromFoundRight: Math.round(foundBox.right - box.right),
           pairBottom: Math.round(box.bottom), headTop: Math.round(head.top),
           overflow: document.documentElement.scrollWidth > innerWidth };
})()`;
(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const name of Object.keys(pages)) for (const width of WIDTHS) for (const mode of ["day", "night"]) {
    const context = await browser.newContext({ viewport: { width, height: 780 },
      colorScheme: mode === "night" ? "dark" : "light", deviceScaleFactor: 1 });
    await context.route("**/*", route => {
      const url = route.request().url();
      if (url.endsWith(".woff2")) return route.fulfill({ contentType: "font/woff2", body: FONT });
      if (url.startsWith(SITE + "/page")) return route.fulfill({ contentType: "text/html; charset=utf-8", body: pages[name] });
      return route.abort();
    });
    const page = await context.newPage();
    await page.goto(SITE + "/page");
    await page.waitForTimeout(300);
    await page.evaluate("document.fonts.ready");
    await page.evaluate((theme) => document.documentElement.setAttribute("data-theme", theme), mode);
    await page.waitForTimeout(120);
    out[name + "@" + width + "@" + mode] = await page.evaluate(READ);
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(error => { console.error(error); process.exit(1); });
"""

# Everything the eye reads on the pair: the words, the type, the underline, the box.
LOOK = ("text", "size", "weight", "family", "line", "color", "deco", "thickness", "offset",
        "border", "borderTop", "background", "radius", "height")


@pytest.fixture(scope="module")
def laid_out(built, tmp_path_factory):  # noqa: F811
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    with pytest.MonkeyPatch.context() as mp:
        client = _client(built, mp)
        pages = {}
        for kind, address in PAGES.items():
            response = client.get(address)
            assert response.status_code == 200, (address, response.status_code)
            pages[kind] = response.text
    folder = tmp_path_factory.mktemp("btn1")
    (folder / "pages.json").write_text(json.dumps(pages), encoding="utf-8")
    (folder / "measure.js").write_text(MEASURE, encoding="utf-8")
    run = subprocess.run([node, str(folder / "measure.js"), str(folder / "pages.json"), str(FONT),
                          json.dumps(list(WIDTHS))], capture_output=True, text=True, timeout=900)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def _pair(laid_out, kind, width, mode):
    return laid_out[f"{kind}@{width}@{mode}"]


@pytest.mark.parametrize("width,mode", [(w, m) for w in WIDTHS for m in MODES])
def test_the_protein_pair_looks_like_the_medicine_pair(laid_out, width, mode):
    medicine, protein = _pair(laid_out, "medicine", width, mode), _pair(laid_out, "protein", width, mode)
    assert protein["pairs"] == 1, "one top pair, as the medicine page has"
    for side in ("print", "search"):
        for field in LOOK:
            assert protein[side][field] == medicine[side][field], \
                (width, mode, side, field, protein[side][field], medicine[side][field])
    assert protein["print"]["text"] == "Print this page" and protein["search"]["text"] == "New search"
    assert protein["overflow"] is False, "the pair pushes the page wider than the phone"


@pytest.mark.parametrize("width,mode", [(w, m) for w in PHONE for m in MODES])
def test_a_phone_shows_two_underlined_links_beside_the_crumbs(laid_out, width, mode):
    protein, medicine = _pair(laid_out, "protein", width, mode), _pair(laid_out, "medicine", width, mode)
    for side in ("print", "search"):
        one = protein[side]
        assert one["deco"] == "underline", (side, one)
        assert one["border"] == "0px" and one["borderTop"] == "0px", (side, one)
        assert one["background"] == "rgba(0, 0, 0, 0)", (side, one)
        assert one["radius"] == "0px", (side, one)
        assert one["height"] == 44, "a 44 px tap area, as the medicine page's link has"
    assert protein["position"] == "absolute", protein
    assert protein["fromFoundTop"] == medicine["fromFoundTop"], (protein, medicine)
    if width > 340:  # above 340 the pair rides the crumb line's right edge, as on a medicine page
        assert protein["fromFoundRight"] == 0 == medicine["fromFoundRight"], (protein, medicine)
    else:  # at 340 px and below it wraps onto its own row under the crumbs, at the same left edge
        assert protein["left"] == medicine["left"], (protein, medicine)
        assert protein["fromFoundTop"] == 48, protein


@pytest.mark.parametrize("width,mode", [(w, m) for w in PHONE for m in MODES])
def test_the_phone_pair_never_covers_the_heading(laid_out, width, mode):
    protein = _pair(laid_out, "protein", width, mode)
    assert protein["pairBottom"] <= protein["headTop"] + 1, protein


@pytest.mark.parametrize("width,mode", [(w, m) for w in DESKTOP for m in MODES])
def test_a_desktop_shows_two_boxed_buttons_under_the_heading(laid_out, width, mode):
    protein, medicine = _pair(laid_out, "protein", width, mode), _pair(laid_out, "medicine", width, mode)
    for side in ("print", "search"):
        one = protein[side]
        assert one["deco"] == "none", (side, one)
        assert one["border"] == "1px" and one["borderTop"] == "1px", (side, one)
        assert one["radius"] == "9px", (side, one)
        assert one["height"] >= 44, (side, one)
        assert one["background"] == medicine[side]["background"], (side, one)
    assert protein["position"] == "static", protein
    assert protein["headTop"] < protein["top"], "the pair sits below the heading, not over it"
