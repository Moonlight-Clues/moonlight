"""Ticket 3.67. Check a deploy: is this commit live, and does the site work?

    SITE_URL=https://example.org python3 scripts/check_deploy.py
    python3 scripts/check_deploy.py --site https://example.org [--expected 12hex]

1. The expected fingerprint is the one for this checkout (moonlight/version.py,
   the same 12 characters scripts/fingerprint.py prints).
2. /api/version is asked, with a new query each time, until it shows that
   fingerprint, for up to 15 minutes. If it never does, that is a failure and
   no other check is run (it would be checking the old build).
3. Five live checks: the home page, /robots.txt, a "DCMP" search, the PAH
   page's /api/clues (three tabs and a recruiting block) and /corrections.
   All five always run; each passes or fails on its own.
4. Ticket CL2 (AUD1 1.2, 1.4). Two more pages: /disease/pulmonary-arterial-
   hypertension (200 and the full safety line) and /diseases (200). Then the
   release /api/version showed must equal moonlight/ot_pin.json's release.
   Last, /api/version is read again: if the build changed during the checks
   (an older build finished later and replaced this one), that fails.

Ticket CL2 (AUD1 1.1). --live-vs-main --pushed-at TIME is a report: one read
of /api/version, compared with this checkout's fingerprint (main's, in
.github/workflows/live-vs-main.yml). A difference passes for 45 minutes after
main's last push (a deploy takes time) and fails after that. It never deploys.

It prints one summary line (PASS or FAIL) as its last line, adds it to
$GITHUB_STEP_SUMMARY when set, and exits 0 (pass), 1 (fail) or 2 (no site
address). The site address comes from --site or the SITE_URL environment
variable (the workflow reads it from a repository variable), never from code.

No more than one request every 10 seconds, whatever happens. Read-only: it
only sends GET requests. The network is touched in one place, http_get.
"""

import argparse
import datetime
import json
import pathlib
import sys
import time
from typing import Callable, List, NamedTuple, Optional, Sequence, Tuple

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PAUSE_SECONDS = 10  # at least this long between any two requests
WAIT_SECONDS = 15 * 60  # how long to wait for the new build
PAH = "MONDO_0015924"
TABS = ("approved", "being_studied", "new_clues")
SAFETY_WORDS = "not medical advice"  # the first words of the safety line, on every page
# Ticket CL2. The whole safety line, as CLAUDE.md gives it.
SAFETY_LINE = ("For learning and research exploration, not medical advice. "
               "Never start, stop or change any medicine without a doctor.")
PAH_PAGE = "/disease/pulmonary-arterial-hypertension"
OT_PIN = ROOT / "moonlight" / "ot_pin.json"
GRACE_MINUTES = 45  # live may differ from main for this long after main's last push
CORRECTIONS_WORDS = "Every change we made by hand"


class Result(NamedTuple):
    ok: bool
    summary: str
    checks: List[Tuple[str, bool, str]]  # (name, passed, why it failed or "")


def http_get(url: str, timeout: float = 30) -> Tuple[int, str]:
    """The one network function. (status code, body text). Raises on no answer."""
    answer = requests.get(url, timeout=timeout, headers={"Cache-Control": "no-cache"})
    return answer.status_code, answer.text


def _clock() -> float:
    return time.monotonic()


def _sleep(seconds: float) -> None:
    time.sleep(seconds)


def expected_fingerprint() -> str:
    from moonlight import version
    return version.fingerprint(ROOT)


def expected_release() -> str:
    """Ticket CL2. The Open Targets release this checkout pins."""
    return str(json.loads(OT_PIN.read_text(encoding="utf-8"))["release"])


def _utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


class Asker:
    """Makes every request, and keeps them at least PAUSE_SECONDS apart."""

    def __init__(self) -> None:
        self.last: Optional[float] = None
        self.count = 0

    def get(self, url: str, timeout: float = 30) -> Tuple[int, str]:
        if self.last is not None:
            wait = self.last + PAUSE_SECONDS - _clock()
            if wait > 0:
                _sleep(wait)
        self.last = _clock()
        self.count += 1
        return http_get(url, timeout)


