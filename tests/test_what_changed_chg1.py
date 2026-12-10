"""Ticket CHG1. The What changed box and the Atom feeds.

Added and removed rows show the right lines. A page with no change has no box,
and a valid empty feed. Names are escaped. Feeds are valid Atom. The sentence
under the box title is on every box.

No network. The build file and the corrections list are handed in.
"""

import importlib.util
import json
import pathlib
import re
import sqlite3
import xml.etree.ElementTree as ET

import pytest
from fastapi.testclient import TestClient

from moonlight import api, disease_page, hand_list_moves, medicine_page, what_changed

ROOT = pathlib.Path(__file__).resolve().parent.parent
NS = "{http://www.w3.org/2005/Atom}"
SENTENCE = what_changed.SENTENCE
TRIANGLE = "<svg></svg>"

DOC = {
    "from_release": "26.09",
    "to_release": "26.12",
    "copy_built": "2026-12-07T18:00:00Z",
    "diseases": {
        "MONDO_0000001": {
            "slug": "example-disease",
            "name": "Example disease",
            "listed": True,
            "added_approved": ["Aspirin"],
            "removed_approved": ["Warfarin"],
            "added_trials": ["Ibuprofen"],
            "removed_trials": ["Metformin"],
        }
    },
    "medicines": {
        "CHEMBL1": {
            "slug": "aspirin",
            "name": "Aspirin",
            "listed": True,
            "added_approved": ["Example disease"],
            "removed_approved": ["Old disease"],
            "added_trials": ["Trial disease"],
            "removed_trials": ["Dropped disease"],
        }
    },
}


def _disease_row(**over):
    row = {
        "id": "MONDO_0000001",
        "slug": "example-disease",
        "name": "Example disease",
        "level": "listed",
        "release": "26.12",
        "approved_main": 0,
        "approved_red": 0,
        "approved_no_regulator": 0,
        "approved_narrower": 0,
        "approved_wider": 0,
        "trials_tab": 0,
        "proteins_total": 0,
        "proteins": [],
        "corrections": 0,
        "clues_main": 0,
        "facts": {
            "disease": {"id": "MONDO_0000001", "name": "Example disease"},
            "about_disease": {},
            "left_out": {"not_approved": 0, "unclear_link": 0},
        },
    }
    row.update(over)
    return row


def _use(monkeypatch, document, corrections):
    monkeypatch.setattr(what_changed, "load_document", lambda: document)
    monkeypatch.setattr(what_changed, "load_corrections", lambda: corrections)
    monkeypatch.setattr(what_changed, "medicine_label", lambda medicine_id: "Aspirin" if medicine_id == "CHEMBL1" else "")
    what_changed.forget()


def _feed_root(xml):
    root = ET.fromstring(xml)
    assert root.tag == NS + "feed"
    for name in ("id", "title", "updated", "subtitle"):
        node = root.find(NS + name)
        assert node is not None and node.text, name
    author = root.find(NS + "author")
    assert author is not None and author.find(NS + "name") is not None and author.find(NS + "name").text
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", root.find(NS + "updated").text)
    ids = []
    for entry in root.findall(NS + "entry"):
        for name in ("id", "title", "updated"):
            node = entry.find(NS + name)
            assert node is not None and node.text, name
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", entry.find(NS + "updated").text)
        ids.append(entry.find(NS + "id").text)
    assert len(ids) == len(set(ids))
    self_link = [link for link in root.findall(NS + "link") if link.get("rel") == "self"]
    assert len(self_link) == 1 and self_link[0].get("href", "").startswith("https://")
    return root


def _titles(root):
    return [entry.find(NS + "title").text for entry in root.findall(NS + "entry")]


# ---------------------------------------------------------------- the lines

def test_added_and_removed_rows_show_the_right_lines(monkeypatch):
    _use(monkeypatch, DOC, [])
    page = disease_page.render(_disease_row(), {"release": "26.12"})
    for line in (
        "Open Targets 26.12 compared with 26.09: newly in trials for this disease: Ibuprofen.",
        "Open Targets 26.12 compared with 26.09: no longer in trials for this disease: Metformin.",
        "Open Targets 26.12 compared with 26.09: newly listed as approved for this disease: Aspirin.",
        "Open Targets 26.12 compared with 26.09: no longer listed as approved for this disease: Warfarin.",
    ):
        assert line in page
    medicine = medicine_page.render(medicine_page.row_for_tests(
        id="CHEMBL1", slug="aspirin", name="Aspirin"), {"release": "26.12"})
    for line in (
        "Open Targets 26.12 compared with 26.09: newly in trials for: Trial disease.",
        "Open Targets 26.12 compared with 26.09: no longer in trials for: Dropped disease.",
        "Open Targets 26.12 compared with 26.09: newly listed as approved for: Example disease.",
        "Open Targets 26.12 compared with 26.09: no longer listed as approved for: Old disease.",
    ):
        assert line in medicine


def test_a_hand_line_uses_the_correction_date_and_links_to_corrections(monkeypatch):
    _use(monkeypatch, what_changed.empty_document(), [{
        "id": "C-099", "medicine_id": "CHEMBL1", "disease_id": "MONDO_0000001",
        "date": "2026-12-08", "note": "A note.",
    }])
    page = disease_page.render(_disease_row(), {"release": "26.12"})
    line = "8 Dec 2026 · Changed by hand: Aspirin. A note."
    assert f'<a href="/corrections">{line}</a>' in page
    medicine = medicine_page.render(medicine_page.row_for_tests(
        id="CHEMBL1", slug="aspirin", name="Aspirin"), {"release": "26.12"})
    assert f'<a href="/corrections">{line}</a>' in medicine


