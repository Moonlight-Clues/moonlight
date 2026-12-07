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
    release.json         build basis: pages_commit, script_commit, release, pins, counts
README.md, LICENSE and zenodo_metadata.json are written in the same run.
A build leaves script_commit and the code link as <SCRIPT_COMMIT>.
MANIFEST.sha256 is written last, over every file in the folder.
A list of quoted text fragments (the link before the fragment was removed) is written beside the
folder, not inside it.
After MAIN merges this pull request, check out that merge commit on main and run
--refresh-commit. That writes the merge commit into script_commit and the code link,
then rewrites README, LICENSE, zenodo_metadata.json and the manifest.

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
import re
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
ARCHIVE_LINE = ("This archive is what the listed pages show, less the rows and links listed under "
                "What is left out.")
LICENCE = ("Moonlight's compilation and the parts drawn from ChEMBL are released under CC BY-SA 3.0. "
           "Material from each other source stays under that source's own terms, listed below.")
NO_ENDORSEMENT = "No source has reviewed or endorsed Moonlight."
SAFETY = ("For learning and research exploration, not medical advice. Never start, "
          "stop or change any medicine without a doctor.")
RESEARCH_ONLY = "Research exploration only."
RELATED_DOI = "10.5281/zenodo.24549100"
TRIALS_RUN_DATE = "2026-12-07"
# A build leaves this in script_commit and the code link.
# --refresh-commit, run on the merge commit on main, replaces it with that commit.
SCRIPT_COMMIT_PENDING = "<SCRIPT_COMMIT>"
ALPHAFOLD_ENTRY = "https://alphafold.ebi.ac.uk/entry/{}"
DROP_HAND_FIELDS = ("note", "evidence_file")
# Hosts stripped like TTD. The readable names go in the archive; these spellings do not,
# because the scan test rejects the hosts themselves.
LINK_KINDS = (
    ("ttd", ("idrblab.",)),
    ("atc_ddd", ("atcddd.fhi.no", "atc_ddd_index", "whocc.no/atc_ddd")),
    ("usan", ("searchusan.ama-assn.org", "ama-assn.org/finder/usan")),
)
FRAGMENT = re.compile(r"#:~:text=|%23:~:text=|%23%3[Aa]~%3[Aa]text%3[Dd]|:~:text=", re.I)
# HPO 2026-09-01 is the input named for the 26.12 run (Open Targets issue
# opentargets/issues#4648, table "Input updates since do/platform-2610-2").
# croissant.json for 26.12 and moonlight_ot.sqlite's meta table do not store that date.
# The 26.12 release notes say "HPO (September 2026)".
HPO_ACK = (
    "This dataset uses the Human Phenotype Ontology (2026-09-01). "
    "Find out more at https://hpo.jax.org."
)
HPO_CITE = "Cite Gargano et al., Nucleic Acids Res 2024, doi:10.1093/nar/gkad1005."
HPO_TERMS = (
    "HPO ids and names are included under the HPO Consortium's own terms "
    "(https://hpo.jax.org/license) and are not covered by the CC BY-SA 3.0 licence."
)
DISPLAY_NAMES = "Display names start with a capital letter and are otherwise unchanged."
# MONDO 2026-10-06, EFO 3.95.0 and Uberon 2026-10-01 are the inputs named for the
# 26.12 run (Open Targets issue opentargets/issues#4648, "Input updates").
SOURCE_LINES = (
    "Open Targets: CC0 1.0.",
    "EFO 3.95.0: Apache 2.0.",
    "MONDO Disease Ontology (2026-10-06): CC BY 4.0.",
    "Ensembl gene ids: CC BY 4.0.",
    "HGNC symbols and names: CC0.",
    HPO_ACK,
    HPO_CITE,
    HPO_TERMS,
    "Orphanet: an online rare disease and orphan drug data base. (c) INSERM 1999. "
    "http://www.orpha.net. Accessed through Open Targets 26.12. CC BY 4.0.",
    "Gene Ontology (GO): CC BY 4.0.",
    "Mammalian Phenotype (MP): CC BY 4.0.",
    "NCI Thesaurus (NCIT): CC BY 4.0.",
    "Uberon (2026-10-01): CC BY 3.0.",
    "OBA (Ontology of Biological Attributes): CC0 1.0.",
    "GSSO (Gender, Sex, and Sexual Orientation ontology): Apache 2.0.",
    "OBI (Ontology for Biomedical Investigations): CC BY 4.0.",
    "OGMS (Ontology for General Medical Science): CC BY 4.0.",
    "PATO (Phenotype And Trait Ontology): CC BY 3.0.",
    "UniProt: written by UniProt, read through Open Targets. CC BY 4.0.",
    "ClinicalTrials.gov: ClinicalTrials.gov terms and conditions "
    "(https://clinicaltrials.gov/about-site/terms-conditions).",
    "ChEMBL: CC BY-SA 3.0.",
    "AlphaFold DB: CC BY 4.0. This archive holds entry links, not the model files.",
    "FDA (openFDA): CC0 1.0. FDA labels, read on DailyMed: Source: National Library of Medicine.",
    "EMA: Source: European Medicines Agency.",
    "PMDA: Public Data License 1.0. Source: Pharmaceuticals and Medical Devices Agency (PMDA) website.",
)
LINK_WORDS = (
    ("ttd", "TTD links"),
    ("atc_ddd", "WHO ATC/DDD links"),
    ("usan", "AMA USAN links"),
    ("text_fragment", "Quoted text fragments on label and regulator links"),
)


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


