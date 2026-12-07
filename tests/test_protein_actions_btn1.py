"""Ticket BTN1. On the protein page, Print and New search match the medicine page.

Phones (540 px and below): underlined text links on the crumb line's right side (wrapping
under the crumbs at 340 px and below without overlapping the Protein label).
Desktop (541 px and up): boxed buttons under the title block.
Real browser, saved files only, no network (the same small built site PP-2 uses).
"""

import json
import pathlib
import shutil
import subprocess

import pytest

from moonlight import protein_page
from test_protein_pages_pp2 import _client, built, helper  # noqa: F401

pytestmark = helper.MARKS

FONT = helper.ROOT / "web" / "fonts" / "space-grotesk-latin-wght-normal.woff2"
ADDRESSES = {"medicine": "/medicine/binimetinib", "protein": "/protein/nr3c1"}
PHONE_WIDTHS = (320, 360, 390, 540)
DESKTOP_WIDTHS = (541, 768, 1280)
MODES = ("day", "night")

MEASURE = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const pages = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const FONT = fs.readFileSync(process.argv[3]);
const SITE = "http://moonlight.test";
const READ = `(() => {
  const css = (el, p) => getComputedStyle(el)[p];
  const rect = (el) => {
    const b = el.getBoundingClientRect();
    return {
      t: Math.round((b.top + scrollY) * 10) / 10,
      b: Math.round((b.bottom + scrollY) * 10) / 10,
      l: Math.round(b.left * 10) / 10,
      r: Math.round(b.right * 10) / 10,
      w: Math.round(b.width * 10) / 10,
      h: Math.round(b.height * 10) / 10,
    };
  };
  const look = (el) => ({
    text: el.textContent.trim(),
    size: css(el, "fontSize"),
    weight: css(el, "fontWeight"),
    family: css(el, "fontFamily"),
    line: css(el, "lineHeight"),
    color: css(el, "color"),
    deco: css(el, "textDecorationLine"),
    thickness: css(el, "textDecorationThickness"),
    offset: css(el, "textUnderlineOffset"),
    style: css(el, "textDecorationStyle"),
    border: css(el, "borderBottomWidth"),
    borderTop: css(el, "borderTopWidth"),
    radius: css(el, "borderTopLeftRadius"),
    background: css(el, "backgroundColor"),
    padding: css(el, "padding"),
    box: rect(el),
  });
  const root = document.querySelector(".page-actions");
  const crumbs = document.querySelector(".crumbs");
  const kind = document.querySelector(".kind");
  return {
    pos: css(root, "position"),
    box: rect(root),
    crumbs: rect(crumbs),
    kind: rect(kind),
    print: look(root.querySelector("button")),
    search: look(root.querySelector("a.new-search")),
    overflow: document.documentElement.scrollWidth > innerWidth,
  };
})()`;

