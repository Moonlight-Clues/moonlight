"""Ticket NP1. Which living thing each named non-human target belongs to, from ChEMBL_37.

    python scripts/build_target_organisms.py build \
        --medicines moonlight/medicines.sqlite --copy moonlight_ot.sqlite \
        --out moonlight/target_organisms.json [--report REPORT.md]

Run by hand, once, never at image build or page time: the page reads only the file this writes.

Which medicines: every medicine with a full page (medicines.sqlite page = 'full') and no protein row,
whose forms' mechanism rows in the copy name a target (the copy's moa.target_name, ticket NP1 part 1)
with no Open Targets protein (moa.targets empty).

For each, ChEMBL's own records, pinned to ChEMBL_37:
    status      /status.json must say chembl_db_version ChEMBL_37, else the run stops.
    mechanisms  /mechanism.json?molecule_chembl_id__in=<the medicine's form ids>
    targets     /target/<id>.json for each mechanism's target: pref_name, organism, tax_id.
A mechanism's target belongs to a target name when its pref_name is that name (case ignored).
Open Targets folds ChEMBL mechanisms that share a name into one row (albendazole's "Tubulin" is two
ChEMBL targets, one in Taeniidae, one in Nematoda), so one name can have several targets.

The file: {"ticket", "source", "release", "release_date", "sha256", "targets": [...]}, each target
{"medicine_id", "target_name", "chembl_target_id", "organism", "tax_id"}, in medicine id order, then
the copy's mechanism order, then ChEMBL target id. sha256 is of the "targets" list written as compact
JSON with sorted keys (tests check it). A name with no ChEMBL match is not written; it is in the report.
Homo sapiens targets ARE written, so the record is whole; the page never shows them (medicine_page
non_human_line), and the report lists them for review.

The network is reached through chembl_get only, so tests replace it.
"""

import argparse
import collections
import hashlib
import json
import pathlib
import sqlite3
import sys
import time
from typing import Callable, Dict, List, Optional

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = "https://www.ebi.ac.uk/chembl/api/data"
RELEASE = "ChEMBL_37"
USER_AGENT = "moonlight-target-organisms (research tool)"
TIMEOUT_SECONDS = 60
TRIES = 5


class BuildError(RuntimeError):
    """Something the build must not guess about. Nothing is written."""


