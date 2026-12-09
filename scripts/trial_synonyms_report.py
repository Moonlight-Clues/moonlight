"""Ticket TRIALSYN1a. REPORT ONLY: how many more (disease, trial) links the
exact synonyms of the listed diseases would give. Nothing here changes a page,
a .json, an MCP answer or the trials file; it only reads and writes two files
in docs/reports/.

    python3 scripts/trial_synonyms_report.py \\
        --diseases disease.parquet --trials moonlight/trials.sqlite \\
        --pages moonlight/pages.sqlite --cache <the refresh-trials cache> \\
        [--first FILE_OR_NAME ...] [--fetch] [--out-dir docs/reports]

Inputs (all the ones the refresh-trials job already uses)
    --diseases  the Open Targets disease parquet (OT_DISEASE_SOURCE)
    --trials    the trials file (its studies, and study_diseases = today's links)
    --cache     the build's cache; its ctgov_conditions folder holds the register's
                condition names (the trials file keeps no condition names, so
                they come from here). Without --fetch the folder is only read.
    --pages     moonlight/pages.sqlite: which diseases are listed, and each
                page's Approved and In trials counts

The rule
    * A listed disease's exactSynonyms only. Never related, broad or narrow.
    * Each synonym is cleaned with the job's rule (ticket 3.61:
      build_trials.normalize_name). One under MIN_LENGTH characters is dropped.
    * A synonym that more than one disease claims (as an exact synonym of
      another disease, or as that disease's own name) is listed and linked to
      none of them.
    * A link is kept the way the job keeps a register link (build_trials.
      keep_register_links): the trial is already in the trials file, or the
      register says it is recruiting or enrolling by invitation.
    * "New" = not an exact-name match today, and not a link the trials file
      already has.

--first takes diseases (an id such as MONDO_0005147, or a name; or a text file
with one per line, # starts a comment). Their rows come first in the CSV.

The network is used only with --fetch, through build_trials' own Fetcher.
"""

import argparse
import csv
import collections
import json
import pathlib
import random
import sqlite3
import sys
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import build_trials  # noqa: E402

MIN_LENGTH = 5
CSV_HEADER = ("disease_id", "disease_name", "trial_id", "condition", "synonym")
CSV_NAME = "trial_synonyms.csv"
SUMMARY_NAME = "trial_synonyms_summary.md"
TOP_N = 30
SAMPLE_N = 50
SAMPLE_SEED = 20261209


# ------------------------------------------------------------------ pure parts

def clean_synonyms(row: dict, min_length: int = MIN_LENGTH) -> Dict[str, str]:
    """One disease row -> {cleaned synonym: the synonym as written}. Only the
    row's exactSynonyms. A cleaned synonym under min_length characters is
    dropped. Pure."""
    found: Dict[str, str] = {}
    for written in row.get("exactSynonyms") or []:
        key = build_trials.normalize_name(written)
        if len(key) >= min_length:
            found.setdefault(key, written)
    return found


def synonym_index(rows: Sequence[dict], listed: Set[str],
                  min_length: int = MIN_LENGTH) -> Tuple[Dict[str, Dict[str, str]], Dict[str, List[str]]]:
    """Open Targets disease rows (id, name, exactSynonyms) and the listed ids ->
    (index, shared).
    index   {cleaned synonym: {disease id: the synonym as written}} for synonyms
            that belong to one listed disease only
    shared  {cleaned synonym: sorted disease ids} for synonyms more than one
            disease claims. Every disease in rows counts as a claimant (listed
            or not), and so does a disease's own name; a disease's synonym that
            is just its own name is not a second claim. Shared synonyms are
            never in index: they link to nothing. Pure."""
    claims: Dict[str, Set[str]] = {}
    written: Dict[str, Dict[str, str]] = {}
    own_names: Dict[str, Set[str]] = {}
    for row in rows:
        disease_id = row.get("id")
        if not disease_id:
            continue
        name = build_trials.normalize_name(row.get("name"))
        if name:
            own_names.setdefault(name, set()).add(disease_id)
        for key, text in clean_synonyms(row, min_length).items():
            if key == name:
                continue  # its own name again: an exact-name match already
            claims.setdefault(key, set()).add(disease_id)
            written.setdefault(key, {})[disease_id] = text
    index: Dict[str, Dict[str, str]] = {}
    shared: Dict[str, List[str]] = {}
    for key, ids in claims.items():
        everyone = ids | own_names.get(key, set())
        if len(everyone) > 1:
            shared[key] = sorted(everyone)
        elif ids & listed:
            index[key] = {disease_id: written[key][disease_id] for disease_id in ids}
    return index, shared


