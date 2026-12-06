"""Ticket AG6. Counting MCP calls.

Each call writes one line: the tool, the country (a two-letter code a front
door already worked out, the way Umami does), the status and the duration.
The words of the call are never written. A small script adds the lines up
by day and tool.

The tools here are fakes. AG3's real tools are not on this branch.
No network.
"""

import asyncio
import json
import logging
import subprocess
import sys
from types import SimpleNamespace

import pytest

from moonlight import mcp_counts

SECRET = "fragile-x-secret-query-9f3c"
IP = "203.0.113.77"
SCRIPT = __import__("pathlib").Path(__file__).resolve().parent.parent / "scripts" / "mcp_counts.py"


class Request:
    """A stand-in for the request AG3's server would be holding."""

    def __init__(self, headers):
        self.headers = dict(headers)


class Context:
    """A stand-in for FastMCP's Context: request_context.request.headers."""

    def __init__(self, headers):
        self.request_context = SimpleNamespace(request=Request(headers))


def _all_text(caplog):
    parts = []
    for record in caplog.records:
        parts.append(record.name)
        parts.append(record.getMessage())
        parts.append(repr(record.args))
        parts.append(repr(record.exc_info))
        parts.append(repr(getattr(record, "exc_text", None)))
        for key, value in record.__dict__.items():
            parts.append(str(key))
            parts.append(repr(value))
    return "\n".join(parts)


def _ours(caplog):
    return [r for r in caplog.records if r.name == "moonlight.mcp_counts"]


def _line(caplog):
    found = _ours(caplog)
    assert len(found) == 1, [r.getMessage() for r in found]
    message = found[0].getMessage()
    assert "\n" not in message
    assert message.startswith("{") and message.endswith("}")
    loaded = json.loads(message)
    assert set(loaded) == {"kind", "tool", "country", "status", "duration_ms", "day"}
    assert loaded["kind"] == "mcp_call"
    assert isinstance(loaded["duration_ms"], int) and loaded["duration_ms"] >= 0
    assert loaded["status"] in ("ok", "error")
    assert loaded["country"] == "" or len(loaded["country"]) == 2
    return found[0], loaded


@pytest.fixture
def day(monkeypatch):
    monkeypatch.setattr(mcp_counts, "_today", lambda: "2026-12-06")


def test_one_call_logs_the_tool_the_country_the_status_and_the_duration(caplog, day, monkeypatch):
    """The ticket's line: tool, country, status, duration. Nothing else."""

    class Clock:
        def __init__(self):
            self.now = 10.0

        def __call__(self):
            return self.now

    clock = Clock()
    monkeypatch.setattr(mcp_counts, "_now", clock)

    @mcp_counts.counted
    def search(query, ctx):
        clock.now += 0.25
        return "page for " + query

    with caplog.at_level(logging.DEBUG):
        result = search(SECRET, Context({"x-client-region": "us"}))

    assert result == "page for " + SECRET
    record, line = _line(caplog)
    assert line == {
        "kind": "mcp_call", "tool": "search", "country": "US",
        "status": "ok", "duration_ms": 250, "day": "2026-12-06",
    }
    assert record.exc_info is None
    assert SECRET not in _all_text(caplog)
    assert IP not in _all_text(caplog)


