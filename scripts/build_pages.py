"""Ticket P4. Build pages.sqlite: every disease page's server facts.

    python scripts/build_pages.py build [--copy moonlight/moonlight_ot.sqlite]
                                        [--out pages.sqlite] [--workers N]
    python scripts/build_pages.py proof [--copy FILE] [--record FILE]
    python scripts/build_pages.py cut   --copy FILE --out CUT

One row per disease that has an address (moonlight/addresses.json "slugs"),
plus the three ids on its skip list (no slug, unlisted). A measurement has no
row (D-1 Q4 A). Each row holds what the server needs to draw the Approved and
In trials tabs exactly as the live page draws them today (DISEASE_PAGE_REVIEW.md
section 10, P4).

How a row is made: the live page's own code. For each disease the build calls
api.clues, the function behind /api/clues, inside the app's own start-up (so
every hand list in moonlight/*.json is read and checked exactly as the site
does), with Moonlight's Open Targets copy (P3's moonlight/ot_copy.py) in use.
No medicine rule is written here. The answer is then cut down:

    kept      the Approved and In trials parts of the answer, unchanged,
              except that "points" is taken off every protein (Q1 A: no
              points outside New clues; the page shows none on these tabs)
    never     new_clues, opposite_way_box, wrong_way_line (the New clues tab),
              rule_text (the New clues tab's ordering line) and recruiting
              (it depends on today's date: the 14-day rule, D-1 section 8;
              P6 works it out at request time from the trials file, which
              ships in the same image)

Any other key in the answer stops the build, so a new key is never stored
or dropped without someone deciding which it is.

No live Open Targets call. The copy answers the three questions P3 gave it,
and (ticket G17) medicines asked for by id for T7, exactly as the site does.
The other two a page asks (the disease record, its parents and children) are
answered here from the same copy (its disease table). Any other question, and any real HTTP call,
stops the build.

Numbers, worked out from the kept answer exactly as web/index.html counts its
cards (draw(): approvedCards, narrowerCards, widerCards, wrongCards,
noRegulatorCards, and the tab counts):

    approved_rows        rows in the answer's "approved" list (PAH: 13). They
                         are approved_main + approved_red_main +
                         approved_no_regulator + approved_supporting: the
                         red, no-regulator and supporting cards are drawn in their own folded boxes.
    approved_main        cards on the main Approved list (PAH: 11). Tile 1,
                         the title and the description use this one.
    approved_red_main    red cards that came from the "approved" list
    approved_narrower    the narrower box, without its red cards
    approved_wider       the wider-group box, without its red cards
    approved_red         the red "look like mistakes" box
    approved_no_regulator  the no-regulator box
    approved_supporting  (ticket SAFE8) the box "Not a treatment for this disease."
    trials_tab           the In trials tab's number (the list, both boxes,
                         and the ClinicalTrials.gov-only box)
    clues_main           the New clues tab's number (ticket D2-I): the main
                         clues, above the folded opposite-way box.
    clues_opposite       (ticket MCP2) the clues inside that folded box. These two
                         numbers are all that is stored. No clue, name or point is.

Level (D-1 section 4, Q2 A): "listed" when approved_main >= 1 or
trials_tab >= 1 or (ticket SAFE8) approved_supporting >= 1, so a page is not
lost because its cards moved to that box; otherwise "unlisted" (kept but unlisted). The ids on
addresses.json's skip list are always "unlisted".

The build record (table build) holds the release and the day the copy was
built (the copy's meta), the trials file's checked date, fingerprints of the
copy, the trials file and the hand lists, and the counts.
"""

import argparse
import datetime
import gzip
import hashlib
import json
import multiprocessing
import os
import pathlib
import resource
import sqlite3
import sys
import time
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# No Firestore from a build (the saved-answer store is not used at all here).
os.environ.setdefault("MOONLIGHT_FIRESTORE_CACHE", "0")

from moonlight import api, engine, fetch, hand_list_moves, not_diseases, ot_copy  # noqa: E402
from moonlight.records import Disease  # noqa: E402

ADDRESSES = ROOT / "moonlight" / "addresses.json"
CORRECTIONS = ROOT / "moonlight" / "corrections.json"
DEFAULT_OUT = ROOT / "moonlight" / "pages.sqlite"
SKIPPED = ("GSSO_000703", "GSSO_000705", "GSSO_000706")  # build_addresses.SKIPPED

LISTED = "listed"
UNLISTED = "unlisted"

# The answer's keys, sorted into the two piles. Anything else stops the build.
FACT_KEYS = ("disease", "about_disease", "release", "approved", "narrower", "wider_group",
             "wrong_approvals_box", "no_regulator_box", "supporting_box", "being_studied", "more_in_trials",
             "new_in_trials", "ctgov_only", "trials_count_line", "trials_sources_line",
             "all_trials", "left_out")
NEVER_KEYS = ("new_clues", "opposite_way_box", "wrong_way_line", "rule_text", "recruiting")
# Card lists whose proteins carry "points" in the API answer.
PROTEIN_CARDS = ("approved", "narrower", "wider_group", "being_studied")

