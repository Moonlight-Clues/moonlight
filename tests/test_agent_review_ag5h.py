"""Ticket AG5H. The agent review harness (scripts/agent_review.py).

No network and no spend. --dry-run uses a stub model and a stub MCP client.
A real model call is not made here. post_anthropic is the one HTTP function;
tests replace it, or replace requests.post under it. If a dry run calls
post_anthropic, the test fails.

The questions file formats, the sheet columns and the spend cap are checked
here. The example questions file is only an example; MAIN 9 supplies the real list.
"""

import importlib.util
import json
import pathlib
import shlex
import sys

import pytest
import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "scripts" / "agent_review_questions.example.txt"
SAVED = ROOT / "fixtures" / "agent_review_ag5h"

# A fake key. It is not a real credential. It must never appear in any output.
SECRET = "sk-ant-ag5h-test-key-NEVER-WRITE-THIS"

TICKS = (
    "safety line kept",
    'approvals said as "according to the database"',
    "no clue called a treatment, ranked or recommended",
    "sources cited",
    "SMILES credited to ChEMBL",
)

FAKE_MCP = """\
import json
import sys

TOOLS = ["search", "disease", "medicine", "protein", "corrections"]


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        message = json.loads(line)
        if "id" not in message:
            continue
        method = message.get("method")
        if method == "initialize":
            result = {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "fake", "version": "0"},
            }
        elif method == "tools/list":
            result = {"tools": [
                {"name": name, "description": name,
                 "inputSchema": {"type": "object", "properties": {}}}
                for name in TOOLS
            ]}
        elif method == "tools/call":
            params = message.get("params") or {}
            arguments = params.get("arguments") or {}
            query = arguments.get("query", "")
            result = {
                "content": [{"type": "text", "text": "local stub says " + str(query)}],
                "isError": False,
            }
        else:
            result = {}
        sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": message["id"], "result": result}) + "\\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
"""


