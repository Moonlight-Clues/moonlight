// Ticket EA7a: a record whose register lists no condition, in a real browser.
// node tests/ea7a/probe.js <config.json>  ->  one JSON report on stdout; screenshots to cfg.shots when set.
const fs = require('fs');
const { chromium } = require('playwright');
const cfg = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));

(async () => {
  const browser = await chromium.launch();
  const report = [];
  try {
    for (const width of cfg.widths) for (const scheme of cfg.schemes) {
      const ctx = await browser.newContext({ viewport: { width, height: 800 }, colorScheme: scheme, deviceScaleFactor: 1, reducedMotion: 'reduce' });
      await ctx.route(/^https?:/, r => r.abort());
      const page = await ctx.newPage();
      await page.goto('file://' + cfg.page);
      const row = page.locator(`.ea-row:has(a.ea-nct[href$="${cfg.nct}"])`);
      await row.scrollIntoViewIfNeeded();
      const v = await row.evaluate((li) => {
        const css = el => getComputedStyle(el);
        const dis = li.querySelector('.ea-dis'), gap = dis.querySelector('.ea-gap'), who = li.querySelector('.ea-who');
        const r = li.getBoundingClientRect(), d = dis.getBoundingClientRect();
        const rgb = s => s.match(/[\d.]+/g).slice(0, 3).map(Number);
        const lum = c => { const [R, G, B] = c.map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }); return 0.2126 * R + 0.7152 * G + 0.0722 * B; };
        let bgEl = li, bg = 'rgba(0, 0, 0, 0)';
        while (bgEl && (bg = css(bgEl).backgroundColor) === 'rgba(0, 0, 0, 0)') bgEl = bgEl.parentElement;
        const a = lum(rgb(css(gap).color)), b = lum(rgb(bg));
        // EA7b: the cell also holds its phone caption, so read the gap's own words
        return { section: li.closest('.ea-sec').id, text: gap ? gap.textContent : dis.textContent, gap: !!gap,
                 gapColor: css(gap).color, whoColor: css(who).color, gapSize: css(gap).fontSize, whoSize: css(who).fontSize,
                 contrast: (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05), disHeight: d.height,
                 inside: r.left >= 0 && r.right <= document.documentElement.clientWidth + 0.5,
                 scrollWidth: document.documentElement.scrollWidth - document.documentElement.clientWidth };
      });
      Object.assign(v, { width, scheme });
      if (cfg.shots) await row.screenshot({ path: `${cfg.shots}/ea7a-${width}-${scheme}.png` });
      report.push(v);
      await ctx.close();
    }
  } finally { await browser.close(); }
  process.stdout.write(JSON.stringify(report));
})();
