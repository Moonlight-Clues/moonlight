"""Ticket AF3, item 6. The top row of a disease, medicine and protein page at phone widths:
"Print this page" (a button) and "New search" (a link) look the same: same size, weight and
baseline, same underline. The pair at the foot too. Measured in a real browser at 360 and 390,
day and night. Needs node with playwright; skipped without it.
"""

import json
import os
import pathlib
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient

from moonlight import api, protein_page
from test_protein_pages_pp2 import _client, built, helper  # noqa: F401  (the same small built site PP-2 uses)

pytestmark = helper.MARKS

ROOT = helper.ROOT
FONT = ROOT / "web" / "fonts" / "space-grotesk-latin-wght-normal.woff2"
ADDRESSES = {"disease": "/disease/pulmonary-arterial-hypertension", "medicine": "/medicine/binimetinib",
             "protein": "/protein/nr3c1"}
WIDTHS = (360, 390)
MODES = ("day", "night")

MEASURE = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const pages = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const FONT = fs.readFileSync(process.argv[3]);
const SHOTS = process.argv[4];
const SITE = "http://moonlight.test";
const READ = `(() => {
  const css = (el, p) => getComputedStyle(el)[p];
  const look = (el) => {
    const range = document.createRange(); range.selectNodeContents(el);
    const text = range.getBoundingClientRect(), box = el.getBoundingClientRect();
    // the baseline: a zero-height inline-block sitting on it
    const probe = document.createElement("span");
    probe.style.cssText = "display:inline-block;width:0;height:0;vertical-align:baseline";
    el.appendChild(probe); const base = probe.getBoundingClientRect().bottom + scrollY; el.removeChild(probe);
    return { text: el.textContent.trim(), size: css(el, "fontSize"), weight: css(el, "fontWeight"),
      family: css(el, "fontFamily"), line: css(el, "lineHeight"), color: css(el, "color"),
      deco: css(el, "textDecorationLine"), thickness: css(el, "textDecorationThickness"),
      offset: css(el, "textUnderlineOffset"), style: css(el, "textDecorationStyle"),
      decoColor: css(el, "textDecorationColor"), border: css(el, "borderBottomWidth"),
      borderTop: css(el, "borderTopWidth"), background: css(el, "backgroundColor"),
      baseline: Math.round(base * 100) / 100, textTop: Math.round((text.top + scrollY) * 100) / 100,
      textLeft: Math.round(text.left), boxH: Math.round(box.height * 10) / 10, boxW: Math.round(box.width * 10) / 10,
      hidden: box.height === 0 };
  };
  const pair = (root) => root ? { print: look(root.querySelector("button")), search: look(root.querySelector("a.new-search")) } : null;
  const rows = [...document.querySelectorAll(".page-actions")];
  return { top: pair(rows[0]), foot: rows.length > 1 ? pair(rows[rows.length - 1]) : null,
           rows: rows.length, overflow: document.documentElement.scrollWidth > innerWidth };
})()`;
(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const name of Object.keys(pages)) for (const width of [360, 390]) for (const mode of ["day", "night"]) {
    const context = await browser.newContext({ viewport: { width, height: 780 }, colorScheme: mode === "night" ? "dark" : "light", deviceScaleFactor: SHOTS && SHOTS !== "-" ? 2 : 1 });
    await context.route("**/*", route => {
      const url = route.request().url();
      if (url.endsWith(".woff2")) return route.fulfill({ contentType: "font/woff2", body: FONT });
      if (url.startsWith(SITE + "/page")) return route.fulfill({ contentType: "text/html; charset=utf-8", body: pages[name] });
      return route.abort();
    });
    const page = await context.newPage();
    await page.goto(SITE + "/page");
    await page.evaluate(() => { try { localStorage.setItem("moonlight-theme", "x"); } catch (e) {} });
    await page.waitForTimeout(500);
    await page.evaluate("document.fonts.ready");
    if (mode === "night") await page.evaluate(() => { document.documentElement.setAttribute("data-theme", "night"); });
    else await page.evaluate(() => { document.documentElement.setAttribute("data-theme", "day"); });
    await page.waitForTimeout(150);
    await page.evaluate(() => { const b = document.getElementById("print-page") || document.getElementById("print-page-top"); });
    out[name + "@" + width + "@" + mode] = await page.evaluate(READ);
    if (SHOTS && SHOTS !== "-") await page.screenshot({ path: SHOTS + "/" + name + "-" + width + "-" + mode + ".png", clip: { x: 0, y: 0, width, height: 420 }});
    await context.close();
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
        mp.setenv(protein_page.SETTING if hasattr(protein_page, "SETTING") else "PROTEIN_PAGES_ENABLED", "1")
        client = _client(built, mp)
        pages = {}
        for kind, address in ADDRESSES.items():
            response = client.get(address)
            assert response.status_code == 200, (address, response.status_code)
            pages[kind] = response.text
    folder = tmp_path_factory.mktemp("af3")
    (folder / "pages.json").write_text(json.dumps(pages), encoding="utf-8")
    (folder / "measure.js").write_text(MEASURE, encoding="utf-8")
    shots = os.environ.get("AF3_SHOTS", "-")
    run = subprocess.run([node, str(folder / "measure.js"), str(folder / "pages.json"), str(FONT), shots],
                         capture_output=True, text=True, timeout=900)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


LOOK = ("size", "weight", "family", "line", "color", "deco", "style", "thickness", "offset", "border", "borderTop",
        "background")
CASES = [(kind, width, mode) for kind in ADDRESSES for width in WIDTHS for mode in MODES]


def _case(laid_out, kind, width, mode):
    return laid_out[f"{kind}@{width}@{mode}"]


@pytest.mark.parametrize("kind,width,mode", CASES)
def test_the_top_row_pair_looks_the_same(laid_out, kind, width, mode):
    pair = _case(laid_out, kind, width, mode)["top"]
    button, link = pair["print"], pair["search"]
    assert button["text"] == "Print this page" and link["text"] == "New search"
    for field in LOOK:
        assert button[field] == link[field], (field, button[field], link[field])
    assert abs(button["baseline"] - link["baseline"]) <= 1, (button["baseline"], link["baseline"])
    assert abs(button["boxH"] - link["boxH"]) <= 1
    if button["deco"] != "none":  # a text link on a phone: the underline is explicit on both, and no border draws it
        assert button["thickness"] != "auto" and button["offset"] != "auto", button
        assert button["borderTop"] == "0px" and button["border"] == "0px" and link["border"] == "0px"
        under = lambda one: one["baseline"] + float(one["offset"].rstrip("px"))
        assert abs(under(button) - under(link)) <= 1


@pytest.mark.parametrize("kind,width,mode", [c for c in CASES if c[0] != "protein"])
def test_the_pair_at_the_foot_looks_the_same_too(laid_out, kind, width, mode):
    pair = _case(laid_out, kind, width, mode)["foot"]
    button, link = pair["print"], pair["search"]
    for field in LOOK:
        assert button[field] == link[field], (field, button[field], link[field])
    assert button["boxH"] == link["boxH"] and button["boxW"] == link["boxW"]  # stacked on a phone: the same box
    assert button["textLeft"] == link["textLeft"]


@pytest.mark.parametrize("kind,width,mode", CASES)
def test_nothing_overflows_the_phone(laid_out, kind, width, mode):
    assert not _case(laid_out, kind, width, mode)["overflow"]


def test_the_phone_rule_names_thickness_and_offset_and_never_a_border_bottom():
    from moonlight import disease_page
    css = disease_page.NEW_CSS
    import re
    rule = re.search(r"@media\(max-width:540px\)\{\s*\.page-actions\.top-actions\{.*?\n\}", css, re.S).group(0)
    assert "text-decoration-thickness:1px" in rule and "text-underline-offset:3px" in rule
    assert "border-bottom" not in rule

@pytest.mark.parametrize("width,mode", [(w, m) for w in WIDTHS for m in MODES])
def test_protein_page_top_actions_are_links_on_phone(laid_out, width, mode):
    pair = _case(laid_out, "protein", width, mode)["top"]
    button = pair["print"]
    assert button["deco"] != "none"  # It should be a link (underlined) on phones
