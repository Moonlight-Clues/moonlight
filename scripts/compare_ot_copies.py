"""Ticket NP1. Proof: a rebuilt Open Targets copy differs from the pinned one only where it should.

    python scripts/compare_ot_copies.py --old moonlight/moonlight_ot.sqlite --new REBUILT.sqlite

Every table is compared row for row, in rowid order, on the columns both files have. The only
differences allowed are:
    moa.target_name   a new last column (ticket NP1); every other moa column must be equal
    meta.built        the time the file was made
and, only with --float-tolerance T (off by default), the scores of top_target and top_target_kind:
    a score may differ by at most T from the old one, and two proteins of one disease may swap
    ranks only when their scores are within T of each other. Every such row is counted and
    printed. Why: DuckDB adds a disease's evidence in parallel, so the last binary digit of a sum
    can change from one build to the next with the same script (main's own script, rebuilt twice,
    does this). Nothing else is allowed any tolerance.
Anything else (a table, a column, a row count, one value) is printed and the exit code is 1.
"""

import argparse
import hashlib
import pathlib
import sqlite3
import sys
from typing import List, Optional

ALLOWED_NEW_COLUMNS = {("moa", "target_name")}
ALLOWED_META = {"built"}


def _open(path: pathlib.Path) -> sqlite3.Connection:
    return sqlite3.connect(f"{pathlib.Path(path).resolve().as_uri()}?mode=ro", uri=True)


SCORE_TABLES = {"top_target": ("disease_id", "rank", "target_id", "score"),
                "top_target_kind": ("disease_id", "target_id", "kind", "score")}


def _scores_close(table: str, rows_old: list, rows_new: list, tolerance: float, lines: List[str]) -> bool:
    """True when the two tables differ only by score rounding (and tie swaps) within tolerance."""
    if len(rows_old) != len(rows_new):
        return False
    nudged, swapped = 0, []
    for a, b in zip(rows_old, rows_new):
        if a == b:
            continue
        if a[:-1] == b[:-1] and abs(a[-1] - b[-1]) <= tolerance:
            nudged += 1
            continue
        if table == "top_target" and a[0] == b[0] and a[1] == b[1] and abs(a[-1] - b[-1]) <= tolerance:
            swapped.append((a, b))
            continue
        return False
    if table == "top_target" and swapped:
        # a swap is allowed only when each disease keeps the same proteins
        old_sets = {(a[0], a[2]) for a, _ in swapped}
        new_sets = {(b[0], b[2]) for _, b in swapped}
        if old_sets != new_sets:
            return False
    lines.append(f"{table}: {len(rows_old)} rows; {nudged} scores differ by at most {tolerance:g}, "
                 f"{len(swapped)} rows are two equal-scored proteins swapping ranks")
    for a, b in swapped:
        lines.append(f"    swap {a} -> {b}")
    return True


def compare(old_path: pathlib.Path, new_path: pathlib.Path, float_tolerance: float = 0.0) -> List[str]:
    old, new = _open(old_path), _open(new_path)
    tables = lambda con: [r[0] for r in con.execute(
        "select name from sqlite_master where type = 'table' order by name")]
    lines, problems = [], []
    if tables(old) != tables(new):
        problems.append(f"tables differ: {tables(old)} vs {tables(new)}")
    for table in tables(old):
        if table not in tables(new):
            continue
        cols_old = [r[1] for r in old.execute(f"pragma table_info({table})")]
        cols_new = [r[1] for r in new.execute(f"pragma table_info({table})")]
        extra = [c for c in cols_new if c not in cols_old]
        gone = [c for c in cols_old if c not in cols_new]
        if gone or cols_new[:len(cols_old)] != cols_old:
            problems.append(f"{table}: columns {cols_old} -> {cols_new}")
        for c in extra:
            if (table, c) not in ALLOWED_NEW_COLUMNS:
                problems.append(f"{table}: new column {c} not allowed")
        shared = ", ".join(cols_old)
        where = " where key not in ('built')" if table == "meta" else ""
        rows_old = old.execute(f"select {shared} from {table}{where} order by rowid").fetchall()
        rows_new = new.execute(f"select {shared} from {table}{where} order by rowid").fetchall()
        digest = hashlib.sha256(repr(rows_old).encode()).hexdigest()[:16]
        if (rows_old != rows_new and float_tolerance > 0 and table in SCORE_TABLES
                and tuple(cols_old) == SCORE_TABLES[table]
                and _scores_close(table, rows_old, rows_new, float_tolerance, lines)):
            continue
        if rows_old != rows_new:
            first = next((i for i, (a, b) in enumerate(zip(rows_old, rows_new)) if a != b), min(len(rows_old), len(rows_new)))
            problems.append(f"{table}: rows differ ({len(rows_old)} vs {len(rows_new)}); first at {first}: "
                            f"{rows_old[first] if first < len(rows_old) else None} vs "
                            f"{rows_new[first] if first < len(rows_new) else None}")
        note = ""
        if extra:
            filled = new.execute(f"select count({extra[0]}) from {table}").fetchone()[0]
            note = f"; new column {extra[0]}: {filled} of {len(rows_new)} rows filled"
        lines.append(f"{table}: {len(rows_old)} rows, equal on {len(cols_old)} shared columns"
                     f" (sha256 {digest}){note}" if rows_old == rows_new else f"{table}: DIFFERENT")
    built = [con.execute("select value from meta where key = 'built'").fetchone() for con in (old, new)]
    lines.append(f"meta.built: {built[0][0] if built[0] else None} -> {built[1][0] if built[1] else None} (allowed)")
    return lines + [f"PROBLEM {p}" for p in problems]


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--old", type=pathlib.Path, required=True)
    parser.add_argument("--new", type=pathlib.Path, required=True)
    parser.add_argument("--float-tolerance", type=float, default=0.0)
    args = parser.parse_args(argv)
    lines = compare(args.old, args.new, args.float_tolerance)
    print("\n".join(lines))
    bad = any(line.startswith("PROBLEM") for line in lines)
    print("only difference: moa.target_name (and meta.built)" if not bad else "NOT the only difference")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
