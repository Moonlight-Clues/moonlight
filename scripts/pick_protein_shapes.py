"""Ticket PP-2. Which AlphaFold file is each listed protein's, and copy those files in.

    python scripts/pick_protein_shapes.py --proteins moonlight/proteins.sqlite \\
        --source <folder holding data-pv1's protein_shapes files> \\
        [--out-dir moonlight/protein_shapes] [--ids moonlight/protein_shape_ids.json]

A developer's tool, run once by hand. The image build never runs it: it ships the files and
the pinned ids it wrote.

proteins.sqlite names proteins by Open Targets id (ENSG...). NB-1's files (branch data-pv1 at 2c70f335, checked with its SHA256SUMS)
are named by UniProt accession. Open Targets is the one place the two meet: a target's
proteinIds, source "uniprot_swissprot". So this asks Open Targets' GraphQL API, the same
release as Moonlight's copy (it stops if the release differs from ot_pin.json), for every
LISTED protein (the ticket: the listed proteins' files), and keeps:

    one Swiss-Prot accession with a file      that file
    no Swiss-Prot accession, or no file       no shape (the page shows none, and no gap)
    two or more Swiss-Prot accessions          no shape: which one is the page's protein is not
      with a file                              guessed. Counted, and named in the output.

Ticket SHAPEPIN1 (MAIN 14): EXTRA names proteins pinned even when they are not listed (TP53), each with
its one accession. It is kept whenever its file is in the source, so a rerun keeps it.

It writes protein_shape_ids.json ({"ids": {ENSG: accession}}) and copies each kept file, and
CREDIT.txt with its count line made true, into --out-dir. Files already there that are not
kept are removed, so the folder always holds exactly the pinned files.
"""

import argparse
import json
import pathlib
import re
import shutil
import sqlite3
import sys
from typing import Dict, Iterable, List

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
GRAPHQL = "https://api.2612.platform.opentargets.org/graphql"  # ticket OT2
PIN = ROOT / "moonlight" / "ot_pin.json"
DEFAULT_OUT = ROOT / "moonlight" / "protein_shapes"
DEFAULT_IDS = ROOT / "moonlight" / "protein_shape_ids.json"
SWISSPROT = "uniprot_swissprot"
BATCH = 100
DATA_PV1 = "2c70f33505fbca71af06bbc55a28bf09575d56fc"
# Ticket SHAPEPIN1 (MAIN 14): pinned even when unlisted. Open Targets id -> its Swiss-Prot accession.
EXTRA = {"ENSG00000141510": "P04637"}  # TP53
COUNT_LINE = re.compile(r"^This folder holds [0-9,]+ files named .*$", re.M)

# Ticket OT2: on 26.12, targets(ensemblIds:) answers a page, {count, rows}, asked by page size.
QUERY = ("query($ids:[String!]!,$size:Int!){targets(ensemblIds:$ids,page:{index:0,size:$size})"
         "{count rows{id proteinIds{id source}}}}")
RELEASE_QUERY = "{meta{dataVersion{year month}}}"


class PickError(RuntimeError):
    pass


def _post(body: dict) -> dict:
    """The one network call. Tests replace it."""
    answer = requests.post(GRAPHQL, json=body, timeout=60)
    answer.raise_for_status()
    return answer.json()


def release() -> str:
    version = _post({"query": RELEASE_QUERY, "variables": {}})["data"]["meta"]["dataVersion"]
    return f"{version['year']}.{version['month']}"


def swissprot_of(ids: Iterable[str]) -> Dict[str, List[str]]:
    """ENSG -> its Swiss-Prot accessions, in Open Targets' order."""
    ids = sorted(set(ids))
    found: Dict[str, List[str]] = {}
    for start in range(0, len(ids), BATCH):
        part = ids[start:start + BATCH]
        data = _post({"query": QUERY, "variables": {"ids": part, "size": len(part)}})
        if data.get("errors"):
            raise PickError(f"Open Targets answered with errors: {data['errors']}")
        targets = data["data"]["targets"] or []
        if isinstance(targets, dict):  # 26.12's page; a saved 26.09 answer is a plain list
            targets = targets.get("rows") or []
        for target in targets:
            found[target["id"]] = [p["id"] for p in target.get("proteinIds") or [] if p.get("source") == SWISSPROT]
    return found


