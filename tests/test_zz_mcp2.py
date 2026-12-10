"""Ticket MCP2. The MCP service on the 2026-07-28 wire. The website is not in this ticket.

This file is named so it sorts last. CI splits tests/test_*.py into four parts by
sorted name, and one new file in the middle moves the later files into another
part. The protein print picture then fails. Sorting last leaves every other file
in the part it has on main.

GET and DELETE on /mcp and /mcp/ answer 405 with Allow: POST. /mcp/ answers exactly as /mcp,
with no redirect. subscriptions/listen sends the acknowledgement, then the result, then the
stream closes. The SDK 2.3.0 client, in new, auto and legacy modes, sends one HTTP request
per call, counted at the server. A 405 still counts on the front door's 60-a-minute limit.
The empty-input sentence is "Nothing was given; {tool} needs {what}." and is UNSIGNED.

No network: HTTP stays inside the process.
"""

import contextlib
import json
import pathlib

import anyio
import httpx2
import pytest
from fastapi.testclient import TestClient
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from moonlight import api, data_json, mcp_server, mcp_service, protein_shape

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUNBOOK = ROOT / "docs" / "MCP_SERVICE.md"
LEGACY_HEADERS = {"accept": "application/json, text/event-stream", "content-type": "application/json",
                  "mcp-protocol-version": "2025-06-18"}
MODERN = "2026-07-28"
SUBSCRIPTION_ID = "io.modelcontextprotocol/subscriptionId"
EMPTY = "Nothing was given; {tool} needs {what}."
# The {what} each tool already says it needs. The new sentence fills both placeholders.
EMPTY_WHAT = {
    "moonlight_search": "the words to look for",
    "moonlight_get_disease": "a disease name or id",
    "moonlight_get_medicine": "a medicine name or ChEMBL id",
    "moonlight_get_protein": "a gene symbol or Open Targets id",
}
# "new" is the 2026-07-28 pin (no probe). "auto" and "legacy" are the SDK's own mode names.
MODES = (("new", MODERN), ("auto", "auto"), ("legacy", "legacy"))
_HOOK_GONE = (
    "subscriptions/listen is not Moonlight's _listen_once. mcp 2.3.0's MCPServer has no public "
    "hook for that handler, so it is registered through MCPServer._lowlevel_server.add_request_handler. "
    "The SDK changed or removed that hook, or the registration was lost. "
    "Update moonlight/mcp_server.py."
)


def _quiet_open(monkeypatch):
    """The HTTP tests do not open the site's files."""

    @contextlib.asynccontextmanager
    async def already_opened():
        mcp_server.refresh()
        yield

    monkeypatch.setattr(mcp_server, "opened", already_opened)


@contextlib.asynccontextmanager
async def _running(app):
    """Start the ASGI lifespan, then stop it. One session manager, in this process."""
    started = anyio.Event()
    stop = anyio.Event()
    failed = []
    phase = {"n": 0}

    async def receive():
        phase["n"] += 1
        if phase["n"] == 1:
            return {"type": "lifespan.startup"}
        await stop.wait()
        return {"type": "lifespan.shutdown"}

    async def send(message):
        kind = message["type"]
        if kind == "lifespan.startup.complete":
            started.set()
        elif kind == "lifespan.startup.failed":
            failed.append(message.get("message") or "lifespan startup failed")
            started.set()

    async with anyio.create_task_group() as tg:
        tg.start_soon(app, {"type": "lifespan", "asgi": {"version": "3.0"}, "state": {}}, receive, send)
        await started.wait()
        if failed:
            stop.set()
            raise RuntimeError(failed[0])
        try:
            yield
        finally:
            stop.set()


def _counting(app, seen):
    """Record each HTTP call as (method, path, JSON-RPC method). The body is still passed on."""

    async def wrapped(scope, receive, send):
        if scope["type"] != "http":
            await app(scope, receive, send)
            return
        chunks = []

        async def cap_receive():
            message = await receive()
            if message["type"] == "http.request":
                chunks.append(message.get("body") or b"")
            return message

        await app(scope, cap_receive, send)
        rpc = None
        raw = b"".join(chunks)
        if raw:
            try:
                rpc = json.loads(raw).get("method")
            except json.JSONDecodeError:
                rpc = None
        seen.append((scope.get("method"), scope.get("path"), rpc))

    return wrapped


async def _handshake_settled(seen, mode):
    """Legacy's notifications/initialized is written on the next loop turn, after enter returns.

    It is the handshake, not a call. Wait until that one POST has landed, then count calls.
    """
    if mode != "legacy":
        return
    with anyio.fail_after(2):
        while not any(row[2] == "notifications/initialized" for row in seen):
            await anyio.sleep(0.01)


