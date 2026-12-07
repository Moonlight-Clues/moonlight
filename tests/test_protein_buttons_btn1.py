"""Ticket BTN1. Print and New search on the protein page match the medicine page:
underlined links at 540 px and below, boxed buttons from 541 px up, day and night.
Disease pages are untouched and no words change. Real browser, saved files only, no network.
"""

import json
import shutil
import subprocess

import pytest

from moonlight import api, disease_page, protein_page
import test_protein_pages_pp2 as pp2
from test_protein_pages_pp2 import _client, built, helper, site  # noqa: F401

pytestmark = helper.MARKS

ROOT = helper.ROOT
FONT = ROOT / "web" / "fonts" / "space-grotesk-latin-wght-normal.woff2"
PHONE_WIDTHS = (320, 340, 341, 390, 540)
DESKTOP_WIDTHS = (541, 1280)
WIDTHS = PHONE_WIDTHS + DESKTOP_WIDTHS
MODES = ("day", "night")
LOOK = ("size", "weight", "family", "color", "deco", "thickness", "offset",
        "borderTop", "borderBottom", "borderColor", "radius", "bg", "boxH", "boxW")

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
    const r = el.getBoundingClientRect();
    return { left: Math.round(r.left * 10) / 10, top: Math.round((r.top + scrollY) * 10) / 10,
             right: Math.round(r.right * 10) / 10, bottom: Math.round((r.bottom + scrollY) * 10) / 10,
             w: Math.round(r.width * 10) / 10, h: Math.round(r.height * 10) / 10 };
  };
  const look = (el) => {
    const r = rect(el);
    return {
      text: el.textContent.trim(),
      size: css(el, "fontSize"),
      weight: css(el, "fontWeight"),
      family: css(el, "fontFamily"),
      line: css(el, "lineHeight"),
      color: css(el, "color"),
      deco: css(el, "textDecorationLine"),
      thickness: css(el, "textDecorationThickness"),
      offset: css(el, "textUnderlineOffset"),
      borderTop: css(el, "borderTopWidth"),
      borderBottom: css(el, "borderBottomWidth"),
      borderColor: css(el, "borderTopColor"),
      radius: css(el, "borderTopLeftRadius"),
      bg: css(el, "backgroundColor"),
      boxH: r.h,
      boxW: r.w,
      rect: r,
    };
  };
  const row = document.querySelector("#found > .page-actions");
  const btn = row.querySelector("button.ghost-btn");
  const link = row.querySelector("a.ghost-btn.new-search");
  const crumbItems = [...document.querySelectorAll(".crumbs li")].filter(li => css(li, "position") !== "absolute");
  const lastCrumb = crumbItems[crumbItems.length - 1];
  return {
    pos: css(row, "position"),
    row: rect(row),
    print: look(btn),
    search: look(link),
    gap: Math.round((rect(link).left - rect(btn).right) * 10) / 10,
    found: rect(document.getElementById("found")),
    crumbs: rect(document.querySelector(".crumbs")),
    crumbEnd: rect(lastCrumb).right,
    kind: rect(document.getElementById("kind")),
    title: rect(document.querySelector("h1")),
    overflow: document.documentElement.scrollWidth > innerWidth,
  };
})()`;

(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const width of %WIDTHS%) for (const mode of ["day", "night"]) {
    const context = await browser.newContext({
      viewport: { width, height: 800 },
      colorScheme: mode === "night" ? "dark" : "light",
    });
    await context.route("**/*", route => {
      const url = route.request().url();
      if (url.endsWith(".woff2")) return route.fulfill({ contentType: "font/woff2", body: FONT });
      for (const name of Object.keys(pages)) {
        if (url === SITE + "/" + name) {
          return route.fulfill({ contentType: "text/html; charset=utf-8", body: pages[name] });
        }
      }
      return route.abort();
    });
    const page = await context.newPage();
    for (const name of Object.keys(pages)) {
      await page.goto(SITE + "/" + name);
      await page.evaluate("document.fonts.ready");
      out[name + "@" + width + "@" + mode] = await page.evaluate(READ);
    }
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(err => { console.error(err); process.exit(1); });
""".replace("%WIDTHS%", json.dumps(list(WIDTHS)))


@pytest.fixture(scope="module")
def measured(built, tmp_path_factory):  # noqa: F811
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    folder = tmp_path_factory.mktemp("btn1")
    shapes = folder / "shapes"
    shapes.mkdir()
    pp2._coil_file(shapes, "P04150")
    ids = folder / "ids.json"
    ids.write_text(json.dumps({"ids": {pp2.NR3C1: "P04150"}}), encoding="utf-8")
    with pytest.MonkeyPatch.context() as mp:
        client = _client(built, mp)
        pages = {
            "medicine": client.get("/medicine/binimetinib").text,
            "protein": client.get("/protein/nr3c1").text,
        }
        mp.setenv("MOONLIGHT_SHAPES_DIR", str(shapes))
        mp.setenv(protein_page.SHAPE_IDS_ENV, str(ids))
        pages["protein_shaped"] = client.get("/protein/nr3c1").text
    (folder / "pages.json").write_text(json.dumps(pages), encoding="utf-8")
    (folder / "measure.js").write_text(MEASURE, encoding="utf-8")
    run = subprocess.run([node, str(folder / "measure.js"), str(folder / "pages.json"), str(FONT)],
                         capture_output=True, text=True, timeout=600)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


@pytest.mark.parametrize("kind", ("protein", "protein_shaped"))
@pytest.mark.parametrize("width", PHONE_WIDTHS)
@pytest.mark.parametrize("mode", MODES)
def test_on_phones_protein_print_and_new_search_are_underlined_links_matching_medicine(measured, kind, width, mode):
    med = measured[f"medicine@{width}@{mode}"]
    prot = measured[f"{kind}@{width}@{mode}"]
    for which in ("print", "search"):
        p, m = prot[which], med[which]
        assert p["text"] == m["text"]
        assert p["deco"] == "underline"
        assert p["thickness"] == "1px" and p["offset"] == "3px"
        assert p["borderTop"] == "0px" and p["borderBottom"] == "0px"
        assert p["radius"] == "0px" and p["bg"] == "rgba(0, 0, 0, 0)"
        assert p["boxH"] >= 44
        for field in LOOK:
            assert p[field] == m[field], (kind, width, mode, which, field, p[field], m[field])
    assert prot["pos"] == "absolute" == med["pos"]
    assert prot["gap"] == med["gap"]
    assert prot["row"] == med["row"]
    if width <= 340:
        assert prot["crumbs"]["bottom"] <= prot["row"]["top"]
        assert prot["row"]["bottom"] <= prot["kind"]["top"]
    else:
        assert prot["crumbEnd"] < prot["row"]["left"]
        assert prot["row"]["bottom"] <= prot["kind"]["top"]
    assert not prot["overflow"]


@pytest.mark.parametrize("kind", ("protein", "protein_shaped"))
@pytest.mark.parametrize("width", DESKTOP_WIDTHS)
@pytest.mark.parametrize("mode", MODES)
def test_from_541_px_up_protein_print_and_new_search_are_boxed_buttons_matching_medicine(measured, kind, width, mode):
    med = measured[f"medicine@{width}@{mode}"]
    prot = measured[f"{kind}@{width}@{mode}"]
    for which in ("print", "search"):
        p, m = prot[which], med[which]
        assert p["text"] == m["text"]
        assert p["deco"] == "none"
        assert p["borderTop"] == "1px" and p["borderBottom"] == "1px"
        assert p["radius"] == "9px"
        assert p["boxH"] >= 44
        for field in LOOK:
            assert p[field] == m[field], (kind, width, mode, which, field, p[field], m[field])
    assert prot["pos"] == "static" == med["pos"]
    assert prot["gap"] == med["gap"]
    assert prot["title"]["bottom"] < prot["row"]["top"]
    assert not prot["overflow"]


def test_no_words_change_and_disease_pages_are_untouched(site, built, monkeypatch, no_hidden_trials):  # noqa: F811
    import datetime
    page = site.get("/protein/nr3c1").text
    block = pp2.element(page, "page-actions")
    assert pp2.text_of(block) == f"{disease_page.PRINT} {disease_page.NEW_SEARCH}"
    before = json.loads(helper.BEFORE.read_text(encoding="utf-8"))
    plain_site = _client(built, monkeypatch, on=False, medicines_on=False)
    monkeypatch.setattr(api, "_today", lambda: datetime.date(2026, 12, 3))
    api.forget_answers()
    for address, wanted in before.items():
        assert helper.sha(plain_site.get(address).text) == wanted, address
