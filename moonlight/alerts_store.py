"""Ticket DOCTOR2. The store of Doctor View's weekly-alert subscribers.

Like the sign-up sheet on the pool noticeboard: a line holds an email address and the departments that
person wants to hear about, and nothing else. Pressing stop rubs the line out at once, and a line that was
never confirmed is rubbed out after 7 days.

Off unless DOCTOR_ALERTS_ENABLED is 1, true, on or yes. While it is off, the five calls below raise
AlertsOff and nothing reaches Firestore.

One subscriber record holds only (field names as kept):
    email          the address, stripped and lower-cased
    departments    the chosen department slugs (from departments.json, DEPARTMENTS_FILE), sorted
    status         "pending" or "confirmed"
    confirm_token  random (secrets.token_urlsafe), single-use: cleared once used; None once confirmed
    stop_token     random, single-use: using it deletes the address
    created        when the first sign-up was made (UTC)
    confirmed      when it was confirmed (UTC), None while pending
Nothing else: no name, no IP address, no browser, no record of opens or clicks.

A confirmed subscriber who signs up for another department gets a second, pending record holding only the new
departments, so nobody can add a department to someone else's address without that person's confirm. When it
is confirmed, its departments join the confirmed record and the pending record is deleted.

The interface DOCTOR3 builds on (module-level, using the Firestore store):
    add_pending(email, departments) -> Pending or None   (None: already confirmed for all of them)
    confirm(token)                  -> Subscriber or None
    stop(token)                     -> bool             (True: every record for that address deleted)
    confirmed_for(department)       -> tuple of Subscriber, by email
    delete_expired()                -> int              (pending records 7 days old or more, deleted)

Firestore: the project, database and location come from the environment (PROJECT_SETTING, DATABASE_SETTING,
LOCATION_SETTING below). Nothing is written into the code and no key is kept in the repo: on Cloud Run the
service's own account signs in. The database's location is checked against LOCATION_SETTING the first time
the store is used; a database somewhere else, or one whose location cannot be read, is refused. Reading the
location needs the permission datastore.databases.get on the service's account (docs/DOCTOR_ALERTS_SETUP.md). Tests use MemoryBackend, never the network.
"""

import datetime
import json
import logging
import os
import pathlib
import re
import secrets
import threading
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable, Dict, Iterable, List, Optional, Tuple


# The department slugs a subscriber can choose: read straight from DOCTOR1a's file, so the store needs no page code.
DEPARTMENTS_FILE = pathlib.Path(__file__).resolve().parent / "departments.json"
SETTING = "DOCTOR_ALERTS_ENABLED"
PROJECT_SETTING = "DOCTOR_ALERTS_FIRESTORE_PROJECT"
DATABASE_SETTING = "DOCTOR_ALERTS_FIRESTORE_DATABASE"
LOCATION_SETTING = "DOCTOR_ALERTS_FIRESTORE_LOCATION"
COLLECTION = "doctor_alerts"

PENDING, CONFIRMED = "pending", "confirmed"
FIELDS = ("email", "departments", "status", "confirm_token", "stop_token", "created", "confirmed")
UNCONFIRMED_DAYS = 7
EMAIL_LIMIT = 254
_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
_RETRIES = 3

_log = logging.getLogger(__name__)


def enabled() -> bool:
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


class AlertsOff(RuntimeError):
    """DOCTOR_ALERTS_ENABLED is off: the store is not used."""


class StoreUnavailable(Exception):
    """Firestore could not be reached, a setting is missing, or the database is not where the setting says."""


class BadSignup(ValueError):
    """An address or a department slug the store will not keep."""


@dataclass(frozen=True)
class Subscriber:
    email: str
    departments: Tuple[str, ...]
    status: str
    stop_token: str
    created: datetime.datetime
    confirmed: Optional[datetime.datetime]


@dataclass(frozen=True)
class Pending:
    """What add_pending hands back: the tokens for the confirm email's links."""
    email: str
    departments: Tuple[str, ...]
    confirm_token: str
    stop_token: str


@dataclass(frozen=True)
class Record:
    """One stored document as read: its id, its fields and a version for a safe write back."""
    id: str
    data: dict
    version: object


# ----------------------------------------------------------------- backends

class MemoryBackend:
    """The store in a dictionary: the fake for tests, and nothing else."""

    def __init__(self):
        self.docs: Dict[str, dict] = {}
        self._versions: Dict[str, int] = {}
        self._lock = threading.Lock()
        self._next = 0

    def _record(self, doc_id: str) -> Record:
        return Record(doc_id, dict(self.docs[doc_id]), self._versions[doc_id])

    def find(self, field: str, value) -> List[Record]:
        with self._lock:
            return [self._record(i) for i, d in sorted(self.docs.items()) if d.get(field) == value]

    def find_containing(self, field: str, value) -> List[Record]:
        with self._lock:
            return [self._record(i) for i, d in sorted(self.docs.items()) if value in (d.get(field) or ())]

    def add(self, data: dict) -> str:
        with self._lock:
            self._next += 1
            doc_id = f"doc{self._next:06d}"
            self.docs[doc_id] = dict(data)
            self._versions[doc_id] = 1
            return doc_id

    def replace(self, record: Record, data: dict) -> bool:
        with self._lock:
            if self._versions.get(record.id) != record.version:
                return False
            self.docs[record.id] = dict(data)
            self._versions[record.id] += 1
            return True

    def delete(self, doc_id: str) -> None:
        with self._lock:
            self.docs.pop(doc_id, None)
            self._versions.pop(doc_id, None)


