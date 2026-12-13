"""Ticket DOCTOR2. Doctor View's alerts store and the privacy page's Alerts section.

Behind DOCTOR_ALERTS_ENABLED (off). A subscriber holds only: email, chosen department slugs, status (pending or
confirmed), confirm and stop tokens (random, single-use), created and confirmed dates. Unconfirmed sign-ups are
deleted after 7 days; stop deletes the address at once. The interface for DOCTOR3: add_pending, confirm, stop,
confirmed_for(department), delete_expired.

Every test uses the fake store (MemoryBackend) or a fake Firestore client: no network.
"""

import datetime
import pathlib

import pytest
from fastapi.testclient import TestClient

from moonlight import alerts_privacy, alerts_store, api, privacy_page
from moonlight.alerts_store import (AlertsStore, BadSignup, CONFIRMED, MemoryBackend, PENDING, Record,
                                    StoreUnavailable)

ROOT = pathlib.Path(__file__).resolve().parent.parent
ON = alerts_store.SETTING
START = datetime.datetime(2026, 12, 13, 10, 0, tzinfo=datetime.timezone.utc)
# Shreshth's signed words (13 Dec 2026, PR 482), pinned exactly.
WORDS = ("Moonlight keeps only your email address and the departments you chose, and sends the alerts through "
         "Resend. An unconfirmed address is deleted after 7 days, and pressing stop deletes yours at once. "
         "Your address is never used for anything else.")


class Clock:
    def __init__(self):
        self.now = START

    def __call__(self):
        return self.now

    def days(self, n):
        self.now += datetime.timedelta(days=n)


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def backend():
    return MemoryBackend()


@pytest.fixture
def store(backend, clock):
    return AlertsStore(backend, clock=clock)


def _records(backend):
    return list(backend.docs.values())


# ------------------------------------------------------------------ the switch

def test_off_by_default_and_nothing_reaches_firestore(monkeypatch):
    monkeypatch.delenv(ON, raising=False)
    monkeypatch.setattr(alerts_store, "_store", None)

    def no(*_a, **_k):
        raise AssertionError("Firestore reached while the switch is off")

    monkeypatch.setattr(alerts_store, "_get_client", no)
    monkeypatch.setattr(alerts_store, "_database_location", no)
    assert not alerts_store.enabled()
    calls = [lambda: alerts_store.add_pending("a@example.org", ["cardiology"]),
             lambda: alerts_store.confirm("x"), lambda: alerts_store.stop("x"),
             lambda: alerts_store.confirmed_for("cardiology"), alerts_store.delete_expired]
    for call in calls:
        with pytest.raises(alerts_store.AlertsOff):
            call()


@pytest.mark.parametrize("value,on", [("1", True), ("true", True), ("ON", True), ("yes", True),
                                      ("0", False), ("", False), ("no", False)])
def test_switch_words(monkeypatch, value, on):
    monkeypatch.setenv(ON, value)
    assert alerts_store.enabled() is on


# ------------------------------------------------------------- what is kept

def test_a_sign_up_keeps_only_the_listed_fields(store, backend):
    pending = store.add_pending("  Doctor@Example.ORG ", ["neurology", "cardiology", "cardiology"])
    (kept,) = _records(backend)
    assert set(kept) == set(alerts_store.FIELDS)
    assert kept["email"] == "doctor@example.org"
    assert kept["departments"] == ["cardiology", "neurology"]
    assert kept["status"] == PENDING
    assert kept["created"] == START and kept["confirmed"] is None
    assert kept["confirm_token"] == pending.confirm_token and kept["stop_token"] == pending.stop_token
    assert pending.departments == ("cardiology", "neurology") and pending.email == "doctor@example.org"


def test_tokens_are_random_and_long(store):
    seen = set()
    for n in range(20):
        p = store.add_pending(f"p{n}@example.org", ["cardiology"])
        assert len(p.confirm_token) >= 40 and len(p.stop_token) >= 40
        seen |= {p.confirm_token, p.stop_token}
    assert len(seen) == 40


@pytest.mark.parametrize("email", ["", "no-at-sign", "a@b", "a b@example.org", "a\x01b@example.org", "a@exa\nmple.org",
                                   "x" * 250 + "@example.org", None, 7])
