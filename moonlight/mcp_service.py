"""Ticket AG4. The front door of moonlight-mcp, the MCP's own Cloud Run service.

The same image as the main site (built from the same commit), started with a
different command: uvicorn moonlight.mcp_service:app. See deploy/mcp-service.yaml
and docs/MCP_SERVICE.md. The main site (moonlight.api:app) is not touched.

The public address is PUBLIC_ADDRESS (https://mcp.moonlightclues.com/mcp, MAIN 9). The
service also answers on its own run.app names. Any other host name gets 421 and the
words in WRONG_HOST.

In this order:
- GET / answers a short plain page: what this is, the five tools, the safety line
  and a link to moonlightclues.com/add (AG7b's page, live with the launch). Never counted.
- GET /version answers the build fingerprint, the same 12 characters as the main
  site's /api/version for the same commit (moonlight/version.py). Never counted.
- A browser's GET or HEAD on /mcp or /mcp/ (ticket MCPHOME1: Accept names text/html and not
  text/event-stream) answers 302 to AGENTS_PAGE, the page that explains how to connect. Never counted.
  Every other call to /mcp, an MCP client's GET with text/event-stream and every POST, is not touched by this.
- Every other call is counted: at most MAX_CALLS in WINDOW_SECONDS per client.
  One more gets HTTP 429, a Retry-After of 60 and the words in TOO_MANY, and
  the MCP is not asked anything.
- Everything else is handed to the MCP app (ticket AG3), built by INNER_APP.

Who is "one client"? As on the main site (api.py, tickets 3.4 and 3.71): one entry of
X-Forwarded-For counted from the END, the one written by a front door we trust. Earlier
entries are whatever the caller sent and are never trusted. On a run.app name that is the
last entry. On the public name it is PROXIES_IN_FRONT from the end: 1 (MAIN 9: mcp.* is
DNS only, so Google's front end alone sits in front); docs/MCP_SERVICE.md says when to change it.
No header (a laptop, a test): the direct caller. The address is only a key in memory,
never logged or stored.

The count lives in each instance's memory. The service runs at most 3
instances, so one client spread across all three could in the worst case get
3 x 60 = 180 calls a minute. That is the true ceiling per client.

No Firestore: this file imports nothing that talks to Firestore, and the MCP app reads
the files in the image. The service account has one role only, roles/artifactregistry.reader
on the image repository, and no project role; MOONLIGHT_FIRESTORE_CACHE is "0" on the service. The test checks that the Firestore library is never loaded.
"""

import collections
import html
import importlib
import json
import os
import re
import threading
import time
from typing import Deque, Dict, List, Optional

from moonlight import corrections_page, version

SERVICE_NAME = "moonlight-mcp"  # UNSIGNED: /version shows it (new visitor-readable words)
PUBLIC_HOST = "mcp.moonlightclues.com"
PUBLIC_ADDRESS = f"https://{PUBLIC_HOST}/mcp"
AGENTS_PAGE = "https://moonlightclues.com/add"  # AG7b's address; live with the launch (AGENTS_PAGE_ENABLED)
# The service's own run.app names: moonlight-mcp-<project number>.asia-south1.run.app
# and moonlight-mcp-<hash>-el.a.run.app.
RUN_APP_HOST = re.compile(r"moonlight-mcp-[a-z0-9-]+\.(?:asia-south1\.run\.app|a\.run\.app)")
# A local run (uvicorn on a laptop, gcloud run services proxy). Cloud Run never routes these names here.
LOCAL_HOSTS = ("localhost", "127.0.0.1", "[::1]", "testserver")
WRONG_HOST = "This address does not serve Moonlight's MCP."  # UNSIGNED: new visitor-readable words

MAX_CALLS = 60
WINDOW_SECONDS = 60
TOO_MANY = "Too many requests. Please wait a minute."
HOME_PATH = "/"
VERSION_PATH = "/version"
MCP_PATHS = ("/mcp", "/mcp/")

