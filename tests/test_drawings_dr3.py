"""Ticket DR3. The molecule draws itself in the large view.

EXAMPLE (the ticket):
- The first time the large view opens on a page, the drawing traces itself in:
  rings and bonds draw stroke by stroke, then the atom letters and coloured dots
  fade in, then the key. 1.5 to 2.5 seconds in all, by the molecule's size,
  with a gentle ease.
- It never runs again on that page unless the reader taps "Draw again"
  (button words unsigned, for Kashish).
- Pure CSS and SVG (stroke-dasharray): no library, no new request.
- prefers-reduced-motion: no animation, the drawing simply appears.
- The small drawing never animates. Night view the same. Scripts off: nothing changes.
- No layout jumps.
"""

import json
import pathlib
import re
import shutil
import subprocess

import pytest

from moonlight import drawings

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIR = ROOT / "moonlight" / "drawings"
PAGE = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
SILDENAFIL = "CHEMBL192"
LANATOSIDE_C = "CHEMBL506569"   # the drawing with the most bonds (77)


def _drawing(chembl_id):
    return drawings.parse(drawings.load(chembl_id))


def _dialog_tag(html):
    return re.search(r"<dialog [^>]*>", html).group(0)


def _subpaths(svg_text):
    """The lines path's and the wedge path's pieces, in the order the file draws them."""
    paths = re.findall(r'<path vector-effect="non-scaling-stroke"( fill="currentColor")? d="([^"]*)"/>', svg_text)
    lines = [d for wedge, d in paths if not wedge]
    wedges = [d for wedge, d in paths if wedge]
    count = lambda ds: sum(len(re.findall("M", d)) for d in ds)  # noqa: E731
    return count(lines), count(wedges)


# ---- the plan, written by the server ----------------------------------------------------

def test_total_time_is_1_5_to_2_5_seconds_by_size():
    small = drawings.draw_plan(_drawing("CHEMBL1200689"))     # nitric oxide, one bond
    mid = drawings.draw_plan(_drawing(SILDENAFIL))
    big = drawings.draw_plan(_drawing(LANATOSIDE_C))
    assert small["total"] == 1500
    assert big["total"] == 2500
    assert 1500 < mid["total"] < 2500
    for path in sorted(DIR.glob("*.svg"))[::53]:
        plan = drawings.draw_plan(drawings.parse(path.read_text(encoding="utf-8")))
        assert 1500 <= plan["total"] <= 2500, path.name


def test_strokes_then_letters_and_dots_then_the_key():
    for chembl_id in (SILDENAFIL, LANATOSIDE_C, "CHEMBL1200689"):
        plan = drawings.draw_plan(_drawing(chembl_id))
        last_stroke_ends = plan["gap"] * max(plan["lines"] + plan["wedges"]) + plan["stroke"]
        assert plan["letters"] >= last_stroke_ends * 0.85, "letters wait for nearly all the strokes"
        assert plan["key"] > plan["letters"]
        assert plan["key"] + plan["fade"] <= plan["total"]
        assert plan["stroke"] > 0 and plan["fade"] > 0


def test_one_step_for_every_piece_of_line_and_wedge():
    for path in sorted(DIR.glob("*.svg"))[::61]:
        text = path.read_text(encoding="utf-8")
        plan = drawings.draw_plan(drawings.parse(text))
        assert (len(plan["lines"]), len(plan["wedges"])) == _subpaths(text), path.name


def test_bonds_are_traced_like_a_pen_each_touching_what_is_already_drawn():
    """Stroke by stroke: every bond after the first touches an atom already drawn,
    unless the molecule has a second piece (a salt) and the pen starts it fresh."""
    for chembl_id in (SILDENAFIL, LANATOSIDE_C):
        d = _drawing(chembl_id)
        order = drawings.bond_order(d)
        assert sorted(order) == list(range(len(d.bonds)))
        drawn, fresh_starts = set(), 0
        for k in order:
            b = d.bonds[k]
            if drawn and b.a not in drawn and b.b not in drawn:
                fresh_starts += 1
            drawn.update((b.a, b.b))
        assert fresh_starts == 0, chembl_id


def test_two_lines_of_one_double_bond_draw_together():
    d = _drawing(SILDENAFIL)
    g = drawings.geometry(d)
    plan = drawings.draw_plan(d)
    by_bond = {}
    for (k, *_), step in zip(g.lines, plan["lines"]):
        by_bond.setdefault(k, set()).add(step)
    assert all(len(steps) == 1 for steps in by_bond.values())
    assert any(d.bonds[k].order == 2 for k in by_bond)


