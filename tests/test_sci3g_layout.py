"""Ticket SCI3g (MAIN 18). One layout pass on the For scientists tab.

EXAMPLE: HTR3A's For scientists tab, at 1440 and 390, light and dark. The fourth tile's
label sits on the same bottom line as the other three. Print sits directly under the
UniProt sentence. The zoom button sits on the drawing's corner. The structures table
reads as one line a row. Left labels line up with the first line of their block. Tissue
names sit next to their level. One pathway uses the same row as a folded list's rows.
Empty-state sentences stay, and so do the signed headings above them.

Cautions and the safety line stay word for word. No sideways scroll at 390 and 320.
Print still shows the sheet. No network.
"""

import json
import os
import pathlib
import shutil
import subprocess

import pytest

import test_r2protein_protein_page as r2
import test_sci3a_science_tab as sci3a
from moonlight import hpa_tissue, protein_page, protein_science, science_box

ROOT = pathlib.Path(__file__).resolve().parent.parent

COUNTS_CAUTION = sci3a.COUNTS_CAUTION
RNA_CAUTION = sci3a.RNA_CAUTION
SAFETY_LINE = sci3a.SAFETY_LINE

HTR3A = {
    "symbol": "HTR3A",
    "id": "ENSG00000166736",
    "uniprot": "P46098",
    "slug": "htr3a",
    "name": "5-hydroxytryptamine receptor 3A",
    "sentence": ("Forms serotonin (5-hydroxytryptamine/5-HT3)-activated cation-selective channel "
                 "complexes, which when activated cause fast, depolarizing responses in neurons."),
}
LAMB4 = {
    "symbol": "LAMB4",
    "id": "ENSG00000091128",
    "uniprot": "A4D0S4",
    "slug": "lamb4",
    "name": "laminin subunit beta 4",
    "sentence": "Binding to cells via a high affinity receptor, laminin is thought to mediate the attachment.",
}


@pytest.fixture
def science_on(monkeypatch):
    monkeypatch.setenv(protein_science.SETTING, "1")
    monkeypatch.setenv("PROTEIN_PAGES_ENABLED", "1")
    monkeypatch.setenv("HPA_TISSUE_ENABLED", "1")
    monkeypatch.setenv("CLINGEN_VALIDITY_ENABLED", "1")


def _page(spec):
    row = r2._row(spec["symbol"], uniprot_id=spec["uniprot"], name=spec["name"], sentence=spec["sentence"])
    row["id"] = spec["id"]
    row["slug"] = spec["slug"]
    return protein_page.render(row, r2.RECORD, medicines=r2._Medicines([]), pages=r2._Pages([]),
                               tab="science")


def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


