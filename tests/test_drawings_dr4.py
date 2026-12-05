"""Ticket DR4. Tap an atom, in the large view only.

EXAMPLE (the ticket):
- In the large view, tapping an atom's letter or dot, or its row in the key,
  marks every atom of that element in the drawing and shows one short line
  under the drawing: the element's name and one fact.
- Tapping another replaces it; tapping the same one again, or Close, clears it.
- Carbon has no letters in these drawings, so it is reached from the key and
  marks the corners.
- moonlight/element_facts.json: one entry per element some drawing shows, each
  with the fact (at most 12 words), a source (IUPAC, RSC periodic table or NIST;
  name and address) and "signed": false. Nothing about health, dose, safety or
  what the medicine does.
- Keyboard (key rows are buttons, Enter/Space), aria-live polite, 44 px tap
  areas, no layout jump (the line's height is reserved).
- No network, no library, no change to the small drawing or to the SVG files.
  Does nothing while DR3's drawing-in runs; a tap during it finishes the drawing first.
- Scripts off: the large view is unchanged.
- Measured in a real browser from events, not fixed waits. Day and night, 390 and 1280.
"""

import json
import pathlib
import re
import shutil
import subprocess

import pytest

from moonlight import drawings, version

ROOT = pathlib.Path(__file__).resolve().parent.parent
FACTS_FILE = ROOT / "moonlight" / "element_facts.json"
WORDS_FILE = ROOT / "moonlight" / "drawing_words.json"
PAGE = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
SILDENAFIL = "CHEMBL192"
ZINC_ACETATE = "CHEMBL1200928"
LANATOSIDE_C = "CHEMBL506569"
LETTERED_CARBON = "CHEMBL1231840"   # the one drawing with a written C (a carbon that stands alone)


def _facts():
    return json.loads(FACTS_FILE.read_text(encoding="utf-8"))


def _drawing(chembl_id):
    return drawings.parse(drawings.load(chembl_id))


def _dialog_tag(html):
    return re.search(r"<dialog [^>]*>", html).group(0)


def _attr(tag, name):
    found = re.search(rf' {name}="([^"]*)"', tag)
    return found and found.group(1)


def _marks(html):
    """data-marks read back: {element: [(x, y, r, tappable)]}."""
    import html as h
    out = {}
    for part in h.unescape(_attr(_dialog_tag(html), "data-marks")).split(";"):
        element, _, spots = part.partition(":")
        out[element] = []
        for spot in spots.split(","):
            bits = spot.split(" ")
            out[element].append((float(bits[0]), float(bits[1]), float(bits[2]), bits[3:] == ["t"]))
    return out


# ---- the facts file -----------------------------------------------------------------------

def test_one_fact_for_every_element_a_drawing_shows_and_carbon():
    words = json.loads(WORDS_FILE.read_text(encoding="utf-8"))["words"]
    named = {w["key"].split("-", 1)[1] for w in words if w["key"].startswith("element-")}
    facts = _facts()["facts"]
    elements = [f["element"] for f in facts]
    assert len(elements) == len(set(elements)), "one entry each"
    assert set(elements) == named | {"C"}, "DR1's element names, and carbon for the corners"


def test_each_fact_is_short_sourced_and_unsigned():
    allowed = {"IUPAC": "https://iupac.org/", "RSC periodic table": "https://periodic-table.rsc.org/element/",
               "NIST": "https://physics.nist.gov/"}
    for f in _facts()["facts"]:
        assert f["signed"] is False, f["element"]
        assert 3 <= len(f["fact"].split()) <= 12, f["element"]
        assert f["fact"].endswith(".") and f["fact"][0].isupper(), f["element"]
        assert f["source"]["name"] in allowed, f["element"]
        assert f["source"]["url"].startswith(allowed[f["source"]["name"]]), f["element"]