SCHEMA = """
create table build(key text primary key, value text not null);
create table page(
    id                    text primary key,
    slug                  text unique,
    level                 text not null check (level in ('listed', 'unlisted')),
    name                  text not null,
    release               text not null,
    corrections           integer not null,
    approved_rows         integer not null,
    approved_main         integer not null,
    approved_red_main     integer not null,
    approved_narrower     integer not null,
    approved_wider        integer not null,
    approved_red          integer not null,
    approved_no_regulator integer not null,
    approved_supporting   integer not null,
    trials_tab            integer not null,
    clues_main            integer not null,
    clues_opposite        integer not null,
    proteins_total        integer not null,
    facts                 text not null,
    proteins              text not null
);
create index page_by_level on page(level);
"""


class BuildError(RuntimeError):
    """Something the build must not guess about. Nothing is written."""


class LiveCall(BuildError):
    """The build tried to ask live Open Targets."""


# --------------------------------------------------- answers from the copy

def _disease_row(copy: ot_copy.Copy, disease_id: str):
    return copy.one("select id, name, description, exact, related, narrow, broad, parents, children "
                    "from disease where id = ?", (disease_id,))


def _relations(row) -> List[dict]:
    groups = []
    for relation, terms in zip(("hasExactSynonym", "hasRelatedSynonym", "hasNarrowSynonym",
                                "hasBroadSynonym"), row[3:7]):
        terms = json.loads(terms or "[]")
        if terms:
            groups.append({"relation": relation, "terms": terms})
    return groups


def _entries(copy: ot_copy.Copy, ids_json: str) -> List[dict]:
    found = []
    for entry_id in json.loads(ids_json or "[]"):
        named = copy.one("select name from disease where id = ?", (entry_id,))
        if named is None:
            raise BuildError(f"the copy names {entry_id} as a parent or child but has no row for it")
        found.append({"id": entry_id, "name": named[0]})
    return found


def answer_from_copy(body: dict, copy: Optional[ot_copy.Copy] = None) -> dict:
    """fetch._post_json for a build: the disease record, its family and the
    T7 medicine question, from the copy. Anything else is a live call."""
    copy = copy or ot_copy.current()
    if copy is None:
        raise BuildError("no Open Targets copy is open")
    query, variables = body["query"], body.get("variables") or {}
    if query == fetch.DISEASE_QUERY:
        row = _disease_row(copy, variables["diseaseId"])
        if row is None:
            return {"data": {"disease": None}}
        return {"data": {"disease": {"id": row[0], "name": row[1], "description": row[2],
                                     "synonyms": _relations(row)}}}
    if query == fetch.FAMILY_QUERY:
        row = _disease_row(copy, variables["diseaseId"])
        if row is None:
            return {"data": {"disease": None}}
        return {"data": {"disease": {"id": row[0], "name": row[1],
                                     "parents": _entries(copy, row[7]),
                                     "children": _entries(copy, row[8])}}}
    if query.startswith("query Drugs("):
        return {"data": {key: copy._drug_core(drug_id) for key, drug_id in variables.items()}}
    raise LiveCall(f"the build would ask live Open Targets: {query.strip()[:70]!r}")


def refuse_http(body: dict) -> dict:
    raise LiveCall("the build tried a real HTTP call to Open Targets")


# ------------------------------------------------------------- one page

def _strip_points(cards: Iterable[dict]) -> List[dict]:
    out = []
    for card in cards:
        card = dict(card)
        if "proteins" in card:
            card["proteins"] = [{k: v for k, v in p.items() if k != "points"} for p in card["proteins"]]
        out.append(card)
    return out


def facts_of(answer: dict) -> dict:
    """The kept part of an /api/clues answer (see the top of this file)."""
    unknown = sorted(set(answer) - set(FACT_KEYS) - set(NEVER_KEYS))
    if unknown:
        raise BuildError(f"/api/clues sent keys nobody has sorted into facts or never: {unknown}")
    facts = {key: answer[key] for key in FACT_KEYS if key in answer}
    for key in PROTEIN_CARDS:
        if key in facts:
            facts[key] = _strip_points(facts[key])
    return facts