PROBE = r"""
const { chromium } = require("playwright");
const fs = require("fs");
const pages = JSON.parse(fs.readFileSync(process.argv[1], "utf-8"));

function box(el) {
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { t: r.top, b: r.bottom, l: r.left, r: r.right, w: r.width, h: r.height };
}

function drawnBounds(canvas) {
  if (!canvas || !canvas.width) return null;
  const d = canvas.width / canvas.clientWidth;
  const g = canvas.getContext("2d");
  const img = g.getImageData(0, 0, canvas.width, canvas.height).data;
  let minX = canvas.width, minY = canvas.height, maxX = 0, maxY = 0, n = 0;
  for (let y = 0; y < canvas.height; y++) for (let x = 0; x < canvas.width; x++) {
    const i = (y * canvas.width + x) * 4;
    if (img[i + 3] > 20) {
      n++;
      if (x < minX) minX = x;
      if (y < minY) minY = y;
      if (x > maxX) maxX = x;
      if (y > maxY) maxY = y;
    }
  }
  if (!n) return null;
  const cr = canvas.getBoundingClientRect();
  return { t: cr.top + minY / d, b: cr.top + maxY / d, l: cr.left + minX / d, r: cr.left + maxX / d };
}

(async () => {
  const browser = await chromium.launch();
  const out = [];
  for (const one of pages) for (const width of one.widths) for (const mode of one.modes) {
    const ctx = await browser.newContext({
      viewport: { width, height: width <= 390 ? 844 : 1100 },
      deviceScaleFactor: 1,
      colorScheme: mode === "dark" ? "dark" : "light",
    });
    await ctx.route("**/*", r => {
      const url = new URL(r.request().url());
      if (url.host !== "moonlight.test") return r.abort();
      if (url.pathname === "/protein/" + one.name) {
        return r.fulfill({ contentType: "text/html", body: fs.readFileSync(one.file, "utf-8") });
      }
      return r.abort();
    });
    const tab = await ctx.newPage();
    await tab.goto("http://moonlight.test/protein/" + one.name, { waitUntil: "load" });
    await tab.evaluate((mode) => {
      document.documentElement.setAttribute("data-mode", mode === "dark" ? "dark" : "light");
    }, mode);
    if (await tab.$("#tab-science")) await tab.click("#tab-science");
    await tab.waitForTimeout(400);
    const seen = await tab.evaluate(({ name, width, mode }) => {
      function box(el) {
        if (!el) return null;
        const r = el.getBoundingClientRect();
        return { t: r.top, b: r.bottom, l: r.left, r: r.right, w: r.width, h: r.height };
      }
      function drawnBounds(canvas) {
        if (!canvas || !canvas.width) return null;
        const d = canvas.width / Math.max(1, canvas.clientWidth);
        const g = canvas.getContext("2d");
        const img = g.getImageData(0, 0, canvas.width, canvas.height).data;
        let minX = canvas.width, minY = canvas.height, maxX = 0, maxY = 0, n = 0;
        for (let y = 0; y < canvas.height; y++) for (let x = 0; x < canvas.width; x++) {
          const i = (y * canvas.width + x) * 4;
          if (img[i + 3] > 20) {
            n++;
            if (x < minX) minX = x;
            if (y < minY) minY = y;
            if (x > maxX) maxX = x;
            if (y > maxY) maxY = y;
          }
        }
        if (!n) return null;
        const cr = canvas.getBoundingClientRect();
        return { t: cr.top + minY / d, b: cr.top + maxY / d, l: cr.left + minX / d, r: cr.left + maxX / d };
      }
      const tiles = [...document.querySelectorAll("#tabs .tile")].map(t => ({
        id: t.id,
        labBottom: t.querySelector(".lab").getBoundingClientRect().bottom,
        tileBottom: t.getBoundingClientRect().bottom,
        tileTop: t.getBoundingClientRect().top,
        dot: !!t.querySelector(".sci-dot"),
        glow: getComputedStyle(t).boxShadow,
      }));
      const kickers = [...document.querySelectorAll(".sci-kicker")].map(k => {
        const row = k.closest(".sci-row");
        const first = row.querySelector(".sci-body h3, .sci-body .sci-size");
        return {
          text: k.textContent.trim(),
          kTop: k.getBoundingClientRect().top,
          fTop: first ? first.getBoundingClientRect().top : null,
        };
      });
      const tissues = [...document.querySelectorAll(".sci-site")].filter(r => r.querySelector(".sci-tissues")).map(r => {
        const level = r.querySelector(".sci-level").getBoundingClientRect();
        const list = r.querySelector(".sci-tissues").getBoundingClientRect();
        return { gap: list.left - level.right, listLeft: list.left, levelRight: level.right, stacked: list.top >= level.bottom - 1 };
      });
      const table = document.querySelector(".sci-table");
      const tableRows = table ? [...table.querySelectorAll("tr")].slice(1).map(tr => {
        const cells = [...tr.children].map(td => td.getBoundingClientRect());
        return {
          h: tr.getBoundingClientRect().height,
          idRight: cells[0] ? cells[0].right : 0,
          methodLeft: cells[1] ? cells[1].left : 0,
          methodRight: cells[1] ? cells[1].right : 0,
          acidsLeft: cells[2] ? cells[2].left : 0,
          tableRight: table.getBoundingClientRect().right,
          tableWidth: table.getBoundingClientRect().width,
        };
      }) : [];
      const path = document.querySelector(".sci-paths a");
      const pathStyle = path ? getComputedStyle(path) : null;
      const canvas = document.querySelector("canvas.ps-live");
      const zoom = document.querySelector(".ps-open");
      const pic = document.querySelector(".ps-pic");
      return {
        name, width, mode,
        tiles, kickers, tissues, tableRows,
        scrollWidth: document.documentElement.scrollWidth,
        clientWidth: document.documentElement.clientWidth,
        headBottom: box(document.querySelector(".prot-head")),
        actions: box(document.querySelector("#page-actions")),
        uniprot: box(document.querySelector("#uniprot")),
        descWidth: document.querySelector("#uniprot") ? document.querySelector("#uniprot").getBoundingClientRect().width : 0,
        heroWidth: document.querySelector(".prot-hero") ? document.querySelector(".prot-hero").getBoundingClientRect().width : 0,
        shape: box(document.querySelector(".prot-shape")),
        pic: box(pic),
        zoom: box(zoom),
        drawn: drawnBounds(canvas),
        path: path ? {
          deco: pathStyle.textDecorationLine,
          display: pathStyle.display,
          minH: parseFloat(pathStyle.minHeight) || 0,
          h: path.getBoundingClientRect().height,
        } : null,
        empty: [...document.querySelectorAll(".sci-empty")].map(p => p.textContent.trim()),
        structuresHead: [...document.querySelectorAll(".sci-block h3")].map(h => h.textContent.trim()),
        sheet: !!document.querySelector(".sci-sheet"),
        safety: document.body.innerText,
      };
    }, { name: one.name, width, mode });

    await tab.emulateMedia({ media: "print" });
    seen.printSheet = await tab.evaluate(() => {
      const sheet = document.querySelector(".sci-sheet");
      if (!sheet) return { shown: false };
      const s = getComputedStyle(sheet);
      return { shown: s.display !== "none" && sheet.getBoundingClientRect().height > 0, text: sheet.innerText.slice(0, 80) };
    });
    out.push(seen);
    await ctx.close();
  }
  console.log(JSON.stringify(out));
  await browser.close();
})();
"""


