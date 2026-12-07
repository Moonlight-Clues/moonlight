"""Ticket ZEN1. The Zenodo archive "Moonlight pages as data, built on Open Targets 26.12" (26.12 only).

Run from a checkout of main after the Dockerfile's data steps (trials_fetch, ot_fetch, build_pages,
build_medicines, build_proteins), so moonlight/ holds the pinned trials.sqlite and moonlight_ot.sqlite
(each checked against its pin's sha256 here) and the three built page files.

    python scripts/build_zenodo_export.py --out /workspace/zen1/release

Writes one folder, outside the repo's tracked files:
    diseases.jsonl.gz    one JSON object per listed disease page, as the page shows it
    medicines.jsonl.gz   one per listed medicine page
    proteins.jsonl.gz    one per listed protein page
    trials.jsonl.gz      one per study in the pinned trials file (run date 2026-12-07), readable JSON
    corrections.json, confirmed.json, trials_hidden.json   hand lists without note or evidence_file
    corrections_page.json  the rows of the public Corrections page, as shown
    release.json         build basis: main commit, release, pins, counts
README.md, LICENSE and zenodo_metadata.json are written by hand next to these (they carry the literal
placeholder <SCRIPT_COMMIT> until this script is committed); MANIFEST.sha256 is
written last (--manifest-only) over every file in the folder.

Never in the archive: label text, TTD links, AlphaFold files (ids and links only), brand_names.json,
medicine_words.json, batch-run output, the preview address, keys, agent ids. No network is used:
fetch's door to live Open Targets is closed (build_pages.start_app), as in the page build.
"""

import argparse
import gzip
import hashlib
import importlib.util
import json
import os
import pathlib
import sqlite3
import subprocess
import sys
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

# The live site's switches for the pages, so a row is drawn as the live page draws it.
for name in ("MEDICINE_PAGES_ENABLED", "PROTEIN_PAGES_ENABLED", "DATA_JSON_ENABLED", "GUIDE_PAGE_ENABLED",
             "ONE_SEARCH_ENABLED", "STRUCTURED_DATA_ENABLED"):
    os.environ[name] = "1"
os.environ["MOONLIGHT_FIRESTORE_CACHE"] = "0"
os.environ.setdefault("MOONLIGHT_CACHE_DIR", "/tmp/zen1-cache")

RELEASE = "26.12"
TITLE = "Moonlight pages as data, built on Open Targets 26.12"
LICENCE = "Compilation: CC BY-SA 3.0; each source's data stays under its own terms. Moonlight's code: MIT."
TRIALS_RUN_DATE = "2026-12-07"
TTD_HOSTS = ("idrblab.",)
ALPHAFOLD_ENTRY = "https://alphafold.ebi.ac.uk/entry/{}"
DROP_HAND_FIELDS = ("note", "evidence_file")


