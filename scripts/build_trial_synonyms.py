"""Ticket TRIALSYN1. Build moonlight/trial_synonym_links.json.

Recruiting and by-invitation trials linked to a listed disease through an
Open Targets exact synonym, for synonyms that add 20 new links or fewer.
Cleaning is scripts/trial_synonyms_report.py's: 5 or more characters, and a
synonym shared by more than one disease is dropped. A synonym that is only
the disease's own name is skipped there so an exact-name match is not counted
twice. This build keeps that skip for pairs the trials file already has, and
keeps the remaining own-name matches when that name adds 20 new links or
fewer (NCT05554835 on Barth syndrome is one: the condition is the disease's
own name, and the trial is not in the trials file).

The page shows only RECRUITING and ENROLLING_BY_INVITATION. A trial filed
under more than 5 conditions is marked so the page can put it on the separate
line. Direct links already in the trials file are not written here.

    python3 scripts/build_trial_synonyms.py \
        --diseases /tmp/trialsyn1/disease.parquet \
        --trials moonlight/trials.sqlite \
        --pages /tmp/trialsyn1/pages.sqlite \
        --cache /tmp/trialsyn1/cache \
        --out moonlight/trial_synonym_links.json

Reads the conditions cache. Asks ClinicalTrials.gov only for the title, phase,
countries and start year of a shown trial that is not in the trials file.
"""

import argparse
import datetime
import json
import pathlib
import sqlite3
import sys
import urllib.parse
import zlib
from typing import Dict, List, Optional, Sequence, Set, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import build_trials  # noqa: E402
import trial_synonyms_report as report  # noqa: E402

from moonlight import trial_synonyms, trials  # noqa: E402

SAMPLE_N = 20
SAMPLE_SEED = 20261210
TODAY = datetime.date(2026, 12, 10)


def fetch_conditions(cache: pathlib.Path, folder_name: str, study_filter: str) -> Dict[str, dict]:
    """One study type's condition names, saved under the cache. The same polite
    reader as the trials build, pointed at a different filter and folder, so
    the interventional cache is left as the report read it."""
    fetcher = build_trials.Fetcher(log=print)
    folder = cache / folder_name
    found: Dict[str, dict] = {}
    token = None
    number = 0
    while True:
        file = folder / f"page_{number:05d}.json.gz"
        saved = build_trials.read_gzip_json(file) if file.exists() else None
        if saved is None or saved.get("token") != token:
            query = [("filter.advanced", study_filter),
                     ("fields", ",".join(build_trials.CONDITIONS_FIELDS)),
                     ("pageSize", str(build_trials.PAGE_SIZE)), ("format", "json")]
            if token:
                query.append(("pageToken", token))
            url = build_trials.API + "?" + urllib.parse.urlencode(query, safe=",")
            saved = {"token": token, "response": fetcher.json(url)}
            build_trials.write_gzip_json(file, saved)
            if number % 25 == 0:
                print(f"{folder_name} page {number + 1}: {len(found)} studies, {fetcher.calls} calls",
                      flush=True)
        for study in saved["response"].get("studies") or []:
            section = study.get("protocolSection") or {}
            nct = ((section.get("identificationModule") or {}).get("nctId") or "").strip().upper()
            if not nct:
                continue
            found[nct] = {"status": (section.get("statusModule") or {}).get("overallStatus"),
                          "conditions": list((section.get("conditionsModule") or {}).get("conditions") or [])}
        token = saved["response"].get("nextPageToken")
        number += 1
        if not token:
            print(f"{folder_name} STUDIES {len(found)}", flush=True)
            return found


