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
  const icon = document.querySelector(".safety-inner svg");
  // The fill behind an element: its own background colour, then each parent's, up to the page body and the page.
  const chain = el => { const out = []; for (let e = el; e; e = e.parentElement) out.push([e.tagName.toLowerCase() + (e.className && typeof e.className === "string" ? "." + e.className.split(" ")[0] : ""), getComputedStyle(e).backgroundColor, getComputedStyle(e).backgroundImage]); return out; };
  const bg = el => getComputedStyle(el).backgroundColor;
  return { mark: rgb(mark), safety: [...new Set(words.map(rgb))], safetyText: document.querySelector(".safety-inner").textContent.trim(),
           icon: icon ? rgb(icon) : null, headerBg: bg(document.querySelector(".site-header")), bandBg: bg(document.querySelector(".safety")),
           markChain: chain(mark), safetyChain: chain(document.querySelector(".safety-inner")) };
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
WHITE = "rgb(255, 255, 255)"
CLEAR = "rgba(0, 0, 0, 0)"


def _light(colour):
    """True for white, transparent, or any light colour (no dark fill)."""
    if colour == CLEAR:
        return True
    r, g, b = (int(x) for x in colour[colour.index("(") + 1:colour.index(")")].split(",")[:3])
    return min(r, g, b) >= 200


def _page_body(chain):
    return next(i for i, link in enumerate(chain) if link[0].startswith("body"))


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
            assert modes[mode]["icon"] == BLACK, (name, mode)  # the safety icon stays, in black
            # The header bar and the safety band: white (or clear over white).
            assert modes[mode]["headerBg"] in (WHITE, CLEAR), (name, mode)
            assert modes[mode]["bandBg"] in (WHITE, CLEAR), (name, mode)
            # Every element from the wordmark and the safety line up to the page body: no dark fill, no picture.
            for chain in (modes[mode]["markChain"], modes[mode]["safetyChain"]):
                for tag, colour, image in chain[:_page_body(chain) + 1]:
                    assert _light(colour), (name, mode, tag, colour)
                    assert image == "none", (name, mode, tag, image)
        assert modes["day"]["mark"] == "rgb(245, 240, 232)", name      # #F5F0E8
        assert modes["day"]["safety"] == ["rgb(244, 240, 233)"], name  # #F4F0E9
        assert modes["night"]["mark"] == "rgb(230, 223, 211)", name    # #E6DFD3
        assert modes["night"]["safety"] == ["rgb(230, 223, 211)"], name
        # Screen backgrounds are as they were: the header navy by day, the night band at night; the safety band too.
        assert modes["day"]["headerBg"] == "rgb(16, 31, 49)", name       # --navy #101F31
        assert modes["day"]["bandBg"] == "rgb(32, 52, 72)", name         # #203448
        assert modes["night"]["bandBg"] == "rgb(26, 43, 64)", name       # #1A2B40
        assert modes["night"]["headerBg"] != WHITE, name
