"""Ticket MED3. The medicine pages, built and shipped switched off.

The spec is MP1 (the medicine page, detailed design) with K1 to K7 all A.

No network. The site is built here from the cut of the 26.09 copy P4's proof
uses (18 diseases): pages.sqlite by P4's own build (with its New clue link
rows written to their own file), then medicines.sqlite by
scripts/build_medicines.py, with the real moonlight/medicine_facts.json and
the real pinned addresses (moonlight/medicine_addresses.json).

The hard rule: a medicine page and every disease page it names agree, card by
card, both ways. Both sides are read from the HTML the server sends, never
from the build's own rows.
"""

import json
import os
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
import chrome  # noqa: E402  (ticket CHROME1: the pins hash each page with its header and footer taken out)
import chg2_restore  # ticket CHG2: All changes opens the page, undone first (tests/chg2_restore.py)
import da2_restore  # ticket DA2: layout CSS/HTML, undone first (tests/da2_restore.py)
import corr3_restore  # ticket CORR3: the newest change, undone first
import title1_restore  # ticket TITLE1: the newest change, undone first
import corr2a_restore  # ticket CORR2a: put back the old Source record links
import title3_restore  # ticket TITLE3/TITLE4: the newest change, undone first (tests/title3_restore.py)
import first1_restore  # noqa: E402  (ticket FIRST1: tests/first1_restore.py)
import ui3_restore  # ticket UI3: the newest change, undone first (tests/ui3_restore.py)
import seo4_restore  # ticket SEO4: undo newest first
import handnote1_restore  # ticket HANDNOTE1: the newest change, undone first (tests/handnote1_restore.py)
import datetime
import html as html_lib
import pathlib
import re
import sqlite3
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import api, disease_index, disease_page, fetch, medicine_page, ot_copy, trials, version  # noqa: E402
FACTS_26_09 = pathlib.Path(__file__).resolve().parent / "fixtures" / "medicine_facts_26_09.json"  # OT2: the facts of the 26.09 proof cut

pytestmark = helper.MARKS

ROOT = helper.ROOT
P4 = helper.P4
MP2 = helper.load_script("build_medicines")
TODAY = datetime.date(2026, 12, 3)
ON = "MEDICINE_PAGES_ENABLED"

SAFETY = ("For learning and research exploration, not medical advice. Never start, stop or change any "
          "medicine without a doctor.")
DOCTOR = "Talk to your doctor before changing any medicine."
W131 = "Moonlight has no page for this medicine."
W132 = "Moonlight shows medicines that are approved for at least one disease."
BOXED = "The US label carries a boxed warning, its strongest safety warning."
WITHDRAWAL = ("The database records a withdrawal of this medicine in at least one country or region. "
    "That does not mean it is withdrawn everywhere.")
SILDENAFIL, PAH = "CHEMBL192", "MONDO_0015924"


# ------------------------------------------------------------------ the site

@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("med3")
    links = folder / "clue_links.jsonl"
    cut, pages = helper.build_pages(folder, clue_links=links)
    out = folder / "medicines.sqlite"
    MP2.build(pages, cut, out, log=lambda line: None, clue_links=links,
              facts=FACTS_26_09, addresses=MP2.DEFAULT_ADDRESSES)
    return {"cut": cut, "pages": pages, "medicines": out, "links": links}


def _client(built, monkeypatch, on=True):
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
    if on:
        monkeypatch.setenv(ON, "1")
    else:
        monkeypatch.delenv(ON, raising=False)
    return TestClient(api.app, follow_redirects=False)


@pytest.fixture
def site(built, monkeypatch):
    yield _client(built, monkeypatch, on=True)
    ot_copy.forget()
    api.forget_answers()


@pytest.fixture
def site_off(built, monkeypatch):
    yield _client(built, monkeypatch, on=False)
    ot_copy.forget()
    api.forget_answers()


def strip_inert(page):
    for tag in ("script", "template", "noscript", "style"):
        page = re.sub(rf"(?is)<{tag}\b.*?</{tag}>", " ", page)
    return page


def text_of(fragment):
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"(?s)<[^>]+>", " ", fragment))).strip()


def element(page, element_id):
    start = re.search(rf'<(\w+)\b[^>]*\bid="{re.escape(element_id)}"', page)
    assert start, element_id
    tag, depth, at = start.group(1), 0, start.start()
    for found in re.finditer(rf"(?i)<(/?){tag}\b[^>]*>", page[at:]):
        depth += -1 if found.group(1) else 1
        if depth == 0:
            return page[at:at + found.end()]
    raise AssertionError("unclosed " + element_id)


def opening_tag(page, element_id):
    return re.search(rf'<\w+\b[^>]*\bid="{re.escape(element_id)}"[^>]*>', page).group(0)


def cards_in(fragment):
    return re.findall(r'(?s)<article class="card".*?</article>', fragment)


def slots_of(card):
    """What a card says besides its name: every grey line, the red words, the
    source link and the record count, by slot."""
    found = {}
    for slot in ("proof-note", "limit-note", "withdrawal-note", "wider-label-note", "ctgov-note"):
        hit = re.search(rf'(?s)<p class="proof-note" data-slot="{slot}">(.*?)</p>', card)
        if hit:
            found[slot] = text_of(hit.group(1))
    hit = re.search(r'(?s)<span data-part="warning-words">(.*?)</span>', card)
    if hit:
        found["warning"] = text_of(hit.group(1))
    hit = re.search(r'<a class="source-link" data-slot="source" href="([^"]+)">Source record</a>', card)
    if hit:
        found["source"] = html_lib.unescape(hit.group(1))
    hit = re.search(r'(?s)<span class="reports" data-slot="reports">(.*?)</span>', card)
    if hit:
        found["reports"] = text_of(hit.group(1))
    return found


def medicine_rows(built):
    lite = sqlite3.connect(built["medicines"])
    lite.row_factory = sqlite3.Row
    rows = [dict(r) for r in lite.execute("select * from medicine")]
    lite.close()
    return rows


def page_slugs(built, kind=None):
    return {r["id"]: r["slug"] for r in medicine_rows(built) if r["page"] and (kind is None or r["page"] == kind)}


def disease_pages(built):
    lite = sqlite3.connect(built["pages"])
    found = {i: s for i, s in lite.execute("select id, slug from page")}
    lite.close()
    return found


def approved_on_medicine_page(page):
    """disease slug -> the card's slots, for the main list and the wider-group box."""
    found = {}
    panel = element(page, "panel-approved")
    if 'id="no-regulator-box"' in panel:  # EMP1 (MAIN 8, 5 Dec): that box is checked in its own test file
        panel = panel.replace(element(page, "no-regulator-box"), "")
    for card in cards_in(panel):
        found_link = re.search(r'<h3 data-slot="disease-name">.*?<a href="/disease/([^"?#]+)">', card, re.S)
        if not found_link:  # ticket LINK1: a noindex disease is named, and not linked
            continue
        slug = found_link.group(1)
        assert slug not in found
        found[slug] = slots_of(card)
    return found


