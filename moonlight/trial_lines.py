"""Ticket INT1 (MAIN 17, 26 Dec 2026). Why a trial stopped, and its sponsor, on a disease page's trial rows.

Disease pages only. The words are signed by Shreshth, 26 Dec 2026 (words.json).

Where the two facts come from, both in moonlight/trials.sqlite:
    the sponsor   the register's lead sponsor, as stored (studies.register_facts), never cut
    the reason    Open Targets' own sorting of the register's words into groups (trialStopReasonCategories), in the
                  stop_reasons table scripts/build_trials.py writes. The register's own words are never stored.
                  A trials file built before INT1 has no such table: the sponsor shows and no reason does.

A reason shows only on a row whose status is "Stopped early", "Paused" or "Withdrawn before starting", only for a
group in PHRASES that is not in NOT_DRAWN, and not for a trial and group on the hand list
moonlight/stop_reason_hidden.json. Groups keep the order Open Targets sent them in, which is A to Z: it is not a ranking.

The Recruiting now rows get the sponsor too. They come from the same trials file, but only the script draws them.

web/index.html is frozen, so it is not touched. As label_line_page does (ticket SAFE8), a page that has a line to show
gets it in its own copy of the script, and the lines themselves in one JSON block, because the script draws the cards
again from /api/clues, whose answer does not change. Every other page is byte for byte what it was.
"""

import datetime
import functools
import html
import json
import pathlib
import re
from typing import Dict, FrozenSet, List, Optional, Sequence, Tuple

SPONSOR = "Sponsor: {name}"
REASON = "Reason:"
REASONS = "Reasons:"
SORTED_BY = "Sorted by Open Targets' program."
READ_MORE = "Read more in the register"
# Open Targets' group -> the signed phrase. Invalid_Reason, Uncategorised and No_Context are left out on purpose, and
# a group that is not here shows nothing.
PHRASES = {
    "Safety_Sideeffects": "Safety or side effects",
    "Negative": "The trial's results did not support continuing",
    "Insufficient_Enrollment": "Too few people joined",
    "Business_Administrative": "A business or sponsor decision",
    "Study_Design": "A problem with the study's design",
    "Logistics_Resources": "A lack of staff, supplies or sites",
    "Another_Study": "Replaced by another study",
    "Study_Staff_Moved": "The study team moved",
    "Covid19": "The Covid-19 pandemic",
    "Regulatory": "A regulator's decision",
}
# Ticket INT1 v3 (MAIN 17): "Negative" shows nothing for now. Nobody has read that group's trials against the register's
# words yet. It returns after the read in ticket INT1N; its signed phrase stays above and in words.json.
NOT_DRAWN = frozenset({"Negative"})

STOPPED = frozenset({"Stopped early", "Paused", "Withdrawn before starting"})  # ctgov.STATUS_WORDS' own words
BOXES = ("being_studied", "more_in_trials", "new_in_trials")  # a page's cards that draw trial rows
SHOWN = 3  # trial rows a card draws, as disease_page._shown_studies

HIDDEN_FILE = pathlib.Path(__file__).with_name("stop_reason_hidden.json")
HIDDEN_KEYS = {"nct_id", "group", "reason", "source", "date"}
_NCT = re.compile(r"NCT\d{8}")

# NCT number -> (the sponsor's line, the reason lines: "Reason:" then each phrase; or none)
Lines = Dict[str, Tuple[str, Tuple[str, ...]]]


# ------------------------------------------------------------------ the hand list

def _read_hidden() -> list:
    """The one place stop_reason_hidden.json is read. Tests replace this."""
    return json.loads(HIDDEN_FILE.read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=1)
def hidden() -> FrozenSet[Tuple[str, str]]:
    """The (trial, group) pairs not shown; the trial's other groups stay. A row holds exactly nct_id, group (Open
    Targets' name, one of PHRASES), reason (why it is hidden), source (an https link) and date (a real day). A row
    written another way, or the same trial and group twice, raises ValueError."""
    rows = _read_hidden()
    if not isinstance(rows, list):
        raise ValueError("stop_reason_hidden.json must hold a list.")
    found = set()
    for row in rows:
        if (not isinstance(row, dict) or set(row) != HIDDEN_KEYS
                or not all(isinstance(value, str) and value.strip() for value in row.values())
                or not _NCT.fullmatch(row["nct_id"]) or row["group"] not in PHRASES
                or not row["source"].startswith("https://")):
            raise ValueError(f"A stop_reason_hidden.json row is not written as agreed: {row!r}")
        datetime.date.fromisoformat(row["date"])  # ValueError if not a real day
        pair = (row["nct_id"], row["group"])
        if pair in found:
            raise ValueError(f"stop_reason_hidden.json names a trial and group twice: {row!r}")
        found.add(pair)
    return frozenset(found)


# ------------------------------------------------------------------ the lines

def reason_lines(nct_id: str, status: Optional[str], groups: Sequence[str]) -> Tuple[str, ...]:
    """"Reason:" (or "Reasons:") and each phrase, or nothing."""
    if status not in STOPPED:
        return ()
    phrases = tuple(PHRASES[group] for group in groups
                    if group in PHRASES and group not in NOT_DRAWN and (nct_id, group) not in hidden())
    return ((REASON if len(phrases) == 1 else REASONS), *phrases) if phrases else ()


