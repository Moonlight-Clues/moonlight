// Ticket HOME3. Opens the new home page in Chromium with the whole network stubbed, measures it at each width, day
// and night, with scripts on and off, and taps "View in 3D".
//   node tests/home3/probe.js <plan.json>
// plan: {files: {"/home3d/...": "<path>", "/shape3d/...": "<path>"}, cif: "<path>", shots: "<folder>" or "",
//        items: [item]}
// item: {name, html: "<path>", width, height, scheme: "light"|"dark", js: bool, tap: bool, stub: "ok"|"fail",
//        shot: bool, shotOnly: bool (a picture and nothing else)}
// Every request is answered here: the page at http://moonlight.test/, the site font, Moonlight's own files from
// plan.files, AlphaFold DB's .cif from plan.cif (refused with stub "fail"). Anything else is refused. Every request
// is recorded with its moment (before or after the tap). Prints one JSON array; test_home3.py reads it.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const PLAN = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const PAGE = 'http://moonlight.test/';
const FONT_PATH = '/fonts/space-grotesk-latin-wght-normal.woff2';
const FONT_BYTES = fs.readFileSync(path.join(__dirname, '..', '..', 'web', 'fonts', 'space-grotesk-latin-wght-normal.woff2'));

function answer(route, url, item) {
  const u = new URL(url);
  if (url === PAGE) return route.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: fs.readFileSync(item.html) });
  if (u.host === 'moonlight.test' && u.pathname === FONT_PATH) return route.fulfill({ status: 200, contentType: 'font/woff2', body: FONT_BYTES });
  if (u.host === 'moonlight.test' && PLAN.files[u.pathname]) {
    return route.fulfill({ status: 200, contentType: 'text/javascript; charset=utf-8', body: fs.readFileSync(PLAN.files[u.pathname]) });
  }
  if (u.host === 'alphafold.ebi.ac.uk' && u.pathname.endsWith('.cif') && item.stub !== 'fail') {
    return route.fulfill({ status: 200, headers: { 'access-control-allow-origin': '*', 'content-type': 'application/octet-stream' },
                           body: fs.readFileSync(PLAN.cif) });
  }
  if (u.host === 'alphafold.ebi.ac.uk') return route.fulfill({ status: 404, headers: { 'access-control-allow-origin': '*' }, body: 'no' });
  return route.abort();
}

