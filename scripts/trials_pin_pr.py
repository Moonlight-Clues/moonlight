"""Ticket R7c. After a real publish, write moonlight/trials_pin.json for the
pull request the weekly run opens (.github/workflows/refresh-trials.yml).

    python scripts/trials_pin_pr.py --latest latest.json --bucket NAME \
        --pin moonlight/trials_pin.json --body-out pr_body.md \
        [--github-output "$GITHUB_OUTPUT"]

latest.json is the manifest the run just published (scripts/publish_trials.py).
This writes the pin in exactly the format ticket R7b uses (key order bucket,
path, sha256, bytes, run_date; two-space indent; one newline at the end) and
checks it with moonlight.trials_fetch.read_pin.

    pin unchanged   writes nothing, prints "changed=false" (no pull request)
    pin changed     writes the pin and the pull request text, "changed=true"

The pull request text gives the studies, recruiting and by-invitation counts
with the change from the previous pin's file. That file is fetched from the
public bucket the way the site build fetches it (moonlight.trials_fetch.fetch,
size and sha256 checked); if that fails the text says the counts are not
available and the pull request is still opened.

The network is used through moonlight.trials_fetch.http_download only, so
tests replace that one function. Nothing is merged by this code.
"""

import argparse
import json
import os
import pathlib
import sqlite3
import sys
import tempfile
import zlib
from typing import Callable, Optional

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import publish_trials  # noqa: E402
from moonlight import trials_fetch  # noqa: E402

PIN_FILE = ROOT / "moonlight" / "trials_pin.json"
MERGE_LINE = "Merge only after the tests check is green."
COUNT_NAMES = (("studies", "Studies"), ("recruiting", "Recruiting"),
               ("by_invitation", "By invitation"))


def pin_from_latest(latest: dict, bucket: str) -> dict:
    """The pin for the file latest.json describes, keys in R7b's order."""
    return {"bucket": bucket, "path": latest["path"], "sha256": latest["sha256"],
            "bytes": latest["bytes"], "run_date": latest["run_date"]}


def pin_text(pin: dict) -> str:
    """Exactly how R7b wrote moonlight/trials_pin.json."""
    return json.dumps(pin, indent=2) + "\n"


def write_pin(pin_path: pathlib.Path, pin: dict) -> bool:
    """Write pin to pin_path, checked with read_pin before it replaces the old
    one. Returns False (and writes nothing) when the pin is already this."""
    pin_path = pathlib.Path(pin_path)
    try:
        old = trials_fetch.read_pin(pin_path)
    except trials_fetch.FetchError:
        old = None
    handle, name = tempfile.mkstemp(prefix=".pin-", suffix=".tmp", dir=pin_path.parent)
    part = pathlib.Path(name)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(pin_text(pin))
        if trials_fetch.read_pin(part) != pin:
            raise trials_fetch.FetchError("the pin read back is not the pin written")
        if old == pin:
            return False
        os.replace(part, pin_path)
    finally:
        part.unlink(missing_ok=True)
    return True


def previous_counts(pin_path: pathlib.Path,
                    fetch: Callable = None, counts: Callable = None) -> Optional[dict]:
    """The counts in the file the pin at pin_path names, or None if that file
    cannot be fetched and read."""
    fetch = fetch or trials_fetch.fetch
    counts = counts or publish_trials.file_counts
    try:
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "trials.sqlite"
            fetch(pin_path, out, log=lambda line: None)
            return counts(out)
    except (trials_fetch.FetchError, OSError, sqlite3.Error, zlib.error,
            ValueError, TypeError):
        return None


def body_text(pin: dict, new_counts: dict, old_pin: Optional[dict],
              old_counts: Optional[dict]) -> str:
    lines = [f"The weekly trials run published `gs://{pin['bucket']}/{pin['path']}` "
             f"({pin['bytes']} bytes, run {pin['run_date']}).",
             "This changes `moonlight/trials_pin.json` to that file.", ""]
    if old_pin is not None and old_counts is not None:
        lines += [f"| | This file ({pin['run_date']}) | Previous pin ({old_pin['run_date']}) | Change |",
                  "|---|---:|---:|---:|"]
        for key, label in COUNT_NAMES:
            now, before = int(new_counts[key]), int(old_counts[key])
            lines.append(f"| {label} | {now} | {before} | {now - before:+d} |")
    else:
        lines += ["| | This file |", "|---|---:|"]
        for key, label in COUNT_NAMES:
            lines.append(f"| {label} | {int(new_counts[key])} |")
        lines += ["", "The previous pin's file could not be read, so there is no change to show."]
    lines += ["", MERGE_LINE, ""]
    return "\n".join(lines)


def run(latest_path: pathlib.Path, bucket: str, pin_path: pathlib.Path,
        body_out: Optional[pathlib.Path], log: Callable[[str], None] = print) -> bool:
    """Write the pin and the pull request text. True if the pin changed."""
    latest = json.loads(pathlib.Path(latest_path).read_text(encoding="utf-8"))
    pin = pin_from_latest(latest, bucket)
    try:
        old_pin = trials_fetch.read_pin(pin_path)
    except trials_fetch.FetchError:
        old_pin = None
    if old_pin == pin:
        log(f"trials pin already names {pin['path']}: no pull request")
        return False
    # The previous pin's file is read before the pin is replaced.
    old_counts = previous_counts(pin_path) if old_pin is not None else None
    write_pin(pin_path, pin)
    log(f"trials pin now names {pin['path']} (was "
        f"{old_pin['path'] if old_pin else 'no readable pin'})")
    if body_out is not None:
        pathlib.Path(body_out).write_text(
            body_text(pin, latest["counts"], old_pin, old_counts), encoding="utf-8")
    return True


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--latest", type=pathlib.Path, required=True)
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--pin", type=pathlib.Path, default=PIN_FILE)
    parser.add_argument("--body-out", type=pathlib.Path)
    parser.add_argument("--github-output", default="")
    args = parser.parse_args(argv)
    changed = run(args.latest, args.bucket, args.pin, args.body_out)
    line = f"changed={'true' if changed else 'false'}"
    print(line)
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as file:
            file.write(line + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
