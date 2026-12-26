"""Ticket INT6 (MAIN 18, 26 Dec 2026). ClinGen's gene dosage rulings, on a disease page and in the science box.

ClinGen's experts rule whether losing one copy of a gene, or gaining one, causes a disease. This shows that ruling and
nothing else: never which way a medicine should push a protein, never an order of medicines. The words are signed by
Shreshth, 26 Dec 2026 (words.json, logs L38 to L43), who gave the written yes the V2.0 freeze needs the same day.

The data is moonlight/clingen_dosage.json, made by scripts/build_clingen_dosage.py from ClinGen's daily file (CC0 1.0)
and committed. No outside call.

Which page: a disease page whose id is exactly the MONDO id ClinGen names, and the protein page whose symbol is exactly
ClinGen's gene symbol. Never a broader or a narrower disease. A protein page with no "For scientists" box shows nothing,
and so does a ruling whose disease has no page here, since there is then no name to write.

Which scores: 3 and 2. 1 is "little evidence", 30 is a disease that needs both copies lost and 40 is "unlikely"; each
would read as more than it means, or as its opposite, so they and 0 are never shown.

A gene on the X chromosome gets one more sentence under its lines, because a male has a single copy of it.

OFF unless CLINGEN_DOSAGE_ENABLED is 1, true, on or yes. Off, every page is byte for byte what it was.
"""

import functools
import html
import json
import os
import pathlib
from typing import Callable, Dict, List, Sequence

SETTING = "CLINGEN_DOSAGE_ENABLED"
DATA_FILE = pathlib.Path(__file__).with_name("clingen_dosage.json")
SHOWN = frozenset({3, 2})

# signed Shreshth 2026-12-26.
TITLE = "Gene dosage (ClinGen)"
LOSS = "ClinGen on losing one copy of {gene} in {disease}: {wording}."
GAIN = "ClinGen on gaining a copy of {gene} in {disease}: {wording}."
ON_X = "{gene} is on the X chromosome, so males have only one copy."
CREDIT = ("Gene Dosage Sensitivity classification obtained from the Clinical Genome Resource ({site}), "
          "accessed {date}.")
SITE = "www.clinicalgenome.org"


def enabled() -> bool:
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


@functools.lru_cache(maxsize=1)
def _document() -> dict:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=1)
def _shown() -> Dict[str, Dict[str, List[dict]]]:
    """The rows with a score in SHOWN, by exact disease id and by exact gene symbol, in the file's order: genes A to Z,
    losing a copy before gaining one."""
    found: Dict[str, Dict[str, List[dict]]] = {"disease_id": {}, "gene": {}}
    for row in _document()["rows"]:
        if row["score"] in SHOWN:
            for key, rows in found.items():
                rows.setdefault(row[key], []).append(row)
    return found


def for_disease(disease_id: str) -> Sequence[dict]:
    return _shown()["disease_id"].get(disease_id, ()) if enabled() else ()


def for_gene(symbol: str) -> Sequence[dict]:
    return _shown()["gene"].get(symbol, ()) if enabled() else ()


def line(row: dict, disease_name: str) -> str:
    return (LOSS if row["kind"] == "loss" else GAIN).format(gene=row["gene"], disease=disease_name, wording=row["wording"])


def _credit() -> str:
    from moonlight.disease_page import short_day  # imported late: disease_page imports this module
    site = f'<a href="https://{SITE}" rel="noopener">{SITE}</a>'
    return html.escape(CREDIT).format(site=site, date=short_day(_document()["file_date"]))


def _link(row: dict, inside: str, kind: str = "") -> str:
    return f'<a{kind} href="{html.escape(row["report"], quote=True)}" rel="noopener">{inside}</a>'


def _items(rows: Sequence[dict], opener: str, note: str, link: Callable[[dict], str]) -> str:
    """One list item a line. An X gene's sentence goes once, under the last of that gene's lines."""
    out = []
    for place, row in enumerate(rows):
        last = place + 1 == len(rows) or rows[place + 1]["gene"] != row["gene"]
        said = (f'<p class="{note}">{html.escape(ON_X.format(gene=row["gene"]))}</p>'
                if last and row["chromosome"] == "X" else "")
        out.append(f"{opener}{link(row)}{said}</li>")
    return "".join(out)


def disease_section(disease_id: str, disease_name: str) -> str:
    """The disease page's group, in the trial rows' own frame (INT1's); "" with the switch off or no line."""
    rows = for_disease(disease_id)
    if not rows:
        return ""
    items = _items(rows, "<li>", "fine muted", lambda row: _link(
        row, f'<span class="sr1"><span class="nct">{html.escape(line(row, disease_name))}</span></span>',
        ' class="study-row"'))
    return (f'<section class="section" id="gene-dosage" aria-labelledby="gene-dosage-title">'
            f'<h2 id="gene-dosage-title">{html.escape(TITLE)}</h2><ul class="studies">{items}</ul>'
            f'<p class="fine muted">{_credit()}</p></section>')


def science_part(symbol: str, names_of: Callable[[List[str]], Dict[str, str]]) -> str:
    """The science box's part, in the box's own classes. names_of gives the stored name of each disease with a page."""
    rows = for_gene(symbol)
    names = names_of([row["disease_id"] for row in rows]) if rows else {}
    items = _items([row for row in rows if names.get(row["disease_id"])], '<li class="sci-pdb">', "sci-line",
                   lambda row: _link(row, html.escape(line(row, names[row["disease_id"]]))))
    if not items:
        return ""
    return (f'<section class="sci-part" aria-labelledby="sci-dosage-h"><h3 id="sci-dosage-h">{html.escape(TITLE)}</h3>'
            f'<ul class="sci-list">{items}</ul><p class="sci-src">{_credit()}</p></section>')
