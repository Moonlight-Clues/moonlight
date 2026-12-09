"""Ticket SHARE1. A Share button beside Print this page, on disease, medicine and protein pages.

The new public words are UNSIGNED: "Share" and "Link copied".
Nothing is sent anywhere. No outside script. The address shared is the canonical one,
with no query and no fragment. Where the browser has no navigator.share, the address
is copied and the button says "Link copied" for 2 seconds.

Saved pages and a real browser (node with playwright). No network.
"""

import json
import os
import pathlib
import re
import shutil
import subprocess

import pytest
import ui3_restore  # ticket UI3 (tests/ui3_restore.py)

from moonlight import disease_page, medicine_page

import test_medicine_pages_med3 as med3
import test_protein_pages_pp2 as pp2
from test_medicine_pages_med3 import RECORD, _row  # noqa: E402
from test_protein_pages_pp2 import built  # noqa: E402,F401  (the small site: disease, medicine, protein)

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOME = ROOT / "web" / "index.html"
FONT = ROOT / "web" / "fonts" / "space-grotesk-latin-wght-normal.woff2"
WIDTHS = (320, 390, 1440)
MODES = ("day", "night")
ADDRESSES = {"disease": "/disease/pulmonary-arterial-hypertension",
             "medicine": "/medicine/sildenafil",
             "protein": "/protein/nr3c1"}


def without_share(page: str) -> str:
    """The page with SHARE1's pieces taken out: as it was drawn before this ticket."""
    page = ui3_restore.restore(page)  # UI3: Share's CSS and script as SHARE1 drew them (tests/ui3_restore.py)
    css, script = ui3_restore.OLD_CSS, ui3_restore.OLD_SCRIPT
    foot, top = disease_page.share_button("share-page"), disease_page.share_button("share-page-top")
    assert page.count(css) == 1, "SHARE1 css, once"
    assert page.count(script) == 1, "SHARE1 script, once"
    assert page.count(foot) == 1, "the Share button, once in the row"
    page = page.replace(css, "", 1).replace(script, "", 1).replace(foot, "", 1)
    assert page.count(top) <= 1
    page = page.replace(top, "", 1)
    assert "share-page" not in page and "navigator.share" not in page
    assert disease_page.LINK_COPIED not in page
    return page


def _rows(page: str):
    return re.findall(r'<div class="page-actions\b[^"]*"[^>]*>.*?</div>', page)


def test_the_new_words_are_the_two_unsigned_labels():
    assert disease_page.SHARE == "Share"
    assert disease_page.LINK_COPIED == "Link copied"


def test_share_sits_in_the_row_hidden_until_a_script_runs():
    top = disease_page.top_actions()
    assert top.index('id="print-page-top"') < top.index('id="share-page-top" hidden') < top.index("new-search")
    assert "ghost-btn" in top and disease_page.SHARE in top
    # A medicine page: the same button on the top row and at the foot, both hidden in the HTML.
    page = medicine_page.render(_row(), RECORD)
    rows = _rows(page)
    assert len(rows) == 2
    for row in rows:
        assert "ghost-btn" in row and f">{disease_page.SHARE}</button>" in row
        assert " hidden>" in row.split(disease_page.SHARE)[0]
        assert row.index("print-page") < row.index("share-page") < row.index("new-search")
    assert page.count(disease_page.share_script()) == 1
    assert page.count(disease_page.SHARE_CSS) == 1
    link = re.search(r'<link rel="canonical" href="([^"]+)">', page).group(1)
    assert "?" not in link and "tab=" not in link


def test_the_script_shares_the_canonical_address_and_sends_nothing():
    script = disease_page.share_script()
    assert "navigator.share" in script and "navigator.clipboard" in script
    assert 'link[rel="canonical"]' in script
    assert 'url.search=""' in script and 'url.hash=""' in script
    assert "2000" in script
    assert json.dumps(disease_page.SHARE) in script and json.dumps(disease_page.LINK_COPIED) in script
    assert "fetch(" not in script and "XMLHttpRequest" not in script and "sendBeacon" not in script
    assert "location.search" not in script and "http://" not in script and "https://" not in script
    # Print already hides the whole actions row, so Share is not on paper.
    assert "@media print{.page-actions{display:none!important}}" in disease_page.NEW_CSS
    assert "min-width:44px;min-height:44px" in disease_page.SHARE_CSS
    assert "@media(max-width:540px)" in disease_page.SHARE_CSS
    assert "top:48px;right:auto;left:0" in disease_page.SHARE_CSS


