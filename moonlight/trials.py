"""Look up saved trials for a card. Ticket T3.

Like a drawer of race cards that someone else filled (scripts/build_trials.py
fills it, and it is the file moonlight/trials.sqlite). This file never goes to
the network and never changes the drawer.

    Trials.open()                    -> Trials, or None if the file is missing
                                        or is not a trials file (logged)
    trials.for_card(links, names)    -> ([up to 3 trials, newest first], total)
    trials.for_cards(cards, disease_name=...)  -> the new fields for each card
    (that pair also has .newest: the newest known start date among all the
     card's trials in the file, or None. Ticket 3.31, internal.)
    trials.checked                   -> the date the file was built, "2026-11-26"
    trials.recruiting_for(disease_id)  -> [studies linked to the disease that
                                        are RECRUITING, newest first] (ticket R1);
                                        then (ticket R6, D7) those ENROLLING_BY_INVITATION,
                                        newest first
    trials.read_one(nct_id)              -> one study's stored fields, or None
                                        when that NCT number is not in the file
                                        (ticket MCP5-B2a)
    trials.sponsors_and_stop_groups(nct_ids)  -> each one's lead sponsor and Open Targets'
                                        groups for why it stopped (ticket INT1)

links are the card's own trial links for the page's disease (they hold the
NCT numbers). The file holds the studies but not which disease a medicine
was tested for, so it is only used to look those numbers up. total counts the
numbers that are in the file (it holds interventional studies only).

Newest first means the study's start date, newest first. A start date that is
missing, is not a real date, is before 1950 or is more than 10 years after
today counts as unknown and goes after every known date (Kashish's co-founder,
MAIN 5, 26 Nov). Ties go to the higher NCT number, so the order never changes
between two asks.

Each trial is what moonlight/ctgov.py reads (ticket T1): nct_id, status, end,
phases, role; and (ticket T4) "url", its page on ClinicalTrials.gov. Ticket
3.40: and "start_year", the year of studies.start_date by the rule above, or
None when that rule gives no date (on a recruiting_for item too). A card
also gets "studies_url", the register's search for the card's medicine and
the page's disease, for the page's "All [N] trials" link. The page holds no
address of its own: it uses these. The role is read for the card's medicine, trying its name and
then each of its tablet forms; the first form that says more than "Role not
stated" wins.

How the file is read (standard library only; see scripts/build_trials.py): a
study is JSON compressed with zlib and one preset dictionary kept in the
"meta" row. start_date is kept plain in its own column, so sorting does not
open any study; only the three shown are opened.
"""

import dataclasses
import datetime
import json
import logging
import os
import pathlib
import re
import sqlite3
import threading
import urllib.parse
import zlib
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from moonlight import ctgov

_log = logging.getLogger(__name__)

# Ticket R7b. The file is not in git: each image build downloads the one
# named in moonlight/trials_pin.json (python -m moonlight.trials_fetch).
# MOONLIGHT_TRIALS_FILE, when set, names another file to read instead; the
# tests set it to their frozen copy (tests/conftest.py).
TRIALS_PATH = pathlib.Path(os.environ.get("MOONLIGHT_TRIALS_FILE")
                           or pathlib.Path(__file__).with_name("trials.sqlite"))

MAX_SHOWN = 3
EARLIEST_START = datetime.date(1950, 1, 1)
YEARS_AHEAD = 10
ASK_AT_A_TIME = 500  # SQLite's own limit on "?" marks is far higher; this is plenty

# Ticket R6 (D7). The overallStatus words recruiting_for takes, in the order
# its list shows them. NOT_YET_RECRUITING is left out on purpose.
RECRUITING = "RECRUITING"
BY_INVITATION = "ENROLLING_BY_INVITATION"
SHOWN_STATUSES = (RECRUITING, BY_INVITATION)

_NCT = re.compile(r"NCT\d{8}", re.IGNORECASE)
_NCT_WHOLE = re.compile(r"^NCT\d{8}$")
_DATE = re.compile(r"^(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?$")


class _Found(tuple):
    """for_card's answer: a plain (shown, total) pair that also has .newest."""

    def __new__(cls, shown, total, newest=None):
        self = super().__new__(cls, (shown, total))
        self.newest = newest
        return self


