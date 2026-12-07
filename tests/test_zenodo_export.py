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
5. any TTD link, preview address (run.app / preview), agent id (a UUID), key-like string, or
   batch-run trace.

    ZEN1_ARCHIVE=/workspace/zen1/release python -m pytest tests/test_zenodo_export.py -q

Skipped when ZEN1_ARCHIVE is not set (the archive is not in git).
"""

import gzip
import json
import os
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
ARCHIVE = os.environ.get("ZEN1_ARCHIVE")
pytestmark = pytest.mark.skipif(not ARCHIVE, reason="ZEN1_ARCHIVE not set")
MAX_TEXT = 300
FORBIDDEN = {
    "TTD link": re.compile(r"idrblab", re.I),
    "preview address": re.compile(r"\.run\.app|preview[-.]", re.I),
    "agent id (UUID)": re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I),
    "key-like string": re.compile(r"AIza[0-9A-Za-z_\-]{20,}|\bsk-[A-Za-z0-9]{20,}|\bghp_[A-Za-z0-9]{20,}|xox[bap]-"),
    "batch-run trace": re.compile(r"\bbatch_[a-z0-9]{8,}|msgbatch|\bLF[0-4]\b|lf0_labels|cards_all\.jsonl", re.I),
}


URL_CHECKS = ("TTD link", "preview address")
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
        for n in notes:
            if n in haystack:
                hits.append(f"{path.name}: label sentence {n[:60]!r}")
        for s in repo_sentences:
            if s in haystack:
                hits.append(f"{path.name}: repo label text {s[:60]!r}")
    assert not hits, f"{len(hits)} hits:\n" + "\n".join(hits[:50])


def _prose(path: pathlib.Path) -> str:
    """Plain text of a prose file: the values of zenodo_metadata.json with tags taken out."""
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        text = "\n".join(re.sub(r"</p>", "\n", s) for s in _strings(json.loads(text)))
        text = re.sub(r"<[^>]+>", "", text)
    return text


def test_prose_sentences_and_banned_words():
    hits = []
    for name in PROSE:
        text = _prose(pathlib.Path(ARCHIVE) / name)
        for sentence in re.split(r"(?<=[.!?])\s+|\n+|\|", text):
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
