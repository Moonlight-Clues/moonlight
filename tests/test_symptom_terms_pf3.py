"""Ticket PF3 (Harper's decisions, 16 Dec 2026, D1 to D4 A, D5 yes): symptom terms out of protein and
medicine lists.

A disease whose id starts with HP_ is left out of (a) the protein page's "Diseases linked to it" (main list
and Wide groups box), (b) the protein page's New clues and (c) the medicine page's New clues, unless its own
page is listed or a signed row of moonlight/symptom_terms_keep.json keeps it. Page, .json and MCP agree,
and every count follows.

No network. The small site MED3's tests build (tests/med3/helper.py), from the 26.09 proof cut, then a copy
of its three files with three disease ids rewritten into HP_ ids, everywhere they are written:

    asthma                MONDO_0004979 -> HP_0002099, made unlisted   (out)
    pneumonia             MONDO_0005249 -> HP_0002090, stays listed    (stays: its page is listed)
    rheumatoid arthritis  MONDO_0008383 -> HP_0001636, made unlisted   (stays: on the keep list)

MONDO_0017148 (heritable pulmonary arterial hypertension) is untouched. NR3C1 is linked to all four and has a
New clue row on each; prednicarbate has a New clue on each.
"""

import json
import pathlib
import re
import shutil
import sqlite3
import sys

import anyio
import pytest
from fastapi.testclient import TestClient
from mcp import Client

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import (api, data_json, disease_page, explain, fetch, mcp_server, medicine_page,  # noqa: E402
                       ot_copy, protein_page, protein_shape, symptom_terms, trials, version)

pytestmark = helper.MARKS

ROOT = helper.ROOT
MP2 = helper.load_script("build_medicines")
PP1 = helper.load_script("build_proteins")
P4 = helper.load_script("build_pages")
FACTS_26_09 = ROOT / "tests" / "fixtures" / "medicine_facts_26_09.json"
TODAY = "2026-12-05"

NR3C1 = "ENSG00000113580"
PREDNICARBATE = "CHEMBL1200386"
OUT = "HP_0002099"        # was asthma; unlisted, not kept
LISTED = "HP_0002090"     # was pneumonia; its page stays listed
KEPT = "HP_0001636"       # was rheumatoid arthritis; unlisted, on the keep list (Tetralogy of Fallot's id)
MONDO = "MONDO_0017148"   # untouched
REWRITE = {"MONDO_0004979": (OUT, "unlisted"), "MONDO_0005249": (LISTED, "listed"),
           "MONDO_0008383": (KEPT, "unlisted")}
ALL4 = (OUT, LISTED, KEPT, MONDO)


def _rewrite(path: pathlib.Path, levels: bool = False) -> None:
    """Every text column of every table: each old id written as its new one. In pages.sqlite the level too."""
    lite = sqlite3.connect(path)
    for (table,) in lite.execute("select name from sqlite_master where type = 'table'").fetchall():
        columns = [c[1] for c in lite.execute(f"pragma table_info({table})") if (c[2] or "").lower() == "text"]
        for column in columns:
            for old, (new, _level) in REWRITE.items():
                lite.execute(f"update {table} set {column} = replace({column}, ?, ?) where {column} like ?",
                             (old, new, f"%{old}%"))
    if levels:
        for new, level in REWRITE.values():
            lite.execute("update page set level = ? where id = ?", (level, new))
    lite.commit()
    lite.close()


def _clue_levels(path: pathlib.Path) -> None:
    """medicines.sqlite: each clue row's disease_level as the rewritten page's level (the build stores it)."""
    level_of = dict(REWRITE.values())
    lite = sqlite3.connect(path)
    for medicine_id, clues in lite.execute("select id, clues from medicine").fetchall():
        rows = json.loads(clues)
        for row in rows:
            if row["disease_id"] in level_of:
                row["disease_level"] = level_of[row["disease_id"]]
        lite.execute("update medicine set clues = ? where id = ?",
                     (json.dumps(rows, ensure_ascii=False, separators=(",", ":")), medicine_id))
    lite.commit()
    lite.close()


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("pf3")
    links = folder / "clue_links.jsonl"
    cut, pages = helper.build_pages(folder, clue_links=links)
    medicines = folder / "medicines.sqlite"
    MP2.build(pages, cut, medicines, log=lambda line: None, clue_links=links,
              facts=FACTS_26_09, addresses=MP2.DEFAULT_ADDRESSES)
    proteins = folder / "proteins.sqlite"
    PP1.build(pages, medicines, cut, proteins, log=lambda line: None)
    hp = folder / "hp"
    hp.mkdir()
    for name in ("pages.sqlite", "medicines.sqlite", "proteins.sqlite"):
        shutil.copy(folder / name, hp / name)
    _rewrite(hp / "pages.sqlite", levels=True)
    _rewrite(hp / "medicines.sqlite")
    _clue_levels(hp / "medicines.sqlite")
    _rewrite(hp / "proteins.sqlite")
    return {"cut": cut, "pages": hp / "pages.sqlite", "medicines": hp / "medicines.sqlite",
            "proteins": hp / "proteins.sqlite", "folder": folder}


