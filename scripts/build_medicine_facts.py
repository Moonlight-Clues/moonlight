"""Ticket MP2b. Build moonlight/medicine_facts.json: the medicine facts MP1 needs
that our Open Targets copy does not hold.

    python scripts/build_medicine_facts.py download --work DIR [--release 26.09]
    python scripts/build_medicine_facts.py build    --work DIR
                                    [--medicines moonlight/medicines.sqlite]
                                    [--copy moonlight/moonlight_ot.sqlite]
                                    [--out moonlight/medicine_facts.json]

Source: the 26.09 release's own tables on the EBI FTP (the release ot_pin.json
pins): output/drug_molecule and output/drug_warning, the Parquet files as
published. Nothing else. `download` fetches just those two, with the size and
SHA-1 checks of scripts/build_ot_copy.py. `build` needs duckdb (build time only,
as for the copy); the rest runs on the standard library.

One entry per parent medicine on MP2's rows (medicines.sqlite, built by
scripts/build_medicines.py). A medicine is folded exactly as MP2 folds it
(build_medicines.families_from_copy: Open Targets' parent, else
salt_parents.json, repeated to the top (FOLD1), else itself), so a warning on a salt form belongs to its
parent. An entry holds:

    drugType               the parent's own drugType (None if the table lacks it)
    smiles                 the parent's canonicalSmiles, small molecules only
    withdrawn              only when a form has a "Withdrawn" warning: a list,
                           one item per warning row: regions (the row's country
                           field, split on ";"), year (or None), sources (the
                           row's reference links, each once)
    boxed_warning          true when a form has a "Black Box Warning" row
    boxed_warning_sources  the links given on those rows (each once); only
                           when boxed_warning is true

No warning text is stored: no description, no toxicity class, no reason.
The build stops when a row of medicines.sqlite is marked withdrawn by the
database and this table gives it no Withdrawn warning (or the other way round),
or when the rows come from another release than the copy.
"""

import argparse
import json
import os
import pathlib
import sqlite3
import sys
import time
from typing import Callable, Dict, Iterable, List, Optional, Set, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

os.environ.setdefault("MOONLIGHT_FIRESTORE_CACHE", "0")

import build_medicines as MP2  # noqa: E402  (the folding of forms into a parent)
import build_ot_copy as P2  # noqa: E402  (the release download helpers)
from moonlight import ot_copy  # noqa: E402

DEFAULT_MEDICINES = MP2.DEFAULT_OUT
DEFAULT_OUT = ROOT / "moonlight" / "medicine_facts.json"
DATASETS = ("output/drug_molecule", "output/drug_warning")
WITHDRAWN = "withdrawn"
BOXED = "black box warning"
SMALL_MOLECULE = "Small molecule"


class BuildError(RuntimeError):
    """Something the build must not guess about. Nothing is written."""


# ------------------------------------------------------------ the two tables

def read_sources(work: pathlib.Path) -> Tuple[Dict[str, Tuple[Optional[str], Optional[str]]], List[dict]]:
    """(molecules {id: (drugType, canonicalSmiles)}, warnings) from the downloaded Parquet files."""
    import duckdb  # build time only

    def source(dataset):
        return f"read_parquet('{pathlib.Path(work) / dataset}/*.parquet')"
    con = duckdb.connect()
    molecules = {i: (t, smiles) for i, t, smiles in con.execute(
        f"select id, drugType, canonicalSmiles from {source(DATASETS[0])}").fetchall()}
    warnings = [{"chemblIds": ids or [], "warningType": kind, "country": country, "year": year,
                 "references": refs or []}
                for ids, kind, country, year, refs in con.execute(
                    'select chemblIds, warningType, country, year, "references" '
                    f"from {source(DATASETS[1])} order by id").fetchall()]
    con.close()
    return molecules, warnings


def download(work: pathlib.Path, release: str = "26.09", log: Callable[[str], None] = print) -> None:
    """Just the two datasets, into work/<dataset>/, with the copy build's size and SHA-1 checks."""
    work = pathlib.Path(work)
    P2.release_version(release, work)
    sums = P2.integrity(release, work)
    base = P2.BASE.format(release=release)
    for dataset in DATASETS:
        names = P2.files_of(dataset, sums)
        if not names:
            raise BuildError(f"{dataset} is not in release_data_integrity: stop and ask")
        for name in names:
            target = work / name
            target.parent.mkdir(parents=True, exist_ok=True)
            want = P2._head_retrying(f"{base}/{name}", P2.http_head_size, time.sleep)
            if not (target.exists() and target.stat().st_size == want and P2.sha1_of(target) == sums[name]):
                part = target.with_name(target.name + ".part")
                P2._fetch_retrying(f"{base}/{name}", part, P2.curl_resume, time.sleep)
                if part.stat().st_size != want or P2.sha1_of(part) != sums[name]:
                    raise BuildError(f"{name}: size or checksum does not match the release: stop and ask")
                part.rename(target)
            log(f"{name}: {want} bytes, size and SHA-1 checked")


# ---------------------------------------------------------------- the facts

def _links(references: Iterable[dict]) -> List[str]:
    found: List[str] = []
    for reference in references or []:
        url = (reference or {}).get("url")
        if url and url not in found:
            found.append(url)
    return found


def _regions(country: Optional[str]) -> List[str]:
    return [part.strip() for part in (country or "").split(";") if part.strip()]


