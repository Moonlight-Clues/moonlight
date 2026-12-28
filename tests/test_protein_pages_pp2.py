"""Ticket PP-2. /protein/<slug>: the protein page, behind PROTEIN_PAGES_ENABLED.

No network. The small site MED3's tests build (tests/med3/helper.py): the 18 proof diseases from
the cut of the 26.09 copy, pages.sqlite by P4's build, medicines.sqlite by MP2/MED3's build, then
proteins.sqlite by PP-1's build. The page is drawn by the app, as a visitor gets it.

The worked example is NR3C1 (in PP-1's report): listed, on 5 of the small site's disease pages,
41 full-page medicines act on it, 4 New clue rows.

The hard rule, from PP-1: a protein page never disagrees with a disease or medicine page. So
every check below compares the protein page with the disease and medicine pages' own rows (read
with disease_page.Pages and medicine_page.Medicines), never with the protein file's own lists.

Kashish's answers (docs/reports/PROTEIN_DATA_PP1.md, section 7): rank for order only, no number printed; one
New clue row per disease with its medicines inside, the first 10 then "Show all {n}"; full-page
medicines only; the medicine pages' wide groups, in their own box; unlisted pages send noindex.
"""

import gzip
import html
import json
import pathlib
import re
import shutil
import sqlite3
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import api, disease_page, fetch, medicine_page, ot_copy, protein_page, protein_shape, r2_style, trials, version  # noqa: E402
FACTS_26_09 = pathlib.Path(__file__).resolve().parent / "fixtures" / "medicine_facts_26_09.json"  # OT2: the facts of the 26.09 proof cut

pytestmark = helper.MARKS

ROOT = helper.ROOT
MP2 = helper.load_script("build_medicines")
PP1 = helper.load_script("build_proteins")
PICK = helper.load_script("pick_protein_shapes")
P4 = helper.load_script("build_pages")
FIXTURES = ROOT / "fixtures" / "pp2"
NR3C1 = "ENSG00000113580"
BMPR2 = "ENSG00000204217"
TODAY = "2026-12-05"


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("pp2")
    links = folder / "clue_links.jsonl"
    cut, pages = helper.build_pages(folder, clue_links=links)
    medicines = folder / "medicines.sqlite"
    MP2.build(pages, cut, medicines, log=lambda line: None, clue_links=links,
              facts=FACTS_26_09, addresses=MP2.DEFAULT_ADDRESSES)
    proteins = folder / "proteins.sqlite"
    PP1.build(pages, medicines, cut, proteins, log=lambda line: None)
    return {"cut": cut, "pages": pages, "medicines": medicines, "proteins": proteins, "folder": folder}


def _client(built, monkeypatch, on=True, medicines_on=True):
    monkeypatch.setenv(ot_copy.FILE_ENV, str(built["cut"]))
    ot_copy.forget()
    monkeypatch.setattr(fetch, "_send", P4.refuse_http)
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
    for setting, wanted in ((protein_shape.SETTING, on), (api.MEDICINE_PAGES_SETTING, medicines_on)):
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
    yield _client(built, monkeypatch, on=False)
    ot_copy.forget()
    api.forget_answers()


# ------------------------------------------------------------------ readers

def strip_inert(page):
    for tag in ("script", "template", "noscript", "style"):
        page = re.sub(rf"(?is)<{tag}\b.*?</{tag}>", " ", page)
    return page


