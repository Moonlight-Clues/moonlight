"""Ticket OT2b (MAIN 9's ruling, 7 Dec 2026): every old id Open Targets 26.12 names in a disease's
obsoleteTerms answers, as a redirect to that disease's page.

The ids are in their own file, moonlight/obsolete_ids.json, made by scripts/build_obsolete_ids.py
from the 26.12 release's obsoleteTerms. moved_addresses.json stays hand-sized. An id is mapped only
when its one claiming disease has a page on 26.12; an id claimed by two diseases is skipped and listed;
an id that is itself a current page id is never mapped. Same answer as a moved address: 302 (301 with
MOVED_ADDRESSES_PERMANENT), one hop, tab and order kept, and the same for an old /?disease= link.

No network: the committed file and addresses.json only.
"""

import functools
import importlib.util
import json
import pathlib
import sqlite3

import pytest
from fastapi.testclient import TestClient

from moonlight import api, disease_page

ROOT = pathlib.Path(__file__).resolve().parent.parent
OBSOLETE = ROOT / "moonlight" / "obsolete_ids.json"
ADDRESSES = json.loads((ROOT / "moonlight" / "addresses.json").read_text(encoding="utf-8"))
MOVED = json.loads((ROOT / "moonlight" / "moved_addresses.json").read_text(encoding="utf-8"))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BO = _load("build_obsolete_ids")
P4 = _load("build_pages")
PAGE_IDS = {disease_id for disease_id, _ in P4.pages_wanted(ADDRESSES)}


# ------------------------------------------------------------ 1. the rules (the script)

def test_an_id_with_one_claimer_that_has_a_page_is_mapped():
    got = BO.plan({"EFO_1": {"MONDO_1"}}, page_ids={"MONDO_1"}, current_ids={"MONDO_1"}, moved=set(),
                  release="26.12")
    assert got["ids"] == {"EFO_1": "MONDO_1"}
    assert got["clashes"] == {} and got["no_page"] == {}


def test_an_id_claimed_by_two_diseases_is_skipped_and_listed():
    got = BO.plan({"EFO_1": {"MONDO_2", "MONDO_1"}}, page_ids={"MONDO_1", "MONDO_2"},
                  current_ids={"MONDO_1", "MONDO_2"}, moved=set(), release="26.12")
    assert got["ids"] == {}
    assert got["clashes"] == {"EFO_1": ["MONDO_1", "MONDO_2"]}


def test_an_id_whose_claimer_has_no_page_is_skipped_and_listed():
    # e.g. the claimer is a measurement on 26.12
    got = BO.plan({"EFO_1": {"EFO_9"}}, page_ids={"MONDO_1"}, current_ids={"MONDO_1", "EFO_9"}, moved=set(),
                  release="26.12")
    assert got["ids"] == {}
    assert got["no_page"] == {"EFO_1": "EFO_9"}


def test_a_current_page_id_is_never_mapped():
    got = BO.plan({"MONDO_2": {"MONDO_1"}}, page_ids={"MONDO_1", "MONDO_2"}, current_ids={"MONDO_1", "MONDO_2"},
                  moved=set(), release="26.12")
    assert got["ids"] == {} and got["counts"]["current_id"] == 1


def test_an_id_already_in_moved_addresses_stays_there():
    got = BO.plan({"HP_1": {"MONDO_1"}}, page_ids={"MONDO_1"}, current_ids={"MONDO_1"}, moved={"HP_1"},
                  release="26.12")
    assert got["ids"] == {} and got["counts"]["in_moved_addresses"] == 1


def test_the_counts_add_up():
    got = BO.plan({"A_1": {"M_1"}, "A_2": {"M_1", "M_2"}, "A_3": {"M_9"}, "M_2": {"M_1"}, "A_4": {"M_1"}},
                  page_ids={"M_1", "M_2"}, current_ids={"M_1", "M_2", "M_9"}, moved={"A_4"}, release="26.12")
    c = got["counts"]
    assert (c["named"], c["mapped"], c["clash"], c["no_page"], c["current_id"], c["in_moved_addresses"]) == \
        (5, 1, 1, 1, 1, 1)


# ------------------------------------------------------------ 2. the committed file

@pytest.fixture(scope="module")
def obsolete():
    return json.loads(OBSOLETE.read_text(encoding="utf-8"))


def test_the_two_big_pages_are_in_the_file(obsolete):
    assert obsolete["release"] == "26.12"
    assert obsolete["ids"]["EFO_0000384"] == "MONDO_0005011"   # Crohn disease
    assert obsolete["ids"]["EFO_0000729"] == "MONDO_0005101"   # ulcerative colitis


def test_no_entry_is_a_current_page_id_and_every_target_has_a_page(obsolete):
    keys = set(obsolete["ids"]) | set(obsolete["clashes"]) | set(obsolete["no_page"])
    assert not keys & PAGE_IDS
    assert not keys & set(ADDRESSES["measurements"])
    assert not keys & set(MOVED["retired"])
    assert set(obsolete["ids"].values()) <= set(ADDRESSES["slugs"])          # a page with an address
    assert not set(obsolete["no_page"].values()) & set(ADDRESSES["slugs"])
    assert all(api._DISEASE_ID.fullmatch(old) for old in obsolete["ids"])


