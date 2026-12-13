"""Ticket G6: sitemap and robots.txt, off until P6 is live.

No network. The pages file is P4's: one test builds the small Cushing page
with P4's own build (the same fixture P4's tests use); the others fill a file
with P4's own table layout (build_pages.SCHEMA) so the levels, the skip list
and the 50,000 limit can be set exactly.
"""

import importlib.util
import json
import pathlib
import sqlite3
import xml.etree.ElementTree as ET

import pytest
from fastapi.testclient import TestClient

from moonlight import api
from test_pages_p4 import P4, _build_small, restored, small_copy  # noqa: F401  (P4's small fixture)

ROOT = pathlib.Path(__file__).resolve().parent.parent
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


G6 = _load("build_sitemap")


def _pages(path, rows):
    """rows: (id, slug, level). Only the columns the sitemap reads matter;
    the rest are filled so the table is P4's own."""
    lite = sqlite3.connect(path)
    lite.executescript(P4.SCHEMA)
    for disease_id, slug, level in rows:
        lite.execute("insert into page values (?,?,?,?,'26.09',0,0,0,0,0,0,0,0,0,0,0,0,'{}','[]')",
                     (disease_id, slug, level, "name " + disease_id))
    lite.commit()
    lite.close()
    return path


def _locs(path):
    return [e.text for e in ET.parse(path).getroot().findall("s:url/s:loc", NS)]


def _index_locs(path):
    return [e.text for e in ET.parse(path).getroot().findall("s:sitemap/s:loc", NS)]


ROWS = [("MONDO_0000002", "bravo-disease", "listed"),
        ("MONDO_0000001", "alpha-disease", "listed"),
        ("MONDO_0000003", "charlie-disease", "unlisted"),
        ("GSSO_000703", None, "unlisted")]


# ------------------------------------------------------------ the script

def test_only_listed_pages_are_written_in_a_to_z_order(tmp_path):
    pages = _pages(tmp_path / "pages.sqlite", ROWS)
    out = tmp_path / "out"
    G6.build(pages, out, addresses={"slugs": {}, "measurements": []})
    assert sorted(p.name for p in out.iterdir()) == ["sitemap-1.xml", "sitemap.xml"]
    assert _locs(out / "sitemap-1.xml") == ["https://moonlightclues.com/disease/alpha-disease",
                                            "https://moonlightclues.com/disease/bravo-disease"]
    assert _index_locs(out / "sitemap.xml") == ["https://moonlightclues.com/sitemap-1.xml"]


def test_no_unlisted_skipped_or_measurement_id_gets_a_line(tmp_path):
    rows = ROWS + [("EFO_0004352", "mortality", "listed"),      # a measurement that somehow has a row
                   ("GSSO_000705", "odd-name", "listed")]       # a skip-list id that somehow is listed
    pages = _pages(tmp_path / "pages.sqlite", rows)
    out = tmp_path / "out"
    G6.build(pages, out, addresses={"slugs": {}, "measurements": ["EFO_0004352"]})
    text = (out / "sitemap-1.xml").read_text()
    for left_out in ("charlie", "mortality", "odd-name", "None", "GSSO", "EFO"):
        assert left_out not in text
    assert len(_locs(out / "sitemap-1.xml")) == 2


def test_a_file_holds_at_most_50000_urls_and_the_index_names_every_file(tmp_path):
    assert G6.MAX_URLS == 50000
    rows = [(f"MONDO_{n:07d}", f"disease-{n:02d}", "listed") for n in range(1, 8)]
    pages = _pages(tmp_path / "pages.sqlite", rows)
    out = tmp_path / "out"
    G6.build(pages, out, addresses={"slugs": {}, "measurements": []}, max_urls=3)
    assert [len(_locs(out / f"sitemap-{n}.xml")) for n in (1, 2, 3)] == [3, 3, 1]
    assert not (out / "sitemap-4.xml").exists()
    assert _index_locs(out / "sitemap.xml") == [f"https://moonlightclues.com/sitemap-{n}.xml" for n in (1, 2, 3)]
    every = sum((_locs(out / f"sitemap-{n}.xml") for n in (1, 2, 3)), [])
    assert len(every) == len(set(every)) == 7


def test_a_rebuild_removes_files_left_by_a_bigger_earlier_build(tmp_path):
    out = tmp_path / "out"
    rows = [(f"MONDO_{n:07d}", f"disease-{n}", "listed") for n in range(1, 6)]
    pages = _pages(tmp_path / "pages.sqlite", rows)
    G6.build(pages, out, addresses={"slugs": {}, "measurements": []}, max_urls=2)
    assert (out / "sitemap-3.xml").exists()
    smaller = _pages(tmp_path / "small.sqlite", rows[:1])
    G6.build(smaller, out, addresses={"slugs": {}, "measurements": []}, max_urls=2)
    assert sorted(p.name for p in out.iterdir()) == ["sitemap-1.xml", "sitemap.xml"]


def test_a_slug_that_is_not_plain_stops_the_build_and_writes_nothing(tmp_path):
    pages = _pages(tmp_path / "pages.sqlite", [("MONDO_0000001", "ok-one", "listed"),
                                              ("MONDO_0000002", "bad/<slug>", "listed")])
    out = tmp_path / "out"
    with pytest.raises(G6.SitemapError):
        G6.build(pages, out, addresses={"slugs": {}, "measurements": []})
    assert not out.exists()


