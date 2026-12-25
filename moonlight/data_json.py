"""Ticket DATA1. A read-only data address per page, read from the prebuilt files:

    /disease/<slug>.json    from pages.sqlite
    /medicine/<slug>.json   from medicines.sqlite (only with MEDICINE_PAGES_ENABLED on, as its page)
    /protein/<slug>.json    from proteins.sqlite, medicines.sqlite, pages.sqlite (only with
                            PROTEIN_PAGES_ENABLED on, as its page)

OFF unless DATA_JSON_ENABLED is 1, true, on or yes: off, every address answers the plain 404 of an
address the site never had. Not in any sitemap, linked from no page, never under /api/ (robots.txt
is unchanged). No Gemini. Only the files the pages are drawn from, except a disease's New clues
(ticket AG1, below), which come from /api/clues as on the page.

Each answer: name, id, kind, the page's address, the counts the HTML page shows (each with what it
means), the listed flag, the Open Targets release, the sources with their licences, and the safety
line, word for word. Every count that claims an approval says "according to the database".

What is left out on purpose: points; any explanation; regulator label text (a medicine's boxed warning is our one
line, medicine_page.BOXED_WARNING_LINE, and nothing else); UniProt's sentence; and the molecule
drawings, the one thing Moonlight takes from ChEMBL (CC BY-SA 3.0), so its share-alike licence
touches no field here.

The counts are worked out with the pages' own functions, so a count can never differ from the page.

Ticket AG1 adds the rows each tab shows ("tabs"), still behind DATA_JSON_ENABLED. Each tab holds up to
MAX_ROWS rows, its full row count and the page address for the rest. A row is: its name and page address,
its source links, its red line and grey lines word for word as the page draws them, and the hand-list
entries (C-ids) that touch it. New clues are listed A to Z, never in the page's order, and no row has a
score, rank or strength. Every answer that holds a clue row carries RESEARCH_LINE. Each answer carries the
release and the build fingerprint. Still no regulator label text.

The rows come from the same functions that draw the pages, so a tab's names and count equal the page's.
A disease page's New clues are drawn by the browser from /api/clues: their rows here come from that same
function (api.clues, handed in by api.py), and only when Moonlight's own Open Targets copy holds the
disease. Otherwise the tab is null. NOTE (open question for Kashish): even for a disease the copy holds,
api.clues asks live Open Targets for the disease's own record and family (fetch.fetch_disease and the
family question), exactly as the page's own /api/clues does. api.py keeps a good clue answer in the
process for 24 hours, per (disease, release), at most 2,000 (MAIN 9), so a disease is asked at most once
a day per process. If the live call fails, the tab is null, the rest of the answer still comes, and
nothing is kept. Serving clues wholly from Moonlight's own copy is a later ticket.

Left for other tickets (fields absent until they merge, never made up here): a medicine's chemistry block
(CHEM1), a protein's AlphaFold file link (3D1's build step checks it) and an unlisted entry's kind (LIST1).
"""

import contextlib
import json
import math
import os
import pathlib
from contextvars import ContextVar
from typing import Callable, Dict, Iterable, Iterator, List, Optional, Tuple

from moonlight import correction_ids, corrections_page, disease_page, engine, medicine_page, protein_page, version

SETTING = "DATA_JSON_ENABLED"
SAFETY_LINE = corrections_page.SAFETY_LINE  # the safety band of every page, word for word
SITE = disease_page.SITE
RELEASE = "Open Targets {release}"
NOT_FOUND = "Not found"
MAX_ROWS = 200  # ticket AG1: rows per tab; the rest are on the page
# Ticket AG1. UNSIGNED (draft): Kashish signs it before DATA_JSON_ENABLED goes on.
RESEARCH_LINE = ("New clues are research leads drawn from public data. They are not treatments and are not "
                 "ranked.")
# Ticket AG1. Every hand-list entry in the shipped files is in force. The files hold no other status yet.
IN_FORCE = "in force"

# Ticket D3 (Distribution Desk). A section argument gives one tab; detail=full gives the full rows; a
# cursor pages through one tab's rows; every answer says its own token count and none is over TOKEN_CAP.
TOKEN_CAP = 20000
FULL = "full"
# The fields of a row without detail=full (D4: name, standard identifier, source link, correction
# status, Moonlight page address; and which part of the tab it sits in).
BRIEF_KEYS = ("name", "id", "url", "sources", "hand_corrections", "box")
# UNSIGNED: how the count is made. There is no tokenizer in Moonlight, so the count is a cautious
# estimate from the answer's own bytes, made to count high rather than low.
TOKEN_METHOD = "Estimated: the answer's UTF-8 bytes divided by 3, rounded up."
# UNSIGNED: the words of a refused argument.
BAD_SECTION = "Unknown section. Use one of: {names}."
BAD_CURSOR = "A cursor needs a section, and is a whole number from 0."
BAD_DETAIL = "detail takes one value: full."
# Ticket AG3d. An in_trials row keeps its trial phase without detail=full too.
TRIAL_BRIEF_KEYS = BRIEF_KEYS + ("phase",)
# Ticket AG3d. UNSIGNED, on Kashish's sheet (docs/ag3d/SHEET_AG3D.md): what a list says about itself, so an
# AI client never states a part of a list as its total. "shown" is on every list; a cut-short line is on a
# list whose rows are not the whole list (a later part too). The MCP's search and corrections say the same.
SHOWN = "shown {shown} of {total}"
CUT_SHORT = ("Cut short: this is part of a longer list, rows {first} to {last} of {total}. Ask again with {again} "
             "to read on, and read to the end before stating any total.")
