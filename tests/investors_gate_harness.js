/* Ticket INV1 (hero fix). Runs the gate's script (investors.view_js(), argv[2]) in plain Node with a small stand-in for
   the page and for 3Dmol.js, and prints what it did as JSON. No browser: it checks the wiring only (what is asked for,
   when, and which styles the protein page's own code sets), not how the picture looks.
   argv[3]: "ok" (the model loads), "fail" (AlphaFold DB answers 500) or "reduce" (reduced motion asked for).
   Ticket INV2 adds: "nocanvas" (the drawing has no size), "lost" (the WebGL context is lost before the hand-over) and
   "lostlater" (it is lost after the hand-over).
   Ticket INV4: animation frames come one at a time, each with its own time (a fake clock, FRAME ms apart: 16.7, or 100
   in mode "slow", a device that cannot turn it smoothly), and argv[5] is how long to let it run (ms, default 50).
   Mode "drag" then plays a sideways finger drag, an up-and-down finger swipe and a mouse drag on the live view, and
   the stand-in records every turn and every view set, and what 3Dmol.js was asked for (its options). */
"use strict";
const code = require("fs").readFileSync(process.argv[2], "utf8");
const mode = process.argv[3] || "ok";
const out = {requests: [], scripts: [], beforeLoad: null, handed: false, styles: [], spin: [], gold: null,
             caption: null, error: null, liveLeft: null, raf: 0, rafAtHanded: null, rendersAtHanded: null, renders: 0,
             ground: null, slab: null, view: null, handedThenLost: null, options: null, rotations: 0, views: [],
             links: [], sizes: [], frameAtFirstRequest: null, drags: {}};
const FRAME = mode === "slow" ? 100 : 16.7, RUN = +process.argv[5] || 50;
let clock = 1000;

function el(tag, id) {
  const e = {tagName: tag, id: id || "", children: [], attrs: {}, style: {setProperty() {}}, classList: null,
    listeners: {}, parentNode: null, textContent: "",
    setAttribute(k, v) { this.attrs[k] = String(v); if (k === "data-size") out.sizes.push(+v); }, getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; },
    removeAttribute(k) { delete this.attrs[k]; },
    appendChild(c) { c.parentNode = this; this.children.push(c); if (this === head && c.tagName === "script") load(c);
      if (this === head && c.tagName === "link") out.links.push({rel: c.rel, href: c.href, crossOrigin: c.crossOrigin});
      return c; },
    insertBefore(c, ref) { c.parentNode = this; const i = this.children.indexOf(ref); this.children.splice(i < 0 ? 0 : i, 0, c); return c; },
    remove() { if (this.parentNode) this.parentNode.children = this.parentNode.children.filter(x => x !== this); },
    addEventListener(t, f) { (this.listeners[t] = this.listeners[t] || []).push(f); },
    querySelector(sel) { return sel === "canvas" ? (this.children.find(c => c.tagName === "canvas") || null) : null; },
    getBoundingClientRect() { return {left: 0, top: 0, width: 390, height: 560}; }};
  const set = new Set();
  e.classList = {add(c) { if (c === "handed" && !set.has(c)) { out.rafAtHanded = out.raf; out.rendersAtHanded = out.renders; }
                          set.add(c); }, remove(c) { set.delete(c); }, contains(c) { return set.has(c); }};
  Object.defineProperty(e, "textContent", {get() { return ""; }, set(v) { if (v === "") e.children = []; }});
  return e;
}
const head = el("head"), body = el("body");
const hero = el("div", "inv-hero"), live = el("div", "inv-live");
hero.setAttribute("data-model", "https://alphafold.ebi.ac.uk/files/AF-P04626-F1-model_v6");
hero.setAttribute("data-site", "845");
hero.setAttribute("data-alt", "ALT");
// INV2: argv[4], the hero's own data-* attributes as the gate draws them (JSON), so the colours come from the page.
Object.entries(JSON.parse(process.argv[4] || "{}")).forEach(([k, v]) => hero.setAttribute(k, v));
const byId = {"inv-hero": hero, "inv-live": live};
let loaded = false;
const loadFns = [];

const docListeners = {};
global.document = {documentElement: el("html"), head, body, readyState: "loading", hidden: false,
  getElementById(id) { return byId[id] || null; },
  querySelector(sel) { return sel === "#inv-hero .still img" ? {complete: true, addEventListener() {}} : null; },
  addEventListener(t, f) { (docListeners[t] = docListeners[t] || []).push(f); },
  createElement(tag) { return el(tag); }, createTextNode(t) { return el("#text"); }};
