// Ticket FIXP. Opens protein pages in Chromium with the whole network stubbed and measures the 3D view and the page.
//   node tests/fixp/probe.js <plan.json>
// plan: {pages: {name: "<path>"}, files: {"/shape3d/...": "<path>"}, cif: {"<accession>": "<path>"}, shots: "<folder>"}
// Every request is answered here: the page at http://moonlight.test/protein/<name>, Moonlight's own files from
// plan.files, alphafold.ebi.ac.uk's .cif from plan.cif by accession. Anything else is refused. Prints one JSON object;
// tests/test_protein_fixes_fixp.py reads it.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const PLAN = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const BASE = 'http://moonlight.test/protein/';

function answer(route, name) {
  const url = route.request().url();
  const u = new URL(url);
  if (url.split('?')[0] === BASE + name) {
    return route.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: fs.readFileSync(PLAN.pages[name]) });
  }
  if (u.host === 'moonlight.test' && PLAN.files[u.pathname]) {
    return route.fulfill({ status: 200, contentType: 'text/javascript; charset=utf-8', body: fs.readFileSync(PLAN.files[u.pathname]) });
  }
  const acc = (u.pathname.match(/AF-([A-Z0-9]+)-F1/) || [])[1];
  if (u.host === 'alphafold.ebi.ac.uk' && u.pathname.endsWith('.cif') && PLAN.cif[acc]) {
    return route.fulfill({ status: 200, headers: { 'access-control-allow-origin': '*', 'content-type': 'application/octet-stream' },
                           body: fs.readFileSync(PLAN.cif[acc]) });
  }
  return route.abort();
}

// The stage's canvas, read pixel by pixel. Gold: the hue of #E9B45B (39 degrees) give or take, clearly coloured (lit
// and shaded parts of the spheres included); counts are in canvas pixels. Band: near one of AlphaFold's four confidence colours. Ink: anything that
// is not the background (the corner pixel). Grey: ink that is neither gold nor band.
const MEASURE = `(() => {
  const d = document.getElementById('shape-3d-view'), s = document.getElementById('shape-3d-stage');
  const c = s && s.querySelector('canvas');
  const key = document.getElementById('shape-3d-key');
  const out = { open: !!(d && d.open), gold: s ? s.getAttribute('data-gold') : null,
                describedBy: s ? s.getAttribute('aria-describedby') : '',
                key: !!key && key.getClientRects().length > 0 && getComputedStyle(key).display !== 'none' };
  if (!c || !c.width) return out;
  const g = document.createElement('canvas'); g.width = c.width; g.height = c.height;
  const x = g.getContext('2d'); x.drawImage(c, 0, 0);
  const p = x.getImageData(0, 0, g.width, g.height).data, W = g.width, H = g.height;
  const bands = [[0x00, 0x53, 0xD6], [0x65, 0xCB, 0xF3], [0xFF, 0xDB, 0x13], [0xFF, 0x7D, 0x45]];
  const bg = [p[0], p[1], p[2]];
  let gold = 0, band = 0, ink = 0, grey = 0;
  const gb = { x1: W, y1: H, x2: -1, y2: -1 }, ib = { x1: W, y1: H, x2: -1, y2: -1 };
  const grow = (b, i, j) => { if (i < b.x1) b.x1 = i; if (i > b.x2) b.x2 = i; if (j < b.y1) b.y1 = j; if (j > b.y2) b.y2 = j; };
  for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) {
    const k = 4 * (j * W + i), r = p[k], gg = p[k + 1], b = p[k + 2];
    if (Math.abs(r - bg[0]) + Math.abs(gg - bg[1]) + Math.abs(b - bg[2]) <= 6) continue;
    ink++; grow(ib, i, j);
    const mx = Math.max(r, gg, b), mn = Math.min(r, gg, b), sat = mx ? (mx - mn) / mx : 0;
    let hue = 0;
    if (mx !== mn) {
      if (mx === r) hue = 60 * (((gg - b) / (mx - mn)) % 6);
      else if (mx === gg) hue = 60 * ((b - r) / (mx - mn) + 2);
      else hue = 60 * ((r - gg) / (mx - mn) + 4);
      if (hue < 0) hue += 360;
    }
    if (hue >= 28 && hue <= 50 && sat >= 0.3 && mx >= 70) { gold++; grow(gb, i, j); continue; }
    if (bands.some(q => Math.abs(r - q[0]) + Math.abs(gg - q[1]) + Math.abs(b - q[2]) <= 30)) { band++; continue; }
    grey++;
  }
  // 3Dmol.js draws its canvas at twice its size on the page: boxes and the stage's size are in CSS pixels, as seen.
  const z = W / c.clientWidth, r1 = v => Math.round(v * 10) / 10;
  const box = b => b.x2 < 0 ? { x: 0, y: 0, w: 0, h: 0 }
    : { x: r1(b.x1 / z), y: r1(b.y1 / z), w: r1((b.x2 - b.x1 + 1) / z), h: r1((b.y2 - b.y1 + 1) / z) };
  return Object.assign(out, { canvas: W * H, canvasW: c.clientWidth, canvasH: c.clientHeight, scale: z,
                              goldPixels: gold, bandPixels: band, greyPixels: grey, ink, goldBox: box(gb), inkBox: box(ib) });
})()`;

async function settle(page, ms) {
  if (ms) await page.waitForTimeout(ms);
  await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
}

async function context(browser, name, width, scheme, opts) {
  const ctx = await browser.newContext(Object.assign({ viewport: { width, height: width < 600 ? 844 : 900 },
                                                       deviceScaleFactor: 1, reducedMotion: 'reduce', colorScheme: scheme }, opts || {}));
  await ctx.route('**/*', r => answer(r, name));
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error' && !/ERR_FAILED|net::/.test(m.text())) errors.push(m.text()); });
  await page.goto(BASE + name, { waitUntil: 'load' });
  await page.evaluate(() => document.fonts && document.fonts.ready);
  return { ctx, page, errors };
}