def test_the_dialog_carries_the_plan_and_the_page_needs_no_request():
    html = drawings.drawing_html(SILDENAFIL, "Sildenafil")
    tag = _dialog_tag(html)
    plan = drawings.draw_plan(_drawing(SILDENAFIL))
    assert f'data-draw-total="{plan["total"]}"' in tag
    steps = re.search(r'data-draw-steps="([^"]*)"', tag).group(1)
    lines, _, wedges = steps.partition("|")
    assert [int(s) for s in lines.split()] == plan["lines"]
    assert [int(s) for s in wedges.split()] == plan["wedges"]
    for name in ("gap", "stroke", "letters", "key", "fade"):
        assert f"--mol-{name}:{plan[name]}ms" in tag
    assert "@import" not in drawings.CSS and "url(" not in drawings.CSS
    assert "http" not in drawings.JS and "fetch(" not in drawings.JS and "import" not in drawings.JS


def test_draw_again_button_hidden_in_the_markup_and_its_words_unsigned():
    html = drawings.drawing_html(SILDENAFIL, "Sildenafil")
    assert '<button type="button" class="mol-again" hidden>Draw again</button>' in html
    word = drawings.WORDS["again"]
    assert word["text"] == "Draw again" and word["signed"] is False and word["n"] == "M41"
    words = json.loads((ROOT / "moonlight" / "drawing_words.json").read_text(encoding="utf-8"))
    assert "DR3" in words["note"]


def test_only_the_large_view_animates_and_reduced_motion_is_respected():
    css = drawings.CSS
    rules = re.findall(r"([^{}]+)\{[^{}]*animation:", css)
    assert rules, "the drawing is animated with CSS"
    for selector in rules:
        for part in selector.split(","):
            assert ".mol-anim" in part, part
    assert "stroke-dasharray" in css
    start = css.index("@media (prefers-reduced-motion:no-preference){")
    depth, end = 0, start
    for end in range(css.index("{", start), len(css)):
        depth += {"{": 1, "}": -1}.get(css[end], 0)
        if depth == 0:
            break
    outside = css[:start] + css[end + 1:]
    assert "animation:" not in outside, "every animation sits inside the no-preference block"
    assert "prefers-reduced-motion" in drawings.JS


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
            + "<h1>Lanatoside C</h1>" + drawings.drawing_html(LANATOSIDE_C, "Lanatoside C")
            + "<script>" + drawings.JS + "</script></body></html>")
    path.write_text(page, encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def probe(tmp_path_factory):
    node = _node()
    page = build_page(tmp_path_factory.mktemp("dr3") / "page.html")
    out = subprocess.run([node, str(ROOT / "tests" / "drawings_dr3" / "probe.js"), str(page)],
                         capture_output=True, text=True, timeout=180)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout)


def test_first_open_draws_stroke_by_stroke(probe):
    first = probe["first"]
    assert first["animating"] is True
    assert first["pieces"] > 40, "one path for each piece of line, so bonds draw one by one"
    assert first["drawnEarly"] < first["pieces"], "early on, not every bond is drawn yet"
    assert first["lettersEarly"] < 0.5 and first["keyEarly"] < 0.5, "letters and key wait"
    assert first["animating_after"] is False, "it ends by itself"
    assert first["lettersAfter"] == 1 and first["keyAfter"] == 1 and first["dashAfter"] == "none"
    assert first["againVisible"] is True


def test_it_runs_once_then_draw_again_replays_it(probe):
    assert probe["reopen"]["animating"] is False, "never again on that page by itself"
    assert probe["reopen"]["pieces"] == probe["first"]["pieces"], "no second copy of the drawing"
    assert probe["again"]["animating"] is True and probe["again"]["lettersEarly"] < 0.5
    assert probe["again"]["animating_after"] is False


def test_the_big_molecule_takes_longer_but_no_more_than_2_5_seconds(probe):
    assert probe["big"]["animating"] is True
    assert probe["big"]["total"] == 2500 and probe["first"]["total"] < 2500
    assert probe["big"]["animating_after"] is False


def test_closing_midway_finishes_the_drawing(probe):
    assert probe["closedMidway"] == {"animating": False, "letters": 1}
    assert probe["closedMidwayAt"]["sinceOpen"] < probe["closedMidwayAt"]["total"], "closed before it could end by itself"


def test_no_layout_jumps(probe):
    for name in ("first", "again", "big"):
        assert probe[name]["boxesEarly"] == probe[name]["boxesAfter"], name


def test_the_small_drawing_never_animates(probe):
    assert probe["smallAnimations"] == 0
    files = [drawings.load(i) for i in (SILDENAFIL, LANATOSIDE_C)]
    assert probe["smallPaths"] == [f.count("<path") for f in files], "the small drawing keeps its own paths"


def test_night_view_the_same(probe):
    assert probe["night"]["animating"] is True
    assert probe["night"]["line"] == "rgb(121, 199, 194)"


def test_reduced_motion_shows_the_final_drawing_at_once(probe):
    assert probe["reduced"] == {"animating": False, "animations": 0, "letters": 1, "key": 1, "againHidden": True}


def test_no_new_request(probe):
    assert probe["requests"] == 1, "the page itself, and nothing else"


def test_scripts_off_nothing_changes(probe):
    assert probe["noScript"] == {"dialogOpen": False, "againHidden": True, "smallAnimations": 0}
