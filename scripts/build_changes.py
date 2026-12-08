"""Ticket CHG1. What changed between two built releases.

Reads the previous release's per-page row ids (a small JSON file) and the
pages just built (pages.sqlite and medicines.sqlite). Writes:

  moonlight/what_changed.json       added and removed approved and in-trials
                                    rows, per disease page and per medicine page
  moonlight/release_rows_<release>.json
                                    this release's per-page row ids, for the next
                                    comparison

Rows are the ones the page shows: a disease's Approved tab and In trials tab,
and a medicine's. A short medicine page shows neither, so it has no rows.

The date on every Open Targets line is this release's copy_built (when
Moonlight read the release), taken from pages.sqlite. Nothing is asked over
the network. A pin that does not match stops the build.

    python scripts/build_changes.py \
        --pages moonlight/pages.sqlite --medicines moonlight/medicines.sqlite \
        --previous moonlight/release_rows_26_09.json \
        --previous-pin moonlight/release_rows_26_09_pin.json \
        --changes-out moonlight/what_changed.json \
        --changes-pin moonlight/what_changed_pin.json \
        --current-out moonlight/release_rows_26_12.json \
        --current-pin moonlight/release_rows_26_12_pin.json --check
"""

import argparse
import hashlib
import json
import pathlib
import sqlite3
import sys
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from moonlight import medicine_page, what_changed  # noqa: E402


class ChangesError(RuntimeError):
    """Something the build must not guess about. Nothing is trusted."""


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def read_pin(path: pathlib.Path) -> dict:
    try:
        pin = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ChangesError(f"cannot read pin {path}: {error}") from error
    if not isinstance(pin, dict) or not isinstance(pin.get("sha256"), str) or not isinstance(pin.get("bytes"), int):
        raise ChangesError(f"pin {path} must hold sha256 and bytes")
    return pin


def check_pin(path: pathlib.Path, pin_path: pathlib.Path) -> None:
    raw = pathlib.Path(path).read_bytes()
    pin = read_pin(pin_path)
    got = _sha(raw)
    if got != pin["sha256"] or len(raw) != pin["bytes"]:
        raise ChangesError(f"{path}: sha256 {got} bytes {len(raw)} does not match {pin_path.name}")


def write_pin(path: pathlib.Path, pin_path: pathlib.Path) -> None:
    raw = pathlib.Path(path).read_bytes()
    pathlib.Path(pin_path).write_text(
        json.dumps({"sha256": _sha(raw), "bytes": len(raw)}, indent=1) + "\n", encoding="utf-8")


def dump(path: pathlib.Path, obj: dict) -> None:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n"
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)


def _open(path: pathlib.Path) -> sqlite3.Connection:
    path = pathlib.Path(path)
    if not path.is_file():
        raise ChangesError(f"no file at {path}")
    con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def _pairs(rows: Iterable[Sequence[str]]) -> List[List[str]]:
    found = {}
    for key, name in rows:
        if key and name and key not in found:
            found[key] = name
    return [[key, found[key]] for key in sorted(found)]


def _as_pairs(stored) -> List[Tuple[str, str]]:
    pairs = []
    for item in stored or []:
        if isinstance(item, (list, tuple)) and len(item) == 2 and item[0] and item[1]:
            pairs.append((str(item[0]), str(item[1])))
    return pairs


def load_previous(path: pathlib.Path) -> dict:
    try:
        found = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ChangesError(f"cannot read {path}: {error}") from error
    if not isinstance(found, dict) or not isinstance(found.get("diseases"), dict) or not isinstance(found.get("medicines"), dict):
        raise ChangesError(f"{path} is not a release-rows file")
    return found


def _side(page: dict, key: str) -> List[Tuple[str, str]]:
    return _as_pairs((page or {}).get(key))


def snapshot_page(approved, trials) -> Optional[dict]:
    page = {}
    a, t = _pairs(approved), _pairs(trials)
    if a:
        page["a"] = a
    if t:
        page["t"] = t
    return page or None


def changes_for(old_page: dict, new_approved, new_trials) -> dict:
    added_approved, removed_approved = what_changed.diff_names(_side(old_page, "a"), new_approved)
    added_trials, removed_trials = what_changed.diff_names(_side(old_page, "t"), new_trials)
    found = {}
    if added_approved:
        found["added_approved"] = added_approved
    if removed_approved:
        found["removed_approved"] = removed_approved
    if added_trials:
        found["added_trials"] = added_trials
    if removed_trials:
        found["removed_trials"] = removed_trials
    return found


def _count(changes: dict) -> Dict[str, int]:
    totals = {"added_approved": 0, "removed_approved": 0, "added_trials": 0, "removed_trials": 0, "pages": 0}
    for info in changes.values():
        hit = False
        for key in totals:
            if key == "pages":
                continue
            n = len(info.get(key) or [])
            totals[key] += n
            hit = hit or n > 0
        if hit:
            totals["pages"] += 1
    return totals


