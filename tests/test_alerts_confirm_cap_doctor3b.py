"""Ticket DOCTOR3b. At most 3 confirm emails to one address in 24 hours.

Shreshth (13 Dec 2026): in memory, per instance, like take_signup_place. Over the cap, send nothing and answer
SENT as usual, so the page reveals nothing. Keyed on the cleaned, lower-cased address, never logged.

No network: DOCTOR3's fake store and fake mailer.
"""

import logging

from moonlight import alerts
from test_alerts_doctor3 import FakeMailer, FakeStore, _signup, _text, client, fakes, on  # noqa: F401

DAY = 24 * 3600


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def _clock(monkeypatch):
    clock = Clock()
    monkeypatch.setattr(alerts, "_clock", clock)
    return clock


def test_the_fourth_sign_up_in_24_hours_sends_nothing_and_answers_the_same(on, client, monkeypatch):
    store, mailer = on
    clock = _clock(monkeypatch)
    answers = []
    for department in ("cardiology", "haematology", "cardiology"):
        answers.append(_signup(client, department=department))
        clock.now += 60
    assert len(mailer.sent) == 3
    calls_before = list(store.calls)
    clock.now += 3600  # past the per-visitor hour, still inside the 24 hours
    fourth = _signup(client)
    assert fourth.status_code == 200 and alerts.SENT_TITLE in fourth.text
    assert _text(fourth.text) == _text(answers[0].text)  # the page reveals nothing
    assert len(mailer.sent) == 3                          # nothing sent
    assert store.calls == calls_before                    # store untouched: the last link sent still works


def test_the_cap_is_on_the_cleaned_lower_cased_address(monkeypatch):
    alerts.forget()
    store, mailer = FakeStore(), FakeMailer()
    monkeypatch.setattr(alerts, "store", lambda: store)
    monkeypatch.setattr(alerts, "mailer", lambda: mailer)
    _clock(monkeypatch)
    for email in ("doc@example.org", " DOC@Example.org", "Doc@EXAMPLE.ORG "):
        assert alerts.sign_up(email, "cardiology", "Cardiology") == alerts.SENT
    assert len(mailer.sent) == 3
    assert alerts.sign_up("dOc@example.ORG", "cardiology", "Cardiology") == alerts.SENT
    assert len(mailer.sent) == 3
    assert alerts.sign_up("other@example.org", "cardiology", "Cardiology") == alerts.SENT
    assert len(mailer.sent) == 4  # another address has its own 3
    alerts.forget()


def test_the_cap_resets_after_24_hours(monkeypatch):
    alerts.forget()
    store, mailer = FakeStore(), FakeMailer()
    monkeypatch.setattr(alerts, "store", lambda: store)
    monkeypatch.setattr(alerts, "mailer", lambda: mailer)
    clock = _clock(monkeypatch)
    for _ in range(4):
        assert alerts.sign_up("doc@example.org", "cardiology", "Cardiology") == alerts.SENT
    assert len(mailer.sent) == 3
    clock.now += DAY - 1
    assert alerts.sign_up("doc@example.org", "cardiology", "Cardiology") == alerts.SENT
    assert len(mailer.sent) == 3   # still inside 24 hours of the first
    clock.now += 1
    assert alerts.sign_up("doc@example.org", "cardiology", "Cardiology") == alerts.SENT
    assert len(mailer.sent) == 4   # 24 hours after the first: a place is free again
    alerts.forget()


def test_a_sign_up_that_sends_nothing_uses_no_place(monkeypatch):
    """Already confirmed, store down or mail failed: no email went out, so it does not count."""
    alerts.forget()
    store, mailer = FakeStore(), FakeMailer()
    monkeypatch.setattr(alerts, "store", lambda: store)
    monkeypatch.setattr(alerts, "mailer", lambda: mailer)
    _clock(monkeypatch)
    store.down = True
    for _ in range(5):
        assert alerts.sign_up("doc@example.org", "cardiology", "Cardiology") == alerts.DOWN
    store.down = False
    for _ in range(3):
        assert alerts.sign_up("doc@example.org", "cardiology", "Cardiology") == alerts.SENT
    assert len(mailer.sent) == 3
    alerts.forget()


def test_the_address_is_never_logged(monkeypatch, caplog):
    alerts.forget()
    store, mailer = FakeStore(), FakeMailer()
    monkeypatch.setattr(alerts, "store", lambda: store)
    monkeypatch.setattr(alerts, "mailer", lambda: mailer)
    _clock(monkeypatch)
    with caplog.at_level(logging.DEBUG):
        for _ in range(5):
            alerts.sign_up("Secret.Person@Example.org", "cardiology", "Cardiology")
    assert "secret.person" not in caplog.text.lower()
    alerts.forget()
