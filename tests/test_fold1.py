"""Ticket FOLD1. Salts and esters fold fully (Kashish, 3 Dec: salts and esters
are the same medicine; every entry gives its source).

1. Folding follows parents to the top: Open Targets' own parent first, then
   moonlight/salt_parents.json, repeated until there is no parent. A loop in
   the list stops; it never hangs.
2. salt_parents.json gains SF1's 67 "fold" pairs (dexamethasone phosphoric
   acid, CHEMBL1201302, under dexamethasone among them), each with its ChEMBL
   link as source, except Ulipristal Acetate (MAIN 8: held back for Kashish's
   sheet; folding it would hide ulipristal on 32 pages through its withdrawn
   flag). SF1's 22 "don't fold" and 29 "unsure" get no entry; they and the
   held-back row are listed in docs/SF1_not_folded.md with the reasons.
4. MAIN 8. A medicine's own list for a disease is the union of all its folded
   forms' rows: the highest stage on any form counts, and every form's trial
   and approval records go with it. A parent the hand list names but the
   disease's list holds no row for is read by id, so its own stage is known.
   Guard: no card that exists before folding vanishes after it.
3. names.json: "Human Coagulation Factor VIII" (not "Viii").

Saved or made-up answers only, no network.
"""

import csv
import importlib.util
import json
import pathlib
import sqlite3
from unittest.mock import patch

import pytest

from deut2_back import DEUT2_SALTS  # ticket DEUT2: its one later salt row

from moonlight import engine, explain, fetch, match, ot_copy
from moonlight.filter import BEING_STUDIED, NEW_CLUE, sort_paths
from moonlight.records import Disease, Medicine, MedicineForm, Path, Target

ROOT = pathlib.Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.salt_parents  # the real list, where a test reads it

SF1 = ROOT / "tests" / "fixtures" / "fold1" / "sf1_verdicts.tsv"
LIST_FILE = ROOT / "moonlight" / "salt_parents.json"
NOT_FOLDED = ROOT / "docs" / "SF1_not_folded.md"

DEXAMETHASONE = "CHEMBL384467"
DEXA_PHOSPHORIC_ACID = "CHEMBL1201302"  # an ester of dexamethasone (no OT parent)
DEXA_SODIUM_PHOSPHATE = "CHEMBL2021430"  # Open Targets' own child of the ester
ULIPRISTAL_ACETATE = "CHEMBL260538"  # MAIN 8: not folded, on Kashish's sheet
HELD_BACK = {ULIPRISTAL_ACETATE}


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sf1_rows():
    """SF1's 118 rows: name, id, parent name, parent id, verdict, reason."""
    with SF1.open(encoding="utf-8") as handle:
        return [dict(zip(("name", "id", "parent_name", "parent", "verdict", "reason"), row))
                for row in csv.reader(handle, delimiter="\t")]


def real_list():
    return json.loads(LIST_FILE.read_text(encoding="utf-8"))


def hand(rows):
    """A made-up salt list: {salt: (parent, parent_name)}."""
    return {salt: {"parent": parent, "parent_name": name, "source": "https://example.org",
                   "date": "2026-12-04"} for salt, (parent, name) in rows.items()}


# ---- 1. folding follows parents to the top ----

def test_open_targets_parent_then_the_list_reaches_the_top():
    """Dexamethasone sodium phosphate: Open Targets says its parent is the
    phosphoric-acid ester; the list says the ester's parent is dexamethasone."""
    drug = {"id": DEXA_SODIUM_PHOSPHATE, "name": "DEXAMETHASONE SODIUM PHOSPHATE",
            "parentMolecule": {"id": DEXA_PHOSPHORIC_ACID, "name": "DEXAMETHASONE PHOSPHORIC ACID",
                               "drugWarnings": []}}
    salts = hand({DEXA_PHOSPHORIC_ACID: (DEXAMETHASONE, "Dexamethasone")})
    with patch.object(fetch, "_salt_parents", return_value=salts):
        assert fetch._parent_of(drug) == {"id": DEXAMETHASONE, "name": "Dexamethasone"}
    with patch.object(fetch, "_salt_parents", return_value={}):  # no row: one level, as before
        assert fetch._parent_of(drug) is drug["parentMolecule"]


