"""Ticket COUNT2. Client-name counting, honestly.

- The app's name is written only on mcp_session lines, never on tool-call lines.
- It is cut to a short safe form: lowercased, each run of spaces or underscores made one dash, then letters,
  digits, dot and dash, at most 40 characters. Anything else is "unknown".
- With MCP_CLIENT_NAMES_ENABLED off, every line is byte-identical to main.
- The weekly report adds sessions up by client name, outside traffic only.
- The privacy sentence says the app's name is counted once when a session opens (signed: Shreshth, 11 Dec 2026).
Made-up calls only. No network.
"""

import json
import logging
import pathlib
import subprocess
import sys
from types import SimpleNamespace

import pytest

from moonlight import mcp_counts, privacy_page

LOGGER = "moonlight.mcp_counts"
ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "mcp_counts.py"


@pytest.fixture(autouse=True)
def _off_by_default(monkeypatch):
    monkeypatch.setattr(mcp_counts, "_today", lambda: "2026-12-09")
    monkeypatch.setattr(mcp_counts, "_now", lambda: 0.0)
    monkeypatch.delenv(mcp_counts.CLIENT_NAMES_ENV, raising=False)


def _source(name, region="FR"):
    info = SimpleNamespace(name=name)
    return SimpleNamespace(headers={"x-client-region": region},
                           session=SimpleNamespace(client_params=SimpleNamespace(clientInfo=info)))


def _raw_lines(caplog):
    return [r.getMessage() for r in caplog.records if r.name == LOGGER and r.levelno == logging.INFO]


def _write_all(caplog, name="claude-ai"):
    """One session line each way, then one tool call that is handed the same source."""
    caplog.set_level(logging.INFO, logger=LOGGER)
    mcp_counts.session_opened(_source(name))
    mcp_counts.session_opened(_source(name), always_client=True)

    @mcp_counts.counted
    def moonlight_search(query, ctx):
        return {"results": [1]}

    moonlight_search("q", _source(name))
    return _raw_lines(caplog)


def test_off_every_line_is_byte_identical_to_main(caplog):
    assert _write_all(caplog) == [
        '{"country":"FR","day":"2026-12-09","kind":"mcp_session"}',
        '{"client":"unknown","country":"FR","day":"2026-12-09","kind":"mcp_session"}',
        '{"country":"FR","day":"2026-12-09","duration_ms":0,"kind":"mcp_call","status":"ok","tool":"moonlight_search"}',
    ]


def test_on_the_name_is_on_session_lines_only(monkeypatch, caplog):
    monkeypatch.setenv(mcp_counts.CLIENT_NAMES_ENV, "1")
    lines = [json.loads(line) for line in _write_all(caplog)]
    assert [line.get("client") for line in lines] == ["claude-ai", "claude-ai", None]
    assert lines[2]["kind"] == "mcp_call" and "claude-ai" not in json.dumps(lines[2])


@pytest.mark.parametrize("name,expected", [
    ("claude-ai", "claude-ai"),
    ("cursor-vscode", "cursor-vscode"),
    ("App.v2-beta", "app.v2-beta"),
    ("  claude-ai  ", "claude-ai"),
    ("Visual Studio Code", "visual-studio-code"),
    ("claude_ai", "claude-ai"),
    ("Visual   Studio__ _Code", "visual-studio-code"),   # each run is one dash
    ("a" * 40, "a" * 40),
    ("a" * 41, "unknown"),
    ("a" * 60, "unknown"),
    ("Visual Studio Code " * 3, "unknown"),             # 56 characters once made dashes: too long
    ("_leading", "unknown"),                            # becomes "-leading": must start with a letter or digit
    ("-leading-dash", "unknown"),
    (".hidden", "unknown"),
    ("name\nsecond line", "unknown"),
    ('x","kind":"mcp_call', "unknown"),
    ("café", "unknown"),
    ("", "unknown"),
    (None, "unknown"),
    (42, "unknown"),
])
def test_the_name_is_cut_to_the_short_safe_form(monkeypatch, caplog, name, expected):
    monkeypatch.setenv(mcp_counts.CLIENT_NAMES_ENV, "1")
    caplog.set_level(logging.INFO, logger=LOGGER)
    mcp_counts.session_opened(_source(name))
    assert json.loads(_raw_lines(caplog)[0])["client"] == expected


def test_reading_back_drops_a_session_line_whose_name_is_not_the_safe_form():
    good = '{"client":"claude-ai","country":"FR","day":"2026-12-09","kind":"mcp_session"}'
    spaced = '{"client":"Visual Studio Code","country":"FR","day":"2026-12-09","kind":"mcp_session"}'
    assert mcp_counts._record(good)["client"] == "claude-ai"
    assert mcp_counts._record(spaced) is None


def _session(client=None, team=False, day="2026-12-09", country="FR"):
    d = {"kind": "mcp_session", "country": country, "day": day}
    if client is not None:
        d["client"] = client
    if team:
        d["team"] = True
    return json.dumps(d)


def _week():
    return [
        _session("claude-ai"), _session("claude-ai"), _session("cursor-vscode", country="US"),
        _session("unknown"), _session(None),            # off, or written before MCPCOUNT1: unknown
        _session("claude-ai", team=True),               # the team's own: left out
        _session("claude-ai", day="2026-12-01"),        # last week: left out
        '{"kind":"mcp_call","tool":"moonlight_search","country":"FR","status":"ok","duration_ms":3,"day":"2026-12-09"}',
    ]


def test_weekly_numbers_count_outside_sessions_by_client():
    n = mcp_counts.weekly_numbers(_week(), "2026-12-10")
    assert n["clients"] == {"claude-ai": 2, "cursor-vscode": 1, "unknown": 2}
    assert n["sessions"] == {"FR": 4, "US": 1}


def test_weekly_script_prints_sessions_by_client_name(tmp_path):
    log = tmp_path / "mcp.log"
    log.write_text("\n".join(_week()) + "\n", encoding="utf-8")
    out = subprocess.run([sys.executable, "-I", str(SCRIPT), "--weekly", "2026-12-10", str(log)],
                         capture_output=True, text=True, check=True).stdout
    block = out.split("Outside sessions by client name")[1].split("\n\n")[0].splitlines()
    rows = [row.split() for row in block[1:]]
    assert rows == [["claude-ai", "2"], ["cursor-vscode", "1"], ["unknown", "2"], ["total", "5"]]


def test_weekly_script_says_none_when_there_are_no_sessions(tmp_path):
    log = tmp_path / "mcp.log"
    log.write_text("", encoding="utf-8")
    out = subprocess.run([sys.executable, "-I", str(SCRIPT), "--weekly", "2026-12-10", str(log)],
                         capture_output=True, text=True, check=True).stdout
    assert out.split("Outside sessions by client name")[1].splitlines()[1] == "   none"


def test_privacy_sentence_names_the_app_counted_once_when_a_session_opens_and_is_signed():
    text = privacy_page.AGENT_RECORDS
    for must in ("tool", "country", "whether it worked", "how long it took", "the day",
                 "opens a session", "counted once", "name"):
        assert must in text, must
    source = (ROOT / "moonlight" / "privacy_page.py").read_text(encoding="utf-8")
    row = next(row for row in source.splitlines() if row.startswith("AGENT_RECORDS ="))
    assert "UNSIGNED" not in row and "draft" not in row.lower()  # Shreshth approved it as drafted, 11:31 IST
