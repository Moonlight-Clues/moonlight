"""Ticket DOCTOR3. Doctor View's weekly department alerts: the sign-up form, the confirm and stop pages, and the
two emails (confirm, weekly).

Behind DOCTOR_ALERTS_ENABLED (alerts_mail.enabled), off by default. Off: the department pages are byte for byte
what they were, every /alerts/ address is the plain 404, and nothing is sent. The form shows only on a department
page, so it also needs DOCTOR_VIEW_ENABLED. The homepage is untouched.

The subscribers live in DOCTOR2's store (Firestore). This module talks to it only through the five calls DOCTOR2
names: add_pending, confirm, stop, confirmed_for(department) and delete_expired. Mail goes through
alerts_mail's mailer (Resend in the deployed app, a fake one in tests).

How a sign-up goes:
    1. The form on a department page posts an email address and that department to /alerts/signup.
    2. The store keeps it as pending, and one confirm email goes out. Nothing else is sent until it is confirmed.
       The answer page is the same whether or not the address was already signed up, so it tells nobody that.
    3. The confirm link opens a page with a Confirm button. Only pressing it (a POST) confirms, so a mail
       scanner that opens links cannot confirm anyone.
    4. Every weekly email carries a stop link and the List-Unsubscribe headers (RFC 8058). The stop page has one
       Stop button; a mail app's one-click unsubscribe POSTs to the same address. Either way the store's stop()
       deletes the address at once. No sign-in.

These pages carry no visit counter and are never cached, because their addresses hold a token.

Words: every word constant below is signed by Shreshth (13 Dec 2026, ticket DOCTOR3b). The safety line and the
two trial lines reused from other pages are signed where they live.
"""

import dataclasses
import html
import re
import threading
import time
import urllib.parse
from collections import deque
from typing import Dict, Iterable, Optional, Protocol, Sequence, Tuple

from moonlight import alerts_mail, alerts_store, department_pages, disease_page, trials_page

esc = html.escape
enabled = alerts_mail.enabled

SITE = disease_page.SITE
SIGNUP_PATH = "/alerts/signup"
CONFIRM_PATH = "/alerts/confirm"
STOP_PATH = "/alerts/stop"
EMAIL_LIMIT = 254
TOKEN = re.compile(r"[A-Za-z0-9_\-]{16,128}")
EMAIL = re.compile(r"[^@\s<>\"',;:()\[\]\\]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9\-]{0,61}[A-Za-z0-9])?"
                   r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9\-]{0,61}[A-Za-z0-9])?)+")
HONEYPOT = "website"   # a field people never see; a filled one is a robot, quietly given the same answer
MAX_SIGNUPS = 5        # per visitor, in SIGNUP_WINDOW_SECONDS, in memory (per instance)
SIGNUP_WINDOW_SECONDS = 3600
MAX_CONFIRM_EMAILS = 3  # ticket DOCTOR3b: per address, in CONFIRM_WINDOW_SECONDS, in memory (per instance)
CONFIRM_WINDOW_SECONDS = 24 * 3600
LIST_CAP = 40          # lines of each kind in one weekly email; the rest is "and {n} more"

# The one line every page carries (signed, as add_page.SAFETY).
SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")

# ---------------------------------------------------------------- words: the form (signed Shreshth 2026-12-13)

FORM_TITLE = "Weekly alert for {department}"  # signed Shreshth 2026-12-13
FORM_LINE = ("One email a week with this department's newly listed approvals and newly recruiting trials. "  # signed Shreshth 2026-12-13
             "No email in a week with nothing new.")
FORM_LABEL = "Your email address"  # signed Shreshth 2026-12-13
FORM_BUTTON = "Sign up"  # signed Shreshth 2026-12-13
FORM_SMALL = ("Moonlight sends one email to confirm, and nothing else until you confirm. "  # signed Shreshth 2026-12-13
              "Every alert has a link that stops it and deletes your address.")
FORM_PRIVACY = "How Moonlight keeps your address"  # signed Shreshth 2026-12-13

# ---------------------------------------------------------------- words: the pages (signed Shreshth 2026-12-13)

