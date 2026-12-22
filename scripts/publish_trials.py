"""Ticket R7a. Check a freshly built trials file, and publish it to the bucket.

Used by .github/workflows/refresh-trials.yml, once a week. Nothing the site
serves changes: the file goes to a Cloud Storage bucket, not into moonlight/.

    python scripts/publish_trials.py download --out clinical_report.parquet
        The Open Targets parquet named by OT_SOURCE in scripts/build_trials.py.
    python scripts/publish_trials.py download --what diseases --out disease.parquet
        Ticket 3.61: the disease names parquet, OT_DISEASE_SOURCE.

    python scripts/publish_trials.py check --file NEW.sqlite --build-exit 0 \
        [--bucket NAME] [--previous-file tests/fixtures/trials_2026-11-30.sqlite] \
        [--today 2026-12-07] [--commit SHA] [--latest-out latest.json] \
        [--summary-out "$GITHUB_STEP_SUMMARY"]
        Every gate below. Exit 0 only when every gate passed; then (with
        --latest-out) latest.json is written for the upload.

    python scripts/publish_trials.py upload --file NEW.sqlite \
        --latest latest.json --bucket NAME
        The dated file first, latest.json last. Nothing is ever deleted.

Where "the previous file" comes from (Kashish, 2 Dec 2026)
    The bucket is public-read, so the last manifest is read with a plain
    HTTPS GET, no sign-in:
        https://storage.googleapis.com/<bucket>/trials/latest.json
    404 means first run: the previous file is the 30 Nov file kept in the
    repo as tests/fixtures/trials_2026-11-30.sqlite (ticket R7b: the served
    moonlight/trials.sqlite is no longer in git). Any other failure to read
    it is a failed gate, not a first run.
    The bucket name comes from the TRIALS_BUCKET repository variable, never
    from this code.

Gates (any one failing: no upload, the job fails)
    build       build_trials.py exited 0, and the file is not over its MAX_BYTES
    opens       moonlight.trials.Trials.open(file) opens it
    previous    the previous manifest could be read (or 404: first run)
    studies     within 2% of the previous studies count
    recruiting  overallStatus RECRUITING within 10% of the previous count
    by_invitation  ENROLLING_BY_INVITATION above 0
    not_found   at most 1% of the NCT numbers requested
    run_date    is today, and not older than the previous run_date

A one-time announced jump (ticket 3.61, Kashish's decision A, 3 Dec 2026)
    check --expected-studies N --expected-recruiting M (both, or neither):
    the studies and recruiting gates compare the new file with N and M (the
    same 2% and 10%) instead of the previous file. Every other gate is the
    same, the previous manifest is still read, and the summary line and
    latest.json say "announced jump: expected_studies=N, expected_recruiting=M".
    The workflow passes them only on a run by hand; empty means no jump.

The network is used through http_get only, and gcloud through run_gcloud
only, so tests replace those two functions.
"""

import argparse
import datetime
import hashlib
import http.client
import json
import os
import pathlib
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zlib
from typing import Callable, List, Optional, Sequence, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import build_trials  # noqa: E402
from moonlight import trials as trials_module  # noqa: E402

REPO_FILE = ROOT / "tests" / "fixtures" / "trials_2026-11-30.sqlite"
OT_PIN = ROOT / "moonlight" / "ot_pin.json"  # ticket OT2a: the copy the pages are built from
PUBLIC_URL = "https://storage.googleapis.com/{bucket}/trials/latest.json"
LATEST_OBJECT = "trials/latest.json"
DATED_OBJECT = "trials/{run_date}/trials.sqlite"

STUDIES_LIMIT = 0.02
RECRUITING_LIMIT = 0.10
NOT_FOUND_LIMIT = 0.01

TIMEOUT_SECONDS = 300
DOWNLOAD_TRIES = 8  # the EBI server sometimes resets a connection; it answers on a retry
USER_AGENT = build_trials.USER_AGENT


# ------------------------------------------------------- the two outside calls

def http_get(url: str) -> Tuple[int, bytes]:
    """One real GET. Returns (status, body). The one place the network is used."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as answer:
            return answer.status, answer.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def run_gcloud(args: Sequence[str]) -> None:
    """One gcloud command. The one place gcloud is used. Raises if it fails;
    gcloud's own message is still printed, and kept on the error as .stderr."""
    done = subprocess.run(["gcloud", *args], stderr=subprocess.PIPE, text=True)
    if done.stderr:
        print(done.stderr, end="", file=sys.stderr, flush=True)
    if done.returncode:
        raise subprocess.CalledProcessError(done.returncode, ["gcloud", *args], stderr=done.stderr)


