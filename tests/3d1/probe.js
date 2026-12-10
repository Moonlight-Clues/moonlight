// Ticket 3D1. Opens protein pages in Chromium with the whole network stubbed, and taps "See the shape in 3D".
//   node tests/3d1/probe.js <plan.json>
// plan: {files: {"/shape3d/...": "<path>"}, model: {cif: "<path>"}, items: [item]}
// item: {name, html: "<path>", width, height, mode: "light"|"dark", tap: bool, stub: "ok"|"all-fail"|"lib-fails",
//        print: bool, escape: bool, shot: "<path>" (optional), shotPrint: "<path>" (optional), scale (optional)}
// Every request is answered here: the page itself at http://moonlight.test/protein/x, Moonlight's own files from
// plan.files, the site font at /fonts/space-grotesk-latin-wght-normal.woff2 from web/fonts/, alphafold.ebi.ac.uk
// from plan.model (or refused, by stub). Anything else is refused. Every request is recorded, with the moment
// (before or after the tap). Prints one JSON array. test_shape3d_3d1.py reads it.
const { chromium } = require('playwright');
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');

const PLAN = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const PAGE = 'http://moonlight.test/protein/x';
const FONT_PATH = '/fonts/space-grotesk-latin-wght-normal.woff2';
const FONT_FILE = path.join(__dirname, '..', '..', 'web', 'fonts', 'space-grotesk-latin-wght-normal.woff2');
const FONT_BYTES = fs.readFileSync(FONT_FILE);
const SHOT_PRINT = { fullPage: true, animations: 'disabled', caret: 'hide' };

function hashBuf(buf) {
  return crypto.createHash('sha256').update(buf).digest('hex');
}

function pngSize(buf) {
  return { width: buf.readUInt32BE(16), height: buf.readUInt32BE(20) };
}

function answer(route, url, item) {
  const u = new URL(url);
  if (url === PAGE) return route.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: fs.readFileSync(item.html) });
  if (u.host === 'moonlight.test' && u.pathname === FONT_PATH) {
    return route.fulfill({ status: 200, contentType: 'font/woff2', body: FONT_BYTES });
  }
  if (u.host === 'moonlight.test' && PLAN.files[u.pathname]) {
    if (item.stub === 'lib-fails' && u.pathname.includes('3Dmol')) return route.fulfill({ status: 404, body: 'no' });
    return route.fulfill({ status: 200, contentType: 'text/javascript; charset=utf-8', body: fs.readFileSync(PLAN.files[u.pathname]) });
  }
  if (u.host === 'alphafold.ebi.ac.uk') {
    const ext = u.pathname.endsWith('.cif') ? 'cif' : null;   // only the .cif is ever answered (MAIN 9)
    const refuse = item.stub === 'all-fail' || !ext;
    if (refuse) return route.fulfill({ status: 404, headers: { 'access-control-allow-origin': '*' }, body: 'no' });
    return route.fulfill({ status: 200, headers: { 'access-control-allow-origin': '*', 'content-type': 'application/octet-stream' },
                           body: fs.readFileSync(PLAN.model[ext]) });
  }
  return route.abort();
}

