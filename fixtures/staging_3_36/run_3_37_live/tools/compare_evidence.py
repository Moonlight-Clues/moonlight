"""Ticket 3.37 follow-up. "Linked to this disease by" line, live pages against staging pages. Offline.

Cards: new_clues and being_studied (the only cards that carry the line). The line is per protein under a card,
built from protein["evidence"] with the page's own words (web/index.html EVIDENCE_NAMES, same as engine's).
Cause analysis reads the saved answers and runs main's own fetch_targets / evidence_ids on each side, offline.
"""
import gzip
import json
import os
import pathlib
import sys
import tempfile
import time
from collections import Counter, defaultdict

SC = pathlib.Path(sys.argv[1])
MAIN = SC / "main_2cd2d63"
FX = pathlib.Path("/home/user/moonlight/fixtures/staging_3_36")
DIRS = {"live": FX / "run_3_37_live", "staging": FX / "run_3_37"}
os.environ["MOONLIGHT_FIRESTORE_CACHE"] = "0"
os.environ["MOONLIGHT_CACHE_DIR"] = tempfile.mkdtemp(prefix="cmp_cache_")
sys.path.insert(0, str(MAIN))
import requests  # noqa: E402
from moonlight import engine, fetch  # noqa: E402
from moonlight.records import Disease  # noqa: E402

requests.Session.request = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("network blocked"))
diseases = json.loads((FX / "diseases.json").read_text())
START, NAMES = engine.EVIDENCE_START, engine.EVIDENCE_NAMES


def line_of(protein):
    kinds = [k for k in (protein.get("evidence") or []) if k in NAMES]
    return START + ", ".join(NAMES[k] for k in kinds) + "." if kinds else ""


# ---------- pages ----------
def cards(page):
    out = {}
    for tab in ("new_clues", "being_studied"):
        for c in page[tab]:
            out[(tab, c["id"])] = c
    return out


def stray_evidence(page):
    """'evidence' keys anywhere except under new_clues / being_studied proteins."""
    found = []

    def walk(n, path):
        if isinstance(n, dict):
            for k, v in n.items():
                if k == "evidence" and not (path[:1] and path[0] in ("new_clues", "being_studied")):
                    found.append("/".join(map(str, path)))
                walk(v, path + [k])
        elif isinstance(n, list):
            for i, v in enumerate(n):
                walk(v, path + [i])
    walk(page, [])
    return found


# ---------- offline target reading on each side ----------
def side_reader(side):
    saved = {}
    for f in sorted((DIRS[side] / "calls").glob("*.json.gz")):
        r = json.loads(gzip.open(f, "rt").read())
        a = r["answer"]
        if a is None and r.get("answer_same_as"):
            a = json.loads(gzip.open(DIRS[side] / r["answer_same_as"], "rt").read())["answer"]
        if r.get("http_status") == 200 and a is not None:
            saved.setdefault(json.dumps([r["request"]["query"], r["request"]["variables"]], sort_keys=True), a)
    return saved


def read_targets(side, saved, did, name):
    fetch._send = lambda body: json.loads(json.dumps(saved[json.dumps([body["query"], body["variables"]], sort_keys=True)]))
    fetch.forget_version()
    fetch._version = None
    from moonlight import cache
    cache.forget_memory()
    os.environ[cache.FOLDER_VARIABLE] = tempfile.mkdtemp(prefix="cmp_cache_")
    return fetch.fetch_targets(Disease(id=did, name=name), 25), fetch._api


result = {"diseases": [], "causes": Counter(), "missing_source_ids": {}, "line_texts": {"live": Counter(), "staging": Counter()}}
readers = {s: side_reader(s) for s in DIRS}
src_staging = None
for k, v in readers["staging"].items():
    if "associationDatasources" in k and "AssociationDatasources" in k:
        src_staging = v["data"]["associationDatasources"]
kind_of = {e["datasource"]: e["datatype"] for e in src_staging or []}

