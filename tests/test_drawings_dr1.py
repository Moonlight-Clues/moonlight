"""Ticket DR1. The molecule drawings for medicine pages (nothing live: MED3's switch is off).

EXAMPLE (Kashish, 4 Dec: teal line art, drawn by us, medicine page only):
- Sildenafil (CHEMBL192) has one SVG, moonlight/drawings/CHEMBL192.svg, in our
  own style: one line weight, round joins, no background, no fixed size, and
  the site's teal through the CSS variable --teal-text, which night view changes.
- Its title, for screen readers, is word M11: "Drawing of the Sildenafil molecule".
- Read back from the SVG, the structure is sildenafil's SMILES again (same atoms
  and bonds). A drawing with one letter or one wedge changed does not pass.
- Every small molecule with a SMILES has a drawing or a line in the skipped
  list saying why. Nothing without a SMILES has one (MAIN 8: "Unknown" too).
- Rings are regular, nothing overlaps, the longest side lies flat, wedges are kept.
- The large view: the key lists only this molecule's elements,
  "O oxygen · N nitrogen · S sulfur", then "Each corner is a carbon atom."
  It opens by tap and by keyboard, closes with Escape or Close, and with
  scripts off the small drawing simply stays.
- The dots pass contrast in day and night and stay apart for colour-blind readers.
- The new words are numbered after MP1's M16 and are all unsigned.
"""

import json
import pathlib
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from moonlight import drawings  # noqa: E402

# OT2: the drawings were made from the 26.09 facts; they are checked against those.
FACTS = json.loads((ROOT / "tests" / "fixtures" / "medicine_facts_26_09.json").read_text(encoding="utf-8"))["medicines"]
DIR = ROOT / "moonlight" / "drawings"
FILES = sorted(DIR.glob("*.svg"))
SKIPPED = json.loads((DIR / "skipped.json").read_text(encoding="utf-8"))
PAGE = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
SILDENAFIL = (DIR / "CHEMBL192.svg").read_text(encoding="utf-8")
SVG = "{http://www.w3.org/2000/svg}"


def _shape(path):
    d = drawings.parse(path.read_text(encoding="utf-8"))
    return d.height / d.width


TALLEST = max(FILES, key=_shape).stem if FILES else ""
TINIEST = min(FILES, key=_shape).stem if FILES else ""


# ---- the files (no RDKit needed) -------------------------------------------------

def test_sildenafil_is_drawn_in_our_own_style():
    root = ET.fromstring(SILDENAFIL)
    assert root.tag == SVG + "svg" and root.get("role") == "img"
    assert root.get("viewBox") and root.get("width") is None and root.get("height") is None
    assert "color:var(--teal-text,#2F7778)" in root.get("style")
    assert root.get("stroke") == "currentColor" and root.get("fill") == "none"
    assert root.get("stroke-linejoin") == "round" and root.get("stroke-linecap") == "round"
    assert len(set(re.findall(r'stroke-width="([^"]+)"', SILDENAFIL))) == 1, "one line weight"
    assert root.find(SVG + "rect") is None, "no background"
    colours = set(re.findall(r"#[0-9A-Fa-f]{3,8}", SILDENAFIL))
    assert colours == {"#2F7778"}, "one colour: the site's teal, and only as the variable's fallback"


def test_the_teal_is_the_sites_own_variable_and_night_changes_it():
    day, night = drawings.site_colours(PAGE)
    assert day["--teal-text"].upper() == "#2F7778"
    assert night["--teal-text"].upper() != day["--teal-text"].upper()


def test_title_is_word_m11():
    root = ET.fromstring(SILDENAFIL)
    assert root[0].tag == SVG + "title", "the title comes first, so screen readers find it"
    assert root[0].text == "Drawing of the Sildenafil molecule"
    assert drawings.WORDS["title"]["text"] == "Drawing of the {name} molecule"
    assert drawings.WORDS["title"]["n"] == "M11"


def test_every_file_has_a_title_and_is_exactly_what_its_own_record_draws():
    assert len(FILES) > 4000
    for path in FILES:
        text = path.read_text(encoding="utf-8")
        drawing = drawings.parse(text)
        assert drawing.title.startswith("Drawing of the ") and drawing.title.endswith(" molecule"), path.name
        assert drawings.render(drawing) == text, f"{path.name} is not what its record draws"