// Everything the checks need, read from the page as drawn.
const MEASURE = `(() => {
  const vis = el => !!el && getComputedStyle(el).display !== 'none' && getComputedStyle(el).visibility !== 'hidden'
                    && el.getClientRects().length > 0;
  const box = el => { if (!el) return null; const r = el.getBoundingClientRect();
                      return { top: r.top + scrollY, bottom: r.bottom + scrollY, left: r.left, right: r.right, width: r.width, height: r.height }; };
  const rgb = t => { const m = (t || '').match(/[\\d.]+/g) || [0, 0, 0, 0]; return m.slice(0, 4).map(Number); };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
                     return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  const back = el => { for (let e = el; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor);
                       if (c.length < 4 || c[3] > 0.99) return c.slice(0, 3); } return [255, 255, 255]; };
  const home = document.getElementById('home'), sky = home.querySelector('.h3-sky');
  // Every element with its own words, in the home section and the header's tagline.
  const texts = [];
  for (const el of [...home.querySelectorAll('*'), document.querySelector('.site-header .tagline')]) {
    if (!el || !vis(el) || el.closest('.h3-sr')) continue;
    if (![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    texts.push({ what: el.tagName + '.' + el.className + ' ' + el.textContent.trim().slice(0, 30),
                 ratio: ratio(rgb(getComputedStyle(el).color), back(el)) });
  }
  const input = document.getElementById('disease-search');
  texts.push({ what: 'placeholder', ratio: ratio(rgb(getComputedStyle(input, '::placeholder').color), back(input)) });
  const small = [];
  // The new page's own targets, and the header's (the footer is not changed: tests/test_header_footer_hp1.py).
  for (const el of document.querySelectorAll('#home a[href], #home button, #home input, .site-header a[href], .site-header button')) {
    if (!vis(el)) continue;
    const r = el.getBoundingClientRect(), inHome = home.contains(el);
    if (r.height < 43.5 || (inHome && r.width < 43.5)) small.push(el.tagName + ' ' + (el.id || el.textContent.trim().slice(0, 30)) + ' ' + r.width + 'x' + r.height);
  }
  const after = getComputedStyle(sky, '::after');
  const cards = [...home.querySelectorAll('.h3-br li')].map(box);
  const pro = home.querySelector('.h3-pro'), still = home.querySelector('#home-3d-still svg');
  const trust = [...home.querySelectorAll('.h3-tr li')];
  const footer = document.querySelector('.site-footer');
  const moon = home.querySelector('.h3-moon svg'), h1 = home.querySelector('h1');
  return {
    sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth,
    texts, small,
    searchTop: box(home.querySelector('.search-box')).top,
    tagline: vis(document.querySelector('.site-header .tagline')),
    label: box(home.querySelector('label[for=disease-search]')),
    labelText: home.querySelector('label[for=disease-search]').textContent,
    chips: [...home.querySelectorAll('.h3-try > *')].map(box),
    moon: box(moon), moonWords: box(home.querySelector('.h3-moon span')), h1: box(h1), h1Size: getComputedStyle(h1).fontSize,
    skyBack: getComputedStyle(sky).backgroundColor, skyLine: { height: after.height, colour: after.backgroundColor },
    line: getComputedStyle(document.body).getPropertyValue('--line').trim(),
    cards, cardCount: cards.length,
    examples: [...home.querySelectorAll('.h3-ex > .h3-card')].map(box),
    pro: box(pro), still: box(still), stillVisible: vis(still), credit: box(home.querySelector('.h3-credit')),
    pic: box(home.querySelector('.h3-pic')),
    // The space under the disease card's last row, inside its padding: none when the two cards are one height.
    disFoot: (() => { const d = home.querySelector('.h3-dis'), li = d && d.querySelector('.h3-ls li:last-child');
                      if (!li) return null; const cs = getComputedStyle(d);
                      return d.getBoundingClientRect().bottom - parseFloat(cs.paddingBottom) - parseFloat(cs.borderBottomWidth)
                             - li.getBoundingClientRect().bottom; })(),
    button: vis(document.getElementById('home-3d-open')),
    trust: trust.map(box), trustIcons: trust.map(li => !!li.querySelector('svg')),
    // Each trust line's words: their height against the line height (a tall link would add to it), their middle
    // against the icon's, and how many lines the link and its full stop take.
    trustRows: trust.map(li => { const span = li.querySelector(':scope > span'), icon = li.querySelector('svg');
      const s = span.getBoundingClientRect(), i = icon.getBoundingClientRect(), nw = li.querySelector('.h3-nw');
      const a = li.querySelector('a');
      return { textHeight: s.height, lineHeight: parseFloat(getComputedStyle(span).lineHeight),
               textMid: s.top + s.height / 2, iconMid: i.top + i.height / 2,
               keptLines: nw ? nw.getClientRects().length : null, linkHeight: a ? a.getBoundingClientRect().height : null }; }),
    // The disease card's rows: height, middle, and the number's middle.
    disRows: [...home.querySelectorAll('.h3-dis .h3-ls li')].map(li => { const r = li.getBoundingClientRect(),
      b = li.querySelector('b').getBoundingClientRect();
      return { height: r.height, mid: r.top + r.height / 2, numberMid: b.top + b.height / 2 }; }),
    gapToFooter: box(footer).top - box(home.querySelector('.h3-sec:last-child')).bottom,
    numbers: [...home.querySelectorAll('.h3-br span, .h3-ls b')].map(el => getComputedStyle(el).fontVariantNumeric),
    touchNone: [...home.querySelectorAll('*')].filter(el => getComputedStyle(el).touchAction === 'none').map(el => el.id || el.className),
  };
})()`;

