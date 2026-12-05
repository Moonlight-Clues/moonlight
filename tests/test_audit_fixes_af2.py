"""Ticket AF2: a disease page's trial row puts the phase label (.phase-t) on its own line under the trial's
name, left-aligned and on one line, as the medicine page's trial rows do (UI1). Real browser, saved files only.

EXAMPLE (each line is a test):
- The 18 proof diseases' trials tabs, at 320 and 390, day and night: every row's phase label starts below the
  trial's number, has the same left edge, is one line, and no tab is wider than the screen.
- AF1's rule is gone: no .phase-t has text-align:right.
- The nothing-found search page has no link without text or aria-label (tests/test_one_search_hp3.py).

Set AF2_SHOTS=<folder> to also save screenshots of /disease/cystic-fibrosis In trials.
"""
import json
import os
import pathlib
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from moonlight import api, home_page

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_header_footer_hp1 as hp1  # noqa: E402
from test_header_footer_hp1 import SWITCHES, built, med3_site, switches, with_disease_pages  # noqa: E402,F401

ROOT = pathlib.Path(__file__).resolve().parent.parent
pytestmark = hp1.pytestmark

BROWSER = r"""
const { chromium } = require("playwright");
const fs = require("fs");
const cfg = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));
(async () => {
  const b = await chromium.launch(), out = {};
  for (const scheme of ["light", "dark"]) for (const w of [320, 390]) {
    for (const [name, file] of Object.entries(cfg.pages)) {
      const ctx = await b.newContext({ viewport: { width: w, height: 900 }, colorScheme: scheme, deviceScaleFactor: cfg.shots ? 2 : 1 });
      const p = await ctx.newPage();
      await p.route("http://moonlight.test/**", r => { const u = new URL(r.request().url());
        const f = cfg.root + "/web" + u.pathname;
        if (/^\/fonts\/[a-z0-9-]+\.woff2$/.test(u.pathname) && fs.existsSync(f)) return r.fulfill({ contentType: "font/woff2", body: fs.readFileSync(f) });
        if (u.pathname === "/" + name) return r.fulfill({ contentType: "text/html", body: fs.readFileSync(file, "utf-8") });
        return r.abort(); });
      await p.goto("http://moonlight.test/" + name); await p.evaluate(() => document.fonts.ready);
      const key = scheme + "-" + w + "-" + name;
      out[key] = await p.evaluate(() => {
        const rows = [...document.querySelectorAll(".study-row")].map(row => {
          const n = row.querySelector(".nct").getBoundingClientRect(), t = row.querySelector(".phase-t");
          if (!t || !t.getClientRects().length) return { phase: false };  // no label, or a row not shown
          const r = t.getBoundingClientRect(), s = getComputedStyle(t);
          return { phase: true, below: r.top >= n.bottom - 0.5, sameLeft: Math.abs(r.left - n.left) < 1,
                   lines: t.getClientRects().length, oneLine: r.height < (parseFloat(s.lineHeight) || parseFloat(s.fontSize) * 1.3) * 1.5 + 1,
                   align: s.textAlign, inside: r.right <= window.innerWidth + 0.5 };
        });
        return { rows, fits: document.documentElement.scrollWidth <= window.innerWidth + 1 };
      });
      if (cfg.shots && name === "cystic-fibrosis") {
        const row = await p.$(".study-row");
        if (row) await row.scrollIntoViewIfNeeded();
        await p.screenshot({ path: cfg.shots + "/cystic-fibrosis-trials-" + w + "-" + (scheme === "light" ? "day" : "night") + ".png" });
      }
      await ctx.close();
    }
  }
  await b.close();
  console.log(JSON.stringify(out));
})();
"""


def test_every_proof_disease_trial_row_has_its_phase_under_the_name_at_320_and_390(
        switches, monkeypatch, with_disease_pages, tmp_path):
    node = hp1._node()
    switches(*SWITCHES, home_page.SETTING)
    client = TestClient(api.app, follow_redirects=False)
    pages = {slug: client.get(f"/disease/{slug}?tab=trials").text for _id, slug in med3_site.proof_slugs()}
    assert len(pages) == 18
    files = {}
    for slug, page in pages.items():
        f = tmp_path / f"{slug}.html"
        f.write_text(page, encoding="utf-8")
        files[slug] = str(f)
    shots = os.environ.get("AF2_SHOTS")
    if shots:
        pathlib.Path(shots).mkdir(parents=True, exist_ok=True)
    script = tmp_path / "run.js"
    script.write_text(BROWSER)
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({"pages": files, "root": str(ROOT), "shots": shots}))
    run = subprocess.run([node, str(script), str(cfg)], capture_output=True, text=True, timeout=900, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    seen = json.loads(run.stdout)
    rows = 0
    for where, m in seen.items():
        assert m["fits"], (where, "page wider than the screen")
        for row in m["rows"]:
            if not row["phase"]:
                continue
            rows += 1
            assert row["below"] and row["sameLeft"] and row["lines"] == 1 and row["oneLine"] and row["inside"], (where, row)
            assert row["align"] != "right", (where, row)
    assert rows > 100  # the proof diseases do have trial rows


def test_af1_s_right_alignment_is_gone():
    css = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    line = next(l for l in css.splitlines() if l.startswith(".study-row .phase-t{"))
    assert "text-align:right" not in line and "white-space:nowrap" in line
