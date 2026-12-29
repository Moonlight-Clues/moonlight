"""Ticket INV2 (MAIN 16, 20 Dec 2026). Fixes to the live /investors gate, seen on real phones and desktops.

1. The still paints at once (it is in the page) and stays until the live view has drawn; never an empty hero.
2. The live view in the still's own colours: night ground, slate ribbons, gold spheres; the gold at the still's size.
3. Reduced motion: the still alone, nothing on it that suggests movement or loading; any failure keeps the still.
4. The protein's label and line on the picture, in a dark panel at its lower left; the credit below the hero, small.
5-7. Desktop: one centred column of the site's width (1016 px, as /departments), the wordmark and the way back aligned
   to it, the hero a band of capped height, the door wholly inside the column, nothing over the gold.
8. One order at every width (MAIN 16 decision; research from ticket FTR3; engineering from ticket ENG1): catalog, research, record, readers, engineering, film, for the eye, keys and screen readers.
9. The wordmark links home, and "Back to Moonlight" at the top right, on the gate and on the page behind it.

The browser test at the end opens the gate in Chromium at 360, 390, 1280, 1440 and 1920 (and 390 with reduced motion)
and measures it; the model file is the saved one in fixtures/, never AlphaFold DB. No network.
"""

import base64
import html
import json
import pathlib
import re
import shutil
import subprocess

import pytest

from moonlight import investors

ROOT = pathlib.Path(__file__).resolve().parent.parent
CIF = ROOT / "fixtures" / "sci1d" / "AF-P04626-CA-v6.cif"
WORDS = {"name": "Moonlight", "cover": "Fake cover."}
COUNTS = {"diseases": 3111, "medicines": 2818, "proteins": 998}  # ticket POLISH1


def _gate():
    return investors.gate_html(counts=COUNTS)


def _hero_attrs():
    tag = re.search(r'<div class="hero" id="inv-hero"([^>]*)>', _gate()).group(1)
    return {k: html.unescape(v) for k, v in re.findall(r'\s(data-[a-z]+)="([^"]*)"', tag)}


def _harness(mode, tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    script = tmp_path / "view.js"
    script.write_text(investors.view_js(), encoding="utf-8")
    run = subprocess.run([node, str(ROOT / "tests" / "investors_gate_harness.js"), str(script), mode,
                          json.dumps(_hero_attrs())], capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


# ---- 1. the still paints at once and stays until the live view has drawn ------------------------------------------

def test_both_stills_are_in_the_page_itself_byte_for_byte():
    text = _gate()
    picture = re.search(r'<picture class="still">(.*?)</picture>', text, re.S).group(1)
    for name in (investors.HERO_DESKTOP, investors.HERO_PHONE):
        body = (investors.GATE_DIR / name).read_bytes()
        assert "data:image/webp;base64," + base64.b64encode(body).decode("ascii") in picture, name
    assert "/investors-gate/hero-" not in text  # no still waits on a second request
    assert 'decoding="sync"' in picture and 'loading="lazy"' not in picture
    csp = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]*)">', text).group(1)
    assert "img-src 'self' data:;" in csp


def test_the_hero_always_has_the_stills_ground_under_it():
    css = investors.GATE_STYLE
    assert ".hero{position:relative;overflow:hidden;background:var(--hero);" in css
    assert ".art{position:absolute;inset:0;background:var(--hero)}" in css
    assert ".live{position:absolute;inset:0;opacity:0;background:var(--hero)}" in css
    assert "--hero:#1B2A45" in css and investors.HERO_BG == "#1B2A45"


def test_hand_over_waits_two_frames_after_the_drawing(tmp_path):
    got = _harness("ok", tmp_path)
    assert got["handed"] is True
    assert got["rendersAtHanded"] >= 1  # drawn first
    assert got["rafAtHanded"] >= 2      # then two frames, then the crossfade