def test_the_list_is_followed_more_than_one_step():
    salts = hand({"CHEMBL1": ("CHEMBL2", "Two"), "CHEMBL2": ("CHEMBL3", "Three")})
    with patch.object(fetch, "_salt_parents", return_value=salts):
        assert fetch._parent_of({"id": "CHEMBL1", "parentMolecule": None}) == {"id": "CHEMBL3", "name": "Three"}
        assert fetch._parent_of({"id": "CHEMBL2", "parentMolecule": None}) == {"id": "CHEMBL3", "name": "Three"}
        assert fetch._parent_of({"id": "CHEMBL3", "parentMolecule": None}) is None


def test_a_loop_in_the_list_stops_and_never_hangs():
    salts = hand({"CHEMBL1": ("CHEMBL2", "Two"), "CHEMBL2": ("CHEMBL1", "One"),
                  "CHEMBL5": ("CHEMBL5", "Itself")})
    with patch.object(fetch, "_salt_parents", return_value=salts):
        assert fetch._parent_of({"id": "CHEMBL1", "parentMolecule": None}) == {"id": "CHEMBL2", "name": "Two"}
        assert fetch._parent_of({"id": "CHEMBL2", "parentMolecule": None}) == {"id": "CHEMBL1", "name": "One"}
        assert fetch._parent_of({"id": "CHEMBL5", "parentMolecule": None}) is None


def test_the_hand_chain_top_follows_only_the_list():
    salts = hand({"CHEMBL1": ("CHEMBL2", "Two"), "CHEMBL2": ("CHEMBL3", "Three")})
    with patch.object(fetch, "_salt_parents", return_value=salts):
        assert fetch._hand_top("CHEMBL1") == "CHEMBL3"
        assert fetch._hand_top("CHEMBL3") is None


def _row(drug_id, name, parent=None, stage="APPROVAL", url=None):
    return {"maxClinicalStage": stage,
            "drug": {"id": drug_id, "name": name, "maximumClinicalStage": "APPROVAL",
                     "drugWarnings": [], "childMolecules": [],
                     "parentMolecule": ({"id": parent[0], "name": parent[1], "drugWarnings": []}
                                        if parent else None)},
            "clinicalReports": [{"url": url or f"https://example.org/{drug_id}",
                                 "clinicalStage": stage, "source": "FDA"}]}


def test_a_disease_list_folds_the_esters_child_into_dexamethasone_and_names_it_by_the_list():
    rows = [_row(DEXA_SODIUM_PHOSPHATE, "DEXAMETHASONE SODIUM PHOSPHATE",
                 parent=(DEXA_PHOSPHORIC_ACID, "DEXAMETHASONE PHOSPHORIC ACID")),
            _row(DEXAMETHASONE, "DEXAMETHASONE")]
    answer = {"data": {"disease": {"drugAndClinicalCandidates": {"count": 2, "rows": rows}}}}
    salts = hand({DEXA_PHOSPHORIC_ACID: (DEXAMETHASONE, "Dexamethasone")})
    with patch.object(fetch, "_post_json", return_value=answer), \
            patch.object(fetch, "_salt_parents", return_value=salts):
        families = fetch._list_families(Disease("MONDO_1", "d"))
        listed = fetch.fetch_approved(Disease("MONDO_1", "d"))
    assert list(families) == [DEXAMETHASONE]
    family = families[DEXAMETHASONE]
    assert [form[0] for form in family["forms"]] == [DEXAMETHASONE, DEXA_SODIUM_PHOSPHATE]
    assert family["hand_parent"] == (DEXAMETHASONE, "Dexamethasone")  # reached through the list
    assert [entry.id for entry in listed] == [DEXAMETHASONE]


def test_without_its_own_row_the_top_is_still_listed_first_by_the_lists_name():
    rows = [_row(DEXA_SODIUM_PHOSPHATE, "DEXAMETHASONE SODIUM PHOSPHATE",
                 parent=(DEXA_PHOSPHORIC_ACID, "DEXAMETHASONE PHOSPHORIC ACID"))]
    answer = {"data": {"disease": {"drugAndClinicalCandidates": {"count": 1, "rows": rows}}}}
    salts = hand({DEXA_PHOSPHORIC_ACID: (DEXAMETHASONE, "Dexamethasone")})
    with patch.object(fetch, "_post_json", return_value=answer), \
            patch.object(fetch, "_salt_parents", return_value=salts):
        listed = fetch.fetch_approved(Disease("MONDO_1", "d"))
    assert [(entry.id, entry.name) for entry in listed] == [(DEXAMETHASONE, "Dexamethasone")]
    assert listed[0].forms[0] == (DEXAMETHASONE, "Dexamethasone")


