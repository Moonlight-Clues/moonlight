"""Ticket METER1 (MAIN 18). Counting calls to the site's data addresses.
Shreshth's yes under the V2.0 freeze, 26 Dec 2026, given in MAIN 18; the privacy sentence is signed the same day.

EXAMPLE (each is a test below):
- Switch off: no line, and the answer is main's.
- Switch on: exactly one line a call, and the answer is byte for byte the same.
- The line of a call to /api/clues for a named disease holds no trace of the disease.
- A made-up user-agent holding a sentence never reaches the line.
- Each caller label is reached by one example.
- The privacy sentence is drawn only while the switch is on.
- scripts/api_counts.py adds the lines up by day, route and caller, beside the MCP totals, with the
  change from the day before.

Saved files and fakes only; no network.
"""

import json
import pathlib
import re
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from moonlight import api, api_counts, mcp_counts, one_search, privacy_page

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "api_counts.py"
SETTING = "API_COUNTS_ENABLED"
DISEASE_ID = "MONDO_0015924"
DISEASE = "pulmonary arterial hypertension"
SENTENCE_AGENT = "my mother has fragile x and lives at 12 Rose Lane"
IP = "203.0.113.77"
FIELDS = {"kind", "route", "status", "duration_ms", "country", "day", "caller"}
CHROME = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
PRIVACY = ("Calls to the site's data addresses are counted with one line each: which address pattern, a two-letter "
           "country code, whether it worked, how long it took, the kind of caller, and the day. No search words, "
           "addresses or accounts are recorded.")


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv(SETTING, "1")


@pytest.fixture
def off(monkeypatch):
    monkeypatch.delenv(SETTING, raising=False)


def _client(**more):
    return TestClient(api.app, follow_redirects=False, **more)


def _lines(out):
    return [line for line in out.splitlines() if '"api_call"' in line]


def _one(capsys):
    lines = _lines(capsys.readouterr().out)
    assert len(lines) == 1, lines
    row = json.loads(lines[0])
    assert set(row) == FIELDS
    return lines[0], row


def _fake_clues(monkeypatch):
    route = next(r for r in api.app.routes if getattr(r, "path", "") == "/api/clues")
    monkeypatch.setattr(route.dependant, "call",
                        lambda disease_id: {"disease": {"id": disease_id, "name": DISEASE}, "clues": [1]})


# ------------------------------------------------------------------ the switch

ASKED = [("GET", "/api/version"), ("GET", "/api/search?q="), ("HEAD", "/api/version"), ("GET", "/api/forwarded"),
         ("GET", "/disease/asthma.json"), ("GET", "/search.json?q=asthma"), ("GET", "/api/protein-science/erbb2"),
         ("POST", "/api/report"), ("GET", "/api/explain"), ("GET", "/api/nothing-here"), ("GET", "/robots.txt")]


def _answers():
    client = _client()
    got = [client.request(method, path) for method, path in ASKED]
    return [(a.status_code, a.headers.multi_items(), a.content) for a in got]


def test_off_writes_nothing_and_on_changes_no_answer(monkeypatch, capsys):
    monkeypatch.delenv(SETTING, raising=False)
    before = _answers()
    assert _lines(capsys.readouterr().out) == []
    monkeypatch.setenv(SETTING, "1")
    assert _answers() == before
    assert len(_lines(capsys.readouterr().out)) == 9  # all but the last two, which are no data address


@pytest.mark.parametrize("value", ["", "0", "off", "no", "maybe"])
def test_only_a_plain_yes_turns_it_on(monkeypatch, capsys, value):
    monkeypatch.setenv(SETTING, value)
    _client().get("/api/version")
    assert _lines(capsys.readouterr().out) == []


def test_the_switch_is_in_no_deploy_file():
    for name in ("service.yaml", "mcp-service.yaml"):
        assert SETTING not in (ROOT / "deploy" / name).read_text(encoding="utf-8")


# -------------------------------------------------------------------- the line

def test_one_line_a_call_with_the_pattern_only(on, monkeypatch, capsys):
    monkeypatch.setattr(api_counts, "_today", lambda: "2026-12-26")
    ticks = iter([10.0, 10.25])
    monkeypatch.setattr(api_counts, "_now", lambda: next(ticks))
    _client().get("/disease/asthma.json?section=approved", headers={"x-client-region": "in"})
    line, row = _one(capsys)
    assert row == {"kind": "api_call", "route": "/disease/{slug}.json", "status": "empty", "duration_ms": 250,
                   "country": "IN", "day": "2026-12-26", "caller": "other"}
    assert "asthma" not in line and "approved" not in line


