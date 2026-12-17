"""Ticket R7c. After a real publish, write moonlight/trials_pin.json for the
pull request the weekly run opens (job pin-pr in
.github/workflows/refresh-trials.yml). Standard library only: that job installs
nothing and has no Google sign-in.

    python scripts/trials_pin_pr.py --bucket NAME --path trials/D/trials.sqlite \
        --sha256 HEX --bytes N --run-date D --pin moonlight/trials_pin.json \
        --body-out pr_body.md [--github-output "$GITHUB_OUTPUT"]

The five values are the ones the refresh job published (its job outputs). This
writes the pin in exactly the format ticket R7b uses (key order bucket, path,
sha256, bytes, run_date; two-space indent; one newline at the end) and checks
it with moonlight.trials_fetch.read_pin.

    pin unchanged   writes nothing, prints "changed=false" (no pull request)
    pin changed     writes the pin and the pull request text, "changed=true"

Before writing, the published file is fetched from the public bucket the way
the site build fetches it (moonlight.trials_fetch.fetch: size, sha256, opens,
run date all checked) and its studies, recruiting and by-invitation counts are
read. If that fails the script stops and writes no pin: no pull request points
at a file that cannot be read. The previous pin's file is read the same way for
the "change" column; if only that fails the pull request is still opened, with
a note.

The network is used through moonlight.trials_fetch.http_download only, so
tests replace that one function.

Ticket TRIALS-AUTO (Shreshth, 17 Dec 2026): the file refreshes itself every 7 days (ticket SIGN1). Three more
commands, still standard library only (docs/TRIALS_REFRESH.md):

    trials_pin_pr.py due --pin moonlight/trials_pin.json --today D --event NAME [--github-output F]
        "run=true" when 7 days or more have passed since the pin's run_date, or the run was
        started by hand (workflow_dispatch); else "run=false", and the run publishes nothing.

    trials_pin_pr.py merge --repo O/R --pr N --base main --gates G --facts F [--wait S] ...
        Merges the pin pull request only when ALL hold: (a) it changes moonlight/trials_pin.json
        and nothing else; (b) the refresh job's gates passed (G is "passed"); (c) main has at least
        one required check, every required check is green on the pull request's head, and no
        other check on that head is red; (d) the new file's recruiting count is within the
        refresh's own jump limit (publish_trials.RECRUITING_LIMIT) of the last pinned file's.
        Otherwise the pull request stays open and the command exits 1. It never approves, never
        uses an admin path, and merges only the head it checked (sha). GitHub's own rules still
        decide: a refused merge is a failure, never retried.

    trials_pin_pr.py live-check --site URL --run-date D [--wait S] [--summary F]
        After the merge: does the live site's trials "checked" date (the PAH page's
        /api/clues recruiting block) show D within S seconds? One summary line either way.

The pin step also runs the expanded access gate: the /expanded-access data (moonlight.expanded_access,
read from its own three files) is the same before and after the pin is written, or the pin is put
back and the run fails. With --facts-out it writes the recruiting counts the merge step reads.

The network is used through trials_fetch.http_download, gh_api and http_get only, so tests replace
those. Nothing else is merged by this code.
"""

import argparse
import datetime
import hashlib
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
import pathlib
import sqlite3
import sys
import tempfile
import zlib
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import publish_trials  # noqa: E402  (standard library only: no pyarrow needed)
from moonlight import trials_fetch  # noqa: E402

PIN_FILE = ROOT / "moonlight" / "trials_pin.json"
MERGE_LINE = "Merge only after the tests check is green."
COUNT_NAMES = (("studies", "Studies"), ("recruiting", "Recruiting"),
               ("by_invitation", "By invitation"))

# Ticket TRIALS-AUTO.
DUE_DAYS = 7  # ticket SIGN1 (Shreshth, 17 Dec 2026): every week, was 14
BY_HAND = "workflow_dispatch"
RECRUITING_LIMIT = publish_trials.RECRUITING_LIMIT  # the refresh's own jump limit, not a new one
PIN_NAME = "moonlight/trials_pin.json"
GATES_PASSED = "passed"
GREEN = ("success", "skipped", "neutral")
WAIT_SECONDS = 90 * 60     # tests.yml's suite can take up to 60 minutes
POLL_SECONDS = 60
PAH = "MONDO_0015924"      # the page scripts/check_deploy.py already reads
CREATE_SETTING = ("Settings > Actions > General > Workflow permissions > "
                  "Allow GitHub Actions to create and approve pull requests")
PROTECTION_SETTING = ("Settings > Branches > Branch protection rules (or Settings > Rules > Rulesets) "
                      "for main > Require status checks to pass before merging")