const STATE = `(() => {
  const b = document.getElementById('shape-3d-open'), d = document.getElementById('shape-3d-view'),
        s = document.getElementById('shape-3d-stage'), fig = document.querySelector('figure.ps');
  const vis = el => !!el && getComputedStyle(el).display !== 'none' && el.getClientRects().length > 0;
  return {
    button: b ? { text: b.textContent, visible: vis(b), label: b.getAttribute('aria-label'), busy: b.getAttribute('aria-busy'),
                  describedBy: b.getAttribute('aria-describedby') } : null,
    note: (document.getElementById('shape-3d-note') || {}).textContent || null,
    noteVisible: vis(document.getElementById('shape-3d-note')),
    msg: (document.querySelector('.s3d-msg') || {}).textContent || '',
    spinner: vis(document.querySelector('.s3d-spin')),
    dialog: d ? { open: d.open, label: (document.getElementById(d.getAttribute('aria-labelledby')) || {}).textContent,
                  key: [...d.querySelectorAll('.s3d-key li')].map(li => ({ text: li.textContent,
                       colour: getComputedStyle(li.querySelector('.s3d-sw')).backgroundColor })),
                  keyTitle: (d.querySelector('.s3d-key-title') || {}).textContent, credit: (d.querySelector('.s3d-credit') || {}).textContent,
                  close: (d.querySelector('.s3d-close') || {}).textContent } : null,
    stage: s ? { atoms: +s.getAttribute('data-atoms') || 0, bands: s.getAttribute('data-bands'), canvas: !!s.querySelector('canvas'),
                 helices: s.getAttribute('data-helices'), inked: (() => {
                   // Pixels that are not the background: the shape was really drawn, not only read.
                   const c = s.querySelector('canvas'); if (!c || !c.width || !c.height) return 0;
                   const g = document.createElement('canvas'); g.width = c.width; g.height = c.height;
                   const x = g.getContext('2d'); x.drawImage(c, 0, 0);
                   const d = x.getImageData(0, 0, g.width, g.height).data; let k = 0;
                   for (let i = 0; i < d.length; i += 4) if (d[i] !== d[0] || d[i + 1] !== d[1] || d[i + 2] !== d[2]) k++;
                   return k; })(),
                 focused: document.activeElement === s, label: s.getAttribute('aria-label') } : null,
    figure: fig ? fig.outerHTML.length : 0, still: vis(document.querySelector('.ps-still')) || vis(document.querySelector('canvas.ps-live')),
    active: document.activeElement ? document.activeElement.id : null,
    cls: window.__cls || 0,
    printHidden: !vis(document.getElementById('shape-3d')),
  };
})()`;

// Ticket 3D1b. The button's face and its tap area, at whatever width the item opened.
const MEASURE = `(() => {
  const btn = document.getElementById('shape-3d-open');
  const face = btn.querySelector('.s3d-face') || btn;
  const svg = btn.querySelector('svg');
  const probe = document.createElement('i');
  probe.style.display = 'none';
  document.body.appendChild(probe);
  const rgb = v => {
    probe.style.color = '';
    probe.style.color = v;
    const s = getComputedStyle(probe).color;
    const m = (s.match(/-?[\\d.]+/g) || []).map(Number);
    const nums = s.startsWith('color(') ? m.slice(0, 3).map(x => Math.round(x * 255)) : m.slice(0, 4).map(x => Math.round(x));
    if (nums.length === 3) nums.push(255);
    return nums;
  };
  const box = el => el.getBoundingClientRect();
  const cs = getComputedStyle(btn), fs = getComputedStyle(face);
  const px = s => parseFloat(s);
  let before = false;
  if (svg) {
    const text = [...face.childNodes].reverse().find(n => n.nodeType === 3 && n.textContent.trim());
    if (text) {
      const range = document.createRange();
      range.selectNodeContents(text);
      before = svg.getBoundingClientRect().right <= range.getBoundingClientRect().left + 1;
    }
  }
  return {
    name: btn.innerText.replace(/\\s+/g, ' ').trim(),
    note: (document.getElementById('shape-3d-note') || {}).textContent || '',
    button: { h: box(btn).height, pad: px(cs.paddingTop) + px(cs.paddingBottom), border: px(cs.borderTopWidth),
              bg: rgb(cs.backgroundColor), weight: cs.fontWeight },
    face: { h: box(face).height, border: px(fs.borderTopWidth), borderColor: rgb(fs.borderTopColor),
            color: rgb(fs.color), bg: rgb(fs.backgroundColor), weight: fs.fontWeight },
    teal: rgb('var(--teal)'),
    tealText: rgb('var(--teal-text)'),
    icon: svg ? { hidden: svg.getAttribute('aria-hidden'), focusable: svg.getAttribute('focusable'),
                  fill: svg.getAttribute('fill'), stroke: svg.getAttribute('stroke'), before } : null,
  };
})()`;