CUT_SHORT_LAST = ("Cut short: this is the last part of a longer list, rows {first} to {last} of {total}. The rows "
                  "before them came in earlier answers; count them too before stating any total.")
CUT_SHORT_PAST = "Cut short: no rows from here. The list has {total} rows in all, and they came in earlier answers."
AGAIN_TAB = 'section "{section}" and cursor "{cursor}"'

# ---------------------------------------------------------------- the words
# UNSIGNED: Kashish signs these before DATA_JSON_ENABLED goes on. Where a line is already on a page,
# it is reused as it stands (noted after it).

DISEASE_COUNTS = {
    # disease_page.APPROVED_WORDS, first sentence
    "approved": "Already approved for this disease in at least one country, according to the database.",
    "approved_narrower": "Approved for a narrower disease, according to the database. Not counted under approved.",
    "approved_wider_group": "Approved for a wider group, according to the database. Not counted under approved.",
    "no_regulator_record": ("Listed as approved for this disease, according to the database, but the database "
                            "gives no regulator record for them. Not counted under approved."),
    "looks_like_a_mistake": ("Listed as approved for this disease, according to the database. They look like "
                             "mistakes. Not counted under approved."),
    # Ticket SAFE8: engine.SUPPORTING_LINE, word for word. Counted only when the box holds something: see optional().
    "supports_the_treatment": "Supports the treatment. It is not the treatment.",
    # disease_page.TRIALS_WORDS, first two sentences
    "in_trials": ("Medicines being tested for this disease. A separate research category, not a prediction of "
                  "effectiveness."),
    "new_clues": ("Medicines approved for some other disease, according to the database, that act on a protein "
                  "linked to this disease. Connections worth reading about, never treatments. Empty when the "
                  "page does not count them."),
    "left_out_not_approved": "Left out of the page: not approved anywhere, according to the database.",
    "left_out_no_test_in_people": "Left out of the page: no test in people yet for this disease.",
}

# Ticket MCP2. The count of the New clues tab's folded box, right after new_clues. Its means line is the website's
# own heading over that box (engine.OPPOSITE_BOX_LABEL), word for word. Only the MCP asks for it
# (disease_answer(box_count=True)); the .json routes' answers are as they were.
BOX_COUNT_KEY = "new_clues_opposite_way"
BOX_COUNT_WORDS = engine.OPPOSITE_BOX_LABEL

# Ticket SAFE8. A row's box, and the count, of the folded box "Not a treatment for this disease."
SUPPORTING_KEY = "supports_the_treatment"

MEDICINE_COUNTS = {
    "approved": "Diseases it is approved for in at least one country, according to the database.",
    # Ticket COUNT1, word L35 (signed Shreshth 2026-12-17): the medicine page's Approved tile, every row of its Approved tab.
    "approved_tab": ("Every row on the Approved tab, according to the database: approved, wider groups and no "
                     "regulator record. The page's Approved tile shows this number."),
    "approved_wider_group": ("Wider groups of diseases it is approved for, according to the database. Not counted "
                             "under approved."),
    "no_regulator_record": ("Diseases it is listed as approved for, according to the database, with no regulator "
                            "record. Not counted under approved."),
    # Ticket SAFE8, as in DISEASE_COUNTS
    "supports_the_treatment": "Supports the treatment. It is not the treatment.",
    "in_trials": ("Diseases it is being tested for, leaving out those it is approved for, according to the "
                  "database. Not a prediction of effectiveness."),
    "proteins": "Proteins it acts on. Proteins that work as one count once.",
}

PROTEIN_COUNTS = {
    "medicines": ("Medicines that act on it, each approved for at least one disease, according to the "
                  "database."),
    # protein_page.P3, without the order
    "diseases": "Diseases whose own page lists it among its most linked proteins.",
    "wide_groups": "Wide groups of diseases linked to it.",  # protein_page.P4
}

# The sources, with the licence lines of the guide's Sources part (guide_page.SOURCES), as plain text: a link
# is written as its words, then its address in brackets.
_CTGOV_TERMS = ("Terms: ClinicalTrials.gov terms and conditions "
                "(https://clinicaltrials.gov/about-site/terms-conditions).")
OPEN_TARGETS = {"name": "Open Targets", "used_for": "Diseases, medicines, proteins, links", "licence": "CC0 1.0."}
CLINICAL_TRIALS = {"name": "ClinicalTrials.gov", "used_for": "Trials", "licence": _CTGOV_TERMS}
# Ticket SRC2: the one "FDA, EMA, PMDA" source is three, one per regulator, in the guide's order. Each
# used_for is the guide's descriptor, then ", read by hand", as the one source's was.
FDA = {"name": "FDA", "used_for": "Approvals and boxed warnings, United States, read by hand",
       "licence": "openFDA: CC0 1.0. Labels read on DailyMed. Source: National Library of Medicine."}
