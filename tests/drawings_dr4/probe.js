// Ticket DR4. Opens the test page in a real browser and reports what tapping an atom does.
// Day and night, 390 and 1280 wide. Every wait is for an event (the drawing-in ending, a click
// being handled), never a fixed time.
const { chromium } = require('playwright');
const pageUrl = 'file://' + process.argv[2];
const allLines = JSON.parse(process.argv[3] || '[]');

// The state of one figure's large view.
function state(fig) {
  const box = document.querySelectorAll('dialog.mol-large')[fig];
  const pressed = [...box.querySelectorAll('.mol-key .mol-k[aria-pressed="true"]')].map((b) => b.dataset.el);
  const line = box.querySelector('.mol-fact');
  return { marks: box.querySelectorAll('.mol-stage .mol-marks circle').length, pressed, line: line ? line.textContent : null };
}

function boxes(fig) {
  const box = document.querySelectorAll('dialog.mol-large')[fig];
  return ['.mol-stage svg', '.mol-fact', '.mol-key', '.mol-corner', '.mol-close', '.mol-again'].map((sel) => {
    const el = box.querySelector(sel);
    if (!el || el.hidden) return null;
    const r = el.getBoundingClientRect();
    return [r.left, r.top, r.width, r.height].map((v) => Math.round(v * 10) / 10);
  });
}

// Screen centre of something inside the large view.
function centre([fig, sel, text]) {
  const box = document.querySelectorAll('dialog.mol-large')[fig];
  let els = [...box.querySelectorAll(sel)];
  if (text) els = els.filter((e) => e.firstChild && e.firstChild.nodeValue === text);
  const r = els[0].getBoundingClientRect();
  return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
}

// Resolves once the large view's drawing-in is over (the class mol-anim is gone).
function drawnIn(fig) {
  const box = document.querySelectorAll('dialog.mol-large')[fig];
  return new Promise((resolve) => {
    if (!box.classList.contains('mol-anim')) return resolve(true);
    new MutationObserver((_, obs) => {
      if (!box.classList.contains('mol-anim')) { obs.disconnect(); resolve(true); }
    }).observe(box, { attributes: true, attributeFilter: ['class'] });
  });
}