def trials_on_medicine_page(page):
    panel = element(page, "panel-trials")
    return re.findall(r'<li class="trow"[^>]*>\s*<a href="/disease/([^"?#]+)">', panel)


def approved_on_disease_page(page):
    """medicine slug (or None for a name with no link) -> slots, main Approved list only."""
    main = element(page, "approved-cards")
    found = []
    for card in cards_in(main):
        link = re.search(r'<h3 data-slot="medicine-name"[^>]*><a href="/medicine/([^"]+)">', card)
        found.append((link.group(1) if link else None, slots_of(card)))
    return found


def trials_on_disease_page(page):
    found = []
    for box in ("studied-cards", "more-trials-cards", "new-trials-cards"):
        for card in cards_in(element(page, box)):
            link = re.search(r'<h3 data-slot="medicine-name"[^>]*><a href="/medicine/([^"]+)">', card)
            found.append(link.group(1) if link else None)
    return found


# ------------------------------------- 1. the hard rule, card by card, both ways

def test_every_card_on_a_medicine_page_is_the_same_card_on_its_disease_page(site, built):
    diseases = {}
    medicines = medicine_page.Medicines.open(built["medicines"])
    checked_cards = checked_rows = 0
    for medicine_id, slug in sorted(page_slugs(built, "full").items()):
        page = site.get(f"/medicine/{slug}").text
        indexable = medicine_page.is_listed(medicines.by_slug(slug))
        for disease_slug, slots in approved_on_medicine_page(page).items():
            if disease_slug not in diseases:
                diseases[disease_slug] = site.get(f"/disease/{disease_slug}").text
            there = [s for m, s in approved_on_disease_page(diseases[disease_slug]) if m == slug]
            # A noindex medicine page is not linked from the disease page (ticket LINK1).
            assert there == ([slots] if indexable else []), (slug, disease_slug)
            checked_cards += 1
        for disease_slug in trials_on_medicine_page(page):
            key = disease_slug + "?tab=trials"
            if key not in diseases:
                diseases[key] = site.get(f"/disease/{key}").text
            back = trials_on_disease_page(diseases[key])
            assert (back.count(slug) == 1) if indexable else (slug not in back), (slug, disease_slug)
            checked_rows += 1
    assert checked_cards > 150 and checked_rows > 300


def test_every_card_on_a_disease_page_is_on_its_medicines_page(site, built):
    medicines = {}
    opened = medicine_page.Medicines.open(built["medicines"])
    pages = disease_page.Pages.open(built["pages"])

    def medicine(slug):
        if slug not in medicines:
            page = site.get(f"/medicine/{slug}").text
            medicines[slug] = (approved_on_medicine_page(page), trials_on_medicine_page(page))
        return medicines[slug]

    checked_cards = checked_rows = 0
    for _disease_id, disease_slug in sorted(disease_pages(built).items()):
        page = site.get(f"/disease/{disease_slug}").text
        disease_off = disease_page.serves_noindex(pages.by_slug(disease_slug) or {})
        approved_here = set()
        for medicine_slug, slots in approved_on_disease_page(page):
            if medicine_slug is None:
                continue  # no page, or a noindex page (ticket LINK1)
            assert medicine_page.is_listed(opened.by_slug(medicine_slug))
            got = medicine(medicine_slug)[0].get(disease_slug)
            assert got is None if disease_off else got == slots, (disease_slug, medicine_slug)
            approved_here.add(medicine_slug)
            checked_cards += 1
        for medicine_slug in trials_on_disease_page(site.get(f"/disease/{disease_slug}?tab=trials").text):
            if medicine_slug is None or medicine_slug in approved_here:
                continue  # approved for nothing (no page), or already counted under Approved here
            assert medicine_page.is_listed(opened.by_slug(medicine_slug))
            got = medicine(medicine_slug)[1].count(disease_slug)
            assert got == (0 if disease_off else 1), (disease_slug, medicine_slug)
            checked_rows += 1
    assert checked_cards > 150 and checked_rows > 300


def test_a_name_with_no_link_on_a_disease_page_has_no_indexable_medicine_page(site, built):
    """A plain name has no page, or a page the site marks noindex (ticket LINK1). An indexable page is linked."""
    medicines = medicine_page.Medicines.open(built["medicines"])
    indexable = set()
    not_indexable = set()
    for r in medicine_rows(built):
        if not r["page"]:
            not_indexable.add(r["name"])
            continue
        row = medicines.by_slug(r["slug"])
        if row and medicine_page.is_listed(row):
            indexable.add(r["name"])
        else:
            not_indexable.add(r["name"])
    page = site.get("/disease/pulmonary-arterial-hypertension?tab=trials").text
    plain = set()
    for box in ("studied-cards", "more-trials-cards", "new-trials-cards"):
        for card in cards_in(element(page, box)):
            name = re.search(r'(?s)<h3 data-slot="medicine-name"[^>]*>(.*?)</h3>', card).group(1)
            if "<a " not in name:
                plain.add(html_lib.unescape(name))
    assert plain and plain <= not_indexable and not plain & indexable


def test_sildenafil_on_pah(site):
    r = site.get("/medicine/sildenafil")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    page = r.text
    assert page.count("<h1") == 1 and ">Sildenafil</h1>" in page
    assert SAFETY in text_of(strip_inert(page))
    assert "Forms: Sildenafil, Sildenafil Citrate" in text_of(page)
    assert "pulmonary-arterial-hypertension" in approved_on_medicine_page(page)
    # the breadcrumb, the kind label and How we know
    assert '<a href="/medicines">Medicines</a>' in page
    assert text_of(element(page, "kind")) == "Medicine"
    assert "How we know:" in text_of(element(page, "how-we-know"))
    # SEO2: the share-card tags that were missing. No new sentence on a medicine page.
    assert '<meta property="og:url" content="https://moonlightclues.com/medicine/sildenafil">' in page
    assert '<meta property="og:type" content="website">' in page
    assert '<meta property="og:site_name" content="Moonlight">' in page
    assert "og:image" not in page and "is a human protein" not in page and "utm_" not in page


# --------------------------------------------- 2. the switch: off is today

def test_off_every_medicine_address_is_a_plain_404(site_off):
    for address in ("/medicine/sildenafil", "/medicine/CHEMBL192", "/medicine", "/medicine/", "/medicines",
                    "/medicines/", "/medicines/s", "/medicines/search?q=sildenafil",
                    "/api/medicine-clues?id=CHEMBL192", "/api/medicine-links?disease_id=" + PAH,
                    "/sitemap-medicines.xml"):
        r = site_off.get(address)
        assert r.status_code == 404, address
        assert r.json() == {"detail": "Not Found"}, address  # the same answer as any address the site never had


