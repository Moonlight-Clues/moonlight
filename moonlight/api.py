"""The small API behind Sidha's page. Medicine first.

    GET /                                   the page (web/index.html).
                                            ?disease=<id> fills og:title
                                            from Open Targets. The browser
                                            title stays Moonlight (ticket 3.29).
    GET /corrections                        every change made by hand to the
                                            database's list (ticket 2.66),
                                            built from the lists at start-up
    GET /add                                how to add Moonlight to an AI assistant (GET /agents answers 302 to it)
                                            Off unless AGENTS_PAGE_ENABLED is set (tickets AG7, AG7b).
    GET /privacy                            what the site and the agent service count
                                            (ticket AG7b). Live, no switch.
    GET /api/search?q=                      matching diseases, best first, and "did you mean"
    GET /api/clues?disease_id=              the three tabs: approved, being studied
                                            and new clues. No explanations. Also
                                            "more_in_trials": the folded box under
                                            the In trials list (ticket 2.21), and
                                            "new_in_trials": the second folded box,
                                            under that one (ticket 2.24). Also
                                            "about_disease": Open Targets' own
                                            description and "also called" names.
                                            A medicine on the hand-written list of
                                            missing approvals (ticket 2.26) is in
                                            "approved", and nowhere else. Also
                                            "opposite_way_box": the ids of the
                                            new clues the page shows in the
                                            folded box at the bottom of the New
                                            clues tab (ticket 2.28). They are
                                            still in "new_clues". Also
                                            "wrong_approvals_box": the ids of
                                            the Approved cards the page shows
                                            in the folded box at the bottom of
                                            the Approved tab (ticket 2.27).
                                            They are still in "approved", or
                                            in "narrower" or "wider_group"
                                            (ticket 3.16).
                                            Also "no_regulator_box": the ids
                                            of the Approved cards the page
                                            shows in the folded box directly
                                            above that one: a grey line saying
                                            there is no regulator record, or
                                            only Japan's general list (ticket
                                            2.42). They are still in "approved"
                                            Also "supporting_box": the ids of
                                            the Approved cards the page shows
                                            in the folded box "Not a treatment
                                            for this disease.", straight under
                                            the main list (ticket SAFE8). They
                                            are still in "approved"
                                            Also, on every card of the In trials
                                            list and of the two boxes under it
                                            (ticket T3): "studies", up to 3
                                            of the card's trials for this
                                            disease, newest first, each
                                            nct_id, status, end, phases and
                                            role, and (ticket T4) url, and
                                            (ticket 3.40) start_year: the
                                            year the trial started, or null
                                            when the file's start date is
                                            unusable. Each recruiting trial
                                            has start_year the same way;
                                            "studies_url", the register's
                                            search for the card (ticket T4);
                                            "study_total", how many the
                                            trials file holds; and
                                            "trials_checked", the date that
                                            file was built. From
                                            moonlight/trials.sqlite, opened
                                            once at start. If the file is
                                            missing, none of the three is sent.
                                            Ticket R2: and "recruiting", last: the
                                            trials now recruiting for the disease,
                                            {checked, total, countries, trials},
                                            and (ticket R6) by_invitation_total and
                                            each country's by_invitation_count;
                                            or null if there is no trials file, it
                                            cannot be read, or it was checked more
                                            than 14 days ago.
    GET /api/explain?disease_id=&clue_id=   one clue's explanation
    GET /api/forwarded                      how many X-Forwarded-For entries
                                            this request holds: {"entries": N}.
                                            A count only (ticket 3.71)
    POST /api/report                        a visitor's report about one card,
                                            kept in Firestore by reports.py
                                            (ticket 3.3)

Run it with:  uvicorn moonlight.api:app

Nothing here fetches, filters, ranks or explains by itself. It asks
fetch.py, engine.py, rank.py and explain.py, and turns their answers into
JSON. Three kinds of medicine are named: new clues, medicines being studied,
and medicines already approved for the disease (ticket 5.3). Approved
medicines are in A to Z order, with no rank, no explanation and no ending.
Medicines that are not approved anywhere, or have an unclear link, are sent
as two counts and nothing else.

/api/explain looks the disease up again to find its clue. It gives
explain.py the Open Targets data version, so a finished explanation is
saved, and asking for the same clue again makes no Gemini call.

The cost guard (ticket 8.2, Kashish's decisions of 2026-11-16, and
ticket 6.1, "the hall problem"). Like a ticket counter with one small
notepad per visitor: each visitor may make 60 requests to /api/search in
any MINUTE_SECONDS, and, counted on a separate notepad, 30 NEW
explanations (the numbers are in MAX_A_MINUTE). At an event a whole hall
shares one Wi-Fi, so Moonlight sees the hall as one visitor.

Only an explanation that needs a new Gemini call goes on the notepad. A
request answered from a saved explanation is never written down and is
never refused, even when the visitor is over the limit. The request takes
a place on the notepad first, and gives it back once it is answered
without a new Gemini call (or not answered at all: a 404 or a 502).

One more than the limit gets HTTP 429 and the words in TOO_MANY, and
nothing is asked of Open Targets or Gemini. An explanation request over
the limit is only answered if the explanation was already handed out by
this program (explain.remembered): that lookup asks nobody anything.
A search longer than MAX_SEARCH_LETTERS is refused the same way, before
anything is sent anywhere.

Who is "one visitor"? Their address. On Cloud Run the direct caller is
always Google's front door, never the visitor, and the visitor's address
arrives in the X-Forwarded-For header. That header is a list. The visitor
can write anything they like at the start of it, and the front door adds
the address it really saw at the END. So Moonlight reads only the entry
PROXIES_IN_FRONT from the end (1: the last one) and ignores the rest.
Ticket 3.71: that number comes from the environment variable
PROXIES_IN_FRONT (a whole number from 1 to 5, else 1), read once at start.
With the load balancer in front of Cloud Run it may need to be 2: check
/api/forwarded, which counts the entries (never shows them), before
changing it.

Ticket 3.71, one front door. When CANONICAL_HOST is set (moonlightclues.com),
a GET or HEAD for any other host (compared without its port), like the
run.app address, is answered with a 301 to https://<CANONICAL_HOST>, same
path and query. /api/version and /api/forwarded are the exceptions, so a
deploy check can still ask the run.app address, and any other method (the
report POST) is answered normally. With no CANONICAL_HOST (tests, laptops)
nothing is redirected.

The notepads live in this program's memory and nowhere else. An address
is never printed, never written to a file and never sent to anyone, and
it is forgotten once its minute has passed.

Reports (ticket 3.3) have their own notepad, apart from the cost guard:
MAX_REPORTS in REPORT_WINDOW_SECONDS for each visitor. The same address
is the key, and the same holds: it is only a key in this program's
memory, never kept with a report, never printed, never written down.
"""

import datetime
import dataclasses
import types
import functools
import html
import json
import os
import pathlib
import re
import sqlite3
import threading
import time
import urllib.parse
import zlib
from collections import OrderedDict, deque
import contextlib
from concurrent.futures import ThreadPoolExecutor
from typing import Deque, Dict, Iterable, List, Optional, Sequence, Set, Tuple

import requests
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response
from starlette.concurrency import run_in_threadpool

from moonlight import abbreviations, approval_years, disease_index, disease_search, explain, protein, reports, translate, trials, trial_synonyms, version
from moonlight import api_counts, hand_list_moves, medicine_names, not_diseases, page_limit, site_chrome
from moonlight.engine import ApprovedMedicine, Neighbour, fetch_neighbours, find_clues
from moonlight.engine import OPPOSITE_LINE, WRONG_WARNING, looks_wrong, sort_into_tabs
from moonlight.engine import one_way_proteins, opposite_box, opposite_way
from moonlight.engine import confirm_by_label, confirmed_through_moves, no_regulator_box, wrong_approvals_box
from moonlight.engine import override_sources, source_overrides, source_unlinks, unlink_sources
from moonlight.engine import (earliest_first_approved, folded_first_years, join_list_records, link_pmda_summaries,
                              pmda_original_approvals, pmda_summaries, skip_boxed_pmda_summaries)
from moonlight.engine import leave_out, pushes_wrong_way, warning_words, wrong_way_line
from moonlight.engine import MORE_IN_TRIALS_ENDING, TrialMedicine, keep_out
from moonlight.engine import still_hide_from_trial_boxes  # ticket CORRTRIAL1
from moonlight.engine import HandApproval, added_by_hand, withdrawal_notes
from moonlight.engine import hand_withdrawal_notes, limit_notes, limits_by_hand
from moonlight.engine import (hidden_description_ids, wider_label_notes, wider_labels_by_hand,
                              without_hidden_description)
from moonlight.engine import withdrawals_by_hand
from moonlight.engine import discontinued_by_hand, discontinued_notes  # ticket 2.65
from moonlight.engine import card_notes, card_notes_by_hand  # ticket LBL1
from moonlight.engine import HandLabelLine, label_lines, label_lines_by_hand, supporting_box  # ticket SAFE8
from moonlight.engine import move_to_narrower, narrower_by_hand, narrower_hand_on  # ticket NARROW1
from moonlight.engine import DIAGNOSTIC_TAG, diagnostic_ids
from moonlight.engine import evidence_ids
from moonlight.engine import apply_trial_drops, apply_trial_remaps, studies_for_this_disease
from moonlight import corrections_page  # ticket 2.66
from moonlight import ot_copy  # ticket P3
from moonlight import fetch  # ticket SR1 (fetch.Match)
from moonlight import disease_page, what_changed  # disease_page: ticket P6; what_changed: ticket CHG1
from moonlight import medicine_page  # ticket MED3
from moonlight import one_search  # ticket HP-3
from moonlight import protein_page  # ticket PP-2
from moonlight import home_page, protein_shape  # ticket HP-4
from moonlight import investors  # ticket INV1
from moonlight import home_v3  # ticket HOME3
from moonlight import shape3d  # ticket 3D1
from moonlight import guide_page  # ticket HP-6
from moonlight import add_page, privacy_page  # tickets AG7, AG7b
from moonlight import moon  # ticket HP-8
from moonlight import data_json  # ticket DATA1
from moonlight import trials_page  # ticket TRIALS1
from moonlight import trial_lines  # ticket INT1
from moonlight import department_pages, departments, doctor_view  # tickets DOCTOR1b, DOCTOR1c
from moonlight import alerts  # ticket DOCTOR3
from moonlight import expanded_access, expanded_access_page  # ticket EA1
from moonlight import directory as directory_png  # ticket HOST2
from moonlight import protein_science  # ticket SCI1b
from moonlight import expanded_access_box  # ticket EA2
from moonlight.fetch import COPY, page as one_page  # ticket P3
from moonlight.engine import (CTGOV_ONLY_LINE, CTGOV_ONLY_NOTE, CTGOV_ONLY_SENT,
                              CTGOV_TRIAL_LINE, TRIALS_SOURCES_LINE, Tabs, _family_id,
                              place_matched, trials_count_line)
from moonlight.fetch import (
    FetchError,
    data_version,
    fetch_approved,
    fetch_disease,
    fetch_listed_medicines,
    fetch_targets,
    fetch_drug_facts,
    fetch_withdrawn,
    remembered_version,
    search_diseases,
    search_matches,
)
from moonlight.fetch import Listed, OnList, USE_BY_SECONDS
from moonlight.filter import NOT_APPROVED, UNCLEAR_LINK
from moonlight.rank import RULE_TEXT, Clue
from moonlight.records import Disease, Path

FONTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "web" / "fonts"
PAGE = pathlib.Path(__file__).resolve().parent.parent / "web" / "index.html"
TOP_TARGETS = 25  # the same number of proteins the terminal runner looks at

# Who wrote the disease's description. The page shows "Source: " and this.
DESCRIPTION_SOURCE = "Open Targets"

# The left-out groups, in the order they are sent. Counts only.
LEFT_OUT_GROUPS = (NOT_APPROVED, UNCLEAR_LINK)

# "Did you mean" is given up on after this long, counted from the start of
# the search: Gemini's 3 seconds, and 2 more to look its names up in Open
# Targets. The normal matches never wait longer than this for it.
DID_YOU_MEAN_SECONDS = translate.GEMINI_SECONDS + 2
# Where "did you mean" runs while the normal search runs.
_side_lane = ThreadPoolExecutor(max_workers=8, thread_name_prefix="did-you-mean")

# ---- the cost guard (ticket 8.2, ticket 6.1) ----
# Requests one visitor may make in a minute. Each lane has its own notepad.
# "explain" counts only explanations that need a new Gemini call.
MAX_A_MINUTE = {"search": 60, "explain": 30}
MINUTE_SECONDS = 60
MAX_SEARCH_LETTERS = 100  # the search box on the page stops here too
# Word for word from the ticket. The page shows exactly this.
TOO_MANY = "Too many requests. Please wait a minute."
# Kashish's exact words, 2026-11-16. The page cannot send a search this
# long (its box stops at 100), so this is only seen by someone who goes
# around the page.
TOO_LONG = "That search is too long. Please use 100 letters or fewer."
# How many services run between the visitor and this program, each adding
# one entry to the END of X-Forwarded-For. On Cloud Run with nothing else in
# front it is 1: Google's front door writes the address it saw last.
# Ticket 3.71: read once at start from the environment variable
# PROXIES_IN_FRONT when it is a whole number from 1 to 5, else 1, as before.
# With the load balancer in front, see how many entries arrive (the count
# at /api/forwarded) before setting it.
_PROXIES_ALLOWED = range(1, 6)


def _proxies_in_front(value: Optional[str]) -> int:
    """The setting as a number: a whole number from 1 to 5, else 1."""
    value = (value or "").strip()
    if re.fullmatch(r"[0-9]{1,2}", value) and int(value) in _PROXIES_ALLOWED:
        return int(value)
    return 1


PROXIES_IN_FRONT = _proxies_in_front(os.environ.get("PROXIES_IN_FRONT"))
FORWARDING_HEADER = "x-forwarded-for"

# One notepad per lane ("search", "explain") and visitor: the times of the
# requests that were answered in the last minute, oldest first.
_visits: Dict[Tuple[str, str], Deque[float]] = {}
_visits_lock = threading.Lock()
_swept_at = 0.0  # when the old notepads were last thrown away

# ---- the report counter (ticket 3.3) ----
# Reports one visitor may send in REPORT_WINDOW_SECONDS. Its own notepads,
# apart from the cost guard's, kept with the same lock.
MAX_REPORTS = 5
REPORT_WINDOW_SECONDS = 600
REPORT_ID_LIMIT = 64  # disease_id and medicine_id
REPORT_NAME_LIMIT = 200  # medicine_name
# Where a card can be, as the page sends it: its tab, and its folded box
# (None: the tab's own list). Anything else is refused, so no free words
# reach the database except the note.
REPORT_TABS = ("approved", "trials", "clues")
REPORT_BOXES = (None, "narrower", "wider", "no_regulator", "wrong", "supporting",
                "more_in_trials", "new_in_trials", "opposite_way")
# The address -> the times of its kept reports, oldest first.
_reports_sent: Dict[str, Deque[float]] = {}


def _now() -> float:
    """The cost guard's clock, in seconds. Tests replace this."""
    return time.monotonic()


def forget_visitors() -> None:
    """Throw every notepad away, the reports' one too."""
    global _swept_at
    with _visits_lock:
        _visits.clear()
        _swept_at = 0.0
        _reports_sent.clear()


def visitors_remembered() -> int:
    """How many notepads there are just now. A number, never an address."""
    with _visits_lock:
        return len(_visits)


def _forwarded_entries(request: Request) -> List[str]:
    """The entries of this request's X-Forwarded-For, in order, empty ones left out."""
    return [
        entry.strip()
        for value in request.headers.getlist(FORWARDING_HEADER)
        for entry in value.split(",")
        if entry.strip()
    ]


def _visitor(request: Request) -> str:
    """The address that tells one visitor from another.

    With a forwarding header: the entry PROXIES_IN_FRONT from the end
    (set from the environment at start, ticket 3.71), the one the
    outermost service we trust wrote: Google's front door on its own (1),
    or the load balancer in front of it. Earlier entries are whatever the
    visitor sent and are never trusted. With fewer entries than that, or
    no header (a laptop, a test): the direct caller. This value is only
    ever a key in _visits.
    """
    entries = _forwarded_entries(request)
    if len(entries) >= PROXIES_IN_FRONT:
        return entries[-PROXIES_IN_FRONT]
    return request.client.host if request.client else "unknown"


# One place on a notepad: whose notepad, and the time written on it.
_Place = Tuple[Tuple[str, str], float]


def _take_place(lane: str, request: Request) -> Optional[_Place]:
    """Write this request on the visitor's notepad and say where, or say
    None if the notepad is full.

    A request that is not written down does not make the wait any longer.
    """
    global _swept_at
    now = _now()
    oldest_kept = now - MINUTE_SECONDS
    key = (lane, _visitor(request))
    with _visits_lock:
        if now - _swept_at >= MINUTE_SECONDS:
            # Once a minute, notepads with nothing recent on them go in the bin.
            for old in [k for k, times in _visits.items() if times[-1] <= oldest_kept]:
                del _visits[old]
            _swept_at = now
        times = _visits.setdefault(key, deque())
        while times and times[0] <= oldest_kept:
            times.popleft()
        allowed = len(times) < MAX_A_MINUTE[lane]
        if allowed:
            times.append(now)
        elif not times:  # never left empty: the sweep reads the last entry
            del _visits[key]
    return (key, now) if allowed else None


def _give_back(place: _Place) -> None:
    """Rub one place off a notepad (ticket 6.1): the request did not need a
    new Gemini call after all."""
    key, written = place
    with _visits_lock:
        times = _visits.get(key)
        if times is None:
            return
        try:
            times.remove(written)
        except ValueError:
            return  # already gone with its minute
        if not times:  # never left empty: the sweep reads the last entry
            del _visits[key]


def _count_visit(lane: str, request: Request) -> None:
    """Write this request on the visitor's notepad, or refuse it with 429."""
    if _take_place(lane, request) is None:
        raise HTTPException(status_code=429, detail=TOO_MANY)


@contextlib.asynccontextmanager
async def _check_hand_lists(_app: FastAPI):
    """Ticket 2.39. Read the hand-written list of limited labels once before
    the app starts. A list not written the right way, or a card marked in
    both limits.json and approvals.json, stops the app with the engine's
    plain message, before any page is served. Ticket 2.51: the same for the
    hand-written withdrawals list. Ticket 3.17: the same for the
    hand-written list of labels the Source record opens. Ticket 2.63: the
    same for the hand-written list of wider labels. Ticket 2.68: the same
    for the list of PMDA English summaries."""
    limits_by_hand()
    withdrawals_by_hand()
    # Ticket 2.65: the hand-written discontinued list. A medicine that is
    # also on withdrawals.json stops the app here.
    discontinued_by_hand()
    diagnostic_ids("")  # ticket 3.10: the hand-written list of scan medicines
    source_overrides()
    source_unlinks()  # ticket CORR5: the hand-written list of links to take off a card
    # Ticket 2.63: the hand-written list of wider labels. A pair that is
    # also on corrections.json stops the app here.
    wider_labels_by_hand()
    card_notes_by_hand()  # ticket LBL1: the hand-written card notes
    label_lines_by_hand()  # ticket SAFE8: a pair that is also on corrections.json stops the app here
    trial_lines.hidden()  # ticket INT1: the stop reasons not shown
    if narrower_hand_on():
        narrower_by_hand()  # ticket NARROW1: read while its switch is on, never otherwise
    hidden_description_ids()  # ticket D2-F: the hand-written list of hidden descriptions
    pmda_summaries()
    # Ticket EA1. With EXPANDED_ACCESS_ENABLED on, the app does not start while any of its words is unsigned
    # (moonlight/expanded_access_words.json holds a row), while a left-out reason is not one of the five signed ones, or
    # while its three files cannot be read as they must be.
    # Off, nothing of it is read.
    if expanded_access.enabled():
        expanded_access_page.check(expanded_access.current())
        expanded_access_box.check({d.slug: d.name for d in departments.departments()})  # ticket EA2: the wide pages
    # Ticket 2.66. The public corrections page, built once from the lists.
    # An entry with no name in names.json, or no link, stops the app here:
    # the page never shows an ID or an empty link.
    global _corrections_page
    _corrections_page = corrections_page.page_html()  # checked here; drawn again below with the footer's facts
    # Ticket T3. The trials file, opened once. Missing or unreadable: the
    # page is served without trial details, as before, and the log says so.
    global _trials, _search
    _trials = trials.Trials.open()
    if trials_page.enabled() and _trials is not None:  # ticket TRIALS1: read the file once, off the request
        threading.Thread(target=_trials_index, daemon=True).start()
    # Ticket T7. The disease-search file, read once. Missing: the page is as before.
    _search = disease_search.SearchFile.open()
    # Ticket P6. pages.sqlite, opened once. Missing: no /disease/ page, the rest as before.
    global _pages
    _pages = disease_page.Pages.open()
    # Ticket IX1. The disease index's rows, read once. Missing: no /diseases page.
    global _index
    _index = disease_index.Index.open()
    # HP-1 (MAIN 8): /corrections carries the same footer as every page: build, Paper and data line.
    _corrections_page = corrections_page.page_html(**_index_extras())
    # Ticket MED3. moonlight/medicines.sqlite, opened only when the switch is on.
    global _medicines, _medicine_index
    if _medicine_pages_on():
        _medicines = medicine_page.Medicines.open()
        _medicine_index = medicine_page.index_of(_medicines) if _medicines is not None else None
    # Ticket PP-2. moonlight/proteins.sqlite, opened only when the switch is on. The protein page
    # reads each medicine's row from medicines.sqlite, so it opens that file too when the medicine
    # pages are off (their medicines are then named without links).
    global _proteins, _protein_medicines, _protein_index
    if _protein_pages_on():
        _proteins = protein_page.Proteins.open()
        _protein_medicines = _medicines if _medicines is not None else medicine_page.Medicines.open()
        _protein_index = protein_page.index_of(_proteins) if _proteins is not None else None  # ticket PP-3
    # Ticket HP-3. Every name the one search reads, held in memory. Only with ONE_SEARCH_ENABLED on.
    global _one_search
    if _one_search_on():
        known = _addresses()
        _one_search = one_search.Names.build(_pages, ot_copy.current(), _medicines,
                                             known[1] if known is not None else (),
                                             proteins=_proteins if _protein_pages_on() else None)
    # Ticket OLD1. Diseases only: the old box opens a disease and nothing else.
    global _old_search
    known = _addresses()
    _old_search = one_search.Names.build(_pages, ot_copy.current(), None, known[1] if known is not None else ())
    try:
        yield
    finally:
        opened, _trials = _trials, None
        if opened is not None:
            opened.close()


app = FastAPI(title="Moonlight", docs_url=None, redoc_url=None, openapi_url=None,
              lifespan=_check_hand_lists)
# Ticket R5. The site's own font, served from web/fonts/. The file name says
# what is in it and never changes for other content, so browsers may keep it
# for a year.
class _FontFiles(StaticFiles):
    def file_response(self, *args, **kwargs):
        answer = super().file_response(*args, **kwargs)
        answer.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return answer


app.mount("/fonts", _FontFiles(directory=FONTS_DIR, check_dir=False), name="fonts")


