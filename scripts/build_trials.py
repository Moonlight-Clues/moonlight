"""Ticket T2 (fuller trials). Build moonlight/trials.sqlite.

One row for every ClinicalTrials.gov study that Open Targets 26.12 links to a
disease, interventional studies only (studyType INTERVENTIONAL; expanded-access
and observational records are left out). Each row holds a small copy of the
study's ClinicalTrials.gov API v2 JSON, with only the fields ticket T1 needs,
and (ticket MCP5-B2b) a register_facts object beside that copy.

Where the NCT numbers come from
    Open Targets Platform 26.12 (ticket OT2; 26.09 before. Ticket OT2a: or the release --release
    names), dataset "clinical_report"
    (https://ftp.ebi.ac.uk/pub/databases/opentargets/platform/26.12/output/clinical_report/00000000.parquet).
    A row counts when its "source" is "ClinicalTrials.gov" and at least one of
    its "diseases" has a "diseaseId". Its "id" ("nct00785291") is upper-cased
    to the NCT number. This is the same report the API hands Moonlight as
    clinicalReports { url } on a disease's medicine list. Reading the parquet
    needs pyarrow, at build time only. The ids read are saved in the cache as
    ot_nct_ids.json, so a second run needs neither pyarrow nor the parquet.

Where the study details come from
    ClinicalTrials.gov API v2, GET /api/v2/studies with filter.ids (500 NCT
    numbers a call: 1,000 makes the address too long, HTTP 414), pageSize
    1000 and a fields= projection (FIELDS below). No key. One call at most
    every MIN_SECONDS_BETWEEN_CALLS seconds (30 a minute, under the about 50
    a minute ClinicalTrials.gov allows). A 429 or 5xx answer waits and tries
    again (BACKOFF_SECONDS); after that the run stops and says so. A 403
    stops it at once. Every answer is saved, gzip'd, under the cache folder,
    with the field list that was asked for, so a run with --offline rebuilds
    the same file without the network. A saved batch is reused only when that
    recorded list is this build's FIELDS, in the same order. A batch saved
    before the list was recorded (no "fields" list) is not reused.

What is stored, per study (one JSON object, keys in sorted order):
    {"protocolSection": {
       "identificationModule": {"nctId", "briefTitle"},
       "statusModule": {"overallStatus", "startDateStruct",
                        "completionDateStruct", "lastUpdatePostDateStruct"},
       "designModule": {"studyType", "phases"},
       "armsInterventionsModule": {
           "armGroups": [{"label", "type", "interventionNames"}],
           "interventions": [{"name", "type", "otherNames", "armGroupLabels"}]}}}
    A key ClinicalTrials.gov leaves out is left out here too (so a study with
    no arms module has none), so T1's functions see the same shapes they see
    in a full saved study. Ticket MCP5-B2b does not add to this JSON.

    studies.register_facts (ticket MCP5-B2b) is a JSON object on the same row,
    keys in sorted order, filled from the same answer. It is not inside the
    compressed study, so that study stays the fields above.
        lead_sponsor   the lead sponsor's name, or null
        conditions     the register's condition names, in the register's own
                       order ([] when it lists none)
        has_results    true or false, or null when the register leaves
                       hasResults out (false is kept: it means no posted results)
        minimum_age    the register's minimum age string, such as "18 Years"
                       or "6 Months", or null
        maximum_age    the same for the maximum age, or null
        sex            the register's sex value, such as "ALL", or null
    An age is not turned into a number, and a name is not rewritten. A field
    the register leaves out is null, except conditions, which is an empty list.

How the file is compressed (read with the standard library only)
    Table "studies" (nct_id TEXT PRIMARY KEY, start_date, last_update, study
    BLOB, countries, register_facts) WITHOUT ROWID. "study" is the JSON above,
    UTF-8, compressed with zlib (level 9) using a preset dictionary. The
    dictionary is stored once, in the meta row ("zdict"). To read one study:

        import json, sqlite3, zlib
        con = sqlite3.connect("file:moonlight/trials.sqlite?mode=ro", uri=True)
        zdict = con.execute("SELECT zdict FROM meta").fetchone()[0]
        blob = con.execute("SELECT study FROM studies WHERE nct_id = ?",
                           ("NCT00785291",)).fetchone()[0]
        d = zlib.decompressobj(zdict=zdict)
        study = json.loads(d.decompress(blob) + d.flush())

    (read_study below does exactly this.) A preset dictionary makes each row
    about a quarter of its plain zlib size, and the file is opened in place:
    nothing has to be unpacked at app start. "start_date" and "last_update"
    are copies of startDateStruct.date and lastUpdatePostDateStruct.date, kept
    plain so trials can be sorted newest first without opening every row.

    nct_id is the NCT number as Open Targets gives it. When ClinicalTrials.gov
    answers with a study under a newer number (the old one is in its
    nctIdAliases), the row is kept under Open Targets' number, and the JSON
    holds ClinicalTrials.gov's own nctId.

The meta table has one row: run_date, ot_release, ctgov_api_version,
ctgov_data_timestamp, compression, counts (JSON, sorted keys) and zdict; and
(ticket R1) countries_read_date, countries_data_timestamp and countries_counts.

Ticket R1 adds, read from the same sources:
    studies.countries   JSON list: the distinct locations.country names of the
                        study, sorted, spelled as ClinicalTrials.gov spells
                        them ([] when it lists none). No site, city or contact.
    study_diseases      (disease_id, nct_id), PRIMARY KEY (disease_id, nct_id),
                        WITHOUT ROWID, so it is indexed by disease_id. One row
                        for each diseaseId an Open Targets clinical_report row
                        gives a stored trial; the ids exactly as given, no
                        parent or child diseases. Saved in the cache as
                        ot_study_diseases.json.
Ticket INT1 adds, read from the same clinical_report file:
    stop_reasons        (nct_id PRIMARY KEY, groups) WITHOUT ROWID: for a stored trial Open Targets
                        sorted a stop reason for, its groups (trialStopReasonCategories) as a JSON
                        list, in the order sent. The register's own words (trialWhyStopped) are
                        never read. Saved in the cache as ot_stop_reasons.json.
    --keep-from FILE    copies FILE's compressed study bytes and its meta
                        row unchanged, and fills countries and register_facts
                        from this read (a study this read does not return gets
                        an empty country list and an empty facts object) plus
                        study_diseases. Then run_date and ctgov_data_timestamp
                        stay FILE's (when its fields were read) and
                        countries_read_date and countries_data_timestamp are
                        this read's. Used for the R1 rebuild, because the saved
                        answers behind the 26 Nov file were not kept and the
                        registry had changed since.

Same input, same file: rows are written in NCT order, JSON keys are sorted,
the dictionary is built from the rows themselves, and the only date written is
the run date, which --run-date sets (default: today). Two runs from the same
cache give byte-identical files.

    python scripts/build_trials.py --ot-parquet clinical_report.parquet \
        --cache /path/to/cache [--offline] [--run-date 2026-11-26] \
        [--out moonlight/trials.sqlite] [--keep-from old_trials.sqlite] \
        [--expanded-access-out moonlight/expanded_access.json [--expanded-access-only]]

Ticket EA1: expanded access records (studyType EXPANDED_ACCESS) are still left out of
trials.sqlite. With --expanded-access-out they are kept in their own pinned file instead,
read from the whole register (see build_expanded_access below). The file is committed, so a
refresh is a pull request a person reads.
"""

import argparse
import datetime
import gzip
import http.client
import json
import os
import pathlib
import re
import sqlite3
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zlib
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:  # refresh-trials runs `python3 scripts/build_trials.py`
    sys.path.insert(0, str(ROOT))

from moonlight import hand_list_moves  # noqa: E402  (ticket OT2; the standard library only)

OUT = ROOT / "moonlight" / "trials.sqlite"
LINK_DROPS_FILE = ROOT / "moonlight" / "trial_link_drops.json"

# Ticket OT2a. The release is an input (--release); without one it is the default.
# Ticket OT2: the default is 26.12, the release moonlight/ot_pin.json pins, so the scheduled run
# (which names no release) passes the release guard. use_release() sets all three.
DEFAULT_OT_RELEASE = "26.12"
OT_PARQUET = ("https://ftp.ebi.ac.uk/pub/databases/opentargets/platform/{release}/"
              "output/{dataset}/00000000.parquet")
