"""Ticket CHEM1. The medicine page's chemical codes: SMILES and InChIKey, in their own labelled block.

Nothing here is live: the medicine page is behind MEDICINE_PAGES_ENABLED, and every word below
(moonlight/chem_words.json, M42 to M45) is UNSIGNED until Kashish signs it.

The block sits under the molecule drawing, and only where the drawing is: a medicine with no
drawing (a large biologic, a molecule DR1 skipped, one with no SMILES) shows nothing at all.

Where the codes come from, the same data as the drawing and nothing else:
  SMILES    moonlight/medicine_facts.json, the very string the drawing was checked against
            (Open Targets 26.09 output/drug_molecule, canonicalSmiles; Open Targets takes it from ChEMBL).
  InChIKey  moonlight/medicine_inchikeys.json, the inchiKey column of that same row, written by
            scripts/build_inchikeys.py, which stops if the row's SMILES is not the facts file's.
Neither is worked out here or anywhere at page time; a page only reads them. Standard library only.
"""

import functools
import html
import json
import pathlib
from typing import Optional, Tuple

HERE = pathlib.Path(__file__).resolve().parent
FACTS_FILE = HERE / "medicine_facts.json"
KEYS_FILE = HERE / "medicine_inchikeys.json"
WORDS_FILE = HERE / "chem_words.json"

WORDS = {w["key"]: w for w in json.loads(WORDS_FILE.read_text(encoding="utf-8"))["words"]}  # UNSIGNED

# The block is a plain bordered box. Long codes wrap anywhere, so a phone never scrolls sideways, and a tap
# on a code selects all of it. Colours are the page's own variables, so night view recolours it.
CSS = (
    ".chem{margin:14px 0 0;padding:10px 14px 12px;border:1px solid var(--line);border-radius:var(--radius);background:var(--paper)}"
    ".chem-title{margin:0;font-size:14px;font-weight:700;color:var(--navy)}"
    ".chem dl{margin:6px 0 0}"
    ".chem dt{margin:8px 0 0;font-size:12.5px;font-weight:650;color:var(--muted)}"
    ".chem dd{margin:2px 0 0}"
    ".chem code{display:block;font:13px/1.5 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;color:var(--navy);"
    "overflow-wrap:anywhere;word-break:break-all;user-select:all}"
    ".chem-credit{margin:10px 0 0;font-size:12px;line-height:1.4;color:var(--muted)}"
    "@media print{.chem{break-inside:avoid;page-break-inside:avoid}}"
)


@functools.lru_cache(maxsize=1)
def _data() -> Tuple[dict, dict]:
    facts = json.loads(FACTS_FILE.read_text(encoding="utf-8"))["medicines"]
    keys = json.loads(KEYS_FILE.read_text(encoding="utf-8"))["keys"]
    return facts, keys


def codes(chembl_id: str) -> Optional[Tuple[str, str]]:
    """(SMILES, InChIKey) of a medicine, or None: a large biologic and any medicine without a SMILES have none."""
    facts, keys = _data()
    smiles = (facts.get(chembl_id) or {}).get("smiles")
    key = keys.get(chembl_id)
    return (smiles, key) if smiles and key else None


def block_html(chembl_id: str) -> str:
    """The block, or "" when there is nothing to show."""
    found = codes(chembl_id)
    if not found:
        return ""
    smiles, key = found
    esc = html.escape
    return ('<section class="chem" id="chem" data-slot="chem">'
            f'<p class="chem-title">{esc(WORDS["title"]["text"])}</p>'
            f'<dl><dt>{esc(WORDS["smiles"]["text"])}</dt><dd><code>{esc(smiles)}</code></dd>'
            f'<dt>{esc(WORDS["inchikey"]["text"])}</dt><dd><code>{esc(key)}</code></dd></dl>'
            f'<p class="chem-credit">{esc(WORDS["credit"]["text"])}</p></section>')
