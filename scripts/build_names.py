"""Build moonlight/names.json from the hand lists and Open Targets 26.12 (ticket OT2; was 26.09).

Every medicine id (ChEMBL) and disease id (MONDO, Orphanet, EFO, and the
other Open Targets disease prefixes) written in the hand lists is mapped to
the name Open Targets Platform 26.09 sends. The script asks the Platform
GraphQL API and checks meta.dataVersion is 26.09 before it trusts a name.
A medicine name is drug(chemblId).name. A disease name is disease(efoId).name.
Both are stored as sent.

The file is one JSON object with the ids in sorted order, so a second run
writes the same bytes.

    python scripts/build_names.py
"""

import json
import re
import urllib.request

ROOT_LISTS = (
    "corrections.json",
    "approvals.json",
    "limits.json",
    "confirmed.json",
    "withdrawals.json",
    "pmda_summaries.json",
    "salt_parents.json",
    "source_overrides.json",  # ticket CORR3: the two lists the Corrections page now shows
    "card_notes.json",
    "trial_remaps.json",  # ticket REMAP1
    "trial_drops.json",  # ticket OBS34
)
# Open Targets disease ids use these prefixes. CHEMBL is a medicine.
ID_RE = re.compile(
    r"\b(CHEMBL\d+|MONDO_\d+|Orphanet_\d+|EFO_\d+|DOID_\d+|HP_\d+|GO_\d+|MP_\d+|OTAR_\d+|OBA_\d+)\b"
)
ENDPOINT = "https://api.2612.platform.opentargets.org/graphql"  # ticket OT2
RELEASE = "26.12"
BATCH = 40
# Kept as written by hand: FOLD1 (MAIN 8, 4 Dec) spelt Factor VIII with roman numerals, because
# explain._display turns Open Targets' "HUMAN COAGULATION FACTOR VIII" into "... Viii".
# MAIN 9 (OT2, 7 Dec): MONDO_0007100 keeps "hereditary ATTR amyloidosis", the name patients, doctors and
# tafamidis' label use; 26.12 sends "familial amyloid neuropathy", older and narrower. UNSIGNED: on
# Kashish's sheet as a kept name. A retired id named through it (EFO_0700065, C-296) gets it too.
KEPT = {"CHEMBL2108175": "Human Coagulation Factor VIII",
        "MONDO_0007100": "hereditary ATTR amyloidosis"}


def hand_list_dir():
    from pathlib import Path
    return Path(__file__).resolve().parent.parent / "moonlight"


def ids_in(text):
    return set(ID_RE.findall(text))


def ids_by_list():
    folder = hand_list_dir()
    found = {}
    for name in ROOT_LISTS:
        found[name] = ids_in((folder / name).read_text(encoding="utf-8"))
    return found


def _post(query):
    body = json.dumps({"query": query}).encode("utf-8")
    request = urllib.request.Request(
        ENDPOINT, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if payload.get("errors"):
        raise SystemExit(f"Open Targets returned an error: {payload['errors']!r}")
    return payload["data"]


def require_release():
    data = _post("{ meta { dataVersion { year month } } }")
    version = data["meta"]["dataVersion"]
    got = f"{version['year']}.{version['month']}"
    if got != RELEASE:
        raise SystemExit(f"Open Targets data version is {got}, not {RELEASE}.")
    return got


def fetch_names(ids):
    """id -> name, as Open Targets sent it. An id with no record is omitted."""
    names = {}
    ordered = sorted(ids)
    for start in range(0, len(ordered), BATCH):
        chunk = ordered[start:start + BATCH]
        fields = []
        for index, one in enumerate(chunk):
            if one.startswith("CHEMBL"):
                fields.append(f'i{index}: drug(chemblId: "{one}") {{ name }}')
            else:
                fields.append(f'i{index}: disease(efoId: "{one}") {{ name }}')
        data = _post("query { " + " ".join(fields) + " }")
        for index, one in enumerate(chunk):
            row = data.get(f"i{index}")
            if row and isinstance(row.get("name"), str) and row["name"]:
                names[one] = row["name"]
    return names


def names_with_moves(ids):
    """Ticket OT2 (MAIN 9). (names, mapped, missing). An id 26.12 retired has no name of its own any
    more: it is named through its successor in moonlight/moved_addresses.json (mapped: old id ->
    successor). An id still without a name (retired with no successor, or unknown) is missing."""
    names = fetch_names(ids)
    retired = json.loads((hand_list_dir() / "moved_addresses.json").read_text(encoding="utf-8"))["retired"]
    successors = {old: retired[old]["to"] for old in sorted(set(ids) - set(names))
                  if old in retired and retired[old].get("to")}
    if successors:
        found = fetch_names(set(successors.values()))
        for old, new in successors.items():
            if new in found:
                names[old] = KEPT.get(new, found[new])
    mapped = {old: new for old, new in successors.items() if old in names}
    for one, name in KEPT.items():
        if one in names:
            names[one] = name
    return names, mapped, sorted(set(ids) - set(names))


def dumps(names):
    return json.dumps(names, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def main():
    by_list = ids_by_list()
    every = set().union(*by_list.values())
    release = require_release()
    names, mapped, missing = names_with_moves(every)
    folder = hand_list_dir()
    (folder / "names.json").write_text(dumps(names), encoding="utf-8")
    print(f"release {release}")
    print(f"ids {len(every)} named {len(names)} missing {len(missing)}")
    for name in ROOT_LISTS:
        print(f"  {name}: {len(by_list[name])}")
    for old, new in mapped.items():
        print(f"  named through moved_addresses.json: {old} -> {new} ({names[old]})")
    if missing:
        print("no Open Targets name:")
        for one in missing:
            print(f"  {one}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
