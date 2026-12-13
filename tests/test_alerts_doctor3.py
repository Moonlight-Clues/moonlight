"""Ticket DOCTOR3. Doctor View's weekly department alerts, behind DOCTOR_ALERTS_ENABLED (off).

Shreshth (13 Dec 2026): a sign-up form on each department page (email + that department), a confirm email and
nothing else until confirmed; a weekly email per department with that week's new approvals and new recruiting
trials, empty weeks skipped; a one-click stop link in every email, no sign-in; a small mailer interface (Resend,
key from RESEND_API_KEY, sender "Moonlight alerts" <alerts@moonlightclues.com>); a job that sends the weekly email
and runs delete_expired, with no schedule set. Every new word UNSIGNED (signed in DOCTOR3b). Homepage untouched.

No network: a fake store (DOCTOR2's five calls) and a fake mailer. The Resend mailer's one HTTP call is replaced.
"""

import datetime
import importlib.util
import pathlib
import re
import secrets

import pytest
from fastapi.testclient import TestClient

from moonlight import alerts, alerts_job, alerts_mail, api, departments as dep, doctor_view as dv, trials_page

ROOT = pathlib.Path(__file__).resolve().parent.parent
SENDER = '"Moonlight alerts" <alerts@moonlightclues.com>'

DEPTS = (dep.Department("cardiology", "Cardiology", ("MONDO_0004995",)),
         dep.Department("haematology", "Haematology", ("MONDO_0005570",)))
HEART, BLOOD = "MONDO_0004995", "MONDO_0005570"
LISTED = (
    dv.Listed("D1", "heart-failure", "heart failure", 2),
    dv.Listed("D2", "anaemia-of-heart-disease", "anaemia of heart disease", 0),
    dv.Listed("D3", "atrial-fibrillation", "atrial fibrillation", 1),
)
AREAS = {"D1": (HEART,), "D2": (HEART, BLOOD), "D3": (HEART,)}
EXTRAS = {"fingerprint": "abc1234", "paper_url": "https://example.org/paper", "release": "26.12"}


def _view(listed=LISTED, areas=AREAS):
    return dv.build(listed, areas, {"D1": 1}, "26.12", "2026-12-07", DEPTS, {})


# ---------------------------------------------------------------- fakes

class Sub:
    def __init__(self, email, stop_token):
        self.email, self.stop_token = email, stop_token


class Pend:
    def __init__(self, email, confirm_token):
        self.email, self.confirm_token = email, confirm_token


class FakeStore:
    """DOCTOR2's interface, in memory."""

    def __init__(self):
        self.pending = {}      # confirm token -> (email, departments, stop token)
        self.confirmed = {}    # stop token -> (email, departments)
        self.calls = []
        self.expired_runs = 0
        self.down = False

    def add_pending(self, email, departments):
        self.calls.append(("add_pending", email, tuple(departments)))
        if self.down:
            raise RuntimeError("down")
        if any(e == email for e, _ in self.confirmed.values()):
            return None
        token = secrets.token_urlsafe(24)
        self.pending[token] = (email, tuple(departments), secrets.token_urlsafe(24))
        return Pend(email, token)

    def confirm(self, token):
        self.calls.append(("confirm", token))
        if self.down:
            raise RuntimeError("down")
        found = self.pending.pop(token, None)
        if found is None:
            return None
        email, depts, stop = found
        self.confirmed[stop] = (email, depts)
        return Sub(email, stop)

    def stop(self, token):
        self.calls.append(("stop", token))
        if self.down:
            raise RuntimeError("down")
        return self.confirmed.pop(token, None) is not None

    def confirmed_for(self, department):
        return [Sub(e, stop) for stop, (e, d) in sorted(self.confirmed.items()) if department in d]

    def delete_expired(self):
        self.expired_runs += 1
        return 3


class FakeMailer:
    def __init__(self, fail_for=()):
        self.sent = []
        self.fail_for = set(fail_for)

    def send(self, message):
        if message.to in self.fail_for:
            raise alerts_mail.MailError("status 500")
        self.sent.append(message)


class FakeLedger:
    def __init__(self):
        self.docs = {}

    def get(self, department):
        doc = self.docs.get(department)
        return None if doc is None else {"week": doc["week"], "diseases": {k: dict(v) for k, v in doc["diseases"].items()}}

    def put(self, department, entry):
        self.docs[department] = entry