EMA = {"name": "EMA", "used_for": "Approvals, European Union, read by hand",
       "licence": "Source: European Medicines Agency."}
PMDA = {"name": "PMDA", "used_for": "Approvals, Japan, read by hand",
        "licence": "Public Data License 1.0. Source: Pharmaceuticals and Medical Devices Agency (PMDA) website, "
                   "linked on each card."}
REGULATORS = (FDA, EMA, PMDA)
HGNC = {"name": "HGNC", "used_for": "Protein symbols and names", "licence": "CC0 1.0."}
SOURCES = {
    "disease": [OPEN_TARGETS, CLINICAL_TRIALS, *REGULATORS],
    "medicine": [OPEN_TARGETS, CLINICAL_TRIALS, *REGULATORS],
    "protein": [OPEN_TARGETS, HGNC, *REGULATORS],
}


def enabled() -> bool:
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def not_found(release: str = "", read_on: str = "") -> dict:
    return refused(NOT_FOUND, release, read_on)


def refused(words: str, release: str = "", read_on: str = "") -> dict:
    """A 404 or a refused argument: the safety line first, the words, the release and its date."""
    return {"safety": SAFETY_LINE, "error": words, **_release(release, read_on)}


def _release(release: str, read_on: str) -> dict:
    """D3: the data release and its date: the day Moonlight read the release into its copy (the date the
    page's "How we know" line shows; the build files keep no other date for a release)."""
    return {"release": RELEASE.format(release=release) if release else None,
            "release_read_on": (read_on or "")[:10] or None}


def _counts(words: Dict[str, str], numbers: Dict[str, Optional[int]]) -> Dict[str, dict]:
    return {key: {"n": numbers[key], "means": means} for key, means in words.items()}


def _answer(kind: str, item_id: str, name: str, path: str, listed: bool, release: str,
            counts: Dict[str, dict], read_on: str = "", **more) -> dict:
    return {"safety": SAFETY_LINE, "kind": kind, "id": item_id, "name": name, **more, "url": SITE + path,
            "listed": listed, **_release(release, read_on),
            "build": version.FINGERPRINT, "counts": counts,
            "sources": [dict(s) for s in SOURCES[kind]]}


# ---------------------------------------------------------------- rows (ticket AG1)

HERE = pathlib.Path(__file__).resolve().parent
_HAND: Optional[Tuple[Dict[Tuple[str, str], List[dict]], Dict[str, List[dict]], Dict[str, str]]] = None


def _hand_lists() -> Tuple[Dict[Tuple[str, str], List[dict]], Dict[str, List[dict]], Dict[str, str]]:
    """(medicine id, disease id) -> entries; medicine id -> entries for every page (a withdrawal with a
    region, a salt row); salt id -> its parent. Read once from the hand lists of correction_ids.
    Trial links and tree cuts are not medicine cards, so they are left out."""
    global _HAND
    if _HAND is None:
        pairs: Dict[Tuple[str, str], List[dict]] = {}
        everywhere: Dict[str, List[dict]] = {}
        salts: Dict[str, str] = {}
        for name in correction_ids.HAND_LISTS:
            if name in ("trial_remaps", "trial_drops", "tree_cuts"):
                # REMAP1, OBS34: NCT links. CORR8c: a disease-to-disease step, not a medicine card.
                continue
            held = json.loads((HERE / f"{name}.json").read_text(encoding="utf-8"))
            if name == "salt_parents":
                for salt, entry in held.items():
                    salts[salt] = entry["parent"]
                    if entry.get("id"):
                        everywhere.setdefault(entry["parent"], []).append(
                            {"id": entry["id"], "list": name, "status": IN_FORCE})
                continue
            for entry in held:
                if not entry.get("id"):
                    continue
                one = {"id": entry["id"], "list": name, "status": IN_FORCE}
                if name == "withdrawals" and entry.get("region"):
                    everywhere.setdefault(entry["medicine_id"], []).append(one)
                else:
                    pairs.setdefault((entry["medicine_id"], entry["disease_id"]), []).append(one)
        _HAND = (pairs, everywhere, salts)
    return _HAND


def hand_entries(medicine_id: Optional[str], disease_id: Optional[str]) -> List[dict]:
    """The hand-list entries that touch this medicine on this disease's page, by id order. A salt
    form's entry counts for its parent, as the pages fold a form into its medicine."""
    if not medicine_id:
        return []
    pairs, everywhere, salts = _hand_lists()
    ids = {medicine_id} | {salt for salt, parent in salts.items() if parent == medicine_id}
    found: Dict[str, dict] = {}
    for one in ids:
        for entry in pairs.get((one, disease_id), []) + everywhere.get(one, []):
            found[entry["id"]] = dict(entry)
    return [found[k] for k in sorted(found, key=lambda c: int(c.split("-", 1)[1]))]