def test_every_small_molecule_with_a_smiles_is_drawn_or_listed_as_skipped():
    drawn = {p.stem for p in FILES}
    with_smiles = {i for i, f in FACTS.items() if f.get("smiles")}
    assert drawn | set(SKIPPED) == with_smiles
    assert not drawn & set(SKIPPED)
    assert all(isinstance(why, str) and why for why in SKIPPED.values())
    # MAIN 8: "Unknown" gets a drawing only with a SMILES; today none has one.
    assert not [i for i in drawn if not FACTS[i].get("smiles")]
    assert all(FACTS[i]["drugType"] in ("Small molecule", "Unknown") for i in drawn)


def test_the_longest_side_lies_flat():
    for path in FILES:
        d = drawings.parse(path.read_text(encoding="utf-8"))
        assert d.width >= d.height, path.name


def test_a_molecule_too_large_to_read_small_has_no_drawing():
    """MAIN 8: a 140 px drawing only if, at that size, its bonds are about 9 px long or longer. Measured, not counted."""
    biggest = max((i for i, f in FACTS.items() if f.get("smiles")), key=lambda i: len(FACTS[i]["smiles"]))
    assert SKIPPED[biggest] == "too large to read small"
    assert drawings.SMALL_PX == 140 and drawings.MIN_BOND_PX == 9
    smallest = 99.0
    for path in FILES:
        d = drawings.parse(path.read_text(encoding="utf-8"))
        assert drawings.bond_px(d) >= drawings.MIN_BOND_PX, path.name
        assert d.bonds, f"{path.name}: a lone atom is not a molecule drawing"
        smallest = min(smallest, drawings.bond_px(d))
    assert smallest < drawings.MIN_BOND_PX + 0.5, "the rule is the measured bond, so some drawing sits right at it"
    assert not hasattr(drawings, "MAX_ATOMS"), "not by atom count"
    assert not any("too big" in why for why in SKIPPED.values())


def test_bond_px_is_the_usual_bond_measured_at_140_px():
    d = drawings.parse(SILDENAFIL)
    assert round(drawings.bond_px(d), 1) == round(drawings.BOND * 140 / d.width, 1)


# ---- the markup for the medicine page ----------------------------------------------

def test_no_drawing_no_markup():
    assert drawings.drawing_html("CHEMBL0", "Nothing") == ""
    no_smiles = next(i for i, f in FACTS.items() if f["drugType"] == "Unknown")
    assert drawings.drawing_html(no_smiles, "Unknown thing") == ""


def test_markup_small_drawing_large_view_key_and_words():
    html = drawings.drawing_html("CHEMBL192", "sildenafil <b>")
    assert html.startswith('<figure class="mol"') and html.endswith("</figure>")
    assert "<title>Drawing of the sildenafil &lt;b&gt; molecule</title>" in html, "the page's own name, escaped"
    assert "data-mol" not in html, "the record stays in the file, not in the page"
    # scripts off: the button is hidden, the dialog is closed, the drawing is simply there
    assert re.search(r'<button type="button" class="mol-open" aria-label="See the molecule larger" hidden>', html)
    assert "<dialog" in html and "<dialog open" not in html
    key = re.search(r'<p class="mol-key">(.*?)</p>', html).group(1)
    # MAIN 8: sildenafil's NH shows an H letter, so the key names it too
    assert re.sub(r"<[^>]+>", "", key) == "O oxygen · N nitrogen · S sulfur · H hydrogen"
    assert key.count('class="mol-sw') == 3, "a dot swatch only for letters that have a dot: the H in NH has none"
    assert '<p class="mol-corner">Each corner is a carbon atom.</p>' in html
    assert re.search(r'<button type="button" class="mol-close">Close</button>', html)
    assert "Drawn by Moonlight from ChEMBL data (CC BY-SA 3.0)" in html
    # MAIN 8: the zoom icon and the credit have their own space under the drawing
    assert html.index("</svg>") < html.index('class="mol-open"') < html.index('class="mol-credit"') < html.index("<dialog")
    assert ".mol-pic{position:relative;padding-bottom:24px}" in drawings.CSS, "a strip under the drawing for the icon"
    assert html.count("<svg") == 2, "the drawing and the little magnifier; the large view reuses the drawing"


