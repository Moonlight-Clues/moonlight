// Ticket D-P. Takes the mockup shots and writes the word list.
// Run from the repository root:  node docs/page_design/shoot.js
const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");
const dir = __dirname;
const url = (q) => "file://" + path.join(dir, "mockup.html") + "?" + q;
const shots = [
  // [file, query, width, first screen only]
  ["medicine_metformin_390_first.png", "p=medicine", 390, true],
  ["medicine_metformin_390_full.png", "p=medicine&n=1&notes=1&open=1", 390, false],
  ["medicine_metformin_1280.png", "p=medicine&n=1&open=1", 1280, false],
  ["medicine_beraprost_little_390.png", "p=medicine-little&n=1&notes=1", 390, false],
  ["medicine_sitaxentan_withdrawn_390.png", "p=medicine-withdrawn&n=1&notes=1", 390, false],
  ["medicine_depatuxizumab_none_390.png", "p=medicine-none&n=1&notes=1", 390, false],
  ["protein_egfr_390_first.png", "p=protein", 390, true],
  ["protein_egfr_390_full.png", "p=protein&n=1&notes=1&open=1", 390, false],
  ["protein_egfr_1280.png", "p=protein&n=1&open=1", 1280, false],
  ["protein_sox17_little_390.png", "p=protein-little&n=1&notes=1", 390, false],
  ["protein_spem3_none_390.png", "p=protein-none&n=1&notes=1", 390, false],
  ["disease_pah_390_first.png", "p=disease", 390, true],
  ["disease_pah_390_full.png", "p=disease&n=1&notes=1", 390, false],
  ["disease_pah_1280.png", "p=disease&n=1", 1280, false],
  ["disease_hpah_little_390.png", "p=disease-little&n=1&notes=1", 390, false],
  ["disease_heterotaxy13_none_390.png", "p=disease-none&n=1&notes=1", 390, false],
  ["snippets_1280.png", "p=snippets&n=1", 1280, false],
];
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  for (const [file, q, width, first] of shots) {
    await page.setViewportSize({ width, height: first ? 844 : 900 });
    await page.goto(url(q));
    await page.waitForLoadState("networkidle");
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    await page.screenshot({ path: path.join(dir, file), fullPage: !first });
    console.log(file, overflow > 0 ? "SIDEWAYS SCROLL " + overflow + "px" : "no sideways scroll");
  }
  await page.goto(url("p=snippets"));
  const words = await page.evaluate(() => window.wordList);
  const lengths = await page.evaluate(() => [...document.querySelectorAll(".snip")].map(s => ({
    title: s.querySelector(".t").textContent.trim().length, desc: s.querySelector(".d").textContent.trim().length })));
  fs.writeFileSync(path.join(dir, "words.json"), JSON.stringify(words, null, 1));
  console.log("words", words.length, "from", words[0].n, "to", words[words.length - 1].n);
  console.log("snippet lengths", JSON.stringify(lengths));
  await browser.close();
})();
