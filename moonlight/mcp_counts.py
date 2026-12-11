"""Ticket AG6. A turnstile for MCP calls.

AG3's tools (moonlight_search, moonlight_get_disease, moonlight_get_medicine,
moonlight_get_protein, moonlight_list_corrections). Each tool puts @counted on itself. Every time someone
walks through, one line is written: which tool, which country, whether
the call finished, and how long it took. The words they asked with are
not written down. Not the query, not an address, not an error's sentence.

The country is the same kind of fact Umami keeps. Umami's own server sees
the caller's address and works out the country, and Moonlight never does
that lookup itself (DECISIONS, 28 Nov, D6: the country picker does not
look visitors up; 4 Dec: Umami is what works the country out). So this
module reads only a two-letter code a front door has already written:

- x-client-region: Google's load balancer variable {client_region}
  (US, FR, ...). This is the one Moonlight's own front door would set.
- cf-ipcountry: the header Umami reads when Cloudflare is in front.
- x-vercel-ip-country: the header Umami reads when Vercel is in front.

The first one that is exactly two letters wins. Anything else (a sentence,
a query, an address) is ignored, so it cannot reach the line.

AG3 can use it in either of two ways. A tool that is handed FastMCP's
Context (or any object with request headers) is enough on its own:

    @mcp.tool()
    @counted
    def search(query: str, ctx: Context):
        ...

A tool that only takes the query still counts, and the server names the
country for that one call:

    with from_request(request):
        search(query)

Ticket D8 adds to this:

- A session opening is counted too (session_opened): one line with the
  country and the day. No tool, no words.
- A call that returned nothing is "empty", apart from "ok" and "error".
- The team's own traffic is flagged. The D12 review kit sends the header
  named by TEAM_HEADER with the value TEAM_VALUE. Any other value, or no
  header, is outside traffic. The flag only counts. It grants nothing and
  skips no limit.
- The client's name is written only when MCP_CLIENT_NAMES_ENABLED is set
  (off until Kashish signs), and only on session lines.
- weekly_report() adds up the study's five numbers, outside traffic only.
  Ticket COUNT2: and the outside session openings by client name (no name is "unknown").

scripts/mcp_counts.py reads the lines back and adds them up by day and tool,
or, with --weekly, prints the weekly report.
"""

import contextlib
import contextvars
import datetime
import functools
import inspect
import json
import logging
import os
import re
import sys
import time

_log = logging.getLogger(__name__)


class _StdoutLine(logging.Handler):
    """Write the counting line to stdout as it is, one line.

    The app's other logs are warnings. Without its own writer, an info line
    would stay inside the logging machinery and Cloud Run would never see it.
    The stream is looked up at the moment of writing, so a test can capture it.
    """

    def emit(self, record):
        try:
            sys.stdout.write(self.format(record) + "\n")
            sys.stdout.flush()
        except Exception:
            # A failed write stops there. The line is never sent anywhere else.
            return


def _install_writer():
    if any(isinstance(handler, _StdoutLine) for handler in _log.handlers):
        return
    handler = _StdoutLine()
    handler.setLevel(logging.INFO)
    handler.setFormatter(logging.Formatter("%(message)s"))
    _log.addHandler(handler)
    _log.setLevel(logging.INFO)


_install_writer()

# Google's country first: it is our front door. Then the two headers Umami reads.
_COUNTRY_HEADERS = ("x-client-region", "cf-ipcountry", "x-vercel-ip-country")
_TOOL_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}\Z")
_COUNTRY_CODE = re.compile(r"[A-Z]{2}\Z")
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}\Z")

# The review kit's flag. D12 imports these two; it never types the name itself.
# A counting flag only: it grants nothing and skips no limit.
TEAM_HEADER = "x-moonlight-team"
TEAM_VALUE = "1"

# The client's name is recorded only when this variable is set. Off until Kashish signs.
CLIENT_NAMES_ENV = "MCP_CLIENT_NAMES_ENABLED"
# Ticket COUNT2: the short safe form. Letters, digits, dot and dash, at most 40 characters, starting with a
# letter or digit, checked after lowercasing and making each run of spaces or underscores one dash.
# Anything else (a sentence, a second line, a long name) is "unknown".
_CLIENT_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9.-]{0,39}\Z", re.ASCII)
# Before that rule: lowercase, and each run of spaces or underscores becomes one dash.
_SPACES = re.compile(r"[ _]+")

# The five tools whose calls the weekly report adds up.
SEARCH_TOOL = "moonlight_search"
FOLLOW_TOOLS = ("moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein")