def test_a_bad_address_is_refused(store, backend, email):
    with pytest.raises(BadSignup):
        store.add_pending(email, ["cardiology"])
    assert backend.docs == {}


@pytest.mark.parametrize("slugs", [[], ["emergency"], "cardiology", None, ["cardiology", 3]])
def test_an_unknown_department_is_refused(store, backend, slugs):
    with pytest.raises(BadSignup):
        store.add_pending("a@example.org", slugs)
    assert backend.docs == {}
    with pytest.raises(BadSignup):
        store.confirmed_for("emergency")


# ---------------------------------------------------------------- confirming

def test_confirm_is_single_use(store, backend, clock):
    pending = store.add_pending("a@example.org", ["cardiology"])
    clock.days(1)
    who = store.confirm(pending.confirm_token)
    assert who.email == "a@example.org" and who.status == CONFIRMED
    assert who.departments == ("cardiology",) and who.confirmed == clock.now and who.created == START
    (kept,) = _records(backend)
    assert kept["status"] == CONFIRMED and kept["confirm_token"] is None and kept["confirmed"] == clock.now
    assert store.confirm(pending.confirm_token) is None
    assert store.confirm("") is None and store.confirm(None) is None and store.confirm("nope") is None


def test_only_confirmed_subscribers_are_listed(store):
    a = store.add_pending("a@example.org", ["cardiology", "oncology"])
    store.add_pending("b@example.org", ["cardiology"])  # never confirmed
    c = store.add_pending("c@example.org", ["oncology"])
    store.confirm(a.confirm_token)
    store.confirm(c.confirm_token)
    assert [s.email for s in store.confirmed_for("cardiology")] == ["a@example.org"]
    assert [s.email for s in store.confirmed_for("oncology")] == ["a@example.org", "c@example.org"]
    assert store.confirmed_for("neurology") == ()
    assert store.confirmed_for("cardiology")[0].stop_token == a.stop_token


def test_signing_up_again_before_confirming_joins_and_renews_the_token(store, backend, clock):
    first = store.add_pending("a@example.org", ["cardiology"])
    clock.days(3)
    second = store.add_pending("A@example.org", ["neurology"])
    assert len(backend.docs) == 1
    assert second.departments == ("cardiology", "neurology")
    assert second.stop_token == first.stop_token and second.confirm_token != first.confirm_token
    assert store.confirm(first.confirm_token) is None  # the old token stopped working
    (kept,) = _records(backend)
    assert kept["created"] == START  # the 7 days count from the first sign-up
    assert store.confirm(second.confirm_token).departments == ("cardiology", "neurology")


def test_already_confirmed_for_every_department_sends_nothing(store, backend):
    p = store.add_pending("a@example.org", ["cardiology", "oncology"])
    store.confirm(p.confirm_token)
    assert store.add_pending("a@example.org", ["oncology"]) is None
    assert len(backend.docs) == 1


def test_a_new_department_for_a_confirmed_address_waits_for_its_own_confirm(store, backend, clock):
    p = store.add_pending("a@example.org", ["cardiology"])
    store.confirm(p.confirm_token)
    extra = store.add_pending("a@example.org", ["cardiology", "neurology"])
    assert extra.departments == ("neurology",)
    assert len(backend.docs) == 2
    assert store.confirmed_for("neurology") == ()  # nobody can add a department to someone else's address
    assert [s.departments for s in store.confirmed_for("cardiology")] == [("cardiology",)]
    clock.days(2)
    who = store.confirm(extra.confirm_token)
    assert who.departments == ("cardiology", "neurology") and who.stop_token == p.stop_token
    (kept,) = _records(backend)
    assert kept["departments"] == ["cardiology", "neurology"] and kept["confirmed"] == START
    assert store.confirm(extra.confirm_token) is None
    assert [s.email for s in store.confirmed_for("neurology")] == ["a@example.org"]


def test_a_token_used_twice_at_once_confirms_once(store, backend):
    p = store.add_pending("a@example.org", ["cardiology"])
    (record,) = backend.find("confirm_token", p.confirm_token)
    assert store.confirm(p.confirm_token) is not None
    # A second request that read the record before the first wrote it back.
    assert backend.replace(record, dict(record.data, status=CONFIRMED)) is False


# ------------------------------------------------------------- seven days

