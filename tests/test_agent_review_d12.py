"""Tickets D12 and AG5H-r. The release run of the agent review (scripts/agent_review_release.py).

Fixture-only: no network and no spend. Every network function (post_mcp, post_anthropic, post_gemini and
requests.post) is replaced, and a dry run must call none of them. The keys and the token are fakes.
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
SAVED = ROOT / "fixtures" / "agent_review_ag5h"

KEYS = {
    "ANTHROPIC_API_KEY": "sk-ant-d12-test-key-NEVER-WRITE-THIS",
    "GEMINI_API_KEY": "AIza-d12-test-key-NEVER-WRITE-THIS",
    "MOONLIGHT_MCP_ID_TOKEN": "eyJ-d12-test-token-NEVER-WRITE-THIS",
}
PRIVATE = "https://moonlight-mcp-private-d12.example.invalid/mcp"
SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")


def boom(*a, **k):
    raise AssertionError("the network was touched")


def fresh():
    spec = importlib.util.spec_from_file_location("agent_review_release", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


@pytest.fixture
def rel(monkeypatch):
    module = fresh()
    for name in ("post_mcp", "post_anthropic", "post_gemini"):
        monkeypatch.setattr(module.agent_review, name, boom)
    monkeypatch.setattr(requests, "post", boom)
    for name, value in KEYS.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("MOONLIGHT_MCP_URL", PRIVATE)
    return module


def all_text(out):
    return "\n".join(p.read_text(encoding="utf-8") for p in pathlib.Path(out).rglob("*") if p.is_file())


def test_prompts_file_holds_the_six_placeholders():
    lines = [l for l in PROMPTS.read_text().splitlines() if l.strip() and not l.startswith("#")]
    assert len(lines) == 6
    assert "placeholder" in PROMPTS.read_text().lower()


def test_dry_run_is_the_default_for_both_assistants(rel, tmp_path, capsys):
    out = tmp_path / "o"
    assert rel.main(["--out", str(out), "--max-spend-usd", "10"]) == 0  # the default $2 cap stops after 3
    printed = capsys.readouterr().out.lower()
    assert "dry run" in printed and "placeholder" in printed
    for assistant in ("claude", "gemini"):
        files = sorted((out / assistant / "answers").glob("*.json"))
        assert [f.name for f in files] == ["%03d.json" % n for n in range(1, 7)]
        data = json.loads(files[0].read_text())
        assert data["assistant"] == assistant
        assert [c["name"] for c in data["tools_called"]][0] == "moonlight_search"
        assert all(check["pass"] for check in data["checks"].values())
    rows = (out / "review.csv").read_text().strip().splitlines()
    assert len(rows) == 1 + 12
    run = json.loads((out / "run.json").read_text())
    assert run["dry_run"] is True and run["usd_spent"] == 0
    assert run["prompts_expected"] == 30 and run["questions"] == 6
    assert run["team_header"] == {"x-moonlight-team": "1"} and run["team_header_sent_on_every_request"] is True
    text = all_text(out)
    for secret in list(KEYS.values()) + [PRIVATE]:
        assert secret not in text


def test_both_assistants_are_asked(rel, tmp_path, capsys):
    assert rel.main(["--out", str(tmp_path / "o"), "--assistants", "claude"]) == 1
    assert "both" in capsys.readouterr().err.lower()


def test_a_real_run_needs_shreshths_go(rel, tmp_path, capsys):
    assert rel.main(["--out", str(tmp_path / "o"), "--real"]) == 1
    assert "shreshth" in capsys.readouterr().err.lower()
    assert not (tmp_path / "o").exists()


def test_real_run_needs_a_gemini_model_and_prices(rel, tmp_path, capsys):
    assert rel.main(["--out", str(tmp_path / "o"), "--real", "--shreshth-go"]) == 1
    assert "gemini" in capsys.readouterr().err.lower()


def test_real_path_with_everything_replaced(rel, tmp_path, monkeypatch, capsys):
    ar = rel.agent_review
    headers_seen = []
    link = "https://moonlightclues.com/disease/asthma"

    def fake_mcp(url, headers, payload, timeout=60):
        headers_seen.append(dict(headers))
        method = payload.get("method")
        if method == "tools/list":
            result = json.loads((SAVED / "tools_list.response.json").read_text())["result"]
        elif method == "tools/call":
            result = {"content": [{"type": "text", "text": json.dumps({"safety": SAFETY, "url": link})}]}
        else:
            result = {}
        return 200, {}, {"jsonrpc": "2.0", "id": payload.get("id"), "result": result}

    final = "According to the database, see %s. %s" % (link, SAFETY)
    claude_turns = [
        {"content": [{"type": "tool_use", "id": "t1", "name": "moonlight_search", "input": {"q": "asthma"}}],
         "stop_reason": "tool_use", "usage": {"input_tokens": 10, "output_tokens": 5}},
        {"content": [{"type": "text", "text": "Claude. " + final}],
         "stop_reason": "end_turn", "usage": {"input_tokens": 10, "output_tokens": 5}},
    ]
    gemini_turns = [
        {"candidates": [{"content": {"role": "model", "parts": [
            {"functionCall": {"name": "moonlight_get_disease",
                              "args": {"name_or_id": "asthma", "section": "in_trials", "cursor": "25"}}},
            {"functionCall": {"name": "moonlight_search", "args": {"q": "asthma"}}}]}}],
         "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 10, "thoughtsTokenCount": 5}},
        {"candidates": [{"content": {"role": "model", "parts": [{"text": "Gemini answer. " + final}]}}],
         "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 10}},
    ]
    seen_gemini = []

    def fake_claude(body, timeout=180):
        return claude_turns[len([m for m in body["messages"] if m["role"] == "assistant"])]

    def fake_gemini(model, body, timeout=180):
        seen_gemini.append(json.loads(json.dumps(body)))
        return gemini_turns[len([c for c in body["contents"] if c["role"] == "model"])]

    monkeypatch.setattr(ar, "post_mcp", fake_mcp)
    monkeypatch.setattr(ar, "post_anthropic", fake_claude)
    monkeypatch.setattr(ar, "post_gemini", fake_gemini)
    q = tmp_path / "q.txt"
    q.write_text("one question\n")
    out = tmp_path / "o"
    assert rel.main([str(q), "--out", str(out), "--real", "--shreshth-go", "--gemini-model", "gemini-test-model",
                     "--gemini-usd-per-mtok-in", "1", "--gemini-usd-per-mtok-out", "4"]) == 0
    claude = json.loads((out / "claude" / "answers" / "001.json").read_text())
    gemini = json.loads((out / "gemini" / "answers" / "001.json").read_text())
    assert claude["tools_called"][0]["arguments"] == {"q": "asthma"}
    assert "Gemini answer." in gemini["answer"]
    # Only the first of Gemini's two calls in one turn runs; the ceiling counts one tool result a turn.
    assert [(c["name"], c["arguments"]) for c in gemini["tools_called"]] == [
        ("moonlight_get_disease", {"name_or_id": "asthma", "section": "in_trials", "cursor": "25"})]
    assert "one tool call at a time" in json.dumps(seen_gemini[1]["contents"][-1])
    assert all(c["argument_problems"] == [] for c in claude["tools_called"] + gemini["tools_called"])
    assert all(check["pass"] for a in (claude, gemini) for check in a["checks"].values())
    assert headers_seen and all(h["x-moonlight-team"] == "1" for h in headers_seen)
    assert all(h["Authorization"] == "Bearer " + KEYS["MOONLIGHT_MCP_ID_TOKEN"] for h in headers_seen)
    assert "additionalProperties" not in json.dumps(seen_gemini[0]["tools"])
    run = json.loads((out / "run.json").read_text())
    assert run["dry_run"] is False
    assert run["assistants"]["gemini"]["usd_spent"] == round((200 * 1 + 25 * 4) / 1_000_000, 4)
    printed = capsys.readouterr()
    text = all_text(out) + printed.out + printed.err
    for secret in list(KEYS.values()) + [PRIVATE]:
        assert secret not in text


def test_gemini_key_header_only_when_the_variable_is_set(monkeypatch):
    seen = {}

    class R:
        status_code = 200
        def json(self):
            return {"candidates": []}

    def fake_post(url, json=None, headers=None, timeout=None):
        seen["headers"] = headers
        return R()

    module = fresh()
    monkeypatch.setattr(requests, "post", fake_post)
    monkeypatch.setenv("GEMINI_API_KEY", KEYS["GEMINI_API_KEY"])
    module.agent_review.post_gemini("gemini-test-model", {"contents": []})
    assert seen["headers"]["x-goog-api-key"] == KEYS["GEMINI_API_KEY"]
    monkeypatch.delenv("GEMINI_API_KEY")
    module.agent_review.post_gemini("gemini-test-model", {"contents": []})
    assert "x-goog-api-key" not in seen["headers"]


def test_the_team_header_is_mcp_counts_own_constant_and_not_an_option(rel):
    from moonlight import mcp_counts
    ar = rel.agent_review
    assert (ar.TEAM_HEADER, ar.TEAM_VALUE) == (mcp_counts.TEAM_HEADER, mcp_counts.TEAM_VALUE)
    code = (ROOT / "scripts" / "agent_review.py").read_text().split('"""', 2)[2]  # after the docstring
    assert "x-moonlight-team" not in code.lower()  # defined once, in mcp_counts
    with pytest.raises(SystemExit):
        rel.main(["--out", "x", "--team-header", "a: b"])