def test_key_lists_only_this_molecules_elements():
    for path in FILES[::97]:
        d = drawings.parse(path.read_text(encoding="utf-8"))
        html = drawings.drawing_html(path.stem, "x")
        shown = re.findall(r"<b>([A-Za-z]+)</b>", re.search(r'<p class="mol-key">(.*?)</p>', html).group(1)) \
            if 'class="mol-key"' in html else []
        assert shown == drawings.key_elements(d), path.name
        letters = {drawings.letter(a) for a in d.atoms if drawings.has_dot(a)}
        if any(a.h for a in d.atoms if a.symbol != "C"):
            letters.add("H")   # MAIN 8: the H written in OH or NH is a letter a child sees
        assert set(shown) == letters, path.name


def test_key_lists_hydrogen_whenever_an_h_letter_shows():
    """MAIN 8: a child who sees the letter H (in OH, NH) finds it in the key."""
    with_h = without_h = 0
    for path in FILES[::41]:
        text = path.read_text(encoding="utf-8")
        d = drawings.parse(text)
        letters = "".join(re.sub(r"<[^>]+>", "", t) for t in re.findall(r"<text[^>]*>(.*?)</text>", text))
        shows_h = "H" in re.sub(r"Hg|Ho|Hf|He|Hs", "", letters)
        assert ("H" in drawings.key_elements(d)) == shows_h, path.name
        with_h += shows_h
        without_h += not shows_h
    assert with_h > 20 and without_h > 5



def test_new_words_are_numbered_after_mp1_and_unsigned():
    words = json.loads((ROOT / "moonlight" / "drawing_words.json").read_text(encoding="utf-8"))
    new = [w for w in words["words"] if w["n"] != "M11" and w["n"]]
    assert [w["n"] for w in new] == [f"M{17 + k}" for k in range(len(new))]
    assert all(w["signed"] is False for w in new)
    texts = [w["text"] for w in new]
    assert texts[:3] == ["See the molecule larger", "Close", "Each corner is a carbon atom."]
    credit = [w for w in words["words"] if w["key"] == "credit"][0]
    assert credit["text"] == "Drawn by Moonlight from ChEMBL data (CC BY-SA 3.0)" and credit["signed"] is False
    # every element letter any drawing shows has a name
    seen = set()
    for path in FILES:
        seen.update(drawings.key_elements(drawings.parse(path.read_text(encoding="utf-8"))))
    named = {w["key"].split("-", 1)[1] for w in new if w["key"].startswith("element-")}
    assert seen == named, "a name for every element drawn, and no name for one never drawn"


# ---- the colours ------------------------------------------------------------------

def _lum(rgb):
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _contrast(a, b):
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


@pytest.mark.parametrize("view", ["day", "night"])
def test_letters_on_dots_pass_contrast(view):
    palette = drawings.palette(PAGE)[view]
    assert set(palette["dots"]) == {"O", "N", "S", "halogen", "P", "other"}
    for group, dot in palette["dots"].items():
        # DS1 (MAIN 8, 5 Dec): the letter on a dot is dot_letter (#101F31 at night, the day letter by day)
        assert _contrast(palette["dot_letter"], dot) >= 4.5, (view, group)
    assert _contrast(palette["line"], palette["paper"]) >= 4.5, "the teal lines on the page"
    assert _contrast(palette["letter"], palette["paper"]) >= 4.5


@pytest.mark.parametrize("view", ["day", "night"])
@pytest.mark.parametrize("sight", ["usual", "protan", "deutan", "tritan"])
def test_dots_stay_apart_for_colour_blind_readers(view, sight):
    dots = drawings.palette(PAGE)[view]["dots"]
    names = sorted(dots)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            apart = drawings.colour_distance(drawings.as_seen(dots[a], sight), drawings.as_seen(dots[b], sight))
            assert apart >= 8, (view, sight, a, b, round(apart, 1))


def test_css_builds_the_dots_from_the_sites_own_colours():
    assert "var(--paper)" in drawings.CSS and "var(--navy)" in drawings.CSS and "var(--teal)" in drawings.CSS
    assert "prefers-color-scheme" not in drawings.CSS, "night comes from the site's own variables (NV1's button too)"


# ---- the chemistry (RDKit: requirements-build.txt) ----------------------------------

