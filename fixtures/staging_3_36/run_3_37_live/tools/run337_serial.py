"""Ticket 3.37 run. Moonlight's merged code (main 2cd2d63, unpacked in the scratchpad) on real staging.

Nothing in the repo is changed. fetch.URL is set to staging before any call. One request at
a time, PAUSE seconds after each. The first failure stops the run and is reported, not fixed.
Every request and answer is saved (gzip) under fixtures/staging_3_36/run_3_37/.
"""
import gzip
import hashlib
import json
import os
import pathlib
import re
import sys
import tempfile
import time
import traceback

SC = pathlib.Path(sys.argv[1])
SIDE = sys.argv[2]  # "live" or "staging"
import threading
LOCK = threading.RLock()  # every request, with its pause, holds this: strictly one at a time, even in the engine's lanes
MAIN = SC / "main_2cd2d63"
OUT = pathlib.Path("/home/user/moonlight/fixtures/staging_3_36/run_3_37_live" if SIDE == "live" else "/home/user/moonlight/fixtures/staging_3_36/run_3_37_serial_staging")
STAGING = "https://api.platform.opentargets.org/api/v4/graphql" if SIDE == "live" else "https://api.staging.platform.opentargets.xyz/api/v4/graphql"
PAUSE = 1.5

os.environ["MOONLIGHT_FIRESTORE_CACHE"] = "0"
os.environ["MOONLIGHT_CACHE_DIR"] = tempfile.mkdtemp(prefix="run337_cache_")  # empty: every question goes to staging
sys.path.insert(0, str(MAIN))
from moonlight import api, disease_search, engine, fetch, trials  # noqa: E402

assert pathlib.Path(fetch.__file__).resolve().is_relative_to(MAIN), fetch.__file__
fetch.URL = STAGING  # before any call
assert fetch.URL == STAGING

(OUT / "calls").mkdir(parents=True, exist_ok=True)
diseases = json.loads((pathlib.Path("/home/user/moonlight/fixtures/staging_3_36/diseases.json")).read_text())

# ---------- recording ----------
state = {"seq": 0, "failed": False, "last_data": None}
calls = []  # the index
failures = []
asked_bodies = {}  # (query, variables) json -> file of first answer, to avoid saving the same answer twice

KIND = [("query DataVersion", "version"), ("query AssociationDatasources", "sources"),
        ("query DiseaseSearch", "search"), ("query DiseaseRecord", "disease"),
        ("query DiseaseFamily", "family"), ("query AssociatedTargets", "targets"),
        ("query TargetDrugs", "target_drugs"), ("query DiseaseDrugs", "disease_drugs"),
        ("query Warnings(", "warnings_page"), ("query Drugs(", "batched_drugs")]


def kind_of(query):
    q = query.strip()
    for head, kind in KIND:
        if q.startswith(head):
            return kind
    return "other"


def sizes_of(body):
    q, v = body["query"], body["variables"]
    page = v.get("page") or {}
    m = re.search(r"drugWarnings\(page: \{index: \d+, size: (\d+)\}", q)
    return {"rows_page_size": page.get("size") if "drugAndClinicalCandidates" in q else None,
            "page_index": page.get("index"),
            "warnings_page_size": int(m.group(1)) if m else (page.get("size") if q.strip().startswith("query Warnings(") else None)}


orig_send = fetch._send


def recording_send(body):
    with LOCK:
        return _recording_send(body)


