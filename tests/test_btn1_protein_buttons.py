"""Ticket BTN1. On the protein page, Print and New search match the medicine page's top pair:
underlined links on a phone (540 px and below), boxed buttons from 541 px. Screen only; no wording
change; the disease page is not touched. Measured in a real browser at 320, 540 and 541 px; the
browser part is skipped without node and playwright.
"""

import json
import re
import shutil
import subprocess

import pytest

from moonlight import disease_page, protein_page
from test_protein_pages_pp2 import _client, built, helper  # noqa: F401  (the same small built site PP-2 uses)

pytestmark = helper.MARKS

ADDRESSES = {"medicine": "/medicine/binimetinib", "protein": "/protein/nr3c1"}
WIDTHS = (320, 540, 541, 1024)

MEASURE = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const pages = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const SITE = "http://moonlight.test";
const READ = `(() => {
  const root = document.querySelector(".page-actions");
  const look = (el) => { const c = getComputedStyle(el), b = el.getBoundingClientRect();
    return { text: el.textContent.trim(), deco: c.textDecorationLine, borderTop: c.borderTopWidth,
      borderBottom: c.borderBottomWidth, background: c.backgroundColor, radius: c.borderTopLeftRadius,
      size: c.fontSize, weight: c.fontWeight, boxH: Math.round(b.height), boxW: Math.round(b.width) }; };
  return { print: look(root.querySelector("button")), search: look(root.querySelector("a.new-search")),
           overflow: document.documentElement.scrollWidth > innerWidth };
})()`;
(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const name of Object.keys(pages)) for (const width of [320, 540, 541, 1024]) {
    const context = await browser.newContext({ viewport: { width, height: 780 } });
    await context.route("**/*", route => {
      const url = route.request().url();
      if (url.startsWith(SITE + "/page")) return route.fulfill({ contentType: "text/html; charset=utf-8", body: pages[name] });
      return route.abort();
    });
    const page = await context.newPage();
    await page.goto(SITE + "/page");
    await page.waitForTimeout(300);
    out[name + "@" + width] = await page.evaluate(READ);
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(error => { console.error(error); process.exit(1); });
"""


@pytest.fixture(scope="module")
def drawn(built):  # noqa: F811
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("PROTEIN_PAGES_ENABLED", "1")
        client = _client(built, mp)
        pages = {}
        for kind, address in ADDRESSES.items():
            response = client.get(address)
            assert response.status_code == 200, (address, response.status_code)
            pages[kind] = response.text
    return pages


@pytest.fixture(scope="module")
def laid_out(drawn, tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    folder = tmp_path_factory.mktemp("btn1")
    (folder / "pages.json").write_text(json.dumps(drawn), encoding="utf-8")
    (folder / "measure.js").write_text(MEASURE, encoding="utf-8")
    run = subprocess.run([node, str(folder / "measure.js"), str(folder / "pages.json")],
                         capture_output=True, text=True, timeout=600)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_the_protein_pair_uses_the_medicine_pages_top_row_class(drawn):
    medicine, protein = drawn["medicine"], drawn["protein"]
    assert 'class="page-actions top-actions"' in medicine
    assert 'class="page-actions top-actions" id="page-actions"' in protein
    assert f'<a class="ghost-btn new-search" href="/">{protein_page.NEW_SEARCH}</a>' in protein
    assert protein_page.PRINT == disease_page.PRINT and protein_page.NEW_SEARCH == disease_page.NEW_SEARCH


def test_the_protein_page_no_longer_boxes_the_pair_at_every_width():
    assert "#found>.page-actions.top" not in protein_page.PROTEIN_CSS
    rule = re.search(r"@media\(max-width:540px\)\{\s*\.page-actions\.top-actions\{.*?\n\}", disease_page.NEW_CSS, re.S)
    assert rule and "text-decoration:underline" in rule.group(0)


@pytest.mark.parametrize("kind", ADDRESSES)
@pytest.mark.parametrize("width", (320, 540))
def test_a_phone_shows_underlined_links(laid_out, kind, width):
    pair = laid_out[f"{kind}@{width}"]
    for one in (pair["print"], pair["search"]):
        assert one["deco"] == "underline", (kind, width, one)
        assert one["borderTop"] == "0px" and one["borderBottom"] == "0px", (kind, width, one)
        assert one["background"] == "rgba(0, 0, 0, 0)", (kind, width, one)
    assert (pair["print"]["text"], pair["search"]["text"]) == (protein_page.PRINT, protein_page.NEW_SEARCH)
    assert not pair["overflow"]


@pytest.mark.parametrize("kind", ADDRESSES)
@pytest.mark.parametrize("width", (541, 1024))
def test_from_541_px_up_the_pair_is_boxed_buttons(laid_out, kind, width):
    pair = laid_out[f"{kind}@{width}"]
    for one in (pair["print"], pair["search"]):
        assert one["deco"] == "none", (kind, width, one)
        assert one["borderTop"] == "1px" and one["borderBottom"] == "1px", (kind, width, one)
        assert one["background"] == "rgb(255, 255, 255)", (kind, width, one)
        assert one["boxH"] >= 44, (kind, width, one)


@pytest.mark.parametrize("width", WIDTHS)
def test_the_protein_pair_looks_exactly_like_the_medicine_pair(laid_out, width):
    assert laid_out[f"protein@{width}"] == laid_out[f"medicine@{width}"]