def test_off_every_disease_page_is_byte_for_byte_what_main_drew_before_med3(site_off, no_hidden_trials, monkeypatch):
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # ticket FIRST1: the newest change, undone first (tests/first1_restore.py)
    before = json.loads(helper.BEFORE.read_text(encoding="utf-8"))
    assert len(before) == 18 * len(helper.VIEWS)
    if os.environ.get("MED3_BEFORE_RECORD") == "1":
        rec = {}
        for address in before:
            r = site_off.get(address)
            assert r.status_code == 200
            rec[address] = chrome.sha(da2_restore.restore(chg2_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(title1_restore.restore(handnote1_restore.restore(r.text)))))))))
        helper.BEFORE.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        before = rec
    for address, wanted in before.items():
        r = site_off.get(address)
        assert r.status_code == 200
        assert chrome.sha(da2_restore.restore(chg2_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(title1_restore.restore(handnote1_restore.restore(r.text))))))))) == wanted, address  # CHROME1: the page without its chrome (tests/chrome.py checks that)
        assert "/medicine/" not in r.text


def test_the_build_s_clue_file_does_not_change_pages_sqlite(built, tmp_path):
    _cut, plain = helper.build_pages(tmp_path)

    def rows(path):
        lite = sqlite3.connect(path)
        found = lite.execute("select * from page order by id").fetchall()
        lite.close()
        return found

    assert rows(plain) == rows(built["pages"])
    # and no New clue is in pages.sqlite: they are only in the second file
    lite = sqlite3.connect(built["pages"])
    assert [r[0] for r in lite.execute("select name from sqlite_master where type='table'")] == ["build", "page"]
    lite.close()


def test_off_the_sitemap_and_robots_are_as_before(site_off, built, tmp_path, monkeypatch):
    sitemap = helper.load_script("build_sitemap")
    sitemap.build(built["pages"], tmp_path, with_index=True)
    monkeypatch.setenv("SITEMAP_DIR", str(tmp_path))
    monkeypatch.setenv("SITEMAP_ENABLED", "1")
    r = site_off.get("/sitemap.xml")
    assert r.status_code == 200 and r.content == (tmp_path / "sitemap.xml").read_bytes()
    assert b"medicine" not in r.content and b"medicine" not in site_off.get("/sitemap-1.xml").content
    assert "medicine" not in site_off.get("/robots.txt").text


def test_on_the_sitemap_names_exactly_the_pages_the_index_lists(site, built, tmp_path, monkeypatch):
    sitemap = helper.load_script("build_sitemap")
    sitemap.build(built["pages"], tmp_path, with_index=True)
    monkeypatch.setenv("SITEMAP_DIR", str(tmp_path))
    monkeypatch.setenv("SITEMAP_ENABLED", "1")
    index = site.get("/sitemap.xml").text
    assert "<loc>https://moonlightclues.com/sitemap-medicines.xml</loc>" in index
    assert "<loc>https://moonlightclues.com/sitemap-1.xml</loc>" in index
    part = site.get("/sitemap-medicines.xml")
    assert part.status_code == 200 and part.headers["content-type"].startswith("application/xml")
    in_sitemap = set(re.findall(r"<loc>https://moonlightclues.com/medicine/([^<]+)</loc>", part.text))
    listed = {r["slug"] for r in medicine_rows(built) if r["page_listed"]}
    assert in_sitemap == listed and listed
    on_index = set()
    for key in re.findall(r'href="/medicines/([a-z]|0-9)"', site.get("/medicines").text):
        on_index |= set(re.findall(r'<li><a href="/medicine/([^"]+)">', site.get(f"/medicines/{key}").text))
    assert on_index == listed
    assert "<loc>https://moonlightclues.com/medicines</loc>" in part.text
    assert "/medicines/search" not in part.text
    # with the sitemap switch off there is still no sitemap at all
    monkeypatch.delenv("SITEMAP_ENABLED")
    assert site.get("/sitemap-medicines.xml").status_code == 404


def test_on_a_disease_page_differs_from_before_only_by_its_links(site, built):
    before = json.loads(helper.BEFORE.read_text(encoding="utf-8"))
    page = site.get("/disease/pulmonary-arterial-hypertension").text
    assert chrome.sha(page) != before["/disease/pulmonary-arterial-hypertension"]
    assert '<h3 data-slot="medicine-name"><a href="/medicine/sildenafil">Sildenafil</a></h3>' in page
    # Taking the links (and the two parts that go with them) out again gives the page as it was.
    plain = re.sub(r'(<h3 data-slot="medicine-name"[^>]*>)<a href="/medicine/[^"]+">(.*?)</a></h3>', r"\1\2</h3>", page)
    plain = plain.replace(disease_page.LINK_CSS, "").replace(disease_page.link_script(), "")
    plain = da2_restore.restore(chg2_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(title1_restore.restore(handnote1_restore.restore(plain))))))))  # ticket CHG2, then TITLE1, then FIRST1: its one CSS rule
    assert chrome.sha(plain) == before["/disease/pulmonary-arterial-hypertension"]


def test_the_links_api_names_only_medicines_with_a_page(site, built):
    answer = site.get("/api/medicine-links?disease_id=" + PAH).json()
    slugs = set(page_slugs(built).values())
    assert answer["names"]["Sildenafil"] == "sildenafil"
    assert set(answer["names"].values()) <= slugs


# ------------------------------------------------- 3. addresses and redirects

def test_a_salt_s_name_and_any_chembl_id_go_to_the_parent_for_good(site):
    for address in ("/medicine/sildenafil-citrate", "/medicine/CHEMBL192", "/medicine/CHEMBL1737",
                    "/medicine/chembl1737"):
        r = site.get(address)
        assert r.status_code == 301 and r.headers["location"] == "/medicine/sildenafil", address
    r = site.get("/medicine/CHEMBL192?tab=trials")
    assert r.headers["location"] == "/medicine/sildenafil?tab=trials"
    for address in ("/medicine", "/medicine/", "/medicines/"):
        r = site.get(address)
        assert r.status_code == 301 and r.headers["location"] == "/medicines"


def test_a_brand_name_and_an_unknown_name_are_not_found(site):
    for address in ("/medicine/viagra", "/medicine/no-such-medicine", "/medicine/CHEMBL0000000", "/medicine/A_b"):
        r = site.get(address)
        assert r.status_code == 404 and r.headers["x-robots-tag"] == "noindex", address
        words = text_of(strip_inert(r.text))
        assert W131 in words and W132 in words and SAFETY in words


