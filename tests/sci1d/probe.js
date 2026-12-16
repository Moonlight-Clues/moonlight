// Ticket SCI1d. Opens ERBB2's protein page in Chromium with the whole network stubbed and taps "Show on the shape".
//   node tests/sci1d/probe.js <plan.json>
// plan: {page: "<path>", plain: "<path>", files: {"/shape3d/...": "<path>"}, cif: "<path>", shots: "<folder>" or ""}
// Every request is answered here: the page at http://moonlight.test/protein/erbb2, Moonlight's own files from
// plan.files, alphafold.ebi.ac.uk from plan.cif. Anything else is refused. Every request is recorded with the
// moment (before or after the first tap). Prints one JSON object. tests/test_science_shape_sci1d.py reads it.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const PLAN = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const PAGE = 'http://moonlight.test/protein/erbb2';

function answer(route, item, log) {
  const url = route.request().url();
  const u = new URL(url);
  log.push({ url, host: u.host, moment: item.moment });
  if (url === PAGE) return route.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: fs.readFileSync(item.html) });
  if (u.host === 'moonlight.test' && PLAN.files[u.pathname]) {
    return route.fulfill({ status: 200, contentType: 'text/javascript; charset=utf-8', body: fs.readFileSync(PLAN.files[u.pathname]) });
  }
  if (u.host === 'alphafold.ebi.ac.uk' && u.pathname.endsWith('.cif')) {
    return route.fulfill({ status: 200, headers: { 'access-control-allow-origin': '*', 'content-type': 'application/octet-stream' },
                           body: fs.readFileSync(PLAN.cif) });
  }
  return route.abort();
}

// What the page shows now: the site rows, the dialog, the gold on the stage.
const STATE = `(() => {
  const vis = el => !!el && el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden'
    && getComputedStyle(el).display !== 'none';
  const d = document.getElementById('shape-3d-view'), s = document.getElementById('shape-3d-stage');
  const cap = document.getElementById('shape-3d-gold');
  const rows = [...document.querySelectorAll('#for-scientists ul.sci-sites > li')].map(li => {
    const b = li.querySelector('.sci-show');
    return { on: li.classList.contains('sci-on'), button: b ? b.textContent : null, shown: vis(b),
             gold: getComputedStyle(li).backgroundColor };
  });
  const goldInk = (() => {
    const c = s && s.querySelector('canvas'); if (!c || !c.width) return 0;
    const g = document.createElement('canvas'); g.width = c.width; g.height = c.height;
    const x = g.getContext('2d'); x.drawImage(c, 0, 0);
    const p = x.getImageData(0, 0, g.width, g.height).data; let k = 0;
    for (let i = 0; i < p.length; i += 4)
      if (Math.abs(p[i] - 233) < 24 && Math.abs(p[i + 1] - 180) < 24 && Math.abs(p[i + 2] - 91) < 24) k++;
    return k; })();
  return {
    rows,
    open: !!(d && d.open),
    gold: s ? s.getAttribute('data-gold') : null,
    bands: s ? s.getAttribute('data-bands') : null,
    atoms: s ? +s.getAttribute('data-atoms') : 0,
    caption: cap ? cap.textContent : null,
    captionShown: vis(cap),
    describedBy: s ? s.getAttribute('aria-describedby') : null,
    goldInk,
    inked: (() => { const c = s && s.querySelector('canvas'); if (!c || !c.width) return 0;
      const g = document.createElement('canvas'); g.width = c.width; g.height = c.height;
      const x = g.getContext('2d'); x.drawImage(c, 0, 0);
      const p = x.getImageData(0, 0, g.width, g.height).data; let k = 0;
      for (let i = 0; i < p.length; i += 4) if (p[i] !== p[0] || p[i + 1] !== p[1] || p[i + 2] !== p[2]) k++;
      return k; })(),
    active: document.activeElement ? (document.activeElement.id || document.activeElement.className) : null,
    activeText: document.activeElement ? document.activeElement.textContent : null,
    msg: (document.querySelector('.s3d-msg') || {}).textContent || '',
  };
})()`;

