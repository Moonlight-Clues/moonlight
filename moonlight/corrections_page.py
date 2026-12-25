"""Ticket 2.66 (sheet W3). The public corrections page, served at /corrections.

One row per entry of the hand-written lists, so anyone can check our work:
the date, the disease's name, the medicine's name, what the card now shows
(in the card's own words) and the link to what we read. Newest first.

Built once from the lists when the app starts (api.py), never at request
time and never over the network. Names come from moonlight/names.json
(ID -> Open Targets name, written by a script from Open Targets 26.09).
No ID is ever shown: an entry whose medicine or disease has no name there,
or that has no https link, stops the build with ValueError, and with it the
app, like the other hand-written lists (Kashish, 27 Nov, decisions A and B).

Each entry of these lists also carries a permanent id (C-001, C-002, ...),
one sequence across corrections, approvals, limits, confirmed, withdrawals,
pmda_summaries and salt_parents. See moonlight/correction_ids.py. Ticket 3.30:
each card starts with "Correction C-014", and under it "From report E36" when
the entry has a report number. An entry with no id (discontinued has none yet)
has no such line; nothing is made up. The header and footer are every page's
(ticket HP-1, moonlight/site_chrome.py): the tagline is on the home page only.

What each list's row says it shows (Kashish, 27 Nov, decision C):
    corrections     the card's red sentence, exactly as shown (engine.RED_WORDS)
    approvals       engine.ADDED_LINE, and engine.LIMITED_LINE under it when the
                    entry says "limited": both lines, as the card shows them
    limits          engine.LIMITED_LINE
    label_lines     engine.RETIRED_LINE or engine.SUPPORTING_LINE, by its kind (ticket SAFE8)
    confirmed       CONFIRMED_LINE (new words, for Kashish's sheet)
    withdrawals     the card's withdrawal line (W4): REGION_LINES or HAND_WITHDRAWAL_LINE;
                    an entry with a region shows on every page, so ALL_PAGES
    pmda_summaries  the Japan line, engine.pmda_line
    salt_parents    "Forms: ..." with the forms, and ALL_PAGES as the disease
    discontinued    engine.DISCONTINUED_LINE, and ALL_PAGES (read only if present)
    source_overrides  SOURCE_CHANGED_LINE (ticket CORR3, unsigned); the row's link is the new one.
                    The file's own "note" and "evidence_file" are internal and never shown.
    card_notes      NOTE_ADDED_LINE, then the note itself (ticket CORR3, unsigned); a note for
                    "*" shows on every page, so ALL_PAGES
    tree_cuts       TREE_CUT_LINE, then the row's public line (ticket CORR8c). The row's reason
                    stays in the file and is never shown. The Disease column is the parent and
                    the Medicine column is the child: the row names two diseases.
Neither of source_overrides and card_notes has permanent ids, so their rows have no
"Correction C-..." line. A tree_cuts row does: C-581 and on.
"""

import datetime
import html
import json
import pathlib
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

from moonlight import correction_ids, engine, explain, fetch, site_chrome

HERE = pathlib.Path(__file__).resolve().parent

# The lists, in the ticket's order. A row's place among rows of the same date
# follows this order, then the entry's place in its file.
LISTS = ("corrections", "approvals", "limits", "confirmed", "withdrawals",
         "salt_parents", "discontinued", "pmda_summaries", "source_overrides", "card_notes",
         "trial_remaps", "trial_drops", "tree_cuts", "label_lines")
LINK_FIELD = {"corrections": "label", "approvals": "label", "limits": "label",
              "confirmed": "label", "withdrawals": "source", "salt_parents": "source",
              "discontinued": "source", "pmda_summaries": "link",
              "source_overrides": "url", "card_notes": "source", "trial_remaps": "source",
              "trial_drops": "source", "label_lines": "label"}

# Kashish's signed words (ticket 2.66). Changing them needs her approval.
HEADING = ("Every change we made by hand to the database's list, with the label we "
           "read. If you find a mistake, tell us.")
