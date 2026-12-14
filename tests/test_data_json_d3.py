"""Tickets D3 and D4 (Distribution Desk study), on AG1's data addresses. Behind DATA_JSON_ENABLED (off).

D3: the safety line is a field and the first line of text of every answer; every answer carries the data
release and its date; ?section= gives one tab, ?detail=full the full rows; a tab's rows come in pages with
a cursor; every answer says its token count, and none is over 20,000.
D4: each row carries its name, its standard identifier, its source links, its correction status and its
Moonlight page address, and the rows match the page row for row on 20 saved pages.

No network: the small site of tests/med3/helper.py, as AG1's and DATA1's tests.
"""

import html
import json
import pathlib
import re
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import api, data_json, disease_page, fetch, ot_copy  # noqa: E402
from test_data_json_data1 import (_client, built, disease_slugs, get_json, medicine_slugs,  # noqa: E402,F401
                                  protein_slugs)

pytestmark = helper.MARKS

SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")
FIRST_LINE = '{"safety":' + json.dumps(SAFETY) + ","
P4 = helper.load_script("build_pages")
DISEASE_ID = re.compile(r"[A-Za-z]+_[A-Za-z0-9]+")
CHEMBL_ID = re.compile(r"CHEMBL[0-9]+")


@pytest.fixture
def site(built, monkeypatch):  # noqa: F811
    client = _client(built, monkeypatch)
    monkeypatch.setattr(fetch, "_post_json", P4.answer_from_copy)  # as AG1's tests: see there
    yield client
    ot_copy.forget()
    api.forget_answers()


def every_path(built):  # noqa: F811
    return ([f"/disease/{s}.json" for s in disease_slugs(built)]
            + [f"/medicine/{s}.json" for s, _ in medicine_slugs(built)]
            + [f"/protein/{s}.json" for s in protein_slugs(built)])


def read_on(built):  # noqa: F811
    return disease_page.Pages.open(built["pages"]).record["copy_built"][:10]


# ------------------------------------------------------------------ the safety line, first

def test_the_safety_line_is_a_field_and_the_first_line_of_every_answer(site, built):  # noqa: F811
    paths = every_path(built) + ["/disease/no-such-disease.json", "/medicine/no-such.json",
                                 "/protein/no-such.json", "/disease/rheumatoid-arthritis.json?section=nope"]
    for path in paths:
        answer = site.get(path)
        assert answer.headers["content-type"].startswith("application/json"), path
        assert answer.text.split("\n", 1)[0] == FIRST_LINE, path
        assert answer.json()["safety"] == SAFETY, path
        assert next(iter(answer.json())) == "safety", path


# ------------------------------------------------------------------ the release and its date

def test_every_answer_carries_the_release_and_its_date(site, built):  # noqa: F811
    day = read_on(built)
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", day)
    for path in every_path(built) + ["/disease/no-such-disease.json", "/disease/asthma.json?cursor=1"]:
        data = site.get(path).json()
        assert data["release"] == "Open Targets " + ot_copy.release(), path
        assert data["release_read_on"] == day, path


def test_the_date_is_the_one_the_page_shows(site, built):  # noqa: F811
    page = site.get("/disease/asthma").text
    data = site.get("/disease/asthma.json").json()
    assert disease_page.short_day(data["release_read_on"]) in page


# ------------------------------------------------------------------ section and detail

def test_a_section_gives_one_tab(site, built):  # noqa: F811
    for path, names in (("/disease/rheumatoid-arthritis.json", ("approved", "in_trials", "new_clues")),
                        ("/protein/nr3c1.json", ("medicines", "diseases", "new_clues"))):
        everything = site.get(path).json()
        assert list(everything["tabs"]) == list(names)
        for name in names:
            data = site.get(f"{path}?section={name}").json()
            assert list(data["tabs"]) == [name], (path, name)
            one, shared = data["tabs"][name], everything["tabs"][name]
            if one is None:
                assert shared is None, (path, name)
                continue
            # The same rows; one tab alone may hold more of them under the token cap than three together.
            assert one["rows_total"] == shared["rows_total"], (path, name)
            assert len(one["rows"]) >= len(shared["rows"]), (path, name)
            assert one["rows"][:len(shared["rows"])] == shared["rows"], (path, name)
            assert ("research" in data) == bool(name == "new_clues" and data["tabs"][name]["rows"]), (path, name)


@pytest.mark.parametrize("query, words", [
    ("?section=nope", "Unknown section. Use one of: approved, in_trials, new_clues."),
    ("?cursor=3", data_json.BAD_CURSOR),
    ("?section=in_trials&cursor=-1", data_json.BAD_CURSOR),
    ("?section=in_trials&cursor=x", data_json.BAD_CURSOR),
    ("?detail=some", data_json.BAD_DETAIL),
])
def test_a_refused_argument_is_a_400_with_the_safety_line(site, query, words):
    answer = site.get("/disease/rheumatoid-arthritis.json" + query)
    assert answer.status_code == 400
    data = answer.json()
    assert data["error"] == words and data["safety"] == SAFETY
    assert answer.text.split("\n", 1)[0] == FIRST_LINE


