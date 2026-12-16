// Ticket R2-MEDICINE: open saved medicine pages in a real browser and measure them.
// node tests/r2medicine/probe.js <config.json>  ->  prints one JSON report on stdout.
// config: {widths, schemes, fonts, pages: [{name, file, clues}], shots: folder or ""}
// No network: every outside address is refused (no web font, no counting script). /api/medicine-clues is answered
// from the page's own clues_answer, saved by the test, so the New clues tab draws its real rows.
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const cfg = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const TAPS = '#found a[href], #found button, #found summary';

function measure(taps) {
  const doc = document.documentElement;
  const visible = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && el.checkVisibility(); };
  const out = { scrollWidth: doc.scrollWidth, clientWidth: doc.clientWidth, small: [], off: [] };
  for (const el of document.querySelectorAll(taps)) {
    if (!visible(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.height < 44 - 0.5 || r.width < 44 - 0.5) out.small.push(`${el.id || el.className || el.tagName} ${Math.round(r.width)}x${Math.round(r.height)} ${el.textContent.trim().slice(0, 30)}`);
  }
  for (const el of document.querySelectorAll('#found *')) {
    if (!visible(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.right > doc.clientWidth + 1 || r.left < -1) out.off.push(`${el.id || el.className || el.tagName}`);
  }
  const at = id => { const el = document.getElementById(id); return el && visible(el) ? el.getBoundingClientRect() : null; };
  const order = ['first-line', 'drawing-credit', 'boxed-warning', 'withdrawal-line', 'withdrawn', 'print-page-top', 'tabs',
                 'proteins', 'chem-fold', 'how-we-know', 'sources'];
  out.tops = Object.fromEntries(order.map(id => [id, at(id) ? Math.round(at(id).top) : null]));
  const drawing = document.querySelector('#drawing .mol-pic');
  out.drawing = drawing ? Math.round(drawing.getBoundingClientRect().width) : null;
  const zoom = document.querySelector('#drawing .mol-open svg');
  out.zoom = zoom && visible(zoom) ? (() => { const z = zoom.getBoundingClientRect(), d = drawing.getBoundingClientRect();
    return { w: Math.round(z.width), h: Math.round(z.height), corner: Math.abs(z.right - d.right) < 2 && Math.abs(z.bottom - d.bottom) < 2 }; })() : null;
  const tap = document.querySelector('#drawing .mol-open');
  out.zoomTap = tap && visible(tap) ? [Math.round(tap.getBoundingClientRect().width), Math.round(tap.getBoundingClientRect().height)] : null;
  const title = document.getElementById('medicine-title');
  out.besideName = drawing ? Math.abs(drawing.getBoundingClientRect().top - title.closest('.med-head').getBoundingClientRect().top) < 30 : null;
  out.tiles = [...document.querySelectorAll('#tabs a.tab')].map(a => ({ text: a.textContent.trim().replace(/\s+/g, ' '),
    on: a.classList.contains('on'), h: Math.round(a.getBoundingClientRect().height), top: Math.round(a.getBoundingClientRect().top) }));
  const warn = document.getElementById('boxed-warning');
  out.warning = warn ? getComputedStyle(warn).borderLeftColor + ' ' + getComputedStyle(warn).borderLeftWidth : null;
  out.panels = [...document.querySelectorAll('#found section.panel')].filter(p => !p.hidden).map(p => p.id);
  const one = document.getElementById('clue-one');
  out.clueOne = one && visible(one) ? one.textContent.trim() : null;
  out.clueMeta = [...document.querySelectorAll('#clue-rows .tmeta')].filter(visible).length;
  out.clueRows = [...document.querySelectorAll('#clue-rows > li')].filter(visible).length;
  // Approved: flat rows, the name on the left, Source record on the right, notes under the name in muted words.
  const probeMuted = document.createElement('span');
  probeMuted.style.color = 'var(--muted)';
  document.getElementById('found').appendChild(probeMuted);
  const muted = getComputedStyle(probeMuted).color;
  probeMuted.remove();
  const clear = c => c === 'rgba(0, 0, 0, 0)' || c === 'transparent';
  out.approvedRows = [...document.querySelectorAll('#panel-approved .card')].filter(visible).map(card => {
    const name = card.querySelector('h3[data-slot="disease-name"]').getBoundingClientRect();
    const foot = card.querySelector('.card-foot').getBoundingClientRect();
    const box = card.closest('.cards'), cs = getComputedStyle(card), bs = getComputedStyle(box);
    const notes = [...card.querySelectorAll('.proof-note')].filter(visible);
    const middle = (foot.top + foot.bottom) / 2;
    return {
      folded: !!card.closest('details.wider-box'),
      sourceRight: foot.left >= name.left + 40 && middle >= name.top - 2 && middle <= name.bottom + 2,
      notesUnder: notes.every(p => p.getBoundingClientRect().top >= name.bottom - 1),
      notesMuted: notes.every(p => getComputedStyle(p).color === muted && clear(getComputedStyle(p).backgroundColor)
                                   && parseFloat(getComputedStyle(p).borderTopWidth) === 0),
      notes: notes.length,
      cardFlat: clear(cs.backgroundColor) && cs.boxShadow === 'none' && parseFloat(cs.borderLeftWidth) === 0
                && parseFloat(cs.borderTopWidth) === 0,
      boxPaper: !clear(bs.backgroundColor) && parseFloat(bs.borderTopWidth) === 1,
      boxFlat: clear(bs.backgroundColor) && parseFloat(bs.borderTopWidth) === 0,
    };
  });
  out.font = title ? getComputedStyle(document.querySelector('#first-line') || title).fontFamily : '';
  return out;
}

(async () => {
  const browser = await chromium.launch();
  const report = [];
  try {
    for (const one of cfg.pages) {
      for (const width of cfg.widths) for (const scheme of cfg.schemes) for (const font of cfg.fonts) {
        const ctx = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: scheme, deviceScaleFactor: 1 });
        // the page is served at a made-up address (a page opened from a file cannot ask /api/medicine-clues)
        const html = fs.readFileSync(one.file, 'utf8');
        await ctx.route(/^https?:/, r => {
          const url = new URL(r.request().url());
          if (url.host !== 'moonlight.test') return r.abort();
          if (url.pathname === '/api/medicine-clues') return r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(one.clues || { rows: [], ending: '' }) });
          if (url.pathname === '/medicine/' + one.name) return r.fulfill({ status: 200, contentType: 'text/html', body: html });
          return r.abort();
        });
        const page = await ctx.newPage();
        const errors = [];
        page.on('pageerror', e => errors.push(String(e)));
        await page.goto('http://moonlight.test/medicine/' + one.name);
        await page.evaluate(m => document.documentElement.setAttribute('data-mode', m), scheme);
        await page.addStyleTag({ content: `*{font-family:"${font}" !important}` });
        const first = await page.evaluate(measure, TAPS);
        // every fold open, every "Show {k} more" pressed, then each tab in turn
        const states = { first };
        for (const tab of ['approved', 'trials', 'clues']) {
          if (!(await page.$('#tab-' + tab))) continue;
          await page.click('#tab-' + tab);
          await page.waitForTimeout(50);
          for (let i = 0; i < 40; i++) {
            const more = await page.$('#panel-' + tab + ' .r2-more-btn:visible, #panel-' + tab + ' #clues-rest:visible');
            if (!more) break;
            await more.click();
          }
          await page.evaluate(() => document.querySelectorAll('#found details').forEach(d => { d.open = true; }));
          states[tab] = await page.evaluate(measure, TAPS);
          if (cfg.shots && font === 'Inter' && (width === 390 || width === 1280)) {
            await page.evaluate(() => window.scrollTo(0, 0));
            await page.screenshot({ path: path.join(cfg.shots, `${one.name}-${tab}-${width}-${scheme}.png`), fullPage: true });
          }
        }
        if (cfg.shots && font === 'Inter' && !(await page.$('#tabs'))) {
          await page.screenshot({ path: path.join(cfg.shots, `${one.name}-${width}-${scheme}.png`), fullPage: true });
        }
        report.push({ page: one.name, width, scheme, font, states, errors });
        await ctx.close();
      }
    }
  } finally {
    await browser.close();
  }
  process.stdout.write(JSON.stringify(report));
})();
