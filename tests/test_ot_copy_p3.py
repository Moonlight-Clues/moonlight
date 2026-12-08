"""Ticket P3: pages read Moonlight's own Open Targets copy (Kashish's decision A,
3 Dec 2026): when the copy and live disagree, pages show the copy; live is
asked only when the copy is missing or does not hold the disease.

No network. The copy here is a small one built at test time from
fixtures/ot_copy_p2/small_26_09.json (Cushing syndrome's medicine list, cut
from the 26.09 files by P2) with P2's own fill_database, plus Cushing's top 25
from the live answers saved by 3.36 (fixtures/ot_copy_p2/live_top25.json).
"""

import gzip
import importlib.util
import json
import logging
import hashlib
import pathlib
import subprocess
import threading
from unittest import mock

import pytest
from fastapi.testclient import TestClient

from moonlight import api, engine, fetch, ot_copy
from moonlight.records import Disease, Target

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIX = ROOT / "fixtures" / "ot_copy_p2"
# Cut from the published 26.09 copy (sha256 866512b0...) by scripts/ot_copy_proof.py cut, gzipped.
PROOF_CUT = ROOT / "tests" / "fixtures" / "ot_copy_p3" / "proof_26_09.sqlite.gz"
CUSHING = Disease(id="MONDO_0018912", name="Cushing syndrome")
NOT_IN_COPY = Disease(id="MONDO_0015924", name="pulmonary arterial hypertension")
NR3C1 = "ENSG00000113580"  # in Cushing's top 25; mifepristone acts on it (small_26_09 mechanisms)


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


P2 = _load("build_ot_copy")
PROOF = _load("ot_copy_proof")


def build_small_copy(path: pathlib.Path) -> pathlib.Path:
    """P2's fill_database on small_26_09.json, with Cushing's live top 25.
    The proteins' clinical rows come from small_26_09's own mechanisms; their
    reports are the medicine's Cushing reports. Proteins get test labels."""
    small = json.loads((FIX / "small_26_09.json").read_text())
    top = json.loads((FIX / "live_top25.json").read_text())[CUSHING.id]["rows"]
    tops = [t for t, _, _ in top]
    reports_of = {r[1]: r[4] for r in small["indications"]}
    clinical, n = [], 0
    for chembl_ids, _action, targets in small["mechanisms"]:
        for drug in chembl_ids:
            for target in targets:
                if target in tops:
                    n += 1
                    clinical.append((f"ct-{n:03d}", drug, target, reports_of.get(drug, [])))
    tables = {name: [tuple(r) for r in small[name]] for name in
              ("diseases", "drugs", "warnings", "mechanisms", "indications", "reports")}
    tables["targets"] = [(t, f"TEST{i:02d}", f"test protein {i}", [f"test sentence {i}"])
                         for i, t in enumerate(tops, 1)]
    tables["clinical_targets"] = clinical
    P2.fill_database(path, "26.09", P2.Sources(**tables),
                     [(CUSHING.id, rank, t, s) for rank, (t, s, _) in enumerate(top, 1)],
                     [(CUSHING.id, t, k, v) for t, _, kinds in top for k, v in kinds.items()],
                     [(CUSHING.id, 4321)], log=lambda line: None)
    return path


@pytest.fixture(scope="module")
def small_copy(tmp_path_factory):
    return build_small_copy(tmp_path_factory.mktemp("ot") / "moonlight_ot.sqlite")


@pytest.fixture
def copy_on(small_copy, monkeypatch):
    monkeypatch.setenv(ot_copy.FILE_ENV, str(small_copy))
    ot_copy.forget()
    yield small_copy
    ot_copy.forget()


@pytest.fixture
def no_copy(tmp_path, monkeypatch):
    monkeypatch.setenv(ot_copy.FILE_ENV, str(tmp_path / "not-there.sqlite"))
    ot_copy.forget()
    yield
    ot_copy.forget()


