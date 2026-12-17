"""Ticket DATA1. A read-only data address per page: /disease/<slug>.json, /medicine/<slug>.json,
/protein/<slug>.json, read from the prebuilt files. Behind DATA_JSON_ENABLED, off at merge.

No network. The small site MED3's and PP-2's tests build (tests/med3/helper.py): the 18 proof
diseases from the cut of the 26.09 copy, pages.sqlite by P4's build, medicines.sqlite by MP2/MED3's
build, then proteins.sqlite by PP-1's build. Open Targets and Gemini are both refused: a data
address never asks either.

The hard rule of the ticket: the JSON counts match the HTML page for the same entry. Every check
below reads the count from the page the app draws, never from the file.

The multiple sclerosis page is not in the small site (its copy holds the 18 proof diseases only).
It was checked by hand on a full build, with every other entry (the ticket's batch run: internal,
nothing of it is kept in git).
"""

import html
import json
import pathlib
import re
import sqlite3
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import (api, corrections_page, data_json, disease_page, explain, fetch, guide_page,  # noqa: E402
                       medicine_page, ot_copy, protein_page, protein_shape, trials, version)
FACTS_26_09 = pathlib.Path(__file__).resolve().parent / "fixtures" / "medicine_facts_26_09.json"  # OT2: the facts of the 26.09 proof cut

pytestmark = helper.MARKS

MP2 = helper.load_script("build_medicines")
PP1 = helper.load_script("build_proteins")
P4 = helper.load_script("build_pages")
TODAY = "2026-12-05"
SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")
KEYS = {"kind", "id", "name", "url", "listed", "release", "counts", "sources", "safety",
        "build", "tabs",  # ticket AG1 adds the build fingerprint and the tabs' rows
        "release_read_on", "tokens", "token_method"}  # ticket D3: the release's date, the token count
OPTIONAL = {"research"}  # ticket AG1: only in an answer that holds a New clue row


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("data1")
    links = folder / "clue_links.jsonl"
    cut, pages = helper.build_pages(folder, clue_links=links)
    medicines = folder / "medicines.sqlite"
    MP2.build(pages, cut, medicines, log=lambda line: None, clue_links=links,
              facts=FACTS_26_09, addresses=MP2.DEFAULT_ADDRESSES)
    proteins = folder / "proteins.sqlite"
    PP1.build(pages, medicines, cut, proteins, log=lambda line: None)
    return {"cut": cut, "pages": pages, "medicines": medicines, "proteins": proteins, "folder": folder}


def refuse_gemini(*args, **kwargs):
    raise AssertionError("a data address asked Gemini")


def _client(built, monkeypatch, data_on=True, medicines_on=True, proteins_on=True):
    monkeypatch.setenv(ot_copy.FILE_ENV, str(built["cut"]))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_send", P4.refuse_http)
    monkeypatch.setattr(fetch, "_post_json", P4.refuse_http)
    monkeypatch.setattr(explain, "_gemini_request", refuse_gemini)
    monkeypatch.setattr(api, "_pages", disease_page.Pages.open(built["pages"]))
    monkeypatch.setattr(api, "_trials", trials.Trials.open())
    monkeypatch.setattr(api, "_today", lambda: TODAY)
    monkeypatch.setattr(version, "FINGERPRINT", helper.FIXED_FINGERPRINT)
    medicines = medicine_page.Medicines.open(built["medicines"])
    monkeypatch.setattr(api, "_medicines", medicines)
    monkeypatch.setattr(api, "_medicine_index", medicine_page.index_of(medicines))
    monkeypatch.setattr(api, "_proteins", protein_page.Proteins.open(built["proteins"]))
    monkeypatch.setattr(api, "_protein_medicines", medicines)
    monkeypatch.setenv(protein_page.SHAPE_IDS_ENV, str(built["folder"] / "no_shape_ids.json"))
    for setting, wanted in ((data_json.SETTING, data_on), (api.MEDICINE_PAGES_SETTING, medicines_on),
                            (protein_shape.SETTING, proteins_on)):
        if wanted:
            monkeypatch.setenv(setting, "1")
        else:
            monkeypatch.delenv(setting, raising=False)
    return TestClient(api.app, follow_redirects=False)