def chembl_get(path: str) -> dict:
    """One GET of a ChEMBL API answer as JSON, with retries on no answer or a 5xx."""
    last = ""
    for attempt in range(TRIES):
        try:
            answer = requests.get(f"{API}/{path}", timeout=TIMEOUT_SECONDS,
                                  headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        except requests.RequestException as error:
            last = str(error)
        else:
            if answer.status_code == 200:
                return answer.json()
            last = f"{answer.status_code}"
            if 400 <= answer.status_code < 500:
                break
        time.sleep(2 * (attempt + 1))
    raise BuildError(f"ChEMBL {path}: {last}")


def body_sha256(targets: List[dict]) -> str:
    body = json.dumps(targets, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def named_medicines(medicines: pathlib.Path, copy: pathlib.Path) -> "collections.OrderedDict[str, dict]":
    """medicine id -> {"name", "forms", "target_names"} for full pages with no protein row and a named target."""
    med = sqlite3.connect(f"{pathlib.Path(medicines).resolve().as_uri()}?mode=ro", uri=True)
    ot = sqlite3.connect(f"{pathlib.Path(copy).resolve().as_uri()}?mode=ro", uri=True)
    columns = [r[1] for r in ot.execute("pragma table_info(moa)")]
    if "target_name" not in columns:
        raise BuildError(f"{copy} has no moa.target_name: build the copy with ticket NP1's build_ot_copy.py")
    forms: Dict[str, List[str]] = collections.defaultdict(list)
    for form, medicine in med.execute("select id, medicine_id from form order by rowid"):
        forms[medicine].append(form)
    out: "collections.OrderedDict[str, dict]" = collections.OrderedDict()
    counts = collections.Counter()
    for medicine_id, name, proteins in med.execute(
            "select id, name, proteins from medicine where page = 'full' order by id"):
        if json.loads(proteins):
            continue
        counts["no_protein"] += 1
        ids = forms.get(medicine_id) or [medicine_id]
        names: List[str] = []
        for form in ids:
            for target_name, targets in ot.execute(
                    "select target_name, targets from moa where drug_id = ? order by seq", (form,)):
                if target_name and not [t for t in json.loads(targets or "[]") if t] and target_name not in names:
                    names.append(target_name)
        if names:
            out[medicine_id] = {"name": name, "forms": ids, "target_names": names}
    named_medicines.counts = dict(counts, named=len(out))
    return out


def resolve(medicines: "collections.OrderedDict[str, dict]", get: Callable[[str], dict] = None,
            log: Callable[[str], None] = print) -> dict:
    """ChEMBL_37's targets for every medicine's target names."""
    get = get or chembl_get
    status = get("status.json")
    if status.get("chembl_db_version") != RELEASE:
        raise BuildError(f"ChEMBL answers {status.get('chembl_db_version')!r}, not {RELEASE}: stopped")
    target_cache: Dict[str, dict] = {}
    rows, unmatched = [], []
    for n, (medicine_id, entry) in enumerate(medicines.items(), 1):
        answer = get("mechanism.json?limit=1000&molecule_chembl_id__in=" + ",".join(entry["forms"]))
        target_ids = []
        for mechanism in answer.get("mechanisms") or []:
            t = mechanism.get("target_chembl_id")
            if t and t not in target_ids:
                target_ids.append(t)
        for t in target_ids:
            if t not in target_cache:
                target_cache[t] = get(f"target/{t}.json")
        for target_name in entry["target_names"]:
            found = sorted((t for t in target_ids
                            if (target_cache[t].get("pref_name") or "").casefold() == target_name.casefold()),
                           key=lambda t: int(t[6:]))
            if not found:
                unmatched.append({"medicine_id": medicine_id, "medicine": entry["name"], "target_name": target_name,
                                  "chembl_targets": [f"{t} {target_cache[t].get('pref_name')}" for t in target_ids]})
            for t in found:
                record = target_cache[t]
                rows.append({"medicine_id": medicine_id, "target_name": target_name, "chembl_target_id": t,
                             "organism": record.get("organism"), "tax_id": record.get("tax_id")})
        if n % 50 == 0:
            log(f"{n} of {len(medicines)} medicines")
    return {"status": status, "targets": rows, "unmatched": unmatched}


def write(out: pathlib.Path, status: dict, targets: List[dict]) -> dict:
    data = {"ticket": "NP1", "source": f"ChEMBL API ({API}), read by scripts/build_target_organisms.py",
            "release": status["chembl_db_version"], "release_date": status.get("chembl_release_date"),
            "sha256": body_sha256(targets), "targets": targets}
    pathlib.Path(out).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return data


def report(medicines, result, counts) -> str:
    targets = result["targets"]
    by_medicine = collections.defaultdict(list)
    for t in targets:
        by_medicine[t["medicine_id"]].append(t)
    human = sorted({t["medicine_id"] for t in targets if t["organism"] == "Homo sapiens" or t["tax_id"] == 9606})
    no_organism = sorted({t["medicine_id"] for t in targets if not t["organism"]})
    organisms = collections.Counter(t["organism"] for t in targets if t["organism"])
    lines = [f"# NP1 target organisms ({result['status']['chembl_db_version']})", "",
             f"- Full medicine pages with no protein row: {counts['no_protein']}",
             f"- Of those, with a target name in the copy: {counts['named']}",
             f"- Target name rows matched to a ChEMBL target: {len(targets)}",
             f"- Target names with no ChEMBL match: {len(result['unmatched'])}",
             f"- Medicines with a Homo sapiens target (held off the page): {len(human)}",
             f"- Medicines with a target that has no organism (held off the page): {len(no_organism)}",
             f"- Distinct organisms: {len(organisms)}", "", "## Homo sapiens", ""]
    for m in human:
        lines.append(f"- {medicines[m]['name']} ({m}): " + "; ".join(
            f"{t['target_name']} -> {t['chembl_target_id']} {t['organism']}" for t in by_medicine[m]))
    lines += ["", "## No organism", ""]
    for m in no_organism:
        lines.append(f"- {medicines[m]['name']} ({m}): " + "; ".join(
            f"{t['target_name']} -> {t['chembl_target_id']} {t['organism']}" for t in by_medicine[m]))
    lines += ["", "## No ChEMBL match", ""]
    for u in result["unmatched"]:
        lines.append(f"- {u['medicine']} ({u['medicine_id']}): {u['target_name']!r}; ChEMBL's mechanism targets: "
                     + (", ".join(u["chembl_targets"]) or "none"))
    lines += ["", "## Organisms", ""] + [f"- {o}: {n}" for o, n in sorted(organisms.items())]
    lines += ["", "## Every medicine", ""]
    for m, entry in medicines.items():
        lines.append(f"- {entry['name']} ({m}): " + ("; ".join(
            f"{t['target_name']} in {t['organism']}" for t in by_medicine[m]) or "no ChEMBL match"))
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build")
    b.add_argument("--medicines", type=pathlib.Path, default=ROOT / "moonlight" / "medicines.sqlite")
    b.add_argument("--copy", type=pathlib.Path, required=True)
    b.add_argument("--out", type=pathlib.Path, default=ROOT / "moonlight" / "target_organisms.json")
    b.add_argument("--report", type=pathlib.Path)
    args = parser.parse_args(argv)
    try:
        medicines = named_medicines(args.medicines, args.copy)
        counts = named_medicines.counts
        result = resolve(medicines)
    except BuildError as error:
        print(f"stopped: {error}", file=sys.stderr)
        return 1
    data = write(args.out, result["status"], result["targets"])
    print(f"{args.out}: {len(data['targets'])} rows, {data['release']}, sha256 {data['sha256']}")
    if args.report:
        args.report.write_text(report(medicines, result, counts), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