def test_no_fact_is_about_health_dose_safety_or_medicines():
    banned = r"\b(health\w*|dose\w*|dosing|safe\w*|unsafe|danger\w*|poison\w*|toxic\w*|medic\w*|drug\w*|pill\w*|" \
             r"doctor\w*|treat\w*|cure\w*|heal\w*|body|bodies|bone\w*|blood|harm\w*|disease\w*|vitamin\w*|eat\w*)\b"
    for f in _facts()["facts"]:
        assert not re.search(banned, f["fact"], re.I), (f["element"], f["fact"])


def test_carbon_has_its_own_name_and_the_others_use_dr1s():
    by = {f["element"]: f for f in _facts()["facts"]}
    assert by["C"]["name"] == "carbon"
    assert all("name" not in f for e, f in by.items() if e != "C"), "DR1's words name the others"
    assert drawings.element_name("O") == "oxygen" and drawings.element_name("C") == "carbon"
    assert drawings.element_name("D") == "heavy hydrogen"


def test_the_fingerprint_reads_the_facts_file():
    assert "moonlight/element_facts.json" in version.served_files(ROOT)


# ---- what the server writes on the large view -----------------------------------------------

def test_sildenafil_marks_every_atom_of_each_element():
    d = _drawing(SILDENAFIL)
    marks = _marks(drawings.drawing_html(SILDENAFIL, "Sildenafil"))
    assert list(marks) == drawings.key_elements(d) + ["C"] == ["O", "N", "S", "H", "C"]
    assert [len(marks[e]) for e in ("O", "N", "S")] == [4, 6, 1]
    assert len(marks["C"]) == sum(a.symbol == "C" for a in d.atoms) == 22
    assert len(marks["H"]) == 1, "the H written beside sildenafil's NH"
    assert all(t for e in ("O", "N", "S", "H") for *_, t in marks[e]), "letters and dots are tapped"
    assert not any(t for *_, t in marks["C"]), "corners are reached from the key only"


def test_the_h_mark_sits_on_the_written_h():
    d = _drawing(SILDENAFIL)
    g = drawings.geometry(d)
    marks = _marks(drawings.drawing_html(SILDENAFIL, "Sildenafil"))
    (hx, hy, _, _), = marks["H"]
    nh = next(i for i, a in enumerate(d.atoms) if a.h and i in g.labels)
    x0, y0, x1, y1 = g.labels[nh].rects[1]
    assert abs(hx - (x0 + x1) / 2) < 0.11 and abs(hy - (y0 + y1) / 2) < 0.11


def test_dotted_atoms_ring_outside_their_dot():
    marks = _marks(drawings.drawing_html(SILDENAFIL, "Sildenafil"))
    assert all(r > drawings.DOT for e in ("O", "N", "S") for _, _, r, _ in marks[e])
    assert all(r < drawings.BOND / 2 for _, _, r, _ in marks["C"]), "a corner's ring does not reach the next corner"


def test_a_written_carbon_is_tapped_like_any_letter():
    marks = _marks(drawings.drawing_html(LETTERED_CARBON, "x"))
    assert any(t for *_, t in marks["C"])


def test_a_drawing_with_only_corners_and_metal_lists_carbon_last():
    marks = _marks(drawings.drawing_html(ZINC_ACETATE, "Zinc acetate"))
    assert list(marks) == ["O", "Zn", "C"]
    assert len(marks["Zn"]) == 1 and len(marks["C"]) == 4


def test_the_facts_for_this_drawing_ride_on_the_dialog():
    import html as h
    tag = _dialog_tag(drawings.drawing_html(ZINC_ACETATE, "Zinc acetate"))
    facts = json.loads(h.unescape(_attr(tag, "data-facts")))
    by = {f["element"]: f["fact"] for f in _facts()["facts"]}
    assert facts == {"O": ["Oxygen", by["O"]], "Zn": ["Zinc", by["Zn"]], "C": ["Carbon", by["C"]]}