def text_of(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def element(page, element_id, tag=None):
    """The element with this id, whole (nested tags of its own kind counted)."""
    start = re.search(rf'<(\w+)\b[^>]*\bid="{re.escape(element_id)}"', page)
    assert start, element_id
    name = tag or start.group(1)
    depth, pos = 0, start.start()
    for m in re.finditer(rf"<(/?){name}\b[^>]*>", page[pos:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return page[pos:pos + m.end()]
    raise AssertionError(element_id)


def hrefs(fragment, prefix):
    return re.findall(rf'href="{re.escape(prefix)}([^"?#]+)', fragment)


def protein_of(built, protein_id):
    return protein_page.Proteins.open(built["proteins"]).by_id(protein_id)


def disease_pages_holding(built, protein_id):
    """{disease id: (rank, slug, name)} for every disease page with an address whose top-proteins
    box holds this protein: read from pages.sqlite as the disease page reads it."""
    lite = sqlite3.connect(built["pages"])
    found = {}
    for disease_id, slug, name, proteins in lite.execute(
            "select id, slug, name, proteins from page where slug is not null"):
        for rank, p in enumerate(json.loads(proteins), start=1):
            if p["id"] == protein_id:
                found[disease_id] = (rank, slug, name)
    lite.close()
    return found


def full_medicine_pages_on(built, protein_id):
    """{medicine id: medicines.sqlite row} for every full medicine page that names this protein."""
    medicines = medicine_page.Medicines.open(built["medicines"])
    lite = sqlite3.connect(built["medicines"])
    ids = [i for (i,) in lite.execute("select id from medicine where page = 'full'")]
    lite.close()
    out = {}
    for medicine_id in ids:
        row = medicines.by_id(medicine_id)
        if any(p.get("id") == protein_id for p in row["proteins"]):
            out[medicine_id] = row
    return out


# ------------------------------------------------------------------ the switch

def test_off_every_protein_address_is_a_plain_404(site_off):
    for path in ("/protein/nr3c1", f"/protein/{NR3C1}", "/protein/NR3C1", "/protein/bmpr2",
                 f"/api/protein-clues?id={NR3C1}"):
        answer = site_off.get(path)
        assert answer.status_code == 404, path
        assert answer.json() == {"detail": "Not Found"}, path


def test_off_a_disease_page_and_a_medicine_page_do_not_change(site_off, site, built):
    # The switch touches nothing but /protein/ and /api/protein-clues.
    assert site_off.get("/disease/cushing-syndrome").text == site.get("/disease/cushing-syndrome").text
    slug = next(iter(full_medicine_pages_on(built, NR3C1).values()))["slug"]
    assert site_off.get(f"/medicine/{slug}").text == site.get(f"/medicine/{slug}").text


# ------------------------------------------------------------------ the worked example

def test_nr3c1_the_head_of_the_page(site, built):
    answer = site.get("/protein/nr3c1")
    assert answer.status_code == 200
    page = answer.text
    row = protein_of(built, NR3C1)
    assert row["level"] == "listed"
    assert "x-robots-tag" not in answer.headers
    assert '<meta name="robots" content="index">' in page
    assert f"<title>{protein_page.W135.format(symbol='NR3C1')} | Moonlight</title>" in page
    assert '<link rel="canonical" href="https://moonlightclues.com/protein/nr3c1">' in page
    assert text_of(element(page, "protein-title")) == "NR3C1"
    assert text_of(element(page, "kind")) == protein_page.W83
    assert text_of(element(page, "breadcrumb")) == "Moonlight › Proteins › NR3C1"
    assert text_of(element(page, "full-name")) == f"{protein_page.W84} {row['name']}"
    assert row["name"] == "nuclear receptor subfamily 3 group C member 1"
    # UniProt's sentence exactly as the build stored it (protein.py's cleaning), and its live credit
    assert row["sentence"]
    assert text_of(element(page, "uniprot")) == f"{protein_page.W91} {row['sentence']}"
    assert protein_page.UNIPROT_CREDIT in page
    assert "For learning and research exploration, not medical advice." in page
    how = text_of(element(page, "how-we-know"))
    day = disease_page.short_day(disease_page.Pages.open(built["pages"]).record["copy_built"])
    # Ticket FIXP (V15, MAIN): the protein page's last sentence is L23 ("Each fact names its source.").
    assert day and how == f"How we know: from the Open Targets Platform 26.09, read {day}. Each fact names its source."


def test_print_and_new_search_sit_under_the_title(site):
    page = site.get("/protein/nr3c1").text
    title, actions = page.index('id="protein-title"'), page.index('id="page-actions"')
    # R2-PROTEIN: the tiles follow the row; UniProt's words moved to "About {symbol}", below the tabs.
    assert title < actions < page.index('id="tabs"') < page.index('id="medicines"') < page.index('id="uniprot"')
    block = element(page, "page-actions")
    assert f'id="print-page" hidden>{protein_page.PRINT}</button>' in block  # shown by the script
    assert f'<a class="ghost-btn new-search" href="/">{protein_page.NEW_SEARCH}</a>' in block
    assert page.count('class="ghost-btn new-search"') == 1  # R2-STYLE (MAIN 14): once, under the summary; no foot row


def test_every_medicine_is_a_full_medicine_page_that_names_this_protein_and_back(site, built):
    page = site.get("/protein/nr3c1").text
    section = element(page, "medicines")
    on_page = re.findall(r'<li class="mrow" data-medicine="([^"]+)"', section)
    expected = full_medicine_pages_on(built, NR3C1)
    indexable = medicine_page.Medicines.open(built["medicines"]).indexable_links()
    assert len(expected) == 41
    assert sorted(on_page) == sorted(expected)
    # A to Z by name, the first 10 shown, the rest behind "Show {k} more" (R2-STYLE, MAIN 14: was 20 and "Show more")
    names = [expected[i]["name"] for i in on_page]
    assert names == sorted(names, key=str.casefold)
    assert len(re.findall(r'class="mrow"', element(section, "medicine-rows", "ul"))) == 10
    assert '<summary class="r2-more-btn">Show 10 more' in element(section, "medicines-rest", "details")
    badges = disease_page.live_parts()
    for medicine_id, row in expected.items():
        item = re.search(rf'<li class="mrow" data-medicine="{medicine_id}">.*?</li>', section, re.S).group(0)
        if medicine_id in indexable:
            assert hrefs(item, "/medicine/")[0] == row["slug"]
        else:
            assert 'href="/medicine/' not in item
            assert f'<span class="plain">{medicine_page.CAPSULE_GLYPH}' in item or 'class="plain"' in item
        direction = next(p["direction"] for p in row["proteins"] if p["id"] == NR3C1)
        assert badges.get("direction-" + str(direction), badges["direction-unknown"]) in item
        # the medicine page itself names NR3C1 among its proteins
        medicine = site.get(f"/medicine/{row['slug']}").text
        # PP-3: the name is a link to this page, when the protein has one
        assert re.search(r'<b>(<a href="/protein/nr3c1">)?NR3C1(</a>)?</b>', element(medicine, "proteins"))


def test_each_medicine_s_approved_diseases_are_its_medicine_page_s_own(site, built):
    page = site.get("/protein/nr3c1").text
    section = element(page, "medicines")
    for medicine_id, row in full_medicine_pages_on(built, NR3C1).items():
        item = re.search(rf'<li class="mrow" data-medicine="{medicine_id}">.*?</li>', section, re.S).group(0)
        main, wide = medicine_page.split_approved(row["diseases"], row["extra"].get("wide_groups"))
        # Ticket PMFIX1 (PF5): the line is a div, so its "Show more" stays inside it (a <p> cannot hold a <details>).
        # Ticket R2-PROTEIN: the names are plain text, no links, and there is no line for an empty list (L8).
        approved = re.search(r'<div class="mfor" data-part="approved">.*?</div>', item, re.S)
        assert (approved is not None) == bool(main)
        wider = re.search(r'<div class="mfor" data-part="wider">.*?</div>', item, re.S)
        assert (wider is not None) == bool(wide)
        for line, entries in ((approved, main), (wider, wide)):
            if line:
                assert hrefs(line.group(0), "/disease/") == []
                shown = text_of(line.group(0))
                at = 0
                for e in entries:
                    name = disease_page.display_name(e["disease_id"], e["disease_name"])
                    at = shown.index(name, at)  # every name, in the medicine page's order
        # the same diseases the medicine page's Approved tab shows
        medicine = site.get(f"/medicine/{row['slug']}").text
        assert hrefs(element(medicine, "approved-cards"), "/disease/")[:len(main)] == [e["disease_slug"] for e in main][:20]


def test_diseases_are_exactly_the_pages_whose_top_proteins_hold_it_ordered_by_rank(site, built):
    page = site.get("/protein/nr3c1").text
    section = element(page, "diseases")
    expected = disease_pages_holding(built, NR3C1)
    assert len(expected) == 5
    shown = hrefs(section, "/disease/")
    order = sorted(expected.values(), key=lambda e: (e[0], e[2].casefold()))
    assert shown == [slug for _rank, slug, _name in order]
    for slug in shown:  # and each disease page shows NR3C1 in its protein section
        assert site.get(f"/disease/{slug}").status_code == 200


def test_no_rank_points_or_count_is_printed(site, built):
    page = site.get("/protein/nr3c1").text
    visible = strip_inert(page)
    # PRT3c: "Showing k of n." is in the disease list for paper only (the element is hidden).
    # The screen still shows no count. Take that line out, then the old check holds.
    screen = re.sub(r'(?is)<p class="showing-print"[^>]*>.*?</p>', " ", visible)
    for words in ("points", "rank", "Showing", "Show all", "score"):
        assert words not in text_of(element(screen, "found")), words
    # PRT3d (ticket MAIN 9): NR3C1's 5 linked diseases all print, so there is no "Showing 5 of 5." line at all.
    assert 'class="showing-print"' not in element(page, "diseases")
    # with every name taken out, the lists hold no number at all (the print-only line is already out)
    for section_id in ("medicines", "diseases"):
        part = element(screen, section_id)
        part = re.sub(r"(?s)<a\b[^>]*>.*?</a>", " ", part)
        part = re.sub(r'(?s)<p class="forms"[^>]*>.*?</p>', " ", part)
        # R2-STYLE (MAIN 14): the shared "Show {k} more" step says how many rows it adds; that is its one number.
        part = re.sub(r'(?s)<summary class="r2-more-btn">Show \d+ more</summary>', " ", part)
        words = text_of(part).replace("NR3C1", "")
        assert not re.search(r"\d", words), (section_id, words)


def test_the_server_writes_no_new_clue(site, built):
    page = site.get("/protein/nr3c1").text
    # R2-PROTEIN: the New clues tab (hidden until its tile is tapped) is empty on the server.
    box = element(page, "clues", "section")
    assert "data-nosnippet" in box.split(">", 1)[0]
    assert ' hidden' in box.split(">", 1)[0]  # NR3C1 opens on Medicines
    assert text_of(strip_inert(element(box, "clue-panel"))) == ""
    assert disease_page.W206 in element(box, "clue-panel")  # scripts off
    visible = strip_inert(page)
    assert medicine_page.W161 not in visible
    assert not re.search(r'/disease/[^"]*\?tab=clues', visible)


# ------------------------------------------------------------------ New clue rows

def test_clue_rows_are_the_medicine_pages_clue_rows_through_this_protein(site, built):
    answer = site.get(f"/api/protein-clues?id={NR3C1}").json()
    rows = answer["rows"]
    assert len(rows) == 4
    assert [r["disease"] for r in rows] == sorted((r["disease"] for r in rows), key=str.casefold)
    indexable = medicine_page.Medicines.open(built["medicines"]).indexable_links()
    got = {(r["slug"], m["slug"]) for r in rows for m in r["medicines"]}
    expected = set()
    for row in full_medicine_pages_on(built, NR3C1).values():
        med_slug = row["slug"] if row["id"] in indexable else None
        for clue in medicine_page.clues_answer(row)["rows"]:
            if any(p["symbol"] == "NR3C1" for p in clue["proteins"]):
                expected.add((clue["slug"], med_slug))
    assert got == expected
    for r in rows:  # no points, only the words a medicine page's row has
        assert set(r) == {"disease", "slug", "medicines"}
        for m in r["medicines"]:
            assert set(m) == {"name", "slug", "direction"}
            assert m["direction"] in ("up", "down", "mixed", "unknown")
    assert answer["ending"]


def test_clue_api_for_an_unknown_id_is_404(site):
    assert site.get("/api/protein-clues?id=ENSG99999999999").status_code == 404
    assert site.get("/api/protein-clues?id=nr3c1").status_code == 404


def test_the_page_s_script_shows_the_first_10_then_show_10_more(site):  # R2-STYLE: was "Show all {n}"
    page = site.get("/protein/nr3c1").text
    blob = json.loads(re.search(r"var W=(\{.*?\});\n", page).group(1))
    assert blob["cap"] == 10
    assert blob["showMore"] == r2_style.SHOW_K_MORE == "Show {k} more" and blob["step"] == 10
    assert blob["id"] == NR3C1


# ------------------------------------------------------------------ levels and addresses

def test_an_unlisted_page_sends_noindex(site, built):
    assert protein_of(built, BMPR2)["level"] == "unlisted"
    answer = site.get("/protein/bmpr2")
    assert answer.status_code == 200
    assert answer.headers["x-robots-tag"] == "noindex"
    assert '<meta name="robots" content="noindex">' in answer.text
    assert "<title>BMPR2 | Moonlight</title>" in answer.text
    assert '<meta name="description"' not in answer.text  # SEO2: unlisted pages get no new sentence
    assert 'id="protein-lede"' not in answer.text and "is a human protein" not in answer.text
    assert '<meta property="og:url" content="https://moonlightclues.com/protein/bmpr2">' in answer.text
    assert '<meta property="og:type" content="website">' in answer.text
    assert '<meta property="og:site_name" content="Moonlight">' in answer.text
    assert len(re.findall(r'class="mrow"', answer.text)) == 2  # medicines with a page, none listed


def test_a_protein_no_medicine_acts_on_says_so(site):
    page = site.get("/protein/sox17").text
    assert text_of(element(page, "no-medicines")) == protein_page.P2.format(symbol="SOX17")


def test_a_listed_page_describes_itself_from_its_own_counts(site, built):
    """Ticket SEO2. The description and the opening sentence use the rows this page lists."""
    page = site.get("/protein/nr3c1").text
    row = protein_of(built, NR3C1)
    pages = disease_page.Pages.open(built["pages"])
    medicines = medicine_page.Medicines.open(built["medicines"])
    entries = protein_page.medicine_entries(row, medicines)
    named = protein_page.diseases_named(pages, [d for d, _rank, _wide in row["diseases"]])
    main, wide = protein_page.disease_rows(row, named)
    diseases, meds = len(main) + len(wide), len(entries)
    release = pages.record["release"]
    description = protein_page.description_of(row, diseases, meds)
    lede = protein_page.lede_of(row, diseases, meds, release)
    assert description and row["name"] in description and row["symbol"] in description
    found = re.search(r'<meta name="description" content="([^"]*)">', page)
    assert found and html.unescape(found.group(1)) == description
    assert text_of(element(page, "protein-lede")) == lede
    assert row["name"] not in lede
    assert page.index('id="protein-title"') < page.index('id="full-name"') < page.index('id="protein-lede"')
    assert "#protein-lede{margin:10px 0 0}" in page
    assert ".uniprot{font-size:15px;line-height:1.55;margin:10px 0 0}" in page
    assert '<meta property="og:url" content="https://moonlightclues.com/protein/nr3c1">' in page
    assert '<meta property="og:type" content="website">' in page
    assert '<meta property="og:site_name" content="Moonlight">' in page
    assert "og:image" not in page


def test_an_id_or_other_capitals_go_to_the_page_for_good(site):
    for path in (f"/protein/{NR3C1}", f"/protein/{NR3C1.lower()}", "/protein/NR3C1", "/protein/Nr3c1"):
        answer = site.get(path)
        assert answer.status_code == 301, path
        assert answer.headers["location"] == "/protein/nr3c1"


def test_an_unknown_address_is_not_found(site):
    for path in ("/protein/not-a-protein", "/protein/ENSG99999999999", "/protein/%3Cb%3E"):
        answer = site.get(path)
        assert answer.status_code == 404, path
        assert answer.headers["x-robots-tag"] == "noindex"
        assert protein_page.P8 in answer.text
    assert site.get("/protein/").status_code == 404  # no index page yet (PP-3)


def test_a_symbol_two_proteins_share_lists_both(built, monkeypatch, tmp_path):
    path = tmp_path / "proteins.sqlite"
    lite = sqlite3.connect(path)
    lite.executescript(PP1.SCHEMA)
    lite.executemany("insert into protein values (?,?,?,?,?,?)", [
        ("ENSG00000002586", "cd99-ensg00000002586", "CD99", "CD99 molecule (Xg blood group)", None, "unlisted"),
        ("ENSG00000292348", "cd99-ensg00000292348", "CD99", "CD99 molecule", None, "unlisted")])
    lite.execute("insert into build values ('release', '26.09')")
    lite.commit()
    lite.close()
    client = _client(built, monkeypatch)
    monkeypatch.setattr(api, "_proteins", protein_page.Proteins.open(path))
    answer = client.get("/protein/cd99")
    assert answer.status_code == 200
    assert answer.headers["x-robots-tag"] == "noindex"
    assert hrefs(answer.text, "/protein/") == ["cd99-ensg00000002586", "cd99-ensg00000292348"]
    assert client.get("/protein/cd99-ensg00000002586").status_code == 200


def test_with_medicine_pages_off_the_medicines_are_named_without_links(built, monkeypatch):
    client = _client(built, monkeypatch, medicines_on=False)
    page = client.get("/protein/nr3c1").text
    section = element(page, "medicines")
    assert 'href="/medicine/' not in page
    assert len(re.findall(r'class="mrow"', section)) == 41
    rows = client.get(f"/api/protein-clues?id={NR3C1}").json()["rows"]
    assert all(m["slug"] is None for r in rows for m in r["medicines"])


def test_wide_groups_are_in_their_own_box(built):
    # The small site has no wide group on a protein; one is made so on a copy of NR3C1's row.
    row = protein_of(built, NR3C1)
    first = sorted(row["diseases"], key=lambda d: d[1])[0][0]
    row["diseases"] = [(d, rank, d == first) for d, rank, _wide in row["diseases"]]
    pages = disease_page.Pages.open(built["pages"])
    medicines = medicine_page.Medicines.open(built["medicines"])
    page = protein_page.render(row, {"release": "26.09"}, medicines=medicines, pages=pages,
                               medicine_links=medicines.indexable_links())
    slug = pages.slug_of(first)
    assert slug not in hrefs(element(page, "disease-rows", "ul"), "/disease/")
    box = element(page, "wide-box", "details")
    assert hrefs(box, "/disease/") == [slug]
    assert protein_page.P4 in box and ' open' not in box.split(">", 1)[0]


# ------------------------------------------------------------------ the shape (PV-1)

def _coil_file(folder, acc, n=40):
    import math
    lines = ["residue,x,y,z,plddt"] + [f"{i + 1},{10 * math.cos(i / 3):.3f},{10 * math.sin(i / 3):.3f},{i * 1.5:.3f},90.0"
                                        for i in range(n)]
    (folder / f"{acc}.csv.gz").write_bytes(gzip.compress(("\n".join(lines) + "\n").encode("ascii")))


def test_the_shape_sits_under_the_title_when_the_protein_has_a_file(built, monkeypatch, tmp_path):
    shapes = tmp_path / "shapes"
    shapes.mkdir()
    _coil_file(shapes, "P04150")
    ids = tmp_path / "ids.json"
    ids.write_text(json.dumps({"ids": {NR3C1: "P04150"}}))
    client = _client(built, monkeypatch)
    monkeypatch.setenv("MOONLIGHT_SHAPES_DIR", str(shapes))
    monkeypatch.setenv(protein_page.SHAPE_IDS_ENV, str(ids))
    page = client.get("/protein/nr3c1").text
    assert page.count('<figure class="ps"') == 1
    assert page.index('id="page-actions"') < page.index('<figure class="ps"') < page.index('id="uniprot"')
    assert protein_shape.WORDS["caption"]["text"].format(symbol="NR3C1") in page
    assert protein_shape.WORDS["credit"]["text"] in page
    assert protein_shape.JS in page and protein_shape.CSS in page
    # another protein, with no file: no figure, no gap, no shape code
    other = client.get("/protein/bmpr2").text
    assert "<figure" not in other and protein_shape.JS not in other and ".ps-pic" not in other


def test_shipped_shape_files_are_exactly_the_pinned_ones():
    pinned = json.loads((ROOT / "moonlight" / "protein_shape_ids.json").read_text())
    ids = pinned["ids"]
    files = sorted(p.name for p in (ROOT / "moonlight" / "protein_shapes").glob("*.csv.gz"))
    # Ticket SCI3f: git keeps the 968 committed files. The other pinned accessions arrive at image build.
    assert len(files) == 968
    assert set(files) <= {f"{acc}.csv.gz" for acc in ids.values()}
    # Two genes may make one protein (SMN1 and SMN2, HBA1 and HBA2, the X and Y copies of IL3RA):
    # Open Targets then gives both the same Swiss-Prot accession, and they share the file.
    shared = {acc for acc in ids.values() if list(ids.values()).count(acc) > 1}
    # Ticket SCI3f: science proteins that share one Swiss-Prot accession share the file.
    assert shared == {"O15266", "P0DN86", "P26951", "P51809", "P62805", "P62807", "P69905",
                      "P84243", "Q02325", "Q16637", "Q92843", "Q9BQ83", "Q9H3K6"}
    addresses = json.loads((ROOT / "moonlight" / "protein_addresses.json").read_text())["slugs"]
    assert set(ids) <= set(addresses)
    assert pinned["release"] == json.loads((ROOT / "moonlight" / "ot_pin.json").read_text())["release"]
    credit = (ROOT / "moonlight" / "protein_shapes" / "CREDIT.txt").read_text()
    assert f"This folder holds {len(files):,} files" in credit
    assert "CC-BY-4.0" in credit and "DeepMind" in credit
    for name in files:  # every file is NB-1's format and loads
        assert protein_shape.load(name[:-len(".csv.gz")]) is not None, name


# ------------------------------------------------------------------ choosing the files

def _fixture_post(body):
    if "meta" in body["query"]:
        return json.loads((FIXTURES / "meta_release.json").read_text())
    data = json.loads((FIXTURES / "targets_protein_ids.json").read_text())
    wanted = set(body["variables"]["ids"])
    data["data"]["targets"] = [t for t in data["data"]["targets"] if t["id"] in wanted]
    return data


def test_swissprot_accessions_come_from_open_targets_protein_ids(monkeypatch):
    monkeypatch.setattr(PICK, "_post", _fixture_post)
    found = PICK.swissprot_of(["ENSG00000146648", "ENSG00000204217"])
    assert found == {"ENSG00000146648": ["P00533"], "ENSG00000204217": ["Q13873"]}
    assert PICK.release() == "26.09"


def test_swissprot_accessions_read_26_12_s_paged_answer(monkeypatch):
    """Ticket OT2. On 26.12, targets(ensemblIds:) answers a page: {count, rows}. The saved live
    answer for the same two proteins gives the same accessions."""
    asked = []

    def post(body):
        asked.append(body)
        return json.loads((FIXTURES / "targets_protein_ids_26_12.json").read_text())
    monkeypatch.setattr(PICK, "_post", post)
    found = PICK.swissprot_of(["ENSG00000146648", "ENSG00000204217"])
    assert found == {"ENSG00000146648": ["P00533"], "ENSG00000204217": ["Q13873"]}
    assert "rows" in asked[0]["query"] and "page" in asked[0]["query"]
    assert asked[0]["variables"]["size"] >= len(asked[0]["variables"]["ids"])


def test_pick_keeps_one_file_and_never_guesses_between_two():
    accessions = {"A": ["P00533"], "B": ["Q13873", "P30613"], "C": ["P30613"], "D": []}
    result = PICK.pick(["A", "B", "C", "D", "E"], accessions, {"P00533", "Q13873", "P30613"})
    assert result["ids"] == {"A": "P00533", "C": "P30613"}
    assert result["more_than_one"] == {"B": ["Q13873", "P30613"]}
    assert result["no_file"] == ["D", "E"]


def test_a_different_open_targets_release_stops_the_pick(monkeypatch, tmp_path):
    def later(body):
        return {"data": {"meta": {"dataVersion": {"year": "27", "month": "03"}}}}  # OT2: the pin is 26.12 now
    monkeypatch.setattr(PICK, "_post", later)
    with pytest.raises(PICK.PickError):
        PICK.main(["--proteins", str(tmp_path / "x.sqlite"), "--source", str(tmp_path)])


def test_write_copies_the_kept_files_removes_others_and_makes_the_credit_count_true(tmp_path):
    source, out = tmp_path / "source", tmp_path / "out"
    source.mkdir()
    out.mkdir()
    for acc in ("P00533", "Q13873"):
        _coil_file(source, acc)
    (source / "CREDIT.txt").write_text("Head.\n\nThis folder holds 1,489 files named {UniProt accession}.csv.gz, "
                                       "one per human protein.\nTail.\n")
    _coil_file(out, "P30613")  # left from an earlier pick
    ids = tmp_path / "ids.json"
    PICK.write({"ids": {"ENSG00000146648": "P00533"}}, source, out, ids, "26.09")
    assert sorted(p.name for p in out.iterdir()) == ["CREDIT.txt", "P00533.csv.gz"]
    assert (out / "P00533.csv.gz").read_bytes() == (source / "P00533.csv.gz").read_bytes()
    credit = (out / "CREDIT.txt").read_text()
    assert "This folder holds 1 files named" in credit and credit.startswith("Head.") and credit.endswith("Tail.\n")
    assert json.loads(ids.read_text())["ids"] == {"ENSG00000146648": "P00533"}


def test_the_pinned_shape_ids_agree_with_nb14_s_accession_file():
    # NB-14 (5 Dec): 1,005 listed proteins and their UniProt accessions (UniProt 2026_04), saved as
    # given. Every protein with a shape here has NB-14's accession; the ones without are its 18 with
    # no AlphaFold model (IFNA1's accession is P0DY56 in UniProt 2026_04, P01562 in Open Targets 26.09).
    import hashlib
    raw = (FIXTURES / "nb14_accessions.csv").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == "1a457570b6b665f73393cf7d2f1452fa4473cce687c56dd1b589290df10495d3"
    rows = dict(line.split(",") for line in raw.decode().splitlines()[1:])
    assert len(rows) == 1005
    ids = json.loads((ROOT / "moonlight" / "protein_shape_ids.json").read_text())["ids"]
    # Ticket OT2: re-picked from Open Targets 26.12 (998 listed proteins). Every pick NB-14 lists has
    # NB-14's accession; the 20 others are proteins 26.12 newly lists, which NB-14's file does not hold.
    listed_by_nb14 = {protein_id: acc for protein_id, acc in ids.items() if protein_id in rows}
    assert all(rows[protein_id] == acc for protein_id, acc in listed_by_nb14.items())
    # Ticket SHAPEPIN1 (MAIN 14) adds TP53, not in NB-14's file.
    # Ticket SCI3f adds every science accession whose canonical model covers the whole sequence.
    assert len(ids) == 11986 and len(listed_by_nb14) == 982