def test_a_medicine_approved_for_nothing_has_no_page(site, built):
    nothing = [r for r in medicine_rows(built) if not r["approved_anywhere"]]
    assert nothing
    for row in nothing[:5]:
        assert row["page"] == "" and row["page_listed"] == 0
        r = site.get(f"/medicine/{row['slug']}")
        assert r.status_code == 404 and W131 in r.text
        assert site.get(f"/medicine/{row['id']}").status_code == 404


def test_slugs_are_the_pinned_ones(built):
    pinned = json.loads(MP2.DEFAULT_ADDRESSES.read_text(encoding="utf-8"))["slugs"]
    rows = [r for r in medicine_rows(built) if r["page"]]
    assert rows and all(pinned[r["id"]] == r["slug"] for r in rows)
    assert pinned[SILDENAFIL] == "sildenafil"


def test_a_medicine_with_no_pinned_address_gets_no_page(tmp_path):
    copy = _tiny_copy(tmp_path / "c.sqlite", [("CHEMBL1", "NEWDRUG", "APPROVAL", None, [])])
    rows = MP2.rows_for(MP2.invert([]), ot_copy.Copy(copy), [], [], addresses={})
    assert rows["CHEMBL1"]["page"] == "" and rows["CHEMBL1"]["approved_anywhere"] == 1


def _tiny_copy(path, drugs, warnings=(), moas=(), targets=()):
    lite = sqlite3.connect(path)
    lite.executescript(P4.ot_copy_schema()["tables"])
    lite.execute("insert into meta values ('release', '26.09')")
    lite.executemany("insert into drug values (?,?,?,?,?)",
                     [(i, n, s, p, json.dumps(c)) for i, n, s, p, c in drugs])
    lite.executemany("insert into drug_warning(drug_id, warning_type) values (?,?)", warnings)
    lite.executemany("insert into moa(drug_id, action_type, targets) values (?,?,?)",
                     [(d, a, json.dumps(t)) for d, a, t in moas])
    lite.executemany("insert into target(id, symbol, name, function_texts) values (?,?,?,'[]')", targets)
    lite.commit()
    lite.close()
    return path


def test_new_addresses_clash_rule_and_old_addresses_never_move():
    names = {"CHEMBL1": "Insulin", "CHEMBL2": "INSULIN", "CHEMBL3": "Ambrisentan", "CHEMBL9": "Sildenafil"}
    made = MP2.pin_addresses(names, {"slugs": {"CHEMBL9": "old-name"}})
    assert made["slugs"] == {"CHEMBL1": "insulin-chembl1", "CHEMBL2": "insulin-chembl2",
                             "CHEMBL3": "ambrisentan", "CHEMBL9": "old-name"}
    # a later medicine whose name is taken gets the tail; the first keeps its address
    later = MP2.pin_addresses({**names, "CHEMBL7": "ambrisentan"}, made)
    assert later["slugs"]["CHEMBL3"] == "ambrisentan" and later["slugs"]["CHEMBL7"] == "ambrisentan-chembl7"
    assert MP2.pin_addresses(names, made) == made  # nothing new: the same bytes


def test_the_bare_slug_of_a_clash_lists_both(tmp_path, monkeypatch):
    copy = _tiny_copy(tmp_path / "c.sqlite", [
        ("CHEMBL1", "INSULIN", "APPROVAL", None, []), ("CHEMBL2", "Insulin", "APPROVAL", None, [])])
    pages = [("MONDO_1", "one", "One", "listed", {"approved": [
        {"id": "CHEMBL1", "medicine": "Insulin", "forms": ["Insulin"], "proteins": [], "reports": 1, "source": None},
        {"id": "CHEMBL2", "medicine": "Insulin", "forms": ["Insulin"], "proteins": [], "reports": 1,
         "source": None}]})]
    addresses = MP2.pin_addresses({"CHEMBL1": "Insulin", "CHEMBL2": "Insulin"}, {"slugs": {}})
    rows = MP2.rows_for(MP2.invert(pages), ot_copy.Copy(copy), [], [], addresses=addresses["slugs"])
    out = tmp_path / "m.sqlite"
    MP2.write_rows(out, rows, {"release": "26.09"})
    medicines = medicine_page.Medicines.open(out)
    monkeypatch.setattr(api, "_medicines", medicines)
    monkeypatch.setattr(api, "_medicine_index", medicine_page.index_of(medicines))
    monkeypatch.setenv(ON, "1")
    site = TestClient(api.app, follow_redirects=False)
    r = site.get("/medicine/insulin")
    assert r.status_code == 200 and r.headers["x-robots-tag"] == "noindex"
    assert re.findall(r'<a href="/medicine/(insulin-chembl\d)">', r.text) == ["insulin-chembl1", "insulin-chembl2"]
    assert site.get("/medicine/insulin-chembl2").status_code == 200


# -------------------------------------------------- 4. listed, or kept unlisted

def test_a_listed_page_has_its_title_description_and_no_noindex(site, built):
    r = site.get("/medicine/sildenafil")
    page = r.text
    assert "x-robots-tag" not in r.headers
    assert "<title>Sildenafil: approvals, trials and proteins | Moonlight</title>" in page
    assert '<meta name="robots" content="index">' in page
    assert '<link rel="canonical" href="https://moonlightclues.com/medicine/sildenafil">' in page
    description = html_lib.unescape(re.search(r'<meta name="description" content="([^"]+)">', page).group(1))
    approved = approved_on_medicine_page(page)
    main = cards_in(element(page, "approved-cards")) + cards_in(element(page, "approved-rest")
                                                                if 'id="approved-rest"' in page else "")
    trial_rows = len(trials_on_medicine_page(page))
    first = text_of(re.search(r'(?s)<h3 data-slot="disease-name">(.*?)</h3>', main[0]).group(1))
    assert 1 <= len(main) <= len(approved)
    more = len(main) - 1
    # the page writes a disease's name with a capital; the description keeps the database's own letters
    middle = f" and {more} more disease{'s' if more > 1 else ''}" if more else ""  # W134, or M13 for one disease
    assert description.casefold() == (
        f"Sildenafil is approved for {first}{middle}, and in trials for {trial_rows}, according to Open Targets. "
        f"Not medical advice.").casefold()
    assert text_of(element(page, "tab-approved")) == f"Approved ({len(main)})"
    assert text_of(element(page, "tab-trials")) == f"In trials ({trial_rows})"
    assert text_of(element(page, "tab-clues")) == "New clues"  # never a number


def test_the_description_when_approved_for_one_disease():
    row = _row(approved=[_entry("MONDO_1", "one", "asthma")], trials=[_entry("MONDO_2", "two", "gout")])
    _title, description = medicine_page.title_and_description(row)
    assert description == ("Testamab is approved for asthma, and in trials for 1, according to Open Targets. "
                           "Not medical advice.")


