"""Ticket IX1 acceptance (MAIN 7): the index built from the real 26.09 list.

tests/fixtures/index_ix1/pages_26_09.json.xz is a cut of the pages.sqlite the
image builds from the pinned copy (26.09) and the 3 Dec trials file: every
page's id, slug, level and name, and each listed page's "Also called" names.
Nothing else. Here it is put back into P4's table layout, then the sitemap's
own build and the index's own build run on it, as in the Dockerfile.

Then DA2's Part 3 measures run in Chromium (tests/index_ix1/measure.js),
with scripts off, against the app serving that index. Measure 3 (paint time)
is not here: it is measured on the live page after deploy. axe-core runs when
node can find it (CI installs it beside Playwright).

No network: the browser may ask the test server only.
"""

import gzip
import json
import lzma
import pathlib
import shutil
import socket
import sqlite3
import subprocess
import threading
import time

import pytest
import uvicorn
from fastapi.testclient import TestClient

from moonlight import api, disease_index, disease_page
from test_disease_index_ix1 import G6, IX1, P4

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "index_ix1" / "pages_26_09.json.xz"
MEASURE = ROOT / "tests" / "index_ix1" / "measure.js"
FONT = ROOT / "web" / "fonts" / "space-grotesk-latin-wght-normal.woff2"
LISTED = 3273
SPLIT = ["A", "C", "H", "M", "P", "S"]  # over 200 names each (MAIN 7)
QUERIES = ["flu", "Huntington", "huntington's", "type 2", "zzzz"]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("ix1_real")
    data = json.loads(lzma.decompress(FIXTURE.read_bytes()))
    pages = folder / "pages.sqlite"
    lite = sqlite3.connect(pages)
    lite.executescript(P4.SCHEMA)
    lite.execute("insert into build values ('release', ?)", (data["release"],))
    for disease_id, slug, level, name, also in data["pages"]:
        facts = json.dumps({"about_disease": {"also_called": also}}) if also else "{}"
        lite.execute("insert into page values (?,?,?,?,?,0,0,0,0,0,0,0,0,0,0,0,0,?,'[]')",
                     (disease_id, slug, level, name, data["release"], facts))
    lite.commit()
    lite.close()
    sitemap = folder / "sitemap"
    # The real addresses.json, with its measurements as they were for this 26.09 list:
    # OT2's one 26.12 measurement move (EFO_0803536) is undone here.
    addresses = json.loads((ROOT / "moonlight" / "addresses.json").read_text(encoding="utf-8"))
    moved = json.loads((ROOT / "moonlight" / "moved_addresses.json").read_text(encoding="utf-8"))
    now_measurements = {i for i, e in moved["retired"].items() if e["why"].startswith("a measurement")}
    addresses["measurements"] = sorted(set(addresses["measurements"]) - now_measurements)
    G6.build(pages, sitemap, addresses=addresses, with_index=True)
    out = folder / "diseases.json"
    result = IX1.build(pages, out, sitemap=sitemap, addresses=addresses)
    return {"pages": pages, "sitemap": sitemap, "index_file": out, "result": result,
            "index": disease_index.Index.open(out), "all": data["pages"]}


@pytest.fixture(scope="module")
def client(built):
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(api, "_index", built["index"])
        mp.delenv("CANONICAL_HOST", raising=False)
        yield TestClient(api.app, follow_redirects=False)


# ------------------------------------------------------------ the list

def test_the_index_links_equal_the_sitemaps_disease_urls_3273_none_missing_none_extra(built, client):
    check = built["result"]["sitemap"]
    assert (check["index"], check["sitemap"], check["missing"], check["extra"]) == (LISTED, LISTED, [], [])
    # And the pages themselves: every name link on the 27 letter pages, against the sitemap file.
    linked = []
    for key in built["index"].keys:
        page = client.get(disease_index.letter_path(key)).text
        linked += [s for s in _row_slugs(page)]
    sitemap = IX1.sitemap_disease_slugs(built["sitemap"])
    assert len(linked) == len(set(linked)) == LISTED
    assert set(linked) == set(sitemap)


def _row_slugs(page):
    import re
    found = re.search(r'<div id="list" tabindex="-1">(.*?)</div><div class="ix-step">', page, re.S)
    return re.findall(r'<a href="/disease/([a-z0-9-]+)">', found.group(1))


def test_every_link_resolves_to_a_listed_page(built):
    listed = {slug for _id, slug, level, _name, _also in built["all"] if level == "listed"}
    assert set(built["index"].slugs()) <= listed


