"""Ticket GONE1. Retired addresses with no page to go to answer 410 (Kashish, 9 Dec 2026).

The 760: obsolete_ids.json's no_page (755) and clashes (2), and the 3 retired ids in moved_addresses.json
with no successor. /disease/<id> and /?disease=<id> answer 410 with a short page in the site's layout and
a New search link. Words UNSIGNED. Everything with a successor keeps its redirect. None of the 760 is in
the sitemap. The home page file is untouched. No network.
"""

import json
import pathlib
import sqlite3
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from moonlight import api, disease_page  # noqa: E402
import build_sitemap  # noqa: E402

FILES = ROOT / "moonlight"
OBSOLETE = json.loads((FILES / "obsolete_ids.json").read_text(encoding="utf-8"))
MOVED = json.loads((FILES / "moved_addresses.json").read_text(encoding="utf-8"))
ADDRESSES = json.loads((FILES / "addresses.json").read_text(encoding="utf-8"))

NO_SUCCESSOR = {i: e for i, e in MOVED["retired"].items() if e["to"] is None}
GONE_IDS = set(OBSOLETE["no_page"]) | set(OBSOLETE["clashes"]) | set(NO_SUCCESSOR)
GONE_SLUGS = {e["slug"] for e in NO_SUCCESSOR.values()}

WORDS_1 = "This page is no longer here."
WORDS_2 = "Search Moonlight to find the disease by name."


class _Pages:
    record = {}

    def slug_of(self, disease_id):
        return {"MONDO_0042981": "aortic-stenosis-mondo"}.get(disease_id)

    def has_id(self, disease_id):
        return False

    def by_slug(self, slug):
        return None

    def clash(self, bare):
        return []


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(api, "_pages", _Pages())
    monkeypatch.setenv(api.MOVED_PERMANENT_SETTING, "1")
    monkeypatch.setenv(api.REDIRECT_SETTING, "1")
    monkeypatch.setattr(api, "_og_title", lambda disease_id: api._HOME_TITLE)
    return TestClient(api.app, follow_redirects=False)


def test_there_are_760_gone_addresses():
    assert (len(OBSOLETE["no_page"]), len(OBSOLETE["clashes"]), len(NO_SUCCESSOR)) == (755, 2, 3)
    assert len(GONE_IDS) == 760
    assert GONE_IDS <= api._gone()
    assert GONE_SLUGS <= api._gone()


@pytest.mark.parametrize("ask", ["/disease/{}", "/?disease={}"])
def test_every_one_of_the_760_answers_410(client, ask):
    for old in sorted(GONE_IDS):
        answer = client.get(ask.format(old))
        assert answer.status_code == 410, old
        assert answer.headers["x-robots-tag"] == "noindex"


def test_a_retired_address_with_no_successor_answers_410_too(client):
    for slug in GONE_SLUGS:
        assert client.get("/disease/" + slug).status_code == 410


def test_the_410_page_has_the_words_the_layout_and_a_new_search_link(client):
    old = sorted(OBSOLETE["no_page"])[0]
    body = client.get("/disease/" + old).text
    assert WORDS_1 in body and WORDS_2 in body
    assert 'class="ghost-btn new-search" href="/"' in body and disease_page.NEW_SEARCH in body
    assert "For learning and research exploration, not medical advice." in body
    assert body == client.get("/?disease=" + old).text
    assert "<header" in body and "<footer" in body


def test_410_does_not_depend_on_the_redirect_setting(client, monkeypatch):
    monkeypatch.delenv(api.REDIRECT_SETTING, raising=False)
    assert client.get("/?disease=" + sorted(OBSOLETE["no_page"])[0]).status_code == 410


def test_ids_with_a_successor_keep_their_301(client):
    old = next(iter(sorted(OBSOLETE["ids"])))
    assert client.get("/disease/" + old).status_code in (301, 302)
    for ask in ("/disease/EFO_0000266", "/?disease=EFO_0000266"):  # retired in 26.12, merged into MONDO_0042981
        answer = client.get(ask)
        assert answer.status_code == 301
        assert answer.headers["location"] == "/disease/aortic-stenosis-mondo"


def test_the_gone_ids_do_not_overlap_the_redirects():
    assert not GONE_IDS & set(OBSOLETE["ids"])
    assert not GONE_IDS & {i for i, e in MOVED["retired"].items() if e["to"]}


def test_none_of_the_760_is_in_the_sitemap(tmp_path):
    pages = tmp_path / "pages.sqlite"
    db = sqlite3.connect(pages)
    db.execute("create table page(id text primary key, slug text unique, level text not null, name text not null, "
               "facts text not null)")
    db.executemany("insert into page values (?, ?, 'listed', ?, '{}')",
                   [(i, s, s) for i, s in ADDRESSES["slugs"].items()])
    db.commit()
    db.close()
    text = "".join(build_sitemap.make(build_sitemap.listed_slugs(pages, ADDRESSES)).values())
    assert "/disease/" in text
    for old in GONE_IDS | GONE_SLUGS:
        assert f"/disease/{old}<" not in text, old
        assert old not in ADDRESSES["slugs"] and old not in ADDRESSES["slugs"].values()


def test_the_home_page_file_is_unchanged():
    diff = subprocess.run(["git", "diff", "origin/main", "--", "web/index.html"], cwd=ROOT, capture_output=True,
                          text=True, check=True).stdout
    # ticket HUMAN1: the only web/index.html change is the MCP footer href (same site, no target)
    assert diff == "" or ("footer-note footer-ai" in diff and "mcp.moonlightclues.com" in diff)
