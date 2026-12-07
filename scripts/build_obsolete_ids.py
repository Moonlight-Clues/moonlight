"""Ticket OT2b (MAIN 9's ruling, 7 Dec 2026). Build moonlight/obsolete_ids.json: every old disease id an
Open Targets release names in a disease's obsoleteTerms, and the page it goes to.

    python scripts/build_obsolete_ids.py --source DISEASE.parquet --release 26.12

The source is the release's output/disease parquet (file or folder), the same file the copy
(moonlight_ot.sqlite) is built from: the copy keeps no obsoleteTerms column. It needs pyarrow
(build time only). Old ids are written with "_" as the release writes its own ids.

The rules (MAIN 9):
  - An old id is mapped only when exactly one disease claims it and that disease has a page with an
    address on the release (an id in addresses.json's slugs). The skip list's three pages have no
    /disease/ address, so an id claimed by one of them counts as having no page.
  - An old id two or more diseases claim is skipped and listed under "clashes".
  - An old id whose one claimer has no page (a measurement, or no address) is skipped and listed under
    "no_page".
  - An old id that is itself a current id (a page, a measurement or any disease of the release) is
    never mapped; it is only counted.
  - An old id already in moved_addresses.json "retired" stays there (that file stays hand-sized); it is
    only counted.
The server answers a mapped id as it answers a moved one (moonlight/api.py): 302, or 301 with
MOVED_ADDRESSES_PERMANENT, one hop, tab and order kept. The output is sorted, so the same input gives
the same bytes. Nothing here touches the network.
"""

import argparse
import json
import pathlib
import sys
from typing import Dict, Iterable, Optional, Sequence, Set

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_addresses import SKIPPED  # noqa: E402

OUT = ROOT / "moonlight" / "obsolete_ids.json"
ADDRESSES = ROOT / "moonlight" / "addresses.json"
MOVED = ROOT / "moonlight" / "moved_addresses.json"


def plan(claims: Dict[str, Iterable[str]], page_ids: Set[str], current_ids: Set[str], moved: Set[str],
         release: str) -> dict:
    """{"release", "counts", "ids": {old: target}, "clashes": {old: [targets]}, "no_page": {old: target}}."""
    ids: Dict[str, str] = {}
    clashes: Dict[str, list] = {}
    no_page: Dict[str, str] = {}
    current = in_moved = 0
    for old, targets in sorted(claims.items()):
        targets = sorted(set(targets))
        if old in current_ids or old in page_ids:
            current += 1
        elif old in moved:
            in_moved += 1
        elif len(targets) > 1:
            clashes[old] = targets
        elif targets[0] in page_ids:
            ids[old] = targets[0]
        else:
            no_page[old] = targets[0]
    counts = {"named": len(claims), "mapped": len(ids), "clash": len(clashes), "no_page": len(no_page),
              "current_id": current, "in_moved_addresses": in_moved}
    return {"release": release, "counts": counts, "ids": ids, "clashes": clashes, "no_page": no_page}


def page_ids_of(addresses: dict) -> Set[str]:
    """The ids with a page at /disease/<slug>: addresses.json's slugs."""
    return set(addresses["slugs"])


def read_claims(path: pathlib.Path) -> (Dict[str, Set[str]], Set[str]):
    """({old id: the diseases naming it in obsoleteTerms}, every disease id of the release)."""
    import pyarrow.dataset as ds  # type: ignore  (build time only)
    table = ds.dataset(str(path), format="parquet").to_table(columns=["id", "obsoleteTerms"])
    claims: Dict[str, Set[str]] = {}
    held = set()
    for disease_id, old_ids in zip(table["id"].to_pylist(), table["obsoleteTerms"].to_pylist()):
        held.add(disease_id)
        for old in old_ids or ():
            claims.setdefault(old.replace(":", "_"), set()).add(disease_id)
    return claims, held


def render(found: dict) -> str:
    return json.dumps(found, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--source", required=True, type=pathlib.Path, help="the release's output/disease parquet")
    ap.add_argument("--release", required=True, help="the release the source is from, e.g. 26.12")
    ap.add_argument("--addresses", type=pathlib.Path, default=ADDRESSES)
    ap.add_argument("--moves", type=pathlib.Path, default=MOVED)
    ap.add_argument("--out", type=pathlib.Path, default=OUT)
    args = ap.parse_args(argv)
    addresses = json.loads(args.addresses.read_text(encoding="utf-8"))
    moves = json.loads(args.moves.read_text(encoding="utf-8"))
    if moves.get("release") != args.release:
        print(f"STOP: {args.moves} is for {moves.get('release')}, not {args.release}", file=sys.stderr)
        return 1
    claims, held = read_claims(args.source)
    current = held | set(addresses["measurements"]) | set(SKIPPED)
    found = plan(claims, page_ids_of(addresses), current, set(moves["retired"]), args.release)
    args.out.write_text(render(found), encoding="utf-8")
    print(" ".join(f"{k} {v}" for k, v in found["counts"].items()) + f" -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