def test_a_page_with_no_main_card_is_kept_but_unlisted(site, built):
    unlisted = [r for r in medicine_rows(built) if r["page"] == "full" and not r["page_listed"]]
    assert unlisted
    for row in unlisted[:8]:
        r = site.get(f"/medicine/{row['slug']}")
        assert r.status_code == 200 and r.headers["x-robots-tag"] == "noindex", row["slug"]
        assert '<meta name="robots" content="noindex">' in r.text
        assert '<meta name="description"' not in r.text and "application/ld+json" not in r.text
        assert not cards_in(element(r.text, "approved-cards"))


def test_listed_means_at_least_one_card_on_the_main_approved_list(site, built):
    for row in medicine_rows(built):
        if row["page"] != "full":
            assert row["page_listed"] == 0
            continue
        page = site.get(f"/medicine/{row['slug']}").text
        # EMP1b (MAIN 8, 5 Dec): or a disease in the no-regulator box that is not a wide group (K1 A)
        wide = set(json.loads(row["extra"])["wide_groups"])
        boxed = [d for d in re.findall(r'data-disease="([^"]+)"', element(page, "no-regulator-box"))
                 if d not in wide] if 'id="no-regulator-box"' in page else []
        assert bool(cards_in(element(page, "approved-cards")) or boxed) == bool(row["page_listed"]), row["slug"]


def test_structured_data_names_the_medicine_its_forms_and_its_chembl_code_only(site, monkeypatch):
    assert "application/ld+json" not in site.get("/medicine/sildenafil").text  # its own switch is off
    monkeypatch.setenv("STRUCTURED_DATA_ENABLED", "1")
    page = site.get("/medicine/sildenafil").text
    block = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S).group(1))
    assert block == {"@context": "https://schema.org", "@type": "MedicalWebPage",
                     "url": "https://moonlightclues.com/medicine/sildenafil",
                     "about": {"@type": "MedicalEntity", "name": "Sildenafil", "alternateName": ["Sildenafil Citrate"],
                               "url": "https://moonlightclues.com/medicine/sildenafil",
                               "code": {"@type": "MedicalCode", "codeValue": "CHEMBL192", "codingSystem": "ChEMBL"}}}
    types = re.findall(r'"@type": ?"([^"]+)"', json.dumps(block))
    assert "Drug" not in types and "Product" not in types


# ------------------------------------------------------------ 5. the index

def test_the_index_is_the_disease_index_with_medicines(site, built):
    listed = [r for r in medicine_rows(built) if r["page_listed"]]
    page = site.get("/medicines").text
    words = text_of(strip_inert(page))
    assert "<h1>Medicines, A to Z</h1>" in page
    assert (f"{len(listed):,} medicines are approved for at least one disease in the database. "
            f"Each has a page.") in words
    assert "Or search every medicine by name" in words and "Pick a letter" in words
    inside = text_of(strip_inert(re.search(r"(?s)<main\b.*?</main>", page).group(0)))
    # HP-2 (MAIN 8): the landing links to the disease list, in the home page's words.
    assert "Browse diseases, A to Z" in inside
    assert "disease" not in inside.replace("at least one disease in the database", "").replace(
        "Browse diseases, A to Z", "").lower()
    s = site.get("/medicines/s").text
    assert '<li><a href="/medicine/sildenafil">Sildenafil</a></li>' in s
    assert "Medicines: S" in text_of(s)
    assert site.get("/medicines/S").headers["location"] == "/medicines/s"
    assert site.get("/medicines/%21").status_code == 404
    found = site.get("/medicines/search?q=sildenafil+citrate")
    assert found.headers["x-robots-tag"] == "noindex"
    assert 'href="/medicine/sildenafil"' in found.text and "also called Sildenafil Citrate" in text_of(found.text)
    assert 'action="/medicines/search"' in found.text
    assert "No medicine found" in text_of(site.get("/medicines/search?q=zzzz").text)


def test_the_disease_index_is_drawn_as_before(built, monkeypatch):
    """The /diseases code path now serves both lists; its own pages keep their bytes
    (tests/index_ix1 and test_disease_index_ix1.py check the rest)."""
    index = disease_index.Index([{"slug": "asthma", "name": "Asthma", "also_called": ["bronchial asthma"]}], "26.09")
    page = disease_index.landing(index)
    assert "<h1>Diseases, A to Z</h1>" in page and 'action="/diseases/search"' in page
    assert "/medicine" not in page and "Medicines" not in page


# ---------------------------------------------------------- 6. caps (MP1 section 4)

def _entry(disease_id, slug, name, **card):
    return {"disease_id": disease_id, "disease_slug": slug, "disease_name": name, "disease_level": "listed",
            "card": {"id": "CHEMBL1", "medicine": "Testamab", "forms": ["Testamab"], "proteins": [],
                     "reports": 2, "source": "https://example.org/" + slug, **card}}


def _row(approved=(), trials=(), wide=(), proteins=(), forms=("Testamab",), page="full", **extra):
    return medicine_page.row_for_tests(
        id="CHEMBL1", slug="testamab", name="Testamab", forms=list(forms), proteins=list(proteins),
        diseases={"approved": list(approved), "in_trials": list(trials)}, page=page,
        extra={"wide_groups": list(wide), **extra})


RECORD = {"release": "26.09", "copy_built": "2026-11-20T00:00:00Z", "trials_checked": "2026-12-03"}


def test_the_approved_tab_shows_20_then_show_all_with_every_card_in_the_html():
    approved = [_entry(f"MONDO_{n}", f"d{n:03d}", f"disease {n:03d}") for n in range(75)]
    page = medicine_page.render(_row(approved=approved), RECORD)
    first, rest = element(page, "approved-cards"), element(page, "approved-rest")
    assert len(cards_in(first)) == 20 and len(cards_in(rest)) == 55
    assert text_of(re.search(r"(?s)<summary[^>]*>(.*?)</summary>", rest).group(1)) == "Show all 75"
    assert rest.startswith("<details") and "<script" not in rest  # it opens with scripts off
    assert "A to Z. Showing 20 of 75." in text_of(element(page, "panel-approved"))
    names = [text_of(h) for h in re.findall(r'(?s)<h3 data-slot="disease-name">(.*?)</h3>', page)]
    assert names == sorted(names) and len(names) == 75
    assert text_of(element(page, "panel-approved")).count(DOCTOR) == 1
    # 20 or fewer: no button, and the short order line
    short = medicine_page.render(_row(approved=approved[:20]), RECORD)
    short = strip_inert(short)  # the page's script holds the words for the New clues tab's own button
    assert 'id="approved-rest"' not in short and "Show all" not in short
    assert "A to Z." in text_of(element(short, "panel-approved")) and "Showing" not in short