def test_a_trial_name_on_the_hand_list_reaches_the_top():
    salts = hand({"CHEMBL1": ("CHEMBL2", "Two"), "CHEMBL2": ("CHEMBL3", "Three")})
    with patch.object(fetch, "_salt_parents", return_value=salts):
        assert match._ids_for_key("one", {}, {}, {"one": "CHEMBL1"}) == {"CHEMBL3"}


def test_the_medicine_rows_fold_to_the_top_too(tmp_path):
    P4, MP2 = _load("build_pages"), _load("build_medicines")
    path = tmp_path / "c.sqlite"
    lite = sqlite3.connect(path)
    lite.executescript(P4.ot_copy_schema()["tables"])
    lite.execute("insert into meta values ('release', '26.09')")
    lite.executemany("insert into drug values (?,?,?,?,?)", [
        (DEXAMETHASONE, "DEXAMETHASONE", "APPROVAL", None, "[]"),
        (DEXA_PHOSPHORIC_ACID, "DEXAMETHASONE PHOSPHORIC ACID", "APPROVAL", None,
         json.dumps([DEXA_SODIUM_PHOSPHATE])),
        (DEXA_SODIUM_PHOSPHATE, "DEXAMETHASONE SODIUM PHOSPHATE", "APPROVAL", DEXA_PHOSPHORIC_ACID, "[]"),
        ("CHEMBL7", "LOOP A", "APPROVAL", None, "[]"),
        ("CHEMBL8", "LOOP B", "APPROVAL", None, "[]"),
    ])
    lite.commit()
    lite.close()
    salts = hand({DEXA_PHOSPHORIC_ACID: (DEXAMETHASONE, "Dexamethasone"),
                  "CHEMBL7": ("CHEMBL8", "Loop B"), "CHEMBL8": ("CHEMBL7", "Loop A")})
    with patch.object(fetch, "_salt_parents", return_value=salts):
        families = MP2.families_from_copy(ot_copy.Copy(path))
    assert DEXA_PHOSPHORIC_ACID not in families and DEXA_SODIUM_PHOSPHATE not in families
    assert families[DEXAMETHASONE]["form_ids"] == [DEXAMETHASONE, DEXA_PHOSPHORIC_ACID, DEXA_SODIUM_PHOSPHATE]
    # a loop stops: each of the two keeps exactly one family between them, nothing hangs
    assert sum(1 for key in families if key in ("CHEMBL7", "CHEMBL8")) >= 1


def test_the_engine_counts_a_two_step_hand_merge_as_merged_by_hand():
    salts = hand({"CHEMBL1": ("CHEMBL2", "Two"), "CHEMBL2": ("CHEMBL3", "Three")})
    with patch.object(fetch, "_salt_parents", return_value=salts):
        assert engine._joined_by_hand("CHEMBL3", [("CHEMBL1", "One")])
        assert not engine._joined_by_hand("CHEMBL3", [("CHEMBL3", "Three")])


# ---- 2. the list ----

def test_sf1_is_the_118_rows_67_22_29():
    rows = sf1_rows()
    assert len(rows) == 118
    counts = {}
    for row in rows:
        counts[row["verdict"]] = counts.get(row["verdict"], 0) + 1
    assert counts == {"fold": 67, "don't fold": 22, "unsure": 29}


def test_every_fold_pair_is_on_the_list_with_its_chembl_link():
    held = real_list()
    for row in sf1_rows():
        if row["verdict"] != "fold" or row["id"] in HELD_BACK:
            continue
        entry = held[row["id"]]
        assert entry["parent"] == row["parent"], row["name"]
        assert entry["parent_name"] == row["parent_name"], row["name"]
        assert entry["source"] == f"https://www.ebi.ac.uk/chembl/explore/compound/{row['id']}", row["name"]
        assert entry["date"] == "2026-12-04", row["name"]


def test_dexamethasone_phosphoric_acid_is_under_dexamethasone():
    entry = real_list()[DEXA_PHOSPHORIC_ACID]
    assert (entry["parent"], entry["parent_name"]) == (DEXAMETHASONE, "Dexamethasone")


def test_no_dont_fold_or_unsure_row_has_an_entry_and_ulipristal_acetate_is_held_back():
    held = real_list()
    for row in sf1_rows():
        if row["verdict"] != "fold":
            assert row["id"] not in held, row["name"]
    assert ULIPRISTAL_ACETATE not in held


