"""Ticket EMP1b. A medicine page with a no-regulator disease that is not a wide group is listed.

MAIN 8, 5 Dec (Shreshth chose to list these medicines):
  - Listed: at least one main-list Approved card, OR at least one disease in
    the no-regulator box that is not a wide group (K1 A: a wide group never
    counts toward listing). left_out.json follows its existing rule.
  - The Approved tab count stays main-list only.
  - A page with no main-list disease, listed or not: title "{name} | Moonlight",
    no description, no new words. Structured data: name, other names and
    address only.
  - When the main Approved list is empty and the no-regulator box has
    entries, the box starts open and the page opens on the Approved tab.

The real case: cilnidipine, alprenolol and bepridil. Each sits in the
no-regulator box of cardiovascular disorder (a wide group: a top group in the
database) and only bepridil sits nowhere else; cilnidipine and alprenolol are
also in hypertensive disorder's. The two pages are their real rows of the full
build's pages.sqlite (release 26.09), in tests/fixtures/emp1/. They are put
through the medicines build's own invert(), rows_for() and write_rows() with a
tiny copy holding the medicines, then read back as the server reads them.

No network.
"""

import gzip
import json
import pathlib
import re
import sqlite3
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)
import test_medicine_pages_med3 as med3  # noqa: E402

from moonlight import api, disease_index, medicine_page, ot_copy, version  # noqa: E402

pytestmark = helper.MARKS

MP2, P4 = med3.MP2, helper.P4
FIX = helper.ROOT / "tests" / "fixtures" / "emp1"
element, text_of, cards_in, opening_tag = med3.element, med3.text_of, med3.cards_in, med3.opening_tag
NO_REGULATOR_TITLE = "The database lists these as approved, but gives no regulator record for them."
CILNIDIPINE, ALPRENOLOL, BEPRIDIL, NOTHINGOL = "CHEMBL452076", "CHEMBL266195", "CHEMBL1008", "CHEMBL999999"
CARDIOVASCULAR, HYPERTENSIVE = "MONDO_0004995", "MONDO_0005044"
SLUGS = {CILNIDIPINE: "cilnidipine", ALPRENOLOL: "alprenolol", BEPRIDIL: "bepridil", NOTHINGOL: "nothingol"}
RECORD = {"release": "26.09", "copy_built": "2026-11-20T00:00:00Z", "trials_checked": "2026-12-03"}


def _page(name):
    row = json.loads(gzip.decompress((FIX / name).read_bytes()))
    return row["id"], row["slug"], row["name"], row["level"], row["facts"]


@pytest.fixture(scope="module")
def medicines(tmp_path_factory):
    folder = tmp_path_factory.mktemp("emp1b")
    copy = med3._tiny_copy(folder / "copy.sqlite", [
        (CILNIDIPINE, "CILNIDIPINE", "APPROVAL", None, []), (ALPRENOLOL, "ALPRENOLOL", "APPROVAL", None, []),
        (BEPRIDIL, "BEPRIDIL", "APPROVAL", None, []), (NOTHINGOL, "NOTHINGOL", "APPROVAL", None, [])])
    lite = sqlite3.connect(copy)  # cardiovascular disorder is a top group of the database, as in the real copy
    lite.execute("insert into disease(id, name, therapeutic_areas) values (?, ?, ?)",
                 (HYPERTENSIVE, "hypertensive disorder", json.dumps([CARDIOVASCULAR])))
    lite.commit()
    lite.close()
    found = MP2.invert([_page("cardiovascular_disorder_page.json.gz"), _page("hypertensive_disorder_page.json.gz")])
    rows = MP2.rows_for(found, ot_copy.Copy(copy), [], [], addresses=SLUGS)
    rows = {i: r for i, r in rows.items() if i in SLUGS}  # the pages' other medicines are not in the tiny copy
    out = folder / "medicines.sqlite"
    MP2.write_rows(out, rows, RECORD)
    return medicine_page.Medicines.open(out)


@pytest.fixture
def client(medicines, monkeypatch):
    monkeypatch.setattr(api, "_medicines", medicines)
    monkeypatch.setattr(api, "_medicine_index", medicine_page.index_of(medicines))
    monkeypatch.setattr(version, "FINGERPRINT", helper.FIXED_FINGERPRINT)
    monkeypatch.setenv("MEDICINE_PAGES_ENABLED", "1")
    yield TestClient(api.app, follow_redirects=False)
    api.forget_answers()


# ------------------------------------------------------------------ cilnidipine