STAYS_OPEN = "The pin pull request stays open for a person to look at."


class GateFailed(RuntimeError):
    """A TRIALS-AUTO gate stopped the run."""


class GitHubError(RuntimeError):
    """A GitHub REST call failed."""


def make_pin(bucket: str, path: str, sha256: str, size: int, run_date: str) -> dict:
    """The pin for the file just published, keys in R7b's order."""
    return {"bucket": bucket, "path": path, "sha256": sha256, "bytes": size,
            "run_date": run_date}


def pin_text(pin: dict) -> str:
    """Exactly how R7b wrote moonlight/trials_pin.json."""
    return json.dumps(pin, indent=2) + "\n"


def write_pin(pin_path: pathlib.Path, pin: dict) -> bool:
    """Write pin to pin_path, checked with read_pin before it replaces the old
    one. Returns False (and writes nothing) when the pin is already this."""
    pin_path = pathlib.Path(pin_path)
    try:
        old = trials_fetch.read_pin(pin_path)
    except trials_fetch.FetchError:
        old = None
    handle, name = tempfile.mkstemp(prefix=".pin-", suffix=".tmp", dir=pin_path.parent)
    part = pathlib.Path(name)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(pin_text(pin))
        if trials_fetch.read_pin(part) != pin:
            raise trials_fetch.FetchError("the pin read back is not the pin written")
        if old == pin:
            return False
        os.replace(part, pin_path)
    finally:
        part.unlink(missing_ok=True)
    return True


def counts_of(pin_path: pathlib.Path,
              fetch: Callable = None, counts: Callable = None) -> dict:
    """The counts in the file the pin at pin_path names. Raises if that file
    cannot be fetched (and checked) and read."""
    fetch = fetch or trials_fetch.fetch
    counts = counts or publish_trials.file_counts
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp) / "trials.sqlite"
        fetch(pin_path, out, log=lambda line: None)
        return counts(out)


def previous_counts(pin_path: pathlib.Path) -> Optional[dict]:
    """counts_of, or None if the file cannot be fetched and read."""
    try:
        return counts_of(pin_path)
    except (trials_fetch.FetchError, OSError, sqlite3.Error, zlib.error,
            ValueError, TypeError):
        return None


def body_text(pin: dict, new_counts: dict, old_pin: Optional[dict],
              old_counts: Optional[dict]) -> str:
    lines = [f"The trials refresh (every 7 days) published `gs://{pin['bucket']}/{pin['path']}` "
             f"({pin['bytes']} bytes, run {pin['run_date']}).",
             "This changes `moonlight/trials_pin.json` to that file.", ""]
    if old_pin is not None and old_counts is not None:
        lines += [f"| | This file ({pin['run_date']}) | Previous pin ({old_pin['run_date']}) | Change |",
                  "|---|---:|---:|---:|"]
        for key, label in COUNT_NAMES:
            now, before = int(new_counts[key]), int(old_counts[key])
            lines.append(f"| {label} | {now} | {before} | {now - before:+d} |")
    else:
        lines += ["| | This file |", "|---|---:|"]
        for key, label in COUNT_NAMES:
            lines.append(f"| {label} | {int(new_counts[key])} |")
        lines += ["", "The previous pin's file could not be read, so there is no change to show."]
    lines += ["", MERGE_LINE, ""]
    return "\n".join(lines)


def expanded_access_view() -> str:
    """Ticket TRIALS-AUTO. A sha256 of everything /expanded-access shows (its shown records, the
    waiting and left-out ids and the pin date), built by moonlight.expanded_access from its own
    three files, as the page builds it."""
    from moonlight import expanded_access
    pin_date, records = expanded_access.read_records()
    data = expanded_access.build(expanded_access.read_decisions(), records, expanded_access.read_pins(),
                                 pin_date, expanded_access.read_unmatched())
    return hashlib.sha256(repr(data).encode("utf-8")).hexdigest()


