"""Ticket INV4 (MAIN 16, 20 Dec 2026). The gate's live protein: zoom out a little, let people turn it, make it lighter,
start it sooner. The decision of Shreshth, Sidha and Kashish; no new words.

1. Zoom out: the live view hands over at the still's zoom, then eases out over about 1.5 s until the gold is two thirds
   of its size, still centred. The still does not change; under Reduce Motion the still stays.
2. Turning: a sideways finger drag turns it, an up-and-down swipe scrolls the page (touch-action: pan-y), a mouse drag
   turns it, a plain wheel scrolls the page and nothing zooms it. A touch or drag pauses the self-turn; it starts again
   3 s after the person lets go.
3. Lighter: 3Dmol.js's own mouse and touch handling off, a lighter ribbon (LIVE_QUALITY), the drawing's pixel ratio
   capped on phones, set up without drawing and drawn once, nothing drawn while scrolling or off screen, at most 30
   drawings a second for the self-turn; a device that cannot turn it smoothly keeps the still.
4. Sooner: the connection to AlphaFold DB opens as the script runs, and the model and the library are asked for as soon
   as the still has painted, not after the load event and an idle moment.

The harness (tests/investors_gate_harness.js) runs the gate's script in Node with a stand-in page and 3Dmol.js; the
browser tests open the gate in Chromium with the saved model in fixtures/. No network.
"""

import html
import json
import math
import os
import pathlib
import re
import shutil
import subprocess

import pytest

from moonlight import investors

ROOT = pathlib.Path(__file__).resolve().parent.parent
CIF = ROOT / "fixtures" / "sci1d" / "AF-P04626-CA-v6.cif"


def _hero_attrs():
    tag = re.search(r'<div class="hero" id="inv-hero"([^>]*)>', investors.gate_html()).group(1)
    return {k: html.unescape(v) for k, v in re.findall(r'\s(data-[a-z]+)="([^"]*)"', tag)}


def _harness(mode, tmp_path, run_ms=300):
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    script = tmp_path / "view.js"
    script.write_text(investors.view_js(), encoding="utf-8")
    run = subprocess.run([node, str(ROOT / "tests" / "investors_gate_harness.js"), str(script), mode,
                          json.dumps(_hero_attrs()), str(run_ms)], capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def _live_part():
    view = investors.view_js()
    return view[view.index("// INV4: how the live view is drawn"):]


# ---- 1. zoom out a little ------------------------------------------------------------------------------------------

def test_hands_over_at_the_stills_zoom_then_eases_out_to_two_thirds(tmp_path):
    got = _harness("ok", tmp_path)
    assert got["handed"] is True
    sizes = got["sizes"]
    # The first frames after the hand-over are at the still's zoom (the crossfade), then it eases out and stays there.
    assert sizes[0] == 1 and sizes[-1] == round(2 / 3, 3)
    assert all(a >= b for a, b in zip(sizes, sizes[1:]))  # only ever out, never back in
    eased = [s for s in sizes if 2 / 3 < s < 1]
    eased = [s for s in sizes if round(2 / 3, 3) < s < 1]
    assert 60 <= len(eased) <= 100  # about 1.5 s of frames at 60 a second (90 frames)
    # Centred: the ease changes only the camera's distance, never where the view looks.
    assert {tuple(v[:3]) for v in got["views"]} == {tuple(got["views"][0][:3])}


def test_the_still_and_reduced_motion_are_unchanged(tmp_path):
    got = _harness("reduce", tmp_path)
    assert got["requests"] == [] and got["scripts"] == [] and got["links"] == [] and got["sizes"] == []
    assert got["handed"] is False


# ---- 2. people can turn it -----------------------------------------------------------------------------------------

def test_threedmol_handles_no_mouse_wheel_or_touch_and_the_gate_listens_to_no_wheel(tmp_path):
    got = _harness("drag", tmp_path)
    assert got["options"]["nomouse"] is True  # 3Dmol.js adds no mousedown, touch, wheel or contextmenu handler
    for name in ("wheel", "mousewheel", "touchstart", "touchmove", "gesturestart"):
        assert name not in got["stageListeners"] and name not in got["canvasListeners"]
    assert '"wheel"' not in _live_part() and "zoom(" not in _live_part()


def _turn(before, after):
    """The turn from before to after (quaternions [x, y, z, w]), done on the screen's side: after = t * before."""
    bx, by, bz, bw = before
    inv = [-bx, -by, -bz, bw]
    a, b = after, inv
    return [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
            a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]]


