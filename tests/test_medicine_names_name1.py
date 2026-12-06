"""Ticket NAME1: a medicine's plain name, without a water-form word at the end.

MAIN 9's ruling: guard one is the folded-form check only (the copy keeps no medicine synonyms);
OCTAHYDRATE is added; the two comma names stay; the keep list holds Chloral Hydrate and Terpin
Hydrate. Nothing here touches the network.
"""

import json
import pathlib
import re
import sqlite3
import sys

import pytest
from fastapi.testclient import TestClient

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests" / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import api, disease_page, explain, medicine_names, medicine_page, one_search, ot_copy  # noqa: E402
from moonlight.engine import ApprovedMedicine, TrialMedicine  # noqa: E402
from moonlight.rank import Clue  # noqa: E402
from moonlight.records import Disease, Medicine, MedicineForm, Path, Target  # noqa: E402

P4 = helper.P4
MP2 = helper.load_script("build_medicines")
NAMES = helper.load_script("build_medicine_names")
slugify = MP2.slugify  # the disease slug rule, as the medicines use it
TACROLIMUS, TACROLIMUS_FORM = "CHEMBL269732", "CHEMBL3989887"
CHLORAL, TERPIN_HYDRATE = "CHEMBL455917", "CHEMBL2105614"


def page(name, slug, forms=()):
    return {"name": name, "slug": slug, "forms": [name, *forms]}


# --------------------------------------------------------------------- the rule

@pytest.mark.parametrize("name, plain", [
    ("Tacrolimus Anhydrous", "Tacrolimus"),
    ("TACROLIMUS ANHYDROUS", "TACROLIMUS"),
    ("Upadacitinib Hemihydrate", "Upadacitinib"),
    ("Odevixibat Sesquihydrate", "Odevixibat"),
    ("Zanamivir Hydrate", "Zanamivir"),
    ("Strontium Chloride Hexahydrate", "Strontium Chloride"),
    ("Ouabain Octahydrate", "Ouabain"),  # MAIN 9 added it
    ("Sodium Pentaborate Pentahydrate", "Sodium Pentaborate"),
])
def test_a_water_form_word_that_is_the_last_whole_word_is_taken_off(name, plain):
    assert medicine_names.plain_of(name) == plain


@pytest.mark.parametrize("name", [
    "Hydrate",  # nothing before it
    "Anhydrous Tacrolimus",  # not the last word
    "Magnesium Lactate Dihydrate, L-",  # not the last word
    "Naloxone Hydrochloride",  # a salt: FOLD1's job, never touched here
    "Tacrolimus Anhydrousx",  # not a whole word
    "Aluminum Chlorohydrate",  # a salt name, not a water word
    "Chlorhexidine Gluconate",
])
def test_anything_else_is_left_as_it_is(name):
    assert medicine_names.plain_of(name) is None


def test_the_words_are_the_ticket_s_eleven_and_octahydrate():
    assert medicine_names.WORDS == (
        "Anhydrous", "Hydrate", "Hemihydrate", "Sesquihydrate", "Monohydrate", "Dihydrate", "Trihydrate",
        "Tetrahydrate", "Pentahydrate", "Hexahydrate", "Heptahydrate", "Octahydrate")


def test_a_name_that_passes_every_guard_changes_and_its_address_moves():
    found = medicine_names.decide({TACROLIMUS: page("Tacrolimus Anhydrous", "tacrolimus-anhydrous", ["Tacrolimus"])},
                                  {}, slugify)
    assert found["renamed"] == {TACROLIMUS: {"database_name": "Tacrolimus Anhydrous", "name": "Tacrolimus",
                                             "old_slug": "tacrolimus-anhydrous", "slug": "tacrolimus"}}
    assert found["kept"] == [] and found["collisions"] == []


# ------------------------------------------------------------------ guard one