def test_the_new_rows_take_the_next_ids_in_sf1_order_dexamethasone_first():
    # Ticket DEUT2 (13 Dec) appended one later row (C-432): set aside here.
    held = {salt: row for salt, row in real_list().items() if salt not in DEUT2_SALTS}
    fold = [row["id"] for row in sf1_rows() if row["verdict"] == "fold" and row["id"] not in HELD_BACK]
    order = [DEXA_PHOSPHORIC_ACID] + [salt for salt in fold if salt != DEXA_PHOSPHORIC_ACID]
    assert len(order) == 66
    assert list(held)[-66:] == order
    assert [held[salt]["id"] for salt in order] == [f"C-{n}" for n in range(312, 312 + 66)]


def test_the_real_list_reads_and_every_new_salt_and_parent_has_a_name():
    fetch._SALT_PARENTS = None
    try:
        assert len(fetch._salt_parents()) == 76 + len(DEUT2_SALTS)  # ticket DEUT2: one later row
    finally:
        fetch._SALT_PARENTS = None
    names = json.loads((ROOT / "moonlight" / "names.json").read_text(encoding="utf-8"))
    for row in sf1_rows():
        if row["verdict"] == "fold" and row["id"] not in HELD_BACK:
            assert row["id"] in names and row["parent"] in names, row["name"]


def test_the_not_folded_list_names_all_51_with_sf1s_reasons_and_the_held_back_row():
    text = NOT_FOLDED.read_text(encoding="utf-8")
    held_back = next(line for line in text.splitlines() if f"| {ULIPRISTAL_ACETATE} |" in line)
    assert "held back" in held_back and "MAIN 8" in held_back and "Kashish" in held_back
    for row in sf1_rows():
        if row["verdict"] == "fold":
            if row["id"] not in HELD_BACK:
                assert f"| {row['id']} |" not in text, row["name"]
            continue
        line = next(line for line in text.splitlines() if f"| {row['id']} |" in line)
        assert row["name"] in line and row["verdict"] in line, row["name"]
        assert row["reason"].split(". ")[0] in line, row["name"]


# ---- 3. names.json ----

def test_human_coagulation_factor_viii_is_spelt_with_roman_numerals():
    names = json.loads((ROOT / "moonlight" / "names.json").read_text(encoding="utf-8"))
    assert names["CHEMBL2108175"] == "Human Coagulation Factor VIII"
    assert explain._display(names["CHEMBL2108175"]) == "Human Coagulation Factor VIII"


# ---- 4. MAIN 8: the union of every form's rows on the disease's own list ----

TARGET = Target("ENSG1", "P1", "protein one", 0.5)
DISEASE = Disease("MONDO_1", "d")


def _path(*forms):
    return Path(medicine=Medicine(name="Enoxaparin", forms=forms), target=TARGET, disease=DISEASE,
                action_types=("INHIBITOR",), score=0.5, sources=())


def test_a_trial_on_the_parents_list_row_moves_the_salts_protein_path_into_in_trials():
    """Enoxaparin on DIC: the trial is on enoxaparin's row of the list, the
    protein link only on enoxaparin sodium. Joined, it is in trials: never a New clue."""
    sodium = MedicineForm("CHEMBL1201476", "ENOXAPARIN SODIUM", "APPROVAL", None, "CHEMBL1201685", False)
    tray = sort_paths([_path(sodium)])
    assert tray[NEW_CLUE] and not tray[BEING_STUDIED]
    on_list = [fetch.OnList(
        medicine=Medicine(name="Enoxaparin", forms=(
            MedicineForm("CHEMBL1201685", "ENOXAPARIN", "APPROVAL", "PHASE_2", None, False),)),
        reports=(("https://example.org/trial", "PHASE_2"),), all_seen=True)]
    joined = engine.join_list_records(tray, on_list)
    assert not joined[NEW_CLUE]
    [path] = joined[BEING_STUDIED]
    assert [form.id for form in path.medicine.forms] == ["CHEMBL1201476", "CHEMBL1201685"]
    assert path.medicine.disease_stage == "PHASE_2"


def test_a_path_whose_family_is_not_on_the_list_is_left_as_it_was():
    sodium = MedicineForm("CHEMBL1201476", "ENOXAPARIN SODIUM", "APPROVAL", None, "CHEMBL1201685", False)
    tray = sort_paths([_path(sodium)])
    other = [fetch.OnList(medicine=Medicine(name="X", forms=(
        MedicineForm("CHEMBL9", "X", "APPROVAL", "PHASE_2", None, False),)), reports=())]
    assert engine.join_list_records(tray, other) == tray


