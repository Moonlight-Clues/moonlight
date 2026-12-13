"""Ticket DOCTOR3b (Shreshth, 13 Dec 2026). Alerts stay off; the homepage is untouched.

1. At most 3 confirm emails to one address in 24 hours: in memory, per instance, like take_signup_place,
   keyed on the cleaned, lower-cased address, never logged. Over the cap, send nothing and answer SENT.
2. python -m moonlight.alerts_job --expire-only: delete_expired and nothing else (no mail, no ledger).
3. Store down on Confirm or Stop: the NOT_WORKING page. Sign-up keeps its own.
And every word signed by Shreshth, pinned here exactly.

No network: DOCTOR3's fake store and fake mailer.
"""

import logging
import pathlib

import pytest

from moonlight import alerts, alerts_job, alerts_mail, doctor_view
from test_alerts_doctor3 import (FakeMailer, FakeStore, _confirmed, _signup, _text, client, fakes,  # noqa: F401
                                 on)

ROOT = pathlib.Path(__file__).resolve().parent.parent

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


# ---------------------------------------------------------------- 2. the daily clean-up

def test_expire_only_runs_delete_expired_and_nothing_else(monkeypatch, capsys):
    monkeypatch.setenv(alerts_mail.SETTING, "1")
    store = FakeStore()
    monkeypatch.setattr(alerts, "store", lambda: store)

    def never(*_a, **_k):
        raise AssertionError("used by --expire-only")

    monkeypatch.setattr(alerts, "mailer", never)
    monkeypatch.setattr(alerts_job, "FirestoreLedger", never)
    monkeypatch.setattr(alerts_job, "run_weekly", never)
    monkeypatch.setattr(doctor_view, "current", never)
    assert alerts_job.main([alerts_job.EXPIRE_ONLY]) == 0
    assert store.expired_runs == 1
    assert store.calls == []  # no sign-up, confirm, stop or confirmed_for
    assert "Unconfirmed sign-ups deleted: 3" in capsys.readouterr().out


def test_expire_only_with_the_switch_off_deletes_nothing(monkeypatch, capsys):
    monkeypatch.delenv(alerts_mail.SETTING, raising=False)
    monkeypatch.setattr(alerts, "store", lambda: pytest.fail("store opened while off"))
    assert alerts_job.main([alerts_job.EXPIRE_ONLY]) == 0
    assert "nothing deleted" in capsys.readouterr().out


def test_an_unknown_argument_runs_nothing(monkeypatch, capsys):
    monkeypatch.setenv(alerts_mail.SETTING, "1")
    monkeypatch.setattr(alerts, "store", lambda: pytest.fail("store opened"))
    assert alerts_job.main(["--expire"]) == 2
    assert "--expire-only" in capsys.readouterr().out


def test_the_setup_doc_names_the_daily_run():
    doc = (ROOT / "docs" / "DOCTOR_ALERTS_SETUP.md").read_text(encoding="utf-8")
    assert "python -m moonlight.alerts_job --expire-only" in doc and "daily" in doc and "Cloud Scheduler" in doc


# ---------------------------------------------------------------- 3. store down on Confirm or Stop

def test_store_down_on_confirm_shows_not_working(on, client):
    store, _ = on
    _signup(client)
    token = next(iter(store.pending))
    store.down = True
    answer = client.post(alerts.CONFIRM_PATH, params={"t": token})
    assert answer.status_code == 503
    assert alerts.NOT_WORKING_TITLE in answer.text and alerts.NOT_WORKING_LINE in answer.text
    assert alerts.DOWN_TITLE not in answer.text


def test_store_down_on_stop_shows_not_working(on, client):
    store, _ = on
    stop = _confirmed(store)
    store.down = True
    answer = client.post(alerts.STOP_PATH, params={"t": stop})
    assert answer.status_code == 503
    assert alerts.NOT_WORKING_TITLE in answer.text and alerts.NOT_WORKING_LINE in answer.text
    assert alerts.DOWN_TITLE not in answer.text
    one_click = client.post(alerts.STOP_PATH, params={"t": stop}, content="List-Unsubscribe=One-Click",
                            headers={"content-type": "application/x-www-form-urlencoded"})
    assert one_click.status_code == 503 and alerts.NOT_WORKING_TITLE in one_click.text


def test_sign_up_keeps_its_own_page_when_the_store_is_down(on, client):
    store, _ = on
    store.down = True
    answer = _signup(client)
    assert answer.status_code == 503 and alerts.DOWN_TITLE in answer.text and alerts.DOWN_LINE in answer.text
    assert alerts.NOT_WORKING_TITLE not in answer.text


