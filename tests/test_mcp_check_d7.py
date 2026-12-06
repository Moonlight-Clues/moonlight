"""Ticket D7. The MCP uptime probe, with the network replaced.

scripts/mcp_check.py opens one streamable-HTTP session (JSON-RPC initialize,
then tools/list) and never signs in. These tests replace http_post and
github_request. A guard fails the test if a real request is attempted.
"""

import importlib.util
import json
import pathlib
import re
import sys
from urllib.parse import parse_qs, urlsplit

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "mcp_check.py"
WORKFLOW = ROOT / ".github" / "workflows" / "mcp-check.yml"

URL = "https://mcpuser-secret:super-secret-token@mcp.example.test/private/mcp?key=query-secret-value"
TOKEN = "ghp_test_token_value_0123456789"
REPO = "Moonlight-Clues/moonlight"

spec = importlib.util.spec_from_file_location("mcp_check", SCRIPT)
mc = importlib.util.module_from_spec(spec)
sys.modules["mcp_check"] = mc
spec.loader.exec_module(mc)


def json_answer(payload, status=200, headers=None):
    found = {"Content-Type": "application/json"}
    if headers:
        found.update(headers)
    return status, found, json.dumps(payload)


def sse_answer(payload, status=200, headers=None, preamble=None):
    found = {"Content-Type": "text/event-stream"}
    if headers:
        found.update(headers)
    lines = []
    if preamble:
        lines.append("event: message")
        lines.append("data: %s" % json.dumps(preamble))
        lines.append("")
    lines.append(": keep-alive")
    lines.append("event: message")
    lines.append("data: %s" % json.dumps(payload))
    lines.append("")
    return status, found, "\n".join(lines) + "\n"


def init_result(version="2025-06-18"):
    return {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {
            "protocolVersion": version,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "example", "version": "0"},
        },
    }


def tools_result(names, req_id=2, cursor=None):
    result = {"tools": [{"name": name, "inputSchema": {"type": "object"}} for name in names]}
    if cursor is not None:
        result["nextCursor"] = cursor
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


class FakePost:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, url, payload, headers, timeout=30):
        self.calls.append({
            "url": url, "payload": payload, "headers": dict(headers), "timeout": timeout,
        })
        if not self.responses:
            raise AssertionError("unexpected post")
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class FakeGitHub:
    """One page of issues per GET. POST comments or creates."""

    def __init__(self, pages, list_status=200, comment_status=201, create_status=201):
        self.pages = list(pages)
        self.list_status = list_status
        self.comment_status = comment_status
        self.create_status = create_status
        self.calls = []

    def __call__(self, method, url, body, token, timeout=30):
        self.calls.append({
            "method": method, "url": url, "body": body, "token": token,
        })
        if method == "GET":
            if self.list_status != 200:
                return self.list_status, "hidden"
            page = int(parse_qs(urlsplit(url).query)["page"][0])
            chunk = self.pages[page - 1] if page <= len(self.pages) else []
            return 200, json.dumps(chunk)
        if method == "POST" and url.endswith("/comments"):
            return self.comment_status, "{}"
        if method == "POST" and url.endswith("/issues"):
            return self.create_status, json.dumps({"number": 99})
        raise AssertionError("unexpected %s %s" % (method, url))


def happy_responses(session="sess-SECRET-value", version="2025-06-18", names=("search", "disease")):
    return [
        json_answer(init_result(version), headers={"Mcp-Session-Id": session}),
        (202, {"Content-Type": "application/json"}, ""),
        json_answer(tools_result(names)),
    ]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*_a, **_k):
        raise AssertionError("a test tried to use the network")
    monkeypatch.setattr(mc.requests, "post", refuse)
    monkeypatch.setattr(mc.requests, "request", refuse)
    monkeypatch.setattr(mc.requests, "get", refuse)


def _bind(monkeypatch, post, github):
    monkeypatch.setattr(mc, "http_post", post)
    monkeypatch.setattr(mc, "github_request", github)


def _env(**extra):
    base = {
        "MCP_CHECK_URL": URL,
        "GITHUB_TOKEN": TOKEN,
        "GITHUB_REPOSITORY": REPO,
        "GITHUB_SERVER_URL": "https://github.com",
        "GITHUB_RUN_ID": "4242",
    }
    base.update(extra)
    return base