def test_a_correction_follows_its_disease_to_the_successor(monkeypatch):
    _use(monkeypatch, what_changed.empty_document(), [{
        "id": "C-099", "medicine_id": "CHEMBL1", "disease_id": "OLD",
        "date": "2026-12-08", "note": "A note.",
    }])
    monkeypatch.setattr(hand_list_moves, "applies_to", lambda disease_id: ("OLD", "MONDO_0000001") if disease_id == "OLD" else (disease_id,))
    page = disease_page.render(_disease_row(), {"release": "26.12"})
    assert "Changed by hand: Aspirin. A note." in page


def test_names_are_escaped(monkeypatch):
    document = json.loads(json.dumps(DOC))
    document["diseases"]["MONDO_0000001"] = {
        "slug": "example-disease", "name": "Example disease", "listed": True,
        "added_approved": ["A & B <C>"],
    }
    _use(monkeypatch, document, [])
    page = disease_page.render(_disease_row(), {"release": "26.12"})
    assert "A &amp; B &lt;C&gt;" in page
    assert "A & B <C>" not in page
    xml = what_changed.disease_feed(_disease_row())
    assert "A &amp; B &lt;C&gt;" in xml
    assert "A & B <C>" not in xml
    title = _titles(_feed_root(xml))[0]
    assert "A & B <C>" in title


def test_and_n_more_after_five_names(monkeypatch):
    document = json.loads(json.dumps(DOC))
    document["diseases"]["MONDO_0000001"]["added_trials"] = ["A", "B", "C", "D", "E", "F"]
    _use(monkeypatch, document, [])
    text = what_changed.lines_for_disease("MONDO_0000001")[0].text
    assert text.endswith("newly in trials for this disease: A, B, C, D, E and 1 more.")
    assert "F" not in text


def test_the_box_is_closed_and_keeps_five_lines_then_all_changes(monkeypatch):
    _use(monkeypatch, DOC, [
        {"id": "C-050", "medicine_id": "CHEMBL1", "disease_id": "MONDO_0000001", "date": "2026-12-06", "note": "Newer."},
        {"id": "C-049", "medicine_id": "CHEMBL1", "disease_id": "MONDO_0000001", "date": "2026-12-05", "note": "Older."},
    ])
    page = disease_page.render(_disease_row(), {"release": "26.12"})
    assert '<details class="wider-box" id="what-changed">' in page
    assert 'id="what-changed" open' not in page
    assert "Newer." in page
    assert "Older." not in page
    # Ticket CHG2. The reader opens the page. The head link below stays on the raw feed.
    assert ('<a href="/disease/example-disease/changes" '
            'style="display:inline;min-height:0;padding:12.5px 0;margin:-12.5px 0">All changes</a>') in page
    assert ('<link rel="alternate" type="application/atom+xml" title="What changed" '
            'href="/disease/example-disease/changes.xml">') in page
    # The feed has every line, including the one the box left out.
    titles = _titles(_feed_root(what_changed.disease_feed(_disease_row())))
    assert any("Older." in title for title in titles)
    assert len(titles) == 6


def test_the_sentence_is_on_every_box(monkeypatch):
    _use(monkeypatch, DOC, [])
    disease = disease_page.render(_disease_row(), {"release": "26.12"})
    medicine = medicine_page.render(medicine_page.row_for_tests(
        id="CHEMBL1", slug="aspirin", name="Aspirin"), {"release": "26.12"})
    assert SENTENCE == ("These are changes in Open Targets' lists and in Moonlight's own corrections, "
                        "not news of new approvals.")
    assert "database's lists" not in disease and "database's lists" not in medicine
    assert disease.count(SENTENCE) == 1
    assert medicine.count(SENTENCE) == 1
    assert disease.count(what_changed.CAUTION) == 1
    assert medicine.count(what_changed.CAUTION) == 1
    assert disease.index('id="what-changed"') < disease.index(SENTENCE) < disease.index(what_changed.CAUTION)


def test_a_page_with_no_change_has_no_box_and_a_valid_empty_feed(monkeypatch):
    _use(monkeypatch, what_changed.empty_document(), [])
    page = disease_page.render(_disease_row(), {"release": "26.12"})
    assert 'id="what-changed"' not in page
    assert '<link rel="alternate" type="application/atom+xml" title="What changed" href="/disease/example-disease/changes.xml">' in page
    root = _feed_root(what_changed.disease_feed(_disease_row()))
    assert root.findall(NS + "entry") == []
    assert root.find(NS + "subtitle").text == what_changed.feed_subtitle()
    medicine = medicine_page.render(medicine_page.row_for_tests(
        id="CHEMBL9", slug="quiet", name="Quiet"), {"release": "26.12"})
    assert 'id="what-changed"' not in medicine
    assert 'href="/medicine/quiet/changes.xml"' in medicine
    empty = _feed_root(what_changed.medicine_feed(
        medicine_page.row_for_tests(id="CHEMBL9", slug="quiet", name="Quiet"), ["CHEMBL9"]))
    assert empty.findall(NS + "entry") == []
    assert empty.find(NS + "subtitle").text == what_changed.feed_subtitle()


def test_a_small_page_has_no_feed(monkeypatch):
    _use(monkeypatch, DOC, [])
    for page in (disease_page.not_found_page(), disease_page.did_you_mean_page([("a", "A")]),
                 medicine_page.not_found_page(), medicine_page.gone_page("Old medicine", "26.12"),
                 medicine_page.clash_page([("a", "A")])):
        assert "changes.xml" not in page
        assert 'id="what-changed"' not in page


def test_a_short_medicine_page_still_has_its_feed(monkeypatch):
    _use(monkeypatch, what_changed.empty_document(), [])
    page = medicine_page.render(medicine_page.row_for_tests(
        id="CHEMBL9", slug="quiet", name="Quiet", page="short"), {"release": "26.12"})
    assert 'id="what-changed"' not in page
    assert 'href="/medicine/quiet/changes.xml"' in page


