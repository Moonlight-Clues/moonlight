"""Ticket R7a: scripts/publish_trials.py, the weekly trials file check and upload.

No network and no gcloud: http_get and run_gcloud are replaced with
unittest.mock.patch. The files checked are moonlight/trials.sqlite and copies
of it made in a temporary folder.
"""

import http.client
import importlib.util
import json
import pathlib
import shutil
import subprocess
import sqlite3
from unittest import mock

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPO_FILE = ROOT / "tests" / "fixtures" / "trials_2026-11-30.sqlite"
WORKFLOW = ROOT / ".github" / "workflows" / "refresh-trials.yml"


def _load():
    spec = importlib.util.spec_from_file_location("publish_trials",
                                                  ROOT / "scripts" / "publish_trials.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


pub = _load()


@pytest.fixture(scope="module")
def repo_run_date():
    con = sqlite3.connect(f"file:{REPO_FILE}?mode=ro", uri=True)
    try:
        return con.execute("SELECT run_date FROM meta").fetchone()[0]
    finally:
        con.close()


@pytest.fixture(scope="module")
def small_file(tmp_path_factory):
    """The repo file's meta row and its newest 3,000 studies (highest NCT numbers), as a trials file."""
    out = tmp_path_factory.mktemp("small") / "trials.sqlite"
    con = sqlite3.connect(out.resolve().as_uri(), uri=True)
    con.execute(f"ATTACH DATABASE '{REPO_FILE.resolve().as_uri()}?mode=ro' AS old")
    for table in ("meta", "studies", "study_diseases"):
        sql = con.execute("SELECT sql FROM old.sqlite_master WHERE name = ?", (table,)).fetchone()[0]
        con.execute(sql)
    con.execute("INSERT INTO meta SELECT * FROM old.meta")
    con.execute("INSERT INTO studies SELECT * FROM old.studies ORDER BY nct_id DESC LIMIT 3000")
    con.commit()
    con.execute("DETACH DATABASE old")
    con.close()
    return out


def _no_network(url):
    raise AssertionError(f"network used: {url}")


# --------------------------------------------------------------- the EXAMPLE

def test_example_repo_file_against_itself_passes_every_gate(repo_run_date):
    lines = []
    with mock.patch.object(pub, "http_get", _no_network):
        passed, line, found = pub.check(REPO_FILE, 0, repo_run_date,
                                        previous_file=REPO_FILE, log=lines.append)
    assert passed, lines
    assert [name for name, _, _ in found] == ["build", "opens", "previous", "studies",
                                              "recruiting", "by_invitation", "not_found",
                                              "run_date"]
    assert all(ok for _, ok, _ in found)
    assert "every gate passed" in line


def test_example_half_the_studies_removed_fails_the_studies_gate(tmp_path, repo_run_date):
    half = tmp_path / "trials.sqlite"
    shutil.copyfile(REPO_FILE, half)
    con = sqlite3.connect(str(half))
    total = con.execute("SELECT COUNT(*) FROM studies").fetchone()[0]
    con.execute("DELETE FROM studies WHERE nct_id IN "
                "(SELECT nct_id FROM studies ORDER BY nct_id LIMIT ?)", (total // 2,))
    con.commit()
    con.close()
    kept = total - total // 2

    with mock.patch.object(pub, "http_get", _no_network):
        passed, line, found = pub.check(half, 0, repo_run_date, previous_file=REPO_FILE,
                                        log=lambda text: None)
    assert not passed
    studies = dict((name, (ok, what)) for name, ok, what in found)["studies"]
    assert studies[0] is False
    assert f"{kept} now, {total} before" in studies[1]
    assert "FAILED" in line and "studies" in line and "nothing uploaded" in line


# ------------------------------------------------------------ previous manifest

def test_404_is_the_first_run_and_compares_with_the_repo_file(small_file, repo_run_date):
    asked = []

    def get(url):
        asked.append(url)
        return 404, b"No such object"

    with mock.patch.object(pub, "http_get", get):
        passed, _, found = pub.check(small_file, 0, repo_run_date, bucket="a-bucket",
                                     previous_file=small_file, log=lambda text: None)
    assert asked == ["https://storage.googleapis.com/a-bucket/trials/latest.json"]
    assert passed
    assert "404: first run" in dict((n, w) for n, _, w in found)["previous"]


@pytest.mark.parametrize("answer", [(403, b"denied"), (500, b"oops"), (200, b"not json"),
                                    (200, b'{"run_date": "2026-11-30"}')])
def test_any_other_answer_is_a_failed_gate_not_a_first_run(small_file, repo_run_date, answer):
    with mock.patch.object(pub, "http_get", lambda url: answer):
        passed, line, found = pub.check(small_file, 0, repo_run_date, bucket="a-bucket",
                                        previous_file=small_file, log=lambda text: None)
    assert not passed
    gates = dict((n, ok) for n, ok, _ in found)
    assert gates["previous"] is False and gates["studies"] is False
    assert "nothing uploaded" in line


def test_a_dropped_connection_is_a_failed_gate(small_file, repo_run_date):
    def get(url):
        raise OSError("connection reset")

    with mock.patch.object(pub, "http_get", get):
        passed, _, found = pub.check(small_file, 0, repo_run_date, bucket="a-bucket",
                                     log=lambda text: None)
    assert not passed
    assert dict((n, ok) for n, ok, _ in found)["previous"] is False


def test_the_previous_manifest_counts_are_used(small_file, repo_run_date, tmp_path):
    own = pub.file_counts(small_file)
    before = {"run_date": repo_run_date,
              "counts": {"studies": own["studies"], "recruiting": own["recruiting"],
                         "by_invitation": own["by_invitation"]}}
    with mock.patch.object(pub, "http_get", lambda url: (200, json.dumps(before).encode())):
        passed, _, _ = pub.check(small_file, 0, repo_run_date, bucket="b",
                                 log=lambda text: None)
    assert passed
    before["counts"]["recruiting"] = int(own["recruiting"] / 0.85)
    with mock.patch.object(pub, "http_get", lambda url: (200, json.dumps(before).encode())):
        passed, _, found = pub.check(small_file, 0, repo_run_date, bucket="b",
                                     log=lambda text: None)
    assert not passed
    assert [n for n, ok, _ in found if not ok] == ["recruiting"]


# ------------------------------------------------------------- each gate alone

NEW = {"run_date": "2026-12-07", "studies": 1000, "recruiting": 100, "by_invitation": 5,
       "requested": 2000, "not_found": 20}
OLD = {"run_date": "2026-11-30", "studies": 1000, "recruiting": 100, "by_invitation": 5}


def _failed(new=None, old=None, build_exit=0, size=10, opens=True, today="2026-12-07"):
    found = pub.gates({**NEW, **(new or {})}, {**OLD, **(old or {})}, build_exit, size, opens,
                      today, "test")
    return [name for name, ok, _ in found if not ok]


def test_every_gate_passes_on_good_numbers():
    assert _failed() == []
    assert _failed(new={"studies": 1020, "recruiting": 110, "not_found": 20}) == []
    assert _failed(new={"studies": 980, "recruiting": 90}) == []


@pytest.mark.parametrize("change, gate", [
    ({"build_exit": 3}, "build"),
    ({"size": pub.build_trials.MAX_BYTES + 1}, "build"),
    ({"opens": False}, "opens"),
    ({"new": {"studies": 1021}}, "studies"),
    ({"new": {"studies": 979}}, "studies"),
    ({"new": {"recruiting": 111}}, "recruiting"),
    ({"new": {"recruiting": 89}}, "recruiting"),
    ({"new": {"by_invitation": 0}}, "by_invitation"),
    ({"new": {"not_found": 21}}, "not_found"),
    ({"today": "2026-12-08"}, "run_date"),
    ({"new": {"run_date": "2026-11-29"}, "today": "2026-11-29"}, "run_date"),
])
def test_each_gate_fails_alone(change, gate):
    assert _failed(**change) == [gate]


def test_the_same_run_date_as_before_is_allowed():
    assert _failed(new={"run_date": "2026-11-30"}, today="2026-11-30") == []


def test_a_missing_file_fails(tmp_path):
    passed, _, found = pub.check(tmp_path / "none.sqlite", 0, "2026-12-07",
                                 log=lambda text: None)
    assert not passed


# --------------------------------------------------------------- latest.json

def test_latest_json_is_written_only_when_every_gate_passes(small_file, repo_run_date, tmp_path):
    latest = tmp_path / "latest.json"
    passed, _, _ = pub.check(small_file, 0, repo_run_date, previous_file=small_file,
                             commit="abc123", latest_out=latest, log=lambda text: None)
    assert passed
    found = json.loads(latest.read_text())
    assert sorted(found) == ["bytes", "commit", "counts", "ctgov_data_timestamp", "ot_release",
                             "path", "run_date", "sha256"]
    assert sorted(found["counts"]) == ["by_invitation", "recruiting", "studies"]
    assert found["run_date"] == repo_run_date
    assert found["path"] == f"trials/{repo_run_date}/trials.sqlite"
    assert found["bytes"] == small_file.stat().st_size
    assert found["sha256"] == pub.sha256(small_file)
    assert found["commit"] == "abc123"
    assert found["ot_release"] == "26.09"
    assert found["counts"]["studies"] == 3000

    failed = tmp_path / "failed.json"
    passed, _, _ = pub.check(small_file, 1, repo_run_date, previous_file=small_file,
                             latest_out=failed, log=lambda text: None)
    assert not passed and not failed.exists()


# -------------------------------------------------------------------- upload

def test_upload_sends_the_dated_file_first_and_latest_last_and_deletes_nothing(
        small_file, repo_run_date, tmp_path):
    latest = tmp_path / "latest.json"
    pub.check(small_file, 0, repo_run_date, previous_file=small_file, latest_out=latest,
              log=lambda text: None)
    calls = []
    with mock.patch.object(pub, "run_gcloud", calls.append):
        line = pub.upload(small_file, latest, "a-bucket")
    assert [call[:2] for call in calls] == [["storage", "cp"], ["storage", "cp"]]
    assert calls[0][-1] == f"gs://a-bucket/trials/{repo_run_date}/trials.sqlite"
    assert calls[0][-2] == str(small_file)
    assert calls[1][-1] == "gs://a-bucket/trials/latest.json"
    assert calls[1][-2] == str(latest)
    assert "--cache-control=no-cache" in calls[1]
    flat = " ".join(" ".join(call) for call in calls)
    for word in ("rm", "delete", "rsync", "--delete"):
        assert word not in flat.split()
    assert "trials/latest.json" in line


def _refused(args):
    """A fake gcloud that refuses any copy carrying --if-generation-match=0, as the
    real one does (HTTP 412) when the object already exists."""
    if "--if-generation-match=0" in args:
        raise subprocess.CalledProcessError(
            1, ["gcloud", *args],
            stderr="ERROR: HTTPError 412: At least one of the pre-conditions you specified did not hold.")


def _latest(small_file, repo_run_date, tmp_path):
    latest = tmp_path / "latest.json"
    pub.check(small_file, 0, repo_run_date, previous_file=small_file, latest_out=latest,
              log=lambda text: None)
    return latest


def test_the_dated_copy_carries_if_generation_match_0_and_latest_json_does_not(
        small_file, repo_run_date, tmp_path):
    latest = _latest(small_file, repo_run_date, tmp_path)
    calls = []
    with mock.patch.object(pub, "run_gcloud", calls.append):
        pub.upload(small_file, latest, "a-bucket")
    assert "--if-generation-match=0" in calls[0]
    assert calls[0][-1] == f"gs://a-bucket/trials/{repo_run_date}/trials.sqlite"
    assert not any(a.startswith("--if-generation-match") for a in calls[1])
    assert calls[1][-1] == "gs://a-bucket/trials/latest.json"


def test_a_refused_dated_copy_means_latest_json_is_never_uploaded(
        small_file, repo_run_date, tmp_path):
    latest = _latest(small_file, repo_run_date, tmp_path)
    calls = []
    def gcloud(args):
        calls.append(args)
        _refused(args)
    with mock.patch.object(pub, "run_gcloud", gcloud):
        with pytest.raises(RuntimeError) as error:
            pub.upload(small_file, latest, "a-bucket")
    path = f"gs://a-bucket/trials/{repo_run_date}/trials.sqlite"
    assert path in str(error.value) and "already exists" in str(error.value)
    assert "412" in str(error.value)
    assert len(calls) == 1 and not any("latest.json" in a for call in calls for a in call)


def test_main_prints_a_plain_error_and_exits_1_when_the_dated_copy_is_refused(
        small_file, repo_run_date, tmp_path, capsys):
    latest = _latest(small_file, repo_run_date, tmp_path)
    with mock.patch.object(pub, "run_gcloud", _refused):
        code = pub.main(["upload", "--file", str(small_file), "--latest", str(latest),
                         "--bucket", "a-bucket"])
    assert code == 1
    assert "already exists" in capsys.readouterr().err


def test_upload_refuses_a_manifest_for_another_file(small_file, tmp_path):
    latest = tmp_path / "latest.json"
    latest.write_text(json.dumps({"sha256": "0" * 64, "path": "trials/x/trials.sqlite"}))
    with mock.patch.object(pub, "run_gcloud", lambda args: pytest.fail("gcloud used")):
        with pytest.raises(RuntimeError):
            pub.upload(small_file, latest, "a-bucket")


# ------------------------------------------------------------------ download

def test_download_asks_for_ot_source_and_retries_a_reset(tmp_path):
    answers = [OSError("reset"), (503, b"busy"), (200, b"PAR1 data PAR1")]
    asked = []

    def get(url):
        asked.append(url)
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    with mock.patch.object(pub, "http_get", get):
        size = pub.download(tmp_path / "p.parquet", sleep=lambda s: None)
    assert asked == [pub.build_trials.OT_SOURCE] * 3
    assert size == 14 and (tmp_path / "p.parquet").read_bytes() == b"PAR1 data PAR1"


def test_download_retries_a_download_cut_off_partway(tmp_path):
    """Ticket RETRY1: IncompleteRead is neither a URLError nor an OSError (run 50928985627)."""
    get = mock.Mock(side_effect=[http.client.IncompleteRead(b"PAR1 half", 5), (200, b"PAR1 data PAR1")])
    with mock.patch.object(pub, "http_get", get):
        size = pub.download(tmp_path / "p.parquet", sleep=lambda s: None)
    assert get.call_count == 2
    assert size == 14 and (tmp_path / "p.parquet").read_bytes() == b"PAR1 data PAR1"


def test_download_stops_at_once_on_403(tmp_path):
    asked = []
    with mock.patch.object(pub, "http_get", lambda url: asked.append(url) or (403, b"no")):
        with pytest.raises(RuntimeError, match="403"):
            pub.download(tmp_path / "p.parquet", sleep=lambda s: None)
    assert len(asked) == 1 and not (tmp_path / "p.parquet").exists()


def test_download_refuses_a_cut_off_file(tmp_path):
    with mock.patch.object(pub, "http_get", lambda url: (200, b"PAR1 half")):
        with pytest.raises(RuntimeError):
            pub.download(tmp_path / "p.parquet", sleep=lambda s: None)


# ------------------------------------------------------------------ workflow

def test_workflow_contract():
    text = WORKFLOW.read_text()
    assert "workflow_dispatch" in text and "dry_run" in text
    assert "default: true" in text
    assert "cron:" in text and "* * 1" in text  # Mondays
    assert "contents: read" in text and "id-token: write" in text
    # Kashish's decision, 2 Dec 2026 (R7c): job refresh has only contents: read and
    # id-token: write; job pin-pr has exactly contents, pull-requests and actions write
    # and no id-token.
    top = text[text.index("\npermissions:\n"):text.index("\nconcurrency:")]
    assert top == "\npermissions:\n  contents: read\n  id-token: write\n"
    refresh = text[text.index("\n  refresh:\n"):text.index("\n  pin-pr:\n")]
    assert "permissions:" not in refresh  # so it keeps the two lines above and nothing more
    pin_pr = text[text.index("\n  pin-pr:\n"):]
    perms = pin_pr[pin_pr.index("    permissions:\n"):pin_pr.index("    env:")]
    assert perms == ("    permissions:\n      contents: write\n"
                     "      pull-requests: write\n      actions: write\n")
    assert "id-token" not in pin_pr
    assert "pip install pyarrow" in text
    assert "--keep-from" not in text
    assert "--out moonlight/" not in text
    for name in ("vars.GCP_PROJECT_ID", "vars.GCP_WIF_PROVIDER", "vars.TRIALS_BUCKET"):
        assert name in text
    assert "google-github-actions/auth" in text
    assert "credentials_json" not in text and "service_account" not in text
    # Sign in after the build and the check, and only on a real run.
    build = text.index("scripts/build_trials.py")
    check = text.index("publish_trials.py check")
    auth = text.index("google-github-actions/auth")
    upload = text.index("publish_trials.py upload")
    assert build < check < auth < upload
    # The sign-in and the upload run only on a real run (dry_run false, or the schedule).
    assert "PUBLISH: ${{ github.event_name == 'schedule' || inputs.dry_run == false }}" in text
    assert "if: env.PUBLISH == 'true'\n        uses: google-github-actions/auth" in text
    step = text[text.rindex("- name:", 0, upload):upload]
    assert "if: env.PUBLISH == 'true'" in step
    assert "GITHUB_STEP_SUMMARY" in text
