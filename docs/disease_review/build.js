/* Design review D-1. Makes the four static mockups and their screenshots.
 *
 * It is not app code. It opens the live page on a local server
 * (uvicorn moonlight.api:app --port 8080), lets the live script draw the real
 * cards, then rearranges that page into the new layout, removes every script
 * and saves plain HTML. So the cards, tabs, folded boxes, words, CSS and font
 * are the live ones. The new parts are styled by NEW_CSS below.
 *
 *   node docs/disease_review/build.js
 *
 * New clues are never written into the saved HTML: the New clues panel is
 * emptied before saving, as the server will never draw it.
 */
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const OUT = __dirname;
const SITE = process.env.SITE || "http://localhost:8080";
const RELEASE = "26.09";
const READ = "3 Dec 2026";          // the day these mockups read the data
const HOST = "https://www.moonlightclues.com";

/* The protein lists were read on 3 Dec 2026 from Open Targets 26.09
   (associatedTargets, the same question fetch.py asks). Order: strongest link first. */
const PAGES = [
  {
    file: "pah", id: "MONDO_0015924", slug: "pulmonary-arterial-hypertension", level: "listed",
    tab: "approved", order: "", corrections: 1, proteinCount: 4549, keep: 4,
    note: "Mockup 1 of 4: a listed page. <b>/disease/pulmonary-arterial-hypertension</b>. Review D-1, not live.",
    proteins: [
      ["BMPR2", "bone morphogenetic protein receptor type 2", ["genetic_association", "animal_model", "literature"]],
      ["EIF2AK4", "eukaryotic translation initiation factor 2 alpha kinase 4", ["genetic_association", "literature"]],
      ["KCNK3", "potassium two pore domain channel subfamily K member 3", ["genetic_association", "literature"]],
      ["SMAD9", "SMAD family member 9", ["genetic_association", "animal_model", "literature"]],
      ["ATP13A3", "ATPase 13A3", ["genetic_association", "animal_model", "literature"]],
      ["CAV1", "caveolin 1", ["genetic_association", "animal_model", "literature"]],
    ],
  },
  {
    file: "hpah", id: "MONDO_0017148", slug: "heritable-pulmonary-arterial-hypertension", level: "listed",
    tab: "approved", order: "", corrections: 0, proteinCount: 1314, keep: 3,
    note: "Mockup 2 of 4: a listed page with little data. <b>/disease/heritable-pulmonary-arterial-hypertension</b>. Review D-1, not live.",
    proteins: [
      ["BMPR2", "bone morphogenetic protein receptor type 2", ["genetic_association", "animal_model", "literature"]],
      ["KCNK3", "potassium two pore domain channel subfamily K member 3", ["genetic_association", "literature"]],
      ["SMAD9", "SMAD family member 9", ["genetic_association", "animal_model", "literature"]],
      ["ATP13A3", "ATPase 13A3", ["genetic_association", "animal_model", "literature"]],
      ["CAV1", "caveolin 1", ["genetic_association", "animal_model", "literature"]],
      ["ACVRL1", "activin A receptor like type 1", ["genetic_association", "animal_model", "literature"]],
    ],
  },
  {
    file: "kept", id: "EFO_0009196", slug: "pulmonary-arterial-hypertension-associated-with-connective-tissue-disease", level: "kept",
    tab: "approved", order: "", corrections: 0, proteinCount: 5, keep: 4,
    note: "Mockup 3 of 4: kept but unlisted (noindex, not in the sitemap). <b>/disease/pulmonary-arterial-hypertension-associated-with-connective-tissue-disease</b>. Review D-1, not live.",
    proteins: null,   // filled from Open Targets below
  },
  {
    file: "old_link", id: "MONDO_0015924", slug: "pulmonary-arterial-hypertension", level: "listed",
    tab: "trials", order: "az", corrections: 1, proteinCount: 4549, keep: 2,
    note: "Mockup 4 of 4: arriving from an old link. The visitor opened <b>/?disease=MONDO_0015924&amp;tab=trials&amp;order=az</b>. The server answered 301, and the address bar now reads <b>/disease/pulmonary-arterial-hypertension?tab=trials&amp;order=az</b>. In trials is open, as the old link asked. order=az stays in the address, so Approved opens A to Z when it is tapped. Review D-1, not live.",
    proteins: "pah",
  },
];

