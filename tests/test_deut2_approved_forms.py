"""Ticket DEUT2 (Shreshth, MAIN 13, 13 Dec 2026). The four approved deuterated
forms are their own medicines, as DEUT1 made six trial-stage ones.

Open Targets 26.12 files deutetrabenazine under tetrabenazine, deucravacitinib
under cravacitinib, deutivacaftor under ivacaftor and deuruxolitinib (and its
phosphate, the approved one) under ruxolitinib. So each approval showed on the
plain medicine's page, and none had a /medicine page of its own. Each is now
on moonlight/deuterated_forms.json with its DailyMed label. Deuruxolitinib
phosphate is joined to deuruxolitinib by the hand list of salt parents (C-432).
A trial card of a deuterated form shows a ClinicalTrials.gov link for its phase
ahead of TTD (tebideutorexant on depression, PCS-499 on diabetic kidney
disease). The log is docs/reports/deut2_list.md.

Made-up answers and the real lists only, no network.
"""

import importlib.util
import json
import pathlib
import sqlite3

import pytest

from moonlight import engine, fetch, match, ot_copy
from moonlight.fetch import OnList
from moonlight.records import Medicine, MedicineForm

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIST_FILE = ROOT / "moonlight" / "deuterated_forms.json"
SALTS = ROOT / "moonlight" / "salt_parents.json"
CHECKS = ROOT / "moonlight" / "boxed_warning_checks.json"
ADDRESSES = ROOT / "moonlight" / "medicine_addresses.json"
LOG = ROOT / "docs" / "reports" / "deut2_list.md"
pytestmark = [pytest.mark.salt_parents,  # the real hand list: the phosphate row
              pytest.mark.deut2]  # DEUT2's rows on (tests/conftest.py sets them aside otherwise)

LABEL = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="

AUSTEDO = "7ea3c60a-45c7-44cc-afc2-d87fa53993c0"
SOTYKTU = "ff4d7258-5068-4cdf-9692-8cae04c3198e"
ALYFTREK = "7e635909-c6fd-4f0d-ae77-cdff03653a20"
LEQSELVI = "a603f231-d09e-4bad-ad5e-b55f865da095"
XENAZINE = "ac768bab-8afa-4446-bc7f-caeeffec0cda"

DEUTETRABENAZINE, TETRABENAZINE = "CHEMBL3137326", "CHEMBL117785"
DEUCRAVACITINIB, CRAVACITINIB = "CHEMBL4435170", "CHEMBL4596392"
DEUTIVACAFTOR, IVACAFTOR = "CHEMBL4297603", "CHEMBL2010601"
DEURUXOLITINIB, PHOSPHATE, RUXOLITINIB = "CHEMBL4594381", "CHEMBL4594382", "CHEMBL1789941"

# deuterated id -> (name, Open Targets parent, label setid)
FORMS = {
    DEUTETRABENAZINE: ("DEUTETRABENAZINE", TETRABENAZINE, AUSTEDO),
    DEUCRAVACITINIB: ("DEUCRAVACITINIB", CRAVACITINIB, SOTYKTU),
    DEUTIVACAFTOR: ("DEUTIVACAFTOR", IVACAFTOR, ALYFTREK),
    DEURUXOLITINIB: ("DEURUXOLITINIB", RUXOLITINIB, LEQSELVI),
    PHOSPHATE: ("DEURUXOLITINIB PHOSPHATE", RUXOLITINIB, LEQSELVI),
}
# The four medicines that now get a page: the phosphate folds into deuruxolitinib.
PAGES = {DEUTETRABENAZINE: "deutetrabenazine", DEUCRAVACITINIB: "deucravacitinib",
         DEUTIVACAFTOR: "deutivacaftor", DEURUXOLITINIB: "deuruxolitinib"}

CT = "https://clinicaltrials.gov/study/NCT04080752"
CT_OTHER = "https://clinicaltrials.gov/study/NCT00000001"
TTD = "https://ttd.idrblab.cn/data/drug/details/D0WZC1"
TEBIDEUTOREXANT = "CHEMBL4776719"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------- the lists

def test_the_list_holds_the_four_approved_forms_with_their_label():
    fetch.forget_deuterated_forms()
    forms = json.loads(LIST_FILE.read_text(encoding="utf-8"))["forms"]
    assert len(forms) == 11  # DEUT1's six and these five
    for drug_id, (name, parent, setid) in FORMS.items():
        row = forms[drug_id]
        assert set(row) == fetch.DEUTERATED_ROW_KEYS
        assert row["name"] == name
        assert row["open_targets_parent"] == parent
        assert row["source"] == LABEL + setid
        assert row["date"] == "2026-12-13"
        assert fetch.own_ingredient(drug_id)
    assert not any(fetch.own_ingredient(i) for i in (TETRABENAZINE, CRAVACITINIB, IVACAFTOR, RUXOLITINIB))


