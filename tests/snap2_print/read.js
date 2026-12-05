/* Ticket SNAP2. Read the screen, then the printed page (the register), then lay it out as paper.

   node read.js <local address> <pages JSON> <pdf folder>

   <pages JSON> is a list of {"key", "url"}. Each address is opened at 390 px. Once the page has drawn
   itself this reads what the SCREEN shows (tab count, Approved order and year lines), presses
   "Print this page" (window.print does nothing here) and reads the REGISTER. Then it lays the page out
   for print at the width of an A4 sheet inside 10 mm margins (190 mm, 718 px) and measures it, and
   saves the same print as <pdf folder>/<key>.pdf for the test to read page by page.
   Nothing outside the local address is fetched. Prints one JSON object keyed by "key". */
"use strict";
const path = require("path");
const { chromium } = require("playwright");

const LOCAL = process.argv[2];
const PAGES = JSON.parse(process.argv[3]);
const PDFS = process.argv[4];
const SHEET = 718;  // 190 mm at 96 px per inch

function readScreen() {
  const words = el => (el ? el.textContent.replace(/\s+/g, " ").trim() : "");
  const shown = el => !!el && !el.hidden && !el.closest("[hidden]");
  return {
    cluesTab: words(document.querySelector("#tab-clues [data-part=count]")),
    approved: [...document.querySelectorAll("#approved-cards > .card")].map(el => ({
      name: words(el.querySelector('[data-slot="medicine-name"]')),
      year: shown(el.querySelector('[data-slot="first-year"]')) ? words(el.querySelector('[data-slot="first-year"]')) : null})),
    tabWords: words(document.querySelector("#approved-list .tab-words")),
    orderNote: shown(document.getElementById("order-note")) ? words(document.getElementById("order-note")) : null,
    countryLabel: words(document.querySelector('label[for="recruiting-country"]')),
    allCountries: (() => { const o = document.querySelector('#recruiting-country option[value=""]'); return o ? words(o) : null; })(),
  };
}

function readRegister() {
  const words = el => (el ? el.textContent.replace(/\s+/g, " ").trim() : "");
  const reg = name => document.querySelector('#register [data-reg="' + name + '"]');
  const shownWords = name => { const el = reg(name); return el && !el.hidden ? words(el) : null; };
  const bodies = table => !table || table.hidden ? [] : [...table.querySelectorAll(":scope > tbody")].map(body => {
    const rows = [...body.rows];
    return {cells: [...rows[0].cells].map(cell => [...cell.children].map(words)),
            notes: rows.slice(1).map(row => words(row.cells[0]))};
  });
  const boxes = [...reg("trials-boxes").querySelectorAll(":scope > table")].map(bodies);
  return {
    approvedTop: shownWords("approved-top"),
    approvedOrder: shownWords("approved-order"),
    approved: bodies(document.getElementById("register-approved")),
    recruitingCountry: shownWords("recruiting-country"),
    recruiting: [...document.querySelectorAll("#register-recruiting > tbody")].map(body =>
      [...body.rows[0].cells].map(cell => [...cell.children].map(words))),
    trials: bodies(document.getElementById("register-trials")),
    boxes,
    cluesCount: shownWords("clues-count"),
    clueNames: [...document.querySelectorAll("#register-clues > tbody")].map(body => words(body.rows[0].cells[0].firstElementChild)),
  };
}

/* Laid out for paper: how wide the sheet is, and every line that holds a link address. */
function measure() {
  const register = document.getElementById("register");
  const sheet = register.querySelector(".register-sheet");
  const right = Math.max(...[...register.querySelectorAll("*")].filter(el => el.getClientRects().length)
    .map(el => el.getBoundingClientRect().right));
  const links = [...register.querySelectorAll("div, p, td")]
    .filter(el => !el.children.length && /^https?:\/\//.test(el.textContent.trim()))
    .map(el => ({text: el.textContent.trim(), right: el.getBoundingClientRect().right,
                 scroll: el.scrollWidth, client: el.clientWidth}));
  return {page: document.documentElement.clientWidth, docWidth: document.documentElement.scrollWidth,
          sheet: sheet.getBoundingClientRect().width, right, links};
}

(async () => {
  const browser = await chromium.launch();
  const result = {};
  try {
    for (const one of PAGES) {
      const context = await browser.newContext({ viewport: { width: 390, height: 900 } });
      await context.route("**/*", route => route.request().url().startsWith(LOCAL + "/") ? route.continue() : route.abort());
      const page = await context.newPage();
      const errors = [];
      page.on("pageerror", error => errors.push(String(error)));
      await page.addInitScript(() => { window.print = () => {}; });
      await page.goto(LOCAL + one.url, { waitUntil: "load" });
      await page.waitForFunction(() => {
        const found = document.getElementById("found");
        const count = document.querySelector("#tab-clues [data-part=count]");
        const drawn = document.getElementById("clues-drawn");
        const done = document.body.dataset.drawnId ? !!drawn && !drawn.hidden : true;
        return found && !found.hidden && count && count.textContent.trim() !== "" && done;
      }, null, { timeout: 120000 });
      await page.waitForTimeout(300);
      const screen = await page.evaluate(readScreen);
      await page.click("#print-page");
      await page.waitForTimeout(300);
      const register = await page.evaluate(readRegister);
      await page.emulateMedia({ media: "print" });
      await page.setViewportSize({ width: SHEET, height: 1000 });
      await page.waitForTimeout(200);
      const paper = await page.evaluate(measure);
      await page.pdf({ path: path.join(PDFS, one.key + ".pdf"), format: "A4",
                       margin: { top: "10mm", bottom: "10mm", left: "10mm", right: "10mm" } });
      // Item 6: push "NEW CLUES" down the sheet a step at a time, so that on some print it falls at a page foot.
      const sweep = [];
      for (const lift of one.sweep ? [...Array(one.sweep).keys()].map(step => step * 60) : []) {
        await page.evaluate(height => {
          let spacer = document.getElementById("snap2-spacer");
          if (!spacer) {
            spacer = document.createElement("div");
            spacer.id = "snap2-spacer";
            const head = document.querySelector('#register [data-reg="clues-head"]');
            (head.closest(".register-clues-part") || head).before(spacer);
          }
          spacer.style.height = height + "px";
        }, lift);
        const file = path.join(PDFS, one.key + "-sweep-" + lift + ".pdf");
        await page.pdf({ path: file, format: "A4", margin: { top: "10mm", bottom: "10mm", left: "10mm", right: "10mm" } });
        sweep.push(file);
      }
      result[one.key] = { screen, register, paper, sweep, errors };
      await context.close();
    }
  } finally {
    await browser.close();
  }
  console.log(JSON.stringify(result));
})().catch(problem => { console.error(problem); process.exit(1); });
