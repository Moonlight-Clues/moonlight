/* Design review D-2. Makes the before/after mockups and their screenshots.
 *
 * It is not app code and has no tests. It opens the LIVE page
 * (https://moonlightclues.com/disease/<slug>), lets the live script draw it,
 * then saves two plain HTML files per disease:
 *
 *   <key>_before.html   the live page as it is, with every script removed
 *   <key>_after.html    the same page with the D-2 changes: POLISH_CSS below
 *                       and the small markup moves in polish()
 *
 * New clues are never written into a saved file: the New clues panel, the
 * print register and every template are removed before saving. The number on
 * the New clues tab is put back by a three-line script at the end of each
 * file (the "browser part"), as the live page's own script does.
 *
 *   node docs/disease_polish/build.js          (needs the live site)
 *   SITE=http://localhost:8080 node docs/disease_polish/build.js
 */
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const OUT = __dirname;
const SITE = process.env.SITE || "https://moonlightclues.com";
const PAGES = [
  { key: "fragile_x", slug: "fragile-x-syndrome", keep: 3 },
  { key: "pah", slug: "pulmonary-arterial-hypertension", keep: 3 },
  { key: "hpah", slug: "heritable-pulmonary-arterial-hypertension", keep: 3 },
  { key: "empty", slug: "pulmonary-arterial-hypertension-associated-with-schistosomiasis", keep: 3 },
];

const MOCK_CSS = `
/* ---- mockup-only marks. Not part of the page. ---- */
.mock-note{background:#FFF7E2;border-bottom:2px dashed #C98A1B;color:#3D2E0B;font:400 12px/1.5 system-ui,sans-serif;padding:8px 16px;word-break:break-word}
.mock-cut{border:1.5px dashed #C98A1B;background:#FFF7E2;color:#3D2E0B;border-radius:9px;font-size:12px;padding:8px 12px;margin:12px 0}
.unsigned{text-decoration:underline dotted #C98A1B 2px;text-underline-offset:3px}
`;

