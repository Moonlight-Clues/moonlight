"""Ticket EMP1. Medicine pages that show nothing.

1. A disease page that holds a medicine in its folded "no regulator record"
   box now shows on that medicine's page too: in a folded box under the
   Approved list, with the disease page's own signed title for that box. The
   main list's count does not count it; the tile does (ticket COUNT1, 17 Dec 2026).
2. A medicine page that still has nothing at all gets no page: no disease page
   links to it (its name is plain text there) and its address answers 404.

No network. The small site is MED3's (tests/med3/helper.py): the 18 proof
diseases built by P4's own build from the cut of the 26.09 copy. The check
"no disease page links to an empty medicine page" reads every view of every
disease page in that build from the HTML the server sends.

The full build (every disease page) is checked the same way by
test_every_disease_page_of_the_full_build_links_only_to_pages_with_something,
which runs when moonlight/pages.sqlite and moonlight/medicines.sqlite (the
Dockerfile's files, not in git) are there, and is skipped otherwise.
"""

import gzip
import json
import pathlib
import re
import sqlite3
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)
import test_medicine_pages_med3 as med3  # noqa: E402  (its site fixtures and HTML helpers)

from moonlight import disease_page, medicine_page  # noqa: E402

pytestmark = helper.MARKS

built, site = med3.built, med3.site  # the same module-scoped build and client
element, text_of, cards_in, opening_tag = med3.element, med3.text_of, med3.cards_in, med3.opening_tag
MP2 = med3.MP2
ROOT = helper.ROOT
FIX = ROOT / "tests" / "fixtures" / "emp1"
NO_REGULATOR_TITLE = "The database lists these as approved, but gives no regulator record for them."
NO_REGULATOR_LINE = "The database lists this as approved, but gives no regulator record for it."
W131 = "Moonlight has no page for this medicine."
RECORD = med3.RECORD
MEDICINE_LINK = re.compile(r'href="/medicine/([^"?#]+)')


def _entry(disease_id, slug, name, **card):
    return med3._entry(disease_id, slug, name, **card)


def _row(no_regulator=(), approved=(), trials=(), wide=(), clues=()):
    row = med3._row(approved=approved, trials=trials, wide=wide)
    row["diseases"]["no_regulator"] = list(no_regulator)
    row["clues"] = list(clues)
    return row


# ------------------------------------------------- 1. the no-regulator box

def test_alprenolol_from_hypertensive_disorder_shows_the_disease():
    """The real case. tests/fixtures/emp1/hypertensive_disorder_page.json.gz is hypertensive
    disorder's row of the full build's pages.sqlite (release 26.09): alprenolol is in its folded
    no-regulator box. Elsewhere it is only in other pages' narrower and wider-group boxes, which the
    medicine page does not draw, so on main its page showed nothing. Turned inside out by the
    medicines build's own invert(), then drawn."""
    page_row = json.loads(gzip.decompress((FIX / "hypertensive_disorder_page.json.gz").read_bytes()))
    assert page_row["id"] == "MONDO_0005044" and "CHEMBL266195" in page_row["facts"]["no_regulator_box"]
    found = MP2.invert([(page_row["id"], page_row["slug"], page_row["name"], page_row["level"], page_row["facts"])])
    diseases = found.by_medicine["CHEMBL266195"]
    assert set(diseases) == {"no_regulator"}
    row = medicine_page.row_for_tests(id="CHEMBL266195", slug="alprenolol", name="Alprenolol",
                                      forms=["Alprenolol"], diseases=diseases)
    assert medicine_page.shows_something(row)
    page = medicine_page.render(row, RECORD)
    box = element(page, "no-regulator-box")
    # EMP1b (MAIN 8, 5 Dec): the main list is empty, so the box starts open.
    assert box.startswith("<details") and " open" in opening_tag(page, "no-regulator-box")
    assert text_of(box).startswith(f"{NO_REGULATOR_TITLE} (1) Tap to close")
    card = cards_in(box)[0]
    assert '<a href="/disease/hypertensive-disorder">Hypertensive disorder</a>' in card
    assert NO_REGULATOR_LINE in text_of(card)  # the card's own grey line, as on the disease page
    # The main list is empty. Ticket COUNT1 (Harper, 17 Dec 2026): the tile counts the box's row (was "0 Approved").
    assert text_of(element(page, "tab-approved")) == "1 Approved"  # R2-MEDICINE: the tile is the tab
    assert not cards_in(element(page, "approved-cards"))


def test_the_box_sits_under_the_approved_list_and_only_the_tile_counts_it():
    page = medicine_page.render(_row(approved=[_entry("MONDO_1", "one", "asthma")],
                                     no_regulator=[_entry("MONDO_2", "two", "gout", proof_note=NO_REGULATOR_LINE),
                                                   _entry("MONDO_3", "three", "croup", proof_note=NO_REGULATOR_LINE)]),
                                RECORD)
    panel = element(page, "panel-approved")
    assert panel.index('id="approved-cards"') < panel.index('id="no-regulator-box"')
    # Ticket COUNT1 (Harper, 17 Dec 2026): the tile counts the box's 2 rows too (was "1 Approved").
    assert text_of(element(page, "tab-approved")) == "3 Approved"  # R2-MEDICINE: the tile is the tab
    assert text_of(element(page, "no-regulator-count")) == "(2)"
    assert len(cards_in(element(page, "no-regulator-box"))) == 2
    assert "two" not in element(page, "approved-cards")
    # The page's script turns its Tap to open words, as for the wider-group box.
    assert '"no-regulator-box"' in page