def test_in_trials_rows_highest_phase_then_most_trials_then_a_to_z_capped_at_20():
    def trial(n, phase, total):
        return _entry(f"MONDO_{n}", f"t{n:03d}", f"trial disease {n:03d}", trial_phase=phase, study_total=total)

    trials_ = [trial(n, "Phase 2", n) for n in range(1, 22)] + [trial(50, "Phase 3", 1), trial(51, "Phase 3", 1),
                                                               trial(52, None, None)]
    page = medicine_page.render(_row(trials=trials_), RECORD, tab="trials")
    panel = element(page, "panel-trials")
    order = trials_on_medicine_page(page)
    assert order[:4] == ["t050", "t051", "t021", "t020"] and order[-1] == "t052" and len(order) == 24
    assert len(re.findall(r'<li class="trow"', element(page, "trials-rows"))) == 20
    assert "Show all 24" in text_of(element(page, "trials-rest"))
    words = text_of(panel)
    assert "Highest phase first, then most trials. Showing 20 of 24." in words
    assert "Being tested for these diseases." in words
    assert "A separate research category, not a prediction of effectiveness. Not every trial is listed." in words
    assert words.count(DOCTOR) == 1
    row = re.search(r'(?s)<li class="trow"[^>]*>\s*<a href="/disease/t021">.*?</li>', panel).group(0)
    assert text_of(row) == "Trial disease 021 Phase 2 · 21 trials"
    one = re.search(r'(?s)<li class="trow"[^>]*>\s*<a href="/disease/t050">.*?</li>', panel).group(0)
    assert text_of(one) == "Trial disease 050 Phase 3 · 1 trial"
    assert "hidden" in opening_tag(page, "panel-approved") and "hidden" not in opening_tag(page, "panel-trials")


def test_a_disease_already_under_approved_is_not_counted_again_under_in_trials():
    both = _entry("MONDO_1", "one", "asthma")
    page = medicine_page.render(_row(approved=[both], trials=[both, _entry("MONDO_2", "two", "gout")]), RECORD)
    assert trials_on_medicine_page(page) == ["two"]
    assert text_of(element(page, "tab-trials")) == "In trials (1)"


def test_a_wide_group_goes_in_its_own_folded_box_and_is_not_counted():
    wide = _entry("MONDO_0004995", "cardiovascular-disorder", "cardiovascular disorder")
    page = medicine_page.render(_row(approved=[wide, _entry("MONDO_1", "one", "asthma")],
                                     wide=["MONDO_0004995"]), RECORD)
    assert text_of(element(page, "tab-approved")) == "Approved (1)"
    box = element(page, "wider-box")
    assert box.startswith("<details") and " open" not in opening_tag(page, "wider-box")
    assert "Approved for a wider group (1) Tap to open" in text_of(box)
    assert "Not listed as approved for one exact disease." in text_of(box)
    assert len(cards_in(box)) == 1 and "cardiovascular-disorder" in box
    assert "cardiovascular-disorder" not in element(page, "approved-cards")
    tiles = text_of(element(page, "tiles"))
    assert tiles.startswith("1 disease it is approved for")


def test_tiles_count_in_the_singular_and_the_plural():
    proteins = [{"id": "E1", "symbol": "AAA", "direction": "down", "machine": 1, "piece_of_machine": False}]
    page = medicine_page.render(_row(approved=[_entry("MONDO_1", "one", "asthma"), _entry("MONDO_3", "c", "croup")],
                                     trials=[_entry("MONDO_2", "two", "gout")], proteins=proteins), RECORD)
    assert text_of(element(page, "tiles")) == ("2 diseases it is approved for 1 disease it is in trials for "
                                               "1 protein it acts on")


def test_proteins_show_10_then_show_all_and_a_machine_counts_once():
    proteins = [{"id": f"E{n}", "symbol": f"P{n:02d}", "direction": "down", "machine": n, "piece_of_machine": False}
                for n in range(1, 12)]
    proteins += [{"id": f"M{n}", "symbol": f"MACH{n}", "direction": "up", "machine": 12, "piece_of_machine": True}
                 for n in range(3)]
    page = medicine_page.render(_row(proteins=proteins, protein_names={"E1": "protein one"}), RECORD)
    section = element(page, "proteins")
    assert "Proteins it acts on" in text_of(section)
    assert "Medicines work by acting on proteins. Source: Open Targets." in text_of(section)
    assert len(re.findall(r'<div class="prow"', element(page, "protein-rows"))) == 10
    assert "Show all 12" in text_of(element(page, "proteins-rest"))
    assert "A machine of 3 proteins. It counts once." in text_of(section)
    assert "Show the 3 proteins" in text_of(section)
    assert "protein one" in text_of(section) and "Down" in text_of(section) and "Up" in text_of(section)
    assert "12 proteins it acts on" in text_of(element(page, "tiles"))
    none = medicine_page.render(_row(), RECORD)
    assert "The database names no protein for this medicine." in text_of(element(none, "proteins"))


def test_the_forms_line_names_six_then_says_how_many_more():
    forms = ["Testamab"] + [f"Testamab Salt {c}" for c in "ABCDEFG"]
    page = medicine_page.render(_row(forms=forms), RECORD)
    assert text_of(element(page, "forms")) == ("Forms: Testamab, Testamab Salt A, Testamab Salt B, Testamab Salt C, "
                                               "Testamab Salt D, Testamab Salt E and 2 more")
    assert 'id="forms"' not in medicine_page.render(_row(), RECORD)  # one named form: no line


# ----------------------------------------- 7. the lines above the tabs, and the tabs

def test_the_card_carries_the_disease_page_card_s_own_lines():
    entry = _entry("MONDO_1", "one", "asthma", proof_note="grey one", limit_note="grey two",
                   withdrawal_note="grey three", wider_label_note="grey four", warning="red words")
    page = medicine_page.render(_row(approved=[entry]), RECORD)
    card = cards_in(element(page, "approved-cards"))[0]
    assert slots_of(card) == {"proof-note": "grey one", "limit-note": "grey two", "withdrawal-note": "grey three",
                              "wider-label-note": "grey four", "warning": "red words",
                              "source": "https://example.org/one", "reports": "2 records in the database"}
    assert '<p class="wrong-warning" data-slot="warning">' in card
    assert '<h3 data-slot="disease-name">' in card and '<a href="/disease/one">Asthma</a>' in card
    assert card.count("<a ") == 2  # the name and the Source record: no second link (K4 A)