missing_hidden = defaultdict(lambda: {"proteins": set(), "cards": set(), "cards_live_has_line": set()})
detail_rows = []
diff_rows = []
for d in diseases:
    did = d["id"]
    pages = {s: json.loads((DIRS[s] / "pages" / f"{did}.json").read_text()) for s in DIRS}
    cs = {s: cards(pages[s]) for s in DIRS}
    both = sorted(set(cs["live"]) & set(cs["staging"]))
    only = {s: sorted(set(cs[s]) - set(cs["other" if False else ("staging" if s == "live" else "live")])) for s in DIRS}
    row = {"disease": did, "name": d["name"],
           "approved_cards": {s: len(pages[s]["approved"]) for s in DIRS},
           "clue_cards": {s: len(cs[s]) for s in DIRS}, "clue_cards_in_both": len(both),
           "clue_cards_only_live": len(only["live"]), "clue_cards_only_staging": len(only["staging"]),
           "stray_evidence_keys": {s: stray_evidence(pages[s]) for s in DIRS}}
    # card level and protein level, on cards in both
    card_cat = Counter()
    prot_cat = Counter()
    live_only_cards = []
    for key in both:
        lc, sc = cs["live"][key], cs["staging"][key]
        lp = {p["symbol"]: line_of(p) for p in lc["proteins"]}
        sp = {p["symbol"]: line_of(p) for p in sc["proteins"]}
        l_has, s_has = any(lp.values()), any(sp.values())
        card_cat[("live line" if l_has else "no live line") + " / " + ("staging line" if s_has else "no staging line")] += 1
        for sym in set(lp) & set(sp):
            a, b = lp[sym], sp[sym]
            cat = ("same line" if a == b and a else "neither has the line" if not a and not b else
                   "both have it, different words" if a and b else "live only" if a else "staging only")
            prot_cat[cat] += 1
            if a and not b:
                detail_rows.append({"disease": did, "card": key, "protein": sym, "live_line": a})
            if a and b and a != b:
                diff_rows.append({"disease": did, "card": key, "protein": sym})
        if l_has and not s_has:
            live_only_cards.append(key)
    for s in DIRS:
        for key in cs[s]:
            for p in cs[s][key]["proteins"]:
                result["line_texts"][s][line_of(p) or "(no line)"] += 1
    row["card_level"] = dict(card_cat)
    row["protein_level"] = dict(prot_cat)
    row["cards_with_line_on_live_but_not_staging"] = len(live_only_cards)
    result["diseases"].append(row)
    result.setdefault("_live_only_cards", {})[did] = [list(k) for k in live_only_cards]

# ---------- cause for each (card, protein) with the line on live and not on staging ----------
tg = {}
for d in diseases:
    did = d["id"]
    tl, api_l = read_targets("live", readers["live"], did, d["name"])
    ts, api_s = read_targets("staging", readers["staging"], did, d["name"])
    tg[did] = {"live": {t.symbol: t for t in tl}, "staging": {t.symbol: t for t in ts}, "apis": (api_l, api_s)}
raw_sources = {}
for d in diseases:
    did = d["id"]
    for k, v in readers["staging"].items():
        q, var = json.loads(k)
        if "AssociatedTargets" in q and var.get("diseaseId") == did:
            for r in v["data"]["disease"]["associatedTargets"]["rows"]:
                raw_sources[(did, r["target"]["approvedSymbol"])] = [e["id"] for e in r["datasourceScores"]]
causes = Counter()
cause_rows = []
for r in detail_rows:
    did, sym = r["disease"], r["protein"]
    tl, ts = tg[did]["live"].get(sym), tg[did]["staging"].get(sym)
    why = None
    info = {}
    src_ids = raw_sources.get((did, sym), [])
    absent = [i for i in src_ids if i not in kind_of]
    live_scores = dict(tl.evidence_scores) if tl else {}
    stag_scores = dict(ts.evidence_scores) if ts else {}
    live_ids = list(engine.evidence_ids(tl)) if tl else []
    if absent:
        why = "a source id missing from associationDatasources"
        info["missing_ids"] = absent
        for i in absent:
            missing_hidden[i]["proteins"].add((did, sym))
            missing_hidden[i]["cards"].add((did, tuple(r["card"])))
            missing_hidden[i]["cards_live_has_line"].add((did, tuple(r["card"])))
    elif not src_ids:
        why = "the staging answer lists no datasourceScores for this protein"
    elif not stag_scores:
        why = "no kind scores could be built on staging"
    else:
        stag_ids = list(engine.evidence_ids(ts))
        # would the line exist on staging if the cancer-only rule were not applied?
        areas_live = set(tl.disease_areas)
        areas_stag = set(ts.disease_areas)
        gone = [k for k in live_ids if k not in stag_ids]
        detail = {k: {"live": live_scores.get(k), "staging": stag_scores.get(k)} for k in gone}
        info["kinds_on_live_line"] = live_ids
        info["scores_for_those_kinds"] = detail
        if (engine.CANCER_AREA in areas_live) != (engine.CANCER_AREA in areas_stag):
            why = "the disease's cancer area differs between the two answers"
        elif all((stag_scores.get(k) is not None and stag_scores[k] < engine.EVIDENCE_CUTOFF) for k in gone if k in stag_scores) \
                and all(k in stag_scores for k in gone):
            why = "staging's score for the kind is below the cut-off (0.5), live's is at or above"
        elif any(k not in stag_scores for k in gone):
            why = "the kind has no score on staging"
        else:
            why = "other"
    causes[why] += 1
    cause_rows.append({**r, "card": list(r["card"]), "cause": why, **info})

