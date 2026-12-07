"""Ticket OT2. The move to Open Targets 26.12.

1. The copy builder keeps NP1's target_name column (the mechanism row's
   targetName, as the 26.12 drug_mechanism_of_action file names it) in moa.
2. No live Open Targets call is left on /api/v4: a search of the code.

Reads files only; no network.
"""

import importlib.util
import json
import pathlib
import re

import pytest
import sqlite3

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ot = _script("build_ot_copy")


# ------------------------------------------------ 1. moa.target_name

def _empty(**change):
    tables = dict(diseases=[], targets=[], drugs=[], warnings=[], mechanisms=[],
                  indications=[("i1", "CHEMBL1", "EFO_1", "APPROVAL", [])],
                  clinical_targets=[], reports=[])
    tables["drugs"] = [("CHEMBL1", "ONE", "APPROVAL", None, [])]
    tables.update(change)
    return ot.Sources(**tables)


def test_moa_has_a_target_name_column_after_targets():
    lite = sqlite3.connect(":memory:")
    lite.executescript(ot.SCHEMA)
    columns = [row[1] for row in lite.execute("pragma table_info(moa)")]
    assert columns == ["seq", "drug_id", "action_type", "targets", "target_name"]


def test_target_name_is_kept_as_the_file_gives_it(tmp_path):
    # EXAMPLE: one mechanism row of 26.12, its targetName kept letter for letter.
    path = tmp_path / "db.sqlite"
    sources = _empty(mechanisms=[(["CHEMBL1"], "INHIBITOR", ["ENSG_A", "ENSG_B"],
                                  "Cyclooxygenase")])
    ot.fill_database(path, "26.12", sources, [], [], [], log=lambda line: None)
    con = ot.open_read_only(path)
    assert con.execute("select drug_id, action_type, targets, target_name from moa").fetchall() == [
        ("CHEMBL1", "INHIBITOR", '["ENSG_A","ENSG_B"]', "Cyclooxygenase")]


def test_an_older_three_part_row_gets_no_target_name(tmp_path):
    path = tmp_path / "db.sqlite"
    ot.fill_database(path, "26.09", _empty(mechanisms=[(["CHEMBL1"], "AGONIST", ["ENSG_A"])]),
                     [], [], [], log=lambda line: None)
    con = ot.open_read_only(path)
    assert con.execute("select target_name from moa").fetchall() == [(None,)]


def test_the_real_build_reads_targetName_from_the_mechanism_file():
    asked = []

    class Con:
        def execute(self, sql):
            asked.append(sql)
            return self

        def fetchall(self):
            return []

    ot.DuckSources(Con(), ROOT).mechanisms()
    assert re.search(r"select chemblIds, actionType, targets, targetName\b", asked[0])


# ----------------------------------------- 2. no live call on /api/v4

OLD_PATH = "/api/v4"
# Folders and files that hold code or settings a run reads. docs/, fixtures/,
# tickets and reports only describe the past.
CODE_PLACES = ("moonlight", "scripts", "web", "deploy", ".github", "cli.py", "Dockerfile")
CODE_SUFFIXES = {".py", ".html", ".js", ".json", ".yml", ".yaml", ".sh", ".toml", ".cfg", ".txt", ""}


def _code_files():
    for place in CODE_PLACES:
        path = ROOT / place
        files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file())
        for file in files:
            if file.suffix in CODE_SUFFIXES and "__pycache__" not in file.parts:
                yield file


def test_no_code_or_setting_names_the_old_api_path():
    found = []
    for file in _code_files():
        try:
            text = file.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if OLD_PATH in line:
                found.append(f"{file.relative_to(ROOT)}:{number}: {line.strip()}")
    assert not found, "still on /api/v4:\n" + "\n".join(found)


def test_the_search_would_catch_the_old_address(tmp_path):
    # The search itself works: the address fetch.py used before OT2 is caught.
    assert OLD_PATH in "https://api.platform.opentargets.org/api/v4/graphql"
    assert any(f.name == "fetch.py" for f in _code_files())


def test_fetch_asks_the_26_12_address():
    from moonlight import fetch
    assert fetch.URL == "https://api.2612.platform.opentargets.org/graphql"