class FirestoreBackend:
    """The real store: one Firestore collection, COLLECTION. A write back only lands if the document has not
    changed since it was read (Firestore's last-update-time precondition), so a token is used once."""

    def __init__(self, client):
        self._client = client
        self._collection = client.collection(COLLECTION)

    @staticmethod
    def _records(snapshots) -> List[Record]:
        return [Record(s.id, s.to_dict() or {}, s.update_time) for s in snapshots]

    def find(self, field: str, value) -> List[Record]:
        from google.cloud.firestore_v1.base_query import FieldFilter
        return self._records(self._collection.where(filter=FieldFilter(field, "==", value)).stream())

    def find_containing(self, field: str, value) -> List[Record]:
        from google.cloud.firestore_v1.base_query import FieldFilter
        return self._records(self._collection.where(filter=FieldFilter(field, "array_contains", value)).stream())

    def add(self, data: dict) -> str:
        _, ref = self._collection.add(data)
        return ref.id

    def replace(self, record: Record, data: dict) -> bool:
        from google.api_core import exceptions
        option = self._client.write_option(last_update_time=record.version)
        try:
            self._collection.document(record.id).update(data, option=option)
        except (exceptions.FailedPrecondition, exceptions.NotFound):
            return False
        return True

    def delete(self, doc_id: str) -> None:
        self._collection.document(doc_id).delete()


# -------------------------------------------------------------------- store

def _now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def _token() -> str:
    return secrets.token_urlsafe(32)


@lru_cache(maxsize=1)
def department_slugs() -> frozenset:
    data = json.loads(DEPARTMENTS_FILE.read_text(encoding="utf-8"))
    return frozenset(d["slug"] for d in data["departments"])


def clean_email(email) -> str:
    """The address as kept: stripped and lower-cased. Raises BadSignup if it does not look like one."""
    if not isinstance(email, str):
        raise BadSignup("email")
    address = email.strip().lower()
    if len(address) > EMAIL_LIMIT or not _EMAIL.fullmatch(address) or any(ord(c) < 32 or c == "\x7f" for c in address):
        raise BadSignup("email")
    return address


def clean_departments(slugs) -> Tuple[str, ...]:
    """The slugs as kept: known department slugs only, each once, sorted. Raises BadSignup otherwise."""
    if isinstance(slugs, str) or not isinstance(slugs, Iterable):
        raise BadSignup("departments")
    found = set()
    for slug in slugs:
        if not isinstance(slug, str) or slug not in department_slugs():
            raise BadSignup("departments")
        found.add(slug)
    if not found:
        raise BadSignup("departments")
    return tuple(sorted(found))


def _subscriber(data: dict) -> Subscriber:
    return Subscriber(data["email"], tuple(data["departments"]), data["status"], data["stop_token"],
                      data["created"], data.get("confirmed"))


