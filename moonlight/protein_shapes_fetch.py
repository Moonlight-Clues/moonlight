"""Ticket SCI3f. Fetch the pinned protein-shape archive: python -m moonlight.protein_shapes_fetch

The 968 backbone files already in moonlight/protein_shapes/ stay in git. The
other backbones, one {accession}.csv.gz for each science accession whose
canonical AlphaFold DB v6 model covers the whole UniProt sequence, ship as one
archive. moonlight/protein_shapes_v6.pin.json names its sha256, bytes and file
count. This downloads

    https://storage.googleapis.com/moonlight-clues-data/shapes/protein_shapes_v6.tar

checks the size and the sha256, and unpacks the members beside the 968
committed files. Any mismatch fails, so the image build fails and the live
site stays as it is. A member that is not a flat {accession}.csv.gz name
also fails. A member whose name is already in the folder is left alone:
the file already there wins, and its bytes stay as they are.

Standard library only. The network is used through http_download only, so
tests replace that one function. No sign-in: the bucket is public-read.

    python -m moonlight.protein_shapes_fetch [--pin moonlight/protein_shapes_v6.pin.json]
                                             [--out moonlight/protein_shapes]
"""

import argparse
import hashlib
import json
import os
import pathlib
import re
import sys
import tarfile
import tempfile
import urllib.request
from typing import BinaryIO, List, Optional

HERE = pathlib.Path(__file__).resolve().parent
PIN_FILE = HERE / "protein_shapes_v6.pin.json"
OUT = HERE / "protein_shapes"
URL = "https://storage.googleapis.com/moonlight-clues-data/shapes/protein_shapes_v6.tar"
TIMEOUT_SECONDS = 120
CHUNK = 1024 * 1024
USER_AGENT = "moonlight-shapes-fetch"

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_MEMBER = re.compile(
    r"^(?:[OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9](?:[A-Z][A-Z0-9]{2}[0-9]){1,2})\.csv\.gz$"
)


class FetchError(Exception):
    """Any reason the pinned archive cannot be unpacked."""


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


def read_pin(path: pathlib.Path) -> dict:
    """The pin, checked for shape. FetchError if it is missing or wrong."""
    try:
        pin = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise FetchError(f"cannot read the pin {path}: {error}") from error
    if not isinstance(pin, dict):
        raise FetchError(f"the pin {path} is not a JSON object")
    if not isinstance(pin.get("sha256"), str) or not _SHA256.match(pin["sha256"]):
        raise FetchError("the pin's sha256 is not 64 lower-case hex characters")
    size = pin.get("bytes")
    if not isinstance(size, int) or isinstance(size, bool) or size <= 0:
        raise FetchError(f"the pin's bytes is not a positive whole number: {size!r}")
    files = pin.get("files")
    if not isinstance(files, int) or isinstance(files, bool) or files <= 0:
        raise FetchError(f"the pin's files is not a positive whole number: {files!r}")
    if not isinstance(pin.get("source"), str) or not pin["source"].strip():
        raise FetchError("the pin's source is empty")
    if pin.get("licence") != "CC-BY-4.0":
        raise FetchError(f"the pin's licence is not CC-BY-4.0: {pin.get('licence')!r}")
    if not isinstance(pin.get("date"), str) or not _DATE.match(pin["date"]):
        raise FetchError(f"the pin's date is not YYYY-MM-DD: {pin.get('date')!r}")
    return pin


def _sha256(path: pathlib.Path) -> str:
    feed = hashlib.sha256()
    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(CHUNK), b""):
            feed.update(chunk)
    return feed.hexdigest()


def _members(archive: pathlib.Path, expected: int) -> List[tarfile.TarInfo]:
    try:
        tar = tarfile.open(archive, "r:")
    except tarfile.TarError as error:
        raise FetchError(f"the archive does not open: {error}") from error
    with tar:
        members = tar.getmembers()
        if len(members) != expected:
            raise FetchError(f"the archive holds {len(members)} files, the pin says {expected}")
        names = []
        for member in members:
            if not member.isreg() or not _MEMBER.match(member.name) or "/" in member.name:
                raise FetchError(f"the archive member is not a flat backbone file: {member.name!r}")
            names.append(member.name)
        if names != sorted(names) or len(set(names)) != len(names):
            raise FetchError("the archive members are not unique names sorted A to Z")
        return members


def fetch(pin_path: pathlib.Path = PIN_FILE, out: pathlib.Path = OUT, log=print) -> pathlib.Path:
    """Download the pinned archive, check it, and unpack it into out. FetchError
    (or OSError) if not; then no new backbone file is left behind."""
    pin = read_pin(pin_path)
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    log(f"protein_shapes_fetch: {URL} ({pin['bytes']} bytes, {pin['files']} files)")
    handle, name = tempfile.mkstemp(prefix=".shapes-", suffix=".tar.part", dir=out.parent)
    part = pathlib.Path(name)
    added: List[pathlib.Path] = []
    try:
        with os.fdopen(handle, "wb") as file:
            http_download(URL, file, pin["bytes"])
        size = part.stat().st_size
        if size != pin["bytes"]:
            raise FetchError(f"got {size} bytes, the pin says {pin['bytes']}")
        found = _sha256(part)
        if found != pin["sha256"]:
            raise FetchError(f"sha256 is {found}, the pin says {pin['sha256']}")
        members = _members(part, pin["files"])
        with tarfile.open(part, "r:") as tar:
            for member in members:
                dest = out / member.name
                if dest.exists():
                    # A file already in the folder wins. The 968 committed
                    # backbones stay byte for byte even if the archive names them.
                    continue
                source = tar.extractfile(member)
                if source is None:
                    raise FetchError(f"cannot read {member.name}")
                dest.write_bytes(source.read())
                dest.chmod(0o644)
                added.append(dest)
    except BaseException:
        for path in added:
            path.unlink(missing_ok=True)
        raise
    finally:
        part.unlink(missing_ok=True)
    log(f"protein_shapes_fetch: {len(added)} files unpacked into {out}, sha256 {pin['sha256']}")
    return out


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pin", type=pathlib.Path, default=PIN_FILE)
    parser.add_argument("--out", type=pathlib.Path, default=OUT)
    args = parser.parse_args(argv)
    try:
        fetch(args.pin, args.out)
    except (FetchError, OSError) as error:
        print(f"protein_shapes_fetch: FAILED: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