def _secrets_absent(text):
    for secret in (
        "super-secret-token", "query-secret-value", "mcpuser-secret",
        "sess-SECRET-value", TOKEN, URL, "/private/mcp",
    ):
        assert secret not in text


def _header(headers, name):
    for key, value in headers.items():
        if key.lower() == name.lower():
            return value
    return None


# ---- the session ----

def test_a_session_lists_tools_with_no_sign_in(monkeypatch):
    post = FakePost(happy_responses())
    _bind(monkeypatch, post, FakeGitHub([[]]))
    result = mc.probe(URL)
    assert result.ok and result.tool_count == 2
    assert [call["payload"]["method"] for call in post.calls] == [
        "initialize", "notifications/initialized", "tools/list",
    ]
    assert "id" not in post.calls[1]["payload"]
    first = post.calls[0]["headers"]
    assert _header(first, "Authorization") is None
    assert _header(first, "Mcp-Session-Id") is None
    assert _header(first, "MCP-Protocol-Version") is None
    assert _header(first, "Accept") == "application/json, text/event-stream"
    assert "mcpuser-secret" not in post.calls[0]["url"]
    assert "super-secret-token" not in post.calls[0]["url"]
    assert post.calls[0]["url"].endswith("/private/mcp?key=query-secret-value")
    for call in post.calls[1:]:
        assert _header(call["headers"], "Mcp-Session-Id") == "sess-SECRET-value"
        assert _header(call["headers"], "MCP-Protocol-Version") == "2025-06-18"
        assert _header(call["headers"], "Authorization") is None
        assert TOKEN not in json.dumps(call["headers"])


def test_sse_answers_and_a_stateless_server(monkeypatch):
    post = FakePost([
        sse_answer(init_result("2025-03-26"), preamble={"jsonrpc": "2.0", "method": "notifications/message"}),
        (200, {}, ""),
        sse_answer(tools_result(["protein"]), headers={"Content-Type": "Text/Event-Stream; charset=utf-8"}),
    ])
    _bind(monkeypatch, post, FakeGitHub([[]]))
    result = mc.probe("https://mcp.example.test/mcp")
    assert result.ok and result.tool_count == 1
    assert _header(post.calls[1]["headers"], "Mcp-Session-Id") is None
    assert _header(post.calls[2]["headers"], "MCP-Protocol-Version") == "2025-03-26"


def test_an_empty_tool_list_fails(monkeypatch):
    post = FakePost([
        json_answer(init_result(), headers={"mcp-session-id": "sess-SECRET-value"}),
        (202, {}, ""),
        json_answer(tools_result([])),
    ])
    _bind(monkeypatch, post, FakeGitHub([[]]))
    result = mc.probe(URL)
    assert not result.ok and result.reason == "tools/list returned no tools"


def test_a_blank_tool_name_is_an_empty_list(monkeypatch):
    post = FakePost([
        json_answer(init_result()),
        (202, {}, ""),
        json_answer({"jsonrpc": "2.0", "id": 2, "result": {"tools": [{"name": "  "}, {}]}}),
    ])
    _bind(monkeypatch, post, FakeGitHub([[]]))
    result = mc.probe("https://mcp.example.test/mcp")
    assert not result.ok and "no tools" in result.reason


def test_a_later_page_can_hold_the_tools(monkeypatch):
    post = FakePost([
        json_answer(init_result()),
        (202, {}, ""),
        json_answer(tools_result([], cursor="page-2")),
        json_answer(tools_result(["search"], req_id=3)),
    ])
    _bind(monkeypatch, post, FakeGitHub([[]]))
    result = mc.probe("https://mcp.example.test/mcp")
    assert result.ok and result.tool_count == 1
    assert post.calls[3]["payload"]["params"] == {"cursor": "page-2"}


def test_post_405_fails_and_stops(monkeypatch):
    post = FakePost([(405, {"Content-Type": "text/plain"}, "Method Not Allowed")])
    _bind(monkeypatch, post, FakeGitHub([[]]))
    result = mc.probe(URL)
    assert result.reason == "POST answered 405"
    assert len(post.calls) == 1


