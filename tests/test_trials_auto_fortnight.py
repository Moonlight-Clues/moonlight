"""Ticket TRIALS-AUTO (Shreshth, 17 Dec 2026): the trials file refreshes itself every 7 days (ticket SIGN1,
Shreshth, 17 Dec 2026; it was every 14 days).

No network and no GitHub: the one GitHub function (trials_pin_pr.gh_api), the one web function
(trials_pin_pr.http_get) and sleep are replaced; workflow steps are run for real in a throw-away git
repository with a fake `gh`, as tests/test_trials_pin_pr_r7c.py does.
"""

import datetime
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

WORKFLOW = ROOT / ".github" / "workflows" / "refresh-trials.yml"
REAL_PIN = ROOT / "moonlight" / "trials_pin.json"
SETTING = ("Settings > Actions > General > Workflow permissions > "
           "Allow GitHub Actions to create and approve pull requests")
REPO = "Moonlight-Clues/moonlight"
HEAD = "a" * 40


def pin_file(tmp_path, run_date):
    pin = json.loads(REAL_PIN.read_text(encoding="utf-8"))
    pin.update(run_date=run_date, path=f"trials/{run_date}/trials.sqlite")
    path = tmp_path / "trials_pin.json"
    path.write_text(trials_pin_pr.pin_text(pin), encoding="utf-8")
    return path


# ------------------------------------------------------------------ 1. the 7-day rule (SIGN1)

@pytest.mark.parametrize("today, event, runs", [
    ("2026-12-20", "schedule", False),           # 6 days after 2026-12-14: no run
    ("2026-12-21", "schedule", True),            # 7 days: run
    ("2026-12-28", "schedule", True),            # 14 days: a run was missed, so run
    ("2026-12-15", "schedule", False),           # 1 day
    ("2026-12-15", "workflow_dispatch", True),   # by hand: always
    ("2026-12-14", "workflow_dispatch", True),
])
def test_the_7_day_rule(tmp_path, today, event, runs):
    path = pin_file(tmp_path, "2026-12-14")
    found, why = trials_pin_pr.due(path, datetime.date.fromisoformat(today), event)
    assert found is runs
    assert why


def test_due_writes_run_false_and_exits_cleanly_6_days_on(tmp_path):
    path = pin_file(tmp_path, "2026-12-14")
    out = tmp_path / "out"
    code = trials_pin_pr.main(["due", "--pin", str(path), "--today", "2026-12-20",
                               "--event", "schedule", "--github-output", str(out)])
    assert code == 0
    assert out.read_text(encoding="utf-8") == "run=false\n"
    code = trials_pin_pr.main(["due", "--pin", str(path), "--today", "2026-12-21",
                               "--event", "schedule", "--github-output", str(out)])
    assert code == 0
    assert out.read_text(encoding="utf-8").splitlines()[-1] == "run=true"


def test_the_real_pin_is_due_again_seven_days_after_its_run_date():
    run_date = datetime.date.fromisoformat(trials_fetch.read_pin(REAL_PIN)["run_date"])
    assert trials_pin_pr.due(REAL_PIN, run_date + datetime.timedelta(days=6), "schedule")[0] is False
    assert trials_pin_pr.due(REAL_PIN, run_date + datetime.timedelta(days=7), "schedule")[0] is True


def test_no_word_says_14_days_or_fortnight_for_the_refresh():
    """SIGN1: the workflow, the script and the docs say 7 days / every week. The site's 14-day
    freshness limit (api.RECRUITING_USE_BY_DAYS) is a different thing and keeps its words."""
    import re
    for path in (WORKFLOW, ROOT / "scripts" / "trials_pin_pr.py"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"14[ -]day|fortnight|every second Monday", text, re.I), path
        assert "7 days" in text, path
    assert trials_pin_pr.DUE_DAYS == 7
    docs = (ROOT / "docs" / "TRIALS_REFRESH.md").read_text(encoding="utf-8")
    assert "every 14 days" not in docs and "14-day rule" not in docs and "every second Monday" not in docs
    assert "every 7 days" in docs
    claude = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert "refreshed and pinned by itself every 7 days, docs/TRIALS_REFRESH.md" in claude