class _Drop:
    """A list item that was a stripped link and must not stay in the list."""


_DROP = _Drop()


def _host_kind(value: str):
    for kind, hosts in LINK_KINDS:
        if any(host in value for host in hosts):
            return kind
    return None


def _fragment_at(value: str):
    found = FRAGMENT.search(value)
    return found.start() if found else None


KIND_ORDER = ("ttd", "atc_ddd", "usan")


class Cleaner:
    """Strips TTD, WHO ATC/DDD and AMA USAN links, and quoted text fragments on any link.

    A (default): a row whose every source link is one of those hosts is left out.
    B: that row stays, with the links removed, and source_link_removed names the kind.
    C: a row whose every source link is a TTD link is left out. A row whose every source
    link is a WHO ATC/DDD link or an AMA USAN link stays, links removed, with the marker.
    A row that also has another source always stays, minus the stripped links.
    """

    def __init__(self, mode: str = "A"):
        self.mode = mode
        self.keep = mode == "B"
        self.links = {"ttd": 0, "atc_ddd": 0, "usan": 0, "text_fragment": 0}
        self.rows_left = {}
        self.rows_disclosed = {}
        self.rows_seen = {}
        self.lost_approved = {}
        self.fragments = []

    def note_tab(self, file_name: str, tab: str) -> None:
        self.rows_left.setdefault(file_name, {}).setdefault(tab, 0)
        self.rows_disclosed.setdefault(file_name, {}).setdefault(tab, 0)
        self.rows_seen.setdefault(file_name, {}).setdefault(tab, 0)

    def _path(self, path: str, key: str) -> str:
        return f"{path}.{key}" if path else key

    def _string(self, value: str, file_name: str, record_id: str, path: str):
        cut = _fragment_at(value)
        if cut is not None:
            self.fragments.append({"file": file_name, "record_id": record_id, "field": path, "url": value})
            self.links["text_fragment"] += 1
            value = value[:cut]
        kind = _host_kind(value)
        if kind:
            self.links[kind] += 1
            return _DROP
        return value

    def clean_value(self, value, file_name: str, record_id: str, path: str = ""):
        if isinstance(value, dict):
            out = {}
            for key, item in value.items():
                cleaned = self.clean_value(item, file_name, record_id, self._path(path, str(key)))
                out[key] = None if cleaned is _DROP else cleaned
            return out
        if isinstance(value, list):
            kept = []
            for item in value:
                cleaned = self.clean_value(item, file_name, record_id, path + "[]")
                if cleaned is _DROP:
                    continue
                kept.append(cleaned)
            return kept
        if isinstance(value, str):
            return self._string(value, file_name, record_id, path or "value")
        return value

    def clean_link(self, value, file_name: str, record_id: str, path: str):
        """One link: None when the whole link is a stripped host, else the link with any fragment gone."""
        if not isinstance(value, str) or not value:
            return None
        cleaned = self._string(value, file_name, record_id, path)
        return None if cleaned is _DROP else cleaned

    def _link_kinds(self, row: dict):
        """The drop-host kinds on a row whose every source link is one of those hosts.

        None when the row has no source link, or when a source link is not one of those hosts.
        """
        sources = row.get("sources")
        if not isinstance(sources, list) or not sources:
            return None
        strings = []
        others = False
        for item in sources:
            if isinstance(item, str) and item.strip():
                strings.append(item)
            elif item not in (None, ""):
                others = True
        if not strings or others:
            return None
        kinds = []
        for item in strings:
            kind = _host_kind(item)
            if not kind:
                return None
            if kind not in kinds:
                kinds.append(kind)
        return [kind for kind in KIND_ORDER if kind in kinds]

    def _drops(self, kinds) -> bool:
        if kinds is None:
            return False
        if self.mode == "B":
            return False
        if self.mode == "C":
            return kinds == ["ttd"]
        return True

    def take_row(self, row: dict, file_name: str, tab: str, record_id: str):
        self.note_tab(file_name, tab)
        self.rows_seen[file_name][tab] += 1
        kinds = self._link_kinds(row)
        if self._drops(kinds):
            self.clean_value(row, file_name, record_id, f"tabs.{tab}.rows")
            self.rows_left[file_name][tab] += 1
            if tab == "approved":
                self.lost_approved.setdefault(file_name, set()).add(record_id)
            return None
        cleaned = self.clean_value(row, file_name, record_id, f"tabs.{tab}.rows")
        if kinds is not None and isinstance(cleaned, dict):
            self.rows_disclosed[file_name][tab] += 1
            cleaned["source_link_removed"] = kinds[0] if len(kinds) == 1 else ",".join(kinds)
        return cleaned