def refuse(*args, **kwargs):
    raise AssertionError("asked an outside host")


@pytest.fixture
def site(built, monkeypatch):
    monkeypatch.setenv(ot_copy.FILE_ENV, str(built["cut"]))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_send", P4.refuse_http)
    monkeypatch.setattr(fetch, "_post_json", P4.refuse_http)
    monkeypatch.setattr(explain, "_gemini_request", refuse)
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
    for setting in (data_json.SETTING, api.MEDICINE_PAGES_SETTING, protein_shape.SETTING):
        monkeypatch.setenv(setting, "1")
    mcp_server.forget()
    mcp_server.refresh()
    symptom_terms.forget()
    yield TestClient(api.app, follow_redirects=False)
    symptom_terms.forget()
    ot_copy.forget()
    mcp_server.forget()
    api.forget_answers()
    monkeypatch.undo()
    mcp_server.refresh()


@pytest.fixture
def unsigned_keep(tmp_path, monkeypatch):
    """The keep list with Tetralogy of Fallot's row unsigned (signed_by and signed_on empty)."""
    rows = json.loads(symptom_terms.KEEP_FILE.read_text(encoding="utf-8"))
    for row in rows:
        if row["id"] == KEPT:
            row["signed_by"], row["signed_on"] = "", ""
    path = tmp_path / "symptom_terms_keep.json"
    path.write_text(json.dumps(rows), encoding="utf-8")
    monkeypatch.setattr(symptom_terms, "KEEP_FILE", path)
    symptom_terms.forget()
    yield path
    symptom_terms.forget()


def call(calls):
    async def go():
        out = []
        async with Client(mcp_server.server) as client:
            for name, arguments in calls:
                result = await client.call_tool(name, arguments)
                assert not result.is_error, (name, arguments, result.content)
                out.append({k: v for k, v in result.structured_content.items() if k != "schema"})
        return out
    return anyio.run(go)


# ------------------------------------------------------------------ what each surface shows

def protein_page_ids(site):
    page = site.get("/protein/nr3c1").text
    main = re.findall(r'<li class="trow" data-disease="([^"]+)"', page)
    return page, main


def tile(page, tab):
    m = re.search(rf'id="tab-{tab}"[^>]*><span class="num">([^<]*)</span>', page)
    assert m, tab
    return int(m.group(1).replace(",", ""))


def protein_clue_slugs(site):
    return [r["slug"] for r in site.get("/api/protein-clues", params={"id": NR3C1}).json()["rows"]]


def slug_of(built, disease_id):
    lite = sqlite3.connect(built["pages"])
    try:
        return lite.execute("select slug from page where id = ?", (disease_id,)).fetchone()[0]
    finally:
        lite.close()


def medicine_slug(built):
    lite = sqlite3.connect(built["medicines"])
    try:
        return lite.execute("select slug from medicine where id = ?", (PREDNICARBATE,)).fetchone()[0]
    finally:
        lite.close()


def medicine_clue_slugs(site, built):
    answer = site.get("/api/medicine-clues", params={"id": PREDNICARBATE}).json()
    return [r["slug"] or r["disease"] for r in answer["rows"]], answer