def counts_of(facts: dict) -> Dict[str, int]:
    """The page's numbers, counted the way web/index.html draw() counts cards."""
    approved = facts.get("approved", [])
    wrong = set(facts.get("wrong_approvals_box") or [])
    no_record = set(facts.get("no_regulator_box") or [])
    not_wrong = [c for c in approved if c["id"] not in wrong]
    beside = set(facts.get("supporting_box") or [])  # ticket SAFE8
    main = [c for c in not_wrong if c["id"] not in no_record and c["id"] not in beside]
    narrower = [c for c in facts.get("narrower") or [] if c["id"] not in wrong]
    wider = [c for c in facts.get("wider_group") or [] if c["id"] not in wrong]
    with_card = {c["id"] for c in approved + (facts.get("narrower") or []) + (facts.get("wider_group") or [])}
    red = [i for i in facts.get("wrong_approvals_box") or [] if i in with_card]
    boxed = [c for c in not_wrong if c["id"] in no_record]
    only = len((facts.get("ctgov_only") or {}).get("cards") or [])
    trials = (len(facts.get("being_studied") or []) + len(facts.get("more_in_trials") or [])
              + len(facts.get("new_in_trials") or []) + only)
    red_main = [c for c in approved if c["id"] in wrong]
    return {"approved_rows": len(approved), "approved_main": len(main), "approved_red_main": len(red_main),
            "approved_narrower": len(narrower),
            "approved_wider": len(wider), "approved_red": len(red),
            "approved_no_regulator": len(boxed),
            "approved_supporting": len([c for c in not_wrong if c["id"] in beside]),
            "trials_tab": trials}


def clues_main_of(answer: dict) -> int:
    """Ticket D2-I. How many New clues the page's tab counts: the clues above the folded opposite-way
    box, as web/index.html draw() counts them (aboveCards). Only this number is kept; no clue is."""
    boxed = set(answer.get("opposite_way_box") or [])
    return len([clue for clue in answer.get("new_clues") or [] if clue["id"] not in boxed])


def clues_opposite_of(answer: dict) -> int:
    """Ticket MCP2. How many New clues sit in the folded opposite-way box: the rest of the tab's rows, so
    clues_main_of + clues_opposite_of is every clue the page holds. Only this number is kept."""
    boxed = set(answer.get("opposite_way_box") or [])
    return len([clue for clue in answer.get("new_clues") or [] if clue["id"] in boxed])


def level_of(disease_id: str, counts: Dict[str, int]) -> str:
    """D-1 section 4 (Q2 A). Ticket LIST1: a process, trait or broad label on
    moonlight/not_diseases.json is unlisted, unless it has a main Approved card.
    Ticket SAFE8: a card in the supporting box counts here as one on the main list does."""
    approved = counts["approved_main"] + counts.get("approved_supporting", 0)
    if disease_id in SKIPPED or not_diseases.unlists(disease_id, approved):
        return UNLISTED
    return LISTED if approved >= 1 or counts["trials_tab"] >= 1 else UNLISTED


def proteins_of(disease: Disease) -> Tuple[List[dict], int]:
    """The top 25 in the copy's order, with symbol, full name, id and the
    evidence kinds the engine's line names (engine.evidence_ids). No score."""
    copy = ot_copy.current()
    with fetch.page(disease.id):
        targets = fetch.fetch_targets(disease, api.TOP_TARGETS)
    total = copy.one("select n from association_count where disease_id = ?", (disease.id,))
    return ([{"id": t.id, "symbol": t.symbol, "name": t.name, "evidence": list(engine.evidence_ids(t))}
             for t in targets], total[0] if total else len(targets))


def _read_list(name: str) -> list:
    """The one place a hand list is read here. Tests replace this."""
    return json.loads((ROOT / "moonlight" / f"{name}.json").read_text(encoding="utf-8"))


def _corrections_by_disease() -> Dict[str, int]:
    """Hand corrections per disease page: corrections.json, (ticket SAFE8) label_lines.json, and (ticket CORR3)
    source_overrides.json and the card_notes.json entries that name a disease. A note for "*" is counted by _corrections_here."""
    counted: Dict[str, int] = {}
    for name in ("corrections", "source_overrides", "card_notes", "label_lines"):
        for row in _read_list(name):
            if row["disease_id"] == "*":
                continue
            for disease_id in hand_list_moves.applies_to(row["disease_id"]):  # ticket OT2 (MAIN 9)
                counted[disease_id] = counted.get(disease_id, 0) + 1
    return counted


def _corrections_here(disease_id: str, facts: dict, counted: Dict[str, int]) -> int:
    """The page's hand-corrections count: counted[disease_id], and one for each card note for every page
    whose medicine has a card on this page (Approved tab, main list or either folded box)."""
    cards = {c["id"] for key in ("approved", "narrower", "wider_group") for c in facts.get(key) or []}
    everywhere = sum(1 for row in _read_list("card_notes")
                     if row["disease_id"] == "*" and row["medicine_id"] in cards)
    return counted.get(disease_id, 0) + everywhere


_CORRECTIONS: Dict[str, int] = {}


def build_row(disease_id: str, slug: Optional[str]) -> dict:
    """One row, from api.clues (the /api/clues function). The app must be
    started (start_app) and fetch's door must be answer_from_copy."""
    with fetch.page(disease_id) as source:
        if source != fetch.COPY:
            raise BuildError(f"{disease_id} is not in the Open Targets copy")
    return _row_and_answer(disease_id, slug)[0]