def test_no_listed_page_stops_the_build(tmp_path):
    pages = _pages(tmp_path / "pages.sqlite", [("MONDO_0000003", "charlie", "unlisted")])
    with pytest.raises(G6.SitemapError):
        G6.build(pages, tmp_path / "out", addresses={"slugs": {}, "measurements": []})


def test_a_missing_pages_file_stops_the_build(tmp_path):
    with pytest.raises(G6.SitemapError):
        G6.build(tmp_path / "nope.sqlite", tmp_path / "out", addresses={"slugs": {}, "measurements": []})
    assert not (tmp_path / "nope.sqlite").exists()  # not created by looking


def test_the_real_p4_small_build_gives_its_one_listed_page(small_copy, tmp_path, restored):  # noqa: F811
    pages = _build_small(small_copy, tmp_path)
    out = tmp_path / "out"
    G6.build(pages, out, addresses={"slugs": {"MONDO_0018912": "cushing-syndrome"}, "measurements": []})
    assert _locs(out / "sitemap-1.xml") == ["https://moonlightclues.com/disease/cushing-syndrome"]


def test_the_real_addresses_file_is_read_by_default(tmp_path):
    addresses = json.loads((ROOT / "moonlight" / "addresses.json").read_text())
    some_id, some_slug = next(iter(addresses["slugs"].items()))
    pages = _pages(tmp_path / "pages.sqlite", [(some_id, some_slug, "listed")])
    out = tmp_path / "out"
    G6.build(pages, out)
    assert _locs(out / "sitemap-1.xml") == [f"https://moonlightclues.com/disease/{some_slug}"]


# ------------------------------------------------------------ the API

@pytest.fixture
def built(tmp_path, monkeypatch):
    pages = _pages(tmp_path / "pages.sqlite", ROWS)
    out = tmp_path / "out"
    G6.build(pages, out, addresses={"slugs": {}, "measurements": []})
    monkeypatch.setenv("SITEMAP_DIR", str(out))
    return out


@pytest.fixture
def client():
    return TestClient(api.app)


def test_the_setting_is_off_by_default_and_robots_is_exactly_as_before(client, built, monkeypatch):
    monkeypatch.delenv("SITEMAP_ENABLED", raising=False)
    assert client.get("/robots.txt").text == (
        "User-agent: ClaudeBot\nDisallow: /\n\nUser-agent: GPTBot\nDisallow: /\n\n"  # BOT1
        "User-agent: meta-externalagent\nDisallow: /\n\nUser-agent: CCBot\nDisallow: /\n\nUser-agent: Google-Extended\nDisallow: /\n\nUser-agent: Applebot-Extended\nDisallow: /\n\nUser-agent: Reflectionbot\nDisallow: /\n\nUser-agent: DataForSeoBot\nDisallow: /\n\nUser-agent: MJ12bot\nDisallow: /\n\nUser-agent: *\nDisallow: /api/\n")
    assert client.get("/sitemap.xml").status_code == 404
    assert client.get("/sitemap-1.xml").status_code == 404


@pytest.mark.parametrize("value", ["", "0", "false", "off", "no", "maybe"])
def test_only_1_true_on_or_yes_turn_it_on(client, built, monkeypatch, value):
    monkeypatch.setenv("SITEMAP_ENABLED", value)
    assert client.get("/sitemap.xml").status_code == 404
    assert "Sitemap" not in client.get("/robots.txt").text


@pytest.mark.parametrize("value", ["1", "true", "ON", "Yes"])
def test_on_serves_the_index_and_the_files(client, built, monkeypatch, value):
    monkeypatch.setenv("SITEMAP_ENABLED", value)
    index = client.get("/sitemap.xml")
    assert index.status_code == 200
    assert index.headers["content-type"].startswith("application/xml")
    assert index.content == (built / "sitemap.xml").read_bytes()
    part = client.get("/sitemap-1.xml")
    assert part.status_code == 200 and part.content == (built / "sitemap-1.xml").read_bytes()


def test_on_robots_allows_the_site_keeps_the_api_closed_and_names_the_index(client, built, monkeypatch):
    monkeypatch.setenv("SITEMAP_ENABLED", "1")
    text = client.get("/robots.txt").text
    assert text == ("User-agent: ClaudeBot\nDisallow: /\n\nUser-agent: GPTBot\nDisallow: /\n\n"  # BOT1
                    "User-agent: meta-externalagent\nDisallow: /\n\nUser-agent: CCBot\nDisallow: /\n\nUser-agent: Google-Extended\nDisallow: /\n\nUser-agent: Applebot-Extended\nDisallow: /\n\nUser-agent: Reflectionbot\nDisallow: /\n\nUser-agent: DataForSeoBot\nDisallow: /\n\nUser-agent: MJ12bot\nDisallow: /\n\n"
                    "User-agent: *\nAllow: /\nDisallow: /api/\n\n"
                    "Sitemap: https://moonlightclues.com/sitemap.xml\n")


def test_on_but_a_file_is_missing_or_oddly_named_gives_404(client, built, monkeypatch):
    monkeypatch.setenv("SITEMAP_ENABLED", "1")
    for path in ("/sitemap-9.xml", "/sitemap-0.xml", "/sitemap-01.xml", "/sitemap-a.xml", "/sitemap-1.xml.gz",
                 "/sitemap-..%2Fpages.xml"):
        assert client.get(path).status_code == 404, path
    monkeypatch.setenv("SITEMAP_DIR", str(built / "nowhere"))
    assert client.get("/sitemap.xml").status_code == 404