def test_brief_rows_hold_the_d4_fields_and_detail_full_gives_every_field(site, built):  # noqa: F811
    for path in every_path(built):
        brief = site.get(path).json()
        full = site.get(path + "?detail=full").json()
        for name, tab in (brief.get("tabs") or {}).items():
            if tab is None:
                continue
            for short, long in zip(tab["rows"], full["tabs"][name]["rows"]):
                # AG3d: an in_trials row keeps its trial phase without detail=full too
                keys = data_json.TRIAL_BRIEF_KEYS if name == "in_trials" else data_json.BRIEF_KEYS
                assert tuple(short) == keys, (path, name)
                assert {k: long[k] for k in keys} == short, (path, name)
                assert set(long) >= set(short), (path, name)
    full = site.get("/disease/rheumatoid-arthritis.json?detail=full").json()
    assert {"red", "grey"} <= set(full["tabs"]["approved"]["rows"][0])


# ------------------------------------------------------------------ trial lists in pages, with a cursor

def test_trial_lists_come_in_pages_with_a_cursor(site):
    path = "/disease/acute-myeloid-leukemia.json"
    first = site.get(path).json()["tabs"]["in_trials"]
    assert first["rows_total"] > data_json.MAX_ROWS  # the one test page with more than 200
    assert first["cursor"] == "0" and first["next_cursor"] == str(len(first["rows"]))
    assert first["rest"] == "https://moonlightclues.com/disease/acute-myeloid-leukemia?tab=trials"
    seen, cursor, pages = [], "0", 0
    while cursor is not None:
        tab = site.get(f"{path}?section=in_trials&cursor={cursor}").json()["tabs"]["in_trials"]
        assert tab["cursor"] == cursor
        seen += [(r["box"], r["name"]) for r in tab["rows"]]
        cursor, pages = tab["next_cursor"], pages + 1
    assert pages >= 2 and len(seen) == first["rows_total"]
    every = site.get(f"{path}?section=in_trials&cursor=0").json()["tabs"]["in_trials"]["rows"]
    assert [(r["box"], r["name"]) for r in every] == seen[:len(every)]
    past = site.get(f"{path}?section=in_trials&cursor={first['rows_total'] + 5}").json()["tabs"]["in_trials"]
    assert past["rows"] == [] and past["next_cursor"] is None


# ------------------------------------------------------------------ token counts

def test_every_answer_says_its_own_token_count_and_none_passes_20000(site, built):  # noqa: F811
    biggest = 0
    for path in every_path(built):
        sections = list(site.get(path).json().get("tabs") or {})
        for query in ["", "?detail=full"] + [f"?section={s}&detail=full" for s in sections]:
            answer = site.get(path + query)
            data = answer.json()
            assert data["tokens"] == data_json.token_count(answer.text), (path, query)
            assert data["tokens"] <= data_json.TOKEN_CAP == 20000, (path, query)
            assert data["token_method"] == data_json.TOKEN_METHOD, (path, query)
            biggest = max(biggest, data["tokens"])
    assert biggest > 5000  # the cap is reached for, not only far away


def test_a_long_tab_is_cut_to_fit_under_the_cap():
    rows = [{"name": f"m{i:04d}", "id": f"CHEMBL{i}", "url": None, "sources": ["https://example.org/" + "x" * 300],
             "hand_corrections": [], "box": "main", "grey": ["y" * 300]} for i in range(600)]
    answer = {"safety": SAFETY, "url": "https://moonlightclues.com/disease/x",
              "tabs": {"in_trials": data_json._tab(rows, "/disease/x", "trials")}}
    out = data_json.shaped(answer, "in_trials", "full")
    tab = out["tabs"]["in_trials"]
    assert out["tokens"] <= data_json.TOKEN_CAP
    assert 1 <= len(tab["rows"]) < data_json.MAX_ROWS
    assert tab["next_cursor"] == str(len(tab["rows"])) and tab["rows_total"] == 600
    assert out["tokens"] == data_json.token_count(data_json.body_of(out))


# ------------------------------------------------------------------ D4: 20 saved pages, row for row

def cards(fragment):
    return re.findall(r'<article class="card".*?</article>', fragment, re.S)


def card_facts(card):
    """(name, page address, source links) of one drawn card."""
    name = re.search(r'<h3 data-slot="(?:medicine|disease)-name"[^>]*>(.*?)</h3>', card, re.S).group(1)
    link = re.search(r'<h3[^>]*>.*?<a href="(/(?:medicine|disease)/[^"]+)"', card, re.S)
    hrefs = [html.unescape(h) for h in re.findall(r'href="([^"]+)"', card) if not h.startswith("/")]
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", name))).strip()
    return text, ("https://moonlightclues.com" + link.group(1)) if link else None, sorted(set(hrefs))