def test_the_home_page_header_and_footer_are_untouched():
    home = HOME.read_text(encoding="utf-8")
    assert "share-page" not in home and "navigator.share" not in home
    for name in ("home_page.py", "site_chrome.py"):
        text = (ROOT / "moonlight" / name).read_text(encoding="utf-8")
        assert "share-page" not in text and "navigator.share" not in text, name


# ---------------------------------------------------------------- browser


def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


MEASURE = r"""
"use strict";
const fs = require("fs");
const { chromium } = require("playwright");
const pages = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const FONT = fs.readFileSync(process.argv[3]);
const SHOTS = process.argv[4];
const SITE = "http://moonlight.test";
const WIDTHS = [320, 390, 1440];
const MODES = ["day", "night"];

const READ = `(() => {
  function overlaps(a, b) {
    if (!a || !b || a.width < 2 || a.height < 2 || b.width < 2 || b.height < 2) return false;
    return a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1;
  }
  const box = (el) => {
    if (!el) return null;
    const r = el.getBoundingClientRect();
    return { w: r.width, h: r.height, top: r.top, left: r.left, right: r.right, bottom: r.bottom,
             text: (el.textContent || "").trim(), hidden: el.hidden === true };
  };
  const shares = [...document.querySelectorAll("#share-page,#share-page-top")].filter(el => !el.hidden);
  const out = { shares: shares.map(box),
    overflow: document.documentElement.scrollWidth > window.innerWidth + 1,
    scroll: document.documentElement.scrollWidth, inner: window.innerWidth };
  out.hits = shares.map(el => {
    const root = document.documentElement;
    const prev = root.style.scrollBehavior;
    root.style.scrollBehavior = "auto";
    el.scrollIntoView({block: "center", inline: "nearest", behavior: "auto"});
    root.style.scrollBehavior = prev;
    const r = el.getBoundingClientRect();
    const points = [[r.left + 4, r.top + 4], [r.right - 4, r.top + 4], [r.left + 4, r.bottom - 4],
      [r.right - 4, r.bottom - 4], [(r.left + r.right) / 2, (r.top + r.bottom) / 2]];
    const misses = [];
    const ok = points.every(([x, y]) => {
      const hit = document.elementFromPoint(x, y);
      const good = hit === el || (hit && el.contains(hit));
      if (!good) misses.push({ x: Math.round(x), y: Math.round(y),
        tag: hit ? hit.tagName : "", id: hit ? hit.id : "", cls: hit ? String(hit.className).slice(0, 80) : "" });
      return good;
    });
    return ok ? true : misses;
  });
  const h1 = document.querySelector("h1");
  const kind = document.querySelector(".kind");
  const crumbs = [...document.querySelectorAll(".crumbs a")].map(a => a.getBoundingClientRect());
  out.overlap = shares.some(el => {
    const r = el.getBoundingClientRect();
    return overlaps(r, h1 && h1.getBoundingClientRect()) || overlaps(r, kind && kind.getBoundingClientRect())
      || crumbs.some(c => overlaps(r, c));
  });
  const print = document.querySelector("#print-page-top") || document.querySelector("#print-page");
  const share = shares[0];
  const css = (el, p) => el ? getComputedStyle(el)[p] : "";
  out.look = share && print ? {
    shareSize: css(share, "fontSize"), printSize: css(print, "fontSize"),
    shareWeight: css(share, "fontWeight"), printWeight: css(print, "fontWeight"),
    shareColor: css(share, "color"), printColor: css(print, "color"),
    shareFamily: css(share, "fontFamily"), printFamily: css(print, "fontFamily")
  } : null;
  return out;
})()`;

(async () => {
  const browser = await chromium.launch();
  const out = { layout: {}, share: {}, copy: {}, off: {}, print: {} };
  for (const name of Object.keys(pages)) {
    for (const width of WIDTHS) for (const mode of MODES) {
      const context = await browser.newContext({
        viewport: { width, height: 800 },
        colorScheme: mode === "night" ? "dark" : "light",
        deviceScaleFactor: 1
      });
      await context.addInitScript((night) => {
        try { localStorage.setItem("moonlight-theme", night ? "dark" : "light"); } catch (e) {}
      }, mode === "night");
      await context.route("**/*", route => {
        const url = route.request().url();
        if (url.endsWith(".woff2")) return route.fulfill({ contentType: "font/woff2", body: FONT });
        if (url.startsWith(SITE + "/page")) return route.fulfill({ contentType: "text/html; charset=utf-8", body: pages[name] });
        return route.abort();
      });
      const page = await context.newPage();
      const asked = [];
      page.on("request", req => { if (!req.url().startsWith(SITE + "/page") && !req.url().endsWith(".woff2")) asked.push(req.url()); });
      await page.goto(SITE + "/page");
      await page.evaluate("document.fonts.ready");
      await page.waitForTimeout(100);
      const key = name + "@" + width + "@" + mode;
      out.layout[key] = await page.evaluate(READ);
      await page.evaluate("window.scrollTo(0,0)");
      if (SHOTS && SHOTS !== "-" && (width === 390 || width === 1440)) {
        fs.mkdirSync(SHOTS, { recursive: true });
        await page.screenshot({ path: SHOTS + "/" + name + "-" + width + "-" + mode + ".png" });
      }
      await context.close();
      out.layout[key].stray = asked.length;
    }
    // Share uses the canonical address. A query on that link is dropped.
    {
      const context = await browser.newContext({ viewport: { width: 390, height: 800 } });
      await context.addInitScript(() => { try { localStorage.setItem("moonlight-theme", "light"); } catch (e) {} });
      await context.route("**/*", route => {
        const url = route.request().url();
        if (url.endsWith(".woff2")) return route.fulfill({ contentType: "font/woff2", body: FONT });
        if (url.startsWith(SITE + "/page")) return route.fulfill({ contentType: "text/html; charset=utf-8", body: pages[name] });
        return route.abort();
      });
      const page = await context.newPage();
      const during = [];
      await page.goto(SITE + "/page");
      page.on("request", req => during.push(req.url()));
      const shared = await page.evaluate(() => {
        const link = document.querySelector('link[rel="canonical"]');
        const clean = link.getAttribute("href").split("#")[0].split("?")[0];
        link.setAttribute("href", clean + "?tab=trials&from=share#tabs");
        window.__shared = null;
        navigator.share = (data) => { window.__shared = data; return Promise.resolve(); };
        const button = document.querySelector("#share-page-top") || document.querySelector("#share-page");
        button.click();
        return { shared: window.__shared, title: document.title, clean: new URL(clean, document.baseURI).href };
      });
      out.share[name] = { shared, during: during.length };
      await page.evaluate(() => {
        navigator.share = undefined;
        window.__copied = null;
        if (!navigator.clipboard) navigator.clipboard = {};
        navigator.clipboard.writeText = (text) => { window.__copied = text; return Promise.resolve(); };
        const button = document.querySelector("#share-page-top") || document.querySelector("#share-page");
        button.click();
      });
      const copied = await page.evaluate(() => {
        const button = document.querySelector("#share-page-top") || document.querySelector("#share-page");
        return { text: button.textContent, copied: window.__copied };
      });
      await page.waitForTimeout(2100);
      const back = await page.evaluate(() => {
        const button = document.querySelector("#share-page-top") || document.querySelector("#share-page");
        return button.textContent;
      });
      out.copy[name] = { copied, back };
      await context.close();
    }
    // No script: the button is in the row and stays hidden.
    {
      const context = await browser.newContext({ viewport: { width: 390, height: 800 }, javaScriptEnabled: false });
      await context.route("**/*", route => {
        const url = route.request().url();
        if (url.endsWith(".woff2")) return route.fulfill({ contentType: "font/woff2", body: FONT });
        if (url.startsWith(SITE + "/page")) return route.fulfill({ contentType: "text/html; charset=utf-8", body: pages[name] });
        return route.abort();
      });
      const page = await context.newPage();
      await page.goto(SITE + "/page");
      const loc = page.locator("#share-page, #share-page-top");
      const count = await loc.count();
      let hidden = true, shown = false;
      for (let i = 0; i < count; i++) {
        const one = loc.nth(i);
        if (!(await one.isHidden())) hidden = false;
        const box = await one.boundingBox();
        if (box && box.height > 0) shown = true;
      }
      out.off[name] = { count, hidden, shown };
      await context.close();
    }
  }
  // Paper hides the button.
  {
    const context = await browser.newContext({ viewport: { width: 390, height: 800 } });
    await context.addInitScript(() => { try { localStorage.setItem("moonlight-theme", "light"); } catch (e) {} });
    await context.route("**/*", route => {
      const url = route.request().url();
      if (url.endsWith(".woff2")) return route.fulfill({ contentType: "font/woff2", body: FONT });
      if (url.startsWith(SITE + "/page")) return route.fulfill({ contentType: "text/html; charset=utf-8", body: pages.disease });
      return route.abort();
    });
    const page = await context.newPage();
    await page.goto(SITE + "/page");
    await page.emulateMedia({ media: "print" });
    out.print = await page.evaluate(() => {
      const el = document.querySelector("#share-page-top") || document.querySelector("#share-page");
      const r = el.getBoundingClientRect();
      return { h: r.height, display: getComputedStyle(el).display };
    });
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(error => { console.error(error); process.exit(1); });
"""