def shape_archive(answer: dict, research_line: str, cleaner: Cleaner, file_name: str, record_id: str) -> dict:
    """data_json.shaped with detail=full and no row cut, then the left-out rules.

    An HTTP answer holds at most 200 rows a tab. The archive holds every row that stays,
    and rows_left_out says how many were removed from this object.
    """
    out = {k: v for k, v in answer.items() if k not in ("tokens", "token_method", "tabs")}
    tabs = answer.get("tabs")
    if tabs is None:
        out = cleaner.clean_value(out, file_name, record_id)
        out["rows_left_out"] = 0
        return out
    shaped = {}
    left = 0
    for name, tab in tabs.items():
        if tab is None:
            shaped[name] = None
            continue
        cleaner.note_tab(file_name, name)
        kept = []
        for row in tab.get("rows") or []:
            taken = cleaner.take_row(row, file_name, name, record_id)
            if taken is None:
                left += 1
            else:
                kept.append(taken)
        one = {"rows_total": len(kept), "rows": kept, "page": tab["page"]}
        if "ending" in tab:
            one["ending"] = cleaner.clean_value(tab["ending"], file_name, record_id, f"tabs.{name}.ending")
        shaped[name] = one
    out = cleaner.clean_value(out, file_name, record_id)
    out["tabs"] = shaped
    clue = shaped.get("new_clues")
    if clue and clue["rows"]:
        out["research"] = research_line
    out["rows_left_out"] = left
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


def diseases(out, api, data_json, disease_page, ot_copy, cleaner) -> int:
    pages = api._pages
    links = api._medicines.links() if api._medicines is not None else None
    lines = GzLines(out / "diseases.jsonl.gz")
    for slug in _slugs("pages.sqlite", "select slug from page where level = ? order by slug", (disease_page.LISTED,)):
        row = pages.by_slug(slug)
        clues = api.clues(row["id"]) if ot_copy.holds(row["id"]) else None  # the page's /api/clues, offline
        answer = data_json.disease_answer(row, clues, links, pages.record.get("copy_built", ""))
        lines.write(shape_archive(answer, data_json.RESEARCH_LINE, cleaner, "diseases.jsonl.gz", row["id"]))
    lines.close()
    return lines.n


def _withdrawal_dict(row: dict) -> dict:
    found = row.get("withdrawal") or {}
    if isinstance(found, str):
        found = json.loads(found or "{}")
    return found if isinstance(found, dict) else {}


def _withdrawal_links(row: dict) -> list:
    """Links from the database withdrawal and from the by_hand and discontinued lists.

    The old branch read those two lists and then threw the links away unless the header
    line was already set. A hand-list withdrawal shows on the page as a card line, so its
    source belongs on the flag with that line.
    """
    seen = []
    for detail in row["extra"].get("withdrawn_details") or []:
        for source in detail.get("sources") or []:
            if isinstance(source, str) and source and source not in seen:
                seen.append(source)
    for part in ("by_hand", "discontinued"):
        for entry in _withdrawal_dict(row).get(part) or []:
            link = entry.get("source") if isinstance(entry, dict) else None
            if isinstance(link, str) and link and link not in seen:
                seen.append(link)
    return seen