SENT_TITLE = "Check your inbox"  # signed Shreshth 2026-12-13
SENT_LINE = ("If the address is right and not already signed up, an email is on its way. "  # signed Shreshth 2026-12-13
             "Open it and press Confirm to start your weekly alert. The link works for 7 days.")
BAD_EMAIL_TITLE = "That email address does not look right"  # signed Shreshth 2026-12-13
BAD_EMAIL_LINE = "Go back and check it, then sign up again."  # signed Shreshth 2026-12-13
SLOW_TITLE = "Please try again later"  # signed Shreshth 2026-12-13
SLOW_LINE = "There have been many sign-ups from here in the last hour."  # signed Shreshth 2026-12-13
DOWN_TITLE = "Sign-up is not working just now"  # signed Shreshth 2026-12-13
DOWN_LINE = "Please try again later."  # signed Shreshth 2026-12-13
NOT_WORKING_TITLE = "This is not working just now"  # signed Shreshth 2026-12-13
NOT_WORKING_LINE = "Nothing has changed. Please try again later."  # signed Shreshth 2026-12-13
CONFIRM_TITLE = "Confirm your weekly alert"  # signed Shreshth 2026-12-13
CONFIRM_LINE = "Press Confirm to start your weekly alert."  # signed Shreshth 2026-12-13
CONFIRM_BUTTON = "Confirm"  # signed Shreshth 2026-12-13
CONFIRMED_TITLE = "Your alert is on"  # signed Shreshth 2026-12-13
CONFIRMED_LINE = ("You will get an email in any week with something new in your department. "  # signed Shreshth 2026-12-13
                  "Every email has a link that stops it.")
STOP_TITLE = "Stop your weekly alert"  # signed Shreshth 2026-12-13
STOP_LINE = "Press Stop and Moonlight deletes your address straight away. All your alerts stop."  # signed Shreshth 2026-12-13
STOP_BUTTON = "Stop"  # signed Shreshth 2026-12-13
STOPPED_TITLE = "Your alert is stopped"  # signed Shreshth 2026-12-13
STOPPED_LINE = "Moonlight has deleted your address. You will get no more alerts."  # signed Shreshth 2026-12-13
DEAD_TITLE = "This link no longer works"  # signed Shreshth 2026-12-13
DEAD_CONFIRM_LINE = ("It may be more than 7 days old, or already used. "  # signed Shreshth 2026-12-13
                     "You can sign up again on any department page.")
DEAD_STOP_LINE = "If you pressed stop before, your address is already deleted."  # signed Shreshth 2026-12-13

# ---------------------------------------------------------------- words: the confirm email (signed Shreshth 2026-12-13)

CONFIRM_SUBJECT = "Confirm your Moonlight alert for {department}"  # signed Shreshth 2026-12-13
CONFIRM_MAIL_LINES = (  # signed Shreshth 2026-12-13
    "Someone asked for a weekly Moonlight alert for {department} to be sent to this address.",  # signed Shreshth 2026-12-13
    "To start it, open this link and press Confirm:",  # signed Shreshth 2026-12-13
)
CONFIRM_MAIL_IGNORE = ("If it was not you, do nothing. This alert does not start, and the request is deleted "  # signed Shreshth 2026-12-13
                       "after 7 days.")

# ---------------------------------------------------------------- words: the weekly email (signed Shreshth 2026-12-13)

WEEKLY_SUBJECT = "{department}: new on Moonlight this week"  # signed Shreshth 2026-12-13
WEEKLY_INTRO = "New on Moonlight this week in {department}."  # signed Shreshth 2026-12-13
APPROVED_HEAD = "Newly listed as approved"  # signed Shreshth 2026-12-13
APPROVED_ITEM = "{medicine}, for {disease}"  # signed Shreshth 2026-12-13
APPROVED_NOTE = ("Approved means approved in at least one country, according to the database. "  # signed Shreshth 2026-12-13
                 "A new listing is not always a new approval.")