global.getComputedStyle = () => ({getPropertyValue: (k) => (k === "--paper" ? "#1B2A45" : "")});
global.MutationObserver = function () { this.observe = () => {}; };
global.requestAnimationFrame = (f) => { out.raf++; return setTimeout(() => { clock += FRAME; f(clock); }, 0); };
global.cancelAnimationFrame = (id) => clearTimeout(id);
global.IntersectionObserver = function (f) { this.observe = () => {}; };
global.AbortController = function () { this.signal = {}; this.abort = () => {}; };
global.window = global;
window.pageXOffset = 0; window.pageYOffset = 0; window.innerWidth = 390;
window.matchMedia = (q) => ({matches: mode === "reduce" && q.indexOf("reduce") >= 0});
window.requestIdleCallback = (f) => f();
window.addEventListener = (t, f) => { if (t === "load") loadFns.push(f); };
global.fetch = (url) => {
  out.requests.push(url); if (out.frameAtFirstRequest === null) out.frameAtFirstRequest = out.raf;
  if (mode === "fail") return Promise.resolve({ok: false, status: 500, text: () => Promise.resolve("")});
  return Promise.resolve({ok: true, status: 200, text: () => Promise.resolve(CIF)});
};

// A stand-in .cif: four amino acids round 845, each with N CA C O, and one more atom on 845.
const CIF = "data_x\n#\nloop_\n_atom_site.id\n" + [843, 844, 845, 846].map(r => r).join("\n") + "\n";
function atoms() {
  const list = [];
  [843, 844, 845, 846].forEach((r, k) => ["N", "CA", "C", "O"].concat(r === 845 ? ["NZ"] : []).forEach((a, j) =>
    list.push({resi: r, atom: a, chain: "A", b: 90, x: k * 3.8 + j * 0.5, y: j * 0.3, z: 0})));
  return list;
}
function match(sel, a) {
  if (!sel || !sel.resi) return true;
  return [].concat(sel.resi).indexOf(a.resi) >= 0;
}
function load(script) {
  out.scripts.push(script.src);
  window.$3Dmol = {createViewer(stage, opts) {
    out.options = opts;
    const canvas = el("canvas"); stage.appendChild(canvas);
    canvas.width = mode === "nocanvas" ? 0 : 390; canvas.height = mode === "nocanvas" ? 0 : 560;
    // As 3Dmol.js 2.5.5 does: the WebGL context is the renderer's own (on an offscreen canvas); the page's canvas
    // holds only a bitmap renderer, so it answers no WebGL context of its own.
    canvas.getContext = () => null;
    const glCanvas = el("offscreen");
    const gl = {canvas: glCanvas, isContextLost: () => mode === "lost" || out.lostNow === true};
    out.glCanvas = glCanvas;
    out.background = opts.backgroundColor;
    let list = [], view = [0, 0, 0, -150, 0, 0, 0, 1];
    const model = {selectedAtoms: (sel) => list.filter(a => match(sel, a))};
    return {
      addModel(data, format) { out.format = format; list = atoms(); return model; },
      getModel() { return model; },
      setStyle(sel, st) { out.styles.push(["set", sel, st]); list.filter(a => match(sel, a)).forEach(a => { a.style = Object.assign({}, st); }); },
      addStyle(sel, st) { out.styles.push(["add", sel, st]); list.filter(a => match(sel, a)).forEach(a => { a.style = Object.assign({}, a.style, st); }); },
      clear() {}, resize() {}, zoomTo() {}, render() { out.renders++; }, zoom() {}, rotate() { out.rotations++; },
      CAMERA_Z: 150,
      setBackgroundColor(c, a) { out.ground = [c, a]; },
      renderer: {getContext: () => gl, isLost: () => gl.isContextLost()},
      getView() { return view.slice(); }, setView(v) { view = v.slice(); out.view = v.slice(); out.views.push(v.slice()); },
      getSlab() { return {near: -50, far: 50}; }, setSlab(n, f) { out.slab = [n, f]; },
      modelToScreen(pts) { return pts.map(p => ({x: 195 + p.x, y: 280 + p.y})); },
      spin(axis, speed) { out.spin.push([axis, speed]); }};
  }};
  setTimeout(() => script.onload && script.onload(), 0);
}

