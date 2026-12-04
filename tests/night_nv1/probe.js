"use strict";
// Ticket NV1. Opens saved pages in a real browser and reports what it sees. No network.
const fs = require("fs");
const { chromium } = require("playwright");
const SITE = "http://moonlight.test";
const cfg = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const MEASURE = fs.readFileSync(cfg.measure, "utf-8");
const measureAll = new Function("return " + MEASURE)();
const ANSWER = fs.readFileSync(cfg.answer, "utf-8");

async function open(browser, opts, scenario) {
  const context = await browser.newContext({
    viewport: { width: opts.width || 390, height: 844 }, isMobile: true, hasTouch: true,
    colorScheme: opts.phone || "light", javaScriptEnabled: opts.js !== false });
  if (opts.saved) await context.addInitScript(v => { try { localStorage.setItem("moonlight-theme", v); } catch (e) {} }, opts.saved);
  if (opts.blocked) await context.addInitScript(() => {
    Object.defineProperty(window, "localStorage", { get() { throw new DOMException("blocked", "SecurityError"); } }); });
  if (opts.watch) await context.addInitScript(() => {
    window.__seen = {};
    const note = what => { if (!window.__seen[what] && document.body) window.__seen[what] = getComputedStyle(document.body).backgroundColor; };
    new MutationObserver(() => note("bodyInserted")).observe(document, { childList: true, subtree: true });
    new PerformanceObserver(() => note("firstPaint")).observe({ type: "paint", buffered: true });
  });
  await context.route("**/*", route => {
    const u = new URL(route.request().url());
    if (u.origin !== SITE) return route.abort();
    if (u.pathname === "/api/clues") return route.fulfill({ contentType: "application/json", body: ANSWER });
    const key = u.pathname + u.search;
    const file = cfg.pages[key] || cfg.pages[u.pathname];
    if (!file) return route.abort();
    return route.fulfill({ contentType: "text/html; charset=utf-8", body: fs.readFileSync(file, "utf-8") });
  });
  return context;
}
const mode = page => page.evaluate(() => ({
  attr: document.documentElement.getAttribute("data-mode"),
  bg: getComputedStyle(document.body).backgroundColor,
  stored: (() => { try { return localStorage.getItem("moonlight-theme"); } catch (e) { return "BLOCKED"; } })(),
  label: (document.querySelector(".theme-btn") || {}).ariaLabel || null,
  btn: (() => { const b = document.querySelector(".theme-btn"); if (!b) return null;
    const r = b.getBoundingClientRect(), s = getComputedStyle(b);
    return { w: r.width, h: r.height, shown: s.display !== "none" && r.width > 0 }; })() }));

