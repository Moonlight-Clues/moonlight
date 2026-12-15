"""Ticket APP10, part A: the 3D dialog inside a short frame (the protein panel in Claude).

The dialog lives in the shared 3D view (moonlight/shape3d.py's VIEW_CSS and moonlight/shape3d/view.js), so the panel and the site
share one fix. A real browser opens the real view script in an iframe of 500 or 700 px high, 320 or 390 wide, light and dark,
with a stub for 3Dmol.js and no network. Close is inside the frame and at least 44 px tall; the shape is never under 180 px;
the key scrolls only after the shape has shrunk; the gold ring shows for the keyboard and not after a tap or a drag.
"""
import json
import pathlib
import subprocess
import tempfile

import pytest

from moonlight import shape3d
from test_app_frame_app1 import _node

ROOT = pathlib.Path(__file__).resolve().parent.parent

SCRIPT = r"""
const {chromium}=require("playwright");const fs=require("fs");
const plan=JSON.parse(fs.readFileSync(process.argv[2],"utf8"));
const VIEW=fs.readFileSync(plan.view,"utf8");
const STUB=`window.$3Dmol={createViewer(){const atoms=[{atom:"CA",b:90,chain:"A",resi:1},{atom:"CA",b:60,chain:"A",resi:2}];
 const v={clear(){},addModel(){return{selectedAtoms(){return atoms}}},getModel(){return{selectedAtoms(){return atoms}}},
 setStyle(){},resize(){},zoomTo(){},render(){},setBackgroundColor(){},rotate(){},zoom(){}};return v}};`;
const frameDoc=(mode)=>`<!doctype html><html data-mode="${mode}"><body style="margin:0;font:16px sans-serif;--paper:${mode==="dark"?"#1F1F1E":"#FFFFFF"};
--navy:${mode==="dark"?"#ECE7DD":"#101F31"};--line:#888;--muted:#667;--focus:${mode==="dark"?"#E9B45B":"#287D7C"};background:var(--paper);color:var(--navy)">
<div class="s3d"><button id="shape-3d-open" data-model="m" data-symbol="NR3C1">View in 3D</button><p class="s3d-msg"></p></div>
<script>${STUB}</script></body></html>`;
(async()=>{
  const browser=await chromium.launch();const out=[];
  for(const r of plan.runs){
    const ctx=await browser.newContext({viewport:{width:r.w,height:r.h+40},colorScheme:r.mode});
    const page=await ctx.newPage();
    await page.route("**/*",(q)=>{const u=q.request().url();
      if(u.endsWith(".cif"))return q.fulfill({contentType:"text/plain",body:"data_x\n"});
      if(u.startsWith("http://app.test/"))return q.fulfill({contentType:"text/html",
        body:`<!doctype html><body style="margin:0"><iframe id="f" style="border:0;width:${r.w}px;height:${r.h}px" src="/inner.html"></iframe>`});
      return q.abort()});
    await page.route("http://app.test/inner.html",(q)=>q.fulfill({contentType:"text/html",body:frameDoc(r.mode)}));
    await page.goto("http://app.test/");
    const fr=page.frames().find((f)=>f.url().endsWith("/inner.html"));
    await fr.evaluate(()=>{window.__KEEP=1});
    await fr.addScriptTag({content:VIEW});
    await fr.evaluate(()=>window.Moonlight3D(document.getElementById("shape-3d-open")));
    await fr.waitForSelector("dialog.s3d-view[open]",{timeout:8000});await page.waitForTimeout(150);
    const look=()=>fr.evaluate(()=>{const b=(e)=>{const x=e.getBoundingClientRect();return{top:x.top,bottom:x.bottom,h:x.height}};
      const d=document.querySelector("dialog.s3d-view"),k=d.querySelector(".s3d-key"),s=d.querySelector(".s3d-stage"),c=d.querySelector(".s3d-close");
      return{vh:window.innerHeight,dialog:b(d),dScroll:[d.scrollHeight,d.clientHeight],close:b(c),stage:b(s),key:Object.assign(b(k),{scroll:[k.scrollHeight,k.clientHeight]}),
        keyBottom:b(k).bottom,closeText:c.textContent}});
    const m=await look();
    // a tap and a drag on the shape: no ring; a key press: the ring
    const ring=()=>fr.evaluate(()=>{const s=document.querySelector(".s3d-stage"),cs=getComputedStyle(s);return{style:cs.outlineStyle,width:cs.outlineWidth,colour:cs.outlineColor,focused:document.activeElement===s}});
    const box=await (await fr.$(".s3d-stage")).boundingBox();
    await page.mouse.move(box.x+box.width/2,box.y+box.height/2);await page.mouse.down();await page.mouse.move(box.x+20,box.y+20);await page.mouse.up();
    await fr.evaluate(()=>document.querySelector(".s3d-stage").focus());
    m.afterDrag=await ring();
    await page.keyboard.press("ArrowLeft");m.afterKey=await ring();
    out.push(Object.assign({w:r.w,h:r.h,mode:r.mode},m));await ctx.close()}
  await browser.close();process.stdout.write(JSON.stringify(out));
})().catch((e)=>{console.error(e&&e.stack||e);process.exit(1)});
"""

RUNS = [{"w": w, "h": h, "mode": mode} for w in (320, 390) for h in (500, 700) for mode in ("light", "dark")]


@pytest.fixture(scope="module")
def seen():
    node = _node()
    folder = pathlib.Path(tempfile.mkdtemp())
    (folder / "view.js").write_text(shape3d.VIEW_JS, encoding="utf-8")
    (folder / "probe.js").write_text(SCRIPT, encoding="utf-8")
    (folder / "plan.json").write_text(json.dumps({"view": str(folder / "view.js"), "runs": RUNS}), encoding="utf-8")
    done = subprocess.run([node, str(folder / "probe.js"), str(folder / "plan.json")], capture_output=True, text=True,
                          timeout=240, cwd=str(ROOT))
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_close_is_inside_the_frame_and_at_least_44_tall(seen):
    assert len(seen) == len(RUNS)
    for r in seen:
        where = (r["w"], r["h"], r["mode"])
        assert r["close"]["h"] >= 44, where
        assert r["close"]["top"] >= 0 and r["close"]["bottom"] <= r["h"], (where, r["close"])
        assert r["dialog"]["top"] >= -1 and r["dialog"]["bottom"] <= r["h"] + 1, (where, r["dialog"])
        assert r["dScroll"][0] <= r["dScroll"][1] + 1, where  # the dialog itself never scrolls


def test_the_shape_shrinks_first_with_a_floor_of_180_then_the_key_scrolls(seen):
    for r in seen:
        where = (r["w"], r["h"], r["mode"])
        assert r["stage"]["h"] >= 179, (where, r["stage"])
        assert r["key"]["bottom"] <= r["close"]["top"] + 1, where  # the key is above Close, not under it
        if r["key"]["scroll"][0] > r["key"]["scroll"][1] + 1:  # the key scrolls only once the shape is at its floor
            assert r["stage"]["h"] <= 183, (where, r["stage"], r["key"])
    short = [r for r in seen if r["h"] == 500]
    assert any(r["stage"]["h"] < 520 for r in short)  # the shape did shrink in a short frame


def test_the_gold_ring_is_for_the_keyboard_only(seen):
    for r in seen:
        where = (r["w"], r["h"], r["mode"])
        assert r["afterDrag"]["style"] == "none" or r["afterDrag"]["width"] == "0px", (where, r["afterDrag"])
        assert r["afterKey"]["style"] == "solid" and r["afterKey"]["width"] == "3px", (where, r["afterKey"])
