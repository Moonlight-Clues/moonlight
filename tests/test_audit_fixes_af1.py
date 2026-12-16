"""Ticket AF1: audit fixes from DA-7 (protein pages and the guide). Real browser, saved files only, no network.

EXAMPLE (each line is a test):
- Protein page: every "Approved for" disease link is at least 44 px tall (each wrapped line too) and 44 px wide,
  at 320, 390, day and night.
- Night: "See the shape larger" has a fill and a border at least 3 to 1 against the navy, with its icon 3 to 1 on the fill.
- Day: the protein shape's colour steps in the near layers (the two nearest of the four depth layers) are at least
  3 to 1 on the cream. Night's tail colour is exactly what it was (gold 60% / light navy).
- The "Tap to open" boxes: the protein page's .wider-box boxes look exactly like the medicine page's, day and night
  (at night both are dashed while closed: the night view's existing style, left alone).
- The guide card's gold A to J discs: the letters are at least 4.5 to 1 on the gold, day and night.
"""
import json
import pathlib
import shutil
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from moonlight import api, protein_page, protein_shape

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_header_footer_hp1 as hp1  # noqa: E402
from test_header_footer_hp1 import built, medicines_file, switches, with_disease_pages  # noqa: E402,F401

ROOT = pathlib.Path(__file__).resolve().parent.parent
pytestmark = hp1.pytestmark

BROWSER = r"""
const { chromium } = require("playwright");
const fs = require("fs");
const cfg = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); };
  return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
const rat = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
(async () => {
  const b = await chromium.launch(), out = {};
  for (const scheme of ["light", "dark"]) for (const w of cfg.widths) {
    const ctx = await b.newContext({ viewport: { width: w, height: 900 }, colorScheme: scheme });
    const key = scheme + "-" + w; out[key] = {};
    for (const [name, file] of Object.entries(cfg.pages)) {
      const p = await ctx.newPage();
      await p.route("http://moonlight.test/**", r => { const u = new URL(r.request().url());
        const f = cfg.root + "/web" + u.pathname;
        if (/^\/fonts\/[a-z0-9-]+\.woff2$/.test(u.pathname) && fs.existsSync(f)) return r.fulfill({ contentType: "font/woff2", body: fs.readFileSync(f) });
        if (u.pathname === "/" + name) return r.fulfill({ contentType: "text/html", body: fs.readFileSync(file, "utf-8") });
        return r.abort(); });
      await p.goto("http://moonlight.test/" + name); await p.evaluate(() => document.fonts.ready);
      out[key][name] = await p.evaluate(() => {
        // a colour as [r,g,b], whatever notation Chromium answers in (color-mix gives color(srgb ...))
        const probe = document.createElement("i"); document.body.appendChild(probe);
        const rgb = v => { probe.style.color = ""; probe.style.color = v; const s = getComputedStyle(probe).color;
          const m = (s.match(/-?[\d.]+/g) || []).slice(0, 3).map(Number); return s.startsWith("color(") ? m.map(x => x * 255) : m; };
        const r = {};
        r.page = rgb(getComputedStyle(document.body).backgroundColor);
        r.links = [...document.querySelectorAll('.mrow .mfor[data-part="approved"] a')].map(a =>
          ({ rects: [...a.getClientRects()].map(x => x.height), width: a.getBoundingClientRect().width }));
        const open = document.querySelector(".ps-open");
        if (open) { const c = getComputedStyle(open);
          r.open = { fill: rgb(c.backgroundColor), border: rgb(c.borderTopColor), icon: rgb(c.color), width: open.offsetWidth, height: open.offsetHeight }; }
        r.steps = [...document.querySelectorAll('g[class^="ps-l"] path[class*="ps-c"]')].map(el =>
          [+el.closest("g").getAttribute("class").slice(4), +el.getAttribute("class").slice(4), rgb(getComputedStyle(el).stroke)]);
        r.tail = rgb(getComputedStyle(document.querySelector(".ps") || document.body).getPropertyValue("--ps-tail").trim() || "transparent");
        r.tail60 = rgb("color-mix(in srgb, var(--gold) 60%, var(--navy))");
        r.boxes = [...document.querySelectorAll("details.wider-box")].map(d => ({ id: d.id, open: d.open,
          style: getComputedStyle(d).borderTopStyle, color: getComputedStyle(d).borderTopColor, bg: getComputedStyle(d).backgroundColor }));
        const test = document.createElement("details"); test.className = "wider-box"; test.innerHTML = "<summary>x</summary>";
        document.body.appendChild(test); const t = getComputedStyle(test);
        r.sample = { style: t.borderTopStyle, color: t.borderTopColor, bg: t.backgroundColor, radius: t.borderTopLeftRadius, pad: t.paddingLeft };
        r.discs = [...document.querySelectorAll(".k")].map(k => ({ t: k.textContent, ink: rgb(getComputedStyle(k).color), bg: rgb(getComputedStyle(k).backgroundColor) }));
        return r;
      });
      await p.close();
    }
    await ctx.close();
  }
  await b.close();
  console.log(JSON.stringify(out));
})();
"""


