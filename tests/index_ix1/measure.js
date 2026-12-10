// Ticket IX1. DA2 Part 3 measures on the built index pages, in Chromium.
//
//   node tests/index_ix1/measure.js <base url> <plan.json>
//
// Scripts are OFF in every check except axe-core, which has to run inside the
// page. Nothing outside the test server is asked: any other address is refused.
// Prints one JSON object; test_disease_index_ix1_real.py reads it.
const { chromium } = require('playwright');
const fs = require('fs');

const BASE = process.argv[2];
const PLAN = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));

async function onlyOurs(context) {
  await context.route('**/*', route => (route.request().url().startsWith(BASE) ? route.continue() : route.abort()));
}

async function phone(browser, width, scripts) {
  const context = await browser.newContext({
    viewport: { width, height: 844 }, hasTouch: true, isMobile: true, javaScriptEnabled: scripts,
  });
  await onlyOurs(context);
  return context;
}

// Every tap target that can be seen: links, buttons, inputs.
const TARGETS = `(() => {
  const out = [];
  for (const el of document.querySelectorAll('a[href], button, input, select, summary')) {
    if (el.classList.contains('ix-skip')) continue;  // off screen until it has focus; measured on its own
    const r = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    if (r.width === 0 || r.height === 0 || style.visibility === 'hidden') continue;
    const inFooter = !!el.closest('footer');
    out.push({ x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height, inFooter,
               text: (el.textContent || el.getAttribute('aria-label') || el.name || '').trim().slice(0, 40) });
  }
  return out;
})()`;

async function settled(page) {
  let last = -1;
  for (let i = 0; i < 40; i++) {
    const now = await page.evaluate(() => scrollY);
    if (now === last) return;
    last = now;
    await page.waitForTimeout(100);
  }
}

function overlaps(list) {
  const found = [];
  const sorted = [...list].sort((a, b) => a.y - b.y);
  for (let i = 0; i < sorted.length; i++) {
    const a = sorted[i];
    for (let j = i + 1; j < sorted.length && sorted[j].y < a.y + a.h; j++) {
      const b = sorted[j];
      const w = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
      const h = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
      if (w > 0.5 && h > 0.5) found.push([a.text, b.text]);
    }
  }
  return found;
}

const LAYOUT = `(() => {
  const rows = [...document.querySelectorAll('.ix-list a')];
  const cut = rows.filter(a => a.scrollWidth > a.clientWidth + 1 || getComputedStyle(a).textOverflow === 'ellipsis'
                         || getComputedStyle(a).whiteSpace === 'nowrap').length;
  const heights = rows.map(a => a.getBoundingClientRect().height);
  return {
    sideways: document.documentElement.scrollWidth > innerWidth,
    rows: rows.length, cut,
    shortest: heights.length ? Math.min(...heights) : null,
    twoLinesOrMore: heights.filter(h => h > 60).length,
    names: rows.map(a => a.textContent.trim()),
  };
})()`;

