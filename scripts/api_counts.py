"""Ticket METER1. Add up the data addresses' counting lines by day, route and caller.

Run it from anywhere, on one log or on both services' logs at once:

    python3 scripts/api_counts.py moonlight.log moonlight-mcp.log
    python3 scripts/api_counts.py < moonlight.log

moonlight/api_counts.py wrote the lines. The MCP calls in the same logs are added up beside them,
by scripts/mcp_counts.py's own sums. Each row ends with the change from the day before. A log can be
the plain lines or Cloud Logging's JSON export. Plain text out. Read-only.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from moonlight.api_counts import daily_summary, log_lines  # noqa: E402


def main(argv):
    lines = []
    try:
        if len(argv) == 1:
            lines = log_lines(sys.stdin.read())
        for name in argv[1:]:
            lines += log_lines(pathlib.Path(name).read_text(encoding="utf-8", errors="replace"))
    except OSError as error:
        print(f"could not read the log: {error.strerror}: {error.filename}", file=sys.stderr)
        return 2
    print(daily_summary(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