def test_guard_one_keeps_a_name_no_folded_form_already_has():
    found = medicine_names.decide({CHLORAL: page("Chloral Hydrate", "chloral-hydrate", ["Something Else"])},
                                  {}, slugify)
    assert found["renamed"] == {}
    assert found["kept"] == [{"id": CHLORAL, "database_name": "Chloral Hydrate", "plain_name": "Chloral",
                              "reason": medicine_names.KEPT_NO_FORM}]


def test_guard_one_does_not_count_the_medicine_s_own_name():
    found = medicine_names.decide({"CHEMBL1": page("Fakemab Anhydrous", "fakemab-anhydrous")}, {}, slugify)
    assert found["renamed"] == {} and found["kept"][0]["reason"] == medicine_names.KEPT_NO_FORM


def test_a_comma_before_the_word_keeps_the_name():
    found = medicine_names.decide({"CHEMBL5314358": page("LACTOSE, Anhydrous", "lactose-anhydrous", ["LACTOSE"])},
                                  {}, slugify)
    assert found["renamed"] == {} and found["kept"][0]["reason"] == medicine_names.KEPT_COMMA


# ------------------------------------------------------------------ guard two

def test_guard_two_the_keep_list_wins_even_when_guard_one_passes():
    found = medicine_names.decide({TERPIN_HYDRATE: page("Terpin Hydrate", "terpin-hydrate", ["Terpin"])},
                                  {TERPIN_HYDRATE: "the name it is known by"}, slugify)
    assert found["renamed"] == {}
    assert found["kept"][0]["reason"] == f"{medicine_names.KEPT_BY_HAND}: the name it is known by"


def test_the_keep_list_holds_chloral_hydrate_and_terpin_hydrate_each_with_a_reason():
    kept = medicine_names.read_kept()
    assert {CHLORAL, TERPIN_HYDRATE} <= set(kept)
    assert all(reason.strip() and "\n" not in reason for reason in kept.values())
    assert medicine_names.read_kept_names()[CHLORAL] == "Chloral Hydrate"


# ------------------------------------------------------------------ collisions

def test_two_medicines_that_strip_to_the_same_name_neither_changes():
    found = medicine_names.decide({
        "CHEMBL1": page("Fakeol Anhydrous", "fakeol-anhydrous", ["Fakeol"]),
        "CHEMBL2": page("Fakeol Monohydrate", "fakeol-monohydrate", ["Fakeol"]),
    }, {}, slugify)
    assert found["renamed"] == {}
    assert [c["id"] for c in found["collisions"]] == ["CHEMBL1", "CHEMBL2"]
    assert all("strips to the same name" in c["reason"] for c in found["collisions"])


def test_a_plain_address_that_is_another_medicine_s_page_does_not_change():
    found = medicine_names.decide({
        "CHEMBL1": page("Fakeol Anhydrous", "fakeol-anhydrous", ["Fakeol"]),
        "CHEMBL9": page("Other Medicine", "fakeol"),  # pinned at the plain address already
    }, {}, slugify)
    assert found["renamed"] == {}
    assert found["collisions"][0]["id"] == "CHEMBL1"
    assert "/medicine/fakeol already belongs to CHEMBL9" in found["collisions"][0]["reason"]


def test_a_plain_name_another_medicine_shows_does_not_change():
    found = medicine_names.decide({
        "CHEMBL1": page("Fakeol Anhydrous", "fakeol-anhydrous", ["Fakeol"]),
        "CHEMBL9": page("Fakeol-Plus", "fakeol-plus", ["FAKEOL"]),  # one of its forms has the name
    }, {}, slugify)
    assert found["renamed"] == {}
    assert "already a name on the page of CHEMBL9" in found["collisions"][0]["reason"]


# ------------------------------------------------------------- the pinned file

