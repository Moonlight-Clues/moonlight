"""Ticket LIVE1 (MAIN 13). The site as it really runs: every switch set as live, every real hand list loaded.

Fix 1 of MAIN 13's code review (tests mostly check a site that is not the live one). This file:

1. Builds the small test site (the 18 proof diseases from the 26.12 cut, tests/med3/helper.py) the way the image
   builds it, with every hand list on: pages.sqlite, medicines.sqlite, proteins.sqlite, the sitemap files and the
   disease index (Dockerfile order). Every conftest marker that puts a real hand list back is on
   (live1_site.HAND_LIST_MARKS), so no list is blanked or trimmed.
2. Starts the real app (its own start-up reads and checks every hand list and opens every file) with every value
   the live service "moonlight" has in deploy/service.yaml, plus DOCTOR_VIEW_ENABLED, HOME_V3_ENABLED and
   DOCTOR_ALERTS_ENABLED. Requests come to https://moonlightclues.com, as CANONICAL_HOST is set.
3. Opens every page type once: each answers 200, or its own redirect, and no server error.
4. Builds the MCP server with every value deploy/mcp-service.yaml sets, and calls every tool it lists once.

Weekly alerts use a fake store and a fake mailer (no Firestore, no mail). Offline: an Open Targets question is answered
from the copy by the image build's own answerer (scripts/build_pages.py), Gemini and every other outside request are
refused, and no key is read or set. Changes nothing in the site.
"""

import datetime
import json
import pathlib
import re
import secrets
import sys

import anyio
import pytest
import requests
from fastapi.testclient import TestClient
from mcp import Client

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)
import live1_site  # noqa: E402

from moonlight import (alerts, api, departments, disease_index, disease_page, doctor_view, explain,  # noqa: E402
                       fetch, mcp_server, medicine_page, ot_copy, protein_page, trials)

pytestmark = live1_site.HAND_LIST_MARKS

MP2 = helper.load_script("build_medicines")
PP1 = helper.load_script("build_proteins")
P4 = helper.load_script("build_pages")
SITEMAP = helper.load_script("build_sitemap")
INDEX = helper.load_script("build_disease_index")
SITE = "https://moonlightclues.com"
TODAY = datetime.date(2026, 12, 5)  # the frozen trials file is 30 Nov's; its recruiting rows are still in date on this day
DISEASE, DISEASE_ID = "asthma", "MONDO_0004979"
SHAPED = "PDE5A"  # a listed protein of the small site with a pinned AlphaFold shape (SHAPE1, SHAPE2)
SERVER_ERROR = re.compile(r"Internal Server Error|Traceback \(most recent call last\)")

# Every app attribute the start-up sets. Put back afterwards, so no later test file sees this site.
STARTUP_STATE = ("_trials", "_search", "_pages", "_index", "_corrections_page", "_medicines", "_medicine_index",
                 "_proteins", "_protein_medicines", "_protein_index", "_one_search", "_old_search")


# ---------------------------------------------------------------- the build, as the image does it

@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("live1")
    links = folder / "clue_links.jsonl"
    cut, pages = helper.build_pages(folder, cut_xz=helper.CUT_26_12, clue_links=links)
    medicines = folder / "medicines.sqlite"
    MP2.build(pages, cut, medicines, log=lambda line: None, clue_links=links,
              facts=MP2.DEFAULT_FACTS, addresses=MP2.DEFAULT_ADDRESSES)
    proteins = folder / "proteins.sqlite"
    PP1.build(pages, medicines, cut, proteins, log=lambda line: None)
    sitemap = folder / "sitemap"
    SITEMAP.build(pages, sitemap, with_index=True)
    index = folder / "disease_index" / "diseases.json"
    INDEX.build(pages, index, sitemap=sitemap)
    return {"cut": cut, "pages": pages, "medicines": medicines, "proteins": proteins, "sitemap": sitemap,
            "index": index}


def refuse(*args, **kwargs):
    raise AssertionError("LIVE1: the site asked an outside host")