async function openBox(page) {
  await page.evaluate(() => { const b = document.getElementById('for-scientists'); b.open = true; b.scrollIntoView(); });
  await settle(page, 200);
}

async function viewIn3D(page) {
  await page.evaluate(() => document.getElementById('shape-3d-open').click());
  await page.waitForFunction(() => { const d = document.getElementById('shape-3d-view'), s = document.getElementById('shape-3d-stage');
    return d && d.open && s && s.getAttribute('data-atoms'); }, null, { timeout: 30000 });
  await settle(page, 700);
}

async function close(page) {
  await page.evaluate(() => document.getElementById('shape-3d-close').click());
  await page.waitForFunction(() => !document.getElementById('shape-3d-view').open);
  await settle(page);
}

(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const out = { gold: [], fit: [], under: [] };

  // GOLD: HBB 64 (all atoms) and ERBB2 845 (backbone file), at 390 and 1280, day and night.
  for (const [name, site, shot] of [['hbb', '64-64', 'HBB-64'], ['erbb2', '845-845', 'ERBB2-845']]) {
    for (const width of [390, 1280]) for (const scheme of ['light', 'dark']) {
      const { ctx, page, errors } = await context(browser, name, width, scheme);
      await openBox(page);
      await page.evaluate(sel => document.querySelector(sel).click(), `li[data-gold="${site}"] .sci-show`);
      await page.waitForFunction(() => { const s = document.getElementById('shape-3d-stage');
        return s && s.getAttribute('data-gold') && document.getElementById('shape-3d-view').open; }, null, { timeout: 30000 });
      await settle(page, 800);
      const shown = await page.evaluate(MEASURE);
      if (PLAN.shots) await page.screenshot({ path: path.join(PLAN.shots, `fixp-${shot}-${width}-${scheme}.png`) });
      // Turned half round with the arrow keys (10 degrees a press): the site is now behind the rest.
      await page.focus('#shape-3d-stage');
      for (let i = 0; i < 18; i++) await page.keyboard.press('ArrowRight');
      await settle(page, 300);
      const behind = await page.evaluate(MEASURE);
      if (PLAN.shots && width === 390) await page.screenshot({ path: path.join(PLAN.shots, `fixp-${shot}-${width}-${scheme}-behind.png`) });
      await close(page);
      await viewIn3D(page);
      const after = await page.evaluate(MEASURE);
      out.gold.push({ page: name, width, scheme, shown, behind, after, errors });
      await ctx.close();
    }
  }

  // V4: "View in 3D" first, from the gold view and from today's plain view, at 390 and 1280.
  for (const name of ['hbb', 'hbb-plain', 'erbb2', 'erbb2-plain']) {
    for (const width of [390, 1280]) for (const scheme of ['light', 'dark']) {
      const { ctx, page, errors } = await context(browser, name, width, scheme);
      await viewIn3D(page);
      const view = await page.evaluate(MEASURE);
      if (PLAN.shots && scheme === 'light') await page.screenshot({ path: path.join(PLAN.shots, `fixp-view-${name}-${width}.png`) });
      out.fit.push({ page: name, width, scheme, view, errors });
      await ctx.close();
    }
  }

  // V17: each "Show on the shape" under its label's words, at 320, 390, 480 and 1280.
  for (const width of [320, 390, 480, 1280]) {
    const { ctx, page } = await context(browser, 'hbb', width, 'light');
    await openBox(page);
    const rows = await page.evaluate(() => [...document.querySelectorAll('ul.sci-sites li[data-gold]')].map(li => {
      const range = document.createRange(); range.selectNodeContents(li.firstChild);
      const text = range.getBoundingClientRect(), b = li.querySelector('.sci-show').getBoundingClientRect();
      return { under: b.top >= text.bottom - 0.5, left: Math.round(b.left - li.getBoundingClientRect().left) };
    }));
    out.under.push({ width, rows });
    await ctx.close();
  }

  // V1 and V18: on paper, the page with a wide group, the science box open.
  {
    const { ctx, page } = await context(browser, 'wide', 1280, 'light');
    await page.emulateMedia({ media: 'print' });
    await settle(page, 200);
    out.print = await page.evaluate(() => {
      const shown = el => el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
      const box = document.getElementById('wide-box'), sum = box && box.querySelector('summary');
      const tap = [];
      const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      for (let n = walk.nextNode(); n; n = walk.nextNode()) {
        if (/Tap to (open|close)/.test(n.textContent) && shown(n.parentElement)) tap.push(n.parentElement.outerHTML.slice(0, 120));
      }
      return { wideHeading: sum && shown(sum) ? sum.innerText.replace(/\s+/g, ' ').trim() : null,
               wideRows: [...document.querySelectorAll('#wide-rows li')].filter(shown).length, tapWords: tap };
    });
    await ctx.close();
  }
  {
    const { ctx, page } = await context(browser, 'hbb', 1280, 'light');
    await openBox(page);
    await page.emulateMedia({ media: 'print' });
    await settle(page, 200);
    const more = await page.evaluate(() => {
      const shown = el => el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
      const tap = [], walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      for (let n = walk.nextNode(); n; n = walk.nextNode()) {
        if (/Tap to (open|close)/.test(n.textContent) && shown(n.parentElement)) tap.push(n.parentElement.outerHTML.slice(0, 120));
      }
      return tap;
    });
    out.print.tapWords = out.print.tapWords.concat(more);
    await ctx.close();
  }

  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e && e.stack || String(e)); process.exit(1); });
