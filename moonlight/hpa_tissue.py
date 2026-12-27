"""Ticket INT10 (MAIN 18, 27 Dec 2026). Where a protein is found in the body, in the science box.

The Human Protein Atlas measures how much RNA for a gene it finds in each of 40 healthy adult tissues. This shows the
five tissues where it finds the most, and nothing else: no disease, no medicine, no direction a medicine should push.
RNA is not protein, and the panel says so in its own small print. Shreshth gave the written yes the V2.0 freeze needs
on 27 Dec 2026 (DECISIONS.md).

The words below are UNSIGNED: Kashish signs them before the switch goes on. They are not in moonlight/words.json and
this module is not in test_words_words1.py's list for the same reason; when she signs, both get the rows, as INT6 has.

The data is moonlight/hpa_tissue.json, made by scripts/build_hpa_tissue.py from the Atlas's own RNA tissue file,
rna_tissue_hpa.tsv.zip (CC BY 4.0), and committed. Never the consensus file, which blends in another project's data
under different terms. No outside call.

Which page: a protein page whose Ensembl gene id is exactly the Atlas's, and only inside SCI1c's "For scientists" box,
after INT6's and INT9's ClinGen parts. A protein page with no box shows nothing.

What it draws, from the gene's five highest nTPM figures, highest first:
  at or above 100   high
  10 to under 100   medium
  1 to under 10     low
  under 1           not listed at all
Where the highest is at least four times the second, one more line says the gene is found mostly there. Where no
tissue reaches 1, the panel says the Atlas does not detect it and draws no list. Tissue names are the Atlas's own.

OFF unless HPA_TISSUE_ENABLED is 1, true, on or yes. Off, every page is byte for byte what it was.
"""

import functools
import html
import json
import os
import pathlib
from typing import Dict, List, Optional, Tuple

SETTING = "HPA_TISSUE_ENABLED"
DATA_FILE = pathlib.Path(__file__).with_name("hpa_tissue.json")
SHOWN = 5          # at most five tissues, the number the builder keeps
MOSTLY_TIMES = 4   # the highest at least this many times the second
# The Atlas's own nTPM bands, highest first. A figure under the last one is not listed.
LEVELS = (("high", 100.0), ("medium", 10.0), ("low", 1.0))

# UNSIGNED: Kashish signs these before HPA_TISSUE_ENABLED goes on.
TITLE = "Where it is found in the body (Human Protein Atlas)"
LEAD = "RNA for {gene} is highest in:"
ITEM = "{tissue}: {level}"
MOSTLY = "It is found mostly in {tissue}."
NOT_DETECTED = "The Human Protein Atlas does not detect RNA for {gene} in the tissues it measured."
SMALL_PRINT = ("RNA levels in healthy adult tissue. They show where the gene is switched on, not "
               "how much protein is made.")
LINK = "See {gene} on the Human Protein Atlas"
CREDIT = "Human Protein Atlas, version {version}, proteinatlas.org. CC BY 4.0."
GUIDE_WHAT = "Where a protein is found in the body"
# The Guide's row carries the citation the Atlas asks for: a primary publication and its own address (read on
# 27 Dec 2026 at proteinatlas.org/about/licence).
GUIDE_CREDIT = ("{credit} Data available from v{major}.proteinatlas.org. Uhl\u00e9n M et al., Tissue-based map of "
                "the human proteome. Science (2015). DOI: 10.1126/science.1260419.")


def enabled() -> bool:
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


@functools.lru_cache(maxsize=1)
def _document() -> dict:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=1)
def _by_id() -> Dict[str, dict]:
    return {row["id"]: row for row in _document()["rows"]}


def version() -> str:
    """The Atlas release the file is from, "26.0"."""
    return str(_document()["version"])


def row_for(protein_id: str) -> Optional[dict]:
    """The Atlas's row for this exact Ensembl gene id, or None (switch off, or a gene it does not name)."""
    return _by_id().get(protein_id) if enabled() else None


def level(ntpm: float) -> str:
    """The Atlas's band for one nTPM figure, or "" for a figure under the lowest band."""
    for name, floor in LEVELS:
        if ntpm >= floor:
            return name
    return ""


def tissues_of(row: dict) -> List[Tuple[str, str]]:
    """(tissue, level) for the tissues the panel lists, highest first; empty where none reaches the lowest band."""
    return [(tissue, level(ntpm)) for tissue, ntpm in row["tissues"] if level(ntpm)]


def mostly_in(row: dict) -> str:
    """The tissue the gene is found mostly in, or "": the highest at least MOSTLY_TIMES the second."""
    found = row["tissues"]
    if len(found) < 2 or not level(found[0][1]) or found[0][1] < MOSTLY_TIMES * found[1][1]:
        return ""
    return found[0][0]


def _credit() -> str:
    return CREDIT.format(version=version())


def guide_source() -> Tuple[str, str, str]:
    """The Guide's Sources row: the panel's credit and the citation the Atlas asks for."""
    return ("Human Protein Atlas", GUIDE_WHAT,
            GUIDE_CREDIT.format(credit=_credit(), major=version().split(".")[0]))


def science_part(protein_id: str, symbol: str) -> str:
    """The science box's part, in the box's own classes; "" with the switch off or a gene the Atlas does not name."""
    row = row_for(protein_id)
    if not row:
        return ""
    found = tissues_of(row)
    if found:
        items = "".join(f'<li class="sci-pdb">{html.escape(ITEM.format(tissue=tissue, level=said))}</li>'
                        for tissue, said in found)
        said = (f'<p class="sci-line">{html.escape(LEAD.format(gene=symbol))}</p>'
                f'<ul class="sci-list">{items}</ul>')
        mostly = mostly_in(row)
        if mostly:
            said += f'<p class="sci-line">{html.escape(MOSTLY.format(tissue=mostly))}</p>'
    else:
        said = f'<p class="sci-line">{html.escape(NOT_DETECTED.format(gene=symbol))}</p>'
    link = (f'<p class="sci-all"><a href="{html.escape(row["page"], quote=True)}" rel="noopener">'
            f'{html.escape(LINK.format(gene=symbol))}</a></p>')
    return (f'<section class="sci-part" aria-labelledby="sci-tissue-h">'
            f'<h3 id="sci-tissue-h">{html.escape(TITLE)}</h3>{said}'
            f'<p class="sci-line">{html.escape(SMALL_PRINT)}</p>{link}'
            f'<p class="sci-src">{html.escape(_credit())}</p></section>')