def stored_lists(built):
    """What the build files hold for NR3C1 and prednicarbate: the lists before PF3's rule."""
    pr = sqlite3.connect(built["proteins"])
    diseases = [d for (d,) in pr.execute("select disease_id from protein_disease where protein_id = ?", (NR3C1,))]
    clues = [d for (d,) in pr.execute("select disease_id from protein_clue where protein_id = ?", (NR3C1,))]
    pr.close()
    me = sqlite3.connect(built["medicines"])
    medicine_clues = [c["disease_id"] for c in json.loads(me.execute(
        "select clues from medicine where id = ?", (PREDNICARBATE,)).fetchone()[0])]
    me.close()
    return diseases, clues, medicine_clues


def test_the_fixture_holds_all_four_in_every_list(built):
    diseases, clues, medicine_clues = stored_lists(built)
    for disease_id in ALL4:
        assert disease_id in diseases and disease_id in clues and disease_id in medicine_clues, disease_id


# ------------------------------------------------------------------ 1. an unlisted HP_ term is out

def test_an_unlisted_hp_term_is_out_of_all_three_lists_and_every_count_follows(site, built):
    diseases, clues, medicine_clues = stored_lists(built)
    page, main = protein_page_ids(site)
    # (a) the protein page's diseases, and its tile, its opening sentence, its .json counts
    assert OUT not in main
    assert tile(page, "diseases") == len(main) == len([d for d in diseases if d != OUT])
    assert f"it is linked to {len(main)} diseases" in page
    protein_json = site.get("/protein/nr3c1.json").json()
    assert protein_json["counts"]["diseases"]["n"] + protein_json["counts"]["wide_groups"]["n"] == len(main)
    assert OUT not in [r["id"] for r in protein_json["tabs"]["diseases"]["rows"]]
    # (b) the protein's New clues, and its tile
    rows = protein_clue_slugs(site)
    assert slug_of(built, OUT) not in rows
    assert len(rows) == len(clues) - 1 == tile(page, "clues")
    assert OUT not in [r["id"] for r in protein_json["tabs"]["new_clues"]["rows"]]
    assert len(protein_json["tabs"]["new_clues"]["rows"]) == len(rows)
    # (c) the medicine page's New clues, its tile and its .json
    shown, _answer = medicine_clue_slugs(site, built)
    assert slug_of(built, OUT) not in shown and len(shown) == len(medicine_clues) - 1
    medicine_html = site.get(f"/medicine/{medicine_slug(built)}").text
    assert tile_of_medicine(medicine_html, "clues") == len(shown)
    medicine_json = site.get(f"/medicine/{medicine_slug(built)}.json").json()
    assert OUT not in [r["id"] for r in medicine_json["tabs"]["new_clues"]["rows"]]
    assert len(medicine_json["tabs"]["new_clues"]["rows"]) == len(shown)


def tile_of_medicine(page, tab):
    m = re.search(rf'id="tab-{tab}".*?<span class="(?:tab-count|num)"[^>]*>([^<]*)</span>', page, re.S)
    assert m, tab
    return int(re.sub(r"[^0-9]", "", m.group(1)) or 0)


# ------------------------------------------------------------------ 2. a listed HP_ term stays

def test_a_listed_hp_term_stays(site, built):
    _page, main = protein_page_ids(site)
    assert LISTED in main
    assert slug_of(built, LISTED) in protein_clue_slugs(site)
    assert slug_of(built, LISTED) in medicine_clue_slugs(site, built)[0]


# ------------------------------------------------------------------ 3. a keep-list term stays

def test_the_keep_list_holds_harpers_34_signed_rows():
    rows = json.loads(symptom_terms.KEEP_FILE.read_text(encoding="utf-8"))
    assert [r["id"] for r in rows] == [
        "HP_0001636", "HP_0006722", "HP_0030409", "HP_0011663", "HP_0011664", "HP_0012817", "HP_0005157",
        "HP_0012818", "HP_0040175", "HP_0006978", "HP_0003269", "HP_0007802", "HP_0040233", "HP_0006625",
        "HP_0008970", "HP_0002032", "HP_0006695", "HP_0002647", "HP_0001718", "HP_0001642", "HP_0004970",
        "HP_0004935", "HP_0004933", "HP_0006702", "HP_0012499", "HP_0006548", "HP_0002575", "HP_0001305",
        "HP_0000510", "HP_0001684", "HP_0011623", "HP_0011682", "HP_0011611", "HP_0012341"]
    assert all(set(r) == {"id", "name", "signed_by", "signed_on"} for r in rows)
    assert all(r["signed_by"] == "Harper" and r["signed_on"] == "2026-12-16" and r["name"] for r in rows)
    assert rows[0]["name"] == "Tetralogy of Fallot"
    assert symptom_terms.kept() == frozenset(r["id"] for r in rows)