class AlertsStore:
    """The five calls, over any backend. The clock is a function so tests can move time."""

    def __init__(self, backend, clock: Callable[[], datetime.datetime] = _now,
                 token: Callable[[], str] = _token):
        self._backend = backend
        self._clock = clock
        self._token = token

    def _expired(self, data: dict, now: datetime.datetime) -> bool:
        return data.get("status") == PENDING and now - data["created"] >= datetime.timedelta(days=UNCONFIRMED_DAYS)

    def _split(self, email: str):
        """The address's confirmed record (or None) and its pending records."""
        rows = self._backend.find("email", email)
        confirmed = [r for r in rows if r.data.get("status") == CONFIRMED]
        return (confirmed[0] if confirmed else None), [r for r in rows if r.data.get("status") == PENDING]

    def add_pending(self, email, departments) -> Optional[Pending]:
        """A sign-up. Keeps a pending record and hands back the tokens for the confirm email.
        None when the address is already confirmed for every department asked: send nothing.
        A second sign-up before the confirm joins its departments to the pending record and makes a new
        confirm token (the old one stops working); the 7 days still count from the first sign-up."""
        address, asked = clean_email(email), clean_departments(departments)
        now = self._clock()
        for _ in range(_RETRIES):
            confirmed, pending = self._split(address)
            have = set(confirmed.data["departments"]) if confirmed else set()
            new = tuple(sorted(set(asked) - have))
            if not new:
                return None
            live = [p for p in pending if not self._expired(p.data, now)]
            if not live:
                data = {"email": address, "departments": list(new), "status": PENDING,
                        "confirm_token": self._token(), "stop_token": self._token(),
                        "created": now, "confirmed": None}
                self._backend.add(data)
                return Pending(address, new, data["confirm_token"], data["stop_token"])
            record = live[0]
            data = dict(record.data)
            data["departments"] = sorted((set(data["departments"]) | set(new)) - have)
            data["confirm_token"] = self._token()
            if self._backend.replace(record, data):
                return Pending(address, tuple(data["departments"]), data["confirm_token"], data["stop_token"])
        raise StoreUnavailable("busy")

    def confirm(self, token) -> Optional[Subscriber]:
        """Uses a confirm token once. The confirmed subscriber, or None for an unknown, used or expired token."""
        if not isinstance(token, str) or not token:
            return None
        now = self._clock()
        rows = [r for r in self._backend.find("confirm_token", token) if r.data.get("status") == PENDING]
        if not rows:
            return None
        record = rows[0]
        if self._expired(record.data, now):
            self._backend.delete(record.id)
            return None
        confirmed, _ = self._split(record.data["email"])
        if confirmed is None:
            data = dict(record.data, status=CONFIRMED, confirm_token=None, confirmed=now)
            return _subscriber(data) if self._backend.replace(record, data) else None
        # Already confirmed for other departments: use the token up first, then the new departments join
        # that record and the pending record goes.
        if not self._backend.replace(record, dict(record.data, confirm_token=None)):
            return None
        for _ in range(_RETRIES):
            if confirmed is None:
                return None
            data = dict(confirmed.data)
            data["departments"] = sorted(set(data["departments"]) | set(record.data["departments"]))
            if self._backend.replace(confirmed, data):
                self._backend.delete(record.id)
                return _subscriber(data)
            confirmed, _ = self._split(record.data["email"])
        raise StoreUnavailable("busy")

    def stop(self, token) -> bool:
        """Uses a stop token: every record for that address is deleted at once. False for an unknown token."""
        if not isinstance(token, str) or not token:
            return False
        rows = self._backend.find("stop_token", token)
        if not rows:
            return False
        for record in self._backend.find("email", rows[0].data["email"]):
            self._backend.delete(record.id)
        return True

    def confirmed_for(self, department) -> Tuple[Subscriber, ...]:
        """Every confirmed subscriber who chose this department, by email."""
        (slug,) = clean_departments([department])
        rows = [r for r in self._backend.find_containing("departments", slug) if r.data.get("status") == CONFIRMED]
        return tuple(sorted((_subscriber(r.data) for r in rows), key=lambda s: s.email))

    def delete_expired(self) -> int:
        """Deletes every pending record 7 days old or more. How many it deleted."""
        now = self._clock()
        gone = 0
        for record in self._backend.find("status", PENDING):
            if self._expired(record.data, now):
                self._backend.delete(record.id)
                gone += 1
        return gone


# ------------------------------------------------------------ the real store

_store: Optional[AlertsStore] = None
_store_lock = threading.Lock()


@dataclass(frozen=True)
class Settings:
    project: str
    database: str
    location: str


def settings() -> Settings:
    """The three Firestore settings from the environment. Raises StoreUnavailable naming a missing one."""
    found = {}
    for name in (PROJECT_SETTING, DATABASE_SETTING, LOCATION_SETTING):
        value = os.environ.get(name, "").strip()
        if not value:
            raise StoreUnavailable(f"{name} is not set")
        found[name] = value
    return Settings(found[PROJECT_SETTING], found[DATABASE_SETTING], found[LOCATION_SETTING])


def _database_location(chosen: Settings) -> Optional[str]:
    """The database's own location, from Firestore's admin API. None if it cannot be read. Tests replace this."""
    try:
        from google.cloud import firestore_admin_v1
        admin = firestore_admin_v1.FirestoreAdminClient()
        return admin.get_database(name=f"projects/{chosen.project}/databases/{chosen.database}").location_id
    except Exception as problem:
        _log.warning("Alerts store: database location not checked (%s).", type(problem).__name__)
        return None


def _get_client(chosen: Settings):
    """The Firestore client for the alerts database. Tests replace this function."""
    try:
        from google.cloud import firestore
        return firestore.Client(project=chosen.project, database=chosen.database)
    except Exception as problem:  # no package, no credentials
        raise StoreUnavailable(type(problem).__name__) from None


def store() -> AlertsStore:
    """The Firestore store, made once. Raises AlertsOff while DOCTOR_ALERTS_ENABLED is off."""
    global _store
    if not enabled():
        raise AlertsOff(SETTING)
    with _store_lock:
        if _store is None:
            chosen = settings()
            where = _database_location(chosen)
            if where is None:  # not read: refuse rather than use a database whose location is unknown
                _log.warning("Alerts store refused: the database's location could not be read.")
                raise StoreUnavailable("location")
            if where.lower() != chosen.location.lower():
                _log.warning("Alerts store refused: the database is not in %s.", LOCATION_SETTING)
                raise StoreUnavailable("location")
            _store = AlertsStore(FirestoreBackend(_get_client(chosen)))
        return _store


def add_pending(email, departments) -> Optional[Pending]:
    return store().add_pending(email, departments)


def confirm(token) -> Optional[Subscriber]:
    return store().confirm(token)


def stop(token) -> bool:
    return store().stop(token)


def confirmed_for(department) -> Tuple[Subscriber, ...]:
    return store().confirmed_for(department)


def delete_expired() -> int:
    return store().delete_expired()
