"""Ticket DS1b (fixes from DA-3 and DA-4). Quick checks of the four fixes; the browser numbers are in docs/ds1b/README.md."""

import pathlib
import re

from moonlight import disease_page, medicine_page

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
EDGES = "top:calc(50% - max(50%,23px));bottom:calc(50% - max(50%,23px))"


def test_1_the_card_name_links_have_a_tap_area_made_from_edges_not_a_transform():
    css = medicine_page.PAGE_CSS if hasattr(medicine_page, "PAGE_CSS") else pathlib.Path(medicine_page.__file__).read_text()
    assert EDGES in css and "translateY(-50%)" not in css
    assert EDGES in disease_page.LINK_CSS and "position:relative" in disease_page.LINK_CSS
    assert "font-size" not in disease_page.LINK_CSS, "the text keeps its size"


def test_2_show_more_is_settled_before_the_first_paint_so_nothing_moves_after_it():
    html = disease_page._about({"description": "Words.", "also_called": ["A"]})
    assert html.endswith("</script>") and 'getElementById("about-more")' in html and "m.hidden=" in html


def test_3_the_doctor_line_has_10_px_sides_at_390_and_below_and_keeps_its_size():
    assert re.search(r"@media\(max-width:390px\)\{\.doctor-line\{padding-left:10px;padding-right:10px\}\}", PAGE)
    assert "font-size:13px;line-height:1.5;font-weight:650" in PAGE


def test_4_the_folded_box_triangle_is_one_inline_svg_polygon_16_px_in_every_summary():
    svg = disease_page.TRIANGLE_SVG
    assert 'aria-hidden="true"' in svg and 'width="16" height="16"' in svg and 'fill="currentColor"' in svg
    assert svg.count("<polygon") == 1 and len(svg.split("points=")[1].split('"')[1].split()) == 3
    assert ".wider-box summary .tri{" in PAGE and ".wider-box[open]>summary .tri{transform:rotate(90deg)}" in PAGE
    assert re.search(r"\.wider-box summary \.tri\{[^}]*width:16px;height:16px", PAGE)
    assert "conic-gradient" not in PAGE and "clip-path" not in PAGE, "flat fills only; older tests forbid clip-path"
    for box in re.findall(r'<details class="wider-box"[^>]*>\s*<summary[^>]*>.{0,40}', PAGE):
        assert "<svg" in box, box