def run(pin: dict, pin_path: pathlib.Path, body_out: Optional[pathlib.Path],
        log: Callable[[str], None] = print, facts: Optional[dict] = None) -> bool:
    """Write the pin and the pull request text. True if the pin changed. facts, when given, gets
    the new and the last file's recruiting counts (ticket TRIALS-AUTO)."""
    pin_path = pathlib.Path(pin_path)
    try:
        old_pin = trials_fetch.read_pin(pin_path)
    except trials_fetch.FetchError:
        old_pin = None
    if old_pin == pin:
        log(f"trials pin already names {pin['path']}: no pull request")
        return False
    # The new file must be readable, and is checked against the pin, first.
    with tempfile.TemporaryDirectory() as tmp:
        candidate = pathlib.Path(tmp) / "trials_pin.json"
        candidate.write_text(pin_text(pin), encoding="utf-8")
        trials_fetch.read_pin(candidate)
        new_counts = counts_of(candidate)
    # The previous pin's file is read before the pin is replaced.
    old_counts = previous_counts(pin_path) if old_pin is not None else None
    # Ticket TRIALS-AUTO: expanded access does not move with the pin.
    before = expanded_access_view()
    old_text = pin_path.read_text(encoding="utf-8") if pin_path.exists() else None
    write_pin(pin_path, pin)
    if expanded_access_view() != before:
        if old_text is not None:
            pin_path.write_text(old_text, encoding="utf-8")
        raise GateFailed("the new trials pin would change what /expanded-access shows. Its records and "
                         "decisions file are read by hand and do not move with the pin: the pin was put "
                         "back and no pull request is opened.")
    if facts is not None:
        facts.update(new_recruiting=int(new_counts["recruiting"]),
                     old_recruiting=int(old_counts["recruiting"]) if old_counts else None,
                     run_date=pin["run_date"])
    log(f"trials pin now names {pin['path']} (was "
        f"{old_pin['path'] if old_pin else 'no readable pin'})")
    if body_out is not None:
        pathlib.Path(body_out).write_text(
            body_text(pin, new_counts, old_pin, old_counts), encoding="utf-8")
    return True


# ---------------------------------------------------------------- tickets TRIALS-AUTO and SIGN1: every 7 days

def due(pin_path: pathlib.Path, today: datetime.date, event: str) -> Tuple[bool, str]:
    """(run?, why). A run by hand always runs; otherwise 7 days or more since the pin's run_date."""
    if event == BY_HAND:
        return True, "started by hand: the 7-day rule does not apply"
    run_date = datetime.date.fromisoformat(trials_fetch.read_pin(pin_path)["run_date"])
    days = (today - run_date).days
    if days >= DUE_DAYS:
        return True, f"{days} days since the pinned file's run_date {run_date}: a refresh is due"
    return False, (f"{days} days since the pinned file's run_date {run_date}; the next refresh is on or "
                   f"after {run_date + datetime.timedelta(days=DUE_DAYS)}. Nothing built or published.")


# ---------------------------------------------------------------- ticket TRIALS-AUTO: the merge

def gh_api(path: str, method: str = "GET", fields: Optional[Dict[str, str]] = None):
    """The one GitHub function: `gh api` (REST), answer parsed as JSON. Raises GitHubError."""
    args = ["gh", "api", "-X", method, path]
    for key, value in (fields or {}).items():
        args += ["-f", f"{key}={value}"]
    done = subprocess.run(args, capture_output=True, text=True)
    if done.returncode != 0:
        raise GitHubError(f"gh api {method} {path}: {(done.stderr or done.stdout).strip()[-400:]}")
    return json.loads(done.stdout) if done.stdout.strip() else None


def _clock() -> float:
    return time.monotonic()


def _sleep(seconds: float) -> None:
    time.sleep(seconds)


def recruiting_within(new: Optional[int], old: Optional[int]) -> Tuple[bool, str]:
    """(d) The new file's recruiting count within the refresh's own jump limit of the last file's."""
    if new is None or old is None:
        return False, "Recruiting: the last pinned file's count could not be read, so the jump cannot be checked"
    _, ok, said = publish_trials._within("recruiting", int(new), int(old), RECRUITING_LIMIT)
    return ok, f"Recruiting: {said}"


def required_checks(repo: str, base: str, api: Callable) -> List[str]:
    """Every check name main requires, from branch protection and from rulesets."""
    names = []
    branch = api(f"repos/{repo}/branches/{base}") or {}
    found = ((branch.get("protection") or {}).get("required_status_checks") or {})
    names += list(found.get("contexts") or [])
    names += [c.get("context") for c in found.get("checks") or [] if c.get("context")]
    for rule in api(f"repos/{repo}/rules/branches/{base}") or []:
        if rule.get("type") == "required_status_checks":
            for c in (rule.get("parameters") or {}).get("required_status_checks") or []:
                if c.get("context"):
                    names.append(c["context"])
    return sorted(set(names))