def _list_answer(rows):
    return {"data": {"disease": {"drugAndClinicalCandidates": {"count": len(rows), "rows": rows}}}}


class _FakeCopy:
    """Stands in for ot_copy.current(): the list answer and drugs by id."""

    def __init__(self, rows, drugs):
        self._rows, self._drugs = rows, drugs

    def disease_drugs(self, disease_id):
        return _list_answer(self._rows)["data"]

    def drug(self, drug_id):
        return self._drugs.get(drug_id)


NANDROLONE = {"id": "CHEMBL757", "name": "NANDROLONE", "maximumClinicalStage": "APPROVAL",
              "drugWarnings": [], "parentMolecule": None, "childMolecules": []}


def _nandrolone_decanoate_rows():
    rows = [_row("CHEMBL1200946", "NANDROLONE DECANOATE", stage="PHASE_3")]
    rows[0]["drug"]["maximumClinicalStage"] = "PHASE_3"
    return rows


def test_on_a_copy_page_a_hand_parent_with_no_row_is_read_by_id_so_the_family_is_seen_whole():
    """Nandrolone Decanoate (phase 3, no OT parent) on sarcopenia's list; nandrolone has no row.
    Its own record is read from the copy by id: the family is approved for something and in
    trials here. The copy is read, nothing is asked of Open Targets."""
    salts = hand({"CHEMBL1200946": ("CHEMBL757", "Nandrolone")})
    fake = _FakeCopy(_nandrolone_decanoate_rows(), {"CHEMBL757": NANDROLONE})
    token = fetch._page_source.set(fetch.COPY)
    try:
        with patch.object(fetch.ot_copy, "current", return_value=fake), \
                patch.object(fetch, "_post_json", side_effect=AssertionError("asked live")), \
                patch.object(fetch, "_salt_parents", return_value=salts):
            [entry] = fetch.fetch_listed_medicines(DISEASE)
    finally:
        fetch._page_source.reset(token)
    assert [form.id for form in entry.medicine.forms] == ["CHEMBL757", "CHEMBL1200946"]
    assert entry.medicine.forms[0].disease_stage is None  # no row of its own for this disease
    assert entry.all_seen is True
    assert entry.medicine.best_stage == "APPROVAL" and entry.medicine.disease_stage == "PHASE_3"


def test_on_a_live_page_nothing_new_is_asked_and_the_family_is_as_before():
    """A live page (a disease the copy does not hold) asks no new question:
    the parent stays unread and the family is not told whole, as before FOLD1."""
    rows = _nandrolone_decanoate_rows()
    salts = hand({"CHEMBL1200946": ("CHEMBL757", "Nandrolone")})
    asked = []

    def answer(body):
        asked.append(body["variables"])
        return _list_answer(rows)

    with patch.object(fetch, "_post_json", side_effect=answer), \
            patch.object(fetch, "_salt_parents", return_value=salts):
        [entry] = fetch.fetch_listed_medicines(DISEASE)
    assert asked == [{"diseaseId": "MONDO_1"}]
    assert [form.id for form in entry.medicine.forms] == ["CHEMBL1200946"]
    assert entry.all_seen is False


def test_with_no_hand_parent_missing_nothing_is_asked_by_id():
    rows = [_row(DEXAMETHASONE, "DEXAMETHASONE", stage="PHASE_2")]
    asked = []

    def answer(body):
        asked.append(body["variables"])
        return _list_answer(rows)

    with patch.object(fetch, "_post_json", side_effect=answer), \
            patch.object(fetch, "_salt_parents", return_value={}):
        fetch.fetch_listed_medicines(DISEASE)
    assert asked == [{"diseaseId": "MONDO_1"}]


# ---- the guard: no card that exists before folding vanishes after it ----

PROOF_CUT = ROOT / "tests" / "fixtures" / "pages_p4" / "proof_cut_26_09.sqlite.xz"
# A cut of the 26.09 copy (build_pages.py cut) holding the seven diseases where
# the first FOLD1 build lost cards: DIC (enoxaparin), pruritus (methylprednisolone
# aceponate), vulvar lichen sclerosus (clobetasol), sarcopenia (nandrolone
# decanoate), varicella zoster (valomaciclovir stearate), obstructive sleep apnoea
# (fluticasone), ARDS (donidalorsen sodium).
FOLD1_CUT = ROOT / "tests" / "fixtures" / "fold1" / "cut_26_09.sqlite.xz"
FOLD1_DISEASES = ("HP_0005521", "HP_0000989", "MONDO_0006491", "EFO_1000653", "MONDO_0005608",
                  "MONDO_0007147", "MONDO_0006502")

