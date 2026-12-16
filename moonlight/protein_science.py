"""Ticket SCI1b (MAIN 14). The protein science data: its reader and its address.

    /api/protein-science/<slug>    one listed protein's row from moonlight/protein_science.json.gz, as JSON

The data is SCI1a's build (scripts/build_protein_science.py, from UniProt's human reviewed file, release 2026_04,
CC BY 4.0), run once and committed as moonlight/protein_science.json.gz (`build`, then `export`). Its sha256 and
size are the "committed" entry of moonlight/protein_science_pin.json. Nothing downloads UniProt at image build
and this module makes no outside call: the file keeps working after UniProt's next release. A file whose bytes
are not the pinned ones is never read (ProteinScienceError).

The slug is the protein page's own, from moonlight/protein_addresses.json (Open Targets id -> slug). Only the exact
slug answers. The answer is the protein's row exactly as the file holds it: protein_id, uniprot_id, hgnc_id,
alphafold_id, length, mass, structures_total, structures (at most 5, by rank) and sites (by n).

OFF unless SCIENTIST_VIEW_ENABLED is 1, true, on or yes: off, the address is the plain 404 of an address the site
never had. On, an unknown slug, or a protein with no row, is the same plain 404. No words, no page.
"""

import functools
import gzip
import hashlib
import json
import os
import pathlib
from typing import Dict, Optional

SETTING = "SCIENTIST_VIEW_ENABLED"
PATH_PREFIX = "/api/protein-science/"
HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE / "protein_science.json.gz"
PIN = HERE / "protein_science_pin.json"
ADDRESSES = HERE / "protein_addresses.json"


class ProteinScienceError(RuntimeError):
    """The committed file is missing or is not the pinned one."""


def enabled() -> bool:
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def pinned() -> dict:
    """The pin's "committed" entry: path, sha256 and bytes of the committed file."""
    return json.loads(PIN.read_text(encoding="utf-8"))["committed"]


def read(path: pathlib.Path = DATA, pin: Optional[dict] = None) -> dict:
    """The whole file, after its size and sha256 are checked against the pin."""
    pin = pin if pin is not None else pinned()
    try:
        data = pathlib.Path(path).read_bytes()
    except OSError as problem:
        raise ProteinScienceError(f"{path} cannot be read: {problem}") from problem
    sha = hashlib.sha256(data).hexdigest()
    if len(data) != pin["bytes"] or sha != pin["sha256"]:
        raise ProteinScienceError(f"{path} is not the pinned file: {len(data)} bytes, sha256 {sha}; "
                                  f"the pin says {pin['bytes']} bytes, sha256 {pin['sha256']}")
    return json.loads(gzip.decompress(data).decode("utf-8"))


@functools.lru_cache(maxsize=1)
def _document() -> dict:
    return read()


@functools.lru_cache(maxsize=1)
def _ids_by_slug() -> Dict[str, str]:
    slugs = json.loads(ADDRESSES.read_text(encoding="utf-8"))["slugs"]
    return {slug: protein_id for protein_id, slug in slugs.items()}


def row_for_slug(slug: str) -> Optional[dict]:
    """The protein's row, or None for an unknown slug or a protein with no row."""
    protein_id = _ids_by_slug().get(slug)
    if protein_id is None:
        return None
    return _document()["proteins"].get(protein_id)
