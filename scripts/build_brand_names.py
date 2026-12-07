"""Ticket MEDS1. Draft moonlight/brand_names.json from openFDA label brand_name fields.

No API key. At most one request each GAP seconds (under two a second). The
brand strings asked are the ones PR 332 searched. The medicine is whatever
the label's substance_name / generic_name matches in our own page names.
A brand with two active substances is written under left_out, not as a nickname.

    python scripts/build_brand_names.py
"""
import json
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from moonlight import brand_names  # noqa: E402
from moonlight.disease_index import fold  # noqa: E402

GAP = 0.55  # under two requests a second
OUT = ROOT / "moonlight" / "brand_names.json"
API = "https://api.fda.gov/drug/label.json"
# The brand strings PR 332 typed into search (docs/MED-NAMES_report.md,
# branch reports/med-names). This list does not say which medicine each one is.
BRANDS_ASKED = (
    "Tylenol", "Advil", "Panadol", "Lipitor", "Glucophage", "Ventolin", "Prozac",
    "Zoloft", "Viagra", "Lasix", "Augmentin", "Zocor", "Norvasc", "Prilosec",
    "Crestor", "Ozempic", "Humira", "Synthroid", "Eliquis", "Plavix", "Zithromax",
    "Cipro", "Bactrim", "Tamiflu", "EpiPen",
)


def fetch(brand: str):
    """openfda objects for labels whose brand_name field matches this string. [] when openFDA has none."""
    query = 'openfda.brand_name:"' + brand.replace('"', "") + '"'
    url = API + "?" + urllib.parse.urlencode({"search": query, "limit": "20"})
    request = urllib.request.Request(url, headers={"User-Agent": "Moonlight-MEDS1-draft/1.0", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=60) as answer:
            body = json.loads(answer.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return []
        raise
    return [row.get("openfda") or {} for row in body.get("results") or []]


def leading_word(query: str, labels, name_to_id: dict):
    """The medicine named when brand_name starts with this word.

    The word is taken from the brand_name field (its first word). If two
    medicines both use that first word, the one on more labels is kept and
    the others are named on the row for a person to read.
    """
    counts: dict = {}
    sample: dict = {}
    for openfda in labels:
        cores = []
        for core in brand_names._cores(openfda):
            if core not in cores:
                cores.append(core)
        if len(cores) != 1 or cores[0] not in name_to_id:
            continue
        medicine_id = name_to_id[cores[0]]
        for shown in brand_names._brand_strings(openfda):
            words = shown.split()
            if words and fold(words[0]) == fold(query):
                counts[medicine_id] = counts.get(medicine_id, 0) + 1
                sample.setdefault(medicine_id, (words[0], cores[0], shown))
    if not counts:
        return None
    best = max(counts, key=lambda medicine_id: (counts[medicine_id], medicine_id))
    word, substance, full = sample[best]
    others = [medicine_id for medicine_id in counts if medicine_id != best]
    row = {"brand": word, "medicine_id": best, "substance": substance, "generic_name": full,
           "from_brand_name": full}
    if others:
        row["also_seen_medicine_ids"] = others
    return row


def main() -> int:
    waited = 0.0
    rows = []
    asked = []
    by_query = {}
    for brand in BRANDS_ASKED:
        time.sleep(GAP)
        waited += GAP
        found = fetch(brand)
        by_query[brand] = found
        asked.append({"query": brand, "labels": len(found)})
        rows.extend(found)
        print(f"{brand}: {len(found)} labels", flush=True)
    index = brand_names.name_index()
    draft = brand_names.decide(rows, index)
    have = {fold(row["brand"]) for row in draft["brands"]}
    for query, labels in by_query.items():
        if fold(query) in have:
            continue
        extra = leading_word(query, labels, index)
        if extra and fold(extra["brand"]) not in have:
            draft["brands"].append(extra)
            have.add(fold(extra["brand"]))
            print(f"leading word {extra['brand']} -> {extra['medicine_id']}", flush=True)
    draft["brands"].sort(key=lambda row: fold(row["brand"]))
    draft["unsigned"] = True
    draft["source"] = (
        "openFDA drug label API https://api.fda.gov/drug/label.json, field openfda.brand_name "
        "(and substance_name / generic_name to see which medicine). No API key. "
        "Drafted 2026-12-06. Requests were at least 0.55 s apart. "
        "The strings searched are the brand names in PR 332 (docs/MED-NAMES_report.md, "
        "branch reports/med-names). The medicine id is a page whose name matches the label's "
        "substance, not a brand remembered by hand."
    )
    draft["note"] = "UNSIGNED. Kashish has not signed these brand names. They are on so search can find them."
    draft["asked"] = asked
    OUT.write_text(json.dumps(draft, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"kept {len(draft['brands'])}, left out {len(draft['left_out'])}, "
          f"generic restatements {len(draft['skipped_generic'])}, waited {waited:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
