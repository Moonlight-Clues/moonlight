"use strict";
// Ticket FTR1. Opens saved pages in a real browser and measures the guide's Sources rows (and, for shots.py only, the
// footer's four links).
// No network: every request but the saved page is refused. Prints one JSON object: page -> width -> mode -> facts.
// With "shots" (a folder) in the config it also saves screenshots (page-width-mode.png, and guide-sources-width-mode.png).
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");
const SITE = "http://moonlight.test";
const cfg = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));

const measure = () => {
  const r2 = n => Math.round(n * 100) / 100;
  const note = document.querySelector(".footer-note");
  const group = note.querySelector(".footer-links");
  const out = { hasGroup: !!group, links: [], gaps: [], sentenceBottom: null, groupTop: null, groupWidth: null,
                noteWidth: null, fits: document.documentElement.scrollWidth <= window.innerWidth + 1 };
  const range = node => { const r = document.createRange(); r.selectNodeContents(node); return r.getBoundingClientRect(); };
  const words = el => {  // FTR2: the union of the words' own boxes inside an element (text nodes only)
    const boxes = [], walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let t = walk.nextNode(); t; t = walk.nextNode()) if (t.textContent.trim()) boxes.push(range(t));
    return { left: Math.min(...boxes.map(b => b.left)), right: Math.max(...boxes.map(b => b.right)),
             top: Math.min(...boxes.map(b => b.top)), bottom: Math.max(...boxes.map(b => b.bottom)) };
  };
  const first = note.firstChild;  // the sentence: the note's own text, before the group
  if (first && first.nodeType === 3) out.sentenceBottom = r2(range(first).bottom);
  if (!group) return out;
  const g = group.getBoundingClientRect();
  out.groupTop = r2(g.top); out.groupWidth = r2(g.width); out.noteWidth = r2(note.getBoundingClientRect().width);
  const pieces = [];  // every link's words and every dot, left to right
  for (const n of group.childNodes) {
    if (n.nodeType === 1) {
      // FTR2: "Paper & Dataset" is one span holding two links; its words are measured, not its links' 44 px tap areas.
      const b = n.matches("span.paper-data") ? words(n) : range(n), tapOf = n.matches("span.paper-data") ? n.querySelector("a") : n;
      pieces.push({ kind: "link", text: n.textContent, left: b.left, right: b.right, top: b.top, bottom: b.bottom,
                    tap: (r => ({ width: r2(r.width), height: r2(r.height) }))(tapOf.getBoundingClientRect()) }); }
    else if (n.nodeType === 3 && n.textContent.includes("·")) {
      const rr = document.createRange(); const i = n.textContent.indexOf("·"); rr.setStart(n, i); rr.setEnd(n, i + 1);
      const b = rr.getBoundingClientRect(); pieces.push({ kind: "dot", left: b.left, right: b.right, top: b.top, bottom: b.bottom }); }
  }
  pieces.sort((a, b) => a.left - b.left);
  out.links = pieces.filter(p => p.kind === "link").map(p => ({ text: p.text, top: r2(p.top), bottom: r2(p.bottom), tap: p.tap }));
  out.order = pieces.map(p => p.kind === "dot" ? "·" : p.text).join(" ");
  for (let i = 1; i < pieces.length; i++) {
    const a = pieces[i - 1], b = pieces[i];
    if (a.kind !== b.kind) out.gaps.push(r2(b.left - a.right));
  }
  return out;
};

const sources = () => {
  const r2 = n => Math.round(n * 100) / 100;
  const rows = {};
  for (const li of document.querySelectorAll(".gp-sources li")) {
    const name = li.querySelector("b").textContent;
    const box = li.getBoundingClientRect(), what = li.querySelector(".gp-what").getBoundingClientRect(),
          small = li.querySelector("small").getBoundingClientRect();
    const above = Math.max(li.querySelector("b").getBoundingClientRect().bottom, what.bottom);  // the line above the licence line, wrapped or not
    const words = document.createRange(); words.selectNodeContents(li.querySelector("small"));
    const text = [...words.getClientRects()].filter(r => r.height > 0 && r.height < 30);  // the words' own boxes, not a 44 px link's tap area
    const textTop = Math.min(...text.map(r => r.top)), textBottom = Math.max(...text.map(r => r.bottom));
    const cs = getComputedStyle(li.querySelector("small"));
    rows[name] = { height: r2(box.height), whatTop: r2(what.top - box.top), smallTop: r2(small.top - box.top),
                   gapAbove: r2(textTop - above), smallBottom: r2(box.bottom - small.bottom), gapBelow: r2(box.bottom - textBottom), smallHeight: r2(small.height), smallMargin: cs.marginTop + "/" + cs.marginBottom,
                   smallFont: cs.fontSize + "/" + cs.lineHeight + "/" + cs.color };
  }
  return rows;
};

(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const [name, file] of Object.entries(cfg.pages)) {
    out[name] = {};
    for (const width of cfg.widths) {
      out[name][width] = {};
      for (const mode of ["light", "dark"]) {
        const context = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: mode });
        await context.route("**/*", route => {
          const u = new URL(route.request().url());
          if (u.origin === SITE && u.pathname === "/") return route.fulfill({ contentType: "text/html; charset=utf-8", body: fs.readFileSync(file, "utf-8") });
          return route.abort();
        });
        const page = await context.newPage();
        await page.goto(SITE + "/", { waitUntil: "load" });
        await page.evaluate(() => document.querySelectorAll(".gp-fold").forEach(d => { d.open = true; }));  // GUIDE1: Sources is a closed fold
        // CHROME1: the footer is measured by tests/chrome1/probe.js; here only when shots.py asks ("footer": true).
        const facts = cfg.footer ? { footer: await page.evaluate(measure) } : {};
        if (name === "guide") facts.sources = await page.evaluate(sources);
        out[name][width][mode] = facts;
        if (cfg.shots) {
          if (name === "guide") {
            await page.locator("#sources").scrollIntoViewIfNeeded();
            await page.locator("#sources").screenshot({ path: path.join(cfg.shots, `guide-sources-${width}-${mode}.png`) });
          } else {  // the home page, scrolled so its footer is at the bottom of the screen
            await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
            await page.screenshot({ path: path.join(cfg.shots, `${name}-${width}-${mode}.png`), fullPage: false });
          }
        }
        await context.close();
      }
    }
  }
  await browser.close();
  process.stdout.write(JSON.stringify(out));
})();
