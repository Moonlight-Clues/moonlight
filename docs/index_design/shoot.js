// DW3 design study. Takes the 390 px shots and measures how long the lists are.
//   node docs/index_design/shoot.js
// Reads the mock_*.html files beside it and two live pages (home, PAH), on
// which it only draws the proposed link in the browser. Writes *.png and measures.json.
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const here = __dirname;
const file = (n) => 'file://' + path.join(here, n);
const LIVE = 'https://moonlightclues.com';

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
  const page = await ctx.newPage();
  const measures = {};
  const shot = async (name, clip) => { if (clip) { await page.setViewportSize({ width: 390, height: clip.height }); await page.waitForTimeout(120); }
    await page.screenshot({ path: path.join(here, name) });
    if (clip) await page.setViewportSize({ width: 390, height: 844 }); };
  const settle = async () => { await page.evaluate(() => document.fonts.ready); await page.waitForTimeout(250); };

  for (const kind of ['counts', 'names']) {
    await page.goto(file(`mock_az_${kind}.html`)); await settle();
    await shot(`az_${kind}_390_first.png`);
    measures[kind] = await page.evaluate(() => {
      const out = { page: document.documentElement.scrollHeight, letters: {} };
      document.querySelectorAll('.ix-sec').forEach((s) => { out.letters[s.id] = Math.round(s.getBoundingClientRect().height); });
      out.tall = [...document.querySelectorAll('.ix-list a')].filter((a) => a.getBoundingClientRect().height > (a.querySelector('small') ? 62 : 46)).length;
      return out;
    });
    // the start of the list, and the row around Cystic fibrosis
    await page.evaluate(() => document.getElementById('letters').scrollIntoView()); await page.waitForTimeout(150);
    await shot(`az_${kind}_390_list.png`);
    await page.evaluate(() => { const a = [...document.querySelectorAll('.ix-list b')].find((b) => b.textContent === 'Cutaneous polyarteritis nodosa'); window.scrollTo({ top: a.getBoundingClientRect().top + scrollY - 90, behavior: 'instant' }); });
    await page.waitForTimeout(150);
    await shot(`az_${kind}_390_rows.png`, { x: 0, y: 62, width: 390, height: 520 });
  }

  await page.goto(file('mock_az_counts.html')); await settle();
  await page.fill('#ix-box', 'pulm'); await page.waitForTimeout(150);
  await page.evaluate(() => document.querySelector('.ix-filter').scrollIntoView()); await page.waitForTimeout(150);
  measures.filter_pulm = await page.evaluate(() => document.getElementById('ix-count').textContent);
  await shot('filter_390.png');
  await page.fill('#ix-box', 'pah'); await page.waitForTimeout(150);
  await page.setViewportSize({ width: 390, height: 330 });
  await page.evaluate(() => document.querySelector('.ix-filter').scrollIntoView()); await page.waitForTimeout(150);
  await shot('filter_none_390.png', { height: 330 });

  await page.goto(file('mock_az_counts_def_b.html')); await settle();
  await shot('def_b_390.png', { x: 0, y: 150, width: 390, height: 330 });
  await page.goto(file('mock_letter_c.html')); await settle();
  await shot('letter_c_390_first.png');
  measures.letter_c_page = await page.evaluate(() => document.documentElement.scrollHeight);
  await page.goto(file('mock_areas.html')); await settle();
  await shot('areas_390_first.png');
  await page.screenshot({ path: path.join(here, 'areas_390_full.png'), fullPage: true });

  // The two live pages, with the proposed link drawn on top in the browser only.
  await page.goto(LIVE + '/', { waitUntil: 'load' }); await settle();
  await page.evaluate(() => {
    const chips = [...document.querySelectorAll('.chip')].find((c) => c.textContent.trim() === 'Pulmonary arterial hypertension').closest('.chips');
    const p = document.createElement('p'); p.className = 'fine'; p.style.margin = '18px 0 0';
    p.innerHTML = '<a href="/diseases" style="display:inline-flex;align-items:center;min-height:44px;font-size:14px">Browse diseases, A to Z</a>';
    chips.parentNode.insertBefore(p, chips.nextSibling);
    const c = [...document.querySelectorAll('.footer-note a')].find((a) => a.textContent === 'Corrections');
    if (c) c.insertAdjacentHTML('beforebegin', '<a href="/diseases">Diseases</a> · ');
  });
  await shot('home_link_390.png');
  await page.goto(LIVE + '/disease/pulmonary-arterial-hypertension', { waitUntil: 'load' }); await settle();
  await page.evaluate(() => {
    const span = document.querySelector('.crumbs li:nth-child(2) span');
    span.outerHTML = '<a href="/diseases">Diseases</a>';
  });
  await shot('disease_crumb_390.png', { x: 0, y: 150, width: 390, height: 240 });

  fs.writeFileSync(path.join(here, 'measures.json'), JSON.stringify(measures, null, 1));
  console.log(JSON.stringify({ ...measures, counts: { ...measures.counts, letters: undefined }, names: { ...measures.names, letters: undefined } }));
  console.log('C', measures.counts.letters.c, measures.names.letters.c);
  await browser.close();
})();