def nct_numbers(links: Iterable[str]) -> List[str]:
    """The NCT numbers named in links, upper case, each once, sorted.
    A link with none (a drug page, a label) names no trial."""
    found = set()
    for link in links:
        match = _NCT.search(link or "")
        if match:
            found.add(match.group(0).upper())
    return sorted(found)


def start_key(text: Optional[str], today: datetime.date) -> Optional[datetime.date]:
    """A start date as a day (a missing month or day is the first), or None
    when it counts as unknown: not there, not a real date, before 1950, or
    more than ten years after today."""
    match = _DATE.match(text or "")
    if not match:
        return None
    year, month, day = (int(part) if part else 1 for part in match.groups())
    try:
        start = datetime.date(year, month, day)
    except ValueError:
        return None
    try:
        latest = today.replace(year=today.year + YEARS_AHEAD)
    except ValueError:  # 29 February, ten years on is not a leap year
        latest = today.replace(year=today.year + YEARS_AHEAD, day=28)
    if start < EARLIEST_START or start > latest:
        return None
    return start


class Trials:
    """The opened file. Open it once; every card asks it."""

    def __init__(self, con: sqlite3.Connection, zdict: bytes, checked: str):
        self._con = con
        self._zdict = zdict
        self.checked = checked
        # One connection is shared by the request threads, one at a time.
        self._lock = threading.Lock()

    @classmethod
    def open(cls, path: Optional[pathlib.Path] = None) -> Optional["Trials"]:
        """The file, read only. None, and a line in the log, if it is not there
        or cannot be read as a trials file: the page is then served without
        trial details, as before."""
        path = pathlib.Path(path if path is not None else TRIALS_PATH)
        if not path.is_file():
            _log.warning("trials file %s is missing: serving without trial details", path)
            return None
        con = None
        try:
            con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True,
                                  check_same_thread=False)
            zdict, checked = con.execute("SELECT zdict, run_date FROM meta").fetchone()
            con.execute("SELECT nct_id, start_date, study FROM studies LIMIT 1").fetchall()
            return cls(con, bytes(zdict), str(checked))
        except (sqlite3.Error, TypeError, ValueError) as error:
            if con is not None:
                con.close()
            _log.warning("trials file %s cannot be read (%s): serving without trial details",
                         path, error)
            return None

    def close(self) -> None:
        with self._lock:
            self._con.close()

    def for_card(self, links: Iterable[str], names: Sequence[str],
                 today: Optional[datetime.date] = None,
                 limit: int = MAX_SHOWN) -> "_Found":
        """(the newest trials, how many are in the file) for one card.

        Ticket 3.31: the pair also carries .newest, the newest known start
        date among all the card's trials in the file (not only the shown
        ones), by the same unknown-date rules; None when no trial has a known
        date. Internal: the API sorts two boxes by it and never sends it.

        names is the card's medicine name, then its tablet forms. Raises
        sqlite3.Error or zlib.error if the file is damaged: the caller serves
        the card as it was.
        """
        today = today or datetime.date.today()
        wanted = nct_numbers(links)
        with self._lock:
            starts = {}
            for at in range(0, len(wanted), ASK_AT_A_TIME):
                chunk = wanted[at:at + ASK_AT_A_TIME]
                marks = ",".join("?" * len(chunk))
                starts.update(self._con.execute(
                    f"SELECT nct_id, start_date FROM studies WHERE nct_id IN ({marks})", chunk))
            # Higher NCT number first on a tie, then known dates newest first,
            # then the unknown. Two stable sorts, so ties keep that order.
            order = sorted(starts, reverse=True)
            dated = {nct: start_key(starts[nct], today) for nct in order}
            order.sort(key=lambda nct: (dated[nct] is None,
                                        -dated[nct].toordinal() if dated[nct] else 0))
            newest = max((day for day in dated.values() if day is not None), default=None)
            shown = []
            for nct in order[:max(limit, 0)]:
                trial = self._read(nct, names)
                if trial is not None:
                    shown.append({**_plain(trial), "start_year": _year(dated[nct])})
        return _Found(shown, len(starts), newest)

    def for_cards(self, cards: Sequence[Tuple[Iterable[str], Sequence[str]]],
                  today: Optional[datetime.date] = None,
                  disease_name: Optional[str] = None) -> Optional[List[dict]]:
        """The three new fields for each card, in the cards' order: (links,
        names) in, {"studies", "study_total", "trials_checked"} out, and
        (ticket T4) "studies_url" too when disease_name is given. Ticket 3.31:
        also "newest_start" (a date or None), for the API's sort only.

        All or none. If the file cannot be read for any card, the reason goes
        to the log (this file's, never the page's: the page keeps no log) and
        the answer is None, so the page is served as before.
        """
        try:
            found = []
            for links, names in cards:
                found_one = self.for_card(links, names, today=today)
                shown, total = found_one
                one = {"studies": shown, "study_total": total,
                       "trials_checked": self.checked,
                       "newest_start": getattr(found_one, "newest", None)}  # ticket 3.31: internal, the API removes it
                if disease_name is not None:
                    one["studies_url"] = studies_url(disease_name, names[0] if names else "")
                found.append(one)
            return found
        except (sqlite3.Error, zlib.error, ValueError, TypeError) as error:
            _log.warning("trials file could not be read (%s): serving without trial details",
                         error)
            return None

    def recruiting_for(self, disease_id: str,
                       today: Optional[datetime.date] = None) -> List[dict]:
        """Ticket R1. Every study the file links to this disease (study_diseases,
        exact disease id) whose overallStatus is exactly RECRUITING; and
        (ticket R6, Kashish's D7, 28 Nov 2026) exactly ENROLLING_BY_INVITATION,
        because a patient's doctor can ask. NOT_YET_RECRUITING stays out.

        Each item: nct_id, title (briefTitle), phases (as for_card's rows
        word them), countries (the file's sorted list; may be empty), url
        (the study's page, at its contacts and locations) and (ticket R6)
        status, the registry's own word: RECRUITING or
        ENROLLING_BY_INVITATION. Every recruiting study comes first, then
        every by-invitation one; inside each group newest start date first,
        by for_card's rules: unknown dates last, ties to the higher NCT
        number. No linked study: an empty list. Raises sqlite3.Error or
        zlib.error if the file is damaged, as for_card does.
        """
        today = today or datetime.date.today()
        with self._lock:
            found = self._con.execute(
                "SELECT s.nct_id, s.start_date, s.study, s.countries FROM study_diseases d "
                "JOIN studies s ON s.nct_id = d.nct_id WHERE d.disease_id = ?",
                (disease_id,)).fetchall()
            items = []
            for nct, start, blob, countries in found:
                study = self._open(blob)
                section = study.get("protocolSection") or {}
                status = (section.get("statusModule") or {}).get("overallStatus")
                if status not in SHOWN_STATUSES:
                    continue
                trial = ctgov.read_trial(study, "")
                shown = (trial.nct_id if trial is not None and trial.nct_id else nct)
                items.append((nct, start_key(start, today), {
                    "nct_id": shown,
                    "title": (section.get("identificationModule") or {}).get("briefTitle"),
                    "phases": list(trial.phases) if trial is not None else [],
                    "countries": list(json.loads(countries)),
                    "url": study_url(shown) + CONTACTS_ANCHOR,
                    "start_year": _year(start_key(start, today)),
                    "status": status}))
        # The same two stable sorts as for_card, then (ticket R6) one more
        # stable sort that puts every recruiting study before every
        # by-invitation one and keeps each group's order.
        items.sort(key=lambda item: item[0], reverse=True)
        items.sort(key=lambda item: (item[1] is None, -item[1].toordinal() if item[1] else 0))
        items.sort(key=lambda item: SHOWN_STATUSES.index(item[2]["status"]))
        return [item for _, _, item in items]

    def shown_studies(self, today: Optional[datetime.date] = None) -> Tuple[List[dict], dict]:
        """Ticket TRIALS1. Every study in the file that is RECRUITING or ENROLLING_BY_INVITATION, as
        recruiting_for's items (nct_id, title, phases, countries, url, start_year, status), in the order
        recruiting_for gives for one disease: every recruiting study first, then every by-invitation one;
        inside each group the newest start date first, unknown dates last, ties to the higher NCT number.
        And {nct: [exact disease ids it is linked to, sorted]}, for the studies shown. Raises sqlite3.Error
        or zlib.error if the file is damaged, as recruiting_for does."""
        today = today or datetime.date.today()
        with self._lock:
            found = self._con.execute("SELECT nct_id, start_date, study, countries FROM studies").fetchall()
            links: dict = {}
            for disease_id, nct in self._con.execute("SELECT disease_id, nct_id FROM study_diseases"):
                links.setdefault(nct, []).append(disease_id)
        items = []
        shown_as = {}
        for nct, start, blob, countries in found:
            section = self._open(blob).get("protocolSection") or {}
            status = (section.get("statusModule") or {}).get("overallStatus")
            if status not in SHOWN_STATUSES:
                continue
            shown = (section.get("identificationModule") or {}).get("nctId") or nct
            shown_as[nct] = shown
            phases = (section.get("designModule") or {}).get("phases")
            items.append((nct, start_key(start, today), {
                "nct_id": shown,
                "title": (section.get("identificationModule") or {}).get("briefTitle"),
                "phases": [p for p in phases if isinstance(p, str)] if isinstance(phases, list) else [],
                "countries": list(json.loads(countries)),
                "url": study_url(shown) + CONTACTS_ANCHOR,
                "start_year": _year(start_key(start, today)),
                "status": status}))
        items.sort(key=lambda item: item[0], reverse=True)
        items.sort(key=lambda item: (item[1] is None, -item[1].toordinal() if item[1] else 0))
        items.sort(key=lambda item: SHOWN_STATUSES.index(item[2]["status"]))
        return ([item for _, _, item in items],
                {shown_as[nct]: sorted(ids) for nct, ids in links.items() if nct in shown_as})

    def read_one(self, nct_id: str) -> Optional[dict]:
        """Ticket MCP5-B2a. One study this file holds, or None when that NCT number is not in it.

        The fields are the file's own, nothing added and nothing renamed: nct_id, title (briefTitle),
        overall_status, phases (as stored), start_date, completion_date (the date text of each struct,
        or None when the file has none), countries (sorted, as the file spells them), interventions
        (the intervention names, in the file's order) and disease_ids (the ids study_diseases links,
        sorted). Anything that is not an NCT number of eight digits is not in the file. Raises sqlite3.Error
        or zlib.error if the file is damaged, as for_card does.
        """
        nct = (nct_id or "").strip().upper()
        if _NCT_WHOLE.match(nct) is None:
            return None
        with self._lock:
            row = self._con.execute(
                "SELECT study, countries FROM studies WHERE nct_id = ?", (nct,)).fetchone()
            if row is None:
                return None
            blob, countries = row
            study = self._open(blob)
            disease_ids = [disease for (disease,) in self._con.execute(
                "SELECT disease_id FROM study_diseases WHERE nct_id = ? ORDER BY disease_id", (nct,))]
        section = study.get("protocolSection") or {}
        ident = section.get("identificationModule") or {}
        status = section.get("statusModule") or {}
        design = section.get("designModule") or {}
        arms = section.get("armsInterventionsModule") or {}
        phases = design.get("phases")
        names = []
        for item in arms.get("interventions") or []:
            if isinstance(item, dict) and isinstance(item.get("name"), str) and item["name"].strip():
                names.append(item["name"])
        try:
            loaded = json.loads(countries) if isinstance(countries, str) else list(countries or [])
        except json.JSONDecodeError:
            loaded = []
        title = ident.get("briefTitle")
        overall = status.get("overallStatus")
        return {
            "nct_id": nct,
            "title": title if isinstance(title, str) else None,
            "overall_status": overall if isinstance(overall, str) else None,
            "phases": [phase for phase in phases if isinstance(phase, str)] if isinstance(phases, list) else [],
            "start_date": _kept_date(status, "startDateStruct"),
            "completion_date": _kept_date(status, "completionDateStruct"),
            "countries": sorted(country for country in loaded if isinstance(country, str) and country),
            "interventions": names,
            "disease_ids": [disease for disease in disease_ids if isinstance(disease, str)],
        }

    def sponsors_and_stop_groups(self, nct_ids: Iterable[str]) -> Dict[str, Tuple[Optional[str], Tuple[str, ...]]]:
        """Ticket INT1. NCT number -> (the lead sponsor's name as stored, Open Targets' groups for why it stopped),
        for the ones of these in the file. Read by trial_lines only: no API or MCP answer carries it. A file built
        before register_facts has no sponsor, one built before INT1 has no groups; a file that cannot be read gives
        {}, with a line in the log, and the page is served without these lines."""
        wanted = sorted(set(nct_ids))
        found = {}
        try:
            with self._lock:
                has_facts = any(row[1] == "register_facts" for row in self._con.execute("PRAGMA table_info(studies)"))
                has_groups = bool(self._con.execute("PRAGMA table_info(stop_reasons)").fetchall())
                facts_sql = "register_facts" if has_facts else "NULL"
                for at in range(0, len(wanted), ASK_AT_A_TIME):
                    chunk = wanted[at:at + ASK_AT_A_TIME]
                    marks = ",".join("?" * len(chunk))
                    groups = dict(self._con.execute(
                        f"SELECT nct_id, groups FROM stop_reasons WHERE nct_id IN ({marks})", chunk)) if has_groups else {}
                    for nct, facts in self._con.execute(
                            f"SELECT nct_id, {facts_sql} FROM studies WHERE nct_id IN ({marks})", chunk):
                        found[nct] = (json.loads(facts).get("lead_sponsor") if facts else None,
                                      tuple(json.loads(groups[nct])) if nct in groups else ())
        except (sqlite3.Error, ValueError, TypeError) as error:
            _log.warning("trials file could not be read (%s): serving without sponsors and reasons", error)
            return {}
        return found

    def _open(self, blob: bytes) -> dict:
        opened = zlib.decompressobj(zdict=self._zdict)
        return json.loads(opened.decompress(blob) + opened.flush())

    def _study(self, nct: str) -> dict:
        blob = self._con.execute("SELECT study FROM studies WHERE nct_id = ?", (nct,)).fetchone()[0]
        opened = zlib.decompressobj(zdict=self._zdict)
        return json.loads(opened.decompress(blob) + opened.flush())

    def _read(self, nct: str, names: Sequence[str]) -> Optional[ctgov.Trial]:
        study = self._study(nct)
        first = None
        for name in names or [""]:
            trial = ctgov.read_trial(study, name)
            if trial is None:
                return None
            first = first or trial
            if trial.role != ctgov.ROLE_NOT_STATED:
                return trial
        return first