def test_every_script_that_asks_open_targets_uses_the_same_address():
    from moonlight import fetch
    for name in ("build_names", "probe_schema", "pick_protein_shapes"):
        text = (ROOT / "scripts" / f"{name}.py").read_text(encoding="utf-8")
        addresses = set(re.findall(r"https://api[.\w]*\.opentargets\.org/[\w/]*", text))
        assert addresses <= {fetch.URL}, (name, addresses)


# ------------------------------------- 3. moved addresses (26.12 ids and names)

ba = _script("build_addresses")


def _row(disease_id, name, areas=("MONDO_0005151",)):
    return (disease_id, name, list(areas))


OLD = {"slugs": {"HP_1": "aphasia", "EFO_2": "old-name", "EFO_3": "gone-for-good",
                 "EFO_9": "ms-measurement", "MONDO_5": "kept"},
       "measurements": []}
ROWS_26_12 = [_row("MONDO_1", "aphasia"), _row("EFO_2", "new name"), _row("MONDO_5", "kept"),
              _row("EFO_9", "ms measurement", [ba.MEASUREMENT_AREA]), _row("MONDO_9", "ms")]


def test_plan_finds_retired_renamed_and_the_hand_measurement_move():
    # EXAMPLE: HP_1 is retired and merged into MONDO_1 (obsoleteTerms); EFO_3 is
    # retired with no successor; EFO_2 is renamed; EFO_9 became a measurement
    # and the hand list sends its address to MONDO_9.
    moves = ba.plan_moves(ROWS_26_12, OLD, successors={"HP_1": "MONDO_1"}, release="26.12",
                          measurement_moves={"EFO_9": "MONDO_9"})
    assert moves["retired"] == {
        "EFO_3": {"slug": "gone-for-good", "to": None, "why": "retired in 26.12, no successor"},
        "EFO_9": {"slug": "ms-measurement", "to": "MONDO_9",
                  "why": "a measurement in 26.12; its address goes to MONDO_9 (hand list)"},
        "HP_1": {"slug": "aphasia", "to": "MONDO_1",
                 "why": "retired in 26.12, merged into MONDO_1 (obsoleteTerms)"},
    }
    assert moves["renamed"] == {"old-name": "EFO_2"}
    assert moves["release"] == "26.12"


def test_with_moves_the_file_follows_the_new_release():
    moves = ba.plan_moves(ROWS_26_12, OLD, successors={"HP_1": "MONDO_1"}, release="26.12",
                          measurement_moves={"EFO_9": "MONDO_9"})
    got = ba.build_addresses(ROWS_26_12, existing=OLD, moves=moves)
    # The retired ids leave the file; their addresses stay taken (in moves).
    # The successor cannot have the retired id's address, so it gets its tail.
    assert got["slugs"] == {"EFO_2": "new-name", "MONDO_1": "aphasia-mondo",
                            "MONDO_5": "kept", "MONDO_9": "ms"}
    assert got["measurements"] == ["EFO_9"]


def test_without_moves_the_old_rules_still_stop():
    with pytest.raises(ba.AddressError):
        ba.build_addresses(ROWS_26_12, existing=OLD)


def test_a_moved_address_is_never_given_again():
    moves = {"release": "26.12", "retired": {"EFO_3": {"slug": "gone-for-good", "to": None, "why": "x"}},
             "renamed": {"old-name": "EFO_2"}}
    got = ba.build_addresses([_row("EFO_2", "new name"), _row("MONDO_7", "old name"),
                              _row("MONDO_8", "gone for good")],
                             existing={"slugs": {"EFO_2": "old-name"}, "measurements": []}, moves=moves)
    assert got["slugs"]["MONDO_7"] == "old-name-mondo"
    assert got["slugs"]["MONDO_8"] == "gone-for-good-mondo"


def test_a_new_id_whose_name_a_live_id_holds_gets_its_tail_in_a_move():
    # Two live ids, one name (pure red cell aplasia in 26.12): the old one keeps
    # its address, the new one gets the clash tail against it.
    old = {"slugs": {"MONDO_0001705": "pure-red-cell-aplasia"}, "measurements": []}
    rows = [_row("MONDO_0001705", "pure red-cell aplasia"), _row("HP_0012410", "Pure red cell aplasia")]
    moves = ba.plan_moves(rows, old, successors={}, release="26.12", measurement_moves={})
    got = ba.build_addresses(rows, existing=old, moves=moves)
    assert got["slugs"]["HP_0012410"] == "pure-red-cell-aplasia-hp"


