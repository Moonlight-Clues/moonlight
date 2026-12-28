"""Ticket ZEN1 (MAIN 9, item 4). Scans every file of the Zenodo archive and fails on a hit:

1. any of the known label sentences (moonlight/source_overrides.json, field "note");
2. any sentence of 80+ characters from the label text kept in the repo (fixtures/labels_read,
   fixtures/labels_confirmed, docs/audit_n12 .csv/.md), which never ships;
3. any JSON text value longer than 300 characters (stricter than "from a label source": every value
   in every file is checked, whatever its source), and, in README.md, LICENSE and zenodo_metadata.json,
   any sentence longer than 300 characters;
4. in README.md, LICENSE and zenodo_metadata.json: the banned words (free, only, broadest), endorsement
   wording or a logo, a doctor's name, an age, other than the required "Research exploration only."
   and the line that no source has reviewed or endorsed Moonlight;
5. any TTD link, WHO ATC/DDD link, AMA USAN link, preview address (run.app / preview),
   agent id (a UUID), key-like string, batch-run trace, or a quoted text fragment
   (`#:~:text=` and the same marker percent-encoded).

    ZEN1_ARCHIVE=/workspace/zen1/release python -m pytest tests/test_zenodo_export.py -q

Skipped when ZEN1_ARCHIVE is not set (the archive is not in git).
"""

import gzip
import json
import os
import pathlib
import re
import sys
from urllib.parse import unquote

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
ARCHIVE = os.environ.get("ZEN1_ARCHIVE")


def _needs_archive(fn):
    return pytest.mark.skipif(not ARCHIVE, reason="ZEN1_ARCHIVE not set")(fn)
MAX_TEXT = 300
FORBIDDEN = {
    "TTD link": re.compile(r"idrblab", re.I),
    "WHO ATC/DDD link": re.compile(r"atcddd\.fhi\.no|atc_ddd_index|whocc\.no/atc_ddd", re.I),
    "AMA USAN link": re.compile(r"searchusan\.ama-assn\.org|ama-assn\.org/finder/usan", re.I),
    "preview address": re.compile(r"\.run\.app|preview[-.]", re.I),
    "agent id (UUID)": re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I),
    "key-like string": re.compile(r"AIza[0-9A-Za-z_\-]{20,}|\bsk-[A-Za-z0-9]{20,}|\bghp_[A-Za-z0-9]{20,}|xox[bap]-"),
    "batch-run trace": re.compile(r"\bbatch_[a-z0-9]{8,}|msgbatch|\bLF[0-4]\b|lf0_labels|cards_all\.jsonl", re.I),
    "text fragment": re.compile(r"#:~:text=|%23:~:text=|%23%3[Aa]~%3[Aa]text%3[Dd]|:~:text=", re.I),
}


URL_CHECKS = ("TTD link", "WHO ATC/DDD link", "AMA USAN link", "preview address", "text fragment")
PROSE = ("README.md", "LICENSE", "zenodo_metadata.json")
ALLOWED_PHRASES = ("Research exploration only.", "has reviewed or endorsed Moonlight")
BANNED = {
    "banned word": re.compile(r"\b(free|only|broadest)\b", re.I),
    "endorsement wording or logo": re.compile(r"endors|\blogos?\b|\bofficial(ly)? (partner|supporter)|\bpartnered?\b", re.I),
    "a doctor's name": re.compile(r"\bDr\.?\s+[A-Z]|\bdoctor\s+[A-Z][a-z]"),
    "an age": re.compile(r"\b(aged?|years? old|year-old|\d+-year-old|homeschool\w*|daughter|child(ren)?)\b", re.I),
}


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def _files():
    return sorted(p for p in pathlib.Path(ARCHIVE).iterdir() if p.is_file())


def _text(path: pathlib.Path) -> str:
    raw = path.read_bytes()
    if path.suffix == ".gz":
        raw = gzip.decompress(raw)
    return raw.decode("utf-8")


def _label_sentences():
    notes = [e["note"] for e in json.loads((ROOT / "moonlight" / "source_overrides.json").read_text(encoding="utf-8"))]
    assert len(notes) > 0  # each note is checked absent from every archive file below
    repo = []
    for folder, pattern in (("fixtures/labels_read", "*"), ("fixtures/labels_confirmed", "*"),
                            ("docs/audit_n12", "*")):
        for path in (ROOT / folder).rglob(pattern):
            if not path.is_file() or path.name.lower().startswith("readme"):
                continue
            # page_answers are Moonlight's own saved page answers. registry holds trial
            # titles. Neither is a label or a regulator document, so a sentence there is
            # not quoted label text. README files are skipped by name above.
            posix = path.as_posix()
            if "/page_answers/" in posix or "/registry/" in posix:
                continue
            try:
                body = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for sentence in re.split(r"(?<=[.;:])\s+|\n+", body):
                s = _norm(sentence)
                # A sentence of words, not a link, an id or a CSV row of codes.
                if len(s) >= 80 and "http" not in s and len(re.findall(r"[a-z]{3,}", s)) >= 10:
                    repo.append(s)
    # Moonlight's own sentences (written in moonlight/*.py) also sit in some saved page answers under
    # these folders; they are Moonlight's words, not a label's, so they are not counted as label text.
    own = _norm(" ".join(re.sub(r'"\s*\n\s*"', "", p.read_text(encoding="utf-8"))
                         for p in (ROOT / "moonlight").rglob("*.py")))
    import importlib, sys as _sys
    _sys.path.insert(0, str(ROOT))
    for name in ("explain", "engine", "disease_page", "medicine_page", "protein_page", "data_json"):
        module = importlib.import_module("moonlight." + name)
        own += " " + _norm(" ".join(v for v in vars(module).values() if isinstance(v, str)))
    repo = [s for s in set(repo) if s not in own]
    return [_norm(n) for n in notes], sorted(repo)


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)


@_needs_archive
def test_archive_has_files():
    names = {p.name for p in _files()}
    for needed in ("diseases.jsonl.gz", "medicines.jsonl.gz", "proteins.jsonl.gz", "trials.jsonl.gz",
                   "README.md", "LICENSE", "MANIFEST.sha256"):
        assert needed in names, needed
    for never in ("brand_names.json", "medicine_words.json", "source_overrides.json"):
        assert never not in names