def test_the_phosphate_is_joined_to_deuruxolitinib_on_the_salt_list():
    row = json.loads(SALTS.read_text(encoding="utf-8"))[PHOSPHATE]
    assert row == {"id": "C-432", "parent": DEURUXOLITINIB, "parent_name": "Deuruxolitinib",
                   "source": LABEL + LEQSELVI, "date": "2026-12-13"}


def test_the_log_names_each_form_its_label_and_the_two_trial_cards():
    text = LOG.read_text(encoding="utf-8")
    for drug_id, (_name, parent, setid) in FORMS.items():
        assert drug_id in text and parent in text and setid in text
    for card in ("MONDO_0002009", "NCT04080752", "NCT01487109"):
        assert card in text


# ---------------------------------------------------------------- the families

def _drug(drug_id, name, parent=None, stage="APPROVAL"):
    return {"id": drug_id, "name": name, "maximumClinicalStage": stage, "drugWarnings": [],
            "parentMolecule": parent, "childMolecules": []}


def _ref(drug_id, name):
    return {"id": drug_id, "name": name, "drugWarnings": []}


def test_each_approved_form_is_its_own_family():
    for drug_id, (name, parent, _setid) in FORMS.items():
        if drug_id == PHOSPHATE:
            continue
        drug = _drug(drug_id, name, parent=_ref(parent, "PARENT"))
        assert fetch._parent_of(drug) is None, name
        assert match._family(drug) == drug_id


def test_the_phosphate_folds_into_deuruxolitinib_not_ruxolitinib():
    drug = _drug(PHOSPHATE, "DEURUXOLITINIB PHOSPHATE", parent=_ref(RUXOLITINIB, "RUXOLITINIB"))
    assert fetch._parent_of(drug)["id"] == DEURUXOLITINIB
    assert match._family(drug) == DEURUXOLITINIB


def test_the_medicine_families_give_each_form_its_own_page_family(tmp_path):
    build = _load("build_medicines")
    copy = tmp_path / "copy.sqlite"
    lite = sqlite3.connect(copy)
    lite.executescript(build.P4.ot_copy_schema()["tables"])
    lite.execute("insert into meta values ('release', '26.12')")
    lite.executemany("insert into drug values (?,?,?,?,?)", [
        (TETRABENAZINE, "TETRABENAZINE", "APPROVAL", None, json.dumps([DEUTETRABENAZINE])),
        (DEUTETRABENAZINE, "DEUTETRABENAZINE", "APPROVAL", TETRABENAZINE, "[]"),
        (RUXOLITINIB, "RUXOLITINIB", "APPROVAL", None, json.dumps([DEURUXOLITINIB, PHOSPHATE])),
        (DEURUXOLITINIB, "DEURUXOLITINIB", "PHASE_3", RUXOLITINIB, "[]"),
        (PHOSPHATE, "DEURUXOLITINIB PHOSPHATE", "APPROVAL", RUXOLITINIB, "[]"),
    ])
    lite.commit()
    lite.close()
    families = build.families_from_copy(ot_copy.Copy(copy))
    assert families[TETRABENAZINE]["form_ids"] == [TETRABENAZINE]
    assert families[DEUTETRABENAZINE]["form_ids"] == [DEUTETRABENAZINE]
    assert families[RUXOLITINIB]["form_ids"] == [RUXOLITINIB]
    assert families[DEURUXOLITINIB]["form_ids"] == [DEURUXOLITINIB, PHOSPHATE]
    assert families[DEURUXOLITINIB]["best_stage"] == "APPROVAL"
    assert PHOSPHATE not in families


def test_each_new_medicine_has_a_pinned_address():
    slugs = json.loads(ADDRESSES.read_text(encoding="utf-8"))["slugs"]
    for drug_id, slug in PAGES.items():
        assert slugs.get(drug_id) == slug
    # Pinned addresses are never taken away.
    assert slugs[CRAVACITINIB] == "cravacitinib" and slugs[TETRABENAZINE] == "tetrabenazine"


# ---------------------------------------------------------------- boxed warnings

def test_the_boxed_warning_checks_read_each_label():
    checks = json.loads(CHECKS.read_text(encoding="utf-8"))["medicines"]
    expected = {DEUTETRABENAZINE: ("yes", AUSTEDO), DEUCRAVACITINIB: ("no", SOTYKTU),
                DEUTIVACAFTOR: ("yes", ALYFTREK), DEURUXOLITINIB: ("yes", LEQSELVI),
                PHOSPHATE: ("yes", LEQSELVI), TETRABENAZINE: ("yes", XENAZINE)}
    for drug_id, (result, setid) in expected.items():
        entry = checks[drug_id]
        assert (entry["result"], entry["setid"]) == (result, setid), drug_id
        assert entry["date_checked"] == "2026-12-13" and entry["source"] == "dailymed_page"
    build = _load("build_medicines")
    assert build.boxed_label_of(TETRABENAZINE, [TETRABENAZINE], checks) == XENAZINE
    assert build.boxed_label_of(DEURUXOLITINIB, [DEURUXOLITINIB, PHOSPHATE], checks) == LEQSELVI
    assert build.boxed_label_of(DEUCRAVACITINIB, [DEUCRAVACITINIB], checks) is None