def head_checks(repo: str, sha: str, api: Callable, limit: float) -> Tuple[Optional[Dict[str, str]], str]:
    """Wait for every GitHub Actions run on sha to finish (at most limit seconds), then
    ({check name: conclusion}, "") or (None, why). A job's name is its check's name."""
    deadline = _clock() + limit
    while True:
        runs = (api(f"repos/{repo}/actions/runs?head_sha={sha}&per_page=100") or {}).get("workflow_runs") or []
        runs = [r for r in runs if r.get("head_sha", sha) == sha]
        if runs and all(r.get("status") == "completed" for r in runs):
            break
        if _clock() + POLL_SECONDS > deadline:
            return None, (f"checks on {sha[:12]} still running (or never started) after "
                          f"{int(limit // 60)} minutes")
        _sleep(POLL_SECONDS)
    found: Dict[str, str] = {}
    for run_ in runs:
        jobs = (api(f"repos/{repo}/actions/runs/{run_['id']}/jobs?per_page=100") or {}).get("jobs") or []
        for job in jobs:
            conclusion = job.get("conclusion") or job.get("status") or "unknown"
            # a name seen twice (a re-run) is green only if every one is
            if found.get(job["name"], "success") in GREEN:
                found[job["name"]] = conclusion
    return found, ""


def merge_reasons(files: Sequence[str], gates: str, facts: dict) -> List[str]:
    """Conditions (a), (b) and (d): each one that fails, in words. Empty: all three hold."""
    reasons = []
    if list(files) != [PIN_NAME]:
        others = [f for f in files if f != PIN_NAME] or ["(no files)"]
        reasons.append(f"(a) the pull request must change {PIN_NAME} and nothing else; it also changes: "
                       + ", ".join(others))
    if gates != GATES_PASSED:
        reasons.append(f"(b) the refresh job's own gates did not all pass plainly (gates={gates!r}; "
                       "an announced jump counts as not plain)")
    ok, said = recruiting_within(facts.get("new_recruiting"), facts.get("old_recruiting"))
    if not ok:
        reasons.append(f"(d) {said}")
    return reasons


def check_reasons(required: Sequence[str], checks: Dict[str, str]) -> List[str]:
    """Condition (c): main requires at least one check, each is green, and no check is red."""
    if not required:
        return [f"(c) main has no required checks, so GitHub would not wait for any. Set them under "
                f"{PROTECTION_SETTING}"]
    reasons = []
    for name in required:
        if name not in checks:
            reasons.append(f"(c) required check {name!r} did not run on the pull request's head")
        elif checks[name] not in GREEN:
            reasons.append(f"(c) required check {name!r} is {checks[name]}")
    for name, conclusion in sorted(checks.items()):
        if name not in required and conclusion not in GREEN:
            reasons.append(f"(c) check {name!r} is {conclusion}")
    return reasons


def merge(repo: str, pr: int, base: str, gates: str, facts: dict, limit: float = WAIT_SECONDS,
          api: Callable = None, log: Callable[[str], None] = print) -> Tuple[bool, List[str]]:
    """(merged, lines). Merges only when (a) to (d) all hold, and only the head it checked."""
    api = api or gh_api
    pull = api(f"repos/{repo}/pulls/{pr}")
    sha = pull["head"]["sha"]
    if pull.get("state") != "open":
        return False, [f"pull request #{pr} is {pull.get('state')}, not open"]
    files = [f["filename"] for f in api(f"repos/{repo}/pulls/{pr}/files?per_page=100") or []]
    reasons = merge_reasons(files, gates, facts)
    if reasons:  # no need to wait for the checks: it stays open anyway
        return False, reasons
    required = required_checks(repo, base, api)
    log(f"required checks on {base}: {', '.join(required) or 'none'}")
    checks, why = head_checks(repo, sha, api, limit)
    if checks is None:
        return False, [f"(c) {why}"]
    reasons = check_reasons(required, checks)
    if reasons:
        return False, reasons
    try:
        api(f"repos/{repo}/pulls/{pr}/merge", method="PUT", fields={"sha": sha, "merge_method": "merge"})
    except GitHubError as error:
        return False, [f"GitHub refused the merge: {error}. Nothing was forced or retried."]
    return True, [f"(a) only {PIN_NAME} changes", "(b) the refresh gates passed",
                  f"(c) {len(required)} required check(s) green on {sha[:12]}: {', '.join(required)}",
                  f"(d) {recruiting_within(facts.get('new_recruiting'), facts.get('old_recruiting'))[1]}"]


# ---------------------------------------------------------------- ticket TRIALS-AUTO: the live date

def http_get(url: str) -> Tuple[int, str]:
    """The one web function. (status, body text); raises OSError on no answer."""
    request = urllib.request.Request(url, headers={"Cache-Control": "no-cache",
                                                   "User-Agent": "moonlight-trials-refresh"})
    try:
        with urllib.request.urlopen(request, timeout=60) as answer:
            return answer.status, answer.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return error.code, ""