# Kashish, 27 Nov (decision C). New words, for Kashish's sheet.
CONFIRMED_LINE = "Source record opens the label we read."
# Ticket CORR3. New words, for Kashish's sheet (UNSIGNED): the card line of the two newer lists.
SOURCE_CHANGED_LINE = "Source record link changed"
NOTE_ADDED_LINE = "Note added to the card"
# Ticket REMAP1. Signed by Shreshth, 13 Dec 2026 (Kashish's sheets are retired).
TRIAL_REMAP_LINE = "Trial moved to the medicine it tests"  # signed Shreshth 2026-12-13
TRIAL_REMAP_REASON = "The trial uses samarium lexidronam (153Sm-EDTMP), not plain samarium."  # signed Shreshth 2026-12-13
# Ticket OBS34 (MAIN 13). The card line of a trial_drops.json row; its second line is the row's own reason,
# signed with the row.
TRIAL_DROP_LINE = "Trial taken off this disease"  # signed Shreshth 2026-12-13
# Ticket CORR8c (MAIN 13). The card line of a tree_cuts.json row; its second line is the row's
# public field. The row's reason is the internal record and is never shown.
TREE_CUT_LINE = "Disease link removed"  # signed Shreshth 2026-12-14
# Kashish, 27 Nov (decision C). The disease column of a row for every page.
ALL_PAGES = "All pages"
EVERY_PAGE = "*"  # card_notes.json's disease_id for a note on every page
# Words already on the site, reused here (listed in the PR for Kashish's sheet).
SAFETY_LINE = ("For learning and research exploration, not medical advice. Never start, "
               "stop or change any medicine without a doctor.")
SOURCE_LINK = "Source record"
# Ticket 3.30. New words, for Kashish's sheet (approved by Claude, 27 Nov).
CORRECTION_LABEL = "Correction"   # "Correction C-014"
REPORT_LABEL = "From report"      # "From report E36"
# The home page's tagline (web/index.html), word for word. Not shown here since HP-1 (home only).
TAGLINE = ("An open-source explorer of medicines and trials for any disease, "
           "built from public research data.")
COLUMNS = ("Date", "Disease", "Medicine", "Card", "Source")


@dataclass(frozen=True)
class Row:
    date: str  # "2026-11-26", for sorting
    disease: str
    medicine: str
    lines: Tuple[str, ...]  # what the card shows, one item per line
    source: str
    correction_id: Optional[str] = None  # "C-014", when the entry has an id
    report: Optional[str] = None  # "E36", when the entry has a report number

    @property
    def shows(self) -> str:
        """The card's lines, one per text line."""
        return "\n".join(self.lines)

    @property
    def shown_date(self) -> str:
        """"2026-11-26" -> "26 Nov 2026"."""
        day = datetime.date.fromisoformat(self.date)
        return f"{day.day} {day.strftime('%b')} {day.year}"


def _read(name: str):
    """The one place a list (or names.json) is read. Tests replace this.
    A file that is not there gives None."""
    path = HERE / f"{name}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def entries_of(lists: Dict[str, object]) -> List[Tuple[str, dict, int]]:
    """Every entry of the lists as (list name, entry, place in its file).
    A salt_parents row becomes an entry whose medicine_id is the salt."""
    found = []
    for name in LISTS:
        held = lists.get(name)
        if not held:
            continue
        if name == "salt_parents":
            for place, (salt, row) in enumerate(held.items()):
                found.append((name, dict(row, medicine_id=salt), place))
        else:
            for place, entry in enumerate(held):
                if name == "trial_drops" and not entry.get("signed_by"):
                    continue  # ticket OBS34: an unsigned drop changes no page, so it is not listed
                if name == "tree_cuts" and not entry.get("signed_by"):
                    continue  # ticket CORR8c: an unsigned cut changes no page, so it is not listed
                found.append((name, entry, place))
    return found


def link_of(name: str, entry: dict) -> Optional[str]:
    """The entry's https link, or None."""
    if name == "tree_cuts":
        # The parent's Open Targets page. No new words: the cell still says SOURCE_LINK.
        parent = entry.get("parent_id")
        if isinstance(parent, str) and parent:
            return f"https://platform.opentargets.org/disease/{parent}"
        return None
    link = entry.get(LINK_FIELD[name])
    if isinstance(link, str) and link.startswith("https://"):
        return link
    return None


def ids_needing_names(lists: Dict[str, object]) -> Set[str]:
    """Every medicine and disease ID the rows name."""
    needed: Set[str] = set()
    for name, entry, _ in entries_of(lists):
        if name == "trial_remaps":
            needed.add(entry["to_medicine_id"])
            needed.add(entry["disease_id"])
            continue
        if name == "trial_drops":
            needed.add(entry["medicine_id"])
            needed.add(entry["disease_id"])
            continue
        if name == "tree_cuts":
            continue  # the row carries both names; names.json is not asked

        needed.add(entry["medicine_id"])
        if name == "salt_parents":
            needed.add(entry["parent"])
        elif name != "discontinued" and not (name == "card_notes" and entry["disease_id"] == EVERY_PAGE):
            needed.add(entry["disease_id"])
    return needed


