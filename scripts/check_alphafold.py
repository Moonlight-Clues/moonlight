"""Ticket 3D1. At image build: is AlphaFold DB still where the 3D view looks for it?

    python scripts/check_alphafold.py [--pin moonlight/shape3d/pin.json] [--strict]

The 3D view on a protein page (moonlight/shape3d.py) loads AlphaFold DB's model file straight from
alphafold.ebi.ac.uk, at the address pinned in moonlight/shape3d/pin.json (version 6 today). For every
protein in the pin's sample this asks AlphaFold DB's own API (/api/prediction/<accession>) and checks:

  1. the canonical model (entryId AF-<accession>-F1) is there;
  2. its latestVersion is exactly the pinned version: a newer one means AlphaFold DB has moved past it,
     and the old files may go (v4 files already answer 403), so the build fails rather than ship links
     that will break;
  3. its cifUrl is exactly the pinned address with .cif (the view asks for the .cif only: MAIN 9, 3D1 ruling);
  4. that .cif answers 200 to a HEAD request.

It also checks the pinned 3Dmol.js file in the image is byte for byte the pinned one (size and sha256).

Two modes (MAIN 9, 3D1 follow-up):
  - build mode (the default, run by the Dockerfile): fails only on a definite answer: the latest version is
    not the pinned one, a file address moved or answers 404 (any answer other than the ones below), or the
    library differs. A timeout, a connection error, 403, 429 or 5xx that is still so after two retries prints
    a WARNING and the build goes on, so an AlphaFold DB outage never blocks a deploy or a hotfix.
  - --strict (run daily by .github/workflows/alphafold-check.yml): anything it could not confirm fails too.
Any failure prints every problem and exits 1, so the build (or the daily run) fails and the live site stays as it is.
Every request says User-Agent: moonlight-build-check (EBI answers 403 to curl's default agent); with any other
agent the check refuses to run (exit 2) before asking anything.
Field names are AlphaFold DB's, as saved in fixtures/3d1/ (6 Dec 2026).
"""

import argparse
import hashlib
import json
import pathlib
import sys
import time
from typing import List, Optional, Tuple, Union

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_PIN = ROOT / "moonlight" / "shape3d" / "pin.json"
TIMEOUT = 30
USER_AGENT = "moonlight-build-check"   # EBI answers 403 to curl's default agent; the check runs with this one only
RETRIES = 2                      # after the first try; then an unclear answer is a warning (build) or a failure (--strict)
WAIT = 5                         # seconds before the first retry, doubled before the second
UNCLEAR = {403, 429}             # with every 5xx and any request error: AlphaFold DB did not give a real answer
_sleep = time.sleep              # tests replace it


def _get(url: str, method: str = "GET") -> Tuple[int, Optional[object]]:
    """The one network call: (status, parsed JSON for a GET that answered 200, else None). Tests replace it."""
    answer = requests.request(method, url, timeout=TIMEOUT, allow_redirects=True,
                              headers={"User-Agent": USER_AGENT})
    if method == "GET" and answer.status_code == 200:
        return answer.status_code, answer.json()
    return answer.status_code, None


def check_library(pin: dict, folder: pathlib.Path) -> List[str]:
    lib = pin["library"]
    path = folder / lib["file"]
    if not path.is_file():
        return [f"3Dmol.js file {path} is missing"]
    raw = path.read_bytes()
    problems = []
    if len(raw) != lib["bytes"]:
        problems.append(f"3Dmol.js file {path.name} is {len(raw)} bytes, pinned {lib['bytes']}")
    if hashlib.sha256(raw).hexdigest() != lib["sha256"]:
        problems.append(f"3Dmol.js file {path.name} sha256 differs from the pin")
    for name in lib["licence_files"]:
        if not (folder / name).is_file():
            problems.append(f"3Dmol.js licence file {name} is missing")
    return problems


def _unclear(status: Union[int, str]) -> bool:
    return isinstance(status, str) or status in UNCLEAR or status >= 500