@pytest.fixture
def fakes(monkeypatch):
    alerts.forget()
    store, mailer = FakeStore(), FakeMailer()
    monkeypatch.setattr(alerts, "store", lambda: store)
    monkeypatch.setattr(alerts, "mailer", lambda: mailer)
    yield store, mailer
    alerts.forget()


@pytest.fixture
def on(monkeypatch, fakes):
    monkeypatch.setenv(dep.SETTING, "1")
    monkeypatch.setenv(alerts_mail.SETTING, "1")
    view = _view()
    monkeypatch.setattr(dv, "current", lambda *a, **k: view)
    return fakes


@pytest.fixture
def client():
    return TestClient(api.app)


def _text(page: str) -> str:
    page = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))


def _signup(client, email="doc@example.org", department="cardiology", **more):
    data = {"email": email, "department": department, **more}
    return client.post(alerts.SIGNUP_PATH, data=data)


def _token(url_text):
    return re.search(r"[?&]t=([A-Za-z0-9_\-]+)", url_text).group(1)


# ---------------------------------------------------------------- off

def test_off_by_default(monkeypatch):
    monkeypatch.delenv(alerts_mail.SETTING, raising=False)
    assert not alerts.enabled()


def test_off_every_alert_address_is_the_plain_404(monkeypatch, client, fakes):
    monkeypatch.setenv(dep.SETTING, "1")
    monkeypatch.delenv(alerts_mail.SETTING, raising=False)
    for method, path in (("post", alerts.SIGNUP_PATH), ("get", alerts.CONFIRM_PATH), ("post", alerts.CONFIRM_PATH),
                         ("get", alerts.STOP_PATH), ("post", alerts.STOP_PATH)):
        answer = getattr(client, method)(path + "?t=" + "a" * 32)
        assert answer.status_code == 404 and answer.json() == {"detail": "Not Found"}, path
    assert fakes[0].calls == [] and fakes[1].sent == []


def test_off_the_department_page_is_byte_for_byte_what_it_was(monkeypatch, client, fakes):
    monkeypatch.setenv(dep.SETTING, "1")
    view = _view()
    monkeypatch.setattr(dv, "current", lambda *a, **k: view)
    monkeypatch.delenv(alerts_mail.SETTING, raising=False)
    off = client.get("/departments/cardiology").text
    assert 'class="al-box"' not in off and alerts.SIGNUP_PATH not in off
    monkeypatch.setenv(alerts_mail.SETTING, "1")
    on = client.get("/departments/cardiology").text
    assert on != off and alerts.with_signup_form(off, "cardiology", "Cardiology") == on


def test_the_homepage_is_untouched(monkeypatch, client, fakes):
    monkeypatch.delenv(alerts_mail.SETTING, raising=False)
    off = client.get("/").text
    monkeypatch.setenv(alerts_mail.SETTING, "1")
    assert client.get("/").text == off
    assert "alerts" not in (ROOT / "web" / "index.html").read_text(encoding="utf-8").lower().replace("alert(", "")


def test_off_the_mailer_sends_nothing(monkeypatch):
    monkeypatch.delenv(alerts_mail.SETTING, raising=False)
    monkeypatch.setenv(alerts_mail.KEY_ENV, "test-key")
    calls = []
    monkeypatch.setattr(alerts_mail, "_post", lambda *a: calls.append(a) or 200)
    with pytest.raises(alerts_mail.MailOff):
        alerts_mail.ResendMailer().send(alerts_mail.Message("a@example.org", "s", "t", "<p>t</p>"))
    assert calls == []


# ---------------------------------------------------------------- the form

def test_the_form_is_on_the_department_page_with_that_department(on, client):
    page = client.get("/departments/haematology").text
    assert page.count('class="al-box"') == 1
    assert f'action="{alerts.SIGNUP_PATH}"' in page and 'method="post"' in page
    assert '<input type="hidden" name="department" value="haematology">' in page
    assert 'type="email"' in page and 'name="email"' in page
    assert alerts.FORM_TITLE.format(department="Haematology") in _text(page)
    assert 'href="/privacy"' in page
    assert f'name="{alerts.HONEYPOT}"' in page and 'tabindex="-1"' in page


def test_the_form_is_not_on_the_departments_index(on, client):
    assert 'class="al-box"' not in client.get("/departments").text