// Ticket 3D1b, MAIN 9. At a phone size: does the open dialog fit without scrolling, and did the canvas
// give up height so the words (credit, Close) stayed whole?
const FIT = `(() => {
  const d = document.getElementById('shape-3d-view');
  const stage = document.getElementById('shape-3d-stage');
  const credit = d.querySelector('.s3d-credit');
  const close = d.querySelector('.s3d-close');
  const box = el => el.getBoundingClientRect();
  const cs = getComputedStyle(d);
  const edge = box(d);
  const top = edge.top + parseFloat(cs.borderTopWidth);
  const left = edge.left + parseFloat(cs.borderLeftWidth);
  const view = { top, left, bottom: top + d.clientHeight, right: left + d.clientWidth,
                 vh: window.innerHeight, vw: window.innerWidth };
  const place = el => {
    const b = box(el);
    const inside = b.height > 0 && b.top >= view.top - 1 && b.bottom <= view.bottom + 1
      && b.left >= view.left - 1 && b.right <= view.right + 1
      && b.top >= -1 && b.bottom <= view.vh + 1;
    return { height: b.height, top: b.top, bottom: b.bottom, inside,
             scroll: el.scrollHeight, client: el.clientHeight, flexShrink: getComputedStyle(el).flexShrink };
  };
  const words = [...d.children].filter(el => el !== stage).map(el => Object.assign({ cls: el.className }, place(el)));
  const sb = box(stage);
  return {
    viewport: { w: window.innerWidth, h: window.innerHeight },
    dialog: { top: edge.top, bottom: edge.bottom, height: edge.height, scroll: d.scrollHeight,
              client: d.clientHeight, overflow: cs.overflowY },
    credit: Object.assign({ text: credit.textContent }, place(credit)),
    shut: Object.assign({ text: close.textContent, tag: close.tagName }, place(close)),
    stage: { height: sb.height, flexShrink: getComputedStyle(stage).flexShrink,
             cap: Math.min(window.innerHeight * 0.64, 520) },
    words,
  };
})()`;

async function focusNow(page) {
  return page.evaluate(() => {
    const d = document.getElementById('shape-3d-view');
    const el = document.activeElement;
    return { id: el ? el.id : '', inside: !!(d && el && d.contains(el)) };
  });
}

function nextPaint(page) {
  return page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
}

async function waitSpaceGrotesk(page) {
  await page.waitForFunction(() => document.fonts && document.fonts.check('16px "Space Grotesk"'),
    null, { timeout: 8000 });
}

async function waitPrintReady(page) {
  await page.waitForFunction(() => {
    const s3d = document.getElementById('shape-3d');
    const still = document.querySelector('.ps-still');
    const canvas = document.querySelector('figure.ps canvas');
    const s3dHidden = !s3d || getComputedStyle(s3d).display === 'none';
    const stillOn = !still || (getComputedStyle(still).display !== 'none' && still.getClientRects().length > 0);
    const canvasOff = !canvas || getComputedStyle(canvas).display === 'none';
    return s3dHidden && stillOn && canvasOff;
  }, null, { timeout: 8000 });
  await waitSpaceGrotesk(page);
  await nextPaint(page);
}

// Ticket CI3. Shoot every print page, then only keep the set when every PNG is the same
// size and the hashes match exactly. On timeout fail with both hashes; never return an
// unmatched last shot. animations disabled, caret hidden, canvas not masked.
async function shotPrintTogether(pages) {
  const t0 = Date.now();
  let lastHashes = [], lastSizes = [];
  while (Date.now() - t0 < 8000) {
    for (const page of pages) await waitSpaceGrotesk(page);
    const shots = [];
    for (const page of pages) shots.push(await page.screenshot(SHOT_PRINT));
    const sizes = shots.map(pngSize);
    const hashes = shots.map(hashBuf);
    lastHashes = hashes;
    lastSizes = sizes;
    const sameSize = sizes.every(s => s.width === sizes[0].width && s.height === sizes[0].height);
    const sameHash = hashes.every(h => h === hashes[0]);
    if (sameSize && sameHash) return shots;
    await pages[0].waitForTimeout(50);
    for (const page of pages) await nextPaint(page);
  }
  throw new Error('print pictures did not match: ' + lastHashes.join(' vs ')
    + ' sizes ' + lastSizes.map(s => s.width + 'x' + s.height).join(' vs '));
}

async function openItem(browser, item) {
  const context = await browser.newContext({ viewport: { width: item.width, height: item.height || 900 }, colorScheme: item.mode,
    deviceScaleFactor: item.scale || 1, reducedMotion: 'reduce' });
  const requests = [];
  const session = { moment: 'before' };
  await context.route('**/*', route => { requests.push({ url: route.request().url(), moment: session.moment }); return answer(route, route.request().url(), item); });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  await page.addInitScript(() => { window.__cls = 0; try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; })
    .observe({ type: 'layout-shift', buffered: true }); } catch (e) {} });
  await page.goto(PAGE, { waitUntil: 'load' });
  if (item.mode === 'dark') await page.evaluate(() => document.documentElement.setAttribute('data-mode', 'dark'));
  // Ticket CI2. Read layout shift after the protein drawing has swapped to its live canvas
  // and fonts have settled, then start the counter from zero. The 3D button sits under the
  // drawing, so a one-frame swap (or a font-metric rounding of the note) was counted as an
  // extra ~0.0003 on the new page only. After this point the two pages must still match.
  await page.evaluate(async () => {
    if (document.fonts && document.fonts.ready) await document.fonts.ready;
    const fig = document.querySelector('figure.ps');
    const t0 = performance.now();
    while (fig && !fig.classList.contains('ps-on') && performance.now() - t0 < 2000) {
      await new Promise(r => requestAnimationFrame(r));
    }
    await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    window.__cls = 0;
  });
  await page.waitForTimeout(300);
  const out = { name: item.name, before: await page.evaluate(STATE) };
  return { context, page, item, requests, errors, session, out };
}

