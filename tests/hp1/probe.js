"use strict";
// Ticket HP-1. Opens saved pages in a real browser and measures the shared header and footer. No network:
// every request but the saved page itself is refused. Prints one JSON object: page -> width -> mode -> facts.
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");
const FONTS = path.join(__dirname, "..", "..", "web", "fonts");
const SITE = "http://moonlight.test";
const cfg = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));

const measure = () => {
  const box = el => { if (!el) return null; const r = el.getBoundingClientRect();
    return { left: Math.round(r.left), right: Math.round(r.right), width: Math.round(r.width), height: Math.round(r.height),
             shown: r.width > 0 && r.height > 0 }; };
  const header = document.querySelector(".site-header .wrap");
  const footer = document.querySelector(".site-footer .wrap");
  const safety = document.querySelector(".safety-inner");
  const main = document.querySelector("main.wrap, main > .wrap");
  // The content's left edge: a toc rail, when shown, sits left of the column inside the same grid.
  const targets = {};
  for (const [name, sel] of [["wordmark", ".site-header a.wordmark"], ["guide", ".site-header .nav-link"],
                             ["search", ".site-header .search-btn"], ["theme", ".site-header .theme-btn"]]) {
    targets[name] = box(document.querySelector(sel));
  }
  const brand = document.querySelector(".site-header .brandline");
  const paper = box(document.querySelector(".site-footer #paper-link"));  // MAIN 8: 44 px wide
  // MAIN 8: the numbers a failing size prints. The header row's parts, gaps and padding, and every element
  // that reaches past the screen (the header's or the page body's), so CI shows which one pushes.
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
    wrapLeft: header ? Math.round(header.getBoundingClientRect().left) : null,
    brandGap: css(".site-header .brandline", "gap"), navGap: css(".site-header .site-nav", "gap"),
    wordmarkFont: css(".site-header a.wordmark", "fontSize"), row, past: past.slice(0, 12) };
  return {
    header: box(header), footer: box(footer), safety: box(safety), main: box(main), targets, paper, numbers,
    headerCount: document.querySelectorAll("header.site-header").length,
    footerCount: document.querySelectorAll("footer.site-footer").length,
    brandFits: brand ? brand.scrollWidth <= brand.clientWidth + 1 : false,
    pageFits: document.documentElement.scrollWidth <= window.innerWidth + 1,
    tagline: !!document.querySelector(".site-header .tagline"),
    // The words' left edge: the leftmost visible text inside main (a toc rail counts: it is the grid's left side).
    textLeft: (() => { let left = Infinity; const walk = document.createTreeWalker(main || document.body, NodeFilter.SHOW_TEXT);
      while (walk.nextNode()) { const n = walk.currentNode; if (!n.textContent.trim()) continue;
        const range = document.createRange(); range.selectNodeContents(n);
        for (const r of range.getClientRects()) if (r.width > 0 && r.height > 0) left = Math.min(left, r.left); }
      return Math.round(left); })(),
  };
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
          if (u.origin === SITE && u.pathname === "/") return route.fulfill({ contentType: "text/html; charset=utf-8",
            body: fs.readFileSync(file, "utf-8") });
          // MAIN 8: the site's own font, from the repo, so every browser (CI's too) measures what visitors see,
          // not the machine's fallback font (DejaVu Sans on CI draws the header about 25 px wider than Space Grotesk).
          const font = u.origin === SITE && /^\/fonts\/[a-z0-9-]+\.woff2$/.test(u.pathname) ? path.join(FONTS, u.pathname.slice(7)) : null;
          if (font && fs.existsSync(font)) return route.fulfill({ contentType: "font/woff2", body: fs.readFileSync(font) });
          return route.abort();
        });
        const page = await context.newPage();
        await page.goto(SITE + "/", { waitUntil: "load" });
        await page.evaluate(() => document.fonts.ready);
        out[name][width][mode] = await page.evaluate(measure);
        // MAIN 8: a crowded header (a wider fallback font, a longer wordmark) must squeeze the words, never
        // the sun/moon button: the same page with the header's words spaced out, measured again.
        await page.addStyleTag({ content: ".site-header .wordmark,.site-header .nav-link{letter-spacing:.35em}" });
        out[name][width][mode].crowdedTheme = await page.evaluate(() => {
          const r = document.querySelector(".site-header .theme-btn").getBoundingClientRect();
          return { width: Math.round(r.width), height: Math.round(r.height) }; });
        await context.close();
      }
    }
  }
  await browser.close();
  process.stdout.write(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