def rare_index(index: Dict[str, Dict[str, str]], rows: Sequence[Tuple[str, str, str, str]],
               max_links: int) -> Dict[str, Dict[str, str]]:
    """The synonyms that add at most max_links distinct kept trials, including
    those that add none. index is {cleaned: {disease id: written}}."""
    counted: Dict[Tuple[str, str], Set[str]] = {}
    for disease_id, nct, _condition, synonym in rows:
        counted.setdefault((synonym, disease_id), set()).add(nct)
    kept: Dict[str, Dict[str, str]] = {}
    for cleaned, diseases in index.items():
        for disease_id, written in diseases.items():
            if len(counted.get((written, disease_id), ())) <= max_links:
                kept.setdefault(cleaned, {})[disease_id] = written
    return kept


def read_diseases(path: pathlib.Path) -> List[dict]:
    """The disease parquet as plain rows (id, name, exactSynonyms). DuckDB,
    because the build machine's pyarrow needs a newer NumPy than the app has."""
    import duckdb
    con = duckdb.connect()
    found = con.execute(
        "select id, name, exactSynonyms from read_parquet(?)", [str(path)]).fetchall()
    rows = []
    for disease_id, name, synonyms in found:
        rows.append({"id": disease_id, "name": name or "",
                     "exactSynonyms": [s for s in (synonyms or []) if isinstance(s, str)]})
    return rows


def condition_counts(register: Dict[str, dict]) -> Dict[str, int]:
    return {nct: len(found.get("conditions") or []) for nct, found in register.items()}


def shown_status(register: Dict[str, dict], nct: str) -> Optional[str]:
    status = (register.get(nct) or {}).get("status")
    return status if status in trials.SHOWN_STATUSES else None


def _open_study(blob: bytes, zdict: bytes) -> dict:
    opened = zlib.decompressobj(zdict=zdict)
    return json.loads(opened.decompress(blob) + opened.flush())


def displays_from_file(path: pathlib.Path, ncts: Set[str]) -> Dict[str, dict]:
    """Title, phases, countries, start year and status for trials the file holds."""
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


def displays_from_register(ncts: Sequence[str], cache: pathlib.Path) -> Dict[str, dict]:
    """The same fields, for trials the file does not hold. One polite batch
    read of ClinicalTrials.gov, saved under the cache so a second run is quiet."""
    ncts = sorted(set(ncts))
    saved_path = cache / "synonym_displays.json"
    if saved_path.exists():
        saved = json.loads(saved_path.read_text(encoding="utf-8"))
        if saved.get("ids") == ncts:
            return saved["displays"]
    if not ncts:
        return {}
    fetcher = build_trials.Fetcher(log=print)
    displays: Dict[str, dict] = {}
    for number, group in enumerate(build_trials.batches(ncts)):
        page = fetcher.batch(group)
        for study in page.get("studies") or []:
            section = study.get("protocolSection") or {}
            nct = ((section.get("identificationModule") or {}).get("nctId") or "").strip().upper()
            if not nct:
                continue
            status_module = section.get("statusModule") or {}
            design = section.get("designModule") or {}
            start = (status_module.get("startDateStruct") or {}).get("date")
            keyed = trials.start_key(start if isinstance(start, str) else None, TODAY)
            title = (section.get("identificationModule") or {}).get("briefTitle")
            displays[nct] = {
                "title": title if isinstance(title, str) else "",
                "phases": [phase for phase in (design.get("phases") or []) if isinstance(phase, str)],
                "status": status_module.get("overallStatus"),
                "start_year": keyed.year if keyed else None,
                "countries": build_trials.countries(study),
            }
        print(f"display batch {number + 1}: {len(displays)} studies", flush=True)
    saved_path.write_text(json.dumps({"ids": ncts, "displays": displays}, ensure_ascii=False),
                          encoding="utf-8")
    return displays


