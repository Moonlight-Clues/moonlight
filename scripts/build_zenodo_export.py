"""Ticket ZEN1, then ZEN2 version 2. The Zenodo archive "Moonlight pages as data, built on Open Targets 26.12".

Run from a checkout of main after the Dockerfile's data steps (trials_fetch, ot_fetch, build_pages,
build_medicines, build_proteins), so moonlight/ holds the pinned trials.sqlite and moonlight_ot.sqlite
(each checked against its pin's sha256 here) and the three built page files.

    python scripts/build_zenodo_export.py --out /workspace/zen1/release

The release is variant B, and B is the default, so that command needs no variant flag.
After this pull request is merged, check out that merge commit on main and run the
same command. pages_commit and script_commit are then that merge commit.

Writes one folder, outside the repo's tracked files. Version 1's files stay:
    diseases.jsonl.gz    one JSON object per listed disease page, as the page shows it
    medicines.jsonl.gz   one per listed medicine page
    proteins.jsonl.gz    one per listed protein page
    trials.jsonl.gz      one per study in the pinned trials file (run date from trials_pin.json)
    corrections.json, confirmed.json, trials_hidden.json   hand lists without note or evidence_file
    corrections_page.json  the rows of the public Corrections page, as shown
    release.json         build basis: pages_commit, script_commit, release, pins, counts, switches
Version 2 adds:
    expanded_access.jsonl.gz   one object per shown expanded access record, with Pages to show ids
    departments.json           the 16 departments and their listed disease ids
    protein_science.jsonl.gz   one object per listed protein with a For scientists row
    symptom_terms_keep.json    the kept ids and reasons
README.md, LICENSE and zenodo_metadata.json are written in the same run.
pages_commit and script_commit are both HEAD of a clean checkout. A checkout with
uncommitted tracked changes is refused. Untracked files are not part of that check.
MANIFEST.sha256 is written last, over every file in the folder.
A list of quoted text fragments (the link before the fragment was removed) is written beside the
folder, not inside it.

Rules such as PF3 come through the pages' own answers. This script does not copy them.
Never in the archive: label text, TTD links, AlphaFold files (ids and links only), brand_names.json,
medicine_words.json, batch-run output, the preview address, keys, agent ids, signer names,
a waiting or rejected expanded access record, a sponsor, contact, person or location name,
medicines that are not approved. No network is used:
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
# ZEN2 adds the three switches the build has on today. PF3 has no switch: the pages apply it.
SWITCHES = (
    "MEDICINE_PAGES_ENABLED", "PROTEIN_PAGES_ENABLED", "DATA_JSON_ENABLED", "GUIDE_PAGE_ENABLED",
    "ONE_SEARCH_ENABLED", "STRUCTURED_DATA_ENABLED",
    "SCIENTIST_VIEW_ENABLED", "EXPANDED_ACCESS_ENABLED", "DOCTOR_VIEW_ENABLED",
)
for name in SWITCHES:
    os.environ[name] = "1"
os.environ["MOONLIGHT_FIRESTORE_CACHE"] = "0"
os.environ.setdefault("MOONLIGHT_CACHE_DIR", "/tmp/zen1-cache")

VERSION = "2.0.0"
AFFILIATION = "The SMAKS Project"
CREATORS = (
    "Kashish Dugar, The SMAKS Project",
    "Shreshth Dugar, The SMAKS Project",
)
SIGNER_KEYS = ("signed_by", "signed_on")

RELEASE = "26.12"
TITLE = "Moonlight pages as data, built on Open Targets 26.12"
ARCHIVE_LINE = ("The disease, medicine and protein files are what the listed pages show, less the rows "
                "and links listed under What is left out.")
LICENCE = ("Moonlight's compilation and the parts drawn from ChEMBL are released under "
           "CC BY-SA 3.0 Unported (https://creativecommons.org/licenses/by-sa/3.0/). "
           "Material from each other source stays under that source's own terms, listed below.")
NO_ENDORSEMENT = "No source has reviewed or endorsed Moonlight."
SAFETY = ("For learning and research exploration, not medical advice. Never start, "
          "stop or change any medicine without a doctor.")
RESEARCH_ONLY = "Research exploration only."
# The archive's opening line is the site tagline, so the two cannot drift.
# The New clues line is moonlight/data_json.py.
from moonlight.home_page import H1

WHAT_LINE = H1
CLUE_LINE = ("New clues are research leads drawn from public data. "
             "They are not treatments and are not ranked.")
# How to cite, from the /add page, and the footer contact line.
CITE_LINE = "To cite Moonlight, use the citation details kept with the open-source code."
CITE_PAGE = ("Name the page you read, the date you read it and the Open Targets release shown above.")
CONTACT_LINE = "Found something wrong or have any feedback? Contact hello@moonlightclues.com"
RELATED_DOI = "10.5281/zenodo.24549100"
# One hand display name (moonlight/display_names.json). The database name is pages.sqlite's.
DISPLAY_NAMES = (
    "One hand display name is in this archive: MONDO_0007100 is shown as Hereditary ATTR amyloidosis, "
    "in place of the database name familial amyloid neuropathy."
)
DISPLAY_REST = "Other display names start with a capital letter and are otherwise unchanged."
ALPHAFOLD_ENTRY = "https://alphafold.ebi.ac.uk/entry/{}"
DROP_HAND_FIELDS = ("note", "evidence_file", "signed_by", "signed_on")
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
# The statement the HPO terms page asks a public file to carry. Shreshth read
# https://hpo.jax.org/license on 2026-12-08. An automated fetch of that address
# returns 404, so the date is the date of that reading.
HPO_ACK = (
    "This service/product uses the Human Phenotype Ontology (2026-09-01). "
    "Find out more at http://www.human-phenotype-ontology.org"
)
HPO_CITE = "Cite Gargano et al., Nucleic Acids Res 2024, doi:10.1093/nar/gkad1005."
HPO_TERMS = (
    "HPO ids and names are included under the HPO Consortium's own terms "
    "(https://hpo.jax.org/license) and are not covered by the CC BY-SA 3.0 licence."
)
HPO_READ = "The terms page https://hpo.jax.org/license was read on 2026-12-08."
HPO_CONDITIONS = (
    "It says an HPO file may be used when the consortium is acknowledged and cited, "
    "the date or version is shown, and the content and the logical relationships are not altered."
)
# Licence pages read 2026-12-07. Version dates for MONDO, EFO and Uberon stay the 26.12
# inputs named in Open Targets issue opentargets/issues#4648. Ensembl's own page does not
# name CC BY 4.0; HGNC's about page does not name CC0. Those two lines say what was read.
SOURCE_LINES = (
    "Open Targets: CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/).",
    "The licence page is https://platform-docs.opentargets.org/licence, read 2026-12-07.",
    "EFO 3.95.0: Apache 2.0 (https://www.apache.org/licenses/LICENSE-2.0).",
    "Open Targets' licence page lists EFO as Apache 2.0, read 2026-12-07.",
    "MONDO Disease Ontology (2026-10-06): CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).",
    "Listed at https://obofoundry.org/ontology/mondo.html, read 2026-12-07.",
    "Ensembl gene ids: Open Targets' licence page lists them as CC BY 4.0, read 2026-12-07.",
    "Ensembl's own disclaimer says project data are available without restriction and does not name CC BY 4.0 "
    "(https://www.ensembl.org/info/about/legal/disclaimer.html, read 2026-12-07).",
    "HGNC: its about page says no restrictions are imposed on use of the data "
    "(https://www.genenames.org/about/, read 2026-12-07).",
    "The page does not name CC0.",
    HPO_ACK,
    HPO_CITE,
    HPO_TERMS,
    HPO_READ,
    HPO_CONDITIONS,
    "Orphanet: an online rare disease and orphan drug data base. (c) INSERM 1999.",
    "Available on http://www.orpha.net. Accessed 2026-12-07.",
    "The quote form is on https://sciences.orphadata.com/legal-notice/, read 2026-12-07.",
    "The ids were read through Open Targets 26.12.",
    "Open Targets' licence page lists Orphanet as CC BY 4.0, and that legal notice applies CC BY 4.0 "
    "to Orphadata Science datasets.",
    "Gene Ontology (GO): CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).",
    "Listed at https://obofoundry.org/ontology/go.html, read 2026-12-07.",
    "Mammalian Phenotype (MP): CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).",
    "Listed at https://obofoundry.org/ontology/mp.html, read 2026-12-07.",
    "NCI Thesaurus (NCIT): Creative Commons Attribution 4.0 International (CC BY 4.0).",
    "The OBO Foundry page says so (https://obofoundry.org/ontology/ncit.html, read 2026-12-07).",
    "Uberon (2026-10-01): Attribution 3.0 Unported (https://creativecommons.org/licenses/by/3.0/).",
    "The OBO Foundry page lists the licence as CC BY 3.0 "
    "(https://obofoundry.org/ontology/uberon.html, read 2026-12-07).",
    "OBA (Ontology of Biological Attributes): CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/).",
    "Listed at https://obofoundry.org/ontology/oba.html, read 2026-12-07.",
    "GSSO ids and names are included under the ontology authors' own terms "
    "and are not covered by the CC BY-SA 3.0 licence.",
    "The authors' README says: The GSSO ontology itself is bound by the CC BY-NC-ND 4.0 license.",
    "That README is https://github.com/Superraptor/GSSO, read 2026-12-07.",
    "The deed is https://creativecommons.org/licenses/by-nc-nd/4.0/.",
    "The gsso.owl and gsso.obo headers, version 2.0.11, list Apache 2.0 and CC BY 4.0.",
    "Apache 2.0 is http://www.apache.org/licenses/LICENSE-2.0.",
    "CC BY 4.0 is https://creativecommons.org/licenses/by/4.0/.",
    "The owl header was read 2026-12-07 at https://raw.githubusercontent.com/Superraptor/GSSO/master/gsso.owl.",
    "The obo header was read 2026-12-07 at https://raw.githubusercontent.com/Superraptor/GSSO/master/gsso.obo.",
    "OBI (Ontology for Biomedical Investigations): CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).",
    "Listed at https://obofoundry.org/ontology/obi.html, read 2026-12-07.",
    "OGMS (Ontology for General Medical Science): CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).",
    "Listed at https://obofoundry.org/ontology/ogms.html, read 2026-12-07.",
    "PATO (Phenotype And Trait Ontology): Attribution 3.0 Unported "
    "(https://creativecommons.org/licenses/by/3.0/).",
    "The OBO Foundry page lists the licence as CC BY 3.0 "
    "(https://obofoundry.org/ontology/pato.html, read 2026-12-07).",
    "UniProt accession ids: Creative Commons Attribution 4.0 International (CC BY 4.0).",
    "The licence page is https://www.uniprot.org/help/license, read 2026-12-07.",
    "The ids were read through Open Targets.",
    "UniProt release 2026_04, the For scientists facts: Creative Commons Attribution 4.0 International (CC BY 4.0).",
    "Protein Data Bank structures, as listed by UniProt: CC0 1.0.",
    "ClinicalTrials.gov: ClinicalTrials.gov terms and conditions "
    "(https://clinicaltrials.gov/about-site/terms-conditions, read 2026-12-07).",
    "ChEMBL data is available under Creative Commons Attribution-ShareAlike 3.0 Unported "
    "(https://creativecommons.org/licenses/by-sa/3.0/).",
    "The statement is on https://chembl.gitbook.io/chembl-interface-documentation/about, read 2026-12-07.",
    "AlphaFold DB data is available for academic and commercial use under CC BY 4.0 "
    "(https://creativecommons.org/licenses/by/4.0/).",
    "The database page says so (https://alphafold.ebi.ac.uk/, read 2026-12-07).",
    "This archive holds entry links, not the model files.",
    "FDA (openFDA): CC0 1.0. FDA labels, read on DailyMed: Source: National Library of Medicine.",
    "EMA: Source: European Medicines Agency.",
    "PMDA: Public Data License 1.0. Source: Pharmaceuticals and Medical Devices Agency (PMDA) website.",
)
GSSO_IDS = ("GSSO_000413", "GSSO_000414", "GSSO_000700", "GSSO_000701")
GSSO_NAMES = {
    "GSSO_000413": "Sexual behavior",
    "GSSO_000414": "Sexuality",
    "GSSO_000700": "Allosexuality",
    "GSSO_000701": "Monosexuality",
}
CHEMBL_SOURCE = {
    "name": "ChEMBL",
    "used_for": "Medicine identifiers",
    "licence": "CC BY-SA 3.0 Unported",
}
LINK_WORDS = (
    ("ttd", "TTD links"),
    ("atc_ddd", "WHO ATC/DDD links"),
    ("usan", "AMA USAN links"),
    ("text_fragment", "Quoted text fragments on label and regulator links"),
)
WHAT_IS_NEW = (
    "Four files join the version 1 set.",
    "expanded_access.jsonl.gz holds one object for each expanded access record the list page shows, with the Pages to show ids.",
    "departments.json holds the 16 departments and the listed disease ids in each.",
    "protein_science.jsonl.gz holds one object for each listed protein that has a For scientists row.",
    "The row uses UniProt release 2026_04 and the two source lines.",
    "symptom_terms_keep.json holds the kept ids and their names.",
)
VERSION_LEFT_OUT = (
    "A waiting expanded access record is not in the archive.",
    "A rejected expanded access record is not in the archive.",
    "A sponsor name, a contact name, a person name and a location name are not in expanded_access.jsonl.gz.",
    "Signer names are not in any file.",
    "A reason and a date of change stay.",
    "Medicines that are not approved are not in protein_science.jsonl.gz.",
    "Label text, AlphaFold model files, brand_names.json and medicine_words.json are not in this archive.",
)


def trials_run_date() -> str:
    """The trials file's run date, read from trials_pin.json. There is no fixed date in this script."""
    pin = json.loads((ROOT / "moonlight" / "trials_pin.json").read_text(encoding="utf-8"))
    date = pin.get("run_date")
    if not isinstance(date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        raise SystemExit("trials_pin.json has no run_date")
    return date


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
    trials_run_date()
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

    B (the release, and the default): that row stays, with the links removed, and
    source_link_removed names the kind.
    A: a row whose every source link is one of those hosts is left out.
    C: a row whose every source link is a TTD link is left out. A row whose every source
    link is a WHO ATC/DDD link or an AMA USAN link stays, links removed, with the marker.
    A row that also has another source always stays, minus the stripped links.
    """

    def __init__(self, mode: str = "B"):
        self.mode = mode
        self.keep = mode == "B"
        self.links = {"ttd": 0, "atc_ddd": 0, "usan": 0, "text_fragment": 0}
        self.links_where = {}
        self.gsso = {}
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
            self._tally_link("text_fragment", file_name, path)
            value = value[:cut]
        kind = _host_kind(value)
        if kind:
            self._tally_link(kind, file_name, path)
            return _DROP
        return value

    def _tally_link(self, kind: str, file_name: str, path: str) -> None:
        self.links[kind] = self.links.get(kind, 0) + 1
        tab = "outside a tab"
        if path.startswith("tabs."):
            parts = path.split(".")
            if len(parts) > 1 and parts[1]:
                tab = parts[1]
        bucket = self.links_where.setdefault(file_name, {}).setdefault(tab, {})
        bucket[kind] = bucket.get(kind, 0) + 1

    def note_gsso(self, gsso_id, file_name: str, tab: str) -> None:
        if gsso_id not in GSSO_IDS:
            return
        place = self.gsso.setdefault(gsso_id, {}).setdefault(file_name, {})
        place[tab] = place.get(tab, 0) + 1

    def clean_value(self, value, file_name: str, record_id: str, path: str = ""):
        if isinstance(value, dict):
            out = {}
            for key, item in value.items():
                if key in SIGNER_KEYS:
                    continue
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
        if isinstance(cleaned, dict):
            self.note_gsso(cleaned.get("id"), file_name, tab)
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
    sources = out.get("sources")
    if isinstance(sources, list) and not any(
            isinstance(item, dict) and item.get("name") == "ChEMBL" for item in sources):
        sources.append(dict(CHEMBL_SOURCE))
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


def diseases(out, api, data_json, disease_page, ot_copy, cleaner, boxes=None) -> int:
    """Writes diseases.jsonl.gz. boxes, when given, counts the New clues tab's rows by box,
    before any row is left out."""
    pages = api._pages
    links = api._medicines.links() if api._medicines is not None else None
    lines = GzLines(out / "diseases.jsonl.gz")
    for slug in _slugs("pages.sqlite", "select slug from page where level = ? order by slug", (disease_page.LISTED,)):
        row = pages.by_slug(slug)
        clues = api.clues(row["id"]) if ot_copy.holds(row["id"]) else None  # the page's /api/clues, offline
        answer = data_json.disease_answer(row, clues, links, pages.record.get("copy_built", ""))
        if boxes is not None:
            tab = (answer.get("tabs") or {}).get("new_clues") or {}
            for clue_row in tab.get("rows") or []:
                box = clue_row.get("box")
                boxes[box] = boxes.get(box, 0) + 1
        lines.write(shape_archive(answer, data_json.RESEARCH_LINE, cleaner, "diseases.jsonl.gz", row["id"]))
    lines.close()
    return lines.n


def new_clue_counts(boxes: dict, page_main: int, table_pairs: int) -> dict:
    """ZEN2b. The README's New clues numbers, counted in this run, never typed.

    boxes: the New clues tab's rows on the listed disease pages, by box.
    page_main: the sum of the listed pages' own new_clues counts (pages.sqlite clues_main).
    table_pairs: the clue table's disease and medicine pairs whose disease is a listed page.
    Each README sentence these numbers sit in is checked here, and a build where one is false stops.
    """
    main = boxes.get("main", 0)
    opposite = boxes.get("opposite_way", 0)
    other = {box: n for box, n in boxes.items() if box not in ("main", "opposite_way")}
    if other:
        raise SystemExit(f"New clues rows with another box: {other}")
    if page_main != main:
        raise SystemExit(f"box main rows {main} differ from the pages' new_clues counts {page_main}")
    if table_pairs > main:
        raise SystemExit(f"clue table pairs {table_pairs} exceed the box main rows {main}")
    return {
        "rows": main + opposite,
        "main": main,
        "opposite_way": opposite,
        "table_pairs": table_pairs,
        "further_rows": (main - table_pairs) + opposite,
        "main_not_in_table": main - table_pairs,
    }


def clue_sources(listed_level: str) -> tuple:
    """The pages' own new_clues sum, and the clue table's pairs on a listed disease page."""
    pages = sqlite3.connect(f"file:{ROOT}/moonlight/pages.sqlite?mode=ro", uri=True)
    meds = sqlite3.connect(f"file:{ROOT}/moonlight/medicines.sqlite?mode=ro", uri=True)
    page_main = pages.execute("select coalesce(sum(clues_main), 0) from page where level = ?",
                              (listed_level,)).fetchone()[0]
    listed = {i for (i,) in pages.execute("select id from page where level = ?", (listed_level,))}
    table_pairs = sum(1 for (d,) in meds.execute("select disease_id from clue") if d in listed)
    pages.close()
    meds.close()
    return page_main, table_pairs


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
        answer = data_json.protein_answer(row, prots.record, api._protein_medicines, api._pages, prots,
                                          api._page_medicine_links())
        # Ticket PROT1. uniprot_id is the Swiss-Prot accession and can be set with no shape file.
        # Ticket PROT2. Where Open Targets names two, it is the one the shape drawing uses.
        # The AlphaFold link stays the accession of the pinned shape file (protein_shape_ids.json).
        shape_acc = protein_page.shape_ids().get(row["id"])
        answer["alphafold_entry"] = ALPHAFOLD_ENTRY.format(shape_acc) if shape_acc else None
        if shape_acc:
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
    if run_date != trials_run_date() or release != RELEASE:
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
        for disease_id in study["disease_ids"]:
            cleaner.note_gsso(disease_id, "trials.jsonl.gz", "disease_ids")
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
    kept = []
    for e in hidden:
        cleaner.note_gsso(e["disease_id"], "trials_hidden.json", "pairs")
        kept.append(cleaner.clean_value({"disease_id": e["disease_id"], "nct_id": e["nct_id"]},
                                        "trials_hidden.json", e["nct_id"]))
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


LINK_TERMS = ("Those sources' terms do not allow Moonlight to redistribute their links "
              "under CC BY-SA 3.0.")


def _marked_counts(record: dict) -> list:
    lines = ["Rows marked source_link_removed, by file and tab:"]
    for file_name, tabs in record["left_out"]["rows_disclosed"].items():
        lines.append(file_name)
        for tab, count in tabs.items():
            lines.append(f"  {tab}: {count}")
    return lines


def _left_lines(record: dict) -> list:
    mode = record["left_out"].get("mode", "B")
    links = record["left_out"]["links"]
    if mode == "B":
        lines = [
            "Every row is kept.",
            "TTD, ATC/DDD and USAN source links are stripped.",
            "rows_left_out is 0 by design.",
            "Some rows, including Approved rows, have had their source link removed.",
            "Each of those rows is marked source_link_removed.",
            "The marker value is ttd, atc_ddd, usan, or a comma-joined list of those kinds.",
            LINK_TERMS,
        ]
        for key, words in LINK_WORDS:
            lines.append(f"{words}: {links.get(key, 0)} stripped.")
        lines.append("The fragment is removed from the link. The address before the fragment stays, "
                     "unless the whole link is one of the kinds above.")
        lines.append("Stripped links, by file and tab:")
        for file_name, tabs in record["left_out"].get("links_by_file_tab", {}).items():
            lines.append(file_name)
            for tab, kinds in tabs.items():
                bits = ", ".join(f"{words} {kinds.get(key, 0)}" for key, words in LINK_WORDS if kinds.get(key, 0))
                if bits:
                    lines.append(f"  {tab}: {bits}.")
        lines.extend(_marked_counts(record))
        lines.extend(_version_left_out())
        return lines
    if mode == "C":
        lines = [
            "A row is left out when every source link on it is a TTD link and no further source link remains.",
            "A row whose source links are all WHO ATC/DDD links, or all AMA USAN links, stays.",
            "Those links are removed, and the row carries source_link_removed.",
            "A row that has a further source link stays, and the links in the list below are removed from it.",
        ]
    else:
        lines = [
            "A row is left out when every source link on it is in the list below and no further source link remains.",
            "A row that has a further source link stays, and the links in the list below are removed from it.",
        ]
    for key, words in LINK_WORDS:
        lines.append(f"{words}: {links.get(key, 0)} removed.")
    lines.append("The fragment is removed from the link. The address before the fragment stays, "
                 "unless the whole link is one of the kinds above.")
    lines.append("Rows left out, by file and tab:")
    for file_name, tabs in record["left_out"]["rows_removed"].items():
        lines.append(file_name)
        for tab, count in tabs.items():
            lines.append(f"  {tab}: {count}")
    if mode == "C":
        lines.append("A row whose source links mix those kinds stays, and the marker joins the kinds with a comma.")
        lines.append("The marker value is atc_ddd, usan, or a comma-joined list such as ttd,atc_ddd.")
        lines.extend(_marked_counts(record))
    lines.extend(_version_left_out())
    return lines


def _version_left_out() -> list:
    return ["", "## What is left out", *VERSION_LEFT_OUT]


def _archive_line(mode: str) -> str:
    if mode == "B":
        return ("The disease, medicine and protein files are what the listed pages show. "
                "Some source links are removed, as listed under Links removed.")
    return ARCHIVE_LINE


def readme_text(record: dict) -> str:
    alpha = record["alphafold"]
    trials = record["trials"]
    mode = record["left_out"].get("mode", "B")
    clues = record["counts"]["new_clues"]
    if mode == "B":
        link_sentence = ("Some rows, including Approved rows, have had their source link removed, "
                         "and are marked source_link_removed.")
        kept_sentence = ("Each page object carries rows_left_out. "
                         "That number is 0 by design, because every row is kept.")
        counts_sentence = ("An object's counts are the page's counts. "
                           "No row is removed, so a tab's rows_total is the full tab.")
        clue_total = (f"The New clues tab on the {record['counts']['diseases_listed']} listed disease pages "
                      f"holds {clues['rows']} rows.")
        heading = "## Links removed"
    else:
        link_sentence = ("A row keeps a source link where the database gives one "
                         "and the link is not removed under What is left out.")
        kept_sentence = "Each page object carries rows_left_out, the number of rows removed from that page."
        counts_sentence = ("An object's counts are the page's counts; where rows are left out, a tab's rows_total "
                           "is smaller, and rows_left_out gives the difference.")
        clue_total = (f"The New clues tab on the {record['counts']['diseases_listed']} listed disease pages "
                      f"holds {clues['rows']} rows before any row is left out.")
        heading = "## What is left out"
    parts = [
        f"# {TITLE}",
        "",
        *CREATORS,
        "",
        WHAT_LINE,
        "",
        f"Version {VERSION}.",
        "",
        "## What is new in version 2",
        "",
        *WHAT_IS_NEW,
        "",
        _archive_line(mode),
        "",
        CLUE_LINE,
        "",
        f"Built from commit {record['pages_commit']}. The fingerprint of that commit is {record['fingerprint']}.",
        "script_commit names that commit.",
        f"Open Targets release {RELEASE}. The trials file run date is {trials_run_date()}.",
        "",
        CITE_LINE,
        CITE_PAGE,
        CONTACT_LINE,
        "",
        "## Files",
        "",
        "diseases.jsonl.gz holds one JSON object per listed disease page.",
        "medicines.jsonl.gz holds one per listed medicine page.",
        "proteins.jsonl.gz holds one per listed protein page.",
        "trials.jsonl.gz is Moonlight's whole trials file, wider than the pages, cut down to the listed fields.",
        "It includes studies that no listed page shows, and the studies named in trials_hidden.json.",
        (f"Records in it may have changed since {record['trials']['ctgov_data_timestamp'][:10]}."),
        "corrections.json, confirmed.json and trials_hidden.json are the hand lists, with note and evidence_file left out.",
        "corrections_page.json holds the rows of the public Corrections page, as shown.",
        "expanded_access.jsonl.gz holds one object per shown expanded access record, with its Pages to show ids.",
        "departments.json holds the 16 departments and the listed disease ids in each.",
        "protein_science.jsonl.gz holds one object per listed protein with a For scientists row.",
        "symptom_terms_keep.json holds the kept ids and their names.",
        "release.json holds the build basis: pages_commit, script_commit, release, pins, counts and switches.",
        "MANIFEST.sha256 names the sha256 of every other file in this folder.",
        "",
        link_sentence,
        DISPLAY_NAMES,
        DISPLAY_REST,
        "An approval year is not added as its own field. A year stays in a row when the page record already holds that year.",
        "",
        (f"For {alpha['with_entry']} of {alpha['listed']} proteins the archive gives an AlphaFold entry link."),
        ("The link is written when protein_shape_ids.json names an AlphaFold file for that protein. "
         "The others have null alphafold_entry. No AlphaFold file is in this archive."),
        ("uniprot_id is the Swiss-Prot accession Open Targets names; where it names two, the one the shape drawing uses."),
        "",
        "Trial disease_ids are Open Targets disease ids. Moonlight links those same ids on its pages.",
        "trials_hidden.json notes the disease and study pairs a page hides.",
        (f"The study count is {trials['studies']}, the count in the trials file the site served. "
         "It is not a total counted from the site."),
        "",
        kept_sentence,
        counts_sentence,
        "The field box names which list on the page a row comes from.",
        "counts.approved.n counts the main list. A tab's rows_total also counts the folded boxes, "
        "such as no_regulator_record.",
        "A withdrawal flag with an empty links list means the medicine page draws its withdrawal line "
        "and the record gives no source link.",
        "A short page is a withdrawn medicine that no disease page shows, and those pages are not in this archive.",
        clue_total,
        f"{clues['main']} of those rows have box main, and that is the sum of the pages' own new_clues counts.",
        f"{clues['opposite_way']} have box opposite_way, which the page count leaves out.",
        (f"A clue table, one row per disease and medicine, holds {clues['table_pairs']} pairs "
         "whose disease is one of those listed pages."),
        (f"The tab holds {clues['further_rows']} further rows: {clues['main_not_in_table']} with box main "
         f"that are not in that table, and the {clues['opposite_way']} opposite_way rows."),
        "The Zenodo licence field names CC BY-SA 3.0 for the record. The HPO lines below name HPO's own terms.",
        "",
        heading,
        "",
        *_left_lines(record),
        "",
        "## Licence",
        "",
        LICENCE,
        "",
        *SOURCE_LINES,
        *_gsso_place_lines(record),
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


def _gsso_place_lines(record: dict) -> list:
    """Where the four GSSO ids sit in this archive. They ship with the carve-out."""
    found = record.get("gsso") or {}
    lines = []
    for gsso_id in GSSO_IDS:
        places = found.get(gsso_id) or {}
        bits = [f"{file_name} {tab} {count}"
                for file_name, tabs in places.items()
                for tab, count in tabs.items()]
        if not bits:
            lines.append(f"{gsso_id} ({GSSO_NAMES[gsso_id]}) is not in this archive.")
            continue
        for file_name, tabs in places.items():
            tab_bits = ", ".join(f"{tab} {count}" for tab, count in tabs.items())
            lines.append(f"{gsso_id} ({GSSO_NAMES[gsso_id]}): {file_name} {tab_bits}.")
    return lines


def license_text(record: dict = None) -> str:
    places = _gsso_place_lines(record) if record else []
    parts = [
        TITLE,
        "",
        *CREATORS,
        "",
        LICENCE,
        "",
        *SOURCE_LINES,
        *places,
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
    mode = record["left_out"].get("mode", "B")
    if mode == "B":
        link_sentence = ("Every row is kept. TTD, ATC/DDD and USAN source links are stripped. "
                         "rows_left_out is 0 by design. "
                         "Some rows, including Approved rows, have had their source link removed, "
                         "and are marked source_link_removed.")
    else:
        link_sentence = ("A row keeps a source link where the database gives one "
                         "and the link is not removed under What is left out.")
    description = "\n".join([
        f"<p>{TITLE}</p>",
        f"<p>{WHAT_LINE}</p>",
        f"<p>{_archive_line(mode)}</p>",
        f"<p>{CLUE_LINE}</p>",
        f"<p>Version {VERSION}.</p>",
        "<p>What is new in version 2</p>",
        "<ul>" + "".join(f"<li>{line}</li>" for line in WHAT_IS_NEW) + "</ul>",
        "<p>What is left out</p>",
        "<ul>" + "".join(f"<li>{line}</li>" for line in VERSION_LEFT_OUT) + "</ul>",
        (f"<p>Built from commit {record['pages_commit']}. "
         f"The fingerprint of that commit is {record['fingerprint']}. "
         "script_commit names that commit.</p>"),
        (f"<p>For {alpha['with_entry']} of {alpha['listed']} proteins the archive gives an AlphaFold entry link. "
         "The others have null alphafold_entry. No AlphaFold file is in this archive. "
         "uniprot_id is the Swiss-Prot accession Open Targets names; where it names two, the one the shape drawing uses.</p>"),
        (f"<p>{link_sentence} {LINK_TERMS if mode == 'B' else ''} {DISPLAY_NAMES} {DISPLAY_REST} "
         "An approval year is not added as its own field.</p>"),
        "<ul>" + "".join(f"<li>{line}</li>" for line in _gsso_place_lines(record)) + "</ul>",
        "<p>trials.jsonl.gz is Moonlight's whole trials file, wider than the pages, "
        "cut down to the listed fields. "
        f"Records in it may have changed since {record['trials']['ctgov_data_timestamp'][:10]}.</p>",
        "<p>Trial disease_ids are Open Targets disease ids. Moonlight links those same ids on its pages. "
        "The hidden disease and study pairs are noted in trials_hidden.json. "
        "The study count is the count in the trials file the site served.</p>",
        f"<p>{CITE_LINE} {CITE_PAGE} {CONTACT_LINE}</p>",
        f"<p>{LICENCE}</p>",
        "<ul>" + "".join(f"<li>{line}</li>" for line in SOURCE_LINES) + "</ul>",
        f"<p>{SAFETY}</p>",
        f"<p>{RESEARCH_ONLY}</p>",
        f"<p>{NO_ENDORSEMENT}</p>",
    ])
    return {
        "title": TITLE,
        "version": VERSION,
        "upload_type": "dataset",
        "description": description,
        "creators": [
            {"name": "Kashish Dugar", "affiliation": AFFILIATION},
            {"name": "Shreshth Dugar", "affiliation": AFFILIATION},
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
    licence = license_text(record)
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
    """B is the default. --keep-link-only-rows also selects B when --variant is A.

    The same flag with --variant C is an error: C's rule is not B's rule.
    """
    if keep_link_only_rows and variant == "C":
        raise SystemExit("--keep-link-only-rows cannot be combined with --variant C")
    return "B" if keep_link_only_rows and variant == "A" else variant


def checkout_commit() -> str:
    """HEAD of a checkout with no uncommitted tracked changes.

    Untracked files are left out of the check, so a build folder beside the repo does not block it.
    """
    head = commit_of()
    if not re.fullmatch(r"[0-9a-f]{40}", head):
        raise SystemExit("refusing to build: HEAD is not a commit")
    status = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=no"],
        capture_output=True, text=True, cwd=ROOT)
    if status.returncode != 0 or status.stdout.strip():
        raise SystemExit("refusing to build: the checkout has uncommitted changes")
    return head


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
            "links_by_file_tab": cleaner.links_where,
        },
        "gsso": cleaner.gsso,
        "licence": LICENCE,
        "version": VERSION,
        "switches": list(SWITCHES),
    }


# Science row 5 is medicines that are not approved. The For scientists box does not show them.
_SCIENCE_ROW_5 = ("medicines", "medicines_not_approved", "not_approved", "unapproved", "unapproved_medicines")


def expanded_access_object(entry) -> dict:
    """The fields the expanded access list page shows, plus the record's Pages to show ids."""
    from moonlight import expanded_access_mcp
    obj = expanded_access_mcp.row(entry)
    obj["pages_to_show"] = {
        "disease_ids": list(entry.disease_ids),
        "medicine_ids": list(entry.medicine_ids),
    }
    return obj


def write_expanded_access(out, cleaner, data=None) -> int:
    """Shown records only. A waiting record and a rejected record are not written."""
    from moonlight import expanded_access
    data = expanded_access.current() if data is None else data
    lines = GzLines(out / "expanded_access.jsonl.gz")
    for entry in data.entries:
        obj = expanded_access_object(entry)
        for disease_id in obj["pages_to_show"]["disease_ids"]:
            cleaner.note_gsso(disease_id, "expanded_access.jsonl.gz", "pages_to_show")
        lines.write(cleaner.clean_value(obj, "expanded_access.jsonl.gz", entry.nct))
    lines.close()
    return lines.n


def departments_archive(view) -> dict:
    """The 16 departments in file order, each with the disease ids its page lists, A to Z."""
    found = []
    for slug, name, _counts in view.index.departments:
        page = view.page(slug)
        found.append({
            "slug": slug,
            "name": name,
            "disease_ids": [disease.id for disease in page.diseases],
        })
    return {"departments": found}


def write_departments(out, cleaner) -> int:
    """Doctor View's own list. The placement rule stays in departments.py."""
    from moonlight import api, doctor_view, ot_copy
    view = doctor_view.current(api._pages, ot_copy.current(), None)
    if view is None:
        raise SystemExit("departments: Doctor View returned nothing")
    obj = departments_archive(view)
    for dept in obj["departments"]:
        for disease_id in dept["disease_ids"]:
            cleaner.note_gsso(disease_id, "departments.json", "disease_ids")
    write_json(out / "departments.json", cleaner.clean_value(obj, "departments.json", "departments"))
    return len(obj["departments"])


def _uniprot_release() -> str:
    pin = json.loads((ROOT / "moonlight" / "protein_science_pin.json").read_text(encoding="utf-8"))
    release = pin.get("release")
    if release != "2026_04":
        raise SystemExit(f"protein_science_pin.json release is {release}, not 2026_04")
    return release


def science_object(row: dict, symbol: str, slug: str) -> dict:
    """One protein as the For scientists box shows it. Row 5, medicines that are not approved, is left out."""
    from moonlight import data_json
    from moonlight.app.panels import science as science_panel
    kept = {key: value for key, value in row.items() if key not in _SCIENCE_ROW_5}
    shown = science_panel.data({
        "name": symbol,
        "url": data_json.SITE + "/protein/" + slug,
        "science": {"row": kept},
    })
    if not shown:
        raise SystemExit(f"protein science: {symbol} has no For scientists box")
    for key in _SCIENCE_ROW_5:
        shown.pop(key, None)
    return {
        "protein_id": row.get("protein_id"),
        "symbol": symbol,
        "slug": slug,
        "uniprot_release": _uniprot_release(),
        "for_scientists": shown,
    }


def write_protein_science(out, api, protein_page, cleaner) -> int:
    """One object per listed protein that has a science row. The box's own shaping is used."""
    from moonlight import protein_science
    lines = GzLines(out / "protein_science.jsonl.gz")
    for slug in _slugs("proteins.sqlite",
                       "select slug from protein where slug is not null and slug != '' order by slug"):
        row = api._proteins.by_slug(slug)
        if row is None or not protein_page.is_listed(row):
            continue
        science = protein_science.row_for_slug(slug)
        if not science:
            continue
        obj = science_object(science, row.get("symbol") or "", slug)
        lines.write(cleaner.clean_value(obj, "protein_science.jsonl.gz", row["id"]))
    lines.close()
    return lines.n


def symptom_terms_keep_rows(rows=None) -> list:
    """Signed keep-list rows, without signer names. An unsigned row keeps nothing, as the page does."""
    from moonlight import symptom_terms
    source = symptom_terms.read_keep() if rows is None else rows
    kept = []
    for row in source:
        if not symptom_terms.signed(row):
            continue
        kept.append({key: value for key, value in row.items() if key not in SIGNER_KEYS})
    return kept


def write_symptom_terms_keep(out, cleaner) -> int:
    rows = []
    for row in symptom_terms_keep_rows():
        cleaned = cleaner.clean_value(row, "symptom_terms_keep.json", str(row.get("id") or ""))
        cleaner.note_gsso(row.get("id"), "symptom_terms_keep.json", "ids")
        rows.append(cleaned)
    write_json(out / "symptom_terms_keep.json", rows)
    return len(rows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--manifest-only", action="store_true")
    ap.add_argument("--variant", choices=("A", "B", "C"), default="B",
                    help="B is the release and the default: every row is kept, and TTD, ATC/DDD "
                         "and USAN links are stripped and marked. A leaves those rows out. "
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
    pins = check_pins()
    pages_commit = checkout_commit()
    build_pages = _load_build_pages()
    build_pages.start_app(ROOT / "moonlight" / "moonlight_ot.sqlite")
    from moonlight import api, corrections_page, data_json, disease_page, medicine_page, ot_copy, protein_page, version
    if ot_copy.release() != RELEASE:
        raise SystemExit(f"copy release {ot_copy.release()}")
    mode = chosen_mode(args.variant, args.keep_link_only_rows)
    cleaner = Cleaner(mode=mode)
    boxes = {}
    counts = {"diseases_listed": diseases(out, api, data_json, disease_page, ot_copy, cleaner, boxes)}
    counts["new_clues"] = new_clue_counts(boxes, *clue_sources(disease_page.LISTED))
    counts["medicines_listed"] = medicines(out, api, data_json, medicine_page, cleaner)
    alphafold = proteins(out, api, data_json, protein_page, cleaner)
    counts["proteins_listed"] = alphafold["listed"]
    trials_record = trials(out, cleaner)
    counts.update(hand_lists(out, corrections_page, cleaner))
    counts["expanded_access"] = write_expanded_access(out, cleaner)
    counts["departments"] = write_departments(out, cleaner)
    counts["protein_science"] = write_protein_science(out, api, protein_page, cleaner)
    counts["symptom_terms_keep"] = write_symptom_terms_keep(out, cleaner)
    # copy_built is the Open Targets copy's own meta date. The page file's clock is not copied.
    pages_record = {
        "release": api._pages.record.get("release"),
        "copy_built": api._pages.record.get("copy_built"),
    }
    record = build_record(pages_commit, pages_commit, version.fingerprint(), pins, counts,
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
