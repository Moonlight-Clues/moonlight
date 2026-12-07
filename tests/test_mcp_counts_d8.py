"""Ticket D8. Session openings, empty and failed calls, team flag, client names, weekly report.

Fakes only. No network. The secret below is a question's words: it must
never reach any log line, any field, or the report.
"""

import json
import logging
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from moonlight import mcp_counts

SECRET = "fragile-x-secret-query-9f3c"
SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "mcp_counts.py"
LOGGER = "moonlight.mcp_counts"


class Request:
    def __init__(self, headers):
        self.headers = dict(headers)


@pytest.fixture(autouse=True)
def _fixed(monkeypatch):
    monkeypatch.setattr(mcp_counts, "_today", lambda: "2026-12-02")  # a Wednesday
    monkeypatch.delenv("MCP_CLIENT_NAMES_ENABLED", raising=False)


def _lines(caplog):
    return [json.loads(r.getMessage()) for r in caplog.records if r.name == LOGGER and r.levelno == logging.INFO]


def _text(caplog):
    parts = []
    for r in caplog.records:
        parts += [r.name, r.getMessage(), repr(r.args), repr(r.exc_info), repr(r.__dict__)]
    return "\n".join(parts)


def test_a_session_opening_is_one_line_with_country_and_no_words(caplog):
    caplog.set_level(logging.INFO, logger=LOGGER)
    mcp_counts.session_opened(Request({"x-client-region": "fr", "x-note": SECRET}))
    assert _lines(caplog) == [{"kind": "mcp_session", "country": "FR", "day": "2026-12-02"}]
    assert SECRET not in _text(caplog)


def test_an_empty_answer_is_status_empty_and_a_raise_is_error(caplog):
    caplog.set_level(logging.INFO, logger=LOGGER)

    @mcp_counts.counted
    def moonlight_search(query):
        return {"results": []}

    @mcp_counts.counted
    def moonlight_get_disease(query):
        raise ValueError(SECRET)

    @mcp_counts.counted
    def moonlight_get_protein(query):
        return {"results": [1]}

    moonlight_search(SECRET)
    with pytest.raises(ValueError):
        moonlight_get_disease(SECRET)
    moonlight_get_protein(SECRET)
    assert [(l["tool"], l["status"]) for l in _lines(caplog)] == [
        ("moonlight_search", "empty"),
        ("moonlight_get_disease", "error"),
        ("moonlight_get_protein", "ok"),
    ]
    assert SECRET not in _text(caplog)


def test_only_the_exact_team_header_flags_team_traffic(caplog):
    caplog.set_level(logging.INFO, logger=LOGGER)
    assert mcp_counts.TEAM_HEADER == "x-moonlight-team" and mcp_counts.TEAM_VALUE == "1"

    @mcp_counts.counted
    def moonlight_search(request):
        return "x"

    for headers in ({"x-moonlight-team": "1"}, {"X-Moonlight-Team": " 1 "}, {"x-moonlight-team": "2"},
                    {"x-moonlight-team": "true"}, {"x-moonlight-team": SECRET}, {}):
        moonlight_search(Request(headers))
    assert [l.get("team", False) for l in _lines(caplog)] == [True, True, False, False, False, False]
    assert SECRET not in _text(caplog)


def test_team_flag_also_works_through_from_request_and_on_sessions(caplog):
    caplog.set_level(logging.INFO, logger=LOGGER)

    @mcp_counts.counted
    def moonlight_search(query):
        return "x"

    with mcp_counts.from_request({"x-moonlight-team": "1"}):
        moonlight_search("q")
    moonlight_search("q")
    mcp_counts.session_opened({"x-moonlight-team": "1"})
    assert [l.get("team", False) for l in _lines(caplog)] == [True, False, True]


def test_client_name_is_not_recorded_while_the_switch_is_off(caplog):
    caplog.set_level(logging.INFO, logger=LOGGER)
    ctx = SimpleNamespace(session=SimpleNamespace(client_params=SimpleNamespace(clientInfo=SimpleNamespace(name="claude-ai"))))
    mcp_counts.session_opened(ctx)
    assert "client" not in _lines(caplog)[0]
    assert "claude-ai" not in _text(caplog)