def link_record(row: Tuple[str, str, str, str], counts: Dict[str, int],
                register: Dict[str, dict], display: dict, kind: str) -> dict:
    disease_id, nct, condition, synonym = row
    return {"disease_id": disease_id, "nct_id": nct, "condition": condition, "synonym": synonym,
            "condition_count": counts.get(nct, 0), "status": register[nct]["status"],
            "kind": kind, "title": display.get("title") or "",
            "phases": list(display.get("phases") or []),
            "countries": list(display.get("countries") or []),
            "start_year": display.get("start_year")}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--diseases", type=pathlib.Path, required=True)
    parser.add_argument("--trials", type=pathlib.Path, required=True)
    parser.add_argument("--pages", type=pathlib.Path, required=True)
    parser.add_argument("--cache", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, default=ROOT / "moonlight" / "trial_synonym_links.json")
    parser.add_argument("--release", default=None)
    args = parser.parse_args(argv)
    build_trials.use_release(args.release or build_trials.release_from_environment())

    print("reading diseases", flush=True)
    rows = read_diseases(args.diseases)
    names = {row["id"]: row.get("name") or "" for row in rows if row.get("id")}
    pages = report.read_pages(args.pages)
    listed = {disease_id for disease_id, page in pages.items() if page["level"] == "listed"}
    print(f"listed {len(listed)}", flush=True)
    index, shared = report.synonym_index(rows, listed)
    studies, in_file = report.read_trials_file(args.trials)
    print("reading conditions", flush=True)
    register = build_trials.fetch_register_conditions(args.cache, offline=True, log=print)
    conditions = {nct: found["conditions"] for nct, found in register.items()}
    counts_by_nct = condition_counts(register)
    exact = build_trials.register_condition_links(conditions, build_trials.disease_name_index(rows))
    matches = report.synonym_matches(conditions, index)
    new_rows, report_counts = report.new_matches(matches, exact, in_file, register, studies)
    rare = trial_synonyms.rare_rows(new_rows, trial_synonyms.MAX_NEW_LINKS)
    # A synonym the report would keep at 20 or fewer — including one it matched
    # no interventional trial for. Observational trials attach only to these.
    synonym_rare_index = rare_index(index, new_rows, trial_synonyms.MAX_NEW_LINKS)

    own_index = trial_synonyms.unshared_own_names(rows, listed, build_trials.normalize_name)
    own_matches = report.synonym_matches(conditions, own_index)
    own_pairs = {(d, n) for d, n, _, _ in own_matches} - in_file
    own_kept = set(build_trials.keep_register_links(sorted(own_pairs), register, studies)[0])
    own_rows = [row for row in own_matches if (row[0], row[1]) in own_kept]
    own_rare = trial_synonyms.rare_rows(own_rows, trial_synonyms.MAX_NEW_LINKS)
    rare_pairs = {(row[0], row[1]) for row in rare}
    own_rare = [row for row in own_rare if (row[0], row[1]) not in rare_pairs]
    own_rare_index = rare_index(own_index, own_rows, trial_synonyms.MAX_NEW_LINKS)

    print("reading observational conditions", flush=True)
    observational = fetch_conditions(args.cache, "ctgov_conditions_observational",
                                     "AREA[StudyType]OBSERVATIONAL")
    obs_conditions = {nct: found["conditions"] for nct, found in observational.items()}
    for nct, found in observational.items():
        counts_by_nct.setdefault(nct, len(found.get("conditions") or []))
    # Already linked, or already chosen from the interventional read: not again.
    taken = set(in_file) | {(row[0], row[1]) for row in rare} | {(row[0], row[1]) for row in own_rare}
    obs_synonym = [row for row in report.synonym_matches(obs_conditions, synonym_rare_index)
                   if (row[0], row[1]) not in taken and shown_status(observational, row[1])]
    taken |= {(row[0], row[1]) for row in obs_synonym}
    obs_own = [row for row in report.synonym_matches(obs_conditions, own_rare_index)
               if (row[0], row[1]) not in taken and shown_status(observational, row[1])]
    for nct, found in observational.items():
        register.setdefault(nct, found)

    kept_pairs = {(row[0], row[1]) for row in rare} | {(row[0], row[1]) for row in own_rare}
    synonym_shown = trial_synonyms.one_each(
        [row for row in rare if shown_status(register, row[1])] + obs_synonym)
    own_shown = trial_synonyms.one_each(
        [row for row in own_rare if shown_status(register, row[1])] + obs_own)
    # The 20 is how many recruiting or by-invitation trials this pull request
    # links, interventional and observational together. A common name such as
    # "cancer" can be under 20 in the interventional file (those trials are
    # already linked by the disease's own name) and still add far more than 20
    # observational trials. Those wait for TRIALSYN2. Exactly 20 stays.
    capped = {(row[3], row[0]) for row in trial_synonyms.rare_rows(synonym_shown + own_shown)}
    synonym_shown = [row for row in synonym_shown if (row[3], row[0]) in capped]
    own_shown = [row for row in own_shown if (row[3], row[0]) in capped]

    print(f"shown synonym {len(synonym_shown)} own-name {len(own_shown)}", flush=True)
    need = {row[1] for row in synonym_shown + own_shown}
    print(f"reading displays for {len(need)} trials", flush=True)
    from_file = displays_from_file(args.trials, need & studies)
    missing = sorted(need - set(from_file))
    print(f"fetching {len(missing)} trials not in the file", flush=True)
    from_register = displays_from_register(missing, args.cache) if missing else {}

    links = []
    obs_ids = set(observational)
    for kind, group in (("synonym", synonym_shown), ("own_name", own_shown)):
        for row in group:
            link = link_record(row, counts_by_nct, register,
                               from_file.get(row[1]) or from_register.get(row[1]) or {}, kind)
            link["study_type"] = "observational" if row[1] in obs_ids else "interventional"
            links.append(link)

    def side(rows_one):
        trials_at_most = set()
        trials_more = set()
        for disease_id, nct, _c, _s in rows_one:
            (trials_more if trial_synonyms.is_among_others(counts_by_nct.get(nct, 0))
             else trials_at_most).add(nct)
        return len(trials_at_most), len(trials_more)

    shown_pairs = {(row[0], row[1]) for row in synonym_shown + own_shown}
    at_most, more = side(synonym_shown + own_shown)
    sample_rows = report.sample_rows(
        [(row[0], row[1], row[2], row[3]) for row in synonym_shown + own_shown],
        SAMPLE_N, SAMPLE_SEED)
    sample = [{"disease_id": d, "nct_id": n, "condition": c, "synonym": s}
              for d, n, c, s in sample_rows]
    counts = {
        "new_links": len(shown_pairs),
        "new_links_synonym": len({(r[0], r[1]) for r in synonym_shown}),
        "new_links_own_name": len({(r[0], r[1]) for r in own_shown}),
        "kept_links_any_status": len(kept_pairs),
        "kept_links_synonym": len({(r[0], r[1]) for r in rare}),
        "kept_links_own_name": len({(r[0], r[1]) for r in own_rare}),
        "diseases_gaining": len({d for d, _n in shown_pairs}),
        "trials_gaining": len({n for _d, n in shown_pairs}),
        "trials_at_most_5_conditions": at_most,
        "trials_more_than_5_conditions": more,
        "observational_links": sum(1 for link in links if link["study_type"] == "observational"),
        "interventional_links": sum(1 for link in links if link["study_type"] == "interventional"),
        "report_pairs_new_kept": report_counts["pairs_new_kept"],
        "shared_synonyms": len(shared),
        "listed_diseases": len(listed),
    }
    barth = [link for link in links if link["disease_id"] == "MONDO_0010543"]
    print("BARTH", json.dumps([{k: link[k] for k in ("nct_id", "condition", "synonym", "condition_count", "status", "kind")}
                               for link in barth], indent=1), flush=True)
    payload = {"ot_release": build_trials.OT_RELEASE, "max_new_links": trial_synonyms.MAX_NEW_LINKS,
               "condition_line": trial_synonyms.CONDITION_LINE, "sample_seed": SAMPLE_SEED,
               "counts": counts, "sample": sample, "links": links}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps(counts, indent=1), flush=True)
    print(f"wrote {args.out} ({args.out.stat().st_size} bytes, {len(links)} links)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
