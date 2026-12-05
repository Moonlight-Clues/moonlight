// Ticket UI1. Measures saved medicine pages in Chromium. No network: every address is refused.
//   node tests/ui1/probe.js <plan.json>      plan: [{file, width, mode}]   mode: "light" | "dark"
// Prints one JSON array, one entry per plan item. test_ui1_medicine_ui.py reads it.
const { chromium } = require('playwright');
const fs = require('fs');

const PLAN = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));

function lum([r, g, b]) {
  const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
  return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
}
function ratio(a, b) { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); }

const MEASURE = `(() => {
  const box = el => { const r = el.getBoundingClientRect(); return { l: r.left, t: r.top, r: r.right, b: r.bottom, w: r.width, h: r.height }; };
  const rgb = c => (c.match(/[\\d.]+/g) || []).slice(0, 3).map(Number);
  const out = { rows: [], boxed: null, warning: null, overflow: document.documentElement.scrollWidth > innerWidth };
  for (const li of document.querySelectorAll('li.trow:not(.crow)')) {
    const name = li.querySelector('a > span:last-child'), meta = li.querySelector('.tmeta');
    out.rows.push({ name: name.textContent, li: box(li), link: box(li.querySelector('a')), nameBox: box(name),
                    meta: meta ? box(meta) : null, metaText: meta ? meta.textContent : null });
  }
  const bw = document.getElementById('boxed-warning');
  if (bw) {
    const cs = getComputedStyle(bw), s = bw.querySelector('.bw-sentence'), a = bw.querySelector('a');
    const page = getComputedStyle(document.body).backgroundColor;
    out.boxed = { lineHeight: cs.lineHeight, fontSize: cs.fontSize, padTop: cs.paddingTop, padLeft: cs.paddingLeft,
      barWidth: cs.borderLeftWidth, barStyle: cs.borderLeftStyle, barColor: rgb(cs.borderLeftColor),
      borderWidth: cs.borderTopWidth, borderColor: rgb(cs.borderTopColor),
      bg: rgb(cs.backgroundColor), sentenceWeight: s ? getComputedStyle(s).fontWeight : null,
      sentenceColor: rgb(getComputedStyle(s || bw).color), linkColor: a ? rgb(getComputedStyle(a).color) : null,
      sentence: box(s || bw), link: a ? box(a) : null, box: box(bw), page: rgb(page),
      hit: a ? (() => { const r = getComputedStyle(a, '::after'); return { h: parseFloat(r.height), content: r.content }; })() : null };
  }
  const w = document.querySelector('.wrong-warning');
  if (w) out.warning = { color: rgb(getComputedStyle(w).color), border: rgb(getComputedStyle(w).borderTopColor) };
  return out;
})()`;

(async () => {
  const browser = await chromium.launch();
  const results = [];
  for (const item of PLAN) {
    const context = await browser.newContext({ viewport: { width: item.width, height: 800 },
      colorScheme: item.mode, javaScriptEnabled: true });
    await context.route('**/*', route => route.abort());
    const page = await context.newPage();
    await page.setContent(fs.readFileSync(item.file, 'utf8'), { waitUntil: 'domcontentloaded' });
    await page.evaluate(m => document.documentElement.getAttribute('data-mode') || document.documentElement.setAttribute('data-mode', m), item.mode);
    const m = await page.evaluate(MEASURE);
    if (m.boxed) {
      m.boxed.textRatio = ratio(m.boxed.sentenceColor, m.boxed.bg);
      m.boxed.linkRatio = ratio(m.boxed.linkColor, m.boxed.bg);
      m.boxed.barRatio = ratio(m.boxed.barColor, m.boxed.bg);
      m.boxed.barVsPage = ratio(m.boxed.barColor, m.boxed.page);
    }
    if (item.shot) await page.screenshot({ path: item.shot, fullPage: false });
    results.push({ ...item, ...m });
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(results));
})();
