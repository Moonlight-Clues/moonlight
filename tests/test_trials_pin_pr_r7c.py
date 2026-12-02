"""Ticket R7c: the weekly run opens its own pin-update pull request.

No network and no GitHub:
- the pin writer is tested with files in tmp_path; the one outside call
  (moonlight.trials_fetch.http_download, used to read the previous pin's
  file) is replaced with unittest.mock.patch;
- the pull-request step of .github/workflows/refresh-trials.yml is run for
  real (its own shell text, cut out of the workflow) in a throw-away git
  repository whose "origin" is a local bare repository, with a fake `gh`
  that only writes down what it was asked.
"""

import hashlib
import json
import os
import pathlib
import subprocess
import sys
from unittest.mock import patch

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import trials_pin_pr  # noqa: E402
from moonlight import trials_fetch  # noqa: E402

REAL_PIN = ROOT / "moonlight" / "trials_pin.json"
WORKFLOW = ROOT / ".github" / "workflows" / "refresh-trials.yml"
FROZEN = ROOT / "tests" / "fixtures" / "trials_2026-11-30.sqlite"

COUNTS_OLD = {"studies": 1000, "recruiting": 200, "by_invitation": 30}
COUNTS_NEW = {"studies": 1010, "recruiting": 190, "by_invitation": 31}


def latest_for(run_date="2026-12-09", **changes):
    found = {"run_date": run_date, "path": f"trials/{run_date}/trials.sqlite",
             "bytes": 123456, "sha256": hashlib.sha256(run_date.encode()).hexdigest(),
             "counts": COUNTS_NEW, "commit": "abc"}
    found.update(changes)
    return found


def put(tmp_path, latest):
    path = tmp_path / "latest.json"
    path.write_text(json.dumps(latest), encoding="utf-8")
    return path


def seed_pin(tmp_path, **changes):
    pin = json.loads(REAL_PIN.read_text(encoding="utf-8"))
    pin.update(changes)
    path = tmp_path / "trials_pin.json"
    path.write_text(trials_pin_pr.pin_text(pin), encoding="utf-8")
    return path


# ----------------------------------------------------------- the pin writer

def test_same_values_give_byte_for_byte_the_r7b_pin():
    real = json.loads(REAL_PIN.read_text(encoding="utf-8"))
    latest = {"run_date": real["run_date"], "path": real["path"], "bytes": real["bytes"],
              "sha256": real["sha256"], "counts": COUNTS_NEW}
    pin = trials_pin_pr.pin_from_latest(latest, real["bucket"])
    assert list(pin) == ["bucket", "path", "sha256", "bytes", "run_date"]
    assert trials_pin_pr.pin_text(pin) == REAL_PIN.read_text(encoding="utf-8")


def test_a_written_pin_passes_read_pin_and_has_r7b_bytes(tmp_path):
    pin_path = seed_pin(tmp_path)
    pin = trials_pin_pr.pin_from_latest(latest_for(), "moonlight-clues-data")
    assert trials_pin_pr.write_pin(pin_path, pin) is True
    assert trials_fetch.read_pin(pin_path) == pin
    assert pin_path.read_text(encoding="utf-8") == trials_pin_pr.pin_text(pin)
    assert [p.name for p in tmp_path.iterdir()] == ["trials_pin.json"]  # no part file left


def test_an_unchanged_pin_writes_nothing(tmp_path):
    pin_path = seed_pin(tmp_path)
    before = pin_path.stat().st_mtime_ns
    same = trials_fetch.read_pin(pin_path)
    assert trials_pin_pr.write_pin(pin_path, same) is False
    assert pin_path.stat().st_mtime_ns == before


def test_a_pin_that_fails_read_pin_is_never_written(tmp_path):
    pin_path = seed_pin(tmp_path)
    original = pin_path.read_text(encoding="utf-8")
    bad = trials_pin_pr.pin_from_latest(latest_for(sha256="not-hex"), "moonlight-clues-data")
    with pytest.raises(trials_fetch.FetchError):
        trials_pin_pr.write_pin(pin_path, bad)
    assert pin_path.read_text(encoding="utf-8") == original
    assert [p.name for p in tmp_path.iterdir()] == ["trials_pin.json"]


# -------------------------------------------------- run: changed / unchanged

