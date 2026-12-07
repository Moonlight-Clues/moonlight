"""Ticket OT2a (MAIN 9). The 26.12 publish path on main, with no live change.

1. scripts/build_ot_copy.py: a 26.12 build is checked against the 26.12 reference
   (fixtures/ot_copy_p2/26.12/, cut from live 26.12, medicines kept by drug id), where proteins
   with the same live score count as one place (OT1's C2). A 26.09 build is checked against the
   26.09 reference exactly as before: rows in live order, every place exact.
2. scripts/build_trials.py reads the Open Targets release from a release input (--release),
   26.09 when none is given, so Monday's scheduled run builds exactly what it builds today.
   (Ticket OT2 moves the default to 26.12 with ot_pin.json, so the scheduled run still passes the guard.)
3. scripts/publish_trials.py release-guard: a scheduled run refuses a release that is not
   moonlight/ot_pin.json's; a run by hand that names its release is allowed.
4. .github/workflows/refresh-trials.yml takes the release input and runs the guard first.

Reads files only; no network.
"""

import importlib.util
import json
import pathlib
from unittest import mock

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIX = ROOT / "fixtures" / "ot_copy_p2"
TRIALS_WORKFLOW = ROOT / ".github" / "workflows" / "refresh-trials.yml"
COPY_WORKFLOW = ROOT / ".github" / "workflows" / "ot-copy.yml"
CUSHING = "MONDO_0018912"


def _script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ot = _script("build_ot_copy")
pub = _script("publish_trials")
bt = pub.build_trials


# ------------------------------------------------ 1. the copy's gates, 26.09 and 26.12

def test_tied_scores_count_as_one_place():
    live = [("A", 0.9), ("B", 0.5), ("C", 0.5), ("D", 0.1)]
    assert ot.same_order_with_ties(live, ["A", "C", "B", "D"])      # a tie, broken another way
    assert ot.same_order_with_ties(live, ["A", "B", "C", "D"])
    assert not ot.same_order_with_ties(live, ["B", "A", "C", "D"])  # a real swap
    assert not ot.same_order_with_ties(live, ["A", "B", "C", "E"])  # another set


def test_26_12_has_its_own_reference_and_26_09_keeps_its_own():
    assert ot.reference_dir("26.12") == FIX / "26.12"
    assert ot.reference_dir("26.09") == FIX
    assert ot.medicine_order(FIX / "26.12") == ot.BY_DRUG_ID
    assert ot.medicine_order(FIX) == ""
    top, drugs = ot.load_reference(FIX / "26.12")
    assert sorted(top) == sorted(ot.load_reference(FIX)[0])  # the same 11 diseases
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
    pages = [[row("CHEMBL9"), row("CHEMBL2")], [row("CHEMBL5")]]

    def post(url, body):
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


def _gate_db(tmp_path, release, change=None):
    """A copy of one release whose top-25 rows are that release's live ones, changed by change."""
    top, _ = ot.load_reference(ot.reference_dir(release))
    rows = []
    for disease_id, entry in sorted(top.items()):
        mine = [[t, s] for t, s, _ in entry["rows"]]
        if change:
            mine = change(disease_id, mine)
        rows += [(disease_id, n, t, s) for n, (t, s) in enumerate(mine, 1)]
    empty = ot.Sources(diseases=[], targets=[], drugs=[], warnings=[], mechanisms=[],
                       indications=[], clinical_targets=[], reports=[])
    path = tmp_path / f"{release}.sqlite"
    ot.fill_database(path, release, empty, rows, [], [], log=lambda line: None)
    return path


def _check(path, release, medicines):
    """gates() as the workflow's check step calls it: no reference handed in."""
    with mock.patch.object(ot, "disease_drug_rows", medicines):
        found, numbers = ot.gates(path, release)
    return {name: ok for name, ok, _ in found}, numbers