@pytest.fixture(scope="module")
def measured(built, tmp_path_factory):  # noqa: F811
    node = _node()
    with pytest.MonkeyPatch.context() as mp:
        client = pp2._client(built, mp)
        pages = {}
        for kind, address in ADDRESSES.items():
            response = client.get(address)
            assert response.status_code == 200, (address, response.status_code)
            pages[kind] = response.text
    for kind, page in pages.items():
        assert "share-page" in page, kind
        rows = _rows(page)
        assert rows, kind
        assert any(disease_page.SHARE in row and "share-page" in row for row in rows), kind
    folder = tmp_path_factory.mktemp("share1")
    (folder / "pages.json").write_text(json.dumps(pages), encoding="utf-8")
    (folder / "measure.js").write_text(MEASURE, encoding="utf-8")
    shots = os.environ.get("SHARE1_SHOTS", "-")
    run = subprocess.run([node, str(folder / "measure.js"), str(folder / "pages.json"), str(FONT), shots],
                         capture_output=True, text=True, timeout=900)
    assert run.returncode == 0, run.stderr
    found = json.loads(run.stdout)
    found["html"] = pages
    return found


@pytest.mark.parametrize("kind", list(ADDRESSES))
def test_each_page_has_share_in_the_actions_row_and_hides_it_without_a_script(measured, kind):
    page = measured["html"][kind]
    assert f">{disease_page.SHARE}</button>" in page
    assert " hidden>" in page
    off = measured["off"][kind]
    assert off["count"] >= 1 and off["hidden"] is True and off["shown"] is False