def test_the_boxed_warning_line_needs_a_source_link_and_never_shows_warning_text():
    with_link = medicine_page.render(_row(boxed_warning_source="https://dailymed.nlm.nih.gov/x"), RECORD)
    line = element(with_link, "boxed-warning")
    assert text_of(line) == BOXED + " Source record"
    assert 'href="https://dailymed.nlm.nih.gov/x"' in line and 'class="proof-note"' in line
    assert BOXED not in medicine_page.render(_row(), RECORD)  # no link, no line


def test_the_boxed_warning_line_on_the_built_pages_follows_the_facts_file(site, built):
    facts = json.loads(FACTS_26_09.read_text(encoding="utf-8"))["medicines"]
    seen = {True: 0, False: 0}
    for medicine_id, slug in sorted(page_slugs(built, "full").items())[:120]:
        has_link = bool((facts.get(medicine_id) or {}).get("boxed_warning_sources"))
        assert (BOXED in site.get(f"/medicine/{slug}").text) == has_link, slug
        seen[has_link] += 1
    assert seen[True] and seen[False]


def test_the_withdrawal_line_and_the_first_approved_line():
    page = medicine_page.render(_row(approved=[_entry("MONDO_1", "one", "asthma")], database_withdrawal=True,
                                     first_approved={"year": 1998, "region": "US", "source": "https://x.example/y"}),
                                RECORD)
    assert text_of(element(page, "withdrawal-line")) == WITHDRAWAL
    assert text_of(element(page, "first-year")) == "First approved: 1998 (US)"
    assert '<a href="https://x.example/y" class="source-link">1998</a>' in page
    plain = medicine_page.render(_row(), RECORD)
    assert WITHDRAWAL not in plain and "First approved" not in plain


def test_the_drawing_spot_small_molecules_empty_protein_medicines_say_so():
    for kind in ("Antibody", "Protein", "Enzyme", "Antibody drug conjugate"):
        page = medicine_page.render(_row(drug_type=kind), RECORD)
        assert text_of(element(page, "drawing")) == "Protein medicine", kind
    small = medicine_page.render(_row(drug_type="Small molecule", has_smiles=True), RECORD)
    assert text_of(element(small, "drawing")) == "" and "<img" not in small and "<svg class=\"mol" not in small
    assert 'data-drawing="molecule"' in opening_tag(small, "drawing")
    unknown = medicine_page.render(_row(drug_type="Unknown", has_smiles=False), RECORD)
    assert 'id="drawing"' not in unknown
    assert 'data-drawing="molecule"' in medicine_page.render(_row(drug_type="Unknown", has_smiles=True), RECORD)
    assert 'id="drawing"' not in medicine_page.render(_row(drug_type="Oligonucleotide", has_smiles=False), RECORD)


def test_tabs_are_real_links_and_new_clues_are_never_in_the_html(site, built):
    with_clues = sqlite3.connect(built["medicines"]).execute(
        "select m.slug, m.id from medicine m where m.page = 'full' and json_array_length(m.clues) > 0").fetchall()
    assert with_clues
    slug, medicine_id = with_clues[0]
    page = site.get(f"/medicine/{slug}?tab=clues").text
    links = re.findall(r'<a class="tab[^"]*" id="tab-(\w+)" data-tab="\w+" href="([^"]+)"', page)
    assert links == [("approved", "?tab=approved#tabs"), ("trials", "?tab=trials#tabs"), ("clues", "?tab=clues#tabs")]
    assert "hidden" not in opening_tag(page, "panel-clues") and "hidden" in opening_tag(page, "panel-approved")
    panel = element(page, "panel-clues")
    assert "data-nosnippet" in opening_tag(page, "panel-clues")
    assert "/disease/" not in panel and "<li" not in panel
    assert ("New clues are worked out in your browser. Scripts are turned off here, so they cannot be shown."
            in re.search(r"(?s)<noscript>(.*?)</noscript>", panel).group(1))
    answer = site.get(f"/api/medicine-clues?id={medicine_id}").json()
    rows = answer["rows"]
    assert rows and [r["disease"].casefold() for r in rows] == sorted(r["disease"].casefold() for r in rows)
    assert set(rows[0]) == {"disease", "slug", "proteins"} and set(rows[0]["proteins"][0]) == {"symbol", "direction"}
    assert "points" not in json.dumps(answer) and "score" not in json.dumps(answer)
    assert answer["ending"].startswith("But there is a catch.")
    # every row is a New clue of that disease's own page, read from the clue file the pages build wrote
    by_disease = {}
    for line in built["links"].read_text(encoding="utf-8").splitlines()[1:]:
        item = json.loads(line)
        by_disease[item["disease_id"]] = {c["id"] for c in item["clues"]}
    slug_to_id = {s: i for i, s in disease_pages(built).items()}
    for row in rows:
        assert medicine_id in by_disease[slug_to_id[row["slug"]]]
    total = sum(1 for ids in by_disease.values() if medicine_id in ids)
    assert len(rows) == total
    assert site.get("/api/medicine-clues?id=CHEMBL0000000").status_code == 404


def test_the_page_needs_no_script_and_counts_visits_as_slash_medicine_only(site):
    page = site.get("/medicine/sildenafil").text
    assert 'url: "/" + location.pathname.split("/")[1]' in page  # the site's own guard: "/medicine", never the name
    assert page.count("cloud.umami.is/script.js") == 1
    assert "openDrawnPage" not in page  # the disease page's script is not on this page
    assert "<!-- night:start -->" in page and '@media print' in page
    assert "Please wait" not in text_of(strip_inert(page))


# --------------------------------------------------- 8. the withdrawn short page

def test_a_withdrawn_medicine_gets_the_short_page_kept_but_unlisted():
    row = _row(page="short", forms=["Sitaxentan", "Sitaxentan Sodium"], withdrawn_details=[
        {"regions": ["Worldwide"], "year": 2010, "sources": ["https://a.example/1", "https://a.example/2"]},
        {"regions": ["Worldwide"], "year": 2010, "sources": ["https://a.example/1"]},
        {"regions": ["Germany", "France"], "year": None, "sources": []}])
    page = medicine_page.render(row, RECORD)
    words = text_of(strip_inert(page))
    assert page.count("<h1") == 1 and "Testamab</h1>" in page
    assert "Forms: Sitaxentan, Sitaxentan Sodium" in words
    assert "Withdrawn: Worldwide, 2010, according to the database." in words
    assert words.count("Withdrawn: Worldwide, 2010") == 1  # the same place and year is said once
    assert "Withdrawn: Germany and France, according to the database." in words  # no year known: none written
    assert "Sources:" in words
    assert re.findall(r'href="(https://a\.example/\d)"', page) == ["https://a.example/1", "https://a.example/2"]
    assert '<meta name="robots" content="noindex">' in page and '<meta name="description"' not in page
    for part in ('id="tiles"', 'id="tabs"', 'id="drawing"', 'id="proteins"', 'id="panel-approved"'):
        assert part not in page
    assert SAFETY in words