class FakeStore:
    """DOCTOR2's five calls, in memory (no Firestore)."""

    class Pending:
        def __init__(self, email, token):
            self.email, self.confirm_token = email, token

    class Subscriber:
        def __init__(self, email, token):
            self.email, self.stop_token = email, token

    def __init__(self):
        self.pending, self.confirmed = {}, {}

    def add_pending(self, email, departments_):
        token = secrets.token_urlsafe(32)
        self.pending[token] = (email, tuple(departments_))
        return self.Pending(email, token)

    def confirm(self, token):
        found = self.pending.pop(token, None)
        if found is None:
            return None
        stop = secrets.token_urlsafe(32)
        self.confirmed[stop] = found
        return self.Subscriber(found[0], stop)

    def stop(self, token):
        return self.confirmed.pop(token, None) is not None

    def confirmed_for(self, department):
        return [self.Subscriber(e, t) for t, (e, d) in sorted(self.confirmed.items()) if department in d]

    def delete_expired(self):
        return 0


class FakeMailer:
    def __init__(self):
        self.sent = []

    def send(self, message):
        self.sent.append(message)


def _set_env(mp, wanted: dict):
    """Exactly the live set: every name the two deploy files or the ticket set is given its live value for this
    service, or taken away when this service does not set it."""
    for name in live1_site.all_names():
        mp.delenv(name, raising=False)
    for name, value in wanted.items():
        mp.setenv(name, value)


@pytest.fixture(scope="module")
def live(built):
    """The real app, started with the website's live set. Yields (client, store, mailer)."""
    mp = pytest.MonkeyPatch()
    kept = {name: getattr(api, name) for name in STARTUP_STATE}
    try:
        _set_env(mp, live1_site.website())
        mp.setenv(ot_copy.FILE_ENV, str(built["cut"]))
        mp.setenv(disease_page.FILE_ENV, str(built["pages"]))
        mp.setenv(medicine_page.FILE_ENV, str(built["medicines"]))
        mp.setenv(protein_page.FILE_ENV, str(built["proteins"]))
        mp.setenv(disease_index.FILE_ENV, str(built["index"]))
        mp.setattr(api, "SITEMAP_DIR", built["sitemap"])
        mp.setattr(api, "_today", lambda: TODAY)
        mp.setattr(fetch, "_send", refuse)
        # The old /api/clues asks Open Targets live for a disease's own record even on the live site (the copy does
        # not answer that question). Offline, the image build's own answerer answers it from the copy instead.
        mp.setattr(fetch, "_post_json", P4.answer_from_copy)
        mp.setattr(explain, "_gemini_request", refuse)
        mp.setattr(requests.Session, "request", refuse)
        store, mailer = FakeStore(), FakeMailer()
        alerts.forget()
        mp.setattr(alerts, "store", lambda: store)
        mp.setattr(alerts, "mailer", lambda: mailer)
        ot_copy.forget()
        doctor_view.forget()
        api.forget_answers()
        api.forget_visitors()
        with TestClient(api.app, base_url=SITE, follow_redirects=False) as client:
            yield client, store, mailer
    finally:
        mp.undo()
        alerts.forget()
        doctor_view.forget()
        ot_copy.forget()
        api.forget_answers()
        for name, value in kept.items():
            setattr(api, name, value)


@pytest.fixture
def client(live):
    api.forget_visitors()  # the visitor limits are per test here, as each test is a new visitor
    return live[0]


def _good(answer, path):
    assert not SERVER_ERROR.search(answer.text), path
    assert answer.content or answer.status_code in (301, 302, 303, 307, 308), path


def _ok(client, path, kind=None):
    answer = client.get(path)
    assert answer.status_code == 200, (path, answer.status_code, answer.text[:300])
    _good(answer, path)
    if kind is not None:
        assert answer.headers["content-type"].startswith(kind), (path, answer.headers["content-type"])
    return answer


def _moved(client, path, status, where):
    answer = client.get(path)
    assert answer.status_code == status, (path, answer.status_code, answer.text[:300])
    # some routes write the full https://moonlightclues.com address, some the path alone: both reach the same page
    assert answer.headers["location"].removeprefix(SITE) == where, (path, answer.headers["location"])
    _good(answer, path)
    return answer


