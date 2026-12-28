// Ticket HOME4. Opens saved pages in Chromium with the whole network stubbed and measures what tests/test_home4.py
// checks: the browse tiles and the scientists link (kind "home"), the open For scientists box (kind "protein"), the
// "Show {k} more" steps of a trial box with scripts on and off (kind "steps"), and the page script's own steps
// builder (kind "script").
//   node tests/home4/probe.js <plan.json>
// plan: {shots: "<folder>" or "", items: [{name, html, width, height, scheme, js, kind, shot?, source?}]}
// Every request is answered here: the page at http://moonlight.test/ and the site font. Anything else is refused.
// Prints one JSON array.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const PLAN = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const PAGE = 'http://moonlight.test/';
const FONT_PATH = '/fonts/space-grotesk-latin-wght-normal.woff2';
const FONT_BYTES = fs.readFileSync(path.join(__dirname, '..', '..', 'web', 'fonts', 'space-grotesk-latin-wght-normal.woff2'));

const COLOURS = `
  const rgb = t => { const m = (t || '').match(/[\\d.]+/g) || [0, 0, 0, 0]; return m.slice(0, 4).map(Number); };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
                     return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  const back = el => { for (let e = el; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor);
                       if (c.length < 4 || c[3] > 0.99) return c.slice(0, 3); } return [255, 255, 255]; };`;

const HOME = `(() => {${COLOURS}
  const loaded = [...document.fonts].some(f => f.family.replace(/"/g, '') === 'Space Grotesk' && f.status === 'loaded');
  const tiles = [...document.querySelectorAll('ul.h3-br > li')].map(li => {
    const a = li.querySelector('a'), b = li.querySelector('b'), r = li.getBoundingClientRect(), s = getComputedStyle(b);
    return { name: b.textContent, top: r.top + scrollY, left: r.left, width: r.width, height: r.height,
             radius: getComputedStyle(a).borderTopLeftRadius, family: s.fontFamily, size: s.fontSize,
             weight: s.fontWeight, fontUsed: loaded };
  });
  const a = document.querySelector('a.h3-sci');
  let sci = null;
  if (a) {
    const r = a.getBoundingClientRect(), s = getComputedStyle(a), note = document.getElementById('home-3d-note');
    sci = { text: a.textContent, href: a.getAttribute('href'), top: r.top + scrollY, height: r.height, width: r.width,
            visible: r.width > 0 && r.height > 0 && s.visibility !== 'hidden', size: s.fontSize,
            decoration: s.textDecorationLine, ratio: ratio(rgb(s.color), back(a)),
            noteBottom: note ? note.getBoundingClientRect().bottom + scrollY : null };
  }
  return { tiles, sci, sideways: document.documentElement.scrollWidth > innerWidth };
})()`;

const PROTEIN = `(() => { const tab = document.getElementById('tab-science'), panel = document.getElementById('science');
  return { boxOpen: !!(tab && tab.getAttribute('aria-current') === 'true' && panel && !panel.hidden),
           sideways: document.documentElement.scrollWidth > innerWidth }; })()`;

const STEPS = `(() => {
  // checkVisibility(): a closed <details> keeps its rows' boxes but does not show them.
  const shown = [...document.querySelectorAll('article.card')].filter(c => c.checkVisibility()).length;
  const button = [...document.querySelectorAll('summary.r2-more-btn')].find(s => s.checkVisibility());
  return { shown, button: button ? button.textContent : null };
})()`;

(async () => {
  const browser = await chromium.launch();
  const out = [];
  try {
    for (const item of PLAN.items) {
      const context = await browser.newContext({ viewport: { width: item.width, height: item.height }, colorScheme: item.scheme,
                                                 javaScriptEnabled: item.js, reducedMotion: 'reduce', deviceScaleFactor: item.shot ? 2 : 1 });
      const page = await context.newPage();
      await page.route('**/*', route => {
        const url = route.request().url(), u = new URL(url);
        if (u.host === 'moonlight.test' && u.pathname === '/') return route.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: fs.readFileSync(item.html) });
        if (u.host === 'moonlight.test' && u.pathname === FONT_PATH) return route.fulfill({ status: 200, contentType: 'font/woff2', body: FONT_BYTES });
        return route.abort();
      });
      await page.goto(PAGE, { waitUntil: 'load' });
      await page.evaluate(() => document.fonts.ready);
      const result = { name: item.name, width: item.width, scheme: item.scheme };
      if (item.kind === 'home') Object.assign(result, await page.evaluate(HOME));
      if (item.kind === 'protein') Object.assign(result, await page.evaluate(PROTEIN));
      if (item.kind === 'steps') {
        result.steps = [];
        result.focus = [];
        for (let n = 0; n < 5; n++) {
          const now = await page.evaluate(STEPS);
          result.steps.push(now);
          if (!now.button) break;
          await page.locator('summary.r2-more-btn:visible').first().click();
          if (item.js) result.focus.push(await page.evaluate(() => {
            const el = document.activeElement, card = el && el.closest('article.card');
            return card ? card.querySelector('h3').textContent : null;
          }));
        }
        result.oneList = await page.evaluate(() => document.querySelectorAll('#more-trials-cards > article.card').length === 23);
      }
      if (item.kind === 'script') {
        Object.assign(result, await page.evaluate(source => {
          const moreSteps = new Function('const STEP = 10;\n' + source + '\nreturn moreSteps;')();
          const rows = [];
          for (let k = 0; k < 13; k++) { const li = document.createElement('li'); li.className = 'x'; li.textContent = String(k); rows.push(li); }
          return { html: moreSteps('more-trials-cards', rows, 'ul', 'r-rows', 'more-trials-rest').outerHTML,
                   empty: moreSteps('x-rows', [], 'ul', 'r-rows', '') };
        }, item.source));
      }
      if (PLAN.shots && item.shot) {
        await page.screenshot({ path: path.join(PLAN.shots, item.name + '.png'), fullPage: true, animations: 'disabled' });
      }
      out.push(result);
      await context.close();
    }
  } finally {
    await browser.close();
  }
  process.stdout.write(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