def _page_shows_withdrawal(row: dict, answer: dict) -> bool:
    """The medicine page draws a withdrawal line in two places: the header when the database
    records a withdrawal, and a card line (data-slot withdrawal-note) when the card carries one.
    A by_hand or discontinued entry is that card line's source. discontinued.json is empty today;
    the branch stays so a later entry is not dropped again.
    """
    if answer.get("withdrawal"):
        return True
    if row.get("page") == "short":
        return True
    for entries in (row.get("diseases") or {}).values():
        if not isinstance(entries, list):
            continue
        for entry in entries:
            card = entry.get("card") if isinstance(entry, dict) else None
            if isinstance(card, dict) and card.get("withdrawal_note"):
                return True
    hand = _withdrawal_dict(row)
    return bool(hand.get("by_hand") or hand.get("discontinued"))


def medicines(out, api, data_json, medicine_page, cleaner) -> int:
    meds = api._medicines
    lines = GzLines(out / "medicines.jsonl.gz")
    for slug in _slugs("medicines.sqlite", "select slug from medicine where page != '' order by slug"):
        row = meds.by_slug(slug)
        if row is None or not medicine_page.is_listed(row):
            continue
        answer = data_json.medicine_answer(row, meds.record)
        shows = _page_shows_withdrawal(row, answer)
        answer = shape_archive(answer, data_json.RESEARCH_LINE, cleaner, "medicines.jsonl.gz", row["id"])
        # A boxed warning and a withdrawal go in as a flag and a link, never the words (MAIN 9).
        boxed = row["extra"].get("boxed_warning_source")
        answer["boxed_warning"] = {
            "flag": bool(boxed),
            "link": cleaner.clean_link(boxed, "medicines.jsonl.gz", row["id"], "boxed_warning.link") if boxed else None,
        }
        links = []
        if shows:
            for link in _withdrawal_links(row):
                kept = cleaner.clean_link(link, "medicines.jsonl.gz", row["id"], "withdrawal.links")
                if kept and kept not in links:
                    links.append(kept)
        answer["withdrawal"] = {"flag": shows, "links": links}
        lines.write(answer)
    lines.close()
    return lines.n


def proteins(out, api, data_json, protein_page, cleaner) -> dict:
    prots = api._proteins
    lines = GzLines(out / "proteins.jsonl.gz")
    missing = []
    with_entry = 0
    for slug in _slugs("proteins.sqlite", "select slug from protein where slug is not null and slug != '' order by slug"):
        row = prots.by_slug(slug)
        if row is None or not protein_page.is_listed(row):
            continue
        answer = data_json.protein_answer(row, prots.record, api._protein_medicines, api._pages, prots, True)
        uid = answer.get("uniprot_id")
        # protein_answer reads protein_shape_ids.json. A listed protein that is not in that
        # pinned list has no AlphaFold file, so both fields stay null. That is the page's own rule.
        answer["alphafold_entry"] = ALPHAFOLD_ENTRY.format(uid) if uid else None
        if uid:
            with_entry += 1
        else:
            missing.append({"id": row["id"], "symbol": row.get("symbol"), "name": row.get("name")})
        lines.write(shape_archive(answer, data_json.RESEARCH_LINE, cleaner, "proteins.jsonl.gz", row["id"]))
    lines.close()
    return {"listed": lines.n, "with_entry": with_entry, "without_entry": len(missing), "without": missing}


def trials(out, cleaner) -> dict:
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
        study = cleaner.clean_value({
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
        }, "trials.jsonl.gz", nct_id)
        lines.write(study)
    lines.close()
    return {"studies": lines.n, "recruiting": recruiting, "run_date": run_date, "ctgov_api_version": api_version,
            "ctgov_data_timestamp": data_ts, "countries_read_date": countries_read}