def test_the_files_counts_match_its_entries(obsolete):
    c = obsolete["counts"]
    assert c["mapped"] == len(obsolete["ids"])
    assert c["clash"] == len(obsolete["clashes"])
    assert c["no_page"] == len(obsolete["no_page"])
    assert c["named"] == c["mapped"] + c["clash"] + c["no_page"] + c["current_id"] + c["in_moved_addresses"]


# ------------------------------------------------------------ 3. the server

@pytest.fixture(scope="module")
def pages_file(tmp_path_factory):
    """A pages.sqlite with one row for every 26.12 page (build_pages.pages_wanted on the real
    addresses.json), in build_pages' own table layout. Only id, slug, level and name are real; each
    page holds no medicine and no protein (the full file is built only in the image)."""
    path = tmp_path_factory.mktemp("ot2b") / "pages.sqlite"
    lite = sqlite3.connect(path)
    lite.executescript(P4.SCHEMA)
    lite.execute("insert into build values ('release', '26.12')")
    for disease_id, slug in P4.pages_wanted(ADDRESSES):
        facts = {"disease": {"id": disease_id, "name": disease_id}, "approved": [], "being_studied": [],
                 "about_disease": {"description": "", "source": None, "also_called": []}}
        lite.execute("insert into page values (?,?,?,?,?,0,0,0,0,0,0,0,0,0,0,0,0,?,'[]')",
                     (disease_id, slug or disease_id, disease_page.LISTED, disease_id, "26.12", json.dumps(facts)))
    lite.commit()
    lite.close()
    return path


@pytest.fixture(scope="module")
def _ot2b_client(pages_file):
    """One TestClient for the whole file (ticket CI1): each request otherwise
    opens a new portal, and the 8,878 redirects plus 8,286 pages ran past 150 s."""
    previous = api._pages
    with pytest.MonkeyPatch.context() as mp:
        # live_parts() says "read once" but re-reads web/index.html on every call;
        # a 200 page calls it several times, which dominated this file's runtime.
        mp.setattr(disease_page, "live_parts", functools.lru_cache(maxsize=1)(disease_page.live_parts))
        with TestClient(api.app, follow_redirects=False) as client:
            # Lifespan overwrites _pages from MOONLIGHT_PAGES_FILE; set ours after start.
            api._pages = disease_page.Pages.open(pages_file)
            yield client
    api._pages = previous


@pytest.fixture
def site(_ot2b_client, monkeypatch):
    for cached in (api._moves, api._obsolete, api._addresses):
        cached.cache_clear()
    monkeypatch.delenv(api.MOVED_PERMANENT_SETTING, raising=False)
    yield _ot2b_client
    for cached in (api._moves, api._obsolete, api._addresses):
        cached.cache_clear()


@pytest.mark.parametrize("asked, goes", [
    ("/disease/EFO_0000384", "/disease/crohn-disease"),
    ("/disease/EFO_0000729", "/disease/ulcerative-colitis"),
    ("/disease/EFO_0000384?tab=trials&order=az", "/disease/crohn-disease?tab=trials&order=az"),
])
def test_an_old_id_goes_to_its_page_with_a_302(site, asked, goes):
    answer = site.get(asked)
    assert answer.status_code == 302
    assert answer.headers["location"] == goes
    assert site.get(goes).status_code == 200


def test_301_with_the_setting_on(site, monkeypatch):
    monkeypatch.setenv(api.MOVED_PERMANENT_SETTING, "1")
    answer = site.get("/disease/EFO_0000729")
    assert answer.status_code == 301
    assert answer.headers["location"] == "/disease/ulcerative-colitis"


def test_the_old_link_reaches_the_same_page(site, monkeypatch):
    monkeypatch.setenv(api.REDIRECT_SETTING, "1")
    monkeypatch.setattr(api, "_og_title", lambda disease_id: api._HOME_TITLE)
    answer = site.get("/?disease=EFO_0000384&tab=approved")
    assert answer.status_code == 302
    assert answer.headers["location"] == "/disease/crohn-disease?tab=approved"
    assert site.get(answer.headers["location"]).status_code == 200


def test_a_missing_file_moves_nothing(site, monkeypatch, tmp_path):
    monkeypatch.setattr(api, "OBSOLETE_FILE", tmp_path / "none.json")
    api._obsolete.cache_clear()
    assert site.get("/disease/EFO_0000384").status_code == 404


def test_every_mapped_id_gives_a_200_page_after_one_redirect(site, obsolete):
    # The whole file: one hop to the target's own page, and that page answers 200.
    # Each target page is asked once, however many old ids go to it.
    bad, seen = [], {}
    for old, target in obsolete["ids"].items():
        answer = site.get("/disease/" + old)
        goes = "/disease/" + ADDRESSES["slugs"][target]
        if answer.status_code != 302 or answer.headers["location"] != goes:
            bad.append((old, answer.status_code, answer.headers.get("location")))
            continue
        if goes not in seen:
            seen[goes] = site.get(goes).status_code
        if seen[goes] != 200:
            bad.append((old, goes, seen[goes]))
    assert not bad, bad[:10]