def facts_for(families: Dict[str, dict], wanted: Set[str], molecules: dict, warnings: List[dict]) -> Dict[str, dict]:
    """The entry of every wanted parent medicine. families: build_medicines.families_from_copy."""
    missing = sorted(wanted - set(families))
    if missing:
        raise BuildError(f"not a medicine family in the copy: {missing[:5]}")
    family_of = {form: root for root, family in families.items() for form in family["form_ids"]}
    withdrawn: Dict[str, List[dict]] = {}
    boxed: Dict[str, List[str]] = {}
    for warning in warnings:
        kind = (warning["warningType"] or "").strip().lower()
        if kind not in (WITHDRAWN, BOXED):
            continue
        for root in sorted({family_of[i] for i in warning["chemblIds"] if i in family_of}):
            if root not in wanted:
                continue
            if kind == WITHDRAWN:
                withdrawn.setdefault(root, []).append({
                    "regions": _regions(warning["country"]), "year": warning["year"],
                    "sources": _links(warning["references"])})
            else:
                links = boxed.setdefault(root, [])
                links += [u for u in _links(warning["references"]) if u not in links]
    facts: Dict[str, dict] = {}
    for medicine_id in sorted(wanted):
        drug_type, smiles = molecules.get(medicine_id, (None, None))
        entry: dict = {"drugType": drug_type}
        if drug_type == SMALL_MOLECULE and smiles:
            entry["smiles"] = smiles
        if medicine_id in withdrawn:
            entry["withdrawn"] = sorted(withdrawn[medicine_id], key=lambda w: (w["year"] or 0, w["regions"]))
        entry["boxed_warning"] = medicine_id in boxed
        if medicine_id in boxed:
            entry["boxed_warning_sources"] = boxed[medicine_id]
        facts[medicine_id] = entry
    return facts


def counts_of(facts: Dict[str, dict]) -> Dict[str, int]:
    items = [w for e in facts.values() for w in e.get("withdrawn", [])]
    return {
        "medicines": len(facts),
        "small_molecules_with_smiles": sum("smiles" in e for e in facts.values()),
        "withdrawn": sum("withdrawn" in e for e in facts.values()),
        "boxed_warning": sum(e["boxed_warning"] for e in facts.values()),
        "boxed_warning_without_link": sum(e["boxed_warning"] and not e["boxed_warning_sources"]
                                          for e in facts.values()),
        "withdrawn_without_year": sum(w["year"] is None for w in items),
        "withdrawn_without_link": sum(not w["sources"] for w in items),
    }


def dumps(release: str, facts: Dict[str, dict]) -> str:
    """One entry per line, sorted: a small diff when the release changes."""
    lines = [f'  {json.dumps(i)}: {json.dumps(e, ensure_ascii=False, separators=(",", ":"))}'
             for i, e in sorted(facts.items())]
    return ("{\n"
            f'"release": {json.dumps(release)},\n'
            '"source": "Open Targets Platform 26.09 output/drug_molecule and output/drug_warning (EBI FTP)",\n'
            f'"counts": {json.dumps(counts_of(facts))},\n'
            '"medicines": {\n' + ",\n".join(lines) + "\n}\n}\n")


def build(medicines: pathlib.Path, copy_path: pathlib.Path, work: pathlib.Path, out: pathlib.Path,
          log: Callable[[str], None] = print) -> Dict[str, dict]:
    started = time.monotonic()
    lite = sqlite3.connect(f"{pathlib.Path(medicines).resolve().as_uri()}?mode=ro", uri=True)
    record = dict(lite.execute("select key, value from build").fetchall())
    rows = {i: (bool(json.loads(w).get("database"))) for i, w in lite.execute(
        "select id, withdrawal from medicine")}
    lite.close()
    copy = ot_copy.Copy(pathlib.Path(copy_path))
    if record.get("release") != copy.release:
        raise BuildError(f"the rows are from release {record.get('release')}, the copy is {copy.release}")
    families = MP2.families_from_copy(copy)
    molecules, warnings = read_sources(pathlib.Path(work))
    facts = facts_for(families, set(rows), molecules, warnings)
    marked = {i for i, e in facts.items() if "withdrawn" in e}
    database = {i for i, flag in rows.items() if flag}
    if marked != database:
        raise BuildError(f"withdrawn: the rows mark {len(database - marked)} the table gives no Withdrawn "
                         f"warning ({sorted(database - marked)[:3]}) and the table withdraws "
                         f"{len(marked - database)} the rows do not ({sorted(marked - database)[:3]})")
    out = pathlib.Path(out)
    temporary = out.with_name(out.name + ".part")
    temporary.write_text(dumps(copy.release, facts), encoding="utf-8")
    json.loads(temporary.read_text(encoding="utf-8"))  # it must read back
    os.replace(temporary, out)
    log(f"medicine facts {len(facts)}: {counts_of(facts)}; {out.stat().st_size} bytes; "
        f"{time.monotonic() - started:.0f} s")
    return facts


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    d = sub.add_parser("download")
    d.add_argument("--work", type=pathlib.Path, required=True)
    d.add_argument("--release", default="26.09")
    b = sub.add_parser("build")
    b.add_argument("--work", type=pathlib.Path, required=True)
    b.add_argument("--medicines", type=pathlib.Path, default=DEFAULT_MEDICINES)
    b.add_argument("--copy", type=pathlib.Path, default=ot_copy.DEFAULT_FILE)
    b.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.command == "download":
        download(args.work, args.release)
    else:
        build(args.medicines, args.copy, args.work, args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