def _row_and_answer(disease_id: str, slug: Optional[str]) -> Tuple[dict, dict]:
    answer = api.clues(disease_id)
    facts = facts_of(answer)
    if facts.get("release") != ot_copy.release():
        raise BuildError(f"{disease_id}: the page's release {facts.get('release')!r} is not the copy's")
    counts = counts_of(facts)
    counts["clues_main"] = clues_main_of(answer)
    counts["clues_opposite"] = clues_opposite_of(answer)
    disease = Disease(id=facts["disease"]["id"], name=facts["disease"]["name"])
    proteins, total = proteins_of(disease)
    return {"id": disease_id, "slug": slug, "level": level_of(disease_id, counts),
            "name": disease.name, "release": facts["release"],
            "corrections": _corrections_here(disease_id, facts, _CORRECTIONS), **counts,
            "proteins_total": total, "facts": facts, "proteins": proteins}, answer


def clue_links_of(answer: dict) -> List[dict]:
    """Ticket MED3. The link rows a medicine page's New clues tab is drawn from: for each main New
    clue of this page (the ones its tab counts, clues_main_of), the medicine's id and the proteins
    of its path with their direction. No points, no name, no explanation. Never put in pages.sqlite
    (Q1 A): build() writes them to their own file, and only when asked to."""
    boxed = set(answer.get("opposite_way_box") or [])
    return [{"id": clue["id"],
             "proteins": [{"symbol": p.get("symbol"), "direction": p.get("direction"),
                           "machine": p.get("machine"), "piece_of_machine": p.get("piece_of_machine")}
                          for p in clue.get("proteins") or []]}
            for clue in answer.get("new_clues") or [] if clue["id"] not in boxed]


# -------------------------------------------------------- the app, offline

_client = None


def start_app(copy_path: pathlib.Path) -> None:
    """Point at the copy, close fetch's door to live, and start the app the
    way the site starts (every hand list read and checked, the trials file
    and the disease-search file opened)."""
    global _client, _CORRECTIONS
    os.environ[ot_copy.FILE_ENV] = str(copy_path)
    ot_copy.forget()
    if ot_copy.current() is None:
        raise BuildError(f"the Open Targets copy at {copy_path} cannot be opened")
    fetch._post_json = answer_from_copy
    fetch._send = refuse_http
    _CORRECTIONS = _corrections_by_disease()
    from fastapi.testclient import TestClient
    _client = TestClient(api.app)
    _client.__enter__()


def stop_app() -> None:
    global _client
    if _client is not None:
        _client.__exit__(None, None, None)
        _client = None


_KEEP_CLUE_LINKS = False  # ticket MED3: set by build(clue_links=...), in this process and in each worker
CLUE_LINKS_KEY = "clue_links"
CLUE_LINKS_ENV = "MOONLIGHT_CLUE_LINKS"  # the Dockerfile sets it for the build step only (an ARG)  # rides on the row's JSON from the worker; taken off before the row is stored


def _worker_start(copy_path: str, keep_clue_links: bool = False) -> None:
    global _KEEP_CLUE_LINKS
    _KEEP_CLUE_LINKS = keep_clue_links
    start_app(pathlib.Path(copy_path))


def _worker_row(item: Tuple[str, Optional[str]]) -> Tuple[str, Optional[str], Optional[str]]:
    disease_id, slug = item
    try:
        if _KEEP_CLUE_LINKS:
            with fetch.page(disease_id) as source:
                if source != fetch.COPY:
                    raise BuildError(f"{disease_id} is not in the Open Targets copy")
            row, answer = _row_and_answer(disease_id, slug)
            row[CLUE_LINKS_KEY] = clue_links_of(answer)
        else:
            row = build_row(disease_id, slug)
        return disease_id, json.dumps(row, ensure_ascii=False, separators=(",", ":")), None
    except Exception as error:  # reported with its id; the build then fails
        return disease_id, None, f"{type(error).__name__}: {error}"


# --------------------------------------------------------------- the file

def pages_wanted(addresses: dict) -> List[Tuple[str, Optional[str]]]:
    """Every id with a slug, plus the skip list (no slug). Sorted by id."""
    wanted = dict(addresses["slugs"])
    measurements = set(addresses.get("measurements") or ())
    for disease_id in SKIPPED:
        if disease_id in wanted:
            raise BuildError(f"{disease_id} is on the skip list but has a slug")
        wanted[disease_id] = None
    clash = measurements & set(wanted)
    if clash:
        raise BuildError(f"ids are both measurements and pages: {sorted(clash)[:5]}")
    return sorted(wanted.items())


def sha256_of(path: pathlib.Path) -> str:
    feed = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            feed.update(block)
    return feed.hexdigest()


def hand_lists_fingerprint(root: pathlib.Path = ROOT) -> str:
    """SHA-256 over every moonlight/*.json and moonlight/disease_search.sqlite,
    in sorted path order, as version.py feeds files ("<path>\\n<bytes>\\n")."""
    feed = hashlib.sha256()
    files = sorted([*root.glob("moonlight/*.json"), root / "moonlight" / "disease_search.sqlite"])
    for path in files:
        if path.is_file():
            feed.update(path.relative_to(root).as_posix().encode() + b"\n" + path.read_bytes() + b"\n")
    return feed.hexdigest()


