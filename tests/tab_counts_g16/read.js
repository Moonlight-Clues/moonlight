/* Ticket G16. Read the tab numbers and the folded boxes' headings in a real browser (Chromium).

   node read.js <local address> <pages JSON>

   <pages JSON> is a list of {"key", "url", "width"}. Each address is opened with the script on,
   at that width, and once the page has drawn itself (the New clues number is written) this reads:
     counts   each tab's number, as shown ("(46)")
     boxes    every folded box of a tab panel that is not hidden: [id, its heading's words, open or shut]
     empty    which empty-list words show: Approved ("approved-empty") and New clues ("empty")
     main     how many cards each main list holds: approved-cards, new-cards
     fits     the tab row fits the screen: no tab is wider than the window, nothing scrolls sideways
   Nothing outside the local address is fetched. Prints one JSON object keyed by "key". */
"use strict";
const { chromium } = require("playwright");

const LOCAL = process.argv[2];
const PAGES = JSON.parse(process.argv[3]);

(async () => {
  const browser = await chromium.launch();
  const result = {};
  try {
    for (const one of PAGES) {
      const context = await browser.newContext({ viewport: { width: one.width, height: 900 } });
      await context.route("**/*", route => (route.request().url().startsWith(LOCAL + "/") ? route.continue() : route.abort()));
      const page = await context.newPage();
      const errors = [];
      page.on("pageerror", error => errors.push(String(error)));
      await page.goto(LOCAL + one.url, { waitUntil: "load" });
      await page.waitForFunction(() => {
        const found = document.getElementById("found");
        const count = document.querySelector("#tab-clues [data-part=count]");
        // Ticket D2-I: a server-drawn page now carries the clue number from the start, so the number no longer
        // says the script has finished. There, the drawn clues part is shown only once the browser is done.
        const drawn = document.getElementById("clues-drawn");
        const done = document.body.dataset.drawnId ? !!drawn && !drawn.hidden : true;
        return found && !found.hidden && count && count.textContent.trim() !== "" && done;
      }, null, { timeout: 120000 });
      await page.waitForTimeout(300);
      result[one.key] = await page.evaluate(() => {
        const words = el => (el ? el.textContent.replace(/\s+/g, " ").trim() : null);
        const counts = {};
        for (const name of ["approved", "trials", "clues"]) counts[name] = words(document.querySelector("#tab-" + name + " [data-part=count]"));
        const boxes = [...document.querySelectorAll("#panel-approved details.wider-box[id], #panel-trials details.wider-box[id], #panel-clues details.wider-box[id]")].filter(box => !box.hidden)
          .map(box => {
            const summary = box.querySelector("summary").cloneNode(true);
            for (const tap of summary.querySelectorAll("[data-part=tap]")) tap.remove();
            return [box.id, words(summary), box.open ? "open" : "shut"];
          });
        const shown = id => { const el = document.getElementById(id); return !!el && !el.hidden; };
        const tabs = [...document.querySelectorAll("#tabs .tab")];
        const width = document.documentElement.clientWidth;
        return {
          counts, boxes,
          empty: { approved: shown("approved-empty"), clues: shown("empty") },
          main: { approved: document.querySelectorAll("#approved-cards > .card").length,
                  clues: document.querySelectorAll("#new-cards > .card").length },
          fits: document.documentElement.scrollWidth <= width
            && tabs.every(tab => { const box = tab.getBoundingClientRect(); return box.left >= 0 && box.right <= width; }),
          openTab: (document.querySelector("#tabs .tab[aria-selected=true], #tabs .tab[aria-current=true]") || {}).id || null,
        };
      });
      result[one.key].errors = errors;
      await context.close();
    }
  } finally {
    await browser.close();
  }
  process.stdout.write(JSON.stringify(result));
})().catch(error => { console.error(error); process.exit(1); });
