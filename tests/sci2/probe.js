// Ticket SCI2. Pathways and gene-change counts in Chromium, the whole network stubbed.
//   node tests/sci2/probe.js <plan.json>     (tests/test_zz_sci2_pathways.py writes the plan and reads the answer)
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const PLAN = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const BOX = '#for-scientists', OPENER = '.sci-paths-all > summary', HEAD = '.sci-paths-group > summary';
const LINKS = BOX + ' .sci-paths a';
if (PLAN.shots) fs.mkdirSync(PLAN.shots, { recursive: true });

async function open(browser, slug, opts) {
  const ctx = await browser.newContext(Object.assign({ viewport: { width: 1280, height: 900 }, reducedMotion: 'reduce' }, opts));
  const url = 'http://moonlight.test/protein/' + slug;
  await ctx.route('**/*', r => r.request().url() === url
    ? r.fulfill({ contentType: 'text/html; charset=utf-8', body: fs.readFileSync(PLAN.pages[slug]) }) : r.abort());
  const page = await ctx.newPage();
  await page.goto(url, { waitUntil: 'load' });
  return { ctx, page };
}
const count = async (page, s) => {
  await page.waitForTimeout(300);   // a fold just opened, or a change to paper, is laid out first
  return page.evaluate(s => [...document.querySelectorAll(s)].filter(e =>
    e.checkVisibility({ contentVisibilityAuto: true }) && e.getBoundingClientRect().height > 0).length, s);
};
const sizes = page => page.evaluate(() => ({
  scroll: document.documentElement.scrollWidth, client: document.documentElement.clientWidth,
  small: [...document.querySelectorAll('.sci summary, .sci-paths a')].filter(e => e.checkVisibility({ contentVisibilityAuto: true }))
    .map(e => e.getBoundingClientRect()).filter(r => r.height && r.height < 43.5).map(r => [r.width, r.height]),
}));
const openAll = page => page.evaluate(() => document.querySelectorAll('.sci-paths-all,.sci-paths-group').forEach(d => { d.open = true; }));

async function look(browser, slug, width, colorScheme) {
  const shot = PLAN.shots ? n => path.join(PLAN.shots, `${slug}-${width}-${colorScheme === 'dark' ? 'night' : 'light'}-${n}.png`) : null;
  const { ctx, page } = await open(browser, slug, { viewport: { width, height: 844 }, colorScheme, deviceScaleFactor: shot ? 2 : 1 });
  if (shot) await page.addStyleTag({ content: '.safety-band,.safety{position:static!important}' });  // it would cover a tall box
  const box = page.locator(BOX);
  if (shot) await box.screenshot({ path: shot('1-closed') });
  await page.click(BOX + ' > summary');
  const closed = await sizes(page);
  if (shot) await box.screenshot({ path: shot('2-open') });
  const folds = await page.locator(OPENER).count();
  if (shot && folds) { await page.click(OPENER); await box.screenshot({ path: shot('3-headings') }); }
  await openAll(page);
  const all = await sizes(page);
  if (shot && folds && slug !== 'rps27a') await box.screenshot({ path: shot('4-all-pathways') });
  await ctx.close();
  return { slug, width, scheme: colorScheme, closed, open: all };
}

(async () => {
  const browser = await chromium.launch();
  const out = { print: {} };
  const jobs = [];
  for (const slug of Object.keys(PLAN.pages)) for (const width of [320, 390, 1280]) for (const scheme of ['light', 'dark'])
    jobs.push([slug, width, scheme]);
  out.widths = [];
  const worker = async () => { for (let j; (j = jobs.shift());) out.widths.push(await look(browser, ...j)); };
  await Promise.all([worker(), worker(), worker()]);
  for (const slug of ['f9', 'hbb', 'rps27a']) {      // every fold closed on the screen
    const { ctx, page } = await open(browser, slug);
    await page.emulateMedia({ media: 'print' });
    out.print[slug] = { links: await count(page, LINKS), opener: await count(page, OPENER), taps: await count(page, BOX + ' .sci-tap'),
      headings: await count(page, HEAD), counts: await count(page, '#sci-lof-h') };
    if (PLAN.shots) await page.locator(BOX).screenshot({ path: path.join(PLAN.shots, slug + '-print.png') });
    await ctx.close();
  }
  {
    const { ctx, page } = await open(browser, 'f9', { javaScriptEnabled: false });
    await page.click(BOX + ' > summary');
    const n = { boxOpen: await count(page, LINKS), counts: await count(page, '#sci-lof-h') };
    await page.click(OPENER);
    n.openerOpen = await count(page, LINKS);
    for (const h of await page.locator(HEAD).all()) await h.click();
    n.all = await count(page, LINKS);
    out.noScript = n;
    await ctx.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e && e.stack || String(e)); process.exit(1); });
