"""Ticket 3.36 step 5. Run fetch.py's own reading code, offline, on saved answers.

fetch._send (the one door to the network) is replaced by a lookup into the saved
files, as the tests do with unittest.mock.patch. Nothing touches the network.
Result is written to scratchpad/replay_<side>_<pass>.json.
usage: replay.py <side> <pass>      pass: as_is | version_bypassed
"""
import json
import os
import pathlib
import sys
import tempfile
import time
from unittest import mock

import requests

os.environ["MOONLIGHT_FIRESTORE_CACHE"] = "0"
sys.path.insert(0, "/home/user/moonlight")
from moonlight import cache, fetch  # noqa: E402
from moonlight.records import Disease, Target  # noqa: E402

FX = pathlib.Path("/home/user/moonlight/fixtures/staging_3_36")
SCRATCH = pathlib.Path(sys.argv[3]) if len(sys.argv) > 3 else pathlib.Path(".")
side, which = sys.argv[1], sys.argv[2]

saved = {}
for f in (FX / side).rglob("*.json"):
    rec = json.loads(f.read_text())
    key = json.dumps([rec["request"]["query"], rec["request"]["variables"]], sort_keys=True)
    saved.setdefault(key, rec)  # first ask wins; asks 1 and 2 are the same question


class NotSaved(Exception):
    pass


def fake_send(body):
    key = json.dumps([body["query"], body["variables"]], sort_keys=True)
    rec = saved.get(key)
    if rec is None:
        raise NotSaved("no saved answer for this request")
    if rec["http_status"] != 200:
        raise requests.HTTPError(f"HTTP {rec['http_status']}")
    if rec["answer"] is None:
        raise ValueError("answer was not JSON")
    return json.loads(json.dumps(rec["answer"]))  # a fresh copy each time


def fresh():
    cache.forget_memory()
    os.environ[cache.FOLDER_VARIABLE] = tempfile.mkdtemp(prefix="replay_cache_")
    fetch.forget_version()
    if which == "version_bypassed":
        fetch._version = "26.12"
        fetch._version_read_at = time.monotonic()


def attempt(fn):
    fresh()
    with mock.patch.object(fetch, "_send", fake_send):
        try:
            value = fn()
            return {"outcome": "ok", "result": summarize(value)}
        except NotSaved as exc:
            return {"outcome": "not_run", "error": str(exc)}
        except Exception as exc:  # noqa: BLE001 - we want every kind
            return {"outcome": "raised", "error_type": type(exc).__name__,
                    "is_FetchError": isinstance(exc, fetch.FetchError),
                    "error": str(exc)[:600]}


def summarize(value):
    if isinstance(value, dict):
        return {"items": len(value)}
    if isinstance(value, (list, tuple)):
        return {"items": len(value)}
    return {"items": None if value is None else 1}


def main():
    out = []
    ver = saved[json.dumps([fetch.VERSION_QUERY, {}], sort_keys=True)]
    # The version step on its own
    out.append({"kind": "version", "name": "version", **attempt(fetch.data_version)})
    diseases = json.loads((FX / "diseases.json").read_text())
    for d in diseases:
        disease = Disease(id=d["id"], name=d["name"])
        out.append({"kind": "search", "name": d["id"],
                    **attempt(lambda: fetch.search_matches(d["text"]))})
        out.append({"kind": "disease", "name": d["id"],
                    **attempt(lambda: fetch.fetch_disease(d["id"]))})
        out.append({"kind": "family", "name": d["id"],
                    **attempt(lambda: fetch.fetch_family(disease))})
        out.append({"kind": "targets", "name": d["id"],
                    **attempt(lambda: fetch.fetch_targets(disease, 25))})
        out.append({"kind": "disease_drugs", "name": d["id"],
                    **attempt(lambda: fetch.fetch_approved(disease))})
    for f in sorted((FX / side / "target_drugs").glob("*.json")):
        tid = f.stem
        out.append({"kind": "target_drugs", "name": tid,
                    **attempt(lambda: fetch.fetch_paths(
                        Disease(id="MONDO_0005148", name="x"),
                        Target(id=tid, symbol="?", name="?", score=0.0)))})
    for f in sorted((FX / side / "batched_drugs").glob("*.json")):
        rec = json.loads(f.read_text())
        ids = list(rec["request"]["variables"].values())
        out.append({"kind": "batched_drugs", "name": f.stem,
                    **attempt(lambda: fetch.fetch_drug_facts(ids))})
    path = SCRATCH / f"replay_{side}_{which}.json"
    path.write_text(json.dumps(out, indent=1))
    print(path, len(out))


main()