@pytest.fixture(scope="module")
def build():
    pytest.importorskip("rdkit", reason="the chemistry check needs RDKit (requirements-build.txt)")
    import build_drawings
    return build_drawings


def test_every_drawing_reads_back_as_its_own_smiles(build):
    wrong = build.check(DIR, FACTS)
    assert wrong == [], wrong[:5]


def test_one_changed_letter_or_wedge_stops_the_build(build, tmp_path):
    good = drawings.parse(SILDENAFIL)
    assert build.matches(good, FACTS["CHEMBL192"]["smiles"])
    sulfur = next(k for k, a in enumerate(good.atoms) if a.symbol == "S")
    atoms = list(good.atoms)
    atoms[sulfur] = atoms[sulfur]._replace(symbol="O")
    assert not build.matches(good._replace(atoms=tuple(atoms)), FACTS["CHEMBL192"]["smiles"])
    # a wedge turned into a hash is the mirror-image medicine: not the same
    chiral = next(p for p in FILES if any(b.mark == "w" for b in drawings.parse(p.read_text(encoding="utf-8")).bonds))
    d = drawings.parse(chiral.read_text(encoding="utf-8"))
    assert build.matches(d, FACTS[chiral.stem]["smiles"])
    k = next(k for k, b in enumerate(d.bonds) if b.mark == "w")
    bonds = list(d.bonds)
    bonds[k] = bonds[k]._replace(mark="h")
    flipped = d._replace(bonds=tuple(bonds))
    assert not build.matches(flipped, FACTS[chiral.stem]["smiles"])
    # ... and the check command says so and fails
    (tmp_path / "skipped.json").write_text("{}", encoding="utf-8")
    (tmp_path / (chiral.stem + ".svg")).write_text(drawings.render(flipped), encoding="utf-8")
    wrong = build.check(tmp_path, {chiral.stem: FACTS[chiral.stem]})
    assert len(wrong) == 1 and chiral.stem in wrong[0]
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_drawings.py"), "check", "--dir", str(tmp_path)],
                          capture_output=True, text=True)
    assert done.returncode != 0 and chiral.stem in done.stdout + done.stderr


def test_stereo_wedges_are_kept(build):
    from rdkit import Chem
    checked = 0
    for path in FILES[::23]:
        mol = Chem.MolFromSmiles(FACTS[path.stem]["smiles"])
        centres = Chem.FindMolChiralCenters(mol, includeUnassigned=False, useLegacyImplementation=False)
        d = drawings.parse(path.read_text(encoding="utf-8"))
        wedges = [b for b in d.bonds if b.mark in ("w", "h")]
        if centres:
            checked += 1
            assert wedges, path.name
    assert checked > 50


def test_rings_regular_and_nothing_overlaps(build):
    for path in FILES[::7]:
        d = drawings.parse(path.read_text(encoding="utf-8"))
        assert build.problems(d) == [], path.name


def test_build_is_repeatable_and_names_the_title(build):
    d, why = build.depict(FACTS["CHEMBL192"]["smiles"], "Sildenafil")
    assert why == "" and drawings.render(d) == SILDENAFIL
    d, why = build.depict("not a smiles", "x")
    assert d is None and why


# ---- the large view, in a real browser ----------------------------------------------

def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


@pytest.fixture(scope="module")
def probe(tmp_path_factory):
    node = _node()
    d = tmp_path_factory.mktemp("dr1")
    day, night = drawings.site_colours(PAGE)
    def root(v):
        return ":root{" + ";".join(f"{k}:{x}" for k, x in v.items()) + "}"
    page = ("<!doctype html><html lang=en><meta charset=utf-8><title>t</title><style>" + root(day)
            + "body{background:var(--cream);color:var(--navy)}" + drawings.CSS + "</style>"
            + '<style id="night" media="not all">' + root(night) + "</style>"
            + "<body><h1>Sildenafil</h1>" + drawings.drawing_html("CHEMBL192", "Sildenafil")
            + drawings.drawing_html(TALLEST, "tall") + drawings.drawing_html(TINIEST, "tiny")
            + "<script>" + drawings.JS + "</script></body></html>")
    (d / "page.html").write_text(page, encoding="utf-8")
    out = subprocess.run([node, str(ROOT / "tests" / "drawings_dr1" / "probe.js"), str(d / "page.html")],
                         capture_output=True, text=True, timeout=180)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout)