const SIZES = `(() => {
  const doc = document.documentElement, small = [];
  for (const el of document.querySelectorAll('.sci-show, .s3d-close, #shape-3d-open')) {
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    if (r.height < 44 - 0.5 || r.width < 44 - 0.5) small.push(el.className + ' ' + Math.round(r.width) + 'x' + Math.round(r.height));
  }
  const buttons = [...document.querySelectorAll('.sci-show')].map(el => {
    const r = el.getBoundingClientRect(); return { w: r.width, h: r.height }; });
  return { scrollWidth: doc.scrollWidth, clientWidth: doc.clientWidth, small, buttons };
})()`;

async function settle(page) {
  await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
}

// The site's shell scrolls smoothly (html{scroll-behavior:smooth}), so a scroll glides for about 0.7 s. On CI's
// Playwright (1.66), a click during a glide scrolled the button again, smoothly too, and never found it still ("element
// is not stable" for 30 s). So: reduced motion as 3D1's probe has it (the shell then scrolls at once), the fonts ready,
// and the button in the same place for 5 frames in a row before any tap.
async function still(page, selector, k) {
  await page.evaluate(() => document.fonts && document.fonts.ready);
  await page.waitForFunction(([selector, k]) => new Promise(done => {
    let last = null, same = 0, frames = 0;
    (function look() {
      const el = document.querySelectorAll(selector)[k], r = el && el.getBoundingClientRect();
      const now = r ? [r.top, r.left, r.width, r.height].join(',') : null;
      same = now !== null && now === last ? same + 1 : 0; last = now;
      if (same >= 5) return done(true);
      if (++frames > 120) return done(false);
      requestAnimationFrame(look);
    })();
  }), [selector, k], { timeout: 15000 });
}

async function tapSite(page, k) {
  await page.locator('#for-scientists .sci-show').nth(k).scrollIntoViewIfNeeded();
  await still(page, '#for-scientists .sci-show', k);
  await page.locator('#for-scientists .sci-show').nth(k).click();
  await page.waitForFunction(() => {
    const d = document.getElementById('shape-3d-view'), s = document.getElementById('shape-3d-stage');
    return d && d.open && s && s.getAttribute('data-gold') && document.getElementById('shape-3d-gold');
  }, null, { timeout: 20000 });
  await page.waitForTimeout(600);   // as 3D1's probe: let the view draw before reading the canvas
  await settle(page);
}

async function closeView(page) {
  await page.click('#shape-3d-close');
  await page.waitForFunction(() => !document.getElementById('shape-3d-view').open);
  await settle(page);
}

async function openBox(page) {
  await page.evaluate(() => { const b = document.getElementById('for-scientists'); b.open = true; b.scrollIntoView(); });
  await settle(page);
  await still(page, '#for-scientists > summary', 0);
}

async function context(browser, item, log, opts) {
  const ctx = await browser.newContext(Object.assign({ viewport: { width: item.width || 1280, height: item.height || 900 },
                                                       deviceScaleFactor: 1, reducedMotion: 'reduce' }, opts || {}));
  await ctx.route('**/*', r => answer(r, item, log));
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error' && !/ERR_FAILED|net::/.test(m.text())) errors.push(m.text()); });
  return { ctx, page, errors };
}