def copy_new(gcloud: Callable[[Sequence[str]], None], args: Sequence[str],
             source: str, target: str) -> None:
    """Ticket CL1. Copy to a path that must not exist yet (--if-generation-match=0),
    so a published file can never be replaced. If gcloud refuses, stop with a plain
    error naming the path."""
    try:
        gcloud(["storage", "cp", "--if-generation-match=0", *args, source, target])
    except subprocess.CalledProcessError as error:
        text = str(getattr(error, "stderr", "") or "")
        said = (" gcloud said 412 (precondition failed), so the object is already there."
                if "412" in text or "precondition" in text.lower() else
                f" gcloud failed (exit {error.returncode}); see its message above.")
        raise RuntimeError(f"{target} was refused, most likely because it already exists. "
                           f"Nothing was overwritten and nothing after it was uploaded.{said}") from error


# ---------------------------------------------------------------- download

DOWNLOADS = {"clinical_report": build_trials.OT_SOURCE,
             "diseases": build_trials.OT_DISEASE_SOURCE}  # ticket 3.61


def download(out: pathlib.Path, get: Callable[[str], Tuple[int, bytes]] = None,
             sleep: Callable[[float], None] = time.sleep,
             tries: int = DOWNLOAD_TRIES, url: Optional[str] = None) -> int:
    """The clinical_report parquet named by OT_SOURCE (or, ticket 3.61, the
    parquet at url), to out. Retries a
    dropped connection or a 5xx; stops at once on any other answer (a 403
    is a refusal: stop and ask). Returns the size in bytes."""
    get = get or http_get
    url = url or build_trials.OT_SOURCE
    last = ""
    for attempt in range(tries):
        try:
            status, body = get(url)
        except (urllib.error.URLError, OSError, http.client.HTTPException) as error:
            status, body = 0, str(error).encode()
        if status == 200:
            if body[:4] != b"PAR1" or body[-4:] != b"PAR1":
                raise RuntimeError("the download is not a whole parquet file")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(body)
            return len(body)
        last = f"{status}: {body[:200]!r}"
        if status != 0 and status < 500:
            raise RuntimeError(f"{url} answered {last}")
        sleep(min(60, 5 * (attempt + 1)))
    raise RuntimeError(f"{url} failed {tries} times; last {last}")


# ------------------------------------------------------------------- counts

def file_counts(path: pathlib.Path) -> dict:
    """What the gates read from one trials file: run_date, ot_release,
    ctgov_data_timestamp, studies (rows), recruiting and by_invitation
    (overallStatus of every stored study), requested and not_found (the
    builder's own counts in the meta row)."""
    con = sqlite3.connect(f"{pathlib.Path(path).resolve().as_uri()}?mode=ro", uri=True)
    try:
        run_date, ot_release, stamp, counts, zdict = con.execute(
            "SELECT run_date, ot_release, ctgov_data_timestamp, counts, zdict FROM meta").fetchone()
        zdict = bytes(zdict)
        studies = recruiting = by_invitation = 0
        for (blob,) in con.execute("SELECT study FROM studies"):
            unpacker = zlib.decompressobj(zdict=zdict) if zdict else zlib.decompressobj()
            study = json.loads(unpacker.decompress(blob) + unpacker.flush())
            status = ((study.get("protocolSection") or {}).get("statusModule") or {}).get("overallStatus")
            studies += 1
            recruiting += status == trials_module.RECRUITING
            by_invitation += status == trials_module.BY_INVITATION
    finally:
        con.close()
    counts = json.loads(counts)
    return {"run_date": run_date, "ot_release": ot_release, "ctgov_data_timestamp": stamp,
            "studies": studies, "recruiting": recruiting, "by_invitation": by_invitation,
            "requested": counts.get("requested"), "not_found": counts.get("not_found")}