def job_text(name):
    text = WORKFLOW.read_text(encoding="utf-8")
    start = text.index(f"\n  {name}:\n") + 1
    import re
    rest = text[start + 1:]
    nxt = re.search(r"^  \S", rest, re.M)
    return text[start:start + 1 + (nxt.start() if nxt else len(rest))]


def test_the_workflow_asks_first_and_refresh_waits_for_the_answer():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert 'cron: "17 3 * * 1"' in text  # still Mondays
    assert text.index("\n  due:\n") < text.index("\n  refresh:\n")
    due = job_text("due")
    assert "scripts/trials_pin_pr.py due" in due and '--event "$GITHUB_EVENT_NAME"' in due
    assert "permissions:" not in due  # the top-level read-only two
    refresh = job_text("refresh")
    assert "    needs: due\n" in refresh
    assert "    if: needs.due.outputs.run == 'true'\n" in refresh


# ------------------------------------------------------------------ 2. the comments say 26.12

def test_no_comment_says_scheduled_runs_use_26_09():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "26.09" not in text
    assert "ot_pin.json" in text


# ------------------------------------------------------------------ 3. the setting, named

def step_script(name):
    lines = WORKFLOW.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == f"- name: {name}")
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
    origin = tmp_path / "origin.git"
    work = tmp_path / "work"
    sh(["git", "init", "-q", "--bare", "-b", "main", str(origin)], tmp_path)
    sh(["git", "init", "-q", "-b", "main", str(work)], tmp_path)
    sh(["git", "config", "user.name", "t"], work)
    sh(["git", "config", "user.email", "t@example.invalid"], work)
    (work / "moonlight").mkdir()
    (work / "moonlight" / "trials_pin.json").write_text(
        pin_file(tmp_path, "2026-12-14").read_text(encoding="utf-8"), encoding="utf-8")
    sh(["git", "add", "."], work)
    sh(["git", "commit", "-q", "-m", "start"], work)
    sh(["git", "remote", "add", "origin", str(origin)], work)
    sh(["git", "push", "-q", "origin", "main"], work)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (tmp_path / "pr_body.md").write_text("the body\n", encoding="utf-8")
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
           "GH_CALLS": str(tmp_path / "gh_calls.txt"), "RUNNER_TEMP": str(tmp_path),
           "RUN_DATE": "2026-12-28", "DEFAULT_BRANCH": "main", "GH_TOKEN": "x",
           "GITHUB_REPOSITORY": REPO, "GITHUB_SERVER_URL": "https://github.com",
           "GITHUB_OUTPUT": str(tmp_path / "github_output"),
           "GITHUB_STEP_SUMMARY": str(tmp_path / "summary.md")}
    (work / "moonlight" / "trials_pin.json").write_text(
        pin_file(tmp_path, "2026-12-28").read_text(encoding="utf-8"), encoding="utf-8")
    return work, origin, bin_dir, env


def fake_gh(bin_dir, refuse_create):
    script = '#!/bin/sh\nprintf "%s\\n" "$*" >> "$GH_CALLS"\n'
    if refuse_create:
        script += ('case "$1 $2" in "pr create") echo "pull request create failed: GraphQL: GitHub Actions '
                   'is not permitted to create or approve pull requests (createPullRequest)" >&2; exit 1;; esac\n')
    else:
        script += 'case "$1 $2" in "pr create") echo "https://github.com/x/y/pull/77";; esac\n'
    (bin_dir / "gh").write_text(script, encoding="utf-8")
    (bin_dir / "gh").chmod(0o755)


