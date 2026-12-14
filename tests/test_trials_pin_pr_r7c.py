"""Ticket R7c: the weekly run opens its own pin-update pull request.

No network and no GitHub:
- the pin writer is tested with files in tmp_path; the one outside call
  (moonlight.trials_fetch.http_download, used to read the published file and
  the previous pin's file) is replaced with unittest.mock.patch;
- the pull-request step of job pin-pr in .github/workflows/refresh-trials.yml is run for
  real (its own shell text, cut out of the workflow) in a throw-away git
  repository whose "origin" is a local bare repository, with a fake `gh`
  that only writes down what it was asked.
"""

import hashlib
import json
import re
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


def pin_for(run_date="2026-12-09", **changes):
    found = {"bucket": "moonlight-clues-data", "path": f"trials/{run_date}/trials.sqlite",
             "sha256": hashlib.sha256(run_date.encode()).hexdigest(), "bytes": 123456,
             "run_date": run_date}
    found.update(changes)
    return found


def run_main(tmp_path, pin_path, pin, extra=()):
    out = tmp_path / "github_output"
    body = tmp_path / "body.md"
    code = trials_pin_pr.main([
        "--bucket", pin["bucket"], "--path", pin["path"], "--sha256", pin["sha256"],
        "--bytes", str(pin["bytes"]), "--run-date", pin["run_date"], "--pin", str(pin_path),
        "--body-out", str(body), "--github-output", str(out), *extra])
    return code, out, body


def seed_pin(tmp_path, **changes):
    pin = json.loads(REAL_PIN.read_text(encoding="utf-8"))
    pin.update(changes)
    path = tmp_path / "trials_pin.json"
    path.write_text(trials_pin_pr.pin_text(pin), encoding="utf-8")
    return path


# ----------------------------------------------------------- the pin writer

def test_same_values_give_byte_for_byte_the_r7b_pin():
    real = json.loads(REAL_PIN.read_text(encoding="utf-8"))
    pin = trials_pin_pr.make_pin(real["bucket"], real["path"], real["sha256"],
                                 real["bytes"], real["run_date"])
    assert list(pin) == ["bucket", "path", "sha256", "bytes", "run_date"]
    assert trials_pin_pr.pin_text(pin) == REAL_PIN.read_text(encoding="utf-8")


def test_a_written_pin_passes_read_pin_and_has_r7b_bytes(tmp_path):
    pin_path = seed_pin(tmp_path)
    pin = pin_for()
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
    bad = pin_for(sha256="not-hex")
    with pytest.raises(trials_fetch.FetchError):
        trials_pin_pr.write_pin(pin_path, bad)
    assert pin_path.read_text(encoding="utf-8") == original
    assert [p.name for p in tmp_path.iterdir()] == ["trials_pin.json"]


# -------------------------------------------------- run: changed / unchanged

def test_unchanged_pin_means_no_pull_request(tmp_path):
    pin_path = seed_pin(tmp_path)
    with patch.object(trials_fetch, "http_download", side_effect=AssertionError("no network")):
        code, out, body = run_main(tmp_path, pin_path, trials_fetch.read_pin(pin_path))
    assert code == 0
    assert out.read_text(encoding="utf-8") == "changed=false\n"
    assert not body.exists()
    assert pin_path.read_text(encoding="utf-8") == REAL_PIN.read_text(encoding="utf-8")


def test_changed_pin_is_written_with_a_body_that_shows_the_change(tmp_path):
    pin_path = seed_pin(tmp_path)
    before = trials_fetch.read_pin(pin_path)["run_date"]  # the seeded pin's own date
    asked = []

    def fake_fetch(pin_file, dest, log=print):
        asked.append(trials_fetch.read_pin(pin_file)["run_date"])

    with patch.object(trials_fetch, "fetch", side_effect=fake_fetch), \
            patch.object(trials_pin_pr.publish_trials, "file_counts",
                         side_effect=[COUNTS_NEW, COUNTS_OLD]):
        code, out, body = run_main(tmp_path, pin_path, pin_for("2026-12-09"))
    assert code == 0
    # the published file first, then the previous pin's file (before the pin changed)
    assert asked == ["2026-12-09", before]
    assert out.read_text(encoding="utf-8") == "changed=true\n"
    pin = trials_fetch.read_pin(pin_path)
    assert pin == pin_for("2026-12-09")
    text = body.read_text(encoding="utf-8")
    assert "| Studies | 1010 | 1000 | +10 |" in text
    assert "| Recruiting | 190 | 200 | -10 |" in text
    assert "| By invitation | 31 | 30 | +1 |" in text
    assert text.rstrip().endswith("Merge only after the tests check is green.")


