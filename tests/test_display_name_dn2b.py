"""Ticket DN2b. Medicine pages, protein pages and /api/search use the display name.

DN2 shows "Hereditary ATTR amyloidosis" on the disease page for MONDO_0007100.
The stored name stays "familial amyloid neuropathy", and the address stays
/disease/familial-amyloid-neuropathy. A medicine page and a protein page that
list this disease still printed the stored name. So did /api/search. The
display-names row (unsigned, already on Kashish's sheet) is the name they
print now. A disease with no row is unchanged. No network.
"""

import json
import sqlite3

from fastapi.testclient import TestClient

import chg1_pages  # ticket CHG1: the What changed box names diseases from the change list

from moonlight import api, disease_page, medicine_page, one_search, protein_page

ROOT = __import__("pathlib").Path(__file__).resolve().parent.parent
DISEASE_ID = "MONDO_0007100"
SLUG = "familial-amyloid-neuropathy"
DATABASE_NAME = "familial amyloid neuropathy"
DISPLAY_NAME = "Hereditary ATTR amyloidosis"
OLD_CAPITAL = "Familial amyloid neuropathy"
MS_ID = "MONDO_0005301"
MS_SLUG = "multiple-sclerosis"
MS_DATABASE = "multiple sclerosis"
MS_SHOWN = "Multiple sclerosis"
ADDRESS = "/disease/" + SLUG
MS_ADDRESS = "/disease/" + MS_SLUG
TAFAMIDIS = "CHEMBL2103837"
RECORD = {"release": "26.12", "copy_built": "2026-12-03T00:00:00Z"}


def _entry(disease_id, slug, name):
    return {"disease_id": disease_id, "disease_slug": slug, "disease_name": name,
            "disease_level": "listed",
            "card": {"id": TAFAMIDIS, "medicine": "Tafamidis", "forms": ["Tafamidis"],
                     "proteins": [], "reports": 1, "source": "https://example.org/" + slug}}


def _tafamidis():
    row = medicine_page.row_for_tests(
        id=TAFAMIDIS, slug="tafamidis", name="Tafamidis", forms=["Tafamidis"],
        diseases={"approved": [_entry(DISEASE_ID, SLUG, DATABASE_NAME),
                               _entry(MS_ID, MS_SLUG, MS_DATABASE)]},
        page="full")
    row["clues"] = [
        {"disease_id": DISEASE_ID, "disease_slug": SLUG, "disease_name": DATABASE_NAME,
         "proteins": [{"symbol": "TTR", "direction": "down"}]},
        {"disease_id": MS_ID, "disease_slug": MS_SLUG, "disease_name": MS_DATABASE,
         "proteins": [{"symbol": "TTR", "direction": "unknown"}]},
    ]
    return row


def _pages(path):
    """Two listed pages, named as Open Targets names them. The display list does the rest."""
    lite = sqlite3.connect(path)
    lite.executescript(
        (ROOT / "scripts" / "build_pages.py").read_text(encoding="utf-8").split('SCHEMA = """', 1)[1]
        .split('"""', 1)[0])
    lite.execute("insert into build values ('release', '26.12')")
    rows = [
        (DISEASE_ID, SLUG, DATABASE_NAME, [DISPLAY_NAME, "hATTR"]),
        (MS_ID, MS_SLUG, MS_DATABASE, ["MS", "disseminated sclerosis"]),
    ]
    for disease_id, slug, name, also in rows:
        facts = {"disease": {"id": disease_id, "name": name},
                 "about_disease": {"also_called": also, "description": ""},
                 "left_out": {"not_approved": 0, "unclear_link": 0},
                 "approved": [], "release": "26.12"}
        lite.execute(
            "insert into page (id, slug, level, name, release, corrections, approved_rows, approved_main, "
            "approved_red_main, approved_narrower, approved_wider, approved_red, approved_no_regulator, "
            "trials_tab, clues_main, clues_opposite, proteins_total, facts, proteins) "
            "values (?,?, 'listed', ?, '26.12', 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, ?, '[]')",
            (disease_id, slug, name, json.dumps(facts)))
    lite.commit()
    lite.close()
    return disease_page.Pages.open(path)


