// Ticket DS1. Measures saved pages in Chromium. No network: every address is refused.
//   node tests/ds1/probe.js <plan.json>    plan: [{file, width, mode, shot?, large?}]   mode: "light" | "dark"
// Prints one JSON array, one entry per plan item. test_ds1_medicine_design.py reads it.
const { chromium } = require('playwright');
const fs = require('fs');

const PLAN = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));

const MEASURE = `(() => {
  const box = el => { if (!el) return null; const r = el.getBoundingClientRect();
    return { l: r.left, t: r.top, r: r.right, b: r.bottom, w: r.width, h: r.height }; };
  const css = (el, p) => el ? getComputedStyle(el)[p] : null;
  // The tap area: the element's own box joined with its ::after box, when the ::after is drawn.
  const hit = el => {
    if (!el) return null;
    const own = box(el), after = getComputedStyle(el, '::after');
    let h = own.h;
    if (after.content !== 'none' && after.position === 'absolute') h = Math.max(h, parseFloat(after.height) || 0);
    return { h, w: own.w, textSize: css(el, 'fontSize') };
  };
  const q = s => document.querySelector(s);
  const out = { overflow: document.documentElement.scrollWidth > innerWidth };
  // R2-MEDICINE: the drawing is its 88 px box (.mol-pic); the credit is its own line under the summary.
  const title = q('h1'), pic = q('.mol-pic'), credit = q('#drawing-credit, .mol-credit'), fig = q('figure.mol');
  out.title = box(title);
  out.drawing = box(pic);
  out.figure = fig ? { phone: fig.getAttribute('data-phone') } : null;
  if (credit) {
    const lh = parseFloat(css(credit, 'lineHeight')), fsz = parseFloat(css(credit, 'fontSize'));
    out.credit = { fontSize: fsz, lineHeight: lh / fsz, lines: Math.round(box(credit).h / lh), box: box(credit) };
  }
  out.results = box(q('#results'));
  out.found = box(q('#found'));
  const card = q('#panel-approved .card:not([hidden])');
  if (card && card.offsetParent) {
    const h3 = card.querySelector('h3'), foot = card.querySelector('.card-foot');
    out.card = { h3: css(h3, 'fontSize'), padTop: css(card, 'paddingTop'), padRight: css(card, 'paddingRight'),
                 padBottom: css(card, 'paddingBottom'), padLeft: css(card, 'paddingLeft'),
                 footMargin: css(foot, 'marginTop'), link: hit(h3.querySelector('a')) };
  }
  out.yearLink = hit(q('#first-year a'));
  const bw = q('#boxed-warning');
  if (bw) out.boxed = { sentence: css(bw.querySelector('.bw-sentence'), 'fontSize'), border: css(bw, 'borderTopWidth'),
                        bar: css(bw, 'borderLeftWidth'), barColor: css(bw, 'borderLeftColor') };
  const ww = q('.wrong-warning');
  out.warnVar = getComputedStyle(document.documentElement).getPropertyValue('--warn').trim();
  if (ww && ww.offsetParent) out.wrongWarning = { color: css(ww, 'color'), border: css(ww, 'borderTopColor') };
  const prot = q('.med-drawing.protein');
  if (prot) out.protein = { border: css(prot, 'borderTopWidth'), borderStyle: css(prot, 'borderTopStyle'),
    bg: css(prot, 'backgroundColor'), pad: [css(prot, 'paddingTop'), css(prot, 'paddingLeft')].join(' '),
    fontSize: css(prot, 'fontSize'), weight: css(prot, 'fontWeight'), color: css(prot, 'color'),
    muted: getComputedStyle(document.documentElement).getPropertyValue('--muted').trim() };
  const safety = q('[data-slot="safety-line"]');
  if (safety) {
    const land = safety.closest('main,header,footer,nav,aside,form[aria-label],section[aria-label],[role=main],[role=banner],[role=contentinfo],[role=navigation],[role=complementary],[role=region]');
    out.safety = { landmark: land ? land.tagName.toLowerCase() : null, position: css(safety.parentElement, 'position'),
                   top: box(safety).t, words: safety.textContent.trim() };
  }
  const chip = q('[data-slot="chips"] .chip'), input = q('#disease-search'), explore = q('.search-box .btn');
  if (chip) out.home = { chip: hit(chip), input: hit(input), explore: hit(explore), searchBox: box(q('.search-box')) };
  out.tabOpen = (q('a.tab.on') || {}).id || null;
  // DS1 item 4 (changed by MAIN 8): the left edge and width of the header's text column, the content and the footer's.
  const inner = el => { const cs = getComputedStyle(el), r = el.getBoundingClientRect();
    return [Math.round(r.left + parseFloat(cs.paddingLeft)), Math.round(r.width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight))]; };
  const col = q('main #found') || q('main .results');
  if (col) { const r = col.getBoundingClientRect();
    out.edges = { header: inner(q('.site-header .wrap')), content: [Math.round(r.left), Math.round(r.width)], footer: inner(q('.site-footer .wrap')) }; }
  return out;
})()`;

const LARGE = `(() => {
  const btn = document.querySelector('.mol-open');
  if (!btn || btn.hidden) return null;
  btn.click();
  const stage = document.querySelector('.mol-stage');
  const fills = [...stage.querySelectorAll('.mol-dots circle')].map(c => getComputedStyle(c).fill);
  const sw = [...document.querySelectorAll('.mol-key .mol-sw')].map(s => getComputedStyle(s).backgroundColor);
  const onDot = [], offDot = [];
  for (const t of stage.querySelectorAll('.mol-letters text')) (t.classList.contains('off') ? offDot : onDot).push(getComputedStyle(t).fill);
  const out = { fills, swatches: sw, onDot, offDot, bg: getComputedStyle(document.querySelector('dialog.mol-large')).backgroundColor };
  document.querySelector('.mol-close').click();
  return out;
})()`;

(async () => {
  const browser = await chromium.launch();
  const results = [];
  for (const item of PLAN) {
    const context = await browser.newContext({ viewport: { width: item.width, height: 900 }, colorScheme: item.mode,
      deviceScaleFactor: item.shot ? 2 : 1 });
    await context.route('**/*', route => route.abort());
    const page = await context.newPage();
    await page.setContent(fs.readFileSync(item.file, 'utf8'), { waitUntil: 'domcontentloaded' });
    const m = await page.evaluate(MEASURE);
    if (item.large) m.large = await page.evaluate(LARGE);
    if (item.shot) await page.screenshot({ path: item.shot, fullPage: false });
    results.push({ ...item, ...m });
    await context.close();
  }
  await browser.close();
  console.log(JSON.stringify(results));
})();
