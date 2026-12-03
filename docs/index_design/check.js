// DW3 design study. Tests the mockups against DA2's Part 3 measures (the ones a mockup can answer).
//   node docs/index_design/check.js [path to axe.min.js]
// Scripts are OFF for every test except the axe run, which has to run inside the page.
// Writes checks.json.
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const zlib = require('zlib');
const here = __dirname;
const file = (n) => 'file://' + path.join(here, n);
const listed = JSON.parse(fs.readFileSync(path.join(here, 'listed.json'), 'utf8'));
const keyOf = (name) => (/^[a-z]/i.test(name) ? name[0].toLowerCase() : '0-9');
const pages = ['mock_diseases.html', ...[...new Set(listed.map((d) => keyOf(d.name)))].map((k) => `mock_letter_${k}.html`)];

(async () => {
  const browser = await chromium.launch();
  const out = {};

  // Measure 4 and 7: sizes of every link in the page body, overlap, sideways scroll, cut-off names.
  for (const width of [390, 360, 195]) {
    const ctx = await browser.newContext({ viewport: { width, height: 844 }, javaScriptEnabled: false });
    const page = await ctx.newPage();
    const got = { pages: pages.length, links: 0, under_44_wide: 0, under_44_tall: 0, smallest: [999, 999], overlaps: 0, sideways: [], clipped: 0, rows_2_lines: 0, rows_3_plus: 0 };
    for (const name of pages) {
      await page.goto(file(name));
      const r = await page.evaluate(() => {
        const links = [...document.querySelectorAll('main a')].map((a) => ({ b: a.getBoundingClientRect(), row: !!a.closest('.ix-list'), clip: a.scrollWidth > a.clientWidth + 1 || getComputedStyle(a).textOverflow === 'ellipsis' }));
        let overlaps = 0;
        for (let i = 1; i < links.length; i++) { const p = links[i - 1].b, q = links[i].b; if (q.top < p.bottom - 0.5 && q.left < p.right - 0.5 && q.bottom > p.top + 0.5 && q.right > p.left + 0.5) overlaps++; }
        return { n: links.length, w: links.filter((l) => l.b.width < 44).length, h: links.filter((l) => l.b.height < 44).length,
          minw: Math.min(...links.map((l) => l.b.width)), minh: Math.min(...links.map((l) => l.b.height)), overlaps,
          side: document.documentElement.scrollWidth > innerWidth, clip: links.filter((l) => l.clip).length,
          two: links.filter((l) => l.row && l.b.height > 57 && l.b.height <= 79).length, three: links.filter((l) => l.row && l.b.height > 79).length };
      });
      got.links += r.n; got.under_44_wide += r.w; got.under_44_tall += r.h; got.overlaps += r.overlaps; got.clipped += r.clip;
      got.smallest = [Math.round(Math.min(got.smallest[0], r.minw)), Math.round(Math.min(got.smallest[1], r.minh))];
      got.rows_2_lines += r.two; got.rows_3_plus += r.three; if (r.side) got.sideways.push(name);
    }
    out[`width_${width}`] = got;
    await ctx.close();
  }

  // Measure 1: taps from /diseases to a name, by browsing. 40 names as DA2 lists them.
  const byLen = [...listed].sort((a, b) => b.name.length - a.name.length);
  const pick = (f) => listed.filter(f).map((d) => d.name);
  const near = ['Charcot-Marie-Tooth disease type 1A', 'Mucopolysaccharidosis type 3A', 'Spinocerebellar ataxia type 10', 'Glycogen storage disease Ib', 'Bipolar II disorder', 'Photophobia', 'Hypophosphatemia', 'Candidiasis, Invasive', 'Total knee arthroplasty', 'Angiofibromas'];
  const every = Math.floor(listed.length / 10);
  const sample = [...new Set([...byLen.slice(0, 10).map((d) => d.name), ...byLen.slice(-5).map((d) => d.name), ...pick((d) => /^\d/.test(d.name)),
    ...pick((d) => /^[qxyz]/i.test(d.name)).filter((n, i, all) => all.findIndex((m) => m[0] === n[0]) === i), ...near, ...listed.filter((_, i) => i % every === 7).slice(0, 10).map((d) => d.name)])];
  const touch = await browser.newContext({ viewport: { width: 390, height: 844 }, javaScriptEnabled: false, hasTouch: true, isMobile: true });
  const tp = await touch.newPage();
  const walks = [];
  for (const name of sample) {
    let taps = 0;
    await tp.goto(file('mock_diseases.html'));
    const key = keyOf(name);
    await tp.locator(`.ix-grid a[href="mock_letter_${key}.html"]`).tap(); taps++;
    await tp.waitForURL(`**/mock_letter_${key}.html`);
    if (await tp.locator('.ix-jump').count()) { await tp.locator(`.ix-jump a[href="#${(name[0] + name[1]).toLowerCase()}"]`).tap(); taps++; }
    const row = tp.locator('.ix-list a', { hasText: name }).filter({ has: tp.locator(`xpath=self::*[normalize-space(.)=${JSON.stringify(name)}]`) });
    const ok = (await row.count()) === 1 && /^\/disease\/[a-z0-9-]+$/.test(await row.getAttribute('href'));
    taps++; // the tap on the name itself (not followed: the mockup has no disease pages)
    walks.push({ name, taps, found: ok });
  }
  out.tap_walk = { names: walks.length, most_taps: Math.max(...walks.map((w) => w.taps)), all_found: walks.every((w) => w.found), with_3_taps: walks.filter((w) => w.taps === 3).length, walks };
  await touch.close();

  // Measure 6: Tab presses to the first name, and whether focus order follows the page.
  const kb = await browser.newContext({ viewport: { width: 390, height: 844 }, javaScriptEnabled: false });
  const kp = await kb.newPage();
  out.keyboard = {};
  for (const name of ['mock_diseases.html', 'mock_letter_b.html', 'mock_letter_c.html', 'mock_letter_a.html', 'mock_letter_p.html']) {
    await kp.goto(file(name));
    const first = name === 'mock_diseases.html' ? '.ix-grid a' : '.ix-list a';
    let presses = 0, inOrder = true, last = -1, used_skip = false;
    for (; presses < 60;) {
      await kp.keyboard.press('Tab'); presses++;
      if (presses === 1 && await kp.evaluate(() => document.activeElement.classList.contains('ix-skip'))) { await kp.keyboard.press('Enter'); used_skip = true; continue; }
      const at = await kp.evaluate((sel) => { const e = document.activeElement; return { y: Math.round(e.getBoundingClientRect().top + scrollY), hit: e === document.querySelector(sel) }; }, first);
      if (at.y < last - 60) inOrder = false; last = at.y;
      if (at.hit) break;
    }
    out.keyboard[name] = { tabs_to_first: presses, used_skip_link: used_skip, focus_follows_page: inOrder };
  }
  out.structure = await (async () => {
    await kp.goto(file('mock_letter_c.html'));
    return kp.evaluate(() => ({ labelled_navs: [...document.querySelectorAll('nav')].map((n) => n.getAttribute('aria-label')), h1: document.querySelectorAll('h1').length,
      h2: document.querySelectorAll('h2').length, lists_under_h2: [...document.querySelectorAll('.ix-sec')].every((s) => s.querySelector('h2') && s.querySelector('ul')),
      skip_link_is_first: document.querySelector('a').classList.contains('ix-skip') }));
  })();
  const texts = listed.map((d) => d.name.toLowerCase());
  out.structure.two_rows_read_the_same = texts.length - new Set(texts).size;
  await kb.close();

  // axe-core, when a copy is given. It needs scripts on to run inside the page.
  const axePath = process.argv[2];
  if (axePath && fs.existsSync(axePath)) {
    const ax = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const ap = await ax.newPage();
    out.axe = {};
    for (const name of ['mock_diseases.html', 'mock_letter_c.html', 'mock_letter_q.html']) {
      await ap.goto(file(name)); await ap.addScriptTag({ path: axePath });
      const res = await ap.evaluate(async () => { const r = await window.axe.run(document, { resultTypes: ['violations'] }); return r.violations.map((v) => ({ id: v.id, impact: v.impact, nodes: v.nodes.length, where: v.nodes.slice(0, 3).map((n) => n.target.join(' ')) })); });
      out.axe[name] = { serious_or_critical: res.filter((v) => ['serious', 'critical'].includes(v.impact)), other: res.filter((v) => !['serious', 'critical'].includes(v.impact)).map((v) => `${v.id} (${v.impact}, ${v.nodes})`) };
    }
    await ax.close();
  }

  // Measure 2: weight. gzip sizes of what a first view needs.
  const gz = (n) => zlib.gzipSync(fs.readFileSync(path.join(here, n))).length;
  const letters = pages.slice(1).map((n) => [n, gz(n)]).sort((a, b) => b[1] - a[1]);
  const font = path.join(here, '..', '..', 'web', 'fonts', 'space-grotesk-latin-wght-normal.woff2');
  out.weight = { landing_html_gzip: gz('mock_diseases.html'), biggest_letter_html_gzip: letters[0], css_gzip: gz('mock.css'), font_bytes: fs.statSync(font).size };
  out.weight.first_view_landing = out.weight.landing_html_gzip + out.weight.css_gzip + out.weight.font_bytes;
  out.weight.first_view_biggest_letter = letters[0][1] + out.weight.css_gzip + out.weight.font_bytes;

  // Measure 8: order. 0-9 first, then a reference natural, case-blind sort.
  const nat = (s) => s.toLowerCase().split(/(\d+)/).map((t) => (/^\d+$/.test(t) ? [0, +t] : [1, t]));
  const cmp = (a, b) => { const x = nat(a), y = nat(b); for (let i = 0; i < Math.max(x.length, y.length); i++) { const p = x[i] || [-1, ''], q = y[i] || [-1, '']; if (p[0] !== q[0]) return p[0] - q[0]; if (p[1] < q[1]) return -1; if (p[1] > q[1]) return 1; } return 0; };
  const ord = await browser.newContext({ javaScriptEnabled: false });
  const op = await ord.newPage();
  const drawn = [];
  await op.goto(file('mock_diseases.html'));
  const gridOrder = await op.evaluate(() => [...document.querySelectorAll('.ix-grid b')].map((b) => b.textContent));
  for (const name of pages.slice(1)) { await op.goto(file(name)); drawn.push(...await op.evaluate(() => [...document.querySelectorAll('.ix-list a')].map((a) => a.textContent))); }
  const ref = listed.map((d) => d.name).sort(cmp);
  const refLower = listed.map((d) => d.name.toLowerCase()).sort(cmp);
  out.order = { first_button: gridOrder[0], rows: drawn.length, same_as_reference_sort: JSON.stringify(drawn) === JSON.stringify(ref),
    same_when_all_lowercase: JSON.stringify(drawn.map((n) => n.toLowerCase())) === JSON.stringify(refLower), first_two: drawn.slice(0, 2) };
  await ord.close();

  fs.writeFileSync(path.join(here, 'checks.json'), JSON.stringify(out, null, 1));
  const { walks: _w, ...walk } = out.tap_walk;
  console.log(JSON.stringify({ ...out, tap_walk: walk }, null, 1));
  await browser.close();
})();
