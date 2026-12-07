"""Ticket BTN1. On the protein page, Print and New search match the medicine page:
underlined links on phones (540 px and below) and boxed buttons from 541 px up.
Disease pages are untouched; no wording change.
"""

import json
import shutil
import subprocess

import pytest

import test_protein_pages_pp2 as pp2
from test_protein_pages_pp2 import built, site  # noqa: F401  (fixtures)

pytestmark = pp2.pytestmark

PHONE_WIDTHS = (320, 360, 390, 540)
DESKTOP_WIDTHS = (541, 1280)
WIDTHS = PHONE_WIDTHS + DESKTOP_WIDTHS
MODES = ("light", "dark")

SCRIPT = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const pages = JSON.parse(fs.readFileSync(process.argv[1], "utf-8"));
const widths = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));

const readPair = () => {
  const root = document.querySelector(".page-actions");
  const printBtn = root.querySelector("button");
  const searchLink = root.querySelector("a.new-search");
  const look = (el) => {
    const s = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    return {
      text: el.textContent.trim(),
      fontSize: s.fontSize,
      fontWeight: s.fontWeight,
      lineHeight: s.lineHeight,
      color: s.color,
      deco: s.textDecorationLine,
      thickness: s.textDecorationThickness,
      offset: s.textUnderlineOffset,
      style: s.textDecorationStyle,
      borderTop: s.borderTopWidth,
      borderBottom: s.borderBottomWidth,
      borderColor: s.borderTopColor,
      borderRadius: s.borderTopLeftRadius,
      background: s.backgroundColor,
      paddingTop: s.paddingTop,
      paddingBottom: s.paddingBottom,
      paddingLeft: s.paddingLeft,
      paddingRight: s.paddingRight,
      height: Math.round(r.height * 10) / 10,
      top: Math.round(r.top * 10) / 10,
      bottom: Math.round(r.bottom * 10) / 10,
      left: Math.round(r.left * 10) / 10,
      right: Math.round(r.right * 10) / 10
    };
  };
  const rootStyle = getComputedStyle(root);
  const kindRect = document.getElementById("kind").getBoundingClientRect();
  return {
    position: rootStyle.position,
    print: look(printBtn),
    search: look(searchLink),
    kindTop: Math.round(kindRect.top * 10) / 10,
    overflow: document.documentElement.scrollWidth > innerWidth
  };
};

(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const [name, html] of Object.entries(pages)) {
    out[name] = {};
    for (const width of widths) {
      out[name][width] = {};
      for (const scheme of ["light", "dark"]) {
        const context = await browser.newContext({ viewport: { width, height: 844 }, colorScheme: scheme });
        const page = await context.newPage();
        await page.route("**/*", route => route.request().url().startsWith("data:") ? route.continue() : route.abort());
        await page.setContent(html, { waitUntil: "domcontentloaded" });
        out[name][width][scheme] = await page.evaluate(readPair);
        await context.close();
      }
    }
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""

LOOK_FIELDS = (
    "text", "fontSize", "fontWeight", "lineHeight", "color",
    "deco", "thickness", "offset", "style",
    "borderTop", "borderBottom", "borderColor", "borderRadius",
    "background", "paddingTop", "paddingBottom", "paddingLeft", "paddingRight",
    "height",
)


def test_protein_print_and_new_search_match_medicine_on_phones_and_desktop(site, built, tmp_path):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    slug = next(iter(pp2.full_medicine_pages_on(built, pp2.NR3C1).values()))["slug"]
    pages = {
        "medicine": site.get(f"/medicine/{slug}").text,
        "protein": site.get("/protein/nr3c1").text,
    }
    pages_file = tmp_path / "pages.json"
    widths_file = tmp_path / "widths.json"
    pages_file.write_text(json.dumps(pages), encoding="utf-8")
    widths_file.write_text(json.dumps(list(WIDTHS)), encoding="utf-8")
    run = subprocess.run([node, "-e", SCRIPT, str(pages_file), str(widths_file)],
                         capture_output=True, text=True, timeout=180, cwd=str(pp2.ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    seen = json.loads(run.stdout)

    for width in WIDTHS:
        w = str(width)
        for mode in MODES:
            med = seen["medicine"][w][mode]
            prot = seen["protein"][w][mode]
            assert med["print"]["text"] == "Print this page"
            assert med["search"]["text"] == "New search"
            for which in ("print", "search"):
                for field in LOOK_FIELDS:
                    assert prot[which][field] == med[which][field], (
                        width, mode, which, field, prot[which][field], med[which][field]
                    )
            assert prot["position"] == med["position"], (width, mode)
            if width <= 540:
                for which in ("print", "search"):
                    assert prot[which]["deco"] == "underline", (width, mode, which)
                    assert prot[which]["borderTop"] == "0px" and prot[which]["borderBottom"] == "0px", (width, mode, which)
                    assert prot[which]["background"] == "rgba(0, 0, 0, 0)", (width, mode, which)
                assert prot["print"]["bottom"] <= prot["kindTop"] + 1, (width, mode, prot["print"], prot["kindTop"])
            else:
                for which in ("print", "search"):
                    assert prot[which]["deco"] == "none", (width, mode, which)
                    assert prot[which]["borderTop"] == "1px" and prot[which]["borderBottom"] == "1px", (width, mode, which)
                    assert prot[which]["borderRadius"] == "9px", (width, mode, which)
            assert not prot["overflow"], (width, mode)
