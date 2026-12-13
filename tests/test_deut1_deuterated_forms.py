"""Ticket DEUT1 (Shreshth, MAIN 13, 13 Dec 2026). Deuterated forms are their
own medicines, not a form of the plain medicine.

Open Targets 26.12 files each of these deuterated forms as a child of the
plain medicine (lomedeucitinib under lomecitinib, deucrictibant under
crictibant), so the engine folded their trials into the parent's family, and
the parent's card was off. moonlight/deuterated_forms.json lists the six
deuterated forms behind the 11 cards of the ticket (the nine trial cards of
trial_unsure_second_read.csv, tebideutorexant and lomedeucitinib). An id on
it has no parent and is never counted as a form of its Open Targets parent.
The corrections log is docs/reports/deut1_list.md.

Made-up answers, the pinned copy cut of TRIALGAP2 and the real list only, no
network.
"""

import importlib.util
import json
import pathlib
import sqlite3

import pytest

from moonlight import fetch, match, ot_copy

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIST_FILE = ROOT / "moonlight" / "deuterated_forms.json"
LOG = ROOT / "docs" / "reports" / "deut1_list.md"

# deuterated id -> (name, Open Targets parent id), as the ticket's 11 cards need.
FORMS = {
    "CHEMBL4297371": ("PCS-499", "CHEMBL4300766"),
    "CHEMBL4776719": ("TEBIDEUTOREXANT", "CHEMBL4802293"),
    "CHEMBL5095059": ("DEUCRICTIBANT", "CHEMBL5095506"),
    "CHEMBL5314608": ("LOMEDEUCITINIB", "CHEMBL5316168"),
    "CHEMBL5314972": ("DEUREMIDEVIR HYDROBROMIDE", "CHEMBL4876167"),
    "CHEMBL5415395": ("ENVUDEUCITINIB", "CHEMBL5499275"),
}
# The 11 cards: (disease id, deuterated id).
CARDS = [
    ("EFO_1001494", "CHEMBL5415395"),
    ("MONDO_0002009", "CHEMBL4776719"),
    ("MONDO_0005016", "CHEMBL4297371"),
    ("MONDO_0005083", "CHEMBL5314608"),
    ("MONDO_0006583", "CHEMBL4297371"),
    ("MONDO_0007915", "CHEMBL5415395"),
    ("MONDO_0010481", "CHEMBL5095059"),
    ("MONDO_0019623", "CHEMBL5095059"),
    ("MONDO_0019624", "CHEMBL5095059"),
    ("MONDO_0020283", "CHEMBL5415395"),
    ("MONDO_0100096", "CHEMBL5314972"),
]
LOMEDEUCITINIB, LOMECITINIB = "CHEMBL5314608", "CHEMBL5316168"
DEUCRICTIBANT, CRICTIBANT = "CHEMBL5095059", "CHEMBL5095506"
# Not on the list. DEUT1 used deutetrabenazine here; DEUT2 put it on the list.
DEUTENZALUTAMIDE, ENZALUTAMIDE = "CHEMBL4594421", "CHEMBL1082407"  # deutenzalutamide, enzalutamide


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def own_list(monkeypatch, tmp_path):
    """Point the list at a file of the test's own, then put it back."""
    def write(content):
        path = tmp_path / "deuterated_forms.json"
        path.write_text(json.dumps(content), encoding="utf-8")
        monkeypatch.setattr(fetch, "DEUTERATED_FILE", path)
        fetch.forget_deuterated_forms()
        return path
    yield write
    fetch.forget_deuterated_forms()


# ---------------------------------------------------------------- the list

def test_the_list_holds_the_six_deuterated_forms_with_a_source_each():
    fetch.forget_deuterated_forms()
    forms = json.loads(LIST_FILE.read_text(encoding="utf-8"))["forms"]
    assert set(FORMS) <= set(forms)  # DEUT2 adds five more (tests/test_deut2_approved_forms.py)
    for drug_id, (name, parent) in FORMS.items():
        row = forms[drug_id]
        assert set(row) == fetch.DEUTERATED_ROW_KEYS
        assert row["name"] == name
        assert row["open_targets_parent"] == parent
        assert row["source"].startswith("https://")
        assert row["date"] == "2026-12-13"
    assert fetch._deuterated_forms() == forms


