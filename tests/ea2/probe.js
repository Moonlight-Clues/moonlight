// Ticket EA2: open pages with the expanded access box (and a trial list with the trial-card row) in a real browser
// and measure them. node tests/ea2/probe.js <config.json>  ->  prints one JSON report on stdout.
// config: {widths, schemes, fonts, pages: [{name, file, kind}], shots: folder or ""}
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const cfg = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const TAPS = '.eab > summary, .eab-nct, .eab-show, .eab-idx, .t-ea';
const LABELS = '.eab-t, .eab-tap, .eab-safe, .eab-med, .eab-dis, .eab-who, .eab-date, .eab-nct, .eab-count, .eab-show, '
  + '.eab-temp-h, .eab-wide, .eab-idx, .eab-src, .t-ea b, .t-ea small, .eab-head span';

function measure(args) {
  const [taps, labels] = args;
  const doc = document.documentElement;
  // inside a closed <details> an element still has a size in Chromium: checkVisibility() says whether it is drawn
  const visible = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && el.checkVisibility(); };
  const out = { scrollWidth: doc.scrollWidth, clientWidth: doc.clientWidth, small: [], cut: [] };
  for (const el of document.querySelectorAll(taps)) {
    if (!visible(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.height < 44 || r.width < 44) out.small.push(`${el.className || el.tagName} ${Math.round(r.width)}x${Math.round(r.height)} ${el.textContent.trim().slice(0, 30)}`);
  }
  const box = document.getElementById('expanded-access');
  const boxRight = box ? box.getBoundingClientRect().right : doc.clientWidth;
  for (const el of document.querySelectorAll(labels)) {
    if (!visible(el)) continue;
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    const clipsX = el.scrollWidth > el.clientWidth + 1 && s.overflowX !== 'visible';
    const clipsY = el.scrollHeight > el.clientHeight + 1 && s.overflowY !== 'visible';
    const spills = el.scrollWidth > el.clientWidth + 1 && el.clientWidth > 0;
    const off = r.left < -1 || r.right > doc.clientWidth + 1 || (box && box.contains(el) && r.right > boxRight + 1);
    if (clipsX || clipsY || spills || off) out.cut.push(`${el.className || el.tagName}: ${el.textContent.trim().slice(0, 40)}`);
  }
  const ambers = [...document.querySelectorAll('.eab-am')].filter(visible);
  out.ambers = ambers.length;
  out.amberBroken = ambers.filter(a => a.getClientRects().length !== 1).map(a => a.textContent);
  const rows = [...document.querySelectorAll('.eab-row')].filter(visible);
  out.rows = rows.length;
  out.rowsInHtml = document.querySelectorAll('.eab-row').length;
  out.trialRows = [...document.querySelectorAll('.t-ea')].filter(visible).length;
  if (box) {
    const top = box.getBoundingClientRect().top;
    const third = rows[2] || rows[rows.length - 1];
    out.threeRows = third ? Math.round(third.getBoundingClientRect().bottom - top) : 0;
    const safe = box.querySelector('.eab-safe');
    out.safeFirst = !!safe && visible(safe) && (!rows[0] || safe.getBoundingClientRect().bottom <= rows[0].getBoundingClientRect().top + 1);
    out.open = box.open;
  }
  const probe = document.querySelector('.eab-med') || document.querySelector('.t-ea b');
  out.usedFont = probe ? getComputedStyle(probe).fontFamily : '';
  out.ink = probe ? getComputedStyle(probe).color : '';
  out.paper = box ? getComputedStyle(box).backgroundColor : '';
  return out;
}

async function openAll(page) {
  await page.evaluate(() => {
    const box = document.getElementById('expanded-access');
    if (box) box.querySelector(':scope > summary').click();
  });
  const folds = await page.$$('.eab-more');
  for (const fold of folds) await fold.click();
}