@pytest.mark.parametrize("mode", ["fail", "nocanvas", "lost"])
def test_live_view_that_cannot_start_never_takes_the_stills_place(mode, tmp_path):
    got = _harness(mode, tmp_path)
    assert got["handed"] is False and got["liveLeft"] == 0, got


def test_a_live_view_lost_after_the_hand_over_gives_the_still_back(tmp_path):
    got = _harness("lostlater", tmp_path)
    assert got["handedThenLost"] is True
    assert got["handed"] is False and got["liveLeft"] == 0
    assert got["failedClass"] is True  # the still comes straight back, with no fade
    assert ".hero.failed .still{transition:none}" in investors.GATE_STYLE


def test_lost_context_is_read_from_3dmols_own_renderer_and_watched():
    view = investors.view_js()
    live = view[view.index("function live(){"):]
    assert "r.isLost()" in live and "r.getContext()" in live and "gl.canvas.addEventListener(\"webglcontextlost\",fail)" in live
    assert "setInterval(" in live and "if(lost()){clearInterval(watch);fail()}" in live


# ---- 2. the live view in the still's colours ---------------------------------------------------------------------

def _rgb(hex_colour):
    return tuple(int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))


def test_live_view_colours_are_the_stills(tmp_path):
    got = _harness("ok", tmp_path)
    assert got["ground"] == [investors.HERO_BG, 1]
    assert got["finalCartoon"] == {"color": investors.LIVE_RIBBON}  # solid: no see-through, no confidence colours
    assert got["finalSphere"] == {"resi": [investors.SITE_RESIDUE], "color": investors.LIVE_GOLD}
    r, g, b = _rgb(investors.LIVE_RIBBON)
    assert b > r and b > g and max(r, g, b) < 140  # slate: a dark, blue-grey, never the pale "Show on the shape" grey
    r, g, b = _rgb(investors.LIVE_GOLD)
    assert r > 200 and g > 150 and b < 110
    assert got["slab"][0] == -8  # no ribbon drawn between the reader and the gold
    assert got["view"] is not None  # turned so the site faces the reader


def test_the_gold_size_is_measured_from_the_stills_themselves():
    from PIL import Image
    for name in (investors.HERO_DESKTOP, investors.HERO_PHONE):
        im = Image.open(investors.GATE_DIR / name).convert("RGB")
        px, (w, h) = im.load(), im.size
        xs, ys = [], []
        for y in range(0, h, 2):
            for x in range(0, w, 2):
                r, g, b = px[x, y]
                if r > 120 and r - b > 45:
                    xs.append(x)
                    ys.append(y)
        side = max(max(xs) - min(xs), max(ys) - min(ys))
        assert abs(side - investors.HERO_GOLD[w]) <= 4, (name, side)
    assert _hero_attrs()["data-gold"] == "780:325,1442:304"


# ---- 3. reduced motion: a finished picture ------------------------------------------------------------------------

def test_reduced_motion_asks_for_nothing_and_adds_nothing(tmp_path):
    got = _harness("reduce", tmp_path)
    assert got["requests"] == [] and got["scripts"] == [] and got["handed"] is False and got["liveLeft"] == 0


def test_the_gate_has_no_spinner_loading_state_or_turn_hint():
    text = _gate()
    hero = text[text.index('<div class="hero"'):text.index('<section class="door"')]
    for word in ("spinner", "aria-busy", "s3d-busy", "loading", "Loading", "drag", "Drag", "s3d-hint", "<button"):
        assert word not in hero, word
    css = investors.GATE_STYLE
    assert "@keyframes" not in css and "animation" not in css and "cursor:grab" not in css
    assert "@media (prefers-reduced-motion:reduce){.still{transition:none}}" in css
    view = investors.view_js()
    live = view[view.index("function live(){"):]
    assert live.index('matchMedia("(prefers-reduced-motion: reduce)").matches)return;') < live.index("make(")
    assert "W.loading" not in live and "s3d-busy" not in live


# ---- 4. the caption on the picture ------------------------------------------------------------------------------

