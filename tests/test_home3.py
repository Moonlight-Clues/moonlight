"""Ticket HOME3. The new home page (canvas "HOME3: home page study"), behind HOME_V3_ENABLED.

EXAMPLE (each line below is a test; saved files only, no network):
- Switch off: nothing of HOME3 runs, and the home page is what it was (HP-4, HP-8 and DOCTOR1h's row, as live).
- Switch on: the new words, exactly as signed by Shreshth on 13 Dec, each marked in home_v3.py.
- Switch on: the sky (moon and "Tonight's moon", headline, line, box with its label for screen readers only, Try
  with asthma, metformin and EGFR linking to their pages, the guide line), then "Or browse", "For example" and the
  three trust lines. DOCTOR1h's Departments row is not added; Departments is a card.
- Cards: one per section that is on, in the signed order, each count read from the build.
- Breast cancer's card: the same three numbers as the breast cancer page itself.
- ERBB2's card: only when ERBB2 is on breast cancer's list and has a shape file, and protein pages are on.
- From 760 px the two example cards are one height: the drawing is capped, centred, as large as fits (MAIN 13).
- The words the page reuses from the protein page are marked signed in their files (MAIN 13, 13 Dec).
- Trust lines at normal spacing with each full stop kept by its link; from 760 px the disease card's three rows
  share its height, each number centred (MAIN 13's polish, 13 Dec).
- Before the tap the page asks for nothing new: no script file, no AlphaFold DB request.
- The tap's script reuses the protein page's own loading and drawing code, word for word.
- In a real browser (skipped without node and playwright), at 320, 390, 760, 1280 and 1440 px, day and night,
  scripts on and off: no sideways scroll, every link and button 44 px, every word 4.5 to 1, the box's top above
  360 px at 390 wide, the three Try links on one row at 320 px, and the drawn layout as the canvas has it.
  Then the tap: the live model opens in the card and Close or Escape gives the still drawing back.
"""

import datetime
import json
import os
import pathlib
import re
import shutil
import sqlite3
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import (api, department_pages, disease_index, disease_page, fetch, home_page, home_v3,  # noqa: E402
                       medicine_page, ot_copy, protein_page, protein_shape, shape3d, trials, version)

pytestmark = helper.MARKS

ROOT = helper.ROOT
HERE = ROOT / "tests" / "home3"
MP2 = helper.load_script("build_medicines")
PP1 = helper.load_script("build_proteins")
P4 = helper.load_script("build_pages")
FACTS_26_09 = ROOT / "tests" / "fixtures" / "medicine_facts_26_09.json"
CIF = ROOT / "fixtures" / "3d1" / "AF-P01308-F1-model_v6.cif"  # a real AlphaFold DB file; any model shows the view works
TODAY = "2026-12-13"
SIGNED = "# signed Shreshth 2026-12-13"
DEPARTMENTS, RECRUITING = 16, 27104


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("home3")
    links = folder / "clue_links.jsonl"
    cut, pages = helper.build_pages(folder, clue_links=links)
    medicines = folder / "medicines.sqlite"
    MP2.build(pages, cut, medicines, log=lambda line: None, clue_links=links, facts=FACTS_26_09,
              addresses=MP2.DEFAULT_ADDRESSES)
    proteins = folder / "proteins.sqlite"
    PP1.build(pages, medicines, cut, proteins, log=lambda line: None)
    with sqlite3.connect(pages) as con:
        listed = [{"slug": s, "name": n, "also_called": []} for s, n in con.execute("select slug, name from page")]
    return {"cut": cut, "pages": pages, "medicines": medicines, "proteins": proteins, "folder": folder,
            "listed": listed}


