"""Ticket P3. Fetch the pinned Open Targets copy: python -m moonlight.ot_fetch

moonlight/moonlight_ot.sqlite is not in git. moonlight/ot_pin.json names the
one file the site serves, in the public bucket the ot copy workflow publishes
to (scripts/build_ot_copy.py upload, ticket P2):

    {"bucket": "...", "path": "ot/<release>/moonlight_ot.sqlite",
     "sha256": "<64 hex>", "bytes": <size>, "release": "26.09"}

The pin is written from that release's ot/<release>/manifest.json:

    python -m moonlight.ot_fetch pin --manifest manifest.json --bucket NAME

This downloads https://storage.googleapis.com/<bucket>/<path> into a
temporary file next to the copy's place, then checks, in order:

    bytes      exactly the pinned size (it stops reading past it)
    sha256     exactly the pinned fingerprint
    opens      it opens read-only and SQLite's quick check says ok
    release    the release written inside the file is the pinned release

Only when all four pass is it moved into place, in one step (os.replace).
Any failure prints why, removes the temporary file and exits non-zero; an
older copy, if there is one, is left as it was. The Dockerfile runs this
after the trials fetch, so a failed fetch fails the build and the live site
stays as it is.

The copy's place is moonlight/moonlight_ot.sqlite, or MOONLIGHT_OT_FILE.
The download is trials_fetch's (same checks, unchanged); the network is used
through http_download only, so tests replace that one function. No sign-in:
the bucket is public-read.

    python -m moonlight.ot_fetch [--pin moonlight/ot_pin.json] [--out FILE]
"""

import argparse
import json
import os
import pathlib
import re
import sqlite3
import sys
import tempfile
import urllib.parse
from typing import BinaryIO, List, Optional

from moonlight import ot_copy, trials_fetch
from moonlight.trials_fetch import FetchError

HERE = pathlib.Path(__file__).resolve().parent
PIN_FILE = HERE / "ot_pin.json"
BASE_URL = trials_fetch.BASE_URL
PATH_FORMAT = "ot/{release}/moonlight_ot.sqlite"
PIN_KEYS = ("bucket", "path", "sha256", "bytes", "release")

_RELEASE = re.compile(r"^\d{2}\.\d{2}$")


# ------------------------------------------------------- the one outside call

def http_download(url: str, out: BinaryIO, max_bytes: int) -> None:
    """Write the body at url into out (trials_fetch's download, unchanged)."""
    trials_fetch.http_download(url, out, max_bytes)


# ------------------------------------------------------------------ the pin

def check_pin(pin) -> dict:
    """The pin, checked for shape. FetchError if it is wrong."""
    if not isinstance(pin, dict):
        raise FetchError("the pin is not a JSON object")
    bucket, release = pin.get("bucket"), pin.get("release")
    if not isinstance(bucket, str) or not trials_fetch._BUCKET.match(bucket):
        raise FetchError(f"the pin's bucket is not a bucket name: {bucket!r}")
    if not isinstance(release, str) or not _RELEASE.match(release):
        raise FetchError(f"the pin's release is not like 26.09: {release!r}")
    if pin.get("path") != PATH_FORMAT.format(release=release):
        raise FetchError(f"the pin's path is not {PATH_FORMAT.format(release=release)}: {pin.get('path')!r}")
    if not isinstance(pin.get("sha256"), str) or not trials_fetch._SHA256.match(pin["sha256"]):
        raise FetchError("the pin's sha256 is not 64 lower-case hex characters")
    size = pin.get("bytes")
    if not isinstance(size, int) or isinstance(size, bool) or size <= 0:
        raise FetchError(f"the pin's bytes is not a positive whole number: {size!r}")
    return pin


def read_pin(path: pathlib.Path) -> dict:
    try:
        pin = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise FetchError(f"cannot read the pin {path}: {error}") from error
    return check_pin(pin)


