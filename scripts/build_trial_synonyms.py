"""Ticket TRIALSYN1. Build moonlight/trial_synonym_links.json.

Recruiting and by-invitation trials linked to a listed disease through an
Open Targets exact synonym, for synonyms that add 20 new links or fewer.
The disease must have an Orphanet cross-reference (dbXRefs "Orphanet:") in
the pinned Open Targets 26.12 disease data. A synonym on
moonlight/trial_synonym_blocks.json is never a link.
Cleaning is scripts/trial_synonyms_report.py's and nothing else: 5 or more
characters, a synonym shared by more than one disease is dropped, and a
synonym that only repeats the disease's own name is not a second link.

Inputs, and no others. Nothing here calls ClinicalTrials.gov.
    --ot        the pinned Open Targets copy (moonlight_ot.sqlite), for exact synonyms
    --diseases  the pinned 26.12 disease parquet, for dbXRefs
    --trials    the pinned trials file of 2026-12-07 (interventional studies only)
    --pages     pages.sqlite, for which diseases are listed
    --cache     the conditions cache the report reads, offline. The trials file
                keeps no condition names, so the report's own cache is the only
                place those names are read. A missing page is an error; it is
                not fetched.

A link is kept only when the trial is already in the pinned trials file, and
the file says it is recruiting or enrolling by invitation. The title, phase,
countries and start year are read from that file.

    python3 scripts/build_trial_synonyms.py \
        --ot moonlight/moonlight_ot.sqlite \
        --diseases /tmp/trialsyn1/disease.parquet \
        --trials moonlight/trials.sqlite \
        --pages /tmp/trialsyn1/pages.sqlite \
        --cache /tmp/trialsyn1/cache \
        --out moonlight/trial_synonym_links.json
"""

import argparse
import datetime
import json
import pathlib
import sqlite3
import sys
import zlib
from typing import Dict, List, Optional, Set, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import build_trials  # noqa: E402
import trial_synonyms_report as report  # noqa: E402

from moonlight import trial_synonyms, trials  # noqa: E402

SAMPLE_N = 20
SAMPLE_SEED = 20261211
TODAY = datetime.date(2026, 12, 10)


def orphanet_ids(path: pathlib.Path) -> Set[str]:
    """Disease ids whose dbXRefs contain a value starting with "Orphanet:".
    Read from the local disease parquet. No network."""
    import duckdb
    con = duckdb.connect()
    con.execute("SET lambda_syntax='ENABLE_SINGLE_ARROW'")
    escaped = str(path).replace("'", "''")
    rows = con.execute(
        f"select id from read_parquet('{escaped}') "
        "where len(list_filter(dbXRefs, x -> starts_with(x, 'Orphanet:'))) > 0"
    ).fetchall()
    return {row[0] for row in rows}


def read_diseases(path: pathlib.Path) -> List[dict]:
    """The pinned copy's disease rows (id, name, exactSynonyms). exact is the
    copy's own JSON list of exact synonyms."""
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        rows = []
        for disease_id, name, exact in con.execute("select id, name, exact from disease"):
            synonyms = json.loads(exact) if exact else []
            if not isinstance(synonyms, list):
                synonyms = []
            rows.append({"id": disease_id, "name": name or "",
                         "exactSynonyms": [s for s in synonyms if isinstance(s, str)]})
        return rows
    finally:
        con.close()


def _open_study(blob: bytes, zdict: bytes) -> dict:
    opened = zlib.decompressobj(zdict=zdict)
    return json.loads(opened.decompress(blob) + opened.flush())