@pytest.mark.parametrize("kind", list(ADDRESSES))
@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("mode", MODES)
def test_the_share_button_is_a_44_px_target_and_the_page_does_not_scroll_sideways(measured, kind, width, mode):
    one = measured["layout"][f"{kind}@{width}@{mode}"]
    assert one["overflow"] is False, (one["scroll"], one["inner"])
    assert one["shares"], "Share stays hidden"
    for box, hit in zip(one["shares"], one["hits"]):
        assert box["w"] >= 44 and box["h"] >= 44, box
        assert hit is True, (box, hit)
        assert box["text"] == "Share"
    assert one["overlap"] is False
    look = one["look"]
    assert look["shareSize"] == look["printSize"]
    assert look["shareWeight"] == look["printWeight"]
    assert look["shareColor"] == look["printColor"]
    assert look["shareFamily"] == look["printFamily"]


@pytest.mark.parametrize("kind", list(ADDRESSES))
def test_share_uses_the_canonical_address_and_copies_it_when_share_is_missing(measured, kind):
    shared = measured["share"][kind]
    assert shared["during"] == 0  # the click sends nothing
    got = shared["shared"]["shared"]
    assert got["title"] == shared["shared"]["title"]
    assert got["url"] == shared["shared"]["clean"]
    assert "?" not in got["url"] and "#" not in got["url"] and "tab=" not in got["url"]
    assert set(got) == {"title", "url"}
    copied = measured["copy"][kind]
    assert copied["copied"]["text"] == "Link copied"
    assert copied["copied"]["copied"] == shared["shared"]["clean"]
    assert copied["back"] == "Share"


def test_print_hides_the_share_button(measured):
    assert measured["print"]["h"] == 0 or measured["print"]["display"] == "none"


def test_night_view_changes_the_button_colour(measured):
    day = measured["layout"]["disease@1440@day"]["look"]["shareColor"]
    night = measured["layout"]["disease@1440@night"]["look"]["shareColor"]
    assert day != night