def test_no_argument_text_reaches_the_logs(caplog, day):
    """A query, a return value, an error message, a header and an address stay out."""

    @mcp_counts.counted
    def medicine(query, note=None, request=None):
        if note == "break":
            raise RuntimeError("no page for " + query)
        return {"echo": query, "note": note}

    headers = {
        "x-forwarded-for": IP + ", " + SECRET,
        "cf-ipcountry": "IN\n" + SECRET,
        "x-unrelated": SECRET,
        "user-agent": SECRET,
    }
    with caplog.at_level(logging.DEBUG):
        result = medicine(SECRET, note=SECRET, request=Request(headers))
        with pytest.raises(RuntimeError, match=SECRET):
            medicine(SECRET, note="break", request=Request({"cf-ipcountry": SECRET}))

    assert result["echo"] == SECRET
    assert SECRET not in _all_text(caplog)
    assert IP not in _all_text(caplog)
    assert "no page for" not in _all_text(caplog)
    lines = [_line_from(r) for r in _ours(caplog)]
    assert [item["status"] for item in lines] == ["ok", "error"]
    assert [item["country"] for item in lines] == ["", ""]
    assert [item["tool"] for item in lines] == ["medicine", "medicine"]
    for record in _ours(caplog):
        assert record.exc_info is None


def _line_from(record):
    return json.loads(record.getMessage())


def test_a_real_country_code_is_kept_and_a_sentence_is_not(caplog, day):
    @mcp_counts.counted
    def corrections(query, ctx):
        return query

    with caplog.at_level(logging.DEBUG):
        corrections(SECRET, Context({
            "x-client-region": "United States",
            "cf-ipcountry": " fr ",
        }))
    _, line = _line(caplog)
    assert line["country"] == "FR"
    assert "United States" not in _all_text(caplog)
    assert SECRET not in _all_text(caplog)


@pytest.mark.parametrize("header", ["cf-ipcountry", "x-vercel-ip-country", "x-client-region"])
def test_country_comes_from_the_headers_umami_uses_or_googles_region(header, caplog, day):
    @mcp_counts.counted
    def search(query, ctx):
        return "ok"

    with caplog.at_level(logging.DEBUG):
        search(SECRET, Context({header: "se"}))
    _, line = _line(caplog)
    assert line["country"] == "SE"
    assert line["tool"] == "search"
    assert SECRET not in _all_text(caplog)


def test_googles_region_wins_when_several_headers_are_set(caplog, day):
    """On Moonlight the front door is Google's. Its country wins over the others."""

    @mcp_counts.counted
    def disease(query, ctx):
        return query

    with caplog.at_level(logging.DEBUG):
        disease(SECRET, Context({
            "x-vercel-ip-country": "IT",
            "cf-ipcountry": "FR",
            "x-client-region": "DE",
        }))
    _, line = _line(caplog)
    assert line["country"] == "DE"
    assert SECRET not in _all_text(caplog)


def test_the_country_can_come_from_the_call_around_the_tool(caplog, day):
    """A tool that only takes the query still gets a country when the server says so."""

    @mcp_counts.counted
    def protein(query):
        return query

    assert protein.__name__ == "protein"
    with caplog.at_level(logging.DEBUG):
        with mcp_counts.from_request(Request({"x-client-region": "JP"})):
            with mcp_counts.from_request({"cf-ipcountry": "BR"}):
                assert protein(SECRET) == SECRET
            assert protein("again") == "again"
        assert protein("after") == "after"
    lines = [_line_from(r) for r in _ours(caplog)]
    assert [item["country"] for item in lines] == ["BR", "JP", ""]
    assert SECRET not in _all_text(caplog)


def test_a_failed_call_still_records_the_country_and_raises(caplog, day):
    @mcp_counts.counted
    def search(query):
        raise RuntimeError("no page for " + query)

    with caplog.at_level(logging.DEBUG):
        with pytest.raises(RuntimeError, match=SECRET):
            with mcp_counts.from_request({"x-vercel-ip-country": "ie"}):
                search(SECRET)
        # the country from the failed call must not stick to the next one.
        # a lambda's name is not a tool name: the line says unknown and still hides the query.
        plain = mcp_counts.counted(lambda query: query)
        assert plain(SECRET) == SECRET

    lines = [_line_from(r) for r in _ours(caplog)]
    assert lines[0]["status"] == "error"
    assert lines[0]["country"] == "IE"
    assert lines[0]["tool"] == "search"
    assert lines[1]["country"] == ""
    assert lines[1]["tool"] == "unknown"
    assert lines[1]["status"] == "ok"
    assert SECRET not in _all_text(caplog)
    assert "no page for" not in _all_text(caplog)