def for_page(facts: dict, trials_file, recruiting: Optional[dict] = None) -> Lines:
    """The lines of every trial row this page draws, its Recruiting now rows (api._recruiting) included. {} with no
    trials file, or one that cannot be read."""
    drawn: Dict[str, Optional[str]] = {trial["nct_id"]: None for trial in (recruiting or {}).get("trials") or []}
    for box in BOXES:
        for card in facts.get(box) or []:
            for trial in (card.get("studies") or [])[:SHOWN]:
                if trial.get("nct_id"):
                    drawn[trial["nct_id"]] = trial.get("status")
    if not drawn or trials_file is None:
        return {}
    found: Lines = {}
    for nct, (sponsor, groups) in trials_file.sponsors_and_stop_groups(drawn).items():
        line = SPONSOR.format(name=sponsor) if sponsor else ""
        reasons = reason_lines(nct, drawn[nct], groups)
        if line or reasons:
            found[nct] = (line, reasons)
    return found


def last_with_reason(rows: Sequence[dict], lines: Lines) -> Optional[int]:
    """The place of a card's last row that shows a reason, or None. The two closing lines go there, once a card."""
    places = [place for place, trial in enumerate(rows) if lines.get(trial.get("nct_id"), ("", ()))[1]]
    return places[-1] if places else None


def row_html(trial: dict, lines: Lines, closing: bool) -> str:
    """The new lines of one trial row, inside its link."""
    sponsor, reasons = lines.get(trial.get("nct_id"), ("", ()))
    shown: List[str] = ([sponsor] if sponsor else []) + list(reasons) + ([SORTED_BY, READ_MORE] if closing else [])
    return "".join(f'<span class="tl">{html.escape(line, quote=True)}</span>' for line in shown)


# The row's "Phase · Started" line (.phase-t, and .r-phase in Recruiting now): the same grey, size and weight.
# Unlike it, a long name wraps.
CSS = """
.study-row .tl,.r-row .tl{display:block;font-size:12px;font-weight:700;color:var(--neutral);overflow-wrap:anywhere}
"""


# ------------------------------------------------------------------ the page script's share

def data_block(lines: Lines) -> str:
    """The lines as one JSON block, for the page's script. Nothing here can close the block."""
    held = {"rows": {nct: [sponsor, *reasons] for nct, (sponsor, reasons) in sorted(lines.items())},
            "closing": [SORTED_BY, READ_MORE]}
    text = json.dumps(held, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f'<script type="application/json" id="trial-lines">{text}</script>\n'


# (what web/index.html says, exactly once; what a page with a line says there instead)
_SCRIPT_CHANGES: Tuple[Tuple[str, str], ...] = (
    ('''  function fillStudies(el, card) {
''', '''  /* Ticket INT1. Each trial row's sponsor and reason, from the page's own block; under the card's last reason,
     the two closing lines. */
  const TRIAL_LINES = JSON.parse(byId("trial-lines").textContent);
  function addTrialLines(rows, trials) {
    const held = trials.map(trial => TRIAL_LINES.rows[trial.nct_id] || []);
    const last = held.map(lines => lines.length > 1).lastIndexOf(true);
    rows.forEach((row, place) => {
      for (const words of [...held[place], ...(place === last ? TRIAL_LINES.closing : [])]) {
        if (!words) continue;
        const line = document.createElement("span");
        line.className = "tl";
        line.textContent = words;
        row.firstElementChild.append(line);
      }
    });
  }

  function fillStudies(el, card) {
'''),
    ('''    list.append(...trials.map(trial => studyRow(trial, card.trials_checked)));
''', '''    const rows = trials.map(trial => studyRow(trial, card.trials_checked));
    addTrialLines(rows, trials);
    list.append(...rows);
'''),
    # Recruiting now: the sponsor, after the countries
    ('''    if (item.url) {
      const words = document.createElement("span");
      words.className = "r-link";
''', '''    const sponsor = (TRIAL_LINES.rows[item.nct_id] || [])[0];
    if (sponsor) {
      const line = document.createElement("span");
      line.className = "tl";
      line.textContent = sponsor;
      row.append(line);
    }
    if (item.url) {
      const words = document.createElement("span");
      words.className = "r-link";
'''),
    # Print
    ('''status, words(".r-countries"), item.url || DASH]''', '''status, words(".r-countries"), words(".tl"), item.url || DASH]'''),
    ('''      if (row.getAttribute("href")) under.push([row.getAttribute("href"), ""]);
''', '''      for (const line of row.querySelectorAll(".tl")) under.push([words(line), ""]);
      if (row.getAttribute("href")) under.push([row.getAttribute("href"), ""]);
'''),
)


def script_with_lines(tail: str) -> str:
    """The page's own copy of web/index.html's script, drawing the lines."""
    for was, now in _SCRIPT_CHANGES:
        if tail.count(was) != 1:
            raise ValueError(f"web/index.html: INT1 looks for this once, found {tail.count(was)}: {was!r}")
        tail = tail.replace(was, now)
    return tail
