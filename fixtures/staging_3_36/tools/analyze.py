"""Ticket 3.36 analysis. Reads only the saved files in fixtures/staging_3_36/ and
the replay results. Writes analysis.json to the scratchpad. No network."""
import copy
import json
import os
import pathlib
import re
import sys
import tempfile
import time
from collections import defaultdict
from unittest import mock

os.environ["MOONLIGHT_FIRESTORE_CACHE"] = "0"
sys.path.insert(0, "/home/user/moonlight")
from moonlight import cache, fetch  # noqa: E402
from moonlight.records import Disease  # noqa: E402

FX = pathlib.Path("/home/user/moonlight/fixtures/staging_3_36")
SC = pathlib.Path(sys.argv[1])


def load(side, kind, name, extra=False):
    if extra:
        name = name.replace(".ask1", "")
    base = FX / ({"paged": "extra_paged", True: "extra_variants"}.get(extra, "") if extra else "") / side / kind / f"{name}.json"
    return json.loads(base.read_text())


diseases = json.loads((FX / "diseases.json").read_text())
proteins_asked = sorted(p.stem for p in (FX / "staging" / "target_drugs").glob("*.json"))
proteins_for = json.loads((FX / "proteins_used.json").read_text())


# ---------- signatures (field paths and JSON types) ----------
def tname(v):
    return {dict: "object", list: "list", str: "string", bool: "boolean", int: "int",
            float: "float", type(None): "null"}[type(v)]


def walk(v, path, sig):
    sig[path].add(tname(v))
    if isinstance(v, dict):
        for k, x in v.items():
            walk(x, f"{path}.{k}" if path else k, sig)
    elif isinstance(v, list):
        for x in v:
            walk(x, path + "[]", sig)


def signature(answers):
    sig = defaultdict(set)
    for a in answers:
        walk(a, "", sig)
    return sig


def compare_sigs(live, stag):
    missing = sorted(set(live) - set(stag))
    new = sorted(set(stag) - set(live))
    changed = []
    for p in sorted(set(live) & set(stag)):
        a, b = live[p] - {"null"}, stag[p] - {"null"}
        if a != b and a and b:
            changed.append((p, sorted(live[p]), sorted(stag[p])))
    nullonly = [(p, sorted(live[p]), sorted(stag[p])) for p in sorted(set(live) & set(stag))
                if live[p] != stag[p] and (live[p] - {"null"}) == (stag[p] - {"null"})]
    return {"missing_in_staging": missing, "new_in_staging": new,
            "type_changed": changed, "null_only": nullonly}


# ---------- per-record summary ----------
COMPLEX = re.compile(r"complex|depth|too (many|large|big|deep)|exceed|limit|cost|size", re.I)


def rowcount(kind, rec):
    a = rec.get("answer") or {}
    d = a.get("data")
    if d is None:
        return None
    if kind == "search":
        s = d["search"]
        return {"total": s["total"], "hits": len(s["hits"])}
    if kind == "disease":
        return {"disease": 1 if d["disease"] else 0}
    if kind == "family":
        x = d["disease"]
        return {"parents": len(x["parents"]), "children": len(x["children"])}
    if kind == "targets":
        t = d["disease"]["associatedTargets"]
        return {"count": t["count"], "rows": len(t["rows"])}
    if kind in ("disease_drugs", "target_drugs"):
        x = d.get("disease") or d.get("target")
        c = x["drugAndClinicalCandidates"]
        return {"count": c["count"], "rows": len(c["rows"])}
    if kind == "batched_drugs":
        return {"aliases": len(d), "found": sum(1 for v in d.values() if v)}
    if kind == "version":
        return d["meta"]["dataVersion"]
    return None


def describe(kind, rec):
    a = rec.get("answer") or {}
    errs = a.get("errors") or []
    if rec["http_status"] != 200:
        status = f"refused, HTTP {rec['http_status']}"
    elif errs and a.get("data") is None:
        status = "answered HTTP 200, errors, no data"
    elif errs:
        status = "answered HTTP 200, errors WITH data"
    else:
        status = "answered HTTP 200, data"
    return {"status": status, "http": rec["http_status"], "errors": errs,
            "data_with_errors": bool(errs) and a.get("data") is not None,
            "rows": rowcount(kind, rec),
            "size_refusal": any(COMPLEX.search(e.get("message", "")) and
                                "Unknown field" not in e.get("message", "") for e in errs)}


results = {"records": [], "sig": {}}
KINDS = ["version", "search", "disease", "family", "targets", "disease_drugs",
         "target_drugs", "batched_drugs"]


def names_for(kind):
    if kind == "version":
        return ["version"]
    if kind in ("search", "disease", "family", "targets"):
        return [d["id"] for d in diseases]
    if kind == "disease_drugs":
        return [d["id"] + ".ask1" for d in diseases]
    if kind == "target_drugs":
        return proteins_asked
    return ["batch_000", "batch_062"]


