/* Ticket P6. Today's disease page against the server-drawn one, in a real browser (Chromium).

   node compare.js <local address> <diseases JSON> [<folder for screenshots>]

   <diseases JSON> is a list of {"id", "slug", "name"}. For each disease and each of the two fact
   tabs (Approved, In trials) this opens:
     today   /?disease=<id>&tab=<tab>          with the script on (the page draws itself, as today)
     server  /disease/<slug>?tab=<tab>         with the script OFF (only what the server sent)
     hydrated /disease/<slug>?tab=<tab>        with the script on (the server page, then the browser)
   and reads, from the open tab's panel: the tab numbers, each card list's names in order, each folded
   box's open/shut state and tap words, the Recruiting now number and fact line, and the panel's words.

   Before the words are read, the parts only a script can draw are taken out of all three (Report rows,
   the order switch, "Show all" buttons) and every folded box is opened, so the words of every card are
   compared, open box or not. Prints one JSON object. Nothing outside the local address is fetched. */
"use strict";
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");

const LOCAL = process.argv[2];
const DISEASES = JSON.parse(process.argv[3]);
const SHOTS = process.argv[4] || "";
const TABS = ["approved", "trials"];

async function open(browser, url, { script, width, shot }) {
  const context = await browser.newContext({ viewport: { width, height: 900 }, javaScriptEnabled: script });
  await context.route("**/*", route => (route.request().url().startsWith(LOCAL + "/") ? route.continue() : route.abort()));
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", error => errors.push(String(error)));
  await page.goto(LOCAL + url, { waitUntil: "load" });
  if (script) {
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
  }
  if (shot) await page.screenshot({ path: shot, fullPage: true });
  return { context, page, errors };
}

/* Read the open tab, the same way on every page. */
async function read(page, tab) {
  const before = await page.evaluate(tab => {
    const words = el => (el ? el.textContent.replace(/\s+/g, " ").trim() : null);
    const panel = document.getElementById("panel-" + tab);
    const counts = {};
    for (const name of ["approved", "trials", "clues"]) counts[name] = words(document.querySelector("#tab-" + name + " [data-part=count]"));
    // Ticket R2-STYLE: a "Show {k} more" step (details.r2-more) is a step of its list, not a folded box.
    const boxes = [...panel.querySelectorAll("details:not(.r2-more)")].filter(box => !box.hidden)
      .map(box => [box.id, box.open ? "open" : "shut", words(box.querySelector("[data-part=tap]"))]);
    const recruiting = document.getElementById("recruiting-panel");
    const shownRecruiting = recruiting && !recruiting.hidden && getComputedStyle(recruiting).display !== "none";
    return {
      counts, boxes,
      panelShown: !panel.hidden,
      otherPanelShown: ["approved", "trials"].filter(name => name !== tab).map(name => !document.getElementById("panel-" + name).hidden),
      recruiting: shownRecruiting ? [words(document.getElementById("recruiting-number")), words(document.getElementById("recruiting-fact"))] : null,
      title: words(document.getElementById("disease-title")),
      release: words(document.getElementById("release-line")),
      trialsChecked: (el => (el && !el.hidden ? words(el) : null))(document.getElementById("trials-checked-line")),
      leftOut: [words(document.getElementById("count-not-approved")), words(document.getElementById("count-unclear-link"))],
    };
  }, tab);
  await page.evaluate(tab => {
    const panel = document.getElementById("panel-" + tab);
    for (const el of panel.querySelectorAll(".report-row, .order-switch, .show-all, .sr-only")) el.remove();
    // Ticket R2-STYLE: every "Show {k} more" step's rows join its list, as a tap on each step does.
    for (const step of [...panel.querySelectorAll("details.r2-more")]) {
      const list = document.getElementById(step.dataset.list), rows = step.querySelector(":scope > .r2-more-rows");
      if (list && rows) while (rows.firstElementChild) list.appendChild(rows.firstElementChild);
    }
    for (const step of [...panel.querySelectorAll("details.r2-more")]) if (step.isConnected) step.remove();
    for (const box of panel.querySelectorAll("details")) box.open = true;
    for (const card of panel.querySelectorAll(".card[hidden]")) card.hidden = false;
  }, tab);
  await page.waitForTimeout(100);
  const after = await page.evaluate(tab => {
    const panel = document.getElementById("panel-" + tab);
    for (const el of panel.querySelectorAll("[data-part=tap]")) el.remove();
    const names = {};
    for (const list of panel.querySelectorAll(".cards[id]"))
      names[list.id] = [...list.querySelectorAll(":scope > .card h3")].map(h => h.textContent.replace(/\s+/g, " ").trim());
    return { names, text: panel.innerText.replace(/\s+/g, " ").trim() };
  }, tab);
  return { ...before, ...after };
}

(async () => {
  const browser = await chromium.launch();
  const result = {};
  try {
    for (const disease of DISEASES) {
      result[disease.id] = {};
      for (const tab of TABS) {
        const one = {};
        for (const [kind, url, script] of [
          ["today", "/?disease=" + disease.id + "&tab=" + tab, true],
          ["server", "/disease/" + disease.slug + "?tab=" + tab, false],
          ["hydrated", "/disease/" + disease.slug + "?tab=" + tab, true],
        ]) {
          const opened = await open(browser, url, { script, width: 390 });
          one[kind] = await read(opened.page, tab);
          one[kind].errors = opened.errors;
          await opened.context.close();
          if (SHOTS && kind !== "hydrated") {
            for (const width of [390, 1280]) {
              const name = path.join(SHOTS, disease.slug + "_" + tab + "_" + kind + "_" + width + ".png");
              const again = await open(browser, url, { script, width, shot: name });
              await again.context.close();
            }
          }
        }
        result[disease.id][tab] = one;
      }
    }
  } finally {
    await browser.close();
  }
  process.stdout.write(JSON.stringify(result));
})().catch(error => { console.error(error); process.exit(1); });