def test_published_file_that_cannot_be_read_writes_no_pin(tmp_path):
    pin_path = seed_pin(tmp_path)
    with patch.object(trials_fetch, "http_download",
                      side_effect=trials_fetch.FetchError("HTTP 404")):
        with pytest.raises(trials_fetch.FetchError):
            run_main(tmp_path, pin_path, pin_for("2026-12-09"))
    assert pin_path.read_text(encoding="utf-8") == REAL_PIN.read_text(encoding="utf-8")


def test_previous_file_unreadable_still_opens_with_a_plain_note(tmp_path):
    pin_path = seed_pin(tmp_path)

    def fake_fetch(pin_file, dest, log=print):
        if trials_fetch.read_pin(pin_file)["run_date"] != "2026-12-09":
            raise trials_fetch.FetchError("HTTP 404")

    with patch.object(trials_fetch, "fetch", side_effect=fake_fetch), \
            patch.object(trials_pin_pr.publish_trials, "file_counts", return_value=COUNTS_NEW):
        code, out, body = run_main(tmp_path, pin_path, pin_for("2026-12-09"))
    assert code == 0 and out.read_text(encoding="utf-8") == "changed=true\n"
    text = body.read_text(encoding="utf-8")
    assert "| Studies | 1010 |" in text and "could not be read" in text
    assert "Merge only after the tests check is green." in text


def test_the_script_needs_nothing_but_the_standard_library():
    code = ("import sys; sys.modules['pyarrow'] = None; sys.modules['requests'] = None; "
            f"sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / 'scripts')!r}]; import trials_pin_pr")
    done = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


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
           "GH_CALLS": str(calls), "RUNNER_TEMP": str(tmp_path), "RUN_DATE": "2026-12-09",
           "DEFAULT_BRANCH": "main", "GH_TOKEN": "x",
           "GITHUB_STEP_SUMMARY": str(tmp_path / "summary.md")}
    # What the pin step did: the pin now names the new file.
    (work / "moonlight" / "trials_pin.json").write_text(
        trials_pin_pr.pin_text(pin_for("2026-12-09")), encoding="utf-8")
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
                        f"--title Trials pin: 2026-12-09 --body-file {env['RUNNER_TEMP']}/pr_body.md")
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


# ------------------------------------------------------ the workflow files

def job_text(name: str) -> str:
    text = WORKFLOW.read_text(encoding="utf-8")
    start = text.index(f"\n  {name}:\n") + 1
    rest = text[start + 1:]
    import re
    nxt = re.search(r"^  \S", rest, re.M)
    return text[start:start + 1 + (nxt.start() if nxt else len(rest))]