def build(pages: pathlib.Path, medicines: pathlib.Path, previous: pathlib.Path) -> Tuple[dict, dict, dict]:
    """(what_changed document, current release-rows, counts)."""
    old = load_previous(previous)
    pages_con = _open(pages)
    med_con = _open(medicines)
    try:
        record = dict(pages_con.execute("select key, value from build"))
        release = record.get("release") or ""
        copy_built = record.get("copy_built") or ""
        if not release or not copy_built:
            raise ChangesError("pages.sqlite has no release or copy_built")
        diseases_now: Dict[str, dict] = {}
        disease_changes: Dict[str, dict] = {}
        for row in pages_con.execute("select id, slug, name, level, facts from page where slug is not null"):
            try:
                facts = json.loads(row["facts"])
            except ValueError as error:
                raise ChangesError(f"{row['id']}: facts are not JSON") from error
            approved, trials = what_changed.disease_tab_rows(facts)
            snap = snapshot_page(approved, trials)
            if snap:
                diseases_now[row["id"]] = snap
            changed = changes_for((old.get("diseases") or {}).get(row["id"]), approved, trials)
            if changed:
                changed.update(slug=row["slug"], name=row["name"], listed=row["level"] == "listed")
                disease_changes[row["id"]] = changed
        medicines_now: Dict[str, dict] = {}
        medicine_changes: Dict[str, dict] = {}
        for row in med_con.execute("select id, slug, name, page, diseases, extra, proteins, forms from medicine where page != ''"):
            parsed = {
                "id": row["id"], "slug": row["slug"], "name": row["name"], "page": row["page"],
                "diseases": json.loads(row["diseases"]), "extra": json.loads(row["extra"]),
                "proteins": json.loads(row["proteins"]), "forms": json.loads(row["forms"]),
            }
            approved, trials = what_changed.medicine_tab_rows(parsed)
            snap = snapshot_page(approved, trials)
            if snap:
                medicines_now[row["id"]] = snap
            changed = changes_for((old.get("medicines") or {}).get(row["id"]), approved, trials)
            if changed:
                changed.update(slug=row["slug"], name=row["name"], listed=bool(medicine_page.is_listed(parsed)))
                medicine_changes[row["id"]] = changed
    finally:
        pages_con.close()
        med_con.close()
    document = {
        "copy_built": copy_built,
        "diseases": disease_changes,
        "from_release": old.get("release") or "",
        "medicines": medicine_changes,
        "to_release": release,
    }
    current = {"copy_built": copy_built, "diseases": diseases_now, "medicines": medicines_now, "release": release}
    counts = {"diseases": _count(disease_changes), "medicines": _count(medicine_changes)}
    return document, current, counts


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pages", type=pathlib.Path, required=True)
    parser.add_argument("--medicines", type=pathlib.Path, required=True)
    parser.add_argument("--previous", type=pathlib.Path, required=True)
    parser.add_argument("--previous-pin", type=pathlib.Path)
    parser.add_argument("--changes-out", type=pathlib.Path, required=True)
    parser.add_argument("--changes-pin", type=pathlib.Path)
    parser.add_argument("--current-out", type=pathlib.Path, required=True)
    parser.add_argument("--current-pin", type=pathlib.Path)
    parser.add_argument("--check", action="store_true", help="fail if an output does not match its pin")
    parser.add_argument("--write-pins", action="store_true", help="write the output pin files from the files just written")
    args = parser.parse_args(argv)
    try:
        if args.previous_pin:
            check_pin(args.previous, args.previous_pin)
        document, current, counts = build(args.pages, args.medicines, args.previous)
        dump(args.changes_out, document)
        dump(args.current_out, current)
        if args.write_pins:
            if not args.changes_pin or not args.current_pin:
                raise ChangesError("--write-pins needs --changes-pin and --current-pin")
            write_pin(args.changes_out, args.changes_pin)
            write_pin(args.current_out, args.current_pin)
        if args.check:
            if not args.changes_pin or not args.current_pin:
                raise ChangesError("--check needs --changes-pin and --current-pin")
            check_pin(args.changes_out, args.changes_pin)
            check_pin(args.current_out, args.current_pin)
    except ChangesError as error:
        print("stopped:", error, file=sys.stderr)
        return 1
    diseases, medicines = counts["diseases"], counts["medicines"]
    print(f"release {document['from_release']} -> {document['to_release']} read {document['copy_built']}")
    print(f"diseases: {diseases['pages']} pages, "
          f"approved +{diseases['added_approved']} -{diseases['removed_approved']}, "
          f"in trials +{diseases['added_trials']} -{diseases['removed_trials']}")
    print(f"medicines: {medicines['pages']} pages, "
          f"approved +{medicines['added_approved']} -{medicines['removed_approved']}, "
          f"in trials +{medicines['added_trials']} -{medicines['removed_trials']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