def test_no_box_without_a_no_regulator_disease():
    page = medicine_page.render(_row(approved=[_entry("MONDO_1", "one", "asthma")]), RECORD)
    assert 'id="no-regulator-box"' not in page and NO_REGULATOR_TITLE not in page


def test_the_box_uses_only_signed_words():
    assert medicine_page.NO_REGULATOR_TITLE == disease_page.NO_REGULATOR_TITLE == NO_REGULATOR_TITLE
    assert NO_REGULATOR_TITLE in (ROOT / "web" / "index.html").read_text(encoding="utf-8")


def test_every_no_regulator_card_is_the_same_card_in_its_disease_page_s_box(site, built):
    """The hard rule (DW1), both ways, for the new box: a disease is in a medicine page's
    no-regulator box exactly when that medicine is in the disease page's, with the same card."""
    def slots(card):
        return med3.without_count(med3.slots_of(card))  # R2-MEDICINE (L7): no record count on a medicine page

    disease_side = set()
    for _disease_id, slug in helper.proof_slugs():
        page = site.get(f"/disease/{slug}?tab=approved&order=az").text
        for card in cards_in(element(page, "no-regulator-cards")):
            link = re.search(r'<h3 data-slot="medicine-name"[^>]*><a href="/medicine/([^"]+)">', card)
            assert link, (slug, card[:200])  # each has a page now: it shows this disease
            disease_side.add((link.group(1), slug, json.dumps(slots(card), sort_keys=True)))
    medicine_side = set()
    for _medicine_id, slug in sorted(med3.page_slugs(built, "full").items()):
        page = site.get(f"/medicine/{slug}").text
        if 'id="no-regulator-box"' not in page:
            continue
        for card in cards_in(element(page, "no-regulator-box")):
            disease = re.search(r'<a href="/disease/([^"?]+)">', card).group(1)
            medicine_side.add((slug, disease, json.dumps(slots(card), sort_keys=True)))
    assert disease_side and medicine_side == disease_side


def test_listed_still_needs_a_main_list_card_or_an_exact_no_regulator_disease():
    # EMP1b (MAIN 8, 5 Dec): a no-regulator disease that is not a wide group lists the page; a
    # wide group does not (K1 A). tests/test_listing_no_regulator_emp1b.py checks the listed case.
    only_box = _row(no_regulator=[_entry("MONDO_2", "two", "gout")], wide=["MONDO_2"])
    assert not medicine_page.is_listed(only_box)
    assert medicine_page.title_and_description(only_box)[1] is None
    assert '<meta name="robots" content="noindex">' in medicine_page.render(only_box, RECORD)


# ------------------------------------------------------- 2. nothing at all

def test_what_counts_as_something():
    assert not medicine_page.shows_something(_row())
    assert medicine_page.shows_something(_row(approved=[_entry("MONDO_1", "one", "asthma")]))
    assert medicine_page.shows_something(_row(trials=[_entry("MONDO_1", "one", "asthma")]))
    assert medicine_page.shows_something(_row(no_regulator=[_entry("MONDO_1", "one", "asthma")]))
    assert medicine_page.shows_something(_row(approved=[_entry("MONDO_9", "wide", "wide group")],
                                              wide=["MONDO_9"]))
    assert medicine_page.shows_something(_row(clues=[{"disease_id": "MONDO_1", "disease_slug": "one",
                                                      "disease_name": "asthma", "proteins": []}]))
    # A box the medicine page does not draw (narrower, the disease page's wider group, red) is not something.
    red = _row()
    red["diseases"]["red"] = [_entry("MONDO_1", "one", "asthma")]
    red["diseases"]["narrower"] = [_entry("MONDO_2", "two", "gout")]
    red["diseases"]["wider_group"] = [_entry("MONDO_3", "three", "croup")]
    assert not medicine_page.shows_something(red)
    # A disease with no address cannot be drawn, so it is not something either.
    no_address = _entry("MONDO_1", "one", "asthma")
    no_address["disease_slug"] = None
    assert not medicine_page.shows_something(_row(no_regulator=[no_address]))


def test_every_built_page_shows_something_and_the_build_counts_the_empty_ones(built):
    lite = sqlite3.connect(built["medicines"])
    lite.row_factory = sqlite3.Row
    rows = [medicine_page._parsed(r) for r in lite.execute("select * from medicine")]
    record = dict(lite.execute("select key, value from build").fetchall())
    lite.close()
    with_page = [r for r in rows if r["page"]]
    assert with_page and all(medicine_page.shows_something(r) for r in with_page)
    empty = [r for r in rows if not r["page"] and r["approved_anywhere"] and r["n_diseases"]]
    assert record["pages_empty"] == str(len([r for r in rows if not r["page"] and r["approved_anywhere"]
                                             and r["id"] in json.loads(MP2.DEFAULT_ADDRESSES.read_text())["slugs"]]))
    for r in empty:  # on a disease page only where the medicine page draws nothing
        assert set(r["diseases"]) <= {"narrower", "wider_group", "red"}, r["id"]