/* Everything D-2 proposes that is CSS. Tier 1 first, then Tier 2. */
const POLISH_CSS = `
/* ================= D-2 polish. Tier 1: CSS only ================= */
/* 1c. The digit 1. tabular-nums swaps in Space Grotesk's wide "1" with a foot,
   and the tight letter-spacing (-.03em) then pushes it into its neighbour. */
.tile .num{font-variant-numeric:normal;letter-spacing:0}
/* 1d. The teal edge was a :hover style. A phone keeps :hover on the last thing
   tapped, so one tile stayed teal. Hover only where there is a real pointer. */
a.tile:hover{border-color:var(--line)}
@media(hover:hover){a.tile:hover{border-color:var(--teal)}}
a.tile:active{background:var(--mist)}
/* 1f. One grey note per card: notes that follow each other join into one box,
   and the "no path" line becomes plain small text. */
.proof-note:not([hidden])+.proof-note:not([hidden]){margin-top:-1px;border-top-left-radius:0;border-top-right-radius:0}
.proof-note:not([hidden]):has(+.proof-note:not([hidden])){border-bottom-left-radius:0;border-bottom-right-radius:0}
.machine-note.no-path{background:none;padding:0;margin:14px 0 0;border-radius:0;font-size:12px;line-height:1.5;color:var(--muted)}
/* 1g. Protein rows: the full name always sits on its own line. */
.pname .full{flex-basis:100%;margin-left:20px}
.prow .protein-evidence{margin:4px 0 0 20px}
/* 1.7. One tile style. The left-out numbers were a second style (26 px, centred, another face). */
.count{text-align:left;padding:10px 12px}
.count strong{font-family:"Space Grotesk",system-ui,sans-serif;font-size:24px;font-weight:700;line-height:1.1;font-variant-numeric:normal}
.count span{font-size:12px;line-height:1.35;margin-top:0}

/* ================= Tier 2: layout ================= */
/* 2a. The tab bar. Facts on the left, ideas on the right behind a thin line.
   No dashes. The New clues tab carries a small star and turns navy, not teal. */
.tab.clue{border:0;position:relative;margin-left:9px}
.tab.clue::before{content:"";position:absolute;left:-7px;top:7px;bottom:7px;width:1px;background:var(--line)}
.tab .star{width:13px;height:13px;flex:none;fill:var(--gold);stroke:var(--navy);stroke-width:1.3;stroke-linejoin:round}
.tab.clue[aria-selected="true"],.tab.clue.on{background:var(--navy);color:#fff}
.tab.clue[aria-selected="true"] .star,.tab.clue.on .star{stroke:var(--gold)}
.tab-name{display:inline-flex;align-items:center;gap:5px}
.toc a.clue::before{content:none}
.toc a.clue .star{width:11px;height:11px;margin-right:7px;fill:var(--gold);stroke:var(--navy);stroke-width:1.3;stroke-linejoin:round}
@media(max-width:540px){
  /* The number goes under the name on every tab, so no tab ever wraps by itself. */
  a.tab{flex-direction:column;gap:1px;min-height:52px;padding:7px 2px}
  .tab-count{font-size:12px}
}
/* 2k. Order and rhythm. One step of 16 between blocks, 40 between sections. */
#found>p.muted{margin:0 0 12px;font-size:14px;line-height:1.5}
.about{margin:0}
.tiles{margin:16px 0 0}
.tabs{margin:16px 0 0}
.section{margin-top:40px}
.how{margin:40px 0 0}
.about-foot{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
.about-foot .about-more{margin:0;min-height:44px}
.about-foot .about-source{margin:0}
.page-actions{align-items:stretch}
.page-actions .ghost-btn{display:inline-flex;align-items:center;min-height:44px;box-sizing:border-box}
.page-actions .print-line{margin:0;display:flex}
.page-actions .print-line .ghost-btn{flex:1;justify-content:flex-start}
@media(max-width:540px){
  /* The last crumb repeats the heading right under it. Screen readers still get it. */
  .crumbs li:last-child{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);margin:0}
  .crumbs li:nth-last-child(2) .sep{display:none}
  .about{--about-lines:3}
  .about.described:not(.open) .also-called{display:none}
  h1{margin:6px 0 8px}
}
/* 2g. Proteins on a wide screen: name on the left, "Linked by" on the right, in two fixed columns. */
@media(min-width:760px){
  .prow{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,6fr);gap:4px 24px;align-items:start}
  .prow .protein-evidence{margin:1px 0 0}
}
/* 2h. The safety line stays pinned and stays whole. On the narrowest phones it
   was three lines (67 px); without the icon it is two again. */
@media(max-width:540px){.safety-inner{padding:8px 0}}
@media(max-width:374px){.safety svg{display:none}}
/* 3i. The record count moves from the name's corner to the card's foot. */
.card-foot .reports{font-size:12px;white-space:normal;text-align:left}
/* 44 px targets that were smaller */
.order-switch button{min-height:44px}
.card-help a{display:inline-flex;align-items:center;min-height:44px}
.card-help{margin-top:0}
`;

const STAR = '<svg class="star" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.2 9.9 6.1 14.8 8 9.9 9.9 8 14.8 6.1 9.9 1.2 8 6.1 6.1z"></path></svg>';

/* Runs in the page. Removes what must never be saved, cuts long lists, returns facts. */
function strip(keep) {
  const cluePanel = document.querySelector("#panel-clues");
  const clueNames = [...cluePanel.querySelectorAll('[data-slot="medicine-name"]')].map(e => e.textContent.trim());
  const clueCount = document.querySelector("#tab-clues .tab-count").textContent;
  cluePanel.innerHTML = "";
  document.querySelector("#tab-clues .tab-count").textContent = "";
  document.querySelectorAll("script,template,noscript,#register,[data-part='quiet'],link[rel=preload],link[rel=canonical]").forEach(e => e.remove());
  const cut = (holder, n) => {
    const cards = [...holder.children].filter(c => c.matches(".card"));
    if (cards.length <= n) return;
    cards.slice(n).forEach(c => c.remove());
    const note = document.createElement("p");
    note.className = "mock-cut";
    note.textContent = `Mockup note: ${cards.length - n} more cards are cut here to keep the picture short. The live page shows all ${cards.length}.`;
    holder.append(note);
  };
  document.querySelectorAll(".cards").forEach(h => cut(h, h.id === "approved-cards" ? keep : 2));
  document.querySelectorAll(".show-all").forEach(b => b.remove());
  return { clueNames, clueCount };
}