def test_scripts_off_markup_is_as_before():
    """The key stays spans and the corner line a plain line: the buttons and the fact
    line are made by the script, so with scripts off the large view is unchanged."""
    html = drawings.drawing_html(SILDENAFIL, "Sildenafil")
    assert '<p class="mol-corner">Each corner is a carbon atom.</p>' in html
    key = re.search(r'<p class="mol-key">(.*?)</p>', html).group(1)
    assert "<button" not in key and key.count('<span class="mol-k">') == 4
    assert "mol-fact" not in html and "aria-live" not in html


def test_the_svg_files_and_the_small_drawing_are_untouched():
    html = drawings.drawing_html(SILDENAFIL, "Sildenafil")
    small = re.search(r'<div class="mol-pic">(<svg.*?</svg>)', html, re.S).group(1)
    assert "mol-marks" not in small and "data-marks" not in small
    file = re.sub(r' data-mol="[^"]*"', "", drawings.load(SILDENAFIL), count=1)
    file = re.sub(r"<title>.*?</title>", "<title>Drawing of the Sildenafil molecule</title>", file, count=1).strip()
    assert small == file, "the small drawing is the file, as DR1 shows it"
    for chembl_id in (SILDENAFIL, ZINC_ACETATE, LANATOSIDE_C):
        text = drawings.load(chembl_id)
        assert drawings.render(drawings.parse(text)) == text, chembl_id


def test_no_network_and_no_new_animation():
    for banned in ("http", "fetch(", "XMLHttpRequest", "import"):
        assert banned not in drawings.JS, banned
    assert "@import" not in drawings.CSS and "url(" not in drawings.CSS
    for selector in re.findall(r"([^{}]+)\{[^{}]*animation:", drawings.CSS):
        assert all(".mol-anim" in part for part in selector.split(",")), selector


# ---- in a real browser ------------------------------------------------------------------

def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