def test_a_clues_call_leaves_no_trace_of_the_disease(on, monkeypatch, capsys):
    _fake_clues(monkeypatch)
    answer = _client().get("/api/clues", params={"disease_id": DISEASE_ID, "note": DISEASE},
                           headers={"x-forwarded-for": IP, "referer": f"https://example.org/{DISEASE_ID}"})
    assert answer.status_code == 200 and DISEASE in answer.text
    out = capsys.readouterr()
    lines = _lines(out.out)
    assert len(lines) == 1 and json.loads(lines[0])["route"] == "/api/clues"
    for secret in (DISEASE_ID, "0015924", DISEASE, "hypertension", "note", IP, "example.org"):
        assert secret not in out.out + out.err, secret


def test_a_sentence_in_the_user_agent_never_reaches_the_line(on, capsys, caplog):
    for agent in (SENTENCE_AGENT, SENTENCE_AGENT + " Claude-User", SENTENCE_AGENT + " Googlebot"):
        _client().get("/api/version", headers={"user-agent": agent, "x-client-region": SENTENCE_AGENT})
        line, row = _one(capsys)
        for word in ("mother", "fragile", "Rose", "12", "Googlebot", "Claude-User"):
            assert word not in re.sub(r'"day":"[^"]*"|"duration_ms":\d+', "", line), word
        assert row["country"] == ""
    assert "mother" not in caplog.text


def test_country_is_read_as_mcp_counts_reads_it(on, capsys):
    headers = {"cf-ipcountry": "FR", "x-client-region": "United States"}
    _client().get("/api/version", headers=headers)
    assert _one(capsys)[1]["country"] == "FR" == mcp_counts.country_of(headers, bare_map=True)


def test_every_data_address_and_nothing_else():
    paths = {getattr(r, "path", "") for r in api.app.routes}
    wanted = {p for p in paths if p.startswith("/api/")} | {
        "/disease/{slug}.json", "/medicine/{slug}.json", "/protein/{slug}.json", "/search.json"}
    assert {pattern for pattern, _ in api_counts.data_routes(api.app.routes)} == wanted


def test_status_ok_empty_error(on, monkeypatch, capsys):
    client = _client()
    client.get("/api/version")
    assert _one(capsys)[1]["status"] == "ok"
    client.get("/api/search?q=")  # {"matches": []}: it worked and found nothing
    assert _one(capsys)[1]["status"] == "empty"
    client.get("/disease/no-such-page.json")  # 404
    assert _one(capsys)[1]["status"] == "empty"
    client.get("/api/search?q=" + "x" * 500)  # 400
    assert _one(capsys)[1]["status"] == "error"


def test_an_empty_search_json_is_empty_gzipped_or_not(on, monkeypatch, capsys):
    monkeypatch.setenv("SEARCH_JSON_ENABLED", "1")
    monkeypatch.setenv("ONE_SEARCH_ENABLED", "1")
    monkeypatch.setattr(api, "_one_search", object())
    found = {"query": "q" * 1200, "goes_to": None, "exact": [], "groups": []}
    monkeypatch.setattr(one_search, "json_answer", lambda *a, **k: dict(found))
    for encoding in ("gzip", "identity"):
        answer = _client().get("/search.json?q=zz", headers={"accept-encoding": encoding})
        assert answer.status_code == 200 and answer.headers.get("content-encoding", "identity") == encoding
        assert _one(capsys)[1]["status"] == "empty"
    found["groups"] = [{"type": "disease"}]
    _client().get("/search.json?q=zz")
    assert _one(capsys)[1]["status"] == "ok"


def test_a_crash_is_one_error_line_without_its_words(on, monkeypatch, capsys):
    def broken(request):
        raise RuntimeError(SENTENCE_AGENT)
    monkeypatch.setattr(api, "_forwarded_entries", broken)
    assert _client(raise_server_exceptions=False).get("/api/forwarded").status_code == 500
    line, row = _one(capsys)
    assert row["status"] == "error" and "mother" not in line