def test_a_sideways_finger_drag_turns_it_about_the_upright_and_a_swipe_does_not(tmp_path):
    got = _harness("drag", tmp_path)
    t = _turn(got["drags"]["side"]["before"], got["drags"]["side"]["after"])
    angle = 2 * math.degrees(math.acos(min(1, abs(t[3]))))
    assert 10 < angle < 30  # 40 px sideways, half a degree a pixel
    assert abs(t[0]) < 1e-9 and abs(t[2]) < 1e-9  # only about the screen's upright axis
    assert got["drags"]["swipeTurned"] is False


def test_a_mouse_drag_turns_it_both_ways(tmp_path):
    got = _harness("drag", tmp_path)
    t = _turn(got["drags"]["mouse"]["before"], got["drags"]["mouse"]["after"])
    assert abs(t[0]) > 0.05  # 30 px down: about the screen's level axis


def test_a_touch_pauses_the_self_turn_and_it_starts_again_three_seconds_after(tmp_path):
    got = _harness("drag", tmp_path)
    assert got["drags"]["heldStill"] is True
    assert got["drags"]["restAfterLetGo"] is True
    assert got["drags"]["selfTurnBack"] is True
    assert "REST=3000" in _live_part()


def test_phones_no_longer_switch_touch_off_and_the_stage_keeps_up_and_down_swipes():
    css = investors.GATE_STYLE
    assert "pointer:coarse" not in css and "pointer: coarse" not in css
    assert ".live .s3d-stage{position:absolute;inset:0;touch-action:pan-y pinch-zoom}" in css


# ---- 3. lighter ----------------------------------------------------------------------------------------------------

def test_set_up_without_drawing_and_drawn_once(tmp_path):
    got = _harness("ok", tmp_path)
    assert got["rendersAtHanded"] == 1  # was one draw per style, per paint and per fit step
    assert got["options"]["cartoonQuality"] == investors.LIVE_QUALITY < 10


def test_pixel_ratio_capped_on_phones_and_drawing_paused_off_screen_and_while_scrolling():
    live = _live_part()
    assert "CAP_PHONE=1.5" in live and "if(small)o.upscale=false" in live
    assert "if(!seen||scrolling||doc.hidden){drawn=0;return}" in live
    assert 'window.addEventListener("scroll"' in live and "{passive:true}" in live
    assert "t-drawn>=32" in live  # the self-turn: at most 30 drawings a second


def test_a_device_that_cannot_turn_it_smoothly_keeps_the_still(tmp_path):
    got = _harness("slow", tmp_path)  # frames 100 ms apart: 10 a second
    assert got["handed"] is False and got["failedClass"] is True and got["liveLeft"] == 0


# ---- 4. sooner -----------------------------------------------------------------------------------------------------

def test_preconnects_to_alphafold_db_and_asks_once_the_still_has_painted(tmp_path):
    got = _harness("ok", tmp_path)
    assert got["links"] == [{"rel": "preconnect", "href": investors.MODEL_HOST, "crossOrigin": "anonymous"}]
    # Not after the load event and an idle moment: after the still's two frames, before the page's load.
    assert got["beforeLoad"] == {"requests": 0, "scripts": 0}
    assert got["frameAtFirstRequest"] == 2
    assert "requestIdleCallback" not in _live_part() and 'addEventListener("load",idle)' not in _live_part()


# ---- the browser ---------------------------------------------------------------------------------------------------