def pin_from_manifest(manifest: dict, bucket: str) -> dict:
    """The pin for a published manifest.json. FetchError unless every gate in
    it passed and it names the release's own file."""
    if not isinstance(manifest, dict):
        raise FetchError("manifest.json is not a JSON object")
    gates = manifest.get("gates")
    if not isinstance(gates, dict) or not gates or not all(
            isinstance(g, dict) and g.get("passed") is True for g in gates.values()):
        raise FetchError("manifest.json does not record every gate as passed")
    pin = {"bucket": bucket, "path": manifest.get("path"), "sha256": manifest.get("sha256"),
           "bytes": manifest.get("bytes"), "release": manifest.get("release")}
    return check_pin(pin)


def url_for(pin: dict) -> str:
    return f"{BASE_URL}/{pin['bucket']}/{urllib.parse.quote(pin['path'])}"


def default_out() -> pathlib.Path:
    return ot_copy.file_path()


# ---------------------------------------------------------------- the fetch

def release_inside(path: pathlib.Path) -> str:
    """The release written in the file. FetchError if it does not open, its
    quick check fails, or it names no release."""
    try:
        con = ot_copy.open_read_only(path)
        try:
            checked = con.execute("pragma quick_check").fetchone()[0]
            if checked != "ok":
                raise FetchError(f"SQLite's quick check says {checked!r}")
            row = con.execute("select value from meta where key = 'release'").fetchone()
        finally:
            con.close()
    except sqlite3.Error as error:
        raise FetchError(f"it does not open as the copy: {error}") from error
    if not row or not row[0]:
        raise FetchError("the file names no release")
    return row[0]


def fetch(pin_path: pathlib.Path = PIN_FILE, out: Optional[pathlib.Path] = None,
          log=print) -> pathlib.Path:
    """Put the pinned file at out, checked. FetchError (or OSError) if not;
    then nothing new is left on disk."""
    pin = read_pin(pin_path)
    out = pathlib.Path(out) if out is not None else default_out()
    url = url_for(pin)
    log(f"ot_fetch: {url} ({pin['bytes']} bytes, release {pin['release']})")
    handle, name = tempfile.mkstemp(prefix=".ot-", suffix=".part", dir=out.parent)
    part = pathlib.Path(name)
    try:
        with os.fdopen(handle, "wb") as file:
            http_download(url, file, pin["bytes"])
        size = part.stat().st_size
        if size != pin["bytes"]:
            raise FetchError(f"got {size} bytes, the pin says {pin['bytes']}")
        found = trials_fetch._sha256(part)
        if found != pin["sha256"]:
            raise FetchError(f"sha256 is {found}, the pin says {pin['sha256']}")
        inside = release_inside(part)
        if inside != pin["release"]:
            raise FetchError(f"the file says release {inside}, the pin says {pin['release']}")
        part.chmod(0o644)
        os.replace(part, out)
    except BaseException:
        part.unlink(missing_ok=True)
        raise
    log(f"ot_fetch: {out} in place, sha256 {pin['sha256']}, release {inside}")
    return out


def main(argv: Optional[List[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["pin"]:
        parser = argparse.ArgumentParser(description="Write moonlight/ot_pin.json from a manifest.json")
        parser.add_argument("--manifest", type=pathlib.Path, required=True)
        parser.add_argument("--bucket", required=True)
        parser.add_argument("--out", type=pathlib.Path, default=PIN_FILE)
        args = parser.parse_args(argv[1:])
        try:
            pin = pin_from_manifest(json.loads(args.manifest.read_text(encoding="utf-8")), args.bucket)
        except (FetchError, OSError, ValueError) as error:
            print(f"ot_fetch pin: FAILED: {error}", file=sys.stderr)
            return 1
        args.out.write_text(json.dumps({k: pin[k] for k in PIN_KEYS}, indent=2) + "\n", encoding="utf-8")
        print(f"ot_fetch pin: wrote {args.out}")
        return 0
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pin", type=pathlib.Path, default=PIN_FILE)
    parser.add_argument("--out", type=pathlib.Path, default=None)
    args = parser.parse_args(argv)
    try:
        fetch(args.pin, args.out)
    except (FetchError, OSError) as error:
        print(f"ot_fetch: FAILED: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
