"""Ticket DOCTOR1b. Doctor View's pages: /departments and /departments/<slug>.

Shreshth (MAIN 13, 12 Dec 2026): the department and index pages from the v4 mockups, with three fixes (no
"For doctors"; disease names start with a capital; a gap under the hero at 320 px). The Beta label on every
Doctor View page, in his words (signed 2026-12-12). British spelling, noindex, A to Z by default. Homepage
untouched. Behind DOCTOR_VIEW_ENABLED.

No network. The pages are drawn from a view that DOCTOR1c's builder makes here from small records.
"""

import pathlib
import re

import pytest
from fastapi.testclient import TestClient

from moonlight import api, department_pages as dp, departments as dep, doctor_view as dv, trials_page

ROOT = pathlib.Path(__file__).resolve().parent.parent
BETA = "Beta: these lists are subject to review and change."

DEPTS = (dep.Department("cardiology", "Cardiology", ("MONDO_0004995",)),
         dep.Department("haematology", "Haematology", ("MONDO_0005570",)))
HEART, BLOOD = "MONDO_0004995", "MONDO_0005570"
LISTED = (
    dv.Listed("D1", "heart-failure", "heart failure", 12),
    dv.Listed("D2", "anaemia-of-heart-disease", "anaemia of heart disease", 0),
    dv.Listed("D3", "atrial-fibrillation", "atrial fibrillation", 5),
    dv.Listed("D4", "brugada-syndrome", "Brugada syndrome", 0),
    dv.Listed("D5", "3-mga", "3-methylglutaconic aciduria", 1),
)
AREAS = {"D1": (HEART,), "D2": (HEART, BLOOD), "D3": (HEART,), "D4": (HEART,), "D5": (HEART,)}
RECRUITING = {"D1": 30, "D2": 2, "D4": 0}
EXTRAS = {"fingerprint": "abc1234", "paper_url": "https://example.org/paper", "release": "26.12"}


def _view(recruiting=RECRUITING):
    checked = "2026-12-07" if recruiting is not None else None
    return dv.build(LISTED, AREAS, recruiting, "26.12", checked, DEPTS, {})


def _dept(letter=None, recruiting=RECRUITING):
    view = _view(recruiting)
    return dp.department_page(view, view.page("cardiology"), letter, EXTRAS)


def _index(recruiting=RECRUITING):
    return dp.index_page(_view(recruiting), EXTRAS)


def _text(page: str) -> str:
    """The words a reader sees: no script, style or tags."""
    page = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))


# ---------------------------------------------------------------- Shreshth's words and fixes

@pytest.mark.parametrize("draw", [_index, _dept])
def test_the_beta_label_is_on_every_doctor_view_page_in_his_words(draw):
    assert dp.BETA == BETA
    page = draw()
    assert page.count(f'<p class="dv-beta">{BETA}</p>') == 1


@pytest.mark.parametrize("draw", [_index, _dept])
def test_no_for_doctors_label(draw):
    assert "for doctors" not in draw().lower()


def test_disease_names_start_with_a_capital():
    page = _dept(letter="H")
    assert ">Heart failure</a>" in page and ">heart failure<" not in page
    page = _dept(letter="A")
    assert ">Anaemia of heart disease</a>" in page and ">Atrial fibrillation</a>" in page


def test_a_gap_under_the_hero_on_a_phone():
    assert ".dv-not{margin:20px 0;" in dp.CSS


# ---------------------------------------------------------------- Shreshth's fix round on PR 464

def test_the_title_does_not_take_the_heros_280px_column_on_a_desktop():
    for page in (_index(), _dept()):
        h1 = re.search(r'<h1 class="([^"]+)" id="dv-h1">', page).group(1).split()
        assert "t-big" not in h1 and "dv-h1" in h1


def test_20px_between_hero_box_tiles_cards_and_note():
    assert ".dv-not{margin:20px 0;" in dp.CSS
    assert "list-style:none;margin:0 0 20px;padding:0}" in dp.CSS and ".dx-grid+.dv-shown{margin-top:0}" in dp.CSS
    page = _index()
    assert re.search(r'</ul>\n<p class="dv-shown">', page)