BROWSER = r"""
const {chromium} = require("playwright");
const fs = require("fs");
const [gateFile, assetsDir, cifFile, shots] = process.argv.slice(1);
const GATE = fs.readFileSync(gateFile, "utf8"), CIF = fs.readFileSync(cifFile, "utf8");
const SITE = "https://moonlightclues.test";
// The browser here draws WebGL in software, far slower than any phone's GPU: its frames report a steady FRAME ms apart.
const clock = (frame) => `{const raf = window.requestAnimationFrame.bind(window); let clock = 0;
  window.requestAnimationFrame = f => raf(() => { clock += ${frame}; f(clock); });}`;
async function open(browser, opts, frame) {
  const context = await browser.newContext(opts);
  await context.addInitScript(clock(frame));
  await context.route("**/*", route => {
    const url = route.request().url();
    if (url === SITE + "/investors") return route.fulfill({contentType: "text/html; charset=utf-8", body: GATE});
    if (url.startsWith(SITE + "/investors-gate/")) {
      const path = assetsDir + "/" + url.slice((SITE + "/investors-gate/").length);
      if (fs.existsSync(path)) return route.fulfill({path, contentType: path.endsWith(".js") ? "text/javascript" : "image/webp"});
    }
    if (url.startsWith("https://alphafold.ebi.ac.uk/files/"))
      return route.fulfill({body: CIF, headers: {"access-control-allow-origin": "*"}});
    return route.abort();
  });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", e => errors.push(String(e)));
  await page.goto(SITE + "/investors");
  return {context, page, errors};
}
const state = () => { const s = document.querySelector("#inv-live .s3d-stage"), h = document.getElementById("inv-hero");
  return {handed: h.classList.contains("handed"), failed: h.classList.contains("failed"), scrollY: window.scrollY,
          size: s && s.getAttribute("data-size"), turned: !!(s && s.hasAttribute("data-turned")),
          touchAction: s && getComputedStyle(s).touchAction,
          canvasTouchAction: s && s.querySelector("canvas") && getComputedStyle(s.querySelector("canvas")).touchAction}; };
async function handed(page) {
  await page.waitForFunction(() => document.getElementById("inv-hero").classList.contains("handed"), null, {timeout: 60000});
}
async function eased(page) {
  await page.waitForFunction(() => { const s = document.querySelector("#inv-live .s3d-stage");
    return s && s.getAttribute("data-size") === "0.667"; }, null, {timeout: 90000});
}
async function centre(page) {
  return page.evaluate(() => { const r = document.getElementById("inv-hero").getBoundingClientRect();
    return {x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 3)}; });
}
(async () => {
  const browser = await chromium.launch({args: ["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]});
  const out = {};
  // A phone: touch, 390 px wide.
  {
    const {context, page, errors} = await open(browser, {viewport: {width: 390, height: 844}, deviceScaleFactor: 2,
                                                         isMobile: true, hasTouch: true}, 1000 / 60);
    await handed(page);
    await page.waitForTimeout(1000);  // the crossfade (0.8 s) is over; the ease waits for 0.8 s of frames
    out.phoneBefore = await page.evaluate(state);
    await page.locator("#inv-hero").screenshot({path: shots + "/inv4-390-before.png"});
    await eased(page);
    await page.waitForTimeout(300);
    out.phoneAfter = await page.evaluate(state);
    await page.locator("#inv-hero").screenshot({path: shots + "/inv4-390-after.png"});
    const c = await centre(page), cdp = await context.newCDPSession(page);
    // An up-and-down swipe on the hero: the page scrolls, the protein is not turned.
    // (Raw touch points, as a finger sends them; the browser makes the scroll itself.)
    await cdp.send("Input.dispatchTouchEvent", {type: "touchStart", touchPoints: [{x: c.x, y: c.y + 150}]});
    for (let k = 1; k <= 10; k++) {
      await cdp.send("Input.dispatchTouchEvent", {type: "touchMove", touchPoints: [{x: c.x + (k % 2), y: c.y + 150 - 30 * k}]});
      await page.waitForTimeout(16);
    }
    await cdp.send("Input.dispatchTouchEvent", {type: "touchEnd", touchPoints: []});
    await page.waitForTimeout(400);
    out.phoneSwipe = await page.evaluate(state);
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(300);
    // A sideways one-finger drag on the hero: the protein turns, the page does not scroll.
    await cdp.send("Input.dispatchTouchEvent", {type: "touchStart", touchPoints: [{x: c.x - 80, y: c.y}]});
    for (let k = 1; k <= 8; k++) {
      await cdp.send("Input.dispatchTouchEvent", {type: "touchMove", touchPoints: [{x: c.x - 80 + 20 * k, y: c.y + k}]});
      await page.waitForTimeout(30);
    }
    await cdp.send("Input.dispatchTouchEvent", {type: "touchEnd", touchPoints: []});
    await page.waitForTimeout(300);
    out.phoneDrag = await page.evaluate(state);
    out.phoneErrors = errors;
    await context.close();
  }
  // A computer: 1440 px wide, a mouse and a plain wheel.
  {
    const {context, page, errors} = await open(browser, {viewport: {width: 1440, height: 900}, deviceScaleFactor: 2},
                                               1000 / 60);
    await handed(page);
    await page.waitForTimeout(1000);
    out.deskBefore = await page.evaluate(state);
    await page.locator("#inv-hero").screenshot({path: shots + "/inv4-1440-before.png"});
    await eased(page);
    await page.waitForTimeout(300);
    out.deskAfter = await page.evaluate(state);
    await page.locator("#inv-hero").screenshot({path: shots + "/inv4-1440-after.png"});
    const c = await centre(page);
    await page.evaluate(() => { window.__wheel = []; window.addEventListener("wheel", e => window.__wheel.push(e.defaultPrevented)); });
    await page.mouse.move(c.x, c.y);
    await page.mouse.wheel(0, 200);
    await page.waitForTimeout(500);
    out.deskWheel = await page.evaluate(state);
    out.deskWheelPrevented = await page.evaluate(() => window.__wheel);
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(300);
    await page.mouse.move(c.x, c.y);
    await page.mouse.down();
    for (let k = 1; k <= 6; k++) { await page.mouse.move(c.x + 15 * k, c.y + 5 * k); await page.waitForTimeout(30); }
    await page.mouse.up();
    await page.waitForTimeout(200);
    out.deskDrag = await page.evaluate(state);
    out.deskErrors = errors;
    await context.close();
  }
  // A phone that cannot turn it smoothly: frames 100 ms apart. The still stays.
  {
    const {context, page, errors} = await open(browser, {viewport: {width: 390, height: 844}, isMobile: true, hasTouch: true}, 100);
    await page.waitForFunction(() => document.getElementById("inv-hero").classList.contains("failed"), null, {timeout: 60000});
    out.slow = await page.evaluate(state);
    out.slow.liveChildren = await page.evaluate(() => document.getElementById("inv-live").children.length);
    out.slowErrors = errors;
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
    folder = tmp_path_factory.mktemp("inv4")
    (folder / "gate.html").write_text(investors.gate_html(counts={"diseases": 3111, "medicines": 2818, "proteins": 998}), encoding="utf-8")
    assets = folder / "assets"
    assets.mkdir()
    for name, (_, _, body) in investors._found_assets.items():
        (assets / name).write_bytes(body)
    shots = pathlib.Path(os.environ.get("INV4_SHOTS") or folder)
    shots.mkdir(parents=True, exist_ok=True)
    run = subprocess.run([node, "-e", BROWSER, str(folder / "gate.html"), str(assets), str(CIF), str(shots)],
                         capture_output=True, text=True, timeout=400)
    assert run.returncode == 0, run.stderr[-3000:]
    got = json.loads(run.stdout)
    got["shots"] = str(shots)
    return got


def test_browser_hands_over_then_zooms_out(browser):
    for side in ("phone", "desk"):
        assert browser[side + "Before"]["handed"] and browser[side + "Before"]["size"] == "1.000", side
        assert browser[side + "After"]["size"] == "0.667", side
        assert not browser[side + "Errors"], browser[side + "Errors"]
    for name in ("390-before", "390-after", "1440-before", "1440-after"):
        assert (pathlib.Path(browser["shots"]) / "inv4-{}.png".format(name)).stat().st_size > 10000


def test_browser_a_vertical_swipe_on_the_hero_scrolls_the_page_on_a_touch_device(browser):
    got = browser["phoneSwipe"]
    assert got["scrollY"] > 100 and got["turned"] is False and got["handed"] is True
    assert browser["phoneAfter"]["touchAction"] == "pan-y pinch-zoom"


def test_browser_a_sideways_drag_turns_the_protein_and_does_not_scroll(browser):
    got = browser["phoneDrag"]
    assert got["turned"] is True and got["scrollY"] == 0 and got["handed"] is True


def test_browser_a_plain_wheel_scrolls_the_page_and_never_zooms(browser):
    got = browser["deskWheel"]
    assert got["scrollY"] > 0 and got["size"] == "0.667" and got["turned"] is False
    assert browser["deskWheelPrevented"] and not any(browser["deskWheelPrevented"])


def test_browser_a_mouse_drag_turns_it(browser):
    assert browser["deskDrag"]["turned"] is True and browser["deskDrag"]["scrollY"] == 0


def test_browser_a_slow_device_keeps_the_still(browser):
    got = browser["slow"]
    assert got["failed"] is True and got["handed"] is False and got["liveChildren"] == 0
    assert not browser["slowErrors"]


# ---- the readers (MAIN 16, 20 Dec 2026, in this ticket) ------------------------------------------------------------

def test_the_readers_big_number_and_its_two_new_lines_in_the_body_font():
    import json as _json
    gate = investors.gate_html()
    assert ('<p class="big readers"><b>1,187,793</b><br><span>times in 30 days, someone outside our team asked Moonlight'
            ' for a page or for data.</span></p><p class="small">Counted to 18 December 2026. That includes people and'
            ' automated programs.</p>') in gate
    css = investors.GATE_STYLE
    assert ".readers span{font-family:var(--sans);font-weight:400;font-size:17px;line-height:1.4}" in css
    assert ".small{margin:0;font-size:13px;" in css  # the second line: the body font (the page's own), smaller
    rows = {r["key"]: r for r in _json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    for key in ("READERS_REST", "READERS_SMALL"):
        row = rows["investors." + key]
        assert row["text"] == getattr(investors, key) and row["signed_by"] == "Shreshth" and row["signed_on"] == "2026-12-20"
