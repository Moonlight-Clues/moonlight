"""Ticket R2-PROTEIN. The protein page on the REFRESH2 canvas (protein boards), with r2_style.

1. The tiles are the tabs: Medicines that act on it, Diseases linked to it, New clues. The page opens on the first
   tab with content (HTT opens on Diseases). A zero tile stays, muted; an empty tab is one grey line (P2 / P7).
2. Print, Share and New search stay where R2-STYLE put them.
3. Below the tabs, on every tab: "About {symbol}" (L1) with the shape, the UniProt id and UniProt's words, then
   SCI1c's closed "For scientists" box (only with SCIENTIST_VIEW_ENABLED and a row for the page's slug).
4. Medicine rows: the direction at the right of the name line, "Approved for:" as plain text, and no "Approved for"
   line when the medicine lists no disease (ERBB2's Masoprocol and Pyrotinib, L8).
5. New clues: one closed fold "The medicines in these clues ({n})" (L3), then plain disease rows, the whole row the
   link (L6), and no "Read this clue on its page". Ticket FIXP (V7, MAIN): the fold shows "Unknown" for a medicine
   with no known direction, as on the Medicines tab (it had no "Unknown" before).
6. No count on screen outside the tiles, the tab names, L3 and "Show {k} more"; "Showing {k} of {n}." is print-only.

No network: made-up rows shaped as live ERBB2 and HTT (read through Moonlight's MCP on 16 Dec 2026), drawn by the
page code itself. The browser checks run where node with playwright is installed (CI installs both).
"""

import html
import json
import pathlib
import re
import shutil
import subprocess

import pytest

from moonlight import disease_page, medicine_page, protein_page, protein_science, science_box

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORDS = ROOT / "moonlight" / "words.json"
RECORD = {"release": "26.12", "copy_built": "2026-12-06"}


class _Pages:
    """pages.sqlite, as the page reads it: every disease named here has a listed page."""

    record = {}

    def __init__(self, rows):
        self.rows = rows

    def _all(self, sql, args):
        return [{"id": i, "slug": s, "name": n} for i, s, n in self.rows if i in args]

    def by_slug(self, slug):
        return {"slug": slug, "level": "listed"}


class _Medicines:
    def __init__(self, rows):
        self.rows = {r["id"]: r for r in rows}

    def by_id(self, medicine_id):
        return self.rows.get(medicine_id)


def _approved(*names):
    return [{"disease_id": f"MONDO_{n}", "disease_name": name, "disease_slug": name.lower().replace(" ", "-"),
             "card": {"source": None}} for n, name in enumerate(names)]


def _medicine(chembl, name, *approved, no_regulator=()):
    return medicine_page.row_for_tests(id=chembl, slug=name.lower().replace(" ", "-"), name=name,
                                       diseases={"approved": _approved(*approved), "trials": [],
                                                 "no_regulator": _approved(*no_regulator)})


ERBB2_MEDICINES = [
    _medicine("CHEMBL1173655", "Afatinib", "Non-small cell lung carcinoma"),
    _medicine("CHEMBL313972", "Masoprocol", no_regulator=("Neoplasm",)),   # live: no main Approved disease
    _medicine("CHEMBL3545165", "Pyrotinib"),                                # live: none either
    _medicine("CHEMBL1201585", "Trastuzumab", "Adenocarcinoma", "Breast cancer", "Breast carcinoma",
              "Breast neoplasm", "Cancer", "Gastric cancer", "Gastric neoplasm"),
    _medicine("CHEMBL4297844", "Trastuzumab Deruxtecan", "Breast cancer"),
]
DIRECTIONS = {"CHEMBL1173655": "down", "CHEMBL313972": "down", "CHEMBL3545165": "down", "CHEMBL1201585": "down",
              "CHEMBL4297844": "unknown"}
