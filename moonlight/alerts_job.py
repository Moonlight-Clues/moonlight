"""Ticket DOCTOR3. The weekly alerts job: one email per department to each confirmed subscriber of it, with that
week's newly listed approvals and newly recruiting trials, and DOCTOR2's delete_expired. With --expire-only
(ticket DOCTOR3b) it runs delete_expired alone: the daily clean-up.

Run it with: python -m moonlight.alerts_job
It is made to be started by Cloud Scheduler (for example as a Cloud Run job) after the weekly trials file is
live. No schedule is set here. It sends nothing unless DOCTOR_ALERTS_ENABLED is on, and it needs Doctor View's
files (DOCTOR_VIEW_ENABLED, pages.sqlite and the Open Targets copy).

What "new this week" means. Moonlight's files say what is approved and what is recruiting now; they keep no
date of when a medicine was first listed or a trial started recruiting. So each week the job keeps, for each
department, a short list of what it saw: for every disease in the department, the ids of its main Approved
medicines (the disease page's Approved tile, approved_main) and the NCT numbers of its recruiting trials (the
department page's Trials recruiting count, by invitation left out). Next week, anything in a disease's lists that
was not there before is new. That list is the ledger. It holds ids only, never an address.

    - The first run for a department keeps its list and sends nothing (otherwise everything would be "new").
    - A disease new to a department is kept but not reported that week, for the same reason.
    - With no trials file in use (missing, or checked more than 14 days ago), no trial is reported and last
      week's trial lists are kept as they were.
    - A department already done this ISO week is skipped, so a second run in the same week sends nothing twice.
    - A week with nothing new sends nothing.
    - A mail that fails is counted in the report and not retried; the ledger still moves on, so a rerun never
      sends a second copy to everyone else.
"""

import dataclasses
import datetime
import json
import logging
import sys
import threading
from typing import Dict, Iterable, List, Mapping, Optional, Protocol, Sequence, Tuple

from moonlight import alerts, alerts_mail, alerts_store, doctor_view, trials_page

_log = logging.getLogger(__name__)

LEDGER_COLLECTION = "doctor_alert_weeks"  # beside DOCTOR2's doctor_alerts, in the same database

# disease id -> (approved medicine ids, recruiting NCT numbers or None when no trials file is in use)
State = Dict[str, Tuple[frozenset, Optional[frozenset]]]


def week_of(day: datetime.date) -> str:
    year, week, _ = day.isocalendar()
    return f"{year}-W{week:02d}"


# ---------------------------------------------------------------- what the site shows now

@dataclasses.dataclass(frozen=True)
class Medicine:
    id: str
    name: str


def main_approved(facts: dict) -> Tuple[Medicine, ...]:
    """The disease page's main Approved list, counted as scripts/build_pages.py counts approved_main: the approved
    cards less the wrong-approvals box, the no-regulator box and (ticket SAFE8) the supporting box."""
    wrong = set(facts.get("wrong_approvals_box") or [])
    no_record = set(facts.get("no_regulator_box") or []) | set(facts.get("supporting_box") or [])
    found = []
    for card in facts.get("approved") or []:
        cid = card.get("id")
        if not cid or cid in wrong or cid in no_record:
            continue
        found.append(Medicine(cid, card.get("medicine") or card.get("name") or cid))
    return tuple(found)


def approved_of(pages, ids: Iterable[str]) -> Dict[str, Tuple[Medicine, ...]]:
    """disease id -> its main Approved medicines, from pages.sqlite (disease_page.Pages)."""
    wanted = sorted(set(ids))
    found: Dict[str, Tuple[Medicine, ...]] = {}
    for at in range(0, len(wanted), 500):
        part = wanted[at:at + 500]
        marks = ",".join("?" * len(part))
        for row in pages._all(f"select id, facts from page where id in ({marks})", tuple(part)):
            found[row["id"]] = main_approved(json.loads(row["facts"]))
    return found