_STATUSES = ("ok", "error", "empty")

# Only the two-letter code, never the request it was read from.
_country = contextvars.ContextVar("moonlight_mcp_country", default="")
_team = contextvars.ContextVar("moonlight_mcp_team", default=False)


def _real_now():
    return time.perf_counter()


def _now():
    """The counting clock, in seconds. Tests replace this."""
    return _real_now()


def _today():
    """The day of the call, UTC, as YYYY-MM-DD. Tests replace this."""
    return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


def _tool_name(name):
    if isinstance(name, str) and _TOOL_NAME.fullmatch(name):
        return name
    return "unknown"


def _two_letters(value):
    """A country code, or "" when the header is not exactly two letters."""
    if not isinstance(value, str):
        return ""
    value = value.strip().upper()
    if _COUNTRY_CODE.fullmatch(value):
        return value
    return ""


def _is_header_map(value):
    if value is None or isinstance(value, (str, bytes, bytearray, list, tuple)):
        return False
    return callable(getattr(value, "get", None)) and callable(getattr(value, "items", None))


def _header_get(headers, name):
    """One header's text, or "". Never raises, and never reads any other header."""
    try:
        direct = headers.get(name)
    except Exception:
        direct = None
    if isinstance(direct, str) and direct.strip():
        return direct
    try:
        pairs = list(headers.items())
    except Exception:
        return ""
    for key, value in pairs:
        if isinstance(key, str) and key.lower() == name and isinstance(value, str) and value.strip():
            return value
    return ""


def _header_map(source, bare_map):
    """The headers on a request or a FastMCP Context, or None.

    A plain dict that is just an argument is not headers. bare_map is only
    for from_request, which is handed the request or the headers on purpose.
    """
    try:
        if source is None or isinstance(source, (str, bytes, bytearray, int, float, bool)):
            return None
        headers = getattr(source, "headers", None)
        if _is_header_map(headers):
            return headers
        request_context = getattr(source, "request_context", None)
        if request_context is not None and request_context is not source:
            found = _header_map(getattr(request_context, "request", None), False)
            if found is not None:
                return found
        request = getattr(source, "request", None)
        if request is not None and request is not source:
            found = _header_map(request, False)
            if found is not None:
                return found
        if bare_map and _is_header_map(source):
            return source
    except Exception:
        return None
    return None


def country_of(source, bare_map=False):
    """The call's country code, or "" when the front door did not give one."""
    headers = _header_map(source, bare_map)
    if headers is None:
        return ""
    for name in _COUNTRY_HEADERS:
        code = _two_letters(_header_get(headers, name))
        if code:
            return code
    return ""


def team_of(source, bare_map=False):
    """True only when the review kit's header is there with exactly TEAM_VALUE."""
    headers = _header_map(source, bare_map)
    if headers is None:
        return False
    return _header_get(headers, TEAM_HEADER).strip() == TEAM_VALUE


def client_names_enabled():
    return os.environ.get(CLIENT_NAMES_ENV, "").strip().lower() in ("1", "true", "yes", "on")


def _client_name(source):
    """The MCP client's name from its opening handshake, or "unknown".

    Read only from session.client_params.clientInfo.name. Ticket COUNT2: lowercased, each run of
    spaces or underscores made one dash ("Visual Studio Code" -> "visual-studio-code"), then kept
    only when it is a short plain name. Anything else becomes "unknown".
    """
    try:
        name = source.session.client_params.clientInfo.name
    except Exception:
        return "unknown"
    if not isinstance(name, str):
        return "unknown"
    name = _SPACES.sub("-", name.strip().lower())
    if _CLIENT_NAME.fullmatch(name):
        return name
    return "unknown"


@contextlib.contextmanager
def from_request(source):
    """Remember this call's country and team flag until the tool returns."""
    tokens = (
        _country.set(country_of(source, bare_map=True)),
        _team.set(team_of(source, bare_map=True)),
    )
    try:
        yield
    finally:
        _country.reset(tokens[0])
        _team.reset(tokens[1])


def _country_from_call(args, kwargs):
    for value in args:
        code = country_of(value)
        if code:
            return code
    for value in kwargs.values():
        code = country_of(value)
        if code:
            return code
    return _country.get()


def _team_from_call(args, kwargs):
    for value in list(args) + list(kwargs.values()):
        if team_of(value):
            return True
    return _team.get()


