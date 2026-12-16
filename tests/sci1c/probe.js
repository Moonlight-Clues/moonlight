// Ticket SCI1c: open pages holding the "For scientists" box in a real browser and measure them.
// node tests/sci1c/probe.js <config.json>  ->  prints one JSON report on stdout.
// config: {widths, schemes, fonts, pages: [{name, file}], shots: folder or ""}
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const cfg = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));

function measure() {
  const doc = document.documentElement;
  const box = document.getElementById('for-scientists');
  const visible = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && el.checkVisibility(); };
  const out = { scrollWidth: doc.scrollWidth, clientWidth: doc.clientWidth, open: box.open, off: [], small: [] };
  const right = box.getBoundingClientRect().right;
  for (const el of box.querySelectorAll('*')) {
    if (!visible(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.left < -1 || r.right > right + 1) out.off.push(`${el.tagName}.${el.className}: ${el.textContent.trim().slice(0, 40)}`);
  }
  for (const el of box.querySelectorAll('summary, a')) {
    if (!visible(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.height < 44) out.small.push(`${el.tagName} ${Math.round(r.width)}x${Math.round(r.height)} ${el.textContent.trim().slice(0, 30)}`);
  }
  out.links = [...box.querySelectorAll('a')].filter(visible).length;
  out.items = [...box.querySelectorAll('li')].filter(visible).length;
  out.usedFont = getComputedStyle(box).fontFamily;
  out.ink = getComputedStyle(box.querySelector('.sci-t')).color;
  out.paper = getComputedStyle(box).backgroundColor;
  return out;
}

(async () => {
  const browser = await chromium.launch();
  const report = [];
  try {
    for (const one of cfg.pages) {
      for (const width of cfg.widths) for (const scheme of cfg.schemes) for (const font of cfg.fonts) {
        for (const scripts of [true, false]) {
          const ctx = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: scheme,
                                                 deviceScaleFactor: 1, javaScriptEnabled: scripts });
          await ctx.route(/^https?:/, r => r.abort());   // no network
          const page = await ctx.newPage();
          // the font rule goes into the page itself: addStyleTag needs scripts on
          const html = fs.readFileSync(one.file, 'utf8')
            .replace('</head>', `<style>*{font-family:"${font}" !important}</style></head>`);
          await page.setContent(html, { waitUntil: 'load' });
          const closed = await page.evaluate(measure);
          await page.click('#for-scientists > summary');   // a plain <details>: opens with scripts off too
          const opened = await page.evaluate(measure);
          if (cfg.shots && scripts) {
            const box = await page.$('#for-scientists');
            await box.screenshot({ path: path.join(cfg.shots, `${one.name}-${width}-${scheme}-${font.replace(/ /g, '')}.png`) });
          }
          report.push({ page: one.name, width, scheme, font, scripts, closed, opened });
          await ctx.close();
        }
      }
    }
  } finally {
    await browser.close();
  }
  process.stdout.write(JSON.stringify(report));
})();
