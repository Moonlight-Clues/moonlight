"""Ticket MCPHOME1. A browser that opens the MCP address is sent to the page that explains how to connect.

EXAMPLE: GET or HEAD on /mcp or /mcp/ whose Accept header names text/html and not text/event-stream
answers 302 to https://moonlightclues.com/add, and counts nothing. Every other call to /mcp (GET with
text/event-stream, every POST) goes through as before, and the rate limit still applies to it.
Made-up calls only. No network. Named test_zz_ so it sorts last (CI splits tests by sorted name).
"""
import json

import pytest
from fastapi.testclient import TestClient

from moonlight import mcp_server, mcp_service

PUBLIC = "mcp.moonlightclues.com"
BROWSER = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
MCP_HEADERS = {"accept": "application/json, text/event-stream", "content-type": "application/json",
               "mcp-protocol-version": "2025-06-18"}
TARGET = "https://moonlightclues.com/add"


@pytest.fixture(autouse=True)
def _fixed(monkeypatch):
    monkeypatch.setattr(mcp_service, "_now", lambda: 1000.0)
    mcp_service.forget_clients()


def _recording():
    reached = []

    async def inner(scope, receive, send):
        if scope["type"] == "http":
            reached.append((scope["method"], scope["path"]))
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})

    return inner, reached


def _stubbed():
    inner, reached = _recording()
    return TestClient(mcp_service.McpService(inner), base_url=f"https://{PUBLIC}"), reached


def test_the_address_is_the_add_page():
    assert mcp_service.AGENTS_PAGE == TARGET


@pytest.mark.parametrize("path", ["/mcp", "/mcp/"])
def test_a_browser_get_is_sent_to_the_add_page(path):
    client, reached = _stubbed()
    answer = client.get(path, headers={"accept": BROWSER}, follow_redirects=False)
    assert answer.status_code == 302
    assert answer.headers["location"] == TARGET
    assert reached == []


@pytest.mark.parametrize("path", ["/mcp", "/mcp/"])
def test_a_browser_head_is_sent_there_too(path):
    client, reached = _stubbed()
    answer = client.head(path, headers={"accept": BROWSER}, follow_redirects=False)
    assert answer.status_code == 302
    assert answer.headers["location"] == TARGET
    assert reached == []


def test_the_redirect_is_not_counted(monkeypatch):
    client, reached = _stubbed()
    for _ in range(mcp_service.MAX_CALLS + 20):
        assert client.get("/mcp", headers={"accept": BROWSER}, follow_redirects=False).status_code == 302
    # the same client still has its full count for real MCP calls
    for _ in range(mcp_service.MAX_CALLS):
        assert client.post("/mcp", json={}, headers=MCP_HEADERS).status_code == 200
    assert client.post("/mcp", json={}, headers=MCP_HEADERS).status_code == 429
    assert len(reached) == mcp_service.MAX_CALLS


def test_an_mcp_clients_get_is_not_redirected():
    client, reached = _stubbed()
    for accept in ("text/event-stream", "text/html, text/event-stream", "application/json, text/event-stream",
                   "TEXT/HTML,Text/Event-Stream;q=0.5"):
        answer = client.get("/mcp", headers={"accept": accept}, follow_redirects=False)
        assert answer.status_code == 200, accept
    assert len(reached) == 4


def test_a_get_without_html_in_accept_is_not_redirected():
    client, reached = _stubbed()
    for headers in ({}, {"accept": "*/*"}, {"accept": "application/json"}):
        assert client.get("/mcp", headers=headers, follow_redirects=False).status_code == 200
    assert len(reached) == 3


def test_a_post_is_never_redirected_even_with_a_browser_accept():
    client, reached = _stubbed()
    assert client.post("/mcp", json={}, headers={"accept": BROWSER}).status_code == 200
    assert client.post("/mcp", json={}, headers=MCP_HEADERS).status_code == 200
    assert len(reached) == 2


def test_other_paths_are_not_redirected():
    client, reached = _stubbed()
    for path in ("/mcp/x", "/mcpx", "/other"):
        assert client.get(path, headers={"accept": BROWSER}, follow_redirects=False).status_code == 200
    assert len(reached) == 3


def test_the_rate_limit_still_applies_to_everything_else():
    client, reached = _stubbed()
    for _ in range(mcp_service.MAX_CALLS):
        assert client.get("/mcp", headers={"accept": "text/event-stream"}).status_code == 200
    assert client.get("/mcp", headers={"accept": "text/event-stream"}).status_code == 429
    assert client.post("/mcp", json={}, headers=MCP_HEADERS).status_code == 429
    assert client.get("/mcp", headers={"accept": BROWSER}, follow_redirects=False).status_code == 302


def test_a_wrong_host_still_gets_421_before_any_redirect():
    inner, reached = _recording()
    client = TestClient(mcp_service.McpService(inner), base_url="https://evil.example")
    assert client.get("/mcp", headers={"accept": BROWSER}, follow_redirects=False).status_code == 421
    assert reached == []


def _rpc(client, method, params, call_id):
    body = {"jsonrpc": "2.0", "id": call_id, "method": method, "params": params}
    answer = client.post("/mcp", json=body, headers=MCP_HEADERS)
    assert answer.status_code == 200
    text = answer.text
    if answer.headers["content-type"].startswith("text/event-stream"):
        text = next(line[5:].strip() for line in text.splitlines() if line.startswith("data:"))
    return json.loads(text)


def _run(app_factory, base_url):
    with TestClient(app_factory(), base_url=base_url) as client:
        init = _rpc(client, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                           "clientInfo": {"name": "t", "version": "0"}}, 1)
        tools = _rpc(client, "tools/list", {}, 2)
        called = _rpc(client, "tools/call", {"name": "moonlight_list_corrections", "arguments": {}}, 3)
        browser = client.get("/mcp", headers={"accept": BROWSER}, follow_redirects=False)
        return init, tools, called, browser


def test_the_tools_and_their_answers_are_unchanged():
    mcp_service.forget_clients()
    direct = _run(mcp_server.http_app, "http://127.0.0.1:8001")[:3]
    mcp_service.forget_clients()
    through = _run(lambda: mcp_service.McpService(mcp_server.http_app()), "http://127.0.0.1:8001")
    assert through[:3] == direct
    names = {tool["name"] for tool in through[1]["result"]["tools"]}
    assert set(mcp_service.TOOLS) <= names
    assert through[3].status_code == 302 and through[3].headers["location"] == TARGET
