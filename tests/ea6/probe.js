// Ticket EA6: getting around the expanded access list, in a real browser.
// node tests/ea6/probe.js <config.json>  ->  one JSON report on stdout.
const fs = require('fs');
const { chromium } = require('playwright');
const cfg = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));

const rect = el => { const r = el.getBoundingClientRect(); return { top: r.top, bottom: r.bottom, left: r.left, right: r.right, w: r.width, h: r.height }; };

(async () => {
  const browser = await chromium.launch();
  const report = [];
  try {
    for (const width of cfg.widths) for (const scheme of cfg.schemes) for (const font of cfg.fonts) {
      const ctx = await browser.newContext({ viewport: { width, height: 800 }, colorScheme: scheme, deviceScaleFactor: 1, reducedMotion: 'reduce' });
      await ctx.route(/^https?:/, r => r.abort());
      const page = await ctx.newPage();
      await page.goto('file://' + cfg.page);
      await page.addStyleTag({ content: `*{font-family:"${font}" !important}` });
      const v = { width, scheme, font };
      v.fabAtTop = await page.evaluate(() => { const b = document.querySelector('.ea-fab'); return !!b && b.getBoundingClientRect().height > 0; });
      v.tops = await page.evaluate(() => [...document.querySelectorAll('.ea-sec')].map(s => {
        const a = s.querySelector('.ea-top'), h = s.querySelector('h2'), c = s.querySelector('.ea-cnt');
        const r = a.getBoundingClientRect(), hr = h.getBoundingClientRect();
        return { id: s.id, text: a.textContent.trim(), href: a.getAttribute('href'), w: r.width, h: r.height,
                 rightOfHeading: r.left >= hr.right - 1, lines: a.getClientRects().length, inside: r.right <= document.documentElement.clientWidth + 0.5 && r.left >= 0,
                 afterCount: r.left >= c.getBoundingClientRect().right - 1 };
      }));
      v.scrollWidth = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      // every chip lands its heading fully visible below the sticky safety band
      v.landings = [];
      const ids = await page.evaluate(() => [...document.querySelectorAll('.ea-chip')].map(a => a.getAttribute('href').slice(1)));
      for (const id of ids) {
        await page.evaluate(() => window.scrollTo(0, 0));
        await page.click(`.ea-chip[href="#${id}"]`);
        await page.waitForTimeout(60);
        v.landings.push(await page.evaluate(id => {
          const band = document.querySelector('.safety-band').getBoundingClientRect().bottom;
          const head = document.querySelector('#' + id + ' .ea-sec-head').getBoundingClientRect();
          return { id, band, headTop: head.top, headBottom: head.bottom, vh: innerHeight, hash: location.hash };
        }, id));
      }
      // the round button (phones and tablets): hidden at the top, shown once the chips are off the screen
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.evaluate(() => window.scrollTo(0, 2500));
      await page.waitForTimeout(150);
      v.fab = await page.evaluate(() => {
        const b = document.querySelector('.ea-fab');
        if (!b) return null;
        const r = b.getBoundingClientRect(), s = getComputedStyle(b);
        return { shown: r.height > 0, w: r.width, h: r.height, rightGap: innerWidth - r.right, bottomGap: innerHeight - r.bottom,
                 round: s.borderRadius, bg: s.backgroundColor, color: s.color, text: b.textContent.trim(), tag: b.tagName };
      });
      if (v.fab && v.fab.shown) {
        await page.click('.ea-fab');
        await page.waitForTimeout(100);
        v.afterFab = await page.evaluate(() => {
          const t = document.getElementById('ea-chips'), band = document.querySelector('.safety-band').getBoundingClientRect().bottom;
          const r = t.getBoundingClientRect(), b = document.querySelector('.ea-fab');
          return { focusOnChips: document.activeElement === t, top: r.top, bottom: r.bottom, band, vh: innerHeight,
                   fabHidden: b.getBoundingClientRect().height === 0, scrollY };
        });
      }
      report.push(v);
      await ctx.close();
    }
    const off = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 390, height: 800 } });
    await off.route(/^https?:/, r => r.abort());
    const p = await off.newPage();
    await p.goto('file://' + cfg.page);
    const scriptsOff = await p.evaluate(() => ({ fab: document.querySelectorAll('.ea-fab').length, tops: document.querySelectorAll('.ea-top').length, secs: document.querySelectorAll('.ea-sec').length }));
    await off.close();
    const fp = await browser.newContext();
    const q = await fp.newPage();
    const widths = {};
    for (const font of cfg.fonts.concat(['monospace'])) {
      await q.setContent(`<span style="font:16px '${font}', monospace">Expanded access WWWiiilll 0123</span>`);
      widths[font] = await q.evaluate(() => document.querySelector('span').getBoundingClientRect().width);
    }
    await fp.close();
    process.stdout.write(JSON.stringify({ report, scriptsOff, fontWidths: widths }));
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exit(1); });