def _recording_send(body):
    state["seq"] += 1
    seq = state["seq"]
    t0 = time.time()
    kind = kind_of(body["query"])
    record = {"seq": seq, "kind": kind, "url": fetch.URL, "request": body}
    exc = None
    answer = None
    try:
        answer = orig_send(body)
        record["http_status"] = 200
    except Exception as e:  # noqa: BLE001
        exc = e
        record["http_status"] = getattr(getattr(e, "response", None), "status_code", None)
        record["transport_error"] = f"{type(e).__name__}: {e}"[:500]
    record["seconds"] = round(time.time() - t0, 2)
    record["answer"] = answer
    errors = (answer or {}).get("errors") or []
    record["error_messages"] = sorted({str(x.get("message")) for x in errors})
    record["too_complex"] = fetch.TOO_COMPLEX in record["error_messages"]
    key = json.dumps([body["query"], body["variables"]], sort_keys=True)
    fname = f"calls/{seq:05d}_{kind}.json.gz"
    if answer is not None and key in asked_bodies and json.loads(gzip.open(OUT / asked_bodies[key], "rt").read())["answer"] == answer:
        record["answer"] = None
        record["answer_same_as"] = asked_bodies[key]
    elif answer is not None:
        asked_bodies.setdefault(key, fname)
    with gzip.open(OUT / fname, "wt") as f:
        f.write(json.dumps(record, separators=(",", ":"), ensure_ascii=False))
    calls.append({"seq": seq, "kind": kind, "file": fname, "http_status": record["http_status"],
                  "seconds": record["seconds"], "errors": record["error_messages"],
                  "too_complex": record["too_complex"], **sizes_of(body),
                  "variables": {k: v for k, v in body["variables"].items() if k != "page"},
                  "size_step": fetch._size_step, "answer_same_as": record.get("answer_same_as")})
    time.sleep(PAUSE)
    if exc is not None:
        raise exc
    return answer


fetch._send = recording_send

orig_ask = fetch._ask


def recording_ask(query, variables):
    try:
        data = orig_ask(query, variables)
        state["last_data"] = data
        return data
    except BaseException as e:  # noqa: BLE001
        failures.append({"where": f"_ask {kind_of(query)} {variables}", "type": type(e).__name__,
                         "message": str(e), "seq_at_failure": state["seq"]})
        state["failed"] = True
        raise


fetch._ask = recording_ask


# ---------- inspection helpers ----------
def lists_in(data):
    """Every medicine list in an answer: (count, rows read)."""
    out = []
    for key in ("target", "disease"):
        node = (data or {}).get(key)
        if isinstance(node, dict) and isinstance(node.get("drugAndClinicalCandidates"), dict):
            c = node["drugAndClinicalCandidates"]
            out.append({"count": c.get("count"), "rows": len(c.get("rows") or [])})
    return out


def warnings_in(data):
    found = fetch._molecules_with_warnings(data)
    complete = [m for m in found if m["drugWarnings"].get("count") == len(m["drugWarnings"].get("rows") or [])]
    short = [m for m in found if m not in complete]
    return {"lists": len(found), "complete": len(complete), "short": len(short),
            "max_count": max([m["drugWarnings"].get("count") or 0 for m in found], default=0),
            "lists_over_10": sum(1 for m in found if (m["drugWarnings"].get("count") or 0) > 10),
            "short_examples": [(m["id"], m["drugWarnings"].get("count"), len(m["drugWarnings"].get("rows") or [])) for m in short[:5]]}


def run_step(name, fn):
    """One step. Returns (ok, value). The first exception stops the run."""
    n0 = len(calls)
    try:
        value = fn()
    except BaseException as e:  # noqa: BLE001
        if not failures or failures[-1]["type"] != type(e).__name__ or failures[-1]["message"] != str(e):
            failures.append({"where": name, "type": type(e).__name__, "message": str(e),
                             "traceback": traceback.format_exc()[-3000:], "seq_at_failure": state["seq"]})
        state["failed"] = True
        return False, None
    if state["failed"]:  # an exception was swallowed inside Moonlight's own code
        return False, value
    return True, value


summary = {"main_commit": "2cd2d63", "side": SIDE, "app_files": None, "side": SIDE, "url_set_to": fetch.URL, "pause_seconds": PAUSE, "diseases": []}


def save_summary(final=False):
    summary["calls_total"] = len(calls)
    summary["failures"] = failures
    summary["final_size_step"] = fetch._size_step
    summary["final_api"] = fetch._api
    summary["finished"] = final
    (OUT / "run_summary.json").write_text(json.dumps(summary, indent=1, default=list))
    (OUT / "calls_index.json").write_text(json.dumps(calls, indent=0))


def stop(where):
    summary["stopped_at"] = where
    save_summary()
    print("STOPPED:", where, json.dumps(failures, indent=1)[:1500], flush=True)
    sys.exit(2)


