"""Ticket 3.61: widen trial matching to the register's condition names.

The trial file already links a trial to a disease when Open Targets does
(study_diseases, ticket R1). Ticket 3.61 adds a second kind of link: a trial
is also linked to a disease when one of the conditions the register lists for
the trial equals the disease's name or one of its exact synonyms from Open
Targets, after lower-casing and trimming. Nothing else matches: no partial
words, no accents folded, no brackets cut off.

No network. fixtures/trials_3_61/register_fragile_x.json is the answer of the
live ClinicalTrials.gov API v2 (1 Dec 2026) for fragile X syndrome, recruiting
or by invitation; ot_diseases.json holds four rows of Open Targets 26.09's
disease dataset (id, name, exactSynonyms).
"""

import importlib.util
import json
import pathlib
import sqlite3

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "fixtures" / "trials_3_61"


def _load_builder():
    spec = importlib.util.spec_from_file_location("build_trials", ROOT / "scripts" / "build_trials.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bt = _load_builder()
REGISTER = json.loads((FIXTURES / "register_fragile_x.json").read_text(encoding="utf-8"))["studies"]
DISEASES = json.loads((FIXTURES / "ot_diseases.json").read_text(encoding="utf-8"))["diseases"]
FXS = "MONDO_0010383"

# The twelve interventional studies of the fragile X audit (FRAGILE_X_AUDIT.md).
AUDIT = ["NCT07209462", "NCT06261502", "NCT00768820", "NCT06081348", "NCT05301361",
         "NCT07654114", "NCT06740162", "NCT06868979", "NCT05957549", "NCT06560242",
         "NCT06227780", "NCT03836300"]
# NCT06868979 lists only "Fragile X Syndrome (FXS)": the name with a bracket
# after it. That is a partial match, so by this ticket's rule it is not linked.
PARTLY_ONLY = "NCT06868979"


def interventional_conditions():
    return {nct: found["conditions"] for nct, found in REGISTER.items()
            if found["studyType"] == "INTERVENTIONAL"}


def index():
    return bt.disease_name_index(DISEASES)


# ------------------------------------------------------------ the name index

def test_index_holds_each_name_and_exact_synonym_lower_cased_and_trimmed():
    rows = [{"id": "D1", "name": " Fragile X Syndrome ", "exactSynonyms": ["FXS ", "Martin-Bell syndrome"]},
            {"id": "D2", "name": "Something", "exactSynonyms": None}]
    assert bt.disease_name_index(rows) == {"fragile x syndrome": ["D1"], "fxs": ["D1"],
                                           "martin-bell syndrome": ["D1"], "something": ["D2"]}


def test_a_name_shared_by_two_diseases_lists_both_ids_once_each_sorted():
    rows = [{"id": "D2", "name": "Ataxia", "exactSynonyms": ["ataxia", "Ataxia"]},
            {"id": "D1", "name": "ataxia", "exactSynonyms": []}]
    assert bt.disease_name_index(rows) == {"ataxia": ["D1", "D2"]}


def test_an_empty_name_is_never_indexed():
    rows = [{"id": "D1", "name": "", "exactSynonyms": ["  ", None]}]
    assert bt.disease_name_index(rows) == {}


# ------------------------------------------------------------- the matching

def test_the_fragile_x_trials_named_in_the_audit_appear():
    links = bt.register_condition_links(interventional_conditions(), index())
    linked = {nct for disease, nct in links if disease == FXS}
    expected = set(AUDIT) - {PARTLY_ONLY}
    assert expected <= linked
    # The three the page already showed are among them (Open Targets links them too).
    assert {"NCT07209462", "NCT06261502", "NCT00768820"} <= linked
    # The seven the audit found missing from the file's links are new here.
    assert {"NCT06081348", "NCT05301361", "NCT07654114", "NCT06740162",
            "NCT05957549", "NCT06560242", "NCT06227780", "NCT03836300"} <= linked


def test_a_trial_whose_condition_only_partly_matches_does_not():
    # "Fragile X Syndrome (FXS)" contains the disease name but is not equal to it.
    assert REGISTER[PARTLY_ONLY]["conditions"] == ["Fragile X Syndrome (FXS)", "Creatine Transporter Deficiency"]
    links = bt.register_condition_links({PARTLY_ONLY: REGISTER[PARTLY_ONLY]["conditions"]}, index())
    assert links == []


@pytest.mark.parametrize("condition", [
    "Fragile X",                                    # a part of the name
    "Fragile X Syndrome (FXS)",                     # the name and more
    "fragile X syndrome, type 1",                   # the name and more
    "syndrome",                                     # a word of the name
    "Fragile",                                      # one word
    "Frajile X syndrome",                           # a misspelling: no fuzzy rule
    "Meniere's disease and tinnitus",               # the synonym and more
    "Ménière's disease",                            # accents are not folded
])
def test_partial_or_fuzzy_conditions_do_not_match(condition):
    assert bt.register_condition_links({"NCT00000001": [condition]}, index()) == []


def test_a_condition_that_contains_the_words_only_links_to_the_disease_it_names():
    # Fragile X-associated tremor/ataxia syndrome is a disease of its own in Open Targets.
    links = bt.register_condition_links(
        {"NCT00000001": ["Fragile X-associated tremor/ataxia syndrome"]}, index())
    assert links == [("MONDO_0010382", "NCT00000001")]


@pytest.mark.parametrize("condition, disease", [
    ("fragile x syndrome", FXS),
    ("FRAGILE X SYNDROME", FXS),
    ("  Fragile X Syndrome\t", FXS),
    ("FXS", FXS),
    ("Martin-Bell syndrome", FXS),
    ("Meniere's disease", "MONDO_0007972"),
])
def test_exact_name_or_exact_synonym_matches_after_lower_casing_and_trimming(condition, disease):
    assert bt.register_condition_links({"NCT00000001": [condition]}, index()) == [(disease, "NCT00000001")]


def test_one_matching_condition_among_others_is_enough_and_each_pair_comes_once():
    links = bt.register_condition_links(
        {"NCT00000002": ["Autism", "Fragile X Syndrome", "fragile x syndrome", "FXS"]}, index())
    assert links == [(FXS, "NCT00000002")]


def test_a_name_shared_by_two_diseases_links_both():
    rows = [{"id": "D1", "name": "Ataxia", "exactSynonyms": []},
            {"id": "D2", "name": "Other", "exactSynonyms": ["ataxia"]}]
    links = bt.register_condition_links({"NCT00000003": ["Ataxia"]}, bt.disease_name_index(rows))
    assert links == [("D1", "NCT00000003"), ("D2", "NCT00000003")]


def test_a_trial_with_no_conditions_links_to_nothing():
    assert bt.register_condition_links({"NCT00000004": [], "NCT00000005": None}, index()) == []


def test_links_come_sorted_and_the_same_for_any_input_order():
    conditions = interventional_conditions()
    a = bt.register_condition_links(conditions, index())
    b = bt.register_condition_links(dict(reversed(list(conditions.items()))), index())
    assert a == b == sorted(a)


# ------------------------------------------------------------ the register read

def _page(studies, token=None):
    page = {"studies": [{"protocolSection": {
        "identificationModule": {"nctId": nct},
        "statusModule": {"overallStatus": status},
        "conditionsModule": {"conditions": conditions}}} for nct, status, conditions in studies]}
    if token:
        page["nextPageToken"] = token
    return page


def test_the_register_is_read_for_interventional_studies_conditions_and_status_only():
    url = bt.conditions_url()
    assert "StudyType" in url and "INTERVENTIONAL" in url
    assert "conditionsModule.conditions" in url
    assert "overallStatus" in url
    assert "pageSize=1000" in url
    assert "filter.ids" not in url
    assert "pageToken=abc" in bt.conditions_url("abc")


def test_the_register_read_follows_next_page_tokens_and_saves_every_page(tmp_path):
    answers = {None: _page([("NCT00000001", "RECRUITING", ["A", "B"])], "t1"),
               "t1": _page([("NCT00000002", "COMPLETED", ["C"]), ("NCT00000003", "RECRUITING", [])])}
    seen = []

    def get(url):
        token = None
        if "pageToken=" in url:
            token = url.split("pageToken=")[1].split("&")[0]
        seen.append(token)
        return 200, json.dumps(answers[token]).encode()

    fetcher = bt.Fetcher(get=get, sleep=lambda s: None, gap=0)
    found = bt.fetch_register_conditions(tmp_path, False, fetcher)
    assert seen == [None, "t1"]
    assert found == {"NCT00000001": {"status": "RECRUITING", "conditions": ["A", "B"]},
                     "NCT00000002": {"status": "COMPLETED", "conditions": ["C"]},
                     "NCT00000003": {"status": "RECRUITING", "conditions": []}}
    # Offline, the saved pages give the same answer and no call is made.
    again = bt.fetch_register_conditions(tmp_path, True, bt.Fetcher(
        get=lambda url: pytest.fail("network used"), sleep=lambda s: None, gap=0))
    assert again == found


def test_the_register_read_offline_without_saved_pages_stops(tmp_path):
    with pytest.raises(FileNotFoundError):
        bt.fetch_register_conditions(tmp_path, True)


# ------------------------------------------------------------------ the file

def _study(nct, status="RECRUITING", conditions=None):
    study = {"protocolSection": {
        "identificationModule": {"nctId": nct, "briefTitle": "t " + nct},
        "statusModule": {"overallStatus": status,
                         "startDateStruct": {"date": "2025-01", "type": "ACTUAL"},
                         "lastUpdatePostDateStruct": {"date": "2026-01-01", "type": "ACTUAL"}},
        "designModule": {"studyType": "INTERVENTIONAL", "phases": ["PHASE2"]}}}
    return study


def _build(tmp_path, nct_ids, links, name="t.sqlite"):
    out = tmp_path / name
    bt.build(nct_ids, {}, [_study(n) for n in nct_ids],
             {"apiVersion": "2.0.5", "dataTimestamp": "2026-12-01T10:00:00"}, out, "2026-12-01",
             links=links)
    return out


def _rows(path):
    con = sqlite3.connect(str(path))
    try:
        return sorted(con.execute("SELECT disease_id, nct_id, linked_by FROM study_diseases"))
    finally:
        con.close()


def test_the_file_records_how_each_link_was_made(tmp_path):
    ot = [("D1", "NCT00000001"), ("D1", "NCT00000002")]
    register = [("D1", "NCT00000003", "register_condition")]
    out = _build(tmp_path, ["NCT00000001", "NCT00000002", "NCT00000003"], ot + register)
    assert _rows(out) == [("D1", "NCT00000001", "open_targets"),
                          ("D1", "NCT00000002", "open_targets"),
                          ("D1", "NCT00000003", "register_condition")]


def test_a_pair_found_both_ways_is_one_row_made_by_open_targets(tmp_path):
    links = [("D1", "NCT00000001", "register_condition"), ("D1", "NCT00000001")]
    out = _build(tmp_path, ["NCT00000001"], links)
    assert _rows(out) == [("D1", "NCT00000001", "open_targets")]


def test_existing_open_targets_links_are_unchanged(tmp_path):
    rows = [{"id": "nct00000001", "source": "ClinicalTrials.gov",
             "diseases": [{"diseaseId": "D1"}, {"diseaseId": "D2"}]},
            {"id": "nct00000002", "source": "ClinicalTrials.gov", "diseases": [{"diseaseId": "D1"}]}]
    ot = bt.disease_links_from_reports(rows)
    assert ot == [("D1", "NCT00000001"), ("D1", "NCT00000002"), ("D2", "NCT00000001")]
    widened = bt.all_links(ot, [("D1", "NCT00000003"), ("D2", "NCT00000002"), ("D1", "NCT00000001")])
    out = _build(tmp_path, ["NCT00000001", "NCT00000002", "NCT00000003"], widened)
    kept_ot = [(d, n) for d, n, how in _rows(out) if how == "open_targets"]
    assert kept_ot == ot
    assert [(d, n) for d, n, how in _rows(out) if how == "register_condition"] == [
        ("D1", "NCT00000003"), ("D2", "NCT00000002")]


def test_links_given_as_plain_pairs_are_open_targets_links(tmp_path):
    out = _build(tmp_path, ["NCT00000001"], [("D1", "NCT00000001")])
    assert _rows(out) == [("D1", "NCT00000001", "open_targets")]


def test_the_look_up_by_disease_still_uses_the_index(tmp_path):
    out = _build(tmp_path, ["NCT00000001"], [("D1", "NCT00000001")])
    con = sqlite3.connect(str(out))
    plan = " ".join(r[-1] for r in con.execute(
        "EXPLAIN QUERY PLAN SELECT nct_id FROM study_diseases WHERE disease_id = 'D1'"))
    con.close()
    assert "SEARCH study_diseases USING" in plan and "(disease_id=?)" in plan


def test_same_input_same_bytes(tmp_path):
    links = [("D1", "NCT00000001"), ("D1", "NCT00000002", "register_condition")]
    a = _build(tmp_path, ["NCT00000001", "NCT00000002"], links, "a.sqlite")
    b = _build(tmp_path, ["NCT00000002", "NCT00000001"], list(reversed(links)), "b.sqlite")
    assert a.read_bytes() == b.read_bytes()


# ---------------------------------------------------------- the committed file

REAL_FILE = ROOT / "moonlight" / "trials.sqlite"
pytestmark_real = pytest.mark.skipif(not REAL_FILE.exists(), reason="no moonlight/trials.sqlite")
MAX_BYTES = 52_428_800


@pytestmark_real
def test_real_file_is_under_the_size_limit():
    assert REAL_FILE.stat().st_size <= MAX_BYTES


@pytestmark_real
def test_real_file_links_the_fragile_x_audit_trials_to_fragile_x():
    con = sqlite3.connect(f"file:{REAL_FILE}?mode=ro", uri=True)
    try:
        rows = dict(con.execute("SELECT nct_id, linked_by FROM study_diseases WHERE disease_id = ?", (FXS,)))
        stored = {r[0] for r in con.execute("SELECT nct_id FROM studies")}
    finally:
        con.close()
    expected = set(AUDIT) - {PARTLY_ONLY}
    assert expected <= set(rows)
    assert expected <= stored
    # The seven the audit found missing were linked by the register's condition name.
    for nct in ("NCT06081348", "NCT05301361", "NCT07654114", "NCT06740162",
                "NCT05957549", "NCT06560242", "NCT06227780", "NCT03836300"):
        assert rows[nct] == "register_condition", nct
    assert PARTLY_ONLY not in rows


@pytest.mark.skipif(not (FIXTURES / "old_open_targets_links.json").exists(), reason="no fixture")
@pytestmark_real
def test_real_file_keeps_every_open_targets_link_the_old_file_had_for_the_five_pages():
    saved = json.loads((FIXTURES / "old_open_targets_links.json").read_text(encoding="utf-8"))
    con = sqlite3.connect(f"file:{REAL_FILE}?mode=ro", uri=True)
    try:
        for disease, old in saved["links"].items():
            now = {r[0] for r in con.execute(
                "SELECT nct_id FROM study_diseases WHERE disease_id = ? AND linked_by = 'open_targets'",
                (disease,))}
            missing = set(old) - now
            # A study the registry no longer calls interventional is dropped by the
            # builder as before; allow only those, and say how many.
            assert len(missing) <= saved["allowed_drop"].get(disease, 0), (disease, sorted(missing)[:5])
    finally:
        con.close()


@pytestmark_real
def test_real_file_has_the_column_and_only_the_two_kinds():
    con = sqlite3.connect(f"file:{REAL_FILE}?mode=ro", uri=True)
    try:
        kinds = {r[0] for r in con.execute("SELECT DISTINCT linked_by FROM study_diseases")}
    finally:
        con.close()
    assert kinds == {"open_targets", "register_condition"}


# --------------------------------------------------------- the whole build run

def test_main_adds_a_trial_open_targets_did_not_link_and_marks_how(tmp_path, monkeypatch):
    fx = ROOT / "fixtures" / "trials_t2"
    response = json.loads((fx / "ctgov_batch.response.json").read_text(encoding="utf-8"))
    rows = json.loads((fx / "ot_clinical_report_rows.json").read_text(encoding="utf-8"))
    ids = ["NCT00000105", "NCT00000821", "NCT00040625", "NCT00785291", "NCT04280705"]
    only_ot = [r for r in rows if (r["id"] or "").upper() != "NCT04280705"]
    # Open Targets links four of the five trials; the fifth, NCT04280705, is
    # in the register with the exact condition name "Fragile X Syndrome".
    monkeypatch.setattr(bt, "read_ot_parquet", lambda path: only_ot)
    monkeypatch.setattr(bt, "read_ot_disease_parquet", lambda path: DISEASES)
    cache = tmp_path / "cache"

    class Net:
        def __init__(self, answers):
            self.answers = list(answers)

        def __call__(self, url):
            return self.answers.pop(0)

    register_page = _page([("NCT04280705", "RECRUITING", ["fragile x syndrome"]),
                           ("NCT00000105", "COMPLETED", ["Something else"])])
    bt.fetch_register_conditions(cache, False, bt.Fetcher(
        get=Net([(200, json.dumps(register_page).encode())]), sleep=lambda s: None, gap=0))
    bt.fetch_all(ids, cache, offline=False, fetcher=bt.Fetcher(
        get=Net([(200, json.dumps({"apiVersion": "2.0.5", "dataTimestamp": "2026-12-01T10:00:00"}).encode()),
                 (200, json.dumps(response).encode())]), sleep=lambda s: None, gap=0))
    out = tmp_path / "t.sqlite"
    assert bt.main(["--ot-parquet", "x.parquet", "--ot-diseases", "d.parquet", "--cache", str(cache),
                    "--offline", "--run-date", "2026-12-01", "--out", str(out)]) == 0
    rows_out = _rows(out)
    assert (FXS, "NCT04280705", "register_condition") in rows_out
    # The four Open Targets trials keep exactly their Open Targets links.
    con = sqlite3.connect(str(out))
    stored = {r[0] for r in con.execute("SELECT nct_id FROM studies")}
    counts = json.loads(con.execute("SELECT counts FROM meta").fetchone()[0])
    con.close()
    ot_pairs = [pair for pair in bt.disease_links_from_reports(only_ot) if pair[1] in stored]
    assert ot_pairs
    assert [(d, n) for d, n, how in rows_out if how == "open_targets"] == ot_pairs
    assert "NCT04280705" in stored
    assert counts["register_condition_trials_not_linked_by_ot"] == 1
    assert counts["register_condition_links_new"] == 1
    assert counts["register_conditions_read"] is True