def test_the_rows_are_the_page_own_lists():
    approved, trials = what_changed.disease_tab_rows({
        "approved": [{"id": "CHEMBL1", "medicine": "Aspirin"},
                     {"id": "CHEMBL41763", "medicine": "(+)-MENTHOL"}],
        "narrower": [{"id": "CHEMBL2", "name": "Ibuprofen"}],
        "wider_group": [{"id": "CHEMBL3", "medicine": "Metformin"}],
        "being_studied": [{"id": "CHEMBL2108570", "medicine": "ABOBOTULINUMTOXINA"},
                          {"id": "CHEMBL4", "medicine": "Warfarin"}],
        "ctgov_only": {"cards": [{"name": "Only On The Register"}]},
    })
    assert dict(approved) == {"CHEMBL1": "Aspirin", "CHEMBL41763": "(+)-MENTHOL"}
    assert "Ibuprofen" not in dict(approved).values()
    assert "Metformin" not in dict(approved).values()
    assert dict(trials)["CHEMBL4"] == "Warfarin"
    assert dict(trials)["CHEMBL2108570"] == "Abobotulinumtoxina"
    assert "Only On The Register" in dict(trials).values()
    added, removed = what_changed.diff_names(
        [("CHEMBL1", "Aspirin"), ("CHEMBL2", "Ibuprofen")],
        [("CHEMBL2", "Ibuprofen"), ("CHEMBL3", "Metformin")])
    assert added == ["Metformin"] and removed == ["Aspirin"]


def test_the_site_feed_is_the_newest_100_and_skips_unlisted_pages(monkeypatch):
    _use(monkeypatch, what_changed.empty_document(), [])
    diseases = {}
    for number in range(120):
        diseases[f"MONDO_{number:04d}"] = {
            "slug": f"d-{number:04d}", "name": f"Disease {number}", "listed": True,
            "added_trials": [f"M{number:03d}"],
        }
    diseases["MONDO_SECRET"] = {
        "slug": "secret", "name": "Secret", "listed": False, "added_trials": ["Secretmed"],
    }
    document = {
        "from_release": "26.09", "to_release": "26.12", "copy_built": "2026-12-07T18:00:00Z",
        "diseases": diseases, "medicines": {},
    }
    root = _feed_root(what_changed.site_feed(document=document, corrections=[], disease_of=lambda _i: None,
                                             medicine_of=lambda _i: None))
    titles = _titles(root)
    assert len(titles) == 100
    assert "M000" in titles[0] and "M099" in titles[-1]
    assert all("Secretmed" not in title for title in titles)
    # The unlisted page still has its own feed.
    own = _titles(_feed_root(what_changed.atom_feed(
        "https://moonlightclues.com/disease/secret/changes.xml",
        "https://moonlightclues.com/disease/secret",
        what_changed.lines_for_disease("MONDO_SECRET", document=document, corrections=[]),
        "2026-12-07T00:00:00Z")))
    assert own and "Secretmed" in own[0]


def test_a_hand_correction_is_one_line_on_the_site_feed(monkeypatch):
    _use(monkeypatch, what_changed.empty_document(), [{
        "id": "C-099", "medicine_id": "CHEMBL1", "disease_id": "MONDO_0000001",
        "date": "2026-12-08", "note": "A note.",
    }])
    xml = what_changed.site_feed(
        document=what_changed.empty_document(),
        corrections=[{
            "id": "C-099", "medicine_id": "CHEMBL1", "disease_id": "MONDO_0000001",
            "date": "2026-12-08", "note": "A note.",
        }],
        disease_of=lambda disease_id: ("example-disease", "Example") if disease_id == "MONDO_0000001" else None,
        medicine_of=lambda medicine_id: ("aspirin", "Aspirin") if medicine_id == "CHEMBL1" else None)
    titles = _titles(_feed_root(xml))
    assert titles == ["8 Dec 2026 · Changed by hand: Aspirin. A note."]


# ---------------------------------------------------------------- routes

class _Pages:
    def __init__(self, row):
        self.row = row
        self.record = {"release": "26.12", "copy_built": "", "trials_checked": ""}

    def by_slug(self, slug):
        return self.row if self.row and self.row["slug"] == slug else None


def test_the_feeds_are_served_and_a_missing_page_is_404(monkeypatch):
    _use(monkeypatch, DOC, [])
    monkeypatch.setattr(api, "_pages", _Pages(_disease_row()))
    site = TestClient(api.app, follow_redirects=False)
    disease = site.get("/disease/example-disease/changes.xml")
    assert disease.status_code == 200
    assert disease.headers["content-type"].startswith("application/atom+xml")
    assert "X-Robots-Tag" not in disease.headers
    assert len(_feed_root(disease.text).findall(NS + "entry")) == 4
    missing = site.get("/disease/not-a-page/changes.xml")
    assert missing.status_code == 404
    whole = site.get("/changes.xml")
    assert whole.status_code == 200
    assert whole.headers["content-type"].startswith("application/atom+xml")
    assert _feed_root(whole.text).find(NS + "subtitle").text == what_changed.feed_subtitle()


def test_an_unlisted_page_feed_is_noindex(monkeypatch):
    _use(monkeypatch, DOC, [])
    row = _disease_row(level="unlisted")
    monkeypatch.setattr(api, "_pages", _Pages(row))
    answer = TestClient(api.app, follow_redirects=False).get("/disease/example-disease/changes.xml")
    assert answer.status_code == 200
    assert answer.headers.get("x-robots-tag") == "noindex"