# ---------------------------------------------------------------- sign up and confirm

def test_sign_up_keeps_it_pending_and_sends_one_confirm_email(on, client):
    store, mailer = on
    answer = _signup(client, email="  Doc@Example.ORG ")
    assert answer.status_code == 200 and alerts.SENT_TITLE in answer.text
    assert store.calls == [("add_pending", "Doc@example.org", ("cardiology",))]
    assert len(mailer.sent) == 1
    mail = mailer.sent[0]
    assert mail.to == "Doc@example.org"
    assert mail.subject == alerts.CONFIRM_SUBJECT.format(department="Cardiology")
    token = next(iter(store.pending))
    assert alerts.confirm_url(token) in mail.text and alerts.confirm_url(token).replace("&", "&amp;") in mail.html
    assert alerts.SAFETY in mail.text
    assert store.confirmed == {}  # nothing confirmed, nothing else sent


def test_the_answer_is_the_same_when_the_address_was_already_signed_up(on, client):
    store, mailer = on
    store.confirmed["s" * 32] = ("doc@example.org", ("cardiology",))
    again = _signup(client)
    assert again.status_code == 200 and alerts.SENT_TITLE in again.text and mailer.sent == []
    fresh = _signup(client, email="new@example.org")
    assert _text(again.text) == _text(fresh.text)


@pytest.mark.parametrize("email", ["", "no-at-sign", "a@b", "a b@example.org", "<x>@example.org",
                                   "x@" + "a" * 250 + ".org"])
def test_a_bad_address_keeps_and_sends_nothing(on, client, email):
    store, mailer = on
    answer = _signup(client, email=email)
    assert answer.status_code == 400 and alerts.BAD_EMAIL_TITLE in answer.text
    assert store.calls == [] and mailer.sent == []


def test_only_a_real_department(on, client):
    store, mailer = on
    assert _signup(client, department="no-such").status_code == 400
    assert store.calls == [] and mailer.sent == []


def test_a_filled_honeypot_gets_the_same_answer_and_nothing_happens(on, client):
    store, mailer = on
    answer = _signup(client, **{alerts.HONEYPOT: "http://spam.example"})
    assert answer.status_code == 200 and alerts.SENT_TITLE in answer.text
    assert store.calls == [] and mailer.sent == []


def test_too_many_sign_ups_from_one_visitor(on, client):
    for n in range(alerts.MAX_SIGNUPS):
        assert _signup(client, email=f"d{n}@example.org").status_code == 200
    assert _signup(client, email="last@example.org").status_code == 429
    assert len(on[1].sent) == alerts.MAX_SIGNUPS


def test_store_down_on_sign_up(on, client):
    on[0].down = True
    answer = _signup(client)
    assert answer.status_code == 503 and alerts.DOWN_TITLE in answer.text and on[1].sent == []


def test_opening_the_confirm_link_does_not_confirm_pressing_does(on, client):
    store, mailer = on
    _signup(client)
    token = _token(mailer.sent[0].text)
    page = client.get(alerts.CONFIRM_PATH, params={"t": token})
    assert page.status_code == 200 and alerts.CONFIRM_BUTTON in page.text
    assert ("confirm", token) not in store.calls and store.confirmed == {}
    assert re.search(r'<form method="post" action="/alerts/confirm\?t=' + re.escape(token) + '">', page.text)
    done = client.post(alerts.CONFIRM_PATH, params={"t": token})
    assert done.status_code == 200 and alerts.CONFIRMED_TITLE in done.text
    assert list(store.confirmed.values()) == [("doc@example.org", ("cardiology",))]
    again = client.post(alerts.CONFIRM_PATH, params={"t": token})
    assert again.status_code == 410 and alerts.DEAD_TITLE in again.text


@pytest.mark.parametrize("token", ["", "short", "has space in it 1234567", "<script>alert(1)</script>xxxxxxx"])
def test_a_bad_token_is_never_sent_to_the_store(on, client, token):
    store, _ = on
    assert alerts.DEAD_TITLE in client.get(alerts.CONFIRM_PATH, params={"t": token}).text
    assert client.post(alerts.CONFIRM_PATH, params={"t": token}).status_code == 410
    assert alerts.DEAD_TITLE in client.post(alerts.STOP_PATH, params={"t": token}).text
    assert store.calls == []


# ---------------------------------------------------------------- stop