def live_date(site: str) -> Tuple[Optional[str], str]:
    url = f"{site.rstrip('/')}/api/clues?disease_id={PAH}"
    try:
        status, body = http_get(url)
    except OSError as error:
        return None, f"no answer ({type(error).__name__})"
    if status != 200:
        return None, f"HTTP {status}"
    try:
        found = (json.loads(body).get("recruiting") or {}).get("checked")
    except (ValueError, AttributeError):
        return None, "not JSON"
    return (found, "") if isinstance(found, str) else (None, "no recruiting block")


def live_check(site: str, run_date: str, limit: float) -> Tuple[bool, str]:
    deadline = _clock() + limit
    seen = ""
    while True:
        found, why = live_date(site)
        if found == run_date:
            return True, f"Live check: {site} shows trials checked {run_date}."
        seen = found or why
        if _clock() + POLL_SECONDS > deadline:
            return False, (f"Live check: {site} does NOT show trials checked {run_date} after "
                           f"{int(limit // 60)} minutes (last seen: {seen}). Look at the deploy.")
        _sleep(POLL_SECONDS)


def _write(path: str, line: str) -> None:
    if path:
        with open(path, "a", encoding="utf-8") as file:
            file.write(line + "\n")


def _commands(argv: Sequence[str]) -> int:
    command, rest = argv[0], list(argv[1:])
    parser = argparse.ArgumentParser(prog=f"trials_pin_pr.py {command}")
    parser.add_argument("--github-output", default="")
    parser.add_argument("--summary", default=os.environ.get("GITHUB_STEP_SUMMARY", ""))
    if command == "due":
        parser.add_argument("--pin", type=pathlib.Path, default=PIN_FILE)
        parser.add_argument("--today", default="")
        parser.add_argument("--event", required=True)
        args = parser.parse_args(rest)
        today = (datetime.date.fromisoformat(args.today) if args.today
                 else datetime.datetime.now(datetime.timezone.utc).date())
        run_now, why = due(args.pin, today, args.event)
        print(why)
        _write(args.summary, f"Trials refresh: {why}")
        _write(args.github_output, f"run={'true' if run_now else 'false'}")
        return 0
    if command == "merge":
        parser.add_argument("--repo", required=True)
        parser.add_argument("--pr", type=int, required=True)
        parser.add_argument("--base", required=True)
        parser.add_argument("--gates", default="")
        parser.add_argument("--facts", type=pathlib.Path, required=True)
        parser.add_argument("--wait", type=int, default=WAIT_SECONDS)
        args = parser.parse_args(rest)
        try:
            facts = json.loads(args.facts.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            facts = {}
        try:
            merged, lines = merge(args.repo, args.pr, args.base, args.gates, facts, args.wait)
        except GitHubError as error:
            merged, lines = False, [f"could not read the pull request from GitHub: {error}"]
        if merged:
            text = f"Pin pull request #{args.pr} merged itself: " + "; ".join(lines)
            print(text)
        else:
            text = (f"Pin pull request #{args.pr} NOT merged. {STAYS_OPEN} Why: " + "; ".join(lines))
            print(f"::error::{text}")
        _write(args.summary, text)
        _write(args.github_output, f"merged={'true' if merged else 'false'}")
        return 0 if merged else 1
    if command == "live-check":
        parser.add_argument("--site", required=True)
        parser.add_argument("--run-date", required=True)
        parser.add_argument("--wait", type=int, default=45 * 60)
        args = parser.parse_args(rest)
        if not args.site.strip():
            ok, text = False, "Live check: no site address (the SITE_URL repository variable is empty)."
        else:
            ok, text = live_check(args.site.strip(), args.run_date, args.wait)
        print(text if ok else f"::warning::{text}")
        _write(args.summary, text)
        return 0
    parser.error(f"unknown command {command}")
    return 2


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("due", "merge", "live-check"):
        return _commands(argv)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--path", required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--bytes", type=int, required=True)
    parser.add_argument("--run-date", required=True)
    parser.add_argument("--pin", type=pathlib.Path, default=PIN_FILE)
    parser.add_argument("--body-out", type=pathlib.Path)
    parser.add_argument("--github-output", default="")
    parser.add_argument("--facts-out", type=pathlib.Path)  # ticket TRIALS-AUTO
    args = parser.parse_args(argv)
    pin = make_pin(args.bucket, args.path, args.sha256, args.bytes, args.run_date)
    facts: dict = {}
    changed = run(pin, args.pin, args.body_out, facts=facts)
    line = f"changed={'true' if changed else 'false'}"
    print(line)
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as file:
            file.write(line + "\n")
    if args.facts_out and changed:
        args.facts_out.write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