def test_robots_allow_the_feeds(monkeypatch):
    monkeypatch.delenv("PREVIEW_MODE", raising=False)
    monkeypatch.setenv("SITEMAP_ENABLED", "1")
    starred = api.robots().split("User-agent: *\n", 1)[1]
    assert "Allow: /" in starred
    assert "Disallow: /changes" not in starred
    assert "Disallow: /disease" not in starred
    monkeypatch.delenv("SITEMAP_ENABLED", raising=False)
    starred = api.robots().split("User-agent: *\n", 1)[1]
    assert starred.startswith("Disallow: /api/")
    assert "changes.xml" not in starred


def _script(name):
    path = ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_sitemap_does_not_list_a_feed(tmp_path):
    files = _script("build_sitemap").make(["example-disease"], index=["/diseases", "/diseases/e"])
    blob = "\n".join(files.values())
    assert "changes.xml" not in blob
    assert "https://moonlightclues.com/disease/example-disease" in blob
    medicines = _script("build_medicines")
    db = tmp_path / "medicines.sqlite"
    con = sqlite3.connect(db)
    con.executescript(medicines.SCHEMA)
    diseases = json.dumps({"approved": [{
        "disease_id": "MONDO_0000001", "disease_slug": "example-disease",
        "disease_name": "Example disease", "card": {}}]})
    extra = json.dumps({"wide_groups": [], "corrections": 0})
    con.execute(
        "insert into medicine (id, slug, name, listed, approved_anywhere, withdrawn, type, n_diseases, "
        "n_approved, n_no_regulator, n_narrower, n_wider_group, n_red, n_in_trials, n_more_in_trials, "
        "n_new_in_trials, forms, proteins, withdrawal, diseases, page, page_listed, extra, clues) "
        "values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        ("CHEMBL1", "aspirin", "Aspirin", 1, 1, 0, "Small molecule", 1,
         1, 0, 0, 0, 0, 0, 0, 0, '["Aspirin"]', "[]", "{}", diseases, "full", 1, extra, "[]"))
    con.execute("insert into build (key, value) values ('release', '26.12')")
    con.commit()
    con.close()
    text = medicine_page.sitemap_text(medicine_page.Medicines.open(db))
    assert "changes.xml" not in text
    assert "https://moonlightclues.com/medicine/aspirin" in text