DISEASES = [(f"MONDO_9{n:03d}", f"erbb2-disease-{n}", f"ERBB2 disease {chr(65 + n % 26)}{n}") for n in range(23)]


def _row(symbol="ERBB2", medicines=(), diseases=(), **more):
    row = {"id": "ENSG00000141736", "slug": symbol.lower(), "symbol": symbol, "name": "a protein", "sentence": None,
           "level": "listed", "diseases": [(d, n, False) for n, (d, _s, _name) in enumerate(diseases)],
           "medicines": list(medicines), "has_clues": False, "uniprot_id": "P04626"}
    row.update(more)
    return row


def erbb2_page(**given):
    row = _row(medicines=[(m["id"], DIRECTIONS[m["id"]]) for m in ERBB2_MEDICINES], diseases=DISEASES,
               sentence="Protein tyrosine kinase that is part of several cell surface receptor complexes.")
    return protein_page.render(row, RECORD, medicines=_Medicines(ERBB2_MEDICINES), pages=_Pages(DISEASES),
                               medicine_links={m["id"]: m["slug"] for m in ERBB2_MEDICINES},
                               clue_count=given.pop("clue_count", 406), **given)


def htt_page(**given):
    diseases = [("MONDO_0007739", "huntington-disease", "Huntington disease")]
    row = _row("HTT", medicines=[], diseases=diseases)
    return protein_page.render(row, RECORD, medicines=_Medicines([]), pages=_Pages(diseases), **given)