/* Runs in the page. The D-2 markup changes. */
function polish(STAR) {
  const q = s => document.querySelector(s);
  const found = q("#found");
  const unsigned = (el, words) => { el.textContent = ""; const s = document.createElement("span"); s.className = "unsigned"; s.textContent = words; el.append(s); };

  /* 2k. Order: name, the line under the name, description, tiles, tabs. */
  const line = [...found.children].find(e => e.matches("p.muted"));
  q("h1").after(line);
  const about = q("#about");
  line.after(about);
  const unlisted = q(".unlisted");
  if (unlisted) about.after(unlisted);
  const foot = document.createElement("div");
  foot.className = "about-foot";
  const more = q("#about-more"), source = q(".about-source");
  if (more && source) { more.before(foot); foot.append(more, source); }
  (unlisted || about).after(q("#tiles"));
  /* 2j. Print goes to the foot of the page, beside New search. */
  q(".page-actions").prepend(q(".print-line"));
  /* How we know goes after the proteins, above the left-out numbers. */
  q('[data-slot="left-out"]').before(q("#how-we-know"));

  /* 2a. Tabs: a name part, a number part, and the star on New clues. */
  document.querySelectorAll(".tab").forEach(tab => {
    const name = document.createElement("span");
    name.className = "tab-name";
    name.textContent = tab.firstChild.textContent.trim();
    tab.firstChild.remove();
    tab.prepend(name, " ");
    if (tab.matches(".clue")) name.insertAdjacentHTML("afterbegin", STAR);
  });
  const toc = q(".toc a.clue");
  if (toc) toc.insertAdjacentHTML("afterbegin", STAR);

  /* 3b. The count rule: the Approved tab counts the main list, as tile 1 does. */
  const main = q("#approved-cards").dataset.total;
  q("#tab-approved .tab-count").textContent = `(${main})`;

  /* 3e. "Forms: X" is not drawn when X is the name itself. */
  document.querySelectorAll(".card").forEach(card => {
    const name = card.querySelector('[data-slot="medicine-name"]'), forms = card.querySelector('[data-slot="forms"]');
    if (name && forms && forms.textContent.replace(/^Forms:\s*/, "").trim().toLowerCase() === name.textContent.trim().toLowerCase()) forms.remove();
    /* 3i. W214: the record count, in the card's foot. */
    const reports = card.querySelector('[data-slot="reports"]'), cardFoot = card.querySelector(".card-foot");
    if (reports && cardFoot) {
      const n = parseInt(reports.textContent, 10);
      unsigned(reports, n === 1 ? "1 record in the database" : `${reports.textContent.trim().split(" ")[0]} records in the database`);
      cardFoot.append(reports);
    }
  });

  /* 3. W210, W211: one medicine is "medicine". */
  document.querySelectorAll(".tile").forEach(tile => {
    const lab = tile.querySelector(".lab");
    if (tile.querySelector(".num").textContent.trim() === "1" && /^medicines /.test(lab.textContent)) unsigned(lab, lab.textContent.replace(/^medicines /, "medicine "));
  });
  /* 3i. W212, W213. */
  unsigned(q("#left-out-title"), "Medicines left out of this page");
  unsigned(q("#count-unclear-link").nextElementSibling, "No test in people yet for this disease");
}

