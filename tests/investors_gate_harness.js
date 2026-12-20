/* Ticket INV1 (hero fix). Runs the gate's script (investors.view_js(), argv[2]) in plain Node with a small stand-in for
   the page and for 3Dmol.js, and prints what it did as JSON. No browser: it checks the wiring only (what is asked for,
   when, and which styles the protein page's own code sets), not how the picture looks.
   argv[3]: "ok" (the model loads), "fail" (AlphaFold DB answers 500) or "reduce" (reduced motion asked for).
   Ticket INV2 adds: "nocanvas" (the drawing has no size), "lost" (the WebGL context is lost before the hand-over) and
   "lostlater" (it is lost after the hand-over). */
"use strict";
const code = require("fs").readFileSync(process.argv[2], "utf8");
const mode = process.argv[3] || "ok";
const out = {requests: [], scripts: [], beforeLoad: null, handed: false, styles: [], spin: [], gold: null,
             caption: null, error: null, liveLeft: null, raf: 0, rafAtHanded: null, rendersAtHanded: null, renders: 0,
             ground: null, slab: null, view: null, handedThenLost: null};

function el(tag, id) {
  const e = {tagName: tag, id: id || "", children: [], attrs: {}, style: {setProperty() {}}, classList: null,
    listeners: {}, parentNode: null, textContent: "",
    setAttribute(k, v) { this.attrs[k] = String(v); }, getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; },
    removeAttribute(k) { delete this.attrs[k]; },
    appendChild(c) { c.parentNode = this; this.children.push(c); if (this === head && c.tagName === "script") load(c); return c; },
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

global.document = {documentElement: el("html"), head, body, readyState: "loading",
  getElementById(id) { return byId[id] || null; },
  createElement(tag) { return el(tag); }, createTextNode(t) { return el("#text"); }};
global.getComputedStyle = () => ({getPropertyValue: (k) => (k === "--paper" ? "#1B2A45" : "")});
global.MutationObserver = function () { this.observe = () => {}; };
global.requestAnimationFrame = (f) => { out.raf++; f(); };
global.IntersectionObserver = function (f) { this.observe = () => {}; };
global.AbortController = function () { this.signal = {}; this.abort = () => {}; };
global.window = global;
window.pageXOffset = 0; window.pageYOffset = 0; window.innerWidth = 390;
window.matchMedia = (q) => ({matches: mode === "reduce" && q.indexOf("reduce") >= 0});
window.requestIdleCallback = (f) => f();
window.addEventListener = (t, f) => { if (t === "load") loadFns.push(f); };
global.fetch = (url) => {
  out.requests.push(url);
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
    const canvas = el("canvas"); stage.appendChild(canvas);
    canvas.width = mode === "nocanvas" ? 0 : 390; canvas.height = mode === "nocanvas" ? 0 : 560;
    // As 3Dmol.js 2.5.5 does: the WebGL context is the renderer's own (on an offscreen canvas); the page's canvas
    // holds only a bitmap renderer, so it answers no WebGL context of its own.
    canvas.getContext = () => null;
    const glCanvas = el("offscreen");
    const gl = {canvas: glCanvas, isContextLost: () => mode === "lost" || out.lostNow === true};
    out.glCanvas = glCanvas;
    out.background = opts.backgroundColor;
    let list = [];
    const model = {selectedAtoms: (sel) => list.filter(a => match(sel, a))};
    return {
      addModel(data, format) { out.format = format; list = atoms(); return model; },
      getModel() { return model; },
      setStyle(sel, st) { out.styles.push(["set", sel, st]); list.filter(a => match(sel, a)).forEach(a => { a.style = Object.assign({}, st); }); },
      addStyle(sel, st) { out.styles.push(["add", sel, st]); list.filter(a => match(sel, a)).forEach(a => { a.style = Object.assign({}, a.style, st); }); },
      clear() {}, resize() {}, zoomTo() {}, render() { out.renders++; }, zoom() {}, rotate() {},
      setBackgroundColor(c, a) { out.ground = [c, a]; },
      renderer: {getContext: () => gl, isLost: () => gl.isContextLost()},
      getView() { return [0, 0, 0, -150, 0, 0, 0, 1]; }, setView(v) { out.view = v.slice(); },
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
setTimeout(() => {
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
}, 50);