_RELEASE_NAME = re.compile(r"^\d\d\.\d\d$")
OT_RELEASE = DEFAULT_OT_RELEASE
OT_SOURCE = OT_PARQUET.format(release=OT_RELEASE, dataset="clinical_report")
OT_DISEASE_SOURCE = OT_PARQUET.format(release=OT_RELEASE, dataset="disease")


def release_from_environment() -> str:
    """Ticket OT2a. The release refresh-trials.yml names in OT_RELEASE (a run by hand only),
    else DEFAULT_OT_RELEASE. An empty value, as on every scheduled run, means the default."""
    return os.environ.get("OT_RELEASE", "").strip() or DEFAULT_OT_RELEASE


def use_release(release: str) -> None:
    """Ticket OT2a. Read Open Targets `release` (e.g. "26.12"): its clinical_report and
    disease parquet files, and that release name in the cache and the meta row."""
    global OT_RELEASE, OT_SOURCE, OT_DISEASE_SOURCE
    if not isinstance(release, str) or not _RELEASE_NAME.match(release):
        raise ValueError(f"an Open Targets release looks like 26.09, not {release!r}")
    OT_RELEASE = release
    OT_SOURCE = OT_PARQUET.format(release=release, dataset="clinical_report")
    OT_DISEASE_SOURCE = OT_PARQUET.format(release=release, dataset="disease")

CTGOV_SOURCE = "ClinicalTrials.gov"

API = "https://clinicaltrials.gov/api/v2/studies"
VERSION_API = "https://clinicaltrials.gov/api/v2/version"
BATCH = 500
PAGE_SIZE = 1000
MIN_SECONDS_BETWEEN_CALLS = 2.0
BACKOFF_SECONDS = (30, 60, 120, 240, 480)
TIMEOUT_SECONDS = 120
USER_AGENT = "moonlight-build-trials/1 (+https://github.com/Moonlight-Clues/moonlight)"

FIELDS = (
    "protocolSection.identificationModule.nctId",
    "protocolSection.identificationModule.nctIdAliases",
    "protocolSection.identificationModule.briefTitle",
    "protocolSection.statusModule.overallStatus",
    "protocolSection.statusModule.startDateStruct",
    "protocolSection.statusModule.completionDateStruct",
    "protocolSection.statusModule.lastUpdatePostDateStruct",
    "protocolSection.designModule.studyType",
    "protocolSection.designModule.phases",
    "protocolSection.armsInterventionsModule.armGroups.label",
    "protocolSection.armsInterventionsModule.armGroups.type",
    "protocolSection.armsInterventionsModule.armGroups.interventionNames",
    "protocolSection.armsInterventionsModule.interventions.name",
    "protocolSection.armsInterventionsModule.interventions.type",
    "protocolSection.armsInterventionsModule.interventions.otherNames",
    "protocolSection.armsInterventionsModule.interventions.armGroupLabels",
    "protocolSection.contactsLocationsModule.locations.country",
    # Ticket MCP5-B2b. Asked for, then stored in studies.register_facts, not in
    # the compressed study. hasResults is a top-level boolean on the study.
    # Checked against a live answer on 2026-12-10 (NCT04280705, NCT00785291,
    # NCT00000821): maximumAge is omitted when the register has none.
    "protocolSection.sponsorCollaboratorsModule.leadSponsor.name",
    "protocolSection.conditionsModule.conditions",
    "protocolSection.eligibilityModule.minimumAge",
    "protocolSection.eligibilityModule.maximumAge",
    "protocolSection.eligibilityModule.sex",
    "hasResults",
)

# Ticket 3.61: the register read for condition names. Every interventional
# study, only its number, status and listed conditions.
CONDITIONS_FIELDS = (
    "protocolSection.identificationModule.nctId",
    "protocolSection.statusModule.overallStatus",
    "protocolSection.conditionsModule.conditions",
)
CONDITIONS_FILTER = "AREA[StudyType]INTERVENTIONAL"

# What is kept of each module (anything else ClinicalTrials.gov sends is dropped).
KEEP = {
    "identificationModule": ("nctId", "briefTitle"),
    "statusModule": ("overallStatus", "startDateStruct", "completionDateStruct",
                     "lastUpdatePostDateStruct"),
    "designModule": ("studyType", "phases"),
}
ARM_KEYS = ("label", "type", "interventionNames")
INTERVENTION_KEYS = ("name", "type", "otherNames", "armGroupLabels")
DATE_KEYS = ("date", "type")

INTERVENTIONAL = "INTERVENTIONAL"
EXPANDED_ACCESS = "EXPANDED_ACCESS"
OBSERVATIONAL = "OBSERVATIONAL"

COMPRESSION = "zlib-level9-preset-dictionary-v1"
ZDICT_BYTES = 32768
ZDICT_SAMPLES = 400
PAGE_BYTES = 4096


class StopAndAsk(RuntimeError):
    """ClinicalTrials.gov refused the batch, or the file is too big. Stop, report."""


# ---------------------------------------------------------------- Open Targets

def nct_ids_from_reports(rows: Iterable[dict]) -> Tuple[List[str], Dict[str, int]]:
    """Open Targets clinical_report rows -> (sorted NCT numbers linked to a
    disease, counts). Pure: no file, no network."""
    seen_ctgov = set()
    linked = set()
    for row in rows:
        if row.get("source") != CTGOV_SOURCE:
            continue
        nct = (row.get("id") or "").strip().upper()
        if not nct.startswith("NCT"):
            continue
        seen_ctgov.add(nct)
        if any((d or {}).get("diseaseId") for d in (row.get("diseases") or [])):
            linked.add(nct)
    counts = {"ot_ctgov_reports": len(seen_ctgov),
              "ot_nct_linked_to_disease": len(linked),
              "ot_nct_without_disease": len(seen_ctgov - linked)}
    return sorted(linked), counts


def disease_links_from_reports(rows: Iterable[dict]) -> List[Tuple[str, str]]:
    """Ticket R1. Open Targets clinical_report rows -> sorted, distinct
    (disease_id, NCT number) pairs: one for each disease id a ClinicalTrials.gov
    report gives its trial. The ids exactly as given: no parent or child
    diseases are added. Pure: no file, no network."""
    links = set()
    for row in rows:
        if row.get("source") != CTGOV_SOURCE:
            continue
        nct = (row.get("id") or "").strip().upper()
        if not nct.startswith("NCT"):
            continue
        for disease in row.get("diseases") or []:
            disease_id = (disease or {}).get("diseaseId")
            if disease_id:
                links.add((disease_id, nct))
    return sorted(links)


def stop_groups_from_reports(rows: Iterable[dict]) -> Dict[str, List[str]]:
    """Ticket INT1. Open Targets clinical_report rows -> {NCT number: its trialStopReasonCategories, as sent}, for
    the ClinicalTrials.gov reports that have any. Pure: no file, no network."""
    found = {}
    for row in rows:
        nct = (row.get("id") or "").strip().upper()
        groups = [group for group in row.get("trialStopReasonCategories") or [] if group]
        if row.get("source") == CTGOV_SOURCE and nct.startswith("NCT") and groups:
            found[nct] = groups
    return found


# ------------------------------------- ticket 3.61: the register's condition names

LINK_OPEN_TARGETS = "open_targets"
LINK_REGISTER_CONDITION = "register_condition"
LINK_KINDS = (LINK_OPEN_TARGETS, LINK_REGISTER_CONDITION)
# Kashish, 1 Dec 2026: study_diseases.linked_by is stored as this number (its
# place in LINK_KINDS), because 0 and 1 take no bytes in SQLite. The file's
# own link_kinds table says what each number means.
LINK_CODES = {name: code for code, name in enumerate(LINK_KINDS)}


NAME_RULE = "name-only, NFKD without combining marks, lower-cased, trimmed (ticket 3.61, 1 Dec 2026)"
SHOWN_STATUSES = ("RECRUITING", "ENROLLING_BY_INVITATION")


def normalize_name(text) -> str:
    """Kashish's rule (ticket 3.61, 1 Dec 2026): Unicode NFKD, combining marks
    dropped (so accents go: "Ménière" -> "meniere"), lower-cased and trimmed.
    No other change: no brackets, words or punctuation cut off."""
    if not isinstance(text, str):
        return ""
    plain = "".join(ch for ch in unicodedata.normalize("NFKD", text)
                    if not unicodedata.combining(ch))
    return plain.lower().strip()


