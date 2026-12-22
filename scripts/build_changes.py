"""Ticket CHG1. What changed between two built releases.

Reads the previous release's per-page row ids (gzipped JSON, or plain JSON)
and the pages just built (pages.sqlite and medicines.sqlite). Writes:

  moonlight/what_changed.json       rows that joined or left each page's own
                                    Approved list and its own In trials list
  moonlight/release_rows_<release>.json
                                    this release's per-page row ids, for the next
                                    comparison

A page that is not in the previous file's id list gets no Open Targets lines.
The narrower box and the wider box are not this page's own lists. A medicine
still shown on the Approved tab, in any box, is not "no longer listed as
approved". A name that was already on that tab in the previous release, in
any box, is not "newly listed as approved". Those other boxes are stored
under "b" (the own list stays "a"). A row file from before "b" existed has
only "a" and "t". A medicine page that shows no lists, including a short
page, gets no change lines.

The lines are computed from the pages just built and the previous row file.
The pin checks only that file's checksum. A mismatch fails the build, and
nothing is written in place of the lines. Nothing is asked over the network.

Ticket CHG3: a pair in moonlight/approvals.json is our own approval, not Open
Targets'. It is never "newly listed as approved". It is not "no longer in
trials" either, while the Open Targets copy still has a trial row for it.

    python scripts/build_changes.py \
        --pages moonlight/pages.sqlite --medicines moonlight/medicines.sqlite \
        --previous moonlight/release_rows_26_09.json.gz \
        --previous-pin moonlight/release_rows_26_09_pin.json \
        --changes-out moonlight/what_changed.json \
        --current-out moonlight/release_rows_26_12.json
"""

import argparse
import gzip
import hashlib
import json
import pathlib
import sqlite3
import sys
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from moonlight import hand_list_moves, medicine_page, what_changed  # noqa: E402

# Ticket CHG3. The copy the pages were built from.
COPY = ROOT / "moonlight" / "moonlight_ot.sqlite"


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
    path = pathlib.Path(path)
    try:
        raw = path.read_bytes()
        if path.suffix == ".gz" or raw.startswith(b"\x1f\x8b"):
            raw = gzip.decompress(raw)
        found = json.loads(raw)
    except (OSError, ValueError) as error:
        raise ChangesError(f"cannot read {path}: {error}") from error
    if not isinstance(found, dict) or not isinstance(found.get("diseases"), dict) or not isinstance(found.get("medicines"), dict):
        raise ChangesError(f"{path} is not a release-rows file")
    return found


def known_ids(old: dict, rows_key: str, ids_key: str) -> set:
    """Page ids that existed in the previous release.

    disease_ids / medicine_ids names every page, including one whose lists were
    empty. Without that list, only pages that had a row are known. A page in
    neither did not exist, and it gets no Open Targets lines.
    """
    ids = set((old.get(rows_key) or {}).keys())
    found = old.get(ids_key)
    if isinstance(found, list):
        ids.update(str(one) for one in found if one)
    return ids


def _side(page: dict, key: str) -> List[Tuple[str, str]]:
    return _as_pairs((page or {}).get(key))


def snapshot_page(approved, trials, also_on_tab=()) -> Optional[dict]:
    """Own lists under "a" and "t". Other Approved-tab rows under "b".

    "b" is how the next comparison knows a name was already on the Approved
    tab, in a box, so it is not "newly listed as approved".
    """
    page = {}
    a, t = _pairs(approved), _pairs(trials)
    own = {key for key, _name in a}
    b = [pair for pair in _pairs(also_on_tab) if pair[0] not in own]
    if a:
        page["a"] = a
    if t:
        page["t"] = t
    if b:
        page["b"] = b
    return page or None


def already_on_tab(page: Optional[dict]) -> set:
    """Ids on the previous Approved tab: the own list and any box the file recorded."""
    return {key for key, _name in _side(page, "a") + _side(page, "b")}


def hand_approvals() -> set:
    """(disease id, medicine id) for every approval in approvals.json. A retired disease id's successor too."""
    rows = json.loads((ROOT / "moonlight" / "approvals.json").read_text(encoding="utf-8"))
    return {(disease_id, row["medicine_id"])
            for row in rows for disease_id in hand_list_moves.applies_to(row["disease_id"])}


def still_in_ot_trials(disease_id: str, medicine_id: str) -> bool:
    """True while the copy has a trial-stage row for the pair, under the medicine or one of its forms."""
    con = _open(COPY)
    try:
        stages = con.execute(
            "select stage from indication where disease_id = ? and "
            "(drug_id = ? or drug_id in (select id from drug where parent_id = ?))",
            (disease_id, medicine_id, medicine_id)).fetchall()
    finally:
        con.close()
    return any((row[0] or "").startswith(("PHASE_", "EARLY_PHASE_")) for row in stages)