# ---------------------------------------------------------------- the live set itself

def test_the_live_set_is_read_from_both_deploy_files():
    site, mcp = live1_site.website(), live1_site.mcp()
    # the website: 20 *_ENABLED switches and DISEASE_ADDRESS_REDIRECTS on the service, plus the ticket's three, plus EXPANDED_ACCESS_ENABLED (ticket EA5), plus SCIENTIST_VIEW_ENABLED (ticket SWREC1), plus RATE_LIMIT_ENABLED (ticket SWREC2);
    # the key is a secret, never a value here
    assert len(live1_site.switches(site)) == 27 and "GEMINI_API_KEY" not in site
    assert site["CANONICAL_HOST"] == "moonlightclues.com"
    assert {"DOCTOR_VIEW_ENABLED", "HOME_V3_ENABLED", "DOCTOR_ALERTS_ENABLED"} <= set(site)
    # the MCP: 18 switches since ticket SWREC1 added SCIENTIST_VIEW_ENABLED (was 17)
    assert len(live1_site.switches(mcp)) == 18 and mcp["MOONLIGHT_FIRESTORE_CACHE"] == "0"
    assert "DATA_JSON_ENABLED" in mcp and "DATA_JSON_ENABLED" not in site


def test_every_hand_list_marker_in_conftest_is_on_here():
    conftest = (pathlib.Path(__file__).resolve().parent / "conftest.py").read_text(encoding="utf-8")
    named = set(re.findall(r'"markers", "([a-z0-9_]+):', conftest))
    assert named == set(live1_site.HAND_LIST_MARKERS)


def test_the_app_started_with_every_file_open(live):
    for name in STARTUP_STATE:
        assert getattr(api, name) is not None, name
    assert len(api._pages) == 18 if hasattr(api._pages, "__len__") else True
    assert doctor_view.current(api._pages, ot_copy.current(), api._trials_index()) is not None


# ---------------------------------------------------------------- every page type, once

def test_home(client):
    page = _ok(client, "/", "text/html").text
    assert "For learning and research exploration, not medical advice." in page


def test_disease_page_and_its_tabs(client):
    for view in helper.VIEWS:
        _ok(client, f"/disease/{DISEASE}{view}", "text/html")


def test_disease_ways_in(client):
    _moved(client, "/disease", 301, "/diseases")
    _ok(client, "/diseases", "text/html")
    _ok(client, "/diseases/a", "text/html")
    _ok(client, "/diseases/search?q=asthma", "text/html")


def _first(rows):
    assert rows, "the small site has none"
    return rows[0]["slug"]


def test_medicine_page_and_index(client):
    slug = _first(api._medicines.listed())
    _ok(client, f"/medicine/{slug}", "text/html")
    _ok(client, "/medicines", "text/html")
    _ok(client, f"/medicines/{slug[0]}", "text/html")


def test_protein_page_and_index(client):
    slug = _first(api._proteins.listed())
    _ok(client, f"/protein/{slug}", "text/html")
    _ok(client, "/proteins", "text/html")
    _ok(client, f"/proteins/{slug[0]}", "text/html")


def test_trials(client):
    _ok(client, "/trials", "text/html")
    _ok(client, f"/trials/{DISEASE}", "text/html")


def test_departments_and_every_department(client):
    _ok(client, "/departments", "text/html")
    for slug in doctor_view.department_slugs():
        page = _ok(client, f"/{slug}", "text/html").text
        assert alerts.SIGNUP_PATH in page, slug  # the alert form, with DOCTOR_ALERTS_ENABLED on
    first = doctor_view.department_slugs()[0]
    _moved(client, f"/departments/{first}", 301, f"/{first}")


def test_privacy_add_guide_corrections_search_changes(client):
    for path in ("/privacy", "/add", "/guide", "/corrections", "/search?q=asth", "/changes"):
        _ok(client, path, "text/html")
    _moved(client, f"/search?q={DISEASE}", 303, f"/disease/{DISEASE}")  # a whole name opens its page
    _moved(client, "/agents", 302, "/add")