for kind in KINDS:
    for name in names_for(kind):
        entry = {"kind": kind, "name": name}
        for side in ("live", "staging"):
            rec = load(side, kind, name)
            entry[side] = describe(kind, rec)
        if kind in ("targets", "disease_drugs", "target_drugs", "batched_drugs"):
            v = load("staging", kind, name, extra=True)
            entry["staging_variant"] = describe(kind, v)
        results["records"].append(entry)

# second asks (fetch.py asks the disease-drugs question twice)
second = []
for d in diseases:
    for side in ("live", "staging"):
        a1 = load(side, "disease_drugs", d["id"] + ".ask1")["answer"]
        a2 = load(side, "disease_drugs", d["id"] + ".ask2")["answer"]
        second.append({"disease": d["id"], "side": side, "ask1_equals_ask2": a1 == a2})
results["second_asks"] = second

# ---------- structural differences: answered queries, live vs staging ----------
for kind in ("version", "search", "disease", "family"):
    L = signature([load("live", kind, n)["answer"]["data"] for n in names_for(kind)
                   if (load("live", kind, n)["answer"] or {}).get("data")])
    S = signature([load("staging", kind, n)["answer"]["data"] for n in names_for(kind)
                   if (load("staging", kind, n)["answer"] or {}).get("data")])
    results["sig"][kind] = compare_sigs(L, S)

# adapted variants against live
for kind in ("targets", "disease_drugs", "target_drugs", "batched_drugs"):
    names = names_for(kind)
    L = signature([load("live", kind, n)["answer"]["data"] for n in names])
    S = signature([load("staging", kind, n, extra=True)["answer"]["data"] for n in names])
    results["sig"][kind + "_VARIANT"] = compare_sigs(L, S)

for kind in ("disease_drugs", "target_drugs"):
    names = names_for(kind)
    L = signature([load("live", kind, n)["answer"]["data"] for n in names])
    S = signature([load("staging", kind, n, extra="paged")["answer"]["data"] for n in names])
    results["sig"][kind + "_PAGED"] = compare_sigs(L, S)

# value-level differences on the answered queries
vd = []
for d in diseases:
    i = d["id"]
    for kind in ("search", "disease", "family"):
        a = load("live", kind, i)["answer"]["data"]
        b = load("staging", kind, i)["answer"]["data"]
        if a == b:
            vd.append({"kind": kind, "disease": i, "same": True})
            continue
        item = {"kind": kind, "disease": i, "same": False, "notes": []}
        if kind == "search":
            ha, hb = a["search"]["hits"], b["search"]["hits"]
            item["hit_ids_live"] = [h["id"] for h in ha]
            item["hit_ids_staging"] = [h["id"] for h in hb]
            item["same_ids_same_order"] = item["hit_ids_live"] == item["hit_ids_staging"]
            item["total"] = [a["search"]["total"], b["search"]["total"]]
            bi = {h["id"]: h for h in hb}
            for h in ha:
                o = bi.get(h["id"])
                if not o:
                    continue
                for k in h:
                    if k == "category":
                        if h[k] != o[k]:
                            item["notes"].append(("category order only" if sorted(h[k]) == sorted(o[k])
                                                  else "category content", h["id"]))
                    elif h[k] != o[k]:
                        if k == "object":
                            sa = json.dumps(h[k], sort_keys=True)
                            sb = json.dumps(o[k], sort_keys=True)
                            item["notes"].append(("object differs", h["id"], sa == sb))
                        else:
                            item["notes"].append((k + " differs", h["id"]))
        else:
            item["diff_keys"] = [k for k in set(a["disease"]) | set(b["disease"])
                                 if a["disease"].get(k) != b["disease"].get(k)]
            if kind == "family":
                for k in ("parents", "children"):
                    sa = sorted(x["id"] for x in a["disease"][k])
                    sb = sorted(x["id"] for x in b["disease"][k])
                    item[k + "_set_equal"] = sa == sb
                    item[k + "_order_equal"] = a["disease"][k] == b["disease"][k]
        vd.append(item)
results["value_diffs_answered"] = vd

# ---------- Approved lists, live vs staging (adapted variant, put back in the old shape) ----------


def to_old_shape(node):
    """drugWarnings {rows:[...]} -> drugWarnings [...]  (so fetch.py's reader can run on it)."""
    if isinstance(node, dict):
        out = {}
        for k, v in node.items():
            if k == "drugWarnings" and isinstance(v, dict) and "rows" in v:
                out[k] = [to_old_shape(x) for x in v["rows"]]
            else:
                out[k] = to_old_shape(v)
        return out
    if isinstance(node, list):
        return [to_old_shape(x) for x in node]
    return node


def approved_with(answer_for_original_query, disease):
    def fake(body):
        return copy.deepcopy(answer_for_original_query)
    cache.forget_memory()
    os.environ[cache.FOLDER_VARIABLE] = tempfile.mkdtemp(prefix="appr_cache_")
    fetch.forget_version()
    fetch._version = "26.12"
    fetch._version_read_at = time.monotonic()
    with mock.patch.object(fetch, "_send", fake):
        return fetch.fetch_approved(disease)


def listed_ids(listed):
    out = {}
    for item in listed:
        out[item.name] = [item.id] + sorted(f[0] for f in item.forms)
    return out