def disease_name_index(rows: Iterable[dict]) -> Dict[str, List[str]]:
    """Ticket 3.61. Open Targets disease rows (id, name) -> {normalized name:
    sorted disease ids}. Only the disease's own name counts: no synonyms of
    any kind, no obsolete terms. A name two diseases share lists both. Pure."""
    found: Dict[str, set] = {}
    for row in rows:
        disease_id = row.get("id")
        key = normalize_name(row.get("name"))
        if disease_id and key:
            found.setdefault(key, set()).add(disease_id)
    return {key: sorted(ids) for key, ids in found.items()}


def register_condition_links(conditions_by_nct: Dict[str, Optional[List[str]]],
                             index: Dict[str, List[str]]) -> List[Tuple[str, str]]:
    """Ticket 3.61. The register's listed conditions for each trial -> sorted,
    distinct (disease_id, NCT number) pairs: a trial is linked to a disease
    when one of its conditions, normalized (normalize_name), is exactly the
    disease's own name, normalized the same way (index, from
    disease_name_index). No partial or fuzzy matching. Pure."""
    links = set()
    for nct, conditions in conditions_by_nct.items():
        for condition in conditions or []:
            for disease_id in index.get(normalize_name(condition), ()):
                links.add((disease_id, nct))
    return sorted(links)


def keep_register_links(by_condition: Iterable[Tuple[str, str]], register: Dict[str, dict],
                        in_file: set) -> Tuple[List[Tuple[str, str]], List[str]]:
    """Ticket 3.61, Kashish's rule 3. Of the condition-name links, keep those
    to a trial already in the file (Open Targets' list), whatever its status;
    and those to a trial the register says is recruiting or enrolling by
    invitation, which is then added to the file. Returns (kept links, sorted
    NCT numbers to add). Pure."""
    kept, added = [], set()
    for disease, nct in by_condition:
        if nct in in_file:
            kept.append((disease, nct))
        elif (register.get(nct) or {}).get("status") in SHOWN_STATUSES:
            kept.append((disease, nct))
            added.add(nct)
    return sorted(kept), sorted(added)


def all_links(open_targets: Iterable[Tuple[str, str]],
              register: Iterable[Tuple[str, str]]) -> List[Tuple[str, str, str]]:
    """Ticket 3.61. Both kinds of link as (disease_id, NCT number, linked_by),
    sorted. Every Open Targets pair is kept exactly as it was; a pair the
    register's condition names also give stays an Open Targets link."""
    made: Dict[Tuple[str, str], str] = {}
    for disease, nct in register:
        made[(disease, nct)] = LINK_REGISTER_CONDITION
    for disease, nct in open_targets:
        made[(disease, nct)] = LINK_OPEN_TARGETS
    return sorted((disease, nct, how) for (disease, nct), how in made.items())


def read_ot_disease_parquet(path: pathlib.Path) -> List[dict]:
    """The disease parquet, as plain rows (id, name, exactSynonyms). Build time only."""
    import pyarrow.parquet as pq  # noqa: WPS433 - optional, build-time only
    return pq.read_table(str(path), columns=["id", "name", "exactSynonyms"]).to_pylist()


def ot_disease_index(cache: pathlib.Path, parquet: Optional[pathlib.Path]) -> Dict[str, List[str]]:
    """The name index from the parquet, saved to the cache; or from the cache."""
    saved = cache / "ot_disease_names.json"
    if parquet is not None:
        index = disease_name_index(read_ot_disease_parquet(parquet))
        write_json_file(saved, {"index": index, "release": OT_RELEASE, "rule": NAME_RULE,
                                "source": OT_DISEASE_SOURCE})
    else:
        if not saved.exists():
            raise FileNotFoundError(f"no Open Targets disease names: give --ot-diseases, or keep "
                                    f"{saved} from an earlier run")
        found = json.loads(saved.read_text(encoding="utf-8"))
        if found.get("release") != OT_RELEASE:
            raise ValueError(f"{saved} is for Open Targets {found.get('release')}, not {OT_RELEASE}")
        if found.get("rule") != NAME_RULE:
            raise ValueError(f"{saved} was made with another matching rule: {found.get('rule')!r}")
        index = dict(found["index"])
    if not index:
        raise ValueError("the Open Targets disease name list is empty")
    return index


def read_ot_parquet(path: pathlib.Path) -> List[dict]:
    """The clinical_report parquet, as plain rows. Needs pyarrow (build time only)."""
    import pyarrow.parquet as pq  # noqa: WPS433 - optional, build-time only
    return pq.read_table(str(path), columns=["id", "source", "diseases", "trialStopReasonCategories"]).to_pylist()


def ot_ids(cache: pathlib.Path, parquet: Optional[pathlib.Path]) -> Tuple[List[str], Dict[str, int]]:
    """NCT numbers from the parquet, saved to the cache; or from the cache."""
    saved = cache / "ot_nct_ids.json"
    if parquet is not None:
        rows = read_ot_parquet(parquet)
        ids, counts = nct_ids_from_reports(rows)
        write_json_file(saved, {"counts": counts, "ids": ids, "release": OT_RELEASE,
                                "source": OT_SOURCE})
        write_json_file(cache / "ot_study_diseases.json",
                        {"links": disease_links_from_reports(rows), "release": OT_RELEASE,
                         "source": OT_SOURCE})
        write_json_file(cache / "ot_stop_reasons.json",
                        {"groups": stop_groups_from_reports(rows), "release": OT_RELEASE,
                         "source": OT_SOURCE})
        return ids, counts
    found = json.loads(saved.read_text(encoding="utf-8"))
    if found.get("release") != OT_RELEASE:
        raise ValueError(f"{saved} is for Open Targets {found.get('release')}, not {OT_RELEASE}")
    return list(found["ids"]), dict(found["counts"])


def ot_links(cache: pathlib.Path) -> List[Tuple[str, str]]:
    """Ticket R1. The (disease_id, NCT number) pairs ot_ids saved in the cache."""
    saved = cache / "ot_study_diseases.json"
    found = json.loads(saved.read_text(encoding="utf-8"))
    if found.get("release") != OT_RELEASE:
        raise ValueError(f"{saved} is for Open Targets {found.get('release')}, not {OT_RELEASE}")
    return [tuple(pair) for pair in found["links"]]


def ot_stop_groups(cache: pathlib.Path) -> Dict[str, List[str]]:
    """Ticket INT1. The stop reason groups ot_ids saved in the cache."""
    saved = cache / "ot_stop_reasons.json"
    found = json.loads(saved.read_text(encoding="utf-8"))
    if found.get("release") != OT_RELEASE:
        raise ValueError(f"{saved} is for Open Targets {found.get('release')}, not {OT_RELEASE}")
    return dict(found["groups"])


# ---------------------------------------------------------- ClinicalTrials.gov

def batches(ids: List[str], size: int = BATCH) -> List[List[str]]:
    return [ids[i:i + size] for i in range(0, len(ids), size)]


def batch_url(ids: List[str], page_token: Optional[str] = None) -> str:
    query = [("filter.ids", ",".join(ids)), ("fields", ",".join(FIELDS)),
             ("pageSize", str(PAGE_SIZE)), ("format", "json")]
    if page_token:
        query.append(("pageToken", page_token))
    return API + "?" + urllib.parse.urlencode(query, safe=",")


def conditions_url(page_token: Optional[str] = None) -> str:
    """Ticket 3.61. One page of the register's interventional studies, with
    only each one's number, status and listed conditions."""
    query = [("filter.advanced", CONDITIONS_FILTER), ("fields", ",".join(CONDITIONS_FIELDS)),
             ("pageSize", str(PAGE_SIZE)), ("format", "json")]
    if page_token:
        query.append(("pageToken", page_token))
    return API + "?" + urllib.parse.urlencode(query, safe=",")