def hand_lists(out, corrections_page, cleaner) -> dict:
    counts = {}
    for name in ("corrections", "confirmed"):
        held = json.loads((ROOT / "moonlight" / f"{name}.json").read_text(encoding="utf-8"))
        kept = []
        for entry in held:
            item = {k: v for k, v in entry.items() if k not in DROP_HAND_FIELDS}
            kept.append(cleaner.clean_value(item, f"{name}.json", str(entry.get("id") or "")))
        write_json(out / f"{name}.json", kept)
        counts[name] = len(kept)
    hidden = json.loads((ROOT / "moonlight" / "trials_hidden.json").read_text(encoding="utf-8"))
    # The pair a page hides. The file's "source" field names the internal runs that found it.
    kept = [cleaner.clean_value({"disease_id": e["disease_id"], "nct_id": e["nct_id"]},
                                "trials_hidden.json", e["nct_id"]) for e in hidden]
    write_json(out / "trials_hidden.json", kept)
    counts["trials_hidden"] = len(kept)
    rows = []
    for one in corrections_page.rows():
        item = {"correction_id": one.correction_id, "report": one.report, "date": one.date,
                "disease": one.disease, "medicine": one.medicine, "card": list(one.lines), "source": one.source}
        rows.append(cleaner.clean_value(item, "corrections_page.json", one.correction_id))
    write_json(out / "corrections_page.json", rows)
    counts["corrections_page"] = len(rows)
    return counts


def manifest(out: pathlib.Path) -> str:
    names = sorted(p.name for p in out.iterdir() if p.is_file() and p.name != "MANIFEST.sha256")
    (out / "MANIFEST.sha256").write_text("".join(f"{sha256(out / n)}  {n}\n" for n in names))
    return sha256(out / "MANIFEST.sha256")


def commit_of() -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()


def _sentences(text: str):
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+|\|", text) if part.strip()]


def _check_prose(name: str, text: str, cap: bool) -> None:
    """The scan test's banned-word rules, so a bad sentence fails here before the archive is packed."""
    stripped = text
    for phrase in (RESEARCH_ONLY, "has reviewed or endorsed Moonlight"):
        stripped = stripped.replace(phrase, " ")
    banned = {
        "banned word": re.compile(r"\b(free|only|broadest)\b", re.I),
        "endorsement wording or logo": re.compile(
            r"endors|\blogos?\b|\bofficial(ly)? (partner|supporter)|\bpartnered?\b", re.I),
        "a doctor's name": re.compile(r"\bDr\.?\s+[A-Z]|\bdoctor\s+[A-Z][a-z]"),
        "an age": re.compile(r"\b(aged?|years? old|year-old|\d+-year-old|homeschool\w*|daughter|child(ren)?)\b", re.I),
        "stripped host": re.compile(r"idrblab|atcddd\.fhi\.no|atc_ddd_index|searchusan|ama-assn|#:~:text=", re.I),
    }
    hits = []
    for what, rx in banned.items():
        found = rx.search(stripped)
        if found:
            hits.append(f"{name}: {what} {found.group(0)!r}")
    if cap:
        for sentence in _sentences(text):
            if len(sentence) > 300:
                hits.append(f"{name}: sentence of {len(sentence)} characters")
    if hits:
        raise SystemExit("prose check failed:\n" + "\n".join(hits))


def _left_lines(record: dict) -> list:
    mode = record["left_out"].get("mode", "A")
    if mode == "C":
        lines = [
            "A row is left out when every source link on it is a TTD link and no further source link remains.",
            "A row whose source links are all WHO ATC/DDD links, or all AMA USAN links, stays.",
            "Those links are removed, and the row carries source_link_removed.",
            "A row that has a further source link stays, and the links in the list below are removed from it.",
        ]
    elif mode == "B":
        lines = [
            "Every row stays. A TTD link, a WHO ATC/DDD link or an AMA USAN link is removed.",
            "A row whose source links were all of those kinds carries source_link_removed.",
        ]
    else:
        lines = [
            "A row is left out when every source link on it is in the list below and no further source link remains.",
            "A row that has a further source link stays, and the links in the list below are removed from it.",
        ]
    links = record["left_out"]["links"]
    for key, words in LINK_WORDS:
        lines.append(f"{words}: {links.get(key, 0)} removed.")
    lines.append("The fragment is removed from the link. The address before the fragment stays, "
                 "unless the whole link is one of the kinds above.")
    lines.append("Rows left out, by file and tab:")
    for file_name, tabs in record["left_out"]["rows_removed"].items():
        lines.append(file_name)
        for tab, count in tabs.items():
            lines.append(f"  {tab}: {count}")
    if mode == "B":
        lines.append("This build kept those rows. The link counts above are the links removed, and the rows stay.")
        lines.append("The marker value is ttd, atc_ddd or usan.")
    elif mode == "C":
        lines.append("The marker value is atc_ddd or usan.")
    if mode in ("B", "C"):
        lines.append("Rows kept with source_link_removed, by file and tab:")
        for file_name, tabs in record["left_out"]["rows_disclosed"].items():
            lines.append(file_name)
            for tab, count in tabs.items():
                lines.append(f"  {tab}: {count}")
    return lines