STUDY_URL = "https://clinicaltrials.gov/study/"
CONTACTS_ANCHOR = "#contacts-and-locations"  # ticket R1: the study page's own section
SEARCH_URL = "https://clinicaltrials.gov/search"
# Ticket 3.41. The EU register's public trial website. Moonlight never reads it;
# the page only links to it, so the address is sent by the API, never written in the page.
EU_REGISTER_URL = "https://euclinicaltrials.eu/"


def study_url(nct_id: str) -> str:
    """Ticket T4. One trial's page on ClinicalTrials.gov."""
    return STUDY_URL + nct_id


def studies_url(disease_name: str, medicine_name: str) -> str:
    """Ticket T4. The register's search for this medicine in this disease."""
    return (SEARCH_URL + "?cond=" + urllib.parse.quote(disease_name or "", safe="")
            + "&intr=" + urllib.parse.quote(medicine_name or "", safe=""))


# The same cut the disease-search file uses: interventional drug or biological.
DISEASE_FILTER = ("AREA[StudyType]INTERVENTIONAL AND "
                  "(AREA[InterventionType]DRUG OR AREA[InterventionType]BIOLOGICAL)")


def condition_search_url(disease_name: str) -> str:
    """Ticket T7. The register's search for a disease whose own trial list
    was too long to store. The words of the filter are the ones the search
    counted, so the link is that search."""
    return (SEARCH_URL + "?cond=" + urllib.parse.quote(disease_name or "", safe="")
            + "&term=" + urllib.parse.quote(DISEASE_FILTER, safe=""))


def _kept_date(status: dict, key: str) -> Optional[str]:
    """The date text of a start or completion struct, or None when the file has none."""
    struct = status.get(key) if isinstance(status, dict) else None
    if isinstance(struct, dict) and isinstance(struct.get("date"), str) and struct["date"]:
        return struct["date"]
    return None


def _year(day: Optional[datetime.date]) -> Optional[int]:
    """Ticket 3.40. The year a trial started, from start_key's answer and
    from nothing else; None when start_key gives no date. Never a guess."""
    return day.year if day is not None else None


def _plain(trial: ctgov.Trial) -> dict:
    """A Trial as plain JSON: the phases as a list, and its page's address."""
    return {**dataclasses.asdict(trial), "phases": list(trial.phases),
            "url": study_url(trial.nct_id)}
