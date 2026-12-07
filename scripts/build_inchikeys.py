"""Ticket CHEM1. Build moonlight/medicine_inchikeys.json: the InChIKey of each drawn medicine.

    python scripts/build_inchikeys.py --work DIR [--facts moonlight/medicine_facts.json]
                                      [--out moonlight/medicine_inchikeys.json]

The drawing's SMILES is in moonlight/medicine_facts.json (Open Targets 26.09 output/drug_molecule,
canonicalSmiles). The InChIKey is the inchiKey column of the very same row of that table, the table
scripts/build_medicine_facts.py downloads (`python scripts/build_medicine_facts.py download --work DIR`).
Nothing else is read, and nothing is worked out by RDKit or anything else: the key is what the database
says. The SMILES shown on the page is the facts file's own, the one the drawing is checked against.

The build STOPS (non-zero exit, nothing written) when:
  - a medicine with a SMILES in the facts has no row in the table, or its row has no inchiKey;
  - the row's canonicalSmiles is not exactly the facts file's SMILES (so the two codes could be of
    two different records);
  - a key is not 27 characters in the form XXXXXXXXXXXXXX-XXXXXXXXXX-X.

The file: {"ticket", "source", "release", "keys": {"CHEMBL25": "BSYNRYMUTXBXSQ-UHFFFAOYSA-N", ...}},
one id per line, sorted. Only medicines that have a SMILES in the facts get a key. duckdb is a build
tool only, as for the other build scripts.
"""

import argparse
import json
import pathlib
import re
import sys
from typing import Dict, List, Optional

ROOT = pathlib.Path(__file__).resolve().parent.parent
FACTS = ROOT / "moonlight" / "medicine_facts.json"
OUT = ROOT / "moonlight" / "medicine_inchikeys.json"
DATASET = "output/drug_molecule"
KEY = re.compile(r"[A-Z]{14}-[A-Z]{10}-[A-Z]")


class BuildError(RuntimeError):
    """Something the build must not guess about. Nothing is written."""


def read_table(work: pathlib.Path) -> Dict[str, tuple]:
    """{id: (canonicalSmiles, inchiKey)} from the downloaded Parquet files."""
    import duckdb  # build time only

    con = duckdb.connect()
    rows = con.execute(
        f"select id, canonicalSmiles, inchiKey from read_parquet('{pathlib.Path(work) / DATASET}/*.parquet')").fetchall()
    con.close()
    return {i: (smiles, key) for i, smiles, key in rows}


def keys_for(facts: Dict[str, dict], table: Dict[str, tuple]) -> Dict[str, str]:
    """The InChIKey of every medicine that has a SMILES in the facts, from the same table row."""
    keys: Dict[str, str] = {}
    problems: List[str] = []
    for medicine_id, entry in sorted(facts.items()):
        smiles = entry.get("smiles")
        if not smiles:
            continue
        found = table.get(medicine_id)
        if found is None:
            problems.append(f"{medicine_id}: no row in the table")
        elif found[0] != smiles:
            problems.append(f"{medicine_id}: the table's SMILES is not the facts file's SMILES")
        elif not found[1] or not KEY.fullmatch(found[1]):
            problems.append(f"{medicine_id}: the table's inchiKey is missing or malformed: {found[1]!r}")
        else:
            keys[medicine_id] = found[1]
    if problems:
        raise BuildError(f"{len(problems)} problems, for example: {problems[:5]}")
    return keys


def dumps(release: str, keys: Dict[str, str]) -> str:
    lines = [f"  {json.dumps(i)}: {json.dumps(k)}" for i, k in sorted(keys.items())]
    return ("{\n"
            '"ticket": "CHEM1",\n'
            f'"source": "Open Targets Platform {release} output/drug_molecule, the inchiKey of the row whose canonicalSmiles '
            'is the SMILES in medicine_facts.json (EBI FTP)",\n'
            f'"release": {json.dumps(release)},\n'
            '"keys": {\n' + ",\n".join(lines) + "\n}\n}\n")


def build(work: pathlib.Path, facts_file: pathlib.Path = FACTS, out: pathlib.Path = OUT, read=read_table) -> Dict[str, str]:
    found = json.loads(pathlib.Path(facts_file).read_text(encoding="utf-8"))
    keys = keys_for(found["medicines"], read(pathlib.Path(work)))
    text = dumps(found["release"], keys)
    json.loads(text)  # it must read back
    pathlib.Path(out).write_text(text, encoding="utf-8")
    print(f"inchikeys: {len(keys)} written to {out}")
    return keys


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--work", type=pathlib.Path, required=True)
    parser.add_argument("--facts", type=pathlib.Path, default=FACTS)
    parser.add_argument("--out", type=pathlib.Path, default=OUT)
    args = parser.parse_args(argv)
    try:
        build(args.work, args.facts, args.out)
    except BuildError as problem:
        print(f"build_inchikeys: STOP. {problem}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