def run_step(work, env, name="Open the pin pull request and start its tests"):
    return subprocess.run(["bash", "-e", "-c", step_script(name)], cwd=work, env=env,
                          capture_output=True, text=True)


def test_a_refused_pull_request_names_the_setting_and_how_to_clear_the_branch(repo):
    work, origin, bin_dir, env = repo
    fake_gh(bin_dir, refuse_create=True)
    done = run_step(work, env)
    said = done.stdout + done.stderr
    assert done.returncode != 0
    assert SETTING in said
    assert "git push origin --delete trials-pin-2026-12-28" in said
    assert "trials-pin-2026-12-28" in sh(["git", "branch", "--list"], origin).stdout


def test_an_existing_branch_says_how_to_clear_it_and_names_the_setting(repo):
    work, origin, bin_dir, env = repo
    fake_gh(bin_dir, refuse_create=False)
    sh(["git", "push", "-q", "origin", "main:trials-pin-2026-12-28"], work)
    for name in ("Open the pin pull request and start its tests", "Stop if the pin branch already exists"):
        done = run_step(work, env, name)
        said = done.stdout + done.stderr
        assert done.returncode == 1, name
        assert "Branch trials-pin-2026-12-28 already exists" in said
        assert "git push origin --delete trials-pin-2026-12-28" in said
        assert SETTING in said


def test_an_opened_pull_request_gives_its_number(repo):
    work, origin, bin_dir, env = repo
    fake_gh(bin_dir, refuse_create=False)
    done = run_step(work, env)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "pr=77" in pathlib.Path(env["GITHUB_OUTPUT"]).read_text(encoding="utf-8").splitlines()
    calls = pathlib.Path(env["GH_CALLS"]).read_text(encoding="utf-8").splitlines()
    assert calls[-1] == "workflow run tests.yml --ref trials-pin-2026-12-28"


def test_the_setting_is_in_the_script_and_the_docs():
    assert SETTING in trials_pin_pr.CREATE_SETTING
    docs = (ROOT / "docs" / "TRIALS_REFRESH.md").read_text(encoding="utf-8")
    assert SETTING in docs


# ------------------------------------------------------------------ 4. auto-merge

class FakeGitHub:
    """Answers the GitHub REST paths the merge step reads, and writes down every call."""

    def __init__(self, files=("moonlight/trials_pin.json",), required=("suite (part 1 of 4)",),
                 jobs=(("suite (part 1 of 4)", "success"), ("workflow lint", "success")),
                 merge_refused=False, rules=()):
        self.files, self.required, self.jobs = list(files), list(required), list(jobs)
        self.merge_refused, self.rules = merge_refused, list(rules)
        self.calls = []

    def __call__(self, path, method="GET", fields=None):
        self.calls.append((method, path, dict(fields or {})))
        if method == "PUT" and path.endswith("/merge"):
            if self.merge_refused:
                raise trials_pin_pr.GitHubError("HTTP 405: Required status check is expected")
            return {"merged": True, "sha": "b" * 40}
        if path == f"repos/{REPO}/pulls/77":
            return {"state": "open", "head": {"sha": HEAD, "ref": "trials-pin-2026-12-28"},
                    "base": {"ref": "main"}}
        if path.startswith(f"repos/{REPO}/pulls/77/files"):
            return [{"filename": name} for name in self.files]
        if path == f"repos/{REPO}/branches/main":
            return {"protected": bool(self.required),
                    "protection": {"required_status_checks": {"contexts": self.required, "checks": []}}}
        if path == f"repos/{REPO}/rules/branches/main":
            return self.rules
        if path.startswith(f"repos/{REPO}/actions/runs?"):
            assert f"head_sha={HEAD}" in path
            return {"workflow_runs": [{"id": 9, "status": "completed", "head_sha": HEAD}]}
        if path.startswith(f"repos/{REPO}/actions/runs/9/jobs"):
            return {"jobs": [{"name": n, "status": "completed", "conclusion": c} for n, c in self.jobs]}
        raise AssertionError(f"unexpected call {method} {path}")

    def merged(self):
        return any(method == "PUT" for method, _, _ in self.calls)