const NEW_CSS = `
/* ---- design review D-1: the new parts. Everything above this line is the live page's CSS. ---- */
.mock-note{background:#FFF7E2;border-bottom:2px dashed #C98A1B;color:#3D2E0B;font:400 12px/1.5 system-ui,sans-serif;padding:8px 16px;word-break:break-word}
.mock-cut{border:1.5px dashed #C98A1B;background:#FFF7E2;color:#3D2E0B;border-radius:9px;font-size:12px;padding:8px 12px;margin:12px 0}
a.wordmark{color:#F5F0E8;text-decoration:none;display:inline-flex;align-items:center;min-height:44px}
.main{padding-top:0}
.results{margin-top:0}
.crumbs{font-size:12px;color:var(--muted);padding:4px 0 0;display:flex;flex-wrap:wrap;gap:0 6px;align-items:center;list-style:none;margin:0}
.crumbs li{display:flex;align-items:center;gap:6px}
.crumbs li:last-child{flex-basis:100%;margin-top:-8px;line-height:1.4}
@media(min-width:760px){.crumbs li:last-child{flex-basis:auto;margin-top:0}}
.crumbs a{color:var(--muted);display:inline-flex;align-items:center;min-height:44px}
.crumbs .sep{color:var(--muted)}
.g{display:inline-block;width:14px;height:14px;flex:none;color:var(--teal)}
.kind{display:inline-flex;align-items:center;gap:7px;font-size:11px;font-weight:750;text-transform:uppercase;letter-spacing:.13em;color:#267776;margin-top:6px}
.unlisted{background:var(--slate);border:1px solid var(--line);border-radius:9px;padding:10px 13px;font-size:13px;line-height:1.5;margin:12px 0 0}
.how{display:flex;gap:9px;align-items:flex-start;background:var(--paper);border:1px solid var(--line);border-radius:11px;padding:10px 12px;font-size:12.5px;line-height:1.5;margin:16px 0 0}
.how svg{flex:none;margin-top:2px;color:var(--teal)}
.how b{font-weight:750}
.how p{margin:0}.how p+p{margin-top:2px}
.how a{display:inline-flex;align-items:center;min-height:44px;color:#287D7C}
.tiles{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:16px 0 0}
.tiles.four{grid-template-columns:repeat(2,minmax(0,1fr))}
.tile{background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:10px 12px;text-decoration:none;color:var(--navy);min-height:64px;display:flex;flex-direction:column}
.tile .num{font-family:"Space Grotesk",system-ui,sans-serif;font-size:24px;font-weight:700;letter-spacing:-.03em;line-height:1.1;font-variant-numeric:tabular-nums}
.tile .lab{font-size:12px;color:var(--muted);line-height:1.35}
.tile:hover{border-color:var(--teal)}
a.tab{text-decoration:none;display:flex;align-items:center;justify-content:center;gap:4px;box-sizing:border-box}
.tab.clue{border:1.5px dashed #5F9E9B}
.tabs{scroll-margin-top:64px}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
#proteins{scroll-margin-top:64px}
.plist{background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);box-shadow:0 4px 13px #101F3107;overflow:hidden}
.prow{padding:13px 16px;border-top:1px solid var(--line)}
.prow:first-child{border-top:0}
.pname{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 8px;margin:0}
.pname .g{align-self:center;width:12px;height:12px}
.pname b{font-weight:750;font-size:15px}
.pname .full{font-size:12px;color:var(--muted);line-height:1.35}
.prow .protein-evidence{margin:5px 0 0}
details.more-proteins{margin-top:12px}
details.more-proteins summary{list-style:none;display:flex;align-items:center;justify-content:center;min-height:44px;padding:9px 12px;border:1px solid #A9CACB;border-radius:9px;background:#fff;color:#287D7C;font-size:14px;font-weight:700;cursor:pointer}
details.more-proteins summary::-webkit-details-marker{display:none}
a.ghost-btn.new-search{display:inline-flex;align-items:center;min-height:44px;box-sizing:border-box}
.toc-label{font-size:11px;font-weight:750;text-transform:uppercase;letter-spacing:.1em;color:var(--muted);margin:0 0 4px}
.toc ul{list-style:none;margin:0;padding:0}
.toc a{display:flex;align-items:center;min-height:44px;font-size:13px;color:var(--navy);text-decoration:none}
.toc a:hover{color:#287D7C}
.toc a.clue::before{content:"";width:9px;height:9px;border:1.5px dashed #5F9E9B;border-radius:3px;margin-right:7px}
.side{display:none}
@media(min-width:760px){.tiles.four{grid-template-columns:repeat(4,minmax(0,1fr))}}
@media(min-width:1100px){
  .layout{display:grid;grid-template-columns:200px minmax(0,760px);gap:56px;justify-content:center}
  .layout .results{margin-inline:0;grid-column:2;grid-row:1}
  .side{display:block;grid-column:1;grid-row:1;position:sticky;top:64px;align-self:start;padding-top:58px}
}
`;

