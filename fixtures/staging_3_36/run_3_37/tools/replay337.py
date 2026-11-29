"""Ticket 3.37 step 5. Build the 11 pages with api._build_clues from the saved staging answers. Offline.

fetch._send is replaced by a lookup into fixtures/staging_3_36/run_3_37/calls/ and the network is
blocked, so a request that was not saved fails loudly. Nothing in the repo is changed.
"""
import gzip
import json
import os
import pathlib
import sys
import tempfile
import traceback

SC = pathlib.Path(sys.argv[1])
MAIN = SC / "main_2cd2d63"
OUT = pathlib.Path("/home/user/moonlight/fixtures/staging_3_36/run_3_37")
os.environ["MOONLIGHT_FIRESTORE_CACHE"] = "0"
os.environ["MOONLIGHT_CACHE_DIR"] = tempfile.mkdtemp(prefix="replay337_cache_")
sys.path.insert(0, str(MAIN))
import requests  # noqa: E402
from moonlight import api, disease_search, fetch, trials  # noqa: E402

assert pathlib.Path(fetch.__file__).resolve().is_relative_to(MAIN)


class NotSaved(Exception):
    pass


def no_network(*a, **k):
    raise NotSaved("a network call was attempted outside fetch._send")


requests.Session.request = no_network  # blocks every HTTP call, so nothing can reach the network

saved = {}
for f in sorted((OUT / "calls").glob("*.json.gz")):
    rec = json.loads(gzip.open(f, "rt").read())
    key = json.dumps([rec["request"]["query"], rec["request"]["variables"]], sort_keys=True)
    ans = rec["answer"]
    if ans is None and rec.get("answer_same_as"):
        ans = json.loads(gzip.open(OUT / rec["answer_same_as"], "rt").read())["answer"]
    if rec.get("http_status") == 200 and ans is not None:
        saved.setdefault(key, ans)

asked = {"n": 0}


def lookup(body):
    asked["n"] += 1
    key = json.dumps([body["query"], body["variables"]], sort_keys=True)
    if key not in saved:
        raise NotSaved(f"no saved answer for: {body['query'].strip().splitlines()[0]} {body['variables']}")
    return json.loads(json.dumps(saved[key]))


fetch._send = lookup
api._trials = trials.Trials.open()
api._search = disease_search.SearchFile.open()

diseases = json.loads(pathlib.Path("/home/user/moonlight/fixtures/staging_3_36/diseases.json").read_text())
(OUT / "pages").mkdir(exist_ok=True)
result = {"saved_answers_available": len(saved), "pages": []}
for d in diseases:
    did = d["id"]
    asked["n"] = 0
    row = {"disease": did, "name": d["name"]}
    try:
        page = api._build_clues(did)
        row["built"] = True
        row["requests_answered_from_saved_files"] = asked["n"]
        (OUT / "pages" / f"{did}.json").write_text(json.dumps(page, indent=1, sort_keys=True, default=list))
        row["approved_cards"] = [card.get("medicine") for card in page["approved"]]
        row["approved_ids"] = [card.get("id") for card in page["approved"]]
        row["narrower"] = [c.get("medicine") for c in page.get("narrower", [])]
        row["wider_group"] = [c.get("medicine") for c in page.get("wider_group", [])]
        # the evidence line: on the clue cards' proteins
        built = left = 0
        for tab in ("new_clues", "being_studied"):
            for card in page[tab]:
                for pr in card.get("proteins", []):
                    if "evidence" in pr:
                        built += 1
                    else:
                        left += 1
        row["evidence_line_on_clue_card_proteins"] = {"with": built, "without": left}
        row["tabs"] = {"approved": len(page["approved"]), "being_studied": len(page["being_studied"]),
                       "new_clues": len(page["new_clues"])}
    except BaseException as e:  # noqa: BLE001
        row["built"] = False
        row["failure"] = {"type": type(e).__name__, "message": str(e)[:1500],
                          "traceback": traceback.format_exc()[-2500:]}
        result["pages"].append(row)
        (OUT / "pages_summary.json").write_text(json.dumps(result, indent=1))
        print("FAILED", did, row["failure"]["type"], row["failure"]["message"], flush=True)
        sys.exit(2)
    result["pages"].append(row)
    print("page", did, row["tabs"], "evidence", row["evidence_line_on_clue_card_proteins"], flush=True)

# compare the Approved tab with section 7 of STAGING_REPORT.md
A = json.loads((SC / "analysis.json").read_text())
cmp = []
for row in result["pages"]:
    lists = A["approved_lists"][row["disease"]]
    page = dict(zip(row["approved_ids"], row["approved_cards"]))  # family id -> name
    sec7 = {v[0]: n for n, v in lists["staging_warnings100"].items()}
    live = {v[0]: n for n, v in lists["live"].items()}
    cmp.append({"disease": row["disease"], "name": row["name"], "page_approved": len(page), "section7_staging": len(sec7),
                "section7_live": len(live),
                "only_on_page": sorted([i, page[i]] for i in set(page) - set(sec7)),
                "only_in_section7": sorted([i, sec7[i]] for i in set(sec7) - set(page)),
                "page_only_vs_live": sorted([i, page[i]] for i in set(page) - set(live)),
                "live_only_vs_page": sorted([i, live[i]] for i in set(live) - set(page)),
                "same_as_section7": set(page) == set(sec7)})
result["comparison_with_section_7"] = cmp
(OUT / "pages_summary.json").write_text(json.dumps(result, indent=1))
print("DONE pages built:", sum(1 for p in result["pages"] if p["built"]), flush=True)