FACTS = {"new_recruiting": 20500, "old_recruiting": 20000}


def run_merge(tmp_path, github, gates="passed", facts=FACTS):
    facts_path = tmp_path / "facts.json"
    facts_path.write_text(json.dumps(facts), encoding="utf-8")
    out = tmp_path / "github_output"
    summary = tmp_path / "summary.md"
    with patch.object(trials_pin_pr, "gh_api", github), \
            patch.object(trials_pin_pr, "_sleep", lambda s: None):
        code = trials_pin_pr.main(["merge", "--repo", REPO, "--pr", "77", "--base", "main",
                                   "--gates", gates, "--facts", str(facts_path), "--wait", "60",
                                   "--github-output", str(out), "--summary", str(summary)])
    said = summary.read_text(encoding="utf-8") if summary.exists() else ""
    return code, out.read_text(encoding="utf-8") if out.exists() else "", said


def test_every_condition_met_merges_with_the_head_it_checked(tmp_path):
    github = FakeGitHub()
    code, out, said = run_merge(tmp_path, github)
    assert code == 0, said
    assert "merged=true" in out.splitlines()
    put = [c for c in github.calls if c[0] == "PUT"]
    assert put == [("PUT", f"repos/{REPO}/pulls/77/merge", {"sha": HEAD, "merge_method": "merge"})]
    # never an approval, never an admin path
    assert not any("reviews" in path or "enforce_admins" in path for _, path, _ in github.calls)


def test_a_failing_a_pull_request_that_changes_another_file_stays_open(tmp_path):
    github = FakeGitHub(files=("moonlight/trials_pin.json", "moonlight/expanded_access.json"))
    code, out, said = run_merge(tmp_path, github)
    assert code == 1 and not github.merged()
    assert "moonlight/expanded_access.json" in said and "stays open" in said


def test_b_failing_gates_not_passed_stays_open(tmp_path):
    for gates in ("", "failed", "announced"):
        github = FakeGitHub()
        code, out, said = run_merge(tmp_path, github, gates=gates)
        assert code == 1 and not github.merged(), gates
        assert "stays open" in said


@pytest.mark.parametrize("jobs", [
    (("suite (part 1 of 4)", "failure"), ("workflow lint", "success")),
    (("suite (part 1 of 4)", "success"), ("workflow lint", "failure")),     # any red check stops it
    (("workflow lint", "success"),),                                         # the required one never ran
    (("suite (part 1 of 4)", "cancelled"), ("workflow lint", "success")),
])
def test_c_failing_a_red_or_missing_check_stays_open(tmp_path, jobs):
    github = FakeGitHub(jobs=jobs)
    code, out, said = run_merge(tmp_path, github)
    assert code == 1 and not github.merged()
    assert "stays open" in said


def test_c_failing_no_required_checks_on_main_stays_open_and_says_where(tmp_path):
    github = FakeGitHub(required=())
    code, out, said = run_merge(tmp_path, github)
    assert code == 1 and not github.merged()
    assert "no required checks" in said
    assert "Settings > Branches" in said


def test_c_reads_required_checks_from_rulesets_too(tmp_path):
    rules = [{"type": "required_status_checks",
              "parameters": {"required_status_checks": [{"context": "registry check (mcp-publisher validate)"}]}}]
    github = FakeGitHub(required=(), rules=rules)  # the ruleset's check never ran
    code, out, said = run_merge(tmp_path, github)
    assert code == 1 and not github.merged()
    assert "registry check (mcp-publisher validate)" in said