def listed_ids(proteins: pathlib.Path) -> List[str]:
    con = sqlite3.connect(f"{pathlib.Path(proteins).resolve().as_uri()}?mode=ro", uri=True)
    try:
        return [r[0] for r in con.execute("select id from protein where level = 'listed' order by id")]
    finally:
        con.close()


def pick(ids: Iterable[str], accessions: Dict[str, List[str]], have: set) -> dict:
    kept, none, two = {}, [], {}
    for protein_id in sorted(ids):
        with_file = [a for a in accessions.get(protein_id, []) if a in have]
        if len(with_file) == 1:
            kept[protein_id] = with_file[0]
        elif not with_file:
            none.append(protein_id)
        else:
            two[protein_id] = with_file
    for protein_id, acc in EXTRA.items():  # SHAPEPIN1: kept even when not listed
        if protein_id not in kept and acc in have:
            kept[protein_id] = acc
    return {"ids": dict(sorted(kept.items())), "no_file": none, "more_than_one": two}


def write(result: dict, source: pathlib.Path, out_dir: pathlib.Path, ids_file: pathlib.Path, ot_release: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    wanted = {f"{acc}.csv.gz" for acc in result["ids"].values()}
    for old in out_dir.glob("*.csv.gz"):
        if old.name not in wanted:
            old.unlink()
    for name in sorted(wanted):
        shutil.copyfile(source / name, out_dir / name)
    credit = (source / "CREDIT.txt").read_text(encoding="utf-8")
    line = (f"This folder holds {len(wanted):,} files named {{UniProt accession}}.csv.gz, one per listed protein "
            f"page's protein (ticket PP-2), copied unchanged from branch data-pv1 at {DATA_PV1}.")
    if not COUNT_LINE.search(credit):
        raise PickError("CREDIT.txt has no count line to make true")
    (out_dir / "CREDIT.txt").write_text(COUNT_LINE.sub(line, credit, count=1), encoding="utf-8")
    pinned = {"ticket": "PP-2",
              "note": ("Open Targets id -> the UniProt Swiss-Prot accession of its AlphaFold file in protein_shapes/. "
                       "From Open Targets' target proteinIds, release " + ot_release + ". Written by "
                       "scripts/pick_protein_shapes.py; the image build only reads it."),
              "release": ot_release,
              "ids": dict(sorted(result["ids"].items()))}
    ids_file.write_text(json.dumps(pinned, indent=1, sort_keys=False) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--proteins", type=pathlib.Path, required=True)
    parser.add_argument("--source", type=pathlib.Path, required=True)
    parser.add_argument("--out-dir", type=pathlib.Path, default=DEFAULT_OUT)
    parser.add_argument("--ids", type=pathlib.Path, default=DEFAULT_IDS)
    args = parser.parse_args(argv)
    pinned = json.loads(PIN.read_text(encoding="utf-8"))["release"]
    live = release()
    if live != pinned:
        raise PickError(f"Open Targets is at {live}, Moonlight's copy at {pinned}: not the same release")
    ids = listed_ids(args.proteins)
    have = {p.name[:-len(".csv.gz")] for p in args.source.glob("*.csv.gz")}
    result = pick(ids, swissprot_of(ids), have)
    write(result, args.source, args.out_dir, args.ids, live)
    print(f"listed {len(ids)}: shape {len(result['ids'])}, no file {len(result['no_file'])}, "
          f"more than one Swiss-Prot file {len(result['more_than_one'])} {sorted(result['more_than_one'].items())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