# ---------------------------------------------------------------- trial cards

def _entry(family_id, name, stage, reports):
    form = MedicineForm(id=family_id, name=name, best_stage="PHASE_2", disease_stage=stage, withdrawn=False)
    return OnList(medicine=Medicine(name=name, forms=(form,)), reports=tuple(reports), all_seen=True,
                  study_links=(), missing_ids=(), missing_stages=())


def test_a_deuterated_form_card_shows_its_register_link_first(monkeypatch):
    monkeypatch.delenv("TRIALS_FAMILY_FIX_ENABLED", raising=False)
    card = engine._trial_medicine(_entry(TEBIDEUTOREXANT, "TEBIDEUTOREXANT", "PHASE_2",
                                         [(TTD, "PHASE_2"), (CT, "PHASE_2")]))
    assert card.sources == (CT, TTD) and card.stage == "PHASE_2"
    monkeypatch.setenv("TRIALS_FAMILY_FIX_ENABLED", "1")
    card = engine._trial_medicine(_entry(TEBIDEUTOREXANT, "TEBIDEUTOREXANT", "PHASE_2",
                                         [(TTD, "PHASE_2"), (CT, "PHASE_2")]))
    assert card.sources == (CT, TTD) and card.stage == "PHASE_2"


def test_a_register_link_for_another_phase_keeps_its_place():
    card = engine._trial_medicine(_entry(TEBIDEUTOREXANT, "TEBIDEUTOREXANT", "PHASE_2",
                                         [(TTD, "PHASE_2"), (CT_OTHER, "PHASE_1")]))
    assert card.sources == (TTD, CT_OTHER) and card.stage == "PHASE_2"


def test_a_card_off_the_list_keeps_ttd_first(monkeypatch):
    monkeypatch.delenv("TRIALS_FAMILY_FIX_ENABLED", raising=False)
    card = engine._trial_medicine(_entry("CHEMBL_PLAIN", "PLAIN", "PHASE_2",
                                         [(TTD, "PHASE_2"), (CT, "PHASE_2")]))
    assert card.sources == (TTD, CT)


# ---------------------------------------------------------------- the old cravacitinib address
# Shreshth's call (13 Dec 2026): /medicine/cravacitinib goes to /medicine/deucravacitinib for good, since
# everything cravacitinib's page showed was deucravacitinib's.



def _row(build, medicine_id, slug, name, page):
    row = {"id": medicine_id, "slug": slug, "name": name, "listed": 1, "approved_anywhere": 1, "withdrawn": 0,
           "type": "Small molecule", "n_diseases": 0, "forms": [name], "proteins": [], "withdrawal": {},
           "diseases": {}, "page": page, "page_listed": int(bool(page)), "extra": {}, "clues": []}
    row.update({f"n_{box}": 0 for box in build.BOXES})
    return row


def _rows(build):
    return {DEUCRAVACITINIB: _row(build, DEUCRAVACITINIB, "deucravacitinib", "Deucravacitinib", "full"),
            CRAVACITINIB: _row(build, CRAVACITINIB, "cravacitinib", "Cravacitinib", ""),
            DEUTETRABENAZINE: _row(build, DEUTETRABENAZINE, "deutetrabenazine", "Deutetrabenazine", "full"),
            "CHEMBL117785": _row(build, "CHEMBL117785", "tetrabenazine", "Tetrabenazine", "full")}


def test_a_parent_with_no_page_left_sends_its_address_to_the_deuterated_form():
    build = _load("build_medicines")
    assert build.deuterated_parent_aliases(_rows(build)) == {"cravacitinib": DEUCRAVACITINIB}
    aliases, _lost = build.aliases_of(_rows(build))
    assert aliases["cravacitinib"] == DEUCRAVACITINIB
    assert "tetrabenazine" not in aliases  # tetrabenazine keeps its own page


def test_the_old_cravacitinib_address_answers_with_a_301_to_deucravacitinib(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from moonlight import api, medicine_page
    build = _load("build_medicines")
    out = tmp_path / "m.sqlite"
    build.write_rows(out, _rows(build), {"release": "26.12"})
    medicines = medicine_page.Medicines.open(out)
    monkeypatch.setattr(api, "_medicines", medicines)
    monkeypatch.setenv("MEDICINE_PAGES_ENABLED", "1")
    site = TestClient(api.app, follow_redirects=False)
    r = site.get("/medicine/cravacitinib")
    assert r.status_code == 301 and r.headers["location"] == "/medicine/deucravacitinib"
    r = site.get("/medicine/cravacitinib?tab=trials")
    assert r.status_code == 301 and r.headers["location"] == "/medicine/deucravacitinib?tab=trials"
