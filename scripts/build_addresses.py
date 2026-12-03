"""Ticket G1 (P5). Build moonlight/addresses.json: every disease's address.

    python scripts/build_addresses.py --source DISEASE.parquet
    python scripts/build_addresses.py --source fixtures/ot_copy_p2/small_26_09.json

The source is the Open Targets disease list: moonlight_ot.sqlite (the P2
copy), or the output/disease parquet that the P2 copy downloads (needs duckdb or pyarrow, at build time only), or the
small saved copy in fixtures/ot_copy_p2/ (JSON, "diseases" rows as the copy
reads them: id, name, description, synonyms, parents, children, areas, ...).

The rules are PAGE_STRUCTURE.md section 3, exactly:
  - A slug is the disease's Open Targets name in small letters, numbers and
    hyphens, accents dropped. Long names are kept whole.
  - A measurement (Kashish, 13 Nov; D-1 Q4 A) gets no slug. Open Targets
    marks it: "measurement" (EFO_0001444) is its ONLY therapeutic area. The
    ids are kept in the file under "measurements", so the server can send an
    old link to the home page; they are not slugs.
  - When two ids share a slug, neither gets the bare slug. Each gets the slug
    plus a tail chosen BY HAND, in CLASH_TAILS below. A clash that is not
    listed there is a stop: this script prints both ids and writes nothing.
  - The file only grows. An id that has a slug keeps it forever, whatever
    its name does later. A slug that belongs to one id is never given to
    another.

The output is sorted, so the same input gives the same bytes. Nothing here
touches the network.
"""

import argparse
import json
import pathlib
import re
import sqlite3
import sys
import unicodedata
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "moonlight" / "addresses.json"

# Open Targets' "measurement" group. A disease whose areas are exactly this
# and nothing else is a measurement (the same mark that hides it from search).
MEASUREMENT_AREA = "EFO_0001444"

# Hand-chosen tails for same-name clashes: Open Targets id -> tail, for EVERY
# id of a clash. Only Kashish's choices go here; the script never makes one up.
# Empty on purpose until she has chosen them. See the G1 report.
# Decided by Shreshth, 3 Dec 2026 (MAIN 7): "-orphanet" for an Orphanet id,
# "-mondo" for a MONDO id. That settles the three clashes between a MONDO id
# and an Orphanet id (checked on the 26.09 copy). Two clashes found in 26.09
# are NOT settled and are left out on purpose, so the build stops on them:
#   pik3ca-related-overgrowth-spectrum: MONDO_1040002 and EFO_0009146
#   t-b-severe-combined-immunodeficiency: MONDO_0017855, MONDO_0044200, MONDO_0044201
CLASH_TAILS: Dict[str, str] = {
    "MONDO_0010535": "-mondo", "Orphanet_113": "-orphanet",        # Bazex-Dupre-Christol syndrome
    "MONDO_0011669": "-mondo", "Orphanet_163690": "-orphanet",     # hypotonia-cystinuria syndrome
    "MONDO_0800444": "-mondo", "Orphanet_122": "-orphanet",        # Birt-Hogg-Dube syndrome
}

# A tail is a hyphen and small letters or numbers.
_TAIL = re.compile(r"-[a-z0-9]+(-[a-z0-9]+)*")
_NOT_SLUG = re.compile(r"[^a-z0-9]+")

# (id, name, therapeutic areas)
Row = Tuple[str, str, Sequence[str]]


class AddressError(Exception):
    """A rule stopped the build. Nothing is written."""


def slugify(name: str) -> str:
    """Small letters, numbers and hyphens; accents dropped; marks between
    words become one hyphen. "" if the name holds no letter or number."""
    plain = unicodedata.normalize("NFKD", name or "")
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    return _NOT_SLUG.sub("-", plain.lower()).strip("-")


def is_measurement(areas: Optional[Iterable[str]]) -> bool:
    """"measurement" is the entry's only group. No groups at all is not one."""
    return set(areas or ()) == {MEASUREMENT_AREA}