def test_every_card_of_the_ticket_is_a_deuterated_form_on_the_list():
    assert {drug_id for _, drug_id in CARDS} == set(FORMS)
    assert len(CARDS) == 11
    assert all(fetch.own_ingredient(drug_id) for drug_id in FORMS)
    assert not any(fetch.own_ingredient(parent) for _, parent in FORMS.values())
    assert not fetch.own_ingredient(None)
    assert not fetch.own_ingredient("")


@pytest.mark.parametrize("content", [
    [],
    {"forms": []},
    {"forms": {"NOTCHEMBL": {"name": "a", "open_targets_parent": "CHEMBL1", "parent_name": "b",
                             "source": "https://x", "date": "2026-12-13"}}},
    {"forms": {"CHEMBL1": {"name": "a", "open_targets_parent": "CHEMBL2"}}},
    {"forms": {"CHEMBL1": {"name": "", "open_targets_parent": "CHEMBL2", "parent_name": "b",
                           "source": "https://x", "date": "2026-12-13"}}},
    {"forms": {"CHEMBL1": {"name": "a", "open_targets_parent": "CHEMBL2", "parent_name": "b",
                           "source": "https://x", "date": "2026-12-13", "extra": "c"}}},
])
def test_a_list_not_written_as_agreed_is_refused(own_list, content):
    own_list(content)
    with pytest.raises(ValueError):
        fetch.own_ingredient("CHEMBL1")


def test_the_log_names_every_card_and_every_form():
    text = LOG.read_text(encoding="utf-8")
    for disease_id, drug_id in CARDS:
        assert disease_id in text and drug_id in text
    for _, parent in FORMS.values():
        assert parent in text


# ---------------------------------------------------------------- the engine

def _drug(drug_id, name, parent=None, children=(), stage="PHASE_2"):
    return {"id": drug_id, "name": name, "maximumClinicalStage": stage, "drugWarnings": [],
            "parentMolecule": parent, "childMolecules": list(children)}


def _ref(drug_id, name, warnings=()):
    return {"id": drug_id, "name": name, "drugWarnings": [{"warningType": w} for w in warnings]}


def test_a_deuterated_form_on_the_list_is_its_own_family():
    drug = _drug(LOMEDEUCITINIB, "LOMEDEUCITINIB", parent=_ref(LOMECITINIB, "LOMECITINIB"))
    assert fetch._parent_of(drug) is None
    assert match._family(drug) == LOMEDEUCITINIB


def test_a_deuterated_form_off_the_list_still_folds_into_its_parent():
    drug = _drug(DEUTENZALUTAMIDE, "DEUTENZALUTAMIDE", parent=_ref(ENZALUTAMIDE, "ENZALUTAMIDE"))
    assert fetch._parent_of(drug)["id"] == ENZALUTAMIDE


def test_the_walk_stops_at_a_deuterated_form(own_list):
    # A salt of a deuterated form folds into the deuterated form, not past it.
    own_list({"forms": {"CHEMBL2": {"name": "D", "open_targets_parent": "CHEMBL3", "parent_name": "P",
                                    "source": "https://x", "date": "2026-12-13"}}})
    step = {"id": "CHEMBL2", "name": "D", "parentMolecule": {"id": "CHEMBL3", "name": "P"}}
    assert fetch._parent_of({"id": "CHEMBL1", "parentMolecule": step})["id"] == "CHEMBL2"


def test_the_parent_does_not_count_the_deuterated_form_as_its_own():
    parent = _drug(LOMECITINIB, "LOMECITINIB",
                   children=[_ref(LOMEDEUCITINIB, "LOMEDEUCITINIB"), _ref("CHEMBL9", "LOMECITINIB SALT")])
    assert [child["id"] for child in fetch._children(parent)] == ["CHEMBL9"]
    assert fetch._children({"id": LOMECITINIB, "childMolecules": None}) is None
    names, families = match._index([parent])
    assert LOMEDEUCITINIB not in families
    assert families["CHEMBL9"] == LOMECITINIB
    assert "lomedeucitinib" not in names


