"""Ticket D7. Is the MCP service answering?

    MCP_CHECK_URL=https://example.test/mcp python3 scripts/mcp_check.py

Opens one streamable-HTTP session, with no sign-in: JSON-RPC initialize,
the initialized notification, then tools/list. It fails if any POST answers
405, or if the tool list is empty. On a failure, when GITHUB_TOKEN and
GITHUB_REPOSITORY are set, it comments on the open issue titled
"MCP check failed (UNSIGNED)", or opens that issue.

The address, the session id and the token are never printed. The MCP
address is read from MCP_CHECK_URL (the workflow supplies the secret, or
the variable of the same name when the secret is unset).

The network is touched in two places: http_post (the MCP endpoint) and
github_request (GitHub, and only after a failure). Tests replace both.
"""

import json
import os
import re
import sys
from typing import NamedTuple
from urllib.parse import parse_qsl, urlsplit, urlunsplit

import requests

PROTOCOL_VERSION = "2025-06-18"
ISSUE_TITLE = "MCP check failed (UNSIGNED)"
TIMEOUT = 30
_VISIBLE = re.compile(r"^[\x21-\x7e]+$")


class ProbeResult(NamedTuple):
    ok: bool
    reason: str
    tool_count: int


def _without_userinfo(url: str) -> str:
    """Drop userinfo so requests cannot turn it into a Basic sign-in."""
    parts = urlsplit(url)
    hostname = parts.hostname or ""
    if ":" in hostname:
        hostname = "[%s]" % hostname
    netloc = hostname
    if parts.port is not None:
        netloc = "%s:%s" % (netloc, parts.port)
    return urlunsplit((parts.scheme, netloc, parts.path, parts.query, ""))


def http_post(url, payload, headers, timeout=TIMEOUT):
    """The one MCP call. (status, header dict, body text). No redirect, no auth."""
    answer = requests.post(
        _without_userinfo(url),
        data=json.dumps(payload).encode("utf-8"),
        headers=dict(headers),
        timeout=timeout,
        allow_redirects=False,
        auth=None,
    )
    return answer.status_code, dict(answer.headers.items()), answer.text


def github_request(method, url, body, token, timeout=TIMEOUT):
    """The one GitHub call. (status, body text)."""
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + token,
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "moonlight-mcp-check",
    }
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    answer = requests.request(method, url, headers=headers, data=data, timeout=timeout)
    return answer.status_code, answer.text


def _header(headers, name):
    for key, value in headers.items():
        if str(key).lower() == name.lower():
            return value
    return None


def _visible_token(value, limit):
    return isinstance(value, str) and 0 < len(value) <= limit and _VISIBLE.match(value) is not None


def _base_headers():
    return {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
    }


def _post(url, payload, extra):
    headers = _base_headers()
    if extra:
        headers.update(extra)
    return http_post(_without_userinfo(url), payload, headers, TIMEOUT)


def _later_headers(version, session_id):
    headers = {"MCP-Protocol-Version": version}
    if session_id:
        headers["Mcp-Session-Id"] = session_id
    return headers


def _parse_sse(body):
    messages = []
    data_lines = []

    def flush():
        if not data_lines:
            return
        raw = "\n".join(data_lines)
        data_lines.clear()
        try:
            parsed = json.loads(raw)
        except ValueError:
            return
        if isinstance(parsed, dict):
            messages.append(parsed)

    for line in body.splitlines():
        if line == "":
            flush()
            continue
        if line.startswith(":"):
            continue
        if line.startswith("data:"):
            value = line[5:]
            if value.startswith(" "):
                value = value[1:]
            data_lines.append(value)
    flush()
    return messages


def _response_message(headers, body, req_id):
    ctype = (_header(headers, "content-type") or "").lower()
    if "text/event-stream" in ctype:
        messages = _parse_sse(body)
    else:
        try:
            parsed = json.loads(body) if body else None
        except ValueError:
            messages = _parse_sse(body)
        else:
            messages = [parsed] if isinstance(parsed, dict) else []
    want = str(req_id)
    for message in messages:
        if str(message.get("id")) == want and ("result" in message or "error" in message):
            return message
    return None