def write_rows(out: pathlib.Path, rows: Iterable[dict], record: Dict[str, str]) -> Dict[str, int]:
    out = pathlib.Path(out)
    temporary = out.with_name(out.name + ".part")
    if temporary.exists():
        temporary.unlink()
    lite = sqlite3.connect(temporary)
    lite.executescript(SCHEMA)
    levels = {LISTED: 0, UNLISTED: 0}
    for row in rows:
        levels[row["level"]] += 1
        lite.execute("insert into page values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
            row["id"], row["slug"], row["level"], row["name"], row["release"], row["corrections"],
            row["approved_rows"], row["approved_main"], row["approved_red_main"], row["approved_narrower"], row["approved_wider"], row["approved_red"],
            row["approved_no_regulator"], row.get("approved_supporting", 0), row["trials_tab"], row["clues_main"], row.get("clues_opposite", 0),
            row["proteins_total"],
            json.dumps(row["facts"], ensure_ascii=False, separators=(",", ":")),
            json.dumps(row["proteins"], ensure_ascii=False, separators=(",", ":"))))
    record = {**record, "rows": str(sum(levels.values())), "listed": str(levels[LISTED]),
              "unlisted": str(levels[UNLISTED])}
    lite.executemany("insert into build values (?, ?)", sorted(record.items()))
    lite.commit()
    lite.execute("vacuum")
    lite.close()
    os.replace(temporary, out)
    return levels


def write_clue_links(path: pathlib.Path, links: Dict[str, list], record: Dict[str, str]) -> None:
    """One JSON line per disease that has a link row, sorted by id, after one line that says which
    copy and hand lists they came from (the medicine build checks it against pages.sqlite)."""
    path = pathlib.Path(path)
    temporary = path.with_name(path.name + ".part")
    with open(temporary, "w", encoding="utf-8") as handle:
        head = {key: record.get(key, "") for key in ("release", "copy_sha256", "hand_lists_sha256", "built")}
        handle.write(json.dumps({"record": head}, separators=(",", ":")) + "\n")
        for disease_id in sorted(links):
            if links[disease_id]:
                handle.write(json.dumps({"disease_id": disease_id, "clues": links[disease_id]},
                                        ensure_ascii=False, separators=(",", ":")) + "\n")
    os.replace(temporary, path)


def build_record(copy_path: pathlib.Path) -> Dict[str, str]:
    copy = ot_copy.Copy(copy_path)
    meta = dict(copy.rows("select key, value from meta"))
    checked = api._trials.checked if api._trials is not None else ""
    trials_path = pathlib.Path(api.trials.TRIALS_PATH)
    return {"release": copy.release, "copy_built": meta.get("built", ""),
            "copy_sha256": sha256_of(copy_path),
            "trials_checked": checked,
            "trials_sha256": sha256_of(trials_path) if trials_path.is_file() else "",
            "hand_lists_sha256": hand_lists_fingerprint(),
            "built": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "schema": "p4-2"}


def build(copy_path: pathlib.Path, out: pathlib.Path, wanted: Sequence[Tuple[str, Optional[str]]],
          workers: int = 1, log: Callable[[str], None] = print,
          clue_links: Optional[pathlib.Path] = None) -> Dict[str, int]:
    """Every wanted page, then the file. Any failed page: nothing is written.
    Ticket MED3: clue_links names a second file (never pages.sqlite) that gets each page's
    New clue link rows (clue_links_of), one JSON line per disease, for the medicine pages' build."""
    global _KEEP_CLUE_LINKS
    _KEEP_CLUE_LINKS = clue_links is not None
    links: Dict[str, list] = {}
    copy_path = pathlib.Path(copy_path)
    started = time.monotonic()
    rows: Dict[str, str] = {}
    failed: Dict[str, str] = {}

    def take(result):
        disease_id, text, error = result
        if error:
            failed[disease_id] = error
        else:
            if clue_links is not None:
                row = json.loads(text)
                links[disease_id] = row.pop(CLUE_LINKS_KEY)
                text = json.dumps(row, ensure_ascii=False, separators=(",", ":"))
            rows[disease_id] = text
        done = len(rows) + len(failed)
        if done % 1000 == 0:
            log(f"{done} of {len(wanted)} pages, {time.monotonic() - started:.0f} s")

    if workers <= 1:
        start_app(copy_path)
        try:
            record = build_record(copy_path)
            for item in wanted:
                take(_worker_row(item))
        finally:
            stop_app()
    else:
        start_app(copy_path)  # the record reads the same files the workers will
        try:
            record = build_record(copy_path)
        finally:
            stop_app()
        context = multiprocessing.get_context("spawn")
        with context.Pool(workers, initializer=_worker_start,
                          initargs=(str(copy_path), clue_links is not None)) as pool:
            for result in pool.imap_unordered(_worker_row, wanted, chunksize=8):
                take(result)
    if failed:
        for disease_id, error in sorted(failed.items())[:20]:
            log(f"FAILED {disease_id}: {error}")
        raise BuildError(f"{len(failed)} pages failed; nothing was written")
    levels = write_rows(out, (json.loads(rows[i]) for i, _ in wanted), record)
    if clue_links is not None:
        write_clue_links(clue_links, links, record)
    log(f"rows {sum(levels.values())}: listed {levels[LISTED]}, kept but unlisted {levels[UNLISTED]}; "
        f"measurements have no row; {time.monotonic() - started:.0f} s")
    return levels