def _tab(rows: List[dict], page: str, tab: Optional[str] = None) -> dict:
    """Every row of a tab, and the page address that shows it. shaped() cuts it to what one answer holds."""
    return {"rows": rows, "page": SITE + page + (f"?tab={tab}" if tab else "")}


# ---------------------------------------------------------------- one answer (D3)

def body_of(answer: dict) -> str:
    """The answer as sent: JSON whose first line of text is its safety line ({"safety":"...",), then the
    rest on the second line."""
    rest = json.dumps({k: v for k, v in answer.items() if k != "safety"}, ensure_ascii=False,
                      separators=(",", ":"))
    head = '{"safety":' + json.dumps(answer["safety"], ensure_ascii=False)
    return head + "}" if rest == "{}" else head + ",\n" + rest[1:]


def token_count(text: str) -> int:
    """TOKEN_METHOD."""
    return math.ceil(len(text.encode("utf-8")) / 3)


# Ticket MCPFIT1. The text an answer is counted on: body_of on the .json routes. The MCP server hands its answers out
# indented, about half as long again, so while it builds one it says here how that text is written.
_SENT_TEXT: ContextVar[Callable[[dict], str]] = ContextVar("moonlight_sent_text", default=body_of)


@contextlib.contextmanager
def sent_as(text_of: Callable[[dict], str]) -> Iterator[None]:
    """Inside, "tokens" and TOKEN_CAP are measured on text_of(answer), the text that is really sent."""
    kept = _SENT_TEXT.set(text_of)
    try:
        yield
    finally:
        _SENT_TEXT.reset(kept)


def with_tokens(answer: dict) -> dict:
    """The answer with "tokens" (its own count, itself included) and how the count is made."""
    text_of = _SENT_TEXT.get()
    answer = dict(answer, tokens=0, token_method=TOKEN_METHOD)
    for _ in range(5):
        n = token_count(text_of(answer))
        if n == answer["tokens"]:
            break
        answer["tokens"] = n
    return answer


class Refused(ValueError):
    """An argument the address does not take: answered 400 with refused(...)."""


def shaped(answer: dict, section: str = "", detail: str = "", cursor: str = "", rows: int = MAX_ROWS) -> dict:
    """One answer as sent (D3). section: one tab only; detail=full: every field of a row, else BRIEF_KEYS;
    cursor (with a section): the row to start at. At most rows rows a tab (MAX_ROWS on the .json routes; the
    MCP's limit, ticket AG3e), fewer when the answer would pass TOKEN_CAP; each tab says rows_total, shown and
    (when cut short) cut_short (AG3d), its cursor, next_cursor and the page address."""
    tabs = answer.get("tabs")
    if detail not in ("", FULL):
        raise Refused(BAD_DETAIL)
    if section and (not tabs or section not in tabs):
        raise Refused(BAD_SECTION.format(names=", ".join(tabs or ()) or "none"))
    if cursor and (not section or not cursor.isdigit()):
        raise Refused(BAD_CURSOR)
    start = int(cursor) if cursor else 0
    if tabs is None:
        return with_tokens(answer)
    shown = {section: tabs[section]} if section else tabs
    limit = rows
    while True:
        out = {k: v for k, v in answer.items() if k != "tabs"}
        out["tabs"] = {name: _one_tab(tab, start, limit, detail == FULL, name) for name, tab in shown.items()}
        clues = out["tabs"].get("new_clues")
        if clues and clues["rows"]:
            out["research"] = RESEARCH_LINE
        out = with_tokens(out)
        if out["tokens"] <= TOKEN_CAP or limit == 1:
            break
        limit = max(1, min(limit - 1, int(limit * TOKEN_CAP / out["tokens"] * 0.9)))
    if out["tokens"] > TOKEN_CAP:
        raise RuntimeError(f"one row passes {TOKEN_CAP} tokens: {answer.get('url')}")
    return out


def paging(shown: int, start: int, total: int, again: str) -> dict:
    """Ticket AG3d. What one part of a list says about itself: "shown N of TOTAL", and a cut-short line
    whenever these rows are not the whole list. again is how to ask for the next part (its cursor in it)."""
    out = {"shown": SHOWN.format(shown=shown, total=total)}
    after = start + shown
    if after < total:
        out["cut_short"] = CUT_SHORT.format(first=start + 1, last=after, total=total, again=again)
    elif start and shown:
        out["cut_short"] = CUT_SHORT_LAST.format(first=start + 1, last=after, total=total)
    elif start:
        out["cut_short"] = CUT_SHORT_PAST.format(total=total)
    return out


def _one_tab(tab: Optional[dict], start: int, limit: int, full: bool, name: str = "") -> Optional[dict]:
    if tab is None:
        return None
    rows = tab["rows"][start:start + limit]
    if not full:
        keys = TRIAL_BRIEF_KEYS if name == "in_trials" else BRIEF_KEYS
        rows = [{k: r.get(k) for k in keys} for r in rows]
    after = start + len(rows)
    total = len(tab["rows"])
    more = after < total
    out = {"rows_total": total, **paging(len(rows), start, total, AGAIN_TAB.format(section=name, cursor=after)),
           "cursor": str(start), "rows": rows,
           "next_cursor": str(after) if more else None, "rest": tab["page"] if more or start else None}
    if "ending" in tab:
        out["ending"] = tab["ending"]
    return out


