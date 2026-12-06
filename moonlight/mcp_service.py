"""Ticket AG4. The front door of moonlight-mcp, the MCP's own Cloud Run service.

The same image as the main site (built from the same commit), started with a
different command: uvicorn moonlight.mcp_service:app. See deploy/mcp-service.yaml
and docs/MCP_SERVICE.md. The main site (moonlight.api:app) is not touched.

This file does three things and no more:
- GET /version answers the build fingerprint, the same 12 characters as the main
  site's /api/version for the same commit (moonlight/version.py). Never counted.
- Every other call is counted: at most MAX_CALLS in WINDOW_SECONDS per client.
  One more gets HTTP 429, a Retry-After of 60 and the words in TOO_MANY, and
  the MCP is not asked anything.
- Everything else is handed to the MCP app (ticket AG3), named in INNER_APP.

Who is "one client"? As on the main site (api.py, tickets 3.4 and 3.71): the
entry PROXIES_IN_FRONT from the END of X-Forwarded-For, the one Google's front
door wrote. Earlier entries are whatever the caller sent and are never trusted.
No header (a laptop, a test): the direct caller. The address is only a key in
memory, never logged or stored.

The count lives in each instance's memory. The service runs at most 3
instances, so one client spread across all three could in the worst case get
3 x 60 calls a minute. That is the ceiling, not the rule.

No Firestore: this file imports nothing that talks to Firestore (not api.py,
cache.py or reports.py). The test checks the imports, the service account has
no roles, and MOONLIGHT_FIRESTORE_CACHE is "0" on the service.
"""

import collections
import importlib
import json
import os
import re
import threading
import time
from typing import Deque, Dict, List, Optional

from moonlight import version

SERVICE_NAME = "moonlight-mcp"
MAX_CALLS = 60
WINDOW_SECONDS = 60
TOO_MANY = "Too many requests. Please wait a minute."
VERSION_PATH = "/version"

# Ticket AG3's MCP app, as "module:attribute". Until AG3 is merged the module is
# not there, and every call (after the count) gets 503 with NOT_BUILT.
INNER_APP = "moonlight.mcp_server:app"
NOT_BUILT = "The MCP tools are not in this build."

FORWARDING_HEADER = b"x-forwarded-for"
_PROXIES_ALLOWED = range(1, 6)


def _proxies_in_front(value: Optional[str]) -> int:
    """The setting as a number: a whole number from 1 to 5, else 1 (as api.py)."""
    value = (value or "").strip()
    if re.fullmatch(r"[0-9]{1,2}", value) and int(value) in _PROXIES_ALLOWED:
        return int(value)
    return 1


PROXIES_IN_FRONT = _proxies_in_front(os.environ.get("PROXIES_IN_FRONT"))

# The client -> the times of its counted calls in the last minute, oldest first.
_calls: Dict[str, Deque[float]] = {}
_calls_lock = threading.Lock()
_swept_at = 0.0


def _now() -> float:
    """The counter's clock, in seconds. Tests replace this."""
    return time.monotonic()


def forget_clients() -> None:
    """Throw every count away."""
    global _swept_at
    with _calls_lock:
        _calls.clear()
        _swept_at = 0.0


def _client(scope) -> str:
    entries: List[str] = [
        entry.strip()
        for name, value in scope.get("headers") or ()
        if name.lower() == FORWARDING_HEADER
        for entry in value.decode("latin-1").split(",")
        if entry.strip()
    ]
    if len(entries) >= PROXIES_IN_FRONT:
        return entries[-PROXIES_IN_FRONT]
    client = scope.get("client")
    return client[0] if client else "unknown"


def _allowed(client: str) -> bool:
    """Count this call for the client, or say False if it already has MAX_CALLS this minute."""
    global _swept_at
    now = _now()
    with _calls_lock:
        if now - _swept_at >= WINDOW_SECONDS:  # throw away notepads nobody wrote on for a minute
            for key in [k for k, times in _calls.items() if not times or now - times[-1] >= WINDOW_SECONDS]:
                del _calls[key]
            _swept_at = now
        times = _calls.setdefault(client, collections.deque())
        while times and now - times[0] >= WINDOW_SECONDS:
            times.popleft()
        if len(times) >= MAX_CALLS:
            return False
        times.append(now)
        return True


async def _send_json(send, status: int, body: dict, extra=()) -> None:
    data = json.dumps(body).encode("utf-8")
    headers = [(b"content-type", b"application/json"), (b"content-length", str(len(data)).encode()),
               (b"cache-control", b"no-store"), *extra]
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": data})


async def _not_built(scope, receive, send) -> None:
    """Stands in for the MCP app until ticket AG3 is in the build."""
    if scope["type"] == "lifespan":
        while True:
            message = await receive()
            if message["type"] == "lifespan.startup":
                await send({"type": "lifespan.startup.complete"})
            elif message["type"] == "lifespan.shutdown":
                await send({"type": "lifespan.shutdown.complete"})
                return
    elif scope["type"] == "http":
        await _send_json(send, 503, {"error": NOT_BUILT})


def _load_inner(name: str = INNER_APP):
    module_name, _, attribute = name.partition(":")
    try:
        module = importlib.import_module(module_name)
    except ModuleNotFoundError as missing:
        if missing.name != module_name:
            raise  # the MCP module is there but something it needs is not: fail loudly
        return _not_built
    return getattr(module, attribute)


class McpService:
    """/version, then the count, then the MCP app."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.inner(scope, receive, send)  # lifespan (and anything else) goes straight through
            return
        if scope.get("path") == VERSION_PATH and scope.get("method") in ("GET", "HEAD"):
            await _send_json(send, 200, {"service": SERVICE_NAME, "fingerprint": version.FINGERPRINT,
                                         "revision": version.REVISION, "paper_url": version.PAPER_URL})
            return
        if not _allowed(_client(scope)):
            await _send_json(send, 429, {"error": TOO_MANY}, extra=((b"retry-after", str(WINDOW_SECONDS).encode()),))
            return
        await self.inner(scope, receive, send)


app = McpService(_load_inner())
