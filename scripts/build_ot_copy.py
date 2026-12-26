"""Ticket P2. Moonlight's own copy of one Open Targets release.

Started by hand from .github/workflows/ot-copy.yml. Builds ONE SQLite file
holding only what Moonlight reads from a release, checks it against the live
answers saved by tickets 3.36 / 3.38, and (real run only) publishes it to the
bucket. The site does not change: nothing here touches moonlight/ or web/.

    python scripts/build_ot_copy.py version  --release 26.09 --work DIR
        croissant.json's "version" must equal --release, else stop.
    python scripts/build_ot_copy.py download --release 26.09 --work DIR
        The 9 datasets of STUDY_3_38 section 2, one stream at a time,
        resuming, with retries; every file's size (server) and SHA-1
        (release_data_integrity) checked.
    python scripts/build_ot_copy.py build    --release 26.09 --work DIR --out FILE
    python scripts/build_ot_copy.py check    --release 26.09 --file FILE \
        [--commit SHA] [--manifest-out manifest.json] [--summary-out PATH]
        Every gate. Exit 0 only when every gate passed.
    python scripts/build_ot_copy.py cut-reference-live --release 26.12
        (OT2, by hand) the gates' reference for a new-API release, from its
        live answers, into fixtures/ot_copy_p2/<release>/.
    python scripts/build_ot_copy.py upload   --release 26.09 --file FILE \
        --manifest manifest.json --bucket NAME
        ot/<release>/moonlight_ot.sqlite, then ot/<release>/manifest.json
        last, no-cache. Nothing is ever deleted.

Starting point: scripts/study_3_38/ on branch ccr-aa2c19e9-c44uy1
(download.py, build_release_db.py, otf_check.py, local_ot.py). Changes from
the study, each one on purpose:
  - the top-25 proteins and their scores come from view/association_otf,
    not from output/association_*_indirect (those do not match live);
  - a report's place inside clinicalReportIds is kept (column pos), so the
    first link is the one live gives first;
  - warning and mechanism rows keep the file's order (column seq).

The outside world is reached through four small functions only, so tests
replace them: http_get, http_head_size, curl_resume, run_gcloud.

Needs duckdb at build time only (the workflow installs it). Every other
part, the gates included, runs on the standard library and requests.
"""

import argparse
import datetime
import gzip
import hashlib
import json
import math
import pathlib
import sqlite3
import subprocess
import sys
import time
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
REFERENCE_DIR = ROOT / "fixtures" / "ot_copy_p2"
BASE = "https://ftp.ebi.ac.uk/pub/databases/opentargets/platform/{release}"
USER_AGENT = "moonlight-ot-copy (research tool)"

# STUDY_3_38 section 2, "Needed for pages" (9 datasets, 1.31 GB for 26.09).
DATASETS = (
    "output/disease",
    "output/target",
    "output/clinical_indication",
    "output/clinical_report",
    "output/clinical_target",
    "output/drug_molecule",
    "output/drug_mechanism_of_action",
    "output/drug_warning",
    "view/association_otf",
)

DB_OBJECT = "ot/{release}/moonlight_ot.sqlite"
MANIFEST_OBJECT = "ot/{release}/manifest.json"

TOP = 25
MAX_BYTES = 500 * 1000 * 1000      # gate: the file is under 500 MB
SAME_ORDER_AT_LEAST = 10           # of the 11 diseases
SCORES_CLOSE_AT_LEAST = 270        # of 275
SCORE_TOLERANCE = 1e-4
TIMEOUT_SECONDS = 120
TRIES = 8

# Overall score weights, from Open Targets' own documentation:
# https://platform-docs.opentargets.org/associations ("Data source weights"):
# Europe PMC, Expression Atlas and IMPC 0.2; Cancer Biomarkers 0.5; every other
# data source 1. The overall score is the harmonic sum of the weighted data
# source scores, divided by pi^2/6 (same page). STUDY_3_38 section 3 fitted
# the same weights to the live answers before this page was cited.
WEIGHTS = {"europepmc": 0.2, "expression_atlas": 0.2, "impc": 0.2, "cancer_biomarkers": 0.5}
MAX_HARMONIC = math.pi ** 2 / 6


# ------------------------------------------------- the four outside calls

def http_get(url: str) -> Tuple[int, bytes]:
    """One GET of a small file. (status, body); status 0 when no answer came."""
    try:
        answer = requests.get(url, timeout=TIMEOUT_SECONDS, headers={"User-Agent": USER_AGENT})
    except requests.RequestException as error:
        return 0, str(error).encode()
    return answer.status_code, answer.content


def http_head_size(url: str) -> Optional[int]:
    """The server's Content-Length for url; None when it gave none."""
    answer = requests.head(url, timeout=TIMEOUT_SECONDS, allow_redirects=True,
                           headers={"User-Agent": USER_AGENT})
    answer.raise_for_status()
    length = answer.headers.get("Content-Length")
    return int(length) if length is not None else None


def curl_resume(url: str, part: pathlib.Path) -> None:
    """Fetch url into part, resuming what is already there (-C -), with retries.
    One stream at a time: STUDY_3_38 found the proxy resets parallel ones.
    A connection that stalls (no connect in 60 s, under 1 kB/s for 120 s)
    is cut off, so it is retried and resumed instead of waiting forever."""
    subprocess.run(["curl", "-sS", "-f", "-L", "-A", USER_AGENT, "--retry", "30",
                    "--retry-delay", "15", "--retry-all-errors",
                    "--connect-timeout", "60", "--speed-limit", "1000", "--speed-time", "120",
                    "-C", "-", "-o", str(part), url], check=True)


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


def _get_retrying(url: str, get: Callable[[str], Tuple[int, bytes]],
                  sleep: Callable[[float], None], tries: int = TRIES) -> bytes:
    """A small file. Retries no answer or a 5xx; stops at once on 4xx."""
    last = ""
    for attempt in range(tries):
        status, body = get(url)
        if status == 200:
            return body
        last = f"{status}: {body[:200]!r}"
        if 400 <= status < 500:
            raise RuntimeError(f"{url} answered {last}")
        sleep(min(60, 5 * (attempt + 1)))
    raise RuntimeError(f"{url} failed {tries} times; last {last}")


def _head_retrying(url: str, head: Callable[[str], Optional[int]],
                   sleep: Callable[[float], None], tries: int = 3 * TRIES) -> Optional[int]:
    """The server's size for url. A dropped connection is retried."""
    for attempt in range(tries):
        try:
            return head(url)
        except (requests.ConnectionError, requests.Timeout):
            if attempt == tries - 1:
                raise
            sleep(min(60, 5 * (attempt + 1)))
    return None


