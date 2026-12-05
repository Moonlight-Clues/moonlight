"""Ticket HP-8. "Night sky" on the new home page (HP2 study), behind HOME_SKY_ENABLED.

EXAMPLE (each line below is a test; saved files only, no network):
- Sky off (HOME_V2_ENABLED on): the home page is exactly HP-4's page.
- Sky on but HOME_V2_ENABLED off: today's page, byte for byte. The sky works only with design A.
- Sky on: design A's parts, order and every word stay; no new words (the moon has none).
- Sky on: the headline, its line, the box's label, the box and the guide line sit in one navy block; the
  rows and trust lines are below it. The block is the site's navy by day (#101F31) and the night band by
  night (#0D1626); every text colour on it passes 4.5:1, and the box keeps its own fill.
- Sky on: tonight's moon is drawn by the server for the moment of the request (UTC).
- Motion: only the lit part fades in, once, 0.8 s; none with reduced motion; nothing loops; no script.
- Print: every sky rule is for screens; the moon does not print.
- Caching unchanged: the page is built per request and shared caches keep it 10 minutes.
- Only colours the site already has.
"""

import datetime as dt
import pathlib
import re

import pytest
from fastapi.testclient import TestClient

from moonlight import api, disease_index, home_page, moon, protein_shape

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = ROOT / "web" / "index.html"
NOW = dt.datetime(2026, 12, 5, 6, 30, tzinfo=dt.timezone.utc)

DISEASES = disease_index.Index([{"slug": "asthma", "name": "Asthma", "also_called": []}], "26.09")
MEDICINES = disease_index.Index([{"slug": "aspirin", "name": "Aspirin", "also_called": []}], "26.09")


@pytest.fixture
def site(monkeypatch):
    monkeypatch.setattr(api, "_index", DISEASES)
    monkeypatch.setattr(api, "_medicine_index", MEDICINES)
    monkeypatch.setattr(api, "_now_utc", lambda: NOW)
    monkeypatch.setenv(api.MEDICINE_PAGES_SETTING, "1")
    monkeypatch.delenv(protein_shape.SETTING, raising=False)

    def make(home_v2: bool, sky: bool) -> TestClient:
        for setting, on in ((api.HOME_V2_SETTING, home_v2), (api.HOME_SKY_SETTING, sky)):
            if on:
                monkeypatch.setenv(setting, "1")
            else:
                monkeypatch.delenv(setting, raising=False)
        api.forget_answers()
        return TestClient(api.app, follow_redirects=False)
    yield make
    api.forget_answers()


def _text(html: str) -> str:
    html = re.sub(r"<style.*?</style>|<script.*?</script>", " ", html, flags=re.S)
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def _home(page: str) -> str:
    start = page.index('<section id="home"')
    return page[start:page.index("</section>", start)]


def _sky(page: str) -> str:
    home = _home(page)
    start = home.index('<div class="home-sky">')
    return home[start:home.index("<!-- /home-sky -->")]


def _luminance(hex_colour: str) -> float:
    channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a: str, b: str) -> float:
    la, lb = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# ------------------------------------------------------------------ switches

def test_sky_off_the_home_page_is_exactly_hp4s(site):
    hp4 = site(True, False).get("/").text
    page = home_page.render(PAGE.read_text(encoding="utf-8"), api._home_rows(), proteins=False)
    assert "home-sky" not in hp4 and "home-moon" not in hp4
    assert home_page.render(PAGE.read_text(encoding="utf-8"), api._home_rows(), proteins=False, moon_svg=None) == page


def test_sky_on_without_home_v2_is_todays_page(site):
    assert site(False, True).get("/").text == site(False, False).get("/").text


# ------------------------------------------------------------------ words and order

def test_sky_on_every_word_and_its_order_stay(site):
    hp4, sky = site(True, False).get("/").text, site(True, True).get("/").text
    assert _text(_home(sky)) == _text(_home(hp4))
    assert _text(sky) == _text(hp4)


def test_sky_on_the_sky_holds_the_headline_line_label_box_and_guide_line_and_not_the_rows(site):
    page = site(True, True).get("/").text
    sky = _sky(page)
    for part in ("<h1>", '<label for="disease-search"', 'class="search-box"', 'class="guide-line"'):
        assert part in sky, part
    for part in ('class="home-label"', 'class="home-rows"', 'class="home-trust"'):
        assert part not in sky and part in _home(page), part
    assert sky.index('class="home-moon"') < sky.index("<h1>")  # above it on a phone; beside it wide


def test_sky_on_the_moon_is_drawn_by_the_server_for_this_moment(site):
    sky = _sky(site(True, True).get("/").text)
    assert moon.svg(NOW) in sky
    assert 'aria-hidden="true"' in sky.split('class="home-moon"')[1].split(">")[0]