appr = []
for d in diseases:
    i = d["id"]
    disease = Disease(id=i, name=d["name"])
    live = approved_with(load("live", "disease_drugs", i + ".ask1")["answer"], disease)
    stag_var = load("staging", "disease_drugs", i, extra="paged")["answer"]
    stag = approved_with(to_old_shape(stag_var), disease)
    lm, sm = listed_ids(live), listed_ids(stag)
    # by family key: the medicine name + its form ids
    lk = {(n, tuple(v)) for n, v in lm.items()}
    sk = {(n, tuple(v)) for n, v in sm.items()}
    lnames, snames = set(lm), set(sm)
    appr.append({
        "disease": i, "name": d["name"], "live_count": len(lm), "staging_count": len(sm),
        "gained_names": sorted(snames - lnames), "lost_names": sorted(lnames - snames),
        "gained": sorted([[n, v] for n, v in sm.items() if n not in lnames]),
        "lost": sorted([[n, v] for n, v in lm.items() if n not in snames]),
        "same_name_different_forms": sorted(
            [[n, lm[n], sm[n]] for n in lnames & snames if lm[n] != sm[n]]),
    })
results["approved"] = appr

# ---------- raw "approved" rows without the withdrawal rule, for context ----------


def raw_approved_ids(answer):
    rows = (answer["data"]["disease"]["drugAndClinicalCandidates"]["rows"])
    out = {}
    for r in rows:
        if r.get("maxClinicalStage") == "APPROVAL" and (r.get("drug") or {}).get("id"):
            out[r["drug"]["id"]] = r["drug"]["name"]
    return out


raw = []
for d in diseases:
    i = d["id"]
    a = raw_approved_ids(load("live", "disease_drugs", i + ".ask1")["answer"])
    b = raw_approved_ids(load("staging", "disease_drugs", i, extra="paged")["answer"])
    raw.append({"disease": i, "live_rows": len(a), "staging_rows": len(b),
                "gained": sorted([[k, b[k]] for k in set(b) - set(a)]),
                "lost": sorted([[k, a[k]] for k in set(a) - set(b)])})
results["raw_approved_rows"] = raw

# row-level comparison for the adapted variants (counts, ids)
rl = []
for kind in ("targets", "disease_drugs", "target_drugs"):
    for n in names_for(kind):
        a = load("live", kind, n)["answer"]["data"]
        b = load("staging", kind, n, extra=True)["answer"]["data"]
        if kind == "targets":
            ra = a["disease"]["associatedTargets"]
            rb = b["disease"]["associatedTargets"]
            ia = [r["target"]["id"] for r in ra["rows"]]
            ib = [r["target"]["id"] for r in rb["rows"]]
            rl.append({"kind": kind, "name": n, "count": [ra["count"], rb["count"]],
                       "ids_same_order": ia == ib, "ids_same_set": set(ia) == set(ib),
                       "only_live": sorted(set(ia) - set(ib)), "only_staging": sorted(set(ib) - set(ia)),
                       "score_diffs": sum(1 for x, y in zip(ra["rows"], rb["rows"])
                                          if x["target"]["id"] == y["target"]["id"] and x["score"] != y["score"])})
        else:
            x = (a.get("disease") or a.get("target"))["drugAndClinicalCandidates"]
            y = (b.get("disease") or b.get("target"))["drugAndClinicalCandidates"]
            bp = load("staging", kind, n, extra="paged")["answer"]["data"]
            z = (bp.get("disease") or bp.get("target"))["drugAndClinicalCandidates"]
            kz = sorted((r["drug"] or {}).get("id") or "" for r in z["rows"])
            paged = {"paged_rows": len(z["rows"]), "paged_count": z["count"],
                     "paged_only_live": sorted(set(sorted((r["drug"] or {}).get("id") or "" for r in x["rows"])) - set(kz)),
                     "paged_only_staging": sorted(set(kz) - set(sorted((r["drug"] or {}).get("id") or "" for r in x["rows"]))),
                     "paged_reports": sum(len(r.get("clinicalReports") or []) for r in z["rows"])}
            ka = sorted((r["drug"] or {}).get("id") or "" for r in x["rows"])
            kb = sorted((r["drug"] or {}).get("id") or "" for r in y["rows"])
            rl.append({"kind": kind, "name": n, "count": [x["count"], y["count"]],
                       "rows": [len(x["rows"]), len(y["rows"])], "same_drug_ids": ka == kb,
                       "only_live": sorted(set(ka) - set(kb)), "only_staging": sorted(set(kb) - set(ka)),
                       "reports": [sum(len(r.get("clinicalReports") or []) for r in x["rows"]),
                                   sum(len(r.get("clinicalReports") or []) for r in y["rows"])], **paged})
results["row_level_variant"] = rl

# ---------- replay results ----------
for n in ("live_as_is", "staging_as_is", "staging_version_bypassed"):
    results["replay_" + n] = json.loads((SC / f"replay_{n}.json").read_text())

(SC / "analysis.json").write_text(json.dumps(results, indent=1, default=list))
print("written")
