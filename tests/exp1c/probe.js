// Pass EXP1c. Opens the home page in Chromium with the whole network stubbed and measures the "Or browse" cards at
// each width, day and night, and takes a picture of the Clinical trials card.
//   node tests/exp1c/probe.js <plan.json>
// plan: {shots: "<folder>" or "", items: [{name, html: "<path>", width, height, scheme: "light"|"dark", js: bool}]}
// Every request is answered here: the page at http://moonlight.test/ and the site font. Anything else is refused.
// Prints one JSON array; tests/test_home_expanded_access_exp1c.py reads it.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const PLAN = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const PAGE = 'http://moonlight.test/';
const FONT_PATH = '/fonts/space-grotesk-latin-wght-normal.woff2';
const FONT_BYTES = fs.readFileSync(path.join(__dirname, '..', '..', 'web', 'fonts', 'space-grotesk-latin-wght-normal.woff2'));

const MEASURE = `(() => {
  const rgb = t => { const m = (t || '').match(/[\\d.]+/g) || [0, 0, 0, 0]; return m.slice(0, 4).map(Number); };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
                     return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  const back = el => { for (let e = el; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor);
                       if (c.length < 4 || c[3] > 0.99) return c.slice(0, 3); } return [255, 255, 255]; };
  const cards = [...document.querySelectorAll('ul.h3-br > li')].map(li => {
    const a = li.querySelector('a'), r = li.getBoundingClientRect(), ar = a.getBoundingClientRect();
    return { name: li.querySelector('b').textContent, top: r.top + scrollY, left: r.left, width: r.width,
             height: r.height, linkW: ar.width, linkH: ar.height,
             ratios: [...li.querySelectorAll('b, span')].map(el => ratio(rgb(getComputedStyle(el).color), back(el))),
             nameLines: Math.round(li.querySelector('b').getBoundingClientRect().height /
                                   parseFloat(getComputedStyle(li.querySelector('b')).lineHeight)) };
  });
  return { cards, sideways: document.documentElement.scrollWidth > innerWidth };
})()`;

(async () => {
  const browser = await chromium.launch();
  const out = [];
  try {
    for (const item of PLAN.items) {
      const context = await browser.newContext({ viewport: { width: item.width, height: item.height }, colorScheme: item.scheme,
                                                 javaScriptEnabled: item.js, reducedMotion: 'reduce', deviceScaleFactor: 1 });
      const page = await context.newPage();
      await page.route('**/*', route => {
        const url = route.request().url(), u = new URL(url);
        if (url === PAGE) return route.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: fs.readFileSync(item.html) });
        if (u.host === 'moonlight.test' && u.pathname === FONT_PATH) return route.fulfill({ status: 200, contentType: 'font/woff2', body: FONT_BYTES });
        return route.abort();
      });
      await page.goto(PAGE, { waitUntil: 'load' });
      await page.evaluate(() => document.fonts.ready);
      const result = { name: item.name, width: item.width, scheme: item.scheme, ...(await page.evaluate(MEASURE)) };
      const trials = page.locator('ul.h3-br > li', { has: page.locator('a[href="/trials"]') });
      result.trialsShot = (await trials.screenshot({ animations: 'disabled' })).toString('base64');
      if (PLAN.shots) {
        await page.locator('ul.h3-br').screenshot({ path: path.join(PLAN.shots, item.name + '.png'), animations: 'disabled' });
      }
      out.push(result);
      await context.close();
    }
  } finally {
    await browser.close();
  }
  process.stdout.write(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