def http_get(url: str) -> Tuple[int, bytes]:
    """One real GET. Returns (status, body). The one place the network is used."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                                   "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as answer:
            return answer.status, answer.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


class Fetcher:
    """Asks ClinicalTrials.gov politely: a gap between calls, waits on 429/5xx,
    stops (StopAndAsk) on 403 or when the waits run out."""

    def __init__(self, get: Callable[[str], Tuple[int, bytes]] = http_get,
                 sleep: Callable[[float], None] = time.sleep,
                 clock: Callable[[], float] = time.monotonic,
                 gap: float = MIN_SECONDS_BETWEEN_CALLS,
                 backoff: Tuple[float, ...] = BACKOFF_SECONDS,
                 log: Callable[[str], None] = lambda text: None):
        self.get, self.sleep, self.clock, self.gap, self.backoff = get, sleep, clock, gap, backoff
        self.log = log
        self.calls = 0
        self.refusals = 0
        self._last = None

    def _wait_gap(self):
        if self._last is not None:
            left = self.gap - (self.clock() - self._last)
            if left > 0:
                self.sleep(left)

    def json(self, url: str) -> dict:
        for attempt in range(len(self.backoff) + 1):
            self._wait_gap()
            self._last = self.clock()
            self.calls += 1
            try:
                status, body = self.get(url)
            except (urllib.error.URLError, OSError, http.client.HTTPException) as error:
                status, body = 0, str(error).encode()
            if status == 200:
                return json.loads(body.decode("utf-8"))
            if status == 403:
                raise StopAndAsk(f"ClinicalTrials.gov answered 403 (blocked): {body[:200]!r}")
            if status == 429 or status >= 500 or status == 0:
                self.refusals += 1
                if attempt < len(self.backoff):
                    self.log(f"answer {status}; waiting {self.backoff[attempt]} s")
                    self.sleep(self.backoff[attempt])
                    continue
                raise StopAndAsk(f"ClinicalTrials.gov kept refusing ({status}) after "
                                 f"{attempt + 1} tries: {body[:200]!r}")
            raise StopAndAsk(f"ClinicalTrials.gov answered {status}: {body[:200]!r}")
        raise AssertionError("not reached")

    def batch(self, ids: List[str]) -> dict:
        """Every study for these ids, following nextPageToken if there is one."""
        studies, token = [], None
        while True:
            page = self.json(batch_url(ids, token))
            studies.extend(page.get("studies") or [])
            token = page.get("nextPageToken")
            if not token:
                return {"studies": studies}


def write_json_file(path: pathlib.Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(canonical(value), encoding="utf-8")
    os.replace(tmp, path)


def write_gzip_json(path: pathlib.Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0,
                                                filename="") as out:
        out.write(canonical(value).encode("utf-8"))
    os.replace(tmp, path)


def read_gzip_json(path: pathlib.Path):
    with gzip.open(path, "rb") as file:
        return json.loads(file.read().decode("utf-8"))


def _batch_reusable(saved, group: List[str], fields: Sequence[str]) -> bool:
    """Ticket MCP5-B2b. A cached batch may be reused only when it was downloaded
    for these ids and this field list, in this order. A batch from before the
    field list was recorded has no "fields" list, and that does not match, so
    the batch is fetched again. A hash standing in for the list does not match
    either: the list itself is what is recorded."""
    if not isinstance(saved, dict) or saved.get("ids") != group:
        return False
    recorded = saved.get("fields")
    return isinstance(recorded, list) and recorded == list(fields)


def fetch_all(ids: List[str], cache: pathlib.Path, offline: bool,
              fetcher: Optional[Fetcher] = None,
              log: Callable[[str], None] = lambda text: None) -> Tuple[List[dict], dict]:
    """All studies for these ids, from the cache or ClinicalTrials.gov.
    Returns (studies, version) where version is the saved /api/v2/version.

    A saved batch is reused only when its recorded field list is FIELDS (see
    _batch_reusable). The list is written on the batch next to its ids."""
    fetcher = fetcher or Fetcher(log=log)
    folder = cache / "ctgov"
    version_file = cache / "ctgov_version.json"
    if version_file.exists():
        version = json.loads(version_file.read_text(encoding="utf-8"))
    elif offline:
        raise FileNotFoundError(f"offline, and {version_file} is not saved")
    else:
        version = fetcher.json(VERSION_API)
        write_json_file(version_file, version)
    fields = list(FIELDS)
    studies: List[dict] = []
    groups = batches(ids)
    for number, group in enumerate(groups):
        file = folder / f"batch_{number:05d}.json.gz"
        saved = read_gzip_json(file) if file.exists() else None
        if not _batch_reusable(saved, group, fields):
            if offline:
                raise FileNotFoundError(
                    f"offline, and batch {number} in {file} is not a saved answer "
                    f"for these ids and this field list")
            saved = {"ids": group, "fields": fields, "response": fetcher.batch(group)}
            write_gzip_json(file, saved)
            log(f"batch {number + 1}/{len(groups)}: {len(saved['response']['studies'])} studies, "
                f"{fetcher.calls} calls so far")
        studies.extend(saved["response"]["studies"])
    return studies, version


def fetch_register_conditions(cache: pathlib.Path, offline: bool,
                              fetcher: Optional[Fetcher] = None,
                              log: Callable[[str], None] = lambda text: None) -> Dict[str, dict]:
    """Ticket 3.61. Every interventional study in the register -> {"status",
    "conditions"} (the conditions as the register lists them), following
    nextPageToken. Every page is saved, gzip'd, under cache/ctgov_conditions,
    so a run with offline=True gives the same answer without the network."""
    fetcher = fetcher or Fetcher(log=log)
    folder = cache / "ctgov_conditions"
    found: Dict[str, dict] = {}
    token: Optional[str] = None
    number = 0
    while True:
        file = folder / f"page_{number:05d}.json.gz"
        saved = read_gzip_json(file) if file.exists() else None
        if saved is None or saved.get("token") != token:
            if offline:
                raise FileNotFoundError(f"offline, and page {number} is not saved in {file}")
            saved = {"token": token, "response": fetcher.json(conditions_url(token))}
            write_gzip_json(file, saved)
            if number % 25 == 0:
                log(f"register page {number + 1}: {len(found)} studies so far, "
                    f"{fetcher.calls} calls")
        for study in saved["response"].get("studies") or []:
            section = study.get("protocolSection") or {}
            nct = ((section.get("identificationModule") or {}).get("nctId") or "").strip().upper()
            if not nct:
                continue
            found[nct] = {"status": (section.get("statusModule") or {}).get("overallStatus"),
                          "conditions": list((section.get("conditionsModule") or {}).get("conditions") or [])}
        token = saved["response"].get("nextPageToken")
        number += 1
        if not token:
            return found


# ------------------------------------------- ticket EA1: expanded access records, kept apart

# Ticket EA1. Expanded access records are not dropped any more: they are kept in their own pinned
# file, moonlight/expanded_access.json, never in trials.sqlite (which stays interventional only, as
# before, byte for byte). The register is read whole for them, not only the NCT numbers Open Targets
# links (Open Targets 26.12 holds 751 of the register's expanded access records; the decisions file
# names 68 it does not). Field names checked against a live answer on 2026-12-15 (NCT04233047,
# NCT06761976, NCT05099172).
#
# What is kept of each record, and nothing else (no title, no sponsor, contact, official, person,
# site or location name):
#     nct_id         the record's NCT number
#     treatments     the register's intervention names, in its order, as sent
#     conditions     the register's condition names, in its order, as sent
#     access_types   who the record covers: "individual", "intermediate", "treatment", the ones the
#                    register marks true, in that order ([] when it gives none)
#     status         overallStatus, as sent (AVAILABLE, TEMPORARILY_NOT_AVAILABLE, ...)
#     last_confirmed statusVerifiedDate's month, "2026-11"
#     linked_trials  the NCT numbers of the studies whose expandedAccessInfo.nctId names this record,
#                    sorted ([] when none)
EXPANDED_ACCESS_OUT = ROOT / "moonlight" / "expanded_access.json"
EXPANDED_ACCESS_FILTER = "AREA[StudyType]EXPANDED_ACCESS"
EXPANDED_ACCESS_FIELDS = (
    "protocolSection.identificationModule.nctId",
    "protocolSection.statusModule.overallStatus",
    "protocolSection.statusModule.statusVerifiedDate",
    "protocolSection.designModule.studyType",
    "protocolSection.designModule.expandedAccessTypes",
    "protocolSection.armsInterventionsModule.interventions.name",
    "protocolSection.conditionsModule.conditions",
)
EXPANDED_ACCESS_LINK_FILTER = "AREA[HasExpandedAccess]true"
EXPANDED_ACCESS_LINK_FIELDS = (
    "protocolSection.identificationModule.nctId",
    "protocolSection.statusModule.expandedAccessInfo",
)
ACCESS_TYPES = ("individual", "intermediate", "treatment")
EXPANDED_ACCESS_KEYS = ("nct_id", "treatments", "conditions", "access_types", "status",
                        "last_confirmed", "linked_trials")
_MONTH = re.compile(r"^(\d{4})-(\d{2})")


def paged_url(advanced: str, fields: Sequence[str], page_token: Optional[str] = None) -> str:
    """Ticket EA1. One page of the register's studies matching an advanced filter, these fields only."""
    query = [("filter.advanced", advanced), ("fields", ",".join(fields)),
             ("pageSize", str(PAGE_SIZE)), ("format", "json")]
    if page_token:
        query.append(("pageToken", page_token))
    return API + "?" + urllib.parse.urlencode(query, safe=",")