def build_addresses(rows: Iterable[Row], tails: Dict[str, str],
                    existing: Optional[dict] = None) -> dict:
    """{"slugs": {id: slug}, "measurements": [id, ...]} from the disease rows.

    existing is the file as it stands; its slugs are kept as they are."""
    old_slugs: Dict[str, str] = dict((existing or {}).get("slugs") or {})
    measurements = set((existing or {}).get("measurements") or [])
    wanted: Dict[str, str] = {}  # id -> bare slug, for ids that still need one

    for disease_id, name, areas in rows:
        if is_measurement(areas):
            if disease_id in old_slugs:
                raise AddressError(
                    f"{disease_id} already has the address {old_slugs[disease_id]!r} but is now a "
                    f"measurement. Addresses only grow, so this needs a person to look at it.")
            measurements.add(disease_id)
            continue
        if disease_id in measurements:
            raise AddressError(
                f"{disease_id} is in the file as a measurement but is now a disease. "
                f"This needs a person to look at it.")
        slug = slugify(name)
        if not slug:
            raise AddressError(f"{disease_id}: the name {name!r} has no letter or number to make an address from.")
        if disease_id in old_slugs:
            if old_slugs[disease_id] != slug and not _is_clash_slug(old_slugs[disease_id], slug, tails.get(disease_id)):
                raise AddressError(
                    f"{disease_id}: its address is {old_slugs[disease_id]!r} but its name now gives "
                    f"{slug!r}. An address never moves; add the new one by hand if wanted.")
            continue
        wanted[disease_id] = slug

    slugs = dict(old_slugs)
    taken: Dict[str, str] = {slug: i for i, slug in slugs.items()}

    by_slug: Dict[str, List[str]] = {}
    for disease_id, slug in wanted.items():
        by_slug.setdefault(slug, []).append(disease_id)

    # A tail may only be given to an id that really clashes. (A tail for an id
    # this source does not hold is ignored: the list outlives one source.)
    clashing = {i for ids in by_slug.values() if len(ids) > 1 for i in ids}
    seen = set(wanted) | set(old_slugs)
    for disease_id in sorted(tails):
        if disease_id in seen and disease_id not in clashing and disease_id not in old_slugs:
            raise AddressError(f"{disease_id} has a hand-chosen tail but is in no clash.")

    for slug in sorted(by_slug):
        ids = sorted(by_slug[slug])
        if len(ids) > 1:
            missing = [i for i in ids if i not in tails]
            if missing:
                raise AddressError(
                    f"Same name, no hand-chosen tail: {slug!r} is the name of {', '.join(ids)}. "
                    f"No tail is listed for {', '.join(missing)}. Stop: Kashish chooses the tails "
                    f"(CLASH_TAILS in scripts/build_addresses.py).")
            for i in ids:
                if not _TAIL.fullmatch(tails[i]):
                    raise AddressError(f"{i}: the tail {tails[i]!r} must be a hyphen and small letters or numbers.")
                _give(slugs, taken, i, slug + tails[i])
        else:
            _give(slugs, taken, ids[0], slug)

    return {"slugs": dict(sorted(slugs.items())), "measurements": sorted(measurements)}


def _is_clash_slug(old: str, bare: str, tail: Optional[str]) -> bool:
    """Is old simply the bare slug plus the hand-chosen tail (a clash that was
    already settled)?"""
    return tail is not None and old == bare + tail


def _give(slugs: Dict[str, str], taken: Dict[str, str], disease_id: str, slug: str) -> None:
    if slug in taken and taken[slug] != disease_id:
        raise AddressError(
            f"{disease_id}: the address {slug!r} already belongs to {taken[slug]}. "
            f"An address is never shared.")
    slugs[disease_id] = slug
    taken[slug] = disease_id


def render(addresses: dict) -> str:
    """The file's text: sorted, two-space indent, one entry per line."""
    out = ['{', '  "slugs": {']
    items = sorted(addresses["slugs"].items())
    out += [f'    {json.dumps(i)}: {json.dumps(s)}' + ("," if n < len(items) - 1 else "")
            for n, (i, s) in enumerate(items)]
    ms = sorted(addresses["measurements"])
    if not ms:
        out += ['  },', '  "measurements": []', '}']
        return "\n".join(out) + "\n"
    out += ['  },', '  "measurements": [']
    out += [f'    {json.dumps(i)}' + ("," if n < len(ms) - 1 else "") for n, i in enumerate(ms)]
    out += ['  ]', '}']
    return "\n".join(out) + "\n"


# ------------------------------------------------------------ the sources

def read_json_source(path: pathlib.Path) -> List[Row]:
    """The small saved copy: {"diseases": [[id, name, description, synonyms,
    parents, children, areas, descendants], ...]}."""
    data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    return [(r[0], r[1], r[6] or []) for r in data["diseases"]]


def read_parquet_source(path: pathlib.Path) -> List[Row]:
    """output/disease: a file, or a folder of part files. Needs duckdb or
    pyarrow (build time only)."""
    path = pathlib.Path(path)
    pattern = str(path / "*.parquet") if path.is_dir() else str(path)
    try:
        import duckdb  # type: ignore
        sql = f"select id, name, therapeuticAreas from read_parquet('{pattern}')"
        found = duckdb.connect().execute(sql).fetchall()
    except ImportError:
        import pyarrow.dataset as ds  # type: ignore
        table = ds.dataset(pattern if not path.is_dir() else str(path), format="parquet").to_table(
            columns=["id", "name", "therapeuticAreas"])
        found = list(zip(*(table[c].to_pylist() for c in ("id", "name", "therapeuticAreas"))))
    return [(i, n, list(a or [])) for i, n, a in found]


def read_sqlite_source(path: pathlib.Path) -> List[Row]:
    """moonlight_ot.sqlite (the P2 copy): its disease table holds id, name
    and therapeutic_areas (a JSON list)."""
    con = sqlite3.connect(f"file:{pathlib.Path(path).resolve()}?mode=ro", uri=True)
    try:
        found = con.execute("select id, name, therapeutic_areas from disease").fetchall()
    finally:
        con.close()
    return [(i, n, json.loads(a) if a else []) for i, n, a in found]


def read_source(path: pathlib.Path) -> List[Row]:
    suffix = pathlib.Path(path).suffix
    if suffix == ".json":
        return read_json_source(path)
    if suffix in (".sqlite", ".db"):
        return read_sqlite_source(path)
    return read_parquet_source(path)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--source", required=True, type=pathlib.Path,
                    help="output/disease parquet (file or folder), or the small .json copy")
    ap.add_argument("--out", type=pathlib.Path, default=OUT)
    args = ap.parse_args(argv)
    existing = json.loads(args.out.read_text(encoding="utf-8")) if args.out.exists() else None
    try:
        got = build_addresses(read_source(args.source), CLASH_TAILS, existing)
    except AddressError as err:
        print(f"STOP: {err}", file=sys.stderr)
        return 1
    args.out.write_text(render(got), encoding="utf-8")
    print(f"{len(got['slugs'])} slugs, {len(got['measurements'])} measurements -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
