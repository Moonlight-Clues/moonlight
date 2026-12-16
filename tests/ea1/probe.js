// Ticket EA1: open the expanded access list page in a real browser and measure it.
// node tests/ea1/probe.js <config.json>  ->  prints one JSON report on stdout.
const fs = require('fs');
const { chromium } = require('playwright');

const cfg = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const TAPS = '.ea-chip, .ea-nct, .ea-crumb, .ea-clear, .ea-box input, .t-band a, .ea-band a, .ea-row a, .ea-more > summary, .ea-sec-head, .ea-top';  // EA7b: every row link, folds
const LABELS = '.ea-chip, .ea-nct, .ea-crumb, .ea-clear, .ea-label, .ea-sec-head h2, .ea-cnt, .ea-paused h3, '
  + '.ea-sky h1, .ea-number, .ea-number-line, .ea-not h2, .ea-band p, .ea-band a, .t-band a, .ea-med, .ea-dis, .ea-who, .ea-date';

function measure(args) {
  const [taps, labels] = args;
  const doc = document.documentElement;
  const out = { scrollWidth: doc.scrollWidth, clientWidth: doc.clientWidth, small: [], cut: [] };
  for (const el of document.querySelectorAll(taps)) {
    const r = el.getBoundingClientRect();
    if (!r.width && !r.height) continue;   // hidden
    if (r.height < 44 || r.width < 44) out.small.push(`${el.className || el.tagName} ${Math.round(r.width)}x${Math.round(r.height)} ${el.textContent.trim().slice(0, 30)}`);
  }
  for (const el of document.querySelectorAll(labels)) {
    const r = el.getBoundingClientRect();
    if (!r.width && !r.height) continue;
    const s = getComputedStyle(el);
    const clipsX = el.scrollWidth > el.clientWidth + 1 && s.overflowX !== 'visible';
    const clipsY = el.scrollHeight > el.clientHeight + 1 && s.overflowY !== 'visible';
    const spills = el.scrollWidth > el.clientWidth + 1 && el.clientWidth > 0;
    const off = r.left < -1 || r.right > doc.clientWidth + 1;
    if (clipsX || clipsY || spills || off) out.cut.push(`${el.className || el.tagName}: ${el.textContent.trim().slice(0, 40)}`);
  }
  const ambers = [...document.querySelectorAll('.ea-am')].filter(a => a.getBoundingClientRect().height > 0);
  out.ambers = ambers.length;
  out.amberBroken = ambers.filter(a => a.getClientRects().length !== 1).map(a => a.textContent);
  const probe = document.querySelector('.ea-med');
  out.usedFont = probe ? getComputedStyle(probe).fontFamily : '';
  const seen = [...document.querySelectorAll('.ea-row')].filter(r => r.getBoundingClientRect().height > 0);
  out.rows = seen.length;
  out.records = new Set(seen.map(r => ((r.querySelector('.ea-nct') || {}).textContent || '').trim().slice(0, 11))).size;
  return out;
}

(async () => {
  const browser = await chromium.launch();
  const report = [];
  try {
    for (const width of cfg.widths) for (const scheme of cfg.schemes) for (const font of cfg.fonts) {
      const ctx = await browser.newContext({ viewport: { width, height: 800 }, colorScheme: scheme, deviceScaleFactor: 1 });
      await ctx.route(/^https?:/, r => r.abort());   // no network: the counting script and fonts stay out
      const page = await ctx.newPage();
      await page.goto('file://' + cfg.page);
      await page.addStyleTag({ content: `*{font-family:"${font}" !important}` });
      // EA7b: each department is a closed fold; open them all, as a reader can, and measure every row
      await page.evaluate(() => document.querySelectorAll('details').forEach(d => { d.open = true; }));
      const m = await page.evaluate(measure, [TAPS, LABELS]);
      // the filter: a word no row holds shows the no-match line and hides every row
      await page.fill('.ea-box input', 'zzzzqqq');
      const none = await page.evaluate(() => ({
        rows: [...document.querySelectorAll('.ea-row')].filter(r => r.getBoundingClientRect().height > 0).length,
        message: (document.querySelector('#ea-none') || {}).textContent || '',
        noneShown: !!document.querySelector('#ea-none') && document.querySelector('#ea-none').getBoundingClientRect().height > 0,
      }));
      const after = await page.evaluate(measure, [TAPS, LABELS]);
      report.push({ width, scheme, font, ...m, filtered: none, filteredScroll: after.scrollWidth - after.clientWidth });
      await ctx.close();
    }
    // scripts off: every row is there to read
    const off = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 390, height: 800 } });
    await off.route(/^https?:/, r => r.abort());
    const p = await off.newPage();
    await p.goto('file://' + cfg.page);
    await p.evaluate(() => document.querySelectorAll('details').forEach(d => { d.open = true; }));  // opened by hand
    const offReport = await p.evaluate(measure, [TAPS, LABELS]);
    offReport.filterShown = await p.evaluate(() => { const f = document.querySelector('#ea-filter'); return !!f && f.getBoundingClientRect().height > 0; });
    await off.close();
    // which font Chromium really used for a row name, to tell an installed font from a fallback
    const fp = await browser.newContext();
    const q = await fp.newPage();
    const widths = {};
    for (const font of cfg.fonts.concat(['monospace'])) {
      await q.setContent(`<span style="font:16px '${font}', monospace">Expanded access WWWiiilll 0123</span>`);
      widths[font] = await q.evaluate(() => document.querySelector('span').getBoundingClientRect().width);
    }
    await fp.close();
    process.stdout.write(JSON.stringify({ report, scriptsOff: offReport, fontWidths: widths }));
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exit(1); });