def _fetch_retrying(url: str, part: pathlib.Path, fetch: Callable[[str, pathlib.Path], None],
                    sleep: Callable[[float], None], tries: int = 6) -> None:
    """curl_resume, started again when curl itself gives up (its own retries
    used up while the connection was down). Each start resumes the part file."""
    for attempt in range(tries):
        try:
            return fetch(url, part)
        except subprocess.CalledProcessError:
            if attempt == tries - 1:
                raise
            sleep(120)


# ------------------------------------------------------------- version

def release_version(release: str, work: pathlib.Path, get=None, sleep=time.sleep) -> str:
    """croissant.json's version. Raises when it is not the release asked for."""
    get = get or http_get
    body = _get_retrying(f"{BASE.format(release=release)}/croissant.json", get, sleep)
    work.mkdir(parents=True, exist_ok=True)
    (work / "croissant.json").write_bytes(body)
    version = str(json.loads(body.decode("utf-8")).get("version"))
    if version != release:
        raise RuntimeError(f"croissant.json says version {version!r}, not {release!r}: stop")
    return version


# ------------------------------------------------------------ download

def sha1_of(path: pathlib.Path) -> str:
    digest = hashlib.sha1()
    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_of(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_integrity(text: str) -> Dict[str, str]:
    """release_data_integrity: lines '<sha1>  ./<path>' -> {path: sha1}."""
    found = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        digest, path = line.split(None, 1)
        found[path.strip().removeprefix("./")] = digest.lower()
    return found


def integrity(release: str, work: pathlib.Path, get=None, sleep=time.sleep) -> Dict[str, str]:
    """The release's checksum list, itself checked against its own .sha1 file."""
    get = get or http_get
    base = BASE.format(release=release)
    body = _get_retrying(f"{base}/release_data_integrity", get, sleep)
    own = _get_retrying(f"{base}/release_data_integrity.sha1", get, sleep).decode().split()[0]
    if hashlib.sha1(body).hexdigest() != own.lower():
        raise RuntimeError("release_data_integrity does not match release_data_integrity.sha1: stop")
    work.mkdir(parents=True, exist_ok=True)
    (work / "release_data_integrity").write_bytes(body)
    return parse_integrity(body.decode("utf-8"))


def files_of(dataset: str, sums: Dict[str, str]) -> List[str]:
    """The data files of one dataset named in the checksum list (not _SUCCESS)."""
    prefix = dataset.rstrip("/") + "/"
    return sorted(p for p in sums if p.startswith(prefix) and "/" not in p[len(prefix):]
                  and not p.endswith("_SUCCESS"))


def download(release: str, work: pathlib.Path, get=None, head=None, fetch=None,
             sleep=time.sleep, log: Callable[[str], None] = print) -> dict:
    """Every file of the 9 datasets into work/<dataset>/. A file already there
    with the right size and checksum is kept. Raises (stop and ask) when a
    dataset is missing from the checksum list, a size differs from the
    server's, or a checksum fails. Returns {dataset: {files, bytes, seconds}}."""
    head = head or http_head_size
    fetch = fetch or curl_resume
    sums = integrity(release, work, get, sleep)
    base = BASE.format(release=release)
    record = {}
    for dataset in DATASETS:
        started = time.time()
        names = files_of(dataset, sums)
        if not names:
            raise RuntimeError(f"dataset {dataset} is not in release_data_integrity: stop and ask")
        total = 0
        for name in names:
            target = work / name
            target.parent.mkdir(parents=True, exist_ok=True)
            want = _head_retrying(f"{base}/{name}", head, sleep)
            if want is None:
                raise RuntimeError(f"{name}: the server gave no size")
            if not (target.exists() and target.stat().st_size == want and sha1_of(target) == sums[name]):
                part = target.with_name(target.name + ".part")  # never the real name until checked
                _fetch_retrying(f"{base}/{name}", part, fetch, sleep)
                size = part.stat().st_size if part.exists() else -1
                if size != want:
                    raise RuntimeError(f"{name}: {size} bytes on disk, the server says {want}: stop")
                if sha1_of(part) != sums[name]:
                    part.unlink()
                    raise RuntimeError(f"{name}: checksum does not match release_data_integrity: stop and ask")
                part.rename(target)
            total += want
        record[dataset] = {"files": len(names), "bytes": total,
                           "seconds": round(time.time() - started, 1)}
        log(f"{dataset}: {len(names)} files, {total} bytes, size and checksum checked "
            f"({record[dataset]['seconds']} s)")
    return record


# --------------------------------------------------- saved live answers

def live_disease_drug_rows(answer: dict) -> list:
    """The rows of one saved live DiseaseDrugs answer, exactly as live sent them."""
    disease = (answer.get("data") or {}).get("disease") or {}
    return list((disease.get("drugAndClinicalCandidates") or {}).get("rows") or [])


def cut_reference(source: pathlib.Path, out_dir: pathlib.Path) -> Tuple[pathlib.Path, pathlib.Path]:
    """Cut the gates' reference from the live answers saved by ticket 3.36
    (fixtures/staging_3_36 on branch ccr-7ead4a40-t4kd5c, as used by
    STUDY_3_38): the top 25 of each disease with scores and evidence kinds,
    and each disease's own medicine list (first ask; the second ask was the
    same for 11 of 11). Run once by hand; the result is committed."""
    diseases = json.loads((source / "diseases.json").read_text())
    top, drugs = {}, {}
    for d in diseases:
        answer = json.loads((source / "live" / "targets" / f"{d['id']}.json").read_text())["answer"]
        rows = answer["data"]["disease"]["associatedTargets"]["rows"]
        top[d["id"]] = {"name": d["name"], "rows": [
            [r["target"]["id"], r["score"], {k["id"]: k["score"] for k in r["datatypeScores"]}]
            for r in rows]}
        asked = json.loads((source / "live" / "disease_drugs" / f"{d['id']}.ask1.json").read_text())
        drugs[d["id"]] = live_disease_drug_rows(asked["answer"])
    out_dir.mkdir(parents=True, exist_ok=True)
    top_path, drugs_path = out_dir / "live_top25.json", out_dir / "live_disease_drugs.json.gz"
    top_path.write_text(json.dumps(top, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    with gzip.GzipFile(drugs_path, "wb", mtime=0) as file:
        file.write(json.dumps(drugs, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    return top_path, drugs_path


# Ticket OT2. A release on the new API (26.12 on) has its own reference, cut
# from the live answers of that release (cut-reference-live), in
# fixtures/ot_copy_p2/<release>/. 26.09's stays in fixtures/ot_copy_p2/.
LIVE_API = "https://api.2612.platform.opentargets.org/graphql"
REFERENCE_TOP_TEXT = """
query AssociatedTargets($diseaseId: String!, $size: Int!) {
  disease(efoId: $diseaseId) {
    id
    name
    associatedTargets(page: {index: 0, size: $size}) {
      rows { score target { id } datatypeScores { id score } }
    }
  }
}
"""
REFERENCE_DRUGS_TEXT = """
query DiseaseDrugs($diseaseId: String!, $page: Page!) {
  disease(efoId: $diseaseId) {
    id
    drugAndClinicalCandidates(page: $page) {
      count
      rows {
        maxClinicalStage
        drug {
          id
          name
          maximumClinicalStage
          drugWarnings(page: {index: 0, size: 100}) { count rows { warningType } }
          parentMolecule { id name drugWarnings(page: {index: 0, size: 100}) { count rows { warningType } } }
          childMolecules { id name drugWarnings(page: {index: 0, size: 100}) { count rows { warningType } } }
        }
        clinicalReports { url clinicalStage source }
      }
    }
  }
}
"""
# The order of a disease's medicine rows on the new API is the sort asked for,
# not the copy's (ascending clinical_indication id, which the new API does not
# show). So a new-API reference is kept by drug id, and the gate compares both
# sides by drug id; every row's own fields and report order are still exact.
BY_DRUG_ID = "by drug id"


def reference_dir(release: str) -> pathlib.Path:
    """fixtures/ot_copy_p2/<release>/ when it is there, else 26.09's."""
    own = REFERENCE_DIR / release
    return own if (own / "live_top25.json").exists() else REFERENCE_DIR


def http_post(url: str, body: dict) -> dict:
    """One POST to the live API (cut-reference-live only, by hand)."""
    answer = requests.post(url, json=body, timeout=TIMEOUT_SECONDS, headers={"User-Agent": USER_AGENT})
    answer.raise_for_status()
    return answer.json()


def _warning_list(page) -> list:
    if not isinstance(page, dict) or page.get("count", 0) != len(page.get("rows") or []):
        raise RuntimeError(f"a drug's warnings did not fit one page: {page!r}")
    return [{"warningType": w["warningType"]} for w in page["rows"]]


def _old_shape(row: dict) -> dict:
    """A new-API medicine row in the shape disease_drug_rows gives (warnings as lists)."""
    drug = row["drug"]
    parent = drug.get("parentMolecule")
    return {"maxClinicalStage": row["maxClinicalStage"],
            "drug": {"id": drug["id"], "name": drug["name"],
                     "maximumClinicalStage": drug["maximumClinicalStage"],
                     "drugWarnings": _warning_list(drug["drugWarnings"]),
                     "parentMolecule": ({"id": parent["id"], "name": parent["name"],
                                         "drugWarnings": _warning_list(parent["drugWarnings"])}
                                        if parent else None),
                     "childMolecules": [{"id": c["id"], "name": c["name"],
                                         "drugWarnings": _warning_list(c["drugWarnings"])}
                                        for c in drug.get("childMolecules") or []]},
            "clinicalReports": row["clinicalReports"]}


def by_drug_id(rows: list) -> list:
    return sorted(rows, key=lambda row: row["drug"]["id"])


def cut_reference_live(release: str, out_dir: pathlib.Path, diseases: Dict[str, str],
                       post: Callable[[str, dict], dict] = None, url: str = LIVE_API) -> pathlib.Path:
    """Ticket OT2 (OT1's C1). The gates' reference for a new-API release, from
    the live answers of that release, for the same 11 diseases: each one's top
    25 with scores and evidence kinds, and its own medicine list (every page,
    100 rows a page), kept by drug id. Run once by hand; the result is committed."""
    post = post or http_post
    version = post(url, {"query": "query { meta { dataVersion { year month } } }", "variables": {}})
    found = version["data"]["meta"]["dataVersion"]
    if f"{found['year']}.{found['month']}" != release:
        raise RuntimeError(f"{url} serves {found['year']}.{found['month']}, not {release}: stop")
    top, drugs = {}, {}
    for disease_id in sorted(diseases):
        answer = post(url, {"query": REFERENCE_TOP_TEXT, "variables": {"diseaseId": disease_id, "size": TOP}})
        disease = answer["data"]["disease"]
        top[disease_id] = {"name": disease["name"], "rows": [
            [r["target"]["id"], r["score"], {k["id"]: k["score"] for k in r["datatypeScores"]}]
            for r in disease["associatedTargets"]["rows"]]}
        rows, index, count = [], 0, None
        while count is None or len(rows) < count:
            page = post(url, {"query": REFERENCE_DRUGS_TEXT, "variables": {
                "diseaseId": disease_id, "page": {"index": index, "size": 100}}})
            if page.get("errors"):
                raise RuntimeError(f"{disease_id}: {page['errors']}")
            block = page["data"]["disease"]["drugAndClinicalCandidates"]
            count = block["count"] if count is None else count
            if block["count"] != count or (not block["rows"] and len(rows) < count):
                raise RuntimeError(f"{disease_id}: page {index} did not continue the list")
            rows += [_old_shape(r) for r in block["rows"]]
            index += 1
        if len({r["drug"]["id"] for r in rows}) != len(rows):
            raise RuntimeError(f"{disease_id}: a medicine twice in the live list")
        drugs[disease_id] = by_drug_id(rows)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "live_top25.json").write_text(json.dumps(top, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    with gzip.GzipFile(out_dir / "live_disease_drugs.json.gz", "wb", mtime=0) as file:
        file.write(json.dumps(drugs, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    (out_dir / "reference.json").write_text(json.dumps(
        {"release": release, "url": url, "medicine_order": BY_DRUG_ID,
         "cut": datetime.date.today().isoformat()}, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return out_dir


def medicine_order(ref_dir: pathlib.Path) -> str:
    """BY_DRUG_ID for a new-API reference, "" for 26.09's (rows in live order)."""
    meta = ref_dir / "reference.json"
    return json.loads(meta.read_text(encoding="utf-8")).get("medicine_order", "") if meta.exists() else ""


def same_order_with_ties(live: List[Tuple[str, float]], local_ids: List[str]) -> bool:
    """Ticket OT2 (OT1's C2). The same order as live, where proteins with the
    same live score (exactly equal) count as one place: the copy breaks a tie by
    protein id, the new API another way. Different sets are never the same order."""
    place, last, n = {}, None, -1
    for target, score in live:
        if score != last:
            n, last = n + 1, score
        place[target] = n
    if sorted(place) != sorted(local_ids):
        return False
    seen = [place[t] for t in local_ids]
    return seen == sorted(seen)


def load_reference(ref_dir: pathlib.Path = REFERENCE_DIR) -> Tuple[dict, dict]:
    top = json.loads((ref_dir / "live_top25.json").read_text(encoding="utf-8"))
    with gzip.open(ref_dir / "live_disease_drugs.json.gz", "rb") as file:
        drugs = json.loads(file.read().decode("utf-8"))
    return top, drugs


# -------------------------------------------------------------- scores
#
# The SQL below is written so the same text runs in DuckDB (the build) and
# in Python's own sqlite3 (the tests, on small fixtures). It reads a table
# or view named evidence(root, targetId, datasourceId, datatypeId, rowScore):
# for each disease ("root"), its own evidence rows plus those of every disease
# in its descendants list (the "indirect" association, the API's default).
#
#   data source score = sum(rowScore_i / i^2), rows sorted high to low, / (pi^2/6)
#   overall score     = the same sum over the data source scores, each times
#                       its weight (WEIGHTS), / (pi^2/6)
#   evidence kind     = the rule moonlight/fetch.py already uses
#                       (kind_scores_from_sources, ticket 3.37): a harmonic sum
#                       of the kind's UNweighted data source scores, divided
#                       by the same sum for as many ones as the kind has
#                       sources. No weights at kind level.

def _score_sql(top: int) -> List[str]:
    h = repr(MAX_HARMONIC)
    return [
        "drop table if exists ds",
        f"""create temp table ds as
            select root, targetId, datasourceId, datatypeId,
                   sum(rowScore * 1.0 / (rn * rn)) / {h} as score
            from (select root, targetId, datasourceId, datatypeId, rowScore,
                         row_number() over (partition by root, targetId, datasourceId
                                            order by rowScore desc) as rn
                  from evidence) as e
            group by root, targetId, datasourceId, datatypeId""",
        "drop table if exists overall",
        f"""create temp table overall as
            select root, targetId, sum(w / (rn * rn)) / {h} as score
            from (select ds.root as root, ds.targetId as targetId,
                         ds.score * coalesce(wt.weight, 1.0) as w,
                         row_number() over (partition by ds.root, ds.targetId
                                            order by ds.score * coalesce(wt.weight, 1.0) desc) as rn
                  from ds left join weight wt on wt.datasourceId = ds.datasourceId) as x
            group by root, targetId""",
        "drop table if exists ranked",
        f"""create temp table ranked as
            select root, targetId, score, rnk from (
              select root, targetId, score,
                     row_number() over (partition by root order by score desc, targetId) as rnk
              from overall) as o
            where rnk <= {int(top)}""",
        "drop table if exists counted",
        "create temp table counted as select root, count(*) as n from overall group by root",
        "drop table if exists kinds",
        """create temp table kinds as
            select k.root as root, k.targetId as targetId, k.datatypeId as datatypeId,
                   sum(k.score / (k.rn * k.rn)) / max(h.value) as score
            from (select ds.root, ds.targetId, ds.datatypeId, ds.score,
                         row_number() over (partition by ds.root, ds.targetId, ds.datatypeId
                                            order by ds.score desc) as rn,
                         count(*) over (partition by ds.root, ds.targetId, ds.datatypeId) as n
                  from ds join ranked r on r.root = ds.root and r.targetId = ds.targetId) as k
            join h2 h on h.n = k.n
            group by k.root, k.targetId, k.datatypeId""",
    ]


def prepare_score_tables(con, max_sources: int = 200) -> None:
    """The two small helper tables the score SQL joins: weight and h2
    (h2.value = 1 + 1/4 + ... + 1/n^2)."""
    con.execute("drop table if exists weight")
    con.execute("create table weight (datasourceId varchar, weight double)")
    con.executemany("insert into weight values (?, ?)", sorted(WEIGHTS.items()))
    con.execute("drop table if exists h2")
    con.execute("create table h2 (n integer, value double)")
    total, rows = 0.0, []
    for n in range(1, max_sources + 1):
        total += 1.0 / (n * n)
        rows.append((n, total))
    con.executemany("insert into h2 values (?, ?)", rows)


def score_batch(con, top: int = TOP) -> Tuple[list, list, list]:
    """Run the score SQL over the evidence view. Returns
    (top rows (root, rank, target, score), kind rows (root, target, kind, score),
     counts (root, number of associated proteins))."""
    for sql in _score_sql(top):
        con.execute(sql)
    ranked = con.execute("select root, rnk, targetId, score from ranked order by root, rnk").fetchall()
    kinds = con.execute("select root, targetId, datatypeId, score from kinds "
                        "order by root, targetId, datatypeId").fetchall()
    counts = con.execute("select root, n from counted order by root").fetchall()
    return ranked, kinds, counts


# ------------------------------------------------------- the database

SCHEMA = """
create table meta(key text primary key, value text);
create table disease(id text primary key, name text, description text, exact text, related text,
                     narrow text, broad text, parents text, children text, therapeutic_areas text);
create table association_count(disease_id text primary key, n integer);
create table top_target(disease_id text, rank integer, target_id text, score real,
                        primary key(disease_id, rank));
create table top_target_kind(disease_id text, target_id text, kind text, score real);
create table target(id text primary key, symbol text, name text, function_texts text);
create table drug(id text primary key, name text, max_stage text, parent_id text, children text);
create table drug_warning(seq integer primary key, drug_id text, warning_type text);
create table moa(seq integer primary key, drug_id text, action_type text, targets text, target_name text);
create table report(seq integer primary key, url text, stage text, source text);
create table indication(seq integer primary key, drug_id text, disease_id text, stage text);
create table indication_report(indication_seq integer, pos integer, report_seq integer);
create table target_drug(seq integer primary key, drug_id text, target_id text);
create table target_drug_report(target_drug_seq integer, pos integer, report_seq integer);
"""

INDEXES = """
create index top_target_kind_by_pair on top_target_kind(disease_id, target_id);
create index drug_warning_by_drug on drug_warning(drug_id);
create index moa_by_drug on moa(drug_id);
create index indication_by_disease on indication(disease_id);
create index indication_by_drug on indication(drug_id);
create index indication_report_by_row on indication_report(indication_seq, pos);
create index target_drug_by_target on target_drug(target_id);
create index target_drug_report_by_row on target_drug_report(target_drug_seq, pos);
"""


def _j(value) -> str:
    return json.dumps(list(value) if value is not None else [], ensure_ascii=False,
                      separators=(",", ":"))


class Sources:
    """What the build reads from the release, as plain rows. The real one
    (DuckSources) reads the Parquet files; tests give small lists.

    diseases():     (id, name, description, synonyms dict, parents, children,
                     therapeuticAreas, descendants)
    targets():      (id, approvedSymbol, approvedName, functionDescriptions)
    drugs():        (id, name, maximumClinicalStage, parentId, childChemblIds)
    warnings():     (chemblIds, warningType), in file order
    mechanisms():   (chemblIds, actionType, targets, targetName), in file order
                    (ticket NP1; a row of the older three-column shape has no name)
    indications():  (id, drugId, diseaseId, maxClinicalStage, clinicalReportIds)
    clinical_targets(): (id, drugId, targetId, clinicalReportIds)
    reports():      (id, url, clinicalStage, source)
    """

    def __init__(self, **tables):
        self.tables = tables

    def __getattr__(self, name):
        if name in ("tables",):
            raise AttributeError(name)
        rows = self.tables.get(name)
        if rows is None:
            raise AttributeError(name)
        return lambda: list(rows)


def fill_database(path: pathlib.Path, release: str, sources, top_rows: Iterable, kind_rows: Iterable,
                  count_rows: Iterable, extra_meta: Optional[dict] = None,
                  log: Callable[[str], None] = print) -> dict:
    """Write the SQLite file. Rows of clinical_indication and clinical_target
    are numbered in ascending order of their own id (the order live lists them
    in, STUDY_3_38 section 7 step 2); a report keeps its place inside the row's
    clinicalReportIds. Returns the row counts."""
    path = pathlib.Path(path)
    if path.exists():
        path.unlink()
    top_rows, kind_rows, count_rows = list(top_rows), list(kind_rows), list(count_rows)
    top_targets = {t for _, _, t, _ in top_rows}

    lite = sqlite3.connect(path)
    lite.executescript(SCHEMA)
    meta = {"release": release, "built": datetime.datetime.now(datetime.timezone.utc)
            .strftime("%Y-%m-%dT%H:%M:%SZ"), "weights": json.dumps(WEIGHTS, sort_keys=True),
            "top": str(TOP), "scores_from": "view/association_otf"}
    meta.update(extra_meta or {})
    lite.executemany("insert into meta values (?, ?)", sorted(meta.items()))

    disease_rows = []
    for i, name, description, synonyms, parents, children, areas, _descendants in sources.diseases():
        s = synonyms or {}
        disease_rows.append((i, name, description, _j(s.get("hasExactSynonym")), _j(s.get("hasRelatedSynonym")),
                             _j(s.get("hasNarrowSynonym")), _j(s.get("hasBroadSynonym")),
                             _j(parents), _j(children), _j(areas)))
    lite.executemany("insert into disease values (?,?,?,?,?,?,?,?,?,?)", disease_rows)
    lite.executemany("insert into association_count values (?, ?)", count_rows)
    lite.executemany("insert into top_target values (?, ?, ?, ?)", top_rows)
    lite.executemany("insert into top_target_kind values (?, ?, ?, ?)", kind_rows)
    lite.executemany("insert into target values (?, ?, ?, ?)", [
        (i, symbol, name, _j(texts)) for i, symbol, name, texts in sources.targets() if i in top_targets])

    # Medicine rows, in ascending id order.
    indications = sorted(sources.indications(), key=lambda r: r[0])
    clinical_targets = sorted((r for r in sources.clinical_targets() if r[2] in top_targets),
                              key=lambda r: r[0])
    all_drugs = {r[0]: r for r in sources.drugs()}
    needed = {r[1] for r in indications} | {r[1] for r in clinical_targets}
    keep = set()
    for drug_id in needed:
        row = all_drugs.get(drug_id)
        if row is None:
            continue
        keep.add(drug_id)
        if row[3] and row[3] in all_drugs:
            keep.add(row[3])
        keep.update(c for c in row[4] or () if c in all_drugs)
    lite.executemany("insert into drug values (?, ?, ?, ?, ?)", [
        (i, all_drugs[i][1], all_drugs[i][2], all_drugs[i][3], _j(all_drugs[i][4])) for i in sorted(keep)])

    seq, rows = 0, []
    for chembl_ids, warning_type in sources.warnings():
        for drug_id in chembl_ids or ():
            if drug_id in keep:
                seq += 1
                rows.append((seq, drug_id, warning_type))
    lite.executemany("insert into drug_warning values (?, ?, ?)", rows)
    seq, rows = 0, []
    for mechanism in sources.mechanisms():
        chembl_ids, action, targets = mechanism[:3]
        name = mechanism[3] if len(mechanism) > 3 else None
        for drug_id in chembl_ids or ():
            if drug_id in keep:
                seq += 1
                rows.append((seq, drug_id, action, _j(targets), name))
    lite.executemany("insert into moa values (?, ?, ?, ?, ?)", rows)

    wanted_reports = set()
    for row in indications:
        wanted_reports.update(row[4] or ())
    for row in clinical_targets:
        wanted_reports.update(row[3] or ())
    reports = sorted((r for r in sources.reports() if r[0] in wanted_reports), key=lambda r: r[0])
    report_seq = {r[0]: n for n, r in enumerate(reports, 1)}
    lite.executemany("insert into report values (?, ?, ?, ?)",
                     [(report_seq[r[0]], r[1], r[2], r[3]) for r in reports])

    lite.executemany("insert into indication values (?, ?, ?, ?)",
                     [(n, r[1], r[2], r[3]) for n, r in enumerate(indications, 1)])
    lite.executemany("insert into indication_report values (?, ?, ?)", [
        (n, pos, report_seq[rid]) for n, r in enumerate(indications, 1)
        for pos, rid in enumerate(r[4] or ()) if rid in report_seq])
    lite.executemany("insert into target_drug values (?, ?, ?)",
                     [(n, r[1], r[2]) for n, r in enumerate(clinical_targets, 1)])
    lite.executemany("insert into target_drug_report values (?, ?, ?)", [
        (n, pos, report_seq[rid]) for n, r in enumerate(clinical_targets, 1)
        for pos, rid in enumerate(r[3] or ()) if rid in report_seq])
    lite.executescript(INDEXES)
    lite.commit()
    counts = {t: lite.execute(f"select count(*) from {t}").fetchone()[0] for (t,) in lite.execute(
        "select name from sqlite_master where type = 'table' order by name").fetchall()}
    lite.execute("vacuum")
    lite.close()
    log(f"SQLite filled: {json.dumps(counts, sort_keys=True)}")
    return counts


# ------------------------------------------------- reading the database

def open_read_only(path: pathlib.Path) -> sqlite3.Connection:
    return sqlite3.connect(f"{pathlib.Path(path).resolve().as_uri()}?mode=ro", uri=True)


def _warnings(con, drug_id: str) -> list:
    return [{"warningType": w} for (w,) in con.execute(
        "select warning_type from drug_warning where drug_id = ? order by seq", (drug_id,))]


def _drug_core(con, drug_id: str) -> Optional[dict]:
    """A medicine as the DiseaseDrugs question asks for it (fetch.py)."""
    row = con.execute("select id, name, max_stage, parent_id, children from drug where id = ?",
                      (drug_id,)).fetchone()
    if row is None:
        return None
    parent = con.execute("select id, name from drug where id = ?", (row[3],)).fetchone() if row[3] else None
    children = []
    for child in json.loads(row[4]):
        found = con.execute("select id, name from drug where id = ?", (child,)).fetchone()
        if found:
            children.append({"id": found[0], "name": found[1], "drugWarnings": _warnings(con, found[0])})
    return {"id": row[0], "name": row[1], "maximumClinicalStage": row[2],
            "drugWarnings": _warnings(con, row[0]),
            "parentMolecule": ({"id": parent[0], "name": parent[1], "drugWarnings": _warnings(con, parent[0])}
                               if parent else None),
            "childMolecules": children}


def disease_drug_rows(con, disease_id: str) -> list:
    """A disease's own medicine list from the file, in the shape live sends
    (rows of drugAndClinicalCandidates in the DiseaseDrugs answer)."""
    rows = []
    for seq, drug_id, stage in con.execute(
            "select seq, drug_id, stage from indication where disease_id = ? order by seq", (disease_id,)
    ).fetchall():
        drug = _drug_core(con, drug_id)
        if drug is None:
            continue
        reports = [{"url": u, "clinicalStage": s, "source": src} for u, s, src in con.execute(
            "select r.url, r.stage, r.source from indication_report ir join report r on r.seq = ir.report_seq "
            "where ir.indication_seq = ? order by ir.pos", (seq,))]
        rows.append({"maxClinicalStage": stage, "drug": drug, "clinicalReports": reports})
    return rows


def top_rows(con, disease_id: str) -> List[Tuple[str, float]]:
    return con.execute("select target_id, score from top_target where disease_id = ? order by rank",
                       (disease_id,)).fetchall()


# --------------------------------------------------------------- gates

def gates(path: pathlib.Path, release: str, reference: Tuple[dict, dict] = None, order: str = ""
          ) -> Tuple[List[Tuple[str, bool, str]], dict]:
    """Every gate as (name, passed, what it read), and the numbers behind them.

    opens      the file opens read-only, passes SQLite's integrity check, and
               its meta row names the release asked for
    top25_set  the 11 diseases give the same top-25 set as live: 11 of 11
    top25_order  ... and the same order for at least 10 of 11 (OT2a: against
               a new-API reference, such as 26.12's, proteins with the same live
               score count as one place; 26.09's comparison stays exact)
    scores     at least 270 of 275 scores within 0.0001 of live
    medicines  each disease's medicine list identical to live: 11 of 11
    size       the file is under 500 MB
    """
    path = pathlib.Path(path)
    ref_dir = reference_dir(release)
    top_ref, drugs_ref = reference or load_reference(ref_dir)
    # OT2a: a new-API reference (26.12 on) is kept by drug id, and its ties count as one
    # place. 26.09's reference keeps live order and the exact comparison.
    keyed = (order or ("" if reference else medicine_order(ref_dir))) == BY_DRUG_ID
    size = path.stat().st_size if path.is_file() else 0
    found: List[Tuple[str, bool, str]] = []
    numbers: dict = {"bytes": size, "diseases": {}}
    try:
        con = open_read_only(path)
        ok = con.execute("pragma integrity_check").fetchone()[0] == "ok"
        stored = dict(con.execute("select key, value from meta").fetchall()).get("release")
    except sqlite3.Error as error:
        found.append(("opens", False, f"cannot open: {error}"))
        found.append(("size", 0 < size < MAX_BYTES, f"{size} bytes; limit {MAX_BYTES}"))
        return found, numbers
    found.append(("opens", ok and stored == release,
                  f"integrity_check {'ok' if ok else 'FAILED'}; release in file {stored!r}, asked {release!r}"))
    same_set = same_order = close = compared = medicines_same = 0
    total_scores = sum(len(v["rows"]) for v in top_ref.values())
    worst = 0.0
    for disease_id in sorted(top_ref):
        live = [(t, s) for t, s, _ in top_ref[disease_id]["rows"]]
        local = top_rows(con, disease_id)
        live_ids, local_ids = [t for t, _ in live], [t for t, _ in local]
        local_score = dict(local)
        diffs = [abs(s - local_score[t]) for t, s in live if t in local_score]
        disease_close = sum(1 for d in diffs if d < SCORE_TOLERANCE)
        meds_live = drugs_ref.get(disease_id, [])
        meds_local = disease_drug_rows(con, disease_id)
        if keyed:  # OT2: a new-API reference is kept by drug id
            meds_local = by_drug_id(meds_local)
        first_diff = next((n for n, (a, b) in enumerate(zip(meds_live, meds_local)) if a != b), None)
        if first_diff is None and len(meds_live) != len(meds_local):
            first_diff = min(len(meds_live), len(meds_local))
        entry = {"name": top_ref[disease_id]["name"],
                 "top25_same_set": sorted(live_ids) == sorted(local_ids),
                 "top25_same_order": (same_order_with_ties(live, local_ids) if keyed
                                      else live_ids == local_ids),
                 "top25_exactly_same_order": live_ids == local_ids,
                 "scores_within_1e-4": disease_close, "scores_compared": len(live),
                 "max_score_difference": max(diffs) if diffs else None,
                 "medicine_rows_live": len(meds_live), "medicine_rows_file": len(meds_local),
                 "medicines_identical": meds_live == meds_local,
                 "first_medicine_row_different": first_diff}
        numbers["diseases"][disease_id] = entry
        same_set += entry["top25_same_set"]
        same_order += entry["top25_same_order"]
        close += disease_close
        compared += len(live)
        medicines_same += entry["medicines_identical"]
        worst = max([worst] + diffs)
    con.close()
    n = len(top_ref)
    numbers.update({"top25_same_set": same_set, "top25_same_order": same_order,
                    "scores_within_1e-4": close, "scores": total_scores,
                    "max_score_difference": worst, "medicines_identical": medicines_same, "of": n})
    found.append(("top25_set", same_set == n, f"{same_set} of {n} diseases: same top-25 set as live"))
    found.append(("top25_order", same_order >= SAME_ORDER_AT_LEAST,
                  f"{same_order} of {n} in the same order (at least {SAME_ORDER_AT_LEAST})"))
    found.append(("scores", close >= SCORES_CLOSE_AT_LEAST,
                  f"{close} of {total_scores} scores within {SCORE_TOLERANCE} "
                  f"(at least {SCORES_CLOSE_AT_LEAST}); largest difference {worst:.6f}"))
    found.append(("medicines", medicines_same == n,
                  f"{medicines_same} of {n} medicine lists identical to live"))
    found.append(("size", 0 < size < MAX_BYTES, f"{size} bytes; limit {MAX_BYTES}"))
    return found, numbers


def manifest(path: pathlib.Path, release: str, commit: str, found, numbers: dict) -> dict:
    path = pathlib.Path(path)
    con = open_read_only(path)
    built = dict(con.execute("select key, value from meta").fetchall()).get("built")
    con.close()
    return {"release": release, "path": DB_OBJECT.format(release=release),
            "bytes": path.stat().st_size, "sha256": sha256_of(path), "built": built,
            "commit": commit,
            "gates": {name: {"passed": ok, "read": what} for name, ok, what in found},
            "gate_numbers": numbers}


def check(path: pathlib.Path, release: str, commit: str = "", manifest_out: Optional[pathlib.Path] = None,
          reference: Tuple[dict, dict] = None, log: Callable[[str], None] = print
          ) -> Tuple[bool, str, list, dict]:
    """Run every gate. Writes the manifest only when every gate passed."""
    found, numbers = gates(path, release, reference)
    for name, ok, what in found:
        log(f"{'PASS' if ok else 'FAIL'} {name}: {what}")
    passed = all(ok for _, ok, _ in found)
    failed = [name for name, ok, _ in found if not ok]
    line = (f"ot copy {release}: {numbers.get('top25_same_set')} of {numbers.get('of')} same top-25 set, "
            f"{numbers.get('top25_same_order')} same order, {numbers.get('scores_within_1e-4')} of "
            f"{numbers.get('scores')} scores within {SCORE_TOLERANCE}, {numbers.get('medicines_identical')} "
            f"of {numbers.get('of')} medicine lists identical; {numbers.get('bytes')} bytes; ")
    line += "every gate passed" if passed else "FAILED " + ", ".join(failed) + "; nothing uploaded"
    if passed and manifest_out is not None:
        pathlib.Path(manifest_out).write_text(
            json.dumps(manifest(path, release, commit, found, numbers), indent=2, sort_keys=True) + "\n",
            encoding="utf-8")
    return passed, line, found, numbers


# -------------------------------------------------------------- upload

def upload(path: pathlib.Path, manifest_path: pathlib.Path, bucket: str, release: str,
           gcloud: Callable[[Sequence[str]], None] = None) -> str:
    """The file first, then manifest.json last (no-cache), so the manifest
    never names a file that is not there yet. No delete of any kind. Both
    objects are copied only if they do not exist yet (CL1)."""
    gcloud = gcloud or run_gcloud
    found = json.loads(pathlib.Path(manifest_path).read_text(encoding="utf-8"))
    if found.get("release") != release or found.get("sha256") != sha256_of(pathlib.Path(path)):
        raise RuntimeError("manifest.json does not describe this file")
    if not all(g["passed"] for g in found["gates"].values()):
        raise RuntimeError("manifest.json records a failed gate")
    db = f"gs://{bucket}/{DB_OBJECT.format(release=release)}"
    man = f"gs://{bucket}/{MANIFEST_OBJECT.format(release=release)}"
    # CL1: a published release is never replaced; each copy must be new.
    copy_new(gcloud, [], str(path), db)
    copy_new(gcloud, ["--cache-control=no-cache", "--content-type=application/json"],
             str(manifest_path), man)
    return f"uploaded {db}, then {man}"


# ----------------------------------------------------- the real build

class DuckSources:
    """Sources read from the downloaded Parquet files with DuckDB."""

    def __init__(self, con, work: pathlib.Path):
        self.con, self.work = con, pathlib.Path(work)

    def p(self, dataset: str) -> str:
        return f"read_parquet('{self.work / dataset}/*.parquet')"

    def rows(self, sql: str) -> list:
        return self.con.execute(sql).fetchall()

    def diseases(self):
        return self.rows("select id, name, description, synonyms, parents, children, therapeuticAreas, "
                         f"descendants from {self.p('output/disease')}")

    # Ticket SCI2: at the next release, read the target file's pathways and constraint columns here too. For 26.12
    # they are in moonlight/protein_pathways.json.gz (scripts/build_protein_pathways.py).
    def targets(self):
        return self.rows("select id, approvedSymbol, approvedName, functionDescriptions "
                         f"from {self.p('output/target')}")

    def drugs(self):
        return self.rows("select id, name, maximumClinicalStage, parentId, childChemblIds "
                         f"from {self.p('output/drug_molecule')}")

    def warnings(self):
        return self.rows(f"select chemblIds, warningType from {self.p('output/drug_warning')}")

    def mechanisms(self):
        return self.rows("select chemblIds, actionType, targets, targetName "
                         f"from {self.p('output/drug_mechanism_of_action')}")

    def indications(self):
        return self.rows("select id, drugId, diseaseId, maxClinicalStage, clinicalReportIds "
                         f"from {self.p('output/clinical_indication')}")

    def clinical_targets(self):
        return self.rows("select id, drugId, targetId, clinicalReportIds "
                         f"from {self.p('output/clinical_target')}")

    def reports(self):
        return self.rows(f"select id, url, clinicalStage, source from {self.p('output/clinical_report')}")


def batches(weights: Dict[str, int], limit: int) -> List[List[str]]:
    """Group roots so each group's evidence rows stay near limit (a root
    bigger than limit is a group on its own)."""
    out, current, size = [], [], 0
    for root in sorted(weights):
        w = weights[root]
        if current and size + w > limit:
            out.append(current)
            current, size = [], 0
        current.append(root)
        size += w
    if current:
        out.append(current)
    return out


def build(release: str, work: pathlib.Path, out: pathlib.Path, batch_rows: int = 60_000_000,
          memory: str = "10GB", log: Callable[[str], None] = print) -> dict:
    import duckdb  # build time only

    work = pathlib.Path(work)
    started = time.time()

    def step(msg):
        log(f"[{time.time() - started:6.0f}s] {msg}")

    croissant = json.loads((work / "croissant.json").read_text(encoding="utf-8"))
    if str(croissant.get("version")) != release:
        raise RuntimeError(f"croissant.json in {work} is {croissant.get('version')!r}, not {release!r}")
    spill = work / "duckdb_spill"
    spill.mkdir(exist_ok=True)
    con = duckdb.connect(str(work / "scores.duckdb"))
    con.execute(f"set memory_limit = '{memory}'")
    con.execute(f"set temp_directory = '{spill}'")
    con.execute("set preserve_insertion_order = true")
    sources = DuckSources(con, work)

    # Evidence rows, one per piece of evidence (direct), grouped by disease.
    con.execute("drop table if exists otf")
    con.execute(f"""create table otf as
        select diseaseId, targetId, datasourceId, datatypeId, rowScore
        from {sources.p('view/association_otf')} order by diseaseId""")
    direct = dict(con.execute("select diseaseId, count(*) from otf group by diseaseId").fetchall())
    step(f"evidence rows read: {sum(direct.values())} for {len(direct)} diseases")

    # Indirect: a disease's evidence is its own plus every descendant's.
    con.execute("drop table if exists member")
    con.execute(f"""create table member as
        select distinct d.id as root, m.member as member
        from (select id, unnest(list_prepend(id, coalesce(descendants, []))) as member
              from {sources.p('output/disease')}) as m
        join (select id from {sources.p('output/disease')}) as d on d.id = m.id
        where m.member in (select diseaseId from otf)""")
    weight = dict(con.execute("""select m.root, sum(c.n) from member m
        join (select diseaseId, count(*) as n from otf group by diseaseId) c on c.diseaseId = m.member
        group by m.root""").fetchall())
    step(f"{len(weight)} diseases with evidence; {sum(weight.values())} indirect evidence rows in all")

    prepare_score_tables(con)
    groups = batches(weight, batch_rows)
    plan = work / "root_batches.csv"
    plan.write_text("root,b\n" + "".join(f"{r},{n}\n" for n, g in enumerate(groups) for r in g))
    con.execute("drop table if exists root_batch")
    con.execute(f"create table root_batch as select * from read_csv('{plan}', header = true, "
                "columns = {'root': 'VARCHAR', 'b': 'INTEGER'})")
    con.execute("drop table if exists batch")
    con.execute("create table batch (root varchar)")
    con.execute("""create or replace view evidence as
        select m.root as root, o.targetId as targetId, o.datasourceId as datasourceId,
               o.datatypeId as datatypeId, o.rowScore as rowScore
        from batch b join member m on m.root = b.root join otf o on o.diseaseId = m.member""")
    all_top, all_kinds, all_counts = [], [], []
    for n in range(len(groups)):
        con.execute("delete from batch")
        con.execute("insert into batch select root from root_batch where b = ?", [n])
        ranked, kinds, counts = score_batch(con)
        all_top.extend(ranked)
        all_kinds.extend(kinds)
        all_counts.extend(counts)
        step(f"scores: batch {n + 1} of {len(groups)} ({len(groups[n])} diseases, "
             f"{sum(weight[r] for r in groups[n])} evidence rows)")
    step(f"top {TOP}: {len(all_top)} rows, {len(all_kinds)} evidence-kind rows")

    counts = fill_database(out, release, sources, all_top, all_kinds, all_counts,
                           extra_meta={"croissant_datePublished": str(croissant.get("datePublished"))},
                           log=log)
    con.close()
    for leftover in (work / "scores.duckdb", work / "scores.duckdb.wal", plan):
        if leftover.exists():
            leftover.unlink()
    step(f"done: {pathlib.Path(out).stat().st_size} bytes")
    return counts


# ---------------------------------------------------------------- main

def _summary(path: Optional[str], line: str) -> None:
    print(line, flush=True)
    if path:
        with open(path, "a", encoding="utf-8") as file:
            file.write(line + "\n")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("version", "download", "build"):
        p = sub.add_parser(name)
        p.add_argument("--release", required=True)
        p.add_argument("--work", type=pathlib.Path, required=True)
        if name == "build":
            p.add_argument("--out", type=pathlib.Path, required=True)
            p.add_argument("--memory", default="10GB")
    chk = sub.add_parser("check")
    chk.add_argument("--release", required=True)
    chk.add_argument("--file", type=pathlib.Path, required=True)
    chk.add_argument("--commit", default="")
    chk.add_argument("--manifest-out", type=pathlib.Path)
    chk.add_argument("--numbers-out", type=pathlib.Path)
    chk.add_argument("--summary-out", default="")
    up = sub.add_parser("upload")
    up.add_argument("--release", required=True)
    up.add_argument("--file", type=pathlib.Path, required=True)
    up.add_argument("--manifest", type=pathlib.Path, required=True)
    up.add_argument("--bucket", required=True)
    up.add_argument("--summary-out", default="")
    ref = sub.add_parser("cut-reference")
    ref.add_argument("--from", dest="source", type=pathlib.Path, required=True)
    ref.add_argument("--out", type=pathlib.Path, default=REFERENCE_DIR)
    live = sub.add_parser("cut-reference-live")  # ticket OT2
    live.add_argument("--release", required=True)
    live.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args(argv)

    if args.command == "version":
        print(f"croissant.json version {release_version(args.release, args.work)}: matches")
        return 0
    if args.command == "download":
        record = download(args.release, args.work)
        print(json.dumps(record, indent=1))
        return 0
    if args.command == "build":
        build(args.release, args.work, args.out, memory=args.memory)
        return 0
    if args.command == "check":
        passed, line, _, numbers = check(args.file, args.release, args.commit, args.manifest_out)
        if args.numbers_out:
            args.numbers_out.write_text(json.dumps(numbers, indent=1) + "\n", encoding="utf-8")
        _summary(args.summary_out, line)
        return 0 if passed else 1
    if args.command == "cut-reference-live":
        names = {d: v["name"] for d, v in load_reference()[0].items()}  # the same 11 diseases
        print(cut_reference_live(args.release, args.out or REFERENCE_DIR / args.release, names))
        return 0
    if args.command == "cut-reference":
        print(cut_reference(args.source, args.out))
        return 0
    if not args.bucket:
        print("no bucket name (repository variable OT_BUCKET)", file=sys.stderr)
        return 2
    try:
        line = upload(args.file, args.manifest, args.bucket, args.release)
    except RuntimeError as error:
        print(f"upload stopped: {error}", file=sys.stderr, flush=True)
        return 1
    _summary(args.summary_out, line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
