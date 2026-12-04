// Ticket DR1. Opens the test page in a real browser and reports what the large view does.
const { chromium } = require('playwright');
const page_url = 'file://' + process.argv[2];

(async () => {
  const browser = await chromium.launch();
  const out = {};
  const page = await browser.newPage({ viewport: { width: 390, height: 800 } });
  await page.goto(page_url);
  const state = () => page.evaluate(() => ({
    buttonHidden: document.querySelector('.mol-open').hidden,
    dialogOpen: document.querySelector('dialog.mol-large').open,
    smallWidth: Math.round(document.querySelector('.mol-pic svg').getBoundingClientRect().width),
  }));
  const closed = () => page.evaluate(() => ({
    dialogOpen: document.querySelector('dialog.mol-large').open,
    focusBack: document.activeElement === document.querySelector('.mol-open'),
  }));
  out.start = await state();
  out.space = await page.evaluate(() => [...document.querySelectorAll('figure.mol')].map((f) => {
    const svg = f.querySelector('.mol-pic svg.mol-svg').getBoundingClientRect();
    const icon = f.querySelector('.mol-open svg').getBoundingClientRect();
    const tap = f.querySelector('.mol-open').getBoundingClientRect();
    const credit = f.querySelector('.mol-credit').getBoundingClientRect();
    return { drawingBottom: svg.bottom, iconTop: icon.top, iconBottom: icon.bottom, creditTop: credit.top,
      tapHeight: tap.height, tapCoversDrawing: tap.top <= svg.top && tap.bottom >= svg.bottom && tap.left <= svg.left && tap.right >= svg.right };
  }));
  const dotShow = (sel) => page.evaluate((s) => getComputedStyle(document.querySelector(s + ' .mol-dots')).display, sel);
  out.dots = { small: await dotShow('.mol-pic') };

  await page.click('.mol-open');
  out.tap = await page.evaluate((u) => ({
    dialogOpen: document.querySelector('dialog.mol-large').open,
    largeWidth: Math.round(document.querySelector('.mol-stage svg').getBoundingClientRect().width),
    sameAddress: location.href === u,
  }), page_url);
  out.dots.large = await dotShow('.mol-stage');
  const fills = () => page.evaluate(() => [...document.querySelectorAll('.mol-stage .mol-dots circle')].map((c) => getComputedStyle(c).fill));
  const line = () => page.evaluate(() => getComputedStyle(document.querySelector('.mol-stage svg path')).stroke);
  const f = await fills();
  out.dots.count = f.length; out.dots.fills = f;
  out.colour = { day: { line: await line(), dot: f[0] } };
  await page.evaluate(() => { document.getElementById('night').media = 'screen'; });
  out.colour.night = { line: await line(), dot: (await fills())[0] };
  await page.evaluate(() => { document.getElementById('night').media = 'not all'; });

  await page.keyboard.press('Escape');
  out.escape = await closed();
  // Keyboard only, from a fresh page: Tab reaches the drawing's button, Enter opens it.
  await page.reload();
  await page.keyboard.press('Tab');
  out.keyboardFocus = await page.evaluate(() => document.activeElement === document.querySelector('.mol-open'));
  await page.keyboard.press('Enter');
  out.keyboard = { dialogOpen: (await state()).dialogOpen };
  await page.click('.mol-close');
  out.closeButton = await closed();

  const ctx = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 390, height: 800 } });
  const plain = await ctx.newPage();
  await plain.goto(page_url);
  out.noScript = await plain.evaluate(() => ({
    buttonHidden: document.querySelector('.mol-open').hidden,
    dialogOpen: document.querySelector('dialog.mol-large').open,
    smallWidth: Math.round(document.querySelector('.mol-pic svg').getBoundingClientRect().width),
    drawingVisible: document.querySelector('.mol-pic svg').getBoundingClientRect().height > 20,
  }));
  console.log(JSON.stringify(out));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