def test_the_pinned_names_and_addresses_agree():
    pinned = json.loads((ROOT / "moonlight" / "medicine_names.json").read_text(encoding="utf-8"))
    slugs = json.loads(MP2.DEFAULT_ADDRESSES.read_text(encoding="utf-8"))["slugs"]
    assert pinned["words"] == list(medicine_names.WORDS)
    assert pinned["renamed"][TACROLIMUS] == {"database_name": "Tacrolimus Anhydrous", "name": "Tacrolimus",
                                             "old_slug": "tacrolimus-anhydrous", "slug": "tacrolimus"}
    for medicine_id, change in pinned["renamed"].items():
        assert slugs[medicine_id] == change["slug"] == slugify(change["name"])
        assert change["name"] == medicine_names.plain_of(change["database_name"])
        assert change["old_slug"] not in slugs.values()  # the old address is nobody's page
    assert len(set(slugs.values())) == len(slugs)
    kept = {row["id"] for row in pinned["kept"]}
    assert CHLORAL in kept and not kept & set(pinned["renamed"])
    assert {"CHEMBL5314358", "CHEMBL1060"} <= kept  # the two comma names (MAIN 9)


def test_the_list_in_docs_carries_every_rename_kept_name_and_collision():
    pinned = json.loads((ROOT / "moonlight" / "medicine_names.json").read_text(encoding="utf-8"))
    doc = (ROOT / "docs" / "NAME1_renames.md").read_text(encoding="utf-8")
    for medicine_id, change in pinned["renamed"].items():
        assert (f"| {medicine_id} | {change['database_name']} | {change['name']} | "
                f"/medicine/{change['old_slug']} | /medicine/{change['slug']} |") in doc
    for row in pinned["kept"] + pinned["collisions"]:
        assert f"| {row['id']} | {row['database_name']} |" in doc
    assert "Terpin Hydrate" in doc


def test_shown_is_by_id_never_by_name():
    assert medicine_names.shown(TACROLIMUS, "TACROLIMUS ANHYDROUS") == "Tacrolimus"
    assert medicine_names.shown("CHEMBL0", "Tacrolimus Anhydrous") == "Tacrolimus Anhydrous"
    assert medicine_names.shown(CHLORAL, "Chloral Hydrate") == "Chloral Hydrate"
    assert medicine_names.old_slugs()["tacrolimus-anhydrous"] == TACROLIMUS


# ------------------------------------------------- the cards on a disease page

def _form(drug_id, name, parent=None):
    return MedicineForm(id=drug_id, name=name, best_stage="APPROVAL", parent_id=parent)


def test_cards_show_the_plain_name_and_the_other_forms():
    approved = api._approved_json(ApprovedMedicine(
        id=TACROLIMUS, name="TACROLIMUS ANHYDROUS", forms=("TACROLIMUS ANHYDROUS", "TACROLIMUS"),
        clue=None, listed_sources=()))
    assert approved["medicine"] == "Tacrolimus"
    assert approved["forms"] == ["Tacrolimus"]  # MAIN 9: the database name shows only on its own page
    box = api._more_in_trials_json(TrialMedicine(id=TACROLIMUS, name="TACROLIMUS ANHYDROUS",
                                                 forms=("TACROLIMUS ANHYDROUS",), stage="PHASE_2", sources=()))
    assert box["medicine"] == "Tacrolimus"
    medicine = Medicine(name="TACROLIMUS ANHYDROUS",
                        forms=[_form(TACROLIMUS, "TACROLIMUS ANHYDROUS"),
                               _form(TACROLIMUS_FORM, "TACROLIMUS", TACROLIMUS)])
    target = Target(id="ENSG00000088832", symbol="FKBP1A", name="FKBP prolyl isomerase 1A", score=0.5)
    disease = Disease(id="MONDO_0004980", name="atopic eczema")
    clue = Clue(paths=(Path(medicine=medicine, target=target, disease=disease,
                                                action_types=("INHIBITOR",), score=0.5, sources=()),))
    facts = explain.facts_for(clue, disease)
    assert facts["medicine"]["name"] == "Tacrolimus"  # the card and what Gemini is handed
    assert facts["medicine"]["forms"] == ["Tacrolimus"]  # MAIN 9: Gemini is not handed the database name


# ------------------------------------- the medicine page: build, address, sitemap, search