def readme_text(record: dict) -> str:
    alpha = record["alphafold"]
    trials = record["trials"]
    parts = [
        f"# {TITLE}",
        "",
        "Kashish Dugar, The SMAKS Project, Kochi, India",
        "Shreshth Dugar, The SMAKS Project, Kochi, India",
        "",
        ARCHIVE_LINE,
        "",
        f"Built from commit {record['pages_commit']}. The fingerprint of that commit is {record['fingerprint']}.",
        (f"script_commit and the code link are {record['script_commit']}, "
         "filled by --refresh-commit on the merge commit on main."),
        f"Open Targets release {RELEASE}. The trials file run date is {TRIALS_RUN_DATE}.",
        "",
        "## Files",
        "",
        "diseases.jsonl.gz holds one JSON object per listed disease page.",
        "medicines.jsonl.gz holds one per listed medicine page.",
        "proteins.jsonl.gz holds one per listed protein page.",
        "trials.jsonl.gz holds one study per row of the pinned trials file.",
        "corrections.json, confirmed.json and trials_hidden.json are the hand lists, with note and evidence_file left out.",
        "corrections_page.json holds the rows of the public Corrections page, as shown.",
        "release.json holds the build basis: pages_commit, script_commit, release, pins and counts.",
        "MANIFEST.sha256 names the sha256 of every other file in this folder.",
        "",
        "Each row links where the database gives one.",
        DISPLAY_NAMES,
        "An approval year is not added as its own field. A year stays in a row when the page record already holds that year.",
        "",
        (f"For {alpha['with_entry']} of {alpha['listed']} proteins the archive gives a UniProt id and an AlphaFold entry link."),
        ("The others are absent from protein_shape_ids.json, the pinned list of AlphaFold files the page can draw. "
         "Those proteins have null uniprot_id and null alphafold_entry. No AlphaFold file is in this archive."),
        "",
        "Trial disease_ids are Open Targets disease ids. Moonlight links those same ids on its pages.",
        "trials_hidden.json notes the disease and study pairs a page hides.",
        (f"The study count is {trials['studies']}, the count in the trials file the site served. "
         "It is not a total counted from the site."),
        "",
        "Each page object carries rows_left_out, the number of rows removed from that page.",
        ("An object's counts are the page's counts; where rows are left out, a tab's rows_total "
         "is smaller, and rows_left_out gives the difference."),
        "",
        "## What is left out",
        "",
        *_left_lines(record),
        "",
        "## Licence",
        "",
        LICENCE,
        "",
        *SOURCE_LINES,
        "",
        "## Safety",
        "",
        SAFETY,
        "",
        RESEARCH_ONLY,
        "",
        NO_ENDORSEMENT,
        "",
    ]
    return "\n".join(parts)


def license_text() -> str:
    parts = [
        TITLE,
        "",
        "Kashish Dugar, The SMAKS Project, Kochi, India",
        "Shreshth Dugar, The SMAKS Project, Kochi, India",
        "",
        LICENCE,
        "",
        *SOURCE_LINES,
        "",
        SAFETY,
        "",
        RESEARCH_ONLY,
        "",
        NO_ENDORSEMENT,
        "",
    ]
    return "\n".join(parts)