def _packed(response):
    headers = {key.lower(): value for key, value in response.headers.items()}
    return response.status_code, response.content, headers.get("allow"), headers.get("location")


def _sse_messages(body: bytes):
    messages = []
    for part in body.split(b"\r\n\r\n"):
        data = [line[6:] for line in part.split(b"\r\n") if line.startswith(b"data: ")]
        if data:
            messages.append(json.loads(b"\n".join(data)))
    return messages


# ---------------------------------------------------------------- 405, and /mcp/ is /mcp

def test_get_and_delete_answer_405_with_allow_post(monkeypatch):
    _quiet_open(monkeypatch)
    with TestClient(mcp_server.http_app(), base_url="http://127.0.0.1:8001", follow_redirects=False) as client:
        for path in ("/mcp", "/mcp/"):
            for method in ("GET", "DELETE"):
                answer = client.request(method, path, headers={"accept": "application/json, text/event-stream"})
                assert answer.status_code == 405, (method, path, answer.status_code)
                assert answer.headers["allow"] == "POST", (method, path, answer.headers.get("allow"))
                assert answer.content == b"", (method, path, answer.content)


def test_the_slash_answers_exactly_as_the_path(monkeypatch):
    _quiet_open(monkeypatch)
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
    with TestClient(mcp_server.http_app(), base_url="http://127.0.0.1:8001", follow_redirects=False) as client:
        plain = client.post("/mcp", json=body, headers=LEGACY_HEADERS)
        slash = client.post("/mcp/", json=body, headers=LEGACY_HEADERS)
        assert plain.status_code == 200, plain.text
        assert _packed(slash) == _packed(plain)
        assert "location" not in {key.lower() for key in slash.headers}
        for method in ("GET", "DELETE"):
            one = client.request(method, "/mcp")
            two = client.request(method, "/mcp/")
            assert _packed(two) == _packed(one)
            assert one.status_code == 405 and one.headers["allow"] == "POST"


# ---------------------------------------------------------------- subscriptions/listen

def test_listen_is_registered_through_the_only_hook_mcp_2_3_0_gives():
    server = mcp_server.server
    public = mcp_server._public_listen_hook(server)
    if public:
        raise AssertionError(
            "MCPServer now has a public hook for subscriptions/listen (" + public + "). "
            "Use it in moonlight/mcp_server.py instead of _lowlevel_server.")
    low = getattr(server, "_lowlevel_server", None)
    get = getattr(low, "get_request_handler", None) if low is not None else None
    entry = get("subscriptions/listen") if callable(get) else None
    handler = getattr(entry, "handler", None)
    ours = getattr(mcp_server, "_listen_once", None)
    if ours is None or handler is not ours:
        raise AssertionError(_HOOK_GONE + f" Handler now: {handler!r}.")
    params_type = getattr(entry, "params_type", None)
    assert params_type.__name__ == "SubscriptionsListenRequestParams", params_type


def test_listen_sends_the_ack_then_the_result_then_closes(monkeypatch):
    _quiet_open(monkeypatch)
    body = {
        "jsonrpc": "2.0",
        "id": 7,
        "method": "subscriptions/listen",
        "params": {
            "notifications": {"toolsListChanged": True},
            "_meta": {
                "io.modelcontextprotocol/protocolVersion": MODERN,
                "io.modelcontextprotocol/clientCapabilities": {},
            },
        },
    }
    headers = {"accept": "application/json, text/event-stream", "content-type": "application/json",
               "mcp-protocol-version": MODERN, "mcp-method": "subscriptions/listen"}

    async def go():
        app = mcp_server.http_app()
        transport = httpx2.ASGITransport(app=app)
        async with _running(app):
            async with httpx2.AsyncClient(transport=transport, base_url="http://127.0.0.1:8001",
                                          timeout=5) as http:
                answer = await http.post("/mcp", json=body, headers=headers)
                return answer.status_code, answer.headers.get("content-type", ""), answer.content

    status, content_type, payload = anyio.run(go)
    assert status == 200, payload
    assert content_type.startswith("text/event-stream"), content_type
    messages = _sse_messages(payload)
    assert len(messages) == 2, messages  # the response came back: the stream closed after the result
    ack, result = messages
    assert ack["method"] == "notifications/subscriptions/acknowledged"
    assert ack["params"]["notifications"] == {}
    assert ack["params"]["_meta"][SUBSCRIPTION_ID] == 7
    assert result["id"] == 7 and "result" in result and "error" not in result
    assert result["result"]["_meta"][SUBSCRIPTION_ID] == 7