def test_the_built_short_pages_are_withdrawn_cardless_and_unlisted(site, built):
    short = [r for r in medicine_rows(built) if r["page"] == "short"]
    for row in short[:5]:
        assert row["withdrawn"] == 1 and row["n_diseases"] == 0 and row["page_listed"] == 0
        r = site.get(f"/medicine/{row['slug']}")
        assert r.status_code == 200 and r.headers["x-robots-tag"] == "noindex"
        assert 'id="tabs"' not in r.text


def test_a_tiny_copy_withdrawn_medicine_is_a_short_page(tmp_path):
    copy = _tiny_copy(tmp_path / "c.sqlite", [("CHEMBL9", "SITAXENTAN", "APPROVAL", None, [])],
                      warnings=[("CHEMBL9", "Withdrawn")])
    facts = {"CHEMBL9": {"drugType": "Small molecule", "boxed_warning": False,
                         "withdrawn": [{"regions": ["Worldwide"], "year": 2010, "sources": ["https://a.example/1"]}]}}
    rows = MP2.rows_for(MP2.invert([]), ot_copy.Copy(copy), [], [], addresses={"CHEMBL9": "sitaxentan"}, facts=facts)
    assert rows["CHEMBL9"]["page"] == "short" and rows["CHEMBL9"]["page_listed"] == 0
    assert rows["CHEMBL9"]["extra"]["withdrawn_details"] == facts["CHEMBL9"]["withdrawn"]
    assert rows["CHEMBL9"]["type"] == "Small molecule"


# ------------------------------------------------------- 9. the image's build

def test_the_dockerfile_builds_medicines_after_pages_and_git_ignores_the_file():
    docker = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert docker.index("scripts/build_pages.py build") < docker.index("scripts/build_medicines.py build")
    assert "ARG MOONLIGHT_CLUE_LINKS=" in docker and "--clue-links" in docker
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "moonlight/medicines.sqlite" in ignored
    assert "moonlight/medicines.sqlite" in version.BUILT_IN_IMAGE
    assert "scripts/build_medicines.py" in version.BUILD_FILES


def test_every_new_word_is_marked_unsigned_in_the_code():
    source = (ROOT / "moonlight" / "medicine_page.py").read_text(encoding="utf-8")
    for number in ("W40", "W47", "W52", "W53", "W54", "W56", "W66", "W113", "W77", "W160", "W161", "W44", "W68",
                   "W69", "W70", "W114", "W162", "W163", "W131", "W132", "W133", "W134",
                   *[f"M{n}" for n in range(1, 17) if n != 6 and n != 11]):
        assert re.search(rf"^{number}(_\w+)? = ", source, re.M), number
    assert "UNSIGNED" in source


# ----------------------------------------- ADDR1: no approved medicine without a pinned address

def test_the_build_reports_no_unpinned_approved_medicine(built):
    record = medicine_page.Medicines.open(built["medicines"]).record
    assert json.loads(record["approved_without_address"]) == []


def test_the_real_pinned_file_pins_segesterone_and_keeps_the_old_address():
    # FOLD1 made Segesterone a new top-of-family medicine; the build found it with no address.
    pinned = json.loads(MP2.DEFAULT_ADDRESSES.read_text(encoding="utf-8"))["slugs"]
    assert pinned["CHEMBL2107778"] == "segesterone"
    assert pinned["CHEMBL3707377"] == "segesterone-acetate"  # the old address stays pinned, unchanged


def test_chg1_taking_out_the_box_and_the_link_restores_the_old_pins(site_off, no_hidden_trials, monkeypatch):
    """Ticket CHG1. The only new pieces on these pages are the feed link and the What changed box."""
    import chg1_pages
    title3_restore.off(monkeypatch)  # ticket TITLE4: Parkinson is in the 18; TITLE3's off blanks every override
    first1_restore.off(monkeypatch)  # the same undo steps as the pin test above; CHG1 is the newest, so its pieces come out first
    undo = lambda text: da2_restore.restore(chg2_restore.restore(first1_restore.restore(corr2a_restore.restore(ui3_restore.restore(corr3_restore.restore(title1_restore.restore(seo4_restore.restore(handnote1_restore.restore(text)))))))))
    chg1_path = pathlib.Path(__file__).resolve().parent / "med3" / "disease_pages_before_chg1.json"
    old = json.loads(chg1_path.read_text(encoding="utf-8"))
    assert len(old) == 18 * len(helper.VIEWS)
    if os.environ.get("MED3_CHG1_RECORD") == "1":
        rec = {}
        for address in old:
            page = site_off.get(address)
            assert page.status_code == 200
            rec[address] = chrome.sha(undo(chg1_pages.without_what_changed(page.text)))
        chg1_path.write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        old = rec
    for address, wanted in old.items():
        page = site_off.get(address)
        assert page.status_code == 200, address
        assert f'href="{address.split("?")[0]}/changes.xml"' in page.text
        assert chrome.sha(undo(page.text)) != wanted, address
        assert chrome.sha(undo(chg1_pages.without_what_changed(page.text))) == wanted, address


def test_the_old_address_of_a_new_top_medicine_goes_to_its_page_for_good(tmp_path, monkeypatch):
    copy = _tiny_copy(tmp_path / "c.sqlite", [("CHEMBL2", "SEGESTERONE", "APPROVAL", None, ["CHEMBL1"]),
                                              ("CHEMBL1", "SEGESTERONE ACETATE", "APPROVAL", "CHEMBL2", [])])
    pages = [("MONDO_1", "one", "One", "listed", {"approved": [
        {"id": "CHEMBL2", "medicine": "Segesterone", "forms": ["Segesterone", "Segesterone Acetate"],
         "proteins": [], "reports": 1, "source": None}]})]
    pinned = {"CHEMBL1": "segesterone-acetate", "CHEMBL2": "segesterone"}
    rows = MP2.rows_for(MP2.invert(pages), ot_copy.Copy(copy), [], [], addresses=pinned)
    assert rows["CHEMBL2"]["page"] and rows["CHEMBL2"]["slug"] == "segesterone"
    out = tmp_path / "m.sqlite"
    MP2.write_rows(out, rows, {"release": "26.09"})
    medicines = medicine_page.Medicines.open(out)
    monkeypatch.setattr(api, "_medicines", medicines)
    monkeypatch.setattr(api, "_medicine_index", medicine_page.index_of(medicines))
    monkeypatch.setenv(ON, "1")
    site = TestClient(api.app, follow_redirects=False)
    assert site.get("/medicine/segesterone").status_code == 200
    for old in ("/medicine/segesterone-acetate", "/medicine/CHEMBL2"):
        r = site.get(old)
        assert r.status_code == 301 and r.headers["location"] == "/medicine/segesterone", old
