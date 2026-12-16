// Ticket EA7b: the expanded access list, folded and tidied, in a real browser.
// node tests/ea7b/probe.js <config.json>  ->  one JSON report on stdout.
const fs = require('fs');
const { chromium } = require('playwright');
const cfg = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));


function state() {
  const seen = el => el.checkVisibility() && el.getBoundingClientRect().height > 0;
  const doc = document.documentElement;
  const secs = [...document.querySelectorAll('.ea-sec')];
  const chips = [...document.querySelectorAll('[data-ea-chip]')];
  const avail = new Set(), paused = new Set();
  for (const r of document.querySelectorAll('.ea-row')) {
    if (!seen(r)) continue;
    (r.dataset.eaOk === '1' ? avail : paused).add(r.dataset.eaNct);
  }
  return {
    height: doc.scrollHeight, overflow: doc.scrollWidth - doc.clientWidth,
    big: document.querySelector('.ea-number').textContent, line: document.querySelector('.ea-number-line').textContent,
    seenAvailable: avail.size, seenPaused: paused.size,
    open: secs.filter(s => s.querySelector('.ea-fold').open).map(s => s.id),
    secs: secs.map(s => ({ id: s.id, shown: seen(s), open: s.querySelector('.ea-fold').open,
      count: s.querySelector('[data-ea-n]').textContent, word: s.querySelector('[data-ea-n]').nextElementSibling.textContent,
      rows: [...s.querySelectorAll('.ea-row')].filter(seen).length })),
    chips: chips.map(c => ({ id: c.dataset.eaChip, shown: seen(c), count: c.querySelector('span').textContent,
      name: c.querySelector('b').textContent })),
    // what comes after the dark band with the filter, in the order drawn (the first two)
    afterSky: (() => {
      const sky = document.querySelector('.ea-sky').getBoundingClientRect().bottom;
      return [...document.querySelector('.ea-page').children].filter(seen)
        .map(el => ({ cls: el.className, top: el.getBoundingClientRect().top })).filter(e => e.top >= sky - 1)
        .sort((a, b) => a.top - b.top).slice(0, 2).map(e => e.cls);
    })(),
  };
}

