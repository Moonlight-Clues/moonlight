"""Ticket SCI2 (MAIN 17). Build moonlight/protein_pathways.json.gz: each boxed protein's pathways and
loss-of-function figures, from one Open Targets release's target file.

    python scripts/build_protein_pathways.py download [--file target.parquet] [--pin F]
    python scripts/build_protein_pathways.py build    [--file target.parquet] [--pin F] [--out F]

Run by hand, once; the result is committed. Nothing downloads the target file at image build, and the published
Open Targets copy (scripts/build_ot_copy.py) is not touched. The source file is pinned in
moonlight/protein_pathways_pin.json by release, address, size and sha256 (its sha1 is the release's own
release_data_integrity value); a file that is not the pinned one stops the build and nothing is written.

Which proteins: the rows of moonlight/protein_science.json.gz, the proteins that have the "For scientists" box.

    pathways   [[pathwayId, pathway, topLevelTerm], ...] by id, each once
    lof        the constraint entry of type "lof": {"seen": obs, "expected": exp, "upper": oeUpper}, or null when the
               entry or any of the three is missing. exp and oeUpper are 32-bit in the file; they are kept to 5
               decimals, so a figure that is 0.35 in the source is 0.35 here and not 0.3499999940395355.

Needs pyarrow at build time only.
"""

import argparse
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
from typing import Iterable, List, Optional

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DEFAULT_FILE = ROOT / "target.parquet"
DEFAULT_PIN = ROOT / "moonlight" / "protein_pathways_pin.json"
DEFAULT_OUT = ROOT / "moonlight" / "protein_pathways.json.gz"
PATHWAY_ID = re.compile(r"^R-HSA-\d+$")


class BuildError(RuntimeError):
    pass


def http_download(url: str, out: pathlib.Path) -> None:
    """The one outside call."""
    subprocess.run(["curl", "-sS", "-f", "-L", "--retry", "5", "-o", str(out), url], check=True)


def check_file(path: pathlib.Path, pin: dict) -> None:
    data = pathlib.Path(path).read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    if len(data) != pin["bytes"] or sha != pin["sha256"]:
        raise BuildError(f"{path} is not the pinned file: {len(data)} bytes, sha256 {sha}")


def rows_of(path: pathlib.Path) -> List[tuple]:
    """(id, pathways, constraint) for every target in the file."""
    import pyarrow.parquet
    table = pyarrow.parquet.read_table(path, columns=["id", "pathways", "constraint"])
    return [(r["id"], r["pathways"], r["constraint"]) for r in table.to_pylist()]


def _pathways(protein_id: str, found: Optional[Iterable[dict]]) -> List[list]:
    out = {}
    for p in found or []:
        row = [(p[k] or "").strip() for k in ("pathwayId", "pathway", "topLevelTerm")]
        if not all(row) or not PATHWAY_ID.match(row[0]):
            raise BuildError(f"{protein_id}: a pathway with no id, name or heading: {p}")
        if out.setdefault(row[0], row) != row:
            raise BuildError(f"{protein_id}: {row[0]} is there twice, differently")
    return [out[i] for i in sorted(out)]


def _lof(protein_id: str, found: Optional[Iterable[dict]]) -> Optional[dict]:
    entries = [c for c in found or [] if c["constraintType"] == "lof"]
    if len(entries) > 1:
        raise BuildError(f"{protein_id}: {len(entries)} loss-of-function entries")
    if not entries or None in (entries[0]["obs"], entries[0]["exp"], entries[0]["oeUpper"]):
        return None
    one = entries[0]
    return {"seen": int(one["obs"]), "expected": round(one["exp"], 5), "upper": round(one["oeUpper"], 5)}


def document(rows: Iterable[tuple], wanted: Iterable[str], release: str) -> dict:
    by_id = {r[0]: r for r in rows}
    wanted = sorted(wanted)
    missing = [i for i in wanted if i not in by_id]
    if missing:
        raise BuildError(f"not in the target file: {missing}")
    proteins = {i: {"pathways": _pathways(i, by_id[i][1]), "lof": _lof(i, by_id[i][2])} for i in wanted}
    return {"build": {"release": release, "proteins": len(proteins),
                      "with_pathways": sum(bool(p["pathways"]) for p in proteins.values()),
                      "with_lof": sum(p["lof"] is not None for p in proteins.values())},
            "proteins": proteins}


def write(found: dict, out: pathlib.Path, pin_path: pathlib.Path) -> dict:
    """The document as gzipped JSON, and its sha256 and bytes in the pin's "committed" entry."""
    from scripts.build_protein_science import json_bytes  # the same packing as protein_science.json.gz
    data = json_bytes(found)
    out = pathlib.Path(out)
    temporary = out.with_name(out.name + ".part")
    temporary.write_bytes(data)
    os.replace(temporary, out)
    pin = json.loads(pathlib.Path(pin_path).read_text(encoding="utf-8"))
    pin["committed"] = {"path": f"moonlight/{out.name}", "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    pathlib.Path(pin_path).write_text(json.dumps(pin, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return found["build"]


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("download", "build"))
    parser.add_argument("--file", type=pathlib.Path, default=DEFAULT_FILE)
    parser.add_argument("--pin", type=pathlib.Path, default=DEFAULT_PIN)
    parser.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    pin = json.loads(args.pin.read_text(encoding="utf-8"))
    try:
        if args.command == "download":
            http_download(pin["url"], args.file)
            check_file(args.file, pin)
            print(f"{args.file}: the pinned file")
            return 0
        check_file(args.file, pin)
        from moonlight import protein_science
        found = document(rows_of(args.file), protein_science._document()["proteins"], pin["release"])
        print(json.dumps(write(found, args.out, args.pin), indent=1))
    except BuildError as problem:
        print(f"STOP {problem}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
