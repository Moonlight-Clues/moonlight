"""Ticket SCI1f (MAIN 15). moonlight_get_protein's science section, behind SCIENTIST_VIEW_ENABLED (off).

Only when the call asks for section "science" by name. The section is the protein's science row
(protein_science.row_for_slug) plus the two L14 source lines, each with its link. A protein page
with no row answers "science": null, with no words. The lines are this module's own words, the same
text and log as SCI1c, signed Shreshth 2026-12-17 (ticket SIGN1). With the switch off, none
of this is called.
"""

from moonlight import data_json, protein_science

SECTION = "science"
HEAD_KEYS = ("kind", "id", "name", "url", "listed", "release", "release_read_on", "build")

# L14, the source lines. signed Shreshth 2026-12-17. The same text as science_box.SOURCE_UNIPROT and SOURCE_PDB.
SOURCE_UNIPROT = "Source: UniProt. CC BY 4.0. Ensembl id from Open Targets."
SOURCE_PDB = "Source: Protein Data Bank, as listed by UniProt. CC0 1.0."
UNIPROT_URL = "https://www.uniprot.org/uniprotkb/{uniprot_id}"
PDB_URL = "https://www.rcsb.org/"


def enabled() -> bool:
    return protein_science.enabled()


def source_lines(uniprot_id: str) -> list:
    """The two L14 source lines, each with its link. The UniProt link names this protein."""
    return [
        {"log": "L14", "line": SOURCE_UNIPROT, "url": UNIPROT_URL.format(uniprot_id=uniprot_id)},
        {"log": "L14", "line": SOURCE_PDB, "url": PDB_URL}]


def answer(head: dict, slug: str) -> dict:
    """The page head, then the science section. The head is the one _page_answer already gave."""
    row = protein_science.row_for_slug(slug)
    base = {key: head[key] for key in HEAD_KEYS if key in head}
    if row is None:
        section = None
    else:
        section = {"row": row,
                   "sources": [{"line": line["line"], "url": line["url"]}
                               for line in source_lines(row["uniprot_id"])]}
    return data_json.with_tokens({"safety": data_json.SAFETY_LINE, **base, SECTION: section})