(async () => {
  const browser = await chromium.launch();
  const out = { targets: {}, layout: {}, zoom: {}, browse: [], search: [], keyboard: {}, axe: {}, structure: {} };

  // ---- measures 4 and 7: tap targets, wrapping, sideways scroll, at 360 and 390 (scripts off)
  for (const width of [360, 390]) {
    const context = await phone(browser, width, false);
    const page = await context.newPage();
    for (const path of PLAN.pages) {
      await page.goto(BASE + path);
      const targets = await page.evaluate(TARGETS);
      const index = targets.filter(t => !t.inFooter);
      const small = t => t.w < 44 || t.h < 44;
      out.targets[`${path}@${width}`] = {
        count: index.length,
        smallest: index.length ? [Math.min(...index.map(t => t.w)), Math.min(...index.map(t => t.h))] : null,
        tooSmall: index.filter(small).map(t => `${t.text} ${t.w.toFixed(0)}x${t.h.toFixed(0)}`),
        footerTooSmall: targets.filter(t => t.inFooter && small(t)).map(t => `${t.text} ${t.w.toFixed(0)}x${t.h.toFixed(0)}`),
        overlaps: overlaps(index),
      };
      out.layout[`${path}@${width}`] = await page.evaluate(LAYOUT);
    }
    await context.close();
  }

  // ---- 200% zoom: a 390 px phone at 200% is a 195 px wide page
  {
    const context = await phone(browser, 195, false);
    const page = await context.newPage();
    for (const path of PLAN.zoomPages) {
      await page.goto(BASE + path);
      out.zoom[path] = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
    }
    await context.close();
  }

  // ---- measure 1 and 5: taps by browsing and by search, scripts off, real taps
  {
    const context = await phone(browser, 390, false);
    const page = await context.newPage();
    for (const sample of PLAN.browse) {
      let taps = 0;
      await page.goto(BASE + '/diseases');
      await Promise.all([page.waitForURL(BASE + sample.letterPath), page.tap(`#list a[href="${sample.letterPath}"]`)]);
      taps++;
      if (sample.jump) {
        await page.tap(`.ix-jump a[href="#${sample.jump}"]`);
        taps++;
        await settled(page);  // the page scrolls smoothly to the heading; a thumb waits for it too
      }
      await Promise.all([page.waitForURL(BASE + '/disease/' + sample.slug),
                         page.tap(`#list a[href="/disease/${sample.slug}"]`)]);
      taps++;
      out.browse.push({ slug: sample.slug, taps, landed: new URL(page.url()).pathname });
    }
    for (const query of PLAN.queries) {
      for (const start of ['/diseases', '/diseases/c', '/']) {
        let taps = 0;
        await page.goto(BASE + start);
        const box = start === '/' ? '#disease-search' : '#ix-q';
        await page.tap(box);
        taps++;
        await page.keyboard.type(query.q);
        await Promise.all([page.waitForURL(u => u.pathname === '/diseases/search'), page.keyboard.press('Enter')]);
        const shown = await page.evaluate(() => ({
          hits: [...document.querySelectorAll('a.ix-hit')].map(a => ({
            name: a.querySelector('span').textContent, also: (a.querySelector('.ix-also') || {}).textContent || null,
            href: a.getAttribute('href') })),
          none: !!document.querySelector('.ix-none'),
          back: !!document.querySelector('a[href="/diseases"]'),
          value: document.querySelector('#ix-q').value,
        }));
        let landed = null;
        if (shown.hits.length) {
          await Promise.all([page.waitForURL(BASE + shown.hits[0].href), page.tap(`a.ix-hit[href="${shown.hits[0].href}"]`)]);
          taps++;
          landed = new URL(page.url()).pathname;
        }
        out.search.push({ q: query.q, start, taps, landed, ...shown });
      }
    }
    await context.close();
  }

  // ---- measure 6: keyboard order, skip link, headings, labelled navs (scripts off)
  {
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, javaScriptEnabled: false });
    await onlyOurs(context);
    const page = await context.newPage();
    for (const path of PLAN.keyboardPages) {
      await page.goto(BASE + path);
      // Ticket CI2. Letter C (and other split letters) is a long page: the skip
      // link is at the top and #list is far down. Tab+Enter before #list exists
      // does nothing, so 12 Tabs never reach a name.
      await page.waitForSelector('#list, .ix-none');
      await page.keyboard.press('Tab');
      const first = await page.evaluate(() => {
        const el = document.activeElement;
        const r = el.getBoundingClientRect();
        return { cls: el.className, text: el.textContent.trim(), w: r.width, h: r.height, top: r.top };
      });
      await page.keyboard.press('Enter');
      let presses = 1;  // the Tab that reached the skip link (Enter is not a Tab)
      let reached = null;
      for (let i = 0; i < 12 && !reached; i++) {
        await page.keyboard.press('Tab');
        presses++;
        reached = await page.evaluate(() => {
          const el = document.activeElement;
          return el && el.closest('#list') && el.matches('a') ? el.textContent.trim() : null;
        });
      }
      // Without the skip link: Tab from the top until the first name or letter.
      await page.goto(BASE + path);
      await page.waitForSelector('#list, .ix-none');
      let without = 0;
      let got = null;
      for (let i = 0; i < 80 && !got; i++) {
        await page.keyboard.press('Tab');
        without++;
        got = await page.evaluate(() => {
          const el = document.activeElement;
          return el && el.closest('#list') && el.matches('a') && !el.classList.contains('ix-skip') ? el.textContent.trim() : null;
        });
      }
      const structure = await page.evaluate(() => {
        const links = [...document.querySelectorAll('.ix-list a')].map(a => a.textContent.trim());  // the names
        return {
          h1: document.querySelectorAll('h1').length,
          navs: [...document.querySelectorAll('nav')].map(n => n.getAttribute('aria-label')),
          unlabelledNavs: [...document.querySelectorAll('nav')].filter(n => !n.getAttribute('aria-label')).length,
          rowsReadTwice: links.length - new Set(links).size,
          label: (() => { const i = document.querySelector('#ix-q'); return i && i.labels.length ? i.labels[0].textContent : null; })(),
        };
      });
      out.keyboard[path] = { first, withSkip: presses, reached, withoutSkip: without, reachedWithout: got };
      out.structure[path] = structure;
    }
    await context.close();
  }

  // ---- measure 6: axe-core (scripts on: it runs inside the page)
  if (PLAN.axe) {
    const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
    await onlyOurs(context);
    const page = await context.newPage();
    for (const path of PLAN.axePages) {
      await page.goto(BASE + path);
      await page.addScriptTag({ path: PLAN.axe });
      const result = await page.evaluate(async () => {
        const r = await axe.run(document, { resultTypes: ['violations'] });
        return r.violations.map(v => ({ id: v.id, impact: v.impact, nodes: v.nodes.length }));
      });
      out.axe[path] = result;
    }
    await context.close();
  }

  await browser.close();
  console.log(JSON.stringify(out));
})().catch(problem => { console.error(problem); process.exit(1); });