def _status_failure(status):
    if status == 405:
        return "POST answered 405"
    return None


def _rpc_failure(method, message):
    err = message.get("error")
    text = ""
    if isinstance(err, dict):
        raw = err.get("message")
        if isinstance(raw, str):
            text = " ".join(raw.split())
            if len(text) > 180:
                text = text[:180]
    if text:
        return "%s failed: %s" % (method, text)
    return "%s failed" % method


def _call(url, payload, extra):
    """(failure reason or None, status, headers, body). A dead socket is 'no answer'."""
    try:
        status, headers, body = _post(url, payload, extra)
    except Exception:
        return "no answer", None, None, None
    return _status_failure(status), status, headers, body


def probe(url):
    """One session. The reason may still contain the address; main() strips it."""
    safe = _without_userinfo(url)
    failure, status, headers, body = _call(safe, {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": "moonlight-mcp-check", "version": "1"},
        },
    }, None)
    if failure:
        return ProbeResult(False, failure, 0)
    if status != 200:
        return ProbeResult(False, "POST answered %s" % status, 0)
    message = _response_message(headers, body, 1)
    if message is None:
        return ProbeResult(False, "initialize returned no result", 0)
    if message.get("error"):
        return ProbeResult(False, _rpc_failure("initialize", message), 0)
    if not isinstance(message.get("result"), dict):
        return ProbeResult(False, "initialize returned no result", 0)
    result = message["result"]
    version = result.get("protocolVersion")
    if not _visible_token(version, 64):
        version = PROTOCOL_VERSION
    session_id = _header(headers, "mcp-session-id")
    if session_id is not None:
        session_id = str(session_id).strip()
        if not session_id:
            session_id = None
        elif not _visible_token(session_id, 1024):
            return ProbeResult(False, "initialize returned a bad session id", 0)

    failure, status, _headers, _body = _call(
        safe, {"jsonrpc": "2.0", "method": "notifications/initialized"},
        _later_headers(version, session_id),
    )
    if failure:
        return ProbeResult(False, failure, 0)
    if status is None or not 200 <= status < 300:
        return ProbeResult(False, "POST answered %s" % status, 0)

    seen = set()
    cursor = None
    req_id = 2
    while True:
        params = {}
        if cursor is not None:
            params["cursor"] = cursor
        failure, status, headers, body = _call(safe, {
            "jsonrpc": "2.0",
            "id": req_id,
            "method": "tools/list",
            "params": params,
        }, _later_headers(version, session_id))
        if failure:
            return ProbeResult(False, failure, 0)
        if status != 200:
            return ProbeResult(False, "POST answered %s" % status, 0)
        message = _response_message(headers, body, req_id)
        if message is None:
            return ProbeResult(False, "tools/list returned no result", 0)
        if message.get("error"):
            return ProbeResult(False, _rpc_failure("tools/list", message), 0)
        if not isinstance(message.get("result"), dict):
            return ProbeResult(False, "tools/list returned no result", 0)
        tools = message["result"].get("tools")
        if not isinstance(tools, list):
            return ProbeResult(False, "tools/list returned no tools", 0)
        named = [
            tool for tool in tools
            if isinstance(tool, dict) and isinstance(tool.get("name"), str) and tool["name"].strip()
        ]
        if named:
            return ProbeResult(True, "", len(named))
        nxt = message["result"].get("nextCursor")
        if not _visible_token(nxt, 1024) or nxt in seen or len(seen) >= 20:
            return ProbeResult(False, "tools/list returned no tools", 0)
        seen.add(nxt)
        cursor = nxt
        req_id += 1