(async () => {
  const browser = await chromium.launch();
  const report = [];
  const scriptsOff = [];
  try {
    for (const one of cfg.pages) {
      for (const width of cfg.widths) for (const scheme of cfg.schemes) for (const font of cfg.fonts) {
        const ctx = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: scheme, deviceScaleFactor: 1 });
        await ctx.route(/^https?:/, r => r.abort());   // no network: the counting script and fonts stay out
        const page = await ctx.newPage();
        const errors = [];
        page.on('pageerror', e => errors.push(String(e)));
        await page.goto('file://' + one.file);
        await page.addStyleTag({ content: `*{font-family:"${font}" !important}` });
        const closed = await page.evaluate(measure, [TAPS, LABELS]);
        let opened = null, all = null;
        if (one.kind !== 'trials') {
          await page.evaluate(() => document.getElementById('expanded-access').querySelector(':scope > summary').click());
          opened = await page.evaluate(measure, [TAPS, LABELS]);
          if (cfg.shots && width === 390 && font === 'Inter') {
            const box = await page.$('#expanded-access');
            await box.screenshot({ path: path.join(cfg.shots, `${one.name}-${width}-${scheme}.png`) });
          }
          const folds = await page.$$('.eab-more');
          for (const fold of folds) await fold.click();
          all = await page.evaluate(measure, [TAPS, LABELS]);
        } else if (cfg.shots && width === 390 && font === 'Inter') {
          const row = await page.$('.t-ea');
          if (row) await (await row.evaluateHandle(el => el.closest('li'))).asElement().screenshot({ path: path.join(cfg.shots, `${one.name}-${width}-${scheme}.png`) });
        }
        report.push({ page: one.name, kind: one.kind, width, scheme, font, closed, opened, all, errors });
        await ctx.close();
      }
      // scripts off: the box and its folds open by hand, every row is there
      const off = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 390, height: 900 } });
      await off.route(/^https?:/, r => r.abort());
      const p = await off.newPage();
      await p.goto('file://' + one.file);
      const closed = await p.evaluate(measure, [TAPS, LABELS]);
      let all = closed;
      if (one.kind !== 'trials') {
        await p.click('#expanded-access > summary');
        for (const fold of await p.$$('.eab-more')) await fold.click();
        all = await p.evaluate(measure, [TAPS, LABELS]);
      }
      scriptsOff.push({ page: one.name, kind: one.kind, closed, all });
      await off.close();
    }
    // the Recruiting now rows: drawn by the page's own script, then given the trial-card row
    let recruiting = null;
    if (cfg.recruiting) {
      const ctx = await browser.newContext({ viewport: { width: 390, height: 900 } });
      // the page asks /api/clues for its Recruiting now rows: served here from the app's own answer, saved by the test
      const html = fs.readFileSync(cfg.recruiting.file, 'utf8');
      const clues = fs.readFileSync(cfg.recruiting.clues, 'utf8');
      await ctx.route(/^https?:/, r => {
        const url = new URL(r.request().url());
        if (url.host !== 'moonlight.test') return r.abort();
        if (url.pathname.startsWith('/api/clues')) return r.fulfill({ status: 200, contentType: 'application/json', body: clues });
        if (url.pathname === '/disease/pulmonary-arterial-hypertension') return r.fulfill({ status: 200, contentType: 'text/html', body: html });
        return r.abort();
      });
      const page = await ctx.newPage();
      const errors = [];
      page.on('pageerror', e => errors.push(String(e)));
      await page.goto('http://moonlight.test/disease/pulmonary-arterial-hypertension?tab=trials');
      await page.waitForSelector('#recruiting-toggle:not(:empty)');
      if (await page.getAttribute('#recruiting-toggle', 'aria-expanded') !== 'true') await page.click('#recruiting-toggle');
      await page.waitForSelector('#recruiting-rows > li');
      await page.waitForTimeout(100);
      recruiting = await page.evaluate((nct) => {
        const rows = [...document.querySelectorAll('#recruiting-rows > li')];
        const marked = rows.filter(li => li.querySelector('.t-ea')).map(li => li.querySelector('.r-nct').textContent.trim());
        const link = document.querySelector('#recruiting-rows .t-ea');
        return { errors: [], rows: rows.length, marked, href: link ? link.getAttribute('href') : '', text: link ? link.textContent : '',
                 height: link ? link.getBoundingClientRect().height : 0, nested: !!document.querySelector('a a') };
      }, cfg.recruiting.nct);
      recruiting.errors = errors;
      if (recruiting.href) {
        await page.click('#recruiting-rows .t-ea');
        recruiting.boxOpenAfterTap = await page.evaluate(() => document.getElementById('expanded-access').open);
      }
      await ctx.close();
    }
    // which font Chromium really used, to tell an installed font from a fallback
    const fp = await browser.newContext();
    const q = await fp.newPage();
    const widths = {};
    for (const font of cfg.fonts.concat(['monospace'])) {
      await q.setContent(`<span style="font:16px '${font}', monospace">Expanded access WWWiiilll 0123</span>`);
      widths[font] = await q.evaluate(() => document.querySelector('span').getBoundingClientRect().width);
    }
    await fp.close();
    process.stdout.write(JSON.stringify({ report, scriptsOff, recruiting, fontWidths: widths }));
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exit(1); });