def previous_from_bucket(bucket: str, get: Callable[[str], Tuple[int, bytes]] = None
                         ) -> Tuple[Optional[dict], str]:
    """(the last manifest, where it came from); (None, why) on 404, the first
    run. Any other failure raises: that is a failed gate, not a first run."""
    get = get or http_get
    url = PUBLIC_URL.format(bucket=bucket)
    try:
        status, body = get(url)
    except (urllib.error.URLError, OSError) as error:
        raise RuntimeError(f"could not read {url}: {error}") from error
    if status == 404:
        return None, f"{url} answered 404: first run"
    if status != 200:
        raise RuntimeError(f"could not read {url}: answered {status}")
    try:
        manifest = json.loads(body.decode("utf-8"))
        counts = manifest["counts"]
        return {"run_date": manifest["run_date"], "studies": int(counts["studies"]),
                "recruiting": int(counts["recruiting"]),
                "by_invitation": int(counts["by_invitation"])}, url
    except (ValueError, KeyError, TypeError) as error:
        raise RuntimeError(f"{url} is not a trials manifest: {error}") from error


# -------------------------------------------------------------------- gates

def _within(name: str, now: int, before: int, limit: float) -> Tuple[str, bool, str]:
    change = (now - before) / before if before else (0.0 if now == before else float("inf"))
    ok = abs(change) <= limit
    return (name, ok, f"{now} now, {before} before ({change:+.1%}; limit {limit:.0%})")


def announced_note(expected: dict) -> str:
    """Ticket 3.61. The words the summary line and latest.json carry."""
    return (f"announced jump: expected_studies={expected['studies']}, "
            f"expected_recruiting={expected['recruiting']}")


def gates(new: dict, previous: Optional[dict], build_exit: int, size: int, opens: bool,
          today: str, previous_note: str,
          expected: Optional[dict] = None) -> List[Tuple[str, bool, str]]:
    """Every gate as (name, passed, what it read). previous None means the
    previous manifest could not be read: the comparing gates fail too.

    expected (ticket 3.61): {"studies": N, "recruiting": M}, a jump announced
    by hand. Then the studies and recruiting gates compare with N and M, at
    the same limits; nothing else changes."""
    found = [("build", build_exit == 0 and size <= build_trials.MAX_BYTES,
              f"build_trials.py exited {build_exit}; {size} bytes, limit {build_trials.MAX_BYTES}"),
             ("opens", opens, "Trials.open opened it" if opens else "Trials.open gave None"),
             ("previous", previous is not None, previous_note)]
    if expected is not None:
        for name, limit in (("studies", STUDIES_LIMIT), ("recruiting", RECRUITING_LIMIT)):
            gate, ok, what = _within(name, new[name], expected[name], limit)
            found.append((gate, ok, what.replace(" before (", " announced (", 1)))
    elif previous is not None:
        found.append(_within("studies", new["studies"], previous["studies"], STUDIES_LIMIT))
        found.append(_within("recruiting", new["recruiting"], previous["recruiting"],
                             RECRUITING_LIMIT))
    else:
        found.append(("studies", False, f"{new['studies']} now; no previous count"))
        found.append(("recruiting", False, f"{new['recruiting']} now; no previous count"))
    found.append(("by_invitation", new["by_invitation"] > 0,
                  f"{new['by_invitation']} ENROLLING_BY_INVITATION (must be above 0)"))
    requested, missing = new.get("requested"), new.get("not_found")
    ok = isinstance(requested, int) and isinstance(missing, int) and requested > 0 \
        and missing <= NOT_FOUND_LIMIT * requested
    found.append(("not_found", ok, f"{missing} not found of {requested} requested "
                                   f"(limit {NOT_FOUND_LIMIT:.0%})"))
    before = previous["run_date"] if previous is not None else None
    ok = new["run_date"] == today and before is not None and new["run_date"] >= before
    found.append(("run_date", ok, f"{new['run_date']}; today {today}; previous {before}"))
    return found


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def manifest(path: pathlib.Path, new: dict, commit: str, note: str = "") -> dict:
    found = {"run_date": new["run_date"], "ot_release": new["ot_release"],
            "ctgov_data_timestamp": new["ctgov_data_timestamp"],
            "path": DATED_OBJECT.format(run_date=new["run_date"]),
            "bytes": path.stat().st_size, "sha256": sha256(path),
            "counts": {"studies": new["studies"], "recruiting": new["recruiting"],
                       "by_invitation": new["by_invitation"]},
            "commit": commit}
    if note:
        found["announced_jump"] = note  # ticket 3.61
    return found