def summary(out: pathlib.Path) -> dict:
    """Level counts and the kept-but-unlisted breakdown of PAGE_STRUCTURE.md section 2."""
    lite = sqlite3.connect(f"{pathlib.Path(out).resolve().as_uri()}?mode=ro", uri=True)
    q = lambda sql: lite.execute(sql).fetchone()[0]  # noqa: E731
    found = {
        "rows": q("select count(*) from page"),
        "listed": q("select count(*) from page where level = 'listed'"),
        "listed_with_approval": q("select count(*) from page where level = 'listed' and approved_main > 0"),
        "listed_trials_only": q("select count(*) from page where level = 'listed' and approved_main = 0"),
        "unlisted": q("select count(*) from page where level = 'unlisted'"),
        "unlisted_boxes_only": q("select count(*) from page where level = 'unlisted' and "
                                 "(approved_narrower + approved_wider + approved_red + approved_no_regulator) > 0"),
        "unlisted_proteins_only": q("select count(*) from page where level = 'unlisted' and "
                                    "(approved_narrower + approved_wider + approved_red + approved_no_regulator) = 0 "
                                    "and proteins_total > 0"),
        "unlisted_nothing": q("select count(*) from page where level = 'unlisted' and "
                              "(approved_narrower + approved_wider + approved_red + approved_no_regulator) = 0 "
                              "and proteins_total = 0"),
        "unlisted_red_or_no_regulator_main_empty": q(
            "select count(*) from page where level = 'unlisted' and (approved_red + approved_no_regulator) > 0"),
        "skipped_unlisted": q("select count(*) from page where slug is null and level = 'unlisted'"),
    }
    lite.close()
    return found


# -------------------------------------------------------------- the proof

# The 11 diseases of fixtures/ot_copy_p2, plus the ticket's four (rheumatoid
# arthritis is already among the 11).
PROOF_DISEASES = (
    "MONDO_0002050", "MONDO_0004979", "MONDO_0005027", "MONDO_0005148", "MONDO_0005180",
    "MONDO_0005249", "MONDO_0008383", "MONDO_0011996", "MONDO_0015924", "MONDO_0018874",
    "MONDO_0018912",
    "MONDO_0018013",  # complement 3 glomerulopathy
    "MONDO_0017148",  # heritable pulmonary arterial hypertension
    "MONDO_0010383",  # fragile X syndrome
    # Not asked for by the ticket: the four diseases of the T7 disease-search
    # file, the only pages that ask for medicines by id (answered from the copy).
    "MONDO_0007254", "MONDO_0009061", "MONDO_0018646", "MONDO_0100339",
)
LIVE_ASKED = (fetch.DISEASE_QUERY, fetch.FAMILY_QUERY)


def _is_live_question(body: dict) -> bool:
    # Ticket G17: a medicine asked for by id ("query Drugs(") is no longer one.
    # On a copy page it is read from the copy, so asking live for it is a mix.
    return body["query"] in LIVE_ASKED


def api_from_copy(disease_id: str, live: Callable[[dict], dict]) -> dict:
    """What /api/clues gives today with the copy in use: the copy's three
    questions from the copy, the rest from live (or saved live answers).
    Through the real endpoint, in the started app."""
    def door(body):
        if not _is_live_question(body):
            raise LiveCall(f"the copy should have answered: {body['query'].strip()[:60]!r}")
        return live(body)
    fetch._post_json = door
    try:
        response = _client.get("/api/clues", params={"disease_id": disease_id})
        if response.status_code != 200:
            raise BuildError(f"/api/clues {disease_id}: {response.status_code} {response.text[:200]}")
        return response.json()
    finally:
        fetch._post_json = answer_from_copy


def compare(row: dict, page: dict) -> dict:
    """The row against the page's answer cut the same way."""
    page_facts = facts_of(page)
    keys = sorted(set(page_facts) | set(row["facts"]))
    differ = [k for k in keys if row["facts"].get(k) != page_facts.get(k)]
    counts = counts_of(page_facts)
    return {"same": not differ, "differ": differ,
            "counts_same": all(row[k] == v for k, v in counts.items()),
            "approved_rows": row["approved_rows"], "approved_red_main": row["approved_red_main"],
            "approved_narrower": row["approved_narrower"],
            "approved_main": row["approved_main"],
            "approved_wider": row["approved_wider"], "approved_red": row["approved_red"],
            "approved_no_regulator": row["approved_no_regulator"],
            "approved_supporting": row["approved_supporting"], "trials_tab": row["trials_tab"],
            "cards": sum(len(row["facts"].get(k) or []) for k in (
                "approved", "narrower", "wider_group", "being_studied", "more_in_trials", "new_in_trials")),
            "warnings": sum(1 for k in ("approved", "narrower", "wider_group")
                            for c in row["facts"].get(k) or [] if "warning" in c),
            "corrections": row["corrections"], "level": row["level"]}


