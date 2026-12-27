"""Ticket INT9 (MAIN 18, 27 Dec 2026). ClinGen's gene and disease validity, on a disease page and in the science box.

ClinGen's experts rate how good the evidence is that one gene causes one disease. This shows that rating and nothing
else: never which way a medicine should push a protein, never an order of medicines, never a reading of what the rating
means for a person. Shreshth gave the written yes the V2.0 freeze needs on 27 Dec 2026 (DECISIONS.md).

The words below are UNSIGNED: Kashish signs them before the switch goes on. They are not in moonlight/words.json and
this module is not in test_words_words1.py's list for the same reason; when she signs, both get the rows, as INT6 has.

The data is moonlight/clingen_validity.json, made by scripts/build_clingen_validity.py from ClinGen's gene-disease
validity download (CC0 1.0) and committed. No outside call.

Which page: a disease page whose id is exactly the MONDO id ClinGen names, and the protein page whose symbol is exactly
ClinGen's gene symbol. Never a broader or a narrower disease. A protein page with no "For scientists" box shows
nothing, and so does a record whose disease has no page here, since there is then no name to write (as INT6).

Which ratings: Definitive, Strong, Moderate and Limited each say how good the evidence is; Disputed and Refuted say
ClinGen doubts it, each in its own sentence. "No Known Disease Relationship" draws nothing: there is no link to show.

The mode of inheritance is drawn under the line when ClinGen curated one. The builder writes ClinGen's two-letter code
out in ClinGen's own words, and "Undetermined" keeps no mode, so no line.

OFF unless CLINGEN_VALIDITY_ENABLED is 1, true, on or yes. Off, every page is byte for byte what it was. It does not
read CLINGEN_DOSAGE_ENABLED and is not read by it: either switch works on its own.
"""

import functools
import html
import json
import os
import pathlib
from typing import Callable, Dict, List, Sequence

SETTING = "CLINGEN_VALIDITY_ENABLED"
DATA_FILE = pathlib.Path(__file__).with_name("clingen_validity.json")
# ClinGen's seven classifications, most evidence first. The builder reads this order; DRAWN says which draw a line.
EVIDENCE = ("Definitive", "Strong", "Moderate", "Limited", "Disputed", "Refuted", "No Known Disease Relationship")
RATED = EVIDENCE[:4]
DRAWN = frozenset(EVIDENCE[:6])

# UNSIGNED: Kashish signs these before CLINGEN_VALIDITY_ENABLED goes on.
TITLE = "Gene and disease link (ClinGen)"
LINE = "ClinGen rates the evidence that {gene} causes {disease} as {classification}."
DISPUTED = "ClinGen says the evidence that {gene} causes {disease} is disputed."
REFUTED = "ClinGen says the evidence does not support {gene} causing {disease}."
INHERITED = "Inherited as: {mode}."
RECORD = "ClinGen's record"
CREDIT = ("Gene-Disease Validity classification obtained from the Clinical Genome Resource ({site}), "
          "accessed {date}.")
GUIDE_WHAT = "Gene and disease validity"
SITE = "www.clinicalgenome.org"


def enabled() -> bool:
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


@functools.lru_cache(maxsize=1)
def _document() -> dict:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=1)
def _shown() -> Dict[str, Dict[str, List[dict]]]:
    """The records with a classification in DRAWN, by exact disease id and by exact gene symbol, in the file's order:
    genes A to Z, and within a gene its diseases by id."""
    found: Dict[str, Dict[str, List[dict]]] = {"disease_id": {}, "gene": {}}
    for row in _document()["rows"]:
        if row["classification"] in DRAWN:
            for key, rows in found.items():
                rows.setdefault(row[key], []).append(row)
    return found


def for_disease(disease_id: str) -> Sequence[dict]:
    return _shown()["disease_id"].get(disease_id, ()) if enabled() else ()


def for_gene(symbol: str) -> Sequence[dict]:
    return _shown()["gene"].get(symbol, ()) if enabled() else ()


def line(row: dict, disease_name: str) -> str:
    """The one sentence for this record. Disputed and Refuted have their own; the rest name ClinGen's rating."""
    said = row["classification"]
    if said == "Disputed":
        return DISPUTED.format(gene=row["gene"], disease=disease_name)
    if said == "Refuted":
        return REFUTED.format(gene=row["gene"], disease=disease_name)
    return LINE.format(gene=row["gene"], disease=disease_name, classification=said.lower())


def inherited(row: dict) -> str:
    """"Inherited as: ...", or "" where ClinGen curated no mode."""
    return INHERITED.format(mode=row["mode"]) if row["mode"] else ""


def _credit() -> str:
    from moonlight.disease_page import short_day  # imported late: disease_page imports this module
    site = f'<a href="https://{SITE}" rel="noopener">{SITE}</a>'
    return html.escape(CREDIT).format(site=site, date=short_day(_document()["file_date"]))


def _link(row: dict, kind: str) -> str:
    kind = f' class="{kind}"' if kind else ""
    return f'<a{kind} href="{html.escape(row["report"], quote=True)}" rel="noopener">{html.escape(RECORD)}</a>'


def _items(rows: Sequence[dict], name_of: Callable[[dict], str], opener: str, note: str, link: str) -> str:
    """One list item a record: the sentence, the mode of inheritance under it, then the link to the record."""
    out = []
    for row in rows:
        mode = inherited(row)
        said = f'<p class="{note}">{html.escape(mode)}</p>' if mode else ""
        out.append(f"{opener}{html.escape(line(row, name_of(row)))}{said}{_link(row, link)}</li>")
    return "".join(out)


def disease_section(disease_id: str, disease_name: str) -> str:
    """The disease page's group, in the gene dosage group's own frame; "" with the switch off or no line.
    One line a gene: the file keeps one record for one gene and one disease."""
    rows = for_disease(disease_id)
    if not rows:
        return ""
    items = _items(rows, lambda _row: disease_name, "<li>", "fine muted", "all-studies")
    return (f'<section class="section" id="gene-validity" aria-labelledby="gene-validity-title">'
            f'<h2 id="gene-validity-title">{html.escape(TITLE)}</h2><ul class="studies">{items}</ul>'
            f'<p class="fine muted">{_credit()}</p></section>')


def science_part(symbol: str, names_of: Callable[[List[str]], Dict[str, str]]) -> str:
    """The science box's part, in the box's own classes, one line a disease. names_of gives the stored name of each
    disease with a page; a disease with no page here has no name, so no line."""
    rows = for_gene(symbol)
    names = names_of([row["disease_id"] for row in rows]) if rows else {}
    kept = [row for row in rows if names.get(row["disease_id"])]
    items = _items(kept, lambda row: names[row["disease_id"]], '<li class="sci-pdb">', "sci-line", "")
    if not items:
        return ""
    return (f'<section class="sci-part" aria-labelledby="sci-validity-h">'
            f'<h3 id="sci-validity-h">{html.escape(TITLE)}</h3>'
            f'<ul class="sci-list">{items}</ul><p class="sci-src">{_credit()}</p></section>')
