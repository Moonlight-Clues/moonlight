"""Ticket DOCTOR1c. Doctor View's page builder on DOCTOR1a's data.

Shreshth (MAIN 13, 12 Dec 2026): counts computed, never hard-coded (Cardiology is 246 on main now);
HP_0002086 joins the hand list as a Pulmonology place row, unsigned; no new public words; behind
DOCTOR_VIEW_ENABLED; homepage untouched.

No network. The small tests build from records made here; the last tests read the real build files
(pages.sqlite, the copy, the trials file) when they are present, and skip otherwise (CI has none).
"""

import ast
import datetime
import json
import pathlib
from unittest.mock import patch

import pytest

from moonlight import departments as dep
from moonlight import doctor_view as dv

ROOT = pathlib.Path(__file__).resolve().parent.parent
MODULE = ROOT / "moonlight" / "doctor_view.py"

DEPTS = (dep.Department("cardiology", "Cardiology", ("MONDO_0004995",)),
         dep.Department("haematology", "Haematology", ("MONDO_0005570",)),
         dep.Department("pulmonology", "Pulmonology", ("OTAR_0000010",)))
HEART, BLOOD, LUNG, PHENOTYPE = "MONDO_0004995", "MONDO_0005570", "OTAR_0000010", "EFO_0000651"


def _listed(disease_id, name, approved=0, slug=None):
    return dv.Listed(disease_id, slug or disease_id.lower(), name, approved)


LISTED = (
    _listed("D1", "heart failure", approved=12),
    _listed("D2", "anaemia of heart disease", approved=0),
    _listed("D3", "atrial fibrillation", approved=5),
    _listed("D4", "Brugada syndrome", approved=0),
    _listed("D5", "3-methylglutaconic aciduria", approved=1),
    _listed("D6", "asthma", approved=40),
    _listed("D7", "a phenotype only", approved=2),
)
AREAS = {"D1": (HEART,), "D2": (HEART, BLOOD), "D3": (HEART,), "D4": (HEART,), "D5": (HEART,),
         "D6": (LUNG,), "D7": (PHENOTYPE,)}
RECRUITING = {"D1": 30, "D2": 2, "D4": 0, "D6": 9, "D7": 4}


def _view(listed=LISTED, areas=AREAS, recruiting=RECRUITING, rows=None):
    return dv.build(listed, areas, recruiting, "26.12", "2026-12-07", DEPTS, {} if rows is None else rows)


def _row(disease_id, decision, departments=(), signed=False):
    return dep.Row(id=disease_id, name=disease_id, decision=decision, departments=tuple(departments),
                   reason="r", source="s", signed_by=dep.SIGNER if signed else "",
                   signed_on="2026-12-12" if signed else "")


# ---------------------------------------------------------------- counts, computed

def test_a_department_page_counts_its_diseases():
    page = _view().page("cardiology")
    assert [d.id for d in page.diseases] == ["D5", "D2", "D3", "D4", "D1"]  # A to Z; a number files under 0-9 first
    assert page.counts == dv.Counts(diseases=5, with_approved=3, with_recruiting=2, both=1, neither=1)


def test_a_disease_in_two_departments_counts_in_both():
    view = _view()
    assert "D2" in [d.id for d in view.page("cardiology").diseases]
    assert "D2" in [d.id for d in view.page("haematology").diseases]
    assert view.index.in_more_than_one == 1


def test_the_index_counts():
    view = _view()
    assert view.index.listed == 7
    assert view.index.in_a_department == 6
    assert view.index.in_none == 1  # D7 is filed only under phenotype
    assert [(slug, c.diseases) for slug, _, c in view.index.departments] == [
        ("cardiology", 5), ("haematology", 1), ("pulmonology", 1)]
    assert view.release == "26.12" and view.checked == "2026-12-07"


def test_counts_follow_the_data_and_are_never_stored():
    more = LISTED + (_listed("D8", "pericarditis", approved=3),)
    view = _view(more, dict(AREAS, D8=(HEART,)), dict(RECRUITING, D8=1))
    assert view.page("cardiology").counts == dv.Counts(6, 4, 3, 2, 1)
    fewer = _view(LISTED[1:])
    assert fewer.page("cardiology").counts.diseases == 4


def test_no_count_is_written_in_the_module():
    """Every number on a page is worked out from the files: the module holds no number but 0 and 1."""
    numbers = [node.value for node in ast.walk(ast.parse(MODULE.read_text(encoding="utf-8")))
               if isinstance(node, ast.Constant) and type(node.value) in (int, float)]
    assert set(numbers) <= {0, 1}, numbers


def test_a_disease_carries_the_disease_pages_own_numbers():
    page = _view().page("cardiology")
    d1 = next(d for d in page.diseases if d.id == "D1")
    assert (d1.approved, d1.recruiting, d1.slug) == (12, 30, "d1")
    d3 = next(d for d in page.diseases if d.id == "D3")
    assert d3.recruiting == 0  # no recruiting trial linked: 0, not missing