def _directions(proteins: Iterable[dict]) -> List[dict]:
    return [{"symbol": p.get("symbol"), "direction": p.get("direction") or "unknown"} for p in proteins or []]


# ---------------------------------------------------------------- disease

def disease_numbers(row: dict) -> Dict[str, Optional[int]]:
    """The numbers /disease/<slug> shows: its three tab counts, each folded box's count, and the
    two left-out counts. Worked out as disease_page.approved_panel and trials_panel do."""
    facts = row["facts"]
    approved = facts.get("approved") or []
    wrong_ids = facts.get("wrong_approvals_box") or []
    not_wrong, _ = disease_page._above_and_box(approved, wrong_ids)
    not_wrong, supporting = disease_page._above_and_box(not_wrong, facts.get("supporting_box"))
    main, no_regulator = disease_page._above_and_box(not_wrong, facts.get("no_regulator_box"))
    narrower, _ = disease_page._above_and_box(facts.get("narrower") or [], wrong_ids)
    wider, _ = disease_page._above_and_box(facts.get("wider_group") or [], wrong_ids)
    card_of = {}
    for item in approved + (facts.get("narrower") or []) + (facts.get("wider_group") or []):
        card_of[item["id"]] = item
    wrong = [i for i in wrong_ids if i in card_of]
    _panel, in_trials = disease_page.trials_panel(facts, "", False)
    left_out = facts.get("left_out") or {}
    return {"approved": len(main), "approved_narrower": len(narrower), "approved_wider_group": len(wider),
            "no_regulator_record": len(no_regulator), "looks_like_a_mistake": len(wrong),
            SUPPORTING_KEY: len(supporting),
            "in_trials": in_trials, "new_clues": row.get("clues_main"),
            BOX_COUNT_KEY: row.get("clues_opposite"),  # None on a pages.sqlite built before MCP2
            "left_out_not_approved": int(left_out.get("not_approved", 0) or 0),
            "left_out_no_test_in_people": int(left_out.get("unclear_link", 0) or 0)}


def optional(words: dict, numbers: dict) -> Tuple[dict, dict]:
    """Ticket SAFE8. The count of the supporting box is in an answer only when that box holds something, so the
    answer of a page with no such box is what it was."""
    if numbers.get(SUPPORTING_KEY):
        return words, numbers
    return tuple({k: v for k, v in one.items() if k != SUPPORTING_KEY} for one in (words, numbers))


NOTE_KEYS = ("proof_note", "limit_note", "withdrawal_note", "wider_label_note", "hand_note",
             "label_note")  # approved_card's order


def _medicine_url(card: dict, links: Optional[Dict[str, str]]) -> Optional[str]:
    slug = (links or {}).get(card.get("id"))
    return f"{SITE}/medicine/{slug}" if slug else None


def _study_links(card: dict) -> List[str]:
    """The links of a trial card's study rows, and its "All n trials" link, as _studies_holder draws them."""
    rows = disease_page._shown_studies(card)
    links = [t["url"] for t in rows if t.get("url")]
    if rows and (card.get("study_total") or 0) > 3 and card.get("studies_url"):
        links.append(card["studies_url"])
    return links


def _source_link(card: dict, rows: list) -> List[str]:
    """disease_page._source: the card's Source record, unless a study row already links it."""
    if card.get("source") and not any(t.get("url") == card["source"] for t in rows):
        return [card["source"]]
    return []


def _with_label(sources: List[str], card: dict) -> List[str]:
    """Ticket SAFE8. The links, then the one beside the card's label line when it is not among them."""
    link = card.get("label_note_url")
    return sources + [link] if link and link not in sources else sources


def _opposite_lines(card: dict) -> List[str]:
    return [p["opposite_way"] for p in card.get("proteins") or [] if p.get("opposite_way")]


def _row(name, item_id, url, sources, red, grey, hand, **more) -> dict:
    return {"name": name, "id": item_id, "url": url, "sources": sources, "red": red, "grey": grey,
            **more, "hand_corrections": hand}


def approved_row(card: dict, disease_id: str, box: str, with_year: bool,
                 links: Optional[Dict[str, str]]) -> dict:
    """One card of the Approved tab (approved_card), in the page's words."""
    sources = _source_link(card, [])
    if with_year and disease_page._year_of(card) is not None:
        first = card["first_approved"].get("source")
        if isinstance(first, str) and first:
            sources = [first] + sources  # the year's link sits above the foot
    sources = _with_label(sources, card)
    grey = [card["ctgov_note"]] if card.get("ctgov_note") else []
    grey += [card[key] for key in NOTE_KEYS if card.get(key)]
    grey += _opposite_lines(card)
    if not card.get("proteins"):
        grey.append(disease_page.NO_PATH)
    if not card.get("source"):
        grey.append(disease_page.NO_SOURCE)
    return _row(card.get("medicine") or card.get("name"), card.get("id"), _medicine_url(card, links), sources,
                card.get("warning") or None, grey, hand_entries(card.get("id"), disease_id), box=box,
                where=card.get("label") or None, proteins=_directions(card.get("proteins")))