# Ticket AG3's MCP app: moonlight/mcp_server.py exposes `app` (AG3 at 6cb51f0a, review item 4).
# AG3 builds it, when the module is imported, for the host in MCP_HTTP_HOST; with its default
# (127.0.0.1) the SDK accepts localhost names alone. So INNER_HOST is set first, which turns that
# guard off (the host check here replaces it). deploy/mcp-service.yaml sets it too.
# Until AG3 is merged the module is not there, and every counted call gets 503 with NOT_BUILT.
INNER_APP = "moonlight.mcp_server:app"
INNER_HOST_SETTING = "MCP_HTTP_HOST"
INNER_HOST = "0.0.0.0"
NOT_BUILT = "The MCP tools are not in this build."  # UNSIGNED: new visitor-readable words

# Ticket AG3's five, in its order (its TOOL_NAMES, from mcp_words.json; D1).
TOOLS = ("moonlight_search", "moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein",
         "moonlight_list_corrections")

# ---- the page's words (UNSIGNED: new words, Kashish signs them before AG7 opens the address) ----
PAGE_TITLE = "Moonlight's MCP server"
PAGE_WHAT = ("This address lets an AI assistant read Moonlight through MCP, the Model Context Protocol. "
             "The assistant reads the same pages as people do on moonlightclues.com: diseases, medicines, "
             "proteins and the corrections made by hand.")
PAGE_ADDRESS = "Address for an assistant:"
PAGE_TOOLS_HEADING = "The five tools"
PAGE_TOOLS_HEADING_SIX = "The six tools"  # UNSIGNED (ticket MCPTRIALS1: only while MCP_TRIALS_TOOL_ENABLED is on)
TRIALS_TOOL = "moonlight_find_trials"
TRIALS_TOOL_SETTING = "MCP_TRIALS_TOOL_ENABLED"  # the same name as mcp_server.TRIALS_TOOL_SETTING (a test holds them equal)
PAGE_TRIALS_TOOL = "the trials recruiting for one disease."  # UNSIGNED
PAGE_TOOLS = {
    "moonlight_search": "finds pages of diseases, medicines and proteins that match the words typed.",
    "moonlight_get_disease": "one disease page, as data.",
    "moonlight_get_medicine": "one medicine page, as data.",
    "moonlight_get_protein": "one protein page, as data.",
    "moonlight_list_corrections": "every change made to the data by hand.",
}


def _trials_tool_on() -> bool:
    return os.environ.get(TRIALS_TOOL_SETTING, "").strip().lower() in ("1", "true", "on", "yes")


PAGE_MORE = "How to point an assistant here, with a link to the setup page:"
# ---- end of the page's words ----

FORWARDING_HEADER = b"x-forwarded-for"
_PROXIES_ALLOWED = range(1, 6)


def _proxies_in_front(value: Optional[str]) -> int:
    """The setting as a number: a whole number from 1 to 5, else 1 (as api.py)."""
    value = (value or "").strip()
    if re.fullmatch(r"[0-9]{1,2}", value) and int(value) in _PROXIES_ALLOWED:
        return int(value)
    return 1


# Entries written at the END of X-Forwarded-For on the public name. 1 (MAIN 9): mcp.* is DNS only,
# so Google's front end alone sits in front, and it writes the caller's address last.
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


def _header(scope, name: bytes) -> List[str]:
    return [value.decode("latin-1") for key, value in scope.get("headers") or () if key.lower() == name]


def _host(scope) -> str:
    """The host name the call was sent to, lower case, without its port."""
    values = _header(scope, b"host")
    host = values[0].strip().lower() if values else ""
    return host.rsplit(":", 1)[0] if host and not host.endswith("]") else host


def _known_host(host: str) -> bool:
    return host == PUBLIC_HOST or host in LOCAL_HOSTS or RUN_APP_HOST.fullmatch(host) is not None


def _client(scope, host: str) -> str:
    entries = [entry.strip() for value in _header(scope, FORWARDING_HEADER)
               for entry in value.split(",") if entry.strip()]
    trusted = PROXIES_IN_FRONT if host == PUBLIC_HOST else 1
    if len(entries) >= trusted:
        return entries[-trusted]
    client = scope.get("client")
    return client[0] if client else "unknown"


def _is_browser_visit(scope) -> bool:
    """Ticket MCPHOME1: a GET or HEAD on /mcp that asks for a web page and not for an event stream."""
    if scope.get("method") not in ("GET", "HEAD") or scope.get("path") not in MCP_PATHS:
        return False
    accept = ",".join(_header(scope, b"accept")).lower()
    return "text/html" in accept and "text/event-stream" not in accept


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