(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const name of Object.keys(pages)) {
    for (const width of [320, 360, 390, 540, 541, 768, 1280]) {
      for (const mode of ["day", "night"]) {
        const context = await browser.newContext({
          viewport: { width, height: 780 },
          colorScheme: mode === "night" ? "dark" : "light",
        });
        await context.route("**/*", route => {
          const url = route.request().url();
          if (url.endsWith(".woff2")) return route.fulfill({ contentType: "font/woff2", body: FONT });
          if (url.startsWith(SITE + "/page")) return route.fulfill({ contentType: "text/html; charset=utf-8", body: pages[name] });
          return route.abort();
        });
        const page = await context.newPage();
        await page.goto(SITE + "/page");
        await page.evaluate(() => { try { localStorage.setItem("moonlight-theme", "x"); } catch (e) {} });
        await page.waitForTimeout(200);
        await page.evaluate("document.fonts.ready");
        await page.evaluate(m => {
          document.documentElement.setAttribute("data-theme", m);
          const s = document.getElementById("night");
          if (s) s.media = m === "night" ? "screen" : "not all";
          document.documentElement.setAttribute("data-mode", m === "night" ? "dark" : "light");
        }, mode);
        await page.waitForTimeout(100);
        out[name + "@" + width + "@" + mode] = await page.evaluate(READ);
        await context.close();
      }
    }
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(error => { console.error(error); process.exit(1); });
"""


@pytest.fixture(scope="module")
def laid_out(built, tmp_path_factory):  # noqa: F811
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv(protein_page.protein_shape.SETTING, "1")
        client = _client(built, mp)
        pages = {}
        for kind, address in ADDRESSES.items():
            response = client.get(address)
            assert response.status_code == 200, (address, response.status_code)
            pages[kind] = response.text
    folder = tmp_path_factory.mktemp("btn1")
    (folder / "pages.json").write_text(json.dumps(pages), encoding="utf-8")
    (folder / "measure.js").write_text(MEASURE, encoding="utf-8")
    run = subprocess.run([node, str(folder / "measure.js"), str(folder / "pages.json"), str(FONT)],
                         capture_output=True, text=True, timeout=900)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


LOOK = ("text", "size", "weight", "family", "line", "color", "deco", "thickness", "offset", "style",
        "border", "borderTop", "radius", "background", "padding")


def test_no_wording_change(built):
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv(protein_page.protein_shape.SETTING, "1")
        client = _client(built, mp)
        page = client.get("/protein/nr3c1").text
    assert f">{protein_page.PRINT}</button>" in page
    assert f">{protein_page.NEW_SEARCH}</a>" in page
    assert protein_page.PRINT == "Print this page" and protein_page.NEW_SEARCH == "New search"


@pytest.mark.parametrize("width", PHONE_WIDTHS)
@pytest.mark.parametrize("mode", MODES)
def test_on_phones_protein_matches_medicine_as_underlined_links(laid_out, width, mode):
    med = laid_out[f"medicine@{width}@{mode}"]
    prot = laid_out[f"protein@{width}@{mode}"]
    assert not prot["overflow"], (width, mode)
    assert prot["pos"] == med["pos"] == "absolute"
    for item in ("print", "search"):
        assert prot[item]["deco"] == "underline", (item, width, mode, prot[item])
        assert prot[item]["border"] == "0px" and prot[item]["borderTop"] == "0px", (item, width, mode)
        assert prot[item]["background"] == "rgba(0, 0, 0, 0)", (item, width, mode)
        assert prot[item]["box"]["h"] >= 44, (item, width, mode, prot[item]["box"])
        for field in LOOK:
            assert prot[item][field] == med[item][field], (item, field, width, mode, prot[item][field], med[item][field])
    if width <= 340:
        assert prot["box"]["t"] >= prot["crumbs"]["b"] - 0.5, (prot["box"], prot["crumbs"])
        assert prot["kind"]["t"] >= prot["box"]["b"] - 0.5, (prot["kind"], prot["box"])


@pytest.mark.parametrize("width", DESKTOP_WIDTHS)
@pytest.mark.parametrize("mode", MODES)
def test_on_desktop_protein_matches_medicine_as_boxed_buttons(laid_out, width, mode):
    med = laid_out[f"medicine@{width}@{mode}"]
    prot = laid_out[f"protein@{width}@{mode}"]
    assert not prot["overflow"], (width, mode)
    assert prot["pos"] == med["pos"] == "static"
    for item in ("print", "search"):
        assert prot[item]["deco"] == "none", (item, width, mode, prot[item])
        assert prot[item]["border"] == "1px" and prot[item]["borderTop"] == "1px", (item, width, mode)
        assert prot[item]["radius"] == "9px", (item, width, mode)
        assert prot[item]["box"]["h"] >= 44, (item, width, mode, prot[item]["box"])
        for field in LOOK:
            assert prot[item][field] == med[item][field], (item, field, width, mode, prot[item][field], med[item][field])
    med_gap = round(med["search"]["box"]["l"] - med["print"]["box"]["r"], 1)
    prot_gap = round(prot["search"]["box"]["l"] - prot["print"]["box"]["r"], 1)
    assert prot_gap == med_gap, (width, mode, prot_gap, med_gap)