def ratio(a, b):
    def lum(c):
        f = lambda v: (v / 255) / 12.92 if v / 255 <= .03928 else ((v / 255 + .055) / 1.055) ** 2.4
        return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2])
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + .05) / (y + .05)


@pytest.fixture
def seen(switches, monkeypatch, with_disease_pages, medicines_file, tmp_path):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    switches(*hp1.SWITCHES, hp1.home_page.SETTING)
    monkeypatch.setenv("MOONLIGHT_SHAPES_DIR", str(ROOT / "moonlight" / "protein_shapes"))
    proteins = protein_page.Proteins.open(medicines_file.parent / "proteins.sqlite")
    ids = tmp_path / "ids.json"
    ids.write_text(json.dumps({"ids": {r["id"]: "A4D0S4" for r in proteins._all("select id from protein")}}))
    monkeypatch.setenv(protein_page.SHAPE_IDS_ENV, str(ids))
    pages = hp1._every_page_from_the_app(monkeypatch, medicines_file)  # (this turns the shape ids off)
    monkeypatch.setenv(protein_page.SHAPE_IDS_ENV, str(ids))
    slug = sorted(r["slug"] for r in proteins._all("select slug from protein"))[0]
    pages["protein"] = TestClient(api.app).get("/protein/" + slug).text
    assert 'class="ps-open"' in pages["protein"]
    files = {}
    for name in ("protein", "medicine", "guide"):
        files[name] = tmp_path / (name + ".html")
        files[name].write_text(pages[name], encoding="utf-8")
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({"pages": {k: str(v) for k, v in files.items()}, "widths": [320, 390], "root": str(ROOT)}))
    script = tmp_path / "measure.js"
    script.write_text(BROWSER)
    run = subprocess.run([node, str(script), str(cfg)], capture_output=True, text=True, timeout=600, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_the_approved_for_links_have_a_44_px_tap_area_even_when_they_wrap(seen):
    # Ticket R2-PROTEIN (REFRESH2 canvas): a medicine's "Approved for:" diseases are plain text, so the line holds
    # no link to size. Any link that ever comes back must keep AF1's 44 px tap area.
    for where, pages in seen.items():
        links = pages["protein"]["links"]
        assert links == [], where
        for link in links:
            assert all(h >= 44 for h in link["rects"]), (where, link)
            assert link["width"] >= 44, (where, link)


def test_see_the_shape_larger_has_a_3_to_1_fill_and_border_at_night(seen):
    for width in (320, 390):
        p = seen[f"dark-{width}"]["protein"]
        o = p["open"]
        assert (o["width"], o["height"]) == (44, 44)
        assert ratio(o["fill"], p["page"]) >= 3, ("fill", o, p["page"])
        assert ratio(o["border"], p["page"]) >= 3, ("border", o, p["page"])
        assert ratio(o["icon"], o["fill"]) >= 3, ("icon", o)


def test_the_day_shape_holds_3_to_1_on_the_cream_in_the_near_layers_and_night_is_unchanged(seen):
    day = seen["light-390"]["protein"]
    near = [(layer, step, ratio(c, day["page"])) for layer, step, c in day["steps"] if layer >= 2]
    assert near and len({s for _, s, _ in near}) > 1
    assert min(r for _, _, r in near) >= 3, min(near, key=lambda x: x[2])
    night = seen["dark-390"]["protein"]
    assert night["tail"] == pytest.approx(night["tail60"], abs=0.01)  # gold 60%, as before


def test_the_tap_to_open_boxes_look_the_same_on_the_protein_and_medicine_pages(seen):
    for where, pages in seen.items():
        assert pages["protein"]["sample"] == pages["medicine"]["sample"], where
        for box in pages["protein"]["boxes"]:
            assert {k: box[k] for k in ("style", "color", "bg")} == {k: pages["protein"]["sample"][k] for k in ("style", "color", "bg")} \
                or box["open"], (where, box)
    assert seen["dark-390"]["protein"]["sample"]["style"] == "dashed"   # the night view's style
    assert seen["light-390"]["protein"]["sample"]["style"] == "solid"


def test_the_guide_cards_gold_discs_have_letters_at_4_5_to_1(seen):
    for where, pages in seen.items():
        discs = pages["guide"]["discs"]
        assert len(discs) >= 10, where
        for d in discs:
            assert ratio(d["ink"], d["bg"]) >= 4.5, (where, d)