def test_an_async_tool_is_counted_the_same_way(caplog, day):
    @mcp_counts.counted
    async def protein(query):
        return "shape of " + query

    with caplog.at_level(logging.DEBUG):
        with mcp_counts.from_request(Request({"x-vercel-ip-country": "ca"})):
            result = asyncio.run(protein(SECRET))
    assert result == "shape of " + SECRET
    _, line = _line(caplog)
    assert line["tool"] == "protein" and line["country"] == "CA" and line["status"] == "ok"
    assert SECRET not in _all_text(caplog)


def test_the_line_is_written_out_and_the_query_is_not(capsys, day):
    """The line has to leave the process. A log record nobody prints is not a count."""

    @mcp_counts.counted
    def search(query):
        return query

    with mcp_counts.from_request({"cf-ipcountry": "NO"}):
        assert search(SECRET) == SECRET
    out = capsys.readouterr().out
    assert SECRET not in out
    assert out.count("\n") == 1
    line = json.loads(out.strip())
    assert line["tool"] == "search" and line["country"] == "NO" and line["status"] == "ok"
    assert set(line) == {"kind", "tool", "country", "status", "duration_ms", "day"}


def test_a_backwards_clock_does_not_write_a_negative_duration(caplog, monkeypatch, day):
    class Clock:
        def __init__(self):
            self.now = 5.0

        def __call__(self):
            self.now -= 1.0
            return self.now

    monkeypatch.setattr(mcp_counts, "_now", Clock())

    @mcp_counts.counted
    def search(query):
        return "ok"

    with caplog.at_level(logging.DEBUG):
        search(SECRET)
    _, line = _line(caplog)
    assert line["duration_ms"] == 0
    assert SECRET not in _all_text(caplog)


def test_the_script_adds_the_lines_up_by_day_and_tool(tmp_path):
    def row(day, tool, status="ok", **extra):
        record = {
            "kind": "mcp_call", "tool": tool, "country": "US", "status": status,
            "duration_ms": 4, "day": day,
        }
        record.update(extra)
        return json.dumps(record)

    lines = [
        "INFO:moonlight.mcp_counts:" + row("2026-12-06", "search"),
        row("2026-12-06", "search", status="error"),
        row("2026-12-06", "disease"),
        row("2026-12-07", "corrections"),
        row("2026-12-06", "search"),
        "someone typed " + SECRET,
        row("2026-12-06", SECRET),  # a tool name that is really a query is not one of our lines
        row("2026-12-06", "protein", country=SECRET),
        "not json at all",
        "",
    ]
    assert mcp_counts.sums(lines) == [
        ("2026-12-06", "disease", 1),
        ("2026-12-06", "search", 3),
        ("2026-12-07", "corrections", 1),
    ]

    log = tmp_path / "mcp.log"
    log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    done = subprocess.run(
        [sys.executable, str(SCRIPT), str(log)],
        capture_output=True, text=True, check=False,
    )
    assert done.returncode == 0, done.stderr
    assert SECRET not in done.stdout
    assert SECRET not in done.stderr
    assert [line.split() for line in done.stdout.splitlines()] == [
        ["day", "tool", "calls"],
        ["2026-12-06", "disease", "1"],
        ["2026-12-06", "search", "3"],
        ["2026-12-07", "corrections", "1"],
    ]


def test_the_script_tells_you_when_the_file_is_missing(tmp_path):
    missing = tmp_path / "no-such.log"
    done = subprocess.run(
        [sys.executable, str(SCRIPT), str(missing)],
        capture_output=True, text=True, check=False,
    )
    assert done.returncode == 2
    assert SECRET not in done.stderr
    assert "no-such.log" in done.stderr