def test_cilnidipine_is_listed_shows_hypertension_in_the_box_and_is_in_the_sitemap(medicines, client):
    row = medicines.by_slug("cilnidipine")
    assert row["page"] == "full" and row["page_listed"] == 1 and medicine_page.is_listed(row)
    r = client.get("/medicine/cilnidipine")
    assert r.status_code == 200 and "x-robots-tag" not in r.headers
    page = r.text
    assert '<meta name="robots" content="index">' in page
    box = element(page, "no-regulator-box")
    assert " open" in opening_tag(page, "no-regulator-box")  # the main list is empty: the box starts open
    assert text_of(box).startswith(f"{NO_REGULATOR_TITLE} (2) Tap to close")
    assert '<a href="/disease/hypertensive-disorder">Hypertensive disorder</a>' in box
    assert '<a href="/disease/cardiovascular-disorder">Cardiovascular disorder</a>' in box
    # It opens on the Approved tab, and the tab and tile count the main list only.
    assert "hidden" not in opening_tag(page, "panel-approved")
    assert "hidden" in opening_tag(page, "panel-trials")
    assert text_of(element(page, "tab-approved")) == "Approved (0)"
    assert text_of(element(page, "tiles")).startswith("0 diseases it is approved for")
    # In the sitemap, on /medicines and on its letter page.
    assert f"<loc>{medicine_page.SITE}/medicine/cilnidipine</loc>" in medicine_page.sitemap_text(medicines)
    assert "cilnidipine" in [x["slug"] for x in medicine_page.listed_rows(medicines)]
    letter = client.get("/medicines/c")
    assert letter.status_code == 200 and 'href="/medicine/cilnidipine"' in letter.text


def test_cilnidipine_s_title_is_plain_and_its_description_is_meds2_s(medicines, client):
    # MEDS2 (Kashish, 10 Dec) changed this test: a listed page with only a no-regulator box now has a description.
    row = medicines.by_slug("cilnidipine")
    words = ("Cilnidipine: the database lists it as approved for 2 diseases, but gives no regulator record for them. "
             "Source: Open Targets. Not medical advice.")
    assert medicine_page.title_and_description(row) == ("Cilnidipine | Moonlight", words)
    page = client.get("/medicine/cilnidipine").text
    assert "<title>Cilnidipine | Moonlight</title>" in page
    assert f'<meta name="description" content="{words}">' in page
    assert "approved for 0" not in page


def test_cilnidipine_s_structured_data_is_its_name_other_names_and_address_only(medicines):
    row = medicines.by_slug("cilnidipine")
    canonical = "https://example.org/medicine/cilnidipine"
    block = medicine_page.structured_data(row, canonical)
    data = json.loads(re.search(r"(?s)<script type=\"application/ld\+json\">(.*?)</script>", block).group(1))
    assert data == {"@context": "https://schema.org", "@type": "MedicalWebPage", "url": canonical,
                    "about": {"@type": "MedicalEntity", "name": "Cilnidipine", "url": canonical}}


def test_alprenolol_is_listed_too(medicines):
    assert medicines.by_slug("alprenolol")["page_listed"] == 1


# --------------------------------------------------------------------- bepridil

def test_bepridil_only_in_a_wide_group_s_box_stays_unlisted(medicines, client):
    row = medicines.by_slug("bepridil")
    assert row["extra"]["wide_groups"] == [CARDIOVASCULAR]
    assert row["page"] == "full" and row["page_listed"] == 0 and not medicine_page.is_listed(row)
    r = client.get("/medicine/bepridil")
    assert r.status_code == 200 and r.headers["x-robots-tag"] == "noindex"
    assert "/medicine/bepridil</loc>" not in medicine_page.sitemap_text(medicines)
    assert "bepridil" not in [x["slug"] for x in medicine_page.listed_rows(medicines)]
    box = element(r.text, "no-regulator-box")  # still shown, open, on the Approved tab
    assert " open" in opening_tag(r.text, "no-regulator-box") and "cardiovascular-disorder" in box
    assert "hidden" not in opening_tag(r.text, "panel-approved")  # not New clues (DS1 item 2, as changed)
    assert medicine_page.title_and_description(row) == ("Bepridil | Moonlight", None)
    assert medicine_page.structured_data(row, "https://example.org/medicine/bepridil") == ""


# ------------------------------------------------------------ nothing at all