def _shows(name: str, entry: dict, medicine: str, names: Dict[str, str]) -> Tuple[str, ...]:
    """The lines the card shows, in its order (Kashish, 27 Nov, decision C)."""
    if name == "approvals" and entry.get("limited") is True:
        return (engine.ADDED_LINE, engine.LIMITED_LINE)  # both, as the card shows them
    if name == "card_notes":
        return (NOTE_ADDED_LINE, entry["note"])  # the note is the card's own words, shown
    if name == "trial_remaps":
        return (TRIAL_REMAP_LINE, entry["reason"])
    if name == "trial_drops":
        return (TRIAL_DROP_LINE, entry["reason"])
    if name == "tree_cuts":
        return (TREE_CUT_LINE, entry["public"])  # the reason stays in the file and is never shown
    return (_one_line(name, entry, medicine, names),)


def _one_line(name: str, entry: dict, medicine: str, names: Dict[str, str]) -> str:
    if name == "corrections":
        return engine.RED_WORDS[entry["note"]]
    if name == "approvals":
        return engine.ADDED_LINE
    if name == "limits":
        return engine.LIMITED_LINE
    if name == "label_lines":
        return engine.LABEL_LINES[entry["kind"]]  # the card's own grey line (ticket SAFE8)
    if name == "confirmed":
        return CONFIRMED_LINE
    if name == "withdrawals":
        region = entry.get("region")
        return engine.REGION_LINES[region] if region else engine.HAND_WITHDRAWAL_LINE
    if name == "source_overrides":
        return SOURCE_CHANGED_LINE  # never the entry's internal note
    if name == "card_notes":
        return NOTE_ADDED_LINE
    if name == "pmda_summaries":
        return engine.pmda_line(entry["summary_date"][:4])
    if name == "salt_parents":
        return "Forms: " + ", ".join([medicine, explain._display(names[entry["medicine_id"]])])
    if name == "discontinued":
        return engine.DISCONTINUED_LINE
    raise ValueError(f"Unknown list: {name}")


def rows() -> List[Row]:
    """Every row of the page, newest first. ValueError if an ID has no name
    or an entry has no link: no ID and no empty link is ever shown."""
    lists = {name: _read(name) for name in LISTS}
    if lists.get("tree_cuts"):
        fetch.check_tree_cuts(lists["tree_cuts"])  # a bad file stops the page, and the app
    names = _read("names") or {}
    missing = sorted(i for i in ids_needing_names(lists)
                     if not isinstance(names.get(i), str) or not names[i].strip())
    if missing:
        raise ValueError(f"No name in moonlight/names.json for: {', '.join(missing)}")
    no_link = [f"{name}: {entry['medicine_id']} {entry.get('disease_id', '')}".strip()
               for name, entry, _ in entries_of(lists) if not link_of(name, entry)]
    if no_link:
        raise ValueError(f"An entry has no https link: {'; '.join(no_link)}")

    found = []
    for order, (name, entry, place) in enumerate(entries_of(lists)):
        if name == "salt_parents":
            medicine = explain._display(names[entry["parent"]])
            disease = ALL_PAGES
        elif name == "trial_remaps":
            medicine = explain._display(names[entry["to_medicine_id"]])
            disease = names[entry["disease_id"]]
        elif name == "trial_drops":
            medicine = explain._display(names[entry["medicine_id"]])
            disease = names[entry["disease_id"]]
        elif name == "tree_cuts":
            medicine = entry["child_name"]
            disease = entry["parent_name"]
        else:
            medicine = explain._display(names[entry["medicine_id"]])
            # Kashish, 27 Nov: a withdrawal with a region shows on every page
            # (2.65, W4), so its row says "All pages" too.
            on_every_page = (name == "discontinued" or (name == "withdrawals" and entry.get("region"))
                             or (name == "card_notes" and entry["disease_id"] == EVERY_PAGE))
            disease = ALL_PAGES if on_every_page else names[entry["disease_id"]]
        when = entry["signed_on"] if name == "tree_cuts" else entry["date"]
        datetime.date.fromisoformat(when)  # ValueError if not a real date
        if "id" in entry:
            correction_ids.check_id(entry["id"])  # ValueError unless like C-014
        if "report" in entry:
            correction_ids.check_report(entry["report"])  # ValueError unless like E36
        found.append((when, order, Row(when, disease, medicine,
                                                _shows(name, entry, medicine, names),
                                                link_of(name, entry),
                                                entry.get("id"), entry.get("report"))))
    found.sort(key=lambda item: item[1])
    found.sort(key=lambda item: item[0], reverse=True)  # stable: newest first
    return [row for _, _, row in found]