TRIALS_HEAD = "Newly recruiting trials"  # signed Shreshth 2026-12-13
TRIALS_ITEM = "{title} ({nct}), for {disease}"  # signed Shreshth 2026-12-13
MORE = "and {n} more on the department page"  # signed Shreshth 2026-12-13
DEPARTMENT_LINK = "See the {department} page"  # signed Shreshth 2026-12-13
WHY_YOU_GET_THIS = "You get this because you signed up for {department} alerts on Moonlight."  # signed Shreshth 2026-12-13
STOP_LINK = "Stop all your Moonlight alerts and delete your address"  # signed Shreshth 2026-12-13
# Reused, signed where they live: a trial is not a prediction; not every trial is listed.
TRIAL_LINES = (trials_page.FOOT, disease_page.RECRUITING_CAUTION)


# ---------------------------------------------------------------- the store (DOCTOR2) and the mailer

class Subscriber(Protocol):
    email: str
    stop_token: str


class Pending(Protocol):
    email: str
    confirm_token: str


class Store(Protocol):
    """DOCTOR2's subscriber store (moonlight/alerts_store.py): its five module-level calls."""

    def add_pending(self, email: str, departments: Sequence[str]) -> Optional[Pending]: ...  # None: send nothing
    def confirm(self, token: str) -> object: ...  # the subscriber, or None
    def stop(self, token: str) -> bool: ...
    def confirmed_for(self, department: str) -> Iterable[Subscriber]: ...
    def delete_expired(self) -> int: ...


class StoreDown(RuntimeError):
    """The store could not be reached."""


_store: Optional[Store] = None
_mailer: Optional[alerts_mail.Mailer] = None


def store() -> Store:
    """DOCTOR2's store: the alerts_store module's own calls, which use Firestore. Tests replace this function."""
    global _store
    if _store is None:
        _store = alerts_store
    return _store


def mailer() -> alerts_mail.Mailer:
    """The mailer, made once. Tests replace this function."""
    global _mailer
    if _mailer is None:
        _mailer = alerts_mail.ResendMailer()
    return _mailer


# ---------------------------------------------------------------- small checks

def clean_email(text) -> Optional[str]:
    """The address as kept: spaces off the ends, the domain in small letters. None when it does not look like one."""
    if not isinstance(text, str):
        return None
    text = text.strip()
    if not text or len(text) > EMAIL_LIMIT or EMAIL.fullmatch(text) is None:
        return None
    local, _, domain = text.rpartition("@")
    return local + "@" + domain.lower()


def good_token(text) -> bool:
    return isinstance(text, str) and TOKEN.fullmatch(text) is not None


def confirm_url(token: str) -> str:
    return f"{SITE}{CONFIRM_PATH}?" + urllib.parse.urlencode({"t": token})


def stop_url(token: str) -> str:
    return f"{SITE}{STOP_PATH}?" + urllib.parse.urlencode({"t": token})


def department_url(slug: str) -> str:
    return SITE + department_pages.href(slug)


_clock = time.monotonic  # tests replace it


class _Window:
    """At most `limit` uses per key in the last `seconds`, kept in memory (per instance, gone on restart)."""

    def __init__(self, limit: int, seconds: float):
        self.limit, self.seconds = limit, seconds
        self.uses: Dict[str, deque] = {}
        self.lock = threading.Lock()

    def take(self, key: str, now: Optional[float] = None) -> Optional[float]:
        """Takes a place and hands back its stamp, or None when the key has used them all."""
        now = _clock() if now is None else now
        oldest = now - self.seconds
        with self.lock:
            for k in [k for k, times in self.uses.items() if times[-1] <= oldest]:
                del self.uses[k]
            times = self.uses.setdefault(key, deque())
            while times and times[0] <= oldest:
                times.popleft()
            if len(times) >= self.limit:
                return None
            times.append(now)
            return now

    def give_back(self, key: str, stamp: float) -> None:
        with self.lock:
            times = self.uses.get(key)
            if times is not None and stamp in times:
                times.remove(stamp)
                if not times:
                    del self.uses[key]

    def clear(self) -> None:
        with self.lock:
            self.uses.clear()


_signups = _Window(MAX_SIGNUPS, SIGNUP_WINDOW_SECONDS)
# Ticket DOCTOR3b: confirm emails per address. The key is the cleaned, lower-cased address; it lives only in
# this dictionary, for at most 24 hours, and is never logged.
_confirm_emails = _Window(MAX_CONFIRM_EMAILS, CONFIRM_WINDOW_SECONDS)