def test_the_server_uses_the_time_of_the_request_in_utc():
    before = dt.datetime.now(dt.timezone.utc)
    now = api._now_utc()
    assert now.tzinfo is not None and now.utcoffset() == dt.timedelta(0)
    assert before <= now <= dt.datetime.now(dt.timezone.utc)


# ------------------------------------------------------------------ colours

def _rules(page: str):
    css = page[page.index('<style id="home-sky">'):]
    css = css[:css.index("</style>")]
    night = page[page.index('<style id="night"'):]
    night = night[:night.index("</style>")]
    return css, night[night.index("/* Ticket HP-8"):]


def test_the_sky_is_the_sites_navy_by_day_and_the_night_band_by_night(site):
    css, night = _rules(site(True, True).get("/").text)
    assert re.search(r"\.home-sky\{[^}]*background:#101F31", css)
    assert re.search(r"\.home-sky\{[^}]*background:var\(--night-band\)", night)
    assert "--night-band:#0D1626" in PAGE.read_text(encoding="utf-8")


SKY_DAY, SKY_NIGHT = "#101F31", "#0D1626"


@pytest.mark.parametrize("selector", ["h1", ".intro p", "label", ".guide-line", ".guide-line a"])
def test_all_text_on_the_sky_passes_4_5_to_1(site, selector):
    css, night = _rules(site(True, True).get("/").text)
    for rules, sky in ((css, SKY_DAY), (night, SKY_NIGHT)):
        found = re.search(r"\.home-sky " + re.escape(selector) + r"(?:,[^{]*)?\{[^}]*color:(#[0-9A-Fa-f]{6})", rules) \
            or re.search(r",\s*\.home-sky " + re.escape(selector) + r"\{[^}]*color:(#[0-9A-Fa-f]{6})", rules)
        assert found, (selector, sky)
        assert contrast(found.group(1), sky) >= 4.5, (selector, found.group(1), sky)


def test_the_box_keeps_its_own_fill(site):
    css, night = _rules(site(True, True).get("/").text)
    assert ".search-box" not in re.sub(r"\.search-box:focus-within", "", css + night)


def test_only_colours_the_site_already_has(site):
    page = site(True, True).get("/").text
    css, night = _rules(page)
    svg = moon.svg(NOW)
    before = PAGE.read_text(encoding="utf-8").upper()
    for colour in set(re.findall(r"#[0-9A-Fa-f]{6}\b", css + night + svg)):
        assert colour.upper() in before, colour


# ------------------------------------------------------------------ type

def test_the_headline_is_35_px_on_a_phone_and_56_at_1280_heavier_and_tighter(site):
    css, _ = _rules(site(True, True).get("/").text)
    assert re.search(r"#home h1\{font-size:35px;[^}]*font-weight:700;[^}]*letter-spacing:-\.035em", css)
    wide = re.search(r"@media screen and \(min-width:760px\)\{#home h1\{font-size:clamp\(35px,([\d.]+)vw,56px\)\}", css)
    assert wide and abs(float(wide.group(1)) * 12.8 - 56) < 0.1  # 56 px at 1280


# ------------------------------------------------------------------ motion, print

def test_only_the_lit_part_fades_in_once_and_never_with_reduced_motion(site):
    page = site(True, True).get("/").text
    css, night = _rules(page)
    animated = re.findall(r"([^{}]+)\{[^{}]*animation:([^;}]+)", css + night)
    assert [(sel.strip(), how.strip()) for sel, how in animated] == [(".home-moon-lit", "home-moon-in .8s ease-out")]
    assert "@media screen and (prefers-reduced-motion:no-preference){.home-moon-lit{animation:" in css
    assert "infinite" not in css and "alternate" not in css
    assert "@keyframes home-moon-in{from{opacity:0}}" in css  # ends at the drawn, lit state
    assert 'opacity' not in moon.svg(NOW)  # without the style sheet, it shows lit


def test_no_script_is_added(site):
    hp4, sky = site(True, False).get("/").text, site(True, True).get("/").text
    assert sky.count("<script") == hp4.count("<script")


def test_the_sky_does_not_print(site):
    css, night = _rules(site(True, True).get("/").text)
    body = css[css.index(">") + 1:].strip()
    assert body.startswith("/* Ticket HP-8")
    outside = re.sub(r"@media screen[^{]*\{(?:[^{}]*\{[^}]*\})*[^{}]*\}", "", body.split("*/", 1)[1])
    assert re.sub(r"@keyframes home-moon-in\{from\{opacity:0\}\}", "", outside).strip() == \
        "@media print{.home-moon{display:none!important}}"
    assert 'media="screen and (prefers-color-scheme: dark)"' in PAGE.read_text(encoding="utf-8")  # night: screen only


