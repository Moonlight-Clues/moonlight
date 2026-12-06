"""Ticket AG1. DATA1's data addresses (/disease/<slug>.json, /medicine/<slug>.json, /protein/<slug>.json)
carry the rows each tab shows, still behind DATA_JSON_ENABLED (off).

The ticket's EXAMPLE, as tests: for the 18 proof diseases, and for medicines and proteins of the same
small site (at least 5 of each), every tab's row count and names equal the page's. The names are read
from the HTML the app draws; a disease page's New clues, which its script draws from /api/clues, are read
from that answer, as draw() reads it. Clues are A to Z with no rank field, and the research line is there
whenever clues are.

No network: the small site of tests/med3/helper.py (MED3's, PP-2's and DATA1's tests build the same one),
with Open Targets and Gemini both refused.
"""

import html
import json
import pathlib
import re
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import api, data_json, fetch, ot_copy, protein_page, version  # noqa: E402
from test_data_json_data1 import (_client, built, disease_slugs, get_json, medicine_slugs,  # noqa: E402,F401
                                  protein_slugs)

pytestmark = helper.MARKS

RESEARCH = ("New clues are research leads drawn from public data. They are not treatments and are not "
            "ranked.")
SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")
NO_RANK = {"rank", "score", "scores", "points", "strength", "place", "order", "position"}
ROW_KEYS = {"name", "id", "url", "sources", "red", "grey", "hand_corrections", "box"}


P4 = helper.load_script("build_pages")


@pytest.fixture
def site(built, monkeypatch):  # noqa: F811
    client = _client(built, monkeypatch)
    # /api/clues asks for the disease's record and family by GraphQL even when the copy holds the disease
    # (fetch.fetch_disease and the family question use fetch._ask). Here the copy answers those two, as it
    # does for the pages' own build (P4.answer_from_copy); anything else is still refused.
    monkeypatch.setattr(fetch, "_post_json", P4.answer_from_copy)
    yield client
    ot_copy.forget()
    api.forget_answers()