def _found_nothing(result):
    """True when a tool handed back no answer: None, or an empty list, text or map.

    A map holding an empty "results" list also counts. Only emptiness is
    looked at. Nothing in the result is read or kept.
    """
    try:
        if result is None:
            return True
        if isinstance(result, dict) and "results" in result and not result["results"]:
            return True
        if isinstance(result, (str, bytes, list, tuple, set, dict)) and len(result) == 0:
            return True
    except Exception:
        return False
    return False


def _write(tool, country, status, duration_ms, day, team=False):
    # One %s, so a stray % in a field can never be read as a format.
    # sort_keys keeps the line stable. No spaces that could hide a second line.
    record = {
        "kind": "mcp_call",
        "tool": tool,
        "country": country,
        "status": status,
        "duration_ms": duration_ms,
        "day": day,
    }
    if team:
        # Only team lines carry the flag, so outside lines stay as AG6 wrote them.
        record["team"] = True
    line = json.dumps(record, sort_keys=True, separators=(",", ":"))
    _log.info("%s", line)


def session_opened(source=None, always_client=False):
    """Count one MCP session opening. Writes country, day, team flag; no words.

    The client's name is added only when MCP_CLIENT_NAMES_ENABLED is set. With always_client
    (ticket MCPCOUNT1, an initialize call) the line always has a client field: the name when the
    switch is on, "unknown" when it is off.
    """
    try:
        record = {
            "kind": "mcp_session",
            "country": country_of(source, bare_map=True) or _country.get(),
            "day": _today(),
        }
        if team_of(source, bare_map=True) or _team.get():
            record["team"] = True
        if client_names_enabled():
            record["client"] = _client_name(source)
        elif always_client:
            record["client"] = "unknown"
        _log.info("%s", json.dumps(record, sort_keys=True, separators=(",", ":")))
    except Exception:
        _log.warning("mcp count was not written")


def _finish(tool, started, status, args, kwargs):
    try:
        country = _country_from_call(args, kwargs)
        team = _team_from_call(args, kwargs)
        duration_ms = max(0, int(round((_now() - started) * 1000)))
        _write(tool, country, status, duration_ms, _today(), team)
    except Exception:
        # A fixed sentence. The call's words, and the reason, stay out of the log.
        _log.warning("mcp count was not written")


def counted(fn):
    """Wrap one tool so each call writes one counting line. Arguments are never written."""
    tool = _tool_name(getattr(fn, "__name__", ""))

    if inspect.iscoroutinefunction(fn):

        @functools.wraps(fn)
        async def async_wrapper(*args, **kwargs):
            started = _now()
            status = "error"
            try:
                result = await fn(*args, **kwargs)
                status = "empty" if _found_nothing(result) else "ok"
                return result
            finally:
                _finish(tool, started, status, args, kwargs)

        return async_wrapper

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        started = _now()
        status = "error"
        try:
            result = fn(*args, **kwargs)
            status = "empty" if _found_nothing(result) else "ok"
            return result
        finally:
            _finish(tool, started, status, args, kwargs)

    return wrapper


def _day_ok(day):
    if not isinstance(day, str) or not _DAY.fullmatch(day):
        return False
    try:
        datetime.date.fromisoformat(day)
    except ValueError:
        return False
    return True


def _country_ok(country):
    return isinstance(country, str) and (country == "" or bool(_COUNTRY_CODE.fullmatch(country)))


def _checked(value):
    """One of our lines, or None. A line with a query stuffed into a field is None."""
    if not isinstance(value, dict):
        return None
    kind = value.get("kind")
    if kind not in ("mcp_call", "mcp_session"):
        return None
    if not _day_ok(value.get("day")) or not _country_ok(value.get("country")):
        return None
    # Lines written before D8 have no team flag: they count as outside traffic.
    if not isinstance(value.get("team", False), bool):
        return None
    if kind == "mcp_session":
        client = value.get("client")
        if client is not None and not (client == "unknown" or (isinstance(client, str) and _CLIENT_NAME.fullmatch(client))):
            return None
        return value
    tool = value.get("tool")
    duration = value.get("duration_ms")
    if not isinstance(tool, str) or not _TOOL_NAME.fullmatch(tool):
        return None
    if value.get("status") not in _STATUSES:
        return None
    if isinstance(duration, bool) or not isinstance(duration, int) or duration < 0:
        return None
    return value


def _record(line):
    if not isinstance(line, str) or "{" not in line:
        return None
    decoder = json.JSONDecoder()
    start = 0
    while True:
        start = line.find("{", start)
        if start < 0:
            return None
        try:
            value, end = decoder.raw_decode(line, start)
        except json.JSONDecodeError:
            start += 1
            continue
        checked = _checked(value)
        if checked is not None:
            return checked
        start = end if end > start else start + 1


