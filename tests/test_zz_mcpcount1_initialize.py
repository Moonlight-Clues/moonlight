"""Ticket MCPCOUNT1. Each MCP initialize call is counted in the existing session line.

The line carries the client's app name (clientInfo.name) only when MCP_CLIENT_NAMES_ENABLED is on;
otherwise "unknown". Nothing else of the call is written: no version, address or arguments.
Made-up calls only. No network. Named test_zz_ so it sorts last (CI splits tests by sorted name).
"""

import json
import logging

import pytest
from fastapi.testclient import TestClient

from moonlight import mcp_counts, mcp_server

LOGGER = "moonlight.mcp_counts"
SECRET = "made-up-secret-9d41"
HEADERS = {"accept": "application/json, text/event-stream", "content-type": "application/json",
           "mcp-protocol-version": "2025-06-18", "x-client-region": "FR"}


@pytest.fixture(autouse=True)
def _fixed(monkeypatch):
    monkeypatch.setattr(mcp_counts, "_today", lambda: "2026-12-09")
    monkeypatch.delenv("MCP_CLIENT_NAMES_ENABLED", raising=False)


def _initialize(name=SECRET, call_id=1):
    info = {"version": SECRET, "websiteUrl": "https://" + SECRET + ".example"}
    if name is not None:
        info["name"] = name
    return {"jsonrpc": "2.0", "id": call_id, "method": "initialize",
            "params": {"protocolVersion": "2025-06-18", "capabilities": {"x": SECRET}, "clientInfo": info}}


def _post(payload, caplog):
    caplog.set_level(logging.INFO, logger=LOGGER)
    with TestClient(mcp_server.http_app(), base_url="http://127.0.0.1:8001") as client:
        response = client.post("/mcp", json=payload, headers=HEADERS)
    lines = [json.loads(r.getMessage()) for r in caplog.records if r.name == LOGGER and r.levelno == logging.INFO]
    return response, lines


def _everything(caplog):
    return "\n".join(r.getMessage() + repr(r.args) + repr(r.__dict__) for r in caplog.records)


def test_initialize_with_the_switch_off_is_one_unknown_line(caplog):
    response, lines = _post(_initialize("claude-ai"), caplog)
    assert response.status_code == 200
    assert lines == [{"kind": "mcp_session", "country": "FR", "day": "2026-12-09", "client": "unknown"}]
    assert "claude-ai" not in _everything(caplog)


def test_initialize_with_the_switch_on_records_only_the_app_name(monkeypatch, caplog):
    monkeypatch.setenv("MCP_CLIENT_NAMES_ENABLED", "1")
    response, lines = _post(_initialize("claude-ai"), caplog)
    assert response.status_code == 200
    assert lines == [{"kind": "mcp_session", "country": "FR", "day": "2026-12-09", "client": "claude-ai"}]
    assert SECRET not in _everything(caplog)


@pytest.mark.parametrize("name", [None, 7, "", SECRET + " <script>" * 5, "x" * 80, "a\nb"])
def test_a_missing_or_odd_name_is_unknown_even_when_on(monkeypatch, caplog, name):
    monkeypatch.setenv("MCP_CLIENT_NAMES_ENABLED", "1")
    _, lines = _post(_initialize(name), caplog)
    assert [line["client"] for line in lines] == ["unknown"]


def test_nothing_else_of_the_call_is_ever_logged(monkeypatch, caplog):
    monkeypatch.setenv("MCP_CLIENT_NAMES_ENABLED", "1")
    _, lines = _post(_initialize("claude-ai"), caplog)
    assert set(lines[0]) == {"kind", "country", "day", "client"}
    assert SECRET not in _everything(caplog)


def test_each_initialize_in_a_batch_is_its_own_line(caplog):
    _, lines = _post([_initialize("one", 1), _initialize("two", 2)], caplog)
    assert len(lines) == 2


def test_other_calls_write_no_session_line_and_tool_answers_are_unchanged(caplog):
    call = {"jsonrpc": "2.0", "id": 5, "method": "tools/list"}
    response, lines = _post(call, caplog)
    assert response.status_code == 200
    assert [line for line in lines if line["kind"] == "mcp_session"] == []
    assert {t["name"] for t in response.json()["result"]["tools"]} == {
        "moonlight_search", "moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein",
        "moonlight_list_corrections", "moonlight_get_status"}


def test_the_initialize_answer_still_arrives_after_the_body_was_read(caplog):
    response, _ = _post(_initialize("claude-ai"), caplog)
    assert response.json()["result"]["serverInfo"]["name"]


def test_the_setting_is_off_by_default():
    assert mcp_counts.client_names_enabled() is False


def _raw(path, body, caplog, headers=None):
    """Call the wrapped app directly; returns (what the inner app received, session lines)."""
    import anyio
    caplog.set_level(logging.INFO, logger=LOGGER)
    seen = {}

    async def inner(scope, receive, send):
        got = b""
        while True:
            message = await receive()
            got += message.get("body", b"")
            if not message.get("more_body", False):
                break
        seen["body"] = got
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    app = mcp_server._with_country(inner)
    chunks = [body[i:i + 20000] for i in range(0, len(body), 20000)] or [b""]
    queue = [{"type": "http.request", "body": c, "more_body": i < len(chunks) - 1} for i, c in enumerate(chunks)]
    raw_headers = [(b"content-length", str(len(body)).encode())] if headers is None else headers
    scope = {"type": "http", "method": "POST", "path": path, "headers": raw_headers}

    async def receive():
        return queue.pop(0)

    async def send(message):
        pass

    anyio.run(app, scope, receive, send)
    lines = [json.loads(r.getMessage()) for r in caplog.records if r.name == LOGGER and r.levelno == logging.INFO]
    return seen["body"], lines


def test_a_junk_path_passes_through_uncounted_and_unread(caplog):
    body = json.dumps(_initialize("claude-ai")).encode()
    got, lines = _raw("/not-mcp", body, caplog)
    assert got == body
    assert lines == []


def test_the_slash_path_is_still_the_mcp_path(caplog):
    body = json.dumps(_initialize("claude-ai")).encode()
    got, lines = _raw("/mcp/", body, caplog)
    assert got == body and len(lines) == 1


def test_an_oversized_body_reaches_the_app_unchanged_and_is_not_counted(caplog):
    call = _initialize("claude-ai")
    call["params"]["padding"] = "x" * 70000
    body = json.dumps(call).encode()
    assert len(body) > mcp_server.COUNT_BODY_LIMIT
    got, lines = _raw("/mcp", body, caplog)
    assert got == body
    assert lines == []


def test_an_oversized_body_with_no_content_length_stops_buffering_and_is_not_counted(caplog):
    call = _initialize("claude-ai")
    call["params"]["padding"] = "x" * 70000
    body = json.dumps(call).encode()
    got, lines = _raw("/mcp", body, caplog, headers=[])
    assert got == body
    assert lines == []


def test_a_body_exactly_at_the_limit_is_still_counted(caplog):
    call = _initialize("claude-ai")
    call["params"]["padding"] = ""
    pad = mcp_server.COUNT_BODY_LIMIT - len(json.dumps(call).encode())
    call["params"]["padding"] = "x" * pad
    body = json.dumps(call).encode()
    assert len(body) == mcp_server.COUNT_BODY_LIMIT
    got, lines = _raw("/mcp", body, caplog)
    assert got == body and len(lines) == 1
