"""Ticket EA1. The pages each expanded access record is shown on, from names to ids, pinned.

The decisions file (moonlight/expanded_access_decisions.csv) names a record's pages in its "Pages to
show" column by their Open Targets names: "Disease: Hypertensive disorder; Medicine: Tecovirimat".
That column replaces automatic matching. This tool turns each name into its Open Targets 26.12 id
once, by an exact match (letter case aside) on the release's disease and drug_molecule files, and
writes the answer to moonlight/expanded_access_pages.json, so a person can check it id by id and the
site never matches a name at request time. A name that matches no id, or more than one, stops the
tool: nothing is guessed.

    python -m moonlight.expanded_access_pins --diseases disease.parquet --molecules drug_molecule.parquet

The parquet files are Open Targets 26.12's own (output/disease and output/drug_molecule, see SOURCES
below). Reading them needs pyarrow, at build time only, as the other build scripts.
"""

import argparse
import collections
import json
import pathlib
import sys
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from moonlight import expanded_access

RELEASE = "26.12"
SOURCES = {
    "Disease": f"https://ftp.ebi.ac.uk/pub/databases/opentargets/platform/{RELEASE}/output/disease/00000000.parquet",
    "Medicine": f"https://ftp.ebi.ac.uk/pub/databases/opentargets/platform/{RELEASE}/output/drug_molecule/00000000.parquet",
}


def resolve(wanted: Iterable[Tuple[str, str]], rows: Mapping[str, Iterable[Tuple[str, str]]]) -> Dict[str, str]:
    """wanted: (kind, name) pairs. rows: kind -> (id, name) pairs from the release.
    Returns "Kind: name" -> id. ValueError naming every name with no id or more than one."""
    by_name: Dict[str, Dict[str, set]] = {}
    for kind, pairs in rows.items():
        table = by_name.setdefault(kind, collections.defaultdict(set))
        for ident, name in pairs:
            if isinstance(ident, str) and isinstance(name, str):
                table[name.strip().casefold()].add(ident)
    found: Dict[str, str] = {}
    problems: List[str] = []
    for kind, name in sorted(set(wanted)):
        ids = sorted(by_name.get(kind, {}).get(name.strip().casefold(), ()))
        if len(ids) != 1:
            problems.append(f"{kind}: {name} -> {ids or 'no id'}")
        else:
            found[f"{kind}: {name}"] = ids[0]
    if problems:
        raise ValueError("Pages to show names that are not exactly one Open Targets id:\n" + "\n".join(problems))
    return dict(sorted(found.items()))


def wanted_pages(decisions: Sequence["expanded_access.Decision"]) -> List[Tuple[str, str]]:
    """Every (kind, name) the decisions file names, whatever the decision."""
    return [page for decision in decisions for page in decision.pages]


def content(pages: Mapping[str, str]) -> dict:
    return {"about": ("Ticket EA1. Each name in the decisions file's 'Pages to show' column, with its Open Targets "
                      f"{RELEASE} id, matched exactly by python -m moonlight.expanded_access_pins."),
            "release": RELEASE, "sources": SOURCES, "pages": dict(pages)}


def write(path: pathlib.Path, pages: Mapping[str, str]) -> None:
    path.write_text(json.dumps(content(pages), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def _parquet_rows(path: pathlib.Path) -> List[Tuple[str, str]]:
    import pyarrow.parquet as pq  # build time only
    return [(row["id"], row["name"]) for row in pq.read_table(str(path), columns=["id", "name"]).to_pylist()]


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--diseases", type=pathlib.Path, required=True)
    parser.add_argument("--molecules", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, default=expanded_access.PAGES_FILE)
    args = parser.parse_args(argv)
    decisions = expanded_access.read_decisions()
    pages = resolve(wanted_pages(decisions.values()), {"Disease": _parquet_rows(args.diseases),
                                                       "Medicine": _parquet_rows(args.molecules)})
    write(args.out, pages)
    print(f"wrote {args.out}: {len(pages)} names")
    return 0


if __name__ == "__main__":
    sys.exit(main())