def test_moves_merge_with_an_earlier_moves_file():
    earlier = {"release": "26.12", "retired": {"EFO_3": {"slug": "gone-for-good", "to": None, "why": "x"}},
               "renamed": {"older-name": "EFO_2"}}
    moves = ba.plan_moves([_row("EFO_2", "newest name")], {"slugs": {"EFO_2": "old-name"}, "measurements": []},
                          successors={}, release="27.03", measurement_moves={}, earlier=earlier)
    assert moves["retired"] == earlier["retired"]
    assert moves["renamed"] == {"older-name": "EFO_2", "old-name": "EFO_2"}
    assert moves["release"] == "27.03"


def test_the_committed_moves_file_matches_ot1():
    # OT1 (docs/OT1_26_12_diff.md section 1): 117 page ids retired (114 merged,
    # 3 with no successor), 29 renamed ids whose address moves, and the one
    # measurement move, EFO_0803536 -> MONDO_0005301.
    moves = json.loads((ROOT / "moonlight" / "moved_addresses.json").read_text(encoding="utf-8"))
    retired = {i: e for i, e in moves["retired"].items() if e["why"].startswith("retired")}
    assert len(retired) == 117
    assert sum(1 for e in retired.values() if e["to"] is None) == 3
    assert len(moves["renamed"]) == 29
    assert moves["retired"]["EFO_0803536"]["to"] == "MONDO_0005301"
    addresses = json.loads((ROOT / "moonlight" / "addresses.json").read_text(encoding="utf-8"))
    taken = set(addresses["slugs"].values())
    assert not taken & {e["slug"] for e in moves["retired"].values()}
    assert not taken & set(moves["renamed"])
    assert not set(addresses["slugs"]) & set(moves["retired"])
    for old_slug, disease_id in moves["renamed"].items():
        assert addresses["slugs"][disease_id] != old_slug
    for entry in moves["retired"].values():
        assert entry["to"] is None or entry["to"] in addresses["slugs"]


# ------------------------------------------------ 4. the redirects on the server (302, or 301 with MOVED_ADDRESSES_PERMANENT)

from fastapi.testclient import TestClient  # noqa: E402

from moonlight import api  # noqa: E402

MOVES = {"release": "26.12",
         "retired": {"HP_0002381": {"slug": "aphasia", "to": "MONDO_0000598", "why": "retired in 26.12, merged"},
                     "HP_0007476": {"slug": "lost-one", "to": None, "why": "retired in 26.12, no successor"},
                     "EFO_7": {"slug": "merged-unpaged", "to": "MONDO_7", "why": "retired in 26.12, merged"}},
         "renamed": {"premature-loss-of-teeth": "HP_0006480"}}


class _Pages:
    rows = {"MONDO_0000598": "aphasia-mondo", "HP_0006480": "spontaneous-tooth-loss"}
    record = {}

    def slug_of(self, disease_id):
        return self.rows.get(disease_id)

    def has_id(self, disease_id):
        return disease_id in self.rows

    def by_slug(self, slug):
        return None

    def clash(self, bare):
        return []


@pytest.fixture
def moved_site(tmp_path, monkeypatch):
    path = tmp_path / "moved_addresses.json"
    path.write_text(json.dumps(MOVES))
    monkeypatch.setattr(api, "MOVED_FILE", path)
    api._moves.cache_clear()
    monkeypatch.setattr(api, "_pages", _Pages())
    yield TestClient(api.app, follow_redirects=False)
    api._moves.cache_clear()


@pytest.mark.parametrize("asked, goes", [
    ("/disease/aphasia", "/disease/aphasia-mondo"),                       # retired slug -> successor
    ("/disease/aphasia?tab=trials&order=az", "/disease/aphasia-mondo?tab=trials&order=az"),
    ("/disease/HP_0002381", "/disease/aphasia-mondo"),                    # retired id -> successor
    ("/disease/lost-one", "/diseases"),                                   # no successor -> A to Z
    ("/disease/HP_0007476", "/diseases"),
    ("/disease/merged-unpaged", "/diseases"),                             # successor has no page -> A to Z
    ("/disease/premature-loss-of-teeth", "/disease/spontaneous-tooth-loss"),  # renamed
    ("/disease/premature-loss-of-teeth?tab=approved", "/disease/spontaneous-tooth-loss?tab=approved"),
])
def test_moved_addresses_answer_302_while_the_setting_is_off(moved_site, monkeypatch, asked, goes):
    # MAIN 9 (6 Dec): 302 until MOVED_ADDRESSES_PERMANENT is turned on (off at merge; a later ticket turns it on).
    monkeypatch.delenv(api.MOVED_PERMANENT_SETTING, raising=False)
    answer = moved_site.get(asked)
    assert answer.status_code == 302
    assert answer.headers["location"] == goes


