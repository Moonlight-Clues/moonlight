/* Design review D-2. Before/after crops for the fix list, from the saved mockups. Not app code. */
const { chromium } = require("playwright");
const path = require("path");
const OUT = path.join(__dirname, "crops");
require("fs").mkdirSync(OUT, { recursive: true });
const CROPS = [
  ["tabs_390", "pah", 390, "#tabs", 6],
  ["tabs_360", "hpah", 360, "#tabs", 6],
  ["tiles_390", "hpah", 390, "#tiles", 6],
  ["card_asfotase_390", "fragile_x", 390, "#wider-cards .card", 4],
  ["card_sotatercept_390", "pah", 390, "#approved-cards .card", 4],
  ["proteins_390", "fragile_x", 390, "#proteins", 4],
  ["proteins_1280", "fragile_x", 1280, "#proteins", 4],
  ["safety_360", "pah", 360, ".safety", 0],
  ["left_out_390", "pah", 390, '[data-slot="left-out"]', 4],
  ["page_foot_390", "pah", 390, ".page-actions", 6],
];
(async () => {
  const browser = await chromium.launch();
  for (const [name, key, width, selector, pad] of CROPS) for (const kind of ["before", "after"]) {
    const ctx = await browser.newContext({ viewport: { width, height: 844 }, deviceScaleFactor: 2 });
    const page = await ctx.newPage();
    await page.goto("file://" + path.join(__dirname, `${key}_${kind}.html`));
    await page.addStyleTag({ content: ".mock-note{display:none}" });
    await page.evaluate(() => document.fonts.ready);
    const box = await page.locator(selector).first().boundingBox();
    await page.screenshot({ path: path.join(OUT, `${name}_${kind}.png`), fullPage: true,
      clip: { x: Math.max(0, box.x - pad), y: box.y - pad, width: Math.min(width, box.width + 2 * pad), height: box.height + 2 * pad } });
    await ctx.close();
  }
  await browser.close();
})();
