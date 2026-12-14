"""Ticket SEO4. Listed disease meta descriptions, title endings, safety banner, overrides.

Recruiting (R) is known when the description is built: disease_page.search_description takes the same
recruiting dict api._recruiting hands to disease_page.render. No network.
"""

import datetime
import pathlib
import sys

import pytest

from moonlight import api, disease_page, trials

FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures" / "trialsyn1"
BARTH = "MONDO_0010543"
BARTH_RECRUITING = {"checked": "2026-12-10", "total": 1, "by_invitation_total": 0, "countries": [], "trials": []}


def _row(**changes):
    row = {"id": "MONDO_0000001", "name": "Example disease", "level": disease_page.LISTED,
           "approved_main": 0, "approved_red": 0, "approved_no_regulator": 0, "approved_narrower": 0,
           "approved_wider": 0, "trials_tab": 0, "slug": "example"}
    row.update(changes)
    return row


@pytest.mark.parametrize(
    "approved_main,trials_tab,recruiting,expected",
    (
        (1, 1, {"total": 1}, disease_page.SEO4_A_T_R),
        (1, 1, None, disease_page.SEO4_A_T),
        (1, 1, {"total": 0}, disease_page.SEO4_A_T),
        (1, 0, {"total": 1}, disease_page.SEO4_A_R),
        (1, 0, None, disease_page.SEO4_A),
        (0, 1, {"total": 1}, disease_page.SEO4_T_R),
        (0, 1, None, disease_page.SEO4_T),
        (0, 0, {"total": 1}, disease_page.SEO4_R),
        (0, 0, None, disease_page.SEO4_NONE),
    ),
    ids=("A+T+R", "A+T", "A+T-noR", "A+R", "A", "T+R", "T", "R", "none"),
)
def test_each_seo4_description_variant(approved_main, trials_tab, recruiting, expected):
    row = _row(name="Test disease", approved_main=approved_main, trials_tab=trials_tab)
    assert disease_page.search_description(row, recruiting) == expected.format(name="Test disease")


def test_seo4_description_name_lowercases_display_capital_mid_sentence():
    row = _row(id="MONDO_0001234", name="breast cancer", trials_tab=1)
    assert disease_page.display_name(row["id"], row["name"]) == "Breast cancer"
    assert disease_page.search_description(row) == disease_page.SEO4_T.format(name="breast cancer")


def test_seo4_description_name_keeps_acronym_and_stored_proper_noun():
    assert disease_page.seo4_description_name("MONDO_0005078", "HIV infection") == "HIV infection"
    assert disease_page.seo4_description_name("MONDO_0004784", "Crohn's disease") == "Crohn's disease"


def test_barth_syndrome_gets_t_plus_r_description():
    row = _row(id=BARTH, name="Barth syndrome", trials_tab=1, slug="barth-syndrome")
    recruiting = api._recruiting(BARTH, trials.Trials.open(FIXTURES / "two_trials.sqlite"),
                                 today=datetime.date(2026, 12, 10))
    assert recruiting is not None and recruiting["total"] >= 1
    assert disease_page.search_description(row, recruiting) == disease_page.SEO4_T_R.format(name="Barth syndrome")


def test_disease_titles_use_clinical_trials_wording():
    row = _row(name="Asthma", approved_main=1, trials_tab=2)
    title, _description = disease_page.title_and_description(row)
    assert title == "Asthma: approved medicines and clinical trials | Moonlight"
    row = _row(name="Asthma", approved_main=0, trials_tab=2)
    title, _description = disease_page.title_and_description(row)
    assert title == "Asthma: medicines in clinical trials | Moonlight"


def test_safety_banner_has_data_nosnippet_on_a_server_page():
    html = disease_page.not_found_page()
    assert 'class="safety-band" data-nosnippet>' in html


def test_corrections_page_safety_banner_has_data_nosnippet():
    from moonlight import corrections_page
    page = corrections_page.page_html()
    assert 'class="safety-band" data-nosnippet>' in page


def test_home_index_safety_line_has_no_data_nosnippet():
    text = disease_page.PAGE_FILE.read_text(encoding="utf-8")
    start = text.index('<aside class="safety-band"')
    snippet = text[start:start + 200]
    assert "data-nosnippet" not in snippet