(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const out = {};

  // 1. The taps, at 1280: site 1, Close, site 2, Close, then "View in 3D".
  {
    const item = { html: PLAN.page, moment: 'before' }, log = [];
    const { ctx, page, errors } = await context(browser, item, log);
    await page.goto(PAGE, { waitUntil: 'load' });
    await openBox(page);
    const r = { errors, requests: log, steps: {} };
    r.steps.loaded = await page.evaluate(STATE);
    item.moment = 'after';
    await tapSite(page, 0);
    r.steps.first = await page.evaluate(STATE);
    if (PLAN.shots) await page.screenshot({ path: path.join(PLAN.shots, 'sci1d-first.png') });
    // 3D1's focus trap still holds, with the caption in the dialog.
    const trap = [];
    for (let i = 0; i < 5; i++) {
      await page.keyboard.press('Tab');
      trap.push(await page.evaluate(() => document.getElementById('shape-3d-view').contains(document.activeElement)));
    }
    r.steps.trap = trap;
    await closeView(page);
    r.steps.closed = await page.evaluate(STATE);
    await tapSite(page, 1);
    r.steps.second = await page.evaluate(STATE);
    if (PLAN.shots) await page.screenshot({ path: path.join(PLAN.shots, 'sci1d-second.png') });
    await page.keyboard.press('Escape');
    await page.waitForFunction(() => !document.getElementById('shape-3d-view').open);
    await settle(page);
    r.steps.escaped = await page.evaluate(STATE);
    await page.click('#shape-3d-open');
    await page.waitForFunction(() => document.getElementById('shape-3d-view').open);
    await page.waitForTimeout(600);
    await settle(page);
    r.steps.plainAfter = await page.evaluate(STATE);
    await closeView(page);
    out.taps = r;
    await ctx.close();
  }

  // 2. "View in 3D" first, on the page with the buttons and on the page with none: no gold.
  for (const [name, file] of [['viewFirst', PLAN.page], ['viewPlain', PLAN.plain]]) {
    const item = { html: file, moment: 'before' }, log = [];
    const { ctx, page, errors } = await context(browser, item, log);
    await page.goto(PAGE, { waitUntil: 'load' });
    await page.click('#shape-3d-open');
    await page.waitForFunction(() => {
      const s = document.getElementById('shape-3d-stage'); return s && s.getAttribute('data-atoms'); }, null, { timeout: 20000 });
    await page.waitForTimeout(600);
    await settle(page);
    out[name] = Object.assign({ errors, requests: log }, await page.evaluate(STATE));
    await ctx.close();
  }

  // 3. Scripts off, and print.
  {
    const item = { html: PLAN.page, moment: 'before' }, log = [];
    const { ctx, page } = await context(browser, item, log, { javaScriptEnabled: false });
    await page.goto(PAGE, { waitUntil: 'load' });
    await page.click('#for-scientists > summary');
    out.noScript = await page.evaluate(() => ({
      buttons: document.querySelectorAll('.sci-show').length,
      rows: [...document.querySelectorAll('#for-scientists ul.sci-sites > li')].map(li => li.innerText.trim()),
    }));
    await ctx.close();
  }
  {
    const item = { html: PLAN.page, moment: 'before' }, log = [];
    const { ctx, page } = await context(browser, item, log);
    await page.goto(PAGE, { waitUntil: 'load' });
    await openBox(page);
    const onScreen = await page.evaluate(() => [...document.querySelectorAll('.sci-show')].filter(b => b.getClientRects().length).length);
    await page.emulateMedia({ media: 'print' });
    await settle(page);
    out.print = await page.evaluate(() => ({
      buttons: [...document.querySelectorAll('.sci-show')].filter(b => b.getClientRects().length && getComputedStyle(b).display !== 'none').length,
      rows: [...document.querySelectorAll('#for-scientists ul.sci-sites > li')].map(li => li.innerText.trim()),
    }));
    out.print.onScreen = onScreen;
    await ctx.close();
  }

  // 4. Widths: the box open, then with a site shown in gold.
  out.widths = [];
  for (const width of [320, 390, 1280]) for (const scheme of ['light', 'dark']) {
    const item = { html: PLAN.page, moment: 'before', width, height: width < 600 ? 844 : 900 }, log = [];
    const { ctx, page, errors } = await context(browser, item, log, { colorScheme: scheme });
    await page.goto(PAGE, { waitUntil: 'load' });
    await openBox(page);
    const closed = await page.evaluate(SIZES);
    await tapSite(page, 1);
    const shown = await page.evaluate(SIZES);
    const state = await page.evaluate(STATE);
    // The "Shown in gold" button's text and its row, as drawn (computed colours), for the 4.5:1 check.
    const colours = await page.evaluate(() => {
      const li = document.querySelector('ul.sci-sites li.sci-on'), b = li && li.querySelector('.sci-show');
      return li ? { mode: document.documentElement.getAttribute('data-mode'), text: b.textContent,
                    colour: getComputedStyle(b).color, border: getComputedStyle(b).borderTopColor,
                    buttonBg: getComputedStyle(b).backgroundColor, row: getComputedStyle(li).backgroundColor } : null;
    });
    if (PLAN.shots) await page.screenshot({ path: path.join(PLAN.shots, `sci1d-${width}-${scheme}.png`) });
    await closeView(page);
    out.widths.push({ width, scheme, closed, shown, caption: state.caption, captionShown: state.captionShown, colours, errors });
    await ctx.close();
  }

  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e && e.stack || String(e)); process.exit(1); });