def _swap_tie(disease_id, first, second):
    def change(d, rows):
        if d == disease_id:
            ids = [t for t, _ in rows]
            i, j = ids.index(first), ids.index(second)
            rows[i], rows[j] = rows[j], rows[i]
        return rows
    return change


ALL_PASS = {"opens": True, "top25_set": True, "top25_order": True, "scores": True,
            "medicines": True, "size": True}


def test_a_26_09_build_still_passes_its_26_09_gates_with_exact_order(tmp_path):
    _, drugs = ot.load_reference(FIX)
    in_live_order = lambda con, d: drugs[d]  # noqa: E731
    passed, numbers = _check(_gate_db(tmp_path, "26.09"), "26.09", in_live_order)
    assert passed == ALL_PASS
    assert numbers["top25_same_order"] == 11 and numbers["medicines_identical"] == 11
    # 26.09's comparison stays exact: two proteins with the same live score, swapped, are out of order.
    tie = _swap_tie(CUSHING, "ENSG00000171720", "ENSG00000196591")
    _, numbers = _check(_gate_db(tmp_path, "26.09", tie), "26.09", in_live_order)
    assert numbers["top25_same_order"] == 10
    # ...and its medicine rows are compared in live order, not by drug id.
    by_id = lambda con, d: ot.by_drug_id(drugs[d])  # noqa: E731
    _, numbers = _check(_gate_db(tmp_path, "26.09"), "26.09", by_id)
    assert numbers["medicines_identical"] < 11


def test_a_26_12_build_is_checked_against_the_26_12_reference(tmp_path):
    top12, drugs12 = ot.load_reference(FIX / "26.12")
    # The copy gives its rows in its own order (ascending clinical_indication id), not by drug id.
    copy_order = lambda con, d: list(reversed(drugs12[d]))  # noqa: E731
    passed, numbers = _check(_gate_db(tmp_path, "26.12"), "26.12", copy_order)
    assert passed == ALL_PASS
    assert numbers["medicines_identical"] == 11
    for disease_id, entry in numbers["diseases"].items():
        assert entry["medicine_rows_live"] == len(drugs12[disease_id])
        assert entry["name"] == top12[disease_id]["name"]
    # Two proteins with the same live 26.12 score count as one place (OT1's C2).
    tie = _swap_tie(CUSHING, "ENSG00000278195", "ENSG00000139874")
    passed, numbers = _check(_gate_db(tmp_path, "26.12", tie), "26.12", copy_order)
    assert passed == ALL_PASS and numbers["top25_same_order"] == 11
    assert numbers["diseases"][CUSHING]["top25_exactly_same_order"] is False
    # A 26.12 copy checked against 26.09's answers would not pass: the reference really is 26.12's.
    with mock.patch.object(ot, "reference_dir", lambda release: FIX):
        passed, _ = _check(_gate_db(tmp_path, "26.12"), "26.12", copy_order)
    assert not passed["medicines"]


# ------------------------------------------------ 2. build_trials reads its release from an input

@pytest.fixture
def release_restored(monkeypatch):
    for name in ("OT_RELEASE", "OT_SOURCE", "OT_DISEASE_SOURCE"):
        monkeypatch.setattr(bt, name, getattr(bt, name))


def test_build_trials_defaults_to_the_pinned_release():  # ticket OT2: 26.12, as ot_pin.json pins
    assert bt.DEFAULT_OT_RELEASE == "26.12"
    assert bt.OT_RELEASE == "26.12"
    assert bt.OT_SOURCE == ("https://ftp.ebi.ac.uk/pub/databases/opentargets/platform/26.12/"
                            "output/clinical_report/00000000.parquet")
    assert bt.OT_DISEASE_SOURCE == ("https://ftp.ebi.ac.uk/pub/databases/opentargets/platform/26.12/"
                                    "output/disease/00000000.parquet")