def recruiting_of(index: Optional[trials_page.Index]) -> Optional[Dict[str, Tuple[trials_page.Row, ...]]]:
    """disease id -> its recruiting trials (by invitation left out), as the department pages count them; None
    with no trials index."""
    if index is None:
        return None
    return {d: tuple(index.rows[at] for at in ats if not index.rows[at].invited) for d, ats in index.by_disease.items()}


# ---------------------------------------------------------------- the ledger

class Ledger(Protocol):
    def get(self, department: str) -> Optional[dict]: ...
    def put(self, department: str, entry: dict) -> None: ...


class FirestoreLedger:
    """One small document per department in LEDGER_COLLECTION: the week it was done and the medicine and trial ids
    it saw, nothing about any person. It lives in DOCTOR2's alerts database: the same project and database settings
    (DOCTOR_ALERTS_FIRESTORE_PROJECT and _DATABASE), and the service's own account signs in."""

    def __init__(self, client=None):
        self._client = client
        self._lock = threading.Lock()

    def _collection(self):
        with self._lock:
            if self._client is None:
                from google.cloud import firestore
                chosen = alerts_store.settings()
                self._client = firestore.Client(project=chosen.project, database=chosen.database)
        return self._client.collection(LEDGER_COLLECTION)

    def get(self, department: str) -> Optional[dict]:
        doc = self._collection().document(department).get()
        return doc.to_dict() if doc.exists else None

    def put(self, department: str, entry: dict) -> None:
        self._collection().document(department).set(entry)


def _entry(week: str, state: State, previous: Optional[dict]) -> dict:
    old = (previous or {}).get("diseases") or {}
    diseases = {}
    for disease_id, (approved, trials) in sorted(state.items()):
        kept_trials = sorted(trials) if trials is not None else list((old.get(disease_id) or {}).get("t") or [])
        diseases[disease_id] = {"a": sorted(approved), "t": kept_trials}
    return {"week": week, "diseases": diseases}


# ---------------------------------------------------------------- one department's week

def week_for(page: doctor_view.DepartmentPage, previous: Optional[dict],
             approved: Mapping[str, Tuple[Medicine, ...]],
             recruiting: Optional[Mapping[str, Tuple[trials_page.Row, ...]]]) -> Tuple[alerts.Week, State]:
    """What is new in this department since the ledger's entry, and what it shows now."""
    old = (previous or {}).get("diseases") or {}
    state: State = {}
    new_a: List[alerts.NewApproval] = []
    new_t: List[alerts.NewTrial] = []
    for disease in page.diseases:  # A to Z
        meds = approved.get(disease.id, ())
        rows = recruiting.get(disease.id, ()) if recruiting is not None else None
        state[disease.id] = (frozenset(m.id for m in meds), frozenset(r.nct for r in rows if not r.invited) if rows is not None else None)
        was = old.get(disease.id)
        if previous is None or was is None:
            continue
        seen_a = set(was.get("a") or [])
        for med in sorted(meds, key=lambda m: (m.name.casefold(), m.id)):
            if med.id not in seen_a:
                new_a.append(alerts.NewApproval(med.name, disease.name, disease.slug))
        if rows is not None:
            seen_t = set(was.get("t") or [])
            for row in rows:  # the trials index's own order: newest start first
                if row.nct not in seen_t and not row.invited:
                    new_t.append(alerts.NewTrial(row.nct, row.title or row.nct, row.url, disease.name, disease.slug))
    return alerts.Week(page.slug, page.name, tuple(new_a), tuple(new_t)), state


# ---------------------------------------------------------------- the run

@dataclasses.dataclass
class Report:
    week: str
    expired_deleted: int = 0
    baselines: List[str] = dataclasses.field(default_factory=list)       # departments seen for the first time
    already_done: List[str] = dataclasses.field(default_factory=list)
    quiet: List[str] = dataclasses.field(default_factory=list)           # nothing new: no email
    sent: Dict[str, int] = dataclasses.field(default_factory=dict)       # department -> emails sent
    failed: Dict[str, int] = dataclasses.field(default_factory=dict)     # department -> emails not sent
    new: Dict[str, Tuple[int, int]] = dataclasses.field(default_factory=dict)  # department -> (approvals, trials)

    def lines(self) -> List[str]:
        out = [f"week {self.week}", f"expired sign-ups deleted: {self.expired_deleted}"]
        for name, items in (("first run (kept, nothing sent)", self.baselines), ("already done this week",
                            self.already_done), ("nothing new", self.quiet)):
            if items:
                out.append(f"{name}: {', '.join(items)}")
        for slug, (a, t) in self.new.items():
            out.append(f"{slug}: {a} approvals, {t} trials new; sent {self.sent.get(slug, 0)}, "
                       f"failed {self.failed.get(slug, 0)}")
        return out