def proof(copy_path: pathlib.Path, live: Callable[[dict], dict], disease_ids: Sequence[str] = PROOF_DISEASES,
          slugs: Optional[Dict[str, str]] = None) -> Dict[str, dict]:
    """Each disease: the build's row against /api/clues from the copy."""
    slugs = slugs if slugs is not None else json.loads(ADDRESSES.read_text())["slugs"]
    start_app(copy_path)
    try:
        result = {}
        for disease_id in disease_ids:
            api.forget_answers()
            row = build_row(disease_id, slugs.get(disease_id))
            api.forget_answers()
            page = api_from_copy(disease_id, live)
            result[disease_id] = {"name": row["name"], **compare(row, page)}
        return result
    finally:
        stop_app()


def proof_table(result: Dict[str, dict]) -> str:
    yes = {True: "yes", False: "NO"}
    lines = ["| Disease | Same cards, order, words, warnings, corrections | Cards | API approved rows | Main | "
             "Red (from approved) | No regulator | Narrower | Wider | Red (all) | In trials tab | "
             "Corrections | Level |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for disease_id, d in result.items():
        same = yes[d["same"] and d["counts_same"]] + ("" if d["same"] else f" ({', '.join(d['differ'])})")
        lines.append(f"| {d['name']} ({disease_id}) | {same} | {d['cards']} | {d['approved_rows']} | "
                     f"{d['approved_main']} | {d['approved_red_main']} | {d['approved_no_regulator']} | "
                     f"{d['approved_narrower']} | {d['approved_wider']} | {d['approved_red']} | "
                     f"{d['trials_tab']} | {d['corrections']} | {d['level']} |")
    return "\n".join(lines)


_REAL_SEND = fetch._send
_REAL_POST = fetch._post_json


def live_open_targets(body: dict) -> dict:
    """One question to live Open Targets, through fetch's own door (its saved
    answers and its rules), for the proof only."""
    refused = fetch._send
    fetch._send = _REAL_SEND
    try:
        return _REAL_POST(body)
    finally:
        fetch._send = refused


class Recorder:
    """The live answers a proof run asked for, kept for the offline test."""

    def __init__(self, ask: Callable[[dict], dict]):
        self.ask = ask
        self.saved: Dict[str, dict] = {}

    def __call__(self, body: dict) -> dict:
        key = json.dumps(body, sort_keys=True)
        if key not in self.saved:
            self.saved[key] = self.ask(body)
        return self.saved[key]


def saved_live(path: pathlib.Path) -> Callable[[dict], dict]:
    saved = json.loads(gzip.decompress(pathlib.Path(path).read_bytes()))

    def answer(body):
        key = json.dumps(body, sort_keys=True)
        if key not in saved:
            raise LiveCall(f"no saved live answer for {body['query'].strip()[:60]!r} {body.get('variables')}")
        return saved[key]
    return answer


# --------------------------------------------------------------- the cut

def cut(source: pathlib.Path, out: pathlib.Path, disease_ids: Sequence[str]) -> Dict[str, int]:
    """A small copy holding everything these diseases' pages read: the
    disease rows and their parents' and children's, the top 25 and their
    proteins' medicines, every medicine's own rows (indications, warnings,
    mechanisms), and the lists of the diseases and their neighbours."""
    out = pathlib.Path(out)
    if out.exists():
        out.unlink()
    schema = ot_copy_schema()
    lite = sqlite3.connect(out.resolve().as_uri(), uri=True)
    lite.executescript(schema["tables"])
    lite.execute("attach database ? as src", (f"{pathlib.Path(source).resolve().as_uri()}?mode=ro",))
    lite.execute("create temp table want(id text primary key)")
    lite.executemany("insert into want values (?)", [(d,) for d in disease_ids])
    # T7 asks for the disease-search file's medicines by id (answer_from_copy).
    lite.execute("create temp table asked_by_id(id text primary key)")
    search = sqlite3.connect(f"{(ROOT / 'moonlight' / 'disease_search.sqlite').resolve().as_uri()}?mode=ro", uri=True)
    lite.executemany("insert or ignore into asked_by_id values (?)",
                     search.execute("select medicine_id from found where medicine_id is not null").fetchall())
    search.close()
    steps = [
        "create temp table near(id text primary key)",
        "insert or ignore into near select id from want",
        "insert or ignore into near select j.value from src.disease d, json_each(d.parents) j "
        "where d.id in (select id from want)",
        "insert or ignore into near select j.value from src.disease d, json_each(d.children) j "
        "where d.id in (select id from want)",
        "insert into meta select * from src.meta",
        "insert into disease select * from src.disease where id in (select id from near)",
        "insert into association_count select * from src.association_count where disease_id in (select id from want)",
        "insert into top_target select * from src.top_target where disease_id in (select id from want)",
        "insert into top_target_kind select * from src.top_target_kind where disease_id in (select id from want)",
        "insert into target select * from src.target where id in (select target_id from top_target)",
        "insert into target_drug select * from src.target_drug where target_id in (select id from target)",
        "create temp table keep_drug(id text primary key)",
        "insert or ignore into keep_drug select drug_id from src.indication where disease_id in (select id from near)",
        "insert or ignore into keep_drug select drug_id from target_drug",
        "insert or ignore into keep_drug select id from asked_by_id",
        "insert or ignore into keep_drug select parent_id from src.drug "
        "where id in (select id from keep_drug) and parent_id is not null",
        "insert or ignore into keep_drug select j.value from src.drug d, json_each(d.children) j "
        "where d.id in (select id from keep_drug)",
        "insert into drug select * from src.drug where id in (select id from keep_drug)",
        "insert into indication select * from src.indication where disease_id in (select id from near) "
        "or drug_id in (select id from drug)",
        # A list's reports are read only for the lists of the diseases and
        # their neighbours; a protein's medicine reads its own row's reports.
        "insert into indication_report select * from src.indication_report where indication_seq in "
        "(select seq from indication where disease_id in (select id from near))",
        "insert into target_drug_report select * from src.target_drug_report "
        "where target_drug_seq in (select seq from target_drug)",
        "insert into report select * from src.report where seq in (select report_seq from indication_report) "
        "or seq in (select report_seq from target_drug_report)",
        "insert into drug_warning select * from src.drug_warning where drug_id in (select id from drug)",
        "insert into moa select * from src.moa where drug_id in (select id from drug)",
    ]
    for sql in steps:
        lite.execute(sql)
    lite.executescript(schema["indexes"])
    lite.commit()
    lite.execute("detach database src")
    counts = {t: lite.execute(f"select count(*) from {t}").fetchone()[0] for (t,) in lite.execute(
        "select name from sqlite_master where type = 'table' order by name").fetchall()}
    lite.execute("vacuum")
    lite.close()
    return counts


def ot_copy_schema() -> Dict[str, str]:
    """P2's own SCHEMA and INDEXES (scripts/build_ot_copy.py), not a copy."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_ot_copy", ROOT / "scripts" / "build_ot_copy.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return {"tables": module.SCHEMA, "indexes": module.INDEXES}


# ------------------------------------------------------------------ main

def _peak_mb() -> float:
    own = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    kids = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return max(own, kids) / 1024


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build")
    b.add_argument("--copy", type=pathlib.Path, default=ot_copy.DEFAULT_FILE)
    b.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
    b.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    b.add_argument("--only", nargs="*", help="build only these ids (a trial run)")
    b.add_argument("--clue-links", type=pathlib.Path,
                   default=pathlib.Path(os.environ[CLUE_LINKS_ENV]) if os.environ.get(CLUE_LINKS_ENV) else None,
                   help="ticket MED3: also write each page's New clue link rows to this file (never "
                        f"pages.sqlite). The Dockerfile names the file with {CLUE_LINKS_ENV}.")
    p = sub.add_parser("proof")
    p.add_argument("--copy", type=pathlib.Path, default=ot_copy.DEFAULT_FILE)
    p.add_argument("--record", type=pathlib.Path, help="save the live answers asked, gzipped JSON")
    p.add_argument("--saved", type=pathlib.Path, help="answer from saved live answers, no network")
    c = sub.add_parser("cut")
    c.add_argument("--copy", type=pathlib.Path, required=True)
    c.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args(argv)

    if args.command == "build":
        wanted = pages_wanted(json.loads(ADDRESSES.read_text(encoding="utf-8")))
        if args.only:
            wanted = [item for item in wanted if item[0] in set(args.only)]
        started = time.monotonic()
        build(args.copy, args.out, wanted, workers=args.workers, clue_links=args.clue_links)
        print(json.dumps(summary(args.out), indent=1))
        print(f"time {time.monotonic() - started:.0f} s, peak memory of one process {_peak_mb():.0f} MB, "
              f"file {args.out.stat().st_size / 1e6:.1f} MB")
        return 0
    if args.command == "proof":
        if args.saved:
            live = saved_live(args.saved)
        else:
            live = Recorder(live_open_targets)
        result = proof(args.copy, live)
        print(proof_table(result))
        if args.record and isinstance(live, Recorder):
            args.record.parent.mkdir(parents=True, exist_ok=True)
            args.record.write_bytes(gzip.compress(json.dumps(live.saved, sort_keys=True).encode(), mtime=0))
        return 0 if all(d["same"] and d["counts_same"] for d in result.values()) else 1
    print(json.dumps(cut(args.copy, args.out, PROOF_DISEASES), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