(async () => {
  const browser = await chromium.launch();
  const out = {};
  const s = cfg.scenario;
  if (s === "contrast") {
    const context = await open(browser, { phone: "dark", width: 390 });
    const page = await context.newPage();
    const runs = [];
    for (const [name, key] of Object.entries(cfg.measure_pages)) {
      await page.goto(SITE + key); await page.waitForTimeout(300);
      if (name === "guide") { await page.waitForSelector("#guide", { state: "visible" });
        await page.evaluate(() => document.querySelectorAll("#guide details").forEach(d => { d.open = true; })); }
      if (name === "disease") {
        await page.waitForSelector("#found", { state: "visible" });
        const about = page.locator("#about-more"); if (await about.isVisible()) await about.click();
        for (const tab of ["approved", "trials", "clues"]) {
          await page.click("#tab-" + tab); await page.waitForSelector("#panel-" + tab, { state: "visible" });
          const toggle = page.locator("#recruiting-toggle");
          if (tab === "trials" && await toggle.isVisible() && (await toggle.getAttribute("aria-expanded")) !== "true") await toggle.click();
          await page.evaluate(tab => { const panel = document.getElementById("panel-" + tab);
            panel.querySelectorAll("details").forEach(d => { if (!d.hidden) d.open = true; });
            panel.querySelectorAll("button.show-all").forEach(b => { if (b.getClientRects().length) b.click(); });
            panel.querySelectorAll('[data-part="report-open"]').forEach(b => { if (b.getClientRects().length) b.click(); }); }, tab);
          await page.waitForTimeout(400);
          runs.push(...await page.evaluate(measureAll, "disease-" + tab));
        }
        continue;
      }
      await page.evaluate(() => document.querySelectorAll("details").forEach(d => { d.open = true; }));
      runs.push(...await page.evaluate(measureAll, name));
      out["mode_" + name] = (await mode(page)).bg;
    }
    out.runs = runs;
  }
  if (s === "print") {
    for (const [name, key] of Object.entries(cfg.measure_pages)) {
      const snap = async phone => {
        const context = await open(browser, { phone });
        const page = await context.newPage();
        await page.goto(SITE + key); await page.waitForTimeout(250);
        await page.emulateMedia({ media: "print", colorScheme: phone });
        const rows = await page.evaluate(() => [...document.querySelectorAll("body, body *")].filter(e => !e.closest(".theme-btn")).map(e => {
          const c = getComputedStyle(e); return [e.tagName + "." + e.className, c.color, c.backgroundColor, c.borderTopColor, c.display].join("|"); }));
        const bg = await page.evaluate(() => getComputedStyle(document.documentElement).colorScheme + "/" + getComputedStyle(document.body).backgroundColor);
        await context.close(); return { rows, bg };
      };
      const [l, d] = [await snap("light"), await snap("dark")];
      out[name] = { same: JSON.stringify(l.rows) === JSON.stringify(d.rows), diff: l.rows.map((r, i) => r === d.rows[i] ? null : [r, d.rows[i]]).filter(Boolean).slice(0, 5), n: l.rows.length, light: l.bg, dark: d.bg };
    }
  }
  if (s === "flash") {
    for (const [name, key] of Object.entries(cfg.measure_pages)) {
      const context = await open(browser, { phone: "light", saved: "dark", watch: true });
      const page = await context.newPage();
      await page.goto(SITE + key); await page.waitForTimeout(300);
      out[name] = await page.evaluate(() => window.__seen);
      await context.close();
    }
  }
  if (s === "keep") {
    for (const phone of ["light", "dark"]) {
      const context = await open(browser, { phone });
      const page = await context.newPage();
      const log = [];
      await page.goto(SITE + "/"); log.push(["start", await mode(page)]);
      await page.click(".theme-btn"); log.push(["tap1", await mode(page)]);
      await page.goto(SITE + "/corrections"); log.push(["corrections", await mode(page)]);
      await page.goto(SITE + "/diseases"); log.push(["diseases", await mode(page)]);
      await page.click(".theme-btn"); log.push(["tap2", await mode(page)]);
      await page.goto(SITE + "/diseases/t"); log.push(["letter", await mode(page)]);
      // the phone changes its own mode while nothing is saved: the page follows
      await page.emulateMedia({ colorScheme: phone === "light" ? "dark" : "light" }); await page.waitForTimeout(200);
      log.push(["phone changed", await mode(page)]);
      out[phone] = log; await context.close();
    }
  }
  if (s === "nojs") {
    for (const phone of ["light", "dark"]) {
      const context = await open(browser, { phone, js: false, saved: "dark" });
      const page = await context.newPage(); out[phone] = {};
      for (const [name, key] of Object.entries(cfg.measure_pages)) {
        if (name === "disease") continue;
        await page.goto(SITE + key); out[phone][name] = await mode(page);
      }
      await context.close();
    }
  }
  if (s === "blocked") {
    for (const phone of ["light", "dark"]) {
      const context = await open(browser, { phone, blocked: true });
      const page = await context.newPage(); const log = [];
      await page.goto(SITE + "/"); log.push(["start", await mode(page)]);
      await page.click(".theme-btn"); log.push(["tap", await mode(page)]);
      await page.goto(SITE + "/corrections"); log.push(["next page", await mode(page)]);
      out[phone] = log; await context.close();
    }
  }
  if (s === "size") {
    for (const width of [360, 390]) for (const phone of ["light", "dark"]) {
      const context = await open(browser, { phone, width });
      const page = await context.newPage();
      for (const [name, key] of Object.entries(cfg.measure_pages)) {
        await page.goto(SITE + key); await page.waitForTimeout(150);
        const m = await mode(page);
        out[`${name}@${width}/${phone}`] = { ...m.btn, over: await page.evaluate(() => document.documentElement.scrollWidth > innerWidth) };
      }
      await context.close();
    }
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