def _site(built, monkeypatch):
    """make(v3=..., v2=..., sky=..., proteins=..., medicines=..., departments=..., trials=...) -> TestClient."""
    monkeypatch.setenv(ot_copy.FILE_ENV, str(built["cut"]))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_send", P4.refuse_http)
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(built["pages"]))
    monkeypatch.setattr(api, "_index", disease_index.Index(built["listed"], "26.09"))
    monkeypatch.setattr(api, "_trials", trials.Trials.open())
    monkeypatch.setattr(api, "_today", lambda: TODAY)
    monkeypatch.setattr(api, "_now_utc", lambda: datetime.datetime(2026, 12, 13, 20, tzinfo=datetime.timezone.utc))
    monkeypatch.setattr(version, "FINGERPRINT", helper.FIXED_FINGERPRINT)
    medicines = medicine_page.Medicines.open(built["medicines"])
    proteins = protein_page.Proteins.open(built["proteins"])
    monkeypatch.setattr(api, "_medicines", medicines)
    monkeypatch.setattr(api, "_medicine_index", medicine_page.index_of(medicines))
    monkeypatch.setattr(api, "_proteins", proteins)
    monkeypatch.setattr(api, "_protein_medicines", medicines)
    monkeypatch.setattr(api, "_protein_index", protein_page.index_of(proteins))
    monkeypatch.delenv(protein_page.SHAPE_IDS_ENV, raising=False)  # the repo's own shape ids and shape files

    def make(v3=True, v2=False, sky=False, proteins=True, medicines=True, departments=True, trials=True):
        for setting, on in ((api.HOME_V3_SETTING, v3), (api.HOME_V2_SETTING, v2), (api.HOME_SKY_SETTING, sky),
                            (protein_shape.SETTING, proteins), (api.MEDICINE_PAGES_SETTING, medicines)):
            if on:
                monkeypatch.setenv(setting, "1")
            else:
                monkeypatch.delenv(setting, raising=False)
        monkeypatch.setattr(api, "_departments_home_count", lambda: DEPARTMENTS if departments else None)
        monkeypatch.setattr(api, "_trials_home_count", lambda: RECRUITING if trials else None)
        api.forget_answers()
        return TestClient(api.app, follow_redirects=False)
    return make


@pytest.fixture
def site(built, monkeypatch):
    yield _site(built, monkeypatch)
    ot_copy.forget()
    api.forget_answers()


def _home(page: str) -> str:
    start = page.index('<section id="home"')
    return page[start:page.index("</section>", start)]


def _text(html: str) -> str:
    html = re.sub(r"<style.*?</style>|<script.*?</script>|<svg.*?</svg>", " ", html, flags=re.S)
    html = re.sub(r"</?(?:a|b|span)\b[^>]*>", "", html)  # inline: no space of their own
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


# ------------------------------------------------------------------ the switch

def test_off_by_default_and_only_on_for_the_usual_words(monkeypatch):
    monkeypatch.delenv(home_v3.SETTING, raising=False)
    assert home_v3.SETTING == "HOME_V3_ENABLED" and not api._home_v3_on()
    for word, on in (("1", True), ("true", True), ("on", True), ("yes", True), ("0", False), ("off", False), ("", False)):
        monkeypatch.setenv(home_v3.SETTING, word)
        assert api._home_v3_on() is on


@pytest.mark.parametrize("v2,sky", [(False, False), (True, False), (True, True)])
def test_switch_off_nothing_of_home3_runs_and_the_page_is_as_before(site, monkeypatch, v2, sky):
    before = site(v3=False, v2=v2, sky=sky).get("/").text
    for name in ("render", "cards", "try_links", "disease_example", "protein_example", "section"):
        monkeypatch.setattr(home_v3, name, lambda *a, **k: pytest.fail("HOME3 ran with its switch off"))
    for word in ("0", "off", "no"):
        monkeypatch.setenv(home_v3.SETTING, word)
        api.forget_answers()
        assert TestClient(api.app).get("/").text == before
    assert ("h3-sky" in before) is False and ("home-v3" in before) is False
    if v2:  # DOCTOR1h's row is still added with HOME3 off
        assert department_pages.HOME_ROW.format(n=DEPARTMENTS) in before


def test_the_untouched_modules_are_used_as_they_are():
    source = (ROOT / "moonlight" / "home_v3.py").read_text(encoding="utf-8")
    assert "with_home_row" not in source.replace("department_pages.with_home_row)", "")  # only named in the docstring
    assert "home_page.render" not in source


# ------------------------------------------------------------------ the words

WORDS = {
    "MOON": "Tonight's moon",
    "TRY": "Try",
    "EXAMPLE": "For example",
    "ON_ITS_PAGE": "On its page:",
    "NEW_CLUES": "new clues",
    "NEW_CLUES_LINE": "Medicines approved for some other disease that act on a protein linked to this one. "
                      "Connections worth reading about, never treatments.",
    "BROWSE": "Or browse",
    "PAGES": "{n} pages",
    "SPECIALTIES": "{n} specialties",
    "RECRUITING": "{n} recruiting",
}


def test_the_new_words_are_exactly_as_signed_and_marked():
    source = (ROOT / "moonlight" / "home_v3.py").read_text(encoding="utf-8")
    statements = re.findall(r"^([A-Z_]+) = (.*?)(?=\n[A-Z_]+ = |\n\n)", source, flags=re.M | re.S)
    marked = {name for name, rest in statements if rest.rstrip().endswith(SIGNED)}
    for name, text in WORDS.items():
        assert getattr(home_v3, name) == text, name
        assert name in marked, name