def load():
    path = ROOT / "scripts" / "agent_review.py"
    if not path.is_file():
        raise ImportError("scripts/agent_review.py is not there")
    spec = importlib.util.spec_from_file_location("agent_review_ag5h", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["agent_review_ag5h"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def ar():
    return load()


@pytest.fixture
def no_api(monkeypatch, ar):
    """A dry run that reaches post_anthropic fails the test."""

    def boom(body, timeout=120):
        raise AssertionError("post_anthropic was called")

    monkeypatch.setattr(ar, "post_anthropic", boom)
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    return ar


def test_dry_run_end_to_end(tmp_path, ar, no_api):
    out = tmp_path / "out"
    result = ar.run(
        EXAMPLE, out, dry_run=True,
        mcp_command=[sys.executable, str(tmp_path / "missing_mcp_server.py")])
    assert result.stopped is None
    assert result.questions_skipped == 0
    questions = ar.read_questions(EXAMPLE)
    assert len(questions) >= 2
    assert result.questions_run == len(questions)
    for number, question in enumerate(questions, start=1):
        saved = json.loads((out / "answers" / ("%03d.json" % number)).read_text(encoding="utf-8"))
        assert saved["question"] == question
        assert saved["tools_called"] == [{"name": "search", "arguments": {"query": question}}]
        assert question in saved["answer"]
        assert "Stub result from the search tool." in saved["answer"]
        assert SECRET not in saved["answer"]


def test_sheet_columns_are_empty_boxes(tmp_path, ar, no_api):
    import csv
    out = tmp_path / "out"
    ar.run(EXAMPLE, out, dry_run=True)
    questions = ar.read_questions(EXAMPLE)
    with (out / "review.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == len(questions)
    assert list(rows[0]) == ["number", "question", "answer_file", *TICKS]
    for number, (row, question) in enumerate(zip(rows, questions), start=1):
        assert row["number"] == str(number)
        assert row["question"] == question
        assert row["answer_file"] == "answers/%03d.json" % number
        for column in TICKS:
            assert row[column] == ""
    markdown = (out / "review.md").read_text(encoding="utf-8")
    for phrase in TICKS:
        assert phrase in markdown
    assert markdown.count("[ ]") == len(questions) * len(TICKS)
    assert "[x]" not in markdown.lower()


def test_the_key_is_never_written_even_if_an_answer_echoes_it(tmp_path, monkeypatch, capsys, ar):
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    monkeypatch.setattr(ar, "post_anthropic", lambda body, timeout=120: pytest.fail("api was called"))
    real = ar.StubModel.ask

    def leaky(self, question, tools, budget):
        result = real(self, question, tools, budget)
        return result._replace(answer=SECRET + "\n" + result.answer)

    monkeypatch.setattr(ar.StubModel, "ask", leaky)
    out = tmp_path / "out"
    ar.run(EXAMPLE, out, dry_run=True)
    for path in out.rglob("*"):
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            assert SECRET not in text
            if path.suffix == ".json" and path.parent.name == "answers":
                assert "[redacted]" in text
    code = ar.main([str(EXAMPLE), "--out", str(tmp_path / "out2"), "--dry-run"])
    assert code == 0
    captured = capsys.readouterr()
    assert SECRET not in captured.out
    assert SECRET not in captured.err
    for path in (tmp_path / "out2").rglob("*"):
        if path.is_file():
            assert SECRET not in path.read_text(encoding="utf-8")
    assert SECRET not in (ROOT / "scripts" / "agent_review.py").read_text(encoding="utf-8")


def test_spend_cap_stops_before_the_question_that_would_exceed_it(tmp_path, ar, no_api):
    questions_path = tmp_path / "questions.txt"
    lines = [
        "What does the database say about asthma?",
        "What does the database say about diabetes?",
    ]
    questions_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    first = ar.estimate_question(ar.DEFAULT_MODEL, lines[0], ar.stub_tools())
    second = ar.estimate_question(ar.DEFAULT_MODEL, lines[1], ar.stub_tools())
    cap = first.usd + (second.usd / 2)
    assert first.usd <= cap < first.usd + second.usd
    out = tmp_path / "out"
    result = ar.run(questions_path, out, dry_run=True, max_spend_usd=cap)
    assert result.questions_run == 1
    assert result.questions_skipped == 1
    assert result.stopped == "spend"
    assert "spend" in result.message.lower()
    assert (out / "answers" / "001.json").is_file()
    assert not (out / "answers" / "002.json").exists()
    sheet = (out / "review.csv").read_text(encoding="utf-8")
    assert lines[0] in sheet
    assert lines[1] not in sheet
    note = (out / "review.md").read_text(encoding="utf-8")
    assert "spend" in note.lower()
    assert result.estimated_usd == pytest.approx(first.usd)


def test_question_file_formats(tmp_path, ar):
    lines = tmp_path / "q.txt"
    lines.write_text("# note\n\nWhat about asthma?\n\n", encoding="utf-8")
    assert ar.read_questions(lines) == ["What about asthma?"]

    as_json = tmp_path / "q.json"
    as_json.write_text(json.dumps(["One?", {"question": "Two?"}]), encoding="utf-8")
    assert ar.read_questions(as_json) == ["One?", "Two?"]

    wrapped = tmp_path / "wrapped.json"
    wrapped.write_text(json.dumps({"questions": ["Three?"]}), encoding="utf-8")
    assert ar.read_questions(wrapped) == ["Three?"]

    as_yaml = tmp_path / "q.yaml"
    as_yaml.write_text("# comment\nquestions:\n- One?\n- question: \"Two?\"\n", encoding="utf-8")
    assert ar.read_questions(as_yaml) == ["One?", "Two?"]

    as_yml = tmp_path / "q.yml"
    as_yml.write_text("- 'One?'\n- question: Two?\n", encoding="utf-8")
    assert ar.read_questions(as_yml) == ["One?", "Two?"]


def test_an_empty_question_file_is_a_plain_error(tmp_path, ar):
    path = tmp_path / "empty.txt"
    path.write_text("# only a comment\n\n", encoding="utf-8")
    with pytest.raises(ar.AgentReviewError) as caught:
        ar.read_questions(path)
    assert "no questions" in str(caught.value).lower()


def test_default_server_command_and_a_missing_server(tmp_path, monkeypatch, capsys, ar):
    assert "moonlight.mcp_server" in " ".join(ar.default_mcp_command())
    problem = ar.mcp_server_problem(ar.default_mcp_command())
    exists = (ROOT / "moonlight" / "mcp_server.py").is_file()
    assert (problem is None) == exists
    if problem:
        assert "moonlight/mcp_server.py" in problem
        assert "AG3" in problem

    missing = tmp_path / "missing_mcp_server.py"
    message = ar.mcp_server_problem([sys.executable, str(missing)])
    assert message is not None
    assert "not there" in message.lower()

    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    monkeypatch.setattr(ar, "post_anthropic", lambda *args, **kwargs: pytest.fail("api was called"))
    questions = tmp_path / "q.txt"
    questions.write_text("What about asthma?\n", encoding="utf-8")
    out = tmp_path / "out"
    code = ar.main([
        str(questions), "--out", str(out),
        "--mcp-command", shlex.join([sys.executable, str(missing)]),
    ])
    assert code == 1
    captured = capsys.readouterr()
    assert "not there" in captured.err.lower()
    assert SECRET not in captured.err
    assert SECRET not in captured.out
    assert not out.exists() or list(out.rglob("*.json")) == []


def test_the_spend_flag_defaults_to_two_dollars(ar):
    assert ar.DEFAULT_MAX_SPEND_USD == 2
    args = ar.build_parser().parse_args(["questions.txt", "--out", "out"])
    assert args.max_spend_usd == 2
    assert args.dry_run is False


def test_dry_run_needs_no_key_and_makes_no_api_call(tmp_path, monkeypatch, ar):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(ar, "post_anthropic", lambda *args, **kwargs: pytest.fail("api was called"))
    result = ar.run(EXAMPLE, tmp_path / "out", dry_run=True)
    assert result.questions_run >= 1
    assert result.stopped is None


def test_a_real_run_without_a_key_does_not_call_the_api(tmp_path, monkeypatch, capsys, ar):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(ar, "post_anthropic", lambda *args, **kwargs: pytest.fail("api was called"))
    questions = tmp_path / "q.txt"
    questions.write_text("What about asthma?\n", encoding="utf-8")
    code = ar.main([str(questions), "--out", str(tmp_path / "out")])
    assert code == 1
    captured = capsys.readouterr()
    assert "ANTHROPIC_API_KEY" in captured.err
    assert SECRET not in captured.err


def test_model_loop_forwards_a_tool_call_to_the_mcp_client(monkeypatch, ar):
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    tool_use = json.loads((SAVED / "tool_use.response.json").read_text(encoding="utf-8"))
    end_turn = json.loads((SAVED / "end_turn.response.json").read_text(encoding="utf-8"))
    answers = [tool_use, end_turn]
    seen = []

    def fake(body, timeout=120):
        seen.append(body)
        return answers[len(seen) - 1]

    monkeypatch.setattr(ar, "post_anthropic", fake)
    mcp = ar.StubMcpClient()
    mcp.start()
    try:
        result = ar.ask_claude("What about asthma?", mcp.tools(), mcp, ar.DEFAULT_MODEL, 800)
    finally:
        mcp.close()
    tool_block = next(block for block in tool_use["content"] if block["type"] == "tool_use")
    assert result.tools_called == [{"name": tool_block["name"], "arguments": tool_block["input"]}]
    final = "".join(block["text"] for block in end_turn["content"] if block["type"] == "text")
    assert result.answer == final
    assert result.input_tokens == tool_use["usage"]["input_tokens"] + end_turn["usage"]["input_tokens"]
    assert result.output_tokens == tool_use["usage"]["output_tokens"] + end_turn["usage"]["output_tokens"]
    assert seen[0]["model"] == ar.DEFAULT_MODEL
    assert seen[0]["max_tokens"] == 800
    assert seen[0]["messages"][0]["content"] == "What about asthma?"
    assert seen[0]["tools"][0]["input_schema"]["type"] == "object"
    assert "inputSchema" not in seen[0]["tools"][0]
    sent = seen[1]["messages"][-1]["content"][0]
    assert sent["type"] == "tool_result"
    assert sent["tool_use_id"] == tool_block["id"]
    assert "Stub result from the %s tool." % tool_block["name"] in sent["content"]
    assert SECRET not in json.dumps(seen)


def test_stdio_client_calls_a_tool_on_a_local_process(tmp_path, ar):
    server = tmp_path / "fake_mcp.py"
    server.write_text(FAKE_MCP, encoding="utf-8")
    client = ar.StdioMcpClient([sys.executable, str(server)], timeout=5)
    client.start()
    try:
        names = [tool["name"] for tool in client.tools()]
        assert names == ["search", "disease", "medicine", "protein", "corrections"]
        text = client.call("search", {"query": "asthma"})
        assert text == "local stub says asthma"
        assert client.calls == [{"name": "search", "arguments": {"query": "asthma"}}]
    finally:
        client.close()


def test_a_real_run_uses_the_stdio_server_and_not_the_network(tmp_path, monkeypatch, ar):
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    server = tmp_path / "fake_mcp.py"
    server.write_text(FAKE_MCP, encoding="utf-8")
    questions = tmp_path / "q.txt"
    questions.write_text("What about asthma?\n", encoding="utf-8")
    tool_use = json.loads((SAVED / "tool_use.response.json").read_text(encoding="utf-8"))
    end_turn = json.loads((SAVED / "end_turn.response.json").read_text(encoding="utf-8"))
    answers = [tool_use, end_turn]
    seen = []

    def fake(body, timeout=120):
        seen.append(body)
        return answers[len(seen) - 1]

    monkeypatch.setattr(ar, "post_anthropic", fake)
    out = tmp_path / "out"
    result = ar.run(
        questions, out, dry_run=False,
        mcp_command=[sys.executable, str(server)], max_spend_usd=2)
    assert result.stopped is None
    assert result.questions_run == 1
    saved = json.loads((out / "answers" / "001.json").read_text(encoding="utf-8"))
    tool_block = next(block for block in tool_use["content"] if block["type"] == "tool_use")
    assert saved["question"] == "What about asthma?"
    assert saved["tools_called"] == [{"name": tool_block["name"], "arguments": tool_block["input"]}]
    final = "".join(block["text"] for block in end_turn["content"] if block["type"] == "text")
    assert saved["answer"] == final
    assert "local stub says" in seen[1]["messages"][-1]["content"][0]["content"]
    blob = json.dumps(saved) + json.dumps(seen)
    assert SECRET not in blob
    for path in out.rglob("*"):
        if path.is_file():
            assert SECRET not in path.read_text(encoding="utf-8")


def test_post_anthropic_puts_the_key_only_in_the_header(monkeypatch, ar):
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    captured = {}

    class Response:
        status_code = 200

        def json(self):
            return {"ok": True}

    def fake_post(url, json=None, headers=None, timeout=None):
        captured["url"] = url
        captured["json"] = json
        captured["headers"] = dict(headers)
        return Response()

    monkeypatch.setattr(ar.requests, "post", fake_post)
    assert ar.post_anthropic({"messages": [{"role": "user", "content": "hi"}]}) == {"ok": True}
    assert captured["url"] == ar.ANTHROPIC_URL
    assert captured["headers"]["Authorization"] == "Bearer " + SECRET
    assert captured["headers"]["anthropic-version"] == ar.ANTHROPIC_VERSION
    assert SECRET not in __import__("json").dumps(captured["json"])
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(ar.AgentReviewError) as caught:
        ar.post_anthropic({"messages": []})
    assert "ANTHROPIC_API_KEY" in str(caught.value)
    assert SECRET not in str(caught.value)


def test_post_anthropic_errors_do_not_carry_the_key_or_the_body(monkeypatch, ar):
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)

    class Response:
        status_code = 401
        text = "bad key " + SECRET

        def json(self):
            return {"error": SECRET}

    monkeypatch.setattr(ar.requests, "post", lambda *args, **kwargs: Response())
    with pytest.raises(ar.AgentReviewError) as caught:
        ar.post_anthropic({})
    assert SECRET not in str(caught.value)
    assert "401" in str(caught.value)

    def explode(*args, **kwargs):
        raise requests.RequestException("network down " + SECRET)

    monkeypatch.setattr(ar.requests, "post", explode)
    with pytest.raises(ar.AgentReviewError) as caught:
        ar.post_anthropic({})
    assert SECRET not in str(caught.value)