def test_links_inside_paragraphs_are_inline():
    assert 'body[data-page="departments"] .main p a{display:inline;min-height:0;padding:13px 0}' in dp.CSS
    assert "line-height:44px" not in dp.CSS


def test_the_order_menu_takes_its_own_line_at_320px():
    assert "@media(max-width:379px){.dv-listhead{flex-direction:column;align-items:flex-start;gap:4px}}" in dp.CSS


def test_the_heading_count_follows_the_filter():
    assert "getElementById('dv-count').textContent=n+' '+(n==1?W.one:W.many)" in dp.SCRIPT
    assert "inL.length+' '" not in dp.SCRIPT


def test_0_to_9_opens_only_when_no_letter_has_a_disease():
    view = dv.build(LISTED[4:], {"D5": (HEART,)}, RECRUITING, "26.12", "2026-12-07", DEPTS, {})
    page = dp.department_page(view, view.page("cardiology"), None, EXTRAS)
    assert 'data-l="0-9" aria-current="true"' in page


@pytest.mark.parametrize("draw", [_index, _dept])
def test_indexable_with_a_canonical_link(draw):
    page = draw()  # ticket DOCTOR1h: noindex is gone, the canonical link names the clean address
    assert '<meta name="robots" content="index">' in page and "noindex" not in page
    assert '<link rel="canonical" href="https://moonlightclues.com/' in page and '<meta name="description"' in page


def test_a_to_z_is_the_default_order():
    page = _dept()
    assert re.search(r'<option value="a-z" selected>A to Z</option>', page)
    assert page.count(" selected>") == 1
    rows = re.findall(r'data-i="(\d+)"', page)
    assert rows == [str(i) for i in range(len(rows))]
    ids = re.findall(r'<a href="/disease/([^"]+)">', page)
    assert ids == ["3-mga", "anaemia-of-heart-disease", "atrial-fibrillation", "brugada-syndrome", "heart-failure"]


def test_the_index_lists_departments_a_to_z():
    page = _index()
    names = re.findall(r'<span class="dx-name">([^<]+)</span>', page)
    assert names == sorted(names) == ["Cardiology", "Haematology"]


def test_british_spelling_in_moonlights_own_words():
    words = " ".join(v for k, v in vars(dp).items() if k.isupper() and isinstance(v, str) and k not in ("CSS", "SCRIPT"))
    for american in ("color", "center", "behavior", "favorite", "anemia", "hematology", "organize", "analyze"):
        assert american not in words.lower()


def test_no_banned_words_in_the_new_sentences():
    page = _text(_dept()) + " " + _text(_index())
    for word in ("verified", "safe", "recommended", "free", "broadest"):
        assert not re.search(rf"\b{word}\b", page, flags=re.I), word


# ---------------------------------------------------------------- counts come from the builder

def test_counts_are_the_builders():
    view = _view()
    c = view.page("cardiology").counts
    page = _dept()
    assert f'<p class="dv-num big"><b>{c.diseases}</b>' in page
    assert f'<b>{c.with_approved}</b><span>{dp.A_LABEL}</span>' in page
    assert f'<b>{c.with_recruiting}</b><span>{dp.T_LABEL}</span>' in page
    index = _index()
    for slug, name, counts in view.index.departments:
        assert f'href="/{slug}"' in index
        assert f'<span class="dx-name">{name}</span><span class="dx-n">{counts.diseases}<small>' in index


def test_no_count_is_written_into_the_module():
    source = (ROOT / "moonlight" / "department_pages.py").read_text(encoding="utf-8")
    assert "246" not in source


# ---------------------------------------------------------------- letters, chips, and no script

def test_it_opens_on_the_first_letter_a_to_z_and_shows_only_that_letter():
    page = _dept()
    assert 'data-l="A" aria-current="true"' in page
    shown = re.findall(r'<li class="dv-row" data-l="([^"]+)"[^>]*?(?: hidden)?>', page)
    hidden = re.findall(r'<li class="dv-row" data-l="([^"]+)"[^>]* hidden>', page)
    assert sorted(set(shown) - set(hidden)) == ["A"]
    assert '<b id="dv-letter">A</b><span id="dv-count">2 diseases</span>' in page