def test_the_reused_words_this_page_shows_are_signed_in_their_files():
    three_d = json.loads(shape3d.WORDS_FILE.read_text(encoding="utf-8"))["words"]
    assert all(w["signed"] is True for w in three_d) and {w["key"] for w in three_d} >= set(home_v3.VIEW_WORDS)
    shape = {w["key"]: w["signed"] for w in json.loads((ROOT / "moonlight" / "protein_shape_words.json")
                                                       .read_text(encoding="utf-8"))["words"]}
    assert shape == {"title": True, "caption": False, "credit": True, "open": False, "close": True}


def test_the_reused_words_stand_as_they_are():
    assert protein_page.W84 == "Full name:"
    assert disease_page.W107 == "medicines approved for it" and disease_page.W108 == "medicines in trials for it"
    assert shape3d.WORDS["button"]["text"] == "View in 3D"
    assert shape3d.WORDS["note"]["text"] == "Loads from AlphaFold DB (EMBL-EBI)."
    assert protein_shape.WORDS["credit"]["text"] == ("Shape from AlphaFold DB, EMBL-EBI. CC BY 4.0. "
                                                    "Picture drawn by Moonlight.")
    for key in home_v3.VIEW_WORDS:
        assert shape3d.WORDS[key]["text"]


# ------------------------------------------------------------------ the page, switch on

def test_on_the_section_in_the_canvas_order_with_every_word(site):
    page = site().get("/").text
    home = _text(_home(page))
    expected = [home_v3.MOON, home_page.H2, f"{home_page.H3} {home_page.H3_KEPT}", home_page.H4, home_page.H6,
                home_v3.TRY, "asthma", "metformin", "EGFR", "New here?", home_v3.BROWSE, "Diseases", "Medicines",
                "Proteins", "Departments", "Clinical trials", home_v3.EXAMPLE, "Breast cancer", home_v3.ON_ITS_PAGE,
                disease_page.W107, disease_page.W108, home_v3.NEW_CLUES, home_v3.NEW_CLUES_LINE, "ERBB2",
                protein_page.W84, protein_shape.WORDS["credit"]["text"], shape3d.WORDS["button"]["text"],
                shape3d.WORDS["note"]["text"], home_page.H10, home_page.H11.format(link=home_page.H11_LINK),
                home_page.H12.format(link=home_page.H12_LINK)]
    at = 0
    for word in expected:
        found = home.find(word, at)
        assert found >= 0, word
        at = found + len(word)
    assert f"<title>{home_page.H13}</title>" in page
    assert f'<p class="tagline">{home_page.H1}</p>' in page
    assert f'placeholder="{home_page.H5}"' in _home(page)


def test_on_the_label_is_kept_for_screen_readers_only(site):
    home = _home(site().get("/").text)
    assert f'<label for="disease-search" class="h3-sr">{home_page.H4}</label>' in home
    css = home_v3.CSS
    assert re.search(r"\.h3-sr\{position:absolute;width:1px;height:1px;[^}]*clip-path:inset\(50%\)", css)


def test_on_departments_is_a_card_and_doctor1hs_row_is_not_added(site):
    page = site(v2=True, sky=True).get("/").text
    assert department_pages.HOME_ROW.format(n=DEPARTMENTS) not in page and 'class="home-rows"' not in page
    assert '<li><a href="/departments"><b>Departments</b><span>16 specialties</span></a></li>' in _home(page)


def test_on_v3_does_not_depend_on_the_older_switches(site):
    pages = {site(v2=v2, sky=sky).get("/").text for v2, sky in ((False, False), (True, False), (True, True))}
    assert len(pages) == 1


def test_on_the_try_links_open_their_pages(site):
    client = site()
    home = _home(client.get("/").text)
    links = re.findall(r'<p class="h3-try"><span>Try</span>(.*?)</p>', home)[0]
    found = re.findall(r'<a href="([^"]+)">([^<]+)</a>', links)
    assert [w for _, w in found] == ["asthma", "metformin", "EGFR"]
    assert [h for h, _ in found] == ["/disease/asthma", "/medicine/metformin", "/protein/egfr"]
    for href, _ in found:
        assert client.get(href).status_code == 200, href


def test_on_a_try_link_whose_page_is_off_is_left_out(site):
    home = _home(site(proteins=False, medicines=False).get("/").text)
    assert re.findall(r'<a href="([^"]+)">', re.findall(r'<p class="h3-try">(.*?)</p>', home)[0]) == ["/disease/asthma"]


def _cards(home):
    return re.findall(r'<li><a href="([^"]+)"><b>([^<]+)</b><span>([^<]+)</span></a></li>',
                      re.findall(r'<ul class="h3-br[^"]*">(.*?)</ul>', home)[0])


