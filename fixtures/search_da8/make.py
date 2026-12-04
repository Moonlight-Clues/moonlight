"""Ticket SR1. How the files in this folder were made (run once, 4 Dec 2026).

    python fixtures/search_da8/make.py

opentargets_search.json  Open Targets' live search answers (data 26.09) for
                         each DA8 term, and for the " syndrome"/" disease"
                         retries of a term with no hit (ticket 3.60). Exactly
                         the request fetch.py sends.
copy_cut.json            For every id in those answers: its direct parents in
                         Moonlight's Open Targets copy (26.09, ot_pin.json) and
                         whether its page is listed in pages_26_09.json.xz
                         (the IX1 cut of pages.sqlite) and not a measurement in
                         moonlight/addresses.json, and whether the copy files
                         it under "measurement" (EFO_0001444 among its
                         therapeutic areas).
index_exact.json.xz      For every listed page in pages_26_09.json.xz: every
                         exact synonym the copy holds for it.
Needs the network (Open Targets) and moonlight/moonlight_ot.sqlite.
"""

import csv
import json
import lzma
import pathlib
import sqlite3
import sys

import requests

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))
from moonlight import fetch  # noqa: E402

MEASUREMENT = "EFO_0001444"  # Open Targets' "measurement" area
PAGES = ROOT / "tests" / "fixtures" / "index_ix1" / "pages_26_09.json.xz"


def ask(body):
    answer = requests.post(fetch.URL, json=body, timeout=60)
    answer.raise_for_status()
    found = answer.json()
    assert not found.get("errors"), found
    return found


def main():
    terms = [row["term"] for row in csv.DictReader(open(ROOT / "fixtures" / "search_da8.csv", encoding="utf-8"))]
    answers = {}
    for term in terms:
        for text in [term] + [term.strip() + end for end in fetch.EMPTY_SEARCH_RETRY_ENDINGS]:
            answers[text] = ask({"query": fetch.SEARCH_QUERY, "variables": {"text": text, "size": fetch.SEARCH_SIZE}})
            if answers[text]["data"]["search"]["hits"]:
                break
    version = ask({"query": fetch.VERSION_QUERY})["data"]["meta"]["dataVersion"]
    (HERE / "opentargets_search.json").write_text(json.dumps(
        {"recorded": "2026-12-04", "data_version": version, "answers": answers},
        ensure_ascii=False, sort_keys=True, separators=(",", ":")), encoding="utf-8")

    pages = json.loads(lzma.decompress(PAGES.read_bytes()))
    measurements = set(json.loads((ROOT / "moonlight" / "addresses.json").read_text())["measurements"])
    listed = {row[0] for row in pages["pages"] if row[2] == "listed" and row[0] not in measurements}
    lite = sqlite3.connect(ROOT / "moonlight" / "moonlight_ot.sqlite")
    ids = sorted({hit["id"] for found in answers.values() for hit in found["data"]["search"]["hits"]})
    cut = {}
    for disease_id in ids:
        row = lite.execute("select parents, therapeutic_areas from disease where id = ?", (disease_id,)).fetchone()
        cut[disease_id] = {"parents": json.loads(row[0] or "[]") if row else [], "listed": disease_id in listed,
                           "measurement": bool(row) and MEASUREMENT in json.loads(row[1] or "[]")}
    (HERE / "copy_cut.json").write_text(json.dumps(cut, sort_keys=True, indent=0), encoding="utf-8")

    exact = {}
    for disease_id in sorted(listed):
        row = lite.execute("select exact from disease where id = ?", (disease_id,)).fetchone()
        if row and row[0]:
            exact[disease_id] = json.loads(row[0])
    (HERE / "index_exact.json.xz").write_bytes(lzma.compress(json.dumps(
        {"release": pages["release"], "exact": exact}, ensure_ascii=False, sort_keys=True).encode("utf-8")))


if __name__ == "__main__":
    main()