def test_27_letter_pages_0_9_first_and_six_letters_split(built, client):
    index = built["index"]
    assert index.keys == ["0-9"] + [chr(c) for c in range(ord("A"), ord("Z") + 1)]
    assert sum(len(index.groups[k]) for k in index.keys) == LISTED
    assert [k for k in index.keys if len(index.groups[k]) > disease_index.SPLIT_OVER] == SPLIT
    for key in SPLIT:
        page = client.get(disease_index.letter_path(key)).text
        assert 'class="ix-jump"' in page


def test_the_sitemap_holds_the_28_index_pages_once_each(built):
    import xml.etree.ElementTree as ET
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text for e in ET.parse(built["sitemap"] / "sitemap-1.xml").getroot().findall("s:url/s:loc", ns)]
    index_pages = [u for u in locs if "/diseases" in u]
    assert len(index_pages) == len(set(index_pages)) == 28
    assert len(locs) == LISTED + 28


def test_measure_8_sort_order_natural_and_the_same_without_capitals(built):
    names = [r["name"] for r in built["index"].rows]
    assert names == sorted(names, key=disease_index.natural_key)
    lower = sorted((n.lower() for n in names), key=disease_index.natural_key)
    assert [n.lower() for n in names] == lower


def test_measure_2_page_weight(built, client):
    """First view 150 KB or less; a letter page's HTML 30 KB or less, gzipped."""
    font = FONT.stat().st_size
    heaviest = 0
    for path in ["/diseases"] + [disease_index.letter_path(k) for k in built["index"].keys]:
        html_gzip = len(gzip.compress(client.get(path).content, 6))
        heaviest = max(heaviest, html_gzip)
        assert html_gzip <= 30 * 1024, path
        assert html_gzip + font <= 150 * 1024, path
    print(f"heaviest page {heaviest} bytes gzipped; font {font}")


@pytest.mark.parametrize("q", QUERIES)
def test_the_five_queries(client, q):
    page = client.get("/diseases/search", params={"q": q}).text
    index = api._index
    found = index.search(q)
    if q == "zzzz":
        assert found == [] and "No disease found" in page
    elif q == "flu":
        assert (found[0][0]["name"], found[0][1]) == ("Orthomyxoviridae infectious disease", "flu")
        assert "also called flu" in page
    elif q in ("Huntington", "huntington's"):
        assert found[0][0]["name"] == "Huntington disease"
    elif q == "type 2":
        names = [r["name"] for r, _ in found]
        assert names[0] == "Type 2 diabetes mellitus"
        exact_or_start = [n for n in names if n.lower().startswith("type 2")]
        assert exact_or_start == sorted(exact_or_start, key=disease_index.natural_key)


# ------------------------------------------------------------ the browser

def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _axe_path(node):
    run = subprocess.run([node, "-e", "console.log(require.resolve('axe-core/axe.min.js'))"],
                         capture_output=True, text=True)
    return run.stdout.strip() if run.returncode == 0 else None