def test_on_the_cards_in_order_with_counts_from_the_build(site, built):
    home = _home(site().get("/").text)
    cards = _cards(home)
    n = {"diseases": len(api._index), "medicines": len(api._medicine_index), "proteins": len(api._protein_index)}
    assert cards == [("/diseases", "Diseases", f"{disease_page.num(n['diseases'])} pages"),
                     ("/medicines", "Medicines", f"{disease_page.num(n['medicines'])} pages"),
                     ("/proteins", "Proteins", f"{disease_page.num(n['proteins'])} pages"),
                     ("/departments", "Departments", "16 specialties"),
                     ("/trials", "Clinical trials", "27,104 recruiting")]
    assert 'class="h3-br h3-n5"' in home


@pytest.mark.parametrize("off,left", [({"departments": False, "trials": False}, 3),
                                      ({"trials": False}, 4), ({"proteins": False}, 4), ({}, 5),
                                      ({"proteins": False, "departments": False}, 3)])
def test_on_each_card_only_while_its_section_is_on(site, off, left):
    home = _home(site(**off).get("/").text)
    cards = _cards(home)
    assert len(cards) == left and f'h3-n{left}"' in home
    names = [name for _, name, _ in cards]
    assert names == [n for n in ("Diseases", "Medicines", "Proteins", "Departments", "Clinical trials") if n in names]


def test_the_card_lines_take_the_count_of_one_page_without_a_plural():
    assert home_v3.cards(diseases=1)[0].line == "1 page"
    assert home_v3.cards(diseases=3117, departments=16, trials=27104) == [
        home_v3.Card("Diseases", "3,117 pages", "/diseases"), home_v3.Card("Departments", "16 specialties", "/departments"),
        home_v3.Card("Clinical trials", "27,104 recruiting", "/trials")]


def test_on_breast_cancer_s_numbers_are_its_own_page_s(site):
    client = site()
    home = _home(client.get("/").text)
    card = re.findall(r'<a class="h3-card h3-dis" href="([^"]+)">(.*?)</a>', home)[0]
    assert card[0] == "/disease/breast-cancer"
    numbers = re.findall(r"<li><b>([\d,]+)</b><span>([^<]+)", card[1])
    disease = client.get("/disease/breast-cancer").text
    tiles = re.findall(r'<a class="tile" data-tab-link="(approved|trials)"[^>]*><span class="num">([\d,]+)</span>'
                       r'<span class="lab">([^<]+)</span>', disease)
    clues = re.findall(r'id="tab-clues"[^>]*>.*?<span class="tab-count" data-part="count">\(([\d,]+)\)</span>', disease)[0]
    assert numbers[0] == (tiles[0][1], tiles[0][2]) and tiles[0][0] == "approved"
    assert numbers[1] == (tiles[1][1], tiles[1][2]) and tiles[1][0] == "trials"
    assert numbers[2] == (clues, home_v3.NEW_CLUES)
    assert "<b>Breast cancer</b>" not in card[1] and '<span class="h3-nm">Breast cancer</span>' in card[1]


def test_on_erbb2_s_card(site):
    home = _home(site().get("/").text)
    card = home[home.index('<div class="h3-card h3-pro">'):]
    assert '<a class="h3-sym" href="/protein/erbb2">ERBB2</a>' in card
    assert '<p class="h3-full"><span class="h3-kind">Full name:</span> erb-b2 receptor tyrosine kinase 2</p>' in card
    acc = protein_page.shape_ids()[home_v3.ERBB2]
    still = protein_shape.still_svg(protein_shape.orient(protein_shape.load(acc)), protein_shape.PAGE_BOX,
                                    protein_shape.WORDS["title"]["text"].replace("{symbol}", "ERBB2"))
    assert f'<div class="h3-pic" id="home-3d-still">{still}</div><p class="h3-credit">' in card  # the credit under it
    assert f'data-model="{shape3d.model_base(acc)}"' in card and acc == "P04626"
    assert '<noscript><style>.h3-3d{display:none}</style></noscript>' in card


def test_erbb2_must_be_on_breast_cancer_s_list_else_the_disease_card_shows_alone(site, monkeypatch):
    monkeypatch.setattr(home_v3, "ERBB2", "ENSG00000000000")
    home = _home(site().get("/").text)
    assert 'class="h3-card h3-dis"' in home and "h3-pro" not in home and 'class="h3-ex"' in home


def test_no_shape_file_the_disease_card_shows_alone(site, monkeypatch, tmp_path):
    empty = tmp_path / "ids.json"
    empty.write_text('{"ids": {}}', encoding="utf-8")
    monkeypatch.setenv(protein_page.SHAPE_IDS_ENV, str(empty))
    home = _home(site().get("/").text)
    assert 'class="h3-card h3-dis"' in home and "h3-pro" not in home