def _load_build_pages():
    spec = importlib.util.spec_from_file_location("build_pages", ROOT / "scripts" / "build_pages.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def check_pins() -> dict:
    out = {}
    for pin_name, file_name in (("ot_pin.json", "moonlight_ot.sqlite"), ("trials_pin.json", "trials.sqlite")):
        pin = json.loads((ROOT / "moonlight" / pin_name).read_text())
        got = sha256(ROOT / "moonlight" / file_name)
        if got != pin["sha256"]:
            raise SystemExit(f"{file_name}: sha256 {got} is not the pin's {pin['sha256']}")
        out[file_name] = {k: pin[k] for k in ("sha256", "bytes", "release", "run_date") if k in pin}
    if json.loads((ROOT / "moonlight" / "ot_pin.json").read_text()).get("release") != RELEASE:
        raise SystemExit(f"ot_pin.json is not release {RELEASE}")
    if json.loads((ROOT / "moonlight" / "trials_pin.json").read_text()).get("run_date") != TRIALS_RUN_DATE:
        raise SystemExit(f"trials_pin.json is not run {TRIALS_RUN_DATE}")
    return out


class TTD:
    """Takes every TTD link out: a string holding one becomes None in a dict and is dropped from a
    list. Counts what it took, by key path."""

    def __init__(self):
        self.removed = {}

    @staticmethod
    def hit(value) -> bool:
        return isinstance(value, str) and any(h in value for h in TTD_HOSTS)

    def _count(self, path):
        self.removed[path] = self.removed.get(path, 0) + 1

    def clean(self, value, path=""):
        if isinstance(value, dict):
            out = {}
            for k, v in value.items():
                if self.hit(v):
                    self._count(path + "." + k)
                    out[k] = None
                else:
                    out[k] = self.clean(v, path + "." + k)
            return out
        if isinstance(value, list):
            kept = []
            for v in value:
                if self.hit(v):
                    self._count(path + "[]")
                else:
                    kept.append(self.clean(v, path + "[]"))
            return kept
        return value


def every_row(answer: dict, research_line: str) -> dict:
    """data_json.shaped with detail=full and no row cut (an HTTP answer holds at most 200 rows a tab;
    the archive holds them all), without the token count that describes one HTTP answer."""
    out = {k: v for k, v in answer.items() if k not in ("tokens", "token_method")}
    tabs = answer.get("tabs")
    if tabs is None:
        return out
    shaped = {}
    for name, tab in tabs.items():
        if tab is None:
            shaped[name] = None
            continue
        one = {"rows_total": len(tab["rows"]), "rows": tab["rows"], "page": tab["page"]}
        if "ending" in tab:
            one["ending"] = tab["ending"]
        shaped[name] = one
    out["tabs"] = shaped
    clue = shaped.get("new_clues")
    if clue and clue["rows"]:
        out["research"] = research_line
    return out


class GzLines:
    def __init__(self, path: pathlib.Path):
        self._raw = open(path, "wb")
        self._gz = gzip.GzipFile(filename="", mode="wb", fileobj=self._raw, compresslevel=9, mtime=0)
        self.n = 0

    def write(self, obj: dict) -> None:
        self._gz.write((json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8"))
        self.n += 1

    def close(self) -> None:
        self._gz.close()
        self._raw.close()


def write_json(path: pathlib.Path, obj) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _slugs(file_name: str, sql: str, args=()) -> list:
    return [r[0] for r in sqlite3.connect(f"file:{ROOT}/moonlight/{file_name}?mode=ro", uri=True).execute(sql, args)]


def diseases(out, api, data_json, disease_page, ot_copy, ttd) -> int:
    pages = api._pages
    links = api._medicines.links() if api._medicines is not None else None
    lines = GzLines(out / "diseases.jsonl.gz")
    for slug in _slugs("pages.sqlite", "select slug from page where level = ? order by slug", (disease_page.LISTED,)):
        row = pages.by_slug(slug)
        clues = api.clues(row["id"]) if ot_copy.holds(row["id"]) else None  # the page's /api/clues, offline
        answer = data_json.disease_answer(row, clues, links, pages.record.get("copy_built", ""))
        lines.write(ttd.clean(every_row(answer, data_json.RESEARCH_LINE), "disease"))
    lines.close()
    return lines.n


def _withdrawal_links(row: dict) -> list:
    seen = []
    for d in row["extra"].get("withdrawn_details") or []:
        for s in d.get("sources") or []:
            if s not in seen:
                seen.append(s)
    w = row.get("withdrawal") or {}
    if isinstance(w, str):
        w = json.loads(w or "{}")
    for part in ("by_hand", "discontinued"):
        for e in w.get(part) or []:
            link = e.get("source") if isinstance(e, dict) else None
            if link and link not in seen:
                seen.append(link)
    return seen


def medicines(out, api, data_json, medicine_page, ttd) -> int:
    meds = api._medicines
    lines = GzLines(out / "medicines.jsonl.gz")
    for slug in _slugs("medicines.sqlite", "select slug from medicine where page != '' order by slug"):
        row = meds.by_slug(slug)
        if row is None or not medicine_page.is_listed(row):
            continue
        answer = every_row(data_json.medicine_answer(row, meds.record), data_json.RESEARCH_LINE)
        # A boxed warning and a withdrawal go in as a flag and a link only (MAIN 9), never words.
        boxed = row["extra"].get("boxed_warning_source")
        answer["boxed_warning"] = {"flag": bool(boxed), "link": boxed or None}
        has_withdrawal = answer.get("withdrawal") is not None
        answer["withdrawal"] = {"flag": has_withdrawal, "links": _withdrawal_links(row) if has_withdrawal else []}
        lines.write(ttd.clean(answer, "medicine"))
    lines.close()
    return lines.n


def proteins(out, api, data_json, protein_page, ttd) -> int:
    prots = api._proteins
    lines = GzLines(out / "proteins.jsonl.gz")
    for slug in _slugs("proteins.sqlite", "select slug from protein where slug is not null and slug != '' order by slug"):
        row = prots.by_slug(slug)
        if row is None or not protein_page.is_listed(row):
            continue
        answer = every_row(data_json.protein_answer(row, prots.record, api._protein_medicines, api._pages, prots, True),
                           data_json.RESEARCH_LINE)
        uid = answer.get("uniprot_id")
        answer["alphafold_entry"] = ALPHAFOLD_ENTRY.format(uid) if uid else None  # a link, never the file
        lines.write(ttd.clean(answer, "protein"))
    lines.close()
    return lines.n


def trials(out, ttd) -> dict:
    db = sqlite3.connect(f"file:{ROOT}/moonlight/trials.sqlite?mode=ro", uri=True)
    run_date, release, api_version, data_ts, countries_read = db.execute(
        "select run_date, ot_release, ctgov_api_version, ctgov_data_timestamp, countries_read_date from meta").fetchone()
    zdict = db.execute("select zdict from meta").fetchone()[0]
    if run_date != TRIALS_RUN_DATE or release != RELEASE:
        raise SystemExit(f"trials.sqlite is run {run_date} / release {release}")
    linked = {}
    for disease_id, nct_id in db.execute("select disease_id, nct_id from study_diseases order by nct_id, disease_id"):
        linked.setdefault(nct_id, []).append(disease_id)
    lines = GzLines(out / "trials.jsonl.gz")
    recruiting = 0
    for nct_id, start, blob, countries in db.execute("select nct_id, start_date, study, countries from studies order by nct_id"):
        d = zlib.decompressobj(zdict=zdict)
        p = json.loads(d.decompress(blob) + d.flush()).get("protocolSection", {})
        st = p.get("statusModule", {})
        ai = p.get("armsInterventionsModule", {})
        status = st.get("overallStatus")
        recruiting += status == "RECRUITING"
        lines.write(ttd.clean({
            "nct_id": nct_id,
            "run_date": run_date,
            "title": p.get("identificationModule", {}).get("briefTitle"),
            "status": status,
            "phases": p.get("designModule", {}).get("phases") or [],
            "study_type": p.get("designModule", {}).get("studyType"),
            "start_date": start,
            "completion_date": (st.get("completionDateStruct") or {}).get("date"),
            "countries": json.loads(countries) if countries else [],
            "arm_groups": [{"label": g.get("label"), "type": g.get("type")} for g in ai.get("armGroups", [])],
            "interventions": [{"name": i.get("name"), "arm_group_labels": i.get("armGroupLabels") or []}
                              for i in ai.get("interventions", [])],
            "disease_ids": linked.get(nct_id, []),
            "url": f"https://clinicaltrials.gov/study/{nct_id}",
        }, "trial"))
    lines.close()
    return {"studies": lines.n, "recruiting": recruiting, "run_date": run_date, "ctgov_api_version": api_version,
            "ctgov_data_timestamp": data_ts, "countries_read_date": countries_read}


def hand_lists(out, corrections_page) -> dict:
    counts = {}
    for name in ("corrections", "confirmed"):
        held = json.loads((ROOT / "moonlight" / f"{name}.json").read_text(encoding="utf-8"))
        kept = [{k: v for k, v in e.items() if k not in DROP_HAND_FIELDS} for e in held]
        write_json(out / f"{name}.json", kept)
        counts[name] = len(kept)
    hidden = json.loads((ROOT / "moonlight" / "trials_hidden.json").read_text(encoding="utf-8"))
    # Only the pair a page hides. The file's "source" field names the internal runs that found it.
    kept = [{"disease_id": e["disease_id"], "nct_id": e["nct_id"]} for e in hidden]
    write_json(out / "trials_hidden.json", kept)
    counts["trials_hidden"] = len(kept)
    rows = [{"correction_id": r.correction_id, "report": r.report, "date": r.date, "disease": r.disease,
             "medicine": r.medicine, "card": list(r.lines), "source": r.source} for r in corrections_page.rows()]
    write_json(out / "corrections_page.json", rows)
    counts["corrections_page"] = len(rows)
    return counts


def manifest(out: pathlib.Path) -> str:
    names = sorted(p.name for p in out.iterdir() if p.is_file() and p.name != "MANIFEST.sha256")
    (out / "MANIFEST.sha256").write_text("".join(f"{sha256(out / n)}  {n}\n" for n in names))
    return sha256(out / "MANIFEST.sha256")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--manifest-only", action="store_true")
    args = ap.parse_args(argv)
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if args.manifest_only:
        print("MANIFEST.sha256", manifest(out))
        return 0
    pins = check_pins()
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    build_pages = _load_build_pages()
    build_pages.start_app(ROOT / "moonlight" / "moonlight_ot.sqlite")
    from moonlight import api, corrections_page, data_json, disease_page, medicine_page, ot_copy, protein_page, version
    if ot_copy.release() != RELEASE:
        raise SystemExit(f"copy release {ot_copy.release()}")
    ttd = TTD()
    counts = {"diseases_listed": diseases(out, api, data_json, disease_page, ot_copy, ttd)}
    counts["medicines_listed"] = medicines(out, api, data_json, medicine_page, ttd)
    counts["proteins_listed"] = proteins(out, api, data_json, protein_page, ttd)
    tr = trials(out, ttd)
    counts.update(hand_lists(out, corrections_page))
    record = {
        "title": TITLE,
        "moonlight_commit": commit,
        "code": "https://github.com/Moonlight-Clues/moonlight/tree/" + commit,
        "open_targets_release": RELEASE,
        "build_fingerprint": version.FINGERPRINT,
        "inputs": pins,
        "built_files_sha256": {n: sha256(ROOT / "moonlight" / n) for n in ("pages.sqlite", "medicines.sqlite", "proteins.sqlite")},
        "pages_record": {k: api._pages.record.get(k) for k in ("release", "copy_built", "pages_built")},
        "trials": tr,
        "counts": counts,
        "ttd_links_removed": dict(sorted(ttd.removed.items())),
        "licence": LICENCE,
    }
    build_pages.stop_app()
    write_json(out / "release.json", record)
    print(json.dumps({"counts": counts, "trials": tr, "ttd_removed": sum(ttd.removed.values())}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