def test_a_later_post_405_is_the_same_failure(monkeypatch):
    post = FakePost([
        json_answer(init_result(), headers={"Mcp-Session-Id": "sess-SECRET-value"}),
        (405, {}, ""),
        json_answer(tools_result(["search"])),
    ])
    _bind(monkeypatch, post, FakeGitHub([[]]))
    result = mc.probe(URL)
    assert result.reason == "POST answered 405"
    assert len(post.calls) == 2


def test_initialize_error_and_a_dead_socket(monkeypatch):
    post = FakePost([
        json_answer({
            "jsonrpc": "2.0", "id": 1,
            "error": {"code": -32600, "message": "nope %s" % URL},
        }),
    ])
    _bind(monkeypatch, post, FakeGitHub([[]]))
    result = mc.probe(URL)
    assert not result.ok and result.reason.startswith("initialize failed:")
    assert "nope" in result.reason

    post = FakePost([OSError("connection refused " + URL)])
    _bind(monkeypatch, post, FakeGitHub([[]]))
    result = mc.probe(URL)
    assert result.reason == "no answer"


def test_http_post_does_not_follow_redirects_or_send_basic_auth(monkeypatch):
    seen = {}

    class FakeAnswer:
        status_code = 200
        headers = {"Content-Type": "application/json"}
        text = "{}"

    def fake_post(url, data=None, headers=None, timeout=None, allow_redirects=None, auth=None):
        seen["url"] = url
        seen["data"] = data
        seen["headers"] = headers
        seen["allow_redirects"] = allow_redirects
        seen["auth"] = auth
        return FakeAnswer()

    monkeypatch.setattr(mc.requests, "post", fake_post)
    status, headers, body = mc.http_post(
        URL, {"jsonrpc": "2.0", "method": "initialize"}, {"Accept": "application/json"},
    )
    assert status == 200 and body == "{}"
    assert headers["Content-Type"] == "application/json"
    assert seen["allow_redirects"] is False
    assert seen["auth"] is None
    assert "super-secret-token" not in seen["url"]
    assert "mcpuser-secret" not in seen["url"]
    assert seen["url"].startswith("https://mcp.example.test/private/mcp?")
    assert json.loads(seen["data"])["method"] == "initialize"
    assert "Authorization" not in seen["headers"]


# ---- issues, and nothing secret in the output ----

def test_success_prints_pass_and_does_not_open_an_issue(monkeypatch, capsys, tmp_path):
    post = FakePost(happy_responses())
    github = FakeGitHub([[]])
    _bind(monkeypatch, post, github)
    summary = tmp_path / "summary.md"
    code = mc.main(_env(GITHUB_STEP_SUMMARY=str(summary)))
    out = capsys.readouterr().out
    assert code == 0
    assert out.strip() == "PASS: 2 tools"
    assert github.calls == []
    assert summary.read_text(encoding="utf-8").startswith("UNSIGNED. PASS: 2 tools")
    _secrets_absent(out + summary.read_text(encoding="utf-8"))


def test_failure_opens_one_issue_without_the_address(monkeypatch, capsys):
    post = FakePost([(405, {}, "no")])
    github = FakeGitHub([[
        {"number": 7, "title": "MCP check failed (UNSIGNED)", "pull_request": {"url": "x"}},
    ]])
    _bind(monkeypatch, post, github)
    code = mc.main(_env())
    out = capsys.readouterr().out
    assert code == 1
    assert out.strip().splitlines()[-1] == "FAIL: POST answered 405"
    creates = [call for call in github.calls if call["method"] == "POST"]
    assert len(creates) == 1
    assert creates[0]["url"].endswith("/issues")
    assert creates[0]["body"]["title"] == "MCP check failed (UNSIGNED)"
    assert creates[0]["body"]["body"].startswith("UNSIGNED\n")
    assert "POST answered 405" in creates[0]["body"]["body"]
    assert "https://github.com/Moonlight-Clues/moonlight/actions/runs/4242" in creates[0]["body"]["body"]
    _secrets_absent(out + creates[0]["body"]["body"])
    assert creates[0]["token"] == TOKEN