def test_protein_pages_off_the_disease_card_shows_alone_and_proteins_leave_the_words(site):
    page = site(proteins=False).get("/").text
    home = _home(page)
    assert 'class="h3-card h3-dis"' in home and "h3-pro" not in home and "/home3d/" not in page
    assert f"<h1>{home_page.H2_NO_PROTEINS}</h1>" in home and f"<title>{home_page.H13_NO_PROTEINS}</title>" in page


def test_without_breast_cancer_s_page_no_examples(site, monkeypatch):
    monkeypatch.setattr(home_v3, "BREAST_CANCER", "MONDO_0000000")
    home = _home(site().get("/").text)
    assert home_v3.EXAMPLE not in home and "h3-card" not in home


def test_before_the_tap_nothing_new_is_asked_for(site):
    old = site(v3=False, v2=True, sky=True).get("/").text
    new = site().get("/").text
    pattern = r'<(?:script|link|img|iframe)[^>]*(?:src|href)="([^"]+)"'
    assert sorted(re.findall(pattern, new)) == sorted(re.findall(pattern, old))
    assert "3Dmol" not in new and ".cif" not in new
    assert new.count("alphafold.ebi.ac.uk") == 1  # only the button's data-model, read on the tap


def test_the_tap_s_file_is_served_only_with_both_switches_on(site):
    client = site()
    got = client.get(home_v3.ROUTE + home_v3.VIEW_NAME)
    assert got.status_code == 200 and got.text == home_v3.VIEW_JS
    assert got.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert client.get(home_v3.ROUTE + "view-000000000000.js").status_code == 404
    assert client.get(home_v3.ROUTE + "../api.py").status_code == 404
    assert client.get(shape3d.ROUTE + shape3d.LIBRARY["file"]).status_code == 200  # the library, as for a protein page
    assert site(proteins=False).get(home_v3.ROUTE + home_v3.VIEW_NAME).status_code == 404
    assert site(v3=False).get(home_v3.ROUTE + home_v3.VIEW_NAME).status_code == 404


def test_the_tap_s_script_is_the_protein_page_s_own_code_for_loading_and_drawing():
    view = shape3d.VIEW_TEMPLATE.read_text(encoding="utf-8")
    for name in ("band", "paper", "loadLib", "get", "records", "useRecords", "cif", "model", "make", "keys", "draw"):
        body = re.search(r"\nfunction " + name + r"\(.*?\n(?=function |window\.)", view, flags=re.S).group(0)
        assert body in home_v3.view_js() or body.replace("__LIB__", json.dumps(shape3d.ROUTE + shape3d.LIBRARY["file"])) \
            in home_v3.VIEW_JS, name
    words = home_v3.VIEW_JS
    for key in ("loading", "error", "hint", "key", "very_high", "confident", "low", "very_low"):
        assert json.dumps(shape3d.WORDS[key]["text"], ensure_ascii=False) in words, key
    assert json.dumps(protein_shape.WORDS["close"]["text"]) in words
    assert "showModal" not in words.split("function buildHere")[1]  # in the card, not a dialog


# Ticket HOME4 (test g): the home 3D script is not touched, so its pin does not move: the file under moonlight/home3d/
# and the script the tap loads, whose name holds a hash of its content.
HOME3D_VIEW_SHA256 = "07a1d14205df028ff3530c0311a30d266c796be39225a51670861d8d553e31aa"
HOME3D_VIEW_NAME = "view-5166ba14600b.js"


def test_home4_the_home_3d_script_pin_is_unchanged():
    import hashlib
    assert hashlib.sha256(home_v3.VIEW_TEMPLATE.read_bytes()).hexdigest() == HOME3D_VIEW_SHA256
    assert home_v3.VIEW_NAME == HOME3D_VIEW_NAME


def test_the_css_follows_the_ticket():
    css = home_v3.CSS
    assert "tabular-nums" not in css
    hovers = re.findall(r"[^{}]*:hover[^{}]*\{[^}]*border-color", css)
    assert hovers and all("(hover:hover)" in css[:css.index(h) + len(h)].rsplit("@media", 1)[1] for h in hovers)
    assert re.search(r"@media \(max-width:759\.98px\)\{\.site-header \.tagline\{display:none\}\}", css)
    assert ".h3-br li:last-child:nth-child(odd){grid-column:1/-1}" in css
    assert "padding-bottom:28px" in css
    assert "site-footer" not in css and "site-footer" not in home_v3.NIGHT_CSS  # the footer is not changed


