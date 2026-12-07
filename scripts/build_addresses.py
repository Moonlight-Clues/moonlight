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
  - Folding (Shreshth, 3 Dec 2026): accents dropped, apostrophes removed, en
    and em dashes and any other run of marks become one hyphen.
  - When two ids share a slug, neither gets the bare slug. Each gets the slug
    plus a tail by a rule: the id's prefix in small letters (-mondo,
    -orphanet, -efo); ids of one clash that share a prefix get prefix and
    number (-mondo-0017855). A clash the rule cannot separate is a stop.
  - SKIPPED ids (three Cyrillic-only names) get no slug and keep today's page.
    Any other name that gives an empty slug is a stop.
  - The file only grows. An id that has a slug keeps it forever, whatever
    its name does later. A slug that belongs to one id is never given to
    another.

Ticket OT2 (the move to Open Targets 26.12): a release may retire ids, rename
them or turn one into a measurement. The rules above still stop on each of
those. A move is made only on purpose, with --moves FILE (moonlight/moved_addresses.json):
  - plan_moves reads the new release and writes FILE:
      "retired": {old id: {"slug": its address, "to": its successor or null, "why"}}
        an id with an address that the release no longer holds; its successor
        is the release's disease that lists it in obsoleteTerms. Also an id
        that became a measurement, when MEASUREMENT_MOVES names where its
        address goes (a person's choice).
      "renamed": {old address: id}
        an id whose new name gives another address (the address moves).
  - build_addresses(..., moves=FILE's moves) then takes the retired ids out of
    "slugs" and gives each renamed id the address of its new name. Every old
    address in FILE stays taken for good: it is never given to another id.
    A new name whose address another id holds (or held) gets that id's clash
    tail (clash_tails of the two ids) instead of a stop.
  - The server answers an old address in FILE with a 301 (moonlight/api.py).
FILE only grows too: a later release adds to it (plan_moves(earlier=...)).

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

# Entries that get no slug and keep today's page, unlisted (Shreshth, 3 Dec 2026,
# MAIN 7). Each id has its reason. Any OTHER name that gives an empty slug is a stop.
SKIPPED: Dict[str, str] = {
    "GSSO_000703": "name is Cyrillic only: no Latin letter or number to make a slug from; keeps today's page, unlisted",
    "GSSO_000705": "name is Cyrillic only: no Latin letter or number to make a slug from; keeps today's page, unlisted",
    "GSSO_000706": "name is Cyrillic only: no Latin letter or number to make a slug from; keeps today's page, unlisted",
}

# Ticket OT2. Ids that became a measurement in a release, and the id their address
# goes to instead (a person's choice; plan_moves stops on any other). OT1
# (docs/OT1_26_12_diff.md section 1): in 26.12 EFO_0803536 "multiple sclerosis
# symptom measurement" is a measurement, and MONDO_0005301 "multiple sclerosis"
# is back as its own disease.
MEASUREMENT_MOVES: Dict[str, str] = {"EFO_0803536": "MONDO_0005301"}

# Apostrophes are removed, not turned into hyphens ("Löfgren's" -> "lofgrens").
_APOSTROPHES = "'\u2019\u2018\u02bc\u0060\u00b4"
_NOT_SLUG = re.compile(r"[^a-z0-9]+")

# (id, name, therapeutic areas)
Row = Tuple[str, str, Sequence[str]]


class AddressError(Exception):
    """A rule stopped the build. Nothing is written."""


def slugify(name: str) -> str:
    """Small letters, numbers and hyphens. Accents dropped (NFKD, marks
    stripped), apostrophes removed, en and em dashes and any other run of
    marks become one hyphen. "" if the name holds no letter or number."""
    plain = unicodedata.normalize("NFKD", name or "")
    plain = "".join(c for c in plain if not unicodedata.combining(c) and c not in _APOSTROPHES)
    return _NOT_SLUG.sub("-", plain.lower()).strip("-")


def is_measurement(areas: Optional[Iterable[str]]) -> bool:
    """"measurement" is the entry's only group. No groups at all is not one."""
    return set(areas or ()) == {MEASUREMENT_AREA}


def _prefix_and_number(disease_id: str) -> Tuple[str, str]:
    """"MONDO_0017855" -> ("mondo", "0017855"), in small letters."""
    prefix, _, number = disease_id.partition("_")
    return prefix.lower(), number.lower()


def clash_tails(ids: Sequence[str]) -> Dict[str, str]:
    """The tails for ids that share a slug (Shreshth, 3 Dec 2026): the id's
    prefix in small letters ("-mondo", "-orphanet", "-efo"). Ids that share a
    prefix with another id of the clash each get prefix and number
    ("-mondo-0017855"). Raises AddressError when this cannot separate them."""
    tails: Dict[str, str] = {}
    prefixes = [_prefix_and_number(i)[0] for i in ids]
    for disease_id, prefix in zip(ids, prefixes):
        _, number = _prefix_and_number(disease_id)
        tail = "-" + prefix if prefixes.count(prefix) == 1 else f"-{prefix}-{number}"
        if not prefix or "_" not in disease_id or not re.fullmatch(r"-[a-z0-9]+(-[a-z0-9]+)*", tail):
            raise AddressError(f"{disease_id}: the rule cannot make a tail from this id.")
        tails[disease_id] = tail
    if len(set(tails.values())) != len(ids):
        raise AddressError(f"The tail rule cannot tell {', '.join(ids)} apart.")
    return tails


def plan_moves(rows: Iterable[Row], existing: Optional[dict], successors: Dict[str, str],
               release: str, measurement_moves: Optional[Dict[str, str]] = None,
               earlier: Optional[dict] = None, skipped: Optional[Dict[str, str]] = None) -> dict:
    """Ticket OT2. The moves a release makes (see the top of this file):
    {"release", "retired": {...}, "renamed": {...}}, added to earlier's."""
    measurement_moves = MEASUREMENT_MOVES if measurement_moves is None else measurement_moves
    skipped = SKIPPED if skipped is None else skipped
    rows = list(rows)
    old_slugs: Dict[str, str] = dict((existing or {}).get("slugs") or {})
    held = {disease_id: (name, areas) for disease_id, name, areas in rows}
    retired = dict((earlier or {}).get("retired") or {})
    renamed = dict((earlier or {}).get("renamed") or {})
    for disease_id, old in sorted(old_slugs.items()):
        if disease_id not in held:
            to = successors.get(disease_id)
            if to and to in held and not is_measurement(held[to][1]):
                why = f"retired in {release}, merged into {to} (obsoleteTerms)"
            else:
                to, why = None, f"retired in {release}, no successor"
            retired[disease_id] = {"slug": old, "to": to, "why": why}
            continue
        name, areas = held[disease_id]
        if is_measurement(areas):
            if disease_id in measurement_moves:
                to = measurement_moves[disease_id]
                retired[disease_id] = {"slug": old, "to": to,
                                       "why": f"a measurement in {release}; its address goes to {to} (hand list)"}
            continue  # any other: build_addresses stops, as before
        if disease_id in skipped:
            continue
        slug = slugify(name)
        prefix = _prefix_and_number(disease_id)[0]
        if slug and old != slug and not old.startswith(f"{slug}-{prefix}"):
            renamed[old] = disease_id
    return {"release": release, "retired": dict(sorted(retired.items())),
            "renamed": dict(sorted(renamed.items()))}


def build_addresses(rows: Iterable[Row], existing: Optional[dict] = None,
                    skipped: Optional[Dict[str, str]] = None, moves: Optional[dict] = None) -> dict:
    """{"slugs": {id: slug}, "measurements": [id, ...]} from the disease rows.

    existing is the file as it stands; its slugs are kept as they are.
    skipped maps an id to the reason it gets no slug (default: SKIPPED).
    moves (ticket OT2, from plan_moves) are the only changes allowed to them."""
    skipped = SKIPPED if skipped is None else skipped
    old_slugs: Dict[str, str] = dict((existing or {}).get("slugs") or {})
    measurements = set((existing or {}).get("measurements") or [])
    wanted: Dict[str, str] = {}  # id -> bare slug, for ids that still need one
    # Ticket OT2: old addresses that stay taken for good, and by which id.
    reserved: Dict[str, str] = {}
    if moves is not None:
        for disease_id, entry in (moves.get("retired") or {}).items():
            reserved[entry["slug"]] = disease_id
            old_slugs.pop(disease_id, None)
        for old, disease_id in (moves.get("renamed") or {}).items():
            reserved[old] = disease_id
            if old_slugs.get(disease_id) == old:
                del old_slugs[disease_id]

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
        if disease_id in skipped:
            continue
        slug = slugify(name)
        if not slug:
            raise AddressError(f"{disease_id}: the name {name!r} has no letter or number to make an address from. "
                               f"Add it to SKIPPED with a reason, or choose its address by hand.")
        if disease_id in old_slugs:
            prefix = _prefix_and_number(disease_id)[0]
            old = old_slugs[disease_id]
            if old != slug and not old.startswith(f"{slug}-{prefix}"):
                raise AddressError(
                    f"{disease_id}: its address is {old!r} but its name now gives "
                    f"{slug!r}. An address never moves; add the new one by hand if wanted.")
            continue
        wanted[disease_id] = slug

    slugs = dict(old_slugs)
    taken: Dict[str, str] = {slug: i for i, slug in slugs.items()}
    if moves is not None:
        # Ticket OT2: a new name whose address another id holds, or held, gets
        # the clash tail against that id (it never gets the address itself).
        for disease_id, slug in list(wanted.items()):
            holder = taken.get(slug) or reserved.get(slug)
            if holder is not None and holder != disease_id:
                try:
                    wanted[disease_id] = slug + clash_tails(sorted([holder, disease_id]))[disease_id]
                except AddressError as err:
                    raise AddressError(f"{disease_id} and {holder} share {slug!r}: {err}") from None
        for slug, holder in reserved.items():
            taken.setdefault(slug, holder)

    by_slug: Dict[str, List[str]] = {}
    for disease_id, slug in wanted.items():
        by_slug.setdefault(slug, []).append(disease_id)

    for slug in sorted(by_slug):
        ids = sorted(by_slug[slug])
        if len(ids) > 1:
            try:
                tails = clash_tails(ids)
            except AddressError as err:
                raise AddressError(f"Same name {slug!r} for {', '.join(ids)}: {err}") from None
            for i in ids:
                _give(slugs, taken, i, slug + tails[i])
        else:
            _give(slugs, taken, ids[0], slug)

    return {"slugs": dict(sorted(slugs.items())), "measurements": sorted(measurements)}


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


def read_successors(path: pathlib.Path) -> Dict[str, str]:
    """Ticket OT2. {retired id: the disease that lists it in obsoleteTerms},
    from the output/disease parquet (file or folder). Ids are written with "_"
    as the release writes its own ids ("HP:0002381" -> "HP_0002381"). An old
    id two diseases claim is left out (no successor)."""
    path = pathlib.Path(path)
    import pyarrow.dataset as ds  # type: ignore  (build time only)
    table = ds.dataset(str(path), format="parquet").to_table(columns=["id", "obsoleteTerms"])
    claims: Dict[str, set] = {}
    for disease_id, old_ids in zip(table["id"].to_pylist(), table["obsoleteTerms"].to_pylist()):
        for old in old_ids or ():
            claims.setdefault(old.replace(":", "_"), set()).add(disease_id)
    return {old: next(iter(ids)) for old, ids in sorted(claims.items()) if len(ids) == 1}


def render_moves(moves: dict) -> str:
    return json.dumps(moves, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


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
    ap.add_argument("--moves", type=pathlib.Path,
                    help="ticket OT2: plan this release's moves into this file (moonlight/moved_addresses.json) "
                         "and apply them; needs the output/disease parquet and --release")
    ap.add_argument("--release", help="the release the source is from, e.g. 26.12 (with --moves)")
    args = ap.parse_args(argv)
    existing = json.loads(args.out.read_text(encoding="utf-8")) if args.out.exists() else None
    moves = None
    try:
        rows = read_source(args.source)
        if args.moves is not None:
            if not args.release:
                raise AddressError("--moves needs --release")
            earlier = json.loads(args.moves.read_text(encoding="utf-8")) if args.moves.exists() else None
            moves = plan_moves(rows, existing, read_successors(args.source), args.release, earlier=earlier)
        got = build_addresses(rows, existing, moves=moves)
    except AddressError as err:
        print(f"STOP: {err}", file=sys.stderr)
        return 1
    if moves is not None:
        args.moves.write_text(render_moves(moves), encoding="utf-8")
        print(f"{len(moves['retired'])} retired, {len(moves['renamed'])} renamed -> {args.moves}")
    args.out.write_text(render(got), encoding="utf-8")
    print(f"{len(got['slugs'])} slugs, {len(got['measurements'])} measurements -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
