// Ticket 3D1. Opens protein pages in Chromium with the whole network stubbed, and taps "See the shape in 3D".
//   node tests/3d1/probe.js <plan.json>
// plan: {files: {"/shape3d/...": "<path>"}, model: {cif: "<path>"}, items: [item]}
// item: {name, html: "<path>", width, height, mode: "light"|"dark", tap: bool, stub: "ok"|"all-fail"|"lib-fails",
//        print: bool, escape: bool, shot: "<path>" (optional), shotPrint: "<path>" (optional), scale (optional)}
// Every request is answered here: the page itself at http://moonlight.test/protein/x, Moonlight's own files from
// plan.files, alphafold.ebi.ac.uk from plan.model (or refused, by stub). Anything else is refused. Every request is
// recorded, with the moment (before or after the tap). Prints one JSON array. test_shape3d_3d1.py reads it.
const { chromium } = require('playwright');
const fs = require('fs');

const PLAN = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const PAGE = 'http://moonlight.test/protein/x';

function answer(route, url, item) {
  const u = new URL(url);
  if (url === PAGE) return route.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: fs.readFileSync(item.html) });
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

(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const results = [];
  for (const item of PLAN.items) {
    const context = await browser.newContext({ viewport: { width: item.width, height: item.height || 900 }, colorScheme: item.mode,
      deviceScaleFactor: item.scale || 1, reducedMotion: 'reduce' });
    const requests = [];
    let moment = 'before';
    await context.route('**/*', route => { requests.push({ url: route.request().url(), moment }); return answer(route, route.request().url(), item); });
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(String(e)));
    await page.addInitScript(() => { window.__cls = 0; try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; })
      .observe({ type: 'layout-shift', buffered: true }); } catch (e) {} });
    await page.goto(PAGE, { waitUntil: 'load' });
    if (item.mode === 'dark') await page.evaluate(() => document.documentElement.setAttribute('data-mode', 'dark'));
    await page.waitForTimeout(300);
    const out = { name: item.name, before: await page.evaluate(STATE) };
    if (item.print) {
      await page.emulateMedia({ media: 'print' });
      out.printState = await page.evaluate(STATE);
      out.printText = await page.evaluate(() => document.body.innerText);
      const shot = await page.screenshot({ fullPage: true });
      out.printShot = shot.toString('base64').length;
      out.printHash = require('crypto').createHash('sha256').update(shot).digest('hex');
      if (item.shotPrint) fs.writeFileSync(item.shotPrint, shot);
      await page.emulateMedia({ media: 'screen' });
    }
    if (item.shotBefore) await page.screenshot({ path: item.shotBefore, fullPage: false });
    if (item.tap) {
      moment = 'after';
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
    await context.close();
  }
  await browser.close();
  process.stdout.write(JSON.stringify(results));
})().catch(e => { console.error(e); process.exit(1); });
