"""Ticket AG6. A turnstile for MCP calls.

AG3's tools (search, disease, medicine, protein, corrections) are not on
this branch yet. Each tool puts @counted on itself. Every time someone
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

scripts/mcp_counts.py reads the lines back and adds them up by day and tool.
"""

import contextlib
import contextvars
import datetime
import functools
import inspect
import json
import logging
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

# Only the two-letter code, never the request it was read from.
_country = contextvars.ContextVar("moonlight_mcp_country", default="")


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


@contextlib.contextmanager
def from_request(source):
    """Remember this call's country until the tool returns. Only the code is kept."""
    token = _country.set(country_of(source, bare_map=True))
    try:
        yield
    finally:
        _country.reset(token)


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


def _write(tool, country, status, duration_ms, day):
    # One %s, so a stray % in a field can never be read as a format.
    # sort_keys keeps the line stable. No spaces that could hide a second line.
    line = json.dumps(
        {
            "kind": "mcp_call",
            "tool": tool,
            "country": country,
            "status": status,
            "duration_ms": duration_ms,
            "day": day,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    _log.info("%s", line)


def _finish(tool, started, status, args, kwargs):
    try:
        country = _country_from_call(args, kwargs)
        duration_ms = max(0, int(round((_now() - started) * 1000)))
        _write(tool, country, status, duration_ms, _today())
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
                status = "ok"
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
            status = "ok"
            return result
        finally:
            _finish(tool, started, status, args, kwargs)

    return wrapper


def _checked(value):
    """One of our lines, or None. A line with a query stuffed into a field is None."""
    if not isinstance(value, dict) or value.get("kind") != "mcp_call":
        return None
    tool = value.get("tool")
    day = value.get("day")
    status = value.get("status")
    country = value.get("country")
    duration = value.get("duration_ms")
    if not isinstance(tool, str) or not _TOOL_NAME.fullmatch(tool):
        return None
    if status not in ("ok", "error"):
        return None
    if not isinstance(country, str) or not (country == "" or _COUNTRY_CODE.fullmatch(country)):
        return None
    if isinstance(duration, bool) or not isinstance(duration, int) or duration < 0:
        return None
    if not isinstance(day, str) or not _DAY.fullmatch(day):
        return None
    try:
        datetime.date.fromisoformat(day)
    except ValueError:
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
        if record is None:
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
