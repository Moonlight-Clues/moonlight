"""Ticket NAME1. Re-pin saved pages: only the names NAME1 changed, nothing else.

    python scripts/name1_repin.py FILE...          rewrite the files
    python scripts/name1_repin.py --prove [--base REF] FILE...

A saved page holds cards as JSON objects. In each one whose "id" is a medicine NAME1 renamed
(moonlight/medicine_names.json) and whose "medicine" is that medicine's database name (any
capitals, as the page wrote it), the "medicine" value becomes the plain name, in the same
capitals ("TACROLIMUS ANHYDROUS" -> "TACROLIMUS", "Tacrolimus Anhydrous" -> "Tacrolimus").

One move follows from a name: the two In trials boxes are A to Z inside each trial phase, so a
renamed card whose new name sorts elsewhere in its phase moves there, and no other card moves
(in the 26.09 copy only Tenofovir can: it now comes before Tenofovir Alafenamide). This is done
only in a file written as compact JSON, which is read and written back byte for byte.
MAIN 9: in the same cards, the database name is taken out of "forms" (any capitals; every other form
stays, in order), as medicine_names.shown_forms does on the site. A file whose forms change is
written back with the very json.dumps settings that give its old bytes (every such file has them).
Nothing else in the file is touched: not a raw Open Targets answer (its key is "name"), not the
spacing.

--prove checks every file against the version in git at REF (default HEAD; use the commit before
NAME1's re-pin for the whole change): parsed as JSON, the new file with every card "medicine" value
NAME1 changed put back equals the old file with the database name taken out of those cards' forms
(and, in the two In trials boxes, once each box is read as a set of cards); and the bytes are what
this script makes of the old bytes. It prints one line per file and exits 1 on any other
difference.
"""

import argparse
import gzip
import json
import pathlib
import re
import subprocess
import sys
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
RENAMED = json.loads((ROOT / "moonlight" / "medicine_names.json").read_text(encoding="utf-8"))["renamed"]


def _same_case(old: str, new: str) -> str:
    """new written the way old is written: all capitals stays all capitals."""
    return new.upper() if old == old.upper() else new


def _read(path: pathlib.Path, data: bytes = None) -> str:
    data = path.read_bytes() if data is None else data
    return (gzip.decompress(data) if path.name.endswith(".gz") else data).decode("utf-8")


def _write(path: pathlib.Path, text: str) -> None:
    data = text.encode("utf-8")
    path.write_bytes(gzip.compress(data, mtime=0) if path.name.endswith(".gz") else data)


def _cards(value, found):
    """Every card object NAME1 changes, in a parsed file."""
    if isinstance(value, dict):
        change = RENAMED.get(value.get("id"))
        if change and isinstance(value.get("medicine"), str) \
                and value["medicine"].casefold() == change["database_name"].casefold():
            found.append(value)
        for item in value.values():
            _cards(item, found)
    elif isinstance(value, list):
        for item in value:
            _cards(item, found)
    return found


def repin_text(text: str) -> tuple:
    """(new text, how many card names changed). Raises if the bytes and the JSON disagree."""
    count = 0
    for medicine_id, change in RENAMED.items():
        # "id": "<id>" ... "medicine": "<database name>", inside one object (no brace between)
        pattern = re.compile(r'("id":\s*"%s"(?:(?!"id":)[^{}])*?"medicine":\s*")(%s)(")'
                             % (re.escape(medicine_id), re.escape(change["database_name"])), re.IGNORECASE)

        def swap(m):
            nonlocal count
            count += 1
            return m.group(1) + _same_case(m.group(2), change["name"]) + m.group(3)
        text = pattern.sub(swap, text)
    return text, count


BOXES_BY_PHASE = ("more_in_trials", "new_in_trials")


def _key(card):
    return (card["medicine"].casefold(), card["medicine"], card["id"])


def reorder(value, moved):
    """Move each renamed card of an In trials box to its A to Z place inside its trial phase."""
    if isinstance(value, dict):
        for key, item in value.items():
            if key in BOXES_BY_PHASE and isinstance(item, list):
                for card in [c for c in item if isinstance(c, dict) and c.get("id") in RENAMED]:
                    if card["medicine"].casefold() != RENAMED[card["id"]]["name"].casefold():
                        continue
                    at = item.index(card)
                    rest = item[:at] + item[at + 1:]
                    phase = [n for n, c in enumerate(rest) if c.get("trial_phase") == card.get("trial_phase")]
                    if not phase:
                        continue
                    place = next((n for n in phase if _key(rest[n]) > _key(card)), phase[-1] + 1)
                    if place != at:
                        rest.insert(place, card)
                        item[:] = rest
                        moved.append((key, card["medicine"], at, place))
            else:
                reorder(item, moved)
    elif isinstance(value, list):
        for item in value:
            reorder(item, moved)
    return moved