def test_an_open_issue_is_commented_on_instead_of_duplicated(monkeypatch, capsys):
    post = FakePost([(405, {}, "")])
    pages = [
        [{"number": i, "title": "something else"} for i in range(1, 101)],
        [{"number": 140, "title": "MCP check failed (UNSIGNED)"},
         {"number": 150, "title": "MCP check failed (UNSIGNED)"}],
    ]
    github = FakeGitHub(pages)
    _bind(monkeypatch, post, github)
    assert mc.main(_env()) == 1
    posts = [call for call in github.calls if call["method"] == "POST"]
    assert len(posts) == 1
    assert posts[0]["url"].endswith("/issues/140/comments")
    assert posts[0]["body"]["body"].startswith("UNSIGNED\n")
    assert "POST answered 405" in posts[0]["body"]["body"]
    _secrets_absent(capsys.readouterr().out + posts[0]["body"]["body"])


def test_a_failed_lookup_does_not_open_a_second_issue(monkeypatch, capsys):
    post = FakePost([OSError("down " + URL + " " + TOKEN)])
    github = FakeGitHub([[]], list_status=500)
    _bind(monkeypatch, post, github)
    assert mc.main(_env()) == 1
    out = capsys.readouterr().out
    assert "could not look for an open issue" in out
    assert "FAIL: no answer" in out
    assert [call["method"] for call in github.calls] == ["GET"]
    _secrets_absent(out)


def test_no_token_means_no_github_call(monkeypatch):
    post = FakePost([(405, {}, "")])
    github = FakeGitHub([[]])
    _bind(monkeypatch, post, github)
    env = _env()
    env.pop("GITHUB_TOKEN")
    assert mc.main(env) == 1
    assert github.calls == []


def test_a_missing_address_fails_without_a_post(monkeypatch, capsys):
    post = FakePost([])
    github = FakeGitHub([[]])
    _bind(monkeypatch, post, github)
    assert mc.main(_env(MCP_CHECK_URL="  ")) == 1
    assert post.calls == []
    assert "MCP_CHECK_URL is not set" in capsys.readouterr().out
    assert any(call["method"] == "POST" and call["url"].endswith("/issues") for call in github.calls)


def test_a_jsonrpc_error_cannot_carry_the_token_into_the_issue(monkeypatch, capsys):
    post = FakePost([
        json_answer({
            "jsonrpc": "2.0", "id": 1,
            "error": {"code": -32000, "message": "bad " + TOKEN + " " + URL},
        }),
    ])
    github = FakeGitHub([[]])
    _bind(monkeypatch, post, github)
    assert mc.main(_env()) == 1
    body = [call for call in github.calls if call["method"] == "POST"][0]["body"]["body"]
    _secrets_absent(capsys.readouterr().out + body)
    assert "initialize failed:" in body


# ---- the workflow and the runbook ----

def test_the_source_posts_once_and_never_gets():
    source = SCRIPT.read_text(encoding="utf-8")
    assert source.count("requests.post(") == 1
    assert source.count("requests.request(") == 1
    assert "requests.get" not in source


def test_the_workflow_is_off_until_the_variable_is_one():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert re.search(r'cron:\s*"\*/10 \* \* \* \*"', text)
    assert "workflow_dispatch:" in text
    assert "secrets.MCP_CHECK_URL || vars.MCP_CHECK_URL" in text
    assert "issues: write" in text
    assert "contents: read" in text
    assert "python3 scripts/mcp_check.py" in text
    assert "echo" not in text
    assert "set -x" not in text
    body = text.split("jobs:", 1)[1]
    blocks = [block for block in re.split(r"\n {2}(?=[A-Za-z0-9])", "\n" + body) if block.strip()]
    assert blocks
    for block in blocks:
        assert "vars.MCP_CHECK_ENABLED == '1'" in block


def test_the_runbook_says_how_to_turn_the_check_on_and_off():
    service = ROOT / "docs" / "MCP_SERVICE.md"
    path = service if service.is_file() else ROOT / "docs" / "MCP_UPTIME.md"
    text = path.read_text(encoding="utf-8")
    lowered = text.lower()
    assert "UNSIGNED" in text
    assert "MCP_CHECK_ENABLED" in text
    assert "MCP_CHECK_URL" in text
    assert "`1`" in text
    assert "turn it on" in lowered
    assert "turn it off" in lowered