@pytest.mark.parametrize("facts", [
    {"new_recruiting": 22001, "old_recruiting": 20000},   # +10.0 % and one more
    {"new_recruiting": 17999, "old_recruiting": 20000},
    {"new_recruiting": 20000, "old_recruiting": None},    # the last file could not be read
    {},
])
def test_d_failing_recruiting_jump_stays_open(tmp_path, facts):
    github = FakeGitHub()
    code, out, said = run_merge(tmp_path, github, facts=facts)
    assert code == 1 and not github.merged()
    assert "Recruiting" in said and "stays open" in said


def test_d_the_limit_is_the_workflow_s_own_jump_limit():
    assert trials_pin_pr.RECRUITING_LIMIT == trials_pin_pr.publish_trials.RECRUITING_LIMIT
    assert trials_pin_pr.recruiting_within(22000, 20000)[0] is True     # exactly +10 %
    assert trials_pin_pr.recruiting_within(22001, 20000)[0] is False


def test_github_refusing_the_merge_fails_loudly_and_is_not_retried(tmp_path):
    github = FakeGitHub(merge_refused=True)
    code, out, said = run_merge(tmp_path, github)
    assert code == 1
    assert sum(1 for c in github.calls if c[0] == "PUT") == 1
    assert "stays open" in said


def test_checks_still_running_at_the_limit_stay_open(tmp_path):
    github = FakeGitHub()
    original = github.__call__

    def running(path, method="GET", fields=None):
        if path.startswith(f"repos/{REPO}/actions/runs?"):
            github.calls.append((method, path, {}))
            return {"workflow_runs": [{"id": 9, "status": "in_progress", "head_sha": HEAD}]}
        return original(path, method, fields)

    clock = iter(range(0, 10_000, 30))
    with patch.object(trials_pin_pr, "_clock", lambda: next(clock)):
        code, out, said = run_merge(tmp_path, running)
    assert code == 1 and not any(c[0] == "PUT" for c in github.calls)
    assert "still running" in said


def test_the_merge_job_has_no_new_permission_and_never_approves():
    job = job_text("pin-pr")
    perms = job[job.index("    permissions:\n"):job.index("    env:")]
    assert perms == ("    permissions:\n      contents: write\n"
                     "      pull-requests: write\n      actions: write\n")
    for banned in ("--admin", "gh pr review", "--approve", "enforce_admins", "secrets."):
        assert banned not in job
    assert "scripts/trials_pin_pr.py merge" in job
    assert "needs.refresh.outputs.gates" in job


def test_refresh_says_its_gates_passed_only_after_the_check_step():
    refresh = job_text("refresh")
    assert "      gates: ${{ steps.gates.outputs.gates }}\n" in refresh
    assert refresh.index("- name: Check every gate") < refresh.index("id: gates")


# ------------------------------------------------------------------ 5. expanded access

def test_the_expanded_access_gate_fails_the_run_when_shown_records_change(tmp_path):
    path = pin_file(tmp_path, "2026-12-14")
    views = iter(["view-before", "view-after"])

    def fake_fetch(pin_file, dest, log=print):
        pass

    counts = {"studies": 1000, "recruiting": 200, "by_invitation": 30}
    with patch.object(trials_pin_pr, "expanded_access_view", lambda: next(views)), \
            patch.object(trials_fetch, "fetch", side_effect=fake_fetch), \
            patch.object(trials_pin_pr.publish_trials, "file_counts", return_value=counts):
        new_pin = {**trials_fetch.read_pin(path), "run_date": "2026-12-28",
                   "path": "trials/2026-12-28/trials.sqlite"}
        with pytest.raises(trials_pin_pr.GateFailed, match="expanded-access"):
            trials_pin_pr.run(new_pin, path, None)
    # the pin is put back: nothing points at the new file
    assert trials_fetch.read_pin(path)["run_date"] == "2026-12-14"