def metadata_obj(record: dict) -> dict:
    script_commit = record["script_commit"]
    alpha = record["alphafold"]
    description = "\n".join([
        f"<p>{TITLE}</p>",
        f"<p>{ARCHIVE_LINE}</p>",
        (f"<p>Built from commit {record['pages_commit']}. "
         f"The fingerprint of that commit is {record['fingerprint']}.</p>"),
        (f"<p>script_commit and the code link are {script_commit}, "
         "filled by --refresh-commit on the merge commit on main.</p>"),
        (f"<p>For {alpha['with_entry']} of {alpha['listed']} proteins the archive gives a UniProt id "
         "and an AlphaFold entry link. The others are absent from the pinned AlphaFold list, "
         "so both fields are null. No AlphaFold file is in this archive.</p>"),
        "<p>Each row links where the database gives one. "
        f"{DISPLAY_NAMES} "
        "An approval year is not added as its own field.</p>",
        "<p>Trial disease_ids are Open Targets disease ids. Moonlight links those same ids on its pages. "
        "The hidden disease and study pairs are noted in trials_hidden.json. "
        "The study count is the count in the trials file the site served.</p>",
        f"<p>{LICENCE}</p>",
        "<ul>" + "".join(f"<li>{line}</li>" for line in SOURCE_LINES) + "</ul>",
        f"<p>{SAFETY}</p>",
        f"<p>{RESEARCH_ONLY}</p>",
        f"<p>{NO_ENDORSEMENT}</p>",
    ])
    return {
        "title": TITLE,
        "upload_type": "dataset",
        "description": description,
        "creators": [
            {"name": "Kashish Dugar", "affiliation": "The SMAKS Project, Kochi, India"},
            {"name": "Shreshth Dugar", "affiliation": "The SMAKS Project, Kochi, India"},
        ],
        "license": "cc-by-sa-3.0",
        "related_identifiers": [
            {"identifier": "https://github.com/Moonlight-Clues/moonlight/tree/" + record["pages_commit"],
             "relation": "isDerivedFrom", "scheme": "url", "resource_type": "software"},
            {"identifier": "https://github.com/Moonlight-Clues/moonlight/tree/" + script_commit,
             "relation": "isCompiledBy", "scheme": "url", "resource_type": "software"},
            {"identifier": RELATED_DOI, "relation": "isRelatedTo", "scheme": "doi"},
        ],
    }