def fetch_paged(folder: pathlib.Path, advanced: str, fields: Sequence[str], offline: bool,
                fetcher: Fetcher) -> List[dict]:
    """Ticket EA1. Every study the filter matches, following nextPageToken. Each page is saved,
    gzip'd, with its token, filter and field list, so --offline rebuilds the same answer."""
    studies: List[dict] = []
    token: Optional[str] = None
    number = 0
    while True:
        file = folder / f"page_{number:05d}.json.gz"
        saved = read_gzip_json(file) if file.exists() else None
        reusable = (isinstance(saved, dict) and saved.get("token") == token
                    and saved.get("filter") == advanced and saved.get("fields") == list(fields))
        if not reusable:
            if offline:
                raise FileNotFoundError(f"offline, and page {number} is not saved in {file}")
            saved = {"token": token, "filter": advanced, "fields": list(fields),
                     "response": fetcher.json(paged_url(advanced, fields, token))}
            write_gzip_json(file, saved)
        studies.extend(saved["response"].get("studies") or [])
        token = saved["response"].get("nextPageToken")
        number += 1
        if not token:
            return studies


def _strings(value) -> List[str]:
    return [item for item in value if isinstance(item, str) and item] if isinstance(value, list) else []


def expanded_access_record(study: dict) -> Optional[dict]:
    """Ticket EA1. The kept fields of one expanded access record, or None when the study is not one.
    Only the keys in EXPANDED_ACCESS_KEYS: nothing else the register sends is copied."""
    section = study.get("protocolSection") if isinstance(study, dict) else None
    if not isinstance(section, dict):
        return None
    design = section.get("designModule") or {}
    if design.get("studyType") != EXPANDED_ACCESS:
        return None
    nct = ((section.get("identificationModule") or {}).get("nctId") or "").strip().upper()
    if not _NCT.match(nct):
        return None
    status_module = section.get("statusModule") or {}
    month = _MONTH.match(str(status_module.get("statusVerifiedDate") or ""))
    types = design.get("expandedAccessTypes") if isinstance(design.get("expandedAccessTypes"), dict) else {}
    arms = section.get("armsInterventionsModule") or {}
    names = [(item or {}).get("name") for item in arms.get("interventions") or [] if isinstance(item, dict)]
    return {
        "nct_id": nct,
        "treatments": _strings(names),
        "conditions": _strings((section.get("conditionsModule") or {}).get("conditions")),
        "access_types": [kind for kind in ACCESS_TYPES if types.get(kind) is True],
        "status": _as_sent(status_module.get("overallStatus")),
        "last_confirmed": f"{month.group(1)}-{month.group(2)}" if month else None,
        "linked_trials": [],
    }


def expanded_access_links(studies: Iterable[dict]) -> Dict[str, List[str]]:
    """Ticket EA1. Expanded access NCT number -> the sorted NCT numbers of the studies that name it
    in statusModule.expandedAccessInfo.nctId."""
    found: Dict[str, set] = {}
    for study in studies:
        section = (study or {}).get("protocolSection") or {}
        own = ((section.get("identificationModule") or {}).get("nctId") or "").strip().upper()
        info = (section.get("statusModule") or {}).get("expandedAccessInfo") or {}
        target = (info.get("nctId") or "").strip().upper() if isinstance(info, dict) else ""
        if _NCT.match(own) and _NCT.match(target) and own != target:
            found.setdefault(target, set()).add(own)
    return {nct: sorted(ids) for nct, ids in found.items()}


def expanded_access_file(studies: Iterable[dict], link_studies: Iterable[dict], version: dict,
                         run_date: str) -> dict:
    """Ticket EA1. The pinned file's whole content: the read's date and source, then every expanded
    access record the register holds, in NCT order."""
    datetime.date.fromisoformat(run_date)
    links = expanded_access_links(link_studies)
    records: Dict[str, dict] = {}
    for study in studies:
        record = expanded_access_record(study)
        if record is not None:
            record["linked_trials"] = links.get(record["nct_id"], [])
            records[record["nct_id"]] = record
    kept = [records[nct] for nct in sorted(records)]
    statuses: Dict[str, int] = {}
    for record in kept:
        statuses[str(record["status"])] = statuses.get(str(record["status"]), 0) + 1
    return {"about": ("Ticket EA1. Every expanded access record in the ClinicalTrials.gov register, "
                      "read by scripts/build_trials.py --expanded-access-out. No title, sponsor, contact, "
                      "person or location name is kept."),
            "read_date": run_date,
            "ctgov_api_version": version.get("apiVersion"),
            "ctgov_data_timestamp": version.get("dataTimestamp"),
            "source": paged_url(EXPANDED_ACCESS_FILTER, EXPANDED_ACCESS_FIELDS),
            "links_source": paged_url(EXPANDED_ACCESS_LINK_FILTER, EXPANDED_ACCESS_LINK_FIELDS),
            "counts": {"records": len(kept), "by_status": dict(sorted(statuses.items()))},
            "records": kept}


def write_expanded_access(path: pathlib.Path, content: dict) -> None:
    """One record a line, keys in a fixed order, so a refresh reads as a small diff."""
    head = {key: content[key] for key in content if key != "records"}
    lines = ["{"]
    for key, value in head.items():
        lines.append(f"  {json.dumps(key)}: {json.dumps(value, ensure_ascii=False, sort_keys=True)},")
    rows = [json.dumps({key: record[key] for key in EXPANDED_ACCESS_KEYS}, ensure_ascii=False)
            for record in content["records"]]
    lines.append('  "records": [')
    lines.append(",\n".join("    " + row for row in rows))
    lines.append("  ]")
    lines.append("}")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def build_expanded_access(cache: pathlib.Path, offline: bool, fetcher: Fetcher, out: pathlib.Path,
                          run_date: str) -> dict:
    """Ticket EA1. Read the register's expanded access records and the studies that link to them,
    and write the pinned file."""
    version_file = cache / "ctgov_version.json"
    if version_file.exists():
        version = json.loads(version_file.read_text(encoding="utf-8"))
    elif offline:
        raise FileNotFoundError(f"offline, and {version_file} is not saved")
    else:
        version = fetcher.json(VERSION_API)
        write_json_file(version_file, version)
    studies = fetch_paged(cache / "ctgov_expanded_access", EXPANDED_ACCESS_FILTER,
                          EXPANDED_ACCESS_FIELDS, offline, fetcher)
    linking = fetch_paged(cache / "ctgov_expanded_access_links", EXPANDED_ACCESS_LINK_FILTER,
                          EXPANDED_ACCESS_LINK_FIELDS, offline, fetcher)
    content = expanded_access_file(studies, linking, version, run_date)
    write_expanded_access(out, content)
    return content


# ------------------------------------------------------------------ the rows

def _date(value) -> Optional[dict]:
    if not isinstance(value, dict):
        return None
    kept = {key: value[key] for key in DATE_KEYS if key in value}
    return kept or None


def project(study: dict) -> dict:
    """The small copy of one v2 study: only the fields T1 needs, nothing added."""
    section = study.get("protocolSection") or {}
    out: Dict[str, dict] = {}
    for module, keys in KEEP.items():
        found = section.get(module)
        if not isinstance(found, dict):
            continue
        kept = {}
        for key in keys:
            if key not in found:
                continue
            value = found[key]
            if key.endswith("Struct"):
                value = _date(value)
                if value is None:
                    continue
            kept[key] = value
        out[module] = kept
    arms = section.get("armsInterventionsModule")
    if isinstance(arms, dict):
        module = {}
        if "armGroups" in arms:
            module["armGroups"] = [{key: arm[key] for key in ARM_KEYS if key in arm}
                                   for arm in arms.get("armGroups") or []]
        if "interventions" in arms:
            module["interventions"] = [{key: item[key] for key in INTERVENTION_KEYS if key in item}
                                       for item in arms.get("interventions") or []]
        out["armsInterventionsModule"] = module
    return {"protocolSection": out}