function tidy(html, clueCount, note) {
  html = html.replace(/url\(\/fonts\//g, "url(../../web/fonts/");
  html = html.replace("</style>", MOCK_CSS + "</style>");
  html = html.replace(/<body([^>]*)>/, `<body$1>\n<div class="mock-note">${note}</div>`);
  const browser = `<script>/* The browser part. The live page's script writes this number after it has fetched New clues. It is not in what the server sends. */\ndocument.querySelector("#tab-clues .tab-count").textContent = ${JSON.stringify(clueCount)};</script>`;
  return html.replace("</body>", browser + "\n</body>");
}

(async () => {
  const proxy = process.env.HTTPS_PROXY && !/localhost|127\.0\.0\.1/.test(SITE) ? { server: process.env.HTTPS_PROXY } : undefined;
  const browser = await chromium.launch({ proxy });
  const facts = {};
  for (const one of PAGES) {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const page = await ctx.newPage();
    await page.goto(`${SITE}/disease/${one.slug}`, { waitUntil: "networkidle", timeout: 120000 });
    await page.waitForFunction(() => document.querySelector("#tab-clues .tab-count").textContent.trim() !== "", null, { timeout: 60000 });
    await page.evaluate(() => { const c = document.querySelector("#approved-cards"); c.dataset.total = c.querySelectorAll(":scope>.card").length; });
    const before = await page.evaluate(strip, one.keep);
    const label = `<b>/disease/${one.slug}</b>, read from the live site on ${new Date().toISOString().slice(0, 10)}. Review D-2, not live.`;
    let html = await page.content();
    fs.writeFileSync(path.join(OUT, `${one.key}_before.html`), tidy(html, before.clueCount, `BEFORE: the live page as it is. ${label}`));
    await page.addStyleTag({ content: POLISH_CSS });
    await page.evaluate(polish, STAR);
    html = await page.content();
    fs.writeFileSync(path.join(OUT, `${one.key}_after.html`), tidy(html, before.clueCount,
      `AFTER: Tier 1 and Tier 2, drawn with the recommended answers to questions 1, 2, 3 and 6. Words with a dotted amber line under them are new and unsigned (W210 to W214). Questions 4 and 5 are not drawn. ${label}`));
    /* No clue in either file. A name may stay only if a fact card on the page carries it too. */
    for (const kind of ["before", "after"]) {
      const saved = fs.readFileSync(path.join(OUT, `${one.key}_${kind}.html`), "utf8");
      const factNames = new Set([...saved.matchAll(/data-slot="medicine-name"[^>]*>([^<]+)</g)].map(m => m[1].trim()));
      const leaked = before.clueNames.filter(n => !factNames.has(n) && saved.includes(n));
      if (leaked.length) throw new Error(`${one.key}_${kind}: clue names in the saved file: ${leaked.join(", ")}`);
    }
    await ctx.close();

    facts[one.key] = { slug: one.slug };
    for (const kind of ["before", "after"]) for (const width of [360, 390, 1280]) {
      const shot = await browser.newContext({ viewport: { width, height: width === 390 ? 844 : width === 360 ? 780 : 800 }, deviceScaleFactor: 1 });
      const p = await shot.newPage();
      await p.goto("file://" + path.join(OUT, `${one.key}_${kind}.html`));
      await p.evaluate(() => document.fonts.ready);
      if (width !== 360) await p.screenshot({ path: path.join(OUT, `${one.key}_${kind}_${width}.png`), fullPage: true });
      /* Measures and the first screen are taken without the mockup note, as a visitor sees the page. */
      await p.addStyleTag({ content: ".mock-note{display:none}" });
      if (width !== 1280) await p.screenshot({ path: path.join(OUT, `${one.key}_${kind}_${width}_first.png`) });
      facts[one.key][`${kind}_${width}`] = await p.evaluate(() => {
        const top = s => { const e = document.querySelector(s); return e && e.getClientRects().length ? Math.round(e.getBoundingClientRect().top + scrollY) : null; };
        const card = [...document.querySelectorAll(".card, #approved-empty")].find(c => c.getClientRects().length);
        const small = [...document.querySelectorAll("a[href],button,summary,select")].filter(e => e.getClientRects().length && !e.closest(".site-footer"))
          .map(e => ({ t: e.textContent.trim().slice(0, 30), h: Math.round(e.getBoundingClientRect().height) })).filter(x => x.h < 44);
        return { safety_height: document.querySelector(".safety").offsetHeight, h1: top("h1"), tiles: top("#tiles"), tabs: top("#tabs"), tab_height: document.querySelector(".tab").offsetHeight,
          first_card_or_empty_words: card ? Math.round(card.getBoundingClientRect().top + scrollY) : null, page_height: document.documentElement.scrollHeight,
          page_width: document.documentElement.scrollWidth, tabs_text: [...document.querySelectorAll(".tab")].map(t => t.textContent.replace(/\s+/g, " ").trim()),
          tiles_text: [...document.querySelectorAll(".tile")].map(t => t.querySelector(".num").textContent + " " + t.querySelector(".lab").textContent),
          under_44: [...new Set(small.map(x => `${x.t} (${x.h})`))] };
      });
      await shot.close();
    }
  }
  fs.writeFileSync(path.join(OUT, "facts.json"), JSON.stringify(facts, null, 1) + "\n");
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
