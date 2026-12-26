"use strict";
// Ticket GUIDE1. Opens the saved /guide in a real browser: the two folds, the footer link, widths and taps. No network.
const fs = require("fs");
const { chromium } = require("playwright");
const PAGE = fs.readFileSync(process.argv[2], "utf-8");
const SITE = "http://moonlight.test";

(async () => {
  const browser = await chromium.launch();
  const out = { errors: [], sideways: {}, taps: [] };
  const open = async (path, options = {}) => {
    const context = await browser.newContext({ viewport: { width: 390, height: 844 }, ...options });
    await context.route("**/*", route => route.request().url().startsWith(SITE + "/guide")
      ? route.fulfill({ contentType: "text/html; charset=utf-8", body: PAGE }) : route.abort());
    const page = await context.newPage();
    page.on("pageerror", problem => out.errors.push(String(problem)));
    await page.goto(SITE + path);
    return page;
  };
  const state = page => page.evaluate(() => ({
    boxes: document.querySelector("#disease-page details").open,
    sources: document.querySelector("#sources details").open,
    top: Math.abs(document.getElementById("sources").getBoundingClientRect().top) < 120,
  }));
  const footer = 'footer a[href="/guide#sources"]';

  let page = await open("/guide");
  const { boxes, sources } = await state(page);
  out.plain = { boxes, sources };
  await page.click(footer);
  await page.waitForTimeout(600);  // the site scrolls smoothly
  out.footerTap = await state(page);
  await page.click("#sources summary");  // closed by hand, the address still ends in #sources
  await page.click(footer);
  await page.waitForTimeout(600);  // the site scrolls smoothly
  out.closedThenFooterTapAgain = await state(page);
  out.taps = await page.evaluate(() => [...document.querySelectorAll("a.gp-in")].map(a =>
    Math.round(a.getClientRects()[0].height * 10) / 10));
  await page.evaluate(() => document.querySelectorAll("details").forEach(d => { d.open = true; }));
  for (const width of [320, 390, 1280]) {
    await page.setViewportSize({ width, height: 844 });
    out.sideways[width] = await page.evaluate(() =>
      document.documentElement.scrollWidth > document.documentElement.clientWidth);
  }
  page = await open("/guide#sources");
  await page.waitForTimeout(600);  // the site scrolls smoothly
  out.fromAnotherPage = await state(page);
  page = await open("/guide#sources", { javaScriptEnabled: false });
  out.noScriptRows = await page.locator("#sources .gp-sources li").first().isVisible();
  console.log(JSON.stringify(out));
  await browser.close();
})().catch(problem => { console.error(problem); process.exit(1); });