# A card hidden by a rule you can name: (disease id, card id) -> the rule.
# Empty: on these 25 pages no card is hidden by folding.
HIDDEN_BY_A_NAMED_RULE = {}


def _cards(facts):
    found = set()
    for key, value in facts.items():
        if isinstance(value, list):
            found |= {card["id"] for card in value if isinstance(card, dict) and card.get("id")}
    return found


def _build_pages(folder, cut, diseases, salts, name):
    import contextlib
    import lzma
    from moonlight import api
    P4 = _load("build_pages")
    copy = folder / f"{cut.name}.sqlite"
    if not copy.exists():
        copy.write_bytes(lzma.decompress(cut.read_bytes()))
    out = folder / f"pages_{name}.sqlite"
    slugs = json.loads(P4.ADDRESSES.read_text())["slugs"]
    with pytest.MonkeyPatch.context() as mp, contextlib.ExitStack() as stack:
        mp.setattr(fetch, "_post_json", fetch._post_json)
        mp.setattr(fetch, "_send", fetch._send)
        mp.setenv(ot_copy.FILE_ENV, str(ROOT / "tests" / "fixtures" / "no_ot_copy_here.sqlite"))
        stack.enter_context(patch.object(fetch, "_salt_parents", return_value=salts))
        try:
            P4.build(copy, out, [(d, slugs.get(d)) for d in diseases], workers=1, log=lambda line: None)
        finally:
            P4.stop_app()
            ot_copy.forget()
            api.forget_answers()
    lite = sqlite3.connect(out)
    pages = {i: json.loads(f) for i, f in lite.execute("select id, facts from page")}
    lite.close()
    return pages


@pytest.mark.parametrize("cut, diseases", [
    (PROOF_CUT, "proof"),
    (FOLD1_CUT, FOLD1_DISEASES),
], ids=["18 proof diseases", "7 FOLD1 diseases"])
def test_no_card_that_exists_before_folding_vanishes_after_it(tmp_path, cut, diseases):
    """Every card is still there, or merged into its parent's card, or hidden
    by a rule named in HIDDEN_BY_A_NAMED_RULE."""
    if diseases == "proof":
        diseases = _load("build_pages").PROOF_DISEASES
    salts = real_list()
    before = _build_pages(tmp_path, cut, diseases, {}, "before")
    after = _build_pages(tmp_path, cut, diseases, salts, "after")
    assert set(before) == set(after)
    merged = 0
    with patch.object(fetch, "_salt_parents", return_value=salts):
        for disease_id, facts in before.items():
            now = _cards(after[disease_id])
            for card_id in _cards(facts):
                if card_id in now:
                    continue
                if fetch._hand_top(card_id) in now:
                    merged += 1
                    continue
                assert (disease_id, card_id) in HIDDEN_BY_A_NAMED_RULE, (disease_id, card_id)
    assert merged > 0  # these pages do hold folded salts


def test_enoxaparin_stays_in_trials_for_dic_and_is_no_new_clue(tmp_path):
    """MAIN 8's example, on the real page: built from the cut with the real list."""
    from moonlight import api
    P4 = _load("build_pages")
    import lzma
    copy = tmp_path / "cut.sqlite"
    copy.write_bytes(lzma.decompress(FOLD1_CUT.read_bytes()))
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(fetch, "_post_json", fetch._post_json)
        mp.setattr(fetch, "_send", fetch._send)
        try:
            P4.start_app(copy)
            with patch.object(fetch, "_salt_parents", return_value=real_list()):
                with fetch.page("HP_0005521"):
                    pass
                answer = api.clues("HP_0005521")
        finally:
            P4.stop_app()
            ot_copy.forget()
            api.forget_answers()
    in_trials = {card["id"] for key in ("being_studied", "more_in_trials") for card in answer[key]}
    clues = {card["id"] for card in answer["new_clues"]}
    assert "CHEMBL1201685" in in_trials and "CHEMBL1201685" not in clues


# ---- first-approved year: a folded salt's entry belongs to its medicine ----

def _year(year, link="https://www.accessdata.fda.gov/x"):
    return {"year": year, "region": "US", "source": link}