# ---------- the same, for lines that exist on both sides with different words ----------
dcauses = Counter()
for r in diff_rows:
    did, sym = r["disease"], r["protein"]
    tl, ts = tg[did]["live"].get(sym), tg[did]["staging"].get(sym)
    li, si = list(engine.evidence_ids(tl)), list(engine.evidence_ids(ts))
    ls, ss = dict(tl.evidence_scores), dict(ts.evidence_scores)
    only_l, only_s = [k for k in li if k not in si], [k for k in si if k not in li]
    cut = engine.EVIDENCE_CUTOFF
    ok_l = all(ss.get(k) is None or ss[k] < cut for k in only_l)
    ok_s = all(ls.get(k) is None or ls[k] < cut for k in only_s)
    if (engine.CANCER_AREA in tl.disease_areas) != (engine.CANCER_AREA in ts.disease_areas):
        c = "the disease's cancer area differs"
    elif ok_l and ok_s:
        c = "a kind crosses the 0.5 cut-off between the two answers"
    elif len(li) == engine.EVIDENCE_MOST or len(si) == engine.EVIDENCE_MOST:
        c = "the three-kind limit changes which kinds are named"
    else:
        c = "other"
    dcauses[c] += 1
result["different_words_causes"] = dict(dcauses)
result["different_words_pairs"] = len(diff_rows)
result["different_words_distinct_proteins"] = len({(r["disease"], r["protein"]) for r in diff_rows})
# the sources behind each distinct protein in the live-only list
src_tbl = []
saved_s = readers["staging"]
for did, sym in sorted({(r["disease"], r["protein"]) for r in detail_rows}):
    for k, v in saved_s.items():
        q, var = json.loads(k)
        if "AssociatedTargets" in q and var.get("diseaseId") == did:
            for row in v["data"]["disease"]["associatedTargets"]["rows"]:
                if row["target"]["approvedSymbol"] == sym:
                    kinds = defaultdict(list)
                    for e in row["datasourceScores"]:
                        kinds[kind_of.get(e["id"], "?")].append((e["id"], e["score"]))
                    tl, ts = tg[did]["live"][sym], tg[did]["staging"][sym]
                    src_tbl.append({"disease": did, "protein": sym, "staging_sources_by_kind": {k2: sorted(v2, key=lambda x: -x[1]) for k2, v2 in kinds.items()},
                                    "live_kind_scores": dict(tl.evidence_scores), "staging_built_kind_scores": dict(ts.evidence_scores)})
result["live_only_proteins_sources"] = src_tbl

# ---------- all 275 proteins: does one kind move down more than the others? ----------
bykind = defaultdict(lambda: {"proteins": 0, "staging_lower": 0, "staging_higher": 0, "same": 0, "sum_diff": 0.0})
kind_sources = defaultdict(set)
for i, k in kind_of.items():
    kind_sources[k].add(i)
for did in tg:
    for sym, ts in tg[did]["staging"].items():
        tl = tg[did]["live"].get(sym)
        if tl is None:
            continue
        ls, ss = dict(tl.evidence_scores), dict(ts.evidence_scores)
        for k in set(ls) & set(ss):
            b = bykind[k]; b["proteins"] += 1; dlt = ss[k] - ls[k]; b["sum_diff"] += dlt
            if dlt < -0.02: b["staging_lower"] += 1
            elif dlt > 0.02: b["staging_higher"] += 1
            else: b["same"] += 1
for k, b in bykind.items():
    b["mean_diff"] = round(b["sum_diff"] / b["proteins"], 4) if b["proteins"] else None
    b["sources_on_staging"] = sorted(kind_sources.get(k, []))
    del b["sum_diff"]
result["kind_score_movement_all_proteins"] = dict(bykind)
result["causes"] = dict(causes)
result["cause_rows"] = cause_rows
result["missing_source_ids"] = {i: {"proteins": sorted(map(list, v["proteins"])), "cards_hidden": len(v["cards"]),
                                    "cards_where_live_has_the_line": len(v["cards_live_has_line"])}
                                for i, v in missing_hidden.items()}
# every source id the staging answers use, against the list
used = Counter(i for ids in raw_sources.values() for i in ids)
result["source_ids_used_in_staging_answers"] = len(used)
result["source_ids_in_associationDatasources"] = len(kind_of)
result["source_ids_missing_from_associationDatasources"] = sorted(set(used) - set(kind_of))
result["apis"] = {did: tg[did]["apis"] for did in tg}
for k in ("causes", "line_texts"):
    pass
result["line_texts"] = {s: dict(c) for s, c in result["line_texts"].items()}
out = FX / "run_3_37_live" / "evidence_comparison.json"
out.write_text(json.dumps(result, indent=1, default=list))
print("causes", dict(causes))
print("missing ids", result["source_ids_missing_from_associationDatasources"])
for r in result["diseases"]:
    print(r["name"], r["clue_cards"], "both", r["clue_cards_in_both"], r["card_level"], r["protein_level"], "stray", r["stray_evidence_keys"])
