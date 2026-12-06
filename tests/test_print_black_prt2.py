"""Ticket PRT2. On paper, the medicine and protein pages show the wordmark and the safety line in black.

EXAMPLE (one test, saved files only, no network):
A real browser opens a medicine page and a protein page (the small site PP-2's tests build). On paper
the wordmark and every word of the safety line are #000. On screen nothing changed: by day the
wordmark is #F5F0E8 and the safety words #F4F0E9, at night #E6DFD3 for both.
"""

import json
import shutil
import subprocess

import pytest

import test_protein_pages_pp2 as pp2
from test_protein_pages_pp2 import built, site  # noqa: F401  (fixtures)

pytestmark = pp2.pytestmark

SCRIPT = r"""
const fs = require("fs");
const { chromium } = require("playwright");
const pages = JSON.parse(fs.readFileSync(process.argv[1], "utf-8"));
const read = () => {
  const rgb = el => getComputedStyle(el).color;
  const mark = document.querySelector(".site-header a.wordmark");
  const words = [...document.querySelectorAll(".safety-inner, .safety-inner *")].filter(e => !(e instanceof SVGElement));
  return { mark: rgb(mark), safety: [...new Set(words.map(rgb))], safetyText: document.querySelector(".safety-inner").textContent.trim() };
};
(async () => {
  const browser = await chromium.launch();
  const out = {};
  for (const [name, html] of Object.entries(pages)) {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    await page.route("**/*", route => route.request().url().startsWith("data:") ? route.continue() : route.abort());
    await page.setContent(html, { waitUntil: "domcontentloaded" });
    out[name] = {};
    await page.emulateMedia({ media: "screen", colorScheme: "light" });
    out[name].day = await page.evaluate(read);
    await page.emulateMedia({ media: "screen", colorScheme: "dark" });
    out[name].night = await page.evaluate(read);
    await page.emulateMedia({ media: "print", colorScheme: "dark" });
    out[name].printNight = await page.evaluate(read);
    await page.emulateMedia({ media: "print", colorScheme: "light" });
    out[name].print = await page.evaluate(read);
    await page.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""

BLACK = "rgb(0, 0, 0)"


def test_on_paper_the_wordmark_and_the_safety_line_are_black_and_the_screen_is_as_it_was(site, built, tmp_path):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    slug = next(iter(pp2.full_medicine_pages_on(built, pp2.NR3C1).values()))["slug"]
    pages = {"medicine": site.get(f"/medicine/{slug}").text, "protein": site.get("/protein/nr3c1").text}
    assert all("For learning and research exploration, not medical advice." in p for p in pages.values())
    source = tmp_path / "pages.json"
    source.write_text(json.dumps(pages), encoding="utf-8")
    run = subprocess.run([node, "-e", SCRIPT, str(source)], capture_output=True, text=True, timeout=180,
                         cwd=str(pp2.ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    seen = json.loads(run.stdout)
    for name, modes in seen.items():
        for mode in ("print", "printNight"):  # on paper the night choice does not matter
            assert modes[mode]["mark"] == BLACK, (name, mode)
            assert modes[mode]["safety"] == [BLACK], (name, mode)
        assert modes["day"]["mark"] == "rgb(245, 240, 232)", name      # #F5F0E8
        assert modes["day"]["safety"] == ["rgb(244, 240, 233)"], name  # #F4F0E9
        assert modes["night"]["mark"] == "rgb(230, 223, 211)", name    # #E6DFD3
        assert modes["night"]["safety"] == ["rgb(230, 223, 211)"], name