def test_an_empty_medicine_answers_404_and_its_ids_do_not_redirect(site, built):
    lite = sqlite3.connect(built["medicines"])
    empty = lite.execute("select id from medicine where page = '' and approved_anywhere = 1").fetchall()
    lite.close()
    slugs = json.loads(MP2.DEFAULT_ADDRESSES.read_text())["slugs"]
    pinned = [(i, slugs[i]) for (i,) in empty if i in slugs]
    assert pinned
    for medicine_id, slug in pinned[:40]:
        for address in (slug, medicine_id):
            r = site.get(f"/medicine/{address}")
            assert r.status_code == 404 and W131 in r.text, address


def _links_of_every_disease_page(client, slugs):
    found = {}
    for slug in slugs:
        for view in helper.VIEWS:
            r = client.get(f"/disease/{slug}{view}")
            assert r.status_code == 200, (slug, view)
            for medicine_slug in MEDICINE_LINK.findall(r.text):
                found.setdefault(medicine_slug, set()).add(slug)
    return found


def test_no_disease_page_links_to_an_empty_medicine_page(site, built):
    """Every disease page in the build, every view: each /medicine/ link answers 200 with a page
    that shows something. The links the browser adds (/api/medicine-links) too."""
    disease_slugs = [s for _i, s in helper.proof_slugs()]
    links = _links_of_every_disease_page(site, disease_slugs)
    assert len(links) > 100
    for disease_id, slug in helper.proof_slugs():
        links_api = site.get(f"/api/medicine-links?disease_id={disease_id}").json()["names"]
        for medicine_slug in links_api.values():
            links.setdefault(medicine_slug, set()).add(slug)
    medicines = medicine_page.Medicines.open(built["medicines"])
    for medicine_slug, on in sorted(links.items()):
        r = site.get(f"/medicine/{medicine_slug}")
        assert r.status_code == 200, (medicine_slug, sorted(on))
        assert medicine_page.shows_something(medicines.by_slug(medicine_slug)), (medicine_slug, sorted(on))


def test_an_empty_medicine_s_name_is_plain_text_on_its_disease_page(site, built):
    lite = sqlite3.connect(built["medicines"])
    empty = {i for (i,) in lite.execute("select id from medicine where page = '' and approved_anywhere = 1 "
                                        "and n_diseases > 0")}
    lite.close()
    pages = disease_page.Pages.open(built["pages"])
    seen = 0
    for disease_id, slug in helper.proof_slugs():
        facts = pages.by_slug(slug)["facts"]
        for key in ("approved", "narrower", "wider_group"):
            for card in facts.get(key) or []:
                if card["id"] not in empty:
                    continue
                seen += 1
                r = site.get(f"/disease/{slug}?tab=approved&order=az")
                names = re.findall(r'(?s)<h3 data-slot="medicine-name"[^>]*>(.*?)</h3>', r.text)
                assert disease_page.esc(card["medicine"]) in names, (slug, card["id"])
    if empty:
        assert seen


# ------------------------------------------------------- the full build

FULL_PAGES = ROOT / "moonlight" / "pages.sqlite"
FULL_MEDICINES = ROOT / "moonlight" / "medicines.sqlite"


@pytest.mark.skipif(not (FULL_PAGES.is_file() and FULL_MEDICINES.is_file()),
                    reason="the full build's files are not here (the Dockerfile makes them)")
def test_every_disease_page_of_the_full_build_links_only_to_pages_with_something():
    """Every disease page of the full build, drawn by the server's own render with the links on
    (as api.disease draws it), plus the names /api/medicine-links gives its script: every
    /medicine/ address named has a page that shows something."""
    pages = disease_page.Pages.open(FULL_PAGES)
    medicines = medicine_page.Medicines.open(FULL_MEDICINES)
    links = medicines.indexable_links()  # ticket LINK1: the same set the server gives a disease page
    slugs = [r["slug"] for r in pages._all("select slug from page where slug is not null order by id")]
    bad, named = [], set()
    for slug in slugs:
        row = pages.by_slug(slug)
        page = disease_page.render(row, pages.record, medicine_links=links)
        found = set(MEDICINE_LINK.findall(page))
        cards = [card for key in ("approved", "narrower", "wider_group", "being_studied", "more_in_trials",
                                  "new_in_trials") for card in row["facts"].get(key) or []]
        found |= set(medicines.names_on(row["id"], cards).values())
        named |= found
        for medicine_slug in found:
            medicine = medicines.by_slug(medicine_slug)
            if medicine is None or not medicine_page.shows_something(medicine):
                bad.append((slug, medicine_slug))
    assert len(slugs) > 10000 and named and not bad, bad[:20]