def _as_sent(value):
    """A non-empty string, copied as the register sent it. Anything else is None."""
    return value if isinstance(value, str) and value else None


def register_facts(study: dict) -> dict:
    """Ticket MCP5-B2b. The six facts stored in studies.register_facts.

    The lead sponsor's name, the condition names, hasResults, the minimum age,
    the maximum age and sex. Ages, sex and names are copied as the register
    sent them: an age is not turned into a number and a name is not rewritten.
    A field the register leaves out is null. conditions is [] when it lists
    none. has_results keeps false, which means the register has no posted
    results, and is null only when hasResults itself is missing. Nothing here
    is written into the compressed study JSON.
    """
    section = study.get("protocolSection") if isinstance(study, dict) else None
    if not isinstance(section, dict):
        section = {}
    sponsor = section.get("sponsorCollaboratorsModule")
    lead = sponsor.get("leadSponsor") if isinstance(sponsor, dict) else None
    name = lead.get("name") if isinstance(lead, dict) else None
    conditions_module = section.get("conditionsModule")
    raw_conditions = (conditions_module.get("conditions")
                      if isinstance(conditions_module, dict) else None)
    if isinstance(raw_conditions, list):
        conditions = [item for item in raw_conditions if isinstance(item, str) and item]
    else:
        conditions = []
    eligibility = section.get("eligibilityModule")
    if not isinstance(eligibility, dict):
        eligibility = {}
    has_results = study.get("hasResults") if isinstance(study, dict) else None
    if not isinstance(has_results, bool):
        has_results = None
    return {
        "lead_sponsor": _as_sent(name),
        "conditions": conditions,
        "has_results": has_results,
        "minimum_age": _as_sent(eligibility.get("minimumAge")),
        "maximum_age": _as_sent(eligibility.get("maximumAge")),
        "sex": _as_sent(eligibility.get("sex")),
    }


def countries(study: dict) -> List[str]:
    """Ticket R1. The distinct country names of a study's locations, sorted,
    spelled exactly as ClinicalTrials.gov spells them. Nothing else of a
    location (site, city, contact) is read. No locations: an empty list."""
    section = study.get("protocolSection") or {}
    module = section.get("contactsLocationsModule") or {}
    found = set()
    for location in module.get("locations") or []:
        country = (location or {}).get("country") if isinstance(location, dict) else None
        if isinstance(country, str) and country:
            found.add(country)
    return sorted(found)


