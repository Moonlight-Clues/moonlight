"""Ticket 3D1. At image build: is AlphaFold DB still where the 3D view looks for it?

    python scripts/check_alphafold.py [--pin moonlight/shape3d/pin.json]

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
Any failure prints every problem and exits 1, so the build fails and the live site stays as it is.
Field names are AlphaFold DB's, as saved in fixtures/3d1/ (6 Dec 2026).
"""

import argparse
import hashlib
import json
import pathlib
import sys
from typing import List, Optional, Tuple

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_PIN = ROOT / "moonlight" / "shape3d" / "pin.json"
TIMEOUT = 30


def _get(url: str, method: str = "GET") -> Tuple[int, Optional[object]]:
    """The one network call: (status, parsed JSON for a GET that answered 200, else None). Tests replace it."""
    answer = requests.request(method, url, timeout=TIMEOUT, allow_redirects=True,
                              headers={"User-Agent": "moonlight-build-check"})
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


def check_protein(acc: str, alphafold: dict) -> List[str]:
    version = alphafold["version"]
    base = alphafold["model"].format(acc=acc, version=version)
    try:
        status, entries = _get(alphafold["api"].format(acc=acc))
    except requests.RequestException as error:
        return [f"{acc}: AlphaFold DB's API did not answer ({error.__class__.__name__})"]
    if status != 200 or not isinstance(entries, list):
        return [f"{acc}: AlphaFold DB's API answered {status}"]
    entry = next((e for e in entries if isinstance(e, dict) and e.get("entryId") == f"AF-{acc}-F1"), None)
    if entry is None:
        return [f"{acc}: AlphaFold DB has no canonical model AF-{acc}-F1"]
    problems = []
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
        try:
            got, _ = _get(base + ending, "HEAD")
        except requests.RequestException as error:
            got = error.__class__.__name__
        if got != 200:
            problems.append(f"{acc}: {base + ending} answered {got}")
    return problems


def check(pin: dict, folder: pathlib.Path, log=print) -> List[str]:
    problems = check_library(pin, folder)
    for acc in pin["alphafold"]["sample"]:
        found = check_protein(acc, pin["alphafold"])
        log(f"check_alphafold: {acc} {'ok' if not found else 'FAILED'}")
        problems += found
    return problems


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pin", type=pathlib.Path, default=DEFAULT_PIN)
    args = parser.parse_args(argv)
    pin = json.loads(args.pin.read_text(encoding="utf-8"))
    problems = check(pin, args.pin.parent)
    if problems:
        print("check_alphafold: FAILED. The 3D view's links would be wrong:", file=sys.stderr)
        for line in problems:
            print("  - " + line, file=sys.stderr)
        return 1
    print(f"check_alphafold: AlphaFold DB is at v{pin['alphafold']['version']} and every .cif address answers, "
          f"for {len(pin['alphafold']['sample'])} sample proteins; 3Dmol.js {pin['library']['version']} is the pinned file.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
