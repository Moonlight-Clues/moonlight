"""Ticket INV3, item 3 (MAIN 16, 20 Dec 2026): the investors sign-in ends when the browser closes, or one hour after
sign-in, whichever comes first.

- The cookie is a session cookie: no Max-Age and no Expires, so the browser drops it when it closes.
- The signed value carries its own end, one hour after sign-in (SESSION_SECONDS = 60 * 60), and the server refuses a
  value past it, so a browser that keeps its session open still loses the page after an hour.
- HttpOnly, Secure, SameSite=Lax and the path stay as they were. No new words.
No network: the same made-up page.json and PDFs as INV1.
"""

import re
import time

from moonlight import investors
from tests.test_investors_inv1 import DECK, FAKE, STUDY, _enter, _get, on, private  # noqa: F401 (fixtures)


def test_one_hour():
    assert investors.SESSION_SECONDS == 60 * 60


def test_the_cookie_is_a_session_cookie_with_the_same_flags(on):
    r = _enter(on)
    assert r.status_code == 303
    cookie = r.headers["set-cookie"]
    assert not re.search(r"max-age", cookie, re.I) and not re.search(r"expires", cookie, re.I), cookie
    parts = [p.strip() for p in cookie.split(";")]
    assert parts[0].startswith(investors.COOKIE_NAME + "=v1.")
    assert parts[1:] == ["Path=/investors", "HttpOnly", "Secure", "SameSite=Lax"], parts


def test_the_signed_value_ends_one_hour_after_sign_in(on):
    value = investors.new_session(at=1_000_000_000)
    assert value.startswith("v1.{}.".format(1_000_000_000 + 3600))
    assert investors.session_ok(value, at=1_000_000_000 + 3599)
    assert not investors.session_ok(value, at=1_000_000_000 + 3600)


def test_a_value_older_than_one_hour_returns_the_gate(on):
    old = {investors.COOKIE_NAME: investors.new_session(at=time.time() - 3601)}
    page = _get(on, investors.PATH, old)
    assert page.status_code == 200 and investors.DOOR_TITLE in page.text and FAKE["cover"] not in page.text
    for name in ("deck.pdf", "study.pdf"):
        r = _get(on, investors.PATH + "/" + name, old)
        assert r.status_code == 401 and investors.DOOR_TITLE in r.text and b"%PDF" not in r.content


def test_a_fresh_value_returns_the_page_and_both_pdfs(on):
    fresh = {investors.COOKIE_NAME: investors.new_session(at=time.time() - 3500)}
    page = _get(on, investors.PATH, fresh)
    assert page.status_code == 200 and FAKE["cover"] in page.text
    assert _get(on, investors.PATH + "/deck.pdf", fresh).content == DECK
    assert _get(on, investors.PATH + "/study.pdf", fresh).content == STUDY