def test_a_salts_first_approved_year_goes_to_its_medicine_and_the_earliest_wins():
    """Mometasone Furoate (CHEMBL1161) holds 1987 in approval_years.json; the
    folded card is Mometasone (CHEMBL1201404), which has no entry of its own.
    Without this its Approved card would lose its year line."""
    salts = hand({"CHEMBL1161": ("CHEMBL1201404", "Mometasone"),
                  "CHEMBL1": ("CHEMBL2", "Two"), "CHEMBL3": ("CHEMBL2", "Two")})
    table = {"CHEMBL1161": _year(1987), "CHEMBL2": _year(1960, "https://own"), "CHEMBL1": _year(1958),
             "CHEMBL3": _year(1970), "CHEMBL9": _year(2000)}
    with patch.object(fetch, "_salt_parents", return_value=salts):
        folded = engine.folded_first_years(table)
    assert folded["CHEMBL1201404"] == _year(1987)
    assert folded["CHEMBL2"] == _year(1958)  # the earliest form's year
    assert folded["CHEMBL9"] == _year(2000)  # not folded: as it was


def test_a_tie_keeps_the_medicines_own_entry():
    salts = hand({"CHEMBL1": ("CHEMBL2", "Two")})
    table = {"CHEMBL1": _year(1960, "https://salt"), "CHEMBL2": _year(1960, "https://own")}
    with patch.object(fetch, "_salt_parents", return_value=salts):
        assert engine.folded_first_years(table)["CHEMBL2"]["source"] == "https://own"


# ---- hand lists that name a salt by id follow it into its folded medicine ----
# Found in the full build (4 Dec): after folding, a card carries the medicine's
# id, so an entry written for the salt's own card no longer matched it.

HEMOPHILIA_A = "MONDO_0010602"
ENOXAPARIN, ENOXAPARIN_SODIUM = "CHEMBL1201685", "CHEMBL1201476"


@pytest.mark.salt_parents
def test_a_salt_left_out_by_hand_leaves_out_its_folded_medicine():
    """left_out.json leaves Enoxaparin Sodium (a blood thinner) out of hemophilia A.
    Folded, the card is Enoxaparin: it stays out."""
    out = engine.pushes_wrong_way(HEMOPHILIA_A)
    assert ENOXAPARIN_SODIUM in out and ENOXAPARIN in out


@pytest.mark.salt_parents
@pytest.mark.parametrize("salt, medicine, disease_id", [
    ("CHEMBL3184512", "CHEMBL1753", "MONDO_0005052"),     # clindamycin phosphate -> clindamycin
    ("CHEMBL1676", "CHEMBL1201396", "MONDO_0005002"),     # fluticasone furoate -> fluticasone
])
def test_a_salt_on_the_corrections_list_keeps_its_red_warning_on_the_folded_card(salt, medicine, disease_id):
    assert {salt, medicine} <= engine.looks_wrong(disease_id)
    words = engine.warning_words(disease_id)
    assert words[medicine] == words[salt]


@pytest.mark.salt_parents
def test_a_medicines_own_correction_entry_wins_over_its_salts():
    """Dexamethasone and dexamethasone phosphoric acid each have an entry for
    MONDO_0015909: the folded card shows its own entry's words."""
    own = {m: n for (m, d), n in engine._corrections_with_notes().items() if d == "MONDO_0015909"}
    assert "CHEMBL384467" in own and "CHEMBL1201302" in own
    assert engine.warning_words("MONDO_0015909")["CHEMBL384467"] == engine.RED_WORDS[own["CHEMBL384467"]]


def _approved_card(medicine_id):
    return engine.ApprovedMedicine(id=medicine_id, name="x", forms=("x",), clue=None, listed_sources=())


@pytest.mark.salt_parents
def test_a_salts_confirmed_label_goes_to_its_folded_card():
    """confirmed.json holds Fluticasone Propionate's label for MONDO_0011786."""
    label = engine.confirmed_by_label()[("CHEMBL1473", "MONDO_0011786")]
    card, = engine.confirm_by_label([_approved_card("CHEMBL1201396")], "MONDO_0011786")
    assert card.confirmed_from_label == label


@pytest.mark.salt_parents
def test_a_salts_source_override_goes_to_its_folded_card():
    """source_overrides.json gives Betamethasone Dipropionate its SERNIVO label for psoriasis."""
    url = engine.source_overrides()[("CHEMBL1200384", "MONDO_0005083")]
    card, = engine.override_sources([_approved_card("CHEMBL632")], "MONDO_0005083")
    assert card.source_override == url