def home_page() -> str:
    """The plain page at /. No script, no outside file."""
    e = html.escape
    on = _trials_tool_on()
    rows = {**PAGE_TOOLS, TRIALS_TOOL: PAGE_TRIALS_TOOL} if on else PAGE_TOOLS
    tools = "\n".join(f"<li><code>{e(name)}</code>: {e(rows[name])}</li>" for name in TOOLS + ((TRIALS_TOOL,) if on else ()))
    heading = PAGE_TOOLS_HEADING_SIX if on else PAGE_TOOLS_HEADING
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(PAGE_TITLE)}</title>
<style>
body {{ font-family: system-ui, sans-serif; max-width: 40rem; margin: 2rem auto; padding: 0 1rem; line-height: 1.5; color: #1a1a2e; }}
.safety {{ border-left: 4px solid #1a1a2e; padding: 0.5rem 1rem; background: #f2f2f7; }}
code {{ background: #f2f2f7; padding: 0 0.25rem; }}
</style>
</head>
<body>
<h1>{e(PAGE_TITLE)}</h1>
<p class="safety">{e(corrections_page.SAFETY_LINE)}</p>
<p>{e(PAGE_WHAT)}</p>
<p>{e(PAGE_ADDRESS)} <code>{e(PUBLIC_ADDRESS)}</code></p>
<h2>{e(heading)}</h2>
<ul>
{tools}
</ul>
<p>{e(PAGE_MORE)} <a href="{e(AGENTS_PAGE)}">{e(AGENTS_PAGE.removeprefix("https://"))}</a></p>
</body>
</html>
"""


async def _send(send, status: int, data: bytes, content_type: bytes, extra=(), head: bool = False) -> None:
    headers = [(b"content-type", content_type), (b"content-length", str(len(data)).encode()),
               (b"x-content-type-options", b"nosniff"), *extra]
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": b"" if head else data})


async def _send_json(send, status: int, body: dict, extra=(), head: bool = False) -> None:
    await _send(send, status, json.dumps(body).encode("utf-8"), b"application/json",
                ((b"cache-control", b"no-store"), *extra), head)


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
    os.environ[INNER_HOST_SETTING] = INNER_HOST  # before AG3 builds its app on import
    try:
        module = importlib.import_module(module_name)
    except ModuleNotFoundError as missing:
        if missing.name != module_name:
            raise  # the MCP module is there but something it needs is not: fail loudly
        return _not_built
    return getattr(module, attribute)  # not there: fail loudly at start


class McpService:
    """The host check, / and /version, then the count, then the MCP app."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.inner(scope, receive, send)  # lifespan (and anything else) goes straight through
            return
        host = _host(scope)
        head = scope.get("method") == "HEAD"
        if not _known_host(host):
            await _send_json(send, 421, {"error": WRONG_HOST}, head=head)
            return
        if scope.get("method") in ("GET", "HEAD") and scope.get("path") == HOME_PATH:
            await _send(send, 200, home_page().encode("utf-8"), b"text/html; charset=utf-8",
                        ((b"cache-control", b"public, max-age=300"),
                         (b"content-security-policy", b"default-src 'none'; style-src 'unsafe-inline'")), head)
            return
        if scope.get("method") in ("GET", "HEAD") and scope.get("path") == VERSION_PATH:
            await _send_json(send, 200, {"service": SERVICE_NAME, "fingerprint": version.FINGERPRINT,
                                         "revision": version.REVISION, "paper_url": version.PAPER_URL}, head=head)
            return
        if _is_browser_visit(scope):
            await _send(send, 302, b"", b"text/plain; charset=utf-8",
                        ((b"location", AGENTS_PAGE.encode("ascii")), (b"cache-control", b"no-store")), head)
            return
        if not _allowed(_client(scope, host)):
            await _send_json(send, 429, {"error": TOO_MANY},
                             extra=((b"retry-after", str(WINDOW_SECONDS).encode()),), head=head)
            return
        await self.inner(scope, receive, send)


app = McpService(_load_inner())
