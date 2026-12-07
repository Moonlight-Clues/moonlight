"""Ticket BTN1. On the protein page, Print and New search match the medicine page:
underlined text links on phones (540 px and below) and boxed buttons on desktop (541 px up),
day and night, with no wording change and disease pages untouched.
"""

import datetime
import json
import re
import shutil
import subprocess

import pytest

from moonlight import api, protein_page
from test_protein_pages_pp2 import _client, built, element, helper  # noqa: F401

pytestmark = helper.MARKS

ROOT = helper.ROOT
FONT = ROOT / "web" / "fonts" / "space-grotesk-latin-wght-normal.woff2"
ADDRESSES = {"medicine": "/medicine/binimetinib", "protein": "/protein/nr3c1"}
PHONE_WIDTHS = (320, 340, 360, 390, 540)
DESKTOP_WIDTHS = (541, 1280)
WIDTHS = PHONE_WIDTHS + DESKTOP_WIDTHS
MODES = ("day", "night")

MEASURE = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const cfg = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const FONT = fs.readFileSync(process.argv[3]);
const SITE = "http://moonlight.test";

const READ = `(() => {
  const css = (el, p) => getComputedStyle(el)[p];
  const rect = (el) => {
    const b = el.getBoundingClientRect();
    return { t: Math.round((b.top + scrollY) * 10) / 10, b: Math.round((b.bottom + scrollY) * 10) / 10,
             l: Math.round(b.left * 10) / 10, r: Math.round(b.right * 10) / 10,
             w: Math.round(b.width * 10) / 10, h: Math.round(b.height * 10) / 10 };
  };
  const look = (el) => ({
    text: el.textContent.trim(), size: css(el, "fontSize"), weight: css(el, "fontWeight"),
    line: css(el, "lineHeight"), color: css(el, "color"),
    deco: css(el, "textDecorationLine"), thickness: css(el, "textDecorationThickness"),
    offset: css(el, "textUnderlineOffset"),
    borderTop: css(el, "borderTopWidth"), borderBottom: css(el, "borderBottomWidth"),
    borderColor: css(el, "borderTopColor"), radius: css(el, "borderTopLeftRadius"),
    bg: css(el, "backgroundColor"), box: rect(el)
  });
  const row = document.querySelector("#found > .page-actions");
  const crumbs = [...document.querySelectorAll(".crumbs li")]
    .filter(li => li.getBoundingClientRect().width > 1 && li.getBoundingClientRect().height > 1);
  const lastCrumb = crumbs[crumbs.length - 1];
  const kind = document.getElementById("kind");
  const h1 = document.querySelector("h1");
  return {
    pos: css(row, "position"),
    gap: css(row, "columnGap"),
    marginTop: css(row, "marginTop"),
    rowBox: rect(row),
    print: look(row.querySelector("button")),
    search: look(row.querySelector("a.new-search")),
    crumbBox: lastCrumb ? rect(lastCrumb) : null,
    kindBox: kind ? rect(kind) : null,
    h1Box: h1 ? rect(h1) : null,
    overflow: document.documentElement.scrollWidth > innerWidth
  };
})()`;

