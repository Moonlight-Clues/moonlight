"""Ticket P3. Proof: pages drawn from Moonlight's copy equal the saved live answers.

For each of the 11 diseases of fixtures/ot_copy_p2 (the live answers saved by
ticket 3.36), the page data is worked out twice, through the SAME fetch.py
functions the page uses:

    copy   fetch.page(disease) with MOONLIGHT_OT_FILE = the copy: the questions
           are answered by moonlight/ot_copy.py
    live   no copy; fetch._post_json answers with the saved live answer

and compared within P2's gates (scripts/build_ot_copy.py):

    top-25 set     the same 25 proteins: 11 of 11
    top-25 order   the same order: at least 10 of 11
    scores         overall scores within 0.0001: at least 270 of 275
    medicines      the disease's own list identical (the answer rows, and
                   fetch_listed_medicines, fetch_approved and fetch_withdrawn
                   made from them): 11 of 11

Evidence-kind scores are compared too and reported (P2 has no gate on them).

    python scripts/ot_copy_proof.py table --file moonlight/moonlight_ot.sqlite
    python scripts/ot_copy_proof.py cut   --file moonlight/moonlight_ot.sqlite --out CUT
        CUT holds only what the 11 diseases' pages read from the copy, for
        tests/test_ot_copy_p3.py (no network, no big file in tests).

No network: the live side is the saved answers only.
"""

import argparse
import contextlib
import importlib.util
import json
import os
import pathlib
import sqlite3
import sys
from typing import Dict, List, Optional
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from moonlight import fetch, ot_copy  # noqa: E402
from moonlight.records import Disease  # noqa: E402