def run_weekly(view: doctor_view.View, approved: Mapping[str, Tuple[Medicine, ...]],
               recruiting: Optional[Mapping[str, Tuple[trials_page.Row, ...]]], store: alerts.Store,
               mailer: alerts_mail.Mailer, ledger: Ledger, today: datetime.date,
               order: Optional[Sequence[str]] = None) -> Report:
    week = week_of(today)
    report = Report(week)
    report.expired_deleted = int(store.delete_expired() or 0)
    for slug in (order or list(view.pages)):
        page = view.page(slug)
        if page is None:
            continue
        previous = ledger.get(slug)
        if previous is not None and previous.get("week") == week:
            report.already_done.append(slug)
            continue
        this_week, state = week_for(page, previous, approved, recruiting)
        if previous is None:
            report.baselines.append(slug)
        elif this_week.empty:
            report.quiet.append(slug)
        else:
            report.new[slug] = (len(this_week.approvals), len(this_week.trials))
            sent = failed = 0
            for subscriber in store.confirmed_for(slug):
                try:
                    mailer.send(alerts.weekly_message(subscriber.email, subscriber.stop_token, this_week))
                    sent += 1
                except Exception as problem:  # never log the address
                    _log.warning("Weekly alert not sent (%s): %s.", slug, type(problem).__name__)
                    failed += 1
            report.sent[slug], report.failed[slug] = sent, failed
        ledger.put(slug, _entry(week, state, previous))
    return report


EXPIRE_ONLY = "--expire-only"


def expire_only(store: alerts.Store) -> int:
    """Ticket DOCTOR3b: the daily clean-up. DOCTOR2's delete_expired and nothing else: no mail, no ledger, no
    site files. How many unconfirmed records it deleted."""
    return int(store.delete_expired() or 0)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Opens the site's own files, DOCTOR2's store, Resend and the ledger, and runs one week.
    With --expire-only (ticket DOCTOR3b, the daily run): delete_expired and nothing else."""
    logging.basicConfig(level=logging.INFO)
    args = list(sys.argv[1:] if argv is None else argv)
    unknown = [a for a in args if a != EXPIRE_ONLY]
    if unknown:
        print(f"Unknown argument: {unknown[0]}. The only one is {EXPIRE_ONLY}.")
        return 2
    if not alerts_mail.enabled():
        print("DOCTOR_ALERTS_ENABLED is off: nothing sent." if EXPIRE_ONLY not in args
              else "DOCTOR_ALERTS_ENABLED is off: nothing deleted.")
        return 0
    if EXPIRE_ONLY in args:
        print(f"Unconfirmed sign-ups deleted: {expire_only(alerts.store())}")
        return 0
    from moonlight import api, disease_page, ot_copy, trials
    today = datetime.date.today()
    pages, copy = disease_page.Pages.open(), ot_copy.current()
    file = trials.Trials.open()
    index = (trials_page.index_for(file, today, api.RECRUITING_USE_BY_DAYS, api.read_hidden_trials())
             if file is not None else None)
    view = doctor_view.current(pages, copy, index)
    if view is None:
        print("Doctor View is off, or pages.sqlite or the copy is missing: nothing sent.")
        return 1
    listed = {d.id for page in view.pages.values() for d in page.diseases}
    report = run_weekly(view, approved_of(pages, listed), recruiting_of(index), alerts.store(), alerts.mailer(),
                        FirestoreLedger(), today, [slug for slug, _, _ in view.index.departments])
    print("\n".join(report.lines()))
    return 1 if any(report.failed.values()) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
