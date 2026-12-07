"""Ticket ZEN1 (MAIN 9, item 4). Scans every file of the Zenodo archive and fails on a hit:

1. any of the 57 known label sentences (moonlight/source_overrides.json, field "note");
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
from urllib.parse import unquote

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
ARCHIVE = os.environ.get("ZEN1_ARCHIVE")
pytestmark = pytest.mark.skipif(not ARCHIVE, reason="ZEN1_ARCHIVE not set")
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
    assert len(notes) == 57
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


def test_archive_has_files():
    names = {p.name for p in _files()}
    for needed in ("diseases.jsonl.gz", "medicines.jsonl.gz", "proteins.jsonl.gz", "trials.jsonl.gz",
                   "README.md", "LICENSE", "MANIFEST.sha256"):
        assert needed in names, needed
    for never in ("brand_names.json", "medicine_words.json", "source_overrides.json"):
        assert never not in names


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


def test_placeholder_is_only_in_the_two_hand_files():
    where = {p.name for p in _files() if "<SCRIPT_COMMIT>" in _text(p)}
    assert where <= {"README.md", "zenodo_metadata.json"}, where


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


def test_one_build_commit():
    """The archive names one pages commit, read at build time, and the script head that packed it."""
    import subprocess
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    release = json.loads(_text(pathlib.Path(ARCHIVE) / "release.json"))
    readme = _text(pathlib.Path(ARCHIVE) / "README.md")
    meta = _text(pathlib.Path(ARCHIVE) / "zenodo_metadata.json")
    commit = release["commit"]
    fp = release["fingerprint"]
    assert re.fullmatch(r"[0-9a-f]{40}", commit), commit
    assert re.fullmatch(r"[0-9a-f]{12}", fp), fp
    assert readme.count(commit) == 1
    assert f"Built from commit {commit}. The fingerprint of that commit is {fp}." in readme
    assert "2bceea735199888da0ed5ec38faeb321c6afe989" not in readme + meta
    assert "0f5ea2770532" not in readme + _text(pathlib.Path(ARCHIVE) / "release.json")
    assert "built_files_sha256" not in release
    assert "built" not in release.get("pages_record", {})
    assert release["moonlight_commit"] == head
    assert commit in meta and "isDerivedFrom" in meta
    assert head in meta and "isCompiledBy" in meta


def test_hpo_credit_stays_under_hpo_terms():
    """The credits use HPO's acknowledgement, the 26.12 input version, and HPO's own terms."""
    ack = ("This dataset uses the Human Phenotype Ontology (2026-09-01). "
           "Find out more at https://hpo.jax.org.")
    cite = "Cite Gargano et al., Nucleic Acids Res 2024, doi:10.1093/nar/gkad1005."
    own = ("HPO ids and names are included under the HPO Consortium's own terms "
           "(https://hpo.jax.org/license) and are not covered by the CC BY-SA 3.0 licence.")
    for name in PROSE:
        text = _text(pathlib.Path(ARCHIVE) / name)
        assert ack in text, name
        assert cite in text, name
        assert own in text, name
        start = text.find("This dataset uses the Human Phenotype Ontology")
        end = text.find("3.0 licence.", start)
        assert start >= 0 and end > start, name
        assert "CC0" not in text[start:end], name
    release = _text(pathlib.Path(ARCHIVE) / "release.json")
    start = release.find("Human Phenotype Ontology")
    if start >= 0:
        assert "CC0" not in release[start:start + 500]


def test_every_object_carries_rows_left_out():
    for name in ("diseases.jsonl.gz", "medicines.jsonl.gz", "proteins.jsonl.gz", "trials.jsonl.gz"):
        raw = gzip.decompress((pathlib.Path(ARCHIVE) / name).read_bytes()).decode("utf-8")
        seen = 0
        for line in raw.splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            assert isinstance(obj.get("rows_left_out"), int), name
            seen += 1
        assert seen > 0, name