def _no_live(body):
    raise AssertionError(f"asked live: {body['query'][:60]!r}")


def _reference_for(disease_id):
    top, drugs = P2.load_reference()
    return {disease_id: top[disease_id]}, {disease_id: drugs[disease_id]}


# --------------------------------------------------------- the EXAMPLE

def test_cushing_page_from_the_copy_equals_the_saved_live_answers(copy_on, monkeypatch):
    # EXAMPLE (decision A): Cushing syndrome is in the copy. Its proteins,
    # scores, evidence kinds and its own medicine list come from the copy,
    # without a single live question, and equal the live answers saved by
    # 3.36 when both are read by the same fetch.py functions.
    monkeypatch.setattr(fetch, "_post_json", _no_live)
    with fetch.page(CUSHING.id) as source:
        assert source == fetch.COPY
        copy = PROOF.page_data(CUSHING)
    top, drugs = _reference_for(CUSHING.id)
    monkeypatch.undo()
    live = PROOF.from_live(CUSHING, top, drugs)
    entry = PROOF.compare(copy, live)
    assert entry["top25_same_set"] and entry["top25_same_order"]
    assert entry["scores_within_1e-4"] == 25
    assert entry["kind_scores_within_1e-4"] == entry["kind_scores_compared"] > 25
    assert entry["medicines_identical"] and entry["medicine_rows_copy"] == 14
    assert [m.medicine.name for m in copy["listed"]] == [m.medicine.name for m in live["listed"]]


def test_proteins_from_the_copy_carry_its_labels_areas_and_count(copy_on, monkeypatch):
    monkeypatch.setattr(fetch, "_post_json", _no_live)
    with fetch.page(CUSHING.id):
        targets = fetch.fetch_targets(CUSHING, 25)
    assert len(targets) == 25 and targets[0].id == "ENSG00000140691"
    assert targets[0].symbol == "TEST01" and targets[0].function_texts == ("test sentence 1",)
    assert targets[0].disease_areas == ("MONDO_0005151",)  # Cushing's therapeutic area in the cut
    assert [t.score for t in targets] == sorted((t.score for t in targets), reverse=True)
    data = ot_copy.current().targets(CUSHING.id)
    assert data["disease"]["associatedTargets"]["count"] == 4321


def test_medicines_on_a_protein_come_from_the_copy(copy_on, monkeypatch):
    monkeypatch.setattr(fetch, "_post_json", _no_live)
    target = Target(id=NR3C1, symbol="TEST06", name="test protein 6", score=0.5)
    with fetch.page(CUSHING.id):
        paths = fetch.fetch_paths(CUSHING, target)
    by_name = {p.medicine.name: p for p in paths}
    mifepristone = by_name["MIFEPRISTONE"]
    assert tuple(mifepristone.action_types) == ("ANTAGONIST",)
    assert mifepristone.medicine.forms[0].disease_stage == "APPROVAL"  # its Cushing row
    assert mifepristone.medicine.forms[0].withdrawn is False  # Black Box only
    assert mifepristone.sources[0].startswith("https://dailymed.nlm.nih.gov/")
    assert set(by_name) >= {"PREDNISOLONE", "RELACORILANT"}


# ---------------------------------------------------- live when not held

def test_a_disease_not_in_the_copy_goes_live_and_is_logged_once(copy_on, monkeypatch, caplog):
    asked = []

    def live(body):
        asked.append(body["query"])
        return PROOF.live_answer(body, *P2.load_reference())
    monkeypatch.setattr(fetch, "_post_json", live)
    with caplog.at_level(logging.WARNING, logger="moonlight.ot_copy"):
        for _ in range(2):
            with fetch.page(NOT_IN_COPY.id) as source:
                assert source == fetch.LIVE
                targets = fetch.fetch_targets(NOT_IN_COPY, 25)
                listed = fetch.fetch_listed_medicines(NOT_IN_COPY)
    assert asked == [fetch.TARGETS_QUERY, fetch.DISEASE_DRUGS_QUERY] * 2
    assert len(targets) == 25 and len(listed) > 0
    said = [r.getMessage() for r in caplog.records if NOT_IN_COPY.id in r.getMessage()]
    assert said == [f"{NOT_IN_COPY.id} is not in Moonlight's Open Targets copy 26.09: its page is asked live."]