def sums(lines):
    """(day, tool, calls) for every day and tool in the lines, day then A to Z.

    A call that failed still counts: it happened. Lines that are not counting
    lines are skipped, and nothing from them is returned.
    """
    counts = {}
    for line in lines:
        record = _record(line)
        if record is None or record["kind"] != "mcp_call":
            continue
        key = (record["day"], record["tool"])
        counts[key] = counts.get(key, 0) + 1
    return [(day, tool, counts[(day, tool)]) for day, tool in sorted(counts)]


def format_table(rows):
    """The counts as a small table. Only the day, the tool and the number."""
    lines = ["{:<12}{:<14}{:>5}".format("day", "tool", "calls")]
    for day, tool, calls in rows:
        lines.append("{:<12}{:<14}{:>5}".format(day, tool, calls))
    return "\n".join(lines)


def week_of(day):
    """(Monday, Sunday) of the UTC week holding this date, as YYYY-MM-DD strings."""
    d = datetime.date.fromisoformat(day)
    monday = d - datetime.timedelta(days=d.weekday())
    return monday.isoformat(), (monday + datetime.timedelta(days=6)).isoformat()


def weekly_numbers(lines, day):
    """The study's numbers for the UTC week holding `day`. Outside traffic only."""
    first, last = week_of(day)
    sessions, clients, tools = {}, {}, {}
    ok = failed = empty = 0
    for line in lines:
        record = _record(line)
        if record is None or record.get("team", False) or not (first <= record["day"] <= last):
            continue
        if record["kind"] == "mcp_session":
            sessions[record["country"]] = sessions.get(record["country"], 0) + 1
            client = record.get("client") or "unknown"
            clients[client] = clients.get(client, 0) + 1
            continue
        tools[record["tool"]] = tools.get(record["tool"], 0) + 1
        if record["status"] == "ok":
            ok += 1
        elif record["status"] == "error":
            failed += 1
        else:
            empty += 1
    calls = ok + failed + empty
    searches = tools.get(SEARCH_TOOL, 0)
    follows = sum(tools.get(name, 0) for name in FOLLOW_TOOLS)
    return {
        "first": first,
        "last": last,
        "sessions": sessions,
        "clients": clients,
        "tools": tools,
        "follow_through": (follows / searches) if searches else None,
        "clean_share": (ok / calls) if calls else None,
        "ok": ok,
        "failed": failed,
        "empty": empty,
        "calls": calls,
    }


def weekly_report(lines, day):
    """The weekly report as text. Internal only; never published."""
    n = weekly_numbers(lines, day)
    out = [
        f"Moonlight MCP weekly report, {n['first']} to {n['last']} (UTC). Outside traffic only.",
        "Internal only. Never published.",
        "",
        "1. Outside sessions (session openings, by country)",
    ]
    if n["sessions"]:
        for country in sorted(n["sessions"]):
            out.append("   {:<8}{:>5}".format(country or "unknown", n["sessions"][country]))
        out.append("   {:<8}{:>5}".format("total", sum(n["sessions"].values())))
    else:
        out.append("   none")
    # Ticket COUNT2. The same outside sessions, by the name the app gave itself.
    out += ["", "   Outside sessions by client name (\"unknown\": none given, or names switched off)"]
    if n["clients"]:
        for client in sorted(n["clients"]):
            out.append("   {:<40}{:>5}".format(client, n["clients"][client]))
        out.append("   {:<40}{:>5}".format("total", sum(n["clients"].values())))
    else:
        out.append("   none")
    out += ["", "2. Tool calls by tool"]
    names = list(dict.fromkeys((SEARCH_TOOL,) + FOLLOW_TOOLS + tuple(sorted(n["tools"]))))
    for name in names:
        out.append("   {:<24}{:>5}".format(name, n["tools"].get(name, 0)))
    follow = n["follow_through"]
    out += [
        "",
        "3. Follow-through (disease + medicine + protein calls, divided by search calls)",
        "   " + ("none" if follow is None else f"{follow:.2f}"),
        "",
        "4. Clean-answer share (full answers divided by all calls)",
        "   " + ("none" if n["clean_share"] is None else f"{n['clean_share'] * 100:.1f}% ({n['ok']} of {n['calls']})"),
        f"   failed calls: {n['failed']}",
        f"   found nothing: {n['empty']}",
        "",
        "5. Accounts that used a tool",
        "   ________  From Claude\u2019s directory dashboard; not counted here",
    ]
    return "\n".join(out)