def test_the_expanded_access_view_is_the_real_page_data_and_reads_no_trials_file():
    first = trials_pin_pr.expanded_access_view()
    assert isinstance(first, str) and len(first) == 64
    with patch.object(trials_fetch, "read_pin", side_effect=AssertionError("pin read")):
        assert trials_pin_pr.expanded_access_view() == first


def test_unchanged_expanded_access_lets_the_pin_through_and_writes_the_facts(tmp_path):
    path = pin_file(tmp_path, "2026-12-14")
    facts = tmp_path / "facts.json"
    counts = [{"studies": 1010, "recruiting": 205, "by_invitation": 31},
              {"studies": 1000, "recruiting": 200, "by_invitation": 30}]
    with patch.object(trials_fetch, "fetch", lambda *a, **k: None), \
            patch.object(trials_pin_pr.publish_trials, "file_counts", side_effect=counts):
        code = trials_pin_pr.main([
            "--bucket", "moonlight-clues-data", "--path", "trials/2026-12-28/trials.sqlite",
            "--sha256", "c" * 64, "--bytes", "5", "--run-date", "2026-12-28", "--pin", str(path),
            "--facts-out", str(facts)])
    assert code == 0
    assert json.loads(facts.read_text(encoding="utf-8")) == {
        "new_recruiting": 205, "old_recruiting": 200, "run_date": "2026-12-28"}


# ------------------------------------------------------------------ 6. the live check

def test_live_check_says_when_the_site_shows_the_new_date(tmp_path):
    answers = iter([(200, json.dumps({"recruiting": {"checked": "2026-12-14"}})),
                    (200, json.dumps({"recruiting": {"checked": "2026-12-28"}}))])
    summary = tmp_path / "s.md"
    with patch.object(trials_pin_pr, "http_get", lambda url: next(answers)), \
            patch.object(trials_pin_pr, "_sleep", lambda s: None):
        code = trials_pin_pr.main(["live-check", "--site", "https://example.org", "--run-date", "2026-12-28",
                                   "--wait", "2400", "--summary", str(summary)])
    assert code == 0
    assert "shows trials checked 2026-12-28" in summary.read_text(encoding="utf-8")


def test_live_check_says_so_when_the_date_never_comes(tmp_path):
    summary = tmp_path / "s.md"
    clock = iter(range(0, 100_000, 60))
    with patch.object(trials_pin_pr, "http_get",
                      lambda url: (200, json.dumps({"recruiting": {"checked": "2026-12-14"}}))), \
            patch.object(trials_pin_pr, "_sleep", lambda s: None), \
            patch.object(trials_pin_pr, "_clock", lambda: next(clock)):
        code = trials_pin_pr.main(["live-check", "--site", "https://example.org", "--run-date", "2026-12-28",
                                   "--wait", "2400", "--summary", str(summary)])
    text = summary.read_text(encoding="utf-8")
    assert code == 0  # a line in the summary, not a red run
    assert "NOT" in text and "2026-12-14" in text and "2026-12-28" in text


def test_the_live_check_runs_after_the_merge():
    job = job_text("pin-pr")
    assert job.index("scripts/trials_pin_pr.py merge") < job.index("scripts/trials_pin_pr.py live-check")
    assert "vars.SITE_URL" in job


def test_the_script_still_needs_only_the_standard_library():
    code = ("import sys; sys.modules['pyarrow'] = None; sys.modules['requests'] = None; "
            f"sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / 'scripts')!r}]; import trials_pin_pr; "
            "trials_pin_pr.expanded_access_view()")
    done = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


# ------------------------------------------------------------------ 7. docs and CLAUDE.md

def test_the_docs_page_and_the_claude_md_line():
    docs = (ROOT / "docs" / "TRIALS_REFRESH.md").read_text(encoding="utf-8")
    for words in ("7 days", "Allow auto-merge", "Settings > Branches", "workflow_dispatch",
                  "dry_run", "expanded access"):
        assert words in docs, words
    assert "docs/TRIALS_REFRESH.md" in (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