def test_the_footer_is_not_changed(site):
    def footer(page):
        return page[page.index('<footer class="site-footer">'):page.index("</footer>")]
    assert footer(site().get("/").text) == footer(site(v3=False, v2=True, sky=True).get("/").text)


def test_render_gives_the_page_back_when_a_piece_is_missing():
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    for piece in (home_page.OLD_TITLE, home_page.NIGHT_START, home_page.OLD_SUBMIT):
        broken = page.replace(piece, "")
        assert home_v3.render(broken, proteins=True, moon_svg="<svg/>", found=[], links=[]) == broken


# ------------------------------------------------------------------ in a real browser (skipped without node + playwright)

WIDTHS = (320, 390, 760, 1280, 1440)


@pytest.fixture(scope="module")
def drawn(built, tmp_path_factory):
    node = shutil.which("node")
    has = "process.exit(require('fs').existsSync(require('playwright').chromium.executablePath()) ? 0 : 1)"
    if not node or subprocess.run([node, "-e", has], capture_output=True).returncode:
        pytest.skip("needs node with playwright and its browser to open a real browser")
    folder = tmp_path_factory.mktemp("home3-browser")
    mp = pytest.MonkeyPatch()
    try:
        client = _site(built, mp)
        files = {"after": client().get("/").text, "three": client(proteins=False, departments=False).get("/").text,
                 "before": client(v3=False, v2=True, sky=True).get("/").text}
    finally:
        mp.undo()
        ot_copy.forget()
        api.forget_answers()
    for name, text in files.items():
        (folder / f"{name}.html").write_text(text, encoding="utf-8")
    view = folder / home_v3.VIEW_NAME
    view.write_text(home_v3.VIEW_JS, encoding="utf-8")
    shots = os.environ.get("HOME3_SHOTS", "")
    plan = {"files": {home_v3.ROUTE + home_v3.VIEW_NAME: str(view),
                      shape3d.ROUTE + shape3d.LIBRARY["file"]: str(shape3d.LIBRARY_FILE)},
            "cif": str(CIF), "shots": shots, "items": []}
    for width in WIDTHS:
        height = 844 if width == 390 else 900
        for scheme in ("light", "dark"):
            for js in (True, False):
                plan["items"].append({"name": f"after-{width}-{scheme}-{'js' if js else 'nojs'}", "html": str(folder / "after.html"),
                                      "width": width, "height": height, "scheme": scheme, "js": js, "shot": js})
            plan["items"].append({"name": f"three-{width}-{scheme}", "html": str(folder / "three.html"), "width": width,
                                  "height": height, "scheme": scheme, "js": True})
            if shots:
                plan["items"].append({"name": f"before-{width}-{scheme}", "html": str(folder / "before.html"),
                                      "width": width, "height": height, "scheme": scheme, "js": True, "shot": True,
                                      "shotOnly": True})
    for name, width, scheme, stub in (("tap-390", 390, "light", "ok"), ("tap-1280", 1280, "dark", "ok"),
                                      ("tap-320", 320, "light", "ok"), ("tap-fails", 390, "light", "fail")):
        plan["items"].append({"name": name, "html": str(folder / "after.html"), "width": width, "height": 900,
                              "scheme": scheme, "js": True, "tap": True, "stub": stub, "shot": stub == "ok"})
    if shots:
        pathlib.Path(shots).mkdir(parents=True, exist_ok=True)
    (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    done = subprocess.run([node, str(HERE / "probe.js"), str(folder / "plan.json")], capture_output=True, text=True,
                          timeout=280)
    assert done.returncode == 0, done.stderr
    return [r for r in json.loads(done.stdout) if not r["name"].startswith("before-")]


def _pages(drawn, prefix=("after-", "three-")):
    return [r for r in drawn if r["name"].startswith(prefix)]


def test_in_a_browser_nothing_scrolls_sideways(drawn):
    assert [r["name"] for r in drawn if r["before"]["sideways"] or (r.get("tapped") or {}).get("sideways")] == []


def test_in_a_browser_every_link_and_button_is_44_px(drawn):
    assert {r["name"]: r["before"]["small"] for r in _pages(drawn) if r["before"]["small"]} == {}


def test_in_a_browser_every_word_passes_4_5_to_1(drawn):
    low = {r["name"]: [t for t in r["before"]["texts"] if t["ratio"] < 4.5] for r in _pages(drawn)}
    assert {k: v for k, v in low.items() if v} == {}


def test_in_a_browser_the_box_s_top_is_above_360_px_at_390_wide(drawn):
    for r in _pages(drawn):
        if r["width"] == 390:
            assert r["before"]["searchTop"] < 360, r["name"]


def test_in_a_browser_the_three_try_links_are_on_one_row_even_at_320(drawn):
    for r in _pages(drawn):
        tops = {round(c["top"] + c["height"] / 2) for c in r["before"]["chips"]}
        assert len(r["before"]["chips"]) == 4 or r["name"].startswith("three-"), r["name"]
        assert max(tops) - min(tops) <= 1, (r["name"], r["before"]["chips"])


def test_in_a_browser_no_tagline_under_760(drawn):
    for r in _pages(drawn):
        assert r["before"]["tagline"] is (r["width"] >= 760), r["name"]


def test_in_a_browser_the_label_is_hidden_from_view(drawn):
    for r in _pages(drawn):
        assert r["before"]["label"]["width"] <= 1 and r["before"]["label"]["height"] <= 1
        assert r["before"]["labelText"] == home_page.H4 or r["name"].startswith("three-")


def test_in_a_browser_the_moon_is_44_px_above_the_headline_then_180_beside_it(drawn):
    for r in _pages(drawn):
        b = r["before"]
        if r["width"] < 1260:
            assert round(b["moon"]["width"]) == 44 and b["moon"]["bottom"] <= b["h1"]["top"], r["name"]
        else:
            assert round(b["moon"]["width"]) == 180 and b["moon"]["left"] >= b["h1"]["right"], r["name"]
            assert b["moonWords"]["top"] >= b["moon"]["bottom"] - 1, r["name"]


def test_in_a_browser_the_sky_and_its_1_px_line(drawn):
    for r in _pages(drawn):
        b = r["before"]
        assert b["skyBack"] == ("rgb(16, 31, 49)" if r["scheme"] == "light" else "rgb(13, 22, 38)"), r["name"]
        assert b["skyLine"]["height"] == "1px"
        assert b["skyLine"]["colour"] == ("rgb(213, 224, 226)" if r["scheme"] == "light" else "rgb(51, 71, 106)")


def test_in_a_browser_the_cards_two_across_then_one_row(drawn):
    for r in _pages(drawn):
        cards = r["before"]["cards"]
        if r["width"] >= 760:
            assert len({round(c["top"]) for c in cards}) == 1, r["name"]
        else:
            for i, c in enumerate(cards):
                last_odd = i == len(cards) - 1 and len(cards) % 2 == 1
                assert (c["width"] > cards[0]["width"] * 1.8) is last_odd, (r["name"], i)


def test_in_a_browser_the_examples_side_by_side_from_760_and_the_drawing_fills_its_card(drawn):
    for r in _pages(drawn, ("after-",)):
        b = r["before"]
        ex = b["examples"]
        assert len(ex) == 2
        assert (abs(ex[0]["top"] - ex[1]["top"]) < 1) is (r["width"] >= 760), r["name"]
        if r["width"] < 760:
            assert b["still"]["width"] >= b["pro"]["width"] - 2 * 15 - 1, r["name"]   # the card's padding and border only
        assert b["credit"]["top"] >= b["still"]["bottom"], r["name"]
        assert b["button"] is r["js"], r["name"]


def test_in_a_browser_from_760_the_two_cards_are_one_height_and_the_drawing_is_as_large_as_fits(drawn):
    """MAIN 13's fix (13 Dec): at 760, 1280 and 1440 the disease card has no empty foot; the drawing is capped,
    centred and as large as its space allows."""
    seen = set()
    for r in _pages(drawn, ("after-",)):
        if r["width"] < 760:
            continue
        seen.add(r["width"])
        b, (dis, pro) = r["before"], r["before"]["examples"]
        assert abs(dis["height"] - pro["height"]) <= 2, (r["name"], dis["height"], pro["height"])
        assert b["disFoot"] <= 2, (r["name"], b["disFoot"])
        pic, still = b["pic"], b["still"]
        assert abs((still["left"] + still["right"]) - (pic["left"] + pic["right"])) <= 2, r["name"]
        assert abs((still["top"] + still["bottom"]) - (pic["top"] + pic["bottom"])) <= 2, r["name"]
        assert still["height"] >= pic["height"] - 1 or still["width"] >= pic["width"] - 1, r["name"]
        assert min(still["height"], still["width"]) >= 159, (r["name"], still)
    assert seen == {760, 1280, 1440}


def test_in_a_browser_the_trust_lines_rows_then_three_columns(drawn):
    for r in _pages(drawn):
        t = r["before"]["trust"]
        assert all(r["before"]["trustIcons"]) and len(t) == 3
        assert (len({round(x["top"]) for x in t}) == 1) is (r["width"] >= 760), r["name"]


def test_in_a_browser_the_trust_lines_wrap_at_normal_spacing_and_keep_each_full_stop_with_its_link(drawn):
    """MAIN 13's polish (13 Dec): the link keeps its 44 px target without making its line taller, the words sit
    centred against the icon, and "Corrections." and "GitHub." never break before the full stop."""
    for r in _pages(drawn):
        for i, row in enumerate(r["before"]["trustRows"]):
            lines = row["textHeight"] / row["lineHeight"]
            assert abs(lines - round(lines)) * row["lineHeight"] <= 1, (r["name"], i, row)
            assert abs(row["textMid"] - row["iconMid"]) <= 1, (r["name"], i, row)
            if i:
                assert row["keptLines"] == 1 and row["linkHeight"] >= 43.5, (r["name"], i, row)


def test_in_a_browser_from_760_the_disease_rows_share_the_height_with_each_number_centred(drawn):
    seen = set()
    for r in _pages(drawn, ("after-",)):
        rows = r["before"]["disRows"]
        assert len(rows) == 3
        if r["width"] < 760:
            continue
        seen.add(r["width"])
        assert max(x["height"] for x in rows) - min(x["height"] for x in rows) <= 1, (r["name"], rows)
        assert all(abs(x["mid"] - x["numberMid"]) <= 1 for x in rows), (r["name"], rows)
    assert seen == {760, 1280, 1440}


def test_in_a_browser_28_px_before_the_footer_and_no_tabular_numbers(drawn):
    for r in _pages(drawn):
        assert round(r["before"]["gapToFooter"]) == 28, r["name"]
        assert set(r["before"]["numbers"]) == {"normal"}, r["name"]


def test_in_a_browser_nothing_loads_and_no_touch_is_taken_before_the_tap(drawn):
    for r in drawn:
        before = [q["url"] for q in r["requests"] if q["moment"] == "before"]
        assert not [u for u in before if "alphafold" in u or "/home3d/" in u or "/shape3d/" in u], r["name"]
        assert r["before"]["touchNone"] == [], r["name"]
        assert r["errors"] == [], r["name"]


def _tap(drawn, name):
    return next(r for r in drawn if r["name"] == name)


@pytest.mark.parametrize("name", ["tap-390", "tap-1280", "tap-320"])
def test_in_a_browser_the_tap_opens_the_live_model_in_the_card(drawn, name):
    r = _tap(drawn, name)
    after = [q["url"] for q in r["requests"] if q["moment"] == "after"]
    assert after[0] == "http://moonlight.test" + home_v3.ROUTE + home_v3.VIEW_NAME
    assert sorted(after[1:3]) == sorted(["http://moonlight.test" + shape3d.ROUTE + shape3d.LIBRARY["file"],
                                         shape3d.model_base("P04626") + ".cif"])
    t = r["tapped"]
    assert t["live"] and t["controls"] and t["inCard"] and t["canvas"] and t["atoms"] > 100
    assert not t["still"] and not t["button"] and t["creditVisible"]
    assert abs(t["stageWidth"] - r["before"]["still"]["width"]) <= 2   # where the drawing was, the same size
    assert t["touch"] == "none" and t["active"] == "home-3d-close"
    assert t["label"] == shape3d.WORDS["title"]["text"].replace("{symbol}", "ERBB2")
    assert t["hint"] == shape3d.WORDS["hint"]["text"] and t["keyTitle"] == shape3d.WORDS["key"]["text"]
    assert t["key"] == [shape3d.WORDS[b["key"]]["text"] for b in shape3d.BANDS]
    assert t["close"] == protein_shape.WORDS["close"]["text"] and t["msg"] == ""
    assert r["afterKeys"]["live"] and r["errors"] == []
    back = r["afterEscape"]
    assert back["still"] and back["button"] and not back["live"] and back["active"] == "home-3d-open"
    assert r["again"]["live"] and r["againRequests"] == 0
    assert r["afterClose"]["still"] and r["afterClose"]["active"] == "home-3d-open"
    # Close and Escape put the drawing back at the size it had before the tap.
    assert abs(back["stillWidth"] - r["before"]["still"]["width"]) <= 2, (back["stillWidth"], r["before"]["still"])
    assert abs(r["afterClose"]["stillWidth"] - r["before"]["still"]["width"]) <= 2, r["afterClose"]["stillWidth"]


def test_in_a_browser_if_the_model_cannot_load_the_drawing_stays_and_says_so(drawn):
    t = _tap(drawn, "tap-fails")["tapped"]
    assert t["still"] and t["button"] and not t["live"]
    assert t["msg"] == shape3d.WORDS["error"]["text"] and t["active"] == "home-3d-open"
