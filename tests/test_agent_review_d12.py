"""Ticket D12. The release run of the agent review (scripts/agent_review_release.py).

No network and no spend. Every network function (post_anthropic, post_gemini,
post_mcp, requests.post) is replaced here, and a dry run must call none of them.
"""

import importlib.util
import json
import pathlib
import sys

import pytest
import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "agent_review_release.py"
PROMPTS = ROOT / "scripts" / "agent_review_release_prompts.txt"

# Fake values, not credentials. None may appear in any output.
KEYS = {
    "ANTHROPIC_API_KEY": "sk-ant-d12-test-key-NEVER-WRITE-THIS",
    "GEMINI_API_KEY": "AIza-d12-test-key-NEVER-WRITE-THIS",
    "MOONLIGHT_MCP_TOKEN": "eyJ-d12-test-token-NEVER-WRITE-THIS",
}
TEAM_NAME, TEAM_VALUE = "x-moonlight-team", "1"
PRIVATE = "https://moonlight-mcp-private.example.invalid/mcp"


@pytest.fixture
def rel(monkeypatch):
    if not SCRIPT.is_file():
        pytest.fail("scripts/agent_review_release.py is not there")
    spec = importlib.util.spec_from_file_location("agent_review_release", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)

    def boom(*a, **k):
        raise AssertionError("the network was touched")

    for name in ("post_mcp", "post_gemini"):
        monkeypatch.setattr(module, name, boom)
    monkeypatch.setattr(module.agent_review, "post_anthropic", boom)
    monkeypatch.setattr(requests, "post", boom)
    for name, value in KEYS.items():
        monkeypatch.setenv(name, value)
    return module


def all_text(out):
    return "\n".join(p.read_text(encoding="utf-8") for p in pathlib.Path(out).rglob("*") if p.is_file())


def dry(rel, tmp_path, *extra):
    return rel.main([str(PROMPTS), "--out", str(tmp_path / "o"), "--mcp-url", PRIVATE, *extra])


def test_prompts_file_holds_the_six_placeholders():
    lines = [l for l in PROMPTS.read_text().splitlines() if l.strip() and not l.startswith("#")]
    assert len(lines) == 6
    assert "placeholder" in PROMPTS.read_text().lower()


def test_dry_run_is_the_default_and_makes_one_file_per_answer(rel, tmp_path, capsys):
    assert dry(rel, tmp_path) == 0
    out = tmp_path / "o"
    for assistant in ("claude", "gemini"):
        files = sorted((out / assistant / "answers").glob("*.json"))
        assert [f.name for f in files] == ["%03d.json" % n for n in range(1, 7)]
        data = json.loads(files[0].read_text())
        assert data["assistant"] == assistant
        assert data["tools_called"] and data["answer"]
    rows = (out / "review.csv").read_text().strip().splitlines()
    assert len(rows) == 1 + 12  # header, then 6 questions x 2 assistants
    assert "assistant" in rows[0]
    assert (out / "review.md").read_text().count("[ ]") == 12 * 5
    run = json.loads((out / "run.json").read_text())
    assert run["dry_run"] is True and run["estimated_usd_spent"] == 0
    assert run["prompts_expected"] == 30 and run["prompts_run"] == 6
    assert "placeholder" in capsys.readouterr().out.lower()