def _tiny_copy(path):
    lite = sqlite3.connect(path)
    lite.executescript(P4.ot_copy_schema()["tables"])
    lite.execute("insert into meta values ('release', '26.09')")
    lite.executemany("insert into drug values (?,?,?,?,?)", [
        (TACROLIMUS, "TACROLIMUS ANHYDROUS", "APPROVAL", None, json.dumps([TACROLIMUS_FORM])),
        (TACROLIMUS_FORM, "TACROLIMUS", "APPROVAL", TACROLIMUS, "[]"),
        (CHLORAL, "CHLORAL HYDRATE", "APPROVAL", None, "[]")])
    lite.commit()
    lite.close()
    return path


def _card(medicine_id, name, forms):
    return {"id": medicine_id, "medicine": name, "forms": forms, "proteins": [], "reports": 1, "source": None}


@pytest.fixture
def tiny(tmp_path, monkeypatch):
    copy = _tiny_copy(tmp_path / "c.sqlite")
    pages = [("MONDO_0004980", "atopic-eczema", "atopic eczema", "listed", {"approved": [
        _card(TACROLIMUS, "Tacrolimus", ["Tacrolimus Anhydrous", "Tacrolimus"]),
        _card(CHLORAL, "Chloral Hydrate", ["Chloral Hydrate"])]})]
    addresses = {TACROLIMUS: "tacrolimus", CHLORAL: "chloral-hydrate"}  # as pinned
    problems = []
    rows = MP2.rows_for(MP2.invert(pages), ot_copy.Copy(copy), [], [], problems, addresses=addresses)
    out = tmp_path / "m.sqlite"
    MP2.write_rows(out, rows, {"release": "26.09"})
    medicines = medicine_page.Medicines.open(out)
    monkeypatch.setattr(api, "_medicines", medicines)
    monkeypatch.setattr(api, "_medicine_index", medicine_page.index_of(medicines))
    monkeypatch.setenv("MEDICINE_PAGES_ENABLED", "1")
    return {"rows": rows, "medicines": medicines, "problems": problems,
            "site": TestClient(api.app, follow_redirects=False)}


def test_the_built_row_has_the_plain_name_its_database_name_and_every_form(tiny):
    row = tiny["rows"][TACROLIMUS]
    assert row["name"] == "Tacrolimus" and row["slug"] == "tacrolimus"
    assert row["extra"]["database_name"] == "Tacrolimus Anhydrous"
    assert row["forms"] == ["Tacrolimus Anhydrous", "Tacrolimus"]
    assert tiny["rows"][CHLORAL]["name"] == "Chloral Hydrate" and "database_name" not in tiny["rows"][CHLORAL]["extra"]
    assert tiny["problems"] == []  # the cards and the row carry the same name


def test_the_old_address_answers_with_a_301_to_the_new_one(tiny):
    r = tiny["site"].get("/medicine/tacrolimus-anhydrous")
    assert r.status_code == 301 and r.headers["location"] == "/medicine/tacrolimus"
    r = tiny["site"].get("/medicine/tacrolimus-anhydrous?tab=trials")
    assert r.status_code == 301 and r.headers["location"].startswith("/medicine/tacrolimus?tab=trials")


def test_the_page_shows_the_plain_name_and_one_unsigned_database_name_line(tiny):
    r = tiny["site"].get("/medicine/tacrolimus")
    assert r.status_code == 200
    text = r.text
    assert '<h1 id="medicine-title">Tacrolimus</h1>' in text
    assert text.count("Database name: Tacrolimus Anhydrous") == 1
    assert re.search(r'<p class="database-name" id="database-name"[^>]*>Database name: Tacrolimus Anhydrous</p>', text)
    title = re.search(r"<title>([^<]*)</title>", text).group(1)
    assert "Tacrolimus" in title and "Anhydrous" not in title
    row = tiny["medicines"].by_slug("tacrolimus")
    data = medicine_page.structured_data(row, "https://moonlightclues.com/medicine/tacrolimus")
    about = json.loads(re.search(r">(.*)</script>", data).group(1))["about"]
    assert about["name"] == "Tacrolimus" and "alternateName" not in about  # MAIN 9: its only other form
    assert "UNSIGNED" in (ROOT / "moonlight" / "medicine_page.py").read_text().split(
        "NAME1_DATABASE_NAME =")[1].splitlines()[0]
    other = tiny["site"].get("/medicine/chloral-hydrate").text
    assert 'id="database-name"' not in other