def test_each_letter_is_a_plain_link_so_it_works_without_the_script():
    page = _dept(letter="B")
    assert 'href="/cardiology?letter=A#dv-list"' in page
    assert 'href="/cardiology?letter=B#dv-list" data-l="B" aria-current="true"' in page
    assert 'data-l="B" data-k="neither"' in page and '<b id="dv-letter">B</b>' in page


def test_only_letters_with_a_disease_get_a_tile():
    page = _dept()
    assert re.findall(r'<li><a href="/cardiology\?letter=([^"#]+)#dv-list"', page) == ["0-9", "A", "B", "H"]


def test_a_letter_with_nothing_opens_the_first():
    assert 'data-l="A" aria-current="true"' in _dept(letter="Z")
    assert 'data-l="0-9" aria-current="true"' in _dept(letter="0-9")


def test_the_chips_and_order_menu_wait_for_the_script():
    page = _dept()
    assert '<ul class="dv-scroll" aria-label="Show" data-dv-js hidden>' in page
    assert '<label class="dv-sort" data-dv-js hidden>' in page


def test_with_no_trials_index_no_trial_counts_are_shown():
    page = _dept(recruiting=None)
    assert dp.T_LABEL not in _text(page) and dp.T_COL not in _text(page)
    assert 'data-f="recruiting"' not in page and 'value="recruiting"' not in page
    assert 'href="/cardiology"' in _index(recruiting=None)
    assert dp.T_LABEL not in _text(_index(recruiting=None))


def test_the_trials_band_only_while_trials_answers(monkeypatch):
    monkeypatch.setenv(trials_page.SETTING, "1")
    assert 'class="t-band"' in _dept()
    monkeypatch.delenv(trials_page.SETTING, raising=False)
    assert 'class="t-band"' not in _dept()


def test_the_words_for_the_script_cannot_close_it():
    page = _dept()
    words = re.search(r'<script type="application/json" id="dv-words">(.*?)</script>', page, flags=re.S).group(1)
    assert "<" not in words


# ---------------------------------------------------------------- the routes

@pytest.fixture
def client():
    return TestClient(api.app)


def test_off_the_addresses_are_the_plain_404(monkeypatch, client):
    monkeypatch.delenv(dep.SETTING, raising=False)
    for path in ("/departments", "/departments/", "/cardiology"):
        answer = client.get(path, follow_redirects=False)
        assert answer.status_code == 404 and answer.json() == {"detail": "Not Found"}, path


def test_on_the_pages_answer_indexable(monkeypatch, client):
    monkeypatch.setenv(dep.SETTING, "1")
    view = _view()
    monkeypatch.setattr(dv, "current", lambda *a, **k: view)
    index = client.get("/departments")
    assert index.status_code == 200 and "X-Robots-Tag" not in index.headers and BETA in index.text
    page = client.get("/cardiology?letter=A")  # ticket DOCTOR1h: the clean address
    assert page.status_code == 200 and "X-Robots-Tag" not in page.headers
    assert 'data-l="A" aria-current="true"' in page.text
    assert client.get("/departments/", follow_redirects=False).headers["location"] == "/departments"
    old = client.get("/departments/cardiology?letter=A", follow_redirects=False)
    assert old.status_code == 301 and old.headers["location"] == "/cardiology?letter=A"
    gone = client.get("/departments/no-such-department")
    assert gone.status_code == 404 and gone.headers["X-Robots-Tag"] == "noindex"


def test_the_homepage_and_sitemaps_do_not_name_the_pages():
    assert "departments" not in (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    for path in (ROOT / "moonlight").glob("*.py"):
        if path.name not in ("department_pages.py", "api.py", "departments.py", "doctor_view.py", "home_page.py"):
            assert "/departments" not in path.read_text(encoding="utf-8"), path.name
    api_source = (ROOT / "moonlight" / "api.py").read_text(encoding="utf-8")
    sitemap = api_source[api_source.index("def _sitemap"):] if "def _sitemap" in api_source else ""
    assert "department" not in sitemap.split("\n@app", 1)[0]