def _build_module():
    spec = importlib.util.spec_from_file_location("build_ot_copy", ROOT / "scripts" / "build_ot_copy.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


P2 = _build_module()
TOLERANCE = P2.SCORE_TOLERANCE


@contextlib.contextmanager
def copy_at(path: Optional[pathlib.Path]):
    """MOONLIGHT_OT_FILE = path (None: a path that is never there) for the block."""
    before = os.environ.get(ot_copy.FILE_ENV)
    os.environ[ot_copy.FILE_ENV] = str(path) if path else str(ROOT / "no-ot-copy-here.sqlite")
    ot_copy.forget()
    try:
        yield
    finally:
        if before is None:
            os.environ.pop(ot_copy.FILE_ENV, None)
        else:
            os.environ[ot_copy.FILE_ENV] = before
        ot_copy.forget()


def live_answer(body: dict, top_ref: dict, drugs_ref: dict) -> dict:
    """The saved live answer for one of the two questions, in the live shape."""
    query, variables = body["query"], body["variables"]
    if query == fetch.TARGETS_QUERY:
        saved = top_ref[variables["diseaseId"]]["rows"][:variables["size"]]
        rows = [{"score": score, "datatypeScores": [{"id": k, "score": v} for k, v in kinds.items()],
                 "target": {"id": target, "approvedSymbol": None, "approvedName": None,
                            "functionDescriptions": []}} for target, score, kinds in saved]
        return {"data": {"disease": {"id": variables["diseaseId"],
                                     "associatedTargets": {"count": len(rows), "rows": rows}}}}
    if query == fetch.DISEASE_DRUGS_QUERY:
        rows = drugs_ref[variables["diseaseId"]]
        return {"data": {"disease": {"id": variables["diseaseId"],
                                     "drugAndClinicalCandidates": {"count": len(rows), "rows": rows}}}}
    raise AssertionError(f"the proof has no saved live answer for: {query[:60]!r}")


def page_data(disease: Disease) -> dict:
    """What a page reads from the three questions about its own disease."""
    targets = fetch.fetch_targets(disease, 25)
    return {
        "targets": [(t.id, t.score, dict(t.evidence_scores)) for t in targets],
        "rows": fetch._ask_about(disease.id, fetch.DISEASE_DRUGS_QUERY, {"diseaseId": disease.id},
                                 lambda copy: copy.disease_drugs(disease.id))["disease"]
        ["drugAndClinicalCandidates"]["rows"],
        "listed": fetch.fetch_listed_medicines(disease),
        "approved": fetch.fetch_approved(disease),
        "withdrawn": fetch.fetch_withdrawn(disease),
    }


def from_copy(path: pathlib.Path, disease: Disease) -> dict:
    with copy_at(path):
        with fetch.page(disease.id) as source:
            if source != fetch.COPY:
                raise AssertionError(f"{disease.id} is not in the copy {path}")
            return page_data(disease)


def from_live(disease: Disease, top_ref: dict, drugs_ref: dict) -> dict:
    with copy_at(None), mock.patch.object(
            fetch, "_post_json", lambda body: live_answer(body, top_ref, drugs_ref)):
        with fetch.page(disease.id) as source:
            assert source == fetch.LIVE
            return page_data(disease)


def compare(copy: dict, live: dict) -> dict:
    copy_ids = [t for t, _, _ in copy["targets"]]
    live_ids = [t for t, _, _ in live["targets"]]
    copy_by_id = {t: (s, k) for t, s, k in copy["targets"]}
    diffs, kinds_close, kinds_compared = [], 0, 0
    for target, score, kinds in live["targets"]:
        if target not in copy_by_id:
            continue
        diffs.append(abs(score - copy_by_id[target][0]))
        mine = copy_by_id[target][1]
        for kind in set(kinds) | set(mine):
            kinds_compared += 1
            if kind in kinds and kind in mine and abs(kinds[kind] - mine[kind]) < TOLERANCE:
                kinds_close += 1
    same_lists = all(copy[k] == live[k] for k in ("rows", "listed", "approved", "withdrawn"))
    return {"top25_same_set": sorted(copy_ids) == sorted(live_ids),
            "top25_same_order": copy_ids == live_ids,
            "scores_within_1e-4": sum(1 for d in diffs if d < TOLERANCE),
            "scores_compared": len(live["targets"]),
            "max_score_difference": max(diffs) if diffs else None,
            "kind_scores_within_1e-4": kinds_close, "kind_scores_compared": kinds_compared,
            "medicine_rows_copy": len(copy["rows"]), "medicine_rows_live": len(live["rows"]),
            "medicines_identical": same_lists}


def proof(path: pathlib.Path, reference=None) -> dict:
    """Every disease compared, the totals, and whether P2's gates pass."""
    top_ref, drugs_ref = reference or P2.load_reference()
    diseases: Dict[str, dict] = {}
    for disease_id in sorted(top_ref):
        disease = Disease(id=disease_id, name=top_ref[disease_id]["name"])
        entry = compare(from_copy(path, disease), from_live(disease, top_ref, drugs_ref))
        diseases[disease_id] = {"name": disease.name, **entry}
    n = len(diseases)
    totals = {key: sum(d[key] for d in diseases.values()) for key in (
        "top25_same_set", "top25_same_order", "scores_within_1e-4", "scores_compared",
        "kind_scores_within_1e-4", "kind_scores_compared", "medicines_identical")}
    gates = {"top25_set": totals["top25_same_set"] == n,
             "top25_order": totals["top25_same_order"] >= P2.SAME_ORDER_AT_LEAST,
             "scores": totals["scores_within_1e-4"] >= P2.SCORES_CLOSE_AT_LEAST,
             "medicines": totals["medicines_identical"] == n}
    return {"diseases": diseases, "of": n, "totals": totals, "gates": gates,
            "passed": all(gates.values())}


def table(result: dict) -> str:
    lines = ["| Disease | Same top-25 set | Same order | Scores within 0.0001 | Largest score difference "
             "| Kind scores within 0.0001 | Medicine rows (copy / live) | Medicine lists identical |",
             "|---|---|---|---|---|---|---|---|"]
    yes = {True: "yes", False: "NO"}
    for disease_id, d in result["diseases"].items():
        worst = "" if d["max_score_difference"] is None else f"{d['max_score_difference']:.2e}"
        lines.append(f"| {d['name']} ({disease_id}) | {yes[d['top25_same_set']]} | {yes[d['top25_same_order']]} "
                     f"| {d['scores_within_1e-4']} of {d['scores_compared']} | {worst} "
                     f"| {d['kind_scores_within_1e-4']} of {d['kind_scores_compared']} "
                     f"| {d['medicine_rows_copy']} / {d['medicine_rows_live']} | {yes[d['medicines_identical']]} |")
    t, n = result["totals"], result["of"]
    lines.append(f"| **All {n}** | {t['top25_same_set']} of {n} | {t['top25_same_order']} of {n} "
                 f"| {t['scores_within_1e-4']} of {t['scores_compared']} | "
                 f"| {t['kind_scores_within_1e-4']} of {t['kind_scores_compared']} | "
                 f"| {t['medicines_identical']} of {n} |")
    lines.append("")
    lines.append("Gates (P2's): " + ", ".join(f"{k} {'PASS' if v else 'FAIL'}" for k, v in result["gates"].items()))
    return "\n".join(lines)


# ------------------------------------------------------------------ the cut

def cut(source: pathlib.Path, out: pathlib.Path, disease_ids: List[str]) -> dict:
    """A small copy holding only what these diseases' pages read about their
    own disease from the copy (proteins, scores, own medicine list). Same
    schema and meta as the source. Returns the row counts."""
    out = pathlib.Path(out)
    if out.exists():
        out.unlink()
    lite = sqlite3.connect(out.resolve().as_uri(), uri=True)  # uri: so the source attaches read-only
    lite.executescript(P2.SCHEMA)
    lite.execute("attach database ? as src", (f"{pathlib.Path(source).resolve().as_uri()}?mode=ro",))
    lite.execute("create temp table want(id text primary key)")
    lite.executemany("insert into want values (?)", [(d,) for d in disease_ids])
    steps = [
        "insert into meta select * from src.meta",
        "insert into disease select * from src.disease where id in (select id from want)",
        "insert into association_count select * from src.association_count where disease_id in (select id from want)",
        "insert into top_target select * from src.top_target where disease_id in (select id from want)",
        "insert into top_target_kind select * from src.top_target_kind where disease_id in (select id from want)",
        "insert into target select * from src.target where id in (select target_id from top_target)",
        "insert into indication select * from src.indication where disease_id in (select id from want)",
        "insert into indication_report select * from src.indication_report "
        "where indication_seq in (select seq from indication)",
        "insert into report select * from src.report where seq in (select report_seq from indication_report)",
        "create temp table keep_drug(id text primary key)",
        "insert or ignore into keep_drug select drug_id from indication",
        "insert or ignore into keep_drug select parent_id from src.drug "
        "where id in (select id from keep_drug) and parent_id is not null",
        "insert or ignore into keep_drug select j.value from src.drug d, json_each(d.children) j "
        "where d.id in (select drug_id from indication)",
        "insert into drug select * from src.drug where id in (select id from keep_drug)",
        "insert into drug_warning select * from src.drug_warning where drug_id in (select id from drug)",
    ]
    for sql in steps:
        lite.execute(sql)
    lite.executescript(P2.INDEXES)
    lite.commit()
    lite.execute("detach database src")
    counts = {t: lite.execute(f"select count(*) from {t}").fetchone()[0] for (t,) in lite.execute(
        "select name from sqlite_master where type = 'table' order by name").fetchall()}
    lite.execute("vacuum")
    lite.close()
    return counts


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    t = sub.add_parser("table")
    t.add_argument("--file", type=pathlib.Path, required=True)
    t.add_argument("--json-out", type=pathlib.Path)
    c = sub.add_parser("cut")
    c.add_argument("--file", type=pathlib.Path, required=True)
    c.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "table":
        result = proof(args.file)
        print(table(result))
        if args.json_out:
            args.json_out.write_text(json.dumps(result, indent=1, default=str) + "\n", encoding="utf-8")
        return 0 if result["passed"] else 1
    top_ref, _ = P2.load_reference()
    print(json.dumps(cut(args.file, args.out, sorted(top_ref)), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