@pytest.mark.salt_parents
def test_a_medicines_own_source_override_wins_over_its_salts():
    links = engine.source_overrides()
    own = [(m, d) for (m, d) in links if fetch._hand_top(m) is None
           and any(fetch._hand_top(s) == m and ds == d for (s, ds) in links)]
    for medicine_id, disease_id in own:
        card, = engine.override_sources([_approved_card(medicine_id)], disease_id)
        assert card.source_override == links[(medicine_id, disease_id)]


# ---- MAIN 8: a medicine's boxed-warning line follows its folded forms ----

LABEL = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="


def _boxed_rows(tmp_path, checks, salts):
    """One medicine, CHEMBL100, with three salts folded in by the hand list.
    CHEMBL9 comes before CHEMBL12 by id (number order)."""
    P4, MP2 = _load("build_pages"), _load("build_medicines")
    path = tmp_path / "c.sqlite"
    lite = sqlite3.connect(path)
    lite.executescript(P4.ot_copy_schema()["tables"])
    lite.execute("insert into meta values ('release', '26.09')")
    lite.executemany("insert into drug values (?,?,?,?,?)", [
        ("CHEMBL100", "MEDICINE", "APPROVAL", None, "[]"),
        ("CHEMBL12", "MEDICINE SODIUM", "APPROVAL", None, "[]"),
        ("CHEMBL9", "MEDICINE ACETATE", "APPROVAL", None, "[]"),
        ("CHEMBL50", "MEDICINE HYDROCHLORIDE", "APPROVAL", None, "[]"),
        ("CHEMBL200", "OTHER", "APPROVAL", None, "[]"),
    ])
    lite.commit()
    lite.close()
    full = {i: {"result": r, "setid": s, "source": "spl_xml", "label_version_date": "2025-01-01",
                "date_checked": "2026-12-04"} for i, (r, s) in checks.items()}
    with patch.object(fetch, "_salt_parents", return_value=hand(salts)):
        return MP2.rows_for(MP2.invert([]), ot_copy.Copy(path), [], [], boxed_checks=full)


FOLDED = {"CHEMBL12": ("CHEMBL100", "Medicine"), "CHEMBL9": ("CHEMBL100", "Medicine"),
          "CHEMBL50": ("CHEMBL100", "Medicine")}


def test_a_salts_yes_gives_its_folded_medicine_the_boxed_warning_line(tmp_path):
    rows = _boxed_rows(tmp_path, {"CHEMBL12": ("yes", "salt-12")}, FOLDED)
    assert "CHEMBL12" not in rows
    assert rows["CHEMBL100"]["extra"]["boxed_warning_source"] == LABEL + "salt-12"


def test_the_medicines_own_yes_label_comes_first(tmp_path):
    rows = _boxed_rows(tmp_path, {"CHEMBL100": ("yes", "own"), "CHEMBL9": ("yes", "salt-9")}, FOLDED)
    assert rows["CHEMBL100"]["extra"]["boxed_warning_source"] == LABEL + "own"


def test_with_several_yes_forms_the_first_by_id_is_linked(tmp_path):
    rows = _boxed_rows(tmp_path, {"CHEMBL12": ("yes", "salt-12"), "CHEMBL50": ("yes", "salt-50"),
                                  "CHEMBL9": ("yes", "salt-9")}, FOLDED)
    assert rows["CHEMBL100"]["extra"]["boxed_warning_source"] == LABEL + "salt-9"


def test_a_medicines_own_no_does_not_hide_a_forms_yes(tmp_path):
    rows = _boxed_rows(tmp_path, {"CHEMBL100": ("no", "own"), "CHEMBL50": ("yes", "salt-50")}, FOLDED)
    assert rows["CHEMBL100"]["extra"]["boxed_warning_source"] == LABEL + "salt-50"


def test_no_yes_on_any_form_shows_no_line_and_other_medicines_are_untouched(tmp_path):
    rows = _boxed_rows(tmp_path, {"CHEMBL100": ("no", "own"), "CHEMBL12": ("no", "salt-12"),
                                  "CHEMBL200": ("yes", "other")}, FOLDED)
    assert rows["CHEMBL100"]["extra"]["boxed_warning_source"] is None
    assert rows["CHEMBL200"]["extra"]["boxed_warning_source"] == LABEL + "other"
