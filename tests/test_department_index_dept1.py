"""Ticket DEPT1 (MAIN 14). /departments joins the index-page pattern of /diseases, /medicines and /proteins.

1. Heading "Diseases, by department", with "by department" in gold, as "Diseases, A to Z" (word log L17, pending).
2. "16" in the same large gold number as /diseases, with "departments" under it in the same style.
3. The Beta line keeps its words, below the count, one quiet line in the band's muted text, no boxed outline.
4. The "Diseases grouped by hospital department..." line stays under the heading, as /diseases' description line.
5. The department pages, the "What this does not mean" box and the department list below the band do not change.

No network.
"""

import re

from moonlight import department_pages as dp, disease_index

from test_department_pages_doctor1b import BETA, _dept, _index, _view, EXTRAS


def _band(page: str) -> str:
    return re.search(r'<section class="ix-band dx-band".*?</section>', page, re.S).group(0)


def test_the_heading_is_diseases_by_department_with_its_last_part_in_gold():
    assert dp.INDEX_H1 == "Diseases, by department"
    assert '<h1 class="dv-h1 dx-h1" id="dv-h1">Diseases, <em>by department</em></h1>' in _index()
    # the same gold part as /diseases: one rule for both
    assert ".ix-band h1 em{font-style:normal;color:#E9B45B}" in disease_index.IX_CSS


def test_the_count_is_the_diseases_gold_number_with_departments_under_it():
    band = _band(_index())
    n = len(_view().index.departments)
    assert f'<div class="ix-count"><b class="ix-num">{n}</b><p class="ix-numl">departments</p>' in band
    assert "dv-num" not in band and "dx-nums" not in band


def test_the_beta_line_keeps_its_words_and_sits_below_the_count_without_a_box():
    band = _band(_index())
    assert band.count(f'<p class="dv-beta">{BETA}</p>') == 1
    assert band.index('class="ix-num"') < band.index('class="dv-beta"')
    assert ".ix-band p.dv-beta{margin:6px 0 0;padding:0;border:0;font-size:13px;line-height:1.5;color:#C4D2D9" in dp.index_css
    # /diseases' own muted line in the band, the same colour and size
    assert ".ix-nums{font-size:13px;line-height:1.5;margin:0;color:#C4D2D9}" in disease_index.IX_CSS


def test_the_index_line_stays_under_the_heading_as_the_description_line():
    band = _band(_index())
    assert re.search(r'</h1>\n<p class="ix-def">' + re.escape(dp.INDEX_LINE) + "</p>", band)


def test_the_band_is_drawn_with_the_diseases_css_on_the_index_only():
    assert disease_index.IX_CSS in _index()
    assert disease_index.IX_CSS not in _dept()
    assert 'body[data-page="departments"] .main:has(.dx-band){padding-top:0}' in dp.index_css


def test_the_box_and_the_list_below_the_band_are_unchanged():
    page = _index()
    after = page[page.index("</section>", page.index('class="ix-band dx-band"')):]
    assert after.startswith('</section>\n<aside class="dv-not"')
    assert '<ul class="dx-grid">' in after and after.index('class="dv-not"') < after.index('class="dx-grid"')


def test_a_department_page_keeps_its_own_hero():
    page = _dept()
    assert '<section class="t-sky dv-hero"' in page and 'class="ix-band' not in page
    assert '<h1 class="dv-h1" id="dv-h1">Cardiology</h1>' in page


def test_from_1100px_the_index_is_as_wide_as_diseases():
    # MAIN 14, DEPT1 round 2: the 1016 px REFRESH1 gives /diseases, for the page, header, safety line and footer.
    assert ("@media(min-width:1100px){.results.ix-page{max-width:1016px}body:has(.ix-page) .site-header .wrap,"
            "body:has(.ix-page) .safety-inner,body:has(.ix-page) .site-footer .wrap{max-width:1016px}}") in disease_index.IX_CSS
    assert ("@media(min-width:1100px){body:has(.dx-band) main.wrap,body:has(.dx-band) .site-header .wrap,"
            "body:has(.dx-band) .safety-inner,body:has(.dx-band) .site-footer .wrap{max-width:1016px}}") in dp.index_css
    assert dp.index_css in _index() and dp.index_css not in _dept()