def check(file: pathlib.Path, build_exit: int, today: str, bucket: Optional[str] = None,
          previous_file: pathlib.Path = REPO_FILE, commit: str = "",
          latest_out: Optional[pathlib.Path] = None,
          log: Callable[[str], None] = print,
          expected_studies: Optional[int] = None,
          expected_recruiting: Optional[int] = None) -> Tuple[bool, str, List[Tuple[str, bool, str]]]:
    """Run every gate. Returns (all passed, the one summary line, the gates).
    expected_studies and expected_recruiting (ticket 3.61): an announced
    jump, used only when both are given."""
    expected = None
    if expected_studies is not None and expected_recruiting is not None:
        expected = {"studies": int(expected_studies), "recruiting": int(expected_recruiting)}
    note = announced_note(expected) if expected else ""
    file = pathlib.Path(file)
    size = file.stat().st_size if file.is_file() else 0
    opened = trials_module.Trials.open(file) if file.is_file() else None
    if opened is not None:
        opened.close()
    try:
        new = file_counts(file)
    except (sqlite3.Error, zlib.error, ValueError, TypeError) as error:
        line = f"trials check FAILED: the file cannot be read ({error}); nothing uploaded"
        log(line)
        return False, line, [("opens", False, str(error))]
    previous, previous_note = None, ""
    if bucket:
        try:
            previous, previous_note = previous_from_bucket(bucket)
        except RuntimeError as error:
            previous_note = str(error)
        else:
            if previous is None:
                previous = file_counts(previous_file)
                previous_note += f"; compared with {previous_file.name} in the repo"
    else:
        previous = file_counts(previous_file)
        previous_note = f"no bucket given; compared with {previous_file}"
    found = gates(new, previous, build_exit, size, opened is not None, today, previous_note,
                  expected)
    for name, ok, what in found:
        log(f"{'PASS' if ok else 'FAIL'} {name}: {what}")
    passed = all(ok for _, ok, _ in found)
    failed = [name for name, ok, _ in found if not ok]
    line = (f"trials {new['run_date']}: {new['studies']} studies, {new['recruiting']} recruiting, "
            f"{new['by_invitation']} by invitation, {new['not_found']} not found of "
            f"{new['requested']}; {size} bytes; ")
    if note:
        line += note + "; "
    line += "every gate passed" if passed else "FAILED " + ", ".join(failed) + "; nothing uploaded"
    if passed and latest_out is not None:
        latest_out = pathlib.Path(latest_out)
        latest_out.write_text(json.dumps(manifest(file, new, commit, note), indent=2, sort_keys=True)
                              + "\n", encoding="utf-8")
    return passed, line, found


# ------------------------------------------------------------------- upload

def upload(file: pathlib.Path, latest: pathlib.Path, bucket: str,
           gcloud: Callable[[Sequence[str]], None] = None) -> str:
    """The dated file first, then latest.json last, so latest.json never
    names a file that is not there yet. No delete of any kind. The dated file is
    copied only if it does not exist yet; latest.json is meant to move."""
    gcloud = gcloud or run_gcloud
    found = json.loads(pathlib.Path(latest).read_text(encoding="utf-8"))
    if found["sha256"] != sha256(pathlib.Path(file)):
        raise RuntimeError("latest.json does not describe this file")
    dated = f"gs://{bucket}/{found['path']}"
    copy_new(gcloud, [], str(file), dated)  # CL1: a published dated file is never replaced
    # A public object is cached for an hour by default; the manifest must not be.
    gcloud(["storage", "cp", "--cache-control=no-cache", "--content-type=application/json",
            str(latest), f"gs://{bucket}/{LATEST_OBJECT}"])
    return f"uploaded {dated}, then gs://{bucket}/{LATEST_OBJECT}"


# --------------------------------------------------------------------- main

def _summary(path: Optional[str], line: str) -> None:
    print(line, flush=True)
    if path:
        with open(path, "a", encoding="utf-8") as file:
            file.write(line + "\n")


def _announced(parser: argparse.ArgumentParser, studies: str,
               recruiting: str) -> Tuple[Optional[int], Optional[int]]:
    """Ticket 3.61. Both empty: no jump. Both whole numbers above 0: the
    jump. Anything else stops before any gate (exit 2)."""
    studies, recruiting = studies.strip(), recruiting.strip()
    if not studies and not recruiting:
        return None, None
    if not (studies.isdigit() and recruiting.isdigit()) or not int(studies) or not int(recruiting):
        parser.error("--expected-studies and --expected-recruiting: give both, as whole "
                     f"numbers above 0, or neither (got {studies!r} and {recruiting!r})")
    return int(studies), int(recruiting)