def test_refresh_job_is_as_on_main_and_exposes_the_values_after_the_upload():
    text = WORKFLOW.read_text(encoding="utf-8")
    main = sh(["git", "show", "origin/main:.github/workflows/refresh-trials.yml"], ROOT,
              check=False).stdout
    top = text[text.index("\npermissions:\n"):text.index("\nconcurrency:")]
    assert top == "\npermissions:\n  contents: read\n  id-token: write\n"
    refresh = job_text("refresh")
    assert "permissions:" not in refresh  # no job-level change: the two above stand
    assert "PUBLISH: ${{ github.event_name == 'schedule' || inputs.dry_run == false }}" in refresh
    assert refresh.index("Upload the dated file, then latest.json last") < \
        refresh.index("- name: Expose the published values") < refresh.index("- name: Summary")
    expose = refresh[refresh.index("- name: Expose the published values"):refresh.index("- name: Summary")]
    assert "if: env.PUBLISH == 'true'" in expose and "id: published" in expose
    for key in ("bucket", "path", "sha256", "bytes", "run_date"):
        assert f"      {key}: ${{{{ steps.published.outputs.{key} }}}}" in refresh
    if main:  # every line of main's refresh job is still there, in order
        kept = [l for l in main.splitlines() if l.strip() and not l.lstrip().startswith("#")]
        now = [l for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")]
        it = iter(now)
        assert all(any(line == other for other in it) for line in kept)


def test_pin_pr_job_runs_only_after_a_real_publish_with_only_three_write_permissions():
    job = job_text("pin-pr")
    assert "needs: refresh" in job
    assert ("if: needs.refresh.result == 'success' && "
            "(github.event_name == 'schedule' || inputs.dry_run == false)") in job
    perms = job[job.index("    permissions:\n"):job.index("    env:")]
    assert perms == ("    permissions:\n      contents: write\n"
                     "      pull-requests: write\n      actions: write\n")
    assert "id-token" not in job
    for banned in ("pip ", "setup-python", "google-github-actions", "gcloud", "npm "):
        assert banned not in job
    assert "ref: ${{ github.event.repository.default_branch }}" in job
    assert "scripts/trials_pin_pr.py" in job
    for key in ("bucket", "path", "sha256", "bytes", "run_date"):
        assert f"needs.refresh.outputs.{key}" in job


def _workflow_on_block(text):
    """The lines under the top-level `on:` key, up to the next top-level key (read as text, no yaml)."""
    lines = text.splitlines()
    start = lines.index("on:") + 1
    block = []
    for line in lines[start:]:
        if line.strip() and not line.startswith((" ", "#")):
            break
        block.append(line)
    return block


def _workflow_triggers(text):
    return {m.group(1) for line in _workflow_on_block(text) if (m := re.match(r"^  (\w+):", line))}


def _workflow_steps(text):
    """The first line of every step: `- name:`, `- uses:`, `- id:` or `- run:` at the step indent."""
    return {line.strip() for line in text.splitlines()
            if re.match(r"^      - (name|uses|id|run):", line)}


def test_tests_workflow_gains_only_workflow_dispatch():
    # Ticket CL3 (MAIN 8) loosened this: it used to pin the exact on: text and the exact added lines.
    # Now, read as plain text: both old triggers are still there, the only triggers added to the
    # file at 98b74f2 (saved in fixtures/workflows/tests_98b74f2.yml) are workflow_dispatch and a
    # push to main, and no step line of that file was removed.
    base = (ROOT / "fixtures" / "workflows" / "tests_98b74f2.yml").read_text(encoding="utf-8")
    text = (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
    triggers = _workflow_triggers(text)
    assert {"pull_request", "workflow_dispatch"} <= triggers
    assert triggers - _workflow_triggers(base) == {"workflow_dispatch", "push"}
    block = _workflow_on_block(text)
    push = block[[n for n, line in enumerate(block) if line == "  push:"][0] + 1]
    assert push == "    branches: [main]"  # push means main only
    removed = _workflow_steps(base) - _workflow_steps(text)
    # Ticket HF1 (MAIN 8): this one step counts as kept when the same step is there with
    # " -c constraints.txt" added. Every other removed step still fails.
    pip = "- run: pip install -r requirements.txt"
    if pip in removed and pip + " -c constraints.txt" in _workflow_steps(text):
        removed.discard(pip)
    assert not removed, f"steps removed: {sorted(removed)}"


# ------------------------------------------- CL1: the branch check comes before the upload

def test_refresh_checks_the_pin_branch_before_the_dated_file_is_uploaded():
    refresh = job_text("refresh")
    check = refresh.index("git ls-remote --exit-code --heads origin")
    assert 'trials-pin-$RUN_DATE' in refresh
    assert refresh.index("- name: Pick today's date") < check
    assert check < refresh.index("- name: Upload the dated file, then latest.json last")
    assert check < refresh.index("publish_trials.py upload")
    # The check is its own step, and does not wait for the sign-in.
    step = refresh[refresh.rindex("- name:", 0, check):check]
    assert "if: env.PUBLISH == 'true'" in step
    assert "already exists" in refresh[check:refresh.index("publish_trials.py upload")]
    # The second guard in pin-pr stays.
    assert "git ls-remote --exit-code --heads origin" in job_text("pin-pr")


def test_refresh_branch_check_stops_before_uploading_when_the_branch_exists(repo):
    work, origin, calls, env = repo
    sh(["git", "push", "-q", "origin", "main:trials-pin-2026-12-09"], work)
    script = step_script("Stop if the pin branch already exists")
    done = subprocess.run(["bash", "-e", "-c", script], cwd=work, env=env,
                          capture_output=True, text=True)
    assert done.returncode == 1
    assert "Branch trials-pin-2026-12-09 already exists" in done.stdout + done.stderr
    free = subprocess.run(["bash", "-e", "-c", script], cwd=work,
                          env={**env, "RUN_DATE": "2026-12-10"}, capture_output=True, text=True)
    assert free.returncode == 0, free.stdout + free.stderr