def test_alerts_pages_with_a_fake_store_and_mailer(live, client):
    _, store, mailer = live
    slug = doctor_view.department_slugs()[0]
    answer = client.post("/alerts/signup", data={"department": slug, "email": "someone@example.org"})
    assert answer.status_code == 200, answer.text[:300]
    _good(answer, "/alerts/signup")
    assert len(mailer.sent) == 1 and mailer.sent[0].to == "someone@example.org"
    token = next(iter(store.pending))
    _ok(client, f"/alerts/confirm?t={token}", "text/html")
    answer = client.post(f"/alerts/confirm?t={token}")
    assert answer.status_code == 200, answer.text[:300]
    stop = next(iter(store.confirmed))
    _ok(client, f"/alerts/stop?t={stop}", "text/html")
    answer = client.post(f"/alerts/stop?t={stop}")
    assert answer.status_code == 200, answer.text[:300]
    assert not store.confirmed


def test_sitemaps(client):
    index = _ok(client, "/sitemap.xml", "application/xml").text
    for name in ("sitemap-1.xml", "sitemap-medicines.xml", "sitemap-proteins.xml", "sitemap-trials.xml",
                 "sitemap-departments.xml", "sitemap-expanded-access.xml"):
        _ok(client, f"/{name}", "application/xml")
        assert f"{SITE}/{name}" in index, name


def test_robots_llms_version_and_feeds(client):
    for path in ("/robots.txt", "/llms.txt", "/api/version", "/changes.xml", "/.well-known/mcp.json"):
        _ok(client, path)


def test_the_old_api_and_search(client):
    _ok(client, f"/api/clues?disease_id={DISEASE_ID}", "application/json")
    _ok(client, f"/api/search?q={DISEASE}", "application/json")


# ---------------------------------------------------------------- every MCP tool, once, with the MCP's live set

@pytest.fixture
def mcp_tools(live, monkeypatch):
    """The MCP server built as moonlight-mcp builds it: deploy/mcp-service.yaml's values, then mcp_server.build()."""
    _set_env(monkeypatch, live1_site.mcp())
    mcp_server.forget()
    mcp_server.refresh()
    made = mcp_server.build()
    yield made
    mcp_server.forget()
    api.forget_answers()


def _call_all(made, calls):
    async def go():
        out = {}
        async with Client(made) as session:
            listed = [tool.name for tool in (await session.list_tools()).tools]
            for name, arguments in calls:
                result = await session.call_tool(name, arguments)
                out[name] = result
        return listed, out
    return anyio.run(go)


def test_every_mcp_tool_answers(mcp_tools):
    medicine = api._medicines.listed()[0]
    protein = api._proteins.listed()[0]
    symbols = [row["name"] for row in api._proteins.listed()]  # a protein row is filed by its symbol
    assert SHAPED in symbols, symbols[:20]
    trial = trials.Trials.open()
    calls = [
        ("moonlight_search", {"q": DISEASE}),
        ("moonlight_get_disease", {"name_or_id": DISEASE}),
        ("moonlight_get_medicine", {"name": medicine["name"]}),
        ("moonlight_get_protein", {"symbol": protein["name"]}),
        ("moonlight_list_corrections", {}),
        ("moonlight_get_status", {}),
        ("moonlight_find_trials", {"disease": DISEASE}),
        ("moonlight_check_claim", {"medicine": medicine["name"], "disease": DISEASE}),
        ("moonlight_show_protein_shape", {"symbol": SHAPED}),
    ]
    listed, first = _call_all(mcp_tools, calls)
    found = json.loads(first["moonlight_find_trials"].content[0].text)
    nct = re.search(r"NCT\d{8}", json.dumps(found))
    assert nct, "find_trials named no trial for asthma"
    _, second = _call_all(mcp_tools, [("moonlight_get_trial", {"nct_id": nct.group(0)})])
    answers = {**first, **second}
    assert sorted(listed) == sorted(answers), (listed, sorted(answers))  # every listed tool was called
    for name, result in answers.items():
        assert not result.is_error, (name, result.content)
        body = json.loads(result.content[0].text)
        assert "error" not in body, (name, body.get("error"))
    if trial is not None:
        trial.close()
