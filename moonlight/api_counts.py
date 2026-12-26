"""Ticket METER1 (MAIN 18). A turnstile for the site's data addresses.

What AG6's mcp_counts.py does for the MCP tools, for every route under /api/ and the data
.json routes (/disease/<slug>.json, /medicine/<slug>.json, /protein/<slug>.json, /search.json).
Each call writes one line to stdout:

    {"caller":"site","country":"IN","day":"2026-12-26","duration_ms":12,"kind":"api_call",
     "route":"/api/clues","status":"ok"}

- route: the route's pattern, as api.py writes it, never the filled-in address or the query.
- status: "error" for an answer of 400 or more, except 404; "empty" for a 404 (nothing at that
  address) and for a search or list that found nothing; "ok" for the rest.
- country: the two letters a front door wrote, read by mcp_counts.country_of itself.
- caller: site, claude, other-agent, ai-indexer, seo-crawler, script or other, from the request's
  own headers and the names in api_callers.json. A caller that names itself comes first, so a
  crawler that runs a page's script is never the site; a search engine's is "other". The headers are looked at and dropped: no
  user-agent, address, referrer or query is ever written, in the line or in a log.

The caller is what the request says about itself. It can be made up, so it is a count, never a
key: nothing is limited, blocked or charged here.

The .json files under /.well-known/ describe the site and hold no data; they are not counted.
A tool call on the MCP service is not counted here (mcp_counts.py counts it).

Off unless API_COUNTS_ENABLED is 1, true, on or yes. Off, every request is handed straight on.
On, the answer's own messages are passed on untouched. The lines go where the MCP lines go,
Cloud Run's log, and are deleted with it: nothing here keeps one.

scripts/api_counts.py adds the lines up by day, route and caller.
"""

import datetime
import gzip
import json
import logging
import os
import pathlib
import re
import time
import urllib.parse

from starlette.datastructures import Headers

from moonlight import mcp_counts

SETTING = "API_COUNTS_ENABLED"
KIND = "api_call"
CALLERS = ("site", "claude", "other-agent", "ai-indexer", "seo-crawler", "script", "other")
STATUSES = ("ok", "empty", "error")
CALLERS_FILE = pathlib.Path(__file__).resolve().parent / "api_callers.json"

_log = logging.getLogger(__name__)
if not any(isinstance(handler, mcp_counts._StdoutLine) for handler in _log.handlers):
    _writer = mcp_counts._StdoutLine()  # one line to stdout, as the MCP lines
    _writer.setLevel(logging.INFO)
    _writer.setFormatter(logging.Formatter("%(message)s"))
    _log.addHandler(_writer)
    _log.setLevel(logging.INFO)

# The parts of an answer that hold what was found. All empty: the call found nothing.
_FOUND_IN = {
    "/api/search": ("matches",),
    "/api/medicine-clues": ("rows",),
    "/api/protein-clues": ("rows",),
    "/api/medicine-links": ("names",),
    "/search.json": ("exact", "groups"),
}
# An answer that found nothing is short. A longer one is not opened.
_SHORT = 4096
_ROUTE = re.compile(r"(?:/[A-Za-z0-9_.{}-]+)+\Z")


def _read_callers(path=CALLERS_FILE):
    rows = json.loads(path.read_text(encoding="utf-8"))["callers"]
    for row in rows:
        if row["label"] not in CALLERS or not row["names"] or not all(row["names"]):
            raise ValueError("api_callers.json: a row needs a known label and its names.")
    return tuple((row["label"], tuple(name.lower() for name in row["names"])) for row in rows)


_NAMED = _read_callers()


def enabled() -> bool:
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def _now():
    """The counting clock, in seconds. Tests replace this."""
    return time.perf_counter()


def _today():
    """The day of the call, UTC, as YYYY-MM-DD. Tests replace this."""
    return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


def data_routes(routes):
    """(pattern, its compiled address) for every route counted here, in the app's order."""
    return [(route.path, route.path_regex) for route in routes
            if getattr(route, "path_regex", None) is not None
            and (route.path.startswith("/api/")
                 or (route.path.endswith(".json") and not route.path.startswith("/.well-known/")))]


def _host(address):
    return (urllib.parse.urlsplit(address).hostname or "").lower()


def _from_our_page(headers):
    """True when the browser says one of our own pages asked."""
    said = headers.get("sec-fetch-site", "").strip().lower()
    if said:
        return said == "same-origin"
    ours = _host("//" + headers.get("host", ""))
    return bool(ours) and _host(headers.get("referer", "")) == ours


def caller_of(headers) -> str:
    """The caller's label. Nothing else about the caller leaves this function."""
    agent = headers.get("user-agent", "").lower()
    for label, names in _NAMED:
        if any(name in agent for name in names):
            return label
    try:
        return "site" if _from_our_page(headers) else "other"
    except ValueError:  # an address that is not one
        return "other"


def _found_nothing(route, body, pressed):
    """True when a short answer's own lists are all empty. Nothing in it is kept."""
    keys = _FOUND_IN.get(route)
    if keys is None or not body:
        return False
    try:
        answer = json.loads(gzip.decompress(body) if pressed else body)
        return all(key in answer and not answer[key] for key in keys)
    except Exception:
        return False