function rowChecks() {
  const seen = el => el.checkVisibility() && el.getBoundingClientRect().height > 0;
  const doc = document.documentElement;
  const out = { small: [], caps: 0, capsShown: 0, headShown: false, whySemi: 0, nolinkColour: '', textColour: '',
                cut: [], overflow: doc.scrollWidth - doc.clientWidth, links: 0, moreBefore: 0, moreAfter: 0 };
  for (const a of document.querySelectorAll('.ea-row a, .ea-more > summary, .ea-top, .ea-sec-head')) {
    if (!seen(a)) continue;
    out.links++;
    const r = a.getBoundingClientRect();
    if (r.height < 44) out.small.push(`${a.className || a.tagName} ${Math.round(r.height)} ${a.textContent.trim().slice(0, 30)}`);
  }
  const caps = [...document.querySelectorAll('.ea-cap')];
  out.caps = caps.length;
  out.capsShown = caps.filter(seen).length;
  out.capWords = [...new Set(caps.map(c => c.textContent))];
  const cap = caps[0] && getComputedStyle(caps[0]);
  out.capStyle = cap ? { size: cap.fontSize, weight: cap.fontWeight, colour: cap.color } : null;
  out.headShown = [...document.querySelectorAll('.ea-head')].some(seen);
  out.whySemi = [...document.querySelectorAll('.ea-who')].filter(w => w.textContent.includes(';')).length;
  const nl = document.querySelector('.ea-nolink'), dis = document.querySelector('.ea-dis a');
  out.nolinkColour = nl ? getComputedStyle(nl).color : '';
  out.textColour = dis ? getComputedStyle(dis).color : '';
  for (const el of document.querySelectorAll('.ea-med, .ea-dis, .ea-who, .ea-date, .ea-reg, .ea-sec-head h2, .ea-cnt, .ea-top, .ea-more > summary')) {
    if (!seen(el)) continue;
    const r = el.getBoundingClientRect();
    if (el.scrollWidth > el.clientWidth + 1 || r.right > doc.clientWidth + 1 || r.left < -1) out.cut.push(`${el.className}: ${el.textContent.trim().slice(0, 40)}`);
  }
  return out;
}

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
      v.fab = await page.evaluate(() => document.querySelectorAll('.ea-fab').length);
      v.closed = await page.evaluate(state);
      // every row, every fold open (as a reader can open them): links, captions, colours
      await page.evaluate(() => document.querySelectorAll('details').forEach(d => { d.open = true; }));
      v.rows = await page.evaluate(rowChecks);
      v.allOpenHeight = await page.evaluate(() => document.documentElement.scrollHeight);
      await page.evaluate(() => document.querySelectorAll('details').forEach(d => { d.open = false; }));
      // a chip tap opens its fold and lands its bar below the safety band
      v.chipTaps = [];
      for (const id of await page.evaluate(() => [...document.querySelectorAll('.ea-chip')].map(a => a.getAttribute('href').slice(1)))) {
        await page.evaluate(() => { window.scrollTo(0, 0); document.querySelectorAll('.ea-fold').forEach(d => { d.open = false; }); });
        await page.click(`.ea-chip[href="#${id}"]`);
        await page.waitForTimeout(40);
        v.chipTaps.push(await page.evaluate(id => {
          const s = document.getElementById(id), head = s.querySelector('.ea-sec-head').getBoundingClientRect();
          const band = document.querySelector('.safety-band').getBoundingClientRect().bottom;
          return { id, open: s.querySelector('.ea-fold').open, others: document.querySelectorAll('.ea-fold[open]').length,
                   top: head.top, bottom: head.bottom, band, vh: innerHeight };
        }, id));
      }
      // the filter
      await page.evaluate(() => { window.scrollTo(0, 0); document.querySelectorAll('.ea-fold').forEach(d => { d.open = false; }); });
      await page.fill('#ea-q', cfg.word);
      v.filtered = await page.evaluate(state);
      v.filtered.firstRowTop = await page.evaluate(() => {
        const r = [...document.querySelectorAll('.ea-row')].find(el => el.checkVisibility());
        return r ? r.getBoundingClientRect().top + scrollY : null;
      });
      v.filtered.filterBottom = await page.evaluate(() => document.querySelector('#ea-filter').getBoundingClientRect().bottom + scrollY);
      await page.click('#ea-clear');
      v.cleared = await page.evaluate(state);
      await ctx.close();
      // an address ending #<department>, where /expanded-access/<department> lands
      const ctx2 = await browser.newContext({ viewport: { width, height: 800 }, colorScheme: scheme, reducedMotion: 'reduce' });
      await ctx2.route(/^https?:/, r => r.abort());
      const p2 = await ctx2.newPage();
      await p2.goto('file://' + cfg.page + '#' + cfg.hashTarget);
      await p2.waitForTimeout(60);
      v.fromAddress = await p2.evaluate(id => {
        const s = document.getElementById(id), head = s.querySelector('.ea-sec-head').getBoundingClientRect();
        return { open: s.querySelector('.ea-fold').open, others: document.querySelectorAll('.ea-fold[open]').length,
                 top: head.top, band: document.querySelector('.safety-band').getBoundingClientRect().bottom, vh: innerHeight };
      }, cfg.hashTarget);
      await ctx2.close();
      report.push(v);
    }
    // scripts off: folds closed, each opens by hand, every row is then there
    const off = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 390, height: 800 } });
    await off.route(/^https?:/, r => r.abort());
    const p = await off.newPage();
    await p.goto('file://' + cfg.page);
    const scriptsOff = { closed: await p.evaluate(() => document.querySelectorAll('.ea-fold[open]').length),
                         folds: await p.evaluate(() => document.querySelectorAll('.ea-fold').length) };
    for (const s of await p.$$('.ea-sec-head')) await s.click();
    scriptsOff.opened = await p.evaluate(() => document.querySelectorAll('.ea-fold[open]').length);
    scriptsOff.records = await p.evaluate(() => new Set([...document.querySelectorAll('.ea-row')]
      .filter(r => r.checkVisibility()).map(r => r.dataset.eaNct)).size);
    await off.close();
    // /corrections at 768 and either side of the 1000 px line, in the page's own fonts and in DejaVu Sans (the
    // widest measured): no sideways scroll, cards up to 1000 px, the table from 1001
    const corrections = {};
    for (const width of [768, 1000, 1001, 1280]) for (const scheme of cfg.schemes) for (const font of ['', 'DejaVu Sans']) {
      const c = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: scheme });
      await c.route(/^https?:/, r => r.abort());
      const cp = await c.newPage();
      await cp.goto('file://' + cfg.corrections);
      if (font) await cp.addStyleTag({ content: `*{font-family:"${font}" !important}` });
      corrections[`${width}-${scheme}-${font || 'page'}`] = await cp.evaluate(() => ({
        overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        table: getComputedStyle(document.querySelector('table')).display,
        ea: [...document.querySelectorAll('tr.row')].filter(r => r.textContent.includes('Expanded access record')).length,
      }));
      await c.close();
    }
    const fp = await browser.newContext();
    const q = await fp.newPage();
    const widths = {};
    for (const font of cfg.fonts.concat(['monospace'])) {
      await q.setContent(`<span style="font:16px '${font}', monospace">Expanded access WWWiiilll 0123</span>`);
      widths[font] = await q.evaluate(() => document.querySelector('span').getBoundingClientRect().width);
    }
    await fp.close();
    process.stdout.write(JSON.stringify({ report, scriptsOff, corrections, fontWidths: widths }));
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exit(1); });
