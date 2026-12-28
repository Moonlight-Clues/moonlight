// Ticket POLISH1. The folded binding sites in Chromium, the whole network stubbed.
//   node tests/polish1/probe.js <plan.json>     (tests/test_zz_polish1.py writes the plan and reads the answer)
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const PLAN = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const PAGE = 'http://moonlight.test/protein/erbb2';
if (PLAN.shots) fs.mkdirSync(PLAN.shots, { recursive: true });

function answer(route) {
  const u = new URL(route.request().url());
  if (u.href === PAGE) return route.fulfill({ contentType: 'text/html; charset=utf-8', body: fs.readFileSync(PLAN.page) });
  if (u.host === 'moonlight.test' && PLAN.files[u.pathname])
    return route.fulfill({ contentType: 'text/javascript; charset=utf-8', body: fs.readFileSync(PLAN.files[u.pathname]) });
  if (u.host === 'alphafold.ebi.ac.uk' && u.pathname.endsWith('.cif'))
    return route.fulfill({ headers: { 'access-control-allow-origin': '*' }, body: fs.readFileSync(PLAN.cif) });
  return route.abort();
}

const VISIBLE = `window.vis = s => [...document.querySelectorAll(s)].filter(e => e.checkVisibility({ contentVisibilityAuto: true })
  && e.getBoundingClientRect().height > 0).length`;
const SITES = '#for-scientists .sci-site', FOLD = '#sci-show-shape';

async function open(browser, opts) {
  const ctx = await browser.newContext(Object.assign({ viewport: { width: 1280, height: 900 }, reducedMotion: 'reduce' }, opts));
  await ctx.route('**/*', answer);
  const page = await ctx.newPage(), errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  await page.goto(PAGE, { waitUntil: 'load' });
  await page.evaluate(VISIBLE);
  return { ctx, page, errors };
}
// A moment, so a fold just opened or a change to paper is laid out before anything is counted. (No animation frame:
// with scripts off its callback never runs.)
const settle = page => page.waitForTimeout(400);
const count = async (page, s) => { await settle(page); return page.evaluate(s => window.vis(s), s); };
const sizes = page => page.evaluate(() => ({
  scroll: document.documentElement.scrollWidth, client: document.documentElement.clientWidth,
  small: [...document.querySelectorAll('.sci-show, .sci summary')].map(e => e.getBoundingClientRect())
    .filter(r => r.height && (r.height < 43.5 || r.width < 43.5)).map(r => [r.width, r.height]),
}));

(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const out = {};
  {
    const { ctx, page, errors } = await open(browser);
    await page.click('#tab-science');
    const t = { errors, buttons: await page.locator('#sci-show-shape').count(), shownClosed: await count(page, SITES) };
    t.shownOpen = await count(page, SITES);
    await page.locator('#sci-show-shape').click();
    await page.waitForFunction(() => { const s = document.getElementById('shape-3d-stage');
      return s && s.getAttribute('data-atoms') && document.getElementById('shape-3d-view').open; }, null, { timeout: 30000 });
    const on = () => page.evaluate(() => document.getElementById('shape-3d-view').open ? [0] : []);
    t.gold = await page.getAttribute('#shape-3d-stage', 'data-atoms');
    t.caption = await page.textContent('#sci-show-shape');
    t.on = await on();
    t.text = await page.locator('#sci-show-shape').textContent();
    if (PLAN.shots) { await page.waitForTimeout(800); await page.screenshot({ path: path.join(PLAN.shots, 'site-25-on-the-shape.png') }); }
    await page.click('#shape-3d-close');
    await page.waitForFunction(() => !document.getElementById('shape-3d-view').open);
    // The dialog's close event, which clears the row, comes just after it shuts.
    await page.waitForFunction(() => !document.querySelector('.sci-on'), null, { timeout: 10000 }).catch(() => {});
    t.after = await on();
    t.focus = await page.evaluate(() => document.activeElement && document.activeElement.id === 'sci-show-shape' ? 0 : -1);
    out.tap = t;
    await ctx.close();
  }
  {
    const { ctx, page } = await open(browser);   // both folds closed on the screen
    await page.click('#tab-science');   // SCI3a: the tab is hidden on paper, so open it first
    await page.emulateMedia({ media: 'print' });
    out.print = { sites: await count(page, SITES), opener: 0, buttons: await count(page, '#sci-show-shape') };
    await ctx.close();
  }
  {
    const { ctx, page } = await open(browser, { javaScriptEnabled: false });
    await page.evaluate(VISIBLE);
    const closed = await count(page, SITES);
    out.noScript = { closed, open: await count(page, SITES) };
    await ctx.close();
  }
  out.widths = [];
  for (const width of [320, 390, 1280]) for (const colorScheme of ['light', 'dark']) {
    const { ctx, page } = await open(browser, { viewport: { width, height: 844 }, colorScheme });
    await page.click('#tab-science');
    const closed = await sizes(page);
    out.widths.push({ width, scheme: colorScheme, closed, open: await sizes(page) });
    await ctx.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e && e.stack || String(e)); process.exit(1); });