def synonym_matches(conditions_by_nct: Dict[str, Optional[List[str]]],
                    index: Dict[str, Dict[str, str]]) -> List[Tuple[str, str, str, str]]:
    """The register's conditions for each trial -> sorted, distinct
    (disease_id, NCT number, condition as written, synonym as written): a
    condition, cleaned, that is exactly a synonym in index. Pure."""
    found = set()
    for nct, conditions in conditions_by_nct.items():
        for condition in conditions or []:
            for disease_id, synonym in index.get(build_trials.normalize_name(condition), {}).items():
                found.add((disease_id, nct, condition, synonym))
    return sorted(found)


def new_matches(matches: Iterable[Tuple[str, str, str, str]], exact: Iterable[Tuple[str, str]],
                in_file: Iterable[Tuple[str, str]], register: Dict[str, dict],
                trials_in_file: Set[str]) -> Tuple[List[Tuple[str, str, str, str]], dict]:
    """Of the synonym matches, those that would be new. Returns (rows, counts).
    rows    matches whose (disease, trial) is neither an exact-name match nor a
            link the trials file has, and that the job's keep rule would keep
    counts  distinct pairs at each step, counts only. Pure."""
    exact, in_file = set(exact), set(in_file)
    matches = list(matches)
    pairs = {(d, n) for d, n, _, _ in matches}
    beyond_exact = pairs - exact
    new_pairs = beyond_exact - in_file
    kept_pairs = set(build_trials.keep_register_links(sorted(new_pairs), register, trials_in_file)[0])
    rows = [m for m in matches if (m[0], m[1]) in kept_pairs]
    counts = {"pairs_matched": len(pairs),
              "pairs_already_exact_name": len(pairs & exact),
              "pairs_beyond_exact_name": len(beyond_exact),
              "pairs_beyond_exact_name_already_in_file": len(beyond_exact & in_file),
              "pairs_new": len(new_pairs),
              "pairs_new_not_kept": len(new_pairs) - len(kept_pairs),
              "pairs_new_kept": len(kept_pairs),
              "rows_new_kept": len(rows),
              "diseases_gaining": len({d for d, _ in kept_pairs}),
              "trials_gaining": len({n for _, n in kept_pairs})}
    return rows, counts


def first_ids(wanted: Iterable[str], names: Dict[str, str]) -> Set[str]:
    """--first items (ids, or names in any case) -> disease ids. names is
    {id: name}. An item that is neither is ignored here (main reports it). Pure."""
    by_name = {build_trials.normalize_name(name): disease_id for disease_id, name in names.items()}
    found = set()
    for item in wanted:
        item = item.strip()
        if item in names:
            found.add(item)
        elif build_trials.normalize_name(item) in by_name:
            found.add(by_name[build_trials.normalize_name(item)])
    return found


def order_rows(rows: Iterable[Tuple[str, str, str, str]], first: Set[str], names: Dict[str, str]
               ) -> List[Tuple[str, str, str, str, str]]:
    """CSV rows (disease id, disease name, trial id, condition, synonym): the
    --first diseases first, then the rest, each by disease name, trial,
    condition. Pure."""
    made = [(d, names.get(d, ""), n, c, s) for d, n, c, s in rows]
    return sorted(made, key=lambda r: (r[0] not in first, r[1].lower(), r[0], r[2], r[3], r[4]))