def test_no_copy_file_means_everything_live_as_today(no_copy, monkeypatch, caplog):
    asked = []
    monkeypatch.setattr(fetch, "_post_json",
                        lambda body: asked.append(body["query"]) or PROOF.live_answer(body, *P2.load_reference()))
    with caplog.at_level(logging.WARNING, logger="moonlight.ot_copy"):
        for _ in range(2):
            with fetch.page(CUSHING.id) as source:
                assert source == fetch.LIVE
                fetch.fetch_targets(CUSHING, 25)
    assert asked == [fetch.TARGETS_QUERY] * 2
    assert ot_copy.release() is None
    missing = [r for r in caplog.records if "is not at" in r.getMessage()]
    assert len(missing) == 1


# -------------------------------------------------------- never mixed

def test_a_copy_page_never_asks_live_for_a_neighbour(copy_on, monkeypatch):
    # Cushing's page is drawn from the copy. A parent the copy does not hold
    # is "not known" there, as the copy's release says: it is not asked live.
    monkeypatch.setattr(fetch, "_post_json", _no_live)
    stranger = Disease(id="MONDO_9999999", name="not in this release")
    with fetch.page(CUSHING.id):
        assert fetch.fetch_approved(stranger) == []
        assert fetch.fetch_withdrawn(stranger) == []


def test_a_live_page_asks_live_even_for_a_neighbour_the_copy_holds(copy_on, monkeypatch):
    asked = []

    def live(body):
        asked.append(body["variables"]["diseaseId"])
        return PROOF.live_answer(body, *P2.load_reference())
    monkeypatch.setattr(fetch, "_post_json", live)
    with fetch.page(NOT_IN_COPY.id):
        fetch.fetch_approved(CUSHING)  # Cushing is in the copy, but this page is live
    assert asked == [CUSHING.id]


def test_lanes_carry_the_page_choice_into_their_threads(copy_on):
    seen = []
    with fetch.page(CUSHING.id):
        engine._in_lanes(6, lambda n: seen.append((fetch.page_source(), threading.get_ident())))
    assert [source for source, _ in seen] == [fetch.COPY] * 6
    assert fetch.page_source() is None  # outside a page again


# ---------------------------------------------------------- the API

def _api_live_only_for_disease_and_family(body):
    # The disease record and its family are still asked live (the ticket).
    if body["query"] == fetch.DISEASE_QUERY:
        return {"data": {"disease": {"id": CUSHING.id, "name": CUSHING.name, "description": "",
                                     "synonyms": []}}}
    if body["query"] == fetch.FAMILY_QUERY:
        return {"data": {"disease": {"id": CUSHING.id, "name": CUSHING.name,
                                     "parents": [], "children": []}}}
    return _no_live(body)


def test_the_page_and_api_version_say_the_copys_release(copy_on, monkeypatch):
    monkeypatch.setattr(fetch, "_post_json", _api_live_only_for_disease_and_family)
    client = TestClient(api.app)
    answer = client.get("/api/clues", params={"disease_id": CUSHING.id}).json()
    assert answer["release"] == "26.09"
    assert answer["approved"]  # Cushing's own approved list, from the copy
    version = client.get("/api/version").json()
    assert set(version) == {"fingerprint", "revision", "paper_url", "data_url", "release"}  # data_url: ticket FTR2
    assert version["release"] == "26.09"


def test_with_no_copy_the_api_answers_as_before(no_copy):
    client = TestClient(api.app)
    version = client.get("/api/version").json()
    assert set(version) == {"fingerprint", "revision", "paper_url", "data_url", "release"}  # data_url: ticket FTR2
    assert version["release"] == fetch.remembered_version()