def test_names_are_shown_as_the_disease_page_shows_them():
    page = _view().page("cardiology")
    assert [d.name for d in page.diseases][1:] == [
        "Anaemia of heart disease", "Atrial fibrillation", "Brugada syndrome", "Heart failure"]


# ---------------------------------------------------------------- with no trials index

def test_with_no_trials_index_recruiting_is_unknown_not_zero():
    view = _view(recruiting=None)
    page = view.page("cardiology")
    assert all(d.recruiting is None for d in page.diseases)
    assert page.counts == dv.Counts(5, 3, None, None, None)
    assert view.checked is None


# ---------------------------------------------------------------- letters, filters, orders

def test_letters_follow_the_diseases_a_to_z():
    page = _view().page("cardiology")
    letters = dict(page.letters)
    assert [key for key, _ in page.letters] == list(dv.KEYS)
    assert (letters["0-9"], letters["A"], letters["B"], letters["H"], letters["Z"]) == (1, 2, 1, 1, 0)
    assert page.first_letter() == "0-9"
    assert [d.id for d in page.under("A")] == ["D2", "D3"]
    assert page.counts_under("A") == dv.Counts(2, 1, 1, 0, 0)


def test_filters():
    page = _view().page("cardiology")
    assert [d.id for d in page.shown(which=dv.APPROVED)] == ["D5", "D3", "D1"]
    assert [d.id for d in page.shown(which=dv.RECRUITING)] == ["D2", "D1"]
    assert [d.id for d in page.shown(which=dv.BOTH)] == ["D1"]
    assert [d.id for d in page.shown(which=dv.NEITHER)] == ["D4"]
    assert [d.id for d in page.shown("A", dv.APPROVED)] == ["D3"]
    with pytest.raises(ValueError):
        page.shown(which="best")


def test_orders_a_to_z_by_default_and_ties_stay_a_to_z():
    page = _view().page("cardiology")
    assert dv.DEFAULT_ORDER == dv.A_TO_Z
    assert [d.id for d in page.shown()] == ["D5", "D2", "D3", "D4", "D1"]
    assert [d.id for d in page.shown(order=dv.MOST_APPROVED)] == ["D1", "D3", "D5", "D2", "D4"]
    assert [d.id for d in page.shown(order=dv.MOST_RECRUITING)] == ["D1", "D2", "D5", "D3", "D4"]
    with pytest.raises(ValueError):
        page.shown(order="best")


def test_numbers_sort_as_numbers():
    listed = (_listed("T10", "type 10 thing"), _listed("T2", "type 2 thing"))
    page = _view(listed, {"T10": (HEART,), "T2": (HEART,)}, {}).page("cardiology")
    assert [d.id for d in page.diseases] == ["T2", "T10"]


# ---------------------------------------------------------------- the hand list

def test_an_unsigned_place_row_adds_nothing_and_a_signed_one_adds():
    unsigned = {"D7": _row("D7", "place", ["pulmonology"])}
    assert [d.id for d in _view(rows=unsigned).page("pulmonology").diseases] == ["D6"]
    signed = {"D7": _row("D7", "place", ["pulmonology"], signed=True)}
    assert [d.id for d in _view(rows=signed).page("pulmonology").diseases] == ["D7", "D6"]


def test_an_out_row_keeps_a_disease_out_of_every_page():
    rows = {"D2": _row("D2", "unsure")}
    view = _view(rows=rows)
    assert "D2" not in [d.id for d in view.page("cardiology").diseases]
    assert view.page("haematology").diseases == ()
    assert view.index.in_none == 2


def test_hp_0002086_is_a_signed_pulmonology_place_row_after_hand1():
    row = dep.hand_list()["HP_0002086"]
    assert row.name == "Abnormality of the respiratory system"
    assert (row.decision, row.departments) == ("place", ("pulmonology",))
    assert (row.signed_by, row.signed_on) == (dep.SIGNER, "2026-12-13")
    assert "MAIN 13" in row.source and "DOCTOR1c" in row.source


def test_hp_0002086_is_on_pulmonology_when_the_hand_list_is_signed():
    listed = (_listed("HP_0002086", "Abnormality of the respiratory system", approved=0),)
    areas = {"HP_0002086": (PHENOTYPE,)}  # Open Targets 26.12 files it only under phenotype
    real = dep.departments()
    view = dv.build(listed, areas, {}, depts=real)
    assert [d.id for d in view.page("pulmonology").diseases] == ["HP_0002086"]
    unsigned = dict(dep.hand_list())
    unsigned["HP_0002086"] = dep.Row(**dict(unsigned["HP_0002086"].__dict__, signed_by="", signed_on=""))
    off = dv.build(listed, areas, {}, depts=real, rows=unsigned)
    assert off.page("pulmonology").diseases == ()


def test_the_real_departments_all_get_a_page():
    view = dv.build((), {}, {})
    assert list(view.pages) == [d.slug for d in dep.departments()]
    assert all(page.counts == dv.Counts(0, 0, 0, 0, 0) for page in view.pages.values())
    assert all(page.first_letter() is None for page in view.pages.values())