const TAPPED = `(() => {
  const vis = el => !!el && getComputedStyle(el).display !== 'none' && el.getClientRects().length > 0;
  const s = document.getElementById('home-3d-stage');
  return {
    live: vis(document.getElementById('home-3d-live')), controls: vis(document.getElementById('home-3d-controls')),
    still: vis(document.querySelector('#home-3d-still svg')), button: vis(document.getElementById('home-3d-open')),
    stillWidth: vis(document.querySelector('#home-3d-still svg')) ? document.querySelector('#home-3d-still svg').getBoundingClientRect().width : 0,
    inCard: !!s && !!s.closest('.h3-pro'), stageWidth: s ? s.getBoundingClientRect().width : 0,
    atoms: s ? +s.getAttribute('data-atoms') || 0 : 0, canvas: !!s && !!s.querySelector('canvas'),
    label: s ? s.getAttribute('aria-label') : null, touch: s ? getComputedStyle(s).touchAction : null,
    hint: (document.getElementById('home-3d-hint') || {}).textContent || null,
    key: [...document.querySelectorAll('#home-3d-key li')].map(li => li.textContent),
    keyTitle: (document.querySelector('#home-3d-key .s3d-key-title') || {}).textContent || null,
    close: (document.getElementById('home-3d-close') || {}).textContent || null,
    credit: (document.querySelector('.h3-credit') || {}).textContent, creditVisible: vis(document.querySelector('.h3-credit')),
    msg: (document.querySelector('#home-3d .s3d-msg') || {}).textContent || '',
    active: document.activeElement ? document.activeElement.id : null,
    sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth,
  };
})()`;

(async () => {
  const browser = await chromium.launch();
  const out = [];
  for (const item of PLAN.items) {
    const context = await browser.newContext({ viewport: { width: item.width, height: item.height }, colorScheme: item.scheme,
                                               javaScriptEnabled: item.js, reducedMotion: 'reduce' });
    const page = await context.newPage();
    const requests = [], errors = [];
    let moment = 'before';
    page.on('pageerror', e => errors.push(String(e)));
    await page.route('**/*', route => { requests.push({ url: route.request().url(), moment }); return answer(route, route.request().url(), item); });
    await page.goto(PAGE);
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(300);
    const result = { name: item.name, width: item.width, scheme: item.scheme, js: item.js };
    if (item.shotOnly) {  // the page as it is today, for the before pictures only
      if (PLAN.shots) await page.screenshot({ path: path.join(PLAN.shots, item.name + '.png'), fullPage: true, animations: 'disabled' });
      out.push(result);
      await context.close();
      continue;
    }
    result.before = await page.evaluate(MEASURE);
    if (PLAN.shots && item.shot) await page.screenshot({ path: path.join(PLAN.shots, item.name + '.png'), fullPage: true, animations: 'disabled' });
    if (item.tap) {
      moment = 'after';
      await page.click('#home-3d-open');
      if (item.stub === 'fail') await page.waitForFunction(() => document.querySelector('#home-3d .s3d-msg').textContent.length > 0
                                                           && !document.getElementById('home-3d-open').hasAttribute('aria-busy'));
      else await page.waitForFunction(() => { const s = document.getElementById('home-3d-stage');
                                             return s && +s.getAttribute('data-atoms') > 0; }, null, { timeout: 60000 });
      await page.waitForTimeout(300);
      result.tapped = await page.evaluate(TAPPED);
      if (PLAN.shots && item.shot) await page.screenshot({ path: path.join(PLAN.shots, item.name + '-3d.png'), fullPage: true, animations: 'disabled' });
      if (item.stub !== 'fail') {
        await page.focus('#home-3d-stage');
        await page.keyboard.press('ArrowLeft');
        await page.keyboard.press('+');
        result.afterKeys = await page.evaluate(TAPPED);
        await page.keyboard.press('Escape');
        result.afterEscape = await page.evaluate(TAPPED);
        const seen = requests.length;
        await page.click('#home-3d-open');
        await page.waitForTimeout(300);
        result.again = await page.evaluate(TAPPED);
        result.againRequests = requests.length - seen;
        await page.click('#home-3d-close');
        result.afterClose = await page.evaluate(TAPPED);
      }
    }
    result.requests = requests.filter(r => r.url !== PAGE && !r.url.endsWith(FONT_PATH));
    result.errors = errors;
    out.push(result);
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(problem => { console.error(problem); process.exit(1); });