def test_the_page_shows_the_pages_own_release_in_the_existing_line():
    page = (ROOT / "web" / "index.html").read_text()
    assert page.count('"Data: Open Targets release "') == 1  # the same words, the same place
    assert "const shown = pageRelease || openTargetsRelease;" in page
    assert "pageRelease = typeof data.release === \"string\"" in page


# ------------------------------------------------- the proof, 11 diseases

def test_the_11_diseases_from_the_copy_equal_the_saved_live_answers(tmp_path):
    # Ticket P3, item 5: for the 11 diseases of fixtures/ot_copy_p2, the page
    # data drawn from the copy equals the saved live answers within P2's gates.
    cut = tmp_path / "proof_26_09.sqlite"
    cut.write_bytes(gzip.decompress(PROOF_CUT.read_bytes()))
    result = PROOF.proof(cut)
    assert result["gates"] == {"top25_set": True, "top25_order": True, "scores": True, "medicines": True}
    assert result["totals"]["top25_same_set"] == 11
    assert result["totals"]["top25_same_order"] >= 10
    assert result["totals"]["scores_within_1e-4"] >= 270
    assert result["totals"]["medicines_identical"] == 11
    assert result["totals"]["scores_within_1e-4"] == 274  # as P2's manifest for 26.09 says


# ----------------------------------------------- CL1: a published release is never replaced

def _release_files(tmp_path):
    db = tmp_path / "moonlight_ot.sqlite"
    db.write_bytes(b"pretend database")
    man = tmp_path / "manifest.json"
    man.write_text(json.dumps({"release": "26.09", "sha256": hashlib.sha256(b"pretend database").hexdigest(),
                               "gates": {"opens": {"passed": True, "read": ""}}}))
    return db, man


def _refused(args):
    if "--if-generation-match=0" in args:
        raise subprocess.CalledProcessError(
            1, ["gcloud", *args],
            stderr="ERROR: HTTPError 412: At least one of the pre-conditions you specified did not hold.")


def test_each_release_object_copy_carries_if_generation_match_0(tmp_path):
    db, man = _release_files(tmp_path)
    calls = []
    P2.upload(db, man, "a-bucket", "26.09", gcloud=calls.append)
    assert [c[-1] for c in calls] == ["gs://a-bucket/ot/26.09/moonlight_ot.sqlite",
                                      "gs://a-bucket/ot/26.09/manifest.json"]
    assert all("--if-generation-match=0" in c for c in calls)


def test_a_refused_database_copy_means_the_manifest_is_never_uploaded(tmp_path):
    db, man = _release_files(tmp_path)
    calls = []
    def gcloud(args):
        calls.append(args)
        _refused(args)
    with pytest.raises(RuntimeError) as error:
        P2.upload(db, man, "a-bucket", "26.09", gcloud=gcloud)
    assert "gs://a-bucket/ot/26.09/moonlight_ot.sqlite" in str(error.value)
    assert "already exists" in str(error.value) and "412" in str(error.value)
    assert len(calls) == 1 and not any("manifest.json" in a for c in calls for a in c)


def test_a_refused_manifest_copy_stops_with_its_path_named(tmp_path):
    db, man = _release_files(tmp_path)
    def gcloud(args):
        if args[-1].endswith("manifest.json"):
            _refused(args)
    with pytest.raises(RuntimeError, match="ot/26.09/manifest.json"):
        P2.upload(db, man, "a-bucket", "26.09", gcloud=gcloud)


def test_main_prints_a_plain_error_and_exits_1_when_the_release_is_already_there(tmp_path, capsys):
    db, man = _release_files(tmp_path)
    with mock.patch.object(P2, "run_gcloud", _refused):
        code = P2.main(["upload", "--release", "26.09", "--file", str(db),
                        "--manifest", str(man), "--bucket", "a-bucket"])
    assert code == 1
    assert "already exists" in capsys.readouterr().err
