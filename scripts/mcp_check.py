"""Ticket D7. Is the MCP service answering?

    MCP_CHECK_URL=https://example.test/mcp python3 scripts/mcp_check.py

Opens one streamable-HTTP session, with no sign-in: JSON-RPC initialize,
the initialized notification, then tools/list. It fails if any POST answers
405, or if the tool list is empty. On a failure it prints one line and
exits non-zero, so the scheduled run fails and GitHub tells the workflow's
owner privately. It opens no issue and writes no comment.

The address and the session id are never printed. The MCP
address is read from MCP_CHECK_URL (the workflow supplies the secret, or
the variable of the same name when the secret is unset).

The network is touched in one place: http_post (the MCP endpoint). Tests
replace it.
"""

import json
import os
import re
import sys
from typing import NamedTuple
from urllib.parse import parse_qsl, urlsplit, urlunsplit

import requests

PROTOCOL_VERSION = "2025-06-18"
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


def redact(text, url):
    """Take the address and its secret parts out of a sentence."""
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
    for scrap in sorted(set(scraps), key=len, reverse=True):
        text = text.replace(scrap, "[redacted]")
    return text


def _usable(url):
    if any(ch in url for ch in ("\r", "\n")):
        return False
    parts = urlsplit(url)
    return parts.scheme in ("http", "https") and bool(parts.netloc)


def main(env):
    url = (env.get("MCP_CHECK_URL") or "").strip()
    if not url:
        result = ProbeResult(False, "MCP_CHECK_URL is not set", 0)
    elif not _usable(url):
        result = ProbeResult(False, "MCP_CHECK_URL is not an http address", 0)
    else:
        result = probe(url)
    reason = redact(result.reason, url)
    if result.ok:
        line = "PASS: %d tools" % result.tool_count
    else:
        line = "FAIL: %s" % reason
    print(line)
    path = env.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(main(os.environ))
