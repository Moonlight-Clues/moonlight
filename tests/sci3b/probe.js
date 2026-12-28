// Ticket SCI3b. Opens a protein page in Chromium with the whole network stubbed and calls the gold view's
// showAll entry point. node tests/sci3b/probe.js <plan.json>
// plan: {pages: {erbb2: "<html>", kras: "<html>"}, files: {"/shape3d/...": "<path>"},
//        cif: {erbb2: "<path>", kras: "<path>"}, shots: "<folder>" or ""}
// Every request is answered here. Prints one JSON object. tests/test_science_shape_sci3b.py reads it.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const PLAN = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));

function answer(route, item, log) {
  const url = route.request().url();
  const u = new URL(url);
  log.push({ url, host: u.host });
  const pageUrl = 'http://moonlight.test/protein/' + item.slug;
  if (url === pageUrl) {
    return route.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: fs.readFileSync(item.html) });
  }
  if (u.host === 'moonlight.test' && PLAN.files[u.pathname]) {
    return route.fulfill({ status: 200, contentType: 'text/javascript; charset=utf-8', body: fs.readFileSync(PLAN.files[u.pathname]) });
  }
  if (u.host === 'alphafold.ebi.ac.uk' && u.pathname.endsWith('.cif')) {
    return route.fulfill({
      status: 200,
      headers: { 'access-control-allow-origin': '*', 'content-type': 'application/octet-stream' },
      body: fs.readFileSync(PLAN.cif[item.slug]),
    });
  }
  return route.abort();
}

const STATE = `(() => {
  const d = document.getElementById('shape-3d-view'), s = document.getElementById('shape-3d-stage');
  const cap = document.getElementById('shape-3d-gold');
  const goldInk = (() => {
    const c = s && s.querySelector('canvas'); if (!c || !c.width) return 0;
    const g = document.createElement('canvas'); g.width = c.width; g.height = c.height;
    const x = g.getContext('2d'); x.drawImage(c, 0, 0);
    const p = x.getImageData(0, 0, g.width, g.height).data; let k = 0;
    for (let i = 0; i < p.length; i += 4)
      if (Math.abs(p[i] - 233) < 24 && Math.abs(p[i + 1] - 180) < 24 && Math.abs(p[i + 2] - 91) < 24) k++;
    return k; })();
  return {
    open: !!(d && d.open),
    gold: s ? s.getAttribute('data-gold') : null,
    caption: cap ? cap.textContent : null,
    describedBy: s ? s.getAttribute('aria-describedby') : null,
    goldInk,
    atoms: s ? +s.getAttribute('data-atoms') : 0,
    scrollX: window.pageXOffset,
    scrollY: window.pageYOffset,
    activeId: document.activeElement ? document.activeElement.id : null,
    showAll: typeof (window.Moonlight3D && window.Moonlight3D.showAll),
  };
})()`;

async function settle(page) {
  await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
}

async function context(browser, item, log, opts) {
  const ctx = await browser.newContext(Object.assign({
    viewport: { width: item.width || 1280, height: item.height || 900 },
    deviceScaleFactor: 1, reducedMotion: 'reduce',
  }, opts || {}));
  await ctx.route('**/*', r => answer(r, item, log));
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error' && !/ERR_FAILED|net::/.test(m.text())) errors.push(m.text()); });
  return { ctx, page, errors };
}

async function openScience(page) {
  // SCI3a: the sheet sits in the science tab, hidden until that tab is open. A link inside a hidden panel cannot take focus.
  await page.evaluate(() => { const tab = document.getElementById('tab-science'); if (tab) tab.click(); });
  await settle(page);
}

async function loadGold(page) {
  await page.evaluate(() => {
    const box = document.getElementById('for-scientists');
    if (box && 'open' in box) box.open = true;
    const open = document.getElementById('shape-3d-open');
    return new Promise((ok, bad) => {
      if (window.Moonlight3D) return ok();
      const s = document.createElement('script');
      s.src = open.getAttribute('data-view');
      s.onload = () => window.Moonlight3D ? ok() : bad(new Error('no Moonlight3D'));
      s.onerror = () => bad(new Error('view script'));
      document.head.appendChild(s);
    });
  });
}

