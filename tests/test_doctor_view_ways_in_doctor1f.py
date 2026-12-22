"""Ticket DOCTOR1f. Ways in to Doctor View: one line on /trials and one on each disease page.

Shreshth's words, signed 13 Dec 2026:
  /trials, under the page heading: "Browse diseases by hospital department (beta)." with "hospital department"
  linking to /departments.
  Disease page, under the disease name: "In Doctor View: <names> (beta)." Names comma-separated, A to Z, each
  linking to /departments/<slug>. No line when the disease is in no department.
Both lines only when DOCTOR_VIEW_ENABLED is on; off, both pages are byte for byte what they were. Homepage untouched.

No network. The disease lines are drawn from a view DOCTOR1c's builder makes here from small records.
"""

import datetime
import pathlib
import re
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "trials1"))
import trials1_helper as helper  # noqa: E402

from moonlight import api, department_pages as dp, departments as dep, disease_page, doctor_view as dv  # noqa: E402
from moonlight import one_search, trials, trials_page, version  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
TRIALS_LINE = '<p class="dv-way">Browse diseases by <a href="/departments">hospital department</a> (beta).</p>'

DEPTS = (dep.Department("cardiology", "Cardiology", ("A1",)),
         dep.Department("haematology", "Haematology", ("A2",)),
         dep.Department("anaesthetics", "Anaesthetics & pain", ("A3",)))
LISTED = (dv.Listed("D1", "one-place", "one place", 0), dv.Listed("D2", "two-places", "two places", 0),
          dv.Listed("D3", "three-places", "three places", 0), dv.Listed("D4", "no-place", "no place", 0))
AREAS = {"D1": ("A1",), "D2": ("A1", "A2"), "D3": ("A3", "A2", "A1"), "D4": ()}


def _view():
    return dv.build(LISTED, AREAS, {}, "26.12", "2026-12-07", DEPTS, {})


# ---------------------------------------------------------------- the disease line, drawn from a view

def test_one_department_one_link():
    assert dp.disease_line(_view(), "D1") == (
        '<p class="dv-way">In Doctor View: <a href="/cardiology">Cardiology</a> (beta).</p>')


def test_several_departments_a_to_z_comma_separated_each_linked():
    # the file's order is Cardiology, Haematology, Anaesthetics; the line is A to Z
    assert dp.disease_line(_view(), "D3") == (
        '<p class="dv-way">In Doctor View: <a href="/anaesthetics">Anaesthetics &amp; pain</a>, '
        '<a href="/cardiology">Cardiology</a>, <a href="/haematology">Haematology</a> '
        '(beta).</p>')


def test_no_line_for_a_disease_in_no_department_or_unknown_to_the_view():
    assert dp.disease_line(_view(), "D4") == ""
    assert dp.disease_line(_view(), "NOT_LISTED") == ""
    assert dp.disease_line(None, "D1") == ""


H1 = '<h1 id="disease-title">One place</h1>'


def test_the_line_goes_straight_under_the_disease_name():
    page = f"<main>{H1}<p>after</p></main>"
    out = dp.with_disease_line(page, _view(), "D1")
    assert out == f"<main>{H1}{dp.disease_line(_view(), 'D1')}<p>after</p></main>"
    assert dp.with_disease_line(page, _view(), "D4") == page
    assert dp.with_disease_line(page, None, "D1") == page


def test_the_trials_line_goes_straight_under_the_heading():
    page = '<div><h1 id="t-h1">Trials</h1><p class="t-line">x</p></div>'
    assert dp.with_trials_line(page) == f'<div><h1 id="t-h1">Trials</h1>{TRIALS_LINE}<p class="t-line">x</p></div>'
    assert dp.TRIALS_LINE == TRIALS_LINE


def test_the_two_lines_are_styled_and_the_link_is_not_a_surprise():
    assert ".dv-way{" in dp.way_css


# ---------------------------------------------------------------- the routes

