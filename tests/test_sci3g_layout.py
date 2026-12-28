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
import re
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
      const crop = document.querySelector(".ps-crop") || pic;
      function textBox(el) {
        if (!el) return null;
        const range = document.createRange();
        range.selectNodeContents(el);
        const rects = [...range.getClientRects()];
        const r = rects[0] || range.getBoundingClientRect();
        return { t: r.top, b: r.bottom, l: r.left, r: r.right };
      }
      const heads = [...document.querySelectorAll(".sci-head")].map(head => {
        const h = head.querySelector("h3");
        const link = head.querySelector(".sci-more-link");
        return {
          heading: h ? h.textContent.trim() : "",
          link: link ? link.textContent.trim() : "",
          h: textBox(h),
          a: textBox(link),
          sameLine: !!(h && link && link.getBoundingClientRect().top < h.getBoundingClientRect().bottom - 1),
        };
      }).filter(one => one.link);
      const sites = [...document.querySelectorAll(".sci-site")].filter(r => r.querySelector(".sci-site-acids")).map(r => {
        const name = r.querySelector(".sci-site-name").getBoundingClientRect();
        const acids = r.querySelector(".sci-site-acids").getBoundingClientRect();
        const sheet = document.querySelector(".sci-sheet").getBoundingClientRect();
        return { gap: acids.left - name.right, acidsRight: acids.right, sheetRight: sheet.right, nameLeft: name.left };
      });
      const acidsHead = document.querySelector(".sci-acids-lab");
      const firstAcids = document.querySelector(".sci-site-acids");
      const idLink = document.querySelector(".sci-table td:first-child a");
      const printBtn = document.querySelector(".sci3g-actions .new-search, #page-actions .new-search");
      const view3d = document.querySelector("#shape-3d-open");
      const viewFace = document.querySelector("#shape-3d-open .s3d-face") || view3d;
      return {
        name, width, mode,
        tiles, kickers, tissues, tableRows, heads, sites,
        acidsHead: acidsHead && firstAcids ? {
          headLeft: acidsHead.getBoundingClientRect().left,
          acidsLeft: firstAcids.getBoundingClientRect().left,
          headAlign: getComputedStyle(acidsHead).textAlign,
        } : null,
        idTap: idLink ? idLink.getBoundingClientRect().height : 0,
        caption: box(document.querySelector(".ps figcaption")),
        crop: box(crop),
        view3d: box(view3d),
        viewFace: viewFace ? {
          border: getComputedStyle(viewFace).borderTopWidth,
          radius: getComputedStyle(viewFace).borderTopLeftRadius,
          minH: viewFace.getBoundingClientRect().height,
        } : null,
        printBtn: printBtn && printBtn.getBoundingClientRect().height ? {
          t: printBtn.getBoundingClientRect().top,
          b: printBtn.getBoundingClientRect().bottom,
          border: getComputedStyle(printBtn).borderTopWidth,
          radius: getComputedStyle(printBtn).borderTopLeftRadius,
          h: printBtn.getBoundingClientRect().height,
        } : null,
        newSearch: box(document.querySelector("#page-actions .new-search")),
        scrollWidth: document.documentElement.scrollWidth,
        clientWidth: document.documentElement.clientWidth,
        headBottom: box(document.querySelector(".prot-head")),
        actions: box(document.querySelector(".sci3g-actions")) && document.querySelector(".sci3g-actions").getBoundingClientRect().height
          ? box(document.querySelector(".sci3g-actions"))
          : box(document.querySelector("#page-actions")),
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


def test_picture_box_is_fixed_in_the_served_html_and_sci3g_has_no_frame_loop(science_on):
    page = _page(HTR3A)
    # SCI3g must not scan the canvas or resize the box after load.
    assert "getImageData" not in page
    assert "n++<720" not in page
    assert "SCI3G_JS" not in page
    pic = re.search(r'<div class="ps-pic"[^>]*>', page)
    assert pic, "HTR3A's header has a picture box"
    tag = pic.group(0)
    assert "width:" in tag and "height:" in tag, tag
    # The still is cropped from the same box, in the HTML, so scripts off matches scripts on.
    assert "--sci3g-w:" in tag and "--sci3g-h:" in tag, tag


def test_science_layout_at_1440_390_and_320(tmp_path, science_on):
    node = _node()
    drawn = {
        "htr3a": (_page(HTR3A), [1440, 390, 320], ["light", "dark"]),
        "lamb4": (_page(LAMB4), [1440, 390], ["light"]),
        "erbb2": (r2.erbb2_page(tab="science"), [1440, 390], ["light"]),
        "dpm1": (_page({
            "symbol": "DPM1", "id": "ENSG00000000419", "uniprot": "O60762", "slug": "dpm1",
            "name": "dolichyl-phosphate mannosyltransferase subunit 1, catalytic",
            "sentence": "Catalytic subunit of the dolichol-phosphate mannose synthase complex.",
        }), [1440, 390], ["light"]),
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

        if seen["caption"] and seen["uniprot"] and seen["actions"]:
            # Name, full name, description, caption, buttons, tabs.
            assert seen["caption"]["t"] >= seen["uniprot"]["b"] - 1, (where, seen["caption"], seen["uniprot"])
            assert seen["actions"]["t"] >= seen["caption"]["b"] - 1, (where, seen["actions"], seen["caption"])
            assert seen["caption"]["l"] <= seen["uniprot"]["l"] + 2, (where, seen["caption"], seen["uniprot"])
        elif seen["uniprot"] and seen["actions"] and seen["width"] >= 541:
            gap = seen["actions"]["t"] - seen["uniprot"]["b"]
            assert gap <= 28, (where, gap, seen["uniprot"], seen["actions"])

        if seen["name"] == "htr3a" and seen["drawn"] and seen["zoom"] and seen["pic"]:
            drawn_box, zoom, pic = seen["drawn"], seen["zoom"], seen["pic"]
            crop = seen["crop"] or pic
            if seen["width"] >= 1440:
                # Button stays on the drawing's corner: the cropped box is the drawing.
                assert abs(zoom["b"] - pic["b"]) <= 2, (where, zoom, pic)
                assert abs(zoom["r"] - pic["r"]) <= 2, (where, zoom, pic)
                assert pic["h"] < 180, (where, pic)
            if seen["width"] <= 390:
                # Phone: the drawing is at least 56px tall, and the zoom sits beside it.
                assert crop["h"] >= 56, (where, crop)
                overlap_w = min(zoom["r"], crop["r"]) - max(zoom["l"], crop["l"])
                overlap_h = min(zoom["b"], crop["b"]) - max(zoom["t"], crop["t"])
                assert overlap_w <= 1 or overlap_h <= 1, (where, zoom, crop)
            assert drawn_box["b"] > crop["t"] + 4 and drawn_box["t"] < crop["b"] - 4, (where, drawn_box, crop)
            assert drawn_box["t"] >= crop["t"] - 2 and drawn_box["b"] <= crop["b"] + 2, (where, drawn_box, crop)

        if seen["name"] in ("htr3a", "erbb2") and seen["view3d"] and seen["pic"] and seen["actions"]:
            if seen["width"] >= 1440:
                # View in 3D stays under the drawing, not on the Print row.
                assert seen["view3d"]["t"] >= seen["pic"]["b"] - 2, (where, seen["view3d"], seen["pic"])
                assert abs(seen["view3d"]["r"] - seen["pic"]["r"]) <= 8, (where, seen["view3d"], seen["pic"])
                assert seen["view3d"]["b"] <= seen["actions"]["t"] + 4, (where, seen["view3d"], seen["actions"])
            if seen["width"] <= 390 and seen["printBtn"]:
                # View in 3D joins Print, Share and New search, in that row's button style.
                assert seen["view3d"]["l"] < seen["pic"]["l"] - 4, (where, seen["view3d"], seen["pic"])
                assert seen["view3d"]["t"] >= seen["actions"]["t"] - 2, (where, seen["view3d"], seen["actions"])
                assert seen["view3d"]["t"] <= seen["actions"]["b"] + 2, (where, seen["view3d"], seen["actions"])
                assert seen["viewFace"]["border"] == seen["printBtn"]["border"], (where, seen["viewFace"], seen["printBtn"])
                assert seen["viewFace"]["minH"] >= 44, (where, seen["viewFace"])
        if seen["name"] == "htr3a" and seen["width"] >= 1440:
            head = seen["headBottom"]
            pic = seen["pic"]
            # The description uses the width left beside the cropped drawing.
            assert head and pic and head["w"] + pic["w"] >= 700, (where, head, pic)
            assert head["w"] > 516, (where, head)

        if seen["name"] == "htr3a" and seen["tableRows"] and seen["width"] >= 1440:
            for row in seen["tableRows"]:
                assert row["h"] <= 36, (where, row)
                assert row["methodLeft"] - row["idRight"] <= 24, (where, row)
                assert row["acidsLeft"] - row["methodRight"] <= 28, (where, row)
                assert row["tableWidth"] < 420, (where, row)
        if seen["name"] == "htr3a" and seen["width"] <= 390 and seen["idTap"]:
            assert seen["idTap"] >= 44, (where, seen["idTap"])

        for head in seen["heads"]:
            if not head["sameLine"] or not head["h"] or not head["a"]:
                continue
            assert head["sameLine"], (where, head)
            assert abs(head["h"]["b"] - head["a"]["b"]) <= 3, (where, head)

        if seen["sites"]:
            for site in seen["sites"]:
                assert site["gap"] <= 28, (where, site)
                if seen["width"] >= 1440:
                    assert site["sheetRight"] - site["acidsRight"] >= 40, (where, site)
            if seen["acidsHead"]:
                assert abs(seen["acidsHead"]["headLeft"] - seen["acidsHead"]["acidsLeft"]) <= 4, (where, seen["acidsHead"])
                assert seen["acidsHead"]["headAlign"] in ("left", "start"), (where, seen["acidsHead"])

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


PHONE_HEAD_PROBE = r"""
const { chromium } = require("playwright");
const fs = require("fs");
const pages = JSON.parse(fs.readFileSync(process.argv[1], "utf-8"));
(async () => {
  const browser = await chromium.launch();
  const out = [];
  for (const one of pages) for (const width of one.widths) {
    const ctx = await browser.newContext({ viewport: { width, height: width <= 390 ? 844 : 1100 }, deviceScaleFactor: 1 });
    const tab = await ctx.newPage();
    await tab.route("**/*", r => {
      const url = new URL(r.request().url());
      if (url.host !== "moonlight.test") return r.abort();
      if (url.pathname === "/protein/" + one.name) return r.fulfill({ contentType: "text/html", body: fs.readFileSync(one.file, "utf-8") });
      return r.abort();
    });
    await tab.goto("http://moonlight.test/protein/" + one.name, { waitUntil: "load" });
    if (await tab.$("#tab-science")) await tab.click("#tab-science");
    await tab.waitForTimeout(200);
    out.push(await tab.evaluate(({ name, width }) => {
      const box = el => {
        if (!el) return null;
        const r = el.getBoundingClientRect();
        return { t: r.top, b: r.bottom, l: r.left, r: r.right, w: r.width };
      };
      return {
        name, width,
        kind: box(document.querySelector("#kind")),
        title: box(document.querySelector("#protein-title")),
        full: box(document.querySelector("#full-name")),
        uniprot: box(document.querySelector("#uniprot")),
        caption: box(document.querySelector(".ps figcaption")),
        pic: box(document.querySelector(".ps-pic")),
        tabs: box(document.querySelector("#tabs")),
      };
    }, { name: one.name, width }));
    await ctx.close();
  }
  console.log(JSON.stringify(out));
  await browser.close();
})();
"""


def test_phone_header_keeps_only_the_name_beside_the_drawing(tmp_path, science_on):
    """At 390 and 320, only PROTEIN and the name sit beside the drawing. Full name, description and caption use the full width."""
    node = _node()
    drawn = {
        "erbb2": (r2.erbb2_page(tab="science"), [1440, 390, 320]),
        "lamb4": (_page(LAMB4), [390, 320]),
        "dpm1": (_page({
            "symbol": "DPM1", "id": "ENSG00000000419", "uniprot": "O60762", "slug": "dpm1",
            "name": "dolichyl-phosphate mannosyltransferase subunit 1, catalytic",
            "sentence": "Catalytic subunit of the dolichol-phosphate mannose synthase complex.",
        }), [390]),
    }
    files = []
    for name, (page, widths) in drawn.items():
        file = tmp_path / f"{name}.html"
        file.write_text(page, encoding="utf-8")
        files.append({"name": name, "file": str(file), "widths": widths})
    config = tmp_path / "pages.json"
    config.write_text(json.dumps(files), encoding="utf-8")
    run = subprocess.run([node, "-e", PHONE_HEAD_PROBE, str(config)], capture_output=True, text=True,
                         timeout=120, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    for seen in json.loads(run.stdout):
        where = (seen["name"], seen["width"])
        tabs = seen["tabs"]
        if seen["name"] == "dpm1":
            assert seen["pic"] is None, where
            assert seen["full"]["w"] >= tabs["w"] - 8, (where, seen["full"], tabs)
            continue
        if seen["width"] >= 1440:
            # Desktop stays: the description keeps the column beside the drawing.
            assert seen["uniprot"]["r"] <= seen["pic"]["l"] + 2, (where, seen["uniprot"], seen["pic"])
            continue
        assert seen["title"]["r"] <= seen["pic"]["l"] + 2, (where, seen["title"], seen["pic"])
        assert seen["kind"]["r"] <= seen["pic"]["l"] + 2, (where, seen["kind"], seen["pic"])
        row_bottom = max(seen["title"]["b"], seen["pic"]["b"])
        for part in ("full", "uniprot", "caption"):
            box = seen[part]
            assert box, (where, part)
            assert box["t"] >= row_bottom - 2, (where, part, box, row_bottom)
            assert box["w"] >= tabs["w"] - 8, (where, part, box, tabs)
            assert abs(box["l"] - tabs["l"]) <= 4, (where, part, box, tabs)


PATHS_PROBE = r"""
const { chromium } = require("playwright");
const fs = require("fs");
const pageFile = process.argv[1];
(async () => {
  const browser = await chromium.launch();
  const out = [];
  for (const width of [1440, 390]) {
    const ctx = await browser.newContext({ viewport: { width, height: width <= 390 ? 844 : 1100 }, deviceScaleFactor: 1 });
    const tab = await ctx.newPage();
    await tab.route("**/*", r => {
      const url = new URL(r.request().url());
      if (url.host !== "moonlight.test") return r.abort();
      if (url.pathname === "/protein/erbb2") return r.fulfill({ contentType: "text/html", body: fs.readFileSync(pageFile, "utf-8") });
      return r.abort();
    });
    await tab.goto("http://moonlight.test/protein/erbb2", { waitUntil: "load" });
    await tab.click("#tab-science");
    await tab.waitForTimeout(200);
    out.push(await tab.evaluate((width) => {
      function textBox(el) {
        const range = document.createRange();
        range.selectNodeContents(el);
        const rects = [...range.getClientRects()];
        const r = rects[0] || range.getBoundingClientRect();
        return { t: r.top, b: r.bottom };
      }
      const summary = document.querySelector(".sci-paths-all > summary");
      const heading = summary && summary.querySelector("span");
      const link = summary && summary.querySelector(".sci-more-link");
      return {
        width,
        heading: heading ? heading.textContent.trim() : "",
        link: link ? link.textContent.trim() : "",
        h: heading ? textBox(heading) : null,
        a: link ? textBox(link) : null,
      };
    }, width));
    await ctx.close();
  }
  console.log(JSON.stringify(out));
  await browser.close();
})();
"""


def test_pathways_show_all_sits_on_the_heading_baseline(tmp_path, science_on):
    """Show all {n} sits on the Pathways heading's baseline at 1440 and 390, like All 63 and More."""
    node = _node()
    page = tmp_path / "erbb2.html"
    page.write_text(r2.erbb2_page(tab="science"), encoding="utf-8")
    run = subprocess.run([node, "-e", PATHS_PROBE, str(page)], capture_output=True, text=True,
                         timeout=60, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    for seen in json.loads(run.stdout):
        assert seen["heading"] == "Pathways", seen
        assert seen["link"].startswith("Show all "), seen
        assert seen["h"] and seen["a"], seen
        assert abs(seen["h"]["b"] - seen["a"]["b"]) <= 3, seen