class _PreviewPages:
    """Ticket PRV1. With PREVIEW_MODE on, every HTML answer goes through _previewed. Off, the
    request goes straight through, untouched. Added before the gzip layer, so it sees the page
    unpressed; plain ASGI, so with the setting off the answer reaches the gzip layer exactly as it did."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not _preview_on():
            await self.inner(scope, receive, send)
            return
        start, chunks = {}, []

        async def hold(message):
            if message["type"] == "http.response.start":
                start.update(message)
                return
            chunks.append(message.get("body", b""))
            if message.get("more_body"):
                return
            body = b"".join(chunks)
            kind = dict((n.lower(), v) for n, v in start["headers"]).get(b"content-type", b"")
            if kind.startswith(b"text/html"):
                body = _previewed(body.decode("utf-8")).encode("utf-8")
                kept = [(n, v) for n, v in start["headers"] if n.lower() != b"content-length"]
                start["headers"] = kept + [(b"content-length", str(len(body)).encode())]
            await send(start)
            await send({"type": "http.response.body", "body": body})

        await self.inner(scope, receive, hold)


app.add_middleware(_PreviewPages)
# Ticket 3.6. Answers over 1000 bytes are gzipped for a browser that asks.
app.add_middleware(GZipMiddleware, minimum_size=1000)


# Ticket G8. HEAD is answered like GET: the same status and headers, no body.
# One general rule for every route (the home page, the API, and any route added
# later), so no GET answer changes. A HEAD is run as the GET, and the body
# pieces are dropped on the way out. A route with no GET (the report POST)
# answers a HEAD as it always did, with its own 405.
class _HeadLikeGet:
    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "HEAD":
            await self.inner(scope, receive, send)
            return

        async def without_body(message):
            if message["type"] == "http.response.body":
                if message.get("more_body"):
                    return  # a streamed piece: dropped; the last one ends the answer
                message = {"type": "http.response.body", "body": b""}
            await send(message)

        await self.inner({**scope, "method": "GET"}, receive, without_body)


app.add_middleware(_HeadLikeGet)


# Ticket CL5 (AUD1 5.3). Safety headers on every answer, set in one place.
# The frame rule is the only part of a Content-Security-Policy so far.
_SAFETY_HEADERS = (
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"content-security-policy", b"frame-ancestors 'none'"),
    (b"referrer-policy", b"strict-origin-when-cross-origin"),
    (b"strict-transport-security", b"max-age=31536000"),
)


# Ticket PRV1. A preview switch. OFF unless PREVIEW_MODE is 1, true, on or yes: with it off every
# answer is byte for byte what it was. On, a revision cannot be indexed or counted: every answer
# carries X-Robots-Tag: noindex, nofollow (over a page's own value), robots.txt disallows everything
# and names no sitemap, the Umami script is left out of every page, and the footer's build line
# adds " · preview". Nothing else changes. (The _one_front_door redirect is not touched: a preview
# revision is reached on its run.app address only if CANONICAL_HOST is removed from it.)
PREVIEW_SETTING = "PREVIEW_MODE"
PREVIEW_ROBOTS_TAG = b"noindex, nofollow"
PREVIEW_WORD = " \u00b7 preview"
_UMAMI_TAG = re.compile(r'<script\b[^>]*cloud\.umami\.is[^>]*>\s*</script>\n?', re.I)
_BUILD_LINE = re.compile(r'(<div class="build-line" id="build-line">)([^<]+)(</div>)')
# The home page's build line is empty in the file and filled by its script from /api/version, so on
# the home page a tiny script adds the word after that fill.
_PREVIEW_WATCH = (
    '<script>(function(){var l=document.getElementById("build-line");if(!l)return;'
    'function m(){var t=l.textContent;if(t&&t.slice(-10)!==" \u00b7 preview")l.textContent=t+" \u00b7 preview";}'
    'new MutationObserver(m).observe(l,{childList:true,characterData:true,subtree:true});m();})();</script>\n'
)


def _preview_on() -> bool:
    return os.environ.get(PREVIEW_SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def _previewed(text: str) -> str:
    """A page as a preview revision sends it: no Umami script, " · preview" on the build line."""
    text = _UMAMI_TAG.sub("", text)
    if '<p class="tagline">' in text and 'id="build-line"' in text and "</body>" in text:
        # HP-1: the home page (the one page with the tagline) now carries the server's build line too, but its
        # script writes the line again from /api/version, so there the word is still added by the watch.
        text = text.replace("</body>", _PREVIEW_WATCH + "</body>", 1)
    elif _BUILD_LINE.search(text):
        text = _BUILD_LINE.sub(lambda m: m.group(1) + m.group(2) + PREVIEW_WORD + m.group(3), text, count=1)
    elif 'id="build-line"' in text and "</body>" in text:
        text = text.replace("</body>", _PREVIEW_WATCH + "</body>", 1)
    return text


class _SafetyHeaders:
    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.inner(scope, receive, send)
            return

        async def with_headers(message):
            if message["type"] == "http.response.start":
                extra = list(_SAFETY_HEADERS)
                if _preview_on():
                    extra.append((b"x-robots-tag", PREVIEW_ROBOTS_TAG))  # PRV1: beats a page's own value
                ours = {name for name, _ in extra}
                kept = [(n, v) for n, v in message.get("headers", ()) if n.lower() not in ours]
                message = {**message, "headers": kept + extra}
            await send(message)

        await self.inner(scope, receive, with_headers)


# Ticket 3.71. One front door. Always answered, whatever the host: the
# deploy check asks /api/version at the run.app address, and
# /api/forwarded is how PROXIES_IN_FRONT is checked.
_ANY_HOST_PATHS = ("/api/version", "/api/forwarded")
# Only these are redirected. Anything else (the report POST) is answered
# normally, so a tab left open on the run.app address loses nothing.
_REDIRECTED_METHODS = ("GET", "HEAD")
_PORT = re.compile(r":[0-9]{1,5}$")


@app.middleware("http")
async def _one_front_door(request: Request, call_next):
    """With CANONICAL_HOST set, a GET or HEAD for any other host (the
    run.app address) gets a 301 to https://<CANONICAL_HOST>, same path and
    query. The host is compared without its port, so
    moonlightclues.com:443 is the canonical host. Not /api/version or
    /api/forwarded, and never another method. With no CANONICAL_HOST
    (tests, laptops), nothing changes. The page asks only same-site
    addresses, so on the canonical host none of its own requests is
    redirected.

    Ticket SEO1. An old /?disease=<id> that has a page is answered here,
    before the host hop, with one 301 straight to
    https://<CANONICAL_HOST>/disease/<slug>. A plain / is not touched."""
    straight = _straight_disease_redirect(request)
    if straight is not None:
        return straight
    chosen = _canonical_host()
    host = _PORT.sub("", request.headers.get("host", "").strip()).lower()
    if (chosen and request.method in _REDIRECTED_METHODS
            and request.url.path not in _ANY_HOST_PATHS
            and host != _PORT.sub("", chosen).lower()):
        path = request.scope.get("raw_path") or request.scope["path"].encode("utf-8")
        target = "https://" + chosen + path.decode("latin-1")
        query = request.scope.get("query_string", b"").decode("latin-1")
        if query:
            target += "?" + query
        return RedirectResponse(target, status_code=301)
    if request.method in _REDIRECTED_METHODS and request.url.path.rstrip("/").lower() in TRIALS_SHORT_ADDRESSES:
        # Ticket TRIALS1c: the short addresses, any case, with or without a closing slash. One 301 to /trials with the
        # query as it came; with TRIALS_PAGE_ENABLED off the plain 404 of /trials. In no sitemap.
        if not trials_page.enabled():
            return JSONResponse({"detail": "Not Found"}, status_code=404)
        query = request.scope.get("query_string", b"").decode("latin-1")
        return RedirectResponse(trials_page.PATH + ("?" + query if query else ""), status_code=301)
    return await call_next(request)


# Ticket BOT2. Four AI training crawlers get 403 with an empty body, by the name they
# put in User-Agent (case-insensitive substring). It answers before any page or data work.
# /robots.txt is exempt. Search
# and user-triggered agents (Claude-User, Claude-SearchBot, ChatGPT-User,
# OAI-SearchBot, PerplexityBot, Meta-ExternalFetcher ...) are not on the list.
# A crawler that hides its name is not caught.
BLOCKED_AI_BOTS = (
    "ClaudeBot",
    "GPTBot",
    "meta-externalagent",
    "CCBot",
    "Reflectionbot",
    "DataForSeoBot",
    "MJ12bot",
    "ElevenlabsCrawler",  # BOT3 (MAIN 14). ElevenlabsBot is not on the list and stays allowed.
)
_BLOCKED_AI_BOTS_LOWER = tuple(name.lower() for name in BLOCKED_AI_BOTS)
# Never answered 403 by name: robots.txt, and Glama's ownership claim file (its checker must always read it).
GLAMA_CLAIM_PATH = "/.well-known/glama.json"
_NEVER_BLOCKED_PATHS = ("/robots.txt", GLAMA_CLAIM_PATH)


class _BlockAiBots:
    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"] not in _NEVER_BLOCKED_PATHS:
            agent = b""
            for name, value in scope["headers"]:
                if name == b"user-agent":
                    agent = value
                    break
            agent = agent.decode("latin-1").lower()
            if any(bot in agent for bot in _BLOCKED_AI_BOTS_LOWER):
                await send({"type": "http.response.start", "status": 403,
                            "headers": [(b"content-length", b"0")]})
                await send({"type": "http.response.body", "body": b""})
                return
        await self.inner(scope, receive, send)


# Ticket BOT3 (MAIN 14). Per-address hourly limit on the entity pages (moonlight/page_limit.py),
# off unless RATE_LIMIT_ENABLED is set. Added before _BlockAiBots, so it sits inside it: a blocked
# crawler gets its 403 and is never counted. It sits outside every page and redirect middleware.
app.add_middleware(page_limit.PageLimit)
app.add_middleware(_BlockAiBots)

# Ticket METER1 (MAIN 18). One counting line a call to a data address (moonlight/api_counts.py), off
# unless API_COUNTS_ENABLED is set. Outside the blocks above, so a refused call is counted too.
app.add_middleware(api_counts.ApiCounts, routes=lambda: app.routes)

# Added after every other middleware, so it is the outermost: redirects,
# 404s and the other answers all carry the headers.
app.add_middleware(_SafetyHeaders)

# Ticket T3. moonlight/trials.sqlite, opened once when the app starts
# (_check_hand_lists). None until then, and for good if the file is missing.
_trials: Optional[trials.Trials] = None
# Ticket P6. moonlight/pages.sqlite (ticket P4), opened once when the app starts.
_pages: Optional[disease_page.Pages] = None
# Ticket IX1. moonlight/disease_index/diseases.json, read once when the app starts.
_index: Optional[disease_index.Index] = None
# Ticket MED3. moonlight/medicines.sqlite and the /medicines index made from it. Both stay None
# unless MEDICINE_PAGES_ENABLED is on when the app starts.
_medicines: Optional[medicine_page.Medicines] = None
_medicine_index: Optional[disease_index.Index] = None
# Ticket HP-3. The one search's names. None unless ONE_SEARCH_ENABLED is on when the app starts.
_one_search: Optional[one_search.Names] = None
# Ticket OLD1. The diseases the old box's /api/search reads, built the same way, whatever the
# switches say. None with no pages.sqlite: the old box then finds nothing.
_old_search: Optional[one_search.Names] = None
OLD_SEARCH_ROWS = 10  # as many rows as the old box got from Open Targets
# Ticket 2.66. The corrections page, built when the app starts.
_corrections_page: Optional[str] = None
# Ticket T7. moonlight/disease_search.sqlite, opened once at the same time.
_search: Optional[disease_search.SearchFile] = None

# Ticket 3.6. The finished /api/clues answer for each disease, kept in
# memory like a tray of finished plates: (disease id, Open Targets data
# version) -> (answer, when it was kept). The use-by age is fetch.py's, the
# tray holds at most ANSWERS_KEPT diseases (the oldest is dropped) and only
# good answers go on it. A new deploy starts with an empty tray, which is
# right: the hand-written lists change only with a deploy.
ANSWER_USE_BY_SECONDS = USE_BY_SECONDS
ANSWERS_KEPT = 200
_answers: "OrderedDict[Tuple[str, str], Tuple[dict, float]]" = OrderedDict()
_answers_lock = threading.Lock()


# MAIN 9 fix on AG1. The data addresses' own keep of the clue answer: (disease id, copy release) ->
# (answer, when it was kept). api.clues still asks live Open Targets for the disease's record and family,
# and the tray above only fills when the live data version is known, so without this every data call
# (every MCP call: that service has no Firestore cache) would be an Open Targets call. Good answers only.
DATA_CLUES_KEPT = 2000
DATA_CLUES_SECONDS = 24 * 60 * 60
_data_clues: "OrderedDict[Tuple[str, str], Tuple[dict, float]]" = OrderedDict()
_data_clues_lock = threading.Lock()


def forget_answers() -> None:
    """Empty the tray of finished answers, and the data addresses' clue keep. Tests use it."""
    with _answers_lock:
        _answers.clear()
    with _data_clues_lock:
        _data_clues.clear()
    what_changed.forget()


def _kept_answer(disease_id: str, version: str) -> Optional[dict]:
    """The finished answer for this disease and version, or None if there is
    none or it is past its use-by age."""
    with _answers_lock:
        found = _answers.get((disease_id, version))
        if found is None:
            return None
        answer, kept_at = found
        if not 0 <= _now() - kept_at <= ANSWER_USE_BY_SECONDS:
            del _answers[(disease_id, version)]
            return None
        return answer


def _keep_answer(disease_id: str, version: str, answer: dict) -> None:
    """Put a good answer on the tray. A disease kept again becomes the newest;
    over ANSWERS_KEPT, the oldest goes."""
    with _answers_lock:
        _answers.pop((disease_id, version), None)
        _answers[(disease_id, version)] = (answer, _now())
        while len(_answers) > ANSWERS_KEPT:
            _answers.popitem(last=False)


class _Found:
    """Everything worked out for one disease in one request."""

    def __init__(self, disease: Disease, tray: Dict[str, List[Path]], listed: List[Listed],
                 withdrawn_listed: List[Listed] = (), neighbours: List[Neighbour] = (),
                 on_list: List[OnList] = (), by_hand: List[HandApproval] = ()):
        self.disease = disease
        # Ticket P3. Where the page came from (fetch.COPY or fetch.LIVE) and
        # its release, set by _find. None when the page was built elsewhere.
        self.source: Optional[str] = None
        self.release: Optional[str] = None
        # by_hand (ticket 2.26): the hand-written list's entries for this
        # disease. Each is on the main Approved list and nowhere else.
        # Ticket OT2 (MAIN 9, 7 Dec): a confirmed entry keyed by a retired id puts its medicine on
        # this successor's main Approved list (engine.confirmed_through_moves).
        on_list = apply_trial_remaps(on_list, disease.id)  # ticket REMAP1
        on_list = apply_trial_drops(on_list, disease.id)  # ticket OBS34: signed rows only
        tabs = sort_into_tabs(tray, listed, withdrawn_listed, neighbours, on_list, by_hand,
                              confirmed_moved=confirmed_through_moves(disease.id),
                              disease_id=disease.id)  # ticket TRIALGAP3
        # Ticket NARROW1. With NARROWER_HAND_LIST_ENABLED on, a main card whose label names a
        # narrower form (narrower_hand.json) goes in the narrower box. Off: tabs as it was.
        tabs = move_to_narrower(tabs, disease.id)
        # Ticket CORR5. A card on source_unlinks.json for this page stops showing a link that
        # is another medicine's label. Only that link comes off. No card moves by it.
        tabs = unlink_sources(tabs, disease.id)
        # A to Z. Not clues: no rank, never explained. Ticket 2.42: a card on
        # the hand-written list of confirmed approvals for this disease shows
        # its label as source and has no grey line. No card moves by it.
        # Ticket 3.17: a card on source_overrides.json for this page opens
        # the medicine's own current label as its Source record. Only that
        # link changes, here and in both folded boxes. No card moves by it.
        # Ticket 2.68: a main-list card with JAPAN_LINE that
        # pmda_summaries.json names for this page shows the PMDA line and
        # opens the English summary. It then leaves the Japan folded box.
        self.approved = override_sources(
            link_pmda_summaries(confirm_by_label(tabs.approved, disease.id), disease.id),
            disease.id)
        # Ticket 2.68: main list only. An entry for a card in the narrower or
        # wider-group box is logged and skipped; those cards are not changed.
        skip_boxed_pmda_summaries(tabs.narrower + tabs.wider_group, disease.id)
        # Approved only for a wider group (ticket 2.12): the folded box.
        self.wider_group = override_sources(tabs.wider_group, disease.id)
        # Approved only for a narrower disease (ticket 2.14): its own folded box.
        self.narrower = override_sources(tabs.narrower, disease.id)
        self.new_clues = tabs.new_clues
        self.being_studied = tabs.being_studied
        self.left_out = tabs.left_out
        # In a trial for the disease, on none of the proteins (ticket 2.21):
        # the folded box under the In trials list. Their names are not added
        # to known_names below: the explainer's check is as it was.
        self.more_in_trials = tabs.more_in_trials
        # In a trial for the disease, approved for nothing (ticket 2.24):
        # the second folded box. Their names are not added either.
        self.new_in_trials = tabs.new_in_trials
        # Ticket 2.31. Which Approved-tab cards carry the withdrawal line:
        # card id -> the engine's words. Worked out from the same lists.
        # No card is hidden or moved by it.
        # Ticket 2.51: the hand-written withdrawals add the same key to the
        # main list's cards they name. The database's own line wins: a card
        # never shows both.
        # Ticket 2.65: a region entry (W4) names its medicine on every page,
        # in the main list and both folded boxes; the database's line still
        # wins over it. The discontinued line (W5) comes last: it takes the
        # place of any other withdrawal line on the Approved tab.
        self.withdrawal_notes = {
            **hand_withdrawal_notes(tabs, disease.id, listed, on_list, neighbours),
            **withdrawal_notes(tabs, on_list, neighbours),
            **discontinued_notes(tabs, listed, on_list, neighbours),
        }
        # Ticket 2.39. Which cards of the main Approved list carry the "only
        # some people" line because limits.json marks them: card id -> the
        # engine's words. Worked out from the same lists. Nothing moves.
        self.limit_notes = limit_notes(tabs, disease.id, listed, on_list)
        # Ticket 2.63 (W1). Which cards of the main Approved list carry the
        # wider-label line because wider_labels.json names them: card id ->
        # the engine's words, with the label's group. Nothing moves.
        self.wider_label_notes = wider_label_notes(tabs, disease.id, listed, on_list)
        # Ticket SAFE8. Which cards of the main Approved list label_lines.json
        # names: card id -> its entry (the grey line and its label link).
        self.label_lines = label_lines(tabs, disease.id, listed, on_list)
        # Ticket LBL1. Which Approved-tab cards (main list and both folded
        # boxes) carry a hand note from card_notes.json: card id -> the file's
        # words. Worked out from the same lists, with the Source records as
        # shown (a note is about the label the card opens). Nothing moves.
        self.card_notes = card_notes(
            # a plain copy of the lists as shown, not a new Tabs (nothing else builds one here)
            types.SimpleNamespace(**{**{f.name: getattr(tabs, f.name) for f in dataclasses.fields(tabs)},
                                     "approved": self.approved, "narrower": self.narrower,
                                     "wider_group": self.wider_group}),
            disease.id, listed, on_list, neighbours)
        # Ticket 3.11. Each medicine's trial links for THIS disease, read
        # from the disease's own list. They only pick which of a main In
        # trials card's own links it opens. Nothing moves or is counted.
        self.studies = studies_for_this_disease(on_list)
        # Every medicine name Moonlight met, shown or not. Only the
        # explainer's check sees these. They are never sent to anyone.
        names = set()
        for paths in tray.values():
            for path in paths:
                names.add(path.medicine.name)
                names.update(form.name for form in path.medicine.forms)
        # Also the ones only on the disease's own list, or on a parent's or child's.
        for medicine in tabs.approved + tabs.narrower + tabs.wider_group:
            if medicine.added_from_label:
                # Added by hand (ticket 2.26). Its name comes from a file,
                # not from Open Targets, so it is not added: the
                # explainer's check is as it was.
                continue
            names.add(medicine.name)
            names.update(medicine.forms)
        self.known_names = names


def _known_medicine_ids(found: _Found, on_list, tray) -> Set[str]:
    """Ids the page has already met, so a matched salt is not fetched again."""
    known = set()
    for entry in on_list:
        known.add(_family_id(entry.medicine))
        known.update(form.id for form in entry.medicine.forms)
    for paths in tray.values():
        for path in paths:
            known.add(_family_id(path.medicine))
            known.update(form.id for form in path.medicine.forms)
    for medicine in (found.approved + found.narrower + found.wider_group
                     + found.more_in_trials + found.new_in_trials
                     + found.being_studied + found.new_clues):
        known.add(getattr(medicine, "id", None) or _family_id(medicine.medicine))
    known.discard(None)
    return known


def _apply_matched(found: _Found, on_list, tray) -> None:
    """Ticket T7. Matched medicines Open Targets has no trial for.

    The disease-search file is read, not searched again. A disease it skipped,
    or a file it does not have, leaves the tabs as they are. A drug question
    that fails does not take the page down: those medicines are left out.
    """
    row = None if _search is None else _search.get(found.disease.id)
    found.search = row
    found.grey = set()
    found.extra_ncts = {}
    if row is None or not row.stored or not row.matched:
        return
    need = [item.medicine_id for item in row.matched
            if item.medicine_id not in _known_medicine_ids(found, on_list, tray)]
    facts = {}
    if need:
        try:
            facts = fetch_drug_facts(need)
        except (FetchError, requests.RequestException):
            facts = {}  # the page still opens; these medicines are left out
    blocked = looks_wrong(found.disease.id) | pushes_wrong_way(found.disease.id)
    placed = place_matched(Tabs(
        approved=found.approved, being_studied=found.being_studied, new_clues=found.new_clues,
        left_out=found.left_out, wider_group=found.wider_group, narrower=found.narrower,
        more_in_trials=found.more_in_trials, new_in_trials=found.new_in_trials,
    ), on_list, tray, row.matched, facts, blocked)
    found.being_studied = placed.being_studied
    found.new_clues = placed.new_clues
    found.more_in_trials = placed.more_in_trials
    found.new_in_trials = placed.new_in_trials
    found.grey = placed.grey
    found.extra_ncts = placed.extra_ncts
    found.held = placed.held  # on a hand list for this disease: not added


def _page_release(source: str) -> Optional[str]:
    """Ticket P3. The release a page was drawn from, for the page's release
    line: the copy's when the page came from the copy; the live release a
    page asked live came from. None when there is no copy: the page then
    reads /api/version as before."""
    if ot_copy.release() is None:
        return None
    return ot_copy.release() if source == COPY else remembered_version()


def _find(disease_id: str) -> _Found:
    """Disease -> its top proteins and its own medicine list -> the three tabs."""
    try:
        # Ticket P3. The whole page from one place: Moonlight's copy when it
        # holds this disease, live when it does not. Never both.
        with one_page(disease_id) as source:
            disease = fetch_disease(disease_id)
            if disease is None:
                raise HTTPException(status_code=404, detail="Open Targets does not know this disease.")
            targets = fetch_targets(disease, TOP_TARGETS)
            tray = find_clues(disease, targets)
            on_list = fetch_listed_medicines(disease)  # the same saved answer again
            # MAIN 8 (FOLD1): a medicine's list rows, every form's, join its paths.
            tray = join_list_records(tray, on_list)
            found = _Found(disease, tray, fetch_approved(disease),
                           fetch_withdrawn(disease),  # the same saved answer, not a new question
                           fetch_neighbours(disease),  # one step up and one step down
                           on_list,
                           added_by_hand(disease.id))  # a file, not a question (ticket 2.26)
            _apply_matched(found, on_list, tray)  # ticket T7
            found.source = source
            found.release = _page_release(source)
        return found
    except (FetchError, requests.RequestException):
        raise HTTPException(
            status_code=502, detail="Could not get the data from Open Targets."
        ) from None


def _clue_id(clue: Clue) -> str:
    """The id shared by a medicine and its tablet forms (as in rank.py)."""
    first = clue.medicine.forms[0]
    return first.parent_id or first.id


def _first_link(sources) -> Optional[str]:
    for source in sources:
        if source.startswith("https://"):
            return source
    return None


