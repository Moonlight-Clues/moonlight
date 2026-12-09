// Ticket FIRST1. Opens disease pages in a real browser, day and night, at widths from 320 to 1440 px.
// For each: which panel is open, the line above the tabs (text and box), the smallest tab and tile
// height, and any sideways scroll. Every request but the server's own is refused.
// Usage: node layout.js <base url> <json list of paths> [screenshot folder]
const { chromium } = require("playwright");
const [base, pathsJson, shots] = process.argv.slice(2);
const paths = JSON.parse(pathsJson);
const WIDTHS = [320, 360, 390, 768, 1024, 1280, 1440];

(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const path of paths) {
    out[path] = {};
    for (const scheme of ["light", "dark"]) {
      for (const width of WIDTHS) {
        const context = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: scheme,
                                                   deviceScaleFactor: shots ? 2 : 1 });
        const page = await context.newPage();
        const errors = [];
        page.on("pageerror", e => errors.push(String(e)));
        await page.route("**/*", route => route.request().url().startsWith(base) ? route.continue() : route.abort());
        await page.goto(base + path, { waitUntil: "load" });
        await page.waitForFunction(() => {
          const l = document.getElementById("clues-loading");
          const p = document.getElementById("clues-problem");
          return !l || l.hidden || (p && !p.hidden);
        }, null, { timeout: 30000 }).catch(() => {});
        const seen = await page.evaluate(() => {
          const shown = ["approved", "trials", "clues"].filter(n => !document.getElementById("panel-" + n).hidden);
          const selected = [...document.querySelectorAll('[data-slot="tabs"] [data-tab]')]
            .filter(t => t.getAttribute("aria-selected") === "true" || t.classList.contains("on")).map(t => t.dataset.tab);
          const line = document.getElementById("first-tab-line");
          const box = line ? line.getBoundingClientRect() : null;
          const tabs = document.getElementById("tabs").getBoundingClientRect();
          const tiles = document.getElementById("tiles").getBoundingClientRect();
          const taps = [...document.querySelectorAll('[data-slot="tabs"] [data-tab], #tiles a.tile')]
            .map(e => e.getBoundingClientRect()).map(r => Math.min(r.height, r.width));
          return {
            shown, selected,
            mode: document.documentElement.getAttribute("data-mode"),
            line: line ? line.textContent : null,
            lineVisible: !!(box && box.width > 0 && box.height > 0),
            lineAboveTabs: !!(box && box.bottom <= tabs.top),
            lineInside: !!(box && box.left >= 0 && box.right <= document.documentElement.clientWidth),
            tilesToLine: box ? Math.round(box.top - tiles.bottom) : null,
            lineToTabs: box ? Math.round(tabs.top - box.bottom) : null,
            smallestTap: Math.min(...taps),
            sideways: document.documentElement.scrollWidth - document.documentElement.clientWidth,
            address: location.pathname + location.search,
          };
        });
        seen.errors = errors;
        out[path][`${scheme}-${width}`] = seen;
        if (shots && (width === 390 || width === 1440)) {
          const name = path.replace(/^\/disease\//, "").replace(/[^a-z0-9-]/g, "_");
          await page.evaluate(() => { document.getElementById("tiles").scrollIntoView(); window.scrollBy(0, -140); });
          await page.screenshot({ path: `${shots}/${name}-${width}-${scheme === "light" ? "day" : "night"}.png` });
        }
        await context.close();
      }
    }
  }
  await browser.close();
  process.stdout.write(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