@pytest.mark.parametrize("name,expected", [("claude-ai", "claude-ai"), ("Bad\nname {x}", "unknown"), ("a" * 80, "unknown"), (None, "unknown")])
def test_client_name_is_recorded_only_when_on_and_only_if_a_plain_name(monkeypatch, caplog, name, expected):
    monkeypatch.setenv("MCP_CLIENT_NAMES_ENABLED", "1")
    caplog.set_level(logging.INFO, logger=LOGGER)
    ctx = SimpleNamespace(session=SimpleNamespace(client_params=SimpleNamespace(clientInfo=SimpleNamespace(name=name))))
    mcp_counts.session_opened(ctx)
    assert _lines(caplog)[0]["client"] == expected


def _row(kind="mcp_call", day="2026-12-02", tool="moonlight_search", status="ok", country="US", team=False):
    d = {"kind": kind, "day": day, "country": country}
    if kind == "mcp_call":
        d.update(tool=tool, status=status, duration_ms=5)
    if team:
        d["team"] = True
    return json.dumps(d)


def _log():
    rows = [
        _row("mcp_session", country="US"), _row("mcp_session", country="US"), _row("mcp_session", country="FR"),
        _row("mcp_session", country="GB", team=True),
        _row(tool="moonlight_search"), _row(tool="moonlight_search"), _row(tool="moonlight_search", status="empty"),
        _row(tool="moonlight_search", status="error"),
        _row(tool="moonlight_get_disease"), _row(tool="moonlight_get_medicine"),
        _row(tool="moonlight_search", team=True),
        _row(tool="moonlight_search", day="2026-11-25"),   # last week
        _row("mcp_session", day="2026-12-07"),             # next week (Monday)
        "garbage " + SECRET,
    ]
    return rows


def test_weekly_numbers_leave_out_team_traffic_and_other_weeks():
    n = mcp_counts.weekly_numbers(_log(), "2026-12-04")
    assert (n["first"], n["last"]) == ("2026-11-30", "2026-12-06")
    assert n["sessions"] == {"US": 2, "FR": 1}
    assert n["tools"] == {"moonlight_search": 4, "moonlight_get_disease": 1, "moonlight_get_medicine": 1}
    assert n["follow_through"] == 0.5
    assert (n["ok"], n["failed"], n["empty"], n["calls"]) == (4, 1, 1, 6)
    assert n["clean_share"] == pytest.approx(4 / 6)


def test_weekly_report_says_none_with_no_searches_and_prints_the_dashboard_line():
    text = mcp_counts.weekly_report([_row(tool="moonlight_get_disease")], "2026-12-02")
    assert "3. Follow-through" in text and "   none" in text.split("3. Follow-through")[1].splitlines()[1]
    assert "From Claude’s directory dashboard; not counted here" in text
    empty = mcp_counts.weekly_report([], "2026-12-02")
    assert "   none" in empty and "Never published" in empty


def test_weekly_report_script_prints_report_without_any_question_words(tmp_path):
    log = tmp_path / "mcp.log"
    log.write_text("\n".join(_log()) + "\n", encoding="utf-8")
    out = subprocess.run([sys.executable, "-I", str(SCRIPT), "--weekly", "2026-12-03", str(log)],
                         capture_output=True, text=True, check=True).stdout
    assert "2026-11-30 to 2026-12-06" in out and "US" in out and "50" not in out.split("3. ")[0]
    assert "0.50" in out and "66.7% (4 of 6)" in out
    assert SECRET not in out


def test_no_question_text_reaches_any_log_for_any_new_count(monkeypatch, caplog):
    monkeypatch.setenv("MCP_CLIENT_NAMES_ENABLED", "1")
    caplog.set_level(logging.DEBUG)

    @mcp_counts.counted
    def moonlight_search(query, request):
        if query.endswith("boom"):
            raise RuntimeError(SECRET)
        return {"results": [], "echo": SECRET}

    req = Request({"x-moonlight-team": SECRET, "x-client-region": "US", "user-agent": SECRET})
    moonlight_search(SECRET, req)
    with pytest.raises(RuntimeError):
        moonlight_search(SECRET + "boom", req)
    mcp_counts.session_opened(req)
    assert len(_lines(caplog)) == 3
    assert SECRET not in _text(caplog)