def _string_values(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _string_values(item)
    elif isinstance(value, list):
        for item in value:
            yield from _string_values(item)


def write_hand_files(out: pathlib.Path, record: dict) -> None:
    readme = readme_text(record)
    licence = license_text()
    meta = metadata_obj(record)
    _check_prose("README.md", readme, True)
    _check_prose("LICENSE", licence, True)
    # The description is exempt from the 300-character sentence cap. Other metadata
    # strings are checked one by one, the way the scan test checks them.
    plain = re.sub(r"<[^>]+>", " ", meta["description"])
    _check_prose("zenodo_metadata.json description", plain, False)
    rest = {k: v for k, v in meta.items() if k != "description"}
    _check_prose("zenodo_metadata.json", "\n".join(_string_values(rest)), True)
    (out / "README.md").write_text(readme, encoding="utf-8")
    (out / "LICENSE").write_text(licence, encoding="utf-8")
    write_json(out / "zenodo_metadata.json", meta)


def write_fragments(path: pathlib.Path, fragments: list) -> None:
    lines = ["file\trecord_id\tfield\turl"]
    for item in fragments:
        lines.append("\t".join(item[key] for key in ("file", "record_id", "field", "url")))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _shares(seen: dict, left: dict) -> dict:
    out = {}
    for file_name, tabs in seen.items():
        out[file_name] = {}
        for tab, total in tabs.items():
            n = left.get(file_name, {}).get(tab, 0)
            share = (100.0 * n / total) if total else 0.0
            out[file_name][tab] = {"left_out": n, "before": total, "share_pct": round(share, 4)}
    return out


def chosen_mode(variant: str, keep_link_only_rows: bool) -> str:
    """A is the default. --keep-link-only-rows selects B when --variant is still A."""
    return "B" if keep_link_only_rows and variant == "A" else variant


def stamp_script_commit(record: dict, commit: str) -> dict:
    """Write one checkout commit into script_commit and the code link.

    Run this on the merge commit on main, after the pull request is merged.
    pages_commit stays the commit the pages were built from.
    """
    if "pages_commit" not in record and "commit" in record:
        record["pages_commit"] = record.pop("commit")
    else:
        record.pop("commit", None)
    record.pop("moonlight_commit", None)
    left = record.get("left_out")
    if isinstance(left, dict):
        if "rows_removed" not in left and "rows" in left:
            left["rows_removed"] = left.pop("rows")
        else:
            left.pop("rows", None)
    record["script_commit"] = commit
    record["code"] = "https://github.com/Moonlight-Clues/moonlight/tree/" + commit
    return record


def build_record(script_commit: str, pages_commit: str, fingerprint: str, pins: dict, counts: dict,
                 trials_record: dict, cleaner: Cleaner, alphafold: dict, pages_record: dict) -> dict:
    return {
        "title": TITLE,
        "pages_commit": pages_commit,
        "fingerprint": fingerprint,
        "script_commit": script_commit,
        "code": "https://github.com/Moonlight-Clues/moonlight/tree/" + script_commit,
        "open_targets_release": RELEASE,
        "variant": cleaner.mode,
        "inputs": pins,
        "pages_record": pages_record,
        "trials": trials_record,
        "counts": counts,
        "alphafold": alphafold,
        "left_out": {
            "mode": cleaner.mode,
            "rows_removed": cleaner.rows_left,
            "rows_disclosed": cleaner.rows_disclosed,
            "rows_before": cleaner.rows_seen,
            "shares": _shares(cleaner.rows_seen, cleaner.rows_left),
            "approved_pages_with_a_row_left_out": {
                name: len(ids) for name, ids in sorted(cleaner.lost_approved.items())},
            "links": dict(cleaner.links),
        },
        "licence": LICENCE,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--manifest-only", action="store_true")
    ap.add_argument("--refresh-commit", action="store_true",
                    help="On the merge commit on main, after this pull request is merged, "
                         "write that commit into script_commit and the code link, then rewrite "
                         "README, LICENSE, zenodo_metadata.json and the manifest. "
                         "A build leaves both as <SCRIPT_COMMIT>.")
    ap.add_argument("--variant", choices=("A", "B", "C"), default="A",
                    help="A leaves out every drop-host row. B keeps every row. "
                         "C leaves out a TTD row and keeps an ATC/DDD row or a USAN row")
    ap.add_argument("--keep-link-only-rows", action="store_true",
                    help="option B: keep a row whose sources are all stripped hosts, and disclose the count")
    ap.add_argument("--fragments", type=pathlib.Path, default=None,
                    help="where to write the regulator-fragment list (outside the archive folder)")
    args = ap.parse_args(argv)
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if args.manifest_only:
        print("MANIFEST.sha256", manifest(out))
        return 0
    if args.refresh_commit:
        record = json.loads((out / "release.json").read_text(encoding="utf-8"))
        commit = commit_of()
        stamp_script_commit(record, commit)
        write_json(out / "release.json", record)
        write_hand_files(out, record)
        print("MANIFEST.sha256", manifest(out))
        print(commit)
        return 0
    pins = check_pins()
    pages_commit = subprocess.check_output(["git", "rev-parse", "origin/main"], cwd=ROOT, text=True).strip()
    build_pages = _load_build_pages()
    build_pages.start_app(ROOT / "moonlight" / "moonlight_ot.sqlite")
    from moonlight import api, corrections_page, data_json, disease_page, medicine_page, ot_copy, protein_page, version
    if ot_copy.release() != RELEASE:
        raise SystemExit(f"copy release {ot_copy.release()}")
    mode = chosen_mode(args.variant, args.keep_link_only_rows)
    cleaner = Cleaner(mode=mode)
    counts = {"diseases_listed": diseases(out, api, data_json, disease_page, ot_copy, cleaner)}
    counts["medicines_listed"] = medicines(out, api, data_json, medicine_page, cleaner)
    alphafold = proteins(out, api, data_json, protein_page, cleaner)
    counts["proteins_listed"] = alphafold["listed"]
    trials_record = trials(out, cleaner)
    counts.update(hand_lists(out, corrections_page, cleaner))
    # copy_built is the Open Targets copy's own meta date. The page file's clock is not copied.
    pages_record = {
        "release": api._pages.record.get("release"),
        "copy_built": api._pages.record.get("copy_built"),
    }
    record = build_record(SCRIPT_COMMIT_PENDING, pages_commit, version.fingerprint(), pins, counts,
                          trials_record, cleaner, alphafold, pages_record)
    build_pages.stop_app()
    write_json(out / "release.json", record)
    write_hand_files(out, record)
    fragment_path = args.fragments or (out.parent / "fragments.txt")
    write_fragments(fragment_path, cleaner.fragments)
    print("MANIFEST.sha256", manifest(out))
    summary = {"variant": cleaner.mode, "counts": counts,
               "trials": {"studies": trials_record["studies"], "recruiting": trials_record["recruiting"]},
               "links": cleaner.links, "rows_left": cleaner.rows_left,
               "shares": record["left_out"]["shares"],
               "approved_pages_with_a_row_left_out": record["left_out"]["approved_pages_with_a_row_left_out"],
               "alphafold": {
                   "listed": alphafold["listed"], "with_entry": alphafold["with_entry"],
                   "without_entry": alphafold["without_entry"]}}
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