def trial_row(card: dict, disease_id: str, box: str, links: Optional[Dict[str, str]]) -> dict:
    """One card of the In trials tab: studied_card (box "main") or trial_box_card (a folded box)."""
    rows = disease_page._shown_studies(card)
    sources = _study_links(card) + _source_link(card, rows)
    grey = [card["ctgov_note"]] if card.get("ctgov_note") else []
    more = {}
    if box == "main":
        grey += _opposite_lines(card)
        if not card.get("source"):
            no_study = bool(card.get("trial_phase"))
            grey.append(disease_page.NO_STUDY if no_study else disease_page.NO_SOURCE)
        more["proteins"] = _directions(card.get("proteins"))
    elif not card.get("source"):
        grey.append(disease_page.NO_STUDY)
    return _row(card.get("medicine") or card.get("name"), card.get("id"), _medicine_url(card, links), sources,
                None, grey, hand_entries(card.get("id"), disease_id), box=box,
                phase=card.get("trial_phase") or None, **more)


def disease_tabs(row: dict, clues: Optional[dict], links: Optional[Dict[str, str]]) -> dict:
    """The rows of the three tabs, as /disease/<slug> draws them (approved_panel, trials_panel) and as its
    script draws New clues from /api/clues (clues: that answer, or None when it was not asked)."""
    facts = row["facts"]
    disease_id = row["id"]
    page = f"/disease/{row['slug']}"
    approved = facts.get("approved") or []
    wrong_ids = facts.get("wrong_approvals_box") or []
    not_wrong, _ = disease_page._above_and_box(approved, wrong_ids)
    not_wrong, supporting = disease_page._above_and_box(not_wrong, facts.get("supporting_box"))
    main, no_regulator = disease_page._above_and_box(not_wrong, facts.get("no_regulator_box"))
    narrower, _ = disease_page._above_and_box(facts.get("narrower") or [], wrong_ids)
    wider, _ = disease_page._above_and_box(facts.get("wider_group") or [], wrong_ids)
    card_of: Dict[str, dict] = {}
    for item in approved + (facts.get("narrower") or []) + (facts.get("wider_group") or []):
        card_of[item["id"]] = item
    wrong = [card_of[i] for i in wrong_ids if i in card_of]
    with_years = any(disease_page._year_of(item) is not None for item in main)
    shown_main = disease_page._newest_first(main) if with_years else main  # the page's first order
    approved_rows = [approved_row(c, disease_id, "main", with_years, links) for c in shown_main]
    for box, cards in ((SUPPORTING_KEY, supporting), ("narrower", narrower), ("wider_group", wider),
                       ("no_regulator_record", no_regulator), ("looks_like_a_mistake", wrong)):
        approved_rows += [approved_row(c, disease_id, box, False, links) for c in cards]

    trial_rows = [trial_row(c, disease_id, "main", links) for c in facts.get("being_studied") or []]
    for box, key in (("more_in_trials", "more_in_trials"), ("new_in_trials", "new_in_trials")):
        trial_rows += [trial_row(c, disease_id, box, links) for c in facts.get(key) or []]
    only = facts.get("ctgov_only") or None
    only_items = only.get("cards") if only and isinstance(only.get("cards"), list) else []
    for item in only_items:
        line = only.get("line") or ""
        trial_rows.append(_row(item.get("name"), item.get("id"), None, [], None, [line] if line else [],
                               hand_entries(item.get("id"), disease_id), box="ctgov_only", phase=None))

    tabs = {"approved": _tab(approved_rows, page), "in_trials": _tab(trial_rows, page, "trials"),
            "new_clues": None}
    if clues is not None:
        tabs["new_clues"] = _tab(disease_clue_rows(clues, disease_id, links), page, "clues")
    return tabs


def disease_clue_rows(clues: dict, disease_id: str, links: Optional[Dict[str, str]]) -> List[dict]:
    """The New clues tab: the main clues (the ones its count counts), then the folded opposite-way box,
    each part A to Z by name. Never the page's order, and no points."""
    boxed = set(clues.get("opposite_way_box") or [])
    out = {"main": [], "opposite_way": []}
    for clue in clues.get("new_clues") or []:
        grey = _opposite_lines(clue)
        if not clue.get("source"):
            grey.append(disease_page.NO_SOURCE)
        box = "opposite_way" if clue["id"] in boxed else "main"
        out[box].append(_row(clue.get("medicine"), clue["id"], _medicine_url(clue, links),
                             [clue["source"]] if clue.get("source") else [], None, grey,
                             hand_entries(clue["id"], disease_id), box=box,
                             proteins=_directions(clue.get("proteins")), ending=clue.get("ending") or None))
    return [r for part in ("main", "opposite_way")
            for r in sorted(out[part], key=lambda r: (str(r["name"]).casefold(), r["id"]))]