def test_a_medicine_with_nothing_at_all_still_404s(medicines, client):
    assert medicines.by_slug("nothingol") is None
    r = client.get("/medicine/nothingol")
    assert r.status_code == 404 and "Moonlight has no page for this medicine." in r.text
    assert client.get(f"/medicine/{NOTHINGOL}").status_code == 404


# ----------------------------------------------------- the rule, made-up rows

def _entry(disease_id, slug, name):
    return med3._entry(disease_id, slug, name)


def _row(approved=(), no_regulator=(), trials=(), wide=()):
    row = med3._row(approved=approved, trials=trials, wide=wide)
    row["diseases"]["no_regulator"] = list(no_regulator)
    return row


def test_the_listing_rule():
    exact, group = _entry("MONDO_1", "one", "asthma"), _entry("MONDO_9", "wide", "wide group")
    assert medicine_page.is_listed(_row(approved=[exact]))
    assert medicine_page.is_listed(_row(no_regulator=[exact]))
    assert not medicine_page.is_listed(_row(no_regulator=[group], wide=["MONDO_9"]))
    assert medicine_page.is_listed(_row(no_regulator=[group, exact], wide=["MONDO_9"]))
    assert not medicine_page.is_listed(_row(approved=[group], wide=["MONDO_9"]))  # K1 A, as before
    assert not medicine_page.is_listed(_row(trials=[exact]))
    short = _row(no_regulator=[exact])
    short["page"] = medicine_page.SHORT
    assert not medicine_page.is_listed(short)


B1_WORDS = ("Testamab: the database lists it as approved for 1 disease, but gives no regulator record for it. "
            "Source: Open Targets. Not medical advice.")  # MEDS2 (Kashish, 10 Dec): the one row that gets a description


@pytest.mark.parametrize("row,description", [
    (_row(no_regulator=[_entry("MONDO_1", "one", "asthma")]), B1_WORDS),  # listed, no main-list disease
    (_row(no_regulator=[_entry("MONDO_9", "wide", "wide group")], wide=["MONDO_9"]), None),  # unlisted
    (_row(approved=[_entry("MONDO_9", "wide", "wide group")], wide=["MONDO_9"]), None),  # only a wide group
    (_row(trials=[_entry("MONDO_1", "one", "asthma")]), None),  # only In trials
])
def test_no_main_list_disease_never_crashes_and_gets_the_plain_title(row, description):
    assert medicine_page.title_and_description(row) == ("Testamab | Moonlight", description)
    page = medicine_page.render(row, RECORD, with_structured_data=True)
    assert "<title>Testamab | Moonlight</title>" in page
    assert ('<meta name="description"' in page) == bool(description)
    assert '"codeValue"' not in page


def test_the_box_is_folded_when_the_main_list_has_a_card():
    page = medicine_page.render(_row(approved=[_entry("MONDO_1", "one", "asthma")],
                                     no_regulator=[_entry("MONDO_2", "two", "gout")]), RECORD)
    assert " open" not in opening_tag(page, "no-regulator-box")
    assert "Tap to open" in text_of(element(page, "no-regulator-box"))


def test_a_page_with_a_main_list_card_keeps_its_title_description_and_code():
    row = _row(approved=[_entry("MONDO_1", "one", "asthma")], no_regulator=[_entry("MONDO_2", "two", "gout")])
    title, description = medicine_page.title_and_description(row)
    assert title == "Testamab: approvals, trials and proteins | Moonlight"
    assert description.startswith("Testamab is approved for asthma, and in trials for 0")
    assert '"codeValue": "CHEMBL1"' in medicine_page.structured_data(row, "https://example.org/m")


# --------------------------------- filing odd names (MAIN 8, 5 Dec: B + C)

@pytest.mark.parametrize("name,key,section", [
    ("(+)-PENTAZOCINE", "P", "Pe"), ("(+/-)NICOTINE", "N", "Ni"), ("(+)-TRANYLCYPROMINE", "T", "Tr"),
    (".ALPHA.1-PROTEINASE Inhibitor Human", "P", "Pr"),
])
def test_a_name_with_leading_punctuation_is_filed_under_its_first_letter(name, key, section):
    assert disease_index.letter_of(name) == key
    assert disease_index.two_letter_key(name) == section


@pytest.mark.parametrize("name,key", [
    ("beta-thalassemia", "B"), ("alpha 1-antitrypsin deficiency", "A"), ("3-methylglutaconic aciduria", "0-9"),
    ("Éclampsia", "E"), ("C3 glomerulonephritis", "C"),
])
def test_a_name_that_starts_with_a_letter_or_digit_is_filed_as_before(name, key):
    assert disease_index.letter_of(name) == key