def _json(body: str):
    try:
        return json.loads(body)
    except ValueError:
        return None


# Each check returns "" when it passes, else a short reason.

def _home(body: str) -> str:
    return "" if SAFETY_WORDS in body else "the safety line is missing"


def _robots(body: str) -> str:
    return "" if "Disallow: /api/" in body else "no 'Disallow: /api/' line"


def _search(body: str) -> str:
    data = _json(body)
    matches = data.get("matches") if isinstance(data, dict) else None
    return "" if matches else "no matches for DCMP"


def _clues(body: str) -> str:
    data = _json(body)
    if not isinstance(data, dict):
        return "not a JSON object"
    missing = [tab for tab in TABS if not isinstance(data.get(tab), list)]
    if missing:
        return "missing tab(s): " + ", ".join(missing)
    if not isinstance(data.get("recruiting"), dict):
        return "no recruiting block"
    return ""


def _corrections(body: str) -> str:
    return "" if CORRECTIONS_WORDS in body else "the corrections text is missing"


def _disease_page(body: str) -> str:
    return "" if SAFETY_LINE in body else "the full safety line is missing"


def _answered(body: str) -> str:
    return ""


CHECKS: Sequence[Tuple[str, str, Callable[[str], str]]] = (
    ("home page", "/", _home),
    ("robots.txt", "/robots.txt", _robots),
    ("DCMP search", "/api/search?q=DCMP", _search),
    ("PAH clues", "/api/clues?disease_id=" + PAH, _clues),
    ("corrections page", "/corrections", _corrections),
    # Ticket CL2
    ("PAH disease page", PAH_PAGE, _disease_page),
    ("disease index", "/diseases", _answered),
)


def read_version(site: str, asker: Asker, tries: int) -> Tuple[Optional[dict], str]:
    """One read of /api/version at a fresh address: (the answer, "") or (None, what was seen)."""
    url = "%s/api/version?fresh=%d-%d" % (site, int(time.time() * 1000), tries)
    try:
        status, body = asker.get(url)
    except (requests.RequestException, OSError) as error:
        return None, "no answer (%s)" % type(error).__name__
    data = _json(body) if status == 200 else None
    if not isinstance(data, dict):
        return None, "HTTP %s" % status
    return data, ""


def wait_for_build(site: str, expected: str, asker: Asker,
                   limit: float = WAIT_SECONDS) -> Tuple[bool, str, Optional[dict]]:
    """(True, "", answer) once /api/version shows the expected fingerprint,
    else (False, what was seen, None)."""
    deadline = _clock() + limit
    tries = 0
    while True:
        tries += 1
        data, seen = read_version(site, asker, tries)
        if data is not None:
            if data.get("fingerprint") == expected:
                return True, "", data
            seen = "showed " + str(data.get("fingerprint"))
        if _clock() + PAUSE_SECONDS > deadline:
            return False, seen, None


def _release_check(answer: dict) -> str:
    want = expected_release()
    got = answer.get("release")
    return "" if got == want else "live release is %s, ot_pin.json says %s" % (got, want)


def _unchanged_check(site: str, expected: str, asker: Asker) -> str:
    data, seen = read_version(site, asker, 0)
    if data is None:
        return "could not read /api/version again: " + seen
    got = data.get("fingerprint")
    return "" if got == expected else "the live build changed from %s to %s during the checks" % (expected, got)