def _confirmed(store, email="doc@example.org", depts=("cardiology",)):
    stop = secrets.token_urlsafe(24)
    store.confirmed[stop] = (email, depts)
    return stop


def test_opening_the_stop_link_shows_one_button_and_pressing_it_deletes(on, client):
    store, _ = on
    stop = _confirmed(store)
    page = client.get(alerts.STOP_PATH, params={"t": stop})
    assert page.status_code == 200 and alerts.STOP_BUTTON in page.text and stop in store.confirmed
    done = client.post(alerts.STOP_PATH, params={"t": stop})
    assert done.status_code == 200 and alerts.STOPPED_TITLE in done.text and store.confirmed == {}


def test_a_mail_apps_one_click_unsubscribe_deletes_at_once(on, client):
    """RFC 8058: the mail app POSTs List-Unsubscribe=One-Click to the List-Unsubscribe address."""
    store, _ = on
    stop = _confirmed(store)
    mail = alerts.weekly_message("doc@example.org", stop, alerts.Week("cardiology", "Cardiology", (
        alerts.NewApproval("aspirin", "Heart failure", "heart-failure"),), ()))
    address = mail.headers["List-Unsubscribe"].strip("<>")
    assert mail.headers["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    path = address.replace(alerts.SITE, "")
    answer = client.post(path, content="List-Unsubscribe=One-Click",
                         headers={"content-type": "application/x-www-form-urlencoded"})
    assert answer.status_code == 200 and store.confirmed == {}
    assert client.post(path).status_code == 200  # asked twice: not an error


def test_the_alert_pages_are_noindex_never_cached_and_count_no_visits(on, client):
    stop = _confirmed(on[0])
    for answer in (client.get(alerts.STOP_PATH, params={"t": stop}), client.get(alerts.CONFIRM_PATH, params={"t": stop}),
                   _signup(client)):
        assert answer.headers["Cache-Control"] == "no-store"
        assert answer.headers["X-Robots-Tag"] == "noindex"
        assert answer.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"  # no path or token to another site
        assert "umami" not in answer.text.lower()
        assert 'content="noindex"' in answer.text
        assert alerts.SAFETY in _text(answer.text)


# ---------------------------------------------------------------- the weekly email

WEEK = alerts.Week("cardiology", "Cardiology",
                   (alerts.NewApproval("<b>dapagliflozin</b>", "Heart failure", "heart-failure"),),
                   (alerts.NewTrial("NCT01234567", "A & B study", "https://clinicaltrials.gov/study/NCT01234567"
                                    "#contacts-and-locations", "Atrial fibrillation", "atrial-fibrillation"),))


def test_the_weekly_email_has_both_lists_the_stop_link_and_the_safety_line():
    stop = "s" * 32
    mail = alerts.weekly_message("doc@example.org", stop, WEEK)
    assert mail.subject == alerts.WEEKLY_SUBJECT.format(department="Cardiology")
    for words in (alerts.APPROVED_HEAD, alerts.TRIALS_HEAD, alerts.APPROVED_NOTE, alerts.SAFETY,
                  alerts.STOP_LINK, alerts.stop_url(stop), "NCT01234567", "https://moonlightclues.com/disease/heart-failure"):
        assert words in mail.text, words
    assert alerts.stop_url(stop) in mail.html and alerts.STOP_LINK in mail.html
    assert mail.headers["List-Unsubscribe"] == f"<{alerts.stop_url(stop)}>"
    assert "&lt;b&gt;dapagliflozin&lt;/b&gt;" in mail.html and "<b>dapagliflozin" not in mail.html
    assert "A &amp; B study" in mail.html
    for line in alerts.TRIAL_LINES:
        assert line in mail.text


def test_one_list_only_when_only_one_kind_is_new():
    mail = alerts.weekly_message("d@example.org", "s" * 32, alerts.Week("cardiology", "Cardiology", WEEK.approvals, ()))
    assert alerts.APPROVED_HEAD in mail.text and alerts.TRIALS_HEAD not in mail.text


def test_a_long_list_is_cut_with_a_link_to_the_department_page():
    many = tuple(alerts.NewApproval(f"medicine {n}", "Heart failure", "heart-failure") for n in range(alerts.LIST_CAP + 7))
    mail = alerts.weekly_message("d@example.org", "s" * 32, alerts.Week("cardiology", "Cardiology", many, ()))
    assert mail.text.count("- medicine ") == alerts.LIST_CAP
    assert alerts.MORE.format(n=7) in mail.text and "https://moonlightclues.com/departments/cardiology" in mail.text


# ---------------------------------------------------------------- the weekly job

def M(i, name):
    return alerts_job.Medicine(i, name)


def R(nct, diseases, invited=False):
    return trials_page.Row(nct, f"Study {nct}", (), 2026, (), invited, f"https://clinicaltrials.gov/study/{nct}", diseases)


MON = datetime.date(2026, 12, 14)


def _run(store, mailer, ledger, approved, recruiting, day=MON, view=None):
    return alerts_job.run_weekly(view or _view(), approved, recruiting, store, mailer, ledger, day,
                                 ["cardiology", "haematology"])


def test_the_first_run_keeps_what_it_sees_and_sends_nothing():
    store, mailer, ledger = FakeStore(), FakeMailer(), FakeLedger()
    _confirmed(store)
    report = _run(store, mailer, ledger, {"D1": (M("C1", "a"),)}, {"D1": (R("NCT00000001", ("D1",)),)})
    assert mailer.sent == [] and report.baselines == ["cardiology", "haematology"]
    assert ledger.docs["cardiology"]["diseases"]["D1"] == {"a": ["C1"], "t": ["NCT00000001"]}
    assert ledger.docs["cardiology"]["week"] == "2026-W51" and store.expired_runs == 1


def test_next_week_sends_what_is_new_to_each_confirmed_subscriber_of_that_department():
    store, mailer, ledger = FakeStore(), FakeMailer(), FakeLedger()
    a = _confirmed(store, "a@example.org", ("cardiology",))
    _confirmed(store, "b@example.org", ("haematology",))
    pending = store.add_pending("p@example.org", ["cardiology"])  # never confirmed: never sent to
    assert pending
    _run(store, mailer, ledger, {"D1": (M("C1", "aspirin"),)}, {"D1": (R("NCT00000001", ("D1",)),)})
    approved = {"D1": (M("C1", "aspirin"), M("C2", "bisoprolol")), "D3": (M("C9", "zeta"),)}
    recruiting = {"D1": (R("NCT00000002", ("D1",)), R("NCT00000001", ("D1",)),
                         R("NCT00000003", ("D1",), invited=True))}
    report = _run(store, mailer, ledger, approved, recruiting, day=MON + datetime.timedelta(days=7))
    assert [m.to for m in mailer.sent] == ["a@example.org"]
    mail = mailer.sent[0]
    assert "bisoprolol, for Heart failure" in mail.text and "zeta, for Atrial fibrillation" in mail.text
    assert "aspirin" not in mail.text
    assert "NCT00000002" in mail.text and "NCT00000001" not in mail.text and "NCT00000003" not in mail.text
    assert alerts.stop_url(a) in mail.text
    assert report.new == {"cardiology": (2, 1)} and report.sent == {"cardiology": 1}
    assert report.quiet == ["haematology"]


def test_a_quiet_week_sends_nothing():
    store, mailer, ledger = FakeStore(), FakeMailer(), FakeLedger()
    _confirmed(store)
    same = ({"D1": (M("C1", "a"),)}, {"D1": (R("NCT00000001", ("D1",)),)})
    _run(store, mailer, ledger, *same)
    report = _run(store, mailer, ledger, *same, day=MON + datetime.timedelta(days=7))
    assert mailer.sent == [] and report.quiet == ["cardiology", "haematology"]


def test_a_second_run_in_the_same_week_sends_nothing_twice():
    store, mailer, ledger = FakeStore(), FakeMailer(), FakeLedger()
    _confirmed(store)
    _run(store, mailer, ledger, {}, {})
    nxt = MON + datetime.timedelta(days=7)
    _run(store, mailer, ledger, {"D1": (M("C1", "a"),)}, {}, day=nxt)
    report = _run(store, mailer, ledger, {"D1": (M("C1", "a"), M("C2", "b"))}, {}, day=nxt + datetime.timedelta(days=2))
    assert len(mailer.sent) == 1 and report.already_done == ["cardiology", "haematology"]


def test_a_disease_new_to_a_department_is_kept_but_not_reported_that_week():
    store, mailer, ledger = FakeStore(), FakeMailer(), FakeLedger()
    _confirmed(store)
    small = tuple(d for d in LISTED if d.id != "D3")
    _run(store, mailer, ledger, {}, {}, view=_view(listed=small))
    _run(store, mailer, ledger, {"D3": (M("C9", "zeta"),)}, {}, day=MON + datetime.timedelta(days=7))
    assert mailer.sent == [] and ledger.docs["cardiology"]["diseases"]["D3"]["a"] == ["C9"]


def test_with_no_trials_file_no_trial_is_reported_and_last_weeks_trials_are_kept():
    store, mailer, ledger = FakeStore(), FakeMailer(), FakeLedger()
    _confirmed(store)
    _run(store, mailer, ledger, {}, {"D1": (R("NCT00000001", ("D1",)),)})
    report = _run(store, mailer, ledger, {}, None, day=MON + datetime.timedelta(days=7))
    assert mailer.sent == [] and ledger.docs["cardiology"]["diseases"]["D1"]["t"] == ["NCT00000001"]
    _run(store, mailer, ledger, {}, {"D1": (R("NCT00000001", ("D1",)), R("NCT00000009", ("D1",)))},
         day=MON + datetime.timedelta(days=14))
    assert len(mailer.sent) == 1 and "NCT00000009" in mailer.sent[0].text and "NCT00000001" not in mailer.sent[0].text
    assert report.quiet == ["cardiology", "haematology"]


def test_a_failed_mail_is_counted_and_the_others_still_go():
    store, mailer, ledger = FakeStore(), FakeMailer(fail_for={"bad@example.org"}), FakeLedger()
    _confirmed(store, "bad@example.org")
    _confirmed(store, "good@example.org")
    _run(store, mailer, ledger, {}, {})
    report = _run(store, mailer, ledger, {"D1": (M("C1", "a"),)}, {}, day=MON + datetime.timedelta(days=7))
    assert [m.to for m in mailer.sent] == ["good@example.org"]
    assert report.failed == {"cardiology": 1} and ledger.docs["cardiology"]["week"] == "2026-W52"
    assert not any("@" in line for line in report.lines())


def test_the_ledger_keeps_ids_only():
    store, mailer, ledger = FakeStore(), FakeMailer(), FakeLedger()
    _confirmed(store)
    _run(store, mailer, ledger, {"D1": (M("C1", "a"),)}, {"D1": (R("NCT00000001", ("D1",)),)})
    assert "@" not in repr(ledger.docs)


def test_main_approved_counts_as_the_build_counts_approved_main():
    spec = importlib.util.spec_from_file_location("build_pages_d3", ROOT / "scripts" / "build_pages.py")
    build_pages = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build_pages)
    facts = {"approved": [{"id": "C1", "medicine": "a"}, {"id": "C2", "name": "b"}, {"id": "C3", "medicine": "c"},
                          {"id": "C4", "medicine": "d"}],
             "wrong_approvals_box": ["C3"], "no_regulator_box": ["C4"]}
    found = alerts_job.main_approved(facts)
    assert [m.id for m in found] == ["C1", "C2"] and [m.name for m in found] == ["a", "b"]
    assert len(found) == build_pages.counts_of(facts)["approved_main"]