def test_caption_is_inside_the_hero_and_its_line_is_shown_once():
    text = _gate()
    hero = text[text.index('<div class="hero"'):text.index('<section class="door"')]
    cap = re.search(r'<div class="cap">(.*?)</div>', hero).group(1)
    assert cap == ('<p class="label">{}</p><p class="cap-line"><span class="cap-live">{}</span>'
                   '<span class="cap-still">{}</span></p>').format(
        html.escape(investors.PROTEIN_LABEL), html.escape(investors.PROTEIN_LINE),
        html.escape(investors.PROTEIN_LINE_STILL))
    assert text.count(html.escape(investors.PROTEIN_LINE)) == 1
    assert text.count(html.escape(investors.PROTEIN_LABEL)) == 1
    credit = html.escape(investors.PROTEIN_CREDIT)
    assert text.count(credit) == 1 and credit not in hero
    main = text[text.index("<main>"):]
    assert main.index('<p class="credit">') < main.index('<section class="cover">')
    css = investors.GATE_STYLE
    assert ".cap{position:absolute;left:12px;bottom:12px;" in css and "background:rgba(10,22,40,.74)" in css


# ---- 5-7. desktop column and door ----------------------------------------------------------------------------------

def test_reduce_motion_caption_is_the_signed_still_line():
    assert investors.PROTEIN_LINE == ("ERBB2 (HER2), a receptor tyrosine kinase. Turn it. "
                                      "Gold marks Asp845, the catalytic residue of its kinase domain.")
    assert investors.PROTEIN_LINE_STILL == ("ERBB2 (HER2), a receptor tyrosine kinase. "
                                            "Gold marks Asp845, the catalytic residue of its kinase domain.")
    css = investors.GATE_STYLE
    assert ".cap-still{display:none}" in css
    assert "@media (prefers-reduced-motion:reduce){.cap-live{display:none}.cap-still{display:inline}}" in css


def test_desktop_uses_the_sites_own_column_and_a_capped_hero():
    css = investors.GATE_STYLE
    desk = css[css.index("@media (min-width:900px){"):]
    assert "--col:min(calc(100% - 64px),1016px)" in desk  # 1016 px, the width of /departments' column
    assert ".band-in,.credit,.cover,.rows,.foot-in{width:var(--col);margin-left:auto;margin-right:auto}" in desk
    assert ".hero{height:560px;min-height:0}" in desk
    assert ".mark{font-size:35px}" in desk  # the site's own wordmark size (web/index.html, .wordmark)
    assert ".door{position:absolute;right:var(--edge);" in desk and ".cap{left:var(--edge);" in desk


# ---- 8. phone order --------------------------------------------------------------------------------------------

def test_sections_come_in_the_phone_order_in_the_page():
    text = _gate()
    cells = re.findall(r'<(?:section|div) class="cell (?:follow )?(c-[a-z]+)"', text)
    assert cells == ["c-catalog", "c-research", "c-record", "c-stills", "c-direction", "c-leads", "c-readers",
                     "c-engineering", "c-filmhead", "c-film"]  # c-direction: ticket INV5; c-leads: ticket INV6


# ---- 9. the way back --------------------------------------------------------------------------------------------

def test_back_link_words_are_the_tickets():
    assert investors.BACK_LINK == "\u2190 Back to Moonlight"


def test_wordmark_and_back_link_go_home_on_the_gate_and_the_page():
    back = '<a class="back" href="/">{}</a>'.format(html.escape(investors.BACK_LINK))
    words = dict.fromkeys(investors.PAGE_KEYS, "Fake.")
    words.update({k: ["Fake one.", "Fake two."] for k in investors.PAGE_LISTS})
    words.update({"name": "Moonlight", "today_counts": "1 a \u00b7 2 b", "today_checked": "3 c",
                  "pays_intro_amount": "We raise $1.", "deck_file": "deck.pdf", "study_file": "study.pdf"})
    pages = {"gate": _gate(), "wrong": investors.gate_html(wrong=True, counts=COUNTS),
             "page": investors.page_html(words, False, None), "closed": investors.page_html(words, True, None)}
    for name, text in pages.items():
        band = re.search(r'<header class="band">(.*?)</header>', text).group(1)
        assert re.search(r'<(h1|p) class="mark"><a href="/">Moonlight<i aria-hidden="true"></i></a></\1>', band), name
        assert band.endswith(back + "</div>"), name
        assert text.count(back) == 1, name
    for style in (investors.GATE_STYLE, investors.PAGE_STYLE):
        rule = re.search(r"\.back\{[^}]*\}", style).group(0)
        assert "white-space:nowrap" in rule and "var(--gold)" not in rule and "background" not in rule


