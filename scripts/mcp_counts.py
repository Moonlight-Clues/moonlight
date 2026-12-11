"""Ticket AG6. Add up MCP counting lines by day and tool.

Run it from anywhere:

    python3 scripts/mcp_counts.py mcp.log
    python3 scripts/mcp_counts.py < mcp.log

Each counting line is one call (moonlight/mcp_counts.py wrote it). This
adds those lines up. It prints the day, the tool and how many calls.
It does not print the words of a call: those words are not in the lines.

Ticket D8, the weekly report of the study's five numbers (outside traffic,
UTC week, Monday to Sunday; any date in the week picks it, default today):

    python3 scripts/mcp_counts.py --weekly [YYYY-MM-DD] [log-file]

Ticket COUNT2: the weekly report also adds up the outside session openings by
client name (the app's name, as moonlight/mcp_counts.py cut it to a safe form).

Read-only.
"""

import datetime
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from moonlight.mcp_counts import _today, format_table, sums, weekly_report  # noqa: E402


def main(argv):
    weekly = False
    day = None
    args = list(argv[1:])
    if args and args[0] == "--weekly":
        weekly = True
        args.pop(0)
        if args and re.fullmatch(r"\d{4}-\d{2}-\d{2}", args[0]):
            day = args.pop(0)
            try:
                datetime.date.fromisoformat(day)
            except ValueError:
                print("not a date: use YYYY-MM-DD", file=sys.stderr)
                return 2
    argv = ["mcp_counts"] + args
    if len(argv) > 2:
        print("usage: python3 scripts/mcp_counts.py [--weekly [YYYY-MM-DD]] [log-file]", file=sys.stderr)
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
    if weekly:
        print(weekly_report(text.splitlines(), day or _today()))
    else:
        print(format_table(sums(text.splitlines())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