def disease_answer(row: dict, clues: Optional[dict] = None, links: Optional[Dict[str, str]] = None,
                   read_on: str = "", box_count: bool = False) -> dict:
    """Every row of every tab; shaped() makes the answer that is sent. read_on: pages.sqlite's copy_built.
    box_count (ticket MCP2): also count the New clues tab's folded box, right after new_clues."""
    words = dict(DISEASE_COUNTS)
    numbers = disease_numbers(row)
    if box_count:
        words = {k: v for key, text in DISEASE_COUNTS.items() for k, v in
                 ((key, text),) + (((BOX_COUNT_KEY, BOX_COUNT_WORDS),) if key == "new_clues" else ())}
    else:
        numbers.pop(BOX_COUNT_KEY, None)
    words, numbers = optional(words, numbers)
    answer = _answer("disease", row["id"], disease_page.display_name(row["id"], row["facts"]["disease"]["name"]),
                     f"/disease/{row['slug']}", row["level"] == disease_page.LISTED, row.get("release") or "",
                     _counts(words, numbers), read_on)
    answer["tabs"] = disease_tabs(row, clues, links)
    return answer


# ---------------------------------------------------------------- medicine

def medicine_answer(row: dict, record: dict) -> dict:
    """A full page: its tab counts, its two folded boxes and its proteins tile. The short page of a
    withdrawn medicine no disease page shows has no counts."""
    extra = row["extra"]
    if row.get("page") == medicine_page.SHORT:
        counts: Dict[str, dict] = {}
        withdrawal = medicine_page.WITHDRAWAL_LINE
        warning = None
    else:
        numbers = medicine_page.numbers_of(row)
        counts = _counts(*optional(MEDICINE_COUNTS, {
            "approved": numbers["approved"], "approved_tab": numbers["approved_tab"],
            "approved_wider_group": numbers["wide"],
            "no_regulator_record": len(medicine_page.no_regulator_rows(row["diseases"])),
            SUPPORTING_KEY: len(medicine_page.supporting_rows(row["diseases"])),
            "in_trials": numbers["trials"], "proteins": numbers["proteins"]}))
        withdrawal = medicine_page.WITHDRAWAL_LINE if extra.get("database_withdrawal") else None
        warning = medicine_page.BOXED_WARNING_LINE if extra.get("boxed_warning_source") else None
    answer = _answer("medicine", row["id"], row["name"], f"/medicine/{row['slug']}", medicine_page.is_listed(row),
                     record.get("release", ""), counts, record.get("copy_built", ""))
    answer["withdrawal"] = withdrawal
    answer["boxed_warning"] = warning
    # CHEM1 adds "chemistry" (SMILES, InChIKey, its ChEMBL credit) once it merges. Absent until then.
    if row.get("page") != medicine_page.SHORT:
        answer["tabs"] = medicine_tabs(row)
    return answer


def _disease_url(slug: str, tab: str = "") -> str:
    return f"{SITE}/disease/{slug}" + (f"?tab={tab}" if tab else "")


def _linked_disease_url(entry: dict) -> Optional[str]:
    """The disease's clean address. None when that page is noindex, so the row matches the page
    (ticket LINK1). The tab's own "rest" address still names the tab; a row does not."""
    if not medicine_page.disease_may_link(entry):
        return None
    return _disease_url(entry["disease_slug"])


def medicine_disease_row(entry: dict, medicine_id: str, box: str) -> dict:
    """One card of a medicine page's Approved tab (medicine_page.disease_card), in the page's words."""
    card = entry["card"]
    grey = [card["ctgov_note"]] if card.get("ctgov_note") else []
    grey += [card[key] for key in NOTE_KEYS if card.get(key)]
    if not card.get("source"):
        grey.append(disease_page.NO_SOURCE)
    return _row(medicine_page._disease_shown(entry), entry["disease_id"], _linked_disease_url(entry),
                _with_label(_source_link(card, []), card), card.get("warning") or None, grey,
                hand_entries(medicine_id, entry["disease_id"]), box=box)


def medicine_tabs(row: dict) -> dict:
    """The rows of /medicine/<slug>'s three tabs, from the page's own functions."""
    page = f"/medicine/{row['slug']}"
    main, wide = medicine_page.split_approved(row["diseases"], row["extra"].get("wide_groups"))
    approved = [medicine_disease_row(e, row["id"], "main") for e in main]
    approved += [medicine_disease_row(e, row["id"], SUPPORTING_KEY)
                 for e in medicine_page.supporting_rows(row["diseases"])]
    approved += [medicine_disease_row(e, row["id"], "wider_group") for e in wide]
    approved += [medicine_disease_row(e, row["id"], "no_regulator_record")
                 for e in medicine_page.no_regulator_rows(row["diseases"])]
    trials = [_row(medicine_page._disease_shown(e), e["disease_id"], _linked_disease_url(e),
                   [], None, [], hand_entries(row["id"], e["disease_id"]), box="main",
                   phase=e["card"].get("trial_phase") or None)
              for e in medicine_page.trial_rows(row["diseases"], main)]
    answer = medicine_page.clues_answer(row)
    clue_rows = [c for c in row.get("clues") or [] if c.get("disease_slug")]
    clues = [_row(r["disease"], c["disease_id"], _linked_disease_url(c), [], None, [],
                  hand_entries(row["id"], c["disease_id"]), box="main", proteins=_directions(r["proteins"]))
             for r, c in zip(answer["rows"], clue_rows)]
    clues.sort(key=lambda r: (r["name"].casefold(), r["id"]))
    clue_tab = _tab(clues, page, "clues")
    clue_tab["ending"] = answer["ending"] if clues else None  # the page says the catch once, under the rows
    return {"approved": _tab(approved, page), "in_trials": _tab(trials, page, "trials"), "new_clues": clue_tab}


