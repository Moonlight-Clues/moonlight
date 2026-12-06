"""Ticket D12. The release run of the agent review.

One command, rerun at each release. It sends the saved prompts to at least two
assistants (Claude and Gemini), each calling Moonlight's private MCP server over
HTTP with the team-traffic header on every request, and writes one file per
answer plus one review sheet. It builds on ticket AG5H (agent_review.py).

    python3 scripts/agent_review_release.py --out DIR

That is a DRY RUN: stub assistants, stub server, no network, no spend. A real
run needs both --real and --shreshth-go (no spend before Shreshth's go):

    python3 scripts/agent_review_release.py --out DIR --real --shreshth-go \
        --mcp-url https://PRIVATE-SERVER/mcp --gemini-model NAME \
        --gemini-usd-per-mtok-in X --gemini-usd-per-mtok-out Y

Settings (from the environment or arguments; none is ever printed or saved):
  ANTHROPIC_API_KEY, GEMINI_API_KEY   the assistants' keys. Gemini's header is
                                      sent only when the variable is set.
  MOONLIGHT_MCP_TOKEN                 bearer token for the private server, if any.
  MOONLIGHT_MCP_URL                   the private server's address (or --mcp-url).
  MOONLIGHT_TEAM_HEADER               "Name: value" (or --team-header). The
                                      value is treated as a secret.

Prompts: scripts/agent_review_release_prompts.txt, six PLACEHOLDERS until MAIN
writes the real 30 (EXPECTED_PROMPTS). Any file shape agent_review.py reads works.

Output in DIR: claude/answers/001.json ..., gemini/answers/001.json ...,
review.csv, review.md (one row per answer per assistant, boxes empty), run.json.
"""

import argparse
import csv
import json
import os
import pathlib
import sys
from typing import List, Optional, Sequence, Tuple

import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agent_review  # noqa: E402  (ticket AG5H)

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_PROMPTS = ROOT / "scripts" / "agent_review_release_prompts.txt"
EXPECTED_PROMPTS = 30
ASSISTANTS = ("claude", "gemini")
# Not named anywhere in the repo. Change it with --team-header; see the PR.
DEFAULT_TEAM_HEADER = "X-Team-Traffic: 1"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"
SECRET_ENV = ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "MOONLIGHT_MCP_TOKEN")
TWO = "Run at least two assistants (claude and gemini). Nothing was sent."
NEED_GO = ("A real run waits for Shreshth's go. Add --shreshth-go only after he says so. "
           "Nothing was sent and nothing was spent.")


class Header:
    def __init__(self, name: str, value: str) -> None:
        self.name, self.value = name, value


def parse_team_header(text: str) -> Header:
    name, sep, value = (text or "").partition(":")
    name, value = name.strip(), value.strip()
    if not sep or not name or not value:
        raise agent_review.AgentReviewError('The team header must look like "Name: value".')
    return Header(name, value)


def _secrets() -> list:
    values = [os.environ.get(n) or "" for n in SECRET_ENV]
    return [v.strip() for v in values if len(v.strip()) >= 8]


_ACTIVE: list = []


def scrub(text) -> str:
    text = agent_review.scrub(text)
    for secret in _ACTIVE + _secrets():
        text = text.replace(secret, "[redacted]")
    return text


def scrub_obj(value):
    if isinstance(value, str):
        return scrub(value)
    if isinstance(value, list):
        return [scrub_obj(v) for v in value]
    if isinstance(value, dict):
        return {k: scrub_obj(v) for k, v in value.items()}
    return value


# ---- the private server over HTTP -------------------------------------------

def post_mcp(url: str, headers: dict, payload: dict, timeout: float = 60) -> Tuple[int, dict, dict]:
    """The one network function for the private server. Returns (status, headers, JSON-RPC reply)."""
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=timeout)
    except requests.RequestException:
        raise agent_review.AgentReviewError("The private MCP server did not answer.") from None
    if response.status_code == 202 or not response.content:
        return response.status_code, dict(response.headers), {}
    if response.status_code != 200:
        raise agent_review.AgentReviewError(
            "The private MCP server answered HTTP %s." % response.status_code)
    if "text/event-stream" in response.headers.get("content-type", ""):
        for line in response.text.splitlines():
            if line.startswith("data:"):
                try:
                    return 200, dict(response.headers), json.loads(line[5:])
                except ValueError:
                    break
        raise agent_review.AgentReviewError("The private MCP server sent a stream this program cannot read.")
    try:
        return 200, dict(response.headers), response.json()
    except ValueError:
        raise agent_review.AgentReviewError("The private MCP server did not answer with JSON.") from None