def release_guard(build_release: str, pin: pathlib.Path = OT_PIN) -> Optional[str]:
    """Ticket OT2a (MAIN 9). None when the release build_trials reads is the release ot_pin.json pins;
    otherwise the plain message the refresh stops with (nothing is built or published)."""
    try:
        pinned = json.loads(pathlib.Path(pin).read_text(encoding="utf-8"))["release"]
    except (OSError, ValueError, KeyError, TypeError):
        return f"Not published: could not read the release in {pin}."
    if str(pinned) == str(build_release):
        return None
    return (f"Not published: the trials build reads Open Targets {build_release}, but moonlight/ot_pin.json "
            f"pins the copy of Open Targets {pinned}. Publish the {build_release} copy and update ot_pin.json "
            f"first, or build the trials from {pinned}.")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    get = sub.add_parser("download")
    get.add_argument("--out", type=pathlib.Path, required=True)
    get.add_argument("--what", choices=sorted(DOWNLOADS), default="clinical_report")
    get.add_argument("--release", default=None, help="ticket OT2a: the Open Targets release "
                     f"(default: OT_RELEASE in the environment, else {build_trials.DEFAULT_OT_RELEASE})")
    chk = sub.add_parser("check")
    chk.add_argument("--file", type=pathlib.Path, required=True)
    chk.add_argument("--build-exit", type=int, required=True)
    chk.add_argument("--bucket", default="")
    chk.add_argument("--previous-file", type=pathlib.Path, default=REPO_FILE)
    chk.add_argument("--today", default=datetime.date.today().isoformat())
    chk.add_argument("--commit", default="")
    chk.add_argument("--latest-out", type=pathlib.Path)
    chk.add_argument("--summary-out", default="")
    # Ticket 3.61: a one-time announced jump; empty (every scheduled run) means none.
    chk.add_argument("--expected-studies", default="")
    chk.add_argument("--expected-recruiting", default="")
    # Ticket OT2a. A scheduled run: stop when build_trials' release is not ot_pin.json's. A run by
    # hand that names its release (--by-hand with --release) may differ: publishing a file does not
    # change the site; only a pin does.
    guard = sub.add_parser("release-guard", help="stop when build_trials' release is not ot_pin.json's")
    guard.add_argument("--pin", type=pathlib.Path, default=None)
    guard.add_argument("--release", default=None)
    guard.add_argument("--by-hand", action="store_true",
                       help="a run by hand that named --release: a different release is allowed")
    up = sub.add_parser("upload")
    up.add_argument("--file", type=pathlib.Path, required=True)
    up.add_argument("--latest", type=pathlib.Path, required=True)
    up.add_argument("--bucket", required=True)
    up.add_argument("--summary-out", default="")
    args = parser.parse_args(argv)

    if args.command == "release-guard":
        if args.by_hand and not args.release:
            parser.error("--by-hand needs the --release the run by hand named")
        if args.release and not build_trials._RELEASE_NAME.match(args.release):
            parser.error(f"an Open Targets release looks like 26.09, not {args.release!r}")
        release = args.release or build_trials.OT_RELEASE
        pin = args.pin or OT_PIN
        message = release_guard(release, pin)
        if message and args.by_hand and "could not read" not in message:
            print(f"Run by hand with release {release}: allowed, although {pin.name} pins another release "
                  f"({message}). The file may be published; the site changes only when a pin does.")
            return 0
        print(message or f"Open Targets {release}: the trials build and ot_pin.json agree.")
        return 1 if message else 0
    if args.command == "download":
        url = DOWNLOADS[args.what]
        release = args.release or os.environ.get("OT_RELEASE", "").strip()  # ticket OT2a
        if release:
            build_trials.use_release(release)
            url = {"clinical_report": build_trials.OT_SOURCE,
                   "diseases": build_trials.OT_DISEASE_SOURCE}[args.what]
        size = download(args.out, url=url)
        print(f"downloaded {url} ({size} bytes) to {args.out}")
        return 0
    if args.command == "check":
        expected = _announced(parser, args.expected_studies, args.expected_recruiting)
        passed, line, _ = check(args.file, args.build_exit, args.today, args.bucket or None,
                                args.previous_file, args.commit, args.latest_out,
                                expected_studies=expected[0], expected_recruiting=expected[1])
        _summary(args.summary_out, line)
        return 0 if passed else 1
    if not args.bucket:
        print("no bucket name (repository variable TRIALS_BUCKET)", file=sys.stderr)
        return 2
    try:
        line = upload(args.file, args.latest, args.bucket)
    except RuntimeError as error:
        print(f"upload stopped: {error}", file=sys.stderr, flush=True)
        return 1
    _summary(args.summary_out, line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