def test_the_release_input_names_the_files_read(release_restored):
    bt.use_release("26.12")
    assert bt.OT_RELEASE == "26.12"
    assert bt.OT_SOURCE == ("https://ftp.ebi.ac.uk/pub/databases/opentargets/platform/26.12/"
                            "output/clinical_report/00000000.parquet")
    assert bt.OT_DISEASE_SOURCE == ("https://ftp.ebi.ac.uk/pub/databases/opentargets/platform/26.12/"
                                    "output/disease/00000000.parquet")
    for bad in ("26.1", "latest", "26.12/../x", ""):
        with pytest.raises(ValueError):
            bt.use_release(bad)
    assert bt.OT_RELEASE == "26.12"


def test_build_trials_main_takes_release_and_defaults_to_26_12(release_restored, tmp_path):  # OT2
    seen = []

    def stop(cache, parquet):
        seen.append(bt.OT_RELEASE)
        raise SystemExit(0)
    with mock.patch.object(bt, "ot_ids", stop):
        with pytest.raises(SystemExit):
            bt.main(["--cache", str(tmp_path)])
        with pytest.raises(SystemExit):
            bt.main(["--cache", str(tmp_path), "--release", "26.09"])
    assert seen == ["26.12", "26.09"]  # ticket OT2: the default is 26.12


def test_download_reads_the_release_asked_for(release_restored, tmp_path):
    asked = []

    def fake_download(out, url=None, **kwargs):
        asked.append(url)
        return 1
    with mock.patch.object(pub, "download", fake_download):
        assert pub.main(["download", "--out", str(tmp_path / "a")]) == 0
        assert pub.main(["download", "--what", "diseases", "--release", "26.09",
                         "--out", str(tmp_path / "b")]) == 0
    # Ticket OT2: the default is 26.12; a release named by hand is read.
    assert asked == ["https://ftp.ebi.ac.uk/pub/databases/opentargets/platform/26.12/"
                     "output/clinical_report/00000000.parquet",
                     "https://ftp.ebi.ac.uk/pub/databases/opentargets/platform/26.09/"
                     "output/disease/00000000.parquet"]


# ------------------------------------------------ 3. the release guard

def _pin(tmp_path, release):
    path = tmp_path / f"ot_pin_{release}.json"
    path.write_text(json.dumps({"bucket": "b", "path": f"ot/{release}/moonlight_ot.sqlite",
                                "sha256": "0" * 64, "bytes": 1, "release": release}), encoding="utf-8")
    return path


def test_the_same_release_passes(tmp_path):
    assert pub.release_guard("26.09", _pin(tmp_path, "26.09")) is None


def test_a_different_release_is_refused_with_a_plain_message(tmp_path):
    message = pub.release_guard("26.12", _pin(tmp_path, "26.09"))
    assert message == ("Not published: the trials build reads Open Targets 26.12, but moonlight/ot_pin.json "
                       "pins the copy of Open Targets 26.09. Publish the 26.12 copy and update ot_pin.json "
                       "first, or build the trials from 26.09.")


def test_a_missing_or_unreadable_pin_is_refused(tmp_path):
    assert "could not read" in pub.release_guard("26.09", tmp_path / "nothing.json")
    broken = tmp_path / "broken.json"
    broken.write_text("{", encoding="utf-8")
    assert "could not read" in pub.release_guard("26.09", broken)


def test_the_scheduled_path_refuses_a_mismatched_release(tmp_path, capsys):
    assert pub.main(["release-guard", "--pin", str(_pin(tmp_path, "26.09")), "--release", "26.12"]) == 1
    assert "Not published" in capsys.readouterr().out
    assert pub.main(["release-guard", "--pin", str(_pin(tmp_path, "26.09")), "--release", "26.09"]) == 0


