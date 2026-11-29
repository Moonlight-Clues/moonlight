"""Ticket 3.36 probe. Sends fetch.py's own query texts to live and staging.

Read-only on the repo. Writes only into fixtures/staging_3_36/.
Resumable: a call whose file already exists is not sent again.
One request at a time, PAUSE seconds apart. Stops after 4 refusals in a row.
"""
import json
import pathlib
import sys
import time
from unittest import mock

import requests

sys.path.insert(0, "/home/user/moonlight")
from moonlight import fetch  # noqa: E402

OUT = pathlib.Path("/home/user/moonlight/fixtures/staging_3_36")
SIDES = {
    "live": "https://api.platform.opentargets.org/api/v4/graphql",
    "staging": "https://api.staging.platform.opentargets.xyz/api/v4/graphql",
}
PAUSE = 1.5
STOP_AFTER = 4

DISEASES = [  # id, text typed into the search query
    ("MONDO_0002050", "depressive disorder"),
    ("MONDO_0004979", "asthma"),
    ("MONDO_0005027", "epilepsy"),
    ("MONDO_0005148", "type 2 diabetes"),
    ("MONDO_0005180", "Parkinson disease"),
    ("MONDO_0008383", "rheumatoid arthritis"),
    ("MONDO_0011996", "chronic myeloid leukemia"),
    ("MONDO_0018874", "acute myeloid leukemia"),
    ("MONDO_0018912", "Cushing syndrome"),
    ("MONDO_0015924", "pulmonary arterial hypertension"),
    ("MONDO_0005249", "pneumonia"),
]

session = requests.Session()
refused_in_a_row = 0
sent = 0


def call(side, kind, name, query, variables):
    """Send one request unless saved. Returns the saved record."""
    global refused_in_a_row, sent
    path = OUT / side / kind / f"{name}.json"
    if path.exists():
        return json.loads(path.read_text())
    body = {"query": query, "variables": variables}
    t0 = time.time()
    record = {"side": side, "kind": kind, "url": SIDES[side], "request": body}
    try:
        r = session.post(SIDES[side], json=body, timeout=60,
                         headers={"User-Agent": "moonlight-staging-check"})
        record["http_status"] = r.status_code
        record["seconds"] = round(time.time() - t0, 2)
        try:
            record["answer"] = r.json()
        except ValueError:
            record["answer"] = None
            record["answer_text"] = r.text[:5000]
        refused = r.status_code != 200
    except requests.RequestException as exc:
        record["http_status"] = None
        record["transport_error"] = f"{type(exc).__name__}: {exc}"[:500]
        record["answer"] = None
        refused = True
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, separators=(",", ":"), ensure_ascii=False))
    sent += 1
    refused_in_a_row = refused_in_a_row + 1 if refused else 0
    print(f"{side:7} {kind:14} {name:40} HTTP {record['http_status']} "
          f"{'ERRORS' if (record.get('answer') or {}).get('errors') else ''}", flush=True)
    if refused_in_a_row >= STOP_AFTER:
        print("STOP: 4 refusals in a row", flush=True)
        sys.exit(3)
    time.sleep(PAUSE)
    return record


def data_of(rec):
    return ((rec or {}).get("answer") or {}).get("data") or {}


def main():
    # Batched query text and chunking come from fetch.py's own code.
    seen = []

    def recorder(query, variables):
        seen.append((query, variables))
        return {}

    # Phase A: per-disease questions
    for side in SIDES:
        call(side, "version", "version", fetch.VERSION_QUERY, {})
    for disease_id, text in DISEASES:
        for side in SIDES:
            call(side, "search", disease_id, fetch.SEARCH_QUERY,
                 {"text": text, "size": fetch.SEARCH_SIZE})
            call(side, "disease", disease_id, fetch.DISEASE_QUERY, {"diseaseId": disease_id})
            call(side, "family", disease_id, fetch.FAMILY_QUERY, {"diseaseId": disease_id})
            call(side, "targets", disease_id, fetch.TARGETS_QUERY,
                 {"diseaseId": disease_id, "size": 25})
            for ask in (1, 2):  # fetch.py asks this question twice
                call(side, "disease_drugs", f"{disease_id}.ask{ask}", fetch.DISEASE_DRUGS_QUERY,
                     {"diseaseId": disease_id})

    # Phase B: the proteins those pages need (union of both sides' lists).
    # Staging checks a query's words before it looks at the protein, so if the
    # first staging answer is a validation failure, one protein per disease page
    # is asked (22 requests) instead of all of them. Otherwise every protein.
    proteins = {}
    top = {}
    for disease_id, _ in DISEASES:
        for side in SIDES:
            rec = json.loads((OUT / side / "targets" / f"{disease_id}.json").read_text())
            d = (data_of(rec).get("disease") or {})
            for row in ((d.get("associatedTargets") or {}).get("rows") or []):
                proteins.setdefault(row["target"]["id"], set()).add(disease_id)
                top.setdefault(disease_id, row["target"]["id"])
    (OUT / "proteins_used.json").write_text(json.dumps(
        {k: sorted(v) for k, v in sorted(proteins.items())}, indent=1))
    order = sorted(proteins)
    if not top:  # live answers exist; staging targets query fails, so use live's list
        print("no targets found", flush=True)
    first = order[0]
    r0 = call("staging", "target_drugs", first, fetch.TARGET_DRUGS_QUERY, {"targetId": first})
    call("live", "target_drugs", first, fetch.TARGET_DRUGS_QUERY, {"targetId": first})
    all_failed = (r0.get("answer") or {}).get("data") is None
    chosen = order if not all_failed else sorted(set(top.values()))
    print(f"target_drugs: staging first answer {'FAILED validation' if all_failed else 'ok'}; "
          f"asking {len(chosen)} of {len(order)} proteins", flush=True)
    for target_id in chosen:
        for side in SIDES:
            call(side, "target_drugs", target_id, fetch.TARGET_DRUGS_QUERY, {"targetId": target_id})

    # Phase C: the batched medicine question, over the medicines on the 11 Approved-list
    # answers (both sides), in the chunks fetch_drug_facts itself would make.
    ids = set()
    for disease_id, _ in DISEASES:
        for side in SIDES:
            rec = json.loads((OUT / side / "disease_drugs" / f"{disease_id}.ask1.json").read_text())
            d = data_of(rec).get("disease") or {}
            for row in ((d.get("drugAndClinicalCandidates") or {}).get("rows") or []):
                if (row.get("drug") or {}).get("id"):
                    ids.add(row["drug"]["id"])
    ids = sorted(ids)
    (OUT / "medicines_used.json").write_text(json.dumps(ids, indent=1))
    with mock.patch.object(fetch, "_ask", recorder):
        fetch.fetch_drug_facts(ids)
    last = len(seen) - 1
    first_pair = [call(side, "batched_drugs", "batch_000", *seen[0], ) if False else
                  call(side, "batched_drugs", "batch_000", seen[0][0], seen[0][1]) for side in SIDES]
    failed = (first_pair[1].get("answer") or {}).get("data") is None
    numbers = [0, last] if failed else range(len(seen))
    print(f"batched: staging first answer {'FAILED' if failed else 'ok'}; asking batches {list(numbers)[:5]}... of {len(seen)}", flush=True)
    for number in numbers:
        for side in SIDES:
            call(side, "batched_drugs", f"batch_{number:03d}", seen[number][0], seen[number][1])
    print(f"DONE. sent {sent} requests; {len(proteins)} proteins, {len(ids)} medicines, "
          f"{len(seen)} batches", flush=True)


main()