async function oneView(browser, width, night, counter) {
  const ctx = await browser.newContext({ viewport: { width, height: 900 } });
  const page = await ctx.newPage();
  // The measuring helpers above, defined in the page too (an init script: no request, nothing on the page changes).
  await page.addInitScript({ content: [state, boxes, centre, drawnIn].map((f) => `window.${f.name} = ${f.toString()};`).join('\n') });
  if (counter) page.on('request', () => { counter.n += 1; });
  await page.goto(pageUrl);
  if (night) await page.evaluate(() => { document.getElementById('night').media = 'screen'; });
  const out = {};
  const small = () => page.evaluate(() => [...document.querySelectorAll('.mol-pic svg')].map((s) => s.outerHTML));
  out.smallBefore = await small();
  const st = (fig = 0) => page.evaluate(state, fig);
  const click = async (p) => { await page.mouse.click(p.x, p.y); };

  // A tap while the drawing-in runs: measured from inside the click itself (capture phase,
  // so before the page's own handler), then the state right after the page handled it.
  await page.evaluate(() => {
    document.querySelector('.mol-open').addEventListener('click', () => { window.dr4OpenedAt = performance.now(); }, { once: true });
    window.addEventListener('click', (e) => {
      const box = document.querySelector('dialog.mol-large');
      if (box.contains(e.target)) {
        window.dr4Tap = { animatingAtTap: box.classList.contains('mol-anim'), sinceOpen: performance.now() - window.dr4OpenedAt,
          total: Number(box.dataset.drawTotal) };
      }
    }, { capture: true, once: false });
  });
  await page.locator('.mol-open').nth(0).click();
  const focusOnOpen = await page.evaluate(() => document.activeElement.textContent);
  await click(await page.evaluate(centre, [0, '.mol-stage .mol-dots circle.d-O']));
  out.duringDraw = await page.evaluate(() => {
    const box = document.querySelector('dialog.mol-large');
    const op = (s) => parseFloat(getComputedStyle(box.querySelector(s)).opacity);
    const s = state(0);
    return { ...window.dr4Tap, after: { animating: box.classList.contains('mol-anim'), letters: op('.mol-stage .mol-letters'),
      key: op('.mol-key'), marks: s.marks, pressed: s.pressed, line: s.line } };
  });
  await page.evaluate(drawnIn, 0);

  out.boxes = { before: await page.evaluate(boxes, 0) };
  await click(await page.evaluate(centre, [0, '.mol-stage .mol-dots circle.d-O']));
  out.tapO = await st();
  out.tapO.marksOnAtoms = await page.evaluate(() => {
    const box = document.querySelector('dialog.mol-large');
    const dots = [...box.querySelectorAll('.mol-stage .mol-dots circle.d-O')].map((c) => [+c.getAttribute('cx'), +c.getAttribute('cy')]);
    return [...box.querySelectorAll('.mol-stage .mol-marks circle')].every((m) =>
      dots.some(([x, y]) => Math.abs(x - m.getAttribute('cx')) < 0.2 && Math.abs(y - m.getAttribute('cy')) < 0.2));
  });
  out.boxes.selected = await page.evaluate(boxes, 0);
  out.ring = await page.evaluate(() => getComputedStyle(document.querySelector('.mol-stage .mol-marks circle')).stroke);
  out.lineColour = await page.evaluate(() => getComputedStyle(document.querySelector('.mol-fact')).color);

  const sDot = await page.evaluate(centre, [0, '.mol-stage .mol-dots circle.d-S']);
  await click(sDot);
  const r = await st();
  out.replace = { marks: r.marks, pressed: r.pressed, line: r.line.length > 0 };
  await click(sDot);
  out.again = await st();

  await click(await page.evaluate(centre, [0, '.mol-stage .mol-letters text', 'N']));
  const n = await st();
  out.tapLetterN = { marks: n.marks, pressed: n.pressed };
  await click(await page.evaluate(centre, [0, '.mol-stage .mol-letters text', 'H']));
  const h = await st();
  out.tapLetterH = { marks: h.marks, pressed: h.pressed };

  await page.locator('dialog.mol-large').nth(0).locator('.mol-k[data-el="C"]').click();
  out.carbon = await st();
  out.carbon.keyText = await page.evaluate(() => document.querySelector('.mol-k[data-el="C"]').textContent.replace(/\s+/g, ' ').trim());
  out.carbon.keyShown = await page.evaluate(() => [...document.querySelectorAll('dialog.mol-large')[0].querySelectorAll('.mol-key .mol-k')]
    .map((b) => b.innerText.trim()));
  out.boxes.carbon = await page.evaluate(boxes, 0);
  await page.locator('dialog.mol-large').nth(0).locator('.mol-k[data-el="C"]').click();
  out.boxes.cleared = await page.evaluate(boxes, 0);

  // 44 px: a tap 21 px from the sulfur's centre, in the direction with the most room, still picks sulfur.
  const off = await page.evaluate(() => {
    const box = document.querySelector('dialog.mol-large');
    const c = (el) => { const r = el.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };
    const s = c(box.querySelector('.mol-stage .mol-dots circle.d-S'));
    const others = [...box.querySelectorAll('.mol-stage .mol-dots circle:not(.d-S), .mol-stage .mol-letters text')].map(c);
    let best = null;
    for (let k = 0; k < 32; k++) {
      const a = (k / 32) * 2 * Math.PI, p = [s[0] + 21 * Math.cos(a), s[1] + 21 * Math.sin(a)];
      const room = Math.min(...others.map((o) => Math.hypot(o[0] - p[0], o[1] - p[1])));
      if (!best || room > best.room) best = { x: p[0], y: p[1], room };
    }
    // and a spot on the drawing far from every atom
    const svg = box.querySelector('.mol-stage svg').getBoundingClientRect();
    const all = [s, ...others];
    let far = null;
    for (let x = svg.left + 2; x < svg.right; x += 6) for (let y = svg.top + 2; y < svg.bottom; y += 6) {
      const room = Math.min(...all.map((o) => Math.hypot(o[0] - x, o[1] - y)));
      if (!far || room > far.room) far = { x, y, room };
    }
    return { best, far, distance: Math.round(Math.hypot(best.x - s[0], best.y - s[1])) };
  });
  await click(off.best);
  out.offCentre = { distance: off.distance, pressed: (await st()).pressed };
  await click(off.best);
  await click(off.far);
  out.farAway = { pressed: (await st()).pressed };

  // Keyboard: the key rows are buttons; Enter on one, Space on another.
  await page.evaluate(() => document.querySelector('.mol-k[data-el="O"]').focus());
  await page.keyboard.press('Enter');
  const enter = (await st()).pressed;
  await page.evaluate(() => document.querySelector('.mol-k[data-el="N"]').focus());
  await page.keyboard.press('Space');
  const space = (await st()).pressed;
  out.keyboard = { focusOnOpen, enter, space, allButtons: await page.evaluate(() =>
    [...document.querySelectorAll('dialog.mol-large')[0].querySelectorAll('.mol-key .mol-k')].every((b) => b.tagName === 'BUTTON' && b.type === 'button')) };
  out.live = await page.evaluate(() => { const l = document.querySelector('.mol-fact'); return { ariaLive: l.getAttribute('aria-live'), role: l.getAttribute('role') }; });
  out.keySizes = await page.evaluate(() => {
    const rs = [...document.querySelectorAll('dialog.mol-large')[0].querySelectorAll('.mol-key .mol-k')].map((b) => b.getBoundingClientRect());
    return { minHeight: Math.min(...rs.map((r) => r.height)), minWidth: Math.min(...rs.map((r) => r.width)) };
  });

  // Every fact, in the line's reserved height.
  out.everyLineFits = await page.evaluate((lines) => {
    const l = document.querySelector('.mol-fact'), keep = l.textContent, h = l.getBoundingClientRect().height;
    const over = lines.filter((t) => { l.textContent = t; return l.getBoundingClientRect().height > h + 0.5; });
    l.textContent = keep;
    return { over };
  }, allLines);

  // Close clears it; the view opens again with nothing marked.
  const closed = page.evaluate(() => new Promise((resolve) =>
    document.querySelector('dialog.mol-large').addEventListener('close', () => setTimeout(resolve, 0), { once: true })));
  await page.locator('.mol-close').nth(0).click();
  await closed;
  await page.locator('.mol-open').nth(0).click();
  out.afterClose = await st();
  await page.locator('.mol-close').nth(0).click();

  // The metal medicine: zinc acetate.
  await page.locator('.mol-open').nth(1).click();
  await page.evaluate(drawnIn, 1);
  const zinc = {};
  zinc.keys = await page.evaluate(() => [...document.querySelectorAll('dialog.mol-large')[1].querySelectorAll('.mol-key .mol-k')].map((b) => b.dataset.el));
  await click(await page.evaluate(centre, [1, '.mol-stage .mol-dots circle.d-Zn']));
  zinc.tapZn = await st(1);
  await page.locator('dialog.mol-large').nth(1).locator('.mol-k[data-el="C"]').click();
  zinc.carbon = (await st(1)).marks;
  out.zinc = zinc;
  await page.locator('.mol-close').nth(1).click();

  out.small = await small();
  await ctx.close();
  return out;
}

(async () => {
  const browser = await chromium.launch();
  const out = {};
  const counter = { n: 0 };
  for (const width of [390, 1280]) {
    for (const night of [false, true]) {
      out[`${width}-${night ? 'night' : 'day'}`] = await oneView(browser, width, night, width === 390 && !night ? counter : null);
    }
  }
  out.requests = counter.n;

  // Scripts off: the large view is just as the server wrote it (the script changes nothing before it opens).
  const on = await browser.newContext({ viewport: { width: 390, height: 900 } });
  const onPage = await on.newPage();
  await onPage.goto(pageUrl);
  const fresh = await onPage.evaluate(() => document.querySelector('dialog.mol-large').outerHTML);
  const plain = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 390, height: 900 } });
  const pp = await plain.newPage();
  await pp.goto(pageUrl);
  out.noScript = await pp.evaluate((freshDialog) => {
    const box = document.querySelector('dialog.mol-large');
    return { dialogOpen: box.open, keyButtons: box.querySelectorAll('.mol-key button').length,
      factLine: box.querySelectorAll('.mol-fact').length, marks: box.querySelectorAll('.mol-marks').length,
      sameDialog: box.outerHTML === freshDialog };
  }, fresh);
  console.log(JSON.stringify(out));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