def _status(route, code, body, pressed):
    if code == 404:
        return "empty"
    if code is None or code >= 400:
        return "error"
    return "empty" if _found_nothing(route, body, pressed) else "ok"


class ApiCounts:
    """ASGI middleware. Off, or for any other address, it hands the request straight on."""

    def __init__(self, inner, routes):
        self.inner = inner
        self._routes = routes  # called at the first counted request, when every route is there
        self._known = None

    def _pattern(self, path):
        if self._known is None:
            self._known = data_routes(self._routes())
        return next((pattern for pattern, address in self._known if address.match(path)), None)

    async def __call__(self, scope, receive, send):
        route = self._pattern(scope["path"]) if scope["type"] == "http" and enabled() else None
        if route is None:
            await self.inner(scope, receive, send)
            return
        started = _now()
        seen = {"code": None, "pressed": False, "body": b""}

        async def watched(message):
            if message["type"] == "http.response.start":
                seen["code"] = message["status"]
                seen["pressed"] = any(name.lower() == b"content-encoding" and value == b"gzip"
                                      for name, value in message.get("headers", ()))
            elif message["type"] == "http.response.body" and route in _FOUND_IN and seen["body"] is not None:
                body = seen["body"] + message.get("body", b"")  # it can come in pieces
                seen["body"] = body if len(body) <= _SHORT else None
            await send(message)

        try:
            await self.inner(scope, receive, watched)
        except BaseException:
            seen["code"] = None  # it broke, whatever had been sent
            raise
        finally:
            _write(route, scope, started, seen)


def _write(route, scope, started, seen):
    try:
        headers = Headers(scope=scope)
        record = {
            "kind": KIND,
            "route": route,
            "status": _status(route, seen["code"], seen["body"], seen["pressed"]),
            "duration_ms": max(0, int(round((_now() - started) * 1000))),
            "country": mcp_counts.country_of(headers, bare_map=True),
            "day": _today(),
            "caller": caller_of(headers),
        }
        _log.info("%s", json.dumps(record, sort_keys=True, separators=(",", ":")))
    except Exception:
        # A fixed sentence. The call's words, and the reason, stay out of the log.
        _log.warning("api count was not written")


# ---------------------------------------------------------------- adding the lines up

def log_lines(text):
    """The log's lines. Also opens a Cloud Logging JSON export (one list, or one entry a line)."""
    try:
        whole = json.loads(text)
    except ValueError:
        whole = None
    rows = whole if isinstance(whole, list) else text.splitlines()
    lines = []
    for row in rows:
        entry = row
        if isinstance(row, str):
            try:
                entry = json.loads(row)
            except ValueError:
                entry = None
        if isinstance(entry, dict) and isinstance(entry.get("jsonPayload"), dict):
            lines.append(json.dumps(entry["jsonPayload"]))
        elif isinstance(entry, dict) and isinstance(entry.get("textPayload"), str):
            lines.append(entry["textPayload"])
        elif isinstance(row, str):
            lines.append(row)
    return lines


def _record(line):
    """One of our lines, or None. A line with anything else stuffed into a field is None."""
    start = line.find("{")
    if start < 0:
        return None
    try:
        value, _ = json.JSONDecoder().raw_decode(line, start)
    except ValueError:
        return None
    if (value.get("kind") == KIND and value.get("caller") in CALLERS and value.get("status") in STATUSES
            and mcp_counts._day_ok(value.get("day")) and isinstance(value.get("route"), str)
            and _ROUTE.match(value["route"])):
        return value
    return None


def sums(lines):
    """{day: {(route, caller): calls}}. Every call counts, whatever its status."""
    days = {}
    for line in lines:
        record = _record(line)
        if record is not None:
            day = days.setdefault(record["day"], {})
            key = (record["route"], record["caller"])
            day[key] = day.get(key, 0) + 1
    return days


def _day_rows(days, day, total):
    """(name, caller, calls, change) for one day, then its total. A thing asked for the day before and
    not today is a row with 0. With no line at all from the day before, the change is "n/a"."""
    today = days.get(day)
    if today is None:
        return []
    before = days.get((datetime.date.fromisoformat(day) - datetime.timedelta(days=1)).isoformat())

    def row(key, calls, was):
        return key + (calls, "n/a" if before is None else f"{calls - was:+d}" if calls != was else "0")

    rows = [row(key, today.get(key, 0), (before or {}).get(key, 0)) for key in sorted(set(today) | set(before or {}))]
    return rows + [row(total, sum(today.values()), sum((before or {}).values()))]


def daily_summary(lines):
    """The daily table as plain text: the data addresses, then the MCP totals of mcp_counts.sums."""
    api, mcp = sums(lines), {}
    for day, tool, calls in mcp_counts.sums(lines):
        mcp.setdefault(day, {})[("MCP " + tool, "-")] = calls
    shape = "{:<12}{:<36}{:<13}{:>9}{:>10}"
    out = ["Calls by day (UTC), address pattern and caller. Change: from the day before "
           "(n/a: no lines from that day).",
           shape.format("day", "route or tool", "caller", "calls", "change")]
    for day in sorted(set(api) | set(mcp)):
        for row in (_day_rows(api, day, ("all data addresses", "all"))
                    + _day_rows(mcp, day, ("all MCP tools", "-"))):
            out.append(shape.format(day, *row))
    return "\n".join(out)