def _medicines(path):
    """Tafamidis, approved for both diseases, as medicines.sqlite stores the database name."""
    schema = (ROOT / "scripts" / "build_medicines.py").read_text(encoding="utf-8").split('SCHEMA = """', 1)[1]
    schema = schema.split('"""', 1)[0]
    lite = sqlite3.connect(path)
    lite.executescript(schema)
    lite.execute("insert into build values ('release', '26.12')")
    diseases = {"approved": [_entry(DISEASE_ID, SLUG, DATABASE_NAME),
                             _entry(MS_ID, MS_SLUG, MS_DATABASE)]}
    extra = {"wide_groups": []}
    lite.execute(
        "insert into medicine (id, slug, name, listed, approved_anywhere, withdrawn, type, "
        "n_diseases, n_approved, n_no_regulator, n_narrower, n_wider_group, n_red, n_in_trials, "
        "n_more_in_trials, n_new_in_trials, forms, proteins, withdrawal, diseases, page, "
        "page_listed, extra, clues) values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (TAFAMIDIS, "tafamidis", "Tafamidis", 1, 1, 0, "Small molecule",
         2, 2, 0, 0, 0, 0, 0, 0, 0,
         json.dumps(["Tafamidis"]), json.dumps([{"id": "ENSG00000118271", "direction": "down"}]),
         "{}", json.dumps(diseases), "full", 1, json.dumps(extra), "[]"))
    lite.commit()
    lite.close()
    return medicine_page.Medicines.open(path)


def _link(slug, name):
    return f'<a href="/disease/{slug}">{name}</a>'


def test_the_tafamidis_medicine_page_shows_the_display_name():
    row = _tafamidis()
    page = medicine_page.render(row, RECORD)
    # The address stays the stored slug. The link text, and the description, use the display name.
    assert _link(SLUG, DISPLAY_NAME) in page
    assert OLD_CAPITAL not in page and DATABASE_NAME not in page
    assert f'href="/disease/{SLUG}"' in page
    # The New clues link text, which the page draws from this answer, uses it too.
    clues = medicine_page.clues_answer(row)
    assert [item["disease"] for item in clues["rows"]] == [DISPLAY_NAME, MS_SHOWN]
    assert [item["slug"] for item in clues["rows"]] == [SLUG, MS_SLUG]
    # In trials, when this disease is not already on Approved, the link text is the display name.
    in_trials = medicine_page.row_for_tests(
        id=TAFAMIDIS, slug="tafamidis", name="Tafamidis", forms=["Tafamidis"],
        diseases={"in_trials": [_entry(DISEASE_ID, SLUG, DATABASE_NAME)]}, page="full")
    trials = medicine_page.render(in_trials, RECORD, tab="trials")
    assert f'href="/disease/{SLUG}"' in trials and f'href="/disease/{SLUG}?' not in trials
    assert f"<span>{DISPLAY_NAME}</span>" in trials
    assert OLD_CAPITAL not in trials and DATABASE_NAME not in trials