def canonical(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def match_studies(ids: List[str], studies: List[dict]) -> Tuple[Dict[str, dict], int]:
    """Each NCT number asked for -> the returned study under that number or
    one of its nctIdAliases; and how many matched by an alias."""
    asked = set(ids)
    by_id: Dict[str, dict] = {}
    aliased = 0
    for study in studies:
        ident = (study.get("protocolSection") or {}).get("identificationModule") or {}
        own = (ident.get("nctId") or "").upper()
        names = [own] + [str(a).upper() for a in ident.get("nctIdAliases") or []]
        for name in names:
            if name in asked and name not in by_id:
                by_id[name] = study
                if name != own:
                    aliased += 1
    return by_id, aliased


def sort_rows(ids: List[str], studies: List[dict]) -> Tuple[List[Tuple[str, dict]], Dict[str, int]]:
    """Match each returned study to the NCT numbers asked for (its own number
    or one of its nctIdAliases) and keep interventional ones.
    Returns ([(ot_nct_id, projected study)] in NCT order, counts)."""
    asked = set(ids)
    by_id, aliased = match_studies(ids, studies)
    rows = []
    counts = {"requested": len(ids), "found": len(by_id), "not_found": len(asked - set(by_id)),
              "found_under_newer_nct": aliased, "kept_interventional": 0,
              "dropped_observational": 0, "dropped_expanded_access": 0,
              "dropped_other_or_missing_study_type": 0}
    for nct in sorted(by_id):
        study = by_id[nct]
        kind = ((study.get("protocolSection") or {}).get("designModule") or {}).get("studyType")
        if kind == INTERVENTIONAL:
            rows.append((nct, project(study)))
            counts["kept_interventional"] += 1
        elif kind == OBSERVATIONAL:
            counts["dropped_observational"] += 1
        elif kind == EXPANDED_ACCESS:
            counts["dropped_expanded_access"] += 1
        else:
            counts["dropped_other_or_missing_study_type"] += 1
    return rows, counts


def make_zdict(blobs: List[bytes]) -> bytes:
    """A preset dictionary built only from the rows: evenly spaced rows, joined,
    the last ZDICT_BYTES kept (zlib reaches the end of a dictionary first)."""
    if not blobs:
        return b""
    step = max(1, len(blobs) // ZDICT_SAMPLES)
    sample = b"".join(blobs[i] for i in range(0, len(blobs), step))
    return sample[-ZDICT_BYTES:]


def compress(data: bytes, zdict: bytes) -> bytes:
    packer = zlib.compressobj(9, zlib.DEFLATED, 15, 9, zlib.Z_DEFAULT_STRATEGY, zdict) \
        if zdict else zlib.compressobj(9)
    return packer.compress(data) + packer.flush()


def decompress(blob: bytes, zdict: bytes) -> bytes:
    unpacker = zlib.decompressobj(zdict=zdict) if zdict else zlib.decompressobj()
    return unpacker.decompress(blob) + unpacker.flush()


def _struct_date(study: dict, key: str) -> Optional[str]:
    return ((study["protocolSection"].get("statusModule") or {}).get(key) or {}).get("date")


def write_sqlite(out: pathlib.Path, rows: List[Tuple[str, dict]], meta: dict,
                 countries_by_nct: Optional[Dict[str, List[str]]] = None,
                 links: Iterable[tuple] = (),
                 facts_by_nct: Optional[Dict[str, dict]] = None,
                 stop_groups: Optional[Dict[str, List[str]]] = None) -> None:
    """Write the file in one go, rows in NCT order, then VACUUM: the same rows
    give the same bytes. countries_by_nct and links are ticket R1's: a study
    with no countries given gets an empty list, and a link to an NCT number
    that is not a row is left out. facts_by_nct is ticket MCP5-B2b: a study
    with no facts given gets the empty object (every field null, no conditions)."""
    blobs = [canonical(study).encode("utf-8") for _, study in rows]
    zdict = make_zdict(blobs)
    countries_by_nct = countries_by_nct or {}
    facts_by_nct = facts_by_nct or {}
    empty_facts = register_facts({})
    ready = [(nct, _struct_date(study, "startDateStruct"),
              _struct_date(study, "lastUpdatePostDateStruct"), compress(blob, zdict),
              canonical(countries_by_nct.get(nct, [])),
              canonical(facts_by_nct.get(nct, empty_facts)))
             for (nct, study), blob in zip(rows, blobs)]
    meta = {**meta, "ot_release": OT_RELEASE, "ot_source": OT_SOURCE,
            "compression": COMPRESSION, "counts": canonical(meta["counts"])}
    meta.setdefault("ctgov_api_version", None)
    meta.setdefault("ctgov_data_timestamp", None)
    meta.setdefault("countries_read_date", meta["run_date"])
    meta.setdefault("countries_data_timestamp", meta.get("ctgov_data_timestamp"))
    write_rows(out, ready, zdict, meta, links, stop_groups)


# ------------------------------------------- ticket G19: register links left out by hand

LINK_DROP_KEYS = {"id", "disease_id", "nct_id", "reason", "source", "date"}
_NCT = re.compile(r"^NCT\d{8}$")


def drops_for_this_release(drops: Sequence[dict]) -> List[dict]:
    """Ticket OT2 (MAIN 9, hand lists follow their disease). The drops as they apply now: every
    entry, and for one on a disease id the release retired, a copy on its successor
    (moonlight/moved_addresses.json) unless the successor has its own entry for that trial. One on
    an id that is now a measurement, or has no successor, gains none. The file is never edited."""
    found = [dict(entry) for entry in drops]
    pairs = {(entry["disease_id"], entry["nct_id"]) for entry in drops}
    for entry in drops:
        successor = hand_list_moves.successor_for_hand_lists(entry["disease_id"])
        if successor is not None and (successor, entry["nct_id"]) not in pairs:
            pairs.add((successor, entry["nct_id"]))
            found.append({**entry, "disease_id": successor})
    return found


def read_link_drops(path: pathlib.Path = LINK_DROPS_FILE) -> List[dict]:
    """Ticket G19. The hand-written list of register-name links to leave out
    (moonlight/trial_link_drops.json), in the file's order. Each entry holds
    exactly id, disease_id, nct_id, reason, source and date (a real date, like
    "2026-12-03"); every one but the date is a non-empty string, and the NCT
    number looks like one. A pair (disease_id, nct_id) or an id written twice
    raises ValueError. Entries are only ever added (tests/test_hand_lists_append_only.py)."""
    entries = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(entries, list):
        raise ValueError("trial_link_drops.json must hold a list.")
    pairs, ids = set(), set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != LINK_DROP_KEYS:
            raise ValueError(f"A trial link drop must hold exactly {sorted(LINK_DROP_KEYS)}: {entry!r}")
        if not all(isinstance(entry[key], str) and entry[key].strip() for key in LINK_DROP_KEYS):
            raise ValueError(f"A trial link drop needs every field filled in, "
                             f"a reason and a source included: {entry!r}")
        if not _NCT.match(entry["nct_id"]):
            raise ValueError(f"A trial link drop needs an NCT number: {entry!r}")
        datetime.date.fromisoformat(entry["date"])  # ValueError if not a real date
        pair = (entry["disease_id"], entry["nct_id"])
        if pair in pairs or entry["id"] in ids:
            raise ValueError(f"A trial link drop is written twice: {entry!r}")
        pairs.add(pair)
        ids.add(entry["id"])
    return entries


def drop_register_links(kept: Iterable[Tuple[str, str]], extra: Iterable[str],
                        drops: Iterable[dict]) -> Tuple[List[Tuple[str, str]], List[str]]:
    """Ticket G19. Take the listed (disease_id, nct_id) pairs out of the
    register-name links (kept, from keep_register_links). A trial added to the
    file (extra) only because of those links is left out too: it stays only
    while another register link to it remains. Open Targets links are not
    handled here, so one with the same pair is never dropped (all_links still
    gives it, as an Open Targets link). With no drops both lists come back
    unchanged. Pure."""
    gone = {(entry["disease_id"], entry["nct_id"]) for entry in drops}
    kept = list(kept)
    extra = list(extra)
    if not gone:
        return kept, extra
    kept = [link for link in kept if link not in gone]
    still = {nct for _, nct in kept}
    return kept, [nct for nct in extra if nct in still]


META_COLUMNS = ("run_date", "ot_release", "ot_source", "ctgov_api_version",
                "ctgov_data_timestamp", "compression", "counts", "zdict",
                "countries_read_date", "countries_data_timestamp", "countries_counts")


def write_rows(out: pathlib.Path, ready: List[tuple],
               zdict: bytes, meta: dict, links: Iterable[tuple],
               stop_groups: Optional[Dict[str, List[str]]] = None) -> None:
    """The file from rows that are ready to store, in NCT order.

    A full row is (nct_id, start_date, last_update, compressed study,
    countries JSON, register_facts JSON). A row from before ticket MCP5-B2b
    has no register_facts value; it is stored with the empty facts object
    (every field null, no conditions). stop_groups is ticket INT1's: {NCT number:
    groups}; one that is not a stored row is left out."""
    empty_facts = canonical(register_facts({}))
    filled = []
    for row in ready:
        if len(row) == 5:
            row = (*row, empty_facts)
        if len(row) != 6:
            raise ValueError(f"a studies row has {len(row)} values, not 6")
        filled.append(row)
    ready = sorted(filled)
    stored = {row[0] for row in ready}
    # Ticket 3.61: a link is (disease_id, nct_id) or (disease_id, nct_id,
    # linked_by). A plain pair is an Open Targets link; a pair given both ways
    # is one row, made by Open Targets.
    made: Dict[Tuple[str, str], str] = {}
    for link in links:
        disease, nct = link[0], link[1]
        how = link[2] if len(link) > 2 else LINK_OPEN_TARGETS
        if how not in LINK_KINDS:
            raise ValueError(f"unknown way of linking: {how!r}")
        if nct in stored and made.get((disease, nct)) != LINK_OPEN_TARGETS:
            made[(disease, nct)] = how
    links = sorted((disease, nct, LINK_CODES[how]) for (disease, nct), how in made.items())
    meta = {**meta, "zdict": zdict}
    meta.setdefault("countries_counts", None)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".building")
    if tmp.exists():
        tmp.unlink()
    con = sqlite3.connect(str(tmp), isolation_level=None)
    try:
        con.execute(f"PRAGMA page_size = {PAGE_BYTES}")
        con.execute("PRAGMA journal_mode = OFF")
        con.execute("PRAGMA synchronous = OFF")
        con.execute("BEGIN")
        con.execute("CREATE TABLE meta (run_date TEXT NOT NULL, ot_release TEXT NOT NULL, "
                    "ot_source TEXT NOT NULL, ctgov_api_version TEXT, ctgov_data_timestamp TEXT, "
                    "compression TEXT NOT NULL, counts TEXT NOT NULL, zdict BLOB NOT NULL, "
                    "countries_read_date TEXT NOT NULL, countries_data_timestamp TEXT, "
                    "countries_counts TEXT)")
        con.execute("CREATE TABLE studies (nct_id TEXT PRIMARY KEY, start_date TEXT, "
                    "last_update TEXT, study BLOB NOT NULL, countries TEXT NOT NULL, "
                    "register_facts TEXT NOT NULL) WITHOUT ROWID")
        # The primary key is the index by disease_id: one look-up finds a
        # disease's trials, and no second copy of the pairs is stored.
        con.execute("CREATE TABLE study_diseases (disease_id TEXT NOT NULL, nct_id TEXT NOT NULL, "
                    "linked_by INTEGER NOT NULL, PRIMARY KEY (disease_id, nct_id)) WITHOUT ROWID")
        con.execute("CREATE TABLE stop_reasons (nct_id TEXT PRIMARY KEY, groups TEXT NOT NULL) WITHOUT ROWID")
        con.execute("CREATE TABLE link_kinds (code INTEGER PRIMARY KEY, name TEXT NOT NULL)")
        con.executemany("INSERT INTO link_kinds VALUES (?, ?)",
                        [(code, name) for name, code in sorted(LINK_CODES.items(), key=lambda x: x[1])])
        con.execute(f"INSERT INTO meta ({', '.join(META_COLUMNS)}) VALUES "
                    f"({', '.join('?' * len(META_COLUMNS))})",
                    [meta[column] for column in META_COLUMNS])
        con.executemany("INSERT INTO studies VALUES (?, ?, ?, ?, ?, ?)", ready)
        con.executemany("INSERT INTO study_diseases VALUES (?, ?, ?)", links)
        con.executemany("INSERT INTO stop_reasons VALUES (?, ?)",
                        [(nct, canonical(groups)) for nct, groups in sorted((stop_groups or {}).items())
                         if nct in stored])
        con.execute("COMMIT")
        con.execute("VACUUM")
    finally:
        con.close()
    os.replace(tmp, out)


def read_kept(path: pathlib.Path) -> Tuple[dict, List[Tuple[str, Optional[str], Optional[str], bytes]]]:
    """Ticket R1. An earlier trials file's meta row and its study rows, exactly
    as stored (the compressed bytes are not opened)."""
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        names = ("run_date", "ot_release", "ot_source", "ctgov_api_version",
                 "ctgov_data_timestamp", "compression", "counts", "zdict")
        meta = dict(zip(names, con.execute(f"SELECT {', '.join(names)} FROM meta").fetchone()))
        rows = con.execute("SELECT nct_id, start_date, last_update, study FROM studies "
                           "ORDER BY nct_id").fetchall()
    finally:
        con.close()
    if meta["ot_release"] != OT_RELEASE:
        raise ValueError(f"{path} is for Open Targets {meta['ot_release']}, not {OT_RELEASE}")
    return meta, rows


def read_study(path: pathlib.Path, nct_id: str) -> Optional[dict]:
    """One saved study as v2 JSON, or None. Standard library only."""
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        zdict = con.execute("SELECT zdict FROM meta").fetchone()[0]
        found = con.execute("SELECT study FROM studies WHERE nct_id = ?",
                            (nct_id.upper(),)).fetchone()
    finally:
        con.close()
    if found is None:
        return None
    return json.loads(decompress(found[0], zdict).decode("utf-8"))


def build(ids: List[str], ot_counts: Dict[str, int], studies: List[dict], version: dict,
          out: pathlib.Path, run_date: str, links: Iterable[tuple] = (),
          keep_from: Optional[pathlib.Path] = None,
          stop_groups: Optional[Dict[str, List[str]]] = None) -> dict:
    """Write the file. links are the (disease_id, NCT number) pairs (ticket R1); stop_groups
    are Open Targets' groups for why a trial stopped (ticket INT1).

    keep_from (ticket R1): an earlier trials file. Its compressed study bytes
    and its meta row are copied byte for byte; each study's countries and its
    register_facts (ticket MCP5-B2b) come from this read of the registry, and
    the links are new. A study this read does not return gets an empty country
    list and an empty facts object. run_date is then the date of this read,
    written as countries_read_date; the file's own run_date stays the earlier
    one, because every other field is from then.
    """
    datetime.date.fromisoformat(run_date)  # a real date, or this raises
    if keep_from is None:
        rows, counts = sort_rows(ids, studies)
        counts = dict(sorted({**ot_counts, **counts}.items()))
        by_id, _ = match_studies(ids, studies)
        found = {nct: countries(by_id[nct]) for nct, _ in rows}
        facts = {nct: register_facts(by_id[nct]) for nct, _ in rows}
        meta = {"run_date": run_date, "counts": counts,
                "ctgov_api_version": version.get("apiVersion"),
                "ctgov_data_timestamp": version.get("dataTimestamp"),
                "countries_counts": canonical(_countries_counts(found, set(found)))}
        write_sqlite(out, rows, meta, found, links, facts, stop_groups)
        return meta
    kept_meta, kept = read_kept(keep_from)
    by_id, _ = match_studies([row[0] for row in kept], studies)
    found = {nct: countries(by_id[nct]) for nct, *_ in kept if nct in by_id}
    facts = {nct: register_facts(by_id[nct]) for nct, *_ in kept if nct in by_id}
    meta = {**kept_meta, "countries_read_date": run_date,
            "countries_data_timestamp": version.get("dataTimestamp"),
            "countries_counts": canonical(_countries_counts(found, {row[0] for row in kept}))}
    empty_facts = register_facts({})
    ready = [(nct, start, last, bytes(blob), canonical(found.get(nct, [])),
              canonical(facts.get(nct, empty_facts)))
             for nct, start, last, blob in kept]
    write_rows(out, ready, bytes(kept_meta["zdict"]), meta, links, stop_groups)
    meta["counts"] = json.loads(kept_meta["counts"])
    return meta


def _countries_counts(found: Dict[str, List[str]], stored: set) -> Dict[str, int]:
    return {"studies": len(stored),
            "studies_read_for_countries": len(found),
            "studies_not_returned_by_this_read": len(stored - set(found)),
            "studies_with_no_country": sum(1 for nct in stored if not found.get(nct))}


# Ticket R7b: 150 MiB (was 50). The file is no longer in git, so the git
# size limit no longer applies; ticket 3.61 needs about 58 MB.
MAX_BYTES = 150 * 1024 * 1024


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release", default=None,
                        help="ticket OT2a: the Open Targets release the parquet files are from "
                             f"(default: OT_RELEASE in the environment, else {DEFAULT_OT_RELEASE})")
    parser.add_argument("--ot-parquet", type=pathlib.Path,
                        help="Open Targets clinical_report parquet of --release. Without it, "
                             "the ids saved in the cache are used.")
    parser.add_argument("--ot-diseases", type=pathlib.Path,
                        help="Open Targets disease parquet of --release (ticket 3.61). Without it, "
                             "the names saved in the cache are used.")
    parser.add_argument("--register-only", action="store_true",
                        help="ticket 3.61: read the register's condition names, report how "
                             "many links they give, and stop before the study details")
    parser.add_argument("--cache", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, default=OUT)
    parser.add_argument("--run-date", default=datetime.date.today().isoformat())
    parser.add_argument("--offline", action="store_true",
                        help="use only saved answers; fail if one is missing")
    parser.add_argument("--keep-from", type=pathlib.Path,
                        help="an earlier trials file whose studies and meta row are kept "
                             "byte for byte; only countries and study_diseases are added")
    parser.add_argument("--expanded-access-out", type=pathlib.Path,
                        help="ticket EA1: also write the register's expanded access records to this "
                             f"pinned file (normally {EXPANDED_ACCESS_OUT.relative_to(ROOT)})")
    parser.add_argument("--expanded-access-only", action="store_true",
                        help="ticket EA1: write only the expanded access file, then stop (no Open Targets "
                             "file and no trials file needed)")
    args = parser.parse_args(argv)
    if args.expanded_access_only and args.expanded_access_out is None:
        parser.error("--expanded-access-only needs --expanded-access-out")
    try:
        use_release(args.release or release_from_environment())  # ticket OT2a
    except ValueError as error:
        parser.error(str(error))

    def log(text: str) -> None:
        print(f"{datetime.datetime.now().isoformat(timespec='seconds')} {text}", flush=True)

    started = time.monotonic()
    if args.expanded_access_out is not None:  # ticket EA1: kept apart, before anything else
        try:
            content = build_expanded_access(args.cache, args.offline, Fetcher(log=log),
                                            args.expanded_access_out, args.run_date)
        except StopAndAsk as error:
            log(f"STOP AND ASK: {error}")
            return 3
        log(f"wrote {args.expanded_access_out}: {canonical(content['counts'])}")
        if args.expanded_access_only:
            return 0
    ids, ot_counts = ot_ids(args.cache, args.ot_parquet)
    log(f"Open Targets {OT_RELEASE}: {len(ids)} NCT numbers linked to a disease {ot_counts}")
    fetcher = Fetcher(log=log)
    # Ticket 3.61: the register's own condition names give more links. Both
    # name lists are needed (Kashish, 1 Dec 2026): the Open Targets disease
    # names (--ot-diseases, or ot_disease_names.json saved by an earlier run)
    # and the register's condition names. If either is missing, the run fails.
    open_targets = ot_links(args.cache)
    index = ot_disease_index(args.cache, args.ot_diseases)
    try:
        register = fetch_register_conditions(args.cache, args.offline, fetcher, log)
    except StopAndAsk as error:
        log(f"STOP AND ASK: {error} (calls made: {fetcher.calls})")
        return 3
    if not register:
        raise ValueError("the register's condition name list is empty")
    by_condition = register_condition_links(
        {nct: found["conditions"] for nct, found in register.items()}, index)
    in_ot = set(ids)
    kept, extra = keep_register_links(by_condition, register, in_ot)
    # Ticket G19: register links Kashish's hand list leaves out (none yet).
    drops = drops_for_this_release(read_link_drops())  # ticket OT2: they follow their disease
    before = len(kept)
    kept, extra = drop_register_links(kept, extra, drops)
    if drops:
        log(f"trial_link_drops.json: {len(drops)} entries, {before - len(kept)} register links "
            f"left out, {len(extra)} trials still added")
    links = all_links(open_targets, kept)
    ot_counts = {**ot_counts,
                 "register_interventional_studies": len(register),
                 "register_condition_links_all": len(by_condition),
                 "register_condition_links_kept": len(kept),
                 "register_condition_links_new": sum(1 for _, _, how in links
                                                     if how == LINK_REGISTER_CONDITION),
                 "register_condition_trials_added": len(extra)}
    log(f"register: {len(register)} interventional studies; {len(by_condition)} links by condition "
        f"name, {len(kept)} kept, {ot_counts['register_condition_links_new']} of them new; "
        f"{len(extra)} recruiting or by-invitation trials added")
    if args.register_only:
        return 0
    ids = sorted(in_ot | set(extra))
    try:
        studies, version = fetch_all(ids, args.cache, args.offline, fetcher, log)
    except StopAndAsk as error:
        log(f"STOP AND ASK: {error} (calls made: {fetcher.calls})")
        return 3
    meta = build(ids, ot_counts, studies, version, args.out, args.run_date,
                 links=links, keep_from=args.keep_from, stop_groups=ot_stop_groups(args.cache))
    size = args.out.stat().st_size
    log(f"wrote {args.out} ({size} bytes); calls this run: {fetcher.calls}, "
        f"refusals: {fetcher.refusals}; {time.monotonic() - started:.0f} s")
    log("counts " + canonical(meta["counts"]))
    log("countries " + str(meta.get("countries_counts")))
    if size > MAX_BYTES:
        log(f"STOP AND ASK: the file is {size} bytes, over {MAX_BYTES // (1024 * 1024)} MiB")
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