# Ticket EA1. The reasons an expanded access record is left out, signed by Shreshth on 2026-12-15 (words.json). A
# Reject row of moonlight/expanded_access_decisions.csv must give one of these, word for word: any other reason stops
# the app at start-up while EXPANDED_ACCESS_ENABLED is on (expanded_access_page.check_reasons), so no unsigned reason
# is ever shown. Off, nothing reads them.
EXPANDED_ACCESS_REASONS = (
    "Reads as a study, not an offer of access",
    "A device, not a medicine",
    "Written for one patient, not open to others",
    "The record names two different diseases",
    "Left out on a person's reading",
)


def expanded_access_rows() -> List[Row]:
    """Ticket EA1. Each Reject of the expanded access decisions file, as a row: only while EXPANDED_ACCESS_ENABLED
    is on (off, the page is byte for byte what it was). Drawn on this page only: rows() and the MCP answer built
    from it do not hold them. They are all dated 15 Dec 2026, so they sort above older rows; among rows of one date
    they come after the hand lists' rows."""
    from moonlight import expanded_access, expanded_access_page  # only read with the switch on
    if not expanded_access.enabled():
        return []
    return [Row(date, disease, medicine, lines, source)
            for date, disease, medicine, lines, source in expanded_access_page.corrections_rows()]


_STYLE = """
@font-face{font-family:"Space Grotesk";font-style:normal;font-weight:300 700;font-display:swap;src:url(/fonts/space-grotesk-latin-wght-normal.woff2) format("woff2")}
:root{--cream:#F5F0E8;--navy:#101F31;--teal:#429D9A;--teal-text:#2F7778;--gold:#E9B45B;--paper:#FFFFFF;--line:#D5E0E2;--muted:#566877}
*{box-sizing:border-box}
body{margin:0;background:var(--cream);color:var(--navy);font:400 15px/1.55 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
a{color:var(--teal-text);text-underline-offset:3px}
a:focus-visible{outline:3px solid var(--teal);outline-offset:3px}
.wrap{width:min(100% - 32px,1060px);margin-inline:auto}
.site-header{background:var(--navy);padding:20px 0}
.wordmark{font-family:"Space Grotesk",system-ui,sans-serif;letter-spacing:-.035em;font-size:clamp(27px,5.5vw,35px);line-height:1.12;font-weight:700;color:#F5F0E8;text-decoration:none}
.brandline{display:flex;align-items:center;gap:10px}
.brand-dot{background:var(--gold);width:7px;height:7px;border-radius:100%;flex:none}
.tagline{margin:8px 0 0;color:#C4D2D9;font-size:13px;max-width:640px}
.cid{display:block;font-weight:700}
.from{display:block;font-size:12px;color:var(--muted)}
.safety-band{position:sticky;top:0;z-index:10}
.safety{position:sticky;top:0;z-index:10;background:#203448;border-bottom:1px solid #5F9E9B}
.safety-inner{padding:11px 0;font-size:12px;line-height:1.45;color:#F4F0E9}
.main{padding:28px 0 58px}
h1{font-family:"Space Grotesk",system-ui,sans-serif;letter-spacing:-.02em;font-size:clamp(20px,4.5vw,28px);line-height:1.25;font-weight:650;margin:0 0 20px}
table{width:100%;border-collapse:collapse;background:var(--paper);border:1px solid var(--line);border-radius:14px}
th,td{text-align:left;vertical-align:top;padding:10px 12px;border-bottom:1px solid var(--line);font-size:14px;overflow-wrap:anywhere}
th{font-size:12px;color:var(--muted);font-weight:700}
td.date{white-space:nowrap}
.site-footer{border-top:1px solid var(--line);padding:24px 0 36px;font-size:12px;color:var(--muted)}
@media(min-width:1001px){
th:first-child,td.ident{overflow-wrap:normal;word-break:normal}
td.ident .cid{white-space:nowrap}
td.date{white-space:nowrap}
th:nth-child(3),td.disease{width:16%;overflow-wrap:break-word;word-break:normal}
th:nth-child(4),td.medicine{width:16%;overflow-wrap:break-word;word-break:normal}
th:nth-child(5),td.shows{overflow-wrap:break-word}
td.source{white-space:nowrap;overflow-wrap:normal}
/* Ticket FIXR (V22): a row with no C-number shows a muted dash, drawn, not written (screen readers skip it). */
td.ident:empty::before{content:"\\2013"/"";color:var(--muted)}
}
@media(max-width:1000px){
  thead{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
  table,tbody,tr,td{display:block;width:100%}
  table{background:none;border:0}
  tr.row{background:var(--paper);border:1px solid var(--line);border-radius:14px;margin:0 0 12px;padding:6px 0}
  td{border:0;padding:4px 14px}
  td::before{content:attr(data-label);display:block;font-size:11px;font-weight:700;color:var(--muted)}
  td.ident::before{content:none}
  td.ident{padding-top:8px}
  td.ident:empty{display:none}
  /* Ticket FIXR (V26): Source record on a card is a 44 px tap. */
  /* Its area is drawn around it and takes no room: the link and its line keep their height (CORRCSS1). */
  td.source a{position:relative}
  td.source a::after{content:"";position:absolute;left:0;right:0;top:calc(50% - 22px);bottom:calc(50% - 22px)}
}
"""