try { eval(code); } catch (e) { out.error = String(e); }
out.beforeLoad = {requests: out.requests.length, scripts: out.scripts.length};
document.readyState = "complete";
loadFns.forEach(f => f());
function finish() {
  if (mode === "lostlater" && out.glCanvas && hero.classList.contains("handed")) {
    out.lostNow = true;
    (out.glCanvas.listeners.webglcontextlost || []).forEach(f => f());
    out.handedThenLost = true;
  }
  out.handed = hero.classList.contains("handed");
  const stage = live.children.find(c => c.attrs && c.attrs.role === undefined && c.tagName === "div");
  out.gold = stage ? stage.getAttribute("data-gold") : null;
  out.liveLeft = live.children.length;
  // The colours the protein page's paint() used, resolved for one amino acid outside the site and one inside.
  const set = out.styles.find(s => s[0] === "set" && s[2].cartoon && s[2].cartoon.opacity !== undefined);
  if (set) out.cartoon = {opacity: set[2].cartoon.opacity, site: set[2].cartoon.colorfunc({resi: 845}),
                          rest: set[2].cartoon.colorfunc({resi: 700})};
  const sphere = out.styles.find(s => s[0] === "add" && s[2].sphere);
  if (sphere) out.sphere = {resi: sphere[1].resi, color: sphere[2].sphere.color};
  // INV2: the styles last set, which are what the reader sees: the gate's own colours.
  const sets = out.styles.filter(s => s[0] === "set"), adds = out.styles.filter(s => s[0] === "add" && s[2].sphere);
  if (sets.length) out.finalCartoon = sets[sets.length - 1][2].cartoon;
  if (adds.length) out.finalSphere = {resi: adds[adds.length - 1][1].resi, color: adds[adds.length - 1][2].sphere.color};
  delete out.glCanvas; delete out.lostNow;
  out.styles = out.styles.length;
  out.failedClass = hero.classList.contains("failed");
  console.log(JSON.stringify(out));
  process.exit(0);  // the gate's once-a-second context check would keep Node running
}
function fire(target, type, e) { (target.listeners[type] || []).forEach(f => f(Object.assign({type, preventDefault() {}}, e))); }
function views() { return out.views.length; }
if (mode === "drag") {
  // Once handed over and eased out: a finger sideways, a finger up and down, then a mouse, each on the live view.
  const wait = (ms) => new Promise(ok => setTimeout(ok, ms));
  (async () => {
    while (!hero.classList.contains("handed")) await wait(5);
    await wait(250);
    const stage = live.children.find(c => c.tagName === "div");
    out.stageListeners = Object.keys(stage.listeners).sort();
    out.canvasListeners = Object.keys((stage.children.find(c => c.tagName === "canvas") || {listeners: {}}).listeners).sort();
    const q0 = out.view.slice(4, 8);
    // A sideways drag: the view turns about the screen's upright axis.
    fire(stage, "pointerdown", {pointerId: 1, pointerType: "touch", button: 0, clientX: 100, clientY: 300});
    fire(stage, "pointermove", {pointerId: 1, pointerType: "touch", clientX: 140, clientY: 302});
    await wait(5);
    const q1 = out.view.slice(4, 8), afterSide = views();
    // Held still: no self-turn while the finger is down.
    await wait(30);
    out.drags.heldStill = views() === afterSide;
    fire(stage, "pointerup", {pointerId: 1, pointerType: "touch", clientX: 140, clientY: 302});
    out.drags.side = {before: q0, after: q1};
    // Just after letting go: still no self-turn (it waits 3 s of frames, 180 frames at 16.7 ms).
    const atLetGo = views(); await wait(30); out.drags.restAfterLetGo = views() === atLetGo;
    // An up-and-down swipe: the gate does not turn it (the browser scrolls the page; then it cancels the pointer).
    const atSwipe = out.view.slice(4, 8), nSwipe = views();
    fire(stage, "pointerdown", {pointerId: 2, pointerType: "touch", button: 0, clientX: 100, clientY: 300});
    fire(stage, "pointermove", {pointerId: 2, pointerType: "touch", clientX: 102, clientY: 360});
    fire(stage, "pointercancel", {pointerId: 2, pointerType: "touch"});
    await wait(5);
    out.drags.swipeTurned = views() !== nSwipe || JSON.stringify(out.view.slice(4, 8)) !== JSON.stringify(atSwipe);
    // A mouse drag turns it, up and down too.
    const m0 = out.view.slice(4, 8);
    fire(stage, "pointerdown", {pointerId: 3, pointerType: "mouse", button: 0, clientX: 100, clientY: 300});
    fire(stage, "pointermove", {pointerId: 3, pointerType: "mouse", clientX: 100, clientY: 330});
    await wait(5);
    fire(stage, "pointerup", {pointerId: 3, pointerType: "mouse", clientX: 100, clientY: 330});
    out.drags.mouse = {before: m0, after: out.view.slice(4, 8)};
    // The self-turn comes back once 3 s of frames have passed.
    const back = views(); await wait(Math.max(RUN, 400)); out.drags.selfTurnBack = views() > back;
    finish();
  })();
} else setTimeout(finish, RUN);
