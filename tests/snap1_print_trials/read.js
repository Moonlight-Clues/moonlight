/* Ticket SNAP1. Read the In trials tab and then the printed page (the register) in a real browser.

   node read.js <local address> <pages JSON>

   <pages JSON> is a list of {"key", "url", "night", "answer"?}. With "answer", /api/clues is answered with it. Each address is opened at 390 px. Once the page
   has drawn itself, this opens the In trials tab and reads what the SCREEN's cards show; then it
   presses "Print this page" (window.print does nothing here) and reads the REGISTER.
   Nothing outside the local address is fetched. Prints one JSON object keyed by "key". */
"use strict";
const { chromium } = require("playwright");

const LOCAL = process.argv[2];
const PAGES = JSON.parse(process.argv[3]);

function readScreen() {
  const words = el => (el ? el.textContent.replace(/\s+/g, " ").trim() : "");
  const shown = el => !!el && !el.hidden && !el.closest("[hidden]");
  const card = el => ({
    name: words(el.querySelector("h3")),
    rows: [...el.querySelectorAll(".study-row")].map(row => ({
      nct: words(row.querySelector(".nct")), phase: words(row.querySelector(".phase-t")),
      line: words(row.querySelector(".sr2")), url: row.getAttribute("href") || ""})),
    all: el.querySelector(".all-studies") ? {words: words(el.querySelector(".all-studies")),
                                             url: el.querySelector(".all-studies").getAttribute("href")} : null,
    source: el.querySelector('[data-slot="source"]') ? el.querySelector('[data-slot="source"]').getAttribute("href") : null,
    noStudy: shown(el.querySelector('[data-part="no-study"]')) ? words(el.querySelector('[data-part="no-study"]')) : null,
    onlyLine: words(el.querySelector('[data-slot="ctgov-only-line"]')),
    phase: shown(el.querySelector('[data-slot="phase"]')) ? words(el.querySelector('[data-slot="phase"]')) : null,  // ticket SNAP2
  });
  const box = id => {
    const el = document.getElementById(id);
    if (el.hidden) return null;
    const summary = el.querySelector("summary").cloneNode(true);
    for (const tap of summary.querySelectorAll('[data-part="tap"]')) tap.remove();
    return {id, title: words(summary), cards: [...el.querySelectorAll(".cards > .card")].map(card)};
  };
  return {
    main: [...document.querySelectorAll("#studied-cards > .card")].map(card),
    boxes: ["more-trials-box", "new-trials-box", "ctgov-only-box"].map(box).filter(Boolean),
    recruitingShown: !document.getElementById("recruiting-panel").hidden,
    recruitingHeading: words(document.getElementById("recruiting-heading")),
    recruitingCaution: words(document.getElementById("recruiting-caution")),
    checked: shown(document.getElementById("trials-checked-line")) ? words(document.getElementById("trials-checked-line")) : null,
    finished: shown(document.getElementById("finished-note")) ? words(document.getElementById("finished-note")) : null,
    studiedNote: words(document.getElementById("studied-note")),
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
  const boxes = [];
  for (const title of reg("trials-boxes") ? reg("trials-boxes").querySelectorAll(":scope > h3") : []) {
    const part = {title: words(title), lines: [], rows: []};
    for (let el = title.nextElementSibling; el && el.tagName !== "H3"; el = el.nextElementSibling) {
      if (el.tagName === "TABLE") part.rows = bodies(el);
      else part.lines.push(words(el));
    }
    boxes.push(part);
  }
  const recruiting = reg("recruiting");
  const colour = el => { const style = getComputedStyle(el); return [style.color, style.backgroundColor]; };
  const register = document.getElementById("register");
  return {
    safety: words(reg("safety")), footerSafety: words(reg("footer-safety")),
    trials: words(reg("trials")),
    checked: shownWords("trials-checked"),
    finished: shownWords("trials-finished"),
    studiedNote: shownWords("trials-none"),
    recruitingShown: !!recruiting && !recruiting.hidden,
    recruitingHead: shownWords("recruiting-head"),
    recruitingFact: shownWords("recruiting-fact"),
    recruitingCaution: shownWords("recruiting-caution"),
    recruiting: !recruiting || recruiting.hidden ? [] : [...document.querySelectorAll("#register-recruiting > tbody")].map(body =>
      [...body.rows[0].cells].map(cell => [...cell.children].map(words))),
    count: shownWords("trials-count"),
    listHead: shownWords("trials-list-head"),
    main: bodies(document.getElementById("register-trials")),
    mainHead: [...document.querySelectorAll("#register-trials thead th")].map(words),
    boxes,
    headings: [...document.querySelectorAll("#register h2")].map(words),
    clueRows: document.querySelectorAll("#register-clues > tbody").length,
    clueHead: [...document.querySelectorAll("#register-clues thead th")].map(words),
    // Black on white: every element of the register that holds words.
    colours: [...new Set([register, ...register.querySelectorAll("*")].filter(el => el.getClientRects().length)
      .map(el => getComputedStyle(el).color))],
    background: getComputedStyle(register).backgroundColor,
    bodyBackground: getComputedStyle(document.body).backgroundColor,
    mode: document.documentElement.getAttribute("data-mode"),
  };
}

(async () => {
  const browser = await chromium.launch();
  const result = {};
  try {
    for (const one of PAGES) {
      const context = await browser.newContext({ viewport: { width: 390, height: 900 },
                                                 colorScheme: one.night ? "dark" : "light" });
      await context.route("**/*", route => {
        const url = route.request().url();
        if (one.answer && url.startsWith(LOCAL + "/api/clues?"))
          return route.fulfill({ contentType: "application/json", body: JSON.stringify(one.answer) });
        return url.startsWith(LOCAL + "/") ? route.continue() : route.abort();
      });
      const page = await context.newPage();
      const errors = [];
      page.on("pageerror", error => errors.push(String(error)));
      await page.addInitScript(() => { window.print = () => {}; });
      await page.goto(LOCAL + one.url, { waitUntil: "load" });
      await page.waitForFunction(() => {
        const found = document.getElementById("found");
        const count = document.querySelector("#tab-clues [data-part=count]");
        // As tests/tab_counts_g16/read.js: a server-drawn page is done once its clues part shows.
        const drawn = document.getElementById("clues-drawn");
        const done = document.body.dataset.drawnId ? !!drawn && !drawn.hidden : true;
        return found && !found.hidden && count && count.textContent.trim() !== "" && done;
      }, null, { timeout: 120000 });
      await page.waitForTimeout(300);
      await page.click("#tab-trials");
      const screen = await page.evaluate(readScreen);
      await page.click("#print-page, #print-page-top");  // R2-STYLE (MAIN 14): one Print button, under the summary
      await page.waitForTimeout(300);
      result[one.key] = { screen, register: await page.evaluate(readRegister), errors };
      await context.close();
    }
  } finally {
    await browser.close();
  }
  console.log(JSON.stringify(result));
})().catch(problem => { console.error(problem); process.exit(1); });
