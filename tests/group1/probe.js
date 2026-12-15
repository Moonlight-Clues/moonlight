// Ticket GROUP1. Measures the "Proteins it acts on" box of saved medicine pages in Chromium. No network: every
// address is refused, so no web font loads and the box is drawn in a fallback font, as in CI.
//   node tests/group1/probe.js <plan.json>   plan: [{file, width, mode, wide, open, shot}]
//   mode: "light" | "dark"; wide: draw every word in a wide font (DejaVu Sans or Verdana, a little letter-spaced);
//   open: open every group first. Prints one JSON array, one entry per plan item.
const { chromium } = require('playwright');
const fs = require('fs');

const PLAN = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const WIDE = '*{font-family:"DejaVu Sans",Verdana,sans-serif!important;letter-spacing:.01em!important}';

const MEASURE = `(() => {
  const box = el => { const r = el.getBoundingClientRect(); return { l: r.left, t: r.top, r: r.right, b: r.bottom, w: r.width, h: r.height }; };
  // the lines a block of text is drawn on, and the words on its last line
  const lines = el => {
    const range = document.createRange(), words = [], tops = [];
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      const re = /\\S+/g; let m;
      while ((m = re.exec(n.data))) {
        range.setStart(n, m.index); range.setEnd(n, m.index + m[0].length);
        const rects = range.getClientRects(); if (!rects.length) continue;
        const top = Math.round(rects[rects.length - 1].top);
        words.push({ w: m[0], top }); if (!tops.includes(top)) tops.push(top);
      }
    }
    const last = tops.length ? Math.max(...tops) : null;
    return { count: tops.length, lastLine: words.filter(x => x.top === last).map(x => x.w) };
  };
  const section = document.getElementById('proteins');
  const out = { overflow: document.documentElement.scrollWidth > innerWidth, sectionBox: box(section),
                headings: [], groups: [], ones: [], outside: [] };
  for (const h of section.querySelectorAll('h2, .ghead, .pname b, .pname .full')) {
    out.headings.push({ text: h.textContent, ...lines(h) });
  }
  const sb = box(section);
  for (const el of section.querySelectorAll('*')) {
    const r = el.getBoundingClientRect();
    if (r.width && (r.right > sb.r + 0.5 || r.left < sb.l - 0.5 || el.scrollWidth > el.clientWidth + 1 && getComputedStyle(el).overflowX !== 'visible'))
      out.outside.push(el.className || el.tagName);
  }
  for (const row of section.querySelectorAll('.prow[data-kind="group"]')) {
    const summary = row.querySelector('summary'), list = row.querySelector('.pgroup');
    const items = [...row.querySelectorAll('.pgroup li')].map(li => {
      const sym = li.querySelector(':scope > b'), full = li.querySelector('.pfull');
      const name = full.firstChild && full.firstChild.nodeType === 3 ? full.firstChild : null;
      let nameLines = 0;
      if (name) { const r = document.createRange(); r.selectNodeContents(name);
        nameLines = new Set([...r.getClientRects()].map(x => Math.round(x.top))).size; }
      return { symbol: sym.textContent, li: box(li), sym: box(sym), full: box(full), nameLines,
               dir: (li.querySelector('.pdir') || {}).textContent || null };
    });
    out.groups.push({ open: row.querySelector('details').open, rowBox: box(row), summary: box(summary),
      summaryText: [...summary.querySelectorAll(':scope > span')].filter(s => s.offsetParent || s.getClientRects().length).map(s => s.textContent).join(''),
      groupDir: (row.querySelector(':scope > .pdir') || {}).textContent || null,
      columns: list ? getComputedStyle(list).columnCount : null, items });
  }
  for (const row of section.querySelectorAll('.prow[data-kind="one"]')) {
    out.ones.push({ row: box(row), name: box(row.querySelector('.pname')), dir: box(row.querySelector(':scope > .pdir')),
                    dirText: row.querySelector(':scope > .pdir').textContent });
  }
  return out;
})()`;

(async () => {
  const browser = await chromium.launch();
  const results = [];
  for (const item of PLAN) {
    const context = await browser.newContext({ viewport: { width: item.width, height: 900 }, colorScheme: item.mode });
    await context.route('**/*', route => route.abort());
    const page = await context.newPage();
    await page.setContent(fs.readFileSync(item.file, 'utf8'), { waitUntil: 'domcontentloaded' });
    await page.evaluate(m => document.documentElement.setAttribute('data-mode', m), item.mode);
    if (item.wide) await page.addStyleTag({ content: WIDE });
    if (item.open) await page.evaluate(() => document.querySelectorAll('#proteins details.machine').forEach(d => { d.open = true; }));
    const m = await page.evaluate(MEASURE);
    if (item.shot) {
      const section = await page.$('#proteins');
      await page.evaluate(() => document.getElementById('proteins').scrollIntoView());
      await section.screenshot({ path: item.shot });
    }
    results.push({ ...item, ...m });
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(results));
})().catch(e => { console.error(e); process.exit(1); });