def top_synonyms(rows: Iterable[Tuple[str, str, str, str]], names: Dict[str, str],
                 n: int = TOP_N) -> List[Tuple[str, str, str, int]]:
    """The n synonyms that add the most new links: (synonym as written, disease
    id, disease name, number of distinct new trials), most first, ties by
    synonym then disease id. rows are new_matches' rows. Pure."""
    trials: Dict[Tuple[str, str], Set[str]] = collections.defaultdict(set)
    for disease_id, nct, _, synonym in rows:
        trials[(synonym, disease_id)].add(nct)
    ranked = sorted(((syn, d, names.get(d, ""), len(ncts)) for (syn, d), ncts in trials.items()),
                    key=lambda r: (-r[3], r[0].lower(), r[0], r[1]))
    return ranked[:n]


def sample_rows(rows: Iterable[Tuple[str, str, str, str]], n: int = SAMPLE_N,
                seed: int = SAMPLE_SEED) -> List[Tuple[str, str, str, str]]:
    """n new links chosen at random, the same ones for the same rows and seed:
    the rows are sorted first, then random.Random(seed).sample picks, and the
    pick is shown sorted. Fewer rows than n gives them all. Pure."""
    ordered = sorted(set(rows))
    picked = random.Random(seed).sample(ordered, min(n, len(ordered)))
    return sorted(picked)


def opening_tab(approved_main: int, trials_tab: int) -> str:
    """FIRST1 as this report reads it (AWAITING KASHISH: not written down in the
    repo): a page opens on Approved when it has an approved card, and on In
    trials when Approved is empty and In trials is not. Pure."""
    if approved_main:
        return "approved"
    return "trials" if trials_tab else "empty"


def pages_that_would_open_on_trials(gaining: Set[str], pages: Dict[str, dict]) -> dict:
    """Of the diseases that gain links, how many have an empty Approved tab. Uses
    the page's own counts. Returns lists of disease ids, sorted. Pure."""
    approved_empty = sorted(d for d in gaining if d in pages and not pages[d]["approved_main"])
    return {"approved_empty": approved_empty,
            "already_open_on_trials": [d for d in approved_empty if pages[d]["trials_tab"]],
            "not_listed": sorted(d for d in gaining if d not in pages)}


# ------------------------------------------------------------------- the files

def read_pages(path: pathlib.Path) -> Dict[str, dict]:
    """{disease id: {name, level, approved_main, trials_tab}} for every page row."""
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        found = {}
        for disease_id, name, level, approved_main, trials_tab in con.execute(
                "select id, name, level, approved_main, trials_tab from page where slug is not null"):
            found[disease_id] = {"name": name, "level": level,
                                 "approved_main": int(approved_main or 0),
                                 "trials_tab": int(trials_tab or 0)}
        return found
    finally:
        con.close()


def read_trials_file(path: pathlib.Path) -> Tuple[Set[str], Set[Tuple[str, str]]]:
    """(NCT numbers of the studies, (disease id, NCT number) of study_diseases)."""
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        studies = {row[0] for row in con.execute("select nct_id from studies")}
        links = {(row[0], row[1]) for row in con.execute("select disease_id, nct_id from study_diseases")}
        return studies, links
    finally:
        con.close()