def test_a_keep_list_term_stays_even_if_unlisted(site, built):
    lite = sqlite3.connect(built["pages"])
    assert lite.execute("select level from page where id = ?", (KEPT,)).fetchone()[0] == "unlisted"
    lite.close()
    _page, main = protein_page_ids(site)
    assert KEPT in main
    assert slug_of(built, KEPT) in protein_clue_slugs(site)
    shown, answer = medicine_clue_slugs(site, built)
    assert any(r["disease"] == disease_page.display_name(KEPT, "Rheumatoid arthritis") or
               r["disease"] == "Rheumatoid arthritis" for r in answer["rows"])


# ------------------------------------------------------------------ 4. an unsigned keep row keeps nothing

def test_a_keep_row_with_no_signature_keeps_nothing(site, built, unsigned_keep):
    assert KEPT not in symptom_terms.kept()
    assert not symptom_terms.shown(KEPT, "unlisted")
    _page, main = protein_page_ids(site)
    assert KEPT not in main
    assert slug_of(built, KEPT) not in protein_clue_slugs(site)
    _shown, answer = medicine_clue_slugs(site, built)
    assert "Rheumatoid arthritis" not in [r["disease"] for r in answer["rows"]]


def test_a_keep_row_signed_by_with_no_date_keeps_nothing(tmp_path, monkeypatch):
    path = tmp_path / "keep.json"
    path.write_text(json.dumps([{"id": KEPT, "name": "Tetralogy of Fallot", "signed_by": "Harper",
                                 "signed_on": ""}]), encoding="utf-8")
    monkeypatch.setattr(symptom_terms, "KEEP_FILE", path)
    symptom_terms.forget()
    try:
        assert symptom_terms.kept() == frozenset()
    finally:
        symptom_terms.forget()


# ------------------------------------------------------------------ 5. other ids untouched

@pytest.mark.parametrize("disease_id", ["MONDO_0017148", "Orphanet_558", "EFO_0000270", "EFO_0003767"])
@pytest.mark.parametrize("level", ["listed", "unlisted", None])
def test_mondo_orphanet_and_efo_are_never_left_out(disease_id, level):
    assert symptom_terms.shown(disease_id, level)


def test_the_rule_itself():
    assert not symptom_terms.shown("HP_0002099", "unlisted")
    assert not symptom_terms.shown("HP_0002099", None)
    assert symptom_terms.shown("HP_0002099", "listed")
    assert symptom_terms.shown("HP_0001636", "unlisted")  # kept


def test_a_mondo_disease_stays_in_every_list(site, built):
    _page, main = protein_page_ids(site)
    assert MONDO in main
    assert slug_of(built, MONDO) in protein_clue_slugs(site)
    assert slug_of(built, MONDO) in medicine_clue_slugs(site, built)[0]


# ------------------------------------------------------------------ 6. page, .json and MCP agree

def pairs(answer, tab):
    """(id, name) of each row of a tab: what a row is about. The MCP answer may carry fewer fields per row."""
    return [(r["id"], r["name"]) for r in answer["tabs"][tab]["rows"]]


def test_page_json_and_mcp_agree_for_one_protein_and_one_medicine(site, built):
    page, main = protein_page_ids(site)
    protein_json = site.get("/protein/nr3c1.json").json()
    medicine_json = site.get(f"/medicine/{medicine_slug(built)}.json").json()
    protein_mcp, medicine_mcp = call([("moonlight_get_protein", {"symbol": "NR3C1"}),
                                      ("moonlight_get_medicine", {"name": medicine_slug(built), "section": "new_clues"})])
    for answer in (protein_json, protein_mcp):
        assert [r["id"] for r in answer["tabs"]["diseases"]["rows"]] == main
        assert answer["counts"]["diseases"]["n"] + answer["counts"]["wide_groups"]["n"] == tile(page, "diseases")
        assert len(answer["tabs"]["new_clues"]["rows"]) == len(protein_clue_slugs(site)) == tile(page, "clues")
        assert pairs(answer, "new_clues") == pairs(protein_json, "new_clues")
        assert pairs(answer, "diseases") == pairs(protein_json, "diseases")
    shown, _answer = medicine_clue_slugs(site, built)
    medicine_html = site.get(f"/medicine/{medicine_slug(built)}").text
    for answer in (medicine_json, medicine_mcp):
        ids = [r["id"] for r in answer["tabs"]["new_clues"]["rows"]]
        assert OUT not in ids and {LISTED, KEPT, MONDO} <= set(ids)
        assert len(ids) == len(shown) == tile_of_medicine(medicine_html, "clues")
        assert pairs(answer, "new_clues") == pairs(medicine_json, "new_clues")


