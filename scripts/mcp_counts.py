"""Ticket AG6. Add up MCP counting lines by day and tool.

Run it from anywhere:

    python3 scripts/mcp_counts.py mcp.log
    python3 scripts/mcp_counts.py < mcp.log

Each counting line is one call (moonlight/mcp_counts.py wrote it). This
adds those lines up. It prints the day, the tool and how many calls.
It does not print the words of a call: those words are not in the lines.

Read-only.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from moonlight.mcp_counts import format_table, sums  # noqa: E402


def main(argv):
    if len(argv) > 2:
        print("usage: python3 scripts/mcp_counts.py [log-file]", file=sys.stderr)
        return 2
    try:
        if len(argv) == 2:
            text = pathlib.Path(argv[1]).read_text(encoding="utf-8", errors="replace")
        else:
            text = sys.stdin.read()
    except OSError as error:
        name = argv[1] if len(argv) == 2 else ""
        print(f"could not read the log: {error.strerror}: {name}", file=sys.stderr)
        return 2
    print(format_table(sums(text.splitlines())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