def without_our_trials(old_page: Optional[dict], ours: set, new_trials, pair_of) -> Optional[dict]:
    """The previous page without the In trials rows that only our approval took away.
    pair_of turns a row's id into (disease id, medicine id)."""
    here = {key for key, _name in new_trials}
    kept = [(key, name) for key, name in _side(old_page, "t")
            if key in here or key not in ours or not still_in_ot_trials(*pair_of(key))]
    return dict(old_page or {}, t=kept)


def changes_for(old_page: dict, new_approved, new_trials, still_approved=(), already_approved=None) -> dict:
    return what_changed.list_changes(
        _side(old_page, "a"), _side(old_page, "t"), new_approved, new_trials,
        still_approved, already_approved)


def _count(changes: dict) -> Dict[str, int]:
    totals = {"added_approved": 0, "removed_approved": 0, "added_trials": 0,
              "removed_trials": 0, "moved_to_trials": 0, "pages": 0}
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
        old_diseases = known_ids(old, "diseases", "disease_ids")
        old_medicines = known_ids(old, "medicines", "medicine_ids")
        added_by_us = hand_approvals()
        diseases_now: Dict[str, dict] = {}
        disease_ids: List[str] = []
        disease_changes: Dict[str, dict] = {}
        for row in pages_con.execute("select id, slug, name, level, facts from page where slug is not null"):
            disease_ids.append(row["id"])
            try:
                facts = json.loads(row["facts"])
            except ValueError as error:
                raise ChangesError(f"{row['id']}: facts are not JSON") from error
            approved, trials = what_changed.disease_tab_rows(facts)
            old_page = (old.get("diseases") or {}).get(row["id"])
            snap = snapshot_page(approved, trials, what_changed.disease_approved_tab_extra(facts))
            if snap:
                diseases_now[row["id"]] = snap
            if row["id"] not in old_diseases:
                continue
            ours = {medicine for disease, medicine in added_by_us if disease == row["id"]}
            changed = changes_for(
                without_our_trials(old_page, ours, trials, lambda medicine: (row["id"], medicine)),
                approved, trials, what_changed.disease_approved_tab_ids(facts), already_on_tab(old_page) | ours)
            if changed:
                changed.update(slug=row["slug"], name=row["name"], listed=row["level"] == "listed")
                disease_changes[row["id"]] = changed
        medicines_now: Dict[str, dict] = {}
        medicine_ids: List[str] = []
        medicine_changes: Dict[str, dict] = {}
        for row in med_con.execute("select id, slug, name, page, diseases, extra, proteins, forms from medicine where page != ''"):
            medicine_ids.append(row["id"])
            parsed = {
                "id": row["id"], "slug": row["slug"], "name": row["name"], "page": row["page"],
                "diseases": json.loads(row["diseases"]), "extra": json.loads(row["extra"]),
                "proteins": json.loads(row["proteins"]), "forms": json.loads(row["forms"]),
            }
            approved, trials = what_changed.medicine_tab_rows(parsed)
            old_page = (old.get("medicines") or {}).get(row["id"])
            snap = snapshot_page(approved, trials, what_changed.medicine_approved_tab_extra(parsed))
            if snap:
                medicines_now[row["id"]] = snap
            if row["id"] not in old_medicines:
                continue
            # A short page, and a full page that draws no Approved or In trials list, says nothing.
            if not what_changed.medicine_shows_lists(parsed):
                continue
            ours = {disease for disease, medicine in added_by_us if medicine == row["id"]}
            changed = changes_for(
                without_our_trials(old_page, ours, trials, lambda disease: (disease, row["id"])),
                approved, trials, what_changed.medicine_approved_tab_ids(parsed), already_on_tab(old_page) | ours)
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
    current = {
        "copy_built": copy_built,
        "disease_ids": sorted(disease_ids),
        "diseases": diseases_now,
        "medicine_ids": sorted(medicine_ids),
        "medicines": medicines_now,
        "release": release,
    }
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
    parser.add_argument("--write-pins", action="store_true", help="write the output pin files from the files just written")
    args = parser.parse_args(argv)
    try:
        if args.previous_pin:
            check_pin(args.previous, args.previous_pin)
        document, current, _counts = build(args.pages, args.medicines, args.previous)
        dump(args.changes_out, document)
        dump(args.current_out, current)
        if args.write_pins:
            if not args.changes_pin or not args.current_pin:
                raise ChangesError("--write-pins needs --changes-pin and --current-pin")
            write_pin(args.changes_out, args.changes_pin)
            write_pin(args.current_out, args.current_pin)
    except ChangesError as error:
        print("stopped:", error, file=sys.stderr)
        return 1
    print(f"Open Targets {document['to_release']} compared with {document['from_release']}, "
          f"read {document['copy_built']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