async function waitGold(page) {
  try {
    await page.waitForFunction(() => {
      const d = document.getElementById('shape-3d-view'), s = document.getElementById('shape-3d-stage');
      return d && d.open && s && s.getAttribute('data-gold');
    }, null, { timeout: 60000 });
  } catch (err) {
    const dump = await page.evaluate(() => {
      const d = document.getElementById('shape-3d-view'), s = document.getElementById('shape-3d-stage');
      const open = document.getElementById('shape-3d-open');
      return {
        dialog: d ? { open: d.open } : null,
        gold: s ? s.getAttribute('data-gold') : null,
        atoms: s ? s.getAttribute('data-atoms') : null,
        msg: (document.querySelector('.s3d-msg') || {}).textContent || '',
        busy: open && open.getAttribute('aria-busy'),
        showAll: typeof (window.Moonlight3D && window.Moonlight3D.showAll),
        golds: [...document.querySelectorAll('[data-gold]')].map(e => e.getAttribute('data-gold')),
      };
    });
    console.error('waitGold dump ' + JSON.stringify(dump));
    throw err;
  }
  await page.waitForTimeout(600);
  await settle(page);
}

async function closeView(page) {
  await page.click('#shape-3d-close');
  await page.waitForFunction(() => !document.getElementById('shape-3d-view').open);
  await settle(page);
}

(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const out = {};

  for (const slug of ['erbb2', 'kras']) {
    const item = { slug, html: PLAN.pages[slug], width: 1280, height: 900 }, log = [];
    const { ctx, page, errors } = await context(browser, item, log);
    await page.goto('http://moonlight.test/protein/' + slug, { waitUntil: 'load' });
    await openScience(page);
    await loadGold(page);
    await page.evaluate(() => {
      let a = document.getElementById('sci3b-show-all');
      if (!a) {
        a = document.createElement('a');
        a.id = 'sci3b-show-all';
        a.href = '#';
        a.setAttribute('data-show-all-sites', '');
        a.textContent = 'Show on the shape';
        document.getElementById('for-scientists').appendChild(a);
      }
      a.scrollIntoView();
    });
    await settle(page);
    const before = await page.evaluate(() => ({
      scrollX: window.pageXOffset, scrollY: window.pageYOffset,
      showAll: typeof (window.Moonlight3D && window.Moonlight3D.showAll),
    }));
    await page.evaluate(() => {
      const a = document.getElementById('sci3b-show-all');
      a.focus();
      window.Moonlight3D.showAll(a);
    });
    await waitGold(page);
    const shown = await page.evaluate(STATE);
    if (PLAN.shots) await page.screenshot({ path: path.join(PLAN.shots, 'sci3b-' + slug + '-1280-light.png') });
    await closeView(page);
    const closed = await page.evaluate(STATE);
    out[slug] = { errors, requests: log, before, shown, closed };
    await ctx.close();
  }

  // Phone, night: ERBB2 with every site lit.
  {
    const item = { slug: 'erbb2', html: PLAN.pages.erbb2, width: 390, height: 844 }, log = [];
    const { ctx, page, errors } = await context(browser, item, log, { colorScheme: 'dark' });
    await page.goto('http://moonlight.test/protein/erbb2', { waitUntil: 'load' });
    await openScience(page);
    await loadGold(page);
    await page.evaluate(() => {
      const box = document.getElementById('for-scientists');
      if (box && 'open' in box) box.open = true;
      window.Moonlight3D.showAll(document.getElementById('shape-3d-open'));
    });
    await waitGold(page);
    out.erbb2Phone = Object.assign({ errors }, await page.evaluate(STATE));
    if (PLAN.shots) await page.screenshot({ path: path.join(PLAN.shots, 'sci3b-erbb2-390-dark.png') });
    await ctx.close();
  }

  // "View in 3D" still opens with no gold, after the gold script is loaded.
  {
    const item = { slug: 'erbb2', html: PLAN.pages.erbb2 }, log = [];
    const { ctx, page, errors } = await context(browser, item, log);
    await page.goto('http://moonlight.test/protein/erbb2', { waitUntil: 'load' });
    await page.click('#shape-3d-open');
    await page.waitForFunction(() => {
      const s = document.getElementById('shape-3d-stage');
      return s && s.getAttribute('data-atoms');
    }, null, { timeout: 60000 });
    await page.waitForTimeout(600);
    await settle(page);
    out.plain = Object.assign({ errors }, await page.evaluate(STATE));
    await ctx.close();
  }

  // Today's one-site call still lights that one site, until SCI3a takes those buttons off the page.
  {
    const item = { slug: 'erbb2', html: PLAN.pages.erbb2 }, log = [];
    const { ctx, page, errors } = await context(browser, item, log);
    await page.goto('http://moonlight.test/protein/erbb2', { waitUntil: 'load' });
    await openScience(page);
    await loadGold(page);
    await page.evaluate(() => {
      const open = document.getElementById('shape-3d-open');
      window.Moonlight3D(open, { from: 845, to: 845, caption: 'Amino acid 845 in gold.', back: open });
    });
    await waitGold(page);
    out.oneSite = Object.assign({ errors }, await page.evaluate(STATE));
    await ctx.close();
  }

  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e && e.stack || String(e)); process.exit(1); });