/* Runs inside the page, after the live script has drawn the disease. */
function rearrange(cfg) {
  const $ = (q, root = document) => root.querySelector(q);
  const $$ = (q, root = document) => [...root.querySelectorAll(q)];
  const el = (html) => { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstElementChild; };
  const num = (n) => Number(n).toLocaleString("en-GB");
  const glyph = { disease: '<svg class="g" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="5.6" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="8" cy="8" r="1.8" fill="currentColor"/></svg>',
                  protein: '<svg class="g" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.6 13.6 4.8v6.4L8 14.4 2.4 11.2V4.8z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>' };
  const EVIDENCE = { genetic_association: "inherited gene changes", somatic_mutation: "gene changes found in tumours", animal_model: "studies in animals",
                     affected_pathway: "a body process the gene is part of", rna_expression: "how active the gene is in the disease", literature: "found together in research papers" };

  const name = $("#disease-title").textContent.trim();
  const dbName = cfg.dbName;
  const address = "/disease/" + cfg.slug;
  const facts = {
    approved: $$("#approved-cards > .card").length,
    wider: $$("#wider-cards > .card").length,
    narrower: $$("#narrower-cards > .card").length,
    trials: Number(($("#tab-trials .tab-count").textContent.match(/\d+/) || [0])[0]),
    tabs: Object.fromEntries($$(".tab").map(t => [t.dataset.tab, t.querySelector(".tab-count").textContent])),
    trialsChecked: ($("#trials-checked-line").textContent.match(/checked (.*)\./) || [])[1] || "",
    proteins: cfg.proteinCount,
  };

  /* 1. Take away what the new page does not have, and everything the live script hid. */
  $$("#home, #guide, #register, template, script, #loading, #problem, link[rel=preload], link[rel=canonical], meta[property], meta[name=description], meta[name=robots]").forEach(n => n.remove());
  $("#panel-clues").replaceChildren();              // New clues are never in the server's HTML
  const hiddenPanels = $$(".panel[hidden]");
  $$("[hidden]").forEach(n => { if (!hiddenPanels.includes(n)) n.remove(); });
  hiddenPanels.forEach(n => { if (n.id !== "panel-clues") n.remove(); });

  /* 2. Fewer cards, so the shots can be read. A dashed note says how many were cut. */
  for (const list of $$(".cards")) {
    const cards = $$(":scope > .card", list);
    if (cards.length > cfg.keep) {
      cards.slice(cfg.keep).forEach(c => c.remove());
      list.append(el(`<p class="mock-cut">Mockup note: ${cards.length - cfg.keep} more cards here, as today.</p>`));
    }
  }
  $$("select").forEach(sel => $$("option", sel).forEach(o => o.toggleAttribute("selected", o.value === sel.value)));
  const rows = $$("#recruiting-rows > li");
  rows.slice(3).forEach(r => r.remove());

  /* 3. Header: the wordmark becomes the way home. */
  const mark = $(".wordmark");
  mark.outerHTML = '<a class="wordmark" href="/">Moonlight</a>';
  document.body.prepend(el(`<div class="mock-note" data-mock>${cfg.note}</div>`));

  /* 4. The top of the page. */
  const found = $("#found");
  const eyebrow = $(".eyebrow", found);
  eyebrow.outerHTML = `<p class="kind">${glyph.disease}<span>Disease</span></p>`;                       // W106
  found.prepend(el(`<nav aria-label="Breadcrumb"><ol class="crumbs"><li><a href="/">Moonlight</a><span class="sep" aria-hidden="true">›</span></li><li><span>Diseases</span><span class="sep" aria-hidden="true">›</span></li><li><span aria-current="page">${dbName}</span></li></ol></nav>`));  // W104

  const lead = $$("p.muted", found).find(p => p.textContent.startsWith("What open research data"));
  const printLine = $(".print-line", found);
  const anchor = printLine || lead;
  const corrections = cfg.corrections ? String(cfg.corrections) : "none";
  const how = el(`<div class="how"><svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" fill="none" stroke="currentColor" stroke-width="2"/><path d="m16 16 5 5" stroke="currentColor" stroke-width="2"/></svg><div>
    <p><b>How we know:</b> from the Open Targets Platform ${cfg.release}, read ${cfg.read}${facts.trialsChecked ? ", and ClinicalTrials.gov, checked " + facts.trialsChecked.replace(/([A-Za-z]{3})[a-z]*/, "$1") : ""}. Each fact below names its source.</p>
    <p>Hand corrections on this page: ${corrections}. <a href="/corrections">Corrections</a></p></div></div>`);  // W50, W51
  anchor.after(how);
  if (cfg.level === "kept") lead.after(el(`<p class="unlisted">Moonlight has little of its own to say about ${dbName}, so this page is not listed on search engines.</p>`));  // W202

  const tiles = [[facts.approved, "medicines approved for it", "?tab=approved#tabs"],            // W107
                 [facts.trials, "medicines in trials for it", "?tab=trials#tabs"],                // W108
                 [facts.proteins, "proteins linked to it", "#proteins"]];                         // W109
  if (!facts.approved && facts.wider) tiles.splice(1, 0, [facts.wider, "approved for a wider group", "?tab=approved#tabs"]);  // W121
  const tileBox = el(`<div class="tiles${tiles.length === 4 ? " four" : ""}">${tiles.map(t => `<a class="tile" href="${t[2]}"><span class="num">${num(t[0])}</span><span class="lab">${t[1]}</span></a>`).join("")}</div>`);
  how.after(tileBox);

  /* 5. The tabs become links, so they work with no script. The script upgrades them to today's tabs. */
  const tabs = $(".tabs");
  tabs.id = "tabs";
  tabs.removeAttribute("role");
  for (const t of $$(".tab", tabs)) {
    const on = t.dataset.tab === cfg.tab;
    const count = t.dataset.tab === "clues" ? "" : " " + t.querySelector(".tab-count").outerHTML;  // the clue count is filled in by the browser
    const order = cfg.order && t.dataset.tab !== cfg.tab ? "&amp;order=" + cfg.order : cfg.order ? "&amp;order=" + cfg.order : "";
    const a = el(`<a class="tab${on ? " on" : ""}${t.dataset.tab === "clues" ? " clue" : ""}" id="${t.id}" href="?tab=${t.dataset.tab}${order}#tabs"${on ? ' aria-current="true"' : ""}>${t.childNodes[0].textContent.trim()}${count}</a>`);
    if (t.dataset.tab === "clues") a.append(" ", el(`<span class="tab-count" data-filled-by="browser">${facts.tabs.clues}</span>`));
    t.replaceWith(a);
  }
  const panel = $(".panel:not([hidden])");
  panel.removeAttribute("role");
  if (panel.id === "panel-approved") panel.prepend(el('<h2 class="sr-only">Approved</h2>'));
  $("#panel-clues").setAttribute("data-nosnippet", "");

  /* 6. Proteins most linked to it. A fact list. No points: the safety rule keeps points on New clues only (question 1). */
  const shown = cfg.proteins.slice(0, 6);
  const leftOut = $('[data-slot="left-out"]');
  const proteins = el(`<section class="section" id="proteins" aria-labelledby="proteins-title">
    <h2 id="proteins-title">Proteins most linked to it</h2>
    <p class="section-desc">Strongest link first. Showing ${shown.length} of ${num(facts.proteins)}. Source: Open Targets.</p>
    <div class="plist">${shown.map(p => {
      const kinds = Object.keys(EVIDENCE).filter(k => p[2].includes(k)).map(k => EVIDENCE[k]);
      return `<div class="prow"><p class="pname">${glyph.protein}<b>${p[0]}</b><span class="full">${p[1]}</span></p>${kinds.length ? `<p class="protein-evidence"><strong>Linked to this disease by:</strong> ${kinds.join(", ")}.</p>` : ""}</div>`;
    }).join("")}</div>
    ${facts.proteins > shown.length ? '<details class="more-proteins"><summary>Show more proteins</summary></details>' : ""}
  </section>`);
  leftOut.before(proteins);

  /* 7. New search is a plain link home. */
  const again = $("#new-search");
  if (again) again.outerHTML = '<a class="ghost-btn new-search" href="/">New search</a>';

  /* 8. Two columns at 1280: "On this page" on the left. In the HTML it sits after the page top, before the tabs. */
  const results = $("#results");
  const layout = el('<div class="layout"></div>');
  results.before(layout);
  layout.append(results);
  layout.append(el(`<nav class="side toc" aria-labelledby="toc-label"><p class="toc-label" id="toc-label">On this page</p><ul>
    <li><a href="?tab=approved#tabs">Approved</a></li><li><a href="?tab=trials#tabs">In trials</a></li><li><a class="clue" href="?tab=clues#tabs">New clues</a></li><li><a href="#proteins">Proteins most linked to it</a></li></ul></nav>`));  // W41

  /* 9. The footer: the release line is always there, drawn by the server. */
  $$("footer [id]").forEach(n => { if (n.id === "about") return; });
  $("footer").removeAttribute("id");   // the live page uses id="about" twice

  /* 10. The head. */
  const cap = name;
  let title, description = "";
  if (cfg.level === "kept") title = cap + " | Moonlight";
  else if (facts.approved >= 1) {
    title = cap + ": approved medicines and trials | Moonlight";                                              // W137
    description = (facts.approved === 1 ? "1 medicine" : num(facts.approved) + " medicines") + " approved for " + dbName + " and " + num(facts.trials) + " in trials, according to Open Targets and ClinicalTrials.gov. Not medical advice.";  // W138, W204
  } else {
    title = cap + ": medicines in trials | Moonlight";                                                        // W205
    description = "No medicine is listed as approved for this exact name in Open Targets. " + (facts.wider ? num(facts.wider) + " approved for a wider group, " : "") + num(facts.trials) + " in trials. Not medical advice.";  // W203
  }
  document.title = title;
  const head = document.head;
  if (description) head.append(el(`<meta name="description" content="${description}">`));
  head.append(el(`<link rel="canonical" href="${cfg.host}${address}">`));
  head.append(el(`<meta name="robots" content="${cfg.level === "kept" ? "noindex" : "index"}">`));
  const style = $("style");
  style.textContent = style.textContent.replace("url(/fonts/", "url(../../web/fonts/") + cfg.css;
  return { name, dbName, title, description, canonical: cfg.host + address, robots: cfg.level === "kept" ? "noindex" : "index", facts };
}