def every_row(site, path, name):
    rows, cursor = [], "0"
    while cursor is not None:
        tab = site.get(f"{path}?section={name}&detail=full&cursor={cursor}").json()["tabs"][name]
        rows += tab["rows"]
        cursor = tab["next_cursor"]
    return rows


def panel(page, start, end):
    begin = page.index(start)
    return page[begin:page.index(end, begin)]


def test_d4_rows_match_20_saved_pages_row_for_row(site, built, tmp_path):  # noqa: F811
    from moonlight import medicine_page
    corrections = site.get("/corrections").text
    pages = ([f"/disease/{s}" for s in disease_slugs(built)[:10]]
             + [f"/medicine/{s}" for s, p in medicine_slugs(built) if p == medicine_page.FULL][:5]
             + [f"/protein/{s}" for s in protein_slugs(built)][:5])
    assert len(pages) == 20
    saved = tmp_path / "saved"
    saved.mkdir()
    for n, page_path in enumerate(pages):  # save each page, then read it back from the file
        (saved / f"{n:02d}.html").write_text(site.get(page_path).text, encoding="utf-8")
    checked = 0
    for n, page_path in enumerate(pages):
        page = (saved / f"{n:02d}.html").read_text(encoding="utf-8")
        path = page_path + ".json"
        if page_path.startswith("/disease/"):
            drawn = cards(panel(page, 'id="panel-approved"', 'id="panel-trials"'))
            rows = every_row(site, path, "approved")
            drawn_trials = cards(panel(page, 'id="panel-trials"', 'id="panel-clues"'))
            rows_trials = every_row(site, path, "in_trials")
            pairs = list(zip(rows, drawn)) + list(zip(rows_trials, drawn_trials))
            assert len(rows) == len(drawn) and len(rows_trials) == len(drawn_trials), page_path
            for row, card in pairs:
                name, url, links = card_facts(card)
                assert (row["name"], row["url"], sorted(set(row["sources"]))) == (name, url, links), page_path
                assert row["id"] is None if row["box"] == "ctgov_only" else CHEMBL_ID.fullmatch(row["id"])
                checked += 1
        elif page_path.startswith("/medicine/"):
            drawn = cards(panel(page, 'id="panel-approved"', 'id="panel-trials"'))
            rows = every_row(site, path, "approved")
            assert len(rows) == len(drawn), page_path
            for row, card in zip(rows, drawn):
                name, url, links = card_facts(card)
                assert (row["name"], row["url"], sorted(set(row["sources"]))) == (name, url, links), page_path
                assert re.search(rf'data-disease="{re.escape(row["id"])}"', card) and DISEASE_ID.fullmatch(row["id"])
                checked += 1
            trials = []
            for item in re.findall(r'<li class="trow" data-disease="([^"]+)">(.*?)</li>',
                                   panel(page, 'id="panel-trials"', "</section>")):
                href = re.search(r'<a href="([^"]+)"', item[1])
                trials.append((item[0], href.group(1) if href else None))
            rows = every_row(site, path, "in_trials")
            assert [(r["id"], r["url"]) for r in rows] == [
                (i, ("https://moonlightclues.com" + html.unescape(h)) if h else None) for i, h in trials], page_path
            checked += len(rows)
        else:
            medicines_on_page = []
            for mid, body in re.findall(r'<li class="mrow" data-medicine="([^"]+)"><p class="mname">(.*?)</p>', page):
                href = re.search(r'<a href="([^"]+)"', body)
                medicines_on_page.append((mid, href.group(1) if href else None))
            rows = every_row(site, path, "medicines")
            assert [(r["id"], r["url"]) for r in rows] == [
                (i, ("https://moonlightclues.com" + html.unescape(h)) if h else None) for i, h in medicines_on_page]
            diseases_on_page = []
            for did, body in re.findall(r'<li class="trow" data-disease="([^"]+)">(.*?)</li>', page):
                href = re.search(r'<a href="([^"]+)"', body)
                diseases_on_page.append((did, href.group(1) if href else None))
            rows = every_row(site, path, "diseases")
            assert [(r["id"], r["url"]) for r in rows] == [
                (i, ("https://moonlightclues.com" + html.unescape(h)) if h else None) for i, h in diseases_on_page]
            assert all(DISEASE_ID.fullmatch(r["id"]) for r in rows)
            checked += len(drawn)
        tabs = site.get(path).json()["tabs"]
        for name in [k for k, tab in tabs.items() if tab is not None]:
            for row in every_row(site, path, name):
                for entry in row["hand_corrections"]:  # the correction status: each id is on /corrections
                    assert entry["status"] == data_json.IN_FORCE
                    assert f"Correction {entry['id']}" in corrections, (page_path, entry)
    assert checked >= 200