def test_the_job_sends_nothing_with_the_switch_off(monkeypatch, capsys):
    monkeypatch.delenv(alerts_mail.SETTING, raising=False)
    assert alerts_job.main([]) == 0 and "nothing sent" in capsys.readouterr().out


def test_no_schedule_is_set():
    for path in list((ROOT / "deploy").glob("*")) + [ROOT / "cloudbuild.yaml"] + list((ROOT / ".github").rglob("*.yml")):
        if path.is_file():
            assert "alerts_job" not in path.read_text(encoding="utf-8"), path.name


# ---------------------------------------------------------------- the Resend mailer

def test_resend_mailer_sends_one_message_with_the_key_from_the_environment(monkeypatch):
    monkeypatch.setenv(alerts_mail.SETTING, "1")
    monkeypatch.setenv(alerts_mail.KEY_ENV, "test-key-123")
    calls = []
    monkeypatch.setattr(alerts_mail, "_post", lambda url, headers, body: calls.append((url, headers, body)) or 200)
    alerts_mail.ResendMailer().send(alerts_mail.Message("d@example.org", "Subject", "Text", "<p>Text</p>",
                                                        {"List-Unsubscribe": "<https://x>"}))
    url, headers, body = calls[0]
    assert url == "https://api.resend.com/emails" and headers["Authorization"] == "Bearer test-key-123"
    assert body == {"from": SENDER, "to": ["d@example.org"], "subject": "Subject", "text": "Text",
                    "html": "<p>Text</p>", "headers": {"List-Unsubscribe": "<https://x>"}}
    assert alerts_mail.SENDER == SENDER


