"""Ticket G5. A live smoke check: does the running site answer for 12 diseases?

    python3 scripts/smoke_live.py [--base-url https://moonlightclues.com]

1. /api/version must answer 200 with a fingerprint, a revision and a release.
2. For each of 12 diseases, /api/clues must answer 200 with the Approved tab
   and the In trials tab both filled. Approved counts as filled when its main
   list OR its wider-group box ("wider_group") has at least one row; In trials
   must be non-empty. Two diseases have a fixed expected shape: heritable PAH
   (EXPECTED_WIDER_ONLY) has its main list empty and its wider-group box non-empty;
   fragile X (EXPECTED_NO_APPROVED) has both empty (D2-E). A change either way
   shows up as a failure. The line printed for each
   disease shows the release, the trials panel counts (recruiting, by
   invitation, countries) and the time taken.

One line per disease, then a summary line. Exit 0 when everything passed,
1 on any failure, 2 when the base address is missing.

Read only: it sends GET requests and nothing else. It never POSTs and never
sends a report. The network is touched in one place, http_get; tests replace
it. A short pause (PAUSE_SECONDS) separates requests.
"""

import argparse
import json
import sys
import time
from typing import List, NamedTuple, Optional, Sequence, Tuple

import requests

DEFAULT_BASE_URL = "https://moonlightclues.com"
PAUSE_SECONDS = 1.0
TIMEOUT_SECONDS = 120  # a first /api/clues for a disease can be slow

# (name as asked for, Open Targets disease id). Ids as in scripts/build_pages.py
# and the saved fixtures; each answer's own name is printed so a wrong id shows.
DISEASES: Sequence[Tuple[str, str]] = (
    ("PAH", "MONDO_0015924"),
    ("rheumatoid arthritis", "MONDO_0008383"),
    ("C3 glomerulopathy", "MONDO_0018013"),
    ("fragile X", "MONDO_0010383"),
    ("heritable PAH", "MONDO_0017148"),
    ("type 2 diabetes", "MONDO_0005148"),
    ("asthma", "MONDO_0004979"),
    ("epilepsy", "MONDO_0005027"),
    ("Parkinson disease", "MONDO_0005180"),
    ("CML", "MONDO_0011996"),
    ("AML", "MONDO_0018874"),
    ("Cushing syndrome", "MONDO_0018912"),
)


# Ticket G5 fix. Their approved medicines are all in the folded wider-group box.
EXPECTED_WIDER_ONLY = frozenset({"MONDO_0017148"})  # heritable PAH
# Ticket D2-E (decision 4 A): "hereditary disease" is a too-broad group, so fragile X
# has no approved medicine on its page at all. Its page is listed for its trials.
EXPECTED_NO_APPROVED = frozenset({"MONDO_0010383"})  # fragile X


class Line(NamedTuple):
    ok: bool
    text: str


def http_get(url: str, timeout: float = TIMEOUT_SECONDS) -> Tuple[int, str]:
    """The one network function. (status code, body text). Raises on no answer."""
    answer = requests.get(url, timeout=timeout, headers={"Cache-Control": "no-cache"})
    return answer.status_code, answer.text


def _sleep(seconds: float) -> None:
    time.sleep(seconds)


def _clock() -> float:
    return time.monotonic()


def _json(body: str):
    try:
        return json.loads(body)
    except ValueError:
        return None


def check_version(base: str) -> Tuple[Line, Optional[str]]:
    """The /api/version line, and the release it shows (None when not known)."""
    try:
        status, body = http_get(base + "/api/version")
    except (requests.RequestException, OSError) as error:
        return Line(False, "version: FAIL no answer (%s)" % type(error).__name__), None
    data = _json(body) if status == 200 else None
    if not isinstance(data, dict):
        return Line(False, "version: FAIL HTTP %s, not a JSON object" % status), None
    missing = [key for key in ("fingerprint", "revision", "release") if not data.get(key)]
    shown = "fingerprint %s, revision %s, release %s" % (
        data.get("fingerprint"), data.get("revision"), data.get("release"))
    if missing:
        return Line(False, "version: FAIL missing %s (%s)" % (", ".join(missing), shown)), data.get("release")
    return Line(True, "version: ok  %s" % shown), data["release"]


def _panel(recruiting) -> str:
    if not isinstance(recruiting, dict):
        return "trials panel none"
    countries = recruiting.get("countries")
    return "trials panel recruiting %s, by invitation %s, countries %s" % (
        recruiting.get("total"), recruiting.get("by_invitation_total"),
        len(countries) if isinstance(countries, list) else "?")


def check_disease(base: str, label: str, disease_id: str) -> Line:
    start = _clock()
    try:
        status, body = http_get("%s/api/clues?disease_id=%s" % (base, disease_id))
    except (requests.RequestException, OSError) as error:
        return Line(False, "%-20s FAIL no answer (%s) in %.1fs" % (label, type(error).__name__, _clock() - start))
    seconds = _clock() - start
    data = _json(body) if status == 200 else None
    if not isinstance(data, dict):
        why = "HTTP %s" % status if status != 200 else "not a JSON object"
        return Line(False, "%-20s FAIL %s in %.1fs" % (label, why, seconds))
    approved, studied = data.get("approved"), data.get("being_studied")
    wider = data.get("wider_group")
    main_rows = len(approved) if isinstance(approved, list) else 0
    wider_rows = len(wider) if isinstance(wider, list) else 0
    problems = []
    if disease_id in EXPECTED_NO_APPROVED:
        if main_rows or wider_rows:
            problems.append("expected Approved empty, it has %d (wider group %d)" % (main_rows, wider_rows))
    elif not main_rows and not wider_rows:
        problems.append("Approved empty")
    if disease_id in EXPECTED_WIDER_ONLY:
        if main_rows:
            problems.append("expected main list empty, it has %d" % main_rows)
        if not wider_rows:
            problems.append("expected wider-group box filled, wider-group box empty")
    if not isinstance(studied, list) or not studied:
        problems.append("In trials empty")
    name = (data.get("disease") or {}).get("name") if isinstance(data.get("disease"), dict) else None
    text = "%-20s %s  %s | Approved %s (wider group %d), In trials %s | release %s | %s | %.1fs" % (
        label, "ok  " if not problems else "FAIL", name or "?",
        len(approved) if isinstance(approved, list) else "?", wider_rows,
        len(studied) if isinstance(studied, list) else "?",
        data.get("release"), _panel(data.get("recruiting")), seconds)
    if problems:
        text += " | " + ", ".join(problems)
    return Line(not problems, text)


def smoke(base: str, pause: float = PAUSE_SECONDS) -> Tuple[bool, List[str]]:
    """(all passed, the lines to print: version, one per disease, the summary)."""
    base = base.rstrip("/")
    version_line, _ = check_version(base)
    lines = [version_line]
    for label, disease_id in DISEASES:
        _sleep(pause)
        lines.append(check_disease(base, label, disease_id))
    failed = [line for line in lines if not line.ok]
    total = len(lines)
    summary = ("PASS: %s answered, all %d checks passed" % (base, total) if not failed
               else "FAIL: %s, %d of %d checks failed" % (base, len(failed), total))
    return not failed, [line.text for line in lines] + [summary]


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description="Live smoke check of Moonlight (read only).")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--pause", type=float, default=PAUSE_SECONDS, help="seconds between requests")
    args = parser.parse_args(argv)
    base = args.base_url.strip().rstrip("/")
    if not base:
        print("No base address: pass --base-url.", file=sys.stderr)
        return 2
    ok, lines = smoke(base, args.pause)
    for line in lines:
        print(line, flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
