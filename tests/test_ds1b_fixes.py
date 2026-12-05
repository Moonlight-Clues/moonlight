"""Ticket DS1b (fixes from DA-3 and DA-4). Quick checks of the four fixes; the browser numbers are in docs/ds1b/README.md."""

import pathlib
import re

from moonlight import disease_page, medicine_page

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
EDGES = "top:calc(50% - max(50%,23px));bottom:calc(50% - max(50%,23px))"


def test_1_the_name_and_year_links_have_tap_areas_made_from_edges_not_a_transform():
    css = pathlib.Path(medicine_page.__file__).read_text()
    assert "translateY(-50%)" not in css
    assert "top:min(0px,calc(100% - 46px));bottom:0" in css, "the name link's area grows upward, clear of the Source record link"
    assert "top:min(0px,calc(100% - 46px));bottom:0" in disease_page.LINK_CSS and "position:relative" in disease_page.LINK_CSS
    assert "left:calc(50% - max(50%,23px));right:calc(50% - max(50%,23px))" in PAGE, "the year link is 46 px wide too"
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


def test_5_the_phone_pair_wraps_under_the_crumb_at_340_px_and_below():
    css = disease_page.CSS if hasattr(disease_page, "CSS") else pathlib.Path(disease_page.__file__).read_text()
    assert re.search(r"@media\(max-width:340px\)\{\s*\.page-actions\.top-actions\{top:48px;right:auto;left:0\}", css)


def test_6_focus_ring_and_button_borders_reach_3_to_1():
    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4 for v in c]
        return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]

    def ratio(a, b):
        x, y = sorted([lum(a), lum(b)], reverse=True)
        return (x + .05) / (y + .05)
    assert "--focus:#287D7C" in PAGE and "--focus:#E9B45B" in PAGE
    for back in ("#F5F0E8", "#FFFFFF", "#E7F1EF", "#EAEFF2"):
        assert ratio("#287D7C", back) >= 3, back
    for back in ("#101F31", "#1B2A45"):
        assert ratio("#4FAFAB", back) >= 3, back  # the night border is the night --teal
    assert "#A9CACB" not in PAGE and "#3F6E72" not in PAGE and "border:1px solid #C7D7D9;border-radius:999px;padding:8px 12px;background:var(--paper);font-size:12px;color:var(--navy);min-height:44px" not in PAGE