@pytest.fixture
def site(tmp_path, monkeypatch):
    file, pages = tmp_path / "trials.sqlite", tmp_path / "pages.sqlite"
    helper.write_trials(file)
    helper.write_pages(pages)
    monkeypatch.setattr(version, "FINGERPRINT", "abcdef012345")
    monkeypatch.setattr(api, "_trials", trials.Trials.open(file))
    monkeypatch.setattr(api, "_today", lambda: datetime.date(2026, 12, 8))
    opened = disease_page.Pages.open(pages)
    monkeypatch.setattr(api, "_pages", opened)
    monkeypatch.setattr(api, "_old_search", one_search.Names.build(opened, None, None, ()))
    monkeypatch.delenv("HOME_V2_ENABLED", raising=False)
    monkeypatch.setenv(trials_page.SETTING, "1")
    trials_page.forget()
    view = dv.build((dv.Listed(helper.MS, "multiple-sclerosis", "multiple sclerosis", 0),),
                    {helper.MS: ("A1", "A2")}, {}, "26.12", "2026-12-07", DEPTS, {})
    monkeypatch.setattr(dv, "current", lambda *a, **k: view if dep.enabled() else None)
    # the pages file here holds no full disease facts, so the real render is replaced by a small page that keeps
    # the real heading (a test below checks disease_page still draws that heading)
    monkeypatch.setattr(disease_page, "render", lambda row, record, **k: (
        f'<html><head><title>t</title></head><body><h1 id="disease-title">{row["name"]}</h1><p>rest</p></body></html>'))
    yield TestClient(api.app, follow_redirects=False)
    trials_page.forget()


def test_off_both_pages_are_byte_for_byte_what_they_were(site, monkeypatch):
    monkeypatch.delenv(dep.SETTING, raising=False)
    assert "dv-way" not in site.get("/trials").text and "In Doctor View" not in site.get("/trials").text
    page = site.get("/disease/multiple-sclerosis").text
    assert "dv-way" not in page and "In Doctor View" not in page
    monkeypatch.setenv(dep.SETTING, "1")
    on_trials, on_disease = site.get("/trials").text, site.get("/disease/multiple-sclerosis").text
    assert on_trials.replace(TRIALS_LINE, "").replace(dp.way_css, "") == site_off(site, monkeypatch, "/trials")
    assert on_disease.replace(dp.disease_line(_view_for_ms(), helper.MS), "").replace(dp.way_css, "") == \
        site_off(site, monkeypatch, "/disease/multiple-sclerosis")


def _view_for_ms():
    return dv.build((dv.Listed(helper.MS, "multiple-sclerosis", "multiple sclerosis", 0),),
                    {helper.MS: ("A1", "A2")}, {}, "26.12", "2026-12-07", DEPTS, {})


def site_off(site, monkeypatch, path):
    monkeypatch.delenv(dep.SETTING, raising=False)
    text = site.get(path).text
    monkeypatch.setenv(dep.SETTING, "1")
    return text


def test_on_trials_has_its_line_once_under_the_heading(site, monkeypatch):
    monkeypatch.setenv(dep.SETTING, "1")
    page = site.get("/trials").text
    assert page.count(TRIALS_LINE) == 1
    assert re.search(r'</h1>' + re.escape(TRIALS_LINE), page)


def test_on_the_disease_page_names_its_departments(site, monkeypatch):
    monkeypatch.setenv(dep.SETTING, "1")
    page = site.get("/disease/multiple-sclerosis").text
    assert page.count('class="dv-way"') == 1
    assert re.search(r'<h1 id="disease-title">[^<]*</h1><p class="dv-way">In Doctor View: '
                     r'<a href="/cardiology">Cardiology</a>, '
                     r'<a href="/haematology">Haematology</a> \(beta\)\.</p>', page)


def test_the_line_is_not_on_other_trials_pages(site, monkeypatch):
    monkeypatch.setenv(dep.SETTING, "1")
    assert "dv-way" not in site.get("/trials/multiple-sclerosis").text


def test_the_real_disease_page_still_draws_the_heading_the_line_goes_under():
    source = (ROOT / "moonlight" / "disease_page.py").read_text(encoding="utf-8")
    assert '<h1 id="disease-title">{esc(shown_name)}</h1>' in source


def test_the_homepage_is_untouched():
    assert "departments" not in (ROOT / "web" / "index.html").read_text(encoding="utf-8")