def test_the_home_page_header_and_footer_have_no_box():
    for rel in ("web/index.html", "moonlight/home_page.py", "moonlight/site_chrome.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "what-changed" not in text
        assert "changes.xml" not in text


def test_json_routes_and_the_mcp_do_not_grow_a_feed():
    for rel in ("moonlight/data_json.py", "moonlight/mcp_server.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "changes.xml" not in text
        assert "what_changed" not in text


def test_protein_pages_do_not_grow_a_feed():
    text = (ROOT / "moonlight" / "protein_page.py").read_text(encoding="utf-8")
    assert "what_changed" not in text
    assert "changes.xml" not in text


def _tiny_pages(path, facts):
    con = sqlite3.connect(path)
    con.execute("create table build (key text primary key, value text)")
    con.executemany("insert into build values (?, ?)",
                    [("release", "26.12"), ("copy_built", "2026-12-06T23:31:57Z")])
    con.execute("create table page (id text, slug text, name text, level text, facts text)")
    con.execute("insert into page values (?, ?, ?, ?, ?)",
                ("MONDO_1", "example", "Example disease", "listed", json.dumps(facts)))
    con.commit()
    con.close()


def _tiny_medicines(path, page, diseases):
    con = sqlite3.connect(path)
    con.execute(
        "create table medicine (id text, slug text, name text, page text, diseases text, extra text, "
        "proteins text, forms text)")
    extra = {"wide_groups": [], "corrections": 0}
    con.execute("insert into medicine values (?, ?, ?, ?, ?, ?, ?, ?)",
                ("CHEMBL1", "aspirin", "Aspirin", page, json.dumps(diseases), json.dumps(extra), "[]",
                 '["Aspirin"]'))
    con.commit()
    con.close()


def test_the_build_compares_approved_and_in_trials_rows(tmp_path):
    """Added and removed rows, and a row that is still there, come out of the two built files."""
    facts = {
        "approved": [{"id": "CHEMBL1", "medicine": "Aspirin"}, {"id": "CHEMBL2", "medicine": "Ibuprofen"}],
        "narrower": [{"id": "CHEMBL8", "medicine": "Narrowmed"}],
        "wider_group": [{"id": "CHEMBL7", "medicine": "Widemed"}],
        "being_studied": [{"id": "CHEMBL3", "medicine": "Metformin"}],
        "more_in_trials": [{"id": "CHEMBL6", "medicine": "Moremed"}],
    }
    pages = tmp_path / "pages.sqlite"
    _tiny_pages(pages, facts)
    con = sqlite3.connect(pages)
    con.execute("insert into page values (?, ?, ?, ?, ?)",
                ("MONDO_EMPTY", "empty-before", "Empty before", "listed",
                 json.dumps({"approved": [{"id": "CHEMBL1", "medicine": "Aspirin"}]})))
    con.execute("insert into page values (?, ?, ?, ?, ?)",
                ("MONDO_NEW", "brand-new", "Brand new", "listed",
                 json.dumps({"approved": [{"id": "CHEMBL1", "medicine": "Aspirin"}]})))
    con.commit()
    con.close()
    card = {"trial_phase": "Phase 2"}
    diseases = {
        "approved": [
            {"disease_id": "MONDO_1", "disease_slug": "example", "disease_name": "Example disease", "card": {}},
            {"disease_id": "MONDO_2", "disease_slug": "wide", "disease_name": "Wide disease", "card": {}},
        ],
        "in_trials": [
            {"disease_id": "MONDO_3", "disease_slug": "trial", "disease_name": "trial disease", "card": card},
        ],
        "no_regulator": [
            {"disease_id": "MONDO_4", "disease_slug": "grey", "disease_name": "Grey disease", "card": {}},
        ],
    }
    medicines = tmp_path / "medicines.sqlite"
    _tiny_medicines(medicines, "full", diseases)
    con = sqlite3.connect(medicines)
    con.execute("update medicine set extra = ?", (json.dumps({"wide_groups": ["MONDO_2"], "corrections": 0}),))
    con.commit()
    con.close()
    previous = {
        "release": "26.09", "copy_built": "2026-09-18T00:00:00Z",
        "disease_ids": ["MONDO_1", "MONDO_EMPTY"],
        "medicine_ids": ["CHEMBL1"],
        "diseases": {"MONDO_1": {"a": [["CHEMBL2", "Ibuprofen"], ["CHEMBL9", "Warfarin"]], "t": []}},
        "medicines": {"CHEMBL1": {"a": [["MONDO_9", "Old disease"]], "t": [["MONDO_3", "Trial disease"]]}},
    }
    prev = tmp_path / "previous.json"
    prev.write_text(json.dumps(previous), encoding="utf-8")
    script = _script("build_changes")
    # The wider-group box and the narrower box are not this page's own lists.
    document, current, counts = script.build(pages, medicines, prev)
    disease = document["diseases"]["MONDO_1"]
    assert disease["added_approved"] == ["Aspirin"]
    assert disease["removed_approved"] == ["Warfarin"]
    assert disease["added_trials"] == ["Metformin", "Moremed"]
    blob = json.dumps(disease)
    assert "Ibuprofen" not in blob and "Narrowmed" not in blob and "Widemed" not in blob
    assert disease["listed"] is True and disease["slug"] == "example"
    # A page that existed with empty lists still gets a line. A page that did not exist does not.
    assert document["diseases"]["MONDO_EMPTY"]["added_approved"] == ["Aspirin"]
    assert "MONDO_NEW" not in document["diseases"]
    medicine = document["medicines"]["CHEMBL1"]
    assert medicine["added_approved"] == ["Example disease"]
    assert "Wide disease" not in json.dumps(medicine) and "Grey disease" not in json.dumps(medicine)
    assert medicine["removed_approved"] == ["Old disease"]
    assert "removed_trials" not in medicine and "added_trials" not in medicine
    assert current["medicines"]["CHEMBL1"]["t"] == [["MONDO_3", "Trial disease"]]
    assert current["release"] == "26.12"
    assert current["copy_built"] == "2026-12-06T23:31:57Z"
    assert current["diseases"]["MONDO_1"]["a"] == [["CHEMBL1", "Aspirin"], ["CHEMBL2", "Ibuprofen"]]
    assert "MONDO_NEW" in current["disease_ids"] and "MONDO_EMPTY" in current["disease_ids"]
    assert counts["diseases"]["added_approved"] == 2
    assert counts["diseases"]["removed_approved"] == 1
    # A short page shows no lists, so it gets no change lines (MAIN 11, 10 Dec 2026).
    short = tmp_path / "short.sqlite"
    _tiny_medicines(short, "short", diseases)
    document, _current, _counts = script.build(pages, short, prev)
    assert "CHEMBL1" not in document["medicines"]
    with pytest.raises(script.ChangesError):
        script.load_previous(tmp_path / "missing.json")
    with pytest.raises(script.ChangesError):
        script.build(pages, medicines, tmp_path / "missing.json")


def _image_build_words():
    """The Dockerfile's build_changes command, continuation lines joined."""
    pending = ""
    found = ""
    for raw in (ROOT / "Dockerfile").read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not pending and (not line or line.startswith("#")):
            continue
        if line.endswith("\\"):
            pending += line[:-1] + " "
            continue
        full = (pending + line).strip()
        pending = ""
        if "scripts/build_changes.py" in full:
            found = full
    assert found.startswith("RUN python ")
    return found[len("RUN "):].split()


def test_the_image_build_writes_open_targets_lines(tmp_path, capsys):
    """The Dockerfile computes the lines. A bad 26.09 pin fails and writes nothing."""
    import gzip
    import hashlib
    words = _image_build_words()
    assert "--check" not in words
    assert "quiet_document" not in (ROOT / "scripts" / "build_changes.py").read_text(encoding="utf-8")
    facts = {"approved": [{"id": "CHEMBL1", "medicine": "Aspirin"}]}
    pages = tmp_path / "pages.sqlite"
    _tiny_pages(pages, facts)
    medicines = tmp_path / "medicines.sqlite"
    _tiny_medicines(medicines, "full", {"approved": [
        {"disease_id": "MONDO_1", "disease_slug": "example", "disease_name": "Example disease", "card": {}},
    ]})
    previous = {"release": "26.09", "copy_built": "2026-09-18T00:00:00Z", "diseases": {}, "medicines": {},
                "disease_ids": ["MONDO_1"], "medicine_ids": ["CHEMBL1"]}
    prev = tmp_path / "previous.json.gz"
    prev.write_bytes(gzip.compress(json.dumps(previous).encode("utf-8"), mtime=0))
    pin = tmp_path / "previous_pin.json"
    raw = prev.read_bytes()
    pin.write_text(json.dumps({"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}), encoding="utf-8")
    changes = tmp_path / "what_changed.json"
    current = tmp_path / "rows.json"
    places = {
        "moonlight/pages.sqlite": str(pages),
        "moonlight/medicines.sqlite": str(medicines),
        "moonlight/release_rows_26_09.json.gz": str(prev),
        "moonlight/release_rows_26_09_pin.json": str(pin),
        "moonlight/what_changed.json": str(changes),
        "moonlight/release_rows_26_12.json": str(current),
    }
    argv = [places.get(word, word) for word in words[2:]]  # drop "python" and the script path
    script = _script("build_changes")
    assert script.main(argv) == 0
    written = json.loads(changes.read_text(encoding="utf-8"))
    assert written["diseases"]["MONDO_1"]["added_approved"] == ["Aspirin"]
    assert written["medicines"]["CHEMBL1"]["added_approved"] == ["Example disease"]
    assert written["to_release"] == "26.12" and written["from_release"] == "26.09"
    out = capsys.readouterr().out
    assert "approved +" not in out and "pages," not in out
    # A checksum that is not the gzip's fails before either file is written.
    bad_changes = tmp_path / "bad_changes.json"
    bad_rows = tmp_path / "bad_rows.json"
    pin.write_text(json.dumps({"sha256": "0" * 64, "bytes": len(raw)}), encoding="utf-8")
    bad_argv = [places.get(word, word) for word in words[2:]]
    bad_argv = [str(bad_changes) if word == str(changes) else str(bad_rows) if word == str(current) else word
                for word in bad_argv]
    assert script.main(bad_argv) == 1
    assert not bad_changes.exists() and not bad_rows.exists()
    assert capsys.readouterr().err.startswith("stopped:")


def test_open_targets_lines_have_no_date_and_a_move_is_one_line(monkeypatch):
    document = json.loads(json.dumps(DOC))
    document["diseases"]["MONDO_0000001"]["moved_to_trials"] = ["Fenofibrate"]
    _use(monkeypatch, document, [{
        "id": "C-099", "medicine_id": "CHEMBL1", "disease_id": "MONDO_0000001",
        "date": "2026-12-08", "note": "A note.",
    }])
    lines = what_changed.lines_for_disease("MONDO_0000001")
    texts = [line.text for line in lines]
    moved = "Open Targets 26.12 compared with 26.09: moved from approved to in trials for this disease: Fenofibrate."
    assert moved in texts
    assert all(not text.startswith("7 Dec") for text in texts if "Changed by hand" not in text)
    assert "8 Dec 2026 · Changed by hand: Aspirin. A note." in texts
    feed = what_changed.disease_feed(_disease_row())
    assert moved in feed
    assert "no longer listed as approved for this disease: Fenofibrate" not in feed
    assert "newly in trials for this disease: Fenofibrate" not in feed
    only = json.loads(json.dumps(DOC))
    only["diseases"]["MONDO_0000001"] = {
        "slug": "example-disease", "name": "Example disease", "listed": True,
        "moved_to_trials": ["Fenofibrate"],
    }
    _use(monkeypatch, only, [])
    page = disease_page.render(_disease_row(), {"release": "26.12"})
    assert moved in page
    only["medicines"]["CHEMBL1"]["moved_to_trials"] = ["Moved disease"]
    _use(monkeypatch, only, [])
    medicine_lines = [line.text for line in what_changed.lines_for_medicine(["CHEMBL1"], slug="aspirin")]
    medicine_moved = "Open Targets 26.12 compared with 26.09: moved from approved to in trials for: Moved disease."
    assert medicine_moved in medicine_lines
    assert "no longer listed as approved for: Moved disease" not in "\n".join(medicine_lines)


def test_a_folded_box_is_not_a_removal_and_a_move_is_one_line(tmp_path):
    facts = {
        "approved": [{"id": "CHEMBL1", "medicine": "Aspirin"}],
        "narrower": [{"id": "CHEMBL10", "medicine": "Staymed"}],
        "wider_group": [{"id": "CHEMBL11", "medicine": "Widemed"}],
        "being_studied": [{"id": "CHEMBL12", "medicine": "Movedmed"},
                          {"id": "CHEMBL3", "medicine": "Metformin"}],
    }
    pages = tmp_path / "pages.sqlite"
    _tiny_pages(pages, facts)
    diseases = {
        "approved": [
            {"disease_id": "MONDO_1", "disease_slug": "example", "disease_name": "Example disease", "card": {}},
            {"disease_id": "MONDO_2", "disease_slug": "wide", "disease_name": "Wide disease", "card": {}},
        ],
        "in_trials": [
            {"disease_id": "MONDO_5", "disease_slug": "moved", "disease_name": "Moved disease", "card": {}},
            {"disease_id": "MONDO_3", "disease_slug": "trial", "disease_name": "Trial disease", "card": {}},
        ],
    }
    medicines = tmp_path / "medicines.sqlite"
    _tiny_medicines(medicines, "full", diseases)
    con = sqlite3.connect(medicines)
    con.execute("update medicine set extra = ?", (json.dumps({"wide_groups": ["MONDO_2"], "corrections": 0}),))
    con.commit()
    con.close()
    previous = {
        "release": "26.09", "copy_built": "2026-09-18T00:00:00Z",
        "disease_ids": ["MONDO_1"], "medicine_ids": ["CHEMBL1"],
        "diseases": {"MONDO_1": {"a": [
            ["CHEMBL10", "Staymed"], ["CHEMBL11", "Widemed"],
            ["CHEMBL12", "Movedmed"], ["CHEMBL13", "Gone"],
        ], "t": []}},
        "medicines": {"CHEMBL1": {"a": [
            ["MONDO_2", "Wide disease"], ["MONDO_9", "Old disease"], ["MONDO_5", "Moved disease"],
        ], "t": [["MONDO_3", "Trial disease"]]}},
    }
    prev = tmp_path / "previous.json"
    prev.write_text(json.dumps(previous), encoding="utf-8")
    document, _current, _counts = _script("build_changes").build(pages, medicines, prev)
    disease = document["diseases"]["MONDO_1"]
    assert disease["added_approved"] == ["Aspirin"]
    assert disease["removed_approved"] == ["Gone"]
    assert disease["added_trials"] == ["Metformin"]
    assert disease["moved_to_trials"] == ["Movedmed"]
    blob = json.dumps(disease)
    assert "Staymed" not in blob and "Widemed" not in blob
    medicine = document["medicines"]["CHEMBL1"]
    assert medicine["added_approved"] == ["Example disease"]
    assert medicine["removed_approved"] == ["Old disease"]
    assert medicine["moved_to_trials"] == ["Moved disease"]
    assert "Wide disease" not in json.dumps(medicine)
    assert "added_trials" not in medicine and "removed_trials" not in medicine


def test_a_name_already_on_the_approved_tab_is_not_newly_listed(tmp_path):
    """Amprenavir and Indinavir sat in a folded box in 26.09. They are not newly listed.

    The own list is still the only list that is compared. A box is not that list.
    A name that was already on the Approved tab, in any box, is not "newly listed
    as approved". In trials lines on a broad page stay as they are.
    """
    facts = {
        "approved": [
            {"id": "CHEMBL_NEW", "medicine": "Aspirin"},
            {"id": "CHEMBL_AMP", "medicine": "Amprenavir"},
            {"id": "CHEMBL_IND", "medicine": "Indinavir"},
            {"id": "CHEMBL_STAY", "medicine": "Ibuprofen"},
        ],
        "narrower": [{"id": "CHEMBL_NARROW", "medicine": "Narrowmed"}],
        "wider_group": [{"id": "CHEMBL_WIDE", "medicine": "Widemed"}],
        "being_studied": [{"id": "CHEMBL_T", "medicine": "Metformin"}],
        "more_in_trials": [{"id": "CHEMBL_MORE", "medicine": "Moremed"}],
    }
    pages = tmp_path / "pages.sqlite"
    _tiny_pages(pages, facts)
    diseases = {
        "approved": [
            {"disease_id": "MONDO_NEW", "disease_slug": "new", "disease_name": "New disease", "card": {}},
            {"disease_id": "MONDO_AIDS", "disease_slug": "aids", "disease_name": "AIDS", "card": {}},
            {"disease_id": "MONDO_WIDE", "disease_slug": "wide", "disease_name": "Wide disease", "card": {}},
        ],
        "no_regulator": [
            {"disease_id": "MONDO_GLAU", "disease_slug": "glaucoma", "disease_name": "Glaucoma", "card": {}},
            {"disease_id": "MONDO_CANCER", "disease_slug": "cancer", "disease_name": "Cancer", "card": {}},
        ],
        "in_trials": [
            {"disease_id": "MONDO_TRIAL", "disease_slug": "trial", "disease_name": "Trial disease", "card": {}},
        ],
    }
    medicines = tmp_path / "medicines.sqlite"
    _tiny_medicines(medicines, "full", diseases)
    con = sqlite3.connect(medicines)
    con.execute("update medicine set extra = ?", (json.dumps({"wide_groups": ["MONDO_WIDE"], "corrections": 0}),))
    con.commit()
    con.close()
    previous = {
        "release": "26.09", "copy_built": "2026-09-18T00:00:00Z",
        "disease_ids": ["MONDO_1"], "medicine_ids": ["CHEMBL1"],
        "diseases": {"MONDO_1": {
            "a": [["CHEMBL_STAY", "Ibuprofen"], ["CHEMBL_GONE", "Gone"]],
            "b": [["CHEMBL_AMP", "Amprenavir"], ["CHEMBL_IND", "Indinavir"]],
            "t": [["CHEMBL_T", "Metformin"]],
        }},
        "medicines": {"CHEMBL1": {
            "a": [["MONDO_GLAU", "Glaucoma"], ["MONDO_CANCER", "Cancer"], ["MONDO_OLD", "Old disease"]],
            "b": [["MONDO_AIDS", "AIDS"]],
            "t": [],
        }},
    }
    prev = tmp_path / "previous.json"
    prev.write_text(json.dumps(previous), encoding="utf-8")
    document, current, _counts = _script("build_changes").build(pages, medicines, prev)
    disease = document["diseases"]["MONDO_1"]
    assert disease["added_approved"] == ["Aspirin"]
    assert disease["removed_approved"] == ["Gone"]
    assert disease["added_trials"] == ["Moremed"]
    blob = json.dumps(disease)
    assert "Amprenavir" not in blob and "Indinavir" not in blob
    assert "Narrowmed" not in blob and "Widemed" not in blob and "Ibuprofen" not in blob
    assert "Metformin" not in blob
    assert current["diseases"]["MONDO_1"]["b"] == [
        ["CHEMBL_NARROW", "Narrowmed"], ["CHEMBL_WIDE", "Widemed"],
    ]
    medicine = document["medicines"]["CHEMBL1"]
    assert medicine["added_approved"] == ["New disease"]
    assert medicine["removed_approved"] == ["Old disease"]
    med = json.dumps(medicine)
    assert "AIDS" not in med and "Glaucoma" not in med and "Cancer" not in med
    assert "Wide disease" not in med
    assert current["medicines"]["CHEMBL1"]["a"] == [["MONDO_AIDS", "AIDS"], ["MONDO_NEW", "New disease"]]
    assert current["medicines"]["CHEMBL1"]["b"] == [
        ["MONDO_CANCER", "Cancer"], ["MONDO_GLAU", "Glaucoma"], ["MONDO_WIDE", "Wide disease"],
    ]


def test_the_no_regulator_box_is_still_on_the_approved_tab(tmp_path):
    """Valganciclovir's AIDS row sits in the no-regulator box. It is not "no longer listed"."""
    pages = tmp_path / "pages.sqlite"
    _tiny_pages(pages, {"approved": []})
    diseases = {
        "approved": [
            {"disease_id": "MONDO_KEEP", "disease_slug": "kept", "disease_name": "Kept disease", "card": {}},
        ],
        "no_regulator": [
            {"disease_id": "MONDO_AIDS", "disease_slug": "aids", "disease_name": "AIDS", "card": {}},
            {"disease_id": "MONDO_GLAU", "disease_slug": "glaucoma", "disease_name": "Glaucoma", "card": {}},
            {"disease_id": "MONDO_CANCER", "disease_slug": "cancer", "disease_name": "Cancer", "card": {}},
        ],
    }
    medicines = tmp_path / "medicines.sqlite"
    _tiny_medicines(medicines, "full", diseases)
    previous = {
        "release": "26.09", "copy_built": "2026-09-18T00:00:00Z",
        "disease_ids": [], "medicine_ids": ["CHEMBL1"],
        "diseases": {},
        "medicines": {"CHEMBL1": {"a": [
            ["MONDO_AIDS", "AIDS"], ["MONDO_GLAU", "Glaucoma"],
            ["MONDO_CANCER", "Cancer"], ["MONDO_OLD", "Old disease"],
            ["MONDO_KEEP", "Kept disease"],
        ], "t": []}},
    }
    prev = tmp_path / "previous.json"
    prev.write_text(json.dumps(previous), encoding="utf-8")
    document, _current, _counts = _script("build_changes").build(pages, medicines, prev)
    medicine = document["medicines"]["CHEMBL1"]
    assert medicine["removed_approved"] == ["Old disease"]
    blob = json.dumps(medicine)
    assert "AIDS" not in blob and "Glaucoma" not in blob and "Cancer" not in blob
    assert "Kept disease" not in blob


def test_a_page_that_shows_no_lists_has_no_change_lines(tmp_path):
    """Prasterone's short page shows no lists, so it says nothing about rows that left."""
    pages = tmp_path / "pages.sqlite"
    _tiny_pages(pages, {"approved": []})
    diseases = {
        "approved": [
            {"disease_id": "MONDO_1", "disease_slug": "example", "disease_name": "Dysmenorrhea", "card": {}},
        ],
        "in_trials": [
            {"disease_id": "MONDO_2", "disease_slug": "pain", "disease_name": "Pain", "card": {}},
        ],
    }
    medicines = tmp_path / "medicines.sqlite"
    _tiny_medicines(medicines, "short", diseases)
    con = sqlite3.connect(medicines)
    con.execute(
        "insert into medicine values (?, ?, ?, ?, ?, ?, ?, ?)",
        ("CHEMBL2", "empty", "Empty", "full", "{}", json.dumps({"wide_groups": [], "corrections": 0}),
         "[]", '["Empty"]'))
    con.commit()
    con.close()
    previous = {
        "release": "26.09", "copy_built": "2026-09-18T00:00:00Z",
        "disease_ids": [], "medicine_ids": ["CHEMBL1", "CHEMBL2"],
        "diseases": {},
        "medicines": {
            "CHEMBL1": {"a": [["MONDO_1", "Dysmenorrhea"]], "t": [["MONDO_2", "Pain"]]},
            "CHEMBL2": {"a": [["MONDO_1", "Dysmenorrhea"]], "t": [["MONDO_2", "Pain"]]},
        },
    }
    prev = tmp_path / "previous.json"
    prev.write_text(json.dumps(previous), encoding="utf-8")
    document, _current, _counts = _script("build_changes").build(pages, medicines, prev)
    assert "CHEMBL1" not in document["medicines"]
    assert "CHEMBL2" not in document["medicines"]
    blob = json.dumps(document["medicines"])
    assert "Dysmenorrhea" not in blob and "Pain" not in blob
    assert "no longer listed" not in blob


def test_names_in_the_box_use_the_page_list_spelling(monkeypatch):
    document = json.loads(json.dumps(DOC))
    document["diseases"]["MONDO_0000001"] = {
        "slug": "example-disease", "name": "Example disease", "listed": True,
        "added_trials": ["(+)-MENTHOL", "ABOBOTULINUMTOXINA"],
    }
    document["medicines"]["CHEMBL1"]["added_trials"] = ["alopecia totalis"]
    _use(monkeypatch, document, [])
    disease = what_changed.lines_for_disease("MONDO_0000001")[0].text
    assert "(+)-MENTHOL" in disease and "Abobotulinumtoxina" in disease
    assert "(+)-Menthol" not in disease and "ABOBOTULINUMTOXINA" not in disease
    medicine = what_changed.lines_for_medicine(["CHEMBL1"], slug="aspirin")[0].text
    assert "Alopecia totalis" in medicine
    assert "alopecia totalis" not in medicine
    xml = what_changed.disease_feed(_disease_row())
    assert "(+)-MENTHOL" in xml and "Abobotulinumtoxina" in xml


def test_the_change_list_matches_its_pin():
    """The 26.09 rows are gzipped and pinned. The files the image writes are not in git."""
    folder = ROOT / "moonlight"
    for name in ("release_rows_26_09_pin.json", "release_rows_26_09.json.gz"):
        assert (folder / name).is_file(), name
    import hashlib
    import subprocess
    raw = (folder / "release_rows_26_09.json.gz").read_bytes()
    pin = json.loads((folder / "release_rows_26_09_pin.json").read_text(encoding="utf-8"))
    assert hashlib.sha256(raw).hexdigest() == pin["sha256"]
    assert len(raw) == pin["bytes"]
    tracked = subprocess.run(["git", "ls-files", "moonlight"], cwd=str(ROOT),
                             capture_output=True, text=True, check=True).stdout.splitlines()
    for name in ("moonlight/what_changed.json", "moonlight/release_rows_26_12.json",
                 "moonlight/release_rows_26_09.json"):
        assert name not in tracked