def test_a_failed_count_never_breaks_the_answer(on, monkeypatch, capsys):
    def broken(*a, **k):
        raise RuntimeError(SENTENCE_AGENT)
    monkeypatch.setattr(api_counts, "caller_of", broken)
    assert _client().get("/api/version").status_code == 200
    out = capsys.readouterr()
    assert _lines(out.out) == [] and "mother" not in out.out + out.err


# ----------------------------------------------------------------- the caller

@pytest.mark.parametrize("headers, label", [
    ({"user-agent": CHROME, "sec-fetch-site": "same-origin"}, "site"),
    ({"user-agent": CHROME, "referer": "http://testserver/disease/asthma"}, "site"),
    ({"user-agent": "Mozilla/5.0 (compatible; Claude-User/1.0; +Claude-User@anthropic.com)"}, "claude"),
    ({"user-agent": "Mozilla/5.0 (compatible; ChatGPT-User/1.0; +https://openai.com/bot)"}, "other-agent"),
    ({"user-agent": "Mozilla/5.0 (compatible; Claude-SearchBot/1.0; +Claude-SearchBot@anthropic.com)"}, "ai-indexer"),
    ({"user-agent": "meta-webindexer/1.1 (+https://developers.facebook.com/docs/sharing/webmasters/web-crawlers)"}, "ai-indexer"),
    ({"user-agent": CHROME + " (Applebot/0.1; +http://www.apple.com/go/applebot)"}, "ai-indexer"),
    ({"user-agent": "Mozilla/5.0 (compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)"}, "ai-indexer"),
    ({"user-agent": "Mozilla/5.0 (compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)"}, "ai-indexer"),
    ({"user-agent": "Mozilla/5.0 (compatible; ExaSearchBot/1.0; +https://crawler.exa.ai/)"}, "ai-indexer"),
    ({"user-agent": "Mozilla/5.0 (compatible; SERankingBacklinksBot/1.0; +https://seranking.com/backlinks-crawler)"},
     "seo-crawler"),
    ({"user-agent": "Mozilla/5.0 (compatible; SemrushBot/7~bl; +http://www.semrush.com/bot.html)"}, "seo-crawler"),
    ({"user-agent": "curl/8.5.0"}, "script"),
    ({"user-agent": CHROME.replace("Chrome/", "HeadlessChrome/"), "sec-fetch-site": "same-origin"}, "script"),
    ({"user-agent": "Mozilla/5.0 (compatible; Googlebot/2.1)", "sec-fetch-site": "same-origin"}, "other"),  # a search engine: not the site
    ({"user-agent": "python-requests/2.32"}, "script"),
    ({"user-agent": CHROME}, "other"),
    ({"user-agent": CHROME, "sec-fetch-site": "cross-site", "referer": "http://testserver/"}, "other"),
    ({"user-agent": CHROME, "referer": "https://testserver.example.org/"}, "other"),
])
def test_each_caller_label(on, capsys, headers, label):
    _client().get("/api/version", headers=headers)
    assert _one(capsys)[1]["caller"] == label


def test_a_blocked_crawler_is_counted_once_by_its_label(on, capsys):
    assert _client().get("/api/version", headers={"user-agent": "ClaudeBot/1.0"}).status_code == 403
    row = _one(capsys)[1]
    assert (row["caller"], row["status"]) == ("ai-indexer", "error")


def test_every_blocked_bot_is_an_indexer_or_an_seo_crawler():
    for name in api.BLOCKED_AI_BOTS:
        assert api_counts.caller_of({"user-agent": name + "/1.0"}) in ("ai-indexer", "seo-crawler"), name


def test_the_labels_are_the_tickets():
    assert api_counts.CALLERS == ("site", "claude", "other-agent", "ai-indexer", "seo-crawler", "script", "other")


# ---------------------------------------------------------------- the summary

def _call(day, route, caller, status="ok"):
    return json.dumps({"kind": "api_call", "route": route, "status": status, "duration_ms": 5, "country": "IN",
                       "day": day, "caller": caller})


def _mcp(day, tool="moonlight_search"):
    return json.dumps({"kind": "mcp_call", "tool": tool, "country": "IN", "status": "ok", "duration_ms": 5,
                       "day": day})