def build_page(path):
    day, night = drawings.site_colours(PAGE)

    def root(v):
        return ":root{" + ";".join(f"{k}:{x}" for k, x in v.items()) + "}"
    page = ("<!doctype html><html lang=en><meta charset=utf-8><title>t</title><style>" + root(day)
            + "body{background:var(--cream);color:var(--navy);font-family:system-ui,sans-serif;margin:16px}"
            + drawings.CSS + "</style>"
            + '<style id="night" media="not all">' + root(night) + "</style>"
            + "<body><h1>Sildenafil</h1>" + drawings.drawing_html(SILDENAFIL, "Sildenafil")
            + "<h1>Zinc acetate</h1>" + drawings.drawing_html(ZINC_ACETATE, "Zinc acetate")
            + "<script>" + drawings.JS + "</script></body></html>")
    path.write_text(page, encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def probe(tmp_path_factory):
    node = _node()
    page = build_page(tmp_path_factory.mktemp("dr4") / "page.html")
    lines = [drawings.element_name(f["element"]).capitalize() + ": " + f["fact"] for f in _facts()["facts"]]
    out = subprocess.run([node, str(ROOT / "tests" / "drawings_dr4" / "probe.js"), str(page), json.dumps(lines)],
                         capture_output=True, text=True, timeout=240)
    assert out.returncode == 0, out.stderr[-3000:]
    return json.loads(out.stdout)


VIEWS = ("390-day", "390-night", "1280-day", "1280-night")
NAVY = {"day": "rgb(16, 31, 49)", "night": "rgb(230, 223, 211)"}


def test_tapping_a_dot_marks_every_atom_of_that_element_and_shows_its_line(probe):
    by = {f["element"]: f["fact"] for f in _facts()["facts"]}
    for view in VIEWS:
        tap = probe[view]["tapO"]
        assert tap["marks"] == 4 and tap["pressed"] == ["O"], view
        assert tap["line"] == "Oxygen: " + by["O"], view
        assert tap["marksOnAtoms"] is True, view


def test_tapping_a_letter_works_too(probe):
    for view in VIEWS:
        assert probe[view]["tapLetterN"] == {"marks": 6, "pressed": ["N"]}, view
        assert probe[view]["tapLetterH"] == {"marks": 1, "pressed": ["H"]}, view


def test_another_replaces_it_and_the_same_again_clears_it(probe):
    for view in VIEWS:
        assert probe[view]["replace"] == {"marks": 1, "pressed": ["S"], "line": True}, view
        assert probe[view]["again"] == {"marks": 0, "pressed": [], "line": ""}, view


def test_carbon_from_the_key_marks_the_corners(probe):
    by = {f["element"]: f["fact"] for f in _facts()["facts"]}
    for view in VIEWS:
        c = probe[view]["carbon"]
        assert c["marks"] == 22 and c["pressed"] == ["C"] and c["line"] == "Carbon: " + by["C"], view
        assert c["keyText"] == "C carbon", view
        assert c["keyShown"] == ["O oxygen", "N nitrogen", "S sulfur", "H hydrogen", "C carbon"], "as seen on screen"


def test_close_clears_it(probe):
    for view in VIEWS:
        assert probe[view]["afterClose"] == {"marks": 0, "pressed": [], "line": ""}, view


def test_a_tap_during_the_drawing_in_finishes_it_and_selects_nothing(probe):
    for view in VIEWS:
        d = probe[view]["duringDraw"]
        assert d["animatingAtTap"] is True and d["sinceOpen"] < d["total"], view
        assert d["after"] == {"animating": False, "letters": 1, "key": 1, "marks": 0, "pressed": [], "line": ""}, view


def test_keyboard_enter_and_space_on_the_key_rows(probe):
    for view in VIEWS:
        k = probe[view]["keyboard"]
        assert k["focusOnOpen"] == "Close", "opening still puts the reader on Close"
        assert k["enter"] == ["O"] and k["space"] == ["N"], view
        assert k["allButtons"] is True, view


def test_the_line_is_announced_politely(probe):
    for view in VIEWS:
        assert probe[view]["live"] == {"ariaLive": "polite", "role": None}, view


def test_tap_areas_are_44_px(probe):
    for view in VIEWS:
        assert probe[view]["keySizes"]["minHeight"] >= 44 and probe[view]["keySizes"]["minWidth"] >= 44, view
        assert probe[view]["offCentre"] == {"distance": 21, "pressed": ["S"]}, view
        assert probe[view]["farAway"] == {"pressed": []}, view


def test_no_layout_jump(probe):
    for view in VIEWS:
        boxes = probe[view]["boxes"]
        assert boxes["before"] == boxes["selected"] == boxes["carbon"] == boxes["cleared"], view
    for view in ("390-day", "1280-day"):
        assert probe[view]["everyLineFits"]["over"] == [], "every fact fits the reserved height"


def test_night_and_day_colours(probe):
    for view in VIEWS:
        side = view.split("-")[1]
        assert probe[view]["ring"] == NAVY[side], view
        assert probe[view]["lineColour"] == NAVY[side], view


def test_the_metal_medicine(probe):
    by = {f["element"]: f["fact"] for f in _facts()["facts"]}
    for view in VIEWS:
        z = probe[view]["zinc"]
        assert z["keys"] == ["O", "Zn", "C"], view
        assert z["tapZn"] == {"marks": 1, "pressed": ["Zn"], "line": "Zinc: " + by["Zn"]}, view
        assert z["carbon"] == 4, view


def test_the_small_drawing_never_changes(probe):
    for view in VIEWS:
        assert probe[view]["small"] == probe[view]["smallBefore"], view


def test_no_new_request(probe):
    assert probe["requests"] == 1


def test_scripts_off_the_large_view_is_unchanged(probe):
    assert probe["noScript"] == {"dialogOpen": False, "keyButtons": 0, "factLine": 0, "marks": 0,
                                 "sameDialog": True}