@pytest.fixture(scope="module")
def measured(built, tmp_path_factory):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    index = built["index"]
    browse = []
    for key in index.keys:  # one name early, one late, on every letter: 2 or 3 taps each
        for row in {id(r): r for r in (index.groups[key][0], index.groups[key][-1])}.values():
            jump = None
            if len(index.groups[key]) > disease_index.SPLIT_OVER:
                jump = disease_index._section_id(disease_index.two_letter_key(row["name"]))
            browse.append({"slug": row["slug"], "letterPath": disease_index.letter_path(key), "jump": jump})
    pages = ["/diseases"] + [disease_index.letter_path(k) for k in index.keys] + ["/diseases/search?q=flu"]
    plan = {
        "pages": pages,
        "zoomPages": ["/diseases", "/diseases/c", "/diseases/q", "/diseases/search?q=type+2"],
        "browse": browse,
        "queries": [{"q": q} for q in QUERIES],
        "keyboardPages": ["/diseases", "/diseases/b", "/diseases/c", "/diseases/p", "/diseases/a", "/diseases/h",
                          "/diseases/search?q=flu"],
        "axe": _axe_path(node),
        "axePages": ["/diseases", "/diseases/c", "/diseases/q", "/diseases/search?q=flu", "/diseases/search?q=zzzz"],
    }
    folder = tmp_path_factory.mktemp("ix1_browser")
    (folder / "plan.json").write_text(json.dumps(plan))
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(api, "_index", index)
        mp.setattr(api, "_pages", None)
        # OT2: this list is 26.09's, so none of 26.12's moved addresses redirect here.
        mp.setattr(api, "_moves", lambda: ({}, {}))
        mp.delenv("CANONICAL_HOST", raising=False)
        port = _free_port()
        server = uvicorn.Server(uvicorn.Config(api.app, host="127.0.0.1", port=port, log_level="error",
                                               lifespan="off"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        while not server.started:
            time.sleep(0.05)
        try:
            run = subprocess.run([node, str(MEASURE), f"http://127.0.0.1:{port}", str(folder / "plan.json")],
                                 capture_output=True, text=True, timeout=1200, cwd=str(ROOT))
        finally:
            server.should_exit = True
            thread.join(timeout=10)
    assert run.returncode == 0, run.stderr[-4000:]
    out = json.loads(run.stdout)
    out["plan"] = plan
    return out


def test_measure_1_browse_three_taps_or_fewer(measured):
    assert len(measured["browse"]) >= 50
    for one in measured["browse"]:
        assert one["landed"] == "/disease/" + one["slug"]
        assert one["taps"] <= 3


def test_measure_1_and_5_search_two_taps_or_fewer_with_scripts_off(measured):
    assert len(measured["search"]) == len(QUERIES) * 3
    for one in measured["search"]:
        assert one["value"] == one["q"]
        if one["q"] == "zzzz":
            assert one["hits"] == [] and one["none"] and one["back"] and one["taps"] == 1
            continue
        assert one["taps"] <= 2 and one["landed"] == one["hits"][0]["href"]
        if one["q"] == "flu":
            assert one["hits"][0] == {"name": "Orthomyxoviridae infectious disease", "also": "also called flu",
                                      "href": "/disease/orthomyxoviridae-infectious-disease"}
        if one["q"] in ("Huntington", "huntington's"):
            assert one["hits"][0]["name"] == "Huntington disease"
        if one["q"] == "type 2":
            assert one["hits"][0]["name"] == "Type 2 diabetes mellitus"


def test_measure_4_every_target_44_by_44_at_360_and_390_with_no_overlap(measured):
    assert len(measured["targets"]) == len(measured["plan"]["pages"]) * 2
    for where, seen in measured["targets"].items():
        assert seen["tooSmall"] == [], where
        assert seen["footerTooSmall"] == [], where
        assert seen["overlaps"] == [], where


def test_measure_7_no_name_cut_no_sideways_scroll_rows_56_and_growing(measured):
    grew = 0
    for where, seen in measured["layout"].items():
        assert not seen["sideways"], where
        assert seen["cut"] == 0, where
        if seen["rows"]:
            assert seen["shortest"] >= 56, where
        grew += seen["twoLinesOrMore"]
    assert grew > 100  # long names wrap onto two or more lines
    assert not any(measured["zoom"].values()), measured["zoom"]


def test_measure_8_the_page_order_is_the_natural_order(measured, built):
    for key in built["index"].keys:
        names = measured["layout"][f"{disease_index.letter_path(key)}@390"]["names"]
        assert names == [r["name"] for r in built["index"].groups[key]]
        assert names == sorted(names, key=disease_index.natural_key)


def test_measure_6_skip_link_first_and_under_10_tabs_to_the_first_name(measured):
    for path, seen in measured["keyboard"].items():
        assert seen["first"]["cls"] == "ix-skip" and seen["first"]["text"] == "Skip to the list", path
        assert seen["first"]["h"] >= 44 and seen["first"]["top"] >= 0, path
        if "search" in path and "zzzz" in path:
            continue
        assert seen["reached"], path
        assert seen["withSkip"] < 10, (path, seen)


def test_measure_6_headings_navs_labels_and_no_row_read_twice(measured):
    for path, seen in measured["structure"].items():
        assert seen["h1"] == 1, path
        assert seen["unlabelledNavs"] == 0, path
        assert seen["rowsReadTwice"] == 0, path
        assert seen["label"] == "Search by disease name", path
        if path != "/diseases/search?q=flu":
            assert "Letters" in seen["navs"], path


def test_measure_6_axe_core_finds_nothing_serious(measured):
    if not measured["plan"]["axe"]:
        pytest.skip("needs axe-core beside playwright (npm install -g axe-core)")
    for path, violations in measured["axe"].items():
        serious = [v for v in violations if v["impact"] in ("serious", "critical")]
        assert serious == [], (path, serious)