async function topProteins(id) {
  const body = { query: "query($id:String!){disease(efoId:$id){associatedTargets(page:{index:0,size:6}){count rows{score datatypeScores{id score} target{approvedSymbol approvedName}}}}}", variables: { id } };
  const answer = await (await fetch("https://api.platform.opentargets.org/api/v4/graphql", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) })).json();
  const found = answer.data.disease.associatedTargets;
  return { count: found.count, rows: found.rows.map(r => [r.target.approvedSymbol, r.target.approvedName, r.datatypeScores.filter(s => s.score > 0).map(s => s.id)]) };
}

(async () => {
  const browser = await chromium.launch();
  const report = {};
  for (const cfg of PAGES) {
    if (cfg.proteins === "pah") cfg.proteins = PAGES[0].proteins;
    if (cfg.proteins === null) { const got = await topProteins(cfg.id); cfg.proteins = got.rows; cfg.proteinCount = got.count; }
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    const query = `?disease=${cfg.id}&tab=${cfg.tab}` + (cfg.order ? `&order=${cfg.order}` : "");
    await page.goto(SITE + "/" + query);
    await page.waitForSelector("#found:not([hidden])", { timeout: 180000 });
    await page.waitForTimeout(700);
    const dbName = (await (await fetch(`${SITE}/api/clues?disease_id=${cfg.id}`)).json()).disease.name;
    const facts = await page.evaluate(rearrange, { ...cfg, dbName, release: RELEASE, read: READ, host: HOST, css: NEW_CSS });
    let html = "<!doctype html>\n" + await page.evaluate(() => document.documentElement.outerHTML);
    html = html.replace(/\s+data-umami[^ >]*/g, "");
    fs.writeFileSync(path.join(OUT, cfg.file + ".html"), html);
    await page.close();
    report[cfg.file] = facts;

    for (const width of [390, 1280]) {
      const shot = await browser.newPage({ viewport: { width, height: width === 390 ? 844 : 900 }, deviceScaleFactor: width === 390 ? 2 : 1 });
      await shot.goto("file://" + path.join(OUT, cfg.file + ".html"));
      await shot.waitForTimeout(400);
      // the pinned safety line is drawn once, at the top, in a full-page shot
      await shot.addStyleTag({ content: ".safety{position:static}" });
      await shot.screenshot({ path: path.join(OUT, `${cfg.file}_${width}.png`), fullPage: true });
      if (width === 390) {
        await shot.addStyleTag({ content: ".safety{position:sticky}" });
        await shot.screenshot({ path: path.join(OUT, `${cfg.file}_390_first.png`), fullPage: false });
      }
      report[cfg.file]["measure" + width] = await shot.evaluate(() => {
        const top = (q) => { const n = document.querySelector(q); return n ? Math.round(n.getBoundingClientRect().top + scrollY) : null; };
        const small = [...document.querySelectorAll("a, button, summary, select")].filter(n => n.offsetParent && !n.closest("[data-mock]")).map(n => { const r = n.getBoundingClientRect(); return [n.textContent.trim().slice(0, 28), Math.round(r.width), Math.round(r.height)]; }).filter(x => x[2] < 44);
        const seen = new Set(); const under = small.filter(x => { const k = x[0].replace(/\d+/g, "#"); if (seen.has(k)) return false; seen.add(k); return true; });
        return { tabsTop: top("#tabs"), h1Top: top("h1"), headings: [...document.querySelectorAll("h1,h2,h3")].filter(n => n.offsetParent || n.classList.contains("sr-only")).slice(0, 12).map(n => n.tagName + " " + n.textContent.trim().slice(0, 40)), under44: under, scrollWidth: document.documentElement.scrollWidth };
      });
      await shot.close();
    }
  }
  await browser.close();
  fs.writeFileSync(path.join(OUT, "facts.json"), JSON.stringify(report, null, 1) + "\n");
  console.log(JSON.stringify(report, null, 1));
})();