def test_nothing_left_after_the_prefixes_is_still_refused():
    assert disease_index.letter_of("(+)-") is None and disease_index.letter_of("") is None


def test_an_odd_name_sorts_by_its_filing_name_inside_its_letter():
    index = disease_index.Index([{"slug": "pa", "name": "Paracetamol"}, {"slug": "pe", "name": "(+)-PENTAZOCINE"},
                                 {"slug": "pi", "name": "Pindolol"}], "26.09")
    assert [r["slug"] for r in index.groups["P"]] == ["pa", "pe", "pi"]


def test_a_name_that_starts_with_a_letter_or_digit_is_never_changed_by_the_filing_rule():
    """So the disease index stays byte for byte as it was: every disease name starts with one.
    (The full build's diseases.json is compared before and after in the PR's report.)"""
    for name in ("beta-thalassemia", "Alpha-mannosidosis", "1-alpha hydroxylase deficiency", "C3 glomerulopathy",
                 "Ödema", "gamma heavy chain disease", "Delta-storage pool disease"):
        assert disease_index.filing_name(name) == name


# ------------------------------------------------------------- the build guard

LISTED = [{"slug": "alpha", "name": "Alpha"}, {"slug": "beta", "name": "Beta"}]
SITEMAP = ["/medicines", "/medicines/a", "/medicines/b", "/medicine/alpha", "/medicine/beta"]


def test_the_build_guard_passes_a_whole_index_and_sitemap():
    MP2.check_listing(LISTED, SITEMAP, full_pages=2)


def test_the_build_guard_fails_when_the_index_cannot_be_built():
    with pytest.raises(MP2.BuildError, match="index"):
        MP2.check_listing(LISTED + [{"slug": "odd", "name": "(+)-"}], SITEMAP + ["/medicine/odd"], full_pages=3)


def test_the_build_guard_fails_when_the_sitemap_is_empty_or_shorter_than_the_listed_pages():
    with pytest.raises(MP2.BuildError, match="sitemap"):
        MP2.check_listing(LISTED, [], full_pages=2)
    with pytest.raises(MP2.BuildError, match="sitemap"):
        MP2.check_listing(LISTED, SITEMAP[:-1], full_pages=2)


def test_the_build_guard_fails_when_nothing_is_listed_but_full_pages_exist():
    with pytest.raises(MP2.BuildError, match="nothing is listed"):
        MP2.check_listing([], [], full_pages=5)
    MP2.check_listing([], [], full_pages=0)  # an empty build of nothing is not a shrunk index


def test_the_build_runs_the_guard(medicines, tmp_path, monkeypatch):
    """build() calls check_listing on the file it wrote, and leaves no file when it fails."""
    called = []
    monkeypatch.setattr(MP2, "check_listing", lambda rows, paths, full_pages: called.append(
        (len(rows), len(paths), full_pages)))
    MP2.guard_file(medicines.path)
    assert called and called[0][0] == len(medicine_page.listed_rows(medicines))
    bad = tmp_path / "bad.sqlite"
    bad.write_bytes(medicines.path.read_bytes())
    monkeypatch.setattr(MP2, "check_listing", lambda *a, **k: (_ for _ in ()).throw(MP2.BuildError("index")))
    with pytest.raises(MP2.BuildError):
        MP2.guard_file(bad)
    assert not bad.exists()


# ------------------------------------- DS1 item 2, changed by MAIN 8 (5 Dec)

def _opened(page):
    return re.search(r'<a class="tab[^"]* on" id="tab-(\w+)"', page).group(1)


@pytest.mark.parametrize("given,wanted", [
    ({"no_regulator": [_entry("MONDO_1", "one", "asthma")]}, "approved"),  # box only: Approved, box open
    ({"no_regulator": [_entry("MONDO_1", "one", "asthma")], "trials": [_entry("MONDO_2", "two", "gout")]},
     "approved"),
    ({"trials": [_entry("MONDO_2", "two", "gout")]}, "trials"),  # DS1's trial-only page, unchanged
    ({}, "clues"),  # nothing on Approved, in the box or on In trials: New clues, unchanged
])
def test_the_page_opens_on_in_trials_only_when_approved_is_0_and_the_box_is_empty(given, wanted):
    page = medicine_page.render(_row(**given), RECORD)
    assert _opened(page) == wanted
    assert "hidden" not in opening_tag(page, f"panel-{wanted}")
    if "no_regulator" in given:
        assert " open" in opening_tag(page, "no-regulator-box")
