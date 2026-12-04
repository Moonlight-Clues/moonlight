"""Ticket P2: scripts/build_ot_copy.py, Moonlight's own copy of one Open
Targets release (download, build, check, publish) and its workflow.

No network, no download, no gcloud, no duckdb: the four outside calls
(http_get, http_head_size, curl_resume, run_gcloud) are replaced, and the
build is fed small fixtures cut from the 26.09 files of STUDY_3_38
(fixtures/ot_copy_p2/small_26_09.json). The score SQL runs here in Python's
own sqlite3; the build runs the same text in DuckDB.
"""

import gzip
import hashlib
import importlib.util
import json
import pathlib
import sqlite3
from unittest import mock

import pytest

from moonlight import fetch

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "ot-copy.yml"
FIX = ROOT / "fixtures" / "ot_copy_p2"
CUSHING = "MONDO_0018912"


def _load():
    spec = importlib.util.spec_from_file_location("build_ot_copy", ROOT / "scripts" / "build_ot_copy.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ot = _load()
REAL_CURL_RESUME = ot.curl_resume  # kept before the fixture below replaces it


def _no_network(*args, **kwargs):
    raise AssertionError(f"network used: {args}")


@pytest.fixture(autouse=True)
def _outside_calls_blocked():
    with mock.patch.object(ot, "http_get", _no_network), \
            mock.patch.object(ot, "http_head_size", _no_network), \
            mock.patch.object(ot, "curl_resume", _no_network), \
            mock.patch.object(ot, "run_gcloud", _no_network):
        yield


def _no_sleep(_seconds):
    return None


# ------------------------------------------------------------------ version

def _croissant(version):
    return json.dumps({"version": version, "datePublished": "2026-09-18"}).encode()


def test_version_must_equal_the_release_asked_for(tmp_path):
    def get(url):
        assert url == "https://ftp.ebi.ac.uk/pub/databases/opentargets/platform/26.09/croissant.json"
        return 200, _croissant("26.09")
    assert ot.release_version("26.09", tmp_path, get=get, sleep=_no_sleep) == "26.09"


def test_a_different_version_stops(tmp_path):
    with pytest.raises(RuntimeError, match="not '26.09'"):
        ot.release_version("26.09", tmp_path, get=lambda url: (200, _croissant("26.06")), sleep=_no_sleep)


def test_version_retries_a_dropped_connection_but_not_a_404(tmp_path):
    answers = iter([(0, b"reset"), (503, b"busy"), (200, _croissant("26.09"))])
    assert ot.release_version("26.09", tmp_path, get=lambda url: next(answers), sleep=_no_sleep) == "26.09"
    with pytest.raises(RuntimeError, match="404"):
        ot.release_version("26.09", tmp_path, get=lambda url: (404, b"no"), sleep=_no_sleep)


# ----------------------------------------------------------------- download

class FakeServer:
    """A release folder: files -> bytes. The checksum list is built from them
    (so it is right) unless a test spoils it."""

    def __init__(self, files, sums=None, sizes=None):
        self.files = files
        self.sums = sums or {p: hashlib.sha1(b).hexdigest() for p, b in files.items()}
        self.sizes = sizes or {}
        self.fetched = []
        self.base = "https://ftp.ebi.ac.uk/pub/databases/opentargets/platform/26.09/"

    def integrity_text(self):
        return "".join(f"{d}  ./{p}\n" for p, d in self.sums.items()).encode()

    def get(self, url):
        name = url[len(self.base):]
        text = self.integrity_text()
        if name == "release_data_integrity":
            return 200, text
        if name == "release_data_integrity.sha1":
            return 200, f"{hashlib.sha1(text).hexdigest()}  release_data_integrity\n".encode()
        return 404, b""

    def head(self, url):
        name = url[len(self.base):]
        return self.sizes.get(name, len(self.files[name]))

    def fetch(self, url, part):
        name = url[len(self.base):]
        self.fetched.append(name)
        have = part.read_bytes() if part.exists() else b""
        part.write_bytes(have + self.files[name][len(have):])  # resumes like curl -C -


def _release_files():
    files = {}
    for n, dataset in enumerate(ot.DATASETS):
        files[f"{dataset}/part-{n}.parquet"] = f"rows of {dataset}".encode() * 3
        files[f"{dataset}/_SUCCESS"] = b""
    files["view/association_otf/part-99.parquet"] = b"more evidence rows"
    files["output/evidence_europepmc/part-0.parquet"] = b"not needed"
    return files


def test_download_takes_every_file_of_the_9_datasets_one_at_a_time(tmp_path):
    server = FakeServer(_release_files())
    record = ot.download("26.09", tmp_path, get=server.get, head=server.head, fetch=server.fetch,
                         sleep=_no_sleep, log=lambda line: None)
    assert list(record) == list(ot.DATASETS)
    assert record["view/association_otf"]["files"] == 2
    assert "output/evidence_europepmc/part-0.parquet" not in server.fetched
    assert not any(name.endswith("_SUCCESS") for name in server.fetched)
    assert len(server.fetched) == 10
    for name in server.fetched:
        assert (tmp_path / name).read_bytes() == server.files[name]
    assert not list(tmp_path.rglob("*.part"))
    # A second run keeps what is there and right: nothing is fetched again.
    server.fetched.clear()
    ot.download("26.09", tmp_path, get=server.get, head=server.head, fetch=server.fetch,
                sleep=_no_sleep, log=lambda line: None)
    assert server.fetched == []


def test_download_resumes_a_half_finished_file(tmp_path):
    server = FakeServer(_release_files())
    name = "output/disease/part-0.parquet"
    part = tmp_path / (name + ".part")
    part.parent.mkdir(parents=True)
    part.write_bytes(server.files[name][:5])
    ot.download("26.09", tmp_path, get=server.get, head=server.head, fetch=server.fetch,
                sleep=_no_sleep, log=lambda line: None)
    assert (tmp_path / name).read_bytes() == server.files[name]


def test_a_failed_checksum_stops(tmp_path):
    files = _release_files()
    sums = {p: hashlib.sha1(b).hexdigest() for p, b in files.items()}
    sums["output/drug_warning/part-7.parquet"] = "0" * 40
    server = FakeServer(files, sums=sums)
    with pytest.raises(RuntimeError, match="checksum does not match.*stop and ask"):
        ot.download("26.09", tmp_path, get=server.get, head=server.head, fetch=server.fetch,
                    sleep=_no_sleep, log=lambda line: None)
    assert not (tmp_path / "output/drug_warning/part-7.parquet").exists()


def test_a_wrong_size_stops(tmp_path):
    server = FakeServer(_release_files(), sizes={"output/target/part-1.parquet": 3})
    with pytest.raises(RuntimeError, match="the server says 3"):
        ot.download("26.09", tmp_path, get=server.get, head=server.head, fetch=server.fetch,
                    sleep=_no_sleep, log=lambda line: None)


def test_a_dataset_missing_from_the_release_stops(tmp_path):
    files = {p: b for p, b in _release_files().items() if not p.startswith("output/clinical_target/")}
    server = FakeServer(files)
    with pytest.raises(RuntimeError, match="output/clinical_target is not in release_data_integrity"):
        ot.download("26.09", tmp_path, get=server.get, head=server.head, fetch=server.fetch,
                    sleep=_no_sleep, log=lambda line: None)


def test_the_checksum_list_must_match_its_own_sha1(tmp_path):
    server = FakeServer(_release_files())

    def get(url):
        if url.endswith(".sha1"):
            return 200, b"0000000000000000000000000000000000000000  release_data_integrity\n"
        return server.get(url)
    with pytest.raises(RuntimeError, match="does not match release_data_integrity.sha1"):
        ot.download("26.09", tmp_path, get=get, head=server.head, fetch=server.fetch,
                    sleep=_no_sleep, log=lambda line: None)


def test_parse_integrity_reads_the_release_format():
    text = ("27e5ba062a8c987320a637815b86d3ef4973da97  ./output/disease/00000000.parquet\n"
            "da39a3ee5e6b4b0d3255bfef95601890afd80709  ./output/target/_SUCCESS\n")
    assert ot.parse_integrity(text) == {
        "output/disease/00000000.parquet": "27e5ba062a8c987320a637815b86d3ef4973da97",
        "output/target/_SUCCESS": "da39a3ee5e6b4b0d3255bfef95601890afd80709"}


# ------------------------------------------------------------------- scores

H = 1.6449340668482264  # pi^2 / 6


def _score(rows):
    """Run the build's score SQL in sqlite3 over evidence rows
    (root, target, datasource, datatype, rowScore)."""
    con = sqlite3.connect(":memory:")
    ot.prepare_score_tables(con)
    con.execute("create table evidence (root text, targetId text, datasourceId text, "
                "datatypeId text, rowScore real)")
    con.executemany("insert into evidence values (?, ?, ?, ?, ?)", rows)
    return ot.score_batch(con)


def test_hand_worked_example_overall_and_kind_scores():
    # One disease, one protein, three data sources:
    #   europepmc (literature), rows 1.0 and 0.5:  (1.0 + 0.5/4) / H = 0.683917
    #   gwas_credible_sets (genetic_association), row 0.8:  0.8 / H = 0.486342
    #   gene_burden (genetic_association), row 0.4:         0.4 / H = 0.243171
    # Overall: weights from the Open Targets page (europepmc 0.2, others 1):
    #   0.486342, 0.243171, 0.683917 * 0.2 = 0.136783, high to low:
    #   (0.486342 + 0.243171/4 + 0.136783/9) / H = 0.341857
    # Kinds (no weights): literature 0.683917;
    #   genetic_association (0.486342 + 0.243171/4) / (1 + 1/4) = 0.437708
    ranked, kinds, counts = _score([
        ("D", "T", "europepmc", "literature", 1.0),
        ("D", "T", "europepmc", "literature", 0.5),
        ("D", "T", "gwas_credible_sets", "genetic_association", 0.8),
        ("D", "T", "gene_burden", "genetic_association", 0.4)])
    epmc, gwas, burden = (1.0 + 0.5 / 4) / H, 0.8 / H, 0.4 / H
    overall = (gwas + burden / 4 + 0.2 * epmc / 9) / H
    assert ranked == [("D", 1, "T", pytest.approx(overall, abs=1e-12))]
    assert round(overall, 6) == 0.341857
    assert dict(((k, s) for _, _, k, s in kinds)) == {
        "literature": pytest.approx(epmc, abs=1e-12),
        "genetic_association": pytest.approx((gwas + burden / 4) / 1.25, abs=1e-12)}
    assert counts == [("D", 1)]


def test_kind_scores_follow_the_rule_fetch_py_already_uses():
    rows = [("D", "T", "europepmc", "literature", 0.9),
            ("D", "T", "gwas_credible_sets", "genetic_association", 0.7),
            ("D", "T", "gwas_credible_sets", "genetic_association", 0.6),
            ("D", "T", "gene_burden", "genetic_association", 0.3),
            ("D", "T", "eva", "genetic_association", 0.95),
            ("D", "T", "chembl", "clinical", 0.99)]
    _, kinds, _ = _score(rows)
    # The data source scores, made the same way, handed to fetch.py's rule.
    sources = {"europepmc": 0.9 / H, "gwas_credible_sets": (0.7 + 0.6 / 4) / H,
               "gene_burden": 0.3 / H, "eva": 0.95 / H, "chembl": 0.99 / H}
    kind_of = {"europepmc": "literature", "gwas_credible_sets": "genetic_association",
               "gene_burden": "genetic_association", "eva": "genetic_association",
               "chembl": "clinical"}
    expected = dict(fetch.kind_scores_from_sources(sources, kind_of))
    assert {k: s for _, _, k, s in kinds} == pytest.approx(expected, abs=1e-12)


def test_top_25_only_highest_first_ties_by_protein_id():
    rows = [("D", f"T{n:02d}", "chembl", "clinical", n / 40) for n in range(1, 31)]
    rows.append(("D", "T00b", "chembl", "clinical", 30 / 40))  # ties with T30
    ranked, kinds, counts = _score(rows)
    assert [t for _, _, t, _ in ranked][:3] == ["T00b", "T30", "T29"]
    assert [r for _, r, _, _ in ranked] == list(range(1, 26))
    assert counts == [("D", 31)]
    assert {t for _, t, _, _ in kinds} == {t for _, _, t, _ in ranked}


def test_batches_keep_each_group_near_the_limit():
    assert ot.batches({"a": 5, "b": 5, "c": 20, "d": 1}, 10) == [["a", "b"], ["c"], ["d"]]


# -------------------------------------------------------------------- upload

def _passed_manifest(tmp_path, gates_ok=True):
    db = tmp_path / "moonlight_ot.sqlite"
    db.write_bytes(b"pretend database")
    man = tmp_path / "manifest.json"
    man.write_text(json.dumps({"release": "26.09", "sha256": hashlib.sha256(b"pretend database").hexdigest(),
                               "gates": {"opens": {"passed": True, "read": ""},
                                         "scores": {"passed": gates_ok, "read": ""}}}))
    return db, man


def test_upload_sends_the_file_first_then_the_manifest_last_no_cache(tmp_path):
    db, man = _passed_manifest(tmp_path)
    calls = []
    line = ot.upload(db, man, "a-bucket", "26.09", gcloud=calls.append)
    assert calls == [
        ["storage", "cp", "--if-generation-match=0", str(db), "gs://a-bucket/ot/26.09/moonlight_ot.sqlite"],
        ["storage", "cp", "--if-generation-match=0", "--cache-control=no-cache", "--content-type=application/json",
         str(man), "gs://a-bucket/ot/26.09/manifest.json"]]
    assert "rm" not in json.dumps(calls) and "delete" not in json.dumps(calls)
    assert line.endswith("gs://a-bucket/ot/26.09/manifest.json")


def test_upload_refuses_a_manifest_for_another_file_or_a_failed_gate(tmp_path):
    db, man = _passed_manifest(tmp_path)
    db.write_bytes(b"another file")
    with pytest.raises(RuntimeError, match="does not describe"):
        ot.upload(db, man, "a-bucket", "26.09", gcloud=_no_network)
    db, man = _passed_manifest(tmp_path, gates_ok=False)
    with pytest.raises(RuntimeError, match="failed gate"):
        ot.upload(db, man, "a-bucket", "26.09", gcloud=_no_network)
    db, man = _passed_manifest(tmp_path)
    with pytest.raises(RuntimeError, match="does not describe"):
        ot.upload(db, man, "a-bucket", "26.12", gcloud=_no_network)


# ------------------------------------------------------------------ workflow

def test_workflow_is_by_hand_only_with_release_and_dry_run_default_true():
    text = WORKFLOW.read_text()
    assert "workflow_dispatch:" in text and "schedule:" not in text
    assert "pull_request" not in text and "push:" not in text
    inputs = text[text.index("inputs:"):text.index("permissions:")]
    assert "release:" in inputs and "required: true" in inputs
    dry = inputs[inputs.index("dry_run:"):]
    assert "type: boolean" in dry and "default: true" in dry
    assert "PUBLISH: ${{ inputs.dry_run == false }}" in text


def test_workflow_signs_in_like_refresh_trials_only_after_every_gate_and_never_deletes():
    text = WORKFLOW.read_text()
    assert "contents: read" in text and "id-token: write" in text
    assert "write" not in text.replace("id-token: write", "")
    assert "credentials_json" not in text and "service_account" not in text
    for name in ("vars.GCP_PROJECT_ID", "vars.GCP_WIF_PROVIDER", "vars.TRIALS_BUCKET"):
        assert name in text
    steps = text[text.index("    steps:"):].split("\n      - ")
    def step_of(marker):
        return next(n for n, s in enumerate(steps) if marker in s)
    order = [step_of(s) for s in ("build_ot_copy.py version", "build_ot_copy.py download",
                                  "build_ot_copy.py build", "build_ot_copy.py check",
                                  "google-github-actions/auth", "setup-gcloud", "build_ot_copy.py upload")]
    assert order == sorted(order) and len(set(order)) == len(order)
    for marker in ("google-github-actions/auth", "setup-gcloud", "build_ot_copy.py upload"):
        assert "if: env.PUBLISH == 'true'" in steps[step_of(marker)]
    for marker in ("build_ot_copy.py download", "build_ot_copy.py build", "build_ot_copy.py check"):
        assert "if:" not in steps[step_of(marker)]
    run_text = "\n".join(steps)
    assert "storage rm" not in run_text and "rm -" not in run_text and "delete" not in run_text.lower()
    assert "moonlight/" not in run_text
    assert "pip install duckdb" in text
    assert "runner.temp" not in text and 'echo "WORK=$RUNNER_TEMP/ot" >> "$GITHUB_ENV"' in text


# --------------------------------------------------------------------- gates

@pytest.fixture(scope="module")
def reference():
    return ot.load_reference(FIX)


def test_the_reference_is_the_study_s_11_diseases_275_scores_3359_medicine_rows(reference):
    top, drugs = reference
    assert len(top) == 11 and sorted(top) == sorted(drugs)
    assert sum(len(v["rows"]) for v in top.values()) == 275
    assert sum(len(v) for v in drugs.values()) == 3359  # STUDY_3_38 section 3
    assert len(drugs[CUSHING]) == 14


def _gate_db(tmp_path, reference, release="26.09", change=None):
    """A database whose top-25 rows are the live ones, changed by change(rows)."""
    top, _ = reference
    rows = []
    for disease_id, entry in sorted(top.items()):
        mine = [[t, s] for t, s, _ in entry["rows"]]
        if change:
            mine = change(disease_id, mine)
        rows += [(disease_id, n, t, s) for n, (t, s) in enumerate(mine, 1)]
    empty = ot.Sources(diseases=[], targets=[], drugs=[], warnings=[], mechanisms=[],
                       indications=[], clinical_targets=[], reports=[])
    path = tmp_path / "db.sqlite"
    ot.fill_database(path, release, empty, rows, [], [], log=lambda line: None)
    return path


def _run_gates(path, reference, release="26.09", medicines=None):
    _, drugs = reference
    reader = medicines or (lambda con, disease_id: drugs[disease_id])
    with mock.patch.object(ot, "disease_drug_rows", reader):
        found, numbers = ot.gates(path, release, reference)
    return {name: ok for name, ok, _ in found}, numbers


def test_every_gate_passes_on_the_live_answers(tmp_path, reference):
    passed, numbers = _run_gates(_gate_db(tmp_path, reference), reference)
    assert passed == {"opens": True, "top25_set": True, "top25_order": True, "scores": True,
                      "medicines": True, "size": True}
    assert numbers["top25_same_order"] == 11 and numbers["scores_within_1e-4"] == 275


def test_order_gate_allows_one_disease_out_of_order_not_two(tmp_path, reference):
    def swap(diseases):
        def change(disease_id, rows):
            if disease_id in diseases:
                rows[0], rows[1] = rows[1], rows[0]
            return rows
        return change
    passed, numbers = _run_gates(_gate_db(tmp_path, reference, change=swap({CUSHING})), reference)
    assert passed["top25_order"] and passed["top25_set"] and numbers["top25_same_order"] == 10
    passed, numbers = _run_gates(_gate_db(tmp_path, reference, change=swap({CUSHING, "MONDO_0005249"})),
                                 reference)
    assert not passed["top25_order"] and numbers["top25_same_order"] == 9


def test_set_gate_fails_when_one_protein_is_different(tmp_path, reference):
    def change(disease_id, rows):
        if disease_id == CUSHING:
            rows[-1] = ["ENSG_NOT_LIVE", rows[-1][1]]
        return rows
    passed, numbers = _run_gates(_gate_db(tmp_path, reference, change=change), reference)
    assert not passed["top25_set"] and numbers["top25_same_set"] == 10


def test_scores_gate_needs_270_of_275_within_0_0001(tmp_path, reference):
    def off(k, by):
        def change(disease_id, rows):
            if disease_id == CUSHING:
                for row in rows[:k]:
                    row[1] += by
            return rows
        return change
    passed, numbers = _run_gates(_gate_db(tmp_path, reference, change=off(5, 0.0002)), reference)
    assert passed["scores"] and numbers["scores_within_1e-4"] == 270
    passed, numbers = _run_gates(_gate_db(tmp_path, reference, change=off(6, 0.0002)), reference)
    assert not passed["scores"] and numbers["scores_within_1e-4"] == 269
    passed, _ = _run_gates(_gate_db(tmp_path, reference, change=off(25, 0.00009)), reference)
    assert passed["scores"]


def test_medicines_gate_needs_all_11_identical(tmp_path, reference):
    _, drugs = reference

    def one_link_changed(con, disease_id):
        rows = json.loads(json.dumps(drugs[disease_id]))
        if disease_id == CUSHING:
            rows[0]["clinicalReports"].reverse()
        return rows
    passed, numbers = _run_gates(_gate_db(tmp_path, reference), reference, medicines=one_link_changed)
    assert not passed["medicines"] and numbers["medicines_identical"] == 10
    assert numbers["diseases"][CUSHING]["first_medicine_row_different"] == 0


def test_opens_gate_reads_the_release_inside_the_file(tmp_path, reference):
    passed, _ = _run_gates(_gate_db(tmp_path, reference, release="26.06"), reference)
    assert not passed["opens"]
    broken = tmp_path / "broken.sqlite"
    broken.write_bytes(b"not a database at all" * 100)
    passed, _ = _run_gates(broken, reference)
    assert not passed["opens"]


def test_size_gate_is_under_500_mb(tmp_path, reference):
    path = _gate_db(tmp_path, reference)
    with mock.patch.object(ot, "MAX_BYTES", path.stat().st_size):
        passed, _ = _run_gates(path, reference)
    assert not passed["size"]


def test_check_writes_the_manifest_only_when_every_gate_passed(tmp_path, reference):
    _, drugs = reference
    path = _gate_db(tmp_path, reference)
    out = tmp_path / "manifest.json"
    with mock.patch.object(ot, "disease_drug_rows", lambda con, d: drugs[d]):
        ok, line, _, _ = ot.check(path, "26.09", "abc123", out, reference, log=lambda line: None)
    assert ok and "every gate passed" in line
    written = json.loads(out.read_text())
    assert written["release"] == "26.09" and written["commit"] == "abc123"
    assert written["bytes"] == path.stat().st_size
    assert written["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert written["path"] == "ot/26.09/moonlight_ot.sqlite"
    assert written["built"] and set(written["gates"]) == {
        "opens", "top25_set", "top25_order", "scores", "medicines", "size"}
    out.unlink()
    with mock.patch.object(ot, "disease_drug_rows", lambda con, d: []):
        ok, line, _, _ = ot.check(path, "26.09", "abc123", out, reference, log=lambda line: None)
    assert not ok and "FAILED medicines; nothing uploaded" in line and not out.exists()


# ------------------------------------------------- the build, on a small cut

@pytest.fixture(scope="module")
def small():
    return json.loads((FIX / "small_26_09.json").read_text())


def _sources(small, **change):
    tables = {name: [tuple(r) for r in small[name]] for name in
              ("diseases", "drugs", "warnings", "mechanisms", "indications", "reports")}
    tables.update(targets=[], clinical_targets=[])
    tables.update(change)
    return ot.Sources(**tables)


def test_cushing_medicine_list_from_the_file_is_identical_to_live(tmp_path, small, reference):
    # EXAMPLE: Cushing syndrome's own medicine list, built from the 26.09
    # files, equals the live answer saved by 3.36 in every field and order
    # (STUDY_3_38: 14 of 14 rows).
    path = tmp_path / "db.sqlite"
    ot.fill_database(path, "26.09", _sources(small), [], [], [], log=lambda line: None)
    con = ot.open_read_only(path)
    assert ot.disease_drug_rows(con, CUSHING) == reference[1][CUSHING]
    assert con.execute("select value from meta where key = 'release'").fetchone() == ("26.09",)


def test_rows_go_in_ascending_id_order_and_reports_keep_their_place(tmp_path, small, reference):
    # Shuffled input: the file still lists rows by ascending clinical_indication
    # id, and each row's reports in the order of its clinicalReportIds.
    rows = [tuple(r) for r in small["indications"]]
    path = tmp_path / "db.sqlite"
    ot.fill_database(path, "26.09", _sources(small, indications=list(reversed(rows))), [], [], [],
                     log=lambda line: None)
    con = ot.open_read_only(path)
    assert ot.disease_drug_rows(con, CUSHING) == reference[1][CUSHING]
    # Reverse one row's clinicalReportIds: its links come out reversed too.
    first_id = min(r[0] for r in rows)
    flipped = [r[:4] + (list(reversed(r[4])),) if r[0] == first_id else r for r in rows]
    ot.fill_database(path, "26.09", _sources(small, indications=flipped), [], [], [], log=lambda line: None)
    con = ot.open_read_only(path)
    flipped_row = 0  # the lowest id comes first
    live = reference[1][CUSHING][flipped_row]["clinicalReports"]
    assert len(live) > 2
    assert ot.disease_drug_rows(con, CUSHING)[flipped_row]["clinicalReports"] == list(reversed(live))


def test_only_medicines_of_the_lists_and_top_proteins_are_kept(tmp_path, small):
    extra_drug = ("CHEMBL_NOT_NEEDED", "UNUSED", "APPROVAL", None, [])
    targets = [("ENSG_TOP", "TOP1", "top protein", ["does things"]),
               ("ENSG_OTHER", "OTH1", "other protein", [])]
    clinical = [("ct2", small["drugs"][0][0], "ENSG_TOP", []),
                ("ct1", "CHEMBL_NOT_NEEDED", "ENSG_OTHER", [])]
    path = tmp_path / "db.sqlite"
    ot.fill_database(path, "26.09", _sources(small, drugs=[tuple(r) for r in small["drugs"]] + [extra_drug],
                                             targets=targets, clinical_targets=clinical),
                     [(CUSHING, 1, "ENSG_TOP", 0.5)], [(CUSHING, "ENSG_TOP", "clinical", 0.6)],
                     [(CUSHING, 1)], log=lambda line: None)
    con = sqlite3.connect(path)
    assert con.execute("select id from target").fetchall() == [("ENSG_TOP",)]
    assert con.execute("select target_id from target_drug").fetchall() == [("ENSG_TOP",)]
    assert con.execute("select count(*) from drug where id = 'CHEMBL_NOT_NEEDED'").fetchone() == (0,)
    assert con.execute("select * from top_target").fetchall() == [(CUSHING, 1, "ENSG_TOP", 0.5)]


def test_a_dropped_connection_on_the_size_question_is_asked_again(tmp_path):
    import requests
    server = FakeServer(_release_files())
    dropped = {"left": 3}

    def head(url):
        if dropped["left"]:
            dropped["left"] -= 1
            raise requests.ConnectionError("Connection reset by peer")
        return server.head(url)
    ot.download("26.09", tmp_path, get=server.get, head=head, fetch=server.fetch,
                sleep=_no_sleep, log=lambda line: None)
    assert dropped["left"] == 0 and len(server.fetched) == 10


def test_curl_cuts_off_a_stalled_connection(tmp_path):
    # The real run hung for two hours on one file: a connection that stalls
    # without resetting never ends curl. A stall must end curl with an error,
    # so the restart below resumes it.
    seen = {}

    def run(args, check):
        seen["args"] = args
    with mock.patch.object(ot.subprocess, "run", run):
        REAL_CURL_RESUME("https://example.invalid/x", tmp_path / "x.part")
    args = seen["args"]
    assert args[args.index("--connect-timeout") + 1] == "60"
    assert args[args.index("--speed-limit") + 1] == "1000"
    assert args[args.index("--speed-time") + 1] == "120"
    assert "-C" in args and "--retry-all-errors" in args


def test_curl_giving_up_is_started_again_and_resumes(tmp_path):
    import subprocess
    server = FakeServer(_release_files())
    failures = {"left": 2}

    def fetch(url, part):
        if failures["left"]:
            failures["left"] -= 1
            part.parent.mkdir(parents=True, exist_ok=True)
            part.write_bytes(server.files[url[len(server.base):]][:4])  # half a file
            raise subprocess.CalledProcessError(35, ["curl"])
        server.fetch(url, part)
    ot.download("26.09", tmp_path, get=server.get, head=server.head, fetch=fetch,
                sleep=_no_sleep, log=lambda line: None)
    name = "output/disease/part-0.parquet"
    assert failures["left"] == 0 and (tmp_path / name).read_bytes() == server.files[name]
