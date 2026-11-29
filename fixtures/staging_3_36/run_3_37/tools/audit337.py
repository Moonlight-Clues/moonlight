"""Rows read against count, for every medicine list and every warnings list in every saved call of the run."""
import gzip, json, pathlib, collections
OUT = pathlib.Path("/home/user/moonlight/fixtures/staging_3_36/run_3_37")
idx = json.loads((OUT / "calls_index.json").read_text())
def load(x):
    r = json.loads(gzip.open(OUT / x["file"], "rt").read())
    if r["answer"] is None and r.get("answer_same_as"):
        r["answer"] = json.loads(gzip.open(OUT / r["answer_same_as"], "rt").read())["answer"]
    return r
def molecules(n, out):
    if isinstance(n, dict):
        if n.get("id") and isinstance(n.get("drugWarnings"), dict): out.append(n)
        for v in n.values(): molecules(v, out)
    elif isinstance(n, list):
        for v in n: molecules(v, out)
    return out
lists = collections.defaultdict(lambda: {"count": None, "pages": 0, "rows": 0, "ids": []})
warn = {"lists": 0, "rows_equal_count": 0, "short": [], "max_count": 0, "over_10": 0, "over_100": 0}
for x in idx:
    r = load(x); a = r["answer"] or {}
    d = a.get("data") or {}
    for m in molecules(d, []):
        w = m["drugWarnings"]; warn["lists"] += 1
        if w["count"] == len(w["rows"]): warn["rows_equal_count"] += 1
        else: warn["short"].append((m["id"], w["count"], len(w["rows"])))
        warn["max_count"] = max(warn["max_count"], w["count"]); warn["over_10"] += w["count"] > 10; warn["over_100"] += w["count"] > 100
    if x["kind"] in ("disease_drugs", "target_drugs"):
        node = d.get("disease") or d.get("target")
        if not node: continue
        c = node["drugAndClinicalCandidates"]; key = (x["kind"], json.dumps(x["variables"], sort_keys=True))
        L = lists[key]
        if x.get("answer_same_as") and key in lists and L["pages"] and False: pass
        # the two asks of one question repeat the same pages: keep the first ask's pages only
        L.setdefault("seen_pages", set())
        pk = x["page_index"]
        if pk in L["seen_pages"]: continue
        L["seen_pages"].add(pk); L["count"] = c["count"]; L["pages"] += 1; L["rows"] += len(c["rows"])
        L["ids"] += [row["drug"]["id"] for row in c["rows"] if row.get("drug")]
res = {"medicine_lists": len(lists), "lists_rows_equal_count": 0, "mismatch": [], "duplicate_ids": [], "by_kind": collections.Counter()}
for (kind, v), L in lists.items():
    res["by_kind"][kind] += 1
    if L["rows"] == L["count"]: res["lists_rows_equal_count"] += 1
    else: res["mismatch"].append((kind, v, L["count"], L["rows"]))
    if len(L["ids"]) != len(set(L["ids"])): res["duplicate_ids"].append((kind, v))
res["warnings"] = warn; res["by_kind"] = dict(res["by_kind"])
(OUT / "audit.json").write_text(json.dumps(res, indent=1))
print(json.dumps({k: (v if k != "warnings" else {kk: (vv if kk != "short" else vv[:5]) for kk, vv in v.items()}) for k, v in res.items()}, indent=1))