def test_large_view_opens_by_tap_and_by_keyboard_and_closes(probe):
    assert probe["start"] == {"buttonHidden": False, "dialogOpen": False, "smallWidth": 140}
    assert probe["tap"]["dialogOpen"] and probe["tap"]["largeWidth"] > 300
    assert probe["tap"]["sameAddress"], "no new address"
    assert probe["escape"] == {"dialogOpen": False, "focusBack": True}
    assert probe["keyboardFocus"] and probe["keyboard"]["dialogOpen"], "Tab to the drawing, Enter opens it"
    assert probe["closeButton"] == {"dialogOpen": False, "focusBack": True}


def test_dots_show_only_in_the_large_view(probe):
    assert probe["dots"]["small"] == "none"
    assert probe["dots"]["large"] != "none"
    assert probe["dots"]["count"] == 11, "sildenafil: 6 N, 4 O, 1 S"
    assert len(set(probe["dots"]["fills"])) == 3, "three elements, three colours"


def test_night_view_recolours_lines_and_dots(probe):
    assert probe["colour"]["day"]["line"] == "rgb(47, 119, 120)"
    assert probe["colour"]["night"]["line"] == "rgb(121, 199, 194)"
    assert probe["colour"]["day"]["dot"] != probe["colour"]["night"]["dot"]


def test_credit_and_zoom_icon_never_overlap_the_drawing(probe):
    """MAIN 8. Measured in the browser, for a tall drawing, a tiny one and sildenafil."""
    assert len(probe["space"]) == 3
    for box in probe["space"]:
        assert box["iconTop"] >= box["drawingBottom"], box
        assert box["creditTop"] >= box["iconBottom"], box
        assert box["tapHeight"] >= 44 and box["tapCoversDrawing"], box


def test_scripts_off_the_small_drawing_simply_stays(probe):
    assert probe["noScript"] == {"buttonHidden": True, "dialogOpen": False, "smallWidth": 140, "drawingVisible": True}



# ---- MAIN 8: the drawings are in the build fingerprint (CL2's rule) -----------------

def test_every_drawing_file_is_in_the_fingerprint():
    from moonlight import version
    served = set(version.served_files(ROOT))
    tracked = set(subprocess.run(["git", "ls-files", "moonlight/drawings"], cwd=str(ROOT), capture_output=True,
                                 text=True, check=True).stdout.splitlines())
    assert len(FILES) > 5000
    for path in FILES:
        assert "moonlight/drawings/" + path.name in served, path.name
    assert "moonlight/drawings/skipped.json" in served
    assert {rel for rel in served if rel.startswith("moonlight/drawings/")} == tracked


def test_one_changed_byte_in_a_drawing_changes_the_fingerprint(tmp_path):
    from moonlight import version
    for rel, body in {"moonlight/a.py": b"A = 1\n", "web/index.html": b"<html></html>\n",
                      "moonlight/drawings/CHEMBL192.svg": b"<svg/>\n", "moonlight/drawings/skipped.json": b"{}\n",
                      "moonlight/drawings/__pycache__/x.pyc": b"cache\n"}.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_bytes(body)
    assert version.served_files(tmp_path) == ["moonlight/a.py", "moonlight/drawings/CHEMBL192.svg",
                                              "moonlight/drawings/skipped.json", "web/index.html"]
    before = version.fingerprint(tmp_path)
    (tmp_path / "moonlight/drawings/CHEMBL192.svg").write_bytes(b"<svg />\n")
    after = version.fingerprint(tmp_path)
    assert after != before
    (tmp_path / "moonlight/drawings/CHEMBL25.svg").write_bytes(b"<svg/>\n")
    assert version.fingerprint(tmp_path) != after, "a new drawing changes it too"


def test_the_sheet_shows_three_borderline_molecules_at_9_10_and_11():
    sheet = (ROOT / "docs" / "dr1" / "sheet.html").read_text(encoding="utf-8")
    row = sheet[sheet.index('<div class="choose">'):]
    row = row[:row.index("<h2>")]
    assert row.count('class="choose-one"') == 9, "three molecules, each at 9, 10 and 11"
    for px in (9, 10, 11):
        assert row.count(f"bonds {px} px") == 3