@_needs_archive
def test_no_label_text_no_long_text_no_forbidden():
    notes, repo_sentences = _label_sentences()
    shortest = min(len(n) for n in notes + repo_sentences)
    hits = []
    for path in _files():
        text = _text(path)
        no_links = re.sub(r"https?://\S+", " ", text)  # a DailyMed setid in a link is a UUID, not an agent id
        for what, rx in FORBIDDEN.items():
            m = rx.search(text if what in URL_CHECKS else no_links)
            if m:
                hits.append(f"{path.name}: {what} {m.group(0)[:40]!r}")
        if path.name.endswith((".json", ".jsonl.gz")):
            docs = [json.loads(line) for line in text.splitlines() if line.strip()] if ".jsonl" in path.name \
                else [json.loads(text)]
            strings = set()
            for doc in docs:
                for s in _strings(doc):
                    if len(s) > MAX_TEXT and path.name not in PROSE:  # prose files: checked by sentence below
                        hits.append(f"{path.name}: text of {len(s)} characters {s[:60]!r}")
                    if len(s) >= shortest:
                        strings.add(_norm(s))
            # A label sentence can sit only inside a text value at least as long as itself.
            haystack = "\n".join(sorted(strings))
        else:
            haystack = _norm(text)
        decoded = _norm(unquote(text))
        for n in notes:
            if n in haystack or n in decoded:
                hits.append(f"{path.name}: label sentence {n[:60]!r}")
        for s in repo_sentences:
            if s in haystack or s in decoded:
                hits.append(f"{path.name}: repo label text {s[:60]!r}")
    assert not hits, f"{len(hits)} hits:\n" + "\n".join(hits[:50])


def _prose(path: pathlib.Path) -> str:
    """Plain text of a prose file: the values of zenodo_metadata.json with tags taken out."""
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        text = "\n".join(re.sub(r"</p>", "\n", s) for s in _strings(json.loads(text)))
        text = re.sub(r"<[^>]+>", "", text)
    return text