def test_the_sitemap_names_only_the_new_address(tiny):
    paths = re.findall(r"<loc>[^<]*?(/medicine/[^<]+)</loc>", medicine_page.sitemap_text(tiny["medicines"]))
    assert "/medicine/tacrolimus" in paths and "/medicine/tacrolimus-anhydrous" not in paths


def test_the_a_to_z_lists_the_plain_name(tiny):
    listed = {row["slug"]: row for row in medicine_page.listed_rows(tiny["medicines"])}
    assert listed["tacrolimus"]["name"] == "Tacrolimus"
    assert "Tacrolimus Anhydrous" in listed["tacrolimus"]["also_called"]


def test_search_still_finds_the_medicine_by_its_database_name(tiny):
    entries, other = [], {}
    for row in tiny["medicines"]._all("select id, slug, name, forms from medicine where page != ''"):
        entries.append(one_search.Entry("medicine", row["id"], row["slug"], row["name"]))
        other[("medicine", row["id"])] = json.loads(row["forms"])
    names = one_search.Names(entries, other)
    for typed in ("Tacrolimus Anhydrous", "tacrolimus anhydrous", "Tacrolimus"):
        hits = names.search(typed).exact
        assert hits and hits[0].entry.slug == "tacrolimus", typed
    r = tiny["site"].get("/medicines/search", params={"q": "tacrolimus anhydrous"})
    assert r.status_code in (200, 301, 302, 303, 307)
    if r.status_code == 200:
        assert "/medicine/tacrolimus" in r.text and "/medicine/tacrolimus-anhydrous" not in r.text
    else:
        assert r.headers["location"].startswith("/medicine/tacrolimus")


def test_the_script_gives_the_same_answer_when_run_again(tmp_path):
    copy = _tiny_copy(tmp_path / "c.sqlite")
    addresses = tmp_path / "a.json"
    addresses.write_text(json.dumps({"slugs": {TACROLIMUS: "tacrolimus-anhydrous", CHLORAL: "chloral-hydrate"}}))
    out, doc = tmp_path / "n.json", tmp_path / "n.md"
    args = ["--copy", str(copy), "--addresses", str(addresses), "--out", str(out), "--doc", str(doc)]
    assert NAMES.main(args) == 0
    first = (addresses.read_text(), out.read_text(), doc.read_text())
    assert json.loads(first[0])["slugs"] == {TACROLIMUS: "tacrolimus", CHLORAL: "chloral-hydrate"}
    assert list(json.loads(first[1])["renamed"]) == [TACROLIMUS]
    assert NAMES.main(args) == 0
    assert (addresses.read_text(), out.read_text(), doc.read_text()) == first


def test_trials_are_matched_by_the_database_name_and_the_search_link_names_the_shown_name(monkeypatch):
    asked = []

    class Register:
        def for_cards(self, cards, disease_name=None):
            asked.extend(cards)
            return [{"studies": [], "study_total": 9, "trials_checked": "2026-12-01", "newest_start": None,
                     "studies_url": "https://clinicaltrials.gov/search?cond=x&intr=whatever"} for _ in cards]
    monkeypatch.setattr(api, "_trials", Register())
    card = {"id": TACROLIMUS, "medicine": "Tacrolimus", "forms": ["Tacrolimus Anhydrous", "Tacrolimus"]}
    api._add_trials([card], {TACROLIMUS: {"https://clinicaltrials.gov/study/NCT01"}}, "atopic eczema")
    # matched as before NAME1, so the trial rows do not change
    assert asked == [({"https://clinicaltrials.gov/study/NCT01"}, ["Tacrolimus Anhydrous", "Tacrolimus Anhydrous",
                                                                  "Tacrolimus"])]
    # MAIN 9: the register's search names what the card shows
    assert card["studies_url"] == "https://clinicaltrials.gov/search?cond=atopic%20eczema&intr=Tacrolimus"