def _compact(value) -> str:
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def drop_forms(value, dropped=None):
    """MAIN 9: each NAME1 card's forms without the database name (any capitals). Changes value in
    place and returns it; dropped (a list) gets one entry per form taken out."""
    if isinstance(value, dict):
        change = RENAMED.get(value.get("id"))
        if change and "medicine" in value and isinstance(value.get("forms"), list):
            keep = [f for f in value["forms"]
                    if not (isinstance(f, str) and f.strip().casefold() == change["database_name"].casefold())]
            if dropped is not None:
                dropped.extend([value["id"]] * (len(value["forms"]) - len(keep)))
            value["forms"] = keep
        for item in value.values():
            drop_forms(item, dropped)
    elif isinstance(value, list):
        for item in value:
            drop_forms(item, dropped)
    return value


_DUMPS = [dict(indent=i, separators=s, ensure_ascii=a, sort_keys=k)
          for i in (None, 1, 2, 4) for s in ((",", ":"), (", ", ": "), (",", ": "))
          for a in (False, True) for k in (False, True)]


def _settings(text: str):
    """The json.dumps settings that give text's bytes back, or None."""
    value, body = json.loads(text), text.rstrip("\n")
    return next((s for s in _DUMPS if json.dumps(value, **s) == body), None)


def repin(text: str) -> tuple:
    """(new text, names changed, cards moved, forms taken out)."""
    new, count = repin_text(text)
    moved, dropped = [], []
    parsed = json.loads(new)
    if _compact(json.loads(text)) == text.rstrip("\n"):
        moved = reorder(parsed, [])
    drop_forms(parsed, dropped)
    if moved or dropped:
        settings = _settings(text)
        if settings is None:
            raise ValueError("no json.dumps settings give this file's bytes back")
        new = json.dumps(parsed, **settings) + text[len(text.rstrip("\n")):]
    return new, count, moved, len(dropped)


def _as_sets(value):
    """The two In trials boxes read as sets of cards (for --prove)."""
    if isinstance(value, dict):
        return {k: (sorted(map(_compact, v)) if k in BOXES_BY_PHASE and isinstance(v, list) else _as_sets(v))
                for k, v in value.items()}
    if isinstance(value, list):
        return [_as_sets(v) for v in value]
    return value


def put_back(value):
    """The parsed file with every NAME1 card name put back to its database name (for --prove)."""
    if isinstance(value, dict):
        out = {k: put_back(v) for k, v in value.items()}
        change = RENAMED.get(out.get("id"))
        if change and isinstance(out.get("medicine"), str) and out["medicine"].casefold() == change["name"].casefold():
            shown = out["medicine"]
            out["medicine"] = _same_case(shown, change["database_name"])
            # The register's search link names what the card shows (api._add_trials, MAIN 9).
            tail = "&intr=" + urllib.parse.quote(shown, safe="")
            if isinstance(out.get("studies_url"), str) and out["studies_url"].endswith(tail):
                out["studies_url"] = (out["studies_url"][:-len(tail)] + "&intr="
                                      + urllib.parse.quote(out["medicine"], safe=""))
        return out
    if isinstance(value, list):
        return [put_back(v) for v in value]
    return value


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="+", type=pathlib.Path)
    parser.add_argument("--prove", action="store_true")
    parser.add_argument("--base", default="HEAD")
    args = parser.parse_args(argv)
    bad = 0
    for path in args.files:
        if args.prove:
            rel = path.resolve().relative_to(ROOT).as_posix()
            old = _read(path, subprocess.run(["git", "show", f"{args.base}:{rel}"], cwd=ROOT, check=True,
                                             capture_output=True).stdout)
            new = _read(path)
            expected, count, moved, dropped = repin(old)
            same_json = _as_sets(put_back(json.loads(new))) == _as_sets(drop_forms(json.loads(old)))
            ok = same_json and new == expected
            bad += not ok
            print(f"{'ok ' if ok else 'BAD'} {rel}: {count} card names changed, {len(moved)} cards moved "
                  f"{moved or ''}, {dropped} database names taken out of forms, "
                  f"JSON equal with names put back: {same_json}, bytes as expected: {new == expected}")
            continue
        text = _read(path)
        new, count, moved, dropped = repin(text)
        wanted = len(_cards(json.loads(text), []))
        if count != wanted:
            raise SystemExit(f"{path}: {count} names found in the bytes, {wanted} in the JSON")
        if new != text:
            _write(path, new)
        print(f"{path}: {count} card names, {len(moved)} moved {moved or ''}, {dropped} forms taken out")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