def _one_source(clue: Clue, this_disease: Iterable[str] = ()) -> Optional[str]:
    """One link, from the strongest protein that has one. None if there is none.

    Ticket 3.11. this_disease holds the links of the medicine's trial
    reports for the page's disease (engine.studies_for_this_disease). The
    card's own links are read in the same order as before; the first one
    that is in this_disease wins. If none is, the card keeps the link it
    had: the first https one. Only the link is chosen: the count, the
    stage and the words of the card stay as they are.

    Ticket 3.13. If none of the card's own links is in this_disease, a
    study in this_disease is opened anyway: Open Targets holds it under
    another of its records for this medicine and this disease (the
    disease's own list). The first https one in A to Z order, so the
    page is the same every time. If this_disease has none, the card
    keeps the link it had, as before.
    """
    links = [source for path in clue.paths for source in path.sources]
    this_disease = set(this_disease)
    return (_first_link(link for link in links if link in this_disease)
            or _first_link(sorted(this_disease))
            or _first_link(links))


def _proteins_json(clue: Clue, one_way: Optional[Dict[str, str]] = None,
                   with_function: bool = False) -> List[dict]:
    """The proteins of one medicine, strongest first, with points and direction.

    Ticket 3.8. with_function is only given for a clue card (a new clue or
    a medicine being studied). Then a protein carries "function": one
    sentence on what it does, UniProt's words as cleaned by protein.py.
    A protein with no sentence has no such key.

    Ticket 3.1. On the same clue cards only, a protein also carries
    "evidence": the ids of the kinds of evidence its line names
    (engine.evidence_ids), in the engine's order. Only the ids: the page
    holds the words. A protein whose line would name nothing has no such
    key. An Approved card is never given with_function, so it has neither.

    Ticket 3.7. one_way is only given for a new clue or a medicine being
    studied: the proteins the main Approved list turns one way
    (engine.one_way_proteins). A protein the clue turns the other way
    carries "opposite_way": the engine's line, word for word. Any other
    protein has no such key. An Approved card is never given one_way.
    """
    opposite = opposite_way(clue, one_way) if one_way else set()
    machine_of: Dict[str, Tuple[int, bool]] = {}
    for number, machine in enumerate(clue.machines, start=1):
        for path in machine:
            machine_of[path.target.id] = (number, len(machine) > 1)

    proteins = []
    for path in clue.paths:  # a Clue keeps its paths strongest first
        number, shared = machine_of[path.target.id]
        proteins.append(
            {
                "symbol": path.target.symbol,
                # Whole points out of 100, rounded the way explain.py does.
                "points": round(float(f"{path.score:.2f}") * 100),
                "direction": path.direction,
                "machine": number,  # proteins with the same number are one machine
                "piece_of_machine": shared,
            }
        )
        if path.target.id in opposite:
            proteins[-1]["opposite_way"] = OPPOSITE_LINE  # the engine's words
        if with_function:
            function = protein.sentence(path.target.function_texts)
            if function:
                proteins[-1]["function"] = function
            kinds = evidence_ids(path.target)
            if kinds:
                proteins[-1]["evidence"] = list(kinds)  # ids only, never words
    return proteins


def _clue_json(clue: Clue, disease: Disease, one_way: Optional[Dict[str, str]] = None,
               studies: Optional[Dict[str, Set[str]]] = None) -> dict:
    """One clue's facts. No explanation, so this is quick.

    one_way (ticket 3.7) is handed on to _proteins_json.

    studies (ticket 3.11) is only given for a card on the main In trials
    list: family id -> its trial links for this disease. It only changes
    which of the card's own links is its source (_one_source).
    """
    # The names, the points and the ending come from explain.py, so a card
    # and its explanation always say the same thing.
    facts = explain.facts_for(clue, disease)
    return {
        "id": _clue_id(clue),
        "medicine": facts["medicine"]["name"],
        "forms": facts["medicine"]["forms"],
        "proteins": _proteins_json(clue, one_way, with_function=True),
        "reports": clue.reports,
        "source": _one_source(clue, (studies or {}).get(_clue_id(clue), ())),
        "trial_phase": facts.get("trial_phase"),  # only for being studied
        "ending": explain.ending_for(facts),
    }


def _approved_json(medicine: ApprovedMedicine, wrong: Iterable[str] = (),
                   words: Optional[Dict[str, str]] = None,
                   notes: Optional[Dict[str, str]] = None,
                   limits: Optional[Dict[str, str]] = None,
                   diagnostic: Iterable[str] = (),
                   wider: Optional[Dict[str, str]] = None,
                   hand_notes: Optional[Dict[str, str]] = None,
                   lines: Optional[Dict[str, HandLabelLine]] = None) -> dict:
    """One medicine already approved for the disease. It is not a clue, so
    it has no rank, no explanation and no ending.

    proteins is empty when the medicine acts on none of the top proteins.
    label is only there for a medicine found on a parent or child entry.

    Ticket 2.13. proof_note is only there when Japan's general list is the
    card's only approval receipt. Ticket 2.68: with PMDA's English summary,
    proof_note is the engine's PMDA line and source is the summary. warning is only there when the medicine's
    id is in wrong: the corrections list for this disease. Neither moves
    the card or takes anything off it.

    Ticket 2.18. words says which red words each listed card shows
    (engine.warning_words): its own entry's. A card in wrong that words
    does not name shows WRONG_WARNING, as before.

    Ticket 2.17. proof_note also carries the engine's other grey line: the
    card's medicine has no approval report from a regulator. One card has
    at most one grey line, and the Japan line comes first.

    Ticket 2.14. source is the engine's choice (source_record): an exact
    approval receipt, else Japan's general list, else the link shown before.

    Ticket 2.26. For a medicine added from the hand-written list of missing
    approvals, proof_note is the engine's line for it and source is the
    label written in the file. Both are the engine's choice, as above.

    Ticket 2.33. A card added from the hand-written list whose entry is
    limited gains the key limit_note: the engine's words, a second grey
    line. Its proof_note is unchanged.

    Ticket 2.39. limits says which cards the database records carry the
    same line because limits.json marks them (engine.limit_notes): card id
    -> the engine's words. Such a card gains the same key, limit_note.
    Only the main Approved list is handed limits.

    Ticket 2.31. notes says which cards carry the withdrawal line
    (engine.withdrawal_notes): card id -> the engine's words. Such a card
    gains the key withdrawal_note. Every other card has no such key. It is
    a second grey line, in its own key: proof_note and warning are as they
    were, and a card may carry all three.

    Ticket 3.10. diagnostic holds the ids of the scan medicines for this
    disease (engine.diagnostic_ids). Such a card gains the key
    diagnostic_tag: the engine's word. Nothing else on it changes.

    Ticket 2.63 (W1). wider says which cards of the main Approved list carry
    the wider-label line (engine.wider_label_notes): card id -> the engine's
    words. Such a card gains the key wider_label_note. Every other
    card has no such key. Only the main Approved list is handed wider.

    Ticket LBL1. hand_notes says which cards (main list and both folded
    boxes) carry a hand note (engine.card_notes): card id -> the words in
    card_notes.json. Such a card gains the key hand_note, last. Every other
    card has no such key.

    Ticket SAFE8. lines says which cards of the main Approved list label_lines.json
    names (engine.label_lines): card id -> its entry. Such a card gains two keys,
    after hand_note: label_note, the engine's line, and label_note_url, the link
    to the label that was read. Every other card has neither.
    """
    # explain.py's own way of writing a name, so "SILDENAFIL" is written
    # "Sildenafil" here exactly as a clue's name is.
    display = explain._display
    item = {
        "id": medicine.id,
        "medicine": medicine_names.shown(medicine.id, display(medicine.name)),  # NAME1: the plain name
        "forms": medicine_names.shown_forms(medicine.id, [display(name) for name in medicine.forms]),  # MAIN 9
        "proteins": _proteins_json(medicine.clue) if medicine.clue else [],
        "reports": medicine.reports,
        "source": medicine.source_record,
    }
    if medicine.label:
        item["label"] = medicine.label  # the engine's words, never changed here
    if medicine.proof_note:
        item["proof_note"] = medicine.proof_note  # the engine's words too
    if medicine.limit_note:
        item["limit_note"] = medicine.limit_note  # the engine's words, never typed here
    elif medicine.id in (limits or {}):
        item["limit_note"] = limits[medicine.id]  # the engine's words, never typed here
    if medicine.id in wrong:
        item["warning"] = (words or {}).get(medicine.id, WRONG_WARNING)
    if medicine.id in (notes or {}):
        item["withdrawal_note"] = notes[medicine.id]  # the engine's words, never typed here
    if medicine.id in diagnostic:
        item["diagnostic_tag"] = DIAGNOSTIC_TAG  # the engine's word, never typed here
    if medicine.id in (wider or {}):
        item["wider_label_note"] = wider[medicine.id]  # the engine's words, never typed here
    if medicine.id in (hand_notes or {}):
        item["hand_note"] = hand_notes[medicine.id]  # the file's words, never typed here
    if medicine.id in (lines or {}):
        item["label_note"] = lines[medicine.id].line  # the engine's words, never typed here
        item["label_note_url"] = lines[medicine.id].label
    return item


def _more_in_trials_json(medicine: TrialMedicine) -> dict:
    """One card of a box under the In trials list (tickets 2.21 and 2.24).

    The medicine, its trial stage and its source link. It is not a clue,
    so it has no proteins, no points and no reports count, and it is never
    explained. The stage is written the way an In
    trials card writes it. ending is the engine's one sentence, word for
    word (Kashish, 23 Nov): not a clue's ending, which speaks of a protein.
    """
    display = explain._display
    return {
        "id": medicine.id,
        "medicine": medicine_names.shown(medicine.id, display(medicine.name)),  # NAME1: the plain name
        "forms": medicine_names.shown_forms(medicine.id, [display(name) for name in medicine.forms]),  # MAIN 9
        "trial_phase": explain._phase_words(medicine.stage) if (
            medicine.stage.startswith("PHASE_") or medicine.stage.startswith("EARLY_PHASE_")
        ) else "",
        "source": medicine.source_record,
        "ending": MORE_IN_TRIALS_ENDING,  # the engine's words, never changed here
    }


def _add_trials(cards: Iterable[dict], links: Dict[str, Set[str]], disease_name: str,
                boxes: Sequence[list] = ()) -> None:
    """Ticket T3. Give each trial card up to 3 of its trials, newest first,
    the trial total and the date the trials file was checked.

    cards are the cards of the In trials list and of the two folded boxes
    under it. links is engine.studies_for_this_disease: family id -> the
    card's trial links for this disease. Nothing else on a card changes.
    Ticket T4: each trial also has its ClinicalTrials.gov "url", and each card
    "studies_url", from trials.py, so the page holds no address of its own.
    All or none: if the file cannot be read for one card, no card gets the
    new fields and the page is served as before.
    Ticket 3.31. boxes are the two folded boxes. Once the trial fields are on,
    each is re-sorted in place by its card's newest known start date, newest
    first. The sort is stable: ties and cards with no known date keep the
    order they came in (highest phase, then A to Z). The date is internal and
    is taken off the card. Without the file, the order is not touched.
    """
    if _trials is None:
        return
    cards = list(cards)
    # NAME1: a trial is matched to the card by the database name, as before the plain names, so the
    # trial rows do not change. The register's search link names what the card shows (MAIN 9).
    found = _trials.for_cards([(links.get(card["id"], ()),
                                [medicine_names.database_name(card.get("id")) or card["medicine"], *card["forms"]])
                               for card in cards], disease_name=disease_name)
    if found is None:
        return
    newest = {}
    for card, new in zip(cards, found):
        new = dict(new)
        newest[id(card)] = new.pop("newest_start", None)
        if "studies_url" in new:
            new["studies_url"] = trials.studies_url(disease_name, card["medicine"])
        card.update(new)
    for box in boxes:
        box.sort(key=lambda card: (newest.get(id(card)) is None,
                                   -newest[id(card)].toordinal() if newest.get(id(card)) else 0))


RECRUITING_USE_BY_DAYS = 14  # ticket R2: older than this, the trials file is not shown

# Ticket TR3b. Trials that two models agreed are unrelated to one disease
# (TR1 + TR2, 4 Dec), linked by Open Targets, so the drop list cannot take
# them out. Hidden from that disease's Recruiting now panel only (MAIN 8,
# decision d): card trial rows, the count line and which tab or box a
# medicine is in are not touched. Deleted in the 26.12 move.
TRIALS_HIDDEN_FILE = pathlib.Path(__file__).with_name("trials_hidden.json")


def read_hidden_trials(path: pathlib.Path = TRIALS_HIDDEN_FILE) -> Dict[str, frozenset]:
    """disease id -> the NCT numbers hidden on its page. Each entry must hold
    disease_id, nct_id and source; anything else stops the app starting."""
    entries = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(entries, list):
        raise ValueError("trials_hidden.json must hold a list.")
    hidden: Dict[str, set] = {}
    for entry in entries:
        if not (isinstance(entry, dict) and set(entry) == {"disease_id", "nct_id", "source"}
                and all(isinstance(entry[key], str) and entry[key] for key in entry)):
            raise ValueError(f"trials_hidden.json: bad entry {entry!r}")
        for disease_id in hand_list_moves.applies_to(entry["disease_id"]):  # ticket OT2 (MAIN 9)
            hidden.setdefault(disease_id, set()).add(entry["nct_id"].upper())
    return {disease_id: frozenset(ncts) for disease_id, ncts in hidden.items()}


_HIDDEN_TRIALS = read_hidden_trials()


def _today() -> datetime.date:
    return datetime.date.today()


def _recruiting(disease_id: str, file: Optional[trials.Trials],
                today: Optional[datetime.date] = None) -> Optional[dict]:
    """Ticket R2. The recruiting trials for a disease, or None.

    {"checked", "total", "by_invitation_total",
     "countries": [{"name", "count", "by_invitation_count"}, ...], "trials": [...]}.
    trials is everything trials.recruiting_for gives, in its order (recruiting
    newest first, then by invitation newest first: ticket R6). "total" and
    each country's "count" are the RECRUITING trials only, as before R6: the
    page's big number, first sentence and country picker use them. Ticket R6
    (D7): "by_invitation_total" and each country's "by_invitation_count" are
    the ENROLLING_BY_INVITATION trials, counted apart. countries holds only
    countries with at least one trial of either kind, A to Z; a trial in
    three countries counts in each. All or none: no file, a file that cannot
    be read, or a checked date more than 14 days before today gives None, and
    the rest of the answer is served as before.
    Ticket TR3b: a trial on moonlight/trials_hidden.json for this disease is
    left out before anything is counted, so the numbers match the list.
    """
    if file is None:
        return None
    today = today or _today()
    try:
        checked = datetime.date.fromisoformat(file.checked)
        if (today - checked).days > RECRUITING_USE_BY_DAYS:
            return None
        items = file.recruiting_for(disease_id, today=today)
        hidden = _HIDDEN_TRIALS.get(disease_id, frozenset())  # ticket TR3b
        items = [item for item in items if str(item.get("nct_id") or "").upper() not in hidden]
        # Ticket TRIALSYN1. Synonym trials with 5 conditions or fewer join the
        # direct list. The switch is off unless TRIALS_SYNONYMS_ENABLED is set,
        # and then this adds nothing and the list stays the one above.
        if trial_synonyms.enabled():
            have = {str(item.get("nct_id") or "").upper() for item in items}
            for extra in trial_synonyms.direct_items(disease_id):
                nct = str(extra.get("nct_id") or "").upper()
                if nct and nct not in have and nct not in hidden:
                    items.append(extra)
                    have.add(nct)
        counts: Dict[str, List[int]] = {}  # name -> [recruiting, by invitation]
        totals = [0, 0]
        for item in items:
            kind = 1 if item.get("status") == trials.BY_INVITATION else 0
            totals[kind] += 1
            for name in set(item["countries"]):
                counts.setdefault(name, [0, 0])[kind] += 1
    except (sqlite3.Error, zlib.error, ValueError, TypeError, KeyError, AttributeError):
        return None  # api.py never logs (test_82); trials.py logs its own read errors
    return {"checked": file.checked, "total": totals[0], "by_invitation_total": totals[1],
            "countries": [{"name": name, "count": counts[name][0],
                           "by_invitation_count": counts[name][1]} for name in sorted(counts)],
            "trials": items}


def _about_json(disease: Disease) -> dict:
    """The disease in Open Targets' own words (ticket 5.5).

    The description is sent word for word. Nothing here, and nothing
    anywhere else in Moonlight, writes one: if Open Targets has none, the
    description is "" and there is no source, so the page shows neither.
    The "also called" names are Open Targets' exact ones, as it spells them
    and in its order. The disease's own name is not repeated among them.
    Ticket D2-F: a disease on moonlight/hidden_descriptions.json is sent
    with no description and no source; its names stay.
    """
    own_name = " ".join(disease.name.lower().split())
    return without_hidden_description(disease.id, {
        "description": disease.description,
        "source": DESCRIPTION_SOURCE if disease.description else None,
        "also_called": [
            name for name in disease.also_called
            if " ".join(name.lower().split()) != own_name
        ],
    })


def _shown_new_clues(found: _Found) -> Tuple[List[Clue], int]:
    """The New clues tab without the medicines left out by hand for this
    disease, and how many of them there were (ticket 2.18). The engine
    reads the hand-written list. Only New clues is handed to it."""
    return leave_out(found.new_clues, pushes_wrong_way(found.disease.id))


# Ticket 3.29. The browser tab stays "Moonlight" on every page, so a visit
# counter whose guard fails cannot learn the disease (MAIN 5, 27 Nov).
# A link preview reads og:title: "<Open Targets name> · Moonlight".
_HOME_TITLE = "Moonlight"
_OG_TITLE_TAG = '<meta property="og:title" content="Moonlight">'


def _og_title(disease_id: str) -> str:
    """The link-preview title for this address.

    Open Targets' own name when the id is known. "Moonlight" when the
    address has no disease, the id is unknown, or Open Targets does not
    answer: the page still opens. The browser <title> is never this.
    """
    if not disease_id:
        return _HOME_TITLE
    try:
        disease = fetch_disease(disease_id)
    except (FetchError, requests.RequestException):
        return _HOME_TITLE
    if disease is None:
        return _HOME_TITLE
    return f"{disease.name} · {_HOME_TITLE}"


def _with_og_title(page: str, og_title: str) -> str:
    """Fill og:title. Leave <title> as Moonlight.

    The name is escaped, so a character in it cannot become a tag.
    """
    if og_title == _HOME_TITLE:
        return page
    safe = html.escape(og_title, quote=True)
    return page.replace(
        _OG_TITLE_TAG, f'<meta property="og:title" content="{safe}">', 1)


# Ticket 3.50. One address per disease for search engines: every tab and
# order of a disease points to /?disease=<id>. The page file carries the
# home tag; the server swaps in this request's own.
_CANONICAL_TAG = '<link rel="canonical" href="/">'
# A disease id is a prefix, an underscore and a code: MONDO_0015924, EFO_0000270,
# Orphanet_558. Anything else gets the home address.
_DISEASE_ID = re.compile(r"[A-Za-z][A-Za-z0-9]{0,19}_[A-Za-z0-9]{1,30}")
_HOST = re.compile(r"[A-Za-z0-9.-]+(:[0-9]{1,5})?")


def _public_url(path: str) -> str:
    """Ticket SEO1. With CANONICAL_HOST set, a redirect's Location is the
    absolute https address, so a browser that arrived on http or another host
    does not take another hop. With it unset, the path stays relative."""
    host = _canonical_host()
    if host and path.startswith("/"):
        return "https://" + host + path
    return path


def _disease_page_target(location: str) -> bool:
    """True when this Location is a /disease/<slug> page. /diseases, the index, is not."""
    path = location.split("?", 1)[0]
    if "://" in path:
        path = path[path.find("/", path.find("://") + 3):] or "/"
    return path.startswith("/disease/")


TRIALS_SHORT_ADDRESSES = frozenset(("/trial", "/findyourtrial", "/clinicaltrials", "/clinicaltrial"))  # ticket TRIALS1c


def _straight_disease_redirect(request: Request) -> Optional[RedirectResponse]:
    """Ticket SEO1. On /, with a disease id, the redirects on and a canonical
    host, one hop to that id's page. A missing id, a measurement, a bad id
    and a plain / fall through, so those answers stay as they are. guide=1
    still wins, as the route does."""
    if request.method not in _REDIRECTED_METHODS or request.scope.get("path") != "/":
        return None
    if not _canonical_host() or not _redirects_on():
        return None
    disease = request.query_params.get("disease", "").strip()
    if not disease:
        return None
    if guide_page.enabled() and request.query_params.get("guide") == "1":
        return None
    answer = _old_link_redirect(request, disease)
    if answer is None:
        return None
    location = answer.headers.get("location", "")
    if not _disease_page_target(location):
        return None
    if not location.startswith("https://"):
        return RedirectResponse(_public_url(location), status_code=answer.status_code)
    return answer


def _canonical_host() -> str:
    """The setting CANONICAL_HOST when it is plainly a host name, else ""
    (as if it were not set). Used by the canonical link and, since ticket
    3.71, by the redirect to the one front door."""
    chosen = os.environ.get("CANONICAL_HOST", "").strip()
    return chosen if chosen and _HOST.fullmatch(chosen) else ""


def _origin(request: Request) -> str:
    """scheme://host of this request, so it stays right after a domain switch.
    Behind Cloud Run the scheme is in X-Forwarded-Proto. A host that is not
    plainly a host name gives "" (a path-only address).

    Optional setting CANONICAL_HOST (like moonlightclues.com): when it is set
    to a plain host name, the address is always https://<CANONICAL_HOST>,
    whatever this request's host or scheme. A value that is not plainly a
    host name is ignored, as if it were not set."""
    chosen = _canonical_host()
    if chosen:
        return f"https://{chosen}"
    scheme = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
    if scheme not in ("http", "https"):
        scheme = request.url.scheme
    host = request.headers.get("host", "")
    if not _HOST.fullmatch(host):
        return ""
    return f"{scheme}://{host}"


def _with_canonical(page: str, origin: str, disease_id: str) -> str:
    """Write <link rel="canonical">. The id is checked against the id format
    and escaped as og:title is; a malformed one gives the home address."""
    path = "/"
    if _DISEASE_ID.fullmatch(disease_id):
        path = "/?disease=" + html.escape(disease_id, quote=True)
    tag = f'<link rel="canonical" href="{html.escape(origin, quote=True)}{path}">'
    return page.replace(_CANONICAL_TAG, tag, 1)


# Ticket G1 (P5). Old links /?disease=<id> -> 301 to /disease/<slug>.
# The /disease/<slug> page is built later (P6), so the redirect sits behind a
# setting that is OFF unless it is set to 1, true, on or yes. With it off
# nothing here runs and the page is exactly as it was.
REDIRECT_SETTING = "DISEASE_ADDRESS_REDIRECTS"
ADDRESSES_FILE = pathlib.Path(__file__).resolve().parent / "addresses.json"
# Only these parts of an old address say which view to show; the rest is dropped.
_KEPT_QUERY = ("tab", "order")


def _redirects_on() -> bool:
    return os.environ.get(REDIRECT_SETTING, "").strip().lower() in ("1", "true", "on", "yes")


@functools.lru_cache(maxsize=None)
def _addresses() -> Optional[Tuple[Dict[str, str], frozenset]]:
    """(id -> slug, measurement ids) from moonlight/addresses.json, read once
    (when first needed). A missing or unreadable file gives None: no redirect."""
    try:
        data = json.loads(ADDRESSES_FILE.read_text(encoding="utf-8"))
        slugs, measurements = data["slugs"], data["measurements"]
        if not (isinstance(slugs, dict) and isinstance(measurements, list)):
            return None
        return dict(slugs), frozenset(measurements)
    except (OSError, ValueError, KeyError, TypeError):
        return None


