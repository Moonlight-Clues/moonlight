"""Ticket MCP5-B2b. The trials builder keeps six more facts for each trial,
and a cached download is reused only when it asked for the same fields.

The six facts are the lead sponsor's name, the register's condition names,
hasResults, minimum age, maximum age and sex. They sit in their own column.
The study JSON the builder already stored stays the same shape.

No network. fixtures/trials_mcp5b2b/ctgov_fields.response.json is a
ClinicalTrials.gov API v2 answer saved on 2026-12-10 for NCT00785291,
NCT04280705 and NCT00000821, requested with the builder's field list
including the six new fields. NCT00785291 and NCT00000821 have no maximum
age in that answer. NCT00000821 has hasResults false.
"""

import gzip
import importlib.util
import json
import pathlib
import sqlite3

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "fixtures" / "trials_mcp5b2b" / "ctgov_fields.response.json"

# The paths the register uses for the six facts (checked against the fixture,
# which is a live answer, not a guessed shape).
ASKED = (
    "protocolSection.sponsorCollaboratorsModule.leadSponsor.name",
    "protocolSection.conditionsModule.conditions",
    "protocolSection.eligibilityModule.minimumAge",
    "protocolSection.eligibilityModule.maximumAge",
    "protocolSection.eligibilityModule.sex",
    "hasResults",
)

# Fields the builder already asked for. They stay on the list.
ALREADY_ASKED = (
    "protocolSection.identificationModule.nctId",
    "protocolSection.identificationModule.briefTitle",
    "protocolSection.statusModule.overallStatus",
    "protocolSection.statusModule.startDateStruct",
    "protocolSection.statusModule.completionDateStruct",
    "protocolSection.designModule.studyType",
    "protocolSection.designModule.phases",
    "protocolSection.armsInterventionsModule.interventions.name",
    "protocolSection.contactsLocationsModule.locations.country",
)

FACT_KEYS = ("lead_sponsor", "conditions", "has_results", "minimum_age", "maximum_age", "sex")

BREAST_CONDITIONS = [
    "Estrogen Receptor Negative",
    "Estrogen Receptor Positive",
    "HER2/Neu Negative",
    "HER2/Neu Positive",
    "Progesterone Receptor Negative",
    "Progesterone Receptor Positive",
    "Recurrent Breast Carcinoma",
    "Stage IIIC Breast Cancer AJCC v6",
    "Stage IV Breast Cancer AJCC v6 and v7",
]