# ------------------------------------------------------------------ 7. the real build, when it is here

REAL = {name: ROOT / "moonlight" / name for name in ("pages.sqlite", "medicines.sqlite", "proteins.sqlite")}
EGFR = "ENSG00000146648"


@pytest.mark.skipif(not all(p.is_file() for p in REAL.values()), reason="the build files are not here")
def test_egfr_diseases_linked_to_it_on_the_real_build():
    pages = disease_page.Pages.open(REAL["pages.sqlite"])
    proteins = protein_page.Proteins.open(REAL["proteins.sqlite"])
    row = proteins.by_id(EGFR)
    every = [d for d, _rank, _wide in row["diseases"]]
    lite = sqlite3.connect(REAL["pages.sqlite"])
    marks = ",".join("?" * len(every))
    level = {i: lv for i, lv in lite.execute(
        f"select id, level from page where slug is not null and id in ({marks})", every)}
    lite.close()
    # The ticket's 1,020 is the main list ("Diseases linked to it"); the Wide groups box is apart and holds no HP_ term.
    before = [d for d, _rank, wide in row["diseases"] if not wide and d in level]
    left_out = [i for i in before if i.startswith("HP_") and level[i] != "listed"]
    kept = [i for i in left_out if i in symptom_terms.kept()]
    main, wide = protein_page.disease_rows(row, protein_page.diseases_named(pages, every))
    print(f"EGFR main list: {len(before)} before, {len(main)} after; {len(left_out)} unlisted HP_ terms, "
          f"{len(kept)} of them kept ({', '.join(kept)}); Wide groups {len(wide)}")
    assert len(before) == 1020 and len(left_out) == 18
    assert len(main) == 1002 + len(kept)
    assert not any(e["id"].startswith("HP_") for e in wide)


@pytest.mark.skipif(not all(p.is_file() for p in REAL.values()), reason="the build files are not here")
def test_tetralogy_of_fallot_stays_in_every_list_on_the_real_build():
    pages = disease_page.Pages.open(REAL["pages.sqlite"])
    proteins = protein_page.Proteins.open(REAL["proteins.sqlite"])
    medicines = medicine_page.Medicines.open(REAL["medicines.sqlite"])
    pr = sqlite3.connect(REAL["proteins.sqlite"])
    linked = [p for (p,) in pr.execute("select protein_id from protein_disease where disease_id = ?", (KEPT,))]
    clued = [p for (p,) in pr.execute("select protein_id from protein_clue where disease_id = ?", (KEPT,))]
    pr.close()
    me = sqlite3.connect(REAL["medicines.sqlite"])
    medicine_ids = [m for m, clues in me.execute("select id, clues from medicine where page = 'full'")
                    if any(c["disease_id"] == KEPT and c.get("disease_slug") for c in json.loads(clues))]
    me.close()
    assert linked and clued and medicine_ids
    for protein_id in linked:
        row = proteins.by_id(protein_id)
        main, wide = protein_page.disease_rows(row, protein_page.diseases_named(pages, [d for d, _r, _w in row["diseases"]]))
        assert KEPT in [e["id"] for e in main + wide], protein_id
    for protein_id in clued:
        assert KEPT in protein_page.diseases_named(pages, [KEPT]), protein_id
    for medicine_id in medicine_ids:
        assert KEPT in [c["disease_id"] for c in medicines.by_id(medicine_id)["clues"]], medicine_id
    print(f"Tetralogy of Fallot: {len(linked)} protein lists, {len(clued)} protein New clues, "
          f"{len(medicine_ids)} medicine New clues, all kept")