def write_csv(path: pathlib.Path, rows: Sequence[Tuple[str, ...]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(CSV_HEADER)
        writer.writerows(rows)


def summary_text(counts: dict, shared: Dict[str, List[str]], names: Dict[str, str],
                 opening: dict, first: Set[str], first_missing: Sequence[str],
                 first_rows: int, release: str, trials_run_date: str, listed_n: int,
                 synonyms_n: int, dropped_short: int, shared_cap: int = 200,
                 top: Sequence[Tuple[str, str, str, int]] = (),
                 sample: Sequence[Tuple[str, str, str, str]] = (), seed: int = SAMPLE_SEED) -> str:
    """The summary, counts only (no percentages)."""
    lines = ["# Trial synonyms: report only (ticket TRIALSYN1a)", "",
             "Nothing live changes. Counts only; a synonym is an Open Targets exact synonym, cleaned with "
             "ticket 3.61's rule, 5 characters or more.", "",
             "The full list of new links is trial_synonyms.csv. It is kept local, not in git "
             "(it is in .gitignore); run scripts/trial_synonyms_report.py to make it.", "",
             f"Open Targets release {release}; trials file of {trials_run_date}.", "",
             "## Counts", "",
             f"- Listed diseases: {listed_n}",
             f"- Exact synonyms of listed diseases that can link (cleaned, 5 or more characters, not shared): {synonyms_n}",
             f"- Synonyms dropped for being under {MIN_LENGTH} characters: {dropped_short}",
             f"- Shared synonyms (more than one disease; linked to none): {len(shared)}",
             f"- Trial links these synonyms match: {counts['pairs_matched']}",
             f"- Of those, already an exact-name match: {counts['pairs_already_exact_name']}",
             f"- Beyond exact-name matches: {counts['pairs_beyond_exact_name']}",
             f"- Of those, already a link in the trials file: {counts['pairs_beyond_exact_name_already_in_file']}",
             f"- New links: {counts['pairs_new']}",
             f"- New links the job would drop (trial not in the file, not recruiting or by invitation): "
             f"{counts['pairs_new_not_kept']}",
             f"- New links the job would keep (the CSV): {counts['pairs_new_kept']}",
             f"- CSV rows (one per condition and synonym that matched): {counts['rows_new_kept']}",
             f"- Diseases that would gain a link: {counts['diseases_gaining']}",
             f"- Trials that would gain a disease: {counts['trials_gaining']}", "",
             "## Pages that would start opening on In trials under FIRST1", "",
             "FIRST1 is PR 384, not merged yet. Its rule matches the reading used here: a listed page with "
             "0 medicines on its main Approved list and 1 or more in trials opens on In trials. "
             "PR 384 also keeps a page on Approved when it has a card in the red box or the "
             "no-regulator box; this report does not apply that exception, so it can only "
             "over-count.", "",
             f"- Diseases that would gain a link and have an empty Approved tab: {len(opening['approved_empty'])}",
             f"- Of those, already open on In trials today (nothing new): {len(opening['already_open_on_trials'])}",
             f"- Of those, no In trials card today: {len(opening['approved_empty']) - len(opening['already_open_on_trials'])}",
             f"- Diseases that would gain a link with no page row: {len(opening['not_listed'])}", ""]
    if first or first_missing:
        lines += ["## --first", "",
                  f"- Diseases found: {len(first)}", f"- Items not found: {len(first_missing)}",
                  f"- CSV rows for them (at the top): {first_rows}", ""]
        lines += [f"- not found: {item}" for item in first_missing]
        lines += [""] if first_missing else []
    lines += ["## The 30 synonyms that add the most new links", "",
              "Each line: the synonym as Open Targets writes it, its disease, and how many new trials it links.", ""]
    for number, (synonym, disease_id, name, count) in enumerate(top, 1):
        lines.append(f"{number}. {synonym}: {disease_id} {name}, {count}")
    lines += ["", f"## {len(sample)} new links chosen at random, to read", "",
              f"Seed {seed}: random.Random({seed}).sample of the sorted new links, shown sorted. "
              "The same files and seed give the same links.", "",
              "| Disease | Trial | Condition as written | Synonym |", "|---|---|---|---|"]
    for disease_id, nct, condition, synonym in sample:
        cell = lambda text: str(text).replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {disease_id} {cell(names.get(disease_id, ''))} | {nct} | {cell(condition)} | {cell(synonym)} |")
    lines += ["", "## Pages named above", ""]
    for disease_id in opening["approved_empty"]:
        lines.append(f"- {disease_id} {names.get(disease_id, '')} "
                     f"({'In trials already has a card' if disease_id in opening['already_open_on_trials'] else 'no In trials card today'})")
    lines += ["", "## Shared synonyms", "",
              "Each is claimed by the diseases listed after it. None is linked.", ""]
    for key in sorted(shared)[:shared_cap]:
        lines.append(f"- {key}: " + ", ".join(f"{d} ({names.get(d, '')})" for d in shared[key]))
    if len(shared) > shared_cap:
        lines.append(f"- … {len(shared) - shared_cap} more (the first {shared_cap} by spelling are shown)")
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------------ main

def read_first(items: Sequence[str]) -> List[str]:
    """--first values -> disease ids or names. An existing file is read, one per line."""
    wanted: List[str] = []
    for item in items:
        path = pathlib.Path(item)
        if path.is_file():
            for line in path.read_text(encoding="utf-8").splitlines():
                line = line.split("#", 1)[0].strip()
                if line:
                    wanted.append(line)
        elif item.strip():
            wanted.append(item.strip())
    return wanted


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--diseases", type=pathlib.Path, required=True)
    parser.add_argument("--trials", type=pathlib.Path, required=True)
    parser.add_argument("--pages", type=pathlib.Path, required=True)
    parser.add_argument("--cache", type=pathlib.Path, required=True)
    parser.add_argument("--first", nargs="*", default=[], metavar="FILE_OR_ID_OR_NAME")
    parser.add_argument("--fetch", action="store_true",
                        help="ask ClinicalTrials.gov for condition pages the cache lacks (default: cache only)")
    parser.add_argument("--release", default=None)
    parser.add_argument("--out-dir", type=pathlib.Path, default=ROOT / "docs" / "reports")
    args = parser.parse_args(argv)
    build_trials.use_release(args.release or build_trials.release_from_environment())

    rows = build_trials.read_ot_disease_parquet(args.diseases)
    names = {row["id"]: row.get("name") or "" for row in rows if row.get("id")}
    pages = read_pages(args.pages)
    listed = {disease_id for disease_id, page in pages.items() if page["level"] == "listed"}
    index, shared = synonym_index(rows, listed)
    short = sum(1 for row in rows if row.get("id") in listed
                for written in row.get("exactSynonyms") or []
                if 0 < len(build_trials.normalize_name(written)) < MIN_LENGTH)
    kept_synonyms = sum(len(v) for v in index.values())

    studies, in_file = read_trials_file(args.trials)
    register = build_trials.fetch_register_conditions(args.cache, not args.fetch)
    conditions = {nct: found["conditions"] for nct, found in register.items()}
    exact = build_trials.register_condition_links(conditions, build_trials.disease_name_index(rows))
    matches = synonym_matches(conditions, index)
    new_rows, counts = new_matches(matches, exact, in_file, register, studies)

    wanted = read_first(args.first)
    first = first_ids(wanted, names)
    missing = [w for w in wanted if not first_ids([w], names)]
    ordered = order_rows([(d, n, c, s) for d, n, c, s in new_rows], first, names)
    gaining = {d for d, *_ in new_rows}
    opening = pages_that_would_open_on_trials(gaining, pages)

    meta = sqlite3.connect(f"file:{args.trials}?mode=ro", uri=True)
    try:
        run_date = meta.execute("select run_date from meta").fetchone()[0]
    finally:
        meta.close()
    write_csv(args.out_dir / CSV_NAME, ordered)
    (args.out_dir / SUMMARY_NAME).write_text(
        summary_text(counts, shared, names, opening, first, missing,
                     sum(1 for r in ordered if r[0] in first), build_trials.OT_RELEASE, run_date,
                     len(listed), kept_synonyms, short,
                     top=top_synonyms(new_rows, names), sample=sample_rows(new_rows)), encoding="utf-8")
    print(json.dumps({**counts, "shared_synonyms": len(shared), **{k: len(v) for k, v in opening.items()}}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