(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const results = [];
  const printItems = PLAN.items.filter(item => item.print);
  const otherItems = PLAN.items.filter(item => !item.print);

  if (printItems.length) {
    const opened = [];
    for (const item of printItems) {
      const o = await openItem(browser, item);
      await o.page.emulateMedia({ media: 'print' });
      // Ticket CI2. emulateMedia('print') does not paint the paper layout on the same
      // frame. Ticket CI3: serve the font, wait until Space Grotesk is in use, then
      // retry old and new together until the pictures match exactly.
      await waitPrintReady(o.page);
      o.out.printState = await o.page.evaluate(STATE);
      o.out.printText = await o.page.evaluate(() => document.body.innerText);
      opened.push(o);
    }
    const shots = await shotPrintTogether(opened.map(o => o.page));
    for (let i = 0; i < opened.length; i++) {
      const o = opened[i], shot = shots[i];
      o.out.printShot = shot.toString('base64').length;
      o.out.printHash = hashBuf(shot);
      if (o.item.shotPrint) fs.writeFileSync(o.item.shotPrint, shot);
      o.out.requests = o.requests;
      o.out.errors = o.errors;
      results.push(o.out);
      await o.context.close();
    }
  }

  for (const item of otherItems) {
    const opened = await openItem(browser, item);
    const { page, requests, errors, session } = opened;
    const out = opened.out;
    if (item.measure) out.measure = await page.evaluate(MEASURE);
    if (item.shotBefore) await page.screenshot({ path: item.shotBefore, fullPage: false });
    if (item.tap) {
      session.moment = 'after';
      await page.click('#shape-3d-open');
      out.busySeen = await page.evaluate(STATE);
      await page.waitForFunction(() => {
        const d = document.getElementById('shape-3d-view'), m = document.querySelector('.s3d-msg');
        const s = document.getElementById('shape-3d-stage');
        return (d && d.open && s && s.getAttribute('data-atoms')) || (m && m.textContent && !document.querySelector('.s3d-busy') && !d);
      }, null, { timeout: 30000 });
      await page.waitForTimeout(600);
      out.after = await page.evaluate(STATE);
      if (item.shot) await page.screenshot({ path: item.shot, fullPage: false });
      if (item.phone && out.after.dialog) {
        out.fit = await page.evaluate(FIT);
        const trap = { start: await focusNow(page), tab: [], shift: [] };
        for (let i = 0; i < 6; i++) { await page.keyboard.press('Tab'); trap.tab.push(await focusNow(page)); }
        for (let i = 0; i < 6; i++) { await page.keyboard.press('Shift+Tab'); trap.shift.push(await focusNow(page)); }
        await page.keyboard.press('Escape');
        await page.waitForTimeout(300);
        trap.afterEscape = await page.evaluate(STATE);
        await page.click('#shape-3d-open');
        await page.waitForFunction(() => { const d = document.getElementById('shape-3d-view'); return d && d.open; });
        await page.waitForTimeout(300);
        trap.reopen = await focusNow(page);
        await page.click('.s3d-close');
        await page.waitForTimeout(300);
        trap.afterClose = await page.evaluate(STATE);
        out.trap = trap;
      }
      if (item.keys && out.after.dialog) {
        await page.keyboard.press('ArrowRight');
        await page.keyboard.press('+');
        await page.waitForTimeout(200);
      }
      if (item.escape && out.after.dialog) {
        await page.keyboard.press('Escape');
        await page.waitForTimeout(300);
        out.afterEscape = await page.evaluate(STATE);
      }
    }
    out.requests = requests;
    out.errors = errors;
    results.push(out);
    await opened.context.close();
  }
  await browser.close();
  process.stdout.write(JSON.stringify(results));
})().catch(e => { console.error(e); process.exit(1); });