def test_unconfirmed_sign_ups_are_deleted_after_seven_days(store, backend, clock):
    kept = store.add_pending("kept@example.org", ["cardiology"])
    store.confirm(kept.confirm_token)
    store.add_pending("late@example.org", ["cardiology"])
    clock.days(6)
    assert store.delete_expired() == 0
    clock.now += datetime.timedelta(hours=23, minutes=59)
    assert store.delete_expired() == 0
    clock.now += datetime.timedelta(minutes=1)
    assert store.delete_expired() == 1
    assert [d["email"] for d in _records(backend)] == ["kept@example.org"]
    assert store.delete_expired() == 0


def test_a_confirm_after_seven_days_fails_and_deletes(store, backend, clock):
    p = store.add_pending("a@example.org", ["cardiology"])
    clock.days(7)
    assert store.confirm(p.confirm_token) is None
    assert backend.docs == {}


def test_a_new_sign_up_after_the_old_one_expired_starts_fresh(store, backend, clock):
    old = store.add_pending("a@example.org", ["cardiology"])
    clock.days(8)
    new = store.add_pending("a@example.org", ["neurology"])
    assert new.departments == ("neurology",) and new.stop_token != old.stop_token
    assert store.delete_expired() == 1
    (kept,) = _records(backend)
    assert kept["created"] == clock.now and kept["departments"] == ["neurology"]


# ------------------------------------------------------------------- stop

def test_stop_deletes_the_address_at_once(store, backend):
    a = store.add_pending("a@example.org", ["cardiology"])
    store.confirm(a.confirm_token)
    store.add_pending("a@example.org", ["neurology"])  # a pending extra record too
    b = store.add_pending("b@example.org", ["cardiology"])
    store.confirm(b.confirm_token)
    assert store.stop(a.stop_token) is True
    assert [d["email"] for d in _records(backend)] == ["b@example.org"]
    assert store.stop(a.stop_token) is False  # single-use: nothing left to stop
    assert store.stop("") is False and store.stop(None) is False and store.stop("nope") is False


def test_stop_works_before_confirming(store, backend):
    p = store.add_pending("a@example.org", ["cardiology"])
    assert store.stop(p.stop_token) is True
    assert backend.docs == {}
    assert store.confirm(p.confirm_token) is None


# ------------------------------------------------------- the real store's setup

def _env(monkeypatch, location="asia-south1"):
    monkeypatch.setenv(ON, "1")
    monkeypatch.setenv(alerts_store.PROJECT_SETTING, "a-project")
    monkeypatch.setenv(alerts_store.DATABASE_SETTING, "a-database")
    monkeypatch.setenv(alerts_store.LOCATION_SETTING, location)
    monkeypatch.setattr(alerts_store, "_store", None)


@pytest.mark.parametrize("missing", [alerts_store.PROJECT_SETTING, alerts_store.DATABASE_SETTING,
                                     alerts_store.LOCATION_SETTING])
def test_each_setting_comes_from_the_environment(monkeypatch, missing):
    _env(monkeypatch)
    monkeypatch.delenv(missing)
    monkeypatch.setattr(alerts_store, "_get_client", lambda chosen: pytest.fail("client made"))
    with pytest.raises(StoreUnavailable, match=missing):
        alerts_store.confirmed_for("cardiology")


def test_the_module_calls_use_the_settings_from_the_environment(monkeypatch):
    _env(monkeypatch)
    seen = {}
    monkeypatch.setattr(alerts_store, "_database_location", lambda chosen: "ASIA-SOUTH1")

    def client(chosen):
        seen["settings"] = chosen
        return "client"

    monkeypatch.setattr(alerts_store, "_get_client", client)
    monkeypatch.setattr(alerts_store, "FirestoreBackend", lambda c: MemoryBackend())
    p = alerts_store.add_pending("a@example.org", ["cardiology"])
    assert alerts_store.confirm(p.confirm_token).email == "a@example.org"
    assert [s.email for s in alerts_store.confirmed_for("cardiology")] == ["a@example.org"]
    assert alerts_store.delete_expired() == 0
    assert alerts_store.stop(p.stop_token) is True
    assert seen["settings"] == alerts_store.Settings("a-project", "a-database", "asia-south1")