def test_the_cache_is_unchanged(site):
    answer = site(True, True).get("/")
    assert answer.headers["Cache-Control"] == "public, max-age=0, s-maxage=600"


def test_if_the_night_rules_are_missing_the_page_is_hp4s_not_half_a_sky():
    page = PAGE.read_text(encoding="utf-8").replace('<style id="night"', '<style id="nite"')
    rows = home_page.rows(1, None)
    assert home_page.render(page, rows, False, moon_svg=moon.svg(NOW)) == home_page.render(page, rows, False)


# ------------------------------------------------------------------ in a real browser (skipped without node + playwright)

BROWSER = r"""
"use strict";
const fs = require("fs"), path = require("path");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[1], "utf-8"), FONTS = process.argv[2];
(async () => {
  const browser = await chromium.launch();
  const out = [];
  for (const [w, h] of [[360, 780], [390, 844], [1280, 800], [1536, 864]]) {
    for (const scheme of ["light", "dark"]) {
      for (const motion of ["no-preference", "reduce"]) {
        const page = await browser.newPage({ viewport: { width: w, height: h }, colorScheme: scheme, reducedMotion: motion });
        await page.route("**/*", route => {
          const url = new URL(route.request().url());
          if (url.pathname === "/") return route.fulfill({ contentType: "text/html", body: PAGE });
          if (url.pathname.startsWith("/fonts/"))
            return route.fulfill({ contentType: "font/woff2", body: fs.readFileSync(path.join(FONTS, path.basename(url.pathname))) });
          return route.abort();
        });
        await page.goto("http://moonlight.test/");
        await page.evaluate(() => document.fonts.ready);
        out.push(Object.assign({ w, h, scheme, motion }, await page.evaluate(() => {
          const rgb = t => t.match(/\d+(\.\d+)?/g).slice(0, 3).map(Number);
          const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
                             return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
          const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
          const sky = document.querySelector(".home-sky"), h1 = document.querySelector("#home h1");
          const back = rgb(getComputedStyle(sky).backgroundColor);
          const texts = [...sky.querySelectorAll("h1, .intro p, label, .guide-line, .guide-line a")]
            .map(el => ratio(rgb(getComputedStyle(el).color), back));
          const cs = getComputedStyle(h1);
          return {
            boxBottom: document.querySelector("#home .search-box").getBoundingClientRect().bottom,
            h1Size: cs.fontSize, h1Lines: Math.round(h1.getBoundingClientRect().height / parseFloat(cs.lineHeight)),
            sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth,
            skyBack: getComputedStyle(sky).backgroundColor, minContrast: Math.min(...texts),
            animations: document.getAnimations().map(a => a.effect.target.getAttribute("class") + " " + a.effect.getTiming().duration + " " + a.effect.getTiming().iterations),
          };
        })));
        await page.close();
      }
    }
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(problem => { console.error(problem); process.exit(1); });
"""


@pytest.fixture(scope="module")
def measured(tmp_path_factory):
    import json
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    page = home_page.render(PAGE.read_text(encoding="utf-8"),
                            home_page.rows(3273, 3388), proteins=False, moon_svg=moon.svg(NOW))
    page_file = tmp_path_factory.mktemp("hp8") / "home.html"
    page_file.write_text(page, encoding="utf-8")
    run = subprocess.run([node, "-e", BROWSER, str(page_file), str(ROOT / "web" / "fonts")],
                         capture_output=True, text=True, timeout=300, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_in_a_browser_the_box_is_inside_the_first_screen_at_390_by_844(measured):
    for m in measured:
        if (m["w"], m["h"]) == (390, 844):
            assert m["boxBottom"] <= 844, m


def test_in_a_browser_the_headline_is_35_then_56_px_on_at_most_three_lines(measured):
    for m in measured:
        assert m["h1Size"] == ("35px" if m["w"] < 760 else "56px"), m
        assert m["h1Lines"] <= 3, m


def test_in_a_browser_nothing_scrolls_sideways(measured):
    assert not any(m["sideways"] for m in measured)


def test_in_a_browser_the_sky_is_navy_and_every_word_on_it_passes_4_5_to_1(measured):
    for m in measured:
        assert m["skyBack"] == ("rgb(16, 31, 49)" if m["scheme"] == "light" else "rgb(13, 22, 38)"), m
        assert m["minContrast"] >= 4.5, m


def test_in_a_browser_only_the_crescent_moves_once_and_never_with_reduced_motion(measured):
    for m in measured:
        assert m["animations"] == ([] if m["motion"] == "reduce" else ["home-moon-lit 800 1"]), m
