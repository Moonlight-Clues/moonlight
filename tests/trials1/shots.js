// Ticket TRIALS1. Screenshots and the two page checks (targets of 44 px, text contrast of 4.5 to 1), in a real browser.
// Run by hand against a running site:  node tests/trials1/shots.js <base url> <folder> [prefix]
// The scenes are the ticket's: landing; one disease; disease plus country; the empty pair; a trial with no phase;
// a list past 500 rows. Each at 390 and 1440 px, day and night. Scripts are switched off for the second pass.
const { chromium } = require("playwright");
const fs = require("fs");

const base = process.argv[2], out = process.argv[3], prefix = process.argv[4] || "after";
const MS = "MONDO_0005301", BREAST = "MONDO_0007254", PAIN = "HP_0012531";
const scenes = {
  "landing": "/trials",
  "disease": `/trials?disease=${MS}`,
  "disease-country": `/trials?disease=${BREAST}&country=United+States`,
  "empty": `/trials?disease=${MS}&country=South+Korea`,
  "no-phase": `/trials?disease=${PAIN}`,
  "long-page-1": `/trials?disease=${BREAST}`,
  "long-page-3": `/trials?disease=${BREAST}&page=3`,
  "matches": "/trials?q=cancer",
  "home": "/",
};

// WCAG relative luminance and ratio, from computed colours (rgb or rgba), over the element's own background chain.
const probe = () => {
  const parse = (c) => { const m = c.match(/[\d.]+/g).map(Number); return { r: m[0], g: m[1], b: m[2], a: m.length > 3 ? m[3] : 1 }; };
  const lum = ({ r, g, b }) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const over = (top, under) => ({ r: top.r * top.a + under.r * (1 - top.a), g: top.g * top.a + under.g * (1 - top.a), b: top.b * top.a + under.b * (1 - top.a), a: 1 });
  const backgroundOf = (el) => {
    const chain = [];
    for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor); chain.push(c); if (c.a === 1) break; }
    let color = { r: 255, g: 255, b: 255, a: 1 };
    const bodyBg = parse(getComputedStyle(document.body).backgroundColor);
    if (bodyBg.a > 0) color = over(bodyBg, color);
    for (const c of chain.reverse()) color = over(c, color);
    return color;
  };
  const small = [], poor = [];
  const targets = document.querySelectorAll("main a[href], main button, main input:not([type=hidden]), main select, header a, header button, footer a");
  for (const el of targets) {
    const box = el.getBoundingClientRect();
    if (!box.width || !box.height || getComputedStyle(el).visibility === "hidden") continue;
    if (el.closest("[hidden]")) continue;
    if (box.height < 43.5 && !(el.tagName === "A" && getComputedStyle(el).display === "inline" && el.closest("p, li") && box.height >= 20 && el.closest(".t-small, .guide-line, .home-trust, .footer-note"))) {
      small.push({ tag: el.tagName, text: (el.innerText || el.value || el.getAttribute("aria-label") || "").trim().slice(0, 40), w: Math.round(box.width), h: Math.round(box.height) });
    }
  }
  const walker = document.createTreeWalker(document.querySelector("main"), NodeFilter.SHOW_TEXT);
  const seen = new Set();
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    if (!node.textContent.trim()) continue;
    const el = node.parentElement;
    if (seen.has(el) || el.closest("script, style, [hidden]")) continue;
    seen.add(el);
    const cs = getComputedStyle(el);
    if (cs.visibility === "hidden" || cs.display === "none") continue;
    const bg = backgroundOf(el), fg = over(parse(cs.color), bg);
    const ratio = (Math.max(lum(fg), lum(bg)) + 0.05) / (Math.min(lum(fg), lum(bg)) + 0.05);
    const size = parseFloat(cs.fontSize), bold = parseInt(cs.fontWeight, 10) >= 700;
    const need = size >= 24 || (size >= 18.66 && bold) ? 3 : 4.5;
    if (ratio < need) poor.push({ text: node.textContent.trim().slice(0, 40), ratio: Math.round(ratio * 100) / 100, need, size });
  }
  return { small, poor, overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth };
};

(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  const report = [];
  for (const [name, path] of Object.entries(scenes)) {
    for (const width of [390, 1440]) {
      for (const scheme of ["light", "dark"]) {
        const context = await browser.newContext({ viewport: { width, height: 900 }, deviceScaleFactor: 1, colorScheme: scheme });
        const page = await context.newPage();
        const answer = await page.goto(base + path, { waitUntil: "load" });
        await page.waitForTimeout(250);
        const file = `${out}/${prefix}-${name}-${width}-${scheme === "dark" ? "night" : "day"}.png`;
        await page.screenshot({ path: file, fullPage: true });
        const found = await page.evaluate(probe);
        report.push({ name, width, scheme, status: answer.status(), ...found });
        await context.close();
      }
    }
  }
  // Scripts off: the landing page, a typed name and a disease must draw and be usable.
  const off = await browser.newContext({ viewport: { width: 390, height: 900 }, javaScriptEnabled: false });
  const page = await off.newPage();
  const noScript = [];
  for (const path of ["/trials", "/trials?q=breast", `/trials?disease=${MS}&country=France`]) {
    const answer = await page.goto(base + path);
    noScript.push({ path, status: answer.status(), form: await page.locator("form#trials-form").count(),
                    rows: await page.locator("li.t-row").count(), matches: await page.locator("a.t-match").count() });
  }
  await off.close();
  await browser.close();
  fs.writeFileSync(`${out}/${prefix}-checks.json`, JSON.stringify({ report, noScript }, null, 1));
  let bad = 0;
  for (const r of report) {
    const problems = [];
    if (r.status !== 200) problems.push(`status ${r.status}`);
    if (r.small.length) problems.push(`small targets: ${JSON.stringify(r.small)}`);
    if (r.poor.length) problems.push(`contrast: ${JSON.stringify(r.poor.slice(0, 6))}`);
    if (r.overflowX > 0) problems.push(`sideways scroll ${r.overflowX}px`);
    if (problems.length) { bad++; console.log(`${r.name} ${r.width} ${r.scheme}: ${problems.join(" | ")}`); }
  }
  console.log(`scenes drawn: ${report.length}, with a problem: ${bad}`);
  console.log("scripts off:", JSON.stringify(noScript));
})();
