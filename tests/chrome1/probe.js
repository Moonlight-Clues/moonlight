"use strict";
// Ticket CHROME1. Opens saved pages in a real browser and measures the chrome: the header (HP-1's targets, one line,
// one left edge) and the footer (FTR1's links group, FTR2's lines and tap areas). It joins HP-1's, FTR1's and FTR2's
// probes, so every page is measured the same way. The site's own font is served from the repo (web/fonts), so a local
// browser and CI's measure the same thing (CI's fallback, DejaVu Sans, draws text wider than this machine's): the
// numbers do not depend on the machine's fonts. No network: every other request is refused.
// Config: {"pages": {name: {"file": path, "widths": [..]}}}. Prints page -> width -> mode -> {header, links, lines}.
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");
const FONTS = path.join(__dirname, "..", "..", "web", "fonts");
const SITE = "http://moonlight.test";
const cfg = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));

const measure = () => {
  const r2 = n => Math.round(n * 100) / 100;
  const box = el => { if (!el) return null; const r = el.getBoundingClientRect();
    return { left: Math.round(r.left), right: Math.round(r.right), width: Math.round(r.width), height: Math.round(r.height),
             shown: r.width > 0 && r.height > 0 }; };
  const range = node => { const r = document.createRange(); r.selectNodeContents(node); return r.getBoundingClientRect(); };
  // The words' own boxes: every text node's rects, never an element's box (a link's 44 px tap area is not its words).
  const wordRects = node => {
    const out = [], walk = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
    for (let t = node.nodeType === 3 ? node : walk.nextNode(); t; t = node.nodeType === 3 ? null : walk.nextNode()) {
      if (!t.textContent.trim()) continue;
      const r = document.createRange(); r.selectNodeContents(t);
      out.push(...[...r.getClientRects()].filter(b => b.width > 0));
    }
    return out;
  };
  const fits = document.documentElement.scrollWidth <= window.innerWidth + 1;

  // ---- the header (HP-1's probe)
  const headerWrap = document.querySelector(".site-header .wrap");
  const footerWrap = document.querySelector(".site-footer .wrap");
  const safety = document.querySelector(".safety-inner");
  const main = document.querySelector("main.wrap, main > .wrap");
  const targets = {};
  for (const [name, sel] of [["wordmark", ".site-header a.wordmark"], ["guide", ".site-header .nav-link"],
                             ["search", ".site-header .search-btn"], ["theme", ".site-header .theme-btn"]]) {
    targets[name] = box(document.querySelector(sel));
  }
  const brand = document.querySelector(".site-header .brandline");
  const css = (sel, prop) => { const e = document.querySelector(sel); return e ? getComputedStyle(e)[prop] : null; };
  const row = {};
  for (const [name, sel] of [["wordmark", ".site-header a.wordmark"], ["dot", ".site-header .brand-dot"],
                             ["guide", ".site-header .nav-link"], ["search", ".site-header .search-btn"],
                             ["theme", ".site-header .theme-btn"]]) {
    const e = document.querySelector(sel); if (!e) continue; const r = e.getBoundingClientRect();
    row[name] = [Math.round(r.left * 10) / 10, Math.round(r.right * 10) / 10];
  }
  const describe = e => e.tagName.toLowerCase() + (e.id ? "#" + e.id : "") +
    (typeof e.className === "string" && e.className.trim() ? "." + e.className.trim().split(/\s+/).join(".") : "");
  const past = [];
  for (const e of document.body.querySelectorAll("*")) {
    const r = e.getBoundingClientRect();
    if (r.width > 0 && r.height > 0 && r.right > window.innerWidth + 0.5) past.push(describe(e) + " right=" + Math.round(r.right));
  }
  const numbers = { fontLoaded: document.fonts.check("700 24px 'Space Grotesk'") &&
      [...document.fonts].some(f => f.family.replace(/"/g, "") === "Space Grotesk" && f.status === "loaded"),
    viewport: window.innerWidth, pageWidth: document.documentElement.scrollWidth,
    brandScroll: brand ? brand.scrollWidth : null, brandClient: brand ? brand.clientWidth : null,
    wrapLeft: headerWrap ? Math.round(headerWrap.getBoundingClientRect().left) : null,
    brandGap: css(".site-header .brandline", "gap"), navGap: css(".site-header .site-nav", "gap"),
    wordmarkFont: css(".site-header a.wordmark", "fontSize"), row, past: past.slice(0, 12) };
  const header = {
    header: box(headerWrap), footer: box(footerWrap), safety: box(safety), main: box(main), targets,
    paper: box(document.querySelector(".site-footer #paper-link")), numbers,
    headerCount: document.querySelectorAll("header.site-header").length,
    footerCount: document.querySelectorAll("footer.site-footer").length,
    brandFits: brand ? brand.scrollWidth <= brand.clientWidth + 1 : false, pageFits: fits,
    tagline: !!document.querySelector(".site-header .tagline"),
    textLeft: (() => { let left = Infinity; const walk = document.createTreeWalker(main || document.body, NodeFilter.SHOW_TEXT);
      while (walk.nextNode()) { const n = walk.currentNode; if (!n.textContent.trim()) continue;
        const rr = document.createRange(); rr.selectNodeContents(n);
        for (const r of rr.getClientRects()) if (r.width > 0 && r.height > 0) left = Math.min(left, r.left); }
      return Math.round(left); })(),
  };

  // ---- the footer's links group (FTR1's probe)
  const note = document.querySelector(".site-footer .footer-note:not(.footer-ai)");
  const group = note ? note.querySelector(".footer-links") : null;
  const links = { hasGroup: !!group, links: [], gaps: [], sentenceBottom: null, groupTop: null, groupWidth: null,
                  noteWidth: null, fits };
  const unionOfWords = el => {
    const boxes = [], walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let t = walk.nextNode(); t; t = walk.nextNode()) if (t.textContent.trim()) boxes.push(range(t));
    return { left: Math.min(...boxes.map(b => b.left)), right: Math.max(...boxes.map(b => b.right)),
             top: Math.min(...boxes.map(b => b.top)), bottom: Math.max(...boxes.map(b => b.bottom)) };
  };
  const first = note && note.firstChild;  // the sentence: the note's own text, before the group
  if (first && first.nodeType === 3) links.sentenceBottom = r2(range(first).bottom);
  if (group) {
    const g = group.getBoundingClientRect();
    links.groupTop = r2(g.top); links.groupWidth = r2(g.width); links.noteWidth = r2(note.getBoundingClientRect().width);
    const pieces = [];  // every link's words and every dot, left to right
    for (const n of group.childNodes) {
      if (n.nodeType === 1) {
        // "Paper & Dataset" is one span holding two links; its words are measured, not its links' 44 px tap areas.
        const b = n.matches("span.paper-data") ? unionOfWords(n) : range(n), tapOf = n.matches("span.paper-data") ? n.querySelector("a") : n;
        pieces.push({ kind: "link", text: n.textContent, left: b.left, right: b.right, top: b.top, bottom: b.bottom,
                      tap: (r => ({ width: r2(r.width), height: r2(r.height) }))(tapOf.getBoundingClientRect()) }); }
      else if (n.nodeType === 3 && n.textContent.includes("·")) {
        const rr = document.createRange(); const i = n.textContent.indexOf("·"); rr.setStart(n, i); rr.setEnd(n, i + 1);
        const b = rr.getBoundingClientRect(); pieces.push({ kind: "dot", left: b.left, right: b.right, top: b.top, bottom: b.bottom }); }
    }
    pieces.sort((a, b) => a.left - b.left);
    links.links = pieces.filter(p => p.kind === "link").map(p => ({ text: p.text, top: r2(p.top), bottom: r2(p.bottom), tap: p.tap }));
    links.order = pieces.map(p => p.kind === "dot" ? "·" : p.text).join(" ");
    for (let i = 1; i < pieces.length; i++) {
      const a = pieces[i - 1], b = pieces[i];
      if (a.kind !== b.kind) links.gaps.push(r2(b.left - a.right));
    }
  }

  // ---- the footer's lines and tap areas (FTR2's probe)
  const footer = document.querySelector(".site-footer");
  const lineTops = el => [...new Set(wordRects(el).map(b => Math.round(b.top)))];
  const lineBox = el => { const b = el.getBoundingClientRect(); return { top: r2(b.top), bottom: r2(b.bottom), height: r2(b.height), width: r2(b.width) }; };
  const contact = footer ? footer.querySelector(".contact") : null;
  const ai = footer ? footer.querySelector(".footer-ai") : null;
  const lines = {
    fits, groupText: group ? group.textContent : null, groupLineTops: group ? lineTops(group) : [],
    hasContact: !!contact, hasAi: !!ai,
    aiText: ai ? ai.textContent : null, aiLineTops: ai ? lineTops(ai) : [],
    email: null, mcp: null, aiBox: ai ? lineBox(ai) : null,
    contactBottom: null, contactTop: null, emailTop: null,
    noteBottom: note ? r2(Math.max(...wordRects(note).map(b => b.bottom))) : null,
    aiTop: ai ? r2(Math.min(...wordRects(ai).map(b => b.top))) : null,
    contactFont: contact ? parseFloat(getComputedStyle(contact).fontSize) : null,
    aiFont: ai ? parseFloat(getComputedStyle(ai).fontSize) : null,
  };
  if (contact) {
    const email = contact.querySelector("a");
    const text = contact.firstChild.textContent;  // "Found something wrong ... Contact "
    const rc = document.createRange(); const i = text.lastIndexOf("Contact");
    rc.setStart(contact.firstChild, i); rc.setEnd(contact.firstChild, i + "Contact".length);
    const contactWord = rc.getBoundingClientRect();
    const emailWords = wordRects(email.firstChild);
    lines.email = lineBox(email);
    lines.contactBottom = r2(contactWord.bottom);
    lines.contactTop = r2(contactWord.top);
    lines.emailTop = r2(Math.min(...emailWords.map(b => b.top)));
  }
  if (ai) {
    const mcp = ai.querySelector("a");
    if (mcp) lines.mcp = lineBox(mcp);
  }
  return { header, links, lines };
};

(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const [name, { file, widths }] of Object.entries(cfg.pages)) {
    out[name] = {};
    for (const width of widths) {
      out[name][width] = {};
      for (const mode of ["light", "dark"]) {
        const context = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: mode, deviceScaleFactor: 1 });
        await context.route("**/*", route => {
          const u = new URL(route.request().url());
          if (u.origin === SITE && u.pathname === "/") return route.fulfill({ contentType: "text/html; charset=utf-8",
            body: fs.readFileSync(file, "utf-8") });
          const font = u.origin === SITE && /^\/fonts\/[a-z0-9-]+\.woff2$/.test(u.pathname) ? path.join(FONTS, u.pathname.slice(7)) : null;
          if (font && fs.existsSync(font)) return route.fulfill({ contentType: "font/woff2", body: fs.readFileSync(font) });
          return route.abort();
        });
        const page = await context.newPage();
        await page.goto(SITE + "/", { waitUntil: "load" });
        await page.evaluate(() => document.fonts.ready);
        out[name][width][mode] = await page.evaluate(measure);
        // HP-1 (MAIN 8): a crowded header must squeeze the words, never the sun/moon button.
        await page.addStyleTag({ content: ".site-header .wordmark,.site-header .nav-link{letter-spacing:.35em}" });
        out[name][width][mode].header.crowdedTheme = await page.evaluate(() => {
          const r = document.querySelector(".site-header .theme-btn").getBoundingClientRect();
          return { width: Math.round(r.width), height: Math.round(r.height) }; });
        await context.close();
      }
    }
  }
  await browser.close();
  process.stdout.write(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