def test_resend_mailer_without_a_key_or_with_a_refusal_raises_and_logs_no_address(monkeypatch, caplog):
    monkeypatch.setenv(alerts_mail.SETTING, "1")
    monkeypatch.delenv(alerts_mail.KEY_ENV, raising=False)
    message = alerts_mail.Message("secret-person@example.org", "s", "t", "<p>t</p>")
    with pytest.raises(alerts_mail.MailError):
        alerts_mail.ResendMailer().send(message)
    monkeypatch.setenv(alerts_mail.KEY_ENV, "test-key-123")
    monkeypatch.setattr(alerts_mail, "_post", lambda *a: 422)
    with pytest.raises(alerts_mail.MailError):
        alerts_mail.ResendMailer().send(message)
    assert "secret-person" not in caplog.text and "test-key-123" not in caplog.text


def test_no_key_in_the_repo():
    for path in (ROOT / "moonlight").glob("alerts*.py"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"\bre_[A-Za-z0-9]{16,}", text), path.name


# ---------------------------------------------------------------- the words wait for a signature

def test_every_word_is_marked_signed():
    """Ticket DOCTOR3b: Shreshth signed every word (13 Dec 2026). Each constant is marked so, none UNSIGNED."""
    source = (ROOT / "moonlight" / "alerts.py").read_text(encoding="utf-8")
    words = re.findall(r"^([A-Z_]+) = .*$", source[source.index("# ---------------------------------------------------------------- words: the form"):source.index("# Reused, signed")], re.M)
    assert len(words) >= 30
    for name in words:
        line = next(l for l in source.splitlines() if l.startswith(name + " = "))
        assert "# signed Shreshth 2026-12-13" in line, name
    assert "UNSIGNED" not in source