def test_unchanged_pin_means_no_pull_request(tmp_path, capsys):
    real = json.loads(REAL_PIN.read_text(encoding="utf-8"))
    latest = put(tmp_path, latest_for(real["run_date"], path=real["path"],
                                      bytes=real["bytes"], sha256=real["sha256"]))
    pin_path = seed_pin(tmp_path)
    out = tmp_path / "github_output"
    body = tmp_path / "body.md"
    with patch.object(trials_fetch, "http_download",
                      side_effect=AssertionError("no network")):
        code = trials_pin_pr.main(["--latest", str(latest), "--bucket", real["bucket"],
                                   "--pin", str(pin_path), "--body-out", str(body),
                                   "--github-output", str(out)])
    assert code == 0
    assert out.read_text(encoding="utf-8") == "changed=false\n"
    assert not body.exists()
    assert pin_path.read_text(encoding="utf-8") == REAL_PIN.read_text(encoding="utf-8")


def test_changed_pin_is_written_with_a_body_that_shows_the_change(tmp_path):
    latest = put(tmp_path, latest_for("2026-12-09"))
    pin_path = seed_pin(tmp_path)
    out = tmp_path / "github_output"
    body = tmp_path / "body.md"
    asked = []

    def fake_fetch(pin_file, dest, log=print):
        asked.append(trials_fetch.read_pin(pin_file)["run_date"])  # still the old pin

    with patch.object(trials_fetch, "fetch", side_effect=fake_fetch), \
            patch.object(trials_pin_pr.publish_trials, "file_counts", return_value=COUNTS_OLD):
        code = trials_pin_pr.main(["--latest", str(latest), "--bucket", "moonlight-clues-data",
                                   "--pin", str(pin_path), "--body-out", str(body),
                                   "--github-output", str(out)])
    assert code == 0
    assert asked == ["2026-12-02"]  # the previous pin's file was read before the pin changed
    assert out.read_text(encoding="utf-8") == "changed=true\n"
    pin = trials_fetch.read_pin(pin_path)
    assert pin["run_date"] == "2026-12-09" and pin["path"] == "trials/2026-12-09/trials.sqlite"
    text = body.read_text(encoding="utf-8")
    assert "| Studies | 1010 | 1000 | +10 |" in text
    assert "| Recruiting | 190 | 200 | -10 |" in text
    assert "| By invitation | 31 | 30 | +1 |" in text
    assert text.rstrip().endswith("Merge only after the tests check is green.")


def test_previous_file_unreadable_still_opens_with_a_plain_note(tmp_path):
    latest = put(tmp_path, latest_for("2026-12-09"))
    pin_path = seed_pin(tmp_path)
    body = tmp_path / "body.md"
    with patch.object(trials_fetch, "http_download",
                      side_effect=trials_fetch.FetchError("HTTP 404")):
        changed = trials_pin_pr.run(latest, "moonlight-clues-data", pin_path, body,
                                    log=lambda line: None)
    assert changed is True
    text = body.read_text(encoding="utf-8")
    assert "| Studies | 1010 |" in text and "could not be read" in text
    assert "Merge only after the tests check is green." in text


# ------------------------------------------- the PR step, run without GitHub

def step_script(name_start: str) -> str:
    """The shell text of one workflow step, cut out of the workflow file."""
    lines = WORKFLOW.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == f"- name: {name_start}")
    run = next(i for i in range(start, len(lines)) if lines[i].strip() == "run: |")
    body = []
    for line in lines[run + 1:]:
        if line.strip() and not line.startswith(" " * 10):
            break
        body.append(line[10:])
    return "\n".join(body) + "\n"


def sh(args, cwd, env=None, check=True):
    return subprocess.run(args, cwd=cwd, env=env, check=check, capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path):
    """A checkout of 'main' with a local bare origin and a fake gh."""
    origin = tmp_path / "origin.git"
    work = tmp_path / "work"
    sh(["git", "init", "-q", "--bare", "-b", "main", str(origin)], tmp_path)
    sh(["git", "init", "-q", "-b", "main", str(work)], tmp_path)
    sh(["git", "config", "user.name", "t"], work)
    sh(["git", "config", "user.email", "t@example.invalid"], work)
    (work / "moonlight").mkdir()
    shutil_copy = (work / "moonlight" / "trials_pin.json")
    shutil_copy.write_text(REAL_PIN.read_text(encoding="utf-8"), encoding="utf-8")
    sh(["git", "add", "."], work)
    sh(["git", "commit", "-q", "-m", "start"], work)
    sh(["git", "remote", "add", "origin", str(origin)], work)
    sh(["git", "push", "-q", "origin", "main"], work)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    calls = tmp_path / "gh_calls.txt"
    fake = bin_dir / "gh"
    fake.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$GH_CALLS"\n', encoding="utf-8")
    fake.chmod(0o755)
    body = tmp_path / "pr_body.md"
    body.write_text("the body\n", encoding="utf-8")
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
           "GH_CALLS": str(calls), "WORK": str(tmp_path), "RUN_DATE": "2026-12-09",
           "DEFAULT_BRANCH": "main", "GITHUB_REF_NAME": "main", "GH_TOKEN": "x",
           "GITHUB_STEP_SUMMARY": str(tmp_path / "summary.md")}
    # What the pin step did: the pin now names the new file.
    pin = trials_pin_pr.pin_from_latest(latest_for("2026-12-09"), "moonlight-clues-data")
    (work / "moonlight" / "trials_pin.json").write_text(trials_pin_pr.pin_text(pin),
                                                        encoding="utf-8")
    return work, origin, calls, env