# Ticket OT2. Addresses that moved with an Open Targets release
# (scripts/build_addresses.py --moves): a retired id (or one that became a
# measurement) and its old address go to its successor's page, or to the A to Z
# list when it has none; a renamed disease's old address goes to its new one.
# Always on: an old address in the file has no page of its own any more.
MOVED_FILE = pathlib.Path(__file__).resolve().parent / "moved_addresses.json"
# MAIN 9 (6 Dec): OT2's moved addresses (disease, medicine and protein) answer 302 until this is on.
# Off at merge; a later ticket turns it on a week after 26.12 is live.
MOVED_PERMANENT_SETTING = "MOVED_ADDRESSES_PERMANENT"


def _moved_status() -> int:
    on = os.environ.get(MOVED_PERMANENT_SETTING, "").strip().lower() in ("1", "true", "on", "yes")
    return 301 if on else 302
A_TO_Z = "/diseases"


@functools.lru_cache(maxsize=None)
def _moves() -> Tuple[Dict[str, Optional[str]], Dict[str, Optional[str]]]:
    """(old id -> successor id or None, old address -> id or None) from
    moonlight/moved_addresses.json, read once. A missing or broken file moves nothing."""
    try:
        data = json.loads(MOVED_FILE.read_text(encoding="utf-8"))
        ids: Dict[str, Optional[str]] = {}
        slugs: Dict[str, Optional[str]] = {}
        for old_id, entry in data["retired"].items():
            ids[old_id] = entry["to"]
            slugs[entry["slug"]] = entry["to"]
        for old_slug, disease_id in data["renamed"].items():
            slugs[old_slug] = disease_id
        return ids, slugs
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}, {}


# Ticket OT2b (MAIN 9, 7 Dec 2026). Old ids a release names in a disease's obsoleteTerms, and the
# disease each goes to (scripts/build_obsolete_ids.py): answered like a moved id, one hop to the page.
OBSOLETE_FILE = pathlib.Path(__file__).resolve().parent / "obsolete_ids.json"