def redact(text, url, token=""):
    """Take the address, its secret parts, and the token out of a sentence."""
    if not text:
        return ""
    scraps = []
    if url:
        scraps.append(url)
        parts = urlsplit(url)
        if parts.username and len(parts.username) >= 4:
            scraps.append(parts.username)
        if parts.password and len(parts.password) >= 4:
            scraps.append(parts.password)
        if parts.path and len(parts.path) >= 4:
            scraps.append(parts.path)
        for _key, value in parse_qsl(parts.query, keep_blank_values=True):
            if value and len(value) >= 4:
                scraps.append(value)
    if token and len(token) >= 8:
        scraps.append(token)
    for scrap in sorted(set(scraps), key=len, reverse=True):
        text = text.replace(scrap, "[redacted]")
    return text


def _usable(url):
    if any(ch in url for ch in ("\r", "\n")):
        return False
    parts = urlsplit(url)
    return parts.scheme in ("http", "https") and bool(parts.netloc)


def _run_url(env, repo):
    server = (env.get("GITHUB_SERVER_URL") or "").rstrip("/")
    run_id = env.get("GITHUB_RUN_ID") or ""
    if (server.startswith("https://") and re.fullmatch(r"\d+", run_id)
            and re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo)):
        return "%s/%s/actions/runs/%s" % (server, repo, run_id)
    return ""


def _issue_body(env, repo, reason):
    lines = [
        "UNSIGNED",
        "",
        "The MCP uptime check could not open a session and list tools.",
        "",
        "Reason: %s" % reason,
    ]
    run = _run_url(env, repo)
    if run:
        lines.append("Run: %s" % run)
    lines.append("")
    lines.append("The address is not written here.")
    return "\n".join(lines)


def _open_issue_numbers(repo, token):
    found = []
    for page in range(1, 11):
        status, text = github_request(
            "GET",
            "https://api.github.com/repos/%s/issues?state=open&per_page=100&page=%d" % (repo, page),
            None,
            token,
        )
        if status != 200:
            raise RuntimeError("list status %s" % status)
        try:
            items = json.loads(text)
        except ValueError:
            raise RuntimeError("list was not json")
        if not isinstance(items, list):
            raise RuntimeError("list was not a list")
        for item in items:
            if not isinstance(item, dict) or "pull_request" in item:
                continue
            if item.get("title") == ISSUE_TITLE and isinstance(item.get("number"), int):
                found.append(item["number"])
        if len(items) < 100:
            break
    return sorted(found)


def file_failure(env, reason):
    """Comment on the open check issue, or open one. A short public note, or ''."""
    token = (env.get("GITHUB_TOKEN") or "").strip()
    repo = (env.get("GITHUB_REPOSITORY") or "").strip()
    if not token or not repo:
        return ""
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        return "could not file the GitHub issue"
    try:
        numbers = _open_issue_numbers(repo, token)
    except Exception:
        return "could not look for an open issue"
    body = _issue_body(env, repo, reason)
    try:
        if numbers:
            status, _text = github_request(
                "POST",
                "https://api.github.com/repos/%s/issues/%s/comments" % (repo, numbers[0]),
                {"body": body},
                token,
            )
            if status not in (200, 201):
                return "could not comment on the open issue"
            return "commented on issue %s" % numbers[0]
        status, _text = github_request(
            "POST",
            "https://api.github.com/repos/%s/issues" % repo,
            {"title": ISSUE_TITLE, "body": body},
            token,
        )
        if status != 201:
            return "could not open the GitHub issue"
        return "opened an issue"
    except Exception:
        return "could not file the GitHub issue"


def main(env):
    url = (env.get("MCP_CHECK_URL") or "").strip()
    if not url:
        result = ProbeResult(False, "MCP_CHECK_URL is not set", 0)
    elif not _usable(url):
        result = ProbeResult(False, "MCP_CHECK_URL is not an http address", 0)
    else:
        result = probe(url)
    token = (env.get("GITHUB_TOKEN") or "").strip()
    reason = redact(result.reason, url, token)
    if result.ok:
        line = "PASS: %d tools" % result.tool_count
        note = ""
    else:
        line = "FAIL: %s" % reason
        note = file_failure(env, reason)
    if note:
        print(note)
    print(line)
    path = env.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write("UNSIGNED. " + line + "\n")
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(main(os.environ))