# the two files the app opens at start-up, as api._check_hand_lists does
api._trials = trials.Trials.open()
api._search = disease_search.SearchFile.open()
summary_files = {'trials_open': api._trials is not None, 'search_open': api._search is not None}

# ---------- the run ----------
ok, version = run_step("data_version", fetch.data_version)
summary["data_version"] = version
summary["app_files"] = summary_files
summary["detected_api"] = fetch._api
print("data_version", version, "api", fetch._api, flush=True)
if not ok:
    stop("data_version")

for d in diseases:
    did = d["id"]
    row = {"disease": did, "name": d["name"], "api": fetch._api}
    summary["diseases"].append(row)
    print("==", did, d["name"], flush=True)
    disease = None
    # 1 search
    ok, matches = run_step(f"search {did}", lambda: fetch.search_matches(d["text"]))
    if not ok:
        stop(f"search {did}")
    row["search"] = {"matches": len(matches), "disease_in_matches": any(m.disease.id == did for m in matches)}
    # 2 disease
    ok, disease = run_step(f"disease {did}", lambda: fetch.fetch_disease(did))
    if not ok:
        stop(f"disease {did}")
    row["disease"] = {"found": disease is not None}
    # 3 family
    ok, fam = run_step(f"family {did}", lambda: fetch.fetch_family(disease))
    if not ok:
        stop(f"family {did}")
    row["family"] = {"parents": len(fam.parents), "children": len(fam.children)}
    # 4 targets (and the evidence line)
    ok, targets = run_step(f"targets {did}", lambda: fetch.fetch_targets(disease, api.TOP_TARGETS))
    if not ok:
        stop(f"targets {did}")
    built = [t for t in targets if t.evidence_scores]
    left_off = [t for t in targets if not t.evidence_scores]
    row["targets"] = {"read": len(targets), "evidence_line_built": len(built), "evidence_line_left_off": len(left_off),
                      "left_off_symbols": [t.symbol for t in left_off]}
    # 5 disease medicines
    ok, listed = run_step(f"disease medicines {did}", lambda: fetch.fetch_listed_medicines(disease))
    if not ok:
        stop(f"disease medicines {did}")
    data = state["last_data"]
    row["disease_medicines"] = {"families": len(listed), "lists": lists_in(data), "warnings": warnings_in(data)}
    ok, approved = run_step(f"approved {did}", lambda: fetch.fetch_approved(disease))
    if not ok:
        stop(f"approved {did}")
    row["approved_families"] = len(approved)
    # 6 each protein's medicines, one at a time
    row["proteins"] = []
    for t in targets:
        ok, paths = run_step(f"protein medicines {did} {t.id}", lambda: fetch.fetch_paths(disease, t))
        if not ok:
            stop(f"protein medicines {did} {t.id}")
        data = state["last_data"]
        row["proteins"].append({"id": t.id, "symbol": t.symbol, "paths": len(paths), "lists": lists_in(data),
                                "warnings": warnings_in(data)})
    # 7 the page's own chain, from the saved answers of this run (nothing new unless a matched-medicine batch is needed)
    seq_before = state["seq"]
    ok, found = run_step(f"api._find {did}", lambda: api._find(did))
    row["page_chain"] = {"requests_not_already_answered": state["seq"] - seq_before}
    if not ok:
        stop(f"api._find {did}")
    save_summary()

# 8 the batched medicine question: the first up to 40 medicine ids on each page's own list
batched = []
for d in diseases:
    did = d["id"]
    disease = fetch.fetch_disease(did)
    ids = []
    for item in fetch.fetch_listed_medicines(disease):
        for form in item.medicine.forms:
            ids.append(form.id)
    ids = ids[:40]
    ok, facts = run_step(f"batched medicines {did}", lambda: fetch.fetch_drug_facts(ids))
    if not ok:
        stop(f"batched medicines {did}")
    data = state["last_data"]
    batched.append({"disease": did, "asked": len(ids), "found": len(facts), "warnings": warnings_in(data),
                    "size_step_after": fetch._size_step})
    summary["batched"] = batched
    save_summary()

save_summary(final=True)
print("DONE", len(calls), "requests", flush=True)