def take_signup_place(visitor: str, now: Optional[float] = None) -> bool:
    """False when this visitor already signed up MAX_SIGNUPS times in the last hour (in memory, per instance)."""
    return _signups.take(visitor, now) is not None


def forget() -> None:
    """Tests use it."""
    global _store, _mailer
    _signups.clear()
    _confirm_emails.clear()
    _store = _mailer = None


# ---------------------------------------------------------------- the flow

SENT, BAD_EMAIL, DOWN = "sent", "bad-email", "down"


def sign_up(email_text, department_slug: str, department_name: str) -> str:
    """Keep the address as pending for one department and send the confirm email. Answers SENT, BAD_EMAIL or DOWN.
    The answer is SENT whether or not the address was already there: the page must not tell anyone that.

    Ticket DOCTOR3b: at most MAX_CONFIRM_EMAILS confirm emails to one address in 24 hours. Over that, nothing is
    sent and the store is not touched (so the last link sent still works), and the answer is still SENT. A
    place is taken only for an email that goes out: when nothing is sent, it is given back."""
    email = clean_email(email_text)
    if email is None:
        return BAD_EMAIL
    key = email.lower()
    stamp = _confirm_emails.take(key)
    if stamp is None:      # over the cap: send nothing, say the same
        return SENT
    try:
        pending = store().add_pending(email, [department_slug])
    except alerts_store.BadSignup:
        _confirm_emails.give_back(key, stamp)
        return BAD_EMAIL
    except Exception:
        _confirm_emails.give_back(key, stamp)
        return DOWN
    if pending is None:    # already confirmed for this department: send nothing, say the same
        _confirm_emails.give_back(key, stamp)
        return SENT
    try:
        mailer().send(confirm_message(pending.email, department_name, pending.confirm_token))
    except Exception:
        _confirm_emails.give_back(key, stamp)
        return DOWN
    return SENT


def confirm(token) -> bool:
    if not good_token(token):
        return False
    try:
        return store().confirm(token) is not None
    except Exception as problem:
        raise StoreDown(type(problem).__name__) from None


def stop(token) -> bool:
    if not good_token(token):
        return False
    try:
        return bool(store().stop(token))
    except Exception as problem:
        raise StoreDown(type(problem).__name__) from None


# ---------------------------------------------------------------- the emails

_MAIL_STYLE = ("font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;font-size:15px;line-height:1.5;"
               "color:#14213D;max-width:600px")


def _mail_html(body: str) -> str:
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"></head>'
            f'<body><div style="{_MAIL_STYLE}">{body}</div></body></html>')


def confirm_message(email: str, department: str, token: str) -> alerts_mail.Message:
    url = confirm_url(token)
    lines = [line.format(department=department) for line in CONFIRM_MAIL_LINES]
    text = "\n\n".join([lines[0], lines[1] + "\n" + url, CONFIRM_MAIL_IGNORE, SAFETY]) + "\n"
    body = (f"<p>{esc(lines[0])}</p><p>{esc(lines[1])}<br>"
            f'<a href="{esc(url)}">{esc(url)}</a></p>'
            f"<p>{esc(CONFIRM_MAIL_IGNORE)}</p><p><small>{esc(SAFETY)}</small></p>")
    return alerts_mail.Message(email, CONFIRM_SUBJECT.format(department=department), text, _mail_html(body))


@dataclasses.dataclass(frozen=True)
class NewApproval:
    medicine: str
    disease: str
    disease_slug: str


@dataclasses.dataclass(frozen=True)
class NewTrial:
    nct: str
    title: str
    url: str
    disease: str
    disease_slug: str


@dataclasses.dataclass(frozen=True)
class Week:
    """What is new in one department this week. Empty: no email."""
    slug: str
    name: str
    approvals: Tuple[NewApproval, ...]
    trials: Tuple[NewTrial, ...]

    @property
    def empty(self) -> bool:
        return not self.approvals and not self.trials