(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const mode of cfg.modes) {
    for (const width of cfg.widths) {
      const ctx = await browser.newContext({
        viewport: { width, height: 800 },
        colorScheme: mode === "night" ? "dark" : "light"
      });
      for (const [name, html] of Object.entries(cfg.pages)) {
        const page = await ctx.newPage();
        await page.route("**/*", route => {
          const url = route.request().url();
          if (url.endsWith(".woff2")) return route.fulfill({ contentType: "font/woff2", body: FONT });
          if (url.startsWith(SITE + "/page")) return route.fulfill({ contentType: "text/html; charset=utf-8", body: html });
          return route.abort();
        });
        await page.goto(SITE + "/page");
        await page.evaluate(() => document.fonts.ready);
        out[`${name}@${width}@${mode}`] = await page.evaluate(READ);
        await page.close();
      }
      await ctx.close();
    }
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(err => { console.error(err); process.exit(1); });
"""


def test_protein_page_uses_top_actions_and_340px_crumb_space(built, monkeypatch):
    client = _client(built, monkeypatch)
    page = client.get("/protein/nr3c1").text
    block = element(page, "page-actions")
    opening = block.split(">", 1)[0]
    assert 'class="page-actions top-actions"' in opening
    assert f'id="print-page" hidden>{protein_page.PRINT}</button>' in block
    assert f'<a class="ghost-btn new-search" href="/">{protein_page.NEW_SEARCH}</a>' in block
    assert "#found>.page-actions.top" not in protein_page.PROTEIN_CSS
    assert re.search(
        r"@media\(max-width:340px\)\{\s*body:has\(\.top-actions \.ghost-btn\):has\(\.prot-head\)\s*\.crumbs\{margin-bottom:44px\}\s*\}",
        protein_page.PROTEIN_CSS,
    )


def test_disease_pages_are_untouched(built, monkeypatch, no_hidden_trials):
    client = _client(built, monkeypatch, on=False, medicines_on=False)
    monkeypatch.setattr(api, "_today", lambda: datetime.date(2026, 12, 3))
    before = json.loads(helper.BEFORE.read_text(encoding="utf-8"))
    for address, wanted in before.items():
        r = client.get(address)
        assert r.status_code == 200
        assert helper.sha(r.text) == wanted, address


@pytest.fixture(scope="module")
def laid_out(built, tmp_path_factory):  # noqa: F811
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    with pytest.MonkeyPatch.context() as mp:
        client = _client(built, mp)
        pages = {}
        for kind, address in ADDRESSES.items():
            response = client.get(address)
            assert response.status_code == 200, (address, response.status_code)
            pages[kind] = response.text
    folder = tmp_path_factory.mktemp("btn1")
    cfg = {"pages": pages, "widths": list(WIDTHS), "modes": list(MODES)}
    (folder / "cfg.json").write_text(json.dumps(cfg), encoding="utf-8")
    (folder / "measure.js").write_text(MEASURE, encoding="utf-8")
    run = subprocess.run([node, str(folder / "measure.js"), str(folder / "cfg.json"), str(FONT)],
                         capture_output=True, text=True, timeout=600)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


STYLE_FIELDS = ("text", "size", "weight", "line", "color", "deco", "thickness", "offset",
                "borderTop", "borderBottom", "borderColor", "radius", "bg")


@pytest.mark.parametrize("width", PHONE_WIDTHS)
@pytest.mark.parametrize("mode", MODES)
def test_on_phones_protein_matches_medicine_as_underlined_links(laid_out, width, mode):
    med = laid_out[f"medicine@{width}@{mode}"]
    prot = laid_out[f"protein@{width}@{mode}"]
    assert prot["pos"] == med["pos"] == "absolute"
    assert not prot["overflow"]
    for item in ("print", "search"):
        p, m = prot[item], med[item]
        for field in STYLE_FIELDS:
            assert p[field] == m[field], (width, mode, item, field, p[field], m[field])
        assert p["deco"] == "underline"
        assert p["borderTop"] == "0px" and p["borderBottom"] == "0px"
        assert p["bg"] == "rgba(0, 0, 0, 0)"
        assert p["box"]["h"] >= 44
    if width > 340:
        assert prot["rowBox"]["l"] >= prot["crumbBox"]["r"], (width, prot["rowBox"], prot["crumbBox"])
    else:
        assert prot["rowBox"]["t"] >= prot["crumbBox"]["b"] - 1, (width, prot["rowBox"], prot["crumbBox"])
        assert prot["kindBox"]["t"] >= prot["rowBox"]["b"] - 1, (width, prot["kindBox"], prot["rowBox"])


@pytest.mark.parametrize("width", DESKTOP_WIDTHS)
@pytest.mark.parametrize("mode", MODES)
def test_on_desktop_protein_matches_medicine_as_boxed_buttons(laid_out, width, mode):
    med = laid_out[f"medicine@{width}@{mode}"]
    prot = laid_out[f"protein@{width}@{mode}"]
    assert prot["pos"] == med["pos"] == "static"
    assert prot["gap"] == med["gap"] and prot["marginTop"] == med["marginTop"]
    assert not prot["overflow"]
    assert prot["rowBox"]["t"] >= prot["h1Box"]["b"], (width, prot["rowBox"], prot["h1Box"])
    for item in ("print", "search"):
        p, m = prot[item], med[item]
        for field in STYLE_FIELDS:
            assert p[field] == m[field], (width, mode, item, field, p[field], m[field])
        assert p["deco"] == "none"
        assert p["borderTop"] == "1px" and p["borderBottom"] == "1px"
        assert p["radius"] == "9px"
        assert p["box"]["h"] >= 44