@pytest.mark.timeout(40)
def test_the_sdk_client_sends_one_request_per_call(monkeypatch):
    """new, auto and legacy: each list and each tool call is one POST, counted on the server."""
    _quiet_open(monkeypatch)

    async def one_mode(mode):
        seen = []
        app = _counting(mcp_server.http_app(), seen)
        transport = httpx2.ASGITransport(app=app)
        async with _running(app):
            async with httpx2.AsyncClient(transport=transport, base_url="http://127.0.0.1:8001",
                                          timeout=20) as http:
                link = streamable_http_client("http://127.0.0.1:8001/mcp", http_client=http)
                async with Client(link, mode=mode, cache=None, read_timeout_seconds=15) as client:
                    await _handshake_settled(seen, mode)
                    before = len(seen)
                    tools = await client.list_tools()
                    listed = seen[before:]
                    before = len(seen)
                    result = await client.call_tool("moonlight_list_corrections", {})
                    called = seen[before:]
                    listened = None
                    if mode == MODERN:
                        before = len(seen)
                        async with client.listen(tools_list_changed=True) as sub:
                            events = [event async for event in sub]
                        listened = (events, sub.honored, seen[before:])
                    return {tool.name for tool in tools.tools}, result.is_error, listed, called, listened

    async def go():
        return {name: await one_mode(mode) for name, mode in MODES}

    done = anyio.run(go)
    for name, _mode in MODES:
        names, is_error, listed, called, listened = done[name]
        assert names == set(mcp_server.TOOL_NAMES) | {"moonlight_get_status"}, name
        assert is_error is False, name
        assert listed == [("POST", "/mcp", "tools/list")], (name, "list_tools", listed)
        assert called == [("POST", "/mcp", "tools/call")], (name, "call_tool", called)
        if name == "new":
            events, honored, requests = listened
            assert events == [] and requests == [("POST", "/mcp", "subscriptions/listen")], (events, requests)
            assert honored.tools_list_changed is None  # the ack honored nothing; the stream then ended


# ---------------------------------------------------------------- the front door still counts a 405

def test_a_405_counts_toward_the_front_door_limit(monkeypatch):
    _quiet_open(monkeypatch)
    monkeypatch.setattr(mcp_service, "_now", lambda: 1000.0)
    mcp_service.forget_clients()
    door = mcp_service.McpService(mcp_server.http_app())
    with TestClient(door, base_url="https://mcp.moonlightclues.com", follow_redirects=False) as client:
        answers = [client.get("/mcp") for _ in range(mcp_service.MAX_CALLS)]
        assert [answer.status_code for answer in answers] == [405] * mcp_service.MAX_CALLS
        assert [answer.headers["allow"] for answer in answers] == ["POST"] * mcp_service.MAX_CALLS
        over = client.get("/mcp")
        assert over.status_code == 429
        assert over.json() == {"error": mcp_service.TOO_MANY}
        assert over.headers["retry-after"] == "60"


# ---------------------------------------------------------------- the empty-input sentence (UNSIGNED)

def test_the_empty_input_sentence_is_unsigned_and_served(monkeypatch):
    words = mcp_server.WORDS
    assert words["signed"] is False
    assert "UNSIGNED" in words["_about"] and "MCP2" in words["_about"]
    assert EMPTY in words["_about"]
    assert words["errors"]["empty"]["message"] == EMPTY
    for setting in (data_json.SETTING, api.MEDICINE_PAGES_SETTING, api.ONE_SEARCH_SETTING, protein_shape.SETTING):
        monkeypatch.setenv(setting, "1")
    monkeypatch.setattr(api, "_one_search", object())  # empty search returns before it is used
    served = {
        "moonlight_search": mcp_server.search_answer(""),
        "moonlight_get_disease": mcp_server.disease_answer(""),
        "moonlight_get_medicine": mcp_server.medicine_answer(""),
        "moonlight_get_protein": mcp_server.protein_answer(""),
    }
    for tool, what in EMPTY_WHAT.items():
        assert served[tool]["error"] == "empty"
        assert served[tool]["message"] == EMPTY.format(tool=tool, what=what)


def test_the_runbook_probe_expects_405_then_429():
    text = RUNBOOK.read_text(encoding="utf-8")
    assert "The probe expects 405, then 429" in text
    assert "answers 405 with `Allow: POST`" in text
    assert "the 61st answers 429" in text