def text_of(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def parts_of(page, start, markers, end):
    """The HTML of a panel cut at each marker: {marker: the HTML from it to the next marker}."""
    begin = page.index(start)
    stop = page.index(end, begin)
    panel = page[begin:stop]
    places = sorted((panel.find(f'id="{m}"'), m) for m in markers if panel.find(f'id="{m}"') >= 0)
    out = {}
    for n, (at, marker) in enumerate(places):
        out[marker] = panel[at:places[n + 1][0] if n + 1 < len(places) else len(panel)]
    return out


def card_names(fragment, slot="medicine-name"):
    return [text_of(m) for m in re.findall(rf'<h3 data-slot="{slot}"[^>]*>(.*?)</h3>', fragment, re.S)]


def whole(site, path):
    """The answer with every row of every tab, full detail: each tab read on its own (?section=) and
    paged through with its cursor until next_cursor is null (ticket D3)."""
    _, data = get_json(site, path)
    for name, tab in (data.get("tabs") or {}).items():
        if tab is None:
            continue
        rows, cursor = [], "0"
        while cursor is not None:
            _, part = get_json(site, f"{path}?section={name}&detail=full&cursor={cursor}")
            assert list(part["tabs"]) == [name], path
            got = part["tabs"][name]
            assert got["cursor"] == cursor and got["rows_total"] == tab["rows_total"], (path, name)
            assert part["tokens"] <= data_json.TOKEN_CAP, (path, name)
            rows += got["rows"]
            cursor = got["next_cursor"]
        assert len(rows) == tab["rows_total"], (path, name)
        data["tabs"][name] = dict(tab, rows=rows)
    return data


def rows_of(data, tab, box=None):
    rows = data["tabs"][tab]["rows"]
    return [r for r in rows if box is None or r["box"] == box]


def names(rows):
    return [r["name"] for r in rows]


def keys_in(value):
    if isinstance(value, dict):
        for key, inner in value.items():
            yield key
            yield from keys_in(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from keys_in(inner)


def a_to_z(rows):
    return [r["name"] for r in rows] == sorted((r["name"] for r in rows), key=str.casefold)


# ------------------------------------------------------------------ the disease pages

APPROVED_PARTS = {"approved-cards": "main", "narrower-box": "narrower", "wider-box": "wider_group",
                  "no-regulator-box": "no_regulator_record", "wrong-box": "looks_like_a_mistake"}
TRIAL_PARTS = {"studied-cards": "main", "more-trials-box": "more_in_trials", "new-trials-box": "new_in_trials",
               "ctgov-only-box": "ctgov_only"}


def same_rows(data, tab, drawn, parts, slug):
    """The tab's rows (every page of them, read with the cursor) equal the page's cards, part by part
    in the page's order."""
    page_rows = [(box, name) for marker, box in parts.items() for name in card_names(drawn.get(marker, ""))]
    held = data["tabs"][tab]
    assert held["rows_total"] == len(page_rows), (slug, tab)
    assert [(r["box"], r["name"]) for r in held["rows"]] == page_rows, (slug, tab)


def test_the_18_proof_diseases_rows_equal_their_pages(site, built):  # noqa: F811
    slugs = disease_slugs(built)
    assert len(slugs) == 18
    with_clues = 0
    for slug in slugs:
        page = site.get(f"/disease/{slug}").text
        data = whole(site, f"/disease/{slug}.json")
        # Approved: the main list in the page's own first order, then each folded box.
        drawn = parts_of(page, 'id="panel-approved"', APPROVED_PARTS, 'id="panel-trials"')
        same_rows(data, "approved", drawn, APPROVED_PARTS, slug)
        assert len(rows_of(data, "approved", "main")) == data["counts"]["approved"]["n"], slug
        # In trials: the main list, then its folded boxes. The tab's count counts every one of them.
        drawn = parts_of(page, 'id="panel-trials"', TRIAL_PARTS, 'id="panel-clues"')
        same_rows(data, "in_trials", drawn, TRIAL_PARTS, slug)
        trials = data["tabs"]["in_trials"]
        assert trials["rows_total"] == data["counts"]["in_trials"]["n"], slug
        # New clues: what the page's script draws from /api/clues (draw(): above the opposite-way box).
        clues = site.get("/api/clues", params={"disease_id": data["id"]}).json()
        boxed = set(clues.get("opposite_way_box") or [])
        above = sorted((c["medicine"] for c in clues["new_clues"] if c["id"] not in boxed), key=str.casefold)
        inside = sorted((c["medicine"] for c in clues["new_clues"] if c["id"] in boxed), key=str.casefold)
        tab = data["tabs"]["new_clues"]
        assert tab is not None, slug
        assert names(rows_of(data, "new_clues", "main")) == above, slug
        assert names(rows_of(data, "new_clues", "opposite_way")) == inside, slug
        assert len(above) == data["counts"]["new_clues"]["n"], slug
        assert tab["rows_total"] == len(clues["new_clues"]), slug
        with_clues += bool(tab["rows_total"])
    assert with_clues >= 10


def test_every_disease_row_has_its_fields_and_the_pages_words(site, built):  # noqa: F811
    red_seen = grey_seen = 0
    for slug in disease_slugs(built):
        page = html.unescape(site.get(f"/disease/{slug}").text)
        data = whole(site, f"/disease/{slug}.json")
        for tab in ("approved", "in_trials", "new_clues"):
            for row in data["tabs"][tab]["rows"]:
                assert ROW_KEYS <= set(row), (slug, tab, row)
                assert isinstance(row["sources"], list) and all(s.startswith("https://") for s in row["sources"])
                assert isinstance(row["grey"], list)
                if tab == "new_clues":
                    continue  # drawn by the script, not in the HTML
                if row["red"]:
                    red_seen += 1
                    assert row["red"] in page, (slug, row["name"])
                for line in row["grey"]:
                    grey_seen += 1
                    assert line in page, (slug, row["name"], line)
                for link in row["sources"]:
                    assert html.unescape(link) in page, (slug, row["name"], link)
    assert red_seen >= 1 and grey_seen >= 10


def test_a_red_line_comes_with_its_hand_correction_id(site, built):  # noqa: F811
    seen = 0
    for slug in disease_slugs(built):
        data = whole(site, f"/disease/{slug}.json")
        for row in data["tabs"]["approved"]["rows"]:
            for entry in row["hand_corrections"]:
                assert set(entry) == {"id", "list", "status"}
                assert re.fullmatch(r"C-\d{3,}", entry["id"])
                assert entry["status"] == data_json.IN_FORCE
            if row["red"]:
                seen += 1
                assert any(e["list"] == "corrections" for e in row["hand_corrections"]), (slug, row["name"])
    assert seen >= 1


def test_the_hand_entries_are_read_from_the_lists():
    corrections = json.loads((pathlib.Path(data_json.__file__).parent / "corrections.json").read_text())
    one = corrections[0]
    found = data_json.hand_entries(one["medicine_id"], one["disease_id"])
    assert {"id": one["id"], "list": "corrections", "status": "in force"} in found
    assert data_json.hand_entries(None, one["disease_id"]) == []
    salts = json.loads((pathlib.Path(data_json.__file__).parent / "salt_parents.json").read_text())
    salt, entry = next(iter(salts.items()))
    assert entry["id"] in [e["id"] for e in data_json.hand_entries(entry["parent"], "MONDO_0000001")]


# ------------------------------------------------------------------ the medicine pages

def test_medicine_rows_equal_their_pages(site, built):  # noqa: F811
    from moonlight import medicine_page
    full = [s for s, p in medicine_slugs(built) if p == medicine_page.FULL]
    assert len(full) >= 5
    busy = 0
    for slug in full:
        page = site.get(f"/medicine/{slug}").text
        data = whole(site, f"/medicine/{slug}.json")
        approved = page[page.index('id="panel-approved"'):page.index('id="panel-trials"')]
        cut = {m: approved.find(f'id="{m}"') for m in ("approved-cards", "wider-box", "no-regulator-box")}
        ends = sorted(v for v in cut.values() if v >= 0) + [len(approved)]
        for marker, box in (("approved-cards", "main"), ("wider-box", "wider_group"),
                            ("no-regulator-box", "no_regulator_record")):
            at = cut[marker]
            drawn = approved[at:next(e for e in ends if e > at)] if at >= 0 else ""
            assert names(rows_of(data, "approved", box)) == card_names(drawn, "disease-name"), (slug, box)
        assert len(rows_of(data, "approved", "main")) == data["counts"]["approved"]["n"], slug
        trials = page[page.index('id="panel-trials"'):]
        trials = trials[:trials.index("</section>")]
        drawn = [text_of(n) for n in re.findall(r'<li class="trow"[^>]*><a [^>]*>.*?<span>(.*?)</span></a>', trials)]
        assert names(rows_of(data, "in_trials")) == drawn, slug
        assert data["tabs"]["in_trials"]["rows_total"] == data["counts"]["in_trials"]["n"], slug
        clues = site.get("/api/medicine-clues", params={"id": data["id"]})
        assert clues.status_code == 200, slug
        drawn = sorted((r["disease"] for r in clues.json()["rows"]), key=str.casefold)
        assert names(rows_of(data, "new_clues")) == drawn, slug
        assert a_to_z(rows_of(data, "new_clues")), slug
        busy += bool(data["tabs"]["approved"]["rows_total"] and data["tabs"]["in_trials"]["rows_total"]
                     and data["tabs"]["new_clues"]["rows_total"])
    assert busy >= 5  # at least 5 medicines whose three tabs all hold rows


def test_a_medicine_answer_has_no_chemistry_block_until_chem1(site, built):  # noqa: F811
    for slug, _page in medicine_slugs(built):
        data = whole(site, f"/medicine/{slug}.json")
        assert "chemistry" not in data, slug


# ------------------------------------------------------------------ the protein pages

def test_protein_rows_equal_their_pages(site, built):  # noqa: F811
    slugs = protein_slugs(built)
    assert len(slugs) >= 5
    busy = 0
    for slug in slugs:
        page = site.get(f"/protein/{slug}").text
        data = whole(site, f"/protein/{slug}.json")
        medicines = re.findall(r'<li class="mrow" data-medicine="([^"]+)"', page)
        assert [r["id"] for r in rows_of(data, "medicines")] == medicines, slug
        section = page[page.index('id="diseases"'):]
        section = section[:section.index("</section>")]
        main = section.split('id="wide-box"')[0]
        wide = section.split('id="wide-box"')[1] if 'id="wide-box"' in section else ""
        assert [r["id"] for r in rows_of(data, "diseases", "main")] == re.findall(r'data-disease="([^"]+)"', main)
        assert [r["id"] for r in rows_of(data, "diseases", "wide_groups")] == re.findall(
            r'data-disease="([^"]+)"', wide)
        clues = site.get("/api/protein-clues", params={"id": data["id"]})
        assert clues.status_code == 200, slug
        drawn = [r["disease"] for r in clues.json()["rows"]]
        assert names(rows_of(data, "new_clues")) == drawn, slug
        assert a_to_z(rows_of(data, "new_clues")), slug
        for row in rows_of(data, "new_clues"):
            assert [m["name"] for m in row["medicines"]] == sorted((m["name"] for m in row["medicines"]),
                                                                  key=str.casefold)
        busy += bool(data["tabs"]["medicines"]["rows_total"] and data["tabs"]["diseases"]["rows_total"]
                     and data["tabs"]["new_clues"]["rows_total"])
    assert busy >= 5


def test_a_protein_answer_names_its_uniprot_id_and_no_alphafold_link_until_3d1(site, built):  # noqa: F811
    ids = protein_page.shape_ids(pathlib.Path(protein_page.SHAPE_IDS_FILE))
    for slug in protein_slugs(built):
        data = whole(site, f"/protein/{slug}.json")
        assert data["uniprot_id"] is None  # the test site pins no shapes (no_shape_ids.json)
        assert "alphafold_file" not in data
    assert ids  # the real file pins some


# ------------------------------------------------------------------ clues: A to Z, no rank, the research line

def every_answer(site, built):  # noqa: F811
    for slug in disease_slugs(built):
        yield whole(site, f"/disease/{slug}.json")
    for slug, _page in medicine_slugs(built):
        yield whole(site, f"/medicine/{slug}.json")
    for slug in protein_slugs(built):
        yield whole(site, f"/protein/{slug}.json")


def test_clues_are_a_to_z_with_no_rank_and_the_research_line_whenever_clues_are(site, built):  # noqa: F811
    seen = 0
    for data in every_answer(site, built):
        tab = (data.get("tabs") or {}).get("new_clues")
        has_clues = bool(tab and tab["rows_total"])
        if has_clues:
            seen += 1
            for box in ("main", "opposite_way"):
                assert a_to_z(rows_of(data, "new_clues", box)), data["url"]
            assert data["research"] == RESEARCH, data["url"]
        else:
            assert "research" not in data, data["url"]
        assert not (set(keys_in(data.get("tabs"))) & NO_RANK), data["url"]
        assert data["safety"] == SAFETY, data["url"]
        assert data["build"] == helper.FIXED_FINGERPRINT == version.FINGERPRINT
        assert data["release"] == "Open Targets " + ot_copy.release()
    assert seen >= 20


def test_the_research_line_is_the_tickets_words():
    assert data_json.RESEARCH_LINE == RESEARCH


# ------------------------------------------------------------------ size

def made_up(n):
    rows = [{"name": f"m{i:03d}", "id": f"CHEMBL{i}", "url": None, "sources": [], "hand_corrections": [],
             "box": "main", "red": None, "grey": []} for i in range(n)]
    return {"safety": SAFETY, "url": "https://moonlightclues.com/disease/x",
            "tabs": {"approved": data_json._tab(rows[:3], "/disease/x"),
                     "in_trials": data_json._tab(rows, "/disease/x", "trials"), "new_clues": None}}


def test_a_tab_holds_at_most_200_rows_with_the_count_and_the_address_for_the_rest():
    tab = data_json.shaped(made_up(250))["tabs"]["in_trials"]
    assert len(tab["rows"]) == 200 and tab["rows_total"] == 250
    assert tab["cursor"] == "0" and tab["next_cursor"] == "200"
    assert tab["rest"] == "https://moonlightclues.com/disease/x?tab=trials"
    small = data_json.shaped(made_up(250))["tabs"]["approved"]
    assert small["rows_total"] == 3 and small["next_cursor"] is None and small["rest"] is None


def test_every_answer_keeps_each_tab_to_200_rows(site, built):  # noqa: F811
    for path in ([f"/disease/{s}.json" for s in disease_slugs(built)]
                 + [f"/medicine/{s}.json" for s, _ in medicine_slugs(built)]
                 + [f"/protein/{s}.json" for s in protein_slugs(built)]):
        for query in ("", "?detail=full"):
            _, data = get_json(site, path + query)
            for name, tab in (data.get("tabs") or {}).items():
                if tab is None:
                    continue
                assert len(tab["rows"]) <= data_json.MAX_ROWS, (path, name)
                more = tab["rows_total"] > len(tab["rows"])
                assert (tab["next_cursor"] is not None) == more, (path, name)
                assert (tab["rest"] is not None) == more, (path, name)


# ------------------------------------------------------------------ never live

def test_no_clues_when_the_copy_does_not_hold_the_disease(site, built, monkeypatch):  # noqa: F811
    monkeypatch.setattr(ot_copy, "holds", lambda disease_id: False)
    asked = []
    monkeypatch.setattr(api, "clues", lambda disease_id: asked.append(disease_id))
    _, data = get_json(site, "/disease/rheumatoid-arthritis.json")
    assert data["tabs"]["new_clues"] is None and "research" not in data
    assert asked == []
    assert data["tabs"]["approved"]["rows_total"] >= 1


def test_a_refused_live_question_still_answers_without_clues(built, monkeypatch):  # noqa: F811
    # DATA1's site refuses every Open Targets call: the answer still comes, with no New clues tab.
    client = _client(built, monkeypatch)
    try:
        _, data = get_json(client, "/disease/rheumatoid-arthritis.json")
        assert data["tabs"]["new_clues"] is None and "research" not in data
        assert data["tabs"]["approved"]["rows_total"] >= 1
    finally:
        ot_copy.forget()
        api.forget_answers()


def test_no_label_text_in_any_answer(site, built):  # noqa: F811
    for data in every_answer(site, built):
        text = json.dumps(data)
        for word in ("BOXED WARNING", "INDICATIONS AND USAGE", "WARNING:"):
            assert word not in text, data["url"]
