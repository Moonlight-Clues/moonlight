"""Ticket DN2. The familial amyloid neuropathy page shows "Hereditary ATTR amyloidosis".

Open Targets 26.12 names MONDO_0007100 "familial amyloid neuropathy". The display-names
list the disease pages use (the same list that shows "Multiple sclerosis") gives this
page the name patients use. The address stays /disease/familial-amyloid-neuropathy.
Both names are found by the A to Z search. The row is unsigned, for Kashish's sheet,
next to the KEPT name in names.json. No network.
"""

import json
import lzma
import sqlite3

import pytest
from fastapi.testclient import TestClient

from moonlight import api, disease_index, disease_page, one_search, ot_copy

ROOT = __import__("pathlib").Path(__file__).resolve().parent.parent
DISPLAY = ROOT / "moonlight" / "display_names.json"
HATTR_CUT = ROOT / "tests" / "fixtures" / "ot2" / "hattr_cut_26_12.sqlite.xz"
DISEASE_ID = "MONDO_0007100"
SLUG = "familial-amyloid-neuropathy"
DATABASE_NAME = "familial amyloid neuropathy"
DISPLAY_NAME = "Hereditary ATTR amyloidosis"
MS_ID = "MONDO_0005301"
MS_SLUG = "multiple-sclerosis"
MS_DATABASE = "multiple sclerosis"
MS_SHOWN = "Multiple sclerosis"
ADDRESS = "/disease/" + SLUG


def _pages(path):
    """Two listed pages, named as Open Targets names them. The display list does the rest."""
    lite = sqlite3.connect(path)
    lite.executescript(
        (ROOT / "scripts" / "build_pages.py").read_text(encoding="utf-8").split('SCHEMA = """', 1)[1]
        .split('"""', 1)[0])
    lite.execute("insert into build values ('release', '26.12')")
    rows = [
        (DISEASE_ID, SLUG, DATABASE_NAME, [DISPLAY_NAME, "hATTR"]),
        (MS_ID, MS_SLUG, MS_DATABASE, ["MS", "disseminated sclerosis"]),
    ]
    for disease_id, slug, name, also in rows:
        facts = {"disease": {"id": disease_id, "name": name},
                 "about_disease": {"also_called": also, "description": ""},
                 "left_out": {"not_approved": 0, "unclear_link": 0},
                 "approved": [], "release": "26.12"}
        lite.execute(
            "insert into page (id, slug, level, name, release, corrections, approved_rows, approved_main, "
            "approved_red_main, approved_narrower, approved_wider, approved_red, approved_no_regulator, "
            "trials_tab, clues_main, clues_opposite, proteins_total, facts, proteins) "
            "values (?,?, 'listed', ?, '26.12', 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, ?, '[]')",
            (disease_id, slug, name, json.dumps(facts)))
    lite.commit()
    lite.close()
    return path


def _exact_from_cut(path):
    """MONDO_0007100's exact synonyms in the 26.12 cut, as the index build reads them."""
    cut = path / "hattr.sqlite"
    cut.write_bytes(lzma.decompress(HATTR_CUT.read_bytes()))
    lite = sqlite3.connect(f"file:{cut}?mode=ro", uri=True)
    try:
        row = lite.execute("select exact from disease where id = ?", (DISEASE_ID,)).fetchone()
    finally:
        lite.close()
    return {DISEASE_ID: json.loads(row[0])}


@pytest.fixture
def site(tmp_path, monkeypatch):
    pages = disease_page.Pages.open(_pages(tmp_path / "pages.sqlite"))
    rows = [(DISEASE_ID, SLUG, DATABASE_NAME, [DISPLAY_NAME, "hATTR"]),
            (MS_ID, MS_SLUG, MS_DATABASE, ["MS", "disseminated sclerosis"])]
    index = disease_index.Index(disease_index.rows_for_file(rows, _exact_from_cut(tmp_path)))
    monkeypatch.setattr(api, "_pages", pages)
    monkeypatch.setattr(api, "_index", index)
    monkeypatch.setattr(api, "_trials", None)
    return TestClient(api.app, follow_redirects=False), pages, index


def test_the_row_is_unsigned_beside_the_kept_name():
    data = json.loads(DISPLAY.read_text(encoding="utf-8"))
    row = next(item for item in data["names"] if item["id"] == DISEASE_ID)
    assert row["name"] == DISPLAY_NAME
    assert row["signed"] is False  # the same mark as the other unsigned rows
    names = json.loads((ROOT / "moonlight" / "names.json").read_text(encoding="utf-8"))
    assert names["EFO_0700065"] == "hereditary ATTR amyloidosis"  # the KEPT name, untouched


def test_the_address_stays_and_no_new_redirect_is_added():
    addresses = json.loads((ROOT / "moonlight" / "addresses.json").read_text(encoding="utf-8"))
    assert addresses["slugs"][DISEASE_ID] == SLUG
    moved = json.loads((ROOT / "moonlight" / "moved_addresses.json").read_text(encoding="utf-8"))
    assert SLUG not in moved["renamed"]
    assert moved["retired"]["EFO_0700065"]["slug"] == "hereditary-attr-amyloidosis"
    assert moved["retired"]["EFO_0700065"]["to"] == DISEASE_ID


def test_the_page_title_and_heading_use_the_display_name(site):
    client, _pages_file, _index = site
    answer = client.get(ADDRESS)
    assert answer.status_code == 200
    assert answer.headers.get("location") is None
    page = answer.text
    title = page.split("<title>", 1)[1].split("</title>", 1)[0]
    assert title.startswith(DISPLAY_NAME + ":")
    assert '<h1 id="disease-title">%s</h1>' % DISPLAY_NAME in page
    assert f'<link rel="canonical" href="https://moonlightclues.com{ADDRESS}">' in page


def test_multiple_sclerosis_still_shows_multiple_sclerosis(site):
    client, _pages_file, _index = site
    page = client.get("/disease/" + MS_SLUG).text
    title = page.split("<title>", 1)[1].split("</title>", 1)[0]
    assert title.startswith(MS_SHOWN + ":")
    assert '<h1 id="disease-title">%s</h1>' % MS_SHOWN in page


def test_the_a_to_z_list_uses_the_display_name_and_the_old_address(site):
    client, _pages_file, index = site
    assert [row["name"] for row in index.rows if row["slug"] == SLUG] == [DISPLAY_NAME]
    letter = client.get(disease_index.letter_path("H")).text
    assert f'<a href="{ADDRESS}">{DISPLAY_NAME}</a>' in letter
    assert DATABASE_NAME not in letter
    ms = client.get(disease_index.letter_path("M")).text
    assert f'<a href="/disease/{MS_SLUG}">{MS_SHOWN}</a>' in ms


@pytest.mark.parametrize("words", ["hereditary ATTR amyloidosis", "familial amyloid neuropathy"])
def test_search_finds_the_page_under_both_names(site, words):
    client, pages, index = site
    found = index.search(words)
    assert [row["slug"] for row, _via in found] == [SLUG]
    assert found[0][0]["name"] == DISPLAY_NAME
    page = client.get("/diseases/search", params={"q": words}).text
    assert f'href="{ADDRESS}"' in page
    assert DISPLAY_NAME in page

    cut = pages.path.parent / "hattr.sqlite"
    copy = ot_copy.Copy(cut)
    names = one_search.Names.build(pages, copy)
    hits = [hit for hit in names.search(words).rows if hit.entry.kind == "disease"]
    assert [hit.entry.slug for hit in hits] == [SLUG]
    assert hits[0].entry.name == DISPLAY_NAME