# ---------------------------------------------------------------- the signed words, exactly

SIGNED = {
    "FORM_TITLE": "Weekly alert for {department}",
    "FORM_LINE": ("One email a week with this department's newly listed approvals and newly recruiting trials. "
                  "No email in a week with nothing new."),
    "FORM_LABEL": "Your email address",
    "FORM_BUTTON": "Sign up",
    "FORM_SMALL": ("Moonlight sends one email to confirm, and nothing else until you confirm. Every alert has a "
                   "link that stops it and deletes your address."),
    "FORM_PRIVACY": "How Moonlight keeps your address",
    "SENT_TITLE": "Check your inbox",
    "SENT_LINE": ("If the address is right and not already signed up, an email is on its way. Open it and press "
                  "Confirm to start your weekly alert. The link works for 7 days."),
    "BAD_EMAIL_TITLE": "That email address does not look right",
    "BAD_EMAIL_LINE": "Go back and check it, then sign up again.",
    "SLOW_TITLE": "Please try again later",
    "SLOW_LINE": "There have been many sign-ups from here in the last hour.",
    "DOWN_TITLE": "Sign-up is not working just now",
    "DOWN_LINE": "Please try again later.",
    "NOT_WORKING_TITLE": "This is not working just now",
    "NOT_WORKING_LINE": "Nothing has changed. Please try again later.",
    "CONFIRM_TITLE": "Confirm your weekly alert",
    "CONFIRM_LINE": "Press Confirm to start your weekly alert.",
    "CONFIRM_BUTTON": "Confirm",
    "CONFIRMED_TITLE": "Your alert is on",
    "CONFIRMED_LINE": ("You will get an email in any week with something new in your department. Every email has "
                       "a link that stops it."),
    "STOP_TITLE": "Stop your weekly alert",
    "STOP_LINE": "Press Stop and Moonlight deletes your address straight away. All your alerts stop.",
    "STOP_BUTTON": "Stop",
    "STOPPED_TITLE": "Your alert is stopped",
    "STOPPED_LINE": "Moonlight has deleted your address. You will get no more alerts.",
    "DEAD_TITLE": "This link no longer works",
    "DEAD_CONFIRM_LINE": "It may be more than 7 days old, or already used. You can sign up again on any department page.",
    "DEAD_STOP_LINE": "If you pressed stop before, your address is already deleted.",
    "CONFIRM_SUBJECT": "Confirm your Moonlight alert for {department}",
    "CONFIRM_MAIL_LINES": ("Someone asked for a weekly Moonlight alert for {department} to be sent to this address.",
                           "To start it, open this link and press Confirm:"),
    "CONFIRM_MAIL_IGNORE": ("If it was not you, do nothing. This alert does not start, and the request is deleted "
                            "after 7 days."),
    "WEEKLY_SUBJECT": "{department}: new on Moonlight this week",
    "WEEKLY_INTRO": "New on Moonlight this week in {department}.",
    "APPROVED_HEAD": "Newly listed as approved",
    "APPROVED_ITEM": "{medicine}, for {disease}",
    "APPROVED_NOTE": ("Approved means approved in at least one country, according to the database. A new listing "
                      "is not always a new approval."),
    "TRIALS_HEAD": "Newly recruiting trials",
    "TRIALS_ITEM": "{title} ({nct}), for {disease}",
    "MORE": "and {n} more on the department page",
    "DEPARTMENT_LINK": "See the {department} page",
    "WHY_YOU_GET_THIS": "You get this because you signed up for {department} alerts on Moonlight.",
    "STOP_LINK": "Stop all your Moonlight alerts and delete your address",
}


@pytest.mark.parametrize("name", sorted(SIGNED))
def test_each_signed_word_exactly(name):
    assert getattr(alerts, name) == SIGNED[name]


def test_every_word_constant_is_pinned_here():
    import re
    source = (ROOT / "moonlight" / "alerts.py").read_text(encoding="utf-8")
    block = source[source.index("# ---------------------------------------------------------------- words: the form"):
                   source.index("# Reused, signed")]
    assert set(re.findall(r"^([A-Z_]+) = ", block, re.M)) == set(SIGNED)


def test_the_words_are_single_spaced_plain_strings():
    for name, value in SIGNED.items():
        for text in (value if isinstance(value, tuple) else (value,)):
            assert "  " not in text and "\n" not in text and text == text.strip(), name
