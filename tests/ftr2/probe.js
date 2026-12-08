"use strict";
// Ticket FTR2. Opens saved pages in a real browser and measures the footer: the links' line, the AI line, the email's
// and the MCP link's tap areas, and the gap after "Contact". No network: every request but the saved page is refused.
// Prints one JSON object: page -> width -> mode -> facts. With "shots" (a folder) it also saves footer screenshots.
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");
const SITE = "http://moonlight.test";
const cfg = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));

const measure = () => {
  const r2 = n => Math.round(n * 100) / 100;
  // The words' own boxes: every text node's rects, never an element's box (a link's 44 px tap area is not its words).
  const words = node => {
    const out = [], walk = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
    for (let t = node.nodeType === 3 ? node : walk.nextNode(); t; t = node.nodeType === 3 ? null : walk.nextNode()) {
      if (!t.textContent.trim()) continue;
      const r = document.createRange(); r.selectNodeContents(t);
      out.push(...[...r.getClientRects()].filter(b => b.width > 0));
    }
    return out;
  };
  const box = el => { const b = el.getBoundingClientRect(); return { top: r2(b.top), bottom: r2(b.bottom), height: r2(b.height), width: r2(b.width) }; };
  const footer = document.querySelector(".site-footer");
  const group = footer.querySelector(".footer-links");
  const lineTops = el => [...new Set(words(el).map(b => Math.round(b.top)))];
  const contact = footer.querySelector(".contact");
  const email = contact.querySelector("a");
  const text = contact.firstChild.textContent;  // "Found something wrong ... Contact "
  const rc = document.createRange(); const i = text.lastIndexOf("Contact");
  rc.setStart(contact.firstChild, i); rc.setEnd(contact.firstChild, i + "Contact".length);
  const contactWord = rc.getBoundingClientRect();
  const emailWords = words(email.firstChild);
  const ai = footer.querySelector(".footer-ai");
  const mcp = ai.querySelector("a");
  const note = footer.querySelector(".footer-note:not(.footer-ai)");
  const noteWords = words(note), aiWords = words(ai);
  const lh = parseFloat(getComputedStyle(contact).fontSize) * 1.6;
  return {
    fits: document.documentElement.scrollWidth <= window.innerWidth + 1,
    groupText: group.textContent,
    groupLineTops: lineTops(group),
    aiText: ai.textContent,
    aiLineTops: lineTops(ai),
    email: box(email), mcp: box(mcp), aiBox: box(ai),
    contactBottom: r2(contactWord.bottom), contactTop: r2(contactWord.top),
    emailTop: r2(Math.min(...emailWords.map(b => b.top))),
    noteBottom: r2(Math.max(...noteWords.map(b => b.bottom))), aiTop: r2(Math.min(...aiWords.map(b => b.top))),
    contactFont: parseFloat(getComputedStyle(contact).fontSize), aiFont: parseFloat(getComputedStyle(ai).fontSize),
    contactLine: getComputedStyle(contact).lineHeight, lh: r2(lh),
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
        const context = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: mode, deviceScaleFactor: cfg.shots ? 2 : 1 });
        await context.route("**/*", route => {
          const u = new URL(route.request().url());
          if (u.origin === SITE && u.pathname === "/") return route.fulfill({ contentType: "text/html; charset=utf-8", body: fs.readFileSync(file, "utf-8") });
          return route.abort();
        });
        const page = await context.newPage();
        await page.goto(SITE + "/", { waitUntil: "load" });
        out[name][width][mode] = await page.evaluate(measure);
        if (cfg.shots) {
          const f = page.locator(".site-footer");
          await f.scrollIntoViewIfNeeded();
          await f.screenshot({ path: path.join(cfg.shots, `${name}-${width}-${mode}.png`) });
        }
        await context.close();
      }
    }
  }
  await browser.close();
  process.stdout.write(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
