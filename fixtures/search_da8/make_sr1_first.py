"""Ticket OLD1. Makes sr1_first_today.csv: the disease SR1 put first for each of DA8's 100 words on the old
route, frozen before OLD1 changed that route (MAIN 9's ruling, 6 Dec 2026).

The old /api/search sent the words to Open Targets and put the hits in SR1's order. This runs exactly that
code on SR1's own saved files, with no network:
- opentargets_search.json here (Open Targets' answers, data 26.09) at fetch._post_json,
- copy_cut.json here (listed, parents, measurement) at api._search_facts,
- no hand-list abbreviation (as SR1's tests did),
and writes term, first_id ("" when Open Targets found nothing), first_name.

Run from the repository root, on the commit before OLD1 or after (the code it runs is unchanged by OLD1):
    python3 fixtures/search_da8/make_sr1_first.py
"""

import csv
import json
import pathlib
import sys
from unittest.mock import patch

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from moonlight import api, fetch  # noqa: E402

ANSWERS = json.loads((HERE / "opentargets_search.json").read_text(encoding="utf-8"))["answers"]
CUT = json.loads((HERE / "copy_cut.json").read_text(encoding="utf-8"))


def facts(ids):
    return {i: api.SearchFacts(listed=CUT[i]["listed"], parents=tuple(CUT[i]["parents"]),
                               measurement=CUT[i]["measurement"]) for i in ids if i in CUT}


def sr1_first(words):
    fetch.forget_searches()
    with patch("moonlight.fetch._post_json", side_effect=lambda body: ANSWERS[body["variables"]["text"]]), \
            patch("moonlight.api._search_facts", side_effect=facts), \
            patch("moonlight.abbreviations.entry_for", return_value=None):
        order = api.search_order(words, fetch.search_matches(words))
    fetch.forget_searches()
    return (order[0].disease.id, order[0].disease.name) if order else ("", "")


def main():
    terms = [row["term"] for row in csv.DictReader((ROOT / "fixtures" / "search_da8.csv").open(encoding="utf-8"))]
    with (HERE / "sr1_first_today.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["term", "first_id", "first_name"])
        for term in terms:
            writer.writerow([term, *sr1_first(term)])
    print(f"{len(terms)} words -> fixtures/search_da8/sr1_first_today.csv")


if __name__ == "__main__":
    main()