@pytest.fixture
def site(built, monkeypatch):
    yield _client(built, monkeypatch)
    ot_copy.forget()
    api.forget_answers()


@pytest.fixture
def site_off(built, monkeypatch):
    yield _client(built, monkeypatch, data_on=False)
    ot_copy.forget()
    api.forget_answers()


# ------------------------------------------------------------------ readers

def text_of(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def plain(fragment):
    """The guide's licence line as plain text: a link is its words, then its address in brackets."""
    fragment = re.sub(r'<a href="([^"]+)">([^<]*)</a>', r"\2 (\1)", fragment)
    return html.unescape(re.sub(r"<[^>]+>", "", fragment))


def number(text):
    """"(1,234)" or "1,234" -> 1234; "" -> None (a hidden, empty count)."""
    digits = re.sub(r"[^0-9]", "", text)
    return int(digits) if digits else None


def tab_count(page, tab):
    m = re.search(rf'id="tab-{tab}".*?<span class="tab-count" data-part="count">([^<]*)</span>', page, re.S)
    assert m, tab
    return number(m.group(1))


def span_count(page, span_id, tag="span"):
    """The count in <tag id=...>; 0 when the element is absent or empty (a box the page does not show)."""
    m = re.search(rf'<{tag} id="{span_id}">([^<]*)</{tag}>', page)
    if not m:
        return 0
    found = number(m.group(1))
    return found or 0


def rows_in(page, list_id, rest_id, row_class):
    """Rows of a list drawn as its first part plus the rest behind "Show more"."""
    total = 0
    for one in (list_id, rest_id):
        m = re.search(rf'id="{one}".*?</(ul|details)>', page, re.S)
        if m:
            total += len(re.findall(rf'<li class="{row_class}"', m.group(0)))
    return total


def section_rows(page, section_id, row_class):
    """Rows in a whole <section id=...> (sections do not nest; a row may hold its own <details>)."""
    m = re.search(rf'<section [^>]*id="{section_id}".*?</section>', page, re.S)
    return len(re.findall(rf'<li class="{row_class}"', m.group(0))) if m else 0


def disease_slugs(built):
    lite = sqlite3.connect(built["pages"])
    found = [s for (s,) in lite.execute("select slug from page where slug is not null order by slug")]
    lite.close()
    return found


def medicine_slugs(built):
    lite = sqlite3.connect(built["medicines"])
    found = [(s, p) for s, p in lite.execute("select slug, page from medicine where page != '' order by slug")]
    lite.close()
    return found


def protein_slugs(built):
    lite = sqlite3.connect(built["proteins"])
    found = [s for (s,) in lite.execute("select slug from protein order by slug")]
    lite.close()
    return found


def get_json(site, path):
    answer = site.get(path)
    assert answer.status_code == 200, path
    assert answer.headers["content-type"].startswith("application/json")
    return answer, answer.json()


# ------------------------------------------------------------------ the switch

def test_off_every_data_address_is_a_plain_404(site_off, built):
    paths = ["/disease/rheumatoid-arthritis.json", "/disease/no-such-thing.json",
             f"/medicine/{medicine_slugs(built)[0][0]}.json", f"/protein/{protein_slugs(built)[0]}.json"]
    for path in paths:
        answer = site_off.get(path)
        assert answer.status_code == 404, path
        assert answer.json() == {"detail": "Not Found"}, path


def test_the_html_pages_do_not_change_with_the_switch(site_off, site, built):
    medicine = next(s for s, p in medicine_slugs(built) if p == medicine_page.FULL)
    for path in ("/disease/rheumatoid-arthritis", f"/medicine/{medicine}", "/protein/nr3c1", "/",
                 "/diseases", "/robots.txt", "/sitemap.xml"):
        assert site_off.get(path).text == site.get(path).text, path


def test_a_medicine_or_protein_address_follows_its_own_page_switch(built, monkeypatch):
    client = _client(built, monkeypatch, medicines_on=False, proteins_on=False)
    try:
        medicine = medicine_slugs(built)[0][0]
        for path in (f"/medicine/{medicine}.json", "/protein/nr3c1.json"):
            answer = client.get(path)
            assert answer.status_code == 404, path
            assert answer.json() == {"detail": "Not Found"}, path
        assert client.get("/disease/rheumatoid-arthritis.json").status_code == 200
    finally:
        ot_copy.forget()
        api.forget_answers()


def test_the_switch_is_named_data_json_enabled():
    assert data_json.SETTING == "DATA_JSON_ENABLED"


# ------------------------------------------------------------------ the contract, each kind

def test_a_disease_answer_holds_the_contract(site, built):
    answer, data = get_json(site, "/disease/rheumatoid-arthritis.json")
    row = disease_page.Pages.open(built["pages"]).by_slug("rheumatoid-arthritis")
    assert set(data) - OPTIONAL == KEYS
    assert data["kind"] == "disease"
    assert data["id"] == row["id"] == "MONDO_0008383"
    assert data["name"] == "Rheumatoid arthritis"
    assert data["url"] == "https://moonlightclues.com/disease/rheumatoid-arthritis"
    assert data["listed"] is (row["level"] == disease_page.LISTED)
    assert data["release"] == "Open Targets 26.09"
    assert data["safety"] == SAFETY == corrections_page.SAFETY_LINE
    assert answer.headers["x-robots-tag"] == "noindex"


def test_a_medicine_answer_holds_the_contract(site, built):
    medicines = medicine_page.Medicines.open(built["medicines"])
    slug = next(s for s, p in medicine_slugs(built) if p == medicine_page.FULL)
    row = medicines.by_slug(slug)
    answer, data = get_json(site, f"/medicine/{slug}.json")
    assert set(data) - OPTIONAL == KEYS | {"withdrawal", "boxed_warning"}
    assert data["kind"] == "medicine"
    assert data["id"] == row["id"]
    assert data["name"] == row["name"]
    assert data["url"] == f"https://moonlightclues.com/medicine/{slug}"
    assert data["listed"] is medicine_page.is_listed(row)
    assert data["release"] == "Open Targets 26.09"
    assert data["safety"] == SAFETY
    assert answer.headers["x-robots-tag"] == "noindex"


def test_a_protein_answer_holds_the_contract(site, built):
    row = protein_page.Proteins.open(built["proteins"]).by_slug("nr3c1")
    answer, data = get_json(site, "/protein/nr3c1.json")
    assert set(data) - OPTIONAL == KEYS | {"full_name", "uniprot_id"}
    assert data["kind"] == "protein"
    assert data["id"] == row["id"] == "ENSG00000113580"
    assert data["name"] == "NR3C1"
    assert data["full_name"] == row["name"]
    assert data["url"] == "https://moonlightclues.com/protein/nr3c1"
    assert data["listed"] is True
    assert data["release"] == "Open Targets 26.09"
    assert data["safety"] == SAFETY
    assert answer.headers["x-robots-tag"] == "noindex"


def test_every_count_is_a_number_with_its_meaning(site, built):
    medicine = next(s for s, p in medicine_slugs(built) if p == medicine_page.FULL)
    for path in ("/disease/rheumatoid-arthritis.json", f"/medicine/{medicine}.json", "/protein/nr3c1.json"):
        _, data = get_json(site, path)
        assert data["counts"], path
        for key, count in data["counts"].items():
            assert set(count) == {"n", "means"}, (path, key)
            assert count["n"] is None or (isinstance(count["n"], int) and count["n"] >= 0), (path, key)
            assert isinstance(count["means"], str) and count["means"].endswith("."), (path, key)


def test_every_approval_claim_says_according_to_the_database(site, built):
    medicine = next(s for s, p in medicine_slugs(built) if p == medicine_page.FULL)
    seen = 0
    for path in ("/disease/rheumatoid-arthritis.json", f"/medicine/{medicine}.json", "/protein/nr3c1.json"):
        _, data = get_json(site, path)
        for key, count in data["counts"].items():
            if "approv" in count["means"].lower():
                seen += 1
                assert "according to the database" in count["means"], (path, key)
    assert seen >= 8
    # And in the words themselves, wherever they are held.
    for words in (data_json.DISEASE_COUNTS, data_json.MEDICINE_COUNTS, data_json.PROTEIN_COUNTS):
        for key, means in words.items():
            if "approv" in means.lower():
                assert "according to the database" in means, key


def test_the_sources_carry_their_licences_and_match_the_guide(site, built):
    guide = {name: licence for name, _what, licence in guide_page.SOURCES}
    medicine = next(s for s, p in medicine_slugs(built) if p == medicine_page.FULL)
    wanted = {"disease": ["Open Targets", "ClinicalTrials.gov", "FDA", "EMA", "PMDA"],  # SRC2: one per regulator
              "medicine": ["Open Targets", "ClinicalTrials.gov", "FDA", "EMA", "PMDA"],
              "protein": ["Open Targets", "HGNC", "FDA", "EMA", "PMDA"]}
    for path in ("/disease/rheumatoid-arthritis.json", f"/medicine/{medicine}.json", "/protein/nr3c1.json"):
        _, data = get_json(site, path)
        assert [s["name"] for s in data["sources"]] == wanted[data["kind"]], path
        for source in data["sources"]:
            assert set(source) == {"name", "used_for", "licence"}, path
            assert source["name"] in guide
            assert source["licence"] == plain(guide[source["name"]]), source["name"]
    assert plain(guide["Open Targets"]) == "CC0 1.0."
    assert "(https://clinicaltrials.gov/about-site/terms-conditions)" in plain(guide["ClinicalTrials.gov"])


def test_no_chembl_drawing_and_no_uniprot_sentence_is_in_any_answer(site, built):
    # ChEMBL (CC BY-SA 3.0) reaches Moonlight only as the molecule drawings: no answer holds one,
    # so ChEMBL's share-alike licence touches no field. UniProt's sentence is left out too.
    medicine = next(s for s, p in medicine_slugs(built) if p == medicine_page.FULL)
    for path in ("/disease/rheumatoid-arthritis.json", f"/medicine/{medicine}.json", "/protein/nr3c1.json"):
        text = site.get(path).text
        assert "ChEMBL" not in json.dumps([s["name"] for s in json.loads(text)["sources"]])
        assert "<svg" not in text and "smiles" not in text.lower() and "drawing" not in text.lower()
    row = protein_page.Proteins.open(built["proteins"]).by_slug("nr3c1")
    assert row["sentence"] and row["sentence"] not in site.get("/protein/nr3c1.json").text


def test_no_points_no_clue_names_and_no_explanation(site):
    text = site.get("/disease/rheumatoid-arthritis.json").text
    for word in ("score", "points", "explain", "gemini"):
        assert word not in text.lower(), word


# ------------------------------------------------------------------ the boxed warning and withdrawal

def test_the_boxed_warning_is_our_one_line_summary_only(site, built):
    medicines = medicine_page.Medicines.open(built["medicines"])
    warned, plain = None, None
    for slug, page in medicine_slugs(built):
        if page != medicine_page.FULL:
            continue
        row = medicines.by_slug(slug)
        if row["extra"].get("boxed_warning_source") and warned is None:
            warned = slug
        if not row["extra"].get("boxed_warning_source") and plain is None:
            plain = slug
    assert warned and plain
    _, data = get_json(site, f"/medicine/{warned}.json")
    assert data["boxed_warning"] == medicine_page.BOXED_WARNING_LINE
    assert data["boxed_warning"] == "The US label carries a boxed warning, its strongest safety warning."
    _, data = get_json(site, f"/medicine/{plain}.json")
    assert data["boxed_warning"] is None


def test_the_withdrawal_line_is_the_pages_own(site, built):
    medicines = medicine_page.Medicines.open(built["medicines"])
    for slug, page in medicine_slugs(built):
        row = medicines.by_slug(slug)
        _, data = get_json(site, f"/medicine/{slug}.json")
        html_page = site.get(f"/medicine/{slug}").text
        if page == medicine_page.SHORT:
            # The short page of a withdrawn medicine: no counts, never listed. Its page names where
            # and when (or this same line, when the database gives neither); the answer says the line.
            assert data["counts"] == {} and data["listed"] is False and data["boxed_warning"] is None, slug
            assert data["withdrawal"] == medicine_page.WITHDRAWAL_LINE, slug
        elif f'id="withdrawal-line" data-slot="withdrawal-note">{medicine_page.WITHDRAWAL_LINE}<' in html_page:
            assert data["withdrawal"] == medicine_page.WITHDRAWAL_LINE, slug
        elif row["extra"].get("database_withdrawal") and medicine_page.withdrawal_on_a_card(row):
            # R2-MEDICINE: the page says it once, on the card it is about; the answer still says it for the medicine.
            assert f'data-slot="withdrawal-note">{medicine_page.WITHDRAWAL_LINE}<' in html_page, slug
            assert data["withdrawal"] == medicine_page.WITHDRAWAL_LINE, slug
        else:
            assert data["withdrawal"] is None, slug


# ------------------------------------------------------------------ the counts match the HTML page

def test_every_disease_counts_match_its_page(site, built):
    slugs = disease_slugs(built)
    assert len(slugs) >= 18
    for slug in slugs:
        page = site.get(f"/disease/{slug}").text
        _, data = get_json(site, f"/disease/{slug}.json")
        n = {key: c["n"] for key, c in data["counts"].items()}
        assert set(n) == set(data_json.DISEASE_COUNTS), slug
        assert n["approved"] == tab_count(page, "approved"), slug
        assert n["in_trials"] == tab_count(page, "trials"), slug
        assert n["new_clues"] == tab_count(page, "clues"), slug
        assert n["approved_narrower"] == span_count(page, "narrower-count"), slug
        assert n["approved_wider_group"] == span_count(page, "wider-count"), slug
        assert n["no_regulator_record"] == span_count(page, "no-regulator-count"), slug
        assert n["looks_like_a_mistake"] == span_count(page, "wrong-count"), slug
        assert n["left_out_not_approved"] == span_count(page, "count-not-approved", "strong"), slug
        assert n["left_out_no_test_in_people"] == span_count(page, "count-unclear-link", "strong"), slug
        assert data["listed"] is ('<meta name="robots" content="index">' in page), slug
        assert data["name"] == text_of(re.search(r'<h1 id="disease-title">(.*?)</h1>', page).group(1)), slug


def test_every_medicine_counts_match_its_page(site, built):
    slugs = medicine_slugs(built)
    assert len(slugs) >= 50
    for slug, kind in slugs:
        page = site.get(f"/medicine/{slug}").text
        _, data = get_json(site, f"/medicine/{slug}.json")
        assert data["listed"] is ('<meta name="robots" content="index">' in page), slug
        if kind == medicine_page.SHORT:
            continue
        n = {key: c["n"] for key, c in data["counts"].items()}
        assert set(n) == set(data_json.MEDICINE_COUNTS), slug
        # Ticket COUNT1 (Harper, 17 Dec 2026): the tile is approved_tab, every row of the tab (was n["approved"]).
        assert n["approved_tab"] == tab_count(page, "approved"), slug
        assert n["approved"] == n["approved_tab"] - n["approved_wider_group"] - n["no_regulator_record"], slug
        assert n["in_trials"] == tab_count(page, "trials"), slug
        assert n["approved_wider_group"] == span_count(page, "wider-count"), slug
        assert n["no_regulator_record"] == span_count(page, "no-regulator-count"), slug
        # R2-MEDICINE: the tiles are the tabs (counted above); the proteins count is the rows of Proteins it acts on.
        assert 'id="tiles"' not in page, slug
        assert n["proteins"] == page.count('<div class="prow" data-kind='), slug


def test_every_protein_counts_match_its_page(site, built):
    slugs = protein_slugs(built)
    assert len(slugs) >= 20
    for slug in slugs:
        page = site.get(f"/protein/{slug}").text
        _, data = get_json(site, f"/protein/{slug}.json")
        n = {key: c["n"] for key, c in data["counts"].items()}
        assert set(n) == set(data_json.PROTEIN_COUNTS), slug
        assert n["medicines"] == section_rows(page, "medicines", "mrow"), slug
        assert n["diseases"] == rows_in(page, "disease-rows", "diseases-rest", "trow"), slug
        assert n["wide_groups"] == rows_in(page, "wide-rows", "no-such-id", "trow"), slug
        assert data["listed"] is ('<meta name="robots" content="index">' in page), slug


# ------------------------------------------------------------------ not found

def not_found_part(data):
    """A 404 answer without what ticket D3 added to every answer (the release, its date, the tokens)."""
    return {k: v for k, v in data.items() if k not in ("release", "release_read_on", "tokens", "token_method")}


@pytest.mark.parametrize("path", ["/disease/no-such-disease.json", "/disease/MONDO_0008383.json",
                                  "/disease/Rheumatoid-Arthritis.json", "/medicine/no-such-medicine.json",
                                  "/protein/no-such-protein.json", "/protein/ENSG00000113580.json",
                                  "/disease/.json", "/disease/a%2Fb.json"])
def test_not_found_is_a_small_404_with_the_safety_line(site, path):
    answer = site.get(path)
    assert answer.status_code == 404, path
    if answer.headers["content-type"].startswith("application/json") and "safety" in answer.json():
        assert not_found_part(answer.json()) == {"error": "Not found", "safety": SAFETY}
        assert answer.headers["x-robots-tag"] == "noindex"


def test_a_404_for_each_kind_says_not_found(site):
    for path in ("/disease/no-such-disease.json", "/medicine/no-such-medicine.json", "/protein/no-such-protein.json"):
        answer = site.get(path)
        assert answer.status_code == 404
        assert not_found_part(answer.json()) == {"error": "Not found", "safety": SAFETY}


def test_the_html_page_is_still_served_at_its_own_address(site):
    assert site.get("/disease/rheumatoid-arthritis").headers["content-type"].startswith("text/html")


# ------------------------------------------------------------------ kept small, not linked, not in the sitemap

def test_answers_are_small(site, built):
    # Ticket AG1 replaced DATA1's "under 4,000 bytes" with its own size rule: at most 200 rows per tab,
    # with the full count and the page address for the rest (tests/test_data_json_ag1.py). Without its
    # rows, an answer is still DATA1's small answer.
    for path in ([f"/disease/{s}.json" for s in disease_slugs(built)]
                 + [f"/medicine/{s}.json" for s, _ in medicine_slugs(built)]
                 + [f"/protein/{s}.json" for s in protein_slugs(built)]):
        data = site.get(path).json()
        for tab in (data.get("tabs") or {}).values():
            assert tab is None or len(tab["rows"]) <= data_json.MAX_ROWS == 200, path
        data.pop("tabs", None)
        assert len(json.dumps(data, separators=(",", ":"))) < 4000, path


def test_no_page_links_to_a_data_address_and_the_sitemap_has_none(site, built, monkeypatch):
    monkeypatch.setenv(api.SITEMAP_SETTING, "1")
    medicine = next(s for s, p in medicine_slugs(built) if p == medicine_page.FULL)
    for path in ("/", "/disease/rheumatoid-arthritis", f"/medicine/{medicine}", "/protein/nr3c1",
                 "/diseases", "/robots.txt", "/sitemap.xml", "/sitemap-medicines.xml", "/sitemap-proteins.xml"):
        text = site.get(path).text
        assert not re.search(r"/(disease|medicine|protein)/[^\"'<\s]*\.json", text), path


def test_robots_still_closes_api(site):
    assert "Disallow: /api/" in site.get("/robots.txt").text


def test_the_data_addresses_are_not_under_api():
    paths = {getattr(r, "path", "") for r in api.app.routes}
    assert {"/disease/{slug}.json", "/medicine/{slug}.json", "/protein/{slug}.json"} <= paths
    assert not any(p.startswith("/api/") and p.endswith(".json") for p in paths)
