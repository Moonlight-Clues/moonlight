"""Ticket P4: pages.sqlite, every disease page's server facts.

No network. Two copies are used:
  - the small Cushing copy P3's tests build (fixtures/ot_copy_p2), for the
    shape of the file, the levels, and what is never stored;
  - tests/fixtures/pages_p4/proof_cut_26_09.sqlite.xz, everything 18 diseases'
    pages read from the published 26.09 copy (sha256 866512b0...), cut by
    scripts/build_pages.py cut. With tests/fixtures/pages_p4/live_answers.json.gz
    (the disease record, family and medicine-by-id answers live Open Targets
    gave on 3 Dec 2026) it is the proof: each row equals what /api/clues gives
    from the copy, for the Approved and In trials tabs.
"""

import gzip
import importlib.util
import json
import lzma
import pathlib
import re
import sqlite3

import pytest

from moonlight import api, disease_search, fetch, ot_copy

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures" / "pages_p4"
CUT = FIX / "proof_cut_26_09.sqlite.xz"
LIVE = FIX / "live_answers.json.gz"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


P4 = _load("build_pages")


def _p3_small_copy(path):
    spec = importlib.util.spec_from_file_location("p3t", ROOT / "tests" / "test_ot_copy_p3.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build_small_copy(path)


CUSHING = "MONDO_0018912"
PAH = "MONDO_0015924"
HPAH = "MONDO_0017148"
C3G = "MONDO_0018013"
RA = "MONDO_0008383"
FRAGILE_X = "MONDO_0010383"
TICKET_DISEASES = P4.PROOF_DISEASES[:14]  # the 11 fixture diseases, C3G, heritable PAH, fragile X (RA is in the 11)


@pytest.fixture
def restored(monkeypatch):
    """The build closes fetch's door to live and starts the app; put it all back."""
    monkeypatch.setattr(fetch, "_post_json", fetch._post_json)
    monkeypatch.setattr(fetch, "_send", fetch._send)
    monkeypatch.setenv(ot_copy.FILE_ENV, str(ROOT / "tests" / "fixtures" / "no_ot_copy_here.sqlite"))
    yield
    P4.stop_app()
    ot_copy.forget()
    api.forget_answers()


@pytest.fixture(scope="module")
def small_copy(tmp_path_factory):
    """P3's small Cushing copy. It holds no row for Cushing's parents and
    children (the real copy holds every disease), so each gets a plain row
    with a test name here; their medicine lists stay empty."""
    path = _p3_small_copy(tmp_path_factory.mktemp("p4") / "moonlight_ot.sqlite")
    lite = sqlite3.connect(path)
    named = {i for (i,) in lite.execute("select id from disease")}
    parents, children = lite.execute("select parents, children from disease where id = ?", (CUSHING,)).fetchone()
    for n, entry in enumerate(json.loads(parents) + json.loads(children), 1):
        if entry not in named:
            lite.execute("insert into disease values (?, ?, '', '[]', '[]', '[]', '[]', '[]', '[]', '[]')",
                         (entry, f"test neighbour {n}"))
    lite.commit()
    lite.close()
    return path


@pytest.fixture(scope="module")
def proof_cut(tmp_path_factory):
    path = tmp_path_factory.mktemp("p4cut") / "proof_cut.sqlite"
    path.write_bytes(lzma.decompress(CUT.read_bytes()))
    return path


ADDRESSES = {"slugs": {CUSHING: "cushing-syndrome"},
             "measurements": ["EFO_0004352"]}


def _build_small(small_copy, tmp_path, wanted=None):
    out = tmp_path / "pages.sqlite"
    wanted = wanted or [(CUSHING, "cushing-syndrome")]
    P4.build(small_copy, out, wanted, workers=1, log=lambda line: None)
    return out


def _rows(out):
    lite = sqlite3.connect(out)
    lite.row_factory = sqlite3.Row
    rows = {r["id"]: dict(r) for r in lite.execute("select * from page")}
    record = dict(lite.execute("select key, value from build").fetchall())
    lite.close()
    return rows, record


# ------------------------------------------------------------- the shape

def test_one_row_per_disease_with_an_address_plus_the_skip_list_and_none_for_measurements():
    addresses = json.loads(P4.ADDRESSES.read_text())
    wanted = P4.pages_wanted(addresses)
    ids = [i for i, _ in wanted]
    assert len(ids) == len(addresses["slugs"]) + 3 == 20905  # OT2: 26.12 (26.09: 20562)
    assert not set(ids) & set(addresses["measurements"])  # Q4 A: a measurement has no row
    assert {i: s for i, s in wanted if s is None} == dict.fromkeys(P4.SKIPPED)
    assert ids == sorted(ids)


def test_a_measurement_with_a_slug_stops_the_build():
    with pytest.raises(P4.BuildError):
        P4.pages_wanted({"slugs": {"EFO_0004352": "mortality"}, "measurements": ["EFO_0004352"]})


def test_the_file_holds_the_release_slug_level_counts_and_corrections(small_copy, tmp_path, restored):
    rows, record = _rows(_build_small(small_copy, tmp_path))
    row = rows[CUSHING]
    assert row["slug"] == "cushing-syndrome"
    assert row["release"] == record["release"] == "26.09"
    assert row["level"] == "listed"
    assert row["corrections"] == 0
    assert set(record) >= {"release", "copy_built", "copy_sha256", "trials_checked", "trials_sha256",
                           "hand_lists_sha256", "built", "rows", "listed", "unlisted"}
    assert record["trials_checked"] == "2026-11-30"  # the frozen tests trials file
    assert record["rows"] == "1" and record["listed"] == "1"
    facts = json.loads(row["facts"])
    assert facts["disease"]["id"] == CUSHING
    assert row["approved_rows"] == len(facts["approved"])
    assert row["approved_rows"] == row["approved_main"] + row["approved_red_main"] + row["approved_no_regulator"]
    proteins = json.loads(row["proteins"])
    assert len(proteins) == 25 and set(proteins[0]) == {"id", "symbol", "name", "evidence"}
    assert row["proteins_total"] == 4321


def test_the_correction_count_is_the_diseases_rows_in_corrections_json():
    counted = P4._corrections_by_disease()
    rows = json.loads((ROOT / "moonlight" / "corrections.json").read_text())
    # Ticket CORR3: the count also takes source_overrides.json and the card notes that name a disease
    # (a note for "*" is counted per page by _corrections_here). The PAH page: 1 correction + 1 source link.
    overrides = json.loads((ROOT / "moonlight" / "source_overrides.json").read_text())
    notes = [r for r in json.loads((ROOT / "moonlight" / "card_notes.json").read_text()) if r["disease_id"] != "*"]
    lines = json.loads((ROOT / "moonlight" / "label_lines.json").read_text())  # ticket SAFE8: the 38 label lines
    every = rows + overrides + notes + lines
    assert counted[PAH] == sum(1 for r in every if r["disease_id"] == PAH) == 2
    assert sum(counted.values()) == len(every)


# --------------------------------------------- never stored (Q1 A), no today

def test_no_new_clue_no_clue_count_and_no_points_are_stored(proof_cut, tmp_path, restored):
    # PAH from the real 26.09 cut: its answer holds about 50 New clues.
    out = tmp_path / "pages.sqlite"
    P4.build(proof_cut, out, [(PAH, "pulmonary-arterial-hypertension")], workers=1, log=lambda line: None)
    P4.start_app(proof_cut)  # the same app, the same copy: the answer the page gets
    answer = api.clues(PAH)
    P4.stop_app()
    clue_names = {c["medicine"] for c in answer["new_clues"]} | {
        form for c in answer["new_clues"] for form in c["forms"]}
    assert len(answer["new_clues"]) >= 40  # about 50 on the live page; the conftest empties some hand lists
    lite = sqlite3.connect(out)
    columns = [r[1] for r in lite.execute("pragma table_info(page)")]
    # Ticket D2-I (MAIN 7): the clue number the page's tab shows is stored, as clues_main. Ticket MCP2 adds the
    # folded box's number, clues_opposite. Nothing else.
    assert not [c for c in columns if ("clue" in c and c not in ("clues_main", "clues_opposite"))
                or "point" in c or "score" in c]
    text = " ".join(str(v) for row in lite.execute("select * from page") for v in row)
    text += " ".join(v for _, v in lite.execute("select key, value from build"))
    lite.close()
    for name in clue_names:
        assert json.dumps(name, ensure_ascii=False) not in text, name  # no fact names a New clue
    assert str(len(answer["new_clues"])) not in re.findall(r"\d+", json.dumps(
        {k: v for k, v in _rows(out)[0][PAH].items() if k.endswith("_tab") or k.startswith("approved_")}))
    for word in ("new_clues", "opposite_way_box", "wrong_way_line", "rule_text", "recruiting",
                 '"points"', '"score"', "Ordered by how strongly"):
        assert word not in text, word


def test_facts_of_keeps_only_the_two_tabs_and_takes_points_off():
    answer = {"disease": {"id": "X", "name": "x"}, "about_disease": {}, "rule_text": "r",
              "approved": [{"id": "A", "proteins": [{"symbol": "P", "points": 85, "direction": "down"}]}],
              "being_studied": [{"id": "B", "proteins": [{"symbol": "Q", "points": 40, "direction": "up"}]}],
              "new_clues": [{"id": "C"}], "opposite_way_box": ["C"], "wrong_way_line": "w",
              "left_out": {}, "recruiting": {"checked": "2026-12-02"}}
    facts = P4.facts_of(answer)
    assert set(facts) == {"disease", "about_disease", "approved", "being_studied", "left_out"}
    assert facts["approved"][0]["proteins"] == [{"symbol": "P", "direction": "down"}]
    assert facts["being_studied"][0]["proteins"] == [{"symbol": "Q", "direction": "up"}]
    assert answer["approved"][0]["proteins"][0]["points"] == 85  # the answer itself is untouched


def test_an_unsorted_new_key_in_the_answer_stops_the_build():
    with pytest.raises(P4.BuildError):
        P4.facts_of({"disease": {}, "something_new": 1})


def test_nothing_depends_on_todays_date(small_copy, tmp_path, monkeypatch, restored):
    import datetime
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    first, _ = _rows(_build_small(small_copy, tmp_path / "a"))
    monkeypatch.setattr(api, "_today", lambda: datetime.date(2027, 6, 1))  # past the 14-day limit
    second, _ = _rows(_build_small(small_copy, tmp_path / "b"))
    assert first == second


# ------------------------------------------------------- no live call

def test_the_build_never_asks_live_open_targets(small_copy, tmp_path, restored):
    out = _build_small(small_copy, tmp_path)  # fetch._send refuses every real call during the build
    assert _rows(out)[0][CUSHING]["level"] == "listed"
    with pytest.raises(P4.LiveCall):
        P4.answer_from_copy({"query": fetch.SEARCH_QUERY, "variables": {"text": "x", "size": 1}},
                            ot_copy.Copy(small_copy))
    with pytest.raises(P4.LiveCall):
        P4.refuse_http({})


def test_a_failed_page_writes_nothing(small_copy, tmp_path, restored):
    out = tmp_path / "pages.sqlite"
    with pytest.raises(P4.BuildError):
        P4.build(small_copy, out, [(CUSHING, "cushing-syndrome"), ("MONDO_9999999", "not-there")],
                 workers=1, log=lambda line: None)
    assert not out.exists()


def test_the_copy_answers_the_disease_record_and_family_in_the_live_shape(small_copy):
    copy = ot_copy.Copy(small_copy)
    record = P4.answer_from_copy({"query": fetch.DISEASE_QUERY, "variables": {"diseaseId": CUSHING}}, copy)
    assert record["data"]["disease"]["name"] == "Cushing syndrome"
    assert set(record["data"]["disease"]) == {"id", "name", "description", "synonyms"}
    family = P4.answer_from_copy({"query": fetch.FAMILY_QUERY, "variables": {"diseaseId": CUSHING}}, copy)
    assert set(family["data"]["disease"]) == {"id", "name", "parents", "children"}
    gone = P4.answer_from_copy({"query": fetch.DISEASE_QUERY, "variables": {"diseaseId": "MONDO_9999999"}}, copy)
    assert gone == {"data": {"disease": None}}


# ------------------------------------------------------------ counts, levels

def _card(i):
    return {"id": i, "medicine": i}


def test_the_counts_follow_the_page_pah_is_11_not_12_or_13():
    # PAH on 3 Dec: 13 rows on "approved", 1 red, 1 no regulator, 1 wider group.
    approved = [_card(f"A{i}") for i in range(13)]
    facts = {"approved": approved, "wrong_approvals_box": ["A0"], "no_regulator_box": ["A1"],
             "wider_group": [_card("W0")], "being_studied": [_card("S")] * 4,
             "more_in_trials": [_card("M")] * 48, "new_in_trials": [_card("N")] * 27}
    counts = P4.counts_of(facts)
    assert counts == {"approved_rows": 13, "approved_main": 11, "approved_red_main": 1,
                      "approved_narrower": 0, "approved_wider": 1, "approved_red": 1,
                      "approved_no_regulator": 1, "trials_tab": 79}
    # MAIN 7: the API's 13 = main 11 + red 1 + no regulator 1. (CL6: no "approved_tab" number any more;
    # the page counts the main list only, so the build proof does too.)
    assert counts["approved_rows"] == (counts["approved_main"] + counts["approved_red_main"]
                                       + counts["approved_no_regulator"])
    assert "approved_tab" not in counts


def test_a_red_card_from_a_box_is_counted_once_in_the_red_box():
    facts = {"approved": [], "narrower": [_card("N0"), _card("N1")], "wider_group": [_card("W0")],
             "wrong_approvals_box": ["N1", "X-no-card"]}
    counts = P4.counts_of(facts)
    assert (counts["approved_narrower"], counts["approved_wider"], counts["approved_red"]) == (1, 1, 1)


def test_the_trials_number_counts_the_clinicaltrials_gov_only_box():
    facts = {"approved": [], "ctgov_only": {"cards": [{"name": "a"}, {"name": "b"}]}}
    assert P4.counts_of(facts)["trials_tab"] == 2


@pytest.mark.parametrize("main, trials, level", [(1, 0, "listed"), (0, 1, "listed"), (0, 0, "unlisted")])
def test_the_level_is_listed_only_with_an_own_approval_or_trial(main, trials, level):
    counts = {"approved_main": main, "trials_tab": trials}
    assert P4.level_of("MONDO_0000001", counts) == level


def test_the_three_skipped_ids_stay_unlisted_whatever_they_hold():
    for disease_id in P4.SKIPPED:
        assert P4.level_of(disease_id, {"approved_main": 3, "trials_tab": 3}) == "unlisted"


def test_only_folded_box_approvals_do_not_list_a_page():
    counts = P4.counts_of({"approved": [], "wider_group": [_card("W")] * 4})
    assert P4.level_of("MONDO_0017829", counts) == "unlisted"


# ------------------------------------------- the proof (ticket item 7)

@pytest.fixture(scope="module")
def proof_result(proof_cut):
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(fetch, "_post_json", fetch._post_json)
        mp.setattr(fetch, "_send", fetch._send)
        mp.setenv(ot_copy.FILE_ENV, str(proof_cut))
        # Every hand list as the site reads it: the conftest empties some by
        # default; the first proof test carries their markers, and the years are switched on here.
        import conftest
        mp.setattr(conftest, "_years_on", True)
        # Ticket OT2: the 26.09 cut reads the 26.09 disease-search file (moonlight's is 26.12's now).
        mp.setattr(disease_search, "SEARCH_PATH", ROOT / "tests" / "fixtures" / "disease_search_26_09.sqlite")
        try:
            yield P4.proof(proof_cut, P4.saved_live(LIVE))
        finally:
            P4.stop_app()
            ot_copy.forget()
            api.forget_answers()


@pytest.mark.parametrize("disease_id", TICKET_DISEASES)
@pytest.mark.salt_parents
@pytest.mark.wider_labels
@pytest.mark.pmda_summaries
@pytest.mark.approval_years
def test_each_row_equals_api_clues_from_the_copy(proof_result, disease_id):
    found = proof_result[disease_id]
    assert found["same"], found["differ"]
    assert found["counts_same"]


def test_the_pinned_numbers_of_the_ticket_diseases(proof_result):
    # Read from the live page and D-1 (3 Dec): PAH 11 main / 79 in
    # trials; RA 48 / 308 (51 / 310 before FOLD1); C3G 2 / 7; heritable PAH 0 main, 13 wider (14 before D2-E), 1 in trials.
    pah, ra, c3g, hpah = (proof_result[i] for i in (PAH, RA, C3G, HPAH))
    assert (pah["approved_rows"], pah["approved_main"], pah["approved_red_main"], pah["approved_no_regulator"],
            pah["approved_narrower"], pah["approved_wider"], pah["trials_tab"]) == \
        (13, 11, 1, 1, 0, 1, 79)
    # FOLD1 (MAIN 8): 51 -> 48 and 310 -> 308, salt and ester cards folded into their parents' cards
    assert (ra["approved_main"], ra["trials_tab"]) == (48, 308)
    assert (c3g["approved_main"], c3g["trials_tab"]) == (2, 7)
    assert (hpah["approved_main"], hpah["approved_wider"], hpah["trials_tab"]) == (0, 13, 1)
    assert all(proof_result[i]["level"] == "listed" for i in TICKET_DISEASES)
    assert proof_result[FRAGILE_X]["approved_main"] == 0 and proof_result[FRAGILE_X]["trials_tab"] >= 1


def test_the_one_known_difference_is_a_medicine_the_copy_does_not_hold(proof_result):
    # Cystic fibrosis: T7 asked live for XO-176 (CHEMBL6068547) by id; the copy has
    # no record of it, so the row had one card fewer in "new in trials" and the
    # count line said 478, not 479. Ticket G17 (P3's rule, Kashish's decision A:
    # one page never mixes copy and live): a copy page now reads that medicine
    # from the copy too, so there is no difference left. Both say 478.
    cf = proof_result["MONDO_0009061"]
    assert cf["differ"] == []
    assert cf["trials_tab"] == 478
    for disease_id in ("MONDO_0007254", "MONDO_0018646", "MONDO_0100339"):
        assert proof_result[disease_id]["same"], disease_id


def test_the_saved_live_answers_are_only_the_three_questions_the_copy_does_not_answer():
    saved = json.loads(gzip.decompress(LIVE.read_bytes()))
    asked = {json.loads(key)["query"].strip().split("(")[0] for key in saved}
    assert asked == {"query DiseaseRecord", "query DiseaseFamily", "query Drugs"}