# ---- the browser -------------------------------------------------------------------------------------------------

BROWSER = r"""
const {chromium} = require("playwright");
const fs = require("fs");
const [gateFile, assetsDir, cifFile] = process.argv.slice(1);
const GATE = fs.readFileSync(gateFile, "utf8"), CIF = fs.readFileSync(cifFile, "utf8");
const SITE = "https://moonlightclues.test";
const SIZES = [[360, 780, false], [360, 780, true], [390, 844, false], [390, 844, true], [1440, 900, true], [1280, 800, false], [1440, 900, false],
               [1920, 1080, false], [900, 800, false],
               // short phones: upright with the browser's bars, and on their side; and the narrowest phone
               [375, 553, false, "short-375x553"], [390, 600, false, "short-390x600"], [640, 360, false, "side-640x360"],
               [812, 375, false, "side-812x375"], [896, 414, false, "side-896x414"], [320, 640, false, "narrow-320"]];
function measure() {
  const R = e => { const r = e.getBoundingClientRect(); return {l: r.left, r: r.right, t: r.top, b: r.bottom}; };
  const img = document.querySelector(".still img"), art = document.querySelector(".art").getBoundingClientRect();
  const nw = img.naturalWidth, nh = img.naturalHeight, s = Math.max(art.width / nw, art.height / nh);
  const box = nw === 1442 ? [587, 891, 208, 484] : [235, 560, 367, 662];  // the gold in each still, measured
  const ox = art.left + (art.width - nw * s) / 2, oy = art.top + (art.height - nh * s) / 2;
  const gold = {l: ox + box[0] * s, r: ox + box[1] * s, t: oy + box[2] * s, b: oy + box[3] * s};
  const q = sel => R(document.querySelector(sel));
  return {gold, cap: q(".cap"), door: q(".door"), hero: q(".hero"), col: q(".band-in"), back: q(".back"),
          mark: q(".mark a"), credit: q(".credit"), cover: q(".cover"), rows: q(".rows"), foot: q(".foot-in"),
          backLines: document.querySelector(".back").getClientRects().length,
          backHeight: document.querySelector(".back").getBoundingClientRect().height,
          docWidth: document.documentElement.scrollWidth, natural: nw, complete: img.complete,
          order: [...document.querySelectorAll(".rows .cell")].map(e => [e.classList[e.classList.length - 1],
                  Math.round(e.getBoundingClientRect().top), Math.round(e.getBoundingClientRect().left)]),
          cells: [...document.querySelectorAll(".rows .cell")].map(e => R(e)),
          capText: document.querySelector(".cap-line").innerText,
          handed: document.getElementById("inv-hero").classList.contains("handed"),
          liveChildren: document.getElementById("inv-live").children.length};
}
(async () => {
  const browser = await chromium.launch({args: ["--use-gl=swiftshader", "--enable-unsafe-swiftshader",
                                                "--ignore-gpu-blocklist"]});
  const out = {};
  for (const [w, h, reduce, name] of SIZES) {
    const context = await browser.newContext({viewport: {width: w, height: h},
                                              reducedMotion: reduce ? "reduce" : "no-preference"});
    // INV4 (MAIN 16): the gate keeps the still on a device that cannot turn the protein smoothly, and this browser draws
    // WebGL in software, far slower than any phone's GPU. So its animation frames report a steady 60 a second: this
    // test is about the hand-over; tests/test_investors_inv4.py checks the slow device.
    await context.addInitScript(() => { const raf = window.requestAnimationFrame.bind(window); let clock = 0;
      window.requestAnimationFrame = f => raf(() => { clock += 1000 / 60; f(clock); }); });
    const page = await context.newPage();
    const errors = [], asked = [];
    page.on("pageerror", e => errors.push(String(e)));
    await context.route("**/*", route => {
      const url = route.request().url();
      asked.push(url);
      if (url === SITE + "/investors") return route.fulfill({contentType: "text/html; charset=utf-8", body: GATE});
      if (url.startsWith(SITE + "/investors-gate/")) {
        const name = url.slice((SITE + "/investors-gate/").length);
        const path = assetsDir + "/" + name;
        if (fs.existsSync(path)) return route.fulfill({path, contentType: name.endsWith(".js") ?
          "text/javascript" : name.endsWith(".png") ? "image/png" : "image/webp"});
      }
      if (url.startsWith("https://alphafold.ebi.ac.uk/files/"))
        return route.fulfill({body: CIF, headers: {"access-control-allow-origin": "*"}});
      return route.abort();
    });
    await page.goto(SITE + "/investors", {waitUntil: "commit"});
    await page.waitForSelector(".still img");
    const first = await page.evaluate(measure);
    let later;
    if (reduce) { await page.waitForTimeout(2500); later = await page.evaluate(measure); }
    else {
      try { await page.waitForFunction(() => document.getElementById("inv-hero").classList.contains("handed"),
                                       null, {timeout: 40000}); } catch (e) {}
      later = await page.evaluate(measure);
    }
    out[name || (reduce ? "reduce-" : "") + w] = {first, later, errors, viewport: [w, h],
      alphafold: asked.filter(u => u.startsWith("https://alphafold")).length};
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""


@pytest.fixture(scope="module")
def browser(tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    folder = tmp_path_factory.mktemp("inv2")
    (folder / "gate.html").write_text(_gate(), encoding="utf-8")
    assets = folder / "assets"
    assets.mkdir()
    for name, (_, _, body) in investors._found_assets.items():
        (assets / name).write_bytes(body)
    run = subprocess.run([node, "-e", BROWSER, str(folder / "gate.html"), str(assets), str(CIF)],
                         capture_output=True, text=True, timeout=280)
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


def _hit(a, b, gap=0):
    return not (a["r"] + gap <= b["l"] or a["l"] >= b["r"] + gap or a["b"] + gap <= b["t"] or a["t"] >= b["b"] + gap)


def test_browser_still_is_there_from_the_first_frame(browser):
    for key, got in browser.items():
        assert got["first"]["complete"] and got["first"]["natural"] in (780, 1442), key
        w, h = got["viewport"]
        assert got["first"]["natural"] == (1442 if w >= investors.HERO_WIDE or w > h else 780), key
        assert not got["errors"], (key, got["errors"])


def test_browser_live_view_hands_over_and_reduced_motion_keeps_the_still(browser):
    for key, got in browser.items():
        assert got["first"]["capText"] == (investors.PROTEIN_LINE_STILL if key.startswith("reduce-")
                                           else investors.PROTEIN_LINE), key
        if key.startswith("reduce-"):
            assert got["later"]["handed"] is False and got["later"]["liveChildren"] == 0
            assert got["alphafold"] == 0
        else:
            assert got["later"]["handed"] is True, key


def test_browser_caption_and_door_never_cover_the_gold(browser):
    for key, got in browser.items():
        m = got["first"]
        assert not _hit(m["cap"], m["gold"]), key
        assert not _hit(m["door"], m["gold"]) or m["door"]["t"] >= m["hero"]["b"], key  # phone: door below the hero
        assert not _hit(m["cap"], m["door"]), key
        assert m["cap"]["b"] <= m["hero"]["b"] and m["cap"]["t"] >= m["hero"]["t"], key  # inside the hero


@pytest.mark.parametrize("width", ["1280", "1440", "1920", "900"])
def test_browser_desktop_column_lines_up(browser, width):
    m = browser[width]["first"]
    col = m["col"]
    assert col["r"] - col["l"] <= 1016.5
    assert abs((col["l"] + col["r"]) / 2 - int(width) / 2) < 1  # centred
    for part in ("credit", "cover", "rows", "foot"):
        assert abs(m[part]["l"] - col["l"]) < 1 and abs(m[part]["r"] - col["r"]) < 1, part
    assert abs(m["mark"]["l"] - col["l"]) < 1 and abs(m["back"]["r"] - col["r"]) < 1
    assert abs(m["cap"]["l"] - col["l"]) < 1 and abs(m["door"]["r"] - col["r"]) < 1  # door wholly in the column
    assert m["door"]["l"] >= col["l"] and m["door"]["b"] <= m["hero"]["b"]
    assert abs((m["hero"]["b"] - m["door"]["b"]) - (m["hero"]["b"] - m["cap"]["b"])) < 1  # one line at the bottom
    assert m["hero"]["b"] - m["hero"]["t"] == 560  # capped
    assert m["docWidth"] == int(width)  # nothing runs off the side
    # Below the hero: the credit straight under it (under the hero's gold rule), with no hole where the caption was.
    assert 0 <= m["credit"]["t"] - m["hero"]["b"] <= 4 and m["cover"]["t"] - m["credit"]["b"] < 1
    # One order everywhere: catalog, with research under it (FTR3), beside the record and its stills, then the readers with engineering under them (ENG1) beside the film.
    catalog, research, record, stills, direction, leads, readers, engineering, filmhead, film = m["cells"]
    assert abs(catalog["t"] - record["t"]) < 1 and catalog["r"] <= record["l"] + 1
    assert abs(research["l"] - catalog["l"]) < 1 and research["t"] >= catalog["b"] - 1
    assert abs(research["t"] - stills["t"]) < 1 and research["r"] <= stills["l"] + 1
    assert stills["t"] >= record["b"] - 1 and abs(stills["l"] - record["l"]) < 1
    assert direction["t"] >= stills["b"] - 1 and leads["t"] >= direction["b"] - 1  # tickets INV5 and INV6: rows of their own
    assert readers["t"] >= leads["b"] - 1
    assert abs(readers["t"] - filmhead["t"]) < 1 and readers["t"] >= stills["b"] - 1 and readers["r"] <= filmhead["l"] + 1
    assert abs(engineering["l"] - readers["l"]) < 1 and engineering["t"] >= readers["b"] - 1
    assert engineering["r"] <= film["l"] + 1
    assert film["t"] >= filmhead["b"] - 1


@pytest.mark.parametrize("width", ["360", "390", "narrow-320"])
def test_browser_phone_order_and_header(browser, width):
    m = browser[width]["first"]
    tops = [c["t"] for c in m["cells"]]
    assert tops == sorted(tops)  # catalog, research, record (and its stills), readers, engineering, film: down the page in that order
    assert [o[0] for o in m["order"]] == ["c-catalog", "c-research", "c-record", "c-stills", "c-direction",
                                          "c-leads", "c-readers", "c-engineering", "c-filmhead", "c-film"]
    assert m["door"]["t"] >= m["hero"]["b"] - 1 and m["credit"]["t"] >= m["door"]["b"] - 1
    assert m["backLines"] == 1 and m["backHeight"] <= 48  # one line
    assert m["back"]["l"] - m["mark"]["r"] >= 16  # never crowds the wordmark
    assert abs(m["back"]["t"] - m["mark"]["t"]) < 4 or abs(m["back"]["b"] - m["mark"]["b"]) < 4  # same line
    assert m["docWidth"] == browser[width]["viewport"][0]
    assert m["back"]["r"] <= m["col"]["r"] + 0.5  # inside the band's padding, even at 320