def test_the_protein_page_lists_the_display_name_and_keeps_the_address(tmp_path):
    pages = _pages(tmp_path / "pages.sqlite")
    medicines = _medicines(tmp_path / "medicines.sqlite")
    row = {"id": "ENSG00000118271", "slug": "ttr", "symbol": "TTR", "name": "transthyretin",
           "sentence": "", "level": "listed",
           "diseases": [(DISEASE_ID, 1, False), (MS_ID, 2, False)],
           "medicines": [(TAFAMIDIS, "down")], "has_clues": True}
    page = protein_page.render(row, RECORD, medicines=medicines, pages=pages)
    diseases = page.split('id="diseases"', 1)[1].split('id="clues"', 1)[0]
    # The linked-disease row wraps the name: <a href="/disease/<slug>"><svg><span>name</span></a>
    assert f'href="/disease/{SLUG}"' in diseases and f"<span>{DISPLAY_NAME}</span>" in diseases
    assert f'href="/disease/{MS_SLUG}"' in diseases and f"<span>{MS_SHOWN}</span>" in diseases
    assert OLD_CAPITAL not in diseases and DATABASE_NAME not in diseases
    medicines_block = page.split('id="medicines"', 1)[1].split('id="diseases"', 1)[0]
    # Ticket R2-PROTEIN: a medicine's "Approved for" names are plain text, not links.
    assert DISPLAY_NAME in medicines_block and _link(SLUG, DISPLAY_NAME) not in medicines_block
    assert MS_SHOWN in medicines_block and _link(MS_SLUG, MS_SHOWN) not in medicines_block
    assert OLD_CAPITAL not in medicines_block and DATABASE_NAME not in medicines_block

    class _Clues:
        def clue_rows(self, protein_id):
            assert protein_id == row["id"]
            return [(DISEASE_ID, [TAFAMIDIS]), (MS_ID, [TAFAMIDIS])]

    answer = protein_page.clues_answer(row, _Clues(), medicines, pages)
    assert [(item["disease"], item["slug"]) for item in answer["rows"]] == [
        (DISPLAY_NAME, SLUG), (MS_SHOWN, MS_SLUG)]


def test_api_search_returns_the_display_name_for_the_old_name(tmp_path, monkeypatch):
    pages = _pages(tmp_path / "pages.sqlite")
    measurements = json.loads((ROOT / "moonlight" / "addresses.json").read_text(encoding="utf-8"))["measurements"]
    names = one_search.Names.build(pages, None, None, measurements)
    monkeypatch.setattr(api, "_pages", pages)
    monkeypatch.setattr(api, "_old_search", names)
    client = TestClient(api.app)
    data = client.get("/api/search", params={"q": "familial amyloid neuropathy"}).json()
    found = [match for match in data["matches"] if match["id"] == DISEASE_ID]
    assert found == [{"id": DISEASE_ID, "name": DISPLAY_NAME}]
    assert DISEASE_ID not in data.get("also_called", {})


def test_a_disease_with_no_display_names_row_is_unchanged(tmp_path, monkeypatch):
    only = medicine_page.row_for_tests(
        id=TAFAMIDIS, slug="tafamidis", name="Tafamidis", forms=["Tafamidis"],
        diseases={"approved": [_entry(MS_ID, MS_SLUG, MS_DATABASE)]}, page="full")
    page = medicine_page.render(only, RECORD)
    assert _link(MS_SLUG, MS_SHOWN) in page
    # CHG1's box can name a disease the change list removed. The cards and the title do not.
    plain = chg1_pages.without_what_changed(page)
    assert DISPLAY_NAME not in plain and OLD_CAPITAL not in plain
    _title, description = medicine_page.title_and_description(only)
    assert description == ("Tafamidis is approved for multiple sclerosis, and in trials for 0, "
                           "according to Open Targets. Not medical advice.")
    pages = _pages(tmp_path / "pages.sqlite")
    measurements = json.loads((ROOT / "moonlight" / "addresses.json").read_text(encoding="utf-8"))["measurements"]
    names = one_search.Names.build(pages, None, None, measurements)
    monkeypatch.setattr(api, "_pages", pages)
    monkeypatch.setattr(api, "_old_search", names)
    client = TestClient(api.app)
    data = client.get("/api/search", params={"q": "multiple sclerosis"}).json()
    found = [match for match in data["matches"] if match["id"] == MS_ID]
    assert found == [{"id": MS_ID, "name": MS_DATABASE}]
