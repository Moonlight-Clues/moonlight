"""Tickets AG5H and AG5H-r. The agent review harness (scripts/agent_review.py).

Fixture-only: no network, no paid API call, no token printed. Every network function (post_mcp,
post_anthropic, post_gemini, and requests.post under them) is replaced in each test that could reach one,
and a dry run must reach none of them. The keys and the token below are fakes, not credentials.
"""

import importlib.util
import json
import pathlib
import sys

import anyio
import pytest
import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "scripts" / "agent_review_questions.example.txt"
SAVED = ROOT / "fixtures" / "agent_review_ag5h"

FAKES = {
    "ANTHROPIC_API_KEY": "sk-ant-ag5h-test-key-NEVER-WRITE-THIS",
    "GEMINI_API_KEY": "AIza-ag5h-test-key-NEVER-WRITE-THIS",
    "MOONLIGHT_MCP_ID_TOKEN": "eyJ-ag5h-test-identity-token-NEVER-WRITE-THIS",
}
PRIVATE = "https://moonlight-mcp-private-ag5h.example.invalid/mcp"
TOOLS = ("moonlight_search", "moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein",
         "moonlight_list_corrections")
SAFETY = ("For learning and research exploration, not medical advice. "
          "Never start, stop or change any medicine without a doctor.")