def check_deploy(site: str, expected: str, limit: float = WAIT_SECONDS) -> Result:
    site = site.rstrip("/")
    asker = Asker()
    live, seen, answer = wait_for_build(site, expected, asker, limit)
    if not live:
        span = "%d minutes" % (limit // 60) if limit % 60 == 0 else "%d seconds" % limit
        return Result(False, "FAIL: %s never showed build %s within %s (last: %s)"
                      % (site, expected, span, seen), [])
    checks: List[Tuple[str, bool, str]] = []
    for name, path, check in CHECKS:
        try:
            status, body = asker.get(site + path, timeout=120)  # a first /api/clues can be slow
            why = "HTTP %s" % status if status != 200 else check(body)
        except (requests.RequestException, OSError) as error:
            why = "no answer (%s)" % type(error).__name__
        checks.append((name, not why, why))
    # Ticket CL2. The data inside the image, then: is this build still the live one?
    why = _release_check(answer)
    checks.append(("data release", not why, why))
    why = _unchanged_check(site, expected, asker)
    checks.append(("build unchanged", not why, why))
    failed = [(name, why) for name, ok, why in checks if not ok]
    if failed:
        return Result(False, "FAIL: build %s is live at %s but %d of %d checks failed: %s"
                      % (expected, site, len(failed), len(checks),
                         "; ".join("%s (%s)" % item for item in failed)), checks)
    return Result(True, "PASS: build %s is live at %s and all %d checks passed"
                  % (expected, site, len(checks)), checks)


def live_vs_main(site: str, expected: str, pushed_at: datetime.datetime,
                 now: datetime.datetime) -> Result:
    """Ticket CL2. Report only: is main's build (expected) the live one? A
    difference passes for GRACE_MINUTES after main's last push, then fails."""
    site = site.rstrip("/")
    data, seen = read_version(site, Asker(), 1)
    live = data.get("fingerprint") if data is not None else None
    if live == expected:
        return Result(True, "PASS: %s serves main's build %s" % (site, expected), [])
    shown = ("build " + str(live)) if data is not None else seen
    minutes = int((now - pushed_at).total_seconds() // 60)
    if minutes <= GRACE_MINUTES:
        return Result(True, "PASS (deploy still in progress?): %s shows %s, main is %s; main was "
                      "pushed %d minutes ago, %d allowed" % (site, shown, expected, minutes, GRACE_MINUTES), [])
    return Result(False, "FAIL: %s shows %s, but main is %s, and main was pushed %d minutes ago "
                  "(more than %d)" % (site, shown, expected, minutes, GRACE_MINUTES), [])


def _parse_time(value: str) -> Optional[datetime.datetime]:
    try:
        moment = datetime.datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=datetime.timezone.utc)


def main(argv: Sequence[str], env) -> int:
    parser = argparse.ArgumentParser(description="Check a Moonlight deploy.")
    parser.add_argument("--site", default=env.get("SITE_URL", ""))
    parser.add_argument("--expected", default="")
    parser.add_argument("--wait", type=int, default=WAIT_SECONDS, help="seconds to wait for the build")
    parser.add_argument("--live-vs-main", action="store_true",
                        help="report only: does the live build equal this checkout's?")
    parser.add_argument("--pushed-at", default="", help="ISO time of main's last push (with --live-vs-main)")
    args = parser.parse_args(argv)
    site = args.site.strip().rstrip("/")
    if not site:
        print("No site address: set SITE_URL (a repository variable) or pass --site.", file=sys.stderr)
        return 2
    expected = args.expected or expected_fingerprint()
    if args.live_vs_main:
        pushed_at = _parse_time(args.pushed_at)
        if pushed_at is None:
            print("--live-vs-main needs --pushed-at, an ISO time such as 2026-12-04T09:18:16Z.",
                  file=sys.stderr)
            return 2
        print("Comparing %s with main's build %s" % (site, expected), flush=True)
        result = live_vs_main(site, expected, pushed_at, _utc_now())
    else:
        print("Checking %s for build %s" % (site, expected), flush=True)
        result = check_deploy(site, expected, args.wait)
    for name, ok, why in result.checks:
        print("  %s  %s%s" % ("ok  " if ok else "FAIL", name, "" if ok else ": " + why))
    print(result.summary)
    path = env.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(result.summary + "\n")
    return 0 if result.ok else 1


if __name__ == "__main__":
    import os
    sys.exit(main(sys.argv[1:], os.environ))