def _ask(url: str, method: str = "GET") -> Tuple[Union[int, str], Optional[object]]:
    """_get with two retries. The status is the HTTP code, or the error's name when there was no answer."""
    for attempt in range(RETRIES + 1):
        if attempt:
            _sleep(WAIT * 2 ** (attempt - 1))
        try:
            status, body = _get(url, method)
        except requests.RequestException as error:
            status, body = error.__class__.__name__, None
        if not _unclear(status):
            break
    return status, body


def check_protein(acc: str, alphafold: dict) -> Tuple[List[str], List[str]]:
    """(problems: definite answers, unclear: what AlphaFold DB did not answer after two retries)."""
    version = alphafold["version"]
    base = alphafold["model"].format(acc=acc, version=version)
    status, entries = _ask(alphafold["api"].format(acc=acc))
    if _unclear(status):
        return [], [f"{acc}: AlphaFold DB's API did not answer after {RETRIES} retries ({status})"]
    if status != 200 or not isinstance(entries, list):
        return [f"{acc}: AlphaFold DB's API answered {status}"], []
    entry = next((e for e in entries if isinstance(e, dict) and e.get("entryId") == f"AF-{acc}-F1"), None)
    if entry is None:
        return [f"{acc}: AlphaFold DB has no canonical model AF-{acc}-F1"], []
    problems, unclear = [], []
    latest = entry.get("latestVersion")
    if latest != version:
        if isinstance(latest, int) and latest > version:
            problems.append(f"{acc}: AlphaFold DB has MOVED PAST v{version}: its latest version is v{latest}. "
                            f"Update moonlight/shape3d/pin.json (and check the files) before building.")
        else:
            problems.append(f"{acc}: AlphaFold DB's latest version is {latest!r}, pinned v{version}")
    for field, ending in (("cifUrl", ".cif"),):
        if entry.get(field) != base + ending:
            problems.append(f"{acc}: {field} is {entry.get(field)!r}, pinned {base + ending}")
        got, _ = _ask(base + ending, "HEAD")
        if _unclear(got):
            unclear.append(f"{acc}: {base + ending} did not answer after {RETRIES} retries ({got})")
        elif got != 200:
            problems.append(f"{acc}: {base + ending} answered {got}")
    return problems, unclear


def check(pin: dict, folder: pathlib.Path, log=print, strict: bool = False) -> List[str]:
    """Every problem that should fail. Unclear answers are problems with strict, else WARNING lines in the log."""
    problems = check_library(pin, folder)
    for acc in pin["alphafold"]["sample"]:
        found, unclear = check_protein(acc, pin["alphafold"])
        log(f"check_alphafold: {acc} {'FAILED' if found or (strict and unclear) else 'unclear' if unclear else 'ok'}")
        problems += found
        if strict:
            problems += unclear
        else:
            for line in unclear:
                log(f"check_alphafold: WARNING, could not confirm (the build goes on): {line}")
    return problems


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pin", type=pathlib.Path, default=DEFAULT_PIN)
    parser.add_argument("--strict", action="store_true",
                        help="also fail when AlphaFold DB does not answer (the daily check, not the image build)")
    args = parser.parse_args(argv)
    if USER_AGENT != "moonlight-build-check":
        print(f"check_alphafold: REFUSED to run: requests must say User-Agent moonlight-build-check, "
              f"not {USER_AGENT!r}. Nothing was asked.", file=sys.stderr)
        return 2
    pin = json.loads(args.pin.read_text(encoding="utf-8"))
    warnings = []

    def log(line):
        print(line)
        if "WARNING" in line:
            warnings.append(line)

    problems = check(pin, args.pin.parent, log=log, strict=args.strict)
    if problems:
        print("check_alphafold: FAILED. The 3D view's links would be wrong:", file=sys.stderr)
        for line in problems:
            print("  - " + line, file=sys.stderr)
        return 1
    if warnings:
        print(f"check_alphafold: WARNING, {len(warnings)} answer(s) could not be confirmed (AlphaFold DB did not "
              f"answer); nothing definite was wrong, so the build goes on. The daily strict check will say more.",
              file=sys.stderr)
        return 0
    print(f"check_alphafold: AlphaFold DB is at v{pin['alphafold']['version']} and every .cif address answers, "
          f"for {len(pin['alphafold']['sample'])} sample proteins; 3Dmol.js {pin['library']['version']} is the pinned file.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