def _load_builder():
    spec = importlib.util.spec_from_file_location("build_trials", ROOT / "scripts" / "build_trials.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bt = _load_builder()
RESPONSE = json.loads(FIXTURE.read_text(encoding="utf-8"))
VERSION = {"apiVersion": "2.0.5", "dataTimestamp": "2026-12-10T00:00:00"}


def _study(nct):
    for study in RESPONSE["studies"]:
        if study["protocolSection"]["identificationModule"]["nctId"] == nct:
            return study
    raise KeyError(nct)


def _build(tmp_path, studies, name="trials.sqlite"):
    ids = sorted(study["protocolSection"]["identificationModule"]["nctId"] for study in studies)
    out = tmp_path / name
    bt.build(ids, {"ot_nct_linked_to_disease": len(ids)}, studies, VERSION, out, "2026-12-10")
    return out


def _facts(path, nct):
    con = sqlite3.connect(str(path))
    try:
        row = con.execute("SELECT register_facts FROM studies WHERE nct_id = ?", (nct,)).fetchone()
    finally:
        con.close()
    assert row is not None and row[0]
    return json.loads(row[0])


def _countries(path, nct):
    con = sqlite3.connect(str(path))
    try:
        row = con.execute("SELECT countries FROM studies WHERE nct_id = ?", (nct,)).fetchone()
    finally:
        con.close()
    return json.loads(row[0])


class FakeNet:
    def __init__(self, answers):
        self.answers = list(answers)
        self.urls = []
        self.now = 0.0

    def get(self, url):
        self.urls.append(url)
        status, body = self.answers.pop(0)
        return status, json.dumps(body).encode() if isinstance(body, dict) else body

    def sleep(self, seconds):
        self.now += seconds

    def clock(self):
        return self.now


def _fetcher(net):
    return bt.Fetcher(get=net.get, sleep=net.sleep, clock=net.clock, gap=0, backoff=(1,))


def _saved_batch(cache):
    with gzip.open(cache / "ctgov" / "batch_00000.json.gz") as file:
        return json.loads(file.read().decode("utf-8"))


# ---------------------------------------------------------------- the ask

def test_the_build_still_asks_for_the_fields_it_already_kept():
    for field in ALREADY_ASKED:
        assert field in bt.FIELDS


def test_the_build_asks_the_register_for_the_six_new_fields():
    missing = [field for field in ASKED if field not in bt.FIELDS]
    assert missing == []


# ---------------------------------------------------- what a build keeps

def test_a_build_keeps_the_six_facts_from_the_register(tmp_path):
    out = _build(tmp_path, RESPONSE["studies"])
    assert _facts(out, "NCT04280705") == {
        "lead_sponsor": "National Institute of Allergy and Infectious Diseases (NIAID)",
        "conditions": ["COVID-19"],
        "has_results": True,
        "minimum_age": "18 Years",
        "maximum_age": "99 Years",
        "sex": "ALL",
    }
    assert _facts(out, "NCT00785291") == {
        "lead_sponsor": "National Cancer Institute (NCI)",
        "conditions": BREAST_CONDITIONS,
        "has_results": True,
        "minimum_age": "18 Years",
        "maximum_age": None,  # the register left maximum age out
        "sex": "ALL",
    }
    # false is a real answer: this trial has no posted results.
    assert _facts(out, "NCT00000821") == {
        "lead_sponsor": "National Institute of Allergy and Infectious Diseases (NIAID)",
        "conditions": ["HIV Infections"],
        "has_results": False,
        "minimum_age": "18 Years",
        "maximum_age": None,
        "sex": "ALL",
    }


def test_ages_sex_and_condition_names_are_stored_as_the_register_sends_them(tmp_path):
    """A number is not parsed out of an age, and a name is not rewritten."""
    study = {
        "hasResults": False,
        "protocolSection": {
            "identificationModule": {"nctId": "NCT00000008", "briefTitle": "A small study"},
            "statusModule": {"overallStatus": "RECRUITING"},
            "designModule": {"studyType": "INTERVENTIONAL", "phases": ["PHASE2"]},
            "sponsorCollaboratorsModule": {
                "leadSponsor": {"name": "Hôpital Saint-Louis", "class": "OTHER"}},
            "conditionsModule": {"conditions": ["Ménière disease", "Ménière disease"]},
            "eligibilityModule": {
                "sex": "FEMALE", "minimumAge": "6 Months", "maximumAge": "12 Years",
                "genderDescription": "not stored"},
        },
    }
    facts = _facts(_build(tmp_path, [study]), "NCT00000008")
    assert set(facts) == set(FACT_KEYS)
    assert facts["lead_sponsor"] == "Hôpital Saint-Louis"
    assert facts["conditions"] == ["Ménière disease", "Ménière disease"]
    assert facts["minimum_age"] == "6 Months"
    assert facts["maximum_age"] == "12 Years"
    assert facts["sex"] == "FEMALE"
    assert facts["has_results"] is False
    text = json.dumps(facts, ensure_ascii=False)
    assert "OTHER" not in text
    assert "genderDescription" not in text
    assert "not stored" not in text


def test_existing_fields_stay_in_the_study_json_and_the_new_ones_stay_out(tmp_path):
    out = _build(tmp_path, RESPONSE["studies"])
    for raw in RESPONSE["studies"]:
        nct = raw["protocolSection"]["identificationModule"]["nctId"]
        stored = bt.read_study(out, nct)
        # The compressed study is still exactly the small copy project() makes.
        assert stored == bt.project(raw)
        section = stored["protocolSection"]
        assert section["identificationModule"]["nctId"] == nct
        assert section["identificationModule"]["briefTitle"] == raw["protocolSection"]["identificationModule"]["briefTitle"]
        assert section["statusModule"]["overallStatus"] == "COMPLETED"
        assert section["designModule"]["studyType"] == "INTERVENTIONAL"
        assert section["designModule"]["phases"] == raw["protocolSection"]["designModule"]["phases"]
        assert "sponsorCollaboratorsModule" not in section
        assert "conditionsModule" not in section
        assert "eligibilityModule" not in section
        assert "contactsLocationsModule" not in section
        assert "hasResults" not in stored
        assert _countries(out, nct) == bt.countries(raw)
    # One date, unchanged, from the same study the older builder test uses.
    actt = bt.read_study(out, "NCT04280705")
    assert actt["protocolSection"]["statusModule"]["startDateStruct"] == {"date": "2020-02-21", "type": "ACTUAL"}
    assert actt["protocolSection"]["statusModule"]["completionDateStruct"] == {"date": "2020-05-21", "type": "ACTUAL"}
    arms = actt["protocolSection"]["armsInterventionsModule"]["armGroups"]
    assert {"label": "Remdesivir", "type": "EXPERIMENTAL"} in [
        {"label": arm["label"], "type": arm["type"]} for arm in arms]


def test_two_builds_of_the_same_studies_are_byte_identical(tmp_path):
    first = _build(tmp_path, RESPONSE["studies"], "a.sqlite")
    second = _build(tmp_path, list(reversed(RESPONSE["studies"])), "b.sqlite")
    assert first.read_bytes() == second.read_bytes()


# --------------------------------------------------------------- the cache

def test_a_cached_batch_is_reused_only_for_the_same_field_list(tmp_path, monkeypatch):
    ids = ["NCT04280705"]
    first = {"studies": [{"protocolSection": {"identificationModule": {"nctId": "NCT04280705"}}}]}
    second = {"studies": [{"protocolSection": {"identificationModule": {
        "nctId": "NCT04280705", "briefTitle": "refetched"}}}]}
    net = FakeNet([(200, VERSION), (200, first)])
    studies, version = bt.fetch_all(ids, tmp_path, offline=False, fetcher=_fetcher(net))
    assert studies == first["studies"] and version == VERSION
    saved = _saved_batch(tmp_path)
    assert saved["ids"] == ids
    assert saved["fields"] == list(bt.FIELDS)

    again = FakeNet([])  # any call would raise: there is no answer left
    reused, _ = bt.fetch_all(ids, tmp_path, offline=False, fetcher=_fetcher(again))
    assert reused == first["studies"]
    assert again.urls == []

    monkeypatch.setattr(bt, "FIELDS", tuple(bt.FIELDS) + ("protocolSection.statusModule.whyStopped",))
    net2 = FakeNet([(200, second)])
    refetched, _ = bt.fetch_all(ids, tmp_path, offline=False, fetcher=_fetcher(net2))
    assert refetched == second["studies"]
    assert len(net2.urls) == 1
    assert "whyStopped" in net2.urls[0]
    assert _saved_batch(tmp_path)["fields"] == list(bt.FIELDS)


def test_an_older_cache_with_no_field_list_is_not_reused(tmp_path):
    ids = ["NCT04280705"]
    old = {"studies": [{"protocolSection": {"identificationModule": {
        "nctId": "NCT04280705", "briefTitle": "old cache"}}}]}
    fresh = {"studies": [{"protocolSection": {"identificationModule": {
        "nctId": "NCT04280705", "briefTitle": "fetched"}}}]}
    bt.write_json_file(tmp_path / "ctgov_version.json", VERSION)
    # The shape written before the field list was recorded: ids and the answer only.
    bt.write_gzip_json(tmp_path / "ctgov" / "batch_00000.json.gz", {"ids": ids, "response": old})
    net = FakeNet([(200, fresh)])
    studies, _ = bt.fetch_all(ids, tmp_path, offline=False, fetcher=_fetcher(net))
    assert studies == fresh["studies"]
    assert len(net.urls) == 1
    assert _saved_batch(tmp_path)["fields"] == list(bt.FIELDS)

    # A file that records a hash and still has no field list does not match either.
    bt.write_gzip_json(tmp_path / "ctgov" / "batch_00000.json.gz",
                       {"ids": ids, "fields_sha256": "abc", "response": old})
    with pytest.raises(FileNotFoundError):
        bt.fetch_all(ids, tmp_path, offline=True, fetcher=_fetcher(FakeNet([])))
