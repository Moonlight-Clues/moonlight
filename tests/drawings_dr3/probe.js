// Ticket DR3. Opens the test page in a real browser (390 wide) and reports what the drawing does.
const { chromium } = require('playwright');
const pageUrl = 'file://' + process.argv[2];
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

// Everything measured inside one figure's large view.
function look(figIndex) {
  const fig = document.querySelectorAll('figure.mol')[figIndex];
  const box = fig.querySelector('dialog.mol-large');
  const pieces = [...box.querySelectorAll('.mol-stage svg path')];
  const opacity = (sel) => { const el = box.querySelector(sel); return el ? parseFloat(getComputedStyle(el).opacity) : null; };
  const rect = (sel) => { const el = box.querySelector(sel); if (!el) return null; const r = el.getBoundingClientRect();
    return [r.left, r.top, r.width, r.height].map((v) => Math.round(v * 10) / 10); };
  const again = box.querySelector('.mol-again');
  return {
    animating: box.classList.contains('mol-anim'),
    total: Number(box.dataset.drawTotal),
    pieces: pieces.length,
    drawn: pieces.filter((p) => p.classList.contains('mol-s') && Math.abs(parseFloat(getComputedStyle(p).strokeDashoffset)) < 0.01).length,
    letters: opacity('.mol-stage .mol-letters'),
    key: opacity('.mol-key'),
    dash: getComputedStyle(box.querySelector('.mol-stage svg path.mol-s')).strokeDasharray,
    againVisible: !!again && !again.hidden && again.getBoundingClientRect().height > 0,
    boxes: ['.mol-stage svg', '.mol-key', '.mol-corner', '.mol-close', '.mol-again'].map(rect),
    small: fig.querySelector('.mol-pic svg').getAnimations({ subtree: true }).length,
  };
}

async function run(page, fig, opener) {
  await opener();
  await wait(250);
  const early = await page.evaluate(look, fig);
  await wait(early.total + 400);
  const after = await page.evaluate(look, fig);
  return {
    animating: early.animating, total: early.total, pieces: early.pieces, drawnEarly: early.drawn,
    lettersEarly: early.letters, keyEarly: early.key, smallDuring: early.small,
    animating_after: after.animating, lettersAfter: after.letters, keyAfter: after.key, dashAfter: after.dash,
    againVisible: after.againVisible, boxesEarly: early.boxes, boxesAfter: after.boxes,
  };
}

(async () => {
  const browser = await chromium.launch();
  const out = {};
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await ctx.newPage();
  let requests = 0;
  page.on('request', () => { requests += 1; });
  await page.goto(pageUrl);
  const openFig = (i) => () => page.locator('.mol-open').nth(i).click();
  const closeFig = (i) => page.locator('.mol-close').nth(i).click();

  out.first = await run(page, 0, openFig(0));
  await closeFig(0);
  await openFig(0)();
  await wait(250);
  const re = await page.evaluate(look, 0);
  out.reopen = { animating: re.animating, pieces: re.pieces };
  out.again = await run(page, 0, () => page.locator('.mol-again').nth(0).click());
  await closeFig(0);
  out.big = await run(page, 1, openFig(1));
  await closeFig(1);
  out.smallAnimations = Math.max(out.first.smallDuring, out.again.smallDuring, out.big.smallDuring);
  out.smallPaths = await page.evaluate(() => [...document.querySelectorAll('.mol-pic svg.mol-svg')].map((s) => s.querySelectorAll('path').length));
  out.requests = requests;

  // Closing midway: the drawing is finished, and it does not start again.
  // The dialog's "close" event comes after Escape, in its own task: measure from inside a close
  // listener, one setTimeout 0 later, so the page's own close listener has run first.
  await page.reload();
  await page.evaluate(() => document.querySelectorAll('.mol-open')[0].addEventListener('click', () => {
    window.dr3OpenedAt = performance.now();
  }, { once: true }));
  await openFig(0)();
  await wait(300);
  const closed = page.evaluate((lookSource) => new Promise((resolve) => {
    const measure = eval('(' + lookSource + ')');
    document.querySelectorAll('dialog.mol-large')[0].addEventListener('close', () => {
      setTimeout(() => resolve({ ...measure(0), sinceOpen: performance.now() - window.dr3OpenedAt }), 0);
    }, { once: true });
  }), look.toString());
  await page.keyboard.press('Escape');
  const mid = await closed;
  out.closedMidway = { animating: mid.animating, letters: mid.letters };
  out.closedMidwayAt = { sinceOpen: mid.sinceOpen, total: mid.total };

  // Night view: the same drawing-in, in night colours.
  await page.reload();
  await page.evaluate(() => { document.getElementById('night').media = 'screen'; });
  await openFig(0)();
  await wait(250);
  out.night = await page.evaluate(() => ({
    animating: document.querySelector('dialog.mol-large').classList.contains('mol-anim'),
    line: getComputedStyle(document.querySelector('.mol-stage svg path.mol-s')).stroke,
  }));

  // Reduced motion: the final drawing at once.
  const calm = await browser.newContext({ viewport: { width: 390, height: 844 }, reducedMotion: 'reduce' });
  const cp = await calm.newPage();
  await cp.goto(pageUrl);
  await cp.locator('.mol-open').nth(0).click();
  await wait(50);
  out.reduced = await cp.evaluate(() => {
    const box = document.querySelector('dialog.mol-large');
    const op = (s) => parseFloat(getComputedStyle(box.querySelector(s)).opacity);
    return { animating: box.classList.contains('mol-anim'), animations: box.getAnimations({ subtree: true }).length,
      letters: op('.mol-stage .mol-letters'), key: op('.mol-key'), againHidden: box.querySelector('.mol-again').hidden };
  });

  // Scripts off: nothing changes (DR1: the small drawing simply stays).
  const plain = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 390, height: 844 } });
  const pp = await plain.newPage();
  await pp.goto(pageUrl);
  out.noScript = await pp.evaluate(() => ({
    dialogOpen: document.querySelector('dialog.mol-large').open,
    againHidden: document.querySelector('.mol-again').hidden,
    smallAnimations: document.querySelector('.mol-pic svg').getAnimations({ subtree: true }).length,
  }));
  console.log(JSON.stringify(out));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
