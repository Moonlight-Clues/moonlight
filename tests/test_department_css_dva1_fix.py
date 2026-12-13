"""Ticket DVA1-FIX: CSS-only fixes to the Doctor View pages for phones and the largest text size, from DA's audit
as amended by MAIN 13, plus a non-breaking "A to Z" on the homepage row. No new words; home_page.py untouched."""
import re

from moonlight import department_pages as dp

PHONE = "@media(max-width:759px)"
P = 'body[data-page="departments"] '


def test_f1_the_hero_does_not_wrap_on_phones():
    assert PHONE + "{.t-sky.dv-hero{flex-wrap:nowrap}}" in dp.CSS
    assert ".t-sky.dv-hero{padding:16px 0 20px;gap:12px;flex-wrap:wrap}" in dp.CSS  # the base rule stays


def test_f2_room_under_the_scrolling_chips_on_phones():
    assert PHONE + "{.dv-scroll{padding-bottom:12px}.dv-tools{margin-bottom:12px}}" in dp.CSS


def test_f3_largest_text_rules_are_for_doctor_view_pages_only():
    rules = (
        ".site-header .brandline{flex-wrap:wrap;row-gap:4px}",
        ".t-sky h1.dv-h1," + P + ".t-sky h1.dx-h1{overflow-wrap:break-word;hyphens:auto}",
        ".dv-listhead{flex-wrap:wrap}",
        ".dv-sort{flex-wrap:wrap;min-width:0;max-width:100%}",
        ".dv-sort select{max-width:100%}",
        ".footer-links{flex-wrap:wrap}",
        ".al-row input[type=email]{min-width:0;max-width:100%}",
    )
    for rule in rules:
        assert "\n" + P + rule + "\n" in dp.CSS, rule
    for bare in (".brandline{", ".footer-links{", ".al-row input"):
        for line in dp.CSS.splitlines():
            if bare in line:
                assert line.startswith(P), line


def test_columns_on_phones_are_equal_em_widths_never_auto():
    assert (PHONE + "{.dv-cols,.dv-row{grid-template-columns:minmax(0,1fr) 4.4em 4.4em}"
            ".dv-two .dv-cols,.dv-two .dv-row{grid-template-columns:minmax(0,1fr) 4.4em}}") in dp.CSS
    assert not re.search(r"grid-template-columns:[^;}]*\bauto\b", dp.CSS)


def test_the_desktop_150px_columns_are_kept():
    desktop = dp.CSS.split("@media(min-width:760px){", 1)[1].split("\n}\n", 1)[0]
    assert ".dv-cols,.dv-row{grid-template-columns:minmax(0,1fr) 150px 150px;gap:14px}" in desktop
    assert ".dv-two .dv-cols,.dv-two .dv-row{grid-template-columns:minmax(0,1fr) 150px}" in desktop


def test_the_phone_columns_come_after_the_base_columns_so_they_win():
    css = dp.CSS
    assert css.index("grid-template-columns:minmax(0,1fr) 4.4em 4.4em") > css.index(
        ".dv-cols,.dv-row{display:grid;grid-template-columns:minmax(0,1fr) 68px 68px")
    assert css.index("grid-template-columns:minmax(0,1fr) 4.4em}") > css.index(
        ".dv-two .dv-cols,.dv-two .dv-row{grid-template-columns:minmax(0,1fr) 68px}")


def test_f4_the_safety_line_wraps_evenly_on_doctor_view_pages():
    assert "\n" + P + ".safety-inner span{text-wrap:pretty}\n" in dp.CSS


def test_the_homepage_row_keeps_a_to_z_together():
    row = dp.HOME_ROW.format(n="16")
    assert "A to Z" in row and "A to Z" not in row
    assert " ".join(re.sub(r"<[^>]+>", " ", row).split()) == "Departments · 16 specialties · A to Z"