def test_cautions_and_safety_line_are_unchanged(science_on):
    page = _page(HTR3A)
    sheet = r2._text(r2._element(page, "science"))
    assert science_box.COUNTS_SMALL == COUNTS_CAUTION
    assert hpa_tissue.SMALL_PRINT == RNA_CAUTION
    assert COUNTS_CAUTION in sheet
    assert RNA_CAUTION in sheet
    assert SAFETY_LINE in page
    assert "UniProt lists no binding site for HTR3A." in sheet
    lamb4 = r2._text(r2._element(_page(LAMB4), "science"))
    assert "UniProt lists no lab-measured structure for LAMB4." in lamb4
    assert "UniProt lists no binding site for LAMB4." in lamb4
    # Signed headings stay: dropping them is not this ticket's call.
    assert "Structures measured in a lab" in lamb4
    assert "Binding sites" in lamb4
    assert "Binding sites" in sheet


def test_science_layout_at_1440_390_and_320(tmp_path, science_on):
    node = _node()
    drawn = {
        "htr3a": (_page(HTR3A), [1440, 390, 320], ["light", "dark"]),
        "lamb4": (_page(LAMB4), [1440, 390], ["light"]),
        "erbb2": (r2.erbb2_page(tab="science"), [1440], ["light"]),
    }
    files = []
    for name, (page, widths, modes) in drawn.items():
        file = tmp_path / f"{name}.html"
        file.write_text(page, encoding="utf-8")
        files.append({"name": name, "file": str(file), "widths": widths, "modes": modes})
    config = tmp_path / "pages.json"
    config.write_text(json.dumps(files), encoding="utf-8")
    env = os.environ.copy()
    run = subprocess.run([node, "-e", PROBE, str(config)], capture_output=True, text=True,
                         timeout=180, cwd=str(ROOT), env=env)
    assert run.returncode == 0, run.stderr[-3000:]
    for seen in json.loads(run.stdout):
        where = (seen["name"], seen["width"], seen["mode"])
        if seen["width"] in (390, 320):
            assert seen["scrollWidth"] <= seen["clientWidth"] + 1, where
        assert seen["printSheet"]["shown"], where
        assert SAFETY_LINE in seen["safety"], where

        labs = {t["id"]: t for t in seen["tiles"]}
        science = labs["tab-science"]
        assert science["dot"], where
        assert "233, 180, 91" in science["glow"] or "233,180,91" in science["glow"].replace(" ", ""), where
        same_row = [t for t in seen["tiles"] if abs(t["tileTop"] - science["tileTop"]) < 2]
        for tile in same_row:
            assert abs(tile["labBottom"] - science["labBottom"]) <= 2, (where, tile, science)

        if seen["uniprot"] and seen["actions"] and seen["width"] >= 541:
            gap = seen["actions"]["t"] - seen["uniprot"]["b"]
            assert gap <= 28, (where, gap, seen["uniprot"], seen["actions"])
            if seen["shape"] and seen["shape"]["h"] > (seen["headBottom"]["h"] + 40):
                assert seen["actions"]["t"] < seen["shape"]["b"] - 8, (where, seen["actions"], seen["shape"])

        if seen["name"] == "htr3a" and seen["drawn"] and seen["zoom"] and seen["pic"]:
            drawn_box, zoom, pic = seen["drawn"], seen["zoom"], seen["pic"]
            # Button stays on the drawing's corner: the cropped box is the drawing, so the
            # button sits on that box, and the drawing fills it.
            assert abs(zoom["b"] - pic["b"]) <= 2, (where, zoom, pic)
            assert abs(zoom["r"] - pic["r"]) <= 2, (where, zoom, pic)
            assert drawn_box["b"] >= pic["t"] + 8, (where, drawn_box, pic)
            assert pic["h"] < 180, (where, pic)
        if seen["name"] == "htr3a" and seen["width"] >= 1440:
            head = seen["headBottom"]
            pic = seen["pic"]
            # The description uses the width left beside the cropped drawing.
            assert head and pic and head["w"] + pic["w"] >= 700, (where, head, pic)
            assert head["w"] > 516, (where, head)

        if seen["name"] == "htr3a" and seen["tableRows"] and seen["width"] >= 1440:
            for row in seen["tableRows"]:
                assert row["h"] <= 48, (where, row)
                assert row["methodLeft"] - row["idRight"] <= 24, (where, row)
                assert row["acidsLeft"] - row["methodRight"] <= 28, (where, row)
                assert row["tableWidth"] < 420, (where, row)

        # Left labels exist as a left column above 640px; on a phone the row stacks.
        if seen["width"] > 640:
            for kicker in seen["kickers"]:
                if kicker["fTop"] is None:
                    continue
                assert abs(kicker["kTop"] - kicker["fTop"]) <= 4, (where, kicker)

        if seen["width"] >= 1440:
            for tissue in seen["tissues"]:
                if tissue["stacked"]:
                    continue
                assert tissue["gap"] <= 20, (where, tissue)

        if seen["name"] == "htr3a" and seen["path"]:
            assert seen["path"]["display"] == "flex", (where, seen["path"])
            assert seen["path"]["minH"] >= 44 or seen["path"]["h"] >= 44, (where, seen["path"])
            assert "underline" not in seen["path"]["deco"], (where, seen["path"])

        if seen["name"] == "lamb4":
            assert any("no lab-measured structure" in line for line in seen["empty"]), where
            assert any("no binding site" in line for line in seen["empty"]), where
            assert "Structures measured in a lab" in seen["structuresHead"], where
            assert "Binding sites" in seen["structuresHead"], where