# Ticket FIXR (V26). This page carries the footer's own CSS only (site_chrome's footer_css), not web/index.html's rule
# that makes every other page's footer links 44 px tall, so here they were 14 to 17 px. Each link's tap area grows 16 px
# up and down as padding, and the same negative margin takes the room back: the footer keeps its look, every word where
# it was. Screen only, as the footer's own link rules are.
FOOTER_TAP_CSS = ("\n@media screen{.site-footer .wrap a{padding-top:16px;padding-bottom:16px;"
                  "margin-top:-16px;margin-bottom:-16px}}")


DESCRIPTION = "Every change Moonlight has made by hand to its data, each with its reason and source."  # CX1: cleared under the sprint rule, unsigned


# The night rules, the sun/moon script and the button are web/index.html's own,
# read here so there is one copy of each (ticket NV1, CL6).
def _live(pattern: str) -> str:
    found = re.search(pattern, (pathlib.Path(__file__).resolve().parent.parent / "web" / "index.html").read_text(encoding="utf-8"), re.S)
    if not found:
        raise RuntimeError(f"web/index.html has no part matching {pattern[:40]!r}")
    return found.group(1)


def _ident_cell(row: Row) -> str:
    """The card's first cell: "Correction C-014", then "From report E36" if any.
    Empty when the entry has no id, so the cell never says something made up."""
    e = html.escape
    if not row.correction_id:
        return '<td class="ident"></td>'
    line = f'<span class="cid">{e(CORRECTION_LABEL)} {e(row.correction_id)}</span>'
    if row.report:
        line += f'<span class="from">{e(REPORT_LABEL)} {e(row.report)}</span>'
    return f'<td class="ident">{line}</td>'


def page_html(fingerprint: str = "", paper_url: str = "", release: str = "") -> str:
    """The whole page, as one string. Built at start-up by api.py. Ticket HP-1: the header and footer are
    every page's own (site_chrome.py); the build line, Paper link and data line come from api.py."""
    e = html.escape
    chrome = site_chrome.parts()
    body = []
    shown = rows()
    extra = expanded_access_rows()  # ticket EA1: [] while the switch is off
    if extra:
        shown = sorted(shown + extra, key=lambda row: row.date, reverse=True)  # stable: newest first
    for row in shown:
        cells = (("date", e(row.shown_date)), ("disease", e(row.disease)),
                 ("medicine", e(row.medicine)), ("shows", "<br>".join(e(l) for l in row.lines)))
        tds = _ident_cell(row) + "".join(f'<td class="{cls}" data-label="{e(label)}">{text}</td>'
                      for (cls, text), label in zip(cells, COLUMNS))
        tds += (f'<td class="source" data-label="{e(COLUMNS[4])}"><a href="{e(row.source)}" '
                f'rel="noopener" target="_blank">{e(SOURCE_LINK)}</a></td>')
        body.append(f'<tr class="row">{tds}</tr>')
    heads = f'<th scope="col">{e(CORRECTION_LABEL)}</th>' + "".join(
        f'<th scope="col">{e(c)}</th>' for c in COLUMNS)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#0D1626">
<title>Moonlight</title>
<meta name="description" content="{e(DESCRIPTION)}">
<style>{_STYLE}{chrome["header_css"]}
{chrome["footer_css"]}{FOOTER_TAP_CSS}</style>
{_live(r"(<!-- night:start -->.*?<!-- night:end -->)")}
</head>
<body>
{site_chrome.header()}
<aside class="safety-band" data-nosnippet><div class="safety" role="note"><div class="wrap safety-inner"><span>{e(SAFETY_LINE)}</span></div></div></aside>
<main class="main"><div class="wrap">
<h1>{e(HEADING)}</h1>
<table>
<thead><tr>{heads}</tr></thead>
<tbody>
{chr(10).join(body)}
</tbody>
</table>
</div></main>
{site_chrome.footer(fingerprint, paper_url, release)}
</body>
</html>
"""
