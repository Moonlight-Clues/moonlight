"""Ticket SCI2 (MAIN 17). The pathways and the loss-of-function figures in the "For scientists" box: their reader.

    facts_for(protein_id)   {"pathways": [[Reactome id, name, top-level heading], ...], by id,
                             "lof": {"seen", "expected", "upper"} or None}, or None for a protein with no row

The data is two columns of Open Targets 26.12's target file, pathways (Reactome, CC0 1.0) and constraint (gnomAD,
CC0 1.0, its "lof" entry only: obs, exp and oeUpper), for every protein page with a science row (the rows of
protein_science.json.gz). It was read once by scripts/build_protein_pathways.py and committed as
moonlight/protein_pathways.json.gz; its sha256 and size are the "committed" entry of
moonlight/protein_pathways_pin.json, and a file whose bytes are not those is never read. No outside call, no words.

It is its own file, not part of protein_science's rows, so /api/protein-science and the MCP answers stay as they were.
"""

import functools
import json
import pathlib
from typing import Optional

from moonlight import protein_science

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE / "protein_pathways.json.gz"
PIN = HERE / "protein_pathways_pin.json"


def read(path: pathlib.Path = DATA, pin: Optional[dict] = None) -> dict:
    """The whole file, after its size and sha256 are checked against the pin (protein_science's own check)."""
    return protein_science.read(path, pin if pin is not None else json.loads(PIN.read_text(encoding="utf-8"))["committed"])


@functools.lru_cache(maxsize=1)
def _document() -> dict:
    return read()


def facts_for(protein_id: str) -> Optional[dict]:
    return _document()["proteins"].get(protein_id)