class HttpMcpClient:
    """Streamable-HTTP MCP client. The team header goes on every request."""

    def __init__(self, url: str, team: Header, post=None) -> None:
        self.url, self.team = url, team
        self._post = post
        self._id = 1
        self._session = None
        self.calls: List[dict] = []

    def _headers(self) -> dict:
        headers = {"Content-Type": "application/json",
                   "Accept": "application/json, text/event-stream",
                   self.team.name: self.team.value}
        token = (os.environ.get("MOONLIGHT_MCP_TOKEN") or "").strip()
        if token:
            headers["Authorization"] = "Bearer " + token
        if self._session:
            headers["Mcp-Session-Id"] = self._session
        return headers

    def _send(self, payload: dict) -> dict:
        post = self._post or post_mcp
        _, got, body = post(self.url, self._headers(), payload, 60)
        sid = {k.lower(): v for k, v in (got or {}).items()}.get("mcp-session-id")
        if sid:
            self._session = sid
        return body or {}

    def _request(self, method: str, params: dict) -> dict:
        message_id, self._id = self._id, self._id + 1
        body = self._send({"jsonrpc": "2.0", "id": message_id, "method": method, "params": params})
        if "error" in body:
            raise agent_review.AgentReviewError(
                "The private MCP server returned an error for %s." % method)
        result = body.get("result")
        return result if isinstance(result, dict) else {}

    def start(self) -> None:
        self._request("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                     "clientInfo": {"name": "moonlight-agent-review", "version": "d12"}})
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def tools(self) -> list:
        tools = self._request("tools/list", {}).get("tools") or []
        if not isinstance(tools, list):
            raise agent_review.AgentReviewError("The private MCP server listed tools in an unexpected shape.")
        return tools

    def call(self, name: str, arguments: dict) -> str:
        arguments = dict(arguments or {})
        self.calls.append({"name": name, "arguments": arguments})
        return agent_review.content_text(
            self._request("tools/call", {"name": name, "arguments": arguments}))

    def close(self) -> None:
        pass


class StubTeamMcp(agent_review.StubMcpClient):
    """Dry-run server. Nothing goes out; the header is recorded as a name only."""

    def __init__(self, team: Header) -> None:
        super().__init__()
        self.would_send = {team.name: "[value hidden]"}


# ---- Gemini over REST -------------------------------------------------------

def post_gemini(model: str, body: dict, timeout: float = 120) -> dict:
    """The one network function for Gemini. The key header only when GEMINI_API_KEY is set."""
    headers = {"content-type": "application/json"}
    key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if key:
        headers["x-goog-api-key"] = key
    try:
        response = requests.post(GEMINI_URL % model, json=body, headers=headers, timeout=timeout)
    except requests.RequestException:
        raise agent_review.AgentReviewError("Gemini did not answer. No result was saved.") from None
    if response.status_code != 200:
        raise agent_review.AgentReviewError("Gemini answered HTTP %s. No result was saved." % response.status_code)
    try:
        data = response.json()
    except ValueError:
        raise agent_review.AgentReviewError("Gemini answered, but not with JSON.") from None
    return data if isinstance(data, dict) else {}


def _gemini_schema(node):
    """The part of JSON Schema Gemini accepts, with upper-case type names."""
    if not isinstance(node, dict):
        return node
    out = {}
    for key in ("type", "description", "required", "enum"):
        if key in node:
            out[key] = node[key]
    if isinstance(out.get("type"), str):
        out["type"] = out["type"].upper()
    if isinstance(node.get("properties"), dict):
        out["properties"] = {k: _gemini_schema(v) for k, v in node["properties"].items()}
    if isinstance(node.get("items"), dict):
        out["items"] = _gemini_schema(node["items"])
    return out


def ask_gemini(question: str, tools: Sequence[dict], mcp, model: str, max_output_tokens: int):
    decls = []
    for tool in tools:
        decl = {"name": tool["name"], "description": tool.get("description") or tool["name"]}
        schema = _gemini_schema(tool.get("inputSchema") or {})
        if schema.get("properties"):
            decl["parameters"] = schema
        decls.append(decl)
    contents = [{"role": "user", "parts": [{"text": question}]}]
    called, tokens_in, tokens_out, text = [], 0, 0, ""
    for index in range(agent_review.MAX_MODEL_CALLS):
        data = post_gemini(model, {
            "systemInstruction": {"parts": [{"text": agent_review.SYSTEM}]},
            "contents": contents,
            "tools": [{"functionDeclarations": decls}],
            "generationConfig": {"maxOutputTokens": max_output_tokens},
        })
        usage = data.get("usageMetadata") or {}
        tokens_in += int(usage.get("promptTokenCount") or 0)
        tokens_out += int(usage.get("candidatesTokenCount") or 0)
        cands = data.get("candidates") or []
        content = (cands[0].get("content") if cands else None) or {"role": "model", "parts": []}
        parts = content.get("parts") or []
        text = "".join(p.get("text") or "" for p in parts if isinstance(p, dict))
        uses = [p["functionCall"] for p in parts if isinstance(p, dict) and p.get("functionCall")]
        if not uses or index == agent_review.MAX_MODEL_CALLS - 1:
            if uses:
                text = (text + "\nStopped: the tool-round limit was reached.").strip()
            return agent_review.TurnResult(text, called, tokens_in, tokens_out)
        contents.append({"role": "model", "parts": parts})
        replies = []
        for use in uses:
            args = use.get("args") if isinstance(use.get("args"), dict) else {}
            called.append({"name": use.get("name") or "", "arguments": dict(args)})
            out = agent_review.clip_tool_result(str(mcp.call(use.get("name") or "", args)))
            replies.append({"functionResponse": {"name": use.get("name") or "",
                                                 "response": {"result": out}}})
        contents.append({"role": "user", "parts": replies})
    return agent_review.TurnResult(text, called, tokens_in, tokens_out)


# ---- the run ----------------------------------------------------------------

def _usd(est, rate_in: float, rate_out: float) -> float:
    return (est.input_tokens * rate_in + est.output_tokens * rate_out) / 1_000_000


def run(args) -> Tuple[int, str]:
    err = agent_review.AgentReviewError
    assistants = [a.strip() for a in args.assistants.split(",") if a.strip()]
    if len(set(assistants)) < 2 or any(a not in ASSISTANTS for a in assistants):
        raise err(TWO)
    team = parse_team_header(args.team_header)
    _ACTIVE[:] = [team.value] if len(team.value) >= 8 else []
    real = args.real
    if real and not args.shreshth_go:
        raise err(NEED_GO)
    if real:
        if "gemini" in assistants and not (args.gemini_model and args.gemini_usd_per_mtok_in is not None
                                           and args.gemini_usd_per_mtok_out is not None):
            raise err("Gemini needs --gemini-model (checked against its model list) and "
                      "--gemini-usd-per-mtok-in and -out, so the spend cap can be checked. Nothing was sent.")
        if not (os.environ.get("ANTHROPIC_API_KEY") or "").strip():
            raise err("Set ANTHROPIC_API_KEY in the environment. Nothing was sent.")
        if not args.mcp_url:
            raise err("A real run needs the private server's address (--mcp-url). Nothing was sent.")
    questions = agent_review.read_questions(args.prompts)
    rates = {"claude": agent_review.rates_for(args.claude_model, 0),
             "gemini": (args.gemini_usd_per_mtok_in or 0.0, args.gemini_usd_per_mtok_out or 0.0)}
    out = pathlib.Path(args.out)
    rows, per_assistant, stopped = [], {}, None
    for assistant in assistants:
        mcp = HttpMcpClient(args.mcp_url, team) if real else StubTeamMcp(team)
        answers = out / assistant / "answers"
        answers.mkdir(parents=True, exist_ok=True)
        for old in answers.glob("*.json"):
            old.unlink()
        model = args.claude_model if assistant == "claude" else (args.gemini_model or "gemini-dry-run")
        spent, ran = 0.0, 0
        try:
            mcp.start()
            tools = mcp.tools()
            for question in questions:
                est = agent_review.estimate_question(args.claude_model, question, tools, args.max_output_tokens)
                cost = _usd(est, *rates[assistant])
                if spent + cost > args.max_spend_usd + 1e-9:
                    stopped = "%s: spend cap" % assistant
                    break
                if not real:
                    turn = agent_review.StubModel(mcp).ask(question, tools, est)
                elif assistant == "claude":
                    turn = agent_review.ask_claude(question, tools, mcp, model, args.max_output_tokens)
                else:
                    turn = ask_gemini(question, tools, mcp, model, args.max_output_tokens)
                spent += cost
                ran += 1
                payload = scrub_obj({"assistant": assistant, "model": model, "question": question,
                                     "tools_called": turn.tools_called, "answer": turn.answer})
                (answers / ("%03d.json" % ran)).write_text(
                    json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                rows.append((assistant, ran, question))
        finally:
            mcp.close()
        per_assistant[assistant] = {"model": model, "questions_run": ran,
                                    "estimated_usd": round(spent, 4) if real else 0}
    note = ("PLACEHOLDER prompts: %d of %d. " % (len(questions), EXPECTED_PROMPTS)
            if len(questions) != EXPECTED_PROMPTS else "")
    message = ("%s%s%d answers from %d assistants. Team header %s %s on every server request.%s" % (
        "Dry run (no model API call, no spend). " if not real else "", note, len(rows), len(assistants),
        team.name, "would be sent" if not real else "sent", (" Stopped: %s." % stopped) if stopped else ""))
    _write_sheet(out, rows, message)
    (out / "run.json").write_text(scrub(json.dumps({
        "dry_run": not real, "assistants": per_assistant, "prompts_run": len(questions),
        "prompts_expected": EXPECTED_PROMPTS, "team_header_name": team.name,
        "team_header_sent_on_every_request": True,
        "mcp_url_set": bool(args.mcp_url), "max_spend_usd_per_assistant": args.max_spend_usd,
        "estimated_usd_spent": round(sum(a["estimated_usd"] for a in per_assistant.values()), 4),
        "stopped": stopped, "message": message}, indent=2)) + "\n", encoding="utf-8")
    return 0, message.strip()


def _write_sheet(out: pathlib.Path, rows: list, message: str) -> None:
    ticks = agent_review.TICK_COLUMNS
    columns = ("assistant", "number", "question", "answer_file") + ticks
    table = []
    for a, n, q in rows:
        row = dict(zip(columns, (a, str(n), q, "%s/answers/%03d.json" % (a, n))))
        row.update({t: "" for t in ticks})
        table.append(row)
    with (out / "review.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(columns))
        writer.writeheader()
        writer.writerows(table)
    (out / "review.csv").write_text(scrub((out / "review.csv").read_text(encoding="utf-8")), encoding="utf-8")
    lines = ["# Agent review (release run)", "", message, "",
             "Tick a box when the row passes. An empty box is waiting for a person.", "",
             "| " + " | ".join(columns) + " |", "| " + " | ".join("---" for _ in columns) + " |"]
    for row in table:
        cells = [agent_review._markdown_cell(row[c]) for c in columns[:4]] + ["[ ]"] * len(ticks)
        lines.append("| " + " | ".join(cells) + " |")
    (out / "review.md").write_text(scrub("\n".join(lines) + "\n"), encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Release run of the agent review (ticket D12). Dry run unless --real --shreshth-go.")
    p.add_argument("prompts", nargs="?", type=pathlib.Path, default=DEFAULT_PROMPTS)
    p.add_argument("--out", type=pathlib.Path, required=True)
    p.add_argument("--assistants", default=",".join(ASSISTANTS))
    p.add_argument("--mcp-url", default=os.environ.get("MOONLIGHT_MCP_URL"))
    p.add_argument("--team-header", default=os.environ.get("MOONLIGHT_TEAM_HEADER") or DEFAULT_TEAM_HEADER)
    p.add_argument("--real", action="store_true", help="Call the models and the private server. Needs --shreshth-go.")
    p.add_argument("--shreshth-go", action="store_true", help="Say only after Shreshth gives the go.")
    p.add_argument("--max-spend-usd", type=float, default=agent_review.DEFAULT_MAX_SPEND_USD,
                   help="Cap for each assistant. Default 2.")
    p.add_argument("--max-output-tokens", type=int, default=agent_review.DEFAULT_MAX_OUTPUT_TOKENS)
    p.add_argument("--claude-model", default=agent_review.DEFAULT_MODEL)
    p.add_argument("--gemini-model", default=None, help="No default: check the name against Gemini's model list.")
    p.add_argument("--gemini-usd-per-mtok-in", type=float, default=None)
    p.add_argument("--gemini-usd-per-mtok-out", type=float, default=None)
    return p


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        code, message = run(args)
    except agent_review.AgentReviewError as error:
        print(scrub(str(error)), file=sys.stderr)
        return 1
    print(scrub(message))
    return code


if __name__ == "__main__":
    sys.exit(main())