def test_a_renamed_medicine_s_database_name_shows_only_in_its_database_name_line_and_in_search(tiny, monkeypatch):
    """MAIN 9: after a rename the database name leaks nowhere: not the medicine page (its forms line,
    its title, its picture's words, the structured data, the printed page, which is the same page),
    not the .json answer, not the A to Z, not a card on a disease page or in the API, not what
    Gemini is handed, not llms.txt. It shows in the "Database name:" line, and search finds it."""
    monkeypatch.setenv("STRUCTURED_DATA_ENABLED", "1")
    monkeypatch.setenv("DATA_JSON_ENABLED", "1")
    site, gone = tiny["site"], "anhydrous"

    page = site.get("/medicine/tacrolimus").text
    assert '<script type="application/ld+json">' in page  # the structured data is on the page
    line = re.search(r'<p class="database-name" id="database-name"[^>]*>Database name: Tacrolimus Anhydrous</p>',
                     page).group(0)
    assert page.lower().count(gone) == 1 and gone in line.lower()  # the line, and nothing else

    for address in ("/medicine/tacrolimus.json", "/medicines", "/medicines/t", "/llms.txt"):
        r = site.get(address)
        assert r.status_code == 200 and gone not in r.text.lower(), address

    card = api._approved_json(ApprovedMedicine(
        id=TACROLIMUS, name="TACROLIMUS ANHYDROUS", forms=("TACROLIMUS ANHYDROUS", "TACROLIMUS"),
        clue=None, listed_sources=()))
    box = api._more_in_trials_json(TrialMedicine(id=TACROLIMUS, name="TACROLIMUS ANHYDROUS",
                                                 forms=("TACROLIMUS ANHYDROUS", "TACROLIMUS"),
                                                 stage="PHASE_2", sources=()))
    saved = _card(TACROLIMUS, "Tacrolimus", ["Tacrolimus Anhydrous", "Tacrolimus"])  # a page saved before
    drawn = disease_page._top(saved)
    medicine = Medicine(name="TACROLIMUS ANHYDROUS",
                        forms=[_form(TACROLIMUS, "TACROLIMUS ANHYDROUS"),
                               _form(TACROLIMUS_FORM, "TACROLIMUS", TACROLIMUS)])
    target = Target(id="ENSG00000088832", symbol="FKBP1A", name="FKBP prolyl isomerase 1A", score=0.5)
    disease = Disease(id="MONDO_0004980", name="atopic eczema")
    facts = explain.facts_for(Clue(paths=(Path(medicine=medicine, target=target, disease=disease,
                                                action_types=("INHIBITOR",), score=0.5, sources=()),)), disease)
    for where, text in (("card", json.dumps(card)), ("in trials card", json.dumps(box)),
                        ("disease page card", drawn), ("Gemini's facts", json.dumps(facts)),
                        ("the template text", explain.template_text(facts))):
        assert gone not in text.lower(), where

    r = site.get("/medicines/search", params={"q": "Tacrolimus Anhydrous"})
    assert r.status_code in (200, 301, 302, 303, 307)
    found = r.text if r.status_code == 200 else r.headers["location"]
    assert "/medicine/tacrolimus" in found and "/medicine/tacrolimus-anhydrous" not in found
    names = one_search.Names([one_search.Entry("medicine", row["id"], row["slug"], row["name"])
                              for row in tiny["medicines"]._all("select id, slug, name from medicine")],
                             {("medicine", row["id"]): json.loads(row["forms"])
                              for row in tiny["medicines"]._all("select id, forms from medicine")})
    assert names.search("tacrolimus anhydrous").exact[0].entry.slug == "tacrolimus"