def test_a_database_in_another_location_is_refused(monkeypatch):
    _env(monkeypatch)
    monkeypatch.setattr(alerts_store, "_database_location", lambda chosen: "us-central1")
    monkeypatch.setattr(alerts_store, "_get_client", lambda chosen: pytest.fail("client made"))
    with pytest.raises(StoreUnavailable, match="location"):
        alerts_store.add_pending("a@example.org", ["cardiology"])


def test_a_database_whose_location_cannot_be_read_is_refused(monkeypatch):
    _env(monkeypatch)
    monkeypatch.setattr(alerts_store, "_database_location", lambda chosen: None)
    monkeypatch.setattr(alerts_store, "_get_client", lambda chosen: pytest.fail("client made"))
    with pytest.raises(StoreUnavailable, match="location"):
        alerts_store.add_pending("a@example.org", ["cardiology"])
    assert alerts_store._store is None  # nothing kept: the next call checks again


def test_nothing_hard_coded_and_no_keys():
    source = (ROOT / "moonlight" / "alerts_store.py").read_text(encoding="utf-8")
    for word in ("gen-lang-client", "asia-south1", "api_key", "private_key", "credentials.json"):
        assert word not in source, word


def test_firestore_backend_writes_back_only_if_unchanged(monkeypatch):
    from google.api_core import exceptions
    calls = []

    class Doc:
        def __init__(self, doc_id):
            self.id = doc_id

        def update(self, data, option=None):
            calls.append((self.id, data, option))
            if option == ("since", "old"):
                raise exceptions.FailedPrecondition("changed")

        def delete(self):
            calls.append((self.id, "delete"))

    class Collection:
        def document(self, doc_id):
            return Doc(doc_id)

        def add(self, data):
            calls.append(("add", data))
            return None, Doc("new-id")

    class Client:
        def collection(self, name):
            assert name == alerts_store.COLLECTION
            return Collection()

        def write_option(self, last_update_time):
            return ("since", last_update_time)

    backend = alerts_store.FirestoreBackend(Client())
    assert backend.add({"email": "a@example.org"}) == "new-id"
    assert backend.replace(Record("d1", {}, "now"), {"status": CONFIRMED}) is True
    assert backend.replace(Record("d1", {}, "old"), {"status": CONFIRMED}) is False
    backend.delete("d1")
    assert calls[-1] == ("d1", "delete")


# ----------------------------------------------------------- the privacy page

def test_privacy_page_unchanged_while_the_switch_is_off(monkeypatch):
    monkeypatch.delenv(ON, raising=False)
    page = privacy_page.render()
    assert alerts_privacy.section() == ""
    assert 'id="alerts"' not in page and alerts_privacy.HEADING not in page.split("<main")[1].split("</main>")[0]
    assert "weekly alert" not in page


def test_privacy_page_alerts_section_while_the_switch_is_on(monkeypatch):
    monkeypatch.delenv(ON, raising=False)
    off = privacy_page.render()
    monkeypatch.setenv(ON, "1")
    on = privacy_page.render()
    section = f'<section class="pv-block" id="alerts"><h2>Alerts</h2>\n<p>{WORDS}</p></section>\n'
    assert alerts_privacy.LINE == WORDS and alerts_privacy.HEADING == "Alerts"
    assert on.replace(section, "") == off
    assert on.index(section) < on.index('id="terms"')
    answer = TestClient(api.app).get("/privacy")
    assert answer.status_code == 200 and section in answer.text


def test_the_alerts_words_are_shreshths_signed_words_exactly():
    assert alerts_privacy.HEADING == "Alerts"
    assert alerts_privacy.LINE == (
        "Moonlight keeps only your email address and the departments you chose, and sends the alerts through "
        "Resend. An unconfirmed address is deleted after 7 days, and pressing stop deletes yours at once. "
        "Your address is never used for anything else.")
    source = (ROOT / "moonlight" / "alerts_privacy.py").read_text(encoding="utf-8")
    rows = source.splitlines()
    assert any(r.startswith("HEADING = ") and r.rstrip().endswith("# signed Shreshth 2026-12-13") for r in rows)
    end = next(r for r in rows if "never used for anything else." in r)
    assert end.rstrip().endswith("# signed Shreshth 2026-12-13")
    assert "UNSIGNED" not in source


def test_the_choosable_departments_are_doctor1as_sixteen():
    from moonlight import departments
    assert alerts_store.department_slugs() == {d.slug for d in departments.departments()}
    assert len(alerts_store.department_slugs()) == 16