@functools.lru_cache(maxsize=None)
def _obsolete() -> Dict[str, str]:
    """old id -> the id of its page, from moonlight/obsolete_ids.json, read once. A missing or broken
    file maps nothing."""
    try:
        found = json.loads(OBSOLETE_FILE.read_text(encoding="utf-8"))["ids"]
        return {str(old): str(to) for old, to in found.items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


@functools.lru_cache(maxsize=None)
def _gone() -> frozenset:
    """Ticket GONE1. The retired ids and addresses that have no page to go to: moved_addresses.json's
    retired entries with no successor (their id and their address), and obsolete_ids.json's no_page
    and clashes. Each answers 410. A missing or broken file adds nothing."""
    found = set()
    try:
        for old_id, entry in json.loads(MOVED_FILE.read_text(encoding="utf-8"))["retired"].items():
            if entry["to"] is None:
                found.update((old_id, entry["slug"]))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    try:
        data = json.loads(OBSOLETE_FILE.read_text(encoding="utf-8"))
        found.update(str(old) for old in data["no_page"])
        found.update(str(old) for old in data["clashes"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return frozenset(found)


def _gone_answer() -> HTMLResponse:
    """Ticket GONE1: 410 and the short page in the site's layout (W_GONE, UNSIGNED), never indexed."""
    return _disease_answer(disease_page.gone_page(**_index_extras()), status=410, noindex=True)


def _moved_to(disease_id: Optional[str]) -> str:
    """The page an old address goes to: the id's own page, else the A to Z list."""
    slug = _pages.slug_of(disease_id) if disease_id and _pages is not None else None
    return "/disease/" + urllib.parse.quote(slug, safe="-") if slug else A_TO_Z


def _moved_redirect(old: str, tab: str = "", order: str = "") -> Optional[RedirectResponse]:
    """The redirect (302, or 301 with MOVED_ADDRESSES_PERMANENT) for an old id or address in
    moved_addresses.json, or an old id in obsolete_ids.json (ticket OT2b), or None."""
    ids, slugs = _moves()
    if old in ids:
        target = _moved_to(ids[old])
    elif old in slugs:
        target = _moved_to(slugs[old])
    elif old in _obsolete():  # ticket OT2b: an id an earlier release retired
        target = _moved_to(_obsolete()[old])
    else:
        return None
    return RedirectResponse(target + (_kept_query(tab, order) if target != A_TO_Z else ""),
                            status_code=_moved_status())


def _old_link_redirect(request: Request, disease: str) -> Optional[RedirectResponse]:
    """The 301 for an old /?disease=<id> link, or None to serve the page as
    today. A badly made id and a measurement go to the home page. An id with
    a slug goes to /disease/<slug>, keeping only tab and order. Any other id
    (not in the file) is served as today: it may be new in a later release."""
    if not disease:
        return None
    if not _DISEASE_ID.fullmatch(disease):
        return RedirectResponse("/", status_code=301)
    found = _addresses()
    if found is None:
        return None
    slugs, measurements = found
    moved = _moved_redirect(disease, request.query_params.get("tab", ""), request.query_params.get("order", ""))
    if moved is not None:  # ticket OT2: a retired id goes to its successor
        return moved
    if disease in measurements:
        return RedirectResponse("/", status_code=301)
    slug = slugs.get(disease)
    if slug is None:
        return None
    # Ticket P6: an id with no row in pages.sqlite keeps today's page. With no
    # pages file at all (tests of ticket P5), the address file alone decides.
    if _pages is not None and not _pages.has_id(disease):
        return None
    kept = [(key, request.query_params[key]) for key in _KEPT_QUERY if request.query_params.get(key)]
    target = "/disease/" + urllib.parse.quote(slug, safe="-")
    if kept:
        target += "?" + urllib.parse.urlencode(kept, quote_via=urllib.parse.quote)
    return RedirectResponse(_public_url(target), status_code=301)


@app.get("/", response_class=HTMLResponse)
def page(request: Request, disease: str = ""):
    """The page. With ?disease=<id>, og:title is already filled in.

    WhatsApp and other link previews do not run the page's script, so
    the name has to be in the HTML itself (ticket 3.29). It goes in
    og:title, not in the browser title. The name is Open Targets' own.
    Ticket 3.50: the canonical link is written here too.
    """
    disease = disease.strip()
    if guide_page.enabled() and request.query_params.get("guide") == "1":
        return RedirectResponse(guide_page.PATH, status_code=302)  # ticket HP-6: not for good, the switch can go off
    if disease in _gone():
        return _gone_answer()  # ticket GONE1: a retired id with no page to go to
    if _redirects_on():
        moved = _old_link_redirect(request, disease)
        if moved is not None:
            return moved
    text = _with_og_title(PAGE.read_text(encoding="utf-8"), _og_title(disease))
    # Ticket HP-1 (MAIN 8): the one header and the one footer, like every page. Every switch off and no facts:
    # the page is byte for byte the file. Drawn first, so HP-4's home (below) keeps them.
    text = site_chrome.with_home_chrome(text, **_index_extras())
    if _home_v3_on():  # ticket HOME3: the new home; DOCTOR1h's row is a card here, so with_home_row is not called
        text = _home_v3(text)
    elif _home_v2_on():
        sky = moon.svg(_now_utc()) if _home_sky_on() else None  # ticket HP-8: the moon at this request
        text = home_page.render(text, _home_rows(), proteins=protein_shape.enabled(), moon_svg=sky,
                                trials=_trials_home_count())  # ticket HP-4; TRIALS1
        departments_n = _departments_home_count()
        if departments_n is not None:  # ticket DOCTOR1h: one new row, second in "Or browse"; off, byte for byte
            text = department_pages.with_home_row(text, departments_n)
    elif _medicine_pages_on():
        text = _with_medicine_link(text)  # ticket UI1: off, the page is byte for byte the file
    if guide_page.enabled():
        text = guide_page.with_home_links(text)  # ticket HP-6: off, the page is byte for byte the file
    if investors.enabled():
        text = investors.with_footer_link(text)  # ticket INV1: one footer link; off, byte for byte as before
    answer = HTMLResponse(_with_canonical(text, _origin(request), disease))
    answer.headers["Cache-Control"] = disease_page.CACHE_CONTROL  # ticket CL5
    return answer


# Ticket HP-4. The home page as design A (HP1 study, step 3 A). OFF unless HOME_V2_ENABLED is 1, true,
# on or yes: with it off, the home page is web/index.html byte for byte, as before. On: home_page.py
# draws the new home, its box sends q to /search (ticket HP-3: turn ONE_SEARCH_ENABLED on with it), and
# ticket HP-5: /diseases and /medicines drop their own search boxes for the header's search (HP-1).
HOME_V2_SETTING = home_page.SETTING


def _home_v2_on() -> bool:
    return home_page.enabled_value(os.environ.get(HOME_V2_SETTING))


# Ticket HP-8. "Night sky" (HP2 study): OFF unless HOME_SKY_ENABLED is 1, true, on or yes, and only with
# HOME_V2_ENABLED on. Off, the home page is exactly HP-4's. The moon is drawn for the moment of each request
# (UTC); the page's caching is unchanged (shared caches keep it 10 minutes).
HOME_SKY_SETTING = home_page.SKY_SETTING


def _home_sky_on() -> bool:
    return home_page.enabled_value(os.environ.get(HOME_SKY_SETTING))


# Ticket HOME3. The new home page (canvas "HOME3: home page study"), OFF unless HOME_V3_ENABLED is 1, true, on or
# yes. Off: the home page is exactly as before. On: home_v3.py draws it, with or without HOME_V2_ENABLED and
# HOME_SKY_ENABLED; every count on it is read from the build here, never typed.
HOME_V3_SETTING = home_v3.SETTING


def _home_v3_on() -> bool:
    return home_v3.enabled_value(os.environ.get(HOME_V3_SETTING))


def _home_v3(text: str) -> str:
    rows = {kind.lower(): n for kind, n, _ in _home_rows()}
    found = home_v3.cards(diseases=rows.get("diseases"), medicines=rows.get("medicines"),
                          proteins=rows.get("proteins"), departments=_departments_home_count(),
                          trials=_trials_home_count(), expanded_access=_expanded_access_home_count())
    proteins = _proteins if _protein_pages_on() else None
    links = home_v3.try_links(_pages, _medicines.links() if _medicine_pages_on() and _medicines is not None else None,
                              proteins.links() if proteins is not None else None)
    disease = home_v3.disease_example(_pages)
    protein = home_v3.protein_example(disease, proteins)
    return home_v3.render(text, proteins=protein_shape.enabled(), moon_svg=moon.svg(_now_utc()), found=found,
                          links=links, disease=disease, protein=protein)


def _now_utc() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def _expanded_access_home_count() -> Optional[int]:
    """Pass EXP1c: how many records /expanded-access shows (EA1's data), for the home page's Expanded access card;
    None (no card) while EXPANDED_ACCESS_ENABLED is off. Read only with the switch on."""
    if not expanded_access.enabled():
        return None
    return len(expanded_access.current().entries)


def _departments_home_count() -> Optional[int]:
    """Ticket DOCTOR1h: how many departments the Doctor View index counts; None (no row) while the switch is off."""
    if not departments.enabled():
        return None
    try:
        view = doctor_view.current(_pages, ot_copy.current(), _trials_index())
    except Exception:  # the home page never fails for a row
        return None
    return len(view.index.departments) if view is not None else None


def _home_rows() -> list:
    """The home page's rows, each count read from the list it links to. A list not there: no row.
    Ticket PP-3: a Proteins row when PROTEIN_PAGES_ENABLED is on and /proteins has a list."""
    medicines = len(_medicine_index) if _medicine_pages_on() and _medicine_index is not None else None
    proteins = len(_protein_index) if _protein_pages_on() and _protein_index is not None else None
    return home_page.rows(diseases=len(_index) if _index is not None else None, medicines=medicines,
                          proteins=proteins)


# Ticket G6. The sitemap and the robots.txt line that names it. OFF unless
# SITEMAP_ENABLED is 1, true, on or yes: with it off, robots.txt is exactly as
# it was and the sitemap addresses answer 404. The files are written by
# scripts/build_sitemap.py into SITEMAP_DIR (default moonlight/sitemap).
SITEMAP_SETTING = "SITEMAP_ENABLED"
SITEMAP_DIR = pathlib.Path(__file__).resolve().parent / "sitemap"
SITEMAP_INDEX_URL = "https://moonlightclues.com/sitemap.xml"
_SITEMAP_PART = re.compile(r"sitemap-[1-9][0-9]*\.xml")


def _sitemap_on() -> bool:
    return os.environ.get(SITEMAP_SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def _sitemap_file(name: str) -> Response:
    """The named sitemap file, or 404 (off, odd name, or file not there)."""
    if not _sitemap_on() or not (name == "sitemap.xml" or _SITEMAP_PART.fullmatch(name)):
        raise HTTPException(status_code=404, detail="Not Found")
    folder = pathlib.Path(os.environ.get("SITEMAP_DIR") or SITEMAP_DIR)
    try:
        body = (folder / name).read_bytes()
    except OSError:
        raise HTTPException(status_code=404, detail="Not Found")
    return Response(body, media_type="application/xml")


# Ticket G13. Structured data (JSON-LD) on /disease/<slug>. OFF unless
# STRUCTURED_DATA_ENABLED is 1, true, on or yes: with it off the page is byte
# for byte what it was.
STRUCTURED_DATA_SETTING = "STRUCTURED_DATA_ENABLED"


def _structured_data_on() -> bool:
    return os.environ.get(STRUCTURED_DATA_SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def _disease_answer(body: str, status: int = 200, noindex: bool = False) -> HTMLResponse:
    answer = HTMLResponse(body, status_code=status)
    answer.headers["Cache-Control"] = disease_page.CACHE_CONTROL
    if noindex:
        answer.headers["X-Robots-Tag"] = "noindex"
    return answer


def _kept_query(tab: str, order: str) -> str:
    kept = [(key, value) for key, value in (("tab", tab), ("order", order)) if value]
    return "?" + urllib.parse.urlencode(kept, quote_via=urllib.parse.quote) if kept else ""


def _kept_raw_query(path: str, request: Request) -> str:
    """Ticket ADDR1. The path plus this request's query string, unchanged."""
    raw = request.scope.get("query_string") or b""
    if raw:
        return path + "?" + raw.decode("latin-1")
    return path


# Ticket DATA1. A read-only data address per page (data_json.py), from the prebuilt files only: no live
# Open Targets, no Gemini. OFF unless DATA_JSON_ENABLED is 1, true, on or yes: off, each address answers
# the plain 404 of an address the site never had. A medicine's or protein's also needs its page's own
# switch, as the page does. Only a page's exact slug answers; anything else is a small 404. Never indexed,
# in no sitemap, linked from no page, not under /api/. Registered before the pages' own routes, which
# would otherwise take "<slug>.json" as a slug.
# Ticket D3: every answer (a 404 and a refused argument too) is sent by data_json.body_of, so its first
# line of text is the safety line; it carries the release, its date and its own token count. section,
# detail and cursor are read by data_json.shaped.
def _data_answer(body: dict, status: int = 200) -> Response:
    if "tokens" not in body:
        body = data_json.with_tokens(body)
    return Response(data_json.body_of(body), status_code=status, media_type="application/json",
                    headers={"X-Robots-Tag": "noindex", "Cache-Control": disease_page.CACHE_CONTROL})


def _data_release() -> Tuple[str, str]:
    """The release and its read date of the pages in use, for an answer with no row of its own."""
    record = _pages.record if _pages is not None else {}
    return record.get("release", "") or (ot_copy.release() or ""), record.get("copy_built", "")


def _data_shaped(answer: dict, section: str, detail: str, cursor: str, rows: int = data_json.MAX_ROWS) -> Response:
    try:
        return _data_answer(data_json.shaped(answer, section, detail, cursor, rows))
    except data_json.Refused as refusal:
        return _data_answer(data_json.refused(str(refusal), *_data_release()), 400)


def _data_404() -> Response:
    return _data_answer(data_json.not_found(*_data_release()), 404)


def _data_or_404() -> None:
    if not data_json.enabled():
        raise HTTPException(status_code=404, detail="Not Found")


@app.get("/disease/{slug}.json", include_in_schema=False)
def disease_data(slug: str, section: str = "", detail: str = "", cursor: str = "") -> Response:
    return disease_json(slug, section, detail, cursor)


def disease_json(slug: str, section: str = "", detail: str = "", cursor: str = "",
                 rows: int = data_json.MAX_ROWS, box_count: bool = False) -> Response:
    """/disease/<slug>.json's answer, with rows a tab (ticket AG3e: the MCP's limit; the route keeps MAX_ROWS
    and takes no limit), and box_count (ticket MCP2: the MCP's extra count of the New clues folded box; the
    route never sets it)."""
    _data_or_404()
    row = _pages.by_slug(slug) if _pages is not None and disease_page.SLUG.fullmatch(slug) else None
    if row is None:
        return _data_404()
    links = _page_medicine_links()  # as the page: indexable medicine pages only (ticket LINK1)
    wanted = section in ("", "new_clues")  # one tab only: /api/clues is asked only when its rows are sent
    answer = data_json.disease_answer(row, _copy_clues(row["id"]) if wanted else None, links,
                                      _pages.record.get("copy_built", ""), box_count)
    return _data_shaped(answer, section, detail, cursor, rows)


def _copy_clues(disease_id: str) -> Optional[dict]:
    """Ticket AG1. The answer a disease page's script draws its New clues from (/api/clues), only when
    Moonlight's own Open Targets copy holds the disease. Like /api/clues itself, it still asks live Open
    Targets for the disease's record and family (an open question for Kashish, see data_json.py), so a
    good answer is kept in _data_clues for DATA_CLUES_SECONDS, at most DATA_CLUES_KEPT diseases.
    None otherwise, or when it cannot be worked out (a failed live call included; that is not kept)."""
    if not ot_copy.holds(disease_id):
        return None
    key = (disease_id, ot_copy.release() or "")
    with _data_clues_lock:
        found = _data_clues.get(key)
        if found is not None:
            answer, kept_at = found
            if 0 <= _now() - kept_at < DATA_CLUES_SECONDS:
                _data_clues.move_to_end(key)
                return answer
            del _data_clues[key]
    try:
        answer = clues(disease_id)
    except Exception:  # noqa: BLE001 - the data address still answers, without its New clues
        return None
    with _data_clues_lock:
        _data_clues[key] = (answer, _now())
        _data_clues.move_to_end(key)
        while len(_data_clues) > DATA_CLUES_KEPT:
            _data_clues.popitem(last=False)
    return answer


@app.get("/medicine/{slug}.json", include_in_schema=False)
def medicine_data(slug: str, section: str = "", detail: str = "", cursor: str = "") -> Response:
    return medicine_json(slug, section, detail, cursor)


def medicine_json(slug: str, section: str = "", detail: str = "", cursor: str = "",
                  rows: int = data_json.MAX_ROWS) -> Response:
    """/medicine/<slug>.json's answer, with rows a tab (as disease_json)."""
    _data_or_404()
    medicines = _medicines_or_404()
    row = medicines.by_slug(slug) if medicines is not None and medicine_page.SLUG.fullmatch(slug) else None
    if row is None:
        return _data_404()
    return _data_shaped(data_json.medicine_answer(row, medicines.record), section, detail, cursor, rows)


@app.get("/protein/{slug}.json", include_in_schema=False)
def protein_data(slug: str, section: str = "", detail: str = "", cursor: str = "") -> Response:
    return protein_json(slug, section, detail, cursor)


def protein_json(slug: str, section: str = "", detail: str = "", cursor: str = "",
                 rows: int = data_json.MAX_ROWS) -> Response:
    """/protein/<slug>.json's answer, with rows a tab (as disease_json)."""
    _data_or_404()
    proteins = _proteins_or_404()
    row = proteins.by_slug(slug) if proteins is not None and protein_page.SLUG.fullmatch(slug) else None
    if row is None:
        return _data_404()
    return _data_shaped(data_json.protein_answer(row, proteins.record, _protein_medicines, _pages, proteins,
                                                 _page_medicine_links()), section, detail, cursor, rows)


@app.get("/disease/{slug}", response_class=HTMLResponse)
def disease(request: Request, slug: str, tab: str = "", order: str = ""):
    """Ticket P6. One disease's page, drawn on the server from its
    pages.sqlite row (DISEASE_PAGE_REVIEW.md, D-1). The Approved and In
    trials tabs are in the HTML; tabs are real links (?tab=, ?order=az), so
    they work with no script. New clues are never in it: the browser fetches
    them, as today. Recruiting now is worked out here, from the trials file,
    when the page is asked for. Edges (D-1 section 6): an id goes to its
    page, a measurement goes home, the bare slug of a clash pair lists each,
    anything else is a 404 with the not-found words."""
    tab = tab if tab in disease_page.TABS else ""
    order = "az" if order == "az" else ""
    extras = _index_extras()  # HP-1: the footer's facts, the same on every page
    if slug in _gone():
        return _gone_answer()  # ticket GONE1: 410, before any redirect
    moved = _moved_redirect(slug, tab, order)  # ticket OT2: an id or address 26.12 moved
    if moved is not None:
        return moved
    if _DISEASE_ID.fullmatch(slug):
        found = _addresses()
        if found is not None and slug in found[1]:
            return RedirectResponse("/", status_code=301)
        moved = _pages.slug_of(slug) if _pages is not None else None
        if moved:
            return RedirectResponse("/disease/" + urllib.parse.quote(moved, safe="-") + _kept_query(tab, order),
                                    status_code=301)
    row = _pages.by_slug(slug) if _pages is not None and disease_page.SLUG.fullmatch(slug) else None
    if row is None:
        choices = _pages.clash(slug) if _pages is not None and disease_page.SLUG.fullmatch(slug) else []
        if choices:
            return _disease_answer(disease_page.did_you_mean_page(choices, **extras), noindex=True)
        return _disease_answer(disease_page.not_found_page(**extras), status=404, noindex=True)
    recruiting = _recruiting(row["id"], _trials)
    if recruiting is not None:
        recruiting = {**recruiting, "eu_register_url": trials.EU_REGISTER_URL}
    links = _page_medicine_links()  # ticket MED3, and LINK1: no link to a noindex medicine page
    body = disease_page.render(row, _pages.record, tab=tab, order=order, recruiting=recruiting,
                              with_structured_data=_structured_data_on(), medicine_links=links,
                              protein_links=_protein_links(),
                              trials_href=trials_page.href(row["slug"]) if trials_page.enabled() else "",
                              lines=trial_lines.for_page(row["facts"], _trials, recruiting), **extras)  # ticket INT1
    if guide_page.enabled():
        body = guide_page.with_disease_link(body)  # ticket HP-6: H21, to the guide's disease part
    if trials_page.enabled():
        body = trials_page.with_back_link(body, request.query_params, _listed_for_trials())  # ticket TRIALS1: off, byte for byte
    if departments.enabled():  # ticket DOCTOR1f: "In Doctor View: ..." under the name; off, byte for byte
        body = department_pages.with_disease_line(body, doctor_view.current(_pages, ot_copy.current(), _trials_index()),
                                                  row["id"])
    if expanded_access.enabled():  # ticket EA2: the box under Recruiting now; off, byte for byte
        body = _ea_disease_box(body, row)
    return _disease_answer(body, noindex=disease_page.serves_noindex(row))


# Ticket IX1. The disease index (DW3): /diseases is the letter grid,
# /diseases/<letter> one page per letter, /diseases/search our own search over
# the same rows. All drawn here from _index; nothing is asked over the network.
_INDEX_KEY = re.compile(r"[a-z]|0-9")


def _site_release() -> str:
    """MAIN 8 (HP-1): the one Open Targets release every footer names: pages.sqlite's, else the index file's."""
    if _pages is not None:
        return _pages.record.get("release", "") or ""
    return _index.release if _index is not None else ""


def _index_extras() -> dict:
    """The footer's facts, the same for every page (HP-1): build, Paper and the data line's release."""
    return {"fingerprint": version.FINGERPRINT, "paper_url": version.PAPER_URL, "release": _site_release()}


def _no_index_page() -> HTMLResponse:
    return _disease_answer(disease_page.not_found_page(**_index_extras()), status=404, noindex=True)


@app.get("/disease", include_in_schema=False)
@app.get("/disease/", include_in_schema=False)
@app.get("/diseases/", include_in_schema=False)
def to_the_index() -> RedirectResponse:
    """/disease with no slug, and the slash forms, go to /diseases."""
    return RedirectResponse("/diseases", status_code=301)


@app.get("/diseases", response_class=HTMLResponse)
def diseases():
    if _index is None:
        return _no_index_page()
    body = disease_index.landing(_index, own_search=not _home_v2_on(), other=_medicine_pages_on(),
                                 **_index_extras())
    if departments.enabled():  # ticket DOCTOR1h: "Browse diseases by department."; off, byte for byte
        body = department_pages.with_diseases_line(body)
    return _disease_answer(body)


@app.get("/diseases/search", response_class=HTMLResponse)
def diseases_search(q: str = ""):
    """Server-drawn, so it works with scripts off. Never indexed."""
    if _index is None:
        return _no_index_page()
    return _disease_answer(disease_index.search_page(_index, q, **_index_extras()), noindex=True)


def _entity_target(kind: str, slug: str) -> Optional[str]:
    """Ticket ADDR1. The entity page this slug names, when that page exists. None otherwise,
    including while the page's switch is off, so nothing redirects into a closed page."""
    if not slug or "/" in slug or slug == "search":
        return None
    if kind == "disease":
        shelf, root, pattern = _pages, "/disease/", disease_page.SLUG
    elif kind == "medicine":
        if not _medicine_pages_on():
            return None
        shelf, root, pattern = _medicines, "/medicine/", medicine_page.SLUG
    elif kind == "protein":
        if not _protein_pages_on():
            return None
        shelf, root, pattern = _proteins, "/protein/", protein_page.SLUG
    else:
        return None
    if shelf is None or pattern.fullmatch(slug) is None or shelf.by_slug(slug) is None:
        return None
    return root + urllib.parse.quote(slug, safe="-")


def _close_entity(request: Request, kind: str, slug: str) -> Optional[RedirectResponse]:
    """301 to the entity page, query string kept. None leaves today's answer."""
    target = _entity_target(kind, slug)
    if target is None:
        return None
    return RedirectResponse(_public_url(_kept_raw_query(target, request)), status_code=301)


def _plural_redirects(path: str) -> bool:
    """True when this address 301s to an entity page that exists. The limiter does not count it."""
    for kind, root in (("disease", "/diseases/"), ("medicine", "/medicines/"), ("protein", "/proteins/")):
        if path.startswith(root):
            rest = path[len(root):]
            if rest and "/" not in rest:
                return _entity_target(kind, rest) is not None
    return False


page_limit.redirects_away = _plural_redirects


@app.get("/diseases/{letter}", response_class=HTMLResponse)
def diseases_letter(request: Request, letter: str):
    low = letter.lower()
    if _INDEX_KEY.fullmatch(low):
        if _index is None or (low.upper() if low != "0-9" else low) not in _index.keys:
            return _no_index_page()
        if low != letter:
            return RedirectResponse(disease_index.letter_path(low.upper() if low != "0-9" else low), status_code=301)
        key = low.upper() if low != "0-9" else disease_index.DIGITS
        return _disease_answer(disease_index.letter_page(_index, key, own_search=not _home_v2_on(), **_index_extras()))
    moved = _close_entity(request, "disease", letter)
    if moved is not None:
        return moved
    return _no_index_page()


# Ticket DOCTOR1b. Doctor View's pages: /departments and /departments/<slug>, drawn by department_pages.py from
# DOCTOR1c's builder (doctor_view.py). OFF unless DOCTOR_VIEW_ENABLED is 1, true, on or yes: off, both are the plain
# 404 of an address the site never had and every other page is byte for byte what it was. On, every page is noindex
# (header and meta), is in no sitemap, and nothing else on the site links to it yet; the homepage is untouched. An
# unknown department is the not-found page.
def _doctor_view() -> doctor_view.View:
    """The view, or the plain 404 of an address the site never had (switch off, or no pages.sqlite or copy)."""
    view = doctor_view.current(_pages, ot_copy.current(), _trials_index())  # None when DOCTOR_VIEW_ENABLED is off
    if view is None:
        raise HTTPException(status_code=404, detail="Not Found")
    return view


def _no_department_page() -> HTMLResponse:
    return _disease_answer(disease_page.not_found_page(**_index_extras()), status=404, noindex=True)


@app.get("/departments/", include_in_schema=False)
def to_departments():
    _doctor_view()
    return RedirectResponse(_public_url(department_pages.PATH), status_code=301)


@app.get("/departments", response_class=HTMLResponse, include_in_schema=False)
def departments_index():
    view = _doctor_view()
    return _disease_answer(department_pages.index_page(view, _index_extras()))


def _department_answer(slug: str, letter: str) -> HTMLResponse:
    page = (view := _doctor_view()).page(slug)
    if page is None:
        return _no_department_page()
    body = department_pages.department_page(view, page, letter or None, _index_extras())
    if alerts.enabled():  # ticket DOCTOR3: the weekly alert form; off, byte for byte
        body = alerts.with_signup_form(body, page.slug, page.name)
    return _disease_answer(body)  # ticket DOCTOR1h: indexable



@app.get("/departments/{slug}", include_in_schema=False)
def old_department(request: Request, slug: str):
    """Ticket DOCTOR1h: the old address 301s to the clean one. Ticket ADDR1: the whole query string stays."""
    if _doctor_view().page(slug) is None:
        return _no_department_page()
    return RedirectResponse(_public_url(_kept_raw_query(department_pages.href(slug), request)), status_code=301)


def _register_department_routes() -> None:
    """Ticket DOCTOR1h: each department at /<slug>, each short name a 301 to it. Fixed addresses read from
    departments.json, so no catch-all route can swallow another page; tests/test_department_routes_doctor1h.py
    fails if one clashes with any other route. Off (the switch), each answers the plain 404."""
    def clean(slug: str):
        def answer(letter: str = ""):
            return _department_answer(slug, letter)
        return answer

    def short(slug: str):
        def answer(letter: str = ""):
            _doctor_view()
            return RedirectResponse(_public_url(department_pages.href(slug, letter)), status_code=301)
        return answer

    for slug in department_pages.clean_slugs():
        app.add_api_route("/" + slug, clean(slug), methods=["GET"], response_class=HTMLResponse,
                          include_in_schema=False)
    for name, slug in department_pages.SHORT_NAMES.items():
        app.add_api_route("/" + name, short(slug), methods=["GET"], include_in_schema=False)

    def written_and(real: str):
        def answer(request: Request, real: str = real):
            # Switch off, or no pages: the plain 404, same as an address the site never had.
            view = _doctor_view()
            if view.page(real) is None:
                raise HTTPException(status_code=404, detail="Not Found")
            return RedirectResponse(_public_url(_kept_raw_query("/" + real, request)), status_code=301)
        return answer

    for written, real in departments.and_spellings().items():
        app.add_api_route("/" + written, written_and(real), methods=["GET"], include_in_schema=False)


_register_department_routes()


@app.get("/sitemap-departments.xml", include_in_schema=False)
def sitemap_departments() -> Response:
    if not (_sitemap_on() and departments.enabled()):
        raise HTTPException(status_code=404, detail="Not Found")
    return Response(department_pages.sitemap_text(_doctor_view()).encode("utf-8"), media_type="application/xml")


# Ticket DOCTOR3. Weekly department alerts: sign up, confirm and stop. OFF unless DOCTOR_ALERTS_ENABLED is 1, true, on
# or yes: off, every /alerts/ address is the plain 404 and no department page carries the form. Sign-up also needs
# Doctor View (the department must be one of its pages). Confirm and stop change something only on a POST, so a mail
# scanner opening a link changes nothing; a mail app's one-click unsubscribe (RFC 8058) POSTs to the stop address.
# Every answer here is noindex, never cached and has no visit counter, because its address may hold a token; the
# site's own Referrer-Policy (strict-origin-when-cross-origin) already sends no path or token to another site.
ALERT_BODY_LIMIT = 2048


def _alerts_on() -> None:
    if not alerts.enabled():
        raise HTTPException(status_code=404, detail="Not Found")


def _alert_answer(body: str, status: int = 200) -> HTMLResponse:
    answer = HTMLResponse(body, status_code=status)
    answer.headers["Cache-Control"] = "no-store"
    answer.headers["X-Robots-Tag"] = "noindex"
    return answer


async def _form_fields(request: Request) -> dict:
    """A small form post, read by hand (no form library): the first value of each field."""
    raw = await request.body()
    if len(raw) > ALERT_BODY_LIMIT:
        raise HTTPException(status_code=413, detail="Too large.")
    try:
        found = urllib.parse.parse_qs(raw.decode("utf-8"), keep_blank_values=True, max_num_fields=10)
    except (UnicodeDecodeError, ValueError):
        raise HTTPException(status_code=400, detail="A form could not be read.") from None
    return {key: values[0] for key, values in found.items() if values}


@app.post(alerts.SIGNUP_PATH, response_class=HTMLResponse, include_in_schema=False)
async def alerts_signup(request: Request):
    _alerts_on()
    fields = await _form_fields(request)
    page = _doctor_view().page(str(fields.get("department", "")))
    if page is None:
        return _alert_answer(alerts.answer_page(alerts.BAD_EMAIL, _index_extras()), status=400)
    if fields.get(alerts.HONEYPOT):  # a robot: the same answer, nothing kept, nothing sent
        return _alert_answer(alerts.answer_page(alerts.SENT, _index_extras()))
    if not alerts.take_signup_place(_visitor(request)):
        return _alert_answer(alerts.answer_page("slow", _index_extras()), status=429)
    outcome = alerts.sign_up(fields.get("email"), page.slug, page.name)
    status = {alerts.SENT: 200, alerts.BAD_EMAIL: 400, alerts.DOWN: 503}[outcome]
    return _alert_answer(alerts.answer_page(outcome, _index_extras()), status=status)


@app.get(alerts.CONFIRM_PATH, response_class=HTMLResponse, include_in_schema=False)
def alerts_confirm_page(t: str = ""):
    _alerts_on()
    return _alert_answer(alerts.confirm_page(t, _index_extras()))


@app.post(alerts.CONFIRM_PATH, response_class=HTMLResponse, include_in_schema=False)
def alerts_confirm(t: str = ""):
    _alerts_on()
    try:
        done = alerts.confirm(t)
    except alerts.StoreDown:
        return _alert_answer(alerts.not_working_page(_index_extras()), status=503)  # ticket DOCTOR3b
    if not done:
        return _alert_answer(alerts.dead_page(alerts.CONFIRM_PATH, _index_extras()), status=410)
    return _alert_answer(alerts.confirmed_page(_index_extras()))


@app.get(alerts.STOP_PATH, response_class=HTMLResponse, include_in_schema=False)
def alerts_stop_page(t: str = ""):
    _alerts_on()
    return _alert_answer(alerts.stop_page(t, _index_extras()))


@app.post(alerts.STOP_PATH, response_class=HTMLResponse, include_in_schema=False)
def alerts_stop(t: str = ""):
    """The Stop button, and a mail app's one-click unsubscribe. A token already used is answered 200 with the dead
    page, so a mail app that asks twice is not told it failed."""
    _alerts_on()
    try:
        done = alerts.stop(t)
    except alerts.StoreDown:
        return _alert_answer(alerts.not_working_page(_index_extras()), status=503)  # ticket DOCTOR3b
    if not done:
        return _alert_answer(alerts.dead_page(alerts.STOP_PATH, _index_extras()))
    return _alert_answer(alerts.stopped_page(_index_extras()))


# Ticket MED3. The medicine pages (spec MP1). OFF unless MEDICINE_PAGES_ENABLED is 1, true, on
# or yes. Off: every address below answers the plain 404 of an address the site never had, the
# sitemap has no medicine in it, and a disease page is byte for byte what it was. On: /medicine/<slug>
# drawn from medicines.sqlite, the /medicines index, the two small APIs the pages' scripts ask, the
# sitemap's medicine part, and medicine names on disease pages become links.
MEDICINE_PAGES_SETTING = "MEDICINE_PAGES_ENABLED"
_MEDICINES_SITEMAP = "sitemap-medicines.xml"
_PROTEINS_SITEMAP = "sitemap-proteins.xml"  # ticket PP-3
_TRIALS_SITEMAP = "sitemap-trials.xml"      # ticket TRIALS1d
_EA_SITEMAP = "sitemap-expanded-access.xml"  # ticket EA5


def _medicine_pages_on() -> bool:
    return os.environ.get(MEDICINE_PAGES_SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def _page_medicine_links() -> Optional[Dict[str, str]]:
    """medicine id -> slug for the pages a disease page may link. None when medicine pages are off.
    Ticket LINK1: a page served noindex is left out. The .json routes use the same map, so a row's
    url is the address the page links, or null when it does not link."""
    if not (_medicine_pages_on() and _medicines is not None):
        return None
    return _medicines.indexable_links()


def _medicines_or_404() -> medicine_page.Medicines:
    if not _medicine_pages_on():
        raise HTTPException(status_code=404, detail="Not Found")
    return _medicines


# Ticket UI1 (UNSIGNED: Kashish signs the words for the record). Under "Browse diseases, A to Z" on the
# landing page, in the same style; only with MEDICINE_PAGES_ENABLED on. web/index.html itself never changes.
BROWSE_DISEASES_LINE = f'<p class="browse-line"><a href="/diseases">{disease_index.BROWSE_DISEASES}</a></p>'
BROWSE_MEDICINES_LINE = f'<p class="browse-line"><a href="/medicines">{disease_index.BROWSE_MEDICINES}</a></p>'


def _with_medicine_link(text: str) -> str:
    if text.count(BROWSE_DISEASES_LINE) != 1:
        return text
    return text.replace(BROWSE_DISEASES_LINE, BROWSE_DISEASES_LINE + "\n    " + BROWSE_MEDICINES_LINE, 1)


def _no_medicine_page() -> HTMLResponse:
    return _disease_answer(medicine_page.not_found_page(**_index_extras()), status=404, noindex=True)


@app.get("/medicine", include_in_schema=False)
@app.get("/medicine/", include_in_schema=False)
@app.get("/medicines/", include_in_schema=False)
def to_the_medicine_index() -> RedirectResponse:
    _medicines_or_404()
    return RedirectResponse("/medicines", status_code=301)


@app.get("/medicine/{slug}", response_class=HTMLResponse)
def medicine(request: Request, slug: str, tab: str = ""):
    """One medicine's page, from its medicines.sqlite row. A ChEMBL id (the medicine's or a
    form's) and a form's name go to the medicine's page for good; the bare slug two medicines
    share lists both; anything else is the not-found page (W131, W132)."""
    medicines = _medicines_or_404()
    if medicines is None:
        return _no_medicine_page()
    tab = tab if tab in medicine_page.TABS else ""
    row = medicines.by_slug(slug) if medicine_page.SLUG.fullmatch(slug) else None
    if row is None:
        moved = medicines.moved(slug) if (medicine_page.SLUG.fullmatch(slug)
                                          or medicine_page.CHEMBL_ID.fullmatch(slug)) else None
        if moved:
            return RedirectResponse("/medicine/" + urllib.parse.quote(moved, safe="-") + _kept_query(tab, ""),
                                    status_code=301)
        choices = medicines.clash(slug) if medicine_page.SLUG.fullmatch(slug) else []
        if choices:
            return _disease_answer(medicine_page.clash_page(choices, **_index_extras()), noindex=True)
        gone = medicines.gone(slug) if (medicine_page.SLUG.fullmatch(slug)
                                        or medicine_page.CHEMBL_ID.fullmatch(slug)) else None
        if gone:  # ticket OT2: a pinned address keeps answering after its medicine lost its page
            if gone["to_slug"] or gone["slug"] != slug:
                return RedirectResponse("/medicine/" + urllib.parse.quote(gone["to_slug"] or gone["slug"], safe="-")
                                        + _kept_query(tab, ""), status_code=_moved_status())
            extras = _index_extras()
            return _disease_answer(medicine_page.gone_page(gone["name"], medicines.record.get("release", ""),
                                                           extras.get("fingerprint", ""), extras.get("paper_url", "")),
                                   noindex=True)
        return _no_medicine_page()
    body = medicine_page.render(row, medicines.record, tab=tab, with_structured_data=_structured_data_on(),
                                protein_links=_protein_links(), family_ids=medicines.form_ids(row["id"]),
                                **_index_extras())
    if guide_page.enabled():
        body = guide_page.with_medicine_link(body)  # ticket HP-6: H21, to the guide's medicine part
    if trials_page.enabled():
        body = trials_page.with_back_link(body, request.query_params, _listed_for_trials())  # ticket TRIALS1: off, byte for byte
    if expanded_access.enabled():  # ticket EA2: the box above the tabs; off, byte for byte
        body = _ea_medicine_box(body, row, medicines.form_ids(row["id"]))
    return _disease_answer(body, noindex=not medicine_page.is_listed(row))


def _feed(body: str, noindex: bool) -> Response:
    """Ticket CHG1. An Atom feed. A noindex page's feed is noindex too, so it cannot leak into a search index."""
    answer = Response(body, media_type="application/atom+xml")
    answer.headers["Cache-Control"] = disease_page.CACHE_CONTROL
    if noindex:
        answer.headers["X-Robots-Tag"] = "noindex"
    return answer


@app.get("/changes.xml")
def changes_feed():
    """Ticket CHG1. The whole site, the newest 100 lines. Medicine lines stay out while medicine pages are off."""
    if _medicine_pages_on():
        body = what_changed.site_feed()
    else:
        document = dict(what_changed.load_document())
        document["medicines"] = {}
        body = what_changed.site_feed(document=document, medicine_of=lambda _medicine_id: None)
    return _feed(body, False)


@app.get("/disease/{slug}/changes.xml")
def disease_changes(slug: str):
    """Ticket CHG1. One disease's feed. The same lines as its box, and a valid feed when nothing changed."""
    row = _pages.by_slug(slug) if _pages is not None and disease_page.SLUG.fullmatch(slug) else None
    if row is None:
        return _disease_answer(disease_page.not_found_page(**_index_extras()), status=404, noindex=True)
    return _feed(what_changed.disease_feed(row), disease_page.serves_noindex(row))


@app.get("/medicine/{slug}/changes.xml")
def medicine_changes(slug: str):
    """Ticket CHG1. One medicine's feed. Off with the medicine pages, the same 404 as the page."""
    medicines = _medicines_or_404()
    if medicines is None:
        return _no_medicine_page()
    row = medicines.by_slug(slug) if medicine_page.SLUG.fullmatch(slug) else None
    if row is None:
        return _disease_answer(medicine_page.not_found_page(**_index_extras()), status=404, noindex=True)
    return _feed(what_changed.medicine_feed(row, medicines.form_ids(row["id"])), not medicine_page.is_listed(row))


def _site_change_lines():
    """The site feed's lines. Medicine lines stay out while medicine pages are off."""
    if _medicine_pages_on():
        return what_changed.site_lines()
    document = dict(what_changed.load_document())
    document["medicines"] = {}
    return what_changed.site_lines(document=document, medicine_of=lambda _medicine_id: None)


@app.get("/changes", response_class=HTMLResponse)
def changes_page():
    """Ticket CHG2. The readable page of the site feed. The same lines."""
    return _disease_answer(what_changed.site_changes_html(_site_change_lines(), **_index_extras()))


@app.get("/disease/{slug}/changes", response_class=HTMLResponse)
def disease_changes_page(slug: str):
    """Ticket CHG2. The readable page of one disease's feed. The same lines."""
    row = _pages.by_slug(slug) if _pages is not None and disease_page.SLUG.fullmatch(slug) else None
    if row is None:
        return _disease_answer(disease_page.not_found_page(**_index_extras()), status=404, noindex=True)
    return _disease_answer(what_changed.disease_changes_html(row, **_index_extras()),
                           noindex=disease_page.serves_noindex(row))


@app.get("/medicine/{slug}/changes", response_class=HTMLResponse)
def medicine_changes_page(slug: str):
    """Ticket CHG2. The readable page of one medicine's feed. Off with the medicine pages."""
    medicines = _medicines_or_404()
    if medicines is None:
        return _no_medicine_page()
    row = medicines.by_slug(slug) if medicine_page.SLUG.fullmatch(slug) else None
    if row is None:
        return _disease_answer(medicine_page.not_found_page(**_index_extras()), status=404, noindex=True)
    return _disease_answer(what_changed.medicine_changes_html(row, medicines.form_ids(row["id"]), **_index_extras()),
                           noindex=not medicine_page.is_listed(row))


@app.get("/medicines", response_class=HTMLResponse)
def medicines_index():
    _medicines_or_404()
    if _medicine_index is None:
        return _no_medicine_page()
    return _disease_answer(disease_index.landing(_medicine_index, kind=medicine_page.INDEX_KIND,
                                                  own_search=not _home_v2_on(), other=True, **_index_extras()))


@app.get("/medicines/search", response_class=HTMLResponse)
def medicines_search(q: str = ""):
    _medicines_or_404()
    if _medicine_index is None:
        return _no_medicine_page()
    return _disease_answer(disease_index.search_page(_medicine_index, q, kind=medicine_page.INDEX_KIND,
                                                     **_index_extras()), noindex=True)


@app.get("/medicines/{letter}", response_class=HTMLResponse)
def medicines_letter(request: Request, letter: str):
    _medicines_or_404()
    low = letter.lower()
    if _INDEX_KEY.fullmatch(low):
        if _medicine_index is None or (low.upper() if low != "0-9" else low) not in _medicine_index.keys:
            return _no_medicine_page()
        if low != letter:
            return RedirectResponse(disease_index.letter_path(low.upper() if low != "0-9" else low,
                                                              medicine_page.INDEX_KIND), status_code=301)
        key = low.upper() if low != "0-9" else disease_index.DIGITS
        return _disease_answer(disease_index.letter_page(_medicine_index, key, kind=medicine_page.INDEX_KIND,
                                                         own_search=not _home_v2_on(), **_index_extras()))
    moved = _close_entity(request, "medicine", letter)
    if moved is not None:
        return moved
    return _no_medicine_page()


# Ticket PP-2. The protein pages (PP-1's contract, Kashish's answers of 5 Dec). OFF unless
# PROTEIN_PAGES_ENABLED is 1, true, on or yes: off, every address below answers the plain 404 of an
# address the site never had, and nothing else changes. On: /protein/<slug> drawn from
# proteins.sqlite, medicines.sqlite and pages.sqlite, and the small API its New clues box asks.
# Unlisted pages send noindex. Ticket PP-3, same switch: /proteins and its letter pages (the /diseases code),
# sitemap-proteins.xml, and links from medicine pages and disease pages to the protein pages that exist.
_proteins: Optional[protein_page.Proteins] = None
_protein_index: Optional[disease_index.Index] = None
_protein_medicines: Optional[medicine_page.Medicines] = None


def _protein_pages_on() -> bool:
    return protein_page.protein_shape.enabled()


def _proteins_or_404() -> Optional[protein_page.Proteins]:
    if not _protein_pages_on():
        raise HTTPException(status_code=404, detail="Not Found")
    return _proteins


def _no_protein_page() -> HTMLResponse:
    return _disease_answer(protein_page.not_found_page(**_index_extras()), status=404, noindex=True)


def _protein_links() -> Optional[Dict[str, str]]:
    """Ticket PP-3. protein id -> address, from proteins.sqlite, for the medicine and disease pages' protein
    names. None (off, or no file): every name stays plain text, and the page is as it was.
    Ticket LINK1: a protein page served noindex is left out, so the name stays plain text."""
    if not (_protein_pages_on() and _proteins is not None):
        return None
    return {r["id"]: r["slug"] for r in _proteins._all("select id, slug, level from protein")
            if protein_page.is_listed({"level": r["level"]})}


@app.get("/proteins/", include_in_schema=False)
def to_the_protein_index() -> RedirectResponse:
    _proteins_or_404()
    return RedirectResponse("/proteins", status_code=301)


@app.get("/proteins", response_class=HTMLResponse)
def proteins_index():
    _proteins_or_404()
    if _protein_index is None:
        return _no_protein_page()
    return _disease_answer(disease_index.landing(_protein_index, kind=protein_page.INDEX_KIND,
                                                  own_search=not _home_v2_on(), **_index_extras()))


@app.get("/proteins/search", response_class=HTMLResponse)
def proteins_search(q: str = ""):
    _proteins_or_404()
    if _protein_index is None:
        return _no_protein_page()
    return _disease_answer(disease_index.search_page(_protein_index, q, kind=protein_page.INDEX_KIND,
                                                     **_index_extras()), noindex=True)


@app.get("/proteins/{letter}", response_class=HTMLResponse)
def proteins_letter(request: Request, letter: str):
    _proteins_or_404()
    low = letter.lower()
    if _INDEX_KEY.fullmatch(low):
        if _protein_index is None or (low.upper() if low != "0-9" else low) not in _protein_index.keys:
            return _no_protein_page()
        if low != letter:
            return RedirectResponse(disease_index.letter_path(low.upper() if low != "0-9" else low,
                                                              protein_page.INDEX_KIND), status_code=301)
        key = low.upper() if low != "0-9" else disease_index.DIGITS
        return _disease_answer(disease_index.letter_page(_protein_index, key, kind=protein_page.INDEX_KIND,
                                                         own_search=not _home_v2_on(), **_index_extras()))
    moved = _close_entity(request, "protein", letter)
    if moved is not None:
        return moved
    return _no_protein_page()


@app.get("/protein/{slug}", response_class=HTMLResponse)
def protein_page_route(slug: str, tab: str = "", box: str = ""):
    """One protein's page. Its Open Targets id, or its slug in other capitals, goes to the page for
    good; the bare symbol two proteins share lists both; anything else is not found (P8).
    Ticket HOME4: ?box=science draws the For scientists box open (protein_page.science_slot)."""
    proteins = _proteins_or_404()
    if proteins is None:
        return _no_protein_page()
    row = proteins.by_slug(slug) if protein_page.SLUG.fullmatch(slug) else None
    if row is None:
        moved = proteins.slug_of(slug) if (protein_page.SLUG.fullmatch(slug.lower())
                                           or protein_page.TARGET_ID.fullmatch(slug)) else None
        if moved and moved != slug:
            return RedirectResponse("/protein/" + urllib.parse.quote(moved, safe="-"), status_code=301)
        choices = proteins.clash(slug) if protein_page.SLUG.fullmatch(slug) else []
        if choices:
            return _disease_answer(protein_page.clash_page(choices, **_index_extras()), noindex=True)
        gone = proteins.gone(slug) if (protein_page.SLUG.fullmatch(slug)
                                       or protein_page.TARGET_ID.fullmatch(slug)) else None
        if gone:  # ticket OT2: a pinned address keeps answering after its protein lost its page
            if gone["slug"] != slug:
                return RedirectResponse("/protein/" + urllib.parse.quote(gone["slug"], safe="-"),
                                        status_code=_moved_status())
            extras = _index_extras()
            return _disease_answer(protein_page.gone_page(gone["symbol"], gone["name"],
                                                          proteins.record.get("release", ""),
                                                          extras.get("fingerprint", ""), extras.get("paper_url", "")),
                                   noindex=True)
        return _no_protein_page()
    links = _page_medicine_links()
    # Ticket R2-PROTEIN: the New clues tile counts the rows /api/protein-clues answers; the clues stay in the browser.
    clue_count = (len(protein_page.clues_answer(row, proteins, _protein_medicines, _pages, medicine_links=links)["rows"])
                  if row.get("has_clues") else 0)
    body = protein_page.render(row, proteins.record, medicines=_protein_medicines, pages=_pages,
                               medicine_links=links, clue_count=clue_count, tab=tab, box=box, **_index_extras())
    return _disease_answer(body, noindex=not protein_page.is_listed(row))


# Ticket 3D1. What the tap on "See the shape in 3D" loads from Moonlight itself: the view script
# (its name holds a hash of its content) and the pinned 3Dmol.js file (its name holds the version), and
# 3Dmol.js's licence files. Only those names. Behind PROTEIN_PAGES_ENABLED, as the protein pages are.
# The names never change for other content, so browsers may keep them for a year.
# Ticket HOME3. The one script the home page's "View in 3D" loads on the tap (its name holds a hash of its content).
# Only with HOME_V3_ENABLED and PROTEIN_PAGES_ENABLED on; the library comes from /shape3d/, as on a protein page.
@app.get("/home3d/{name}", include_in_schema=False)
def home3d_file(name: str):
    found = home_v3.asset(name) if _home_v3_on() and _protein_pages_on() else None
    if found is None:
        raise HTTPException(status_code=404, detail="Not Found")
    body, media = found
    return Response(body, media_type=media, headers={"Cache-Control": "public, max-age=31536000, immutable"})


@app.get("/shape3d/{name}", include_in_schema=False)
def shape3d_file(name: str):
    found = shape3d.asset(name) if _protein_pages_on() else None
    if found is None:
        raise HTTPException(status_code=404, detail="Not Found")
    body, media = found
    return Response(body, media_type=media, headers={"Cache-Control": "public, max-age=31536000, immutable"})


# Ticket INV1. The /investors gate and the page behind its password (moonlight/investors.py says what lives where).
# OFF unless INVESTORS_PAGE_ENABLED is on: every route here is then the plain 404. The page's words and both PDFs
# are read at run time from the private folder, never from the repo; the password is checked here, on the server,
# against its scrypt hash. Every answer is no-store and noindex. Nothing here logs who asks.
_INVESTORS_HEADERS = {"Cache-Control": investors.NO_STORE, "X-Robots-Tag": investors.robots_header, "Vary": "Cookie"}


def _investors_off():
    return JSONResponse({"detail": "Not Found"}, status_code=404)


_page_counts_kept: tuple = ()


def page_counts() -> Dict[str, Optional[int]]:
    """Ticket POLISH1. How many disease, medicine and protein pages are listed, from the open files; None for a file
    that is not open. The one place moonlight_get_status and the /investors gate read them. The files are read only
    and opened once, so each set of open files is counted once."""
    global _page_counts_kept
    files = (_pages, _medicines, _proteins)
    if not _page_counts_kept or any(a is not b for a, b in zip(files, _page_counts_kept[0])):
        diseases = None
        if _pages is not None:
            diseases = int(_pages._all("select count(*) as n from page where level = ? and slug is not null",
                                       (disease_page.LISTED,))[0]["n"])
        _page_counts_kept = (files, {"diseases": diseases,
                                     "medicines": None if _medicines is None else len(_medicines.listed()),
                                     "proteins": None if _proteins is None else len(_proteins.listed())})
    return dict(_page_counts_kept[1])


def _investors_gate(wrong: bool = False) -> str:
    """The gate with today's page counts. Counts that cannot be read: the gate without them, never an error."""
    try:
        counts = page_counts()
    except (sqlite3.Error, ValueError):
        counts = None
    return investors.gate_html(wrong=wrong, counts=counts)


def _investors_answer(text: str, status: int = 200) -> HTMLResponse:
    return HTMLResponse(text, status_code=status, headers=dict(_INVESTORS_HEADERS))


def _investors_session(request: Request) -> Optional[dict]:
    """The page's words when this request carries a good session and the private folder can be read; else None."""
    if not investors.session_ok(request.cookies.get(investors.COOKIE_NAME)):
        return None
    return investors.page_words()


def _investors_same_site(request: Request) -> bool:
    """A sign-in form posted from another site is refused. No Origin header (some browsers, tests): allowed."""
    origin = request.headers.get("origin", "").strip()
    if not origin:
        return True
    host = _PORT.sub("", request.headers.get("host", "").strip()).lower()
    seen = _PORT.sub("", urllib.parse.urlsplit(origin).netloc).lower()
    return bool(host) and seen == host


@app.get(investors.PATH, include_in_schema=False)
def investors_page(request: Request):
    if not investors.enabled():
        return _investors_off()
    words = _investors_session(request)
    if words is None:
        return _investors_answer(_investors_gate())
    return _investors_answer(investors.page_html(words, investors.is_closed(), investors.booking_url()))


@app.post(investors.PATH, include_in_schema=False)
async def investors_enter(request: Request):
    if not investors.enabled():
        return _investors_off()
    if not _investors_same_site(request):
        return _investors_answer(_investors_gate(), status=403)
    address = _visitor(request)
    if investors.LIMITER.blocked(address):
        return _investors_answer(_investors_gate(wrong=True), status=429)
    try:
        size = int(request.headers.get("content-length", ""))
    except ValueError:
        size = -1
    if size < 0 or size > investors.MAX_FORM_BYTES:
        return _investors_answer(_investors_gate(wrong=True), status=400)
    body = (await request.body())[:investors.MAX_FORM_BYTES]
    fields = urllib.parse.parse_qs(body.decode("utf-8", "replace"), max_num_fields=4)
    password = (fields.get("password") or [""])[0]
    right = await run_in_threadpool(investors.check_password, password)
    password = ""
    if not right:
        investors.LIMITER.wrong(address)
        return _investors_answer(_investors_gate(wrong=True), status=401)
    value = investors.new_session()
    if value is None:  # no session secret set: nobody can come in
        return _investors_answer(_investors_gate(), status=503)
    answer = RedirectResponse(investors.PATH, status_code=303)
    for name, kept in _INVESTORS_HEADERS.items():
        answer.headers[name] = kept
    answer.headers["Set-Cookie"] = investors.cookie_header(value)
    return answer


def _investors_pdf(request: Request, which: str):
    if not investors.enabled():
        return _investors_off()
    words = _investors_session(request)
    if words is None:
        return _investors_answer(_investors_gate(), status=401)
    if which == "deck" and investors.is_closed():
        return _investors_off()
    path = investors.private_file(words, which)
    if path is None:
        return _investors_off()
    name = re.sub(r'[^A-Za-z0-9 ._()-]', "", words.get(which + "_download_name", "")) or (which + ".pdf")
    kind = "attachment" if which == "deck" else "inline"
    headers = dict(_INVESTORS_HEADERS)
    headers["Content-Disposition"] = '{}; filename="{}"'.format(kind, name)
    return Response(path.read_bytes(), media_type="application/pdf", headers=headers)


@app.get(investors.PATH + "/deck.pdf", include_in_schema=False)
def investors_deck(request: Request):
    return _investors_pdf(request, "deck")


@app.get(investors.PATH + "/study.pdf", include_in_schema=False)
def investors_study(request: Request):
    return _investors_pdf(request, "study")


@app.get(investors.GATE_ROUTE + "{name}", include_in_schema=False)
def investors_gate_file(name: str):
    found = investors.asset(name) if investors.enabled() else None
    if found is None:
        raise HTTPException(status_code=404, detail="Not Found")
    body, media = found
    return Response(body, media_type=media, headers={"Cache-Control": "public, max-age=31536000, immutable",
                                                     "X-Robots-Tag": investors.robots_header})


@app.get("/api/protein-clues")
def protein_clues(id: str = "") -> dict:
    """The New clues box of a protein page: one link row per disease whose own page lists a medicine
    that acts on this protein as a New clue through it. No points."""
    proteins = _proteins_or_404()
    row = proteins.by_id(id) if proteins is not None and protein_page.TARGET_ID.fullmatch(id) else None
    if row is None:
        raise HTTPException(status_code=404, detail="Not Found")
    return protein_page.clues_answer(row, proteins, _protein_medicines, _pages,
                                     medicine_links=_page_medicine_links())


# Ticket EA1. The expanded access list page, /expanded-access (EXP1 canvas, List page). OFF unless
# EXPANDED_ACCESS_ENABLED is 1, true, on or yes: off, it is the plain 404 of an address the site never had and every
# other page is byte for byte what it was. On, expanded_access_page.py draws it from expanded_access.py's records,
# with the site's own facts: which diseases have a listed page (pages.sqlite), the departments those diseases sit in
# (departments.py, with the Open Targets copy's areas) and which medicines have a listed page (medicines.sqlite, only
# while the medicine pages are on). Missing files: no links, and every record under Other. Ticket EA5: indexable, with
# its canonical address, in sitemap-expanded-access.xml (same switch and SITEMAP_ENABLED).
_EA_AREAS: Optional[Tuple[int, Dict[str, Tuple[str, ...]]]] = None


def _ea_areas() -> Dict[str, Tuple[str, ...]]:
    global _EA_AREAS
    copy = ot_copy.current()
    if copy is None:
        return {}
    if _EA_AREAS is None or _EA_AREAS[0] != id(copy):
        try:
            _EA_AREAS = (id(copy), doctor_view.areas_of(copy))
        except (sqlite3.Error, TypeError, ValueError):
            return {}
    return _EA_AREAS[1]


def _ea_medicines(ids: Sequence[str]) -> Dict[str, str]:
    """medicine (or form) id -> the slug of its listed medicine page, for these ids; {} with the pages off."""
    if _medicines is None or not _medicine_pages_on() or not ids:
        return {}
    marks = ",".join("?" for _ in ids)
    try:
        return {row["id"]: row["slug"] for row in _medicines._all(
            "select f.id, m.slug from form f join medicine m on m.id = f.medicine_id "
            f"where m.page = ? and m.page_listed = 1 and f.id in ({marks})", (medicine_page.FULL, *ids))}
    except (sqlite3.Error, KeyError, TypeError):
        return {}


def _ea_site(data: expanded_access.Data) -> expanded_access_page.Site:
    listed = _listed_for_trials()
    wanted = {d for entry in data.entries for d in entry.disease_ids if d in listed}
    areas = _ea_areas()
    placed = departments.build({d: tuple(areas.get(d, ())) for d in wanted})
    return expanded_access_page.Site(
        diseases=listed, placed=placed, departments=[(d.slug, d.name) for d in departments.departments()],
        medicines=_ea_medicines(sorted({m for entry in data.entries for m in entry.medicine_ids})),
        extras=_index_extras(), trials_on=_trials_index() is not None)


# Ticket EA2. The box on disease and medicine pages and the trial-card row (EXP1 canvas, pass EXP1c), from the same
# data and site facts as the list page. Called only while EXPANDED_ACCESS_ENABLED is on; each adds to a drawn page.
def _ea_disease_box(body: str, row: dict) -> str:
    data = expanded_access.current()
    expanded_access_page.check(data)
    if not expanded_access_box.for_disease(data, row["id"]):
        return body
    listed = _listed_for_trials()
    name = listed[row["id"]][1] if row["id"] in listed else disease_page.display_name(row["id"], row["name"])
    meds = _ea_medicines(sorted({m for e in expanded_access_box.for_disease(data, row["id"]) for m in e.medicine_ids}))
    return expanded_access_box.with_disease_box(body, data, row["id"], name, listed, meds,
                                                {d.slug: d.name for d in departments.departments()})


def _ea_medicine_box(body: str, row: dict, family_ids: Sequence[str]) -> str:
    data = expanded_access.current()
    expanded_access_page.check(data)
    ids = tuple(family_ids) or (row["id"],)
    if not expanded_access_box.for_medicine(data, ids):
        return body
    return expanded_access_box.with_medicine_box(body, data, ids, row.get("name") or "", _listed_for_trials(), {})


def _ea_trial_rows(body: str, disease: str) -> str:
    if not expanded_access.enabled():
        return body
    data = expanded_access.current()
    expanded_access_page.check(data)
    return expanded_access_box.with_trial_rows(body, data, disease, _listed_for_trials())


@app.get(expanded_access_page.PATH, response_class=HTMLResponse, include_in_schema=False)
def expanded_access_route():
    if not expanded_access.enabled():
        raise HTTPException(status_code=404, detail="Not Found")
    data = expanded_access.current()
    expanded_access_page.check(data)
    return _disease_answer(expanded_access_page.page(data, _ea_site(data)))  # ticket EA5: indexable


# Ticket EA4. Two more addresses for the list page, only while EXPANDED_ACCESS_ENABLED is on (off: the plain 404, as
# before). /expandedaccess answers 301 to /expanded-access. /expanded-access/<department> answers 301 to that department's
# section, /expanded-access#<department>, for each section the list page draws (its departments with a record, and Other
# when it has one); any other name is the plain 404. In no sitemap.
EXPANDED_ACCESS_SHORT = "/expandedaccess"


@app.get(EXPANDED_ACCESS_SHORT, include_in_schema=False)
def expanded_access_short():
    if not expanded_access.enabled():
        raise HTTPException(status_code=404, detail="Not Found")
    return RedirectResponse(_public_url(expanded_access_page.PATH), status_code=301)


@app.get(expanded_access_page.PATH + "/{department}", include_in_schema=False)
def expanded_access_department(department: str):
    if not expanded_access.enabled():
        raise HTTPException(status_code=404, detail="Not Found")
    data = expanded_access.current()
    drawn = {slug for slug, _, _ in expanded_access_page.sections(data, _ea_site(data))}
    if department not in drawn:
        raise HTTPException(status_code=404, detail="Not Found")
    return RedirectResponse(_public_url(f"{expanded_access_page.PATH}#{department}"), status_code=301)


# Ticket TRIALS1. The trials page, /trials (design TRIALS-D1, direction A; data TRIALS0). OFF unless TRIALS_PAGE_ENABLED is
# 1, true, on or yes: off, /trials is the plain 404 of an address the site never had and every other page is byte for
# byte what it was. On, trials_page.py draws it on the server from the trials file (read once, as an index), pages.sqlite
# (which diseases have a listed page) and the home page's own search names. A file that is missing, unreadable or
# checked more than 14 days ago is no page (as the disease pages' Recruiting now panel); the home page's card goes with it.
def _trials_index() -> Optional[trials_page.Index]:
    if not trials_page.enabled():
        return None
    return trials_page.index_for(_trials, _today(), RECRUITING_USE_BY_DAYS, _HIDDEN_TRIALS)


def _trials_home_count() -> Optional[int]:
    """The home page card's count, or None when /trials is not live (the card is then not drawn)."""
    index = _trials_index()
    return index.recruiting if index is not None else None


_LISTED_FOR_TRIALS: Optional[Tuple[int, dict]] = None


def _listed_for_trials() -> dict:
    global _LISTED_FOR_TRIALS
    if _pages is None:
        return {}
    if _LISTED_FOR_TRIALS is None or _LISTED_FOR_TRIALS[0] != id(_pages):
        _LISTED_FOR_TRIALS = (id(_pages), trials_page.listed_diseases(_pages))
    return _LISTED_FOR_TRIALS[1]


_TRIAL_MEDICINES: Optional[Tuple[Tuple[int, int], Dict[str, List[Tuple[str, str]]]]] = None
_TRIAL_MEDICINES_LOCK = threading.Lock()


def _trial_medicines(ncts: Sequence[str]) -> Dict[str, List[Tuple[str, str]]]:
    """Ticket TRIALS1, TRIALS0's one link: {NCT number: [(medicine name, medicine slug), ...]} for these trials, where an
    Open Targets clinical report in Moonlight's copy names the NCT number under an indication of a medicine or one of its
    forms, and that medicine has a listed page. {} without the copy or without medicine pages. Read once, then kept."""
    global _TRIAL_MEDICINES
    copy = ot_copy.current()
    if copy is None or _medicines is None or not _medicine_pages_on():
        return {}
    key = (id(copy), id(_medicines))
    with _TRIAL_MEDICINES_LOCK:
        if _TRIAL_MEDICINES is None or _TRIAL_MEDICINES[0] != key:
            try:
                forms = {row["id"]: (row["name"], row["slug"]) for row in _medicines._all(
                    "select f.id, m.name, m.slug from form f join medicine m on m.id = f.medicine_id "
                    "where m.page = ? and m.page_listed = 1", (medicine_page.FULL,))}
                found: Dict[str, Dict[str, str]] = {}
                for url, drug_id in copy.rows(
                        "select r.url, i.drug_id from report r join indication_report ir on ir.report_seq = r.seq "
                        "join indication i on i.seq = ir.indication_seq where r.url like '%NCT%'"):
                    named = forms.get(drug_id)
                    if named is not None:
                        for nct in trials.nct_numbers([url]):
                            found.setdefault(nct, {})[named[1]] = named[0]
                kept = {nct: sorted(((name, slug) for slug, name in names.items()), key=lambda pair: (pair[0].lower(), pair[1]))
                        for nct, names in found.items()}
            except (sqlite3.Error, KeyError, TypeError, ValueError):
                kept = {}
            _TRIAL_MEDICINES = (key, kept)
        kept = _TRIAL_MEDICINES[1]
    return {nct: kept[nct] for nct in ncts if nct in kept}


def _trials_site(index: trials_page.Index) -> trials_page.Site:
    return trials_page.Site(diseases=_listed_for_trials(), names=_old_search, medicines=_trial_medicines,
                            extras=_index_extras(), now=_now_utc())


def _trials_list_answer(index: trials_page.Index, site: trials_page.Site, disease: str, country: str, number: str):
    """The one list page, for the new address and for nothing else (ticket TRIALS1e). Never indexed."""
    if not number.isdigit() or int(number) < 1:
        return RedirectResponse(_public_url(trials_page._href(site.diseases[disease][0], country)), status_code=302)
    body = trials_page.listing(index, site, disease, country, int(number))
    if body is None:
        raise HTTPException(status_code=404, detail="Not Found")
    body = _ea_trial_rows(body, disease)  # ticket EA2; off, byte for byte
    return _disease_answer(body, noindex=True)


@app.get(trials_page.PATH, response_class=HTMLResponse)
def trials_route(request: Request):
    """Server-drawn, so it works with scripts off. Addresses: /trials, /trials?q= (the matches to pick from) and
    /trials?country=<name>. A disease's list is /trials/<slug> (trials_list_route); the old /trials?disease=<id>
    and &country=<name> answer 301 to it. A retired id follows the moved-id rules; an unknown id goes to /trials."""
    if not trials_page.enabled():
        raise HTTPException(status_code=404, detail="Not Found")
    index = _trials_index()
    if index is None:
        raise HTTPException(status_code=404, detail="Not Found")
    ask = request.query_params
    disease = (ask.get("disease") or "").strip()
    country = (ask.get("country") or "").strip()
    query = (ask.get("q") or "").strip()[:trials_page.FIELD]
    site = _trials_site(index)
    if ask.get("frag") == "1":  # the type-ahead's list: no page around it
        answer = HTMLResponse(trials_page.fragment(index, site, query, country if country in index.known_countries else ""))
        answer.headers["X-Robots-Tag"] = "noindex"
        answer.headers["Cache-Control"] = "no-store"
        return answer

    def go(path: str, status: int = 302) -> RedirectResponse:
        return RedirectResponse(_public_url(path), status_code=status)

    number = (ask.get("page") or "1").strip()
    page = int(number) if number.isdigit() and int(number) >= 1 else 1
    if disease:
        if not _DISEASE_ID.fullmatch(disease):
            return go(trials_page.PATH)
        ids, _ = _moves()
        if disease in ids or disease in _obsolete():
            new = ids[disease] if disease in ids else _obsolete()[disease]
            if not new or new not in site.diseases:
                return go(trials_page.PATH, _moved_status())
            known = country in index.known_countries and trials_page.country_slug(country)
            return go(trials_page._href(site.diseases[new][0], country if known else "", page), _moved_status())
        if disease not in site.diseases:
            return go(trials_page.PATH)
        if country and country not in index.known_countries:
            return go(trials_page._href(site.diseases[disease][0]))
        if country and not trials_page.country_slug(country):
            return _trials_list_answer(index, site, disease, country, number)  # no address form: drawn where asked
        # ticket TRIALS1e: the old address, moved for good to the readable one
        return go(trials_page._href(site.diseases[disease][0], country, page), 301)
    if country and country not in index.known_countries:
        return go(trials_page._href("", "", q=query))
    if country and not query:
        body = trials_page.listing(index, site, "", country, page if number.isdigit() and int(number) >= 1 else 1)
        if body is None:
            raise HTTPException(status_code=404, detail="Not Found")
        body = _ea_trial_rows(body, "")  # ticket EA2; off, byte for byte
        return _disease_answer(body, noindex=True)
    plain = not request.query_params   # ticket TRIALS1d: /trials with nothing after it is the one indexed address
    body = trials_page.landing(index, site, query, country, indexable=plain)
    if expanded_access.enabled():  # ticket EA1: one line linking to /expanded-access; off, byte for byte
        body = expanded_access_page.with_trials_line(body)
    if departments.enabled():  # ticket DOCTOR1f: "Browse diseases by hospital department (beta)."; off, byte for byte
        body = department_pages.with_trials_line(body)
    return _disease_answer(body, noindex=not plain)


@app.get(trials_page.PATH + "/{slug}", response_class=HTMLResponse)
@app.get(trials_page.PATH + "/{slug}/{country_slug}", response_class=HTMLResponse)
def trials_list_route(request: Request, slug: str, country_slug: str = ""):
    """Ticket TRIALS1e. /trials/<disease page slug> and /trials/<slug>/<country-slug>, ?page=N for the next pages.
    An unknown slug or country goes to /trials; a renamed or retired disease address follows the moved rules."""
    if not trials_page.enabled():
        raise HTTPException(status_code=404, detail="Not Found")
    index = _trials_index()
    if index is None:
        raise HTTPException(status_code=404, detail="Not Found")
    site = _trials_site(index)
    number = (request.query_params.get("page") or "1").strip()

    def go(path: str, status: int = 302) -> RedirectResponse:
        return RedirectResponse(_public_url(path), status_code=status)

    by_slug = {shown[0]: d for d, shown in site.diseases.items()}
    disease = by_slug.get(slug)
    if disease is None:
        _, slugs = _moves()
        if slug in slugs:  # an old or renamed disease address
            new = slugs[slug]
            if new and new in site.diseases:
                return go(trials_page._href(site.diseases[new][0], trials_page.country_names(index.known_countries).get(
                    country_slug, ""), int(number) if number.isdigit() else 1), _moved_status())
        return go(trials_page.PATH)
    country = ""
    if country_slug:
        country = trials_page.country_names(index.known_countries).get(country_slug, "")
        if not country:
            return go(trials_page.PATH)
        if country_slug != trials_page.country_slug(country):  # not the one spelling of its address
            return go(trials_page._href(slug, country), 301)
    return _trials_list_answer(index, site, disease, country, number)


# Ticket HP-3. One search for every kind of page (HP1 study, step 2). OFF unless ONE_SEARCH_ENABLED
# is 1, true, on or yes. Off: /search and /search/did-you-mean answer the plain 404 of an address
# the site never had, and nothing else changes. On: /search?q= is drawn here from Moonlight's own
# files (one_search.py). No Open Targets call. Never indexed, in no sitemap.
ONE_SEARCH_SETTING = site_chrome.ONE_SEARCH_SETTING  # "ONE_SEARCH_ENABLED"


def _one_search_on() -> bool:
    return site_chrome.one_search_on()  # ticket HP-1: the header's search button reads the same switch


def _one_search_or_404() -> Optional[one_search.Names]:
    if not _one_search_on():
        raise HTTPException(status_code=404, detail="Not Found")
    return _one_search


@app.get("/search", response_class=HTMLResponse)
def one_search_page(q: str = "", all: str = ""):
    """Server-drawn, so it works with scripts off. It never waits for "Did you mean"."""
    names = _one_search_or_404()
    if not (q or "").strip():  # ticket SRCH1: nothing typed is not a page; the home page's box is the search
        answer = RedirectResponse("/", status_code=302)
        answer.headers["X-Robots-Tag"] = "noindex"
        return answer
    if names is None:
        return _no_index_page()
    found = names.search(q)
    if found.straight_to is not None:  # rule 4, and MEDS1 when the one exact match is a medicine
        answer = RedirectResponse(found.straight_to.href, status_code=303)
        answer.headers["X-Robots-Tag"] = "noindex"
        return answer
    return _disease_answer(one_search.answer_page(names, q, all_of=all, found=found, **_index_extras()),
                           noindex=True)


@app.get(one_search.DID_YOU_MEAN_PATH)
def one_search_did_you_mean(request: Request, q: str = "") -> JSONResponse:
    """The side lane, asked by the answer page's script after the page is drawn. Gemini's names
    are looked up in Moonlight's own files; only pages found there are offered, of any kind.
    Slow, busy or broken: no suggestions, no error. The same cost guard and time limit as
    /api/search."""
    names = _one_search_or_404()
    if names is None:
        raise HTTPException(status_code=404, detail="Not Found")
    _count_visit("search", request)
    if len(q) > MAX_SEARCH_LETTERS:
        raise HTTPException(status_code=400, detail=TOO_LONG)
    try:
        offered = _side_lane.submit(one_search.did_you_mean, names, q).result(timeout=DID_YOU_MEAN_SECONDS)
    except Exception:  # slow, busy, unreachable or broken
        offered = []
    return JSONResponse({"did_you_mean": offered}, headers={"X-Robots-Tag": "noindex", "Cache-Control": "no-store"})


# Ticket AG2. /search.json?q= gives what /search gives, as data, from Moonlight's own files (one_search.py).
# OFF unless SEARCH_JSON_ENABLED is 1, true, on or yes, and it needs ONE_SEARCH_ENABLED too (the same names):
# off, it answers the plain 404 of an address the site never had. No Open Targets call, no Gemini. The cost
# guard of /api/search: the visitor's count first (the same "search" notepad), then 100 letters at most.
# A whole-name match is not redirected here: "goes_to" names the page. Never indexed, in no sitemap.
SEARCH_JSON_SETTING = site_chrome.SEARCH_JSON_SETTING  # "SEARCH_JSON_ENABLED"


@app.get("/search.json", include_in_schema=False)
def search_json(request: Request, q: str = "", all: str = "") -> JSONResponse:
    if not site_chrome.search_json_on() or _one_search is None:
        raise HTTPException(status_code=404, detail="Not Found")
    _count_visit("search", request)
    if len(q) > MAX_SEARCH_LETTERS:
        raise HTTPException(status_code=400, detail=TOO_LONG)
    answer = one_search.json_answer(_one_search, q, all_of=all)
    answer["safety"] = data_json.SAFETY_LINE  # the safety band of every page, word for word
    return JSONResponse(answer, headers={"X-Robots-Tag": "noindex", "Cache-Control": "no-store"})


# Ticket HP-6. The guide at its own address (HP1 study, step 4). OFF unless GUIDE_PAGE_ENABLED is 1,
# true, on or yes. Off: /guide answers the plain 404 of an address the site never had, and every page
# is byte for byte what it was. On: /guide is drawn by guide_page.py, /?guide=1 is sent to it, and the
# disease, medicine and home pages link to their own part of it. The medicine part shows only with
# MEDICINE_PAGES_ENABLED on, the protein part only with PROTEIN_PAGES_ENABLED on.
@app.get(guide_page.PATH, response_class=HTMLResponse)
def guide():
    if not guide_page.enabled():
        raise HTTPException(status_code=404, detail="Not Found")
    return _disease_answer(guide_page.render(medicines_on=_medicine_pages_on(), proteins_on=protein_shape.enabled(),
                                             also=guide_page.also_on(), **_index_extras()))


# Tickets AG7 and AG7b. The Add page, prepared and switched off.
# OFF unless AGENTS_PAGE_ENABLED is 1, true, on or yes. Off: /add and /agents answer the plain 404
# of an address the site never had, and every other page is what it was. On: add_page.py draws /add
# from server.json's address, and /agents answers 302 to /add. The words are UNSIGNED. Publishing
# server.json is done by Shreshth or Kashish after Kashish signs, never by a bot. These routes do not publish.
@app.get(add_page.PATH, response_class=HTMLResponse)
def add():
    if not add_page.enabled():
        raise HTTPException(status_code=404, detail="Not Found")
    return _disease_answer(add_page.render(proteins_on=protein_shape.enabled(), **_index_extras()),
                           noindex=add_page.is_placeholder())


@app.get(add_page.OLD_PATH)
def agents_moved():
    if not add_page.enabled():
        raise HTTPException(status_code=404, detail="Not Found")
    return RedirectResponse(add_page.PATH, status_code=302)


# Ticket AG7b (D9). The privacy page. Live with no switch: it describes what the site already does.
@app.get(privacy_page.PATH, response_class=HTMLResponse)
def privacy():
    return _disease_answer(privacy_page.render(**_index_extras()))


# Ticket TERMS1. One page for privacy and terms: /terms goes to its Terms of use section.
@app.get(privacy_page.TERMS_PATHS[0])
@app.get(privacy_page.TERMS_PATHS[1])
def terms():
    return RedirectResponse(privacy_page.PATH + "#terms", status_code=301)


@app.get("/api/medicine-clues")
def medicine_clues(id: str = "") -> dict:
    """The New clues tab of a medicine page: link rows to the disease pages that list this
    medicine as a New clue. No points, and nothing a disease page does not already show."""
    medicines = _medicines_or_404()
    row = medicines.by_id(id) if medicines is not None and medicine_page.CHEMBL_ID.fullmatch(id) else None
    if row is None or row["page"] != medicine_page.FULL:
        raise HTTPException(status_code=404, detail="Not Found")
    return medicine_page.clues_answer(row)


@app.get("/api/medicine-links")
def medicine_links(disease_id: str = "") -> dict:
    """For a disease page's script: the medicine names on that page that have a medicine page."""
    medicines = _medicines_or_404()
    slug = _pages.slug_of(disease_id) if _pages is not None and _DISEASE_ID.fullmatch(disease_id) else None
    row = _pages.by_slug(slug) if slug else None
    if medicines is None or row is None:
        raise HTTPException(status_code=404, detail="Not Found")
    facts = row["facts"]
    cards = [card for key in ("approved", "narrower", "wider_group", "being_studied", "more_in_trials",
                              "new_in_trials") for card in facts.get(key) or []]
    return {"names": medicines.names_on(row["id"], cards)}


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> Response:
    """Ticket CL6. The site has no icon file. Browsers ask anyway; they get
    "no content" instead of a 404 error."""
    return Response(status_code=204)


# Ticket DISC2. Browsers and phones ask for /apple-touch-icon.png at the site root even when no page
# names it. It is the 180 x 180 gold moon (opaque RGB PNG, Shreshth's pick), served as committed.
# No <link> tag is added to any page; web/ is not touched.
APPLE_TOUCH_ICON = pathlib.Path(__file__).resolve().parent / "apple-touch-icon.png"


@app.get("/apple-touch-icon.png", include_in_schema=False)
def apple_touch_icon() -> Response:
    return Response(APPLE_TOUCH_ICON.read_bytes(), media_type="image/png",
                    headers={"Cache-Control": disease_page.CACHE_CONTROL})


# Ticket HOST2. Claude directory carousel images: a fixed list only; not in the sitemap or any page.
@app.get("/directory/{name}.png", include_in_schema=False)
def directory_carousel_png(name: str) -> Response:
    body = directory_png.png_bytes(name)
    if body is None:
        raise HTTPException(status_code=404, detail="Not Found")
    return Response(body, media_type="image/png",
                    headers={"Cache-Control": "public, max-age=31536000, immutable"})


# Ticket BOT1. Training crawlers that get their own robots.txt group: one name per line.
# To add one, add a line. It is a request only.
AI_TRAINING_BOTS = (
    "ClaudeBot",
    "GPTBot",
    "meta-externalagent",
    "CCBot",
    "Google-Extended",
    "Applebot-Extended",
    "Reflectionbot",
    "DataForSeoBot",
    "MJ12bot",
)
AI_TRAINING_BOTS_ROBOTS = "".join(f"User-agent: {bot}\nDisallow: /\n\n" for bot in AI_TRAINING_BOTS)


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots() -> str:
    """Ticket 3.50. Search engines may read everything except the API.
    Ticket G6: with SITEMAP_ENABLED on, it also says so and names the sitemap.
    Ticket PRV1: with PREVIEW_MODE on, nothing may be read and no sitemap is named.
    Ticket BOT1: the AI_TRAINING_BOTS groups come above the "*" group."""
    if _preview_on():
        return "User-agent: *\nDisallow: /\n"
    if _sitemap_on():
        return AI_TRAINING_BOTS_ROBOTS + f"User-agent: *\nAllow: /\nDisallow: /api/\n\nSitemap: {SITEMAP_INDEX_URL}\n"
    return AI_TRAINING_BOTS_ROBOTS + "User-agent: *\nDisallow: /api/\n"


# Ticket MCPDISC1. One MCP Server Card and one AI Catalog, so an agent can find the MCP service from
# the main site. The card follows modelcontextprotocol/experimental-ext-server-card (schema.ts,
# docs/discovery.md) and the catalog follows Agent-Card/ai-catalog (ai-catalog.md, specVersion 0.9).
# Every word of the card is server.json's (Kashish approved it on 8 Dec), and a test holds them equal;
# "$schema" is the spec's one required field that server.json does not have. No new sentence.
# Three addresses give the card's bytes and one gives the catalog's (no /.well-known/ard.json: ARD
# may not accept this format). The card is served as application/mcp-server-card+json and the catalog
# as application/ai-catalog+json, the media types the two specs name. GET and HEAD only (HEAD is
# answered like GET by _HeadLikeGet), no cookie, the sitemap's Cache-Control, in no sitemap, and
# robots.txt is unchanged. The four blocked AI crawlers still get their 403 from _BlockAiBots.
MCP_SERVER_CARD_PATH = "/.well-known/mcp/server-card.json"
MCP_SERVER_CARD = {
    "$schema": "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json",
    "name": "com.moonlightclues/moonlight",
    "title": "Moonlight",
    "description": "Search diseases, medicines and proteins, find recruiting trials, and see a medicine's sources.",
    "version": "1.3.0",  # ticket EA3 (was 1.2.0, ticket APP8): follows server.json
    "websiteUrl": "https://moonlightclues.com",
    "repository": {
        "url": "https://github.com/Moonlight-Clues/moonlight",
        "source": "github",
        "id": "1452190982",
    },
    "remotes": [{"type": "streamable-http", "url": "https://mcp.moonlightclues.com/mcp"}],
}
AI_CATALOG = {
    "specVersion": "0.9",
    "entries": [
        {
            "identifier": "urn:air:moonlightclues.com:mcp:moonlight",
            "type": "application/mcp-server-card+json",
            "url": disease_page.SITE + MCP_SERVER_CARD_PATH,
        }
    ],
}


def _discovery_answer(document: dict, media_type: str) -> Response:
    body = json.dumps(document, indent=2, ensure_ascii=False).encode("utf-8") + b"\n"
    return Response(body, media_type=media_type, headers={"Cache-Control": disease_page.CACHE_CONTROL})


@app.get(MCP_SERVER_CARD_PATH, include_in_schema=False)
@app.get("/.well-known/mcp.json", include_in_schema=False)
@app.get("/.well-known/mcp-server", include_in_schema=False)
def mcp_server_card() -> Response:
    return _discovery_answer(MCP_SERVER_CARD, "application/mcp-server-card+json")


@app.get("/.well-known/ai-catalog.json", include_in_schema=False)
def ai_catalog() -> Response:
    return _discovery_answer(AI_CATALOG, "application/ai-catalog+json")


# Glama's ownership claim token. Glama re-checks this file daily, so it must stay.
GLAMA_CLAIM_TOKEN = "glama_claim_GCu-II3usAdv_PX0fPZW-_GKGGxJdG82"
GLAMA_CLAIM = {"$schema": "https://glama.ai/mcp/schemas/connector.json", "claim": GLAMA_CLAIM_TOKEN}


@app.get(GLAMA_CLAIM_PATH, include_in_schema=False)
def glama_claim() -> Response:
    return _discovery_answer(GLAMA_CLAIM, "application/json")


# Ticket OAI1. OpenAI Apps domain verification: plain text from OPENAI_APPS_CHALLENGE, 404 when unset.
OPENAI_APPS_CHALLENGE_PATH = "/.well-known/openai-apps-challenge"
OPENAI_APPS_CHALLENGE_SETTING = "OPENAI_APPS_CHALLENGE"


def _openai_apps_challenge() -> Optional[str]:
    value = os.environ.get(OPENAI_APPS_CHALLENGE_SETTING, "").strip()
    return value or None


@app.get(OPENAI_APPS_CHALLENGE_PATH, include_in_schema=False)
def openai_apps_challenge() -> PlainTextResponse:
    value = _openai_apps_challenge()
    if value is None:
        raise HTTPException(status_code=404, detail="Not Found")
    return PlainTextResponse(value)


# Ticket LLM1. One plain llms.txt at the site root for agents: what Moonlight is, the addresses,
# the sitemaps, the sources with licences, how to cite the release (ZEN1: read from CITATION.cff), and the safety line.
# The words are moonlight/llms.txt; Shreshth clears them; Kashish signs for the record.
LLMS_TXT = pathlib.Path(__file__).resolve().parent / "llms.txt"


def _llms_a_to_z() -> str:
    """Ticket OT2 (MAIN 9): llms.txt's page counts, read from the same lists as the home page's A to Z
    rows (_home_rows), so the two never disagree. A list that is not there is not named."""
    parts = [f"{disease_page.num(n)} {kind[:-1].lower()} {'page' if n == 1 else 'pages'}"
             for kind, n, _href in _home_rows()]
    if not parts:
        return ""
    listed = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
    return f"In the A to Z lists there are {listed}. "


@app.get("/llms.txt", response_class=PlainTextResponse)
def llms_txt() -> str:
    # The release every footer names (_site_release); with no pages loaded, the copy's pin (ot_fetch.PIN_FILE).
    release = _site_release() or json.loads((LLMS_TXT.parent / "ot_pin.json").read_text(encoding="utf-8"))["release"]
    number, released = version.release_info()  # ticket ZEN1: CITATION.cff, shipped in the image
    return (LLMS_TXT.read_text(encoding="utf-8").replace("{a_to_z}", _llms_a_to_z())
            .replace("{ot_release}", release).replace("{sources}", guide_page.llms_sources_block())
            .replace("{release_version}", number).replace("{release_date}", released)
            .replace("{paper_doi}", version.paper_doi()))


@app.get("/sitemap.xml")
def sitemap_index() -> Response:
    answer = _sitemap_file("sitemap.xml")
    parts = []
    if _medicine_pages_on() and _medicine_index is not None:
        parts.append(_MEDICINES_SITEMAP)  # ticket MED3: drawn here from the same rows as /medicines
    if _protein_pages_on() and _protein_index is not None:
        parts.append(_PROTEINS_SITEMAP)  # ticket PP-3: drawn here from the same rows as /proteins
    if trials_page.enabled() and _trials_index() is not None:
        parts.append(_TRIALS_SITEMAP)  # ticket TRIALS1d: /trials only
    if departments.enabled() and doctor_view.current(_pages, ot_copy.current(), _trials_index()) is not None:
        parts.append("sitemap-departments.xml")  # ticket DOCTOR1h: /departments and the 16 clean addresses
    if expanded_access.enabled():
        parts.append(_EA_SITEMAP)  # ticket EA5: /expanded-access only
    body = answer.body.decode("utf-8")
    if parts and "</sitemapindex>" in body:
        entries = "".join(f"<sitemap><loc>{disease_page.SITE}/{part}</loc></sitemap>\n"
                          for part in parts if part not in body)
        if entries:
            return Response(body.replace("</sitemapindex>", entries + "</sitemapindex>", 1).encode("utf-8"),
                            media_type="application/xml")
    return answer


@app.get("/" + _MEDICINES_SITEMAP)
def sitemap_medicines() -> Response:
    if not (_sitemap_on() and _medicine_pages_on() and _medicines is not None and _medicine_index is not None):
        raise HTTPException(status_code=404, detail="Not Found")
    return Response(medicine_page.sitemap_text(_medicines).encode("utf-8"), media_type="application/xml")


@app.get("/" + _PROTEINS_SITEMAP)
def sitemap_proteins() -> Response:
    if not (_sitemap_on() and _protein_pages_on() and _proteins is not None and _protein_index is not None):
        raise HTTPException(status_code=404, detail="Not Found")
    return Response(protein_page.sitemap_text(_proteins).encode("utf-8"), media_type="application/xml")


@app.get("/" + _TRIALS_SITEMAP)
def sitemap_trials() -> Response:
    if not (_sitemap_on() and trials_page.enabled() and _trials_index() is not None):
        raise HTTPException(status_code=404, detail="Not Found")
    return Response(trials_page.sitemap_text().encode("utf-8"), media_type="application/xml")


@app.get("/" + _EA_SITEMAP)
def sitemap_expanded_access() -> Response:
    if not (_sitemap_on() and expanded_access.enabled()):
        raise HTTPException(status_code=404, detail="Not Found")
    return Response(expanded_access_page.sitemap_text().encode("utf-8"), media_type="application/xml")


@app.get("/sitemap-{n}.xml")
def sitemap_part(n: str) -> Response:
    return _sitemap_file(f"sitemap-{n}.xml")


@app.get("/corrections", response_class=HTMLResponse)
def corrections() -> str:
    """Ticket 2.66. Every change made by hand to the database's list, newest
    first. Built from the lists at start-up; no network at request time. If
    the app was started without its start-up step (some tests), it is built
    here from the same files, still with no network."""
    return _corrections_page if _corrections_page is not None else corrections_page.page_html(**_index_extras())


@app.get("/api/version")
def build() -> dict:
    """Ticket 3.21. Which build is live: the fingerprint of the served files
    and the Cloud Run revision ("local" when there is none).

    Ticket 3.50: also the address of the published audit (the page sets the
    footer's Paper link from it) and the Open Targets release, for the footer
    line on a disease page. The release is only what fetch.py already
    remembers: this never asks Open Targets, and it is null when not known."""
    # Ticket P3: the copy's release while Moonlight's copy is in use.
    return {"fingerprint": version.FINGERPRINT, "revision": version.REVISION,
            "paper_url": version.PAPER_URL, "data_url": version.DATA_URL,  # data_url: ticket FTR2
            "release": ot_copy.release() or remembered_version()}


# Ticket SCI1b. One listed protein's science row (UniProt 2026_04, SCI1a's build) from the committed file
# moonlight/protein_science.json.gz, read by protein_science.py. No outside call. OFF unless SCIENTIST_VIEW_ENABLED
# is 1, true, on or yes: off, the plain 404 of an address the site never had. On, an unknown slug or a protein with
# no row is the same plain 404.
@app.get(protein_science.PATH_PREFIX + "{slug}")
def protein_science_row(slug: str) -> JSONResponse:
    if not protein_science.enabled():
        raise HTTPException(status_code=404, detail="Not Found")
    row = protein_science.row_for_slug(slug)
    if row is None:
        raise HTTPException(status_code=404, detail="Not Found")
    return JSONResponse(row, headers={"X-Robots-Tag": "noindex"})


@app.get("/api/forwarded")
def forwarded(request: Request) -> dict:
    """Ticket 3.71. How many entries this request's X-Forwarded-For holds
    (0 when none), to set PROXIES_IN_FRONT by. Only the count: never an
    address. Nothing is logged and nothing is stored."""
    return {"entries": len(_forwarded_entries(request))}


# ---- Ticket SR1: the order of the home search (DA8) ----
# Shreshth approved, 4 Dec. Like a librarian putting the book you named on
# top of the pile, in four steps:
# 1. A match whose name, or exact "also called" name, is exactly the typed
#    words comes first (fetch.py already did this; it is kept).
# 2. Then a listed page comes before a page that is not listed.
#    Otherwise Open Targets' own order is kept.
# 3. A subtype is never above its plain parent (its direct parent in the
#    copy) when both match: both hold the typed words, as whole words, in
#    their name or an exact "also called" name. The parent moves up to just
#    above the subtype, even past listed pages ("thyroid": thyroid gland
#    disorder, not listed, above thyroid tumor). So "Crohn disease" comes
#    before "Crohn's colitis", and inflammatory bowel disease, which does
#    not hold "Crohn's", does not move. An exact match stays above a parent
#    that is not exact ("type 2 diabetes" stays above diabetes mellitus).
# 4. A measurement entry (the copy files it under "measurement") is never
#    first: the first match that is not one moves to the top.
# A hand-list abbreviation's entry (ticket 3.47) stays first.
# Ticket LIST1 (MAIN 9, 6 Dec): an unlisted process, trait or broad label
# (moonlight/not_diseases.json) is treated exactly as a measurement in step 4.
# Ticket LIST1b (MAIN 9, 7 Dec): when every exact match (step 1) is a measurement or
# such an entry, and a listed disease is among the other matches, all the other
# matches come first (step 4 inside them) and the exact ones follow, as /search
# draws its Diseases group above "Exact match". The abbreviation entry stays first.
MEASUREMENT_AREA = "EFO_0001444"  # Open Targets' "measurement" group (as build_addresses.py)


@dataclasses.dataclass(frozen=True)
class SearchFacts:
    listed: bool = False
    parents: Tuple[str, ...] = ()
    measurement: bool = False
    not_disease: bool = False  # LIST1: an unlisted entry of not_diseases.json


def _search_facts(ids: Sequence[str]) -> Dict[str, SearchFacts]:
    """id -> what the order needs, from pages.sqlite and the Open Targets
    copy. Read from files only; nothing is asked over the network. An id
    neither file knows gets nothing, and then keeps Open Targets' place."""
    ids = list(dict.fromkeys(ids))
    listed = _pages.listed_ids(ids) if _pages is not None else set()
    known = _addresses()
    if known is not None:
        listed -= known[1]  # a measurement is never listed (as the sitemap)
    copy = ot_copy.current()
    links = copy.disease_links(ids) if copy is not None else {}
    found = {}
    for disease_id in ids:
        parents, areas = links.get(disease_id, ((), ()))
        found[disease_id] = SearchFacts(listed=disease_id in listed, parents=parents,
                                        measurement=MEASUREMENT_AREA in areas,
                                        not_disease=bool(not_diseases.tag(disease_id, disease_id in listed)))
    return found


def search_order(text: str, found: Sequence[fetch.Match]) -> List[fetch.Match]:
    """The matches in SR1's order (the four steps above)."""
    found = list(found)
    head = [found.pop(0)] if found and found[0].abbreviation else []
    facts = _search_facts([match.disease.id for match in found])
    blank = SearchFacts()

    def fact(match):
        return facts.get(match.disease.id, blank)

    def exact(match):
        return fetch._is_what_was_typed(text, match)

    words = re.compile(r"(?<![a-z0-9])" + re.escape(fetch.plain_words(text)) + r"(?![a-z0-9])")

    def holds_the_words(match):
        return any(words.search(fetch.plain_words(name)) for name in (match.disease.name, *match.also_called))

    ordered = sorted(found, key=lambda match: (not exact(match), not fact(match).listed))  # keeps Open Targets' order inside a step
    for _ in range(len(ordered) ** 2):  # each pass moves one parent up; a loop in the data cannot hang
        moved = False
        for at, match in enumerate(ordered):
            if not holds_the_words(match):
                continue
            below = [i for i in range(at + 1, len(ordered))
                     if ordered[i].disease.id in fact(match).parents and exact(ordered[i]) == exact(match)
                     and holds_the_words(ordered[i])]
            if below:
                ordered.insert(at, ordered.pop(below[0]))
                moved = True
                break
        if not moved:
            break
    def not_a_disease(match):  # LIST1: one rule for measurements and processes, traits, labels
        return fact(match).measurement or fact(match).not_disease

    def never_first(matches):  # step 4
        if matches and not_a_disease(matches[0]):
            other = next((i for i, match in enumerate(matches) if not not_a_disease(match)), None)
            if other is not None:
                matches.insert(0, matches.pop(other))
        return matches

    whole = [match for match in ordered if exact(match)]  # steps 1 to 3 keep these on top, together
    rest = [match for match in ordered if not exact(match)]
    if whole and all(not_a_disease(match) for match in whole) and \
            any(fact(match).listed and not not_a_disease(match) for match in rest):
        return head + never_first(rest) + whole  # LIST1b
    return head + never_first(ordered)


@app.get("/api/search")
def search(request: Request, q: str = "") -> dict:
    """Ticket OLD1. The old search box's answer, from Moonlight's own files only.

    Like a librarian who only looks in the library's own card drawer: the
    words are looked up in the diseases one search reads (one_search.Names,
    built from pages.sqlite, the Open Targets copy and the short-form hand
    list), the same way /search finds diseases. Nothing typed here is sent
    to Gemini or to Open Targets. "did_you_mean" stays in the answer, so the
    old box still works, and is always empty.

    Before any of that, the cost guard: the visitor's count, then the
    length of what they typed.
    """
    _count_visit("search", request)
    if len(q) > MAX_SEARCH_LETTERS:
        raise HTTPException(status_code=400, detail=TOO_LONG)
    text = q.strip()
    if not text:
        return {"matches": []}
    names = _old_search
    found = names.search(text) if names is not None else one_search.Found()
    rows = [hit for hit in found.rows if hit.entry.kind == one_search.DISEASE.key][:OLD_SEARCH_ROWS]
    # The page's own stored name, as the old box has always shown it ("Database name: ...", W34);
    # the capital first letter is the box's own job. A display-names row replaces that stored
    # name. With no row the stored letters are unchanged.
    stored = _pages.names_of(hit.entry.id for hit in rows) if _pages is not None else {}
    named = {}
    for hit in rows:
        stored_name = stored.get(hit.entry.id)
        named[hit.entry.id] = (hit.entry.name if stored_name is None
                               else disease_page.display_or_stored(hit.entry.id, stored_name))
    short = abbreviations.entry_for(text)
    answer = {
        "matches": [{"id": hit.entry.id, "name": named[hit.entry.id]} for hit in rows],
        "did_you_mean": [],
        # id -> the page's own "also called" name it was found by, only where there is one.
        "also_called": {hit.entry.id: also for hit in rows
                        for also in [hit.also or names.shown_other_name(text, hit.entry)] if also},
    }
    # Ticket 3.47 (W34). The line under a result found by a hand-list abbreviation.
    if short is not None and any(hit.entry.id == short.disease_id for hit in rows):
        answer["short_names"] = {short.disease_id: abbreviations.short_name_line(short.abbreviation,
                                                                                named[short.disease_id])}
    return answer


@app.get("/api/clues")
def clues(disease_id: str) -> dict:
    # Ticket 3.6. The finished page is filed under the data version that
    # fetch.py already remembers. Looking at it asks nobody anything, so a
    # first ask after a restart, or after the hourly re-read, simply builds
    # the page (the build re-reads the version) and keeps it afterwards.
    # Keeping pages is only a speed-up: with no known version the page is
    # built as before and not kept. An error or a 404 raises out of
    # _build_clues, so it is never kept either.
    before = remembered_version()
    if before is not None:
        kept = _kept_answer(disease_id, before)
        if kept is not None:
            return _with_recruiting(kept, disease_id)
    answer = _build_clues(disease_id)
    after = remembered_version()
    if after is not None and before in (None, after):  # not if the version changed meanwhile
        _keep_answer(disease_id, after, answer)
    return _with_recruiting(answer, disease_id)


def _with_recruiting(answer: dict, disease_id: str) -> dict:
    """Ticket R2. A copy of the answer with "recruiting" added last. It is
    worked out for every ask, not kept, because the 14-day rule depends on
    today's date.

    Ticket 3.41: when there is a "recruiting" block, it also carries
    "eu_register_url" (the same for every disease), so the page can build its
    link without writing an address. It is added here, not in _recruiting, so
    that function keeps its shape."""
    recruiting = _recruiting(disease_id, _trials)
    if recruiting is not None:
        recruiting = {**recruiting, "eu_register_url": trials.EU_REGISTER_URL}
    return {**answer, "recruiting": recruiting}


# Ticket CORRTRIAL1. A hand correction removes a false approval; it does not
# hide real trials. OFF unless CORRECTIONS_KEEP_TRIALS_ENABLED is 1, true, on
# or yes: with it off every page is byte for byte what it was. On, an
# approval-type correction with a ClinicalTrials.gov study for this disease
# stays in the In-trials boxes; a trial-type or unclear correction still
# keeps it out. The Approved tab is not touched.
KEEP_TRIALS_SETTING = "CORRECTIONS_KEEP_TRIALS_ENABLED"


def _keep_trials_on() -> bool:
    return os.environ.get(KEEP_TRIALS_SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def _build_clues(disease_id: str) -> dict:
    found = _find(disease_id)
    disease = found.disease
    wrong = looks_wrong(disease.id)  # the corrections list, for this disease only
    words = warning_words(disease.id)  # each listed card's own red words (ticket 2.18)
    new_clues, wrong_way = _shown_new_clues(found)  # ticket 2.18: left out by hand
    # Ticket 3.7. The main Approved list only, without the red-warning cards.
    one_way = one_way_proteins(found.approved, wrong)
    notes = found.withdrawal_notes  # ticket 2.31: the cards with the withdrawal line
    # Ticket 3.10. The scan medicines' cards carry the tag, on the main list and in every box.
    scans = diagnostic_ids(disease.id)
    answer = {
        "disease": {"id": disease.id, "name": disease.name},
        "about_disease": _about_json(disease),
        "rule_text": RULE_TEXT,
        # The three tabs, in the order the page shows them.
        # Ticket 2.39: only the main list is handed the limit notes.
        # Ticket 2.63: and the wider-label notes.
        "approved": [_approved_json(medicine, wrong, words, notes, found.limit_notes, scans,
                                    found.wider_label_notes, found.card_notes, found.label_lines)
                     for medicine in found.approved],
        # Ticket 3.11: a trial card opens a study for this disease first.
        "being_studied": [_clue_json(clue, disease, one_way, found.studies)
                          for clue in found.being_studied],
        "new_clues": [_clue_json(clue, disease, one_way) for clue in new_clues],
        "left_out": {group: found.left_out[group] for group in LEFT_OUT_GROUPS},
    }
    if found.release:
        # Ticket P3. The release this page was drawn from. Only there while
        # Moonlight's copy is in use; the page's release line shows it.
        answer["release"] = found.release
    if found.narrower:
        # The folded box "Approved for a narrower disease". Only there when
        # it holds something. The page shows it above the wider-group box.
        answer["narrower"] = [
            _approved_json(medicine, wrong, words, notes, diagnostic=scans,
                           hand_notes=found.card_notes)
            for medicine in found.narrower]
    if found.wider_group:
        # The folded box in the Approved tab. Only there when it holds something.
        answer["wider_group"] = [
            _approved_json(medicine, wrong, words, notes, diagnostic=scans,
                           hand_notes=found.card_notes)
            for medicine in found.wider_group]
    # Ticket 2.21. The folded box under the In trials list. No existing rule
    # is undone by it: a medicine left out by hand for this disease, or on
    # the corrections list for it, is not shown here either. Ticket CORRTRIAL1:
    # with the switch on, an approval-type correction with a ClinicalTrials.gov
    # study for this disease is left in; a trial-type or unclear correction
    # still keeps it out.
    hide_from_trials = still_hide_from_trial_boxes(disease.id, found.studies) if _keep_trials_on() else wrong
    more = keep_out(found.more_in_trials, pushes_wrong_way(disease.id) | hide_from_trials)
    if more:
        # Only there when it holds something, like the Approved tab's boxes.
        answer["more_in_trials"] = [_more_in_trials_json(medicine) for medicine in more]
    # Ticket 2.24. The second folded box, under that one. The same holds:
    # the hand-written lists take a medicine out of it too.
    new = keep_out(found.new_in_trials, pushes_wrong_way(disease.id) | hide_from_trials)
    if new:
        answer["new_in_trials"] = [_more_in_trials_json(medicine) for medicine in new]
    # Ticket 2.28. The folded box at the bottom of the New clues tab: the
    # ids of the new clues that carry the opposite-way line, in the list's
    # own order. The clues themselves stay in "new_clues", so nothing is
    # removed. A clue left out by hand is not in new_clues, so not here.
    boxed = opposite_box(new_clues, one_way)
    if boxed:
        # Only there when it holds something, like the other boxes.
        answer["opposite_way_box"] = [_clue_id(clue) for clue in boxed]
    # Ticket 2.27. The folded box at the bottom of the Approved tab: the ids
    # of the main list's cards that carry a red warning, in the list's own
    # order. The cards themselves stay in "approved", each with its
    # "warning", so nothing is removed. The page leaves them out of the
    # main list and out of the tab's number.
    # Ticket 3.16 (Q7): the red cards of the narrower box and the
    # wider-group box are named too, A to Z with the main list's. They also
    # stay in their own list ("narrower", "wider_group"), and the page
    # leaves them out of that box: each card is shown once, in the red box.
    looks_wrong_box = wrong_approvals_box(found.approved, disease.id,
                                          found.narrower, found.wider_group)
    if looks_wrong_box:
        # Only there when it holds something, like the other boxes.
        answer["wrong_approvals_box"] = [medicine.id for medicine in looks_wrong_box]
    # Ticket 2.42. The folded box directly above that one: the ids of the
    # main list's cards whose grey line is the "no regulator record" line or
    # the Japan line, in the list's own order. The red box wins: a card in
    # it is not named here. The cards stay in "approved", each as it was.
    # The page leaves them out of the main list and out of the tab's number.
    # Ticket SAFE8. The folded box straight under the main list: the ids of the cards
    # whose label is for a medicine given beside the treatment. They stay in "approved".
    # A card is in one box only: red first, then this one, then the no-regulator box.
    beside = supporting_box(found.approved, disease.id, found.label_lines)
    beside_ids = {medicine.id for medicine in beside}
    if beside:
        # Only there when it holds something, like the other boxes.
        answer["supporting_box"] = [medicine.id for medicine in beside]
    no_record_box = [medicine for medicine in no_regulator_box(found.approved, disease.id)
                     if medicine.id not in beside_ids]
    if no_record_box:
        # Only there when it holds something, like the other boxes.
        answer["no_regulator_box"] = [medicine.id for medicine in no_record_box]
    if wrong_way:
        # One line for the bottom of the New clues list: the engine's
        # words. Only there when a clue was left out by hand.
        answer["wrong_way_line"] = wrong_way_line(wrong_way)
    # Ticket 3.22. The hand-written year list, for the main Approved list only.
    # The order is not touched here (A to Z, as always): the page sets the order.
    # A card with no entry gets no key at all.
    # Ticket 2.69. The earliest of that year and the card's PMDA original
    # approval for this disease: "(Japan)" only when Japan is strictly earlier.
    # Ticket T7. The grey line, on whichever card the medicine already has.
    grey = getattr(found, "grey", ())
    for key in ("approved", "narrower", "wider_group", "being_studied", "more_in_trials", "new_in_trials"):
        for card in answer.get(key, []):
            if card.get("id") in grey:
                card["ctgov_note"] = CTGOV_TRIAL_LINE
    # Ticket T3. Trials on the trial cards: the In trials list and its two boxes.
    # Ticket T7. NCT ids from the disease search are added for the lookup only.
    # They do not change which link a card already opens.
    trial_cards = (answer["being_studied"] + answer.get("more_in_trials", [])
                   + answer.get("new_in_trials", []))
    extra = getattr(found, "extra_ncts", {})
    merged = {}
    counted = set()
    for card in trial_cards:
        links = set(found.studies.get(card["id"], ()))
        for nct in extra.get(card["id"], ()):
            links.add(trials.study_url(nct))
            counted.add(nct)
        merged[card["id"]] = links
        counted.update(trials.nct_numbers(found.studies.get(card["id"], ())))
    _add_trials(trial_cards, merged, disease.name,
                boxes=[answer[key] for key in ("more_in_trials", "new_in_trials") if key in answer])
    # Ticket T7. The count line and the sources line, only when the search
    # was stored and the tab has a card. A skipped search keeps today's cards
    # and adds the register link for the whole disease.
    row = getattr(found, "search", None)
    # Ticket T8. Names found only on ClinicalTrials.gov. At most 300 cards.
    # Past that, the register's search for the disease.
    only_cards = 0
    only_ncts = set()
    if row is not None and row.stored and row.ctgov_only:
        ordered = sorted(row.ctgov_only, key=lambda item: (item.name.casefold(), item.name))
        sent = ordered[:CTGOV_ONLY_SENT]
        answer["ctgov_only"] = {
            "trials": len({nct for item in row.ctgov_only for nct in item.nct_ids}),
            "note": CTGOV_ONLY_NOTE,
            "line": CTGOV_ONLY_LINE,
            "cards": [{"name": item.name} for item in sent],
        }
        if len(ordered) > CTGOV_ONLY_SENT:
            answer["ctgov_only"]["more_url"] = trials.condition_search_url(row.name)
        only_cards = len(sent)
        only_ncts = {nct for item in sent for nct in item.nct_ids}
    shown = len(trial_cards) + only_cards
    if row is not None and row.stored and shown:
        answer["trials_count_line"] = trials_count_line(shown, len(counted | only_ncts))
        answer["trials_sources_line"] = TRIALS_SOURCES_LINE
    if row is not None and not row.stored and row.name_trial_total:
        answer["all_trials"] = {"total": row.name_trial_total,
                                "url": trials.condition_search_url(row.name)}
    first_years = folded_first_years(approval_years.load())  # FOLD1: a salt's year is its medicine's
    japan_firsts = pmda_original_approvals()
    for card, medicine in zip(answer["approved"], found.approved):
        first = earliest_first_approved(first_years.get(medicine.id),
                                        japan_firsts.get((medicine.id, disease.id)))
        if first is not None:
            card["first_approved"] = first
    return answer


def _explanation_json(clue_id: str, answer: explain.Explanation) -> dict:
    return {
        "clue_id": clue_id,
        "text": answer.text,
        "source": answer.source,  # "gemini" or "template"
        "model": answer.model,  # None for the template
    }


@app.get("/api/explain")
def explain_clue(request: Request, disease_id: str, clue_id: str) -> dict:
    place = _take_place("explain", request)
    if place is None:
        # Over the limit. Only an explanation this program has already
        # handed out is given, and finding it asks nobody anything.
        # Anything else is a 429 and nothing else: no template explanation.
        kept = explain.remembered(disease_id, clue_id)
        if kept is None:
            raise HTTPException(status_code=429, detail=TOO_MANY)
        return _explanation_json(clue_id, kept)

    # The place is given back unless a new Gemini call is needed (ticket
    # 6.1): a saved explanation, a 404 and a 502 are not counted.
    keep_place = False
    try:
        found = _find(disease_id)
        # Only a new clue or a medicine being studied can be explained. A
        # medicine already approved for the disease is not a clue: it is
        # "not found" here, like anything else. So is a clue left out by hand
        # (ticket 2.18): its card is not shown, so nothing asks for it.
        for clue in _shown_new_clues(found)[0] + found.being_studied:
            if _clue_id(clue) == clue_id:
                break
        else:
            raise HTTPException(status_code=404, detail="No clue with this id for this disease.")
        # A finished explanation is saved under the data version the clue came
        # from. _find has just read that version, so this asks nothing new.
        # Ticket P3: a page drawn from Moonlight's copy came from the copy's release.
        try:
            version = found.release if found.source == COPY else data_version()
        except (FetchError, requests.RequestException):
            raise HTTPException(
                status_code=502, detail="Could not get the data from Open Targets."
            ) from None
        answer = explain.saved_explanation(
            clue, found.disease, found.known_names, data_version=version)
        if answer is None:
            keep_place = True  # a new Gemini call: this one is counted
            answer = explain.explain(clue, found.disease, found.known_names,
                                     data_version=version)
    finally:
        if not keep_place:
            _give_back(place)
    explain.remember(disease_id, clue_id, version, answer)
    return _explanation_json(clue_id, answer)


# ---- reports (ticket 3.3) ----

def _take_report_place(request: Request) -> Optional[_Place]:
    """Write this report on the visitor's report notepad and say where,
    or say None if MAX_REPORTS are already on it from the last
    REPORT_WINDOW_SECONDS. Empty notepads are thrown away as it goes."""
    now = _now()
    oldest_kept = now - REPORT_WINDOW_SECONDS
    key = _visitor(request)
    with _visits_lock:
        for old in [k for k, times in _reports_sent.items() if times[-1] <= oldest_kept]:
            del _reports_sent[old]
        times = _reports_sent.setdefault(key, deque())
        while times and times[0] <= oldest_kept:
            times.popleft()
        if len(times) >= MAX_REPORTS:
            return None
        times.append(now)
    return (("report", key), now)


def _give_back_report(place: _Place) -> None:
    """Rub a report off the notepad: it was not kept after all."""
    (_lane, key), written = place
    with _visits_lock:
        times = _reports_sent.get(key)
        if times is None:
            return
        try:
            times.remove(written)
        except ValueError:
            return
        if not times:
            del _reports_sent[key]


def _bad(why: str) -> HTTPException:
    return HTTPException(status_code=400, detail=why)


def _an_id(body: dict, name: str) -> str:
    value = body.get(name)
    if not isinstance(value, str) or not value.strip() or len(value) > REPORT_ID_LIMIT:
        raise _bad("A report needs " + name + ", up to " + str(REPORT_ID_LIMIT) + " letters.")
    return value


def _release(disease_id: str = "") -> Optional[str]:
    """The Open Targets release the page was drawn from. It is remembered by
    fetch.py, so this normally asks nothing. If it cannot be read, the
    report is still kept, without it. Ticket P3: the copy's release when
    Moonlight's copy holds the page's disease."""
    if disease_id and ot_copy.holds(disease_id):
        return ot_copy.release()
    try:
        return data_version()
    except (FetchError, requests.RequestException):
        return None


@app.post("/api/report")
async def report(request: Request):
    """One visitor's report about one card (ticket 3.3).

    Nothing about the visitor is kept: no address, no browser, no cookie.
    The address is only the key of the report counter, in memory.
    """
    # Ticket CL5 (AUD1 5.6). Only application/json, with or without a charset.
    kind = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if kind != "application/json":
        raise HTTPException(status_code=415, detail="A report is sent as application/json.")
    try:
        body = await request.json()
    except ValueError:
        raise _bad("A report is sent as JSON.") from None
    if not isinstance(body, dict):
        raise _bad("A report is sent as JSON.")
    # The honeypot: a box people never see. Only a robot fills it in. It is
    # told "thank you" and nothing is kept, so it learns nothing.
    if body.get("website"):
        return {"ok": True}
    disease_id, medicine_id = _an_id(body, "disease_id"), _an_id(body, "medicine_id")
    reason = body.get("reason")
    if not isinstance(reason, str) or reason not in reports.REASONS:
        raise _bad("A report needs one of the four reasons.")
    name = body.get("medicine_name")
    if not isinstance(name, str) or len(name) > REPORT_NAME_LIMIT:
        raise _bad("A report needs the medicine's name.")
    tab, box = body.get("tab"), body.get("box")
    if tab not in REPORT_TABS or box not in REPORT_BOXES:
        raise _bad("A report needs the card's tab and box.")
    note = body.get("note")
    if note is not None and not isinstance(note, str):
        raise _bad("The note is words.")

    place = _take_report_place(request)
    if place is None:
        raise HTTPException(status_code=429, detail=TOO_MANY)
    doc = {
        "disease_id": disease_id,
        "medicine_id": medicine_id,
        "medicine_name": name.strip(),
        "tab": tab,
        "box": box,
        "reason": reason,
        "note": reports.clean_note(note),
        "created_at": datetime.datetime.now(datetime.timezone.utc),
        "release": _release(disease_id),
        "revision": os.environ.get("K_REVISION") or None,
        "status": "new",
    }
    if _preview_on():
        return {"ok": True}  # Ticket PRV1b: a preview revision writes nothing to Firestore
    try:
        reports.save_report(doc)
    except reports.StoreUnavailable:
        _give_back_report(place)  # not kept, so not counted
        return JSONResponse(status_code=503, content={"detail": "Could not keep the report."})
    return {"ok": True}