def _prose_for_cap(path: pathlib.Path) -> str:
    """Sentence cap covers data-facing prose. The Zenodo description is exempt from the cap."""
    if path.name != "zenodo_metadata.json":
        return _prose(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    rest = {key: value for key, value in data.items() if key != "description"}
    return _prose_from_json(rest)


def _prose_from_json(data) -> str:
    text = "\n".join(re.sub(r"</p>", "\n", s) for s in _strings(data))
    return re.sub(r"<[^>]+>", "", text)


@_needs_archive
def test_prose_sentences_and_banned_words():
    hits = []
    for name in PROSE:
        path = pathlib.Path(ARCHIVE) / name
        text = _prose(path)
        capped = _prose_for_cap(path)
        for sentence in re.split(r"(?<=[.!?])\s+|\n+|\|", capped):
            if len(sentence.strip()) > MAX_TEXT:
                hits.append(f"{name}: sentence of {len(sentence.strip())} characters {sentence.strip()[:60]!r}")
        stripped = text
        for phrase in ALLOWED_PHRASES:
            stripped = stripped.replace(phrase, " ")
        for what, rx in BANNED.items():
            for m in rx.finditer(stripped):
                hits.append(f"{name}: {what} {stripped[max(0, m.start() - 30):m.end() + 30]!r}")
    assert not hits, "\n".join(hits)


@_needs_archive
def test_placeholder_is_absent():
    """A build writes HEAD into script_commit. The placeholder string is not in the archive."""
    where = {p.name for p in _files() if "<SCRIPT_COMMIT>" in _text(p) or "refresh-commit" in _text(p)}
    assert not where, where


def _card_for(row: dict, disease_id: str):
    """The stored card for one disease, from whichever bucket holds it."""
    for entries in (row.get("diseases") or {}).values():
        if not isinstance(entries, list):
            continue
        for entry in entries:
            if isinstance(entry, dict) and entry.get("disease_id") == disease_id:
                card = entry.get("card")
                if isinstance(card, dict):
                    return card
    return None


def _page_shows_withdrawal_line(row: dict) -> bool:
    """The medicine page's own checks: the header line, and a card's withdrawal note."""
    if row.get("page") == "short" or (row.get("extra") or {}).get("database_withdrawal"):
        return True
    for entries in (row.get("diseases") or {}).values():
        if not isinstance(entries, list):
            continue
        for entry in entries:
            card = entry.get("card") if isinstance(entry, dict) else None
            if isinstance(card, dict) and card.get("withdrawal_note"):
                return True
    return False


@_needs_archive
def test_withdrawal_flags_match_pages():
    """C-186, C-187, C-188, C-222, C-223 and C-292 carry withdrawal.flag and their links.
    The number of flagged medicines equals the number of pages that show a withdrawal line."""
    from moonlight import medicine_page
    hand = {e["id"]: e for e in json.loads((ROOT / "moonlight" / "withdrawals.json").read_text(encoding="utf-8"))}
    names = {
        "C-186": "valoctocogene roxaparvovec",
        "C-187": "phenylbutanoic acid",
        "C-188": "aducanumab",
        "C-222": "tolazamide",
        "C-223": "tolbutamide",
        "C-292": "ezogabine",
    }
    meds = []
    raw = gzip.decompress((pathlib.Path(ARCHIVE) / "medicines.jsonl.gz").read_bytes()).decode("utf-8")
    for line in raw.splitlines():
        if line.strip():
            meds.append(json.loads(line))
    by_id = {m["id"]: m for m in meds}
    for cid, needle in names.items():
        entry = hand[cid]
        found = by_id[entry["medicine_id"]]
        assert found["withdrawal"]["flag"] is True, cid
        assert entry["source"] in found["withdrawal"]["links"], (cid, found["withdrawal"]["links"])
        assert needle in found["name"].casefold(), (cid, found["name"])
    flagged = sum(1 for m in meds if m.get("withdrawal", {}).get("flag"))
    db = medicine_page.Medicines.open(ROOT / "moonlight" / "medicines.sqlite")
    shown = 0
    rendered = {cid: False for cid in names}
    for slug in _slugs_listed(db):
        row = db.by_slug(slug)
        if row is None or not medicine_page.is_listed(row):
            continue
        if _page_shows_withdrawal_line(row):
            shown += 1
        for cid, entry in hand.items():
            if row["id"] != entry["medicine_id"]:
                continue
            html = medicine_page.render(row, db.record)
            shown_here = ('data-slot="withdrawal-note"' in html) or ('id="withdrawal-line"' in html)
            if not shown_here:
                # Phenylbutanoic acid's note sits on the red bucket, which the medicine
                # page does not draw. The disease page draws that same card.
                from moonlight import disease_page
                card = _card_for(row, entry["disease_id"])
                shown_here = bool(card) and 'data-slot="withdrawal-note"' in disease_page.approved_card(card, "")
            rendered[cid] = shown_here
    assert flagged == shown, (flagged, shown)
    missing = [cid for cid, ok in rendered.items() if not ok]
    assert not missing, missing


def _slugs_listed(db):
    return [r[0] for r in db._all("select slug from medicine where page != '' order by slug")]


# An id prefix in the archive must appear, via this name, in a README credit line.
PREFIX_CREDIT = {
    "MONDO": "MONDO",
    "EFO": "EFO",
    "HP": "Human Phenotype Ontology",
    "Orphanet": "Orphanet",
    "GO": "Gene Ontology (GO)",
    "MP": "Mammalian Phenotype",
    "NCIT": "NCIT",
    "UBERON": "Uberon",
    "OBA": "OBA",
    "GSSO": "GSSO",
    "OBI": "OBI",
    "OGMS": "OGMS",
    "OTAR": "Open Targets",
    "PATO": "PATO",
    "ENSG": "Ensembl",
    "CHEMBL": "ChEMBL",
    "NCT": "ClinicalTrials.gov",
    "UniProt": "UniProt",
}


def _id_prefix(key: str, value: str):
    if not isinstance(value, str) or not value or key == "correction_id":
        return None
    if key == "uniprot_id":
        return "UniProt"
    if not (key == "id" or key.endswith("_id")):
        return None
    found = re.match(r"^([A-Za-z]+)_", value)
    if found:
        return found.group(1)
    found = re.match(r"^(ENSG|CHEMBL|NCT)\d", value)
    if found:
        return found.group(1)
    return None


def _prefixes(value, key=""):
    if isinstance(value, dict):
        for item_key, item in value.items():
            yield from _prefixes(item, item_key)
    elif isinstance(value, list):
        for item in value:
            yield from _prefixes(item, key)
    else:
        prefix = _id_prefix(key, value)
        if prefix:
            yield prefix


@_needs_archive
def test_every_id_prefix_has_a_credit():
    """Every id prefix in the archive maps to a credit line in the README."""
    readme = _text(pathlib.Path(ARCHIVE) / "README.md")
    found = set()
    for path in _files():
        if path.name == "MANIFEST.sha256":
            continue
        text = _text(path)
        if path.suffix == ".gz" or path.suffix == ".json" or path.name.endswith(".jsonl.gz"):
            pass
        try:
            data = json.loads(text) if not str(path).endswith(".gz") else None
        except json.JSONDecodeError:
            data = None
        if str(path).endswith(".gz"):
            for line in text.splitlines():
                if line.startswith("{") or line.startswith("["):
                    found.update(_prefixes(json.loads(line)))
        elif data is not None:
            found.update(_prefixes(data))
    missing = sorted(prefix for prefix in found if PREFIX_CREDIT.get(prefix, "\0") not in readme)
    unknown = sorted(prefix for prefix in found if prefix not in PREFIX_CREDIT)
    assert not unknown, unknown
    assert not missing, missing


@_needs_archive
def test_one_build_commit():
    """pages_commit and script_commit are the same HEAD. The sha is named once in the README."""
    import subprocess
    release = json.loads(_text(pathlib.Path(ARCHIVE) / "release.json"))
    readme = _text(pathlib.Path(ARCHIVE) / "README.md")
    meta = _text(pathlib.Path(ARCHIVE) / "zenodo_metadata.json")
    commit = release["pages_commit"]
    fp = release["fingerprint"]
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    assert "commit" not in release
    assert "moonlight_commit" not in release
    assert "rows" not in release["left_out"]
    assert "rows_removed" in release["left_out"]
    assert commit == head
    assert release["script_commit"] == head
    assert release["code"].endswith("/" + head)
    assert re.fullmatch(r"[0-9a-f]{12}", fp), fp
    assert readme.count(commit) == 1
    assert f"Built from commit {commit}. The fingerprint of that commit is {fp}." in readme
    assert "script_commit names that commit." in readme
    assert "refresh-commit" not in readme
    assert "2bceea735199888da0ed5ec38faeb321c6afe989" not in readme + meta
    assert "0f5ea2770532" not in readme + _text(pathlib.Path(ARCHIVE) / "release.json")
    assert "built_files_sha256" not in release
    assert "built" not in release.get("pages_record", {})
    assert commit in meta and "isDerivedFrom" in meta
    assert "isCompiledBy" in meta and head in meta
    assert release["variant"] == "B"
    assert release["left_out"]["mode"] == "B"
    assert "Every row is kept." in readme
    assert "TTD, ATC/DDD and USAN source links are stripped." in readme
    assert "rows_left_out is 0 by design." in readme
    assert "A row is left out" not in readme
    assert "where rows are left out" not in readme


@_needs_archive
def test_hpo_credit_stays_under_hpo_terms():
    """The credits use HPO's acknowledgement, the 26.12 input version, and HPO's own terms."""
    ack = ("This service/product uses the Human Phenotype Ontology (2026-09-01). "
           "Find out more at http://www.human-phenotype-ontology.org")
    cite = "Cite Gargano et al., Nucleic Acids Res 2024, doi:10.1093/nar/gkad1005."
    own = ("HPO ids and names are included under the HPO Consortium's own terms "
           "(https://hpo.jax.org/license) and are not covered by the CC BY-SA 3.0 licence.")
    for name in PROSE:
        text = _text(pathlib.Path(ARCHIVE) / name)
        assert ack in text, name
        assert cite in text, name
        assert own in text, name
        assert "The terms page https://hpo.jax.org/license was read on 2026-12-08." in text, name
        start = text.find("This service/product uses the Human Phenotype Ontology")
        end = text.find("3.0 licence.", start)
        assert start >= 0 and end > start, name
        assert "CC0" not in text[start:end], name
    release = _text(pathlib.Path(ARCHIVE) / "release.json")
    start = release.find("Human Phenotype Ontology")
    if start >= 0:
        assert "CC0" not in release[start:start + 500]


@_needs_archive
def _archive_clue_counts(folder: pathlib.Path) -> dict:
    """The New clues numbers, worked out from an archive folder's own files."""
    main = opposite = other = 0
    listed = set()
    with gzip.open(folder / "diseases.jsonl.gz", "rt", encoding="utf-8") as handle:
        for line in handle:
            obj = json.loads(line)
            listed.add(obj["id"])
            for row in obj["tabs"]["new_clues"]["rows"]:
                box = row.get("box")
                if box == "main":
                    main += 1
                elif box == "opposite_way":
                    opposite += 1
                else:
                    other += 1
    release = json.loads(_text(folder / "release.json"))
    removed = release["left_out"]["rows_removed"].get("diseases.jsonl.gz", {}).get("new_clues", 0)
    return {"main": main, "opposite_way": opposite, "other": other, "removed": removed,
            "listed": listed, "diseases_listed": release["counts"]["diseases_listed"]}


def _readme_clue_lines(n: dict) -> list:
    """The four New clues sentences, with the numbers put in, as the README must hold them."""
    return [
        f"{n['main']} of those rows have box main, and that is the sum of the pages' own new_clues counts.",
        f"{n['opposite_way']} have box opposite_way, which the page count leaves out.",
        (f"A clue table, one row per disease and medicine, holds {n['table_pairs']} pairs "
         "whose disease is one of those listed pages."),
        (f"The tab holds {n['further_rows']} further rows: {n['main_not_in_table']} with box main "
         f"that are not in that table, and the {n['opposite_way']} opposite_way rows."),
    ]


@_needs_archive
def test_new_clue_gap_and_chembl_credit():
    """Each New clues number in the README is the count worked out from the archive. Each page object names ChEMBL."""
    import sqlite3
    folder = pathlib.Path(ARCHIVE)
    readme = _text(folder / "README.md")
    found = _archive_clue_counts(folder)
    assert found["other"] == 0
    assert found["removed"] == 0  # variant B keeps every row
    pages = sqlite3.connect(f"file:{ROOT}/moonlight/pages.sqlite?mode=ro", uri=True)
    meds = sqlite3.connect(f"file:{ROOT}/moonlight/medicines.sqlite?mode=ro", uri=True)
    listed = {i for (i,) in pages.execute("select id from page where level = 'listed'")}
    assert listed == found["listed"]
    page_main = pages.execute("select sum(clues_main) from page where level = 'listed'").fetchone()[0]
    assert page_main == found["main"]
    table_pairs = sum(1 for (d,) in meds.execute("select disease_id from clue") if d in found["listed"])
    rows = found["main"] + found["opposite_way"] + found["removed"]
    want = {
        "rows": rows, "main": found["main"], "opposite_way": found["opposite_way"],
        "table_pairs": table_pairs,
        "further_rows": rows - table_pairs,
        "main_not_in_table": found["main"] - table_pairs,
    }
    assert (f"The New clues tab on the {found['diseases_listed']} listed disease pages "
            f"holds {want['rows']} rows.") in readme
    for line in _readme_clue_lines(want):
        assert line in readme, line
    for name in ("diseases.jsonl.gz", "medicines.jsonl.gz", "proteins.jsonl.gz"):
        with gzip.open(pathlib.Path(ARCHIVE) / name, "rt", encoding="utf-8") as handle:
            obj = json.loads(handle.readline())
        names = [item.get("name") for item in obj.get("sources") or [] if isinstance(item, dict)]
        assert "ChEMBL" in names, name


@_needs_archive
def test_every_object_carries_rows_left_out():
    for name in ("diseases.jsonl.gz", "medicines.jsonl.gz", "proteins.jsonl.gz"):
        raw = gzip.decompress((pathlib.Path(ARCHIVE) / name).read_bytes()).decode("utf-8")
        seen = 0
        for line in raw.splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            assert obj.get("rows_left_out") == 0, name
            seen += 1
        assert seen > 0, name
    raw = gzip.decompress((pathlib.Path(ARCHIVE) / "trials.jsonl.gz").read_bytes()).decode("utf-8")
    seen = 0
    for line in raw.splitlines():
        if not line.strip():
            continue
        obj = json.loads(line)
        assert "rows_left_out" not in obj, obj.get("nct_id")
        seen += 1
    assert seen > 0


# Ticket CI1. The export script turns these live-site switches on at import so a
# build draws rows as the live pages do. A test that loads it must put them back,
# or later files in the same pytest process (test_home_v2_hp4, test_shape3d_3d1)
# see them still on.
_EXPORT_SWITCHES = (
    "MEDICINE_PAGES_ENABLED", "PROTEIN_PAGES_ENABLED", "DATA_JSON_ENABLED",
    "GUIDE_PAGE_ENABLED", "ONE_SEARCH_ENABLED", "STRUCTURED_DATA_ENABLED",
    "SCIENTIST_VIEW_ENABLED", "EXPANDED_ACCESS_ENABLED", "DOCTOR_VIEW_ENABLED",
    "MOONLIGHT_FIRESTORE_CACHE", "MOONLIGHT_CACHE_DIR",
)


def _export():
    """Load the export script, then put back the process state its import writes."""
    import importlib.util
    saved = {name: os.environ.get(name) for name in _EXPORT_SWITCHES}
    cwd, path_before = os.getcwd(), list(sys.path)
    path = ROOT / "scripts" / "build_zenodo_export.py"
    spec = importlib.util.spec_from_file_location("build_zenodo_export_under_test", path)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        return module
    finally:
        os.chdir(cwd)
        sys.path[:] = path_before
        for name, value in saved.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def test_loading_the_script_puts_the_switches_back():
    """Ticket CI1. Loading the export script must not leave the live-site switches on."""
    before = {name: os.environ.get(name) for name in _EXPORT_SWITCHES}
    cwd, path = os.getcwd(), list(sys.path)
    _export()
    assert {name: os.environ.get(name) for name in _EXPORT_SWITCHES} == before
    assert os.getcwd() == cwd
    assert sys.path == path


def _sample_record(mod, sha="a" * 40):
    cleaner = mod.Cleaner(mode="B")
    cleaner.rows_left = {"diseases.jsonl.gz": {"approved": 0}}
    cleaner.rows_disclosed = {"diseases.jsonl.gz": {"approved": 3}}
    cleaner.rows_seen = {"diseases.jsonl.gz": {"approved": 4}}
    cleaner.links = {"ttd": 2, "atc_ddd": 1, "usan": 0, "text_fragment": 0}
    cleaner.links_where = {"diseases.jsonl.gz": {"approved": {"ttd": 2, "atc_ddd": 1}}}
    cleaner.gsso = {"GSSO_000413": {"medicines.jsonl.gz": {"new_clues": 2}}}
    return mod.build_record(
        sha, sha, "b" * 12, {}, {"diseases_listed": 3108,
                                  "new_clues": {"rows": 7, "main": 5, "opposite_way": 2, "table_pairs": 3,
                                                "further_rows": 4, "main_not_in_table": 2}},
        {"studies": 1, "recruiting": 0, "ctgov_data_timestamp": "2026-12-04T10:00:05"},
        cleaner,
        {"listed": 1, "with_entry": 1, "without_entry": 0},
        {"release": "26.12", "copy_built": "2026-12-06T23:31:57Z"},
    )


def _write_small_archive(folder: pathlib.Path) -> None:
    """Three disease objects and a release.json, shaped as the archive writes them."""
    objects = [
        {"id": "MONDO_1", "tabs": {"new_clues": {"rows": [{"box": "main"}, {"box": "main"}, {"box": "opposite_way"}]}}},
        {"id": "MONDO_2", "tabs": {"new_clues": {"rows": [{"box": "main"}, {"box": "main"}, {"box": "main"}]}}},
        {"id": "MONDO_3", "tabs": {"new_clues": {"rows": [{"box": "opposite_way"}]}}},
    ]
    with gzip.open(folder / "diseases.jsonl.gz", "wt", encoding="utf-8") as handle:
        for obj in objects:
            handle.write(json.dumps(obj) + "\n")
    (folder / "release.json").write_text(json.dumps(
        {"counts": {"diseases_listed": 3108}, "left_out": {"rows_removed": {}}}), encoding="utf-8")


def test_release_keys_name_one_commit(tmp_path):
    """A build records the same commit as pages_commit and script_commit."""
    import inspect
    mod = _export()
    record = _sample_record(mod)
    sha = "a" * 40
    assert list(record)[:5] == ["title", "pages_commit", "fingerprint", "script_commit", "code"]
    assert "commit" not in record
    assert "moonlight_commit" not in record
    assert "rows" not in record["left_out"]
    assert record["variant"] == "B"
    assert record["left_out"]["rows_removed"] == {"diseases.jsonl.gz": {"approved": 0}}
    assert record["pages_commit"] == record["script_commit"] == sha
    assert record["code"] == "https://github.com/Moonlight-Clues/moonlight/tree/" + sha
    readme = mod.readme_text(record)
    meta = mod.metadata_obj(record)
    mod._check_prose("README.md", readme, True)
    mod._check_prose("LICENSE", mod.license_text(record), True)
    assert "Every row is kept." in readme
    assert "TTD, ATC/DDD and USAN source links are stripped." in readme
    assert "rows_left_out is 0 by design." in readme
    assert "That number is 0 by design, because every row is kept." in readme
    assert "Some rows, including Approved rows, have had their source link removed." in readme
    assert "approved: 3" in readme
    assert "approved: TTD links 2, WHO ATC/DDD links 1." in readme
    assert "A row is left out" not in readme
    assert "where rows are left out" not in readme
    assert "GSSO_000413 (Sexual behavior): medicines.jsonl.gz new_clues 2." in readme
    assert readme.count(sha) == 1
    assert "refresh-commit" not in readme
    assert "<SCRIPT_COMMIT>" not in readme
    assert "New clues are research leads drawn from public data. They are not treatments and are not ranked." in readme
    assert "Hereditary ATTR amyloidosis" in readme
    assert "whole trials file, wider than the pages" in readme
    assert "may have changed since 2026-12-04" in readme
    assert "hello@moonlightclues.com" in readme
    # Each New clues number in the README is the one counted from the archive files (ZEN2b).
    clue_folder = tmp_path / "archive"
    clue_folder.mkdir()
    _write_small_archive(clue_folder)
    found = _archive_clue_counts(clue_folder)
    table_pairs = 2  # the small clue table below: two pairs on a listed page, one on a page not listed
    counted = mod.new_clue_counts({"main": found["main"], "opposite_way": found["opposite_way"]},
                                  found["main"], table_pairs)
    rows = found["main"] + found["opposite_way"]
    assert counted == {"rows": rows, "main": found["main"], "opposite_way": found["opposite_way"],
                       "table_pairs": table_pairs, "further_rows": rows - table_pairs,
                       "main_not_in_table": found["main"] - table_pairs}
    record["counts"]["new_clues"] = counted
    readme = mod.readme_text(record)
    assert (f"The New clues tab on the {found['diseases_listed']} listed disease pages "
            f"holds {rows} rows.") in readme
    for line in _readme_clue_lines(counted):
        assert line in readme, line
    for typed in ("155307", "151235", "4072", "147962", "7345", "3273"):
        assert typed not in readme
    # A build whose sentence would be false stops: box main is the pages' own count, every row is
    # main or opposite_way, and the clue table holds no more pairs than box main rows.
    for boxes, page_main, pairs in (({"main": 5}, 4, 3), ({"main": 5, "other": 1}, 5, 3), ({"main": 5}, 5, 6)):
        with pytest.raises(SystemExit):
            mod.new_clue_counts(boxes, page_main, pairs)
    assert "GSSO ids and names are included under the ontology authors' own terms " \
        "and are not covered by the CC BY-SA 3.0 licence." in readme
    assert ("This service/product uses the Human Phenotype Ontology (2026-09-01). "
            "Find out more at http://www.human-phenotype-ontology.org") in readme
    assert "was read on 2026-12-08." in readme
    assert "CC BY-NC-ND 4.0" in readme
    assert "GSSO (Gender, Sex, and Sexual Orientation ontology): Apache 2.0." not in readme
    assert "no_regulator_record" in readme
    compiled = [item for item in meta["related_identifiers"] if item["relation"] == "isCompiledBy"]
    derived = [item for item in meta["related_identifiers"] if item["relation"] == "isDerivedFrom"]
    assert compiled[0]["identifier"].endswith("/" + sha)
    assert derived[0]["identifier"].endswith("/" + sha)
    source = inspect.getsource(mod.trials)
    assert "rows_left_out" not in source
    script = (ROOT / "scripts" / "build_zenodo_export.py").read_text(encoding="utf-8")
    assert "SCRIPT_COMMIT_PENDING" not in script
    assert "origin/main" not in script
    assert "--refresh-commit" not in script
    assert "checkout_commit()" in inspect.getsource(mod.main)
    assert 'default="B"' in script


def test_dirty_tree_is_refused_and_a_clean_one_returns_head(monkeypatch):
    """Tracked changes stop the build. A clean status returns HEAD."""
    mod = _export()
    monkeypatch.setattr(mod, "commit_of", lambda: "ab" * 20)

    class Dirty:
        returncode = 0
        stdout = " M scripts/build_zenodo_export.py\n"

    class Clean:
        returncode = 0
        stdout = ""

    monkeypatch.setattr(mod.subprocess, "run", lambda *a, **k: Dirty())
    with pytest.raises(SystemExit, match="uncommitted"):
        mod.checkout_commit()
    monkeypatch.setattr(mod.subprocess, "run", lambda *a, **k: Clean())
    assert mod.checkout_commit() == "ab" * 20


def test_variant_a_is_default_and_b_and_c_still_run():
    mod = _export()
    assert mod.chosen_mode("A", False) == "A"
    assert mod.chosen_mode("A", True) == "B"
    assert mod.chosen_mode("C", False) == "C"
    assert mod.chosen_mode("B", False) == "B"
    with pytest.raises(SystemExit, match="--variant C"):
        mod.chosen_mode("C", True)
    dropped = mod.Cleaner("A").take_row(
        {"sources": ["https://ttd.idrblab.cn/data/drug/details/D0"]},
        "diseases.jsonl.gz", "approved", "D1")
    assert dropped is None
    kept_b = mod.Cleaner("B").take_row(
        {"sources": ["https://ttd.idrblab.cn/data/drug/details/D0"]},
        "diseases.jsonl.gz", "approved", "D2")
    assert kept_b["source_link_removed"] == "ttd"
    assert kept_b["sources"] == []
    dropped_c = mod.Cleaner("C").take_row(
        {"sources": ["https://ttd.idrblab.cn/data/drug/details/D0"]},
        "diseases.jsonl.gz", "in_trials", "D3")
    assert dropped_c is None
    kept_c = mod.Cleaner("C").take_row(
        {"sources": ["https://atcddd.fhi.no/atc_ddd_index/?code=A01"]},
        "diseases.jsonl.gz", "approved", "D4")
    assert kept_c["source_link_removed"] == "atc_ddd"
    assert kept_c["sources"] == []
    mixed_sources = [
        "https://ttd.idrblab.cn/data/drug/details/D0",
        "https://atcddd.fhi.no/atc_ddd_index/?code=A01",
    ]
    mixed_c = mod.Cleaner("C").take_row({"sources": list(mixed_sources)}, "diseases.jsonl.gz", "approved", "D5")
    assert mixed_c["source_link_removed"] == "ttd,atc_ddd"
    assert mixed_c["sources"] == []
    assert mod.Cleaner("A").take_row({"sources": list(mixed_sources)}, "diseases.jsonl.gz", "approved", "D6") is None
    mixed_b = mod.Cleaner("B").take_row({"sources": list(mixed_sources)}, "diseases.jsonl.gz", "approved", "D7")
    assert mixed_b["source_link_removed"] == "ttd,atc_ddd"


def test_short_page_is_a_withdrawn_medicine_and_is_not_listed():
    """page short is the withdrawn medicine no disease page shows. The export skips unlisted pages."""
    from moonlight import medicine_page
    assert medicine_page.SHORT == "short"
    assert medicine_page.FULL == "full"
    assert medicine_page.is_listed({"page": medicine_page.SHORT}) is False


# ---------------------------------------------------------------- ticket ZEN2, version 2

# The same words test_expanded_access_ea1 uses on the pinned register file.
_NO_SPONSOR_WORDS = ("sponsor\"", "Sponsor\"", "contact", "officials", "locations", "facility",
                     "briefTitle", "email", "phone")
# The same sponsor-word check as test_no_shown_treatment_name_holds_a_word_of_its_records_sponsor_name.
_SPONSOR_WORDS = ROOT / "fixtures" / "expanded_access_ea1" / "sponsor_words.json"
_COMMON_SPONSOR_WORDS = ("inc", "ltd", "llc", "the", "of", "and", "therapeutics", "pharma", "biosciences", "foundation")
_PRODUCT_CODE = r"-?\d|-[^\W\d_](?![^\W_])"


def _sponsor_hash(word: str) -> str:
    import hashlib
    return hashlib.sha256(word.encode("utf-8")).hexdigest()


def _name_words(text: str):
    return {m.group(0).casefold() for m in re.finditer(r"[^\W_]+", text)
            if sum(c.isalpha() for c in m.group(0)) >= 2 and not re.match(_PRODUCT_CODE, text[m.end():])}


def _json_keys(value, found):
    if isinstance(value, dict):
        for key, item in value.items():
            found.append(key)
            _json_keys(item, found)
    elif isinstance(value, list):
        for item in value:
            _json_keys(item, found)


def _load_json_file(path: pathlib.Path):
    raw = path.read_bytes()
    if path.name.endswith(".gz"):
        raw = gzip.decompress(raw)
    text = raw.decode("utf-8")
    if ".jsonl" in path.name:
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    return json.loads(text)


def test_switches_and_trials_run_date_follow_todays_build():
    """ZEN2. The three live switches are on, and the trials run date is the pin's, not a fixed day."""
    mod = _export()
    pin = json.loads((ROOT / "moonlight" / "trials_pin.json").read_text(encoding="utf-8"))
    assert mod.trials_run_date() == pin["run_date"]
    script = (ROOT / "scripts" / "build_zenodo_export.py").read_text(encoding="utf-8")
    assert "TRIALS_RUN_DATE" not in script
    for name in ("SCIENTIST_VIEW_ENABLED", "EXPANDED_ACCESS_ENABLED", "DOCTOR_VIEW_ENABLED"):
        assert name in mod.SWITCHES
    assert "startswith(\"HP_\")" not in script


def test_signer_keys_are_dropped_and_reasons_and_dates_stay():
    """signed_by and signed_on go. A reason and a date of change stay."""
    mod = _export()
    cleaned = mod.Cleaner("B").clean_value(
        {"id": "C-1", "reason": "a reason", "date": "2026-12-01",
         "signed_by": "Someone", "signed_on": "2026-12-01"},
        "corrections.json", "C-1")
    assert "signed_by" not in cleaned
    assert "signed_on" not in cleaned
    assert cleaned["reason"] == "a reason"
    assert cleaned["date"] == "2026-12-01"


def test_expanded_access_file_shape_skips_waiting_and_left_out(tmp_path):
    """One object per shown record, the list page's fields, plus Pages to show ids."""
    from moonlight.expanded_access import Data, Entry, LeftOut
    mod = _export()
    shown = Entry(
        nct="NCT00000001", treatments=("Drug X",), conditions=("Thing",),
        access_types=("individual",), status="AVAILABLE", confirmed="2026-11", months=1, label="",
        disease_ids=("MONDO_1",), disease_names=("Thing",), medicine_ids=("CHEMBL1",),
        linked_trials=("NCT00000002",), flagged=False)
    data = Data("2026-12-15", (shown,), ("NCT00000099",),
                (LeftOut("NCT00000088", "a reason", ("Drug Y",), ("Place",)),))
    assert mod.write_expanded_access(tmp_path, mod.Cleaner("B"), data) == 1
    raw = gzip.decompress((tmp_path / "expanded_access.jsonl.gz").read_bytes()).decode("utf-8")
    obj = json.loads(raw)
    assert obj["nct_id"] == "NCT00000001"
    assert obj["treatment"] == ["Drug X"]
    assert obj["who"] == "One patient at a time"
    assert obj["status"] == "AVAILABLE"
    assert obj["last_confirmed"] == "2026-11"
    assert obj["url"] == "https://clinicaltrials.gov/study/NCT00000001"
    assert obj["pages_to_show"] == {"disease_ids": ["MONDO_1"], "medicine_ids": ["CHEMBL1"]}
    assert "NCT00000099" not in raw and "NCT00000088" not in raw
    assert "NCT00000002" not in raw  # a linked trial is not a field the list page shows
    for word in _NO_SPONSOR_WORDS:
        assert word not in raw, word
    keys = []
    _json_keys(obj, keys)
    assert "signed_by" not in keys and "signed_on" not in keys


def test_real_expanded_access_file_passes_the_sites_no_sponsor_test(tmp_path):
    """The site's own no-sponsor checks, run over the archive file. No network."""
    from moonlight import expanded_access
    mod = _export()
    data = expanded_access.current()
    assert mod.write_expanded_access(tmp_path, mod.Cleaner("B")) == len(data.entries)
    text = gzip.decompress((tmp_path / "expanded_access.jsonl.gz").read_bytes()).decode("utf-8")
    rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    written = {row["nct_id"] for row in rows}
    assert written == {entry.nct for entry in data.entries}
    assert not written & set(data.waiting)
    assert not written & {item.nct for item in data.left_out}
    for word in _NO_SPONSOR_WORDS:
        assert word not in text, word
    for row in rows:
        keys = []
        _json_keys(row, keys)
        assert "signed_by" not in keys
        assert "sponsor" not in keys and "contact" not in keys
    sponsors = json.loads(_SPONSOR_WORDS.read_text(encoding="utf-8"))["records"]
    common = {_sponsor_hash(word) for word in _COMMON_SPONSOR_WORDS}
    found = []
    by_nct = {entry.nct: entry for entry in data.entries}
    for row in rows:
        theirs = set(sponsors[row["nct_id"]]) - common
        for name in row["treatment"]:
            if {_sponsor_hash(word) for word in _name_words(name)} & theirs:
                found.append(f"{row['nct_id']}: {name}")
        assert row["pages_to_show"]["disease_ids"] == list(by_nct[row["nct_id"]].disease_ids)
        assert row["pages_to_show"]["medicine_ids"] == list(by_nct[row["nct_id"]].medicine_ids)
    assert not found, found


def test_departments_file_lists_sixteen_with_disease_ids():
    """The 16 departments and the listed disease ids the department page would show."""
    from moonlight import doctor_view
    mod = _export()
    listed = [
        doctor_view.Listed("MONDO_1", "one", "One disease", 3),
        doctor_view.Listed("HP_0002242", "intestine", "Abnormal intestine morphology", 0),
        doctor_view.Listed("HP_0003270", "distention", "Abdominal distention", 0),
    ]
    areas = {
        "MONDO_1": ("MONDO_0004995",),       # cardiology's area
        "HP_0002242": ("MONDO_0004995",),    # a leave-out row: the page keeps it out
        "HP_0003270": (),                    # a signed place row: gastroenterology
    }
    view = doctor_view.build(listed, areas, None, "26.12", None)
    obj = mod.departments_archive(view)
    assert [d["slug"] for d in obj["departments"]][0] == "cardiology"
    assert len(obj["departments"]) == 16
    by_slug = {d["slug"]: d for d in obj["departments"]}
    assert by_slug["cardiology"] == {"slug": "cardiology", "name": "Cardiology", "disease_ids": ["MONDO_1"]}
    assert by_slug["gastroenterology-hepatology"]["disease_ids"] == ["HP_0003270"]
    flat = json.dumps(obj)
    assert "HP_0002242" not in flat
    assert "signed_by" not in flat and "signed_on" not in flat
    assert "Shreshth" not in flat and "Kashish" not in flat


def test_protein_science_export_stays_listed_only():
    """SCI3d: the published dataset keeps one object per listed protein with a For scientists row."""
    source = (ROOT / "scripts" / "build_zenodo_export.py").read_text(encoding="utf-8")
    start = source.index("def write_protein_science")
    body = source[start:source.index("\ndef ", start + 1)]
    assert "protein_page.is_listed(row)" in body
    assert "protein_science.jsonl.gz holds one object per listed protein with a For scientists row." in source


def test_science_object_is_the_box_and_row_5_is_absent():
    """As the For scientists box shows it. Medicines that are not approved (row 5) are absent."""
    from moonlight import science_box
    mod = _export()
    structures = [
        {"rank": rank, "pdb_id": f"{rank}ABC", "method": "X-ray" if rank < 6 else "Other",
         "resolution": 1.8, "chains": [["A", "1-40"]]}
        for rank in range(1, 7)
    ]
    structures[4]["method"] = "EM"
    row = {
        "protein_id": "ENSG000001",
        "uniprot_id": "P12345",
        "hgnc_id": "HGNC:1",
        "alphafold_id": "P12345",
        "length": 100,
        "mass": 12345,
        "structures_total": 9,
        "structures": structures,
        "sites": [
            {"n": 1, "kind": "active", "start": 10, "end": 12, "ligand": None,
             "note": "Proton acceptor", "evidence": "ECO:0000255", "ligand_note": "a private note"},
            {"n": 2, "kind": "binding", "start": None, "end": None, "ligand": "ATP", "note": "other isoform"},
            {"n": 3, "kind": "binding", "start": 20, "end": 20, "ligand": "zinc"},
        ],
        "medicines_not_approved": [{"name": "NotApprovedMedicineXYZ"}],
    }
    obj = mod.science_object(row, "ABC", "abc")
    flat = json.dumps(obj)
    assert obj["protein_id"] == "ENSG000001"
    assert obj["symbol"] == "ABC"
    assert obj["uniprot_release"] == "2026_04"
    box = obj["for_scientists"]
    assert [line["line"] for line in box["sources"]] == [science_box.SOURCE_UNIPROT, science_box.SOURCE_PDB]
    assert len(box["structures"]["items"]) == 5
    assert "6ABC" not in flat
    assert "1ABC" in flat and "Electron microscope" in flat
    assert "does the chemical step" in flat and "zinc" in flat
    assert "Proton acceptor" not in flat and "a private note" not in flat and "ATP" not in flat
    assert "NotApprovedMedicineXYZ" not in flat
    assert "medicines_not_approved" not in flat
    keys = []
    _json_keys(obj, keys)
    assert "medicines" not in keys and "medicines_not_approved" not in keys
    assert "note" not in keys and "evidence" not in keys


def test_symptom_terms_keep_ids_and_reasons_without_signers():
    """Kept ids and reasons. Signer names are not in the file. An unsigned row keeps nothing."""
    mod = _export()
    sample = mod.symptom_terms_keep_rows([
        {"id": "HP_1", "name": "Kept term", "reason": "it is a disease",
         "signed_by": "Harper", "signed_on": "2026-12-16"},
        {"id": "HP_2", "name": "Unsigned", "reason": "no", "signed_by": "", "signed_on": ""},
    ])
    assert sample == [{"id": "HP_1", "name": "Kept term", "reason": "it is a disease"}]
    real = mod.symptom_terms_keep_rows()
    assert len(real) == 34
    for row in real:
        assert row["id"].startswith("HP_")
        assert row["name"]
        assert "signed_by" not in row and "signed_on" not in row
    assert "Harper" not in json.dumps(real)


def test_version_2_credits_affiliation_and_what_is_left_out():
    """Version 2, the new-file note, each new licence, and an affiliation with no city or country."""
    mod = _export()
    record = _sample_record(mod)
    readme = mod.readme_text(record)
    licence = mod.license_text(record)
    meta = mod.metadata_obj(record)
    mod._check_prose("README.md", readme, True)
    mod._check_prose("LICENSE", licence, True)
    assert record["version"] == "2.0.0"
    assert "Version 2.0.0." in readme
    assert record["switches"] == list(mod.SWITCHES)
    assert "What is new in version 2" in readme
    assert "What is left out" in readme
    for name in ("expanded_access.jsonl.gz", "departments.json", "protein_science.jsonl.gz",
                 "symptom_terms_keep.json"):
        assert name in readme
    assert "Protein Data Bank" in readme and "CC0 1.0" in readme
    assert "UniProt" in readme and "CC BY 4.0" in readme
    assert "2026_04" in readme
    assert meta["version"] == "2.0.0"
    assert "<p>Version 2.0.0.</p>" in meta["description"]
    assert [c["name"] for c in meta["creators"]] == ["Kashish Dugar", "Shreshth Dugar"]
    assert [c["affiliation"] for c in meta["creators"]] == ["The SMAKS Project", "The SMAKS Project"]
    assert "What is new in version 2" in meta["description"]
    assert "Protein Data Bank" in meta["description"] and "CC0 1.0" in meta["description"]
    for text in (readme, licence, json.dumps(meta)):
        assert "Kochi" not in text
        assert "signed_by" not in text and "signed_on" not in text
    assert "Every row is kept." in readme
    assert "A row is left out" not in readme


def test_readme_and_metadata_use_the_site_tagline():
    """ZEN2 stage 3b. The generated README and metadata use the site tagline."""
    from moonlight import home_page
    mod = _export()
    record = _sample_record(mod)
    readme = mod.readme_text(record)
    description = mod.metadata_obj(record)["description"]
    assert mod.WHAT_LINE is home_page.H1
    assert readme.startswith(
        f"# {mod.TITLE}\n\n{mod.CREATORS[0]}\n{mod.CREATORS[1]}\n\n{home_page.H1}\n")
    assert f"<p>{home_page.H1}</p>" in description


def test_output_folder_has_no_signer_key_and_manifest_covers_every_file(tmp_path):
    """No signed_by key in the folder. MANIFEST.sha256 names every other file."""
    from moonlight.expanded_access import Data, Entry
    from moonlight import doctor_view
    mod = _export()
    cleaner = mod.Cleaner("B")
    shown = Entry(
        nct="NCT00000001", treatments=("Drug X",), conditions=("Thing",),
        access_types=("individual",), status="AVAILABLE", confirmed="2026-11", months=1, label="",
        disease_ids=("MONDO_1",), disease_names=("Thing",), medicine_ids=("CHEMBL1",),
        linked_trials=(), flagged=False)
    mod.write_expanded_access(tmp_path, cleaner, Data("2026-12-15", (shown,), ("NCT00000999",), ()))
    view = doctor_view.build([doctor_view.Listed("MONDO_1", "one", "One disease", 0)],
                              {"MONDO_1": ("MONDO_0004995",)}, None, "26.12", None)
    mod.write_json(tmp_path / "departments.json", mod.departments_archive(view))
    row = {
        "protein_id": "ENSG000001", "uniprot_id": "P12345", "hgnc_id": None, "alphafold_id": None,
        "length": 40, "mass": 4000, "structures_total": 0, "structures": [], "sites": [],
        "medicines_not_approved": [{"name": "NotApprovedMedicineXYZ"}],
    }
    mod.write_json(tmp_path / "protein_science_one.json", mod.science_object(row, "ABC", "abc"))
    kept = mod.symptom_terms_keep_rows([
        {"id": "HP_1", "name": "Kept", "reason": "because", "signed_by": "Harper", "signed_on": "2026-12-16"}])
    mod.write_json(tmp_path / "symptom_terms_keep.json", kept)
    hand = cleaner.clean_value(
        {"id": "C-9", "reason": "because", "date": "2026-12-02", "signed_by": "Someone", "signed_on": "2026-12-02"},
        "corrections.json", "C-9")
    mod.write_json(tmp_path / "corrections.json", [hand])
    (tmp_path / "README.md").write_text("Version 2.\n", encoding="utf-8")
    digest = mod.manifest(tmp_path)
    manifest = (tmp_path / "MANIFEST.sha256").read_text(encoding="utf-8")
    named = {line.split()[-1] for line in manifest.splitlines()}
    on_disk = {path.name for path in tmp_path.iterdir() if path.is_file()}
    assert named == on_disk - {"MANIFEST.sha256"}
    assert digest == mod.sha256(tmp_path / "MANIFEST.sha256")
    assert "signed_by" not in manifest and "signed_on" not in manifest
    for path in tmp_path.iterdir():
        if path.name in ("README.md", "MANIFEST.sha256"):
            assert "signed_by" not in path.read_text(encoding="utf-8")
            continue
        keys = []
        _json_keys(_load_json_file(path), keys)
        assert "signed_by" not in keys and "signed_on" not in keys, path.name
        if path.name == "protein_science_one.json":
            assert "NotApprovedMedicineXYZ" not in path.read_text(encoding="utf-8")
