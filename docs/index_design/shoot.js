// DW3 design study. Takes the 390 px shots and measures the mockups.
//   node docs/index_design/shoot.js
// Every mockup is opened with scripts turned OFF, so what is measured is what
// a browser with no script draws. Reads the mock_*.html files beside it and two
// live pages (home, PAH), on which it only draws the proposed link in the
// browser (those two need scripts on). Writes *.png and measures.json.
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const here = __dirname;
const file = (n) => 'file://' + path.join(here, n);
const LIVE = 'https://moonlightclues.com';
const listed = JSON.parse(fs.readFileSync(path.join(here, 'listed.json'), 'utf8'));

(async () => {
  const browser = await chromium.launch();
  const view = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 };
  const off = await browser.newContext({ ...view, javaScriptEnabled: false });
  const page = await off.newPage();
  const shot = (p, name, full) => p.screenshot({ path: path.join(here, name), fullPage: !!full });
  const m = { scripts: 'off', viewport: '390x844', listed: listed.length, letters: {} };

  // Runs inside the page through Playwright's own channel, which works with the page's scripts off.
  const measure = () => {
    const box = (e) => e.getBoundingClientRect();
    const min = (sel, side) => { const all = [...document.querySelectorAll(sel)].map((e) => box(e)[side]); return all.length ? Math.round(Math.min(...all) * 10) / 10 : null; };
    const rows = [...document.querySelectorAll('.ix-list a')];
    const jumps = [...document.querySelectorAll('.ix-jump a')];
    const secs = [...document.querySelectorAll('.ix-sec')];
    return {
      rows: rows.length, names: rows.map((a) => a.textContent),
      row_min_h: min('.ix-list a', 'height'),
      grid_buttons: document.querySelectorAll('.ix-grid a').length,
      grid_min_w: min('.ix-grid a', 'width'), grid_min_h: min('.ix-grid a', 'height'),
      grid_counts: [...document.querySelectorAll('.ix-grid a')].map((a) => [a.querySelector('b').textContent, +a.querySelector('small').textContent]),
      jumps: jumps.length, jump_min_w: min('.ix-jump a', 'width'), jump_min_h: min('.ix-jump a', 'height'),
      jumps_all_land: jumps.every((a) => document.getElementById(a.getAttribute('href').slice(1))),
      headings: secs.map((s) => [s.querySelector('h2').firstChild.textContent, s.querySelectorAll('.ix-list a').length, Math.round(box(s).height)]),
      small_links: [...document.querySelectorAll('main a')].filter((a) => box(a).height < 44).length,
      scripts_in_page: document.scripts.length,
      wider_than_screen: document.documentElement.scrollWidth > innerWidth,
      page_h: document.documentElement.scrollHeight,
    };
  };

  await page.goto(file('mock_diseases.html')); await page.waitForTimeout(400);
  const land = await page.evaluate(measure);
  m.landing = { ...land, names: undefined, headings: undefined, screens: +(land.page_h / 844).toFixed(1) };
  m.landing.counts_add_up_to = land.grid_counts.reduce((n, c) => n + c[1], 0);
  await shot(page, 'landing_390_full.png', true);
  await page.goto(file('mock_diseases_def_b.html')); await page.waitForTimeout(300);
  await shot(page, 'landing_def_b_390_first.png');

  const drawn = [];
  for (const [label] of land.grid_counts) {
    const key = label === '0–9' ? '0-9' : label.toLowerCase();
    await page.goto(file(`mock_letter_${key}.html`)); await page.waitForTimeout(key === 'c' ? 400 : 60);
    const got = await page.evaluate(measure);
    drawn.push(...got.names);
    m.letters[key] = { rows: got.rows, row_min_h: got.row_min_h, grid_min_w: got.grid_min_w, grid_min_h: got.grid_min_h, jumps: got.jumps,
      jump_min_w: got.jump_min_w, jump_min_h: got.jump_min_h, jumps_all_land: got.jumps_all_land, headings: got.headings,
      small_links: got.small_links, scripts_in_page: got.scripts_in_page, wider_than_screen: got.wider_than_screen,
      page_h: got.page_h, screens: +(got.page_h / 844).toFixed(1) };
    if (['c', 'q', '0-9'].includes(key)) await shot(page, `letter_${key}_390_first.png`);
    if (key === 'c') {
      await page.evaluate(() => window.scrollTo({ top: document.getElementById('co').getBoundingClientRect().top + scrollY - 70, behavior: 'instant' })); await page.waitForTimeout(300);
      await shot(page, 'letter_c_390_jumped.png');
      await page.evaluate(() => window.scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' })); await page.waitForTimeout(300);
      await shot(page, 'letter_c_390_end.png');
    }
    if (key === 's') {
      await page.evaluate(() => { const a = [...document.querySelectorAll('.ix-list a')].find((x) => x.textContent === 'Spinocerebellar ataxia type 1'); window.scrollTo({ top: a.getBoundingClientRect().top + scrollY - 80, behavior: 'instant' }); });
      await page.waitForTimeout(300); await page.setViewportSize({ width: 390, height: 440 }); await page.waitForTimeout(150);
      await shot(page, 'natural_sort_390.png'); await page.setViewportSize({ width: 390, height: 844 });
    }
  }
  const L = Object.values(m.letters);
  m.checks = {
    letter_pages: L.length,
    rows_on_all_letter_pages: drawn.length,
    // the pages run A to Z and then 0-9; listed.json has the number names first
    every_listed_name_once_and_in_natural_order: JSON.stringify(drawn) === JSON.stringify([...listed.filter((d) => /^[a-z]/i.test(d.name)), ...listed.filter((d) => !/^[a-z]/i.test(d.name))].map((d) => d.name)),
    landing_counts_match_pages: land.grid_counts.every(([label, n]) => m.letters[label === '0–9' ? '0-9' : label.toLowerCase()].rows === n),
    smallest_letter_button: [Math.min(land.grid_min_w, ...L.map((x) => x.grid_min_w)), Math.min(land.grid_min_h, ...L.map((x) => x.grid_min_h))],
    shortest_row: Math.min(...L.map((x) => x.row_min_h)),
    smallest_jump_button: [Math.min(...L.filter((x) => x.jumps).map((x) => x.jump_min_w)), Math.min(...L.filter((x) => x.jumps).map((x) => x.jump_min_h))],
    letters_with_two_letter_headings: Object.keys(m.letters).filter((k) => m.letters[k].jumps),
    every_jump_lands: L.every((x) => x.jumps_all_land),
    links_under_44_tall: land.small_links + L.reduce((n, x) => n + x.small_links, 0),
    scripts_in_any_page: land.scripts_in_page + L.reduce((n, x) => n + x.scripts_in_page, 0),
    any_page_scrolls_sideways: land.wider_than_screen || L.some((x) => x.wider_than_screen),
    longest_page: Object.entries(m.letters).sort((a, b) => b[1].page_h - a[1].page_h)[0][0],
    longest_stretch_between_headings_px: Math.max(...L.flatMap((x) => x.headings.map((h) => h[2]))),
  };

  await page.goto(file('mock_areas.html')); await page.waitForTimeout(300);
  await shot(page, 'areas_390_full.png', true);
  await off.close();

  // The two live pages, with the proposed link drawn on top in the browser only.
  const on = await browser.newContext(view);
  const live = await on.newPage();
  await live.goto(LIVE + '/', { waitUntil: 'load' }); await live.waitForTimeout(800);
  await live.evaluate(() => {
    const chips = [...document.querySelectorAll('.chip')].find((c) => c.textContent.trim() === 'Pulmonary arterial hypertension').closest('.chips');
    const p = document.createElement('p'); p.className = 'fine'; p.style.margin = '18px 0 0';
    p.innerHTML = '<a href="/diseases" style="display:inline-flex;align-items:center;min-height:44px;font-size:14px">Browse diseases, A to Z</a>';
    chips.parentNode.insertBefore(p, chips.nextSibling);
    const c = [...document.querySelectorAll('.footer-note a')].find((a) => a.textContent === 'Corrections');
    if (c) c.insertAdjacentHTML('beforebegin', '<a href="/diseases">Diseases</a> · ');
  });
  await shot(live, 'home_link_390.png');
  await live.goto(LIVE + '/disease/pulmonary-arterial-hypertension', { waitUntil: 'load' }); await live.waitForTimeout(800);
  await live.evaluate(() => { document.querySelector('.crumbs li:nth-child(2) span').outerHTML = '<a href="/diseases">Diseases</a>'; });
  await live.setViewportSize({ width: 390, height: 400 }); await live.waitForTimeout(200);
  await shot(live, 'disease_crumb_390.png');

  fs.writeFileSync(path.join(here, 'measures.json'), JSON.stringify(m, null, 1));
  console.log(JSON.stringify(m.checks, null, 1));
  console.log(JSON.stringify({ landing: m.landing.screens, c: m.letters.c.screens, p: m.letters.p.screens, a: m.letters.a.screens, h: m.letters.h.screens, c_headings: m.letters.c.headings }));
  await browser.close();
})();