def test_a_listed_disease_with_no_address_stops_the_build():
    with pytest.raises(dv.ViewError):
        _view((dv.Listed("D1", None, "heart failure", 1),), {"D1": (HEART,)})


# ---------------------------------------------------------------- the switch, words and the homepage

class _Pages:
    def __init__(self, rows):
        self.rows = rows

    def _all(self, sql, args=()):
        return [dict(id=r.id, slug=r.slug, name=r.name, approved_main=r.approved) for r in self.rows]


class _Copy:
    release = "26.12"

    def rows(self, sql, args=()):
        return [(d, json.dumps(list(a))) for d, a in AREAS.items()]


class _Index:
    checked = "2026-12-07"
    disease_recruiting = RECRUITING


def test_off_unless_doctor_view_enabled(monkeypatch):
    dv.forget()
    monkeypatch.delenv("DOCTOR_VIEW_ENABLED", raising=False)
    assert dv.current(_Pages(LISTED), _Copy(), _Index()) is None
    monkeypatch.setenv("DOCTOR_VIEW_ENABLED", "off")
    assert dv.current(_Pages(LISTED), _Copy(), _Index()) is None


def test_on_it_builds_from_the_files_once(monkeypatch):
    dv.forget()
    monkeypatch.setenv("DOCTOR_VIEW_ENABLED", "1")
    pages, copy, index = _Pages(LISTED), _Copy(), _Index()
    with patch.object(dep, "departments", return_value=DEPTS), patch.object(dep, "hand_list", return_value={}):
        first = dv.current(pages, copy, index)
        assert first is dv.current(pages, copy, index)
        assert first.page("cardiology").counts == dv.Counts(5, 3, 2, 1, 1)
        assert dv.current(None, copy, index) is None and dv.current(pages, None, index) is None
        no_trials = dv.current(pages, copy, None)
        assert no_trials.page("cardiology").counts.with_recruiting is None
    dv.forget()


def test_the_builder_holds_no_words_and_no_html():
    """No new public words: no HTML, and the filters and orders are keys for DOCTOR1b, not words on a page."""
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    docstrings = {id(node.body[0].value) for node in ast.walk(tree)
                  if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and node.body
                  and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant)}
    strings = [node.value for node in ast.walk(tree)
               if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings]
    assert not [s for s in strings if "<" in s and ">" in s]  # no HTML
    assert set(dv.FILTERS + dv.ORDERS) == {"all", "approved", "recruiting", "both", "neither", "a-z"}  # keys, not words


def test_no_page_reads_the_builder_yet_and_the_homepage_is_untouched():
    for path in (ROOT / "moonlight").glob("*.py"):
        # DOCTOR1b: the Doctor View pages read the builder, behind DOCTOR_VIEW_ENABLED; nothing else does
        # DOCTOR3: the weekly alert job reads it too, behind DOCTOR_ALERTS_ENABLED; it draws no page
        if path.name not in ("doctor_view.py", "department_pages.py", "api.py", "alerts_job.py"):
            assert "doctor_view" not in path.read_text(encoding="utf-8"), path.name
    assert "doctor_view" not in (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    assert "departments" not in (ROOT / "web" / "index.html").read_text(encoding="utf-8")


# ---------------------------------------------------------------- the real build, when it is here

def _real_files():
    from moonlight import disease_page, ot_copy, trials
    pages = disease_page.Pages.open(ROOT / "moonlight" / "pages.sqlite")
    copy_path = ROOT / "moonlight" / "moonlight_ot.sqlite"
    file = trials.Trials.open(ROOT / "moonlight" / "trials.sqlite") if (ROOT / "moonlight" / "trials.sqlite").exists() else None
    if pages is None or not copy_path.exists() or file is None:
        pytest.skip("pages.sqlite, moonlight_ot.sqlite and trials.sqlite are build files, not in git")
    return pages, ot_copy.Copy(copy_path), file


def test_the_real_build_agrees_with_departments_and_the_disease_pages():
    pages, copy, file = _real_files()
    from moonlight import trials_page, api
    checked = datetime.date.fromisoformat(file.checked)
    index = trials_page.index_for(file, checked, 14, api.read_hidden_trials())
    view = dv.from_files(pages, copy, index)
    members = dep.members(dep.listed_from_files(pages.path, copy.path))
    rows = {r["id"]: r for r in pages._all("select id, approved_main from page where level = 'listed'")}
    for slug, ids in members.items():
        page = view.page(slug)
        assert sorted(d.id for d in page.diseases) == list(ids), slug
        for d in page.diseases:
            assert d.approved == rows[d.id]["approved_main"], d.id
            assert d.recruiting == index.disease_recruiting.get(d.id, 0), d.id
    assert view.index.listed == len(rows)
    assert view.index.in_a_department + view.index.in_none == view.index.listed
    print({slug: c.diseases for slug, _, c in view.index.departments})