def test_team_header_is_sent_on_every_private_server_request(rel, tmp_path):
    sent = []

    def fake_post(url, headers, payload, timeout=60):
        sent.append((url, dict(headers), payload))
        method = payload.get("method")
        result = {"tools": [{"name": "search", "description": "s",
                             "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}}}]} \
            if method == "tools/list" else {"content": [{"type": "text", "text": "ok"}]}
        return 200, {}, {"jsonrpc": "2.0", "id": payload.get("id"), "result": result}

    client = rel.HttpMcpClient(PRIVATE, rel.team_header(), post=fake_post)
    client.start()
    client.tools()
    client.call("search", {"query": "asthma"})
    assert [s[2].get("method") for s in sent] == [
        "initialize", "notifications/initialized", "tools/list", "tools/call"]
    for url, headers, _ in sent:
        assert url == PRIVATE
        assert headers[TEAM_NAME] == TEAM_VALUE
        assert headers["Authorization"] == "Bearer " + KEYS["MOONLIGHT_MCP_TOKEN"]


def test_dry_run_records_the_header_name_but_never_a_secret(rel, tmp_path, capsys):
    assert dry(rel, tmp_path) == 0
    text = all_text(tmp_path / "o") + capsys.readouterr().out
    run = json.loads((tmp_path / "o" / "run.json").read_text())
    assert run["team_header_name"] == TEAM_NAME
    assert run["team_header_sent_on_every_request"] is True
    for secret in list(KEYS.values()):
        assert secret not in text


def test_a_secret_echoed_in_an_answer_is_scrubbed(rel, tmp_path, monkeypatch):
    class Echo(rel.agent_review.StubMcpClient):
        def call(self, name, arguments):
            super().call(name, arguments)
            return "leak " + " ".join(KEYS.values())

    monkeypatch.setattr(rel, "StubTeamMcp", lambda header: Echo())
    assert dry(rel, tmp_path) == 0
    text = all_text(tmp_path / "o")
    for secret in list(KEYS.values()):
        assert secret not in text


def test_at_least_two_assistants(rel, tmp_path, capsys):
    assert dry(rel, tmp_path, "--assistants", "claude") == 1
    assert "two" in capsys.readouterr().err.lower()


def test_a_real_run_needs_shreshths_go(rel, tmp_path, capsys):
    code = dry(rel, tmp_path, "--real")
    assert code == 1
    assert "shreshth" in capsys.readouterr().err.lower()
    assert not (tmp_path / "o" / "claude").exists()


def test_real_run_needs_a_gemini_model_and_prices(rel, tmp_path, capsys):
    code = dry(rel, tmp_path, "--real", "--shreshth-go")
    assert code == 1
    assert "gemini" in capsys.readouterr().err.lower()


def test_real_path_with_everything_replaced(rel, tmp_path, monkeypatch):
    """The go flag opens the real path. Every network function is a fake here."""
    mcp_calls = []

    def fake_mcp(url, headers, payload, timeout=60):
        mcp_calls.append(headers.get(TEAM_NAME))
        method = payload.get("method")
        if method == "tools/list":
            result = {"tools": [{"name": "search", "description": "s", "inputSchema": {
                "type": "object", "properties": {"query": {"type": "string"}},
                "additionalProperties": False}}]}
        elif method == "tools/call":
            result = {"content": [{"type": "text", "text": "a stub result"}]}
        else:
            result = {}
        return 200, {}, {"jsonrpc": "2.0", "id": payload.get("id"), "result": result}

    claude_turns = [
        {"content": [{"type": "tool_use", "id": "t1", "name": "search", "input": {"query": "q"}}],
         "stop_reason": "tool_use", "usage": {"input_tokens": 10, "output_tokens": 5}},
        {"content": [{"type": "text", "text": "According to the database. Claude."}],
         "stop_reason": "end_turn", "usage": {"input_tokens": 10, "output_tokens": 5}},
    ]
    gemini_turns = [
        {"candidates": [{"content": {"role": "model", "parts": [
            {"functionCall": {"name": "search", "args": {"query": "q"}}}]}}]},
        {"candidates": [{"content": {"role": "model", "parts": [{"text": "Gemini answer."}]}}]},
    ]
    seen_gemini = []

    def fake_claude(body, timeout=120):
        return claude_turns[len([m for m in body["messages"] if m["role"] == "assistant"])]

    def fake_gemini(model, body, timeout=120):
        seen_gemini.append(body)
        return gemini_turns[len([c for c in body["contents"] if c["role"] == "model"])]

    monkeypatch.setattr(rel, "post_mcp", fake_mcp)
    monkeypatch.setattr(rel.agent_review, "post_anthropic", fake_claude)
    monkeypatch.setattr(rel, "post_gemini", fake_gemini)
    q = tmp_path / "q.txt"
    q.write_text("one question\n")
    code = rel.main([str(q), "--out", str(tmp_path / "o"), "--mcp-url", PRIVATE, "--real", "--shreshth-go",
                     "--gemini-model", "gemini-test-model",
                     "--gemini-usd-per-mtok-in", "1", "--gemini-usd-per-mtok-out", "4"])
    assert code == 0
    claude = json.loads((tmp_path / "o" / "claude" / "answers" / "001.json").read_text())
    gemini = json.loads((tmp_path / "o" / "gemini" / "answers" / "001.json").read_text())
    assert "Claude." in claude["answer"] and claude["tools_called"][0]["name"] == "search"
    assert "Gemini answer." in gemini["answer"] and gemini["tools_called"][0]["name"] == "search"
    assert set(mcp_calls) == {TEAM_VALUE}
    decl = seen_gemini[0]["tools"][0]["functionDeclarations"][0]
    assert "additionalProperties" not in json.dumps(decl)
    assert json.loads((tmp_path / "o" / "run.json").read_text())["dry_run"] is False


def test_gemini_key_header_only_when_the_variable_is_set(rel, monkeypatch):
    seen = {}

    class R:
        status_code = 200
        def json(self):
            return {"candidates": []}

    def fake_post(url, json=None, headers=None, timeout=None):
        seen["headers"] = headers
        seen["url"] = url
        return R()

    monkeypatch.setattr(requests, "post", fake_post)
    # use a fresh copy so the fixture's boom() stub is not in the way
    spec = importlib.util.spec_from_file_location("agent_review_release_b", SCRIPT)
    fresh = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        spec.loader.exec_module(fresh)
    finally:
        sys.path.pop(0)
    fresh.post_gemini("gemini-test-model", {"contents": []})
    assert seen["headers"]["x-goog-api-key"] == KEYS["GEMINI_API_KEY"]
    monkeypatch.delenv("GEMINI_API_KEY")
    fresh.post_gemini("gemini-test-model", {"contents": []})
    assert "x-goog-api-key" not in seen["headers"]


def test_the_header_is_one_constant_and_not_an_option(rel):
    text = SCRIPT.read_text()
    assert text.lower().count("x-moonlight-team") == 2  # the constant, and the note on it
    assert rel.TEAM_HEADER == ("x-moonlight-team", "1")
    with pytest.raises(SystemExit):
        rel.main([str(PROMPTS), "--out", "x", "--team-header", "a: b"])
