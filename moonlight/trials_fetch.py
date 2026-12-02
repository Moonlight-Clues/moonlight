"""Ticket R7b. Fetch the pinned trials file: python -m moonlight.trials_fetch

moonlight/trials.sqlite is not in git. moonlight/trials_pin.json names the one
file the site serves, in the public bucket the weekly job publishes to
(scripts/publish_trials.py):

    {"bucket": "...", "path": "trials/<run_date>/trials.sqlite",
     "sha256": "<64 hex>", "bytes": <size>, "run_date": "YYYY-MM-DD"}

This downloads https://storage.googleapis.com/<bucket>/<path> into a
temporary file next to moonlight/trials.sqlite, then checks, in order:

    bytes      exactly the pinned size (it stops reading past it)
    sha256     exactly the pinned fingerprint
    opens      moonlight.trials.Trials.open opens it
    run_date   the file's own checked date is the pinned run_date

Only when all four pass is it moved into place, in one step (os.replace).
Any failure prints why, removes the temporary file and exits non-zero; an
older moonlight/trials.sqlite, if there is one, is left as it was. The
Dockerfile runs this, so a failed fetch fails the build and the live site
stays as it is.

Standard library only. The network is used through http_download only, so
tests replace that one function. No sign-in: the bucket is public-read.

    python -m moonlight.trials_fetch [--pin moonlight/trials_pin.json]
                                     [--out moonlight/trials.sqlite]
"""

import argparse
import hashlib
import json
import os
import pathlib
import re
import sys
import tempfile
import urllib.parse
import urllib.request
from typing import BinaryIO, List, Optional

from moonlight import trials as trials_module

HERE = pathlib.Path(__file__).resolve().parent
PIN_FILE = HERE / "trials_pin.json"
OUT = HERE / "trials.sqlite"
BASE_URL = "https://storage.googleapis.com"
TIMEOUT_SECONDS = 120
CHUNK = 1024 * 1024
USER_AGENT = "moonlight-trials-fetch"

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_BUCKET = re.compile(r"^[a-z0-9][a-z0-9._-]{1,220}[a-z0-9]$")


class FetchError(Exception):
    """Any reason the pinned file cannot be put in place."""


# ------------------------------------------------------- the one outside call

def http_download(url: str, out: BinaryIO, max_bytes: int) -> None:
    """Write the body at url into out. Raises FetchError when the answer is
    not 200 or runs past max_bytes, OSError on a network failure."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    written = 0
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as answer:
        status = getattr(answer, "status", 200)
        if status != 200:
            raise FetchError(f"{url} answered HTTP {status}")
        while True:
            chunk = answer.read(CHUNK)
            if not chunk:
                return
            written += len(chunk)
            out.write(chunk)
            if written > max_bytes:
                raise FetchError(f"{url} sent more than the pinned {max_bytes} bytes")


# ------------------------------------------------------------------ the pin

def read_pin(path: pathlib.Path) -> dict:
    """The pin, checked for shape. FetchError if it is missing or wrong."""
    try:
        pin = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise FetchError(f"cannot read the pin {path}: {error}") from error
    if not isinstance(pin, dict):
        raise FetchError(f"the pin {path} is not a JSON object")
    bucket, where = pin.get("bucket"), pin.get("path")
    if not isinstance(bucket, str) or not _BUCKET.match(bucket):
        raise FetchError(f"the pin's bucket is not a bucket name: {bucket!r}")
    if (not isinstance(where, str) or not where or where.startswith("/")
            or any(part in ("", ".", "..") for part in where.split("/"))):
        raise FetchError(f"the pin's path is not an object path: {where!r}")
    if not isinstance(pin.get("sha256"), str) or not _SHA256.match(pin["sha256"]):
        raise FetchError("the pin's sha256 is not 64 lower-case hex characters")
    size = pin.get("bytes")
    if not isinstance(size, int) or isinstance(size, bool) or size <= 0:
        raise FetchError(f"the pin's bytes is not a positive whole number: {size!r}")
    if not isinstance(pin.get("run_date"), str) or not _DATE.match(pin["run_date"]):
        raise FetchError(f"the pin's run_date is not YYYY-MM-DD: {pin.get('run_date')!r}")
    return pin


def url_for(pin: dict) -> str:
    return f"{BASE_URL}/{pin['bucket']}/{urllib.parse.quote(pin['path'])}"


# ---------------------------------------------------------------- the fetch

def _sha256(path: pathlib.Path) -> str:
    feed = hashlib.sha256()
    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(CHUNK), b""):
            feed.update(chunk)
    return feed.hexdigest()


def fetch(pin_path: pathlib.Path = PIN_FILE, out: pathlib.Path = OUT,
          log=print) -> pathlib.Path:
    """Put the pinned file at out, checked. FetchError (or OSError) if not;
    then nothing new is left on disk."""
    pin = read_pin(pin_path)
    out = pathlib.Path(out)
    url = url_for(pin)
    log(f"trials_fetch: {url} ({pin['bytes']} bytes, run {pin['run_date']})")
    handle, name = tempfile.mkstemp(prefix=".trials-", suffix=".part", dir=out.parent)
    part = pathlib.Path(name)
    try:
        with os.fdopen(handle, "wb") as file:
            http_download(url, file, pin["bytes"])
        size = part.stat().st_size
        if size != pin["bytes"]:
            raise FetchError(f"got {size} bytes, the pin says {pin['bytes']}")
        found = _sha256(part)
        if found != pin["sha256"]:
            raise FetchError(f"sha256 is {found}, the pin says {pin['sha256']}")
        opened = trials_module.Trials.open(part)
        if opened is None:
            raise FetchError("moonlight.trials.Trials.open could not open it")
        try:
            checked = opened.checked
        finally:
            opened.close()
        if checked != pin["run_date"]:
            raise FetchError(f"the file says it was checked {checked}, the pin says {pin['run_date']}")
        part.chmod(0o644)
        os.replace(part, out)
    except BaseException:
        part.unlink(missing_ok=True)
        raise
    log(f"trials_fetch: {out} in place, sha256 {pin['sha256']}, checked {checked}")
    return out


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pin", type=pathlib.Path, default=PIN_FILE)
    parser.add_argument("--out", type=pathlib.Path, default=OUT)
    args = parser.parse_args(argv)
    try:
        fetch(args.pin, args.out)
    except (FetchError, OSError) as error:
        print(f"trials_fetch: FAILED: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