@pytest.mark.parametrize("asked, goes", [
    ("/disease/aphasia", "/disease/aphasia-mondo"),                       # retired slug
    ("/disease/HP_0002381", "/disease/aphasia-mondo"),                    # retired id
    ("/disease/lost-one", "/diseases"),                                   # no successor
    ("/disease/premature-loss-of-teeth", "/disease/spontaneous-tooth-loss"),  # renamed slug
])
def test_moved_addresses_answer_301_with_the_setting_on(moved_site, monkeypatch, asked, goes):
    monkeypatch.setenv(api.MOVED_PERMANENT_SETTING, "1")
    answer = moved_site.get(asked)
    assert answer.status_code == 301
    assert answer.headers["location"] == goes


def test_the_setting_is_named_moved_addresses_permanent():
    assert api.MOVED_PERMANENT_SETTING == "MOVED_ADDRESSES_PERMANENT"


def test_the_old_link_of_a_retired_id_goes_to_its_successor(moved_site, monkeypatch):
    monkeypatch.setenv(api.REDIRECT_SETTING, "1")
    monkeypatch.delenv(api.MOVED_PERMANENT_SETTING, raising=False)
    monkeypatch.setattr(api, "_og_title", lambda disease_id: api._HOME_TITLE)
    answer = moved_site.get("/?disease=HP_0002381&tab=trials")
    assert answer.status_code == 302
    assert answer.headers["location"] == "/disease/aphasia-mondo?tab=trials"


def test_an_unknown_slug_is_still_a_404(moved_site):
    assert moved_site.get("/disease/never-was-a-page").status_code == 404


def test_a_missing_moves_file_moves_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "MOVED_FILE", tmp_path / "none.json")
    api._moves.cache_clear()
    monkeypatch.setattr(api, "_pages", _Pages())
    site = TestClient(api.app, follow_redirects=False)
    assert site.get("/disease/aphasia").status_code == 404
    api._moves.cache_clear()


# ------------------------------- 5. the copy's gates on 26.12 (OT1's C1, C2)

def test_tied_scores_count_as_one_place():
    live = [("A", 0.9), ("B", 0.5), ("C", 0.5), ("D", 0.1)]
    assert ot.same_order_with_ties(live, ["A", "C", "B", "D"])      # a tie, broken another way
    assert ot.same_order_with_ties(live, ["A", "B", "C", "D"])
    assert not ot.same_order_with_ties(live, ["B", "A", "C", "D"])  # a real swap
    assert not ot.same_order_with_ties(live, ["A", "B", "C", "E"])  # another set


def test_26_12_has_its_own_reference_and_26_09_keeps_its_own():
    assert ot.reference_dir("26.12") == ot.REFERENCE_DIR / "26.12"
    assert ot.reference_dir("26.09") == ot.REFERENCE_DIR
    assert ot.medicine_order(ot.REFERENCE_DIR / "26.12") == ot.BY_DRUG_ID
    assert ot.medicine_order(ot.REFERENCE_DIR) == ""
    top, drugs = ot.load_reference(ot.REFERENCE_DIR / "26.12")
    assert sorted(top) == sorted(ot.load_reference()[0])  # the same 11 diseases
    assert sum(len(v["rows"]) for v in top.values()) == 275
    for rows in drugs.values():
        assert rows == ot.by_drug_id(rows)