# ---------------------------------------------------------------- on DOCTOR2's own store

def test_end_to_end_on_doctor2s_store_sign_up_confirm_weekly_stop(on, client, monkeypatch):
    """The real AlertsStore from DOCTOR2 over its in-memory backend: no Firestore, no network."""
    from moonlight import alerts_store
    real = alerts_store.AlertsStore(alerts_store.MemoryBackend())
    monkeypatch.setattr(alerts, "store", lambda: real)
    _, mailer = on
    assert _signup(client, email="  Doc@Example.ORG ").status_code == 200
    (confirm_mail,) = mailer.sent
    assert confirm_mail.to == "doc@example.org"          # as DOCTOR2 keeps it
    assert real.confirmed_for("cardiology") == ()        # nothing until confirmed
    token = _token(confirm_mail.text)
    assert client.post(alerts.CONFIRM_PATH, params={"t": token}).status_code == 200
    (subscriber,) = real.confirmed_for("cardiology")
    assert client.post(alerts.CONFIRM_PATH, params={"t": token}).status_code == 410   # single use
    # Signing up again for the same department sends nothing and says the same.
    assert _signup(client, email="doc@example.org").status_code == 200
    assert len(mailer.sent) == 1
    # One week of news goes to the confirmed address with its stop link.
    ledger = FakeLedger()
    _run(real, mailer, ledger, {"D1": (M("C1", "aspirin"),)}, {"D1": (R("NCT00000001", ("D1",)),)})
    _run(real, mailer, ledger, {"D1": (M("C1", "aspirin"), M("C2", "newdrug"))}, {"D1": (R("NCT00000001", ("D1",)),)},
         day=MON + datetime.timedelta(days=7))
    weekly = mailer.sent[-1]
    assert weekly.to == "doc@example.org" and "newdrug" in weekly.text
    assert alerts.stop_url(subscriber.stop_token) in weekly.text
    assert weekly.headers["List-Unsubscribe"] == f"<{alerts.stop_url(subscriber.stop_token)}>"
    # One-click stop deletes the address at once.
    assert client.post(alerts.STOP_PATH, params={"t": subscriber.stop_token}).status_code == 200
    assert real.confirmed_for("cardiology") == ()