# ---------------------------------------------------------------- protein

def protein_answer(row: dict, record: dict, medicines: Optional[medicine_page.Medicines],
                   pages: Optional[disease_page.Pages], proteins: Optional[protein_page.Proteins] = None,
                   medicine_links: Optional[Dict[str, str]] = None) -> dict:
    """medicine_links: id -> slug for indexable medicine pages (ticket LINK1), as on the HTML page.
    proteins: proteins.sqlite, for the clue box's rows; None leaves that part absent (null)."""
    entries = protein_page.medicine_entries(row, medicines)
    named = protein_page.diseases_named(pages, [d for d, _rank, _wide in row["diseases"]])
    main, wide = protein_page.disease_rows(row, named)
    counts = _counts(PROTEIN_COUNTS, {"medicines": len(entries), "diseases": len(main), "wide_groups": len(wide)})
    answer = _answer("protein", row["id"], row["symbol"], f"/protein/{row['slug']}", protein_page.is_listed(row),
                     record.get("release", ""), counts,
                     record.get("copy_built") or (pages.record.get("copy_built", "") if pages is not None else ""),
                     full_name=row.get("name") or None)
    # Ticket PROT1. The one Swiss-Prot accession stored with the protein (Open Targets target
    # proteinIds, source uniprot_swissprot), or None. Shape drawings stay in protein_shape_ids.json.
    # "alphafold_file" is not added here.
    answer["uniprot_id"] = row.get("uniprot_id") or None
    answer["tabs"] = protein_tabs(row, entries, main, wide, medicines, pages, proteins, medicine_links)
    return answer


def _protein_disease_url(pages: Optional[disease_page.Pages], slug: str, tab: str = "") -> Optional[str]:
    if pages is None:
        return _disease_url(slug, tab)
    found = pages.by_slug(slug)
    if found is not None and not disease_page.serves_noindex(found):
        return _disease_url(slug, tab)
    return None


def protein_tabs(row: dict, entries: List[dict], main: List[dict], wide: List[dict],
                 medicines: Optional[medicine_page.Medicines], pages: Optional[disease_page.Pages],
                 proteins: Optional[protein_page.Proteins], medicine_links: Optional[Dict[str, str]]) -> dict:
    """The rows of /protein/<slug>'s three parts: its medicines (A to Z), its diseases (the page's order,
    then the wide-groups box) and the clue box (A to Z by disease, the medicines inside A to Z)."""
    page = f"/protein/{row['slug']}"
    medicine_rows = []
    for entry in entries:
        found = entry["row"]
        url = (f"{SITE}/medicine/{found['slug']}"
               if medicine_links is not None and found["id"] in medicine_links else None)
        medicine_rows.append(_row(found["name"], found["id"], url,
                                  [], None, [], hand_entries(found["id"], None), box="main",
                                  direction=entry["direction"] or "unknown"))
    disease_rows = [_row(disease_page.display_name(e["id"], e["name"]), e["id"],
                         _protein_disease_url(pages, e["slug"]), [], None, [], [],
                         box=box) for box, part in (("main", main), ("wide_groups", wide)) for e in part]
    answer = protein_page.clues_answer(row, proteins, medicines, pages, medicine_links) if proteins is not None else None
    clue_tab = None
    if answer is not None:
        named = protein_page.diseases_named(pages, [d for d, _m in proteins.clue_rows(row["id"])])
        id_of = {slug: disease_id for disease_id, (slug, _name) in named.items()}
        clues = [_row(r["disease"], id_of.get(r["slug"]), _protein_disease_url(pages, r["slug"], "clues"),
                      [], None, [], [], box="main",
                      medicines=[{"name": m["name"],
                                  "url": f"{SITE}/medicine/{m['slug']}" if m.get("slug") else None,
                                  "direction": m["direction"]} for m in r["medicines"]])
                 for r in answer["rows"]]
        clues.sort(key=lambda r: (r["name"].casefold(), r["url"] or ""))  # A to Z, as clues_answer gives them
        clue_tab = _tab(clues, page)
        clue_tab["ending"] = answer["ending"] if clues else None
    return {"medicines": _tab(medicine_rows, page), "diseases": _tab(disease_rows, page), "new_clues": clue_tab}