def run_pr_step(work, env):
    script = step_script("Open the pin pull request and start its tests")
    return subprocess.run(["bash", "-e", "-c", script], cwd=work, env=env,
                          capture_output=True, text=True)


def test_pr_step_pushes_the_branch_opens_the_pr_and_starts_the_tests(repo):
    work, origin, calls, env = repo
    done = run_pr_step(work, env)
    assert done.returncode == 0, done.stdout + done.stderr
    heads = sh(["git", "branch", "--list", "trials-pin-2026-12-09"], origin).stdout
    assert "trials-pin-2026-12-09" in heads
    shown = sh(["git", "show", "trials-pin-2026-12-09", "--stat", "--format=%s"], origin).stdout
    assert shown.splitlines()[0] == "Trials pin: 2026-12-09"
    assert "moonlight/trials_pin.json" in shown and "1 file changed" in shown
    lines = calls.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert lines[0] == ("pr create --base main --head trials-pin-2026-12-09 "
                        f"--title Trials pin: 2026-12-09 --body-file {env['WORK']}/pr_body.md")
    assert lines[1] == "workflow run tests.yml --ref trials-pin-2026-12-09"
    # The main branch on origin was not touched.
    assert sh(["git", "rev-parse", "main"], origin).stdout == \
        sh(["git", "rev-parse", "origin/main"], work).stdout


def test_pr_step_stops_clearly_when_the_branch_already_exists(repo):
    work, origin, calls, env = repo
    sh(["git", "push", "-q", "origin", "main:trials-pin-2026-12-09"], work)
    before = sh(["git", "rev-parse", "trials-pin-2026-12-09"], origin).stdout
    done = run_pr_step(work, env)
    assert done.returncode == 1
    assert "Branch trials-pin-2026-12-09 already exists" in done.stdout + done.stderr
    assert sh(["git", "rev-parse", "trials-pin-2026-12-09"], origin).stdout == before
    assert not calls.exists()  # no PR, no tests started


def test_pr_step_does_not_open_a_pr_from_another_branch(repo):
    work, origin, calls, env = repo
    done = run_pr_step(work, {**env, "GITHUB_REF_NAME": "some-feature"})
    assert done.returncode == 1
    assert "not main" in done.stdout + done.stderr
    assert sh(["git", "branch", "--list", "trials-pin-*"], origin).stdout == ""
    assert not calls.exists()


# ------------------------------------------------------ the workflow files

def test_workflow_only_publishes_pin_steps_after_the_upload_and_with_the_asked_permissions():
    text = WORKFLOW.read_text(encoding="utf-8")
    upload = text.index("- name: Upload the dated file, then latest.json last")
    pin = text.index("- name: Write the trials pin from the file just published")
    pr = text.index("- name: Open the pin pull request and start its tests")
    summary = text.index("- name: Summary")
    assert upload < pin < pr < summary
    assert text.count("env.PUBLISH == 'true'") == 5  # sign-in, gcloud, upload, pin, PR
    assert "PUBLISH: ${{ github.event_name == 'schedule' || inputs.dry_run == false }}" in text
    job = text[text.index("  refresh:"):text.index("    env:")]
    for line in ("contents: write", "pull-requests: write", "actions: write", "id-token: write"):
        assert line in job
    assert job.count(": write") == 4


def test_tests_workflow_gains_only_workflow_dispatch():
    text = (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
    assert "on:\n  pull_request:\n  workflow_dispatch:\n\npermissions:" in text
    diff = sh(["git", "diff", "98b74f2", "--", ".github/workflows/tests.yml"], ROOT, check=False).stdout
    if diff:  # only when the history is there
        added = [l for l in diff.splitlines() if l.startswith(("+", "-")) and not l.startswith(("+++", "---"))]
        assert added == ["+  workflow_dispatch:"]