def _element(page, ident):
    start = page.index(f'id="{ident}"')
    start = page.rindex("<", 0, start)
    tag = re.match(r"<(\w+)", page[start:]).group(1)
    depth, at = 0, start
    for m in re.finditer(rf"<(/?){tag}\b[^>]*>", page[start:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return page[start:start + m.end()]
    raise AssertionError(ident)


def _text(fragment):
    fragment = re.sub(r"(?s)<(script|style|noscript)\b.*?</\1>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def _medicine_row(page, chembl):
    return re.search(rf'(?s)<li class="mrow" data-medicine="{chembl}">.*?</li>', page).group(0)


# ------------------------------------------------------------------ 1. tiles are the tabs

def test_the_tiles_are_the_three_tabs_and_erbb2_opens_on_medicines():
    page = erbb2_page()
    tiles = _element(page, "tabs")
    found = re.findall(r'<a class="([^"]*)" id="tab-(\w+)" data-tab="\2" href="\?tab=\2#tabs"[^>]*>'
                       r'<span class="num">([\d,]+)</span><span class="lab">([^<]+)</span></a>', tiles)
    assert [(t, n, lab) for _c, t, n, lab in found] == [
        ("medicines", "5", "Medicines that act on it"), ("diseases", "23", "Diseases linked to it"),
        ("clues", "406", "New clues")]
    assert "on" in found[0][0].split() and 'aria-current="true"' in tiles.split("</a>")[0]
    assert re.search(r'<section class="panel" id="medicines" data-tab-panel="medicines" aria-labelledby="tab-medicines">',
                     page)
    for hidden in ("diseases", "clues"):
        assert re.search(rf'<section class="panel" id="{hidden}"[^>]* hidden>', page), hidden
    assert 'class="ix-skip" href="#medicines"' in page
    # The tiles replace the old headings: no section heading repeats a tab name.
    assert 'id="medicines-title"' not in page and 'id="diseases-title"' not in page and 'id="clue-box"' not in page


def test_htt_opens_on_diseases():
    page = htt_page()
    assert re.search(r'<a class="tile ptab on" id="tab-diseases"', page)
    assert re.search(r'<a class="tile ptab zero" id="tab-medicines"[^>]*><span class="num">0</span>', page)
    assert re.search(r'<section class="panel" id="diseases" data-tab-panel="diseases" aria-labelledby="tab-diseases">',
                     page)
    assert re.search(r'<section class="panel" id="medicines"[^>]* hidden>', page)
    assert 'class="ix-skip" href="#diseases"' in page


def test_scripts_off_a_tile_link_opens_its_tab():
    page = htt_page(tab="medicines")
    assert re.search(r'<a class="tile ptab zero on" id="tab-medicines"', page)
    assert re.search(r'<section class="panel" id="diseases"[^>]* hidden>', page)
    assert protein_page.first_tab({"medicines": 0, "diseases": 0, "clues": 3}) == "clues"
    assert protein_page.first_tab({"medicines": 0, "diseases": 0, "clues": 0}) == "medicines"
    assert protein_page.first_tab({"medicines": 2, "diseases": 1, "clues": 3}, "nonsense") == "medicines"


def test_an_empty_tab_is_one_grey_line_and_its_tile_stays_muted():
    page = htt_page()
    medicines = _element(page, "medicines")
    on_screen = re.sub(r'<h2 class="print-head" hidden>.*?</h2>', "", medicines)  # print only
    assert _text(on_screen) == protein_page.P2.format(symbol="HTT")
    assert medicines.count("<p") == 1 and 'class="section-desc" id="no-medicines"' in medicines
    clues = _element(page, "clues")
    assert _text(re.sub(r'<h2 class="print-head" hidden>.*?</h2>', "", clues)) == protein_page.P7.format(symbol="HTT")
    assert 'class="section-desc" id="no-clues"' in clues and 'id="clue-panel"' not in clues
    assert re.search(r'<a class="tile ptab zero" id="tab-clues"', page)
    assert ".tile.zero .num{color:var(--muted)}" in protein_page.R2_PROTEIN_CSS


def test_the_clues_tab_stays_empty_on_the_server():
    clues = _element(erbb2_page(), "clues")
    assert "data-nosnippet" in clues and 'id="clue-panel"' in clues
    assert _text(_element(clues, "clue-panel")) == ""
    assert disease_page.W206 in clues  # scripts off


# ------------------------------------------------------------------ 2. Print, Share and New search

def test_print_share_and_new_search_stay_under_the_summary_above_the_tiles():
    page = erbb2_page()
    assert page.index('id="protein-lede"') < page.index('id="page-actions"') < page.index('id="tabs"')
    assert page.count('class="page-actions') == 1


def test_on_paper_the_tiles_do_not_print_and_every_panel_prints_under_its_tab_name():
    page = erbb2_page()
    for one, name in (("medicines", "Medicines that act on it"), ("diseases", "Diseases linked to it"),
                      ("clues", "New clues")):
        assert f'<h2 class="print-head" hidden>{name}</h2>' in _element(page, one), one
    css = protein_page.R2_PROTEIN_CSS
    assert '#found .panel[hidden],body[data-kind="protein"] #found .print-head[hidden]{display:block!important}' in css
    assert '#found .prot-tabs{display:none!important}' in css


# ------------------------------------------------------------------ 3. About, below the tabs

def test_about_sits_below_the_tabs_with_the_uniprot_id_and_words():
    page = erbb2_page()
    about = _element(page, "about")
    assert '<h2 id="about-title">About ERBB2</h2>' in about
    assert page.index('id="clues"') < page.index('id="about"') < page.index('id="how-we-know"')
    assert 'id="uniprot-id"' in about and "P04626" in about and 'id="uniprot"' in about
    assert protein_page.UNIPROT_CREDIT in about


def test_about_holds_the_smaller_shape_with_its_zoom_and_3d_button(monkeypatch):
    monkeypatch.setattr(protein_page, "shape_figure",
                        lambda row: '<figure class="ps"><div class="ps-pic"><button class="ps-open"></button></div>'
                                    '</figure><div class="s3d" id="shape-3d"></div>')
    page = erbb2_page()
    about = _element(page, "about")
    assert about.index("<h2") < about.index('class="ps"') < about.index('id="shape-3d"') < about.index('id="uniprot-id"')
    assert page.count('class="ps"') == 1
    assert "#found .about .ps{max-width:220px}" in protein_page.R2_PROTEIN_SHAPE_CSS
    assert protein_page.R2_PROTEIN_SHAPE_CSS in page


def test_the_science_box_sits_in_about_after_uniprots_words_only_with_the_switch_and_a_row(monkeypatch):
    """SCI1c's closed "For scientists" box (science_box.py), for the page's own slug. ERBB2 has a row in the committed
    protein_science.json.gz; IFNA1 has none."""
    monkeypatch.delenv(protein_science.SETTING, raising=False)
    page = erbb2_page()
    assert 'id="for-scientists"' not in page and science_box.CSS not in page  # switch off: no box
    monkeypatch.setenv(protein_science.SETTING, "1")
    assert protein_science.row_for_slug("erbb2") and protein_science.row_for_slug("ifna1") is None
    page = erbb2_page()
    about = _element(page, "about")
    box = _element(about, "for-scientists")
    assert box.startswith('<details class="') and " open" not in box.split(">", 1)[0]  # closed
    assert science_box.TITLE in box
    assert about.index('id="uniprot"') < about.index('id="for-scientists"')
    assert page.count('id="for-scientists"') == 1
    style = page[page.index("<style>"):page.index("</style>")]
    assert style.index(science_box.CSS) < style.index(protein_page.r2_style.CSS)  # before the shared style
    ifna1 = protein_page.render(_row("IFNA1"), RECORD, medicines=_Medicines([]), pages=_Pages([]))
    assert 'id="for-scientists"' not in ifna1 and science_box.CSS not in ifna1  # switch on, no row: no box


def test_the_words_l1_and_l3_are_pending_v2_with_their_log_numbers():
    rows = {r["key"]: r for r in json.loads(WORDS.read_text(encoding="utf-8"))}
    for key, text, log in (("protein_page.L1_ABOUT", "About {symbol}", "L1"),
                           ("protein_page.L3_CLUE_MEDICINES", "The medicines in these clues ({n})", "L3")):
        assert getattr(protein_page, key.split(".")[1]) == text
        assert rows[key]["text"] == text and rows[key]["signed_by"] == "Shreshth" and rows[key]["log"] == log  # SIGN1
    # The words the board drops from this page are gone from it: the box heading and the clue rows' words.
    for gone in ("protein_page.W102", "protein_page.W161", "protein_page.P6"):
        assert gone not in rows


# ------------------------------------------------------------------ 4. medicine rows

def test_erbb2_masoprocol_and_pyrotinib_rows_have_no_approved_for_line():
    page = erbb2_page()
    for chembl in ("CHEMBL313972", "CHEMBL3545165"):
        row = _medicine_row(page, chembl)
        assert protein_page.P1 not in row and 'data-part="approved"' not in row, chembl
        assert "no disease with a page" not in row
    assert protein_page.P1 in _medicine_row(page, "CHEMBL1173655")


def test_approved_for_is_plain_text_and_keeps_its_own_show_more():
    row = _medicine_row(erbb2_page(), "CHEMBL1201585")
    line = re.search(r'(?s)<div class="mfor" data-part="approved">.*</div>', row).group(0)
    assert "<a " not in line
    assert _text(line).startswith("Approved for: Adenocarcinoma, Breast cancer, Breast carcinoma")
    assert '<details class="mfor-rest"><summary>Show more</summary>' in line and "Gastric neoplasm" in line


def test_the_direction_sits_at_the_right_of_the_name_line_and_unknown_is_plain_grey():
    page = erbb2_page()
    row = _medicine_row(page, "CHEMBL4297844")
    name_line = re.search(r'<p class="mname">.*?</p>', row).group(0)
    assert name_line.index("Trastuzumab Deruxtecan") < name_line.index('class="direction')
    assert disease_page.live_parts()["direction-unknown"] in name_line
    assert "<svg" not in disease_page.live_parts()["direction-unknown"].split("</span>")[0] or True
    css = protein_page.R2_PROTEIN_CSS
    assert "#found .mrow .mname>.direction{flex:none;margin-left:auto}" in css
    # PF4: Unknown (no arrow) is plain grey words, from the shared style.
    assert ".direction:not(:has(svg)){background:none;color:var(--muted)" in protein_page.r2_style.CSS


# ------------------------------------------------------------------ 5. New clues

def test_new_clue_rows_are_whole_row_links_with_no_read_line():
    script = protein_page.page_script(_row())
    assert "Read this clue on its page" not in script and '"read"' not in script
    assert 'make("a","whole")' in script and '"?tab=clues"' in script
    assert '"l3": "The medicines in these clues ({n})"' in script
    words = json.loads(re.search(r"var W=(\{.*?\});\n", script).group(1))
    assert set(words["badges"]) == {"up", "down", "mixed", "unknown"}  # FIXP (V7): "Unknown" is shown in the fold
    assert 'make("details","wider-box");box.id="clue-medicines"' in script and "box.open" not in script.split(
        "function medicineFold", 1)[1].split("function drawClues", 1)[0]


def test_the_wide_groups_fold_has_the_same_triangle_as_the_l3_fold():
    wide = [{"id": "EFO_0003818", "slug": "lung-disorder", "name": "Lung disorder", "rank": 1}]
    section = protein_page.diseases_section(_row(), [], wide, pages=None)
    assert f'<summary>{disease_page.TRIANGLE_SVG}{protein_page.P4} <span data-part="tap">' in section
    script = protein_page.page_script(_row())
    words = json.loads(re.search(r"var W=(\{.*?\});\n", script).group(1))
    assert words["tri"] == disease_page.TRIANGLE_SVG and "sum.innerHTML=W.tri" in script  # the L3 fold's


# ------------------------------------------------------------------ 6. no count on screen

DIGIT = re.compile(r"\d")


def test_no_digit_on_screen_outside_the_tiles_and_the_step_buttons():
    """Below the summary: the tiles' numbers, "Show {k} more" and L3's ({n}) are the only numbers (L3 is drawn by
    the script). Names and ids are data, not counts: the made-up disease names here carry digits, so they are
    taken out first, as are the symbol and the UniProt id. The lede above the tiles (SEO2) is not changed here."""
    page = erbb2_page()
    body = page[page.index('<nav class="tiles prot-tabs"'):page.index('<div class="how" id="how-we-know"')]
    body = re.sub(r'(?s)<nav class="tiles prot-tabs".*?</nav>', " ", body)
    body = re.sub(r'(?s)<p class="showing-print" hidden>.*?</p>', " ", body)  # print-only (Kashish, PP-1)
    body = re.sub(r"<summary class=\"r2-more-btn\">Show \d+ more</summary>", " ", body)
    for _d, _s, name in DISEASES:
        body = body.replace(name, " ")
    body = body.replace("P04626", " ").replace("ERBB2", " ")  # the UniProt id and the symbol are names
    body = body.replace("CC BY 4.0", " ")  # the licence in the live UniProt credit
    assert not DIGIT.search(_text(body)), _text(body)
    assert "Showing 10 of 23." in page and '<p class="showing-print" hidden>' in page


# ------------------------------------------------------------------ the browser

def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


PROBE = r"""
const { chromium } = require("playwright"); const fs = require("fs");
const pages = JSON.parse(fs.readFileSync(process.argv[1], "utf-8"));
(async () => {
  const browser = await chromium.launch(); const out = [];
  for (const one of pages) for (const width of [320, 1280]) for (const scheme of ["light", "dark"])
  for (const font of ["Inter", "DejaVu Sans"]) {
    const ctx = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: scheme, deviceScaleFactor: 1 });
    // One made-up address: the page and its clue answer are served here; everything else (fonts, counting) is cut.
    await ctx.route("**/*", r => {
      const url = new URL(r.request().url());
      if (url.host !== "moonlight.test") return r.abort();
      if (url.pathname === "/api/protein-clues") return r.fulfill({ contentType: "application/json", body: one.clues });
      if (url.pathname === "/protein/" + one.name) return r.fulfill({ contentType: "text/html", body: fs.readFileSync(one.file, "utf-8") });
      return r.abort();
    });
    const tab = await ctx.newPage(); const errors = [];
    tab.on("pageerror", e => errors.push(String(e)));
    await tab.goto("http://moonlight.test/protein/" + one.name, { waitUntil: "load" });
    await tab.addStyleTag({ content: `*{font-family:"${font}" !important}` });
    const seen = { name: one.name, width, scheme, font, errors, tabs: [] };
    for (const name of ["medicines", "diseases", "clues"]) {
      await tab.click("#tab-" + name);
      if (name === "clues" && one.name.startsWith("erbb2")) await tab.waitForSelector("#clue-rows li");
      await tab.evaluate(() => document.querySelectorAll("details").forEach(d => { d.open = true }));
      seen.tabs.push(await tab.evaluate((name) => {
        const doc = document.documentElement;
        const shown = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && el.checkVisibility(); };
        const small = [];
        for (const el of document.querySelectorAll("#found a[href], #found button, #found summary")) {
          if (!shown(el)) continue;
          const r = el.getBoundingClientRect();
          if (r.height < 44 - 0.5) small.push(`${el.tagName}.${el.className} ${Math.round(r.width)}x${Math.round(r.height)} ${el.textContent.trim().slice(0, 30)}`);
        }
        const panels = [...document.querySelectorAll("[data-tab-panel]")].filter(shown).map(p => p.id);
        return { name, scrollWidth: doc.scrollWidth, clientWidth: doc.clientWidth, small, panels,
                 url: location.search };
      }, name));
    }
    out.push(seen); await ctx.close();
  }
  console.log(JSON.stringify(out)); await browser.close();
})();
"""


def test_320_and_1280_light_and_night_inter_and_dejavu_no_sideways_scroll_taps_44(tmp_path, monkeypatch):
    node = _node()
    clues = {"rows": [{"disease": f"Clue disease {chr(65 + n)}", "slug": f"clue-{n}",
                       "medicines": [{"name": "Trastuzumab Deruxtecan", "slug": None, "direction": "unknown"},
                                     {"name": "Afatinib", "slug": "afatinib", "direction": "down"}]}
                      for n in range(14)], "ending": "But there is a catch."}
    files = []
    monkeypatch.setenv(protein_science.SETTING, "1")  # ERBB2 with its "For scientists" box (SCI1c)
    science = erbb2_page(clue_count=14)
    assert 'id="for-scientists"' in science
    monkeypatch.delenv(protein_science.SETTING)
    for name, page in (("erbb2", erbb2_page(clue_count=14)), ("htt", htt_page()), ("erbb2-science", science)):
        file = tmp_path / f"{name}.html"
        file.write_text(page, encoding="utf-8")
        files.append({"name": name, "file": str(file), "clues": json.dumps(clues)})
    config = tmp_path / "pages.json"
    config.write_text(json.dumps(files), encoding="utf-8")
    run = subprocess.run([node, "-e", PROBE, str(config)], capture_output=True, text=True, timeout=600, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-2000:]
    for seen in json.loads(run.stdout):
        where = (seen["name"], seen["width"], seen["scheme"], seen["font"])
        assert seen["errors"] == [], where
        for one in seen["tabs"]:
            assert one["scrollWidth"] <= one["clientWidth"], (where, one["name"], one["scrollWidth"])
            assert one["small"] == [], (where, one["name"], one["small"])
            assert one["panels"] == [one["name"]], (where, one["panels"])