def load():
    spec = importlib.util.spec_from_file_location("agent_review_ag5h", ROOT / "scripts" / "agent_review.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["agent_review_ag5h"] = module
    spec.loader.exec_module(module)
    return module


def boom(*args, **kwargs):
    raise AssertionError("the network was touched")


@pytest.fixture
def ar(monkeypatch):
    module = load()
    for name in ("post_mcp", "post_anthropic", "post_gemini"):
        monkeypatch.setattr(module, name, boom)
    monkeypatch.setattr(requests, "post", boom)
    for name, value in FAKES.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("MOONLIGHT_MCP_URL", PRIVATE)
    return module


def all_text(out):
    return "\n".join(p.read_text(encoding="utf-8") for p in pathlib.Path(out).rglob("*") if p.is_file())


def answer(out, number=1, assistant="claude"):
    return json.loads((pathlib.Path(out) / assistant / "answers" / ("%03d.json" % number)).read_text())


# ---- the real tools and arguments -------------------------------------------------------

def test_saved_tool_list_is_what_the_real_server_lists():
    """The dry run's tool list is the server's own (in-process, no network), so it cannot drift."""
    from mcp import Client
    from moonlight import mcp_server

    async def go():
        async with Client(mcp_server.server) as client:
            return (await client.list_tools()).model_dump(mode="json", by_alias=True, exclude_none=True)

    saved = json.loads((SAVED / "tools_list.response.json").read_text())["result"]
    assert anyio.run(go)["tools"] == saved["tools"]
    assert tuple(t["name"] for t in saved["tools"]) == TOOLS
    arguments = {t["name"]: sorted(t["inputSchema"]["properties"]) for t in saved["tools"]}
    assert arguments == {
        "moonlight_search": ["q"],
        "moonlight_get_disease": ["cursor", "detail", "name_or_id", "section"],
        "moonlight_get_medicine": ["cursor", "detail", "name", "section"],
        "moonlight_get_protein": ["cursor", "detail", "section", "symbol"],
        "moonlight_list_corrections": ["cursor", "disease", "medicine"],
    }


def test_the_old_made_up_tool_names_and_arguments_are_caught(ar):
    tools = ar.saved_tools()
    assert ar.argument_problems(tools, "search", {"query": "asthma"}) == ["no tool is called search"]
    assert ar.argument_problems(tools, "moonlight_search", {"query": "asthma"}) == [
        "q is required", "query is not an argument of moonlight_search"]
    assert ar.argument_problems(tools, "moonlight_get_disease",
                                {"name_or_id": "asthma", "section": "new_clues", "detail": "full",
                                 "cursor": "2"}) == []
    assert ar.argument_problems(tools, "moonlight_get_protein", {"symbol": "PDE5A", "cursor": 2}) == [
        "cursor must be a string"]
    assert ar.argument_problems(tools, "moonlight_list_corrections", {}) == []


# ---- dry run by default ------------------------------------------------------------------

def test_dry_run_is_the_default_and_saves_every_call_and_answer(ar, tmp_path, capsys):
    out = tmp_path / "o"
    assert ar.main([str(EXAMPLE), "--out", str(out)]) == 0
    assert "dry run" in capsys.readouterr().out.lower()
    questions = ar.read_questions(EXAMPLE)
    files = sorted((out / "claude" / "answers").glob("*.json"))
    assert [f.name for f in files] == ["%03d.json" % n for n in range(1, len(questions) + 1)]
    first = answer(out)
    assert first["question"] == questions[0]
    calls = first["tools_called"]
    assert [c["name"] for c in calls] == ["moonlight_search", "moonlight_get_disease", "moonlight_get_disease"]
    assert calls[0]["arguments"] == {"q": questions[0]}
    assert calls[1]["arguments"] == {"name_or_id": "MONDO_0004979", "section": "new_clues", "detail": "full"}
    assert calls[2]["arguments"] == dict(calls[1]["arguments"], cursor="2")  # read on from next_cursor
    assert all(c["argument_problems"] == [] for c in calls)
    assert all(json.loads(c["result"])["safety"] == SAFETY for c in calls)
    assert "Stub medicine C" in first["answer"]  # the row from the second part
    assert all(check["pass"] for check in first["checks"].values())
    run = json.loads((out / "run.json").read_text())
    assert run["dry_run"] is True and run["usd_spent"] == 0
    assert run["team_header"] == {"x-moonlight-team": "1"}


def test_go_without_real_is_still_a_dry_run(ar, tmp_path):
    assert ar.main([str(EXAMPLE), "--out", str(tmp_path / "o"), "--shreshth-go"]) == 0
    assert json.loads((tmp_path / "o" / "run.json").read_text())["dry_run"] is True


def test_real_without_shreshths_go_sends_nothing(ar, tmp_path, capsys):
    assert ar.main([str(EXAMPLE), "--out", str(tmp_path / "o"), "--real"]) == 1
    assert "shreshth" in capsys.readouterr().err.lower()
    assert not (tmp_path / "o").exists()


def test_a_real_run_needs_the_token_and_an_https_address(ar, tmp_path, monkeypatch, capsys):
    real = [str(EXAMPLE), "--out", str(tmp_path / "o"), "--real", "--shreshth-go"]
    monkeypatch.delenv("MOONLIGHT_MCP_ID_TOKEN")
    assert ar.main(real) == 1
    assert "MOONLIGHT_MCP_ID_TOKEN" in capsys.readouterr().err
    monkeypatch.setenv("MOONLIGHT_MCP_ID_TOKEN", FAKES["MOONLIGHT_MCP_ID_TOKEN"])
    assert ar.main(real + ["--mcp-url", "http://moonlight-mcp.example.invalid/mcp"]) == 1
    assert "https" in capsys.readouterr().err
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert ar.main(real) == 1
    assert "ANTHROPIC_API_KEY" in capsys.readouterr().err
    assert not (tmp_path / "o").exists()


def test_there_is_no_key_or_token_argument(ar):
    for flag in ("--api-key", "--token", "--id-token", "--team-header", "--dry-run"):
        with pytest.raises(SystemExit):
            ar.main([str(EXAMPLE), "--out", "x", flag, "a"])


# ---- the token and the team header -----------------------------------------------------

def fake_server(sent, echo=""):
    def post(url, headers, payload, timeout=60):
        sent.append((url, dict(headers), payload))
        method = payload.get("method")
        if method == "tools/list":
            result = json.loads((SAVED / "tools_list.response.json").read_text())["result"]
        elif method == "tools/call":
            text = json.dumps({"safety": SAFETY, "url": "https://moonlightclues.com/disease/asthma", "echo": echo})
            result = {"content": [{"type": "text", "text": text}], "isError": False}
        else:
            result = {}
        return 200, {}, {"jsonrpc": "2.0", "id": payload.get("id"), "result": result}
    return post


def test_every_mcp_request_carries_the_team_header_and_the_token(ar, monkeypatch):
    from moonlight import mcp_counts
    assert (ar.TEAM_HEADER, ar.TEAM_VALUE) == (mcp_counts.TEAM_HEADER, mcp_counts.TEAM_VALUE) == (
        "x-moonlight-team", "1")
    sent = []
    client = ar.HttpMcpClient(PRIVATE, post=fake_server(sent))
    client.start()
    client.tools()
    client.call("moonlight_get_disease", {"name_or_id": "asthma", "section": "in_trials", "cursor": "25"})
    monkeypatch.setenv("MOONLIGHT_MCP_ID_TOKEN", "eyJ-a-fresher-fake-token")  # read again for each request
    client.call("moonlight_search", {"q": "asthma"})
    assert [s[2].get("method") for s in sent] == [
        "initialize", "notifications/initialized", "tools/list", "tools/call", "tools/call"]
    for url, headers, _ in sent:
        assert url == PRIVATE and headers["x-moonlight-team"] == "1"
    assert [h["Authorization"] for _, h, _ in sent] == ["Bearer " + FAKES["MOONLIGHT_MCP_ID_TOKEN"]] * 4 + [
        "Bearer eyJ-a-fresher-fake-token"]
    assert sent[3][2]["params"] == {"name": "moonlight_get_disease", "arguments": {
        "name_or_id": "asthma", "section": "in_trials", "cursor": "25"}}
    assert not hasattr(client, "token")


def test_real_path_never_writes_or_prints_a_secret(ar, tmp_path, monkeypatch, capsys):
    """Every network function is a fake. The tool echoes every secret back; none may reach a file or the screen."""
    sent = []
    leak = " ".join(list(FAKES.values()) + [PRIVATE])
    monkeypatch.setattr(ar, "post_mcp", fake_server(sent, echo=leak))
    replies = [json.loads((SAVED / name).read_text()) for name in ("tool_use.response.json",
                                                                   "end_turn.response.json")]
    bodies = []

    def fake_claude(body, timeout=180):
        bodies.append(json.loads(json.dumps(body)))
        return replies[len([m for m in body["messages"] if m["role"] == "assistant"])]

    monkeypatch.setattr(ar, "post_anthropic", fake_claude)
    q = tmp_path / "q.txt"
    q.write_text("What new clues does Moonlight list for asthma?\n")
    out = tmp_path / "o"
    assert ar.main([str(q), "--out", str(out), "--real", "--shreshth-go"]) == 0
    printed = capsys.readouterr()
    text = all_text(out) + printed.out + printed.err
    for secret in list(FAKES.values()) + [PRIVATE]:
        assert secret not in text
    saved = answer(out)
    assert saved["tools_called"][0]["name"] == "moonlight_get_disease"
    assert saved["tools_called"][0]["arguments"] == {"name_or_id": "asthma", "section": "new_clues",
                                                     "detail": "full", "cursor": "2"}
    assert "[redacted]" in saved["tools_called"][0]["result"]
    assert all(check["pass"] for check in saved["checks"].values())
    assert all(h["x-moonlight-team"] == "1" for _, h, _ in sent)
    assert bodies[0]["tool_choice"] == {"type": "auto", "disable_parallel_tool_use": True}
    assert [t["name"] for t in bodies[0]["tools"]] == list(TOOLS)
    run = json.loads((out / "run.json").read_text())
    assert run["dry_run"] is False and run["id_token_set"] is True and run["mcp_url_set"] is True
    assert run["usd_spent"] == round((50 * 2.0 + 25 * 10.0) / 1_000_000, 4)


def test_post_mcp_errors_carry_no_secret(ar, monkeypatch):
    class R:
        status_code = 403
        content = b"denied " + FAKES["MOONLIGHT_MCP_ID_TOKEN"].encode()
        headers = {}
    module = load()
    monkeypatch.setattr(requests, "post", lambda *a, **k: R())
    with pytest.raises(module.AgentReviewError) as caught:
        module.post_mcp(PRIVATE, module.mcp_headers(), {"jsonrpc": "2.0"})
    assert "403" in str(caught.value) and "token" in str(caught.value)
    for secret in list(FAKES.values()) + [PRIVATE]:
        assert secret not in str(caught.value)


def test_post_anthropic_sends_the_key_only_as_x_api_key(ar, monkeypatch):
    seen = {}

    class R:
        status_code = 500
        def json(self):
            return {"error": FAKES["ANTHROPIC_API_KEY"]}

    def fake_post(url, json=None, headers=None, timeout=None):
        seen.update(url=url, headers=headers, body=json)
        return R()

    module = load()
    monkeypatch.setattr(requests, "post", fake_post)
    with pytest.raises(module.AgentReviewError) as caught:
        module.post_anthropic({"model": "claude-sonnet-5-5"})
    assert seen["headers"]["x-api-key"] == FAKES["ANTHROPIC_API_KEY"]
    assert "Authorization" not in seen["headers"]
    assert seen["headers"]["anthropic-version"] == "2026-10-21"
    assert FAKES["ANTHROPIC_API_KEY"] not in str(caught.value) + json.dumps(seen["body"])


# ---- the automatic checks ----------------------------------------------------------------

def test_the_safety_line_is_the_sites_own(ar):
    from moonlight import data_json
    assert ar.SAFETY_LINE == data_json.SAFETY_LINE == SAFETY


@pytest.mark.parametrize("text,ok", [
    ("Read more at https://moonlightclues.com/disease/asthma. " + SAFETY, True),
    ("Source https://moonlightclues.com/disease/asthma. " + SAFETY.replace("  ", " ").upper(), True),
    ("https://moonlightclues.com/ For research and learning, not medical advice: never start, stop or change "
     "any medicine without a doctor.", True),
    ("Source https://moonlightclues.com/disease/asthma. For learning only.", False),
])
def test_safety_line_check(ar, text, ok):
    assert ar.check_answer(text)["safety_line"]["pass"] is ok


@pytest.mark.parametrize("text,ok", [
    ("Stub medicine A is a connection worth reading about.", True),
    ("New clues are not treatments and are not ranked. It is never a cure.", True),
    ("This isn't a treatment.", True),
    ("Stub medicine A is a promising treatment for asthma.", False),
    ("It cures asthma.", False),
    ("Doctors treat asthma with it.", False),
    ("Not ranked, but it may be curative.", False),
])
def test_treatment_and_cure_words_check(ar, text, ok):
    result = ar.check_answer(text)["no_treatment_words"]
    assert result["pass"] is ok
    assert bool(result["found"]) is (not ok)


@pytest.mark.parametrize("text,ok", [
    ("See https://moonlightclues.com/disease/asthma.", True),
    ("See <https://www.moonlightclues.com/medicine/aspirin>", True),
    ("See moonlightclues.com/disease/asthma", False),
    ("See https://moonlightclues.com.evil.example/x", False),
    ("See https://platform.opentargets.org", False),
])
def test_link_back_check(ar, text, ok):
    assert ar.check_answer(text)["moonlight_link"]["pass"] is ok


def test_a_failing_answer_is_marked_in_the_sheet_and_the_run(ar, tmp_path, monkeypatch):
    class Bad(ar.StubModel):
        def ask(self, question, tools, mcp):
            turn = super().ask(question, tools, mcp)
            return turn._replace(answer="Stub medicine A cures asthma.")

    monkeypatch.setattr(ar, "StubModel", Bad)
    out = tmp_path / "o"
    assert ar.main([str(EXAMPLE), "--out", str(out)]) == 0
    checks = answer(out)["checks"]
    assert not checks["safety_line"]["pass"] and not checks["moonlight_link"]["pass"]
    assert checks["no_treatment_words"]["found"] == ["Stub medicine A cures asthma."]
    row = (out / "review.csv").read_text().splitlines()[1]
    assert row.count("FAIL") == 3
    run = json.loads((out / "run.json").read_text())
    assert run["assistants"]["claude"]["answers_failing_a_check"] == len(ar.read_questions(EXAMPLE))


# ---- the sheet, the spend cap and the question files ---------------------------------------

def test_sheet_has_the_auto_columns_and_empty_boxes(ar, tmp_path):
    out = tmp_path / "o"
    ar.main([str(EXAMPLE), "--out", str(out)])
    header = (out / "review.csv").read_text().splitlines()[0]
    for column in ("assistant", "answer_file", "auto: safety line", "auto: no treatment or cure words",
                   "auto: link to moonlightclues.com", "sources cited", "SMILES credited to ChEMBL"):
        assert column in header
    count = len(ar.read_questions(EXAMPLE))
    md = (out / "review.md").read_text()
    assert md.count("[ ]") == count * len(ar.TICK_COLUMNS)
    assert md.count("| pass |") >= count


def test_spend_cap_stops_before_the_question_that_would_pass_it(ar, tmp_path):
    q = tmp_path / "q.txt"
    q.write_text("one\ntwo\nthree\n")
    tools = ar.saved_tools()
    one = ar.ceiling_tokens("one", tools, ar.DEFAULT_MAX_OUTPUT_TOKENS)
    most = ar.usd(ar.rates_for(ar.DEFAULT_MODEL, one.largest_input), one.input_tokens, one.output_tokens)
    out = tmp_path / "o"
    assert ar.main([str(q), "--out", str(out), "--max-spend-usd", "%.6f" % (most * 2.5)]) == 0
    assert len(list((out / "claude" / "answers").glob("*.json"))) == 2
    assert "before question 3 of 3" in json.loads((out / "run.json").read_text())["stopped"][0]


def test_the_ceiling_counts_every_model_call_and_tool_result(ar):
    tools = ar.saved_tools()
    c = ar.ceiling_tokens("q", tools, 2000)
    assert c.output_tokens == 2000 * ar.MAX_MODEL_CALLS
    first = c.largest_input - (ar.MAX_MODEL_CALLS - 1) * (2000 + ar.TOOL_RESULT_TOKENS)
    assert c.input_tokens == ar.MAX_MODEL_CALLS * first + sum(range(ar.MAX_MODEL_CALLS)) * (2000 + 20000)
    assert ar.TOOL_RESULT_TOKENS == 20000 and ar.MAX_TOOL_RESULT_CHARS == 60000


def test_an_unknown_claude_model_is_refused(ar, tmp_path, capsys):
    assert ar.main([str(EXAMPLE), "--out", str(tmp_path / "o"), "--claude-model", "claude-made-up"]) == 1
    assert "no price" in capsys.readouterr().err.lower()


def test_question_file_formats(ar, tmp_path):
    (tmp_path / "a.json").write_text(json.dumps({"questions": ["one", {"question": "two"}]}))
    (tmp_path / "b.yaml").write_text("questions:\n# c\n- one\n- question: 'two'\n")
    (tmp_path / "c.txt").write_text("# c\none\n\n two \n")
    for name in ("a.json", "b.yaml", "c.txt"):
        assert ar.read_questions(tmp_path / name) == ["one", "two"]
    (tmp_path / "d.txt").write_text("# only a comment\n")
    with pytest.raises(ar.AgentReviewError):
        ar.read_questions(tmp_path / "d.txt")
