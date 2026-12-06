"use strict";
// Ticket SRCH1. Opens saved pages in a real browser and uses the header's search icon like a visitor: by tap and
// by keyboard. No network: every request but the saved page, the site's fonts and /search is refused; /search is
// answered with a one-line page so the address the form went to can be read.
// Prints one JSON object: page -> width -> mode -> facts. With "shots" (a folder) in the config it also saves
// screenshots: <page>-<width>-<mode>-closed.png and -open.png (and home-<width>-<mode>.png for the home page).
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");
const FONTS = path.join(__dirname, "..", "..", "web", "fonts");
const SITE = "http://moonlight.test";
const cfg = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));

const state = () => {
  const box = el => { if (!el) return null; const r = el.getBoundingClientRect();
    return { width: Math.round(r.width), height: Math.round(r.height), left: Math.round(r.left), right: Math.round(r.right) }; };
  const icon = document.querySelector(".site-header .search-btn");
  const form = document.querySelector(".site-header form");
  const input = form && form.querySelector("input");
  const button = form && form.querySelector("button");
  const shown = form && !form.hidden && form.getBoundingClientRect().height > 0;
  return {
    expanded: icon && icon.getAttribute("aria-expanded"),
    shown: !!shown,
    closed: !shown,
    focusInInput: !!input && document.activeElement === input,
    focusOnIcon: !!icon && document.activeElement === icon,
    label: input && input.getAttribute("aria-label"),
    placeholder: input && input.getAttribute("placeholder"),
    input: box(input), button: box(button),
    fits: document.documentElement.scrollWidth <= window.innerWidth + 1,
    sameUrl: location.pathname !== "/search",
  };
};

(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const [name, file] of Object.entries(cfg.pages)) {
    out[name] = {};
    for (const width of cfg.widths) {
      out[name][width] = {};
      for (const mode of ["light", "dark"]) {
        const context = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: mode });
        const seen = [];
        await context.route("**/*", route => {
          const u = new URL(route.request().url());
          if (u.origin === SITE && u.pathname === "/") return route.fulfill({ contentType: "text/html; charset=utf-8",
            body: fs.readFileSync(file, "utf-8") });
          if (u.origin === SITE && u.pathname === "/search") { seen.push(u.pathname + u.search);
            return route.fulfill({ contentType: "text/html; charset=utf-8", body: "<!doctype html><title>search</title>" }); }
          const font = u.origin === SITE && /^\/fonts\/[a-z0-9-]+\.woff2$/.test(u.pathname) ? path.join(FONTS, u.pathname.slice(7)) : null;
          if (font && fs.existsSync(font)) return route.fulfill({ contentType: "font/woff2", body: fs.readFileSync(font) });
          return route.abort();
        });
        const page = await context.newPage();
        const fresh = async () => { await page.goto(SITE + "/", { waitUntil: "load" }); await page.evaluate(() => document.fonts.ready); };
        const r = {};
        await fresh();
        const iconBox = await page.evaluate(() => { const i = document.querySelector(".site-header .search-btn");
          if (!i) return null; const b = i.getBoundingClientRect(); return { width: Math.round(b.width), height: Math.round(b.height) }; });
        r.icon = iconBox;
        const shot = async tag => { if (cfg.shots) await page.screenshot({ path: path.join(cfg.shots, `${name}-${width}-${mode}${tag}.png`) }); };
        if (!iconBox) { await shot(""); out[name][width][mode] = r; await context.close(); continue; }
        r.closedNoForm = await page.evaluate(() => document.querySelectorAll(".site-header form").length === 0);
        r.roleAfterLoad = await page.evaluate(() => document.querySelector(".site-header .search-btn").getAttribute("role"));
        r.expandedBefore = await page.evaluate(() => document.querySelector(".site-header .search-btn").getAttribute("aria-expanded"));
        await shot("-closed");
        // open by a tap; read the state; close with Escape
        await page.click(".site-header .search-btn");
        r.opened = await page.evaluate(state);
        await shot("-open");
        await page.keyboard.press("Escape");
        r.escape = await page.evaluate(state);
        // open again by keyboard (focus the icon, press Enter), then close by tapping the icon again
        await page.focus(".site-header .search-btn");
        await page.keyboard.press("Enter");
        const byKey = await page.evaluate(state);
        r.opened.byEnterKey = byKey.shown && byKey.focusInInput;
        await page.click(".site-header .search-btn");
        r.tapAgain = await page.evaluate(state);
        // Space opens it too (the icon says it is a button)
        await page.focus(".site-header .search-btn");
        await page.keyboard.press("Space");
        r.opened.bySpaceKey = (await page.evaluate(state)).shown;
        // Enter in the box goes to /search?q=
        await page.keyboard.type("insulin");
        await Promise.all([page.waitForURL(/\/search\?/), page.keyboard.press("Enter")]);
        r.enter = { url: seen[seen.length - 1] };
        // the Search button goes there too
        await fresh();
        await page.click(".site-header .search-btn");
        await page.keyboard.type("insulin");
        await Promise.all([page.waitForURL(/\/search\?/), page.click(".site-header form button")]);
        r.button = { url: seen[seen.length - 1] };
        // nothing typed: the form still goes to /search?q= (the server answers with its 302)
        await fresh();
        await page.click(".site-header .search-btn");
        await Promise.all([page.waitForURL(/\/search\?/), page.keyboard.press("Enter")]);
        r.empty = { url: seen[seen.length - 1] };
        // printing: the icon and the box are hidden
        await fresh();
        await page.click(".site-header .search-btn");
        await page.emulateMedia({ media: "print" });
        r.printHidden = await page.evaluate(() => {
          const gone = e => !e || getComputedStyle(e).display === "none" || e.getBoundingClientRect().height === 0;
          return gone(document.querySelector(".site-header form")) && gone(document.querySelector(".site-header .search-btn")); });
        await context.close();
        out[name][width][mode] = r;
      }
    }
  }
  await browser.close();
  process.stdout.write(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