def weekly_message(email: str, stop_token: str, week: Week) -> alerts_mail.Message:
    dept = week.name
    stop = stop_url(stop_token)
    page = department_url(week.slug)
    text = [WEEKLY_INTRO.format(department=dept)]
    body = [f"<p>{esc(WEEKLY_INTRO.format(department=dept))}</p>"]

    def more_line(n: int) -> Tuple[str, str]:
        words = MORE.format(n=n)
        return words + ": " + page, f'<li><a href="{esc(page)}">{esc(words)}</a></li>'

    if week.approvals:
        shown = week.approvals[:LIST_CAP]
        text.append(APPROVED_HEAD + "\n" + "\n".join(
            "- " + APPROVED_ITEM.format(medicine=a.medicine, disease=a.disease) + ": " + f"{SITE}/disease/{a.disease_slug}"
            for a in shown))
        items = "".join(
            f'<li>{esc(a.medicine)}, for <a href="{esc(f"{SITE}/disease/{a.disease_slug}")}">{esc(a.disease)}</a></li>'
            for a in shown)
        if len(week.approvals) > LIST_CAP:
            t, h = more_line(len(week.approvals) - LIST_CAP)
            text[-1] += "\n- " + t
            items += h
        text.append(APPROVED_NOTE)
        body.append(f"<h2 style=\"font-size:17px;margin:20px 0 6px\">{esc(APPROVED_HEAD)}</h2><ul>{items}</ul>"
                    f"<p><small>{esc(APPROVED_NOTE)}</small></p>")
    if week.trials:
        shown_t = week.trials[:LIST_CAP]
        text.append(TRIALS_HEAD + "\n" + "\n".join(
            "- " + TRIALS_ITEM.format(title=t.title, nct=t.nct, disease=t.disease) + ": " + t.url for t in shown_t))
        items = "".join(
            f'<li><a href="{esc(t.url)}">{esc(t.title)}</a> ({esc(t.nct)}), for '
            f'<a href="{esc(f"{SITE}/disease/{t.disease_slug}")}">{esc(t.disease)}</a></li>' for t in shown_t)
        if len(week.trials) > LIST_CAP:
            t, h = more_line(len(week.trials) - LIST_CAP)
            text[-1] += "\n- " + t
            items += h
        text.append(" ".join(TRIAL_LINES))
        body.append(f"<h2 style=\"font-size:17px;margin:20px 0 6px\">{esc(TRIALS_HEAD)}</h2><ul>{items}</ul>"
                    f"<p><small>{esc(' '.join(TRIAL_LINES))}</small></p>")
    link_words = DEPARTMENT_LINK.format(department=dept)
    why = WHY_YOU_GET_THIS.format(department=dept)
    text += [link_words + ": " + page, SAFETY, why + "\n" + STOP_LINK + ": " + stop]
    body.append(f'<p><a href="{esc(page)}">{esc(link_words)}</a></p>'
                f"<p><small>{esc(SAFETY)}</small></p>"
                f'<p><small>{esc(why)}<br><a href="{esc(stop)}">{esc(STOP_LINK)}</a></small></p>')
    headers = {"List-Unsubscribe": f"<{stop}>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}
    return alerts_mail.Message(email, WEEKLY_SUBJECT.format(department=dept), "\n\n".join(text) + "\n",
                               _mail_html("".join(body)), headers)


# ---------------------------------------------------------------- the form, on a department page

FORM_CSS = ('<style>.al-box{margin:20px 0;background:var(--paper);border:1px solid var(--line);border-radius:12px;'
            'padding:14px 16px}.al-box h2{font-family:"Space Grotesk",system-ui,sans-serif;font-size:18px;'
            'margin:0 0 4px}.al-box p{margin:4px 0;font-size:14px;line-height:1.45}.al-row{display:flex;'
            'flex-wrap:wrap;gap:8px;margin:10px 0 6px}.al-row label{flex-basis:100%;font-size:13px;font-weight:600}'
            '.al-row input[type=email]{flex:1 1 220px;min-height:44px;border:1px solid var(--line);border-radius:9px;'
            'padding:0 10px;font-size:15px;background:var(--paper);color:var(--navy)}.al-row button{min-height:44px;'
            'padding:0 18px;border:0;border-radius:9px;background:var(--night-fill,#287D7C);'
            'color:var(--night-fill-text,#fff);font-size:15px;font-weight:650}.al-hp{position:absolute;left:-9999px;'
            'width:1px;height:1px;overflow:hidden}.al-box small{font-size:12.5px;color:var(--muted)}</style>')
_FORM_SPOT = '<script type="application/json" id="dv-words">'


def signup_form(slug: str, name: str) -> str:
    return (f'<section class="al-box" aria-labelledby="al-h"><h2 id="al-h">{esc(FORM_TITLE.format(department=name))}'
            f'</h2><p>{esc(FORM_LINE)}</p>'
            f'<form method="post" action="{SIGNUP_PATH}"><input type="hidden" name="department" value="{esc(slug)}">'
            f'<div class="al-hp" aria-hidden="true"><label>Website <input type="text" name="{HONEYPOT}" '
            f'tabindex="-1" autocomplete="off"></label></div>'
            f'<div class="al-row"><label for="al-email">{esc(FORM_LABEL)}</label>'
            f'<input type="email" id="al-email" name="email" required maxlength="{EMAIL_LIMIT}" autocomplete="email">'
            f'<button type="submit">{esc(FORM_BUTTON)}</button></div></form>'
            f'<p><small>{esc(FORM_SMALL)} <a href="/privacy">{esc(FORM_PRIVACY)}</a>.</small></p></section>')


def with_signup_form(page: str, slug: str, name: str) -> str:
    """A department page with the form near its foot. api.py calls this only while DOCTOR_ALERTS_ENABLED is on."""
    if _FORM_SPOT not in page:
        return page
    page = page.replace(_FORM_SPOT, signup_form(slug, name) + "\n" + _FORM_SPOT, 1)
    return page.replace("</head>", FORM_CSS + "</head>", 1)


# ---------------------------------------------------------------- the small pages

def _page(title: str, lines: Sequence[str], extras: dict, form: str = "") -> str:
    """A small noindex page with no visit counter: its address may hold a token."""
    body = "".join(f"<p>{esc(line)}</p>" for line in lines) + form
    main = (f'<section id="results" class="results"><div id="found"><h1 id="disease-title">{esc(title)}</h1>'
            f"{body}</div></section>")
    head = disease_page._head(f"{title} | Moonlight", None, None, "noindex", extra_css=FORM_CSS[7:-8])
    return disease_page._shell(head, main, disease_page._footer(**extras), ' data-page="small"')


def _button(path: str, token: str, words: str) -> str:
    action = esc(f"{path}?" + urllib.parse.urlencode({"t": token}))
    return (f'<form method="post" action="{action}"><div class="al-row">'
            f'<button type="submit">{esc(words)}</button></div></form>')


def answer_page(which: str, extras: dict) -> str:
    title, line = {SENT: (SENT_TITLE, SENT_LINE), BAD_EMAIL: (BAD_EMAIL_TITLE, BAD_EMAIL_LINE),
                   DOWN: (DOWN_TITLE, DOWN_LINE), "slow": (SLOW_TITLE, SLOW_LINE)}[which]
    return _page(title, (line,), extras)


def confirm_page(token: str, extras: dict) -> str:
    if not good_token(token):
        return dead_page(CONFIRM_PATH, extras)
    return _page(CONFIRM_TITLE, (CONFIRM_LINE,), extras, _button(CONFIRM_PATH, token, CONFIRM_BUTTON))


def confirmed_page(extras: dict) -> str:
    return _page(CONFIRMED_TITLE, (CONFIRMED_LINE,), extras)


def stop_page(token: str, extras: dict) -> str:
    if not good_token(token):
        return dead_page(STOP_PATH, extras)
    return _page(STOP_TITLE, (STOP_LINE,), extras, _button(STOP_PATH, token, STOP_BUTTON))


def stopped_page(extras: dict) -> str:
    return _page(STOPPED_TITLE, (STOPPED_LINE,), extras)


def dead_page(path: str, extras: dict) -> str:
    return _page(DEAD_TITLE, (DEAD_STOP_LINE if path == STOP_PATH else DEAD_CONFIRM_LINE,), extras)


def down_page(extras: dict) -> str:
    return _page(DOWN_TITLE, (DOWN_LINE,), extras)


def not_working_page(extras: dict) -> str:
    """Confirm or Stop could not reach the store (ticket DOCTOR3b). Sign-up keeps down_page."""
    return _page(NOT_WORKING_TITLE, (NOT_WORKING_LINE,), extras)