def test_a_withdrawn_parent_does_not_mark_the_deuterated_form_withdrawn():
    drug = _drug(DEUCRICTIBANT, "DEUCRICTIBANT", parent=_ref(CRICTIBANT, "CRICTIBANT", ["Withdrawn"]))
    assert fetch._was_withdrawn(drug) is False
    parent = _drug(CRICTIBANT, "CRICTIBANT", children=[_ref(DEUCRICTIBANT, "DEUCRICTIBANT", ["Withdrawn"])])
    assert fetch._was_withdrawn(parent) is False


def test_the_drug_fact_of_a_deuterated_form_names_no_parent():
    fact = fetch._drug_fact(_drug(DEUCRICTIBANT, "DEUCRICTIBANT", parent=_ref(CRICTIBANT, "CRICTIBANT")))
    assert fact.parent_id is None and fact.parent_name is None
    salt = fetch._drug_fact(_drug(DEUTENZALUTAMIDE, "DEUTENZALUTAMIDE",
                                  parent=_ref(ENZALUTAMIDE, "ENZALUTAMIDE"), stage="APPROVAL"))
    assert salt.parent_id == ENZALUTAMIDE


def test_the_copy_relatives_leave_the_deuterated_form_alone(monkeypatch):
    rows = [(DEUCRICTIBANT, CRICTIBANT, "[]"), (CRICTIBANT, None, json.dumps([DEUCRICTIBANT, "CHEMBL9"]))]
    monkeypatch.setattr(fetch, "_copy_rows", lambda sql, ids: rows)
    assert fetch._raw_relatives([DEUCRICTIBANT, CRICTIBANT]) == {DEUCRICTIBANT: (), CRICTIBANT: ("CHEMBL9",)}


def test_the_medicine_families_keep_the_deuterated_form_apart(tmp_path):
    build = _load("build_medicines")
    copy = tmp_path / "copy.sqlite"
    lite = sqlite3.connect(copy)
    lite.executescript(build.P4.ot_copy_schema()["tables"])
    lite.execute("insert into meta values ('release', '26.12')")
    lite.executemany("insert into drug values (?,?,?,?,?)", [
        (LOMECITINIB, "LOMECITINIB", "PHASE_2", None, json.dumps([LOMEDEUCITINIB])),
        (LOMEDEUCITINIB, "LOMEDEUCITINIB", "PHASE_2", LOMECITINIB, "[]"),
        (ENZALUTAMIDE, "ENZALUTAMIDE", "APPROVAL", None, json.dumps([DEUTENZALUTAMIDE])),
        (DEUTENZALUTAMIDE, "DEUTENZALUTAMIDE", "APPROVAL", ENZALUTAMIDE, "[]"),
    ])
    lite.commit()
    lite.close()
    families = build.families_from_copy(ot_copy.Copy(copy))
    assert LOMEDEUCITINIB in families and LOMECITINIB in families
    assert families[LOMECITINIB]["form_ids"] == [LOMECITINIB]
    assert families[LOMEDEUCITINIB]["form_ids"] == [LOMEDEUCITINIB]
    assert DEUTENZALUTAMIDE not in families  # off the list: still a form of enzalutamide


# ---------------------------------------------------------------- a built page

@pytest.mark.parametrize("switch", [False, True])
def test_psoriasis_shows_lomedeucitinib_as_its_own_trial_card(tmp_path, monkeypatch, switch):
    """Built from TRIALGAP2's cut of the pinned copy: the psoriasis page gains a
    Lomedeucitinib card, filed under its own id, with the family switch off or
    on. Lomecitinib stays off (CORR6)."""
    import test_zz_trialgap2 as tg2
    built = tg2._build(tmp_path, [(tg2.PSORIASIS, "psoriasis")], switch=switch)
    html = tg2._page(built, monkeypatch, "psoriasis")
    card = tg2._article(html, "Lomedeucitinib")
    assert "NCT05730725" in card
    assert "Lomecitinib" not in html