def test_the_scheduled_path_reads_build_trials_default_and_the_repo_pin(monkeypatch, tmp_path):
    monkeypatch.setattr(pub, "OT_PIN", _pin(tmp_path, "26.12"))
    assert pub.main(["release-guard"]) == 0  # ticket OT2: the default 26.12 and the pin agree
    monkeypatch.setattr(pub, "OT_PIN", _pin(tmp_path, "26.09"))
    assert pub.main(["release-guard"]) == 1


def test_the_manual_path_with_release_26_12_is_allowed(tmp_path, capsys):
    assert pub.main(["release-guard", "--pin", str(_pin(tmp_path, "26.09")),
                     "--release", "26.12", "--by-hand"]) == 0
    out = capsys.readouterr().out
    assert "26.12" in out and "26.09" in out and "pin" in out
    # By hand still needs a release that is named, and a readable pin.
    assert pub.main(["release-guard", "--pin", str(tmp_path / "nothing.json"),
                     "--release", "26.12", "--by-hand"]) == 1
    with pytest.raises(SystemExit):
        pub.main(["release-guard", "--pin", str(_pin(tmp_path, "26.09")), "--by-hand"])


def test_the_committed_pin_is_the_build_s_default_release():  # ticket OT2: both 26.12
    pin = json.loads((ROOT / "moonlight" / "ot_pin.json").read_text(encoding="utf-8"))
    assert pin["release"] == "26.12" == bt.OT_RELEASE


# ------------------------------------------------ 4. the workflows

def test_refresh_trials_takes_a_release_and_runs_the_guard_before_downloading():
    text = TRIALS_WORKFLOW.read_text(encoding="utf-8")
    assert 'cron: "17 3 * * 1"' in text
    head = text[text.index("workflow_dispatch:"):text.index("permissions:")]
    assert "release:" in head and 'default: ""' in head[head.index("release:"):]
    # Only a run by hand can name a release; a scheduled run passes none (build_trials' 26.09).
    assert ("OT_RELEASE: ${{ github.event_name == 'workflow_dispatch' && inputs.release || '' }}"
            in text)
    guard = text.index("python3 scripts/publish_trials.py release-guard")
    assert guard < text.index("python3 scripts/publish_trials.py download")
    step = text[text.rindex("- name:", 0, guard):text.index("- name:", guard)]
    assert "if:" not in step  # every run, scheduled or by hand
    assert '--by-hand' in step and '[ -n "$OT_RELEASE" ]' in step
    # The download and build lines are main's, unchanged: they read OT_RELEASE from the job's env.
    for line in ('run: python3 scripts/publish_trials.py download --out "$WORK/clinical_report.parquet"\n',
                 'run: python3 scripts/publish_trials.py download --what diseases --out "$WORK/disease.parquet"\n',
                 "python3 scripts/build_trials.py \\\n"):
        assert line in text


def test_the_scripts_read_the_job_s_release_when_none_is_passed(release_restored, monkeypatch, tmp_path):
    seen, asked = [], []

    def stop(cache, parquet):
        seen.append(bt.OT_RELEASE)
        raise SystemExit(0)

    def fake_download(out, url=None, **kwargs):
        asked.append(url)
        return 1
    for value, expected in (("", "26.12"), ("26.09", "26.09")):  # ticket OT2: the default is 26.12
        monkeypatch.setenv("OT_RELEASE", value)
        with mock.patch.object(bt, "ot_ids", stop), pytest.raises(SystemExit):
            bt.main(["--cache", str(tmp_path)])
        with mock.patch.object(pub, "download", fake_download):
            assert pub.main(["download", "--what", "diseases", "--out", str(tmp_path / "d")]) == 0
        bt.use_release("26.12")
    assert seen == ["26.12", "26.09"]
    assert [u.split("/platform/")[1][:5] for u in asked] == ["26.12", "26.09"]


def test_ot_copy_already_takes_its_release_by_hand_only():
    text = COPY_WORKFLOW.read_text(encoding="utf-8")
    assert "schedule:" not in text
    assert "release:" in text and "required: true" in text