def test_cut_reference_live_pages_the_list_and_keeps_it_by_drug_id(tmp_path):
    def row(drug_id):
        w = {"count": 1, "rows": [{"warningType": "Black Box Warning"}]}
        return {"maxClinicalStage": "APPROVAL",
                "drug": {"id": drug_id, "name": drug_id, "maximumClinicalStage": "APPROVAL",
                         "drugWarnings": w, "parentMolecule": None, "childMolecules": []},
                "clinicalReports": [{"url": "u", "clinicalStage": "APPROVAL", "source": "FDA"}]}
    pages = [[row("CHEMBL9")] * 1 + [row("CHEMBL2")], [row("CHEMBL5")]]
    asked = []

    def post(url, body):
        asked.append(body["variables"])
        if "dataVersion" in body["query"]:
            return {"data": {"meta": {"dataVersion": {"year": "26", "month": "12"}}}}
        if "associatedTargets" in body["query"]:
            return {"data": {"disease": {"name": "x", "associatedTargets": {"rows": [
                {"score": 0.5, "target": {"id": "ENSG_A"}, "datatypeScores": [{"id": "clinical", "score": 1}]}]}}}}
        index = body["variables"]["page"]["index"]
        return {"data": {"disease": {"drugAndClinicalCandidates": {"count": 3, "rows": pages[index]}}}}

    ot.cut_reference_live("26.12", tmp_path, {"MONDO_1": "x"}, post=post)
    top, drugs = ot.load_reference(tmp_path)
    assert top["MONDO_1"]["rows"] == [["ENSG_A", 0.5, {"clinical": 1}]]
    assert [r["drug"]["id"] for r in drugs["MONDO_1"]] == ["CHEMBL2", "CHEMBL5", "CHEMBL9"]
    assert drugs["MONDO_1"][0]["drug"]["drugWarnings"] == [{"warningType": "Black Box Warning"}]
    with pytest.raises(RuntimeError, match="not 27.03"):
        ot.cut_reference_live("27.03", tmp_path, {"MONDO_1": "x"}, post=post)


# ------------------------------------------------ names.json: a retired id is named through its successor (MAIN 9)

def test_build_names_names_a_retired_id_through_its_successor(monkeypatch):
    names_script = _script("build_names")
    asked = []

    def fake_fetch(ids):
        asked.append(sorted(ids))
        known = {"CHEMBL1": "ASPIRIN", "MONDO_0007100": "familial amyloid neuropathy"}
        return {i: known[i] for i in ids if i in known}

    monkeypatch.setattr(names_script, "fetch_names", fake_fetch)
    names, mapped, missing = names_script.names_with_moves({"CHEMBL1", "EFO_0700065", "HP_0007476"})
    # MAIN 9 (7 Dec): MONDO_0007100's KEPT name reaches the retired id named through it.
    assert names == {"CHEMBL1": "ASPIRIN", "EFO_0700065": "hereditary ATTR amyloidosis"}
    assert mapped == {"EFO_0700065": "MONDO_0007100"}
    assert missing == ["HP_0007476"]  # retired with no successor: still missing, and the build stops
    assert asked[-1] == ["MONDO_0007100"]


def test_the_committed_names_file_names_c_296s_old_id_as_its_successor():
    names = json.loads((ROOT / "moonlight" / "names.json").read_text(encoding="utf-8"))
    # MAIN 9 (7 Dec): the successor's KEPT name, "hereditary ATTR amyloidosis" (was 26.12's own name).
    assert names["EFO_0700065"] == names.get("MONDO_0007100", "hereditary ATTR amyloidosis") == "hereditary ATTR amyloidosis"


# MAIN 9 (7 Dec): one KEPT row, like Factor VIII's. MONDO_0007100 keeps the name patients, doctors and
# tafamidis' label use, "hereditary ATTR amyloidosis", not 26.12's older, narrower "familial amyloid
# neuropathy"; the retired EFO_0700065 (C-296) is named through it. UNSIGNED, on Kashish's sheet.

def test_build_names_keeps_hereditary_attr_amyloidosis(monkeypatch):
    names_script = _script("build_names")
    assert names_script.KEPT["MONDO_0007100"] == "hereditary ATTR amyloidosis"

    def fake_fetch(ids):
        known = {"MONDO_0007100": "familial amyloid neuropathy"}
        return {i: known[i] for i in ids if i in known}

    monkeypatch.setattr(names_script, "fetch_names", fake_fetch)
    names, mapped, missing = names_script.names_with_moves({"MONDO_0007100", "EFO_0700065"})
    assert names == {"MONDO_0007100": "hereditary ATTR amyloidosis", "EFO_0700065": "hereditary ATTR amyloidosis"}
    assert mapped == {"EFO_0700065": "MONDO_0007100"} and missing == []