def displays_from_file(path: pathlib.Path, ncts: Set[str]) -> Dict[str, dict]:
    """Title, phases, countries, start year and status, from the pinned file."""
    if not ncts:
        return {}
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        zdict = con.execute("select zdict from meta").fetchone()[0]
        found = {}
        wanted = list(ncts)
        for start_at in range(0, len(wanted), 400):
            group = wanted[start_at:start_at + 400]
            marks = ",".join("?" * len(group))
            query = (f"select nct_id, start_date, study, countries from studies "
                     f"where nct_id in ({marks})")
            for nct, start, blob, countries in con.execute(query, group):
                section = _open_study(blob, zdict).get("protocolSection") or {}
                status = (section.get("statusModule") or {}).get("overallStatus")
                ident = section.get("identificationModule") or {}
                design = section.get("designModule") or {}
                title = ident.get("briefTitle") if isinstance(ident.get("briefTitle"), str) else ""
                phases = [phase for phase in (design.get("phases") or []) if isinstance(phase, str)]
                keyed = trials.start_key(start, TODAY)
                found[nct] = {"title": title, "phases": phases, "status": status,
                              "start_year": keyed.year if keyed else None,
                              "countries": list(json.loads(countries or "[]"))}
        return found
    finally:
        con.close()


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ot", type=pathlib.Path, required=True)
    parser.add_argument("--diseases", type=pathlib.Path, required=True)
    parser.add_argument("--trials", type=pathlib.Path, required=True)
    parser.add_argument("--pages", type=pathlib.Path, required=True)
    parser.add_argument("--cache", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, default=ROOT / "moonlight" / "trial_synonym_links.json")
    args = parser.parse_args(argv)

    print("reading diseases", flush=True)
    rows = read_diseases(args.ot)
    pages = report.read_pages(args.pages)
    listed = {disease_id for disease_id, page in pages.items() if page["level"] == "listed"}
    print(f"listed {len(listed)}", flush=True)
    index, shared = report.synonym_index(rows, listed)
    studies, in_file = report.read_trials_file(args.trials)
    print("reading conditions offline", flush=True)
    register = build_trials.fetch_register_conditions(args.cache, offline=True, log=print)
    conditions = {nct: found["conditions"] for nct, found in register.items()}
    counts_by_nct = {nct: len(found.get("conditions") or []) for nct, found in register.items()}
    exact = build_trials.register_condition_links(conditions, build_trials.disease_name_index(rows))
    matches = report.synonym_matches(conditions, index)
    new_rows, report_counts = report.new_matches(matches, exact, in_file, register, studies)
    orphanet = orphanet_ids(args.diseases)
    blocked = trial_synonyms.blocked_keys()
    eligible = trial_synonyms.eligible_rows(new_rows, orphanet, blocked)
    print(f"orphanet diseases {len(orphanet)}; eligible rows {len(eligible)} "
          f"of {len(new_rows)}; blocked synonyms {len(blocked)}", flush=True)
    rare = trial_synonyms.rare_rows(eligible, trial_synonyms.MAX_NEW_LINKS)
    # The page shows a trial only when the pinned file holds it and says it is
    # recruiting or enrolling by invitation. No other trial is fetched.
    shown_rows = [row for row in rare if row[1] in studies]
    displays = displays_from_file(args.trials, {row[1] for row in shown_rows})
    shown_rows = [row for row in shown_rows
                  if (displays.get(row[1]) or {}).get("status") in trials.SHOWN_STATUSES]
    shown = trial_synonyms.one_each(shown_rows)

    links = []
    for disease_id, nct, condition, synonym in shown:
        display = displays[nct]
        links.append({
            "disease_id": disease_id, "nct_id": nct, "condition": condition, "synonym": synonym,
            "condition_count": counts_by_nct.get(nct, 0), "status": display["status"],
            "title": display.get("title") or "", "phases": list(display.get("phases") or []),
            "countries": list(display.get("countries") or []), "start_year": display.get("start_year"),
        })

    pairs = {(link["disease_id"], link["nct_id"]) for link in links}
    at_most, more = set(), set()
    for link in links:
        (more if trial_synonyms.is_among_others(link["condition_count"]) else at_most).add(link["nct_id"])
    rare_pairs = {(row[0], row[1]) for row in rare}
    sample_rows = report.sample_rows(
        [(link["disease_id"], link["nct_id"], link["condition"], link["synonym"]) for link in links],
        SAMPLE_N, SAMPLE_SEED)
    sample = [{"disease_id": d, "nct_id": n, "condition": c, "synonym": s}
              for d, n, c, s in sample_rows]
    counts = {
        "new_links": len(pairs),
        "rare_kept_links": len(rare_pairs),
        "diseases_gaining": len({d for d, _n in pairs}),
        "trials_gaining": len({n for _d, n in pairs}),
        "trials_at_most_5_conditions": len(at_most),
        "trials_more_than_5_conditions": len(more),
        "report_pairs_new_kept": report_counts["pairs_new_kept"],
        "shared_synonyms": len(shared),
        "listed_diseases": len(listed),
    }
    barth = [link for link in links if link["disease_id"] == "MONDO_0010543"]
    print("BARTH", json.dumps([{k: link[k] for k in
                                ("nct_id", "condition", "synonym", "condition_count", "status")}
                               for link in barth], indent=1), flush=True)
    wide = [link for link in links if link["condition_count"] > 5]
    print("WIDE_EXAMPLE", json.dumps(wide[0] if wide else None, indent=1), flush=True)
    payload = {"ot_release": "26.12", "trials_run_date": "2026-12-07",
               "orphanet_xref": trial_synonyms.ORPHANET_XREF,
               "max_new_links": trial_synonyms.MAX_NEW_LINKS,
               "condition_line": trial_synonyms.CONDITION_LINE, "sample_seed": SAMPLE_SEED,
               "counts": counts, "sample": sample, "links": links}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps(counts, indent=1), flush=True)
    print(f"wrote {args.out} ({args.out.stat().st_size} bytes, {len(links)} links)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