def _run(text, *args):
    done = subprocess.run([sys.executable, str(SCRIPT), *args], input=text, capture_output=True, text=True, cwd="/")
    assert done.returncode == 0, done.stderr
    return done.stdout


def _rows(out):
    return [tuple(re.split(r"\s{2,}", line.strip())) for line in out.splitlines() if line[:2] == "20"]


def test_the_summary_by_day_route_and_caller_with_the_change(tmp_path):
    lines = ([_call("2026-12-24", "/api/clues", "site")] * 3 + [_call("2026-12-24", "/api/search", "seo-crawler")]
             + [_call("2026-12-25", "/api/clues", "site", "empty")] * 5
             + [_call("2026-12-25", "/api/clues", "claude")]
             + [_mcp("2026-12-24")] * 2 + [_mcp("2026-12-25")] * 1
             + ["GET /api/clues?disease_id=" + DISEASE_ID,
                _call("2026-12-25", "/api/clues?disease_id=" + DISEASE_ID, "site"),
                _call("2026-12-25", "/api/clues", SENTENCE_AGENT)])
    out = _run("\n".join(lines))
    assert _rows(out) == [
        ("2026-12-24", "/api/clues", "site", "3", "n/a"),
        ("2026-12-24", "/api/search", "seo-crawler", "1", "n/a"),
        ("2026-12-24", "all data addresses", "all", "4", "n/a"),
        ("2026-12-24", "MCP moonlight_search", "-", "2", "n/a"),
        ("2026-12-24", "all MCP tools", "-", "2", "n/a"),
        ("2026-12-25", "/api/clues", "claude", "1", "+1"),
        ("2026-12-25", "/api/clues", "site", "5", "+2"),
        ("2026-12-25", "/api/search", "seo-crawler", "0", "-1"),
        ("2026-12-25", "all data addresses", "all", "6", "+2"),
        ("2026-12-25", "MCP moonlight_search", "-", "1", "-1"),
        ("2026-12-25", "all MCP tools", "-", "1", "-1"),
    ]
    assert DISEASE_ID not in out and "mother" not in out
    one, two = tmp_path / "api.log", tmp_path / "mcp.log"  # the two services' logs, as two files
    one.write_text("\n".join(l for l in lines if "mcp_call" not in l))
    two.write_text("\n".join(l for l in lines if "mcp_call" in l))
    assert _run("", str(one), str(two)) == out


def test_a_missing_day_before_is_not_read_as_zero():
    out = _run("\n".join([_call("2026-12-22", "/api/clues", "site"), _call("2026-12-25", "/api/clues", "site")]))
    assert all(row[-1] == "n/a" for row in _rows(out))


def test_the_summary_reads_a_cloud_logging_json_export():
    entries = [{"jsonPayload": json.loads(_call("2026-12-25", "/api/clues", "site"))}, {"textPayload": _mcp("2026-12-25")}]
    want = _run(_call("2026-12-25", "/api/clues", "site") + "\n" + _mcp("2026-12-25"))
    assert _run(json.dumps(entries, indent=2)) == want
    assert _run("\n".join(json.dumps(e) for e in entries)) == want


def test_the_mcp_counter_does_not_count_api_lines():
    assert mcp_counts.sums([_call("2026-12-25", "/api/clues", "site")]) == []


# ------------------------------------------------------------ the privacy page

def test_the_privacy_sentence_shows_only_with_the_switch_on(monkeypatch):
    monkeypatch.delenv(SETTING, raising=False)
    without = _client().get("/privacy").text
    assert "data addresses" not in without
    monkeypatch.setenv(SETTING, "1")
    with_it = _client().get("/privacy").text
    drawn = f"<p>{privacy_page.esc(PRIVACY)}</p>\n"
    assert with_it.count(drawn) == 1 and with_it.replace(drawn, "") == without
    section = with_it[with_it.index(f"<h2>{privacy_page.SITE_HEADING}</h2>"):]
    assert drawn in section[:section.index("</section>")]


def test_the_sentence_is_the_tickets_and_is_in_words_json():
    assert privacy_page.API_LINE == PRIVACY
    rows = json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))
    row = next(r for r in rows if r["key"] == "privacy_page.API_LINE")
    assert row["text"] == PRIVACY and row["file"] == "moonlight/privacy_page.py"
