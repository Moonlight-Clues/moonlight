"""Ticket SCI1c (MAIN 14). The "For scientists" box for a protein page: its HTML and its CSS.

    html(row, symbol)   the closed box for one row of protein_science.row_for_slug, or "" when there is no row
    CSS                 its styles, for the page's extra_css

This module draws only. It does not place the box on a page: R2-PROTEIN does that in protein_page.py.

A closed <details> fold: the title and its line (L10), then inside
- Ids and size (L11): Ensembl id, UniProt id (the protein page's own live word P10), HGNC id, AlphaFold id, length
  and mass. An empty one says "None listed". The UniProt id links to its UniProt entry and the AlphaFold id to its
  AlphaFold DB entry; the Ensembl and HGNC ids are plain text.
- Structures measured in a lab (L12): the file's at most 5, by rank (sharpest first), each linking to its RCSB PDB
  entry, with its method, its resolution in angstroms when it has one, and its chains; then "All {n} on UniProt".
  A method with no logged word ("Other", 3 structures) shows no method word.
- Binding sites (L13): one plain list in the file's order (by n). A binding site shows its amino acid(s) and the
  ligand name as UniProt gives it; an active site shows its amino acid(s) and "does the chemical step". UniProt's
  note text (such as "Proton acceptor") is never shown: it has no logged word. A site placed only on another
  isoform (no start in the row, 3 sites on ACE) is left out, because its number is not a place on this protein.
- The source lines (L14) and, for an empty section, its empty line (L15).

The fold is a plain <details>, so it opens and closes with scripts off; the page has no script for it. Links go
only to www.rcsb.org, www.uniprot.org and alphafold.ebi.ac.uk.

OFF unless SCIENTIST_VIEW_ENABLED is set (protein_science.enabled()): off, html() answers "".

Ticket SCI1d: "Show on the shape". html(row, symbol, shape_length) marks each listed site row with its place
(data-gold="start-end") and its caption (L22), and SHOW_JS adds one button to each, "Show on the shape" (L20). A tap
opens 3D1's view (the gold view, shape3d.VIEW_GOLD_JS) with that site's amino acids in gold; the row turns gold and its
button says "Shown in gold" (L21) until Close. Only when can_show(): both switches on (SCIENTIST_VIEW_ENABLED,
PROTEIN_PAGES_ENABLED), the page shows 3D1's "View in 3D" (the caller passes shape_length only then: the number of
amino acids in the pinned backbone), and that number is the row's length, so the numbering matches. Otherwise the box
is byte for byte SCI1c's. The buttons are made by the script, so with scripts off there are none; print hides them.

Ticket POLISH1: more than SITES_SHOWN (10) binding sites and the rest sit behind one closed fold, "Show all {n} binding
sites" (ALL_SITES, signed Shreshth 2026-12-26). The fold is the last row of the same list, so SHOW_JS, which looks inside
that one list, gives every site its button. Paper prints every site and not the opener. FOLD_CSS goes only on a page whose
box folds (folds()); a box with 10 or fewer is byte for byte as it was.

Ticket SCI2: two more parts, first in the box, from protein_pathways.facts_for (html's facts):
- Pathways: Reactome's, each name linking to reactome.org. 10 or fewer show plainly, A to Z. More than 10 and only the
  opener "Show all {n} pathways" shows; inside it one fold per Reactome top-level heading, with its count. None: no part.
- Changes that switch this gene off, counted: gnomAD's seen and expected counts and one line by the upper bound
  (oeUpper), never in a fold. No figures, or an expected count that rounds to 0 (S1PR4, SSTR5): no part.
The closed line names the parts the page has (closed_line); with neither, the box is byte for byte as it was. LINE stays
the MCP panel's line too, and ALLOWED_HOSTS stays the panel's three hosts, so no MCP answer changes. PARTS_CSS goes only on
a page that has a part. Paper prints both parts in full.

Words: L10 to L15 of MAIN's word log, each a words.json row signed by Shreshth on 2026-12-17 with its log number.
"Tap to open", "Tap to close" (disease_page) and "UniProt id:" (protein_page.P10) are live words reused, not new.
"""

from typing import List, Optional

from moonlight import protein_science, protein_shape
from moonlight.disease_page import TAP_CLOSE, TAP_OPEN, esc, num

BOX_ID = "for-scientists"
UNIPROT_ENTRY = "https://www.uniprot.org/uniprotkb/{id}/entry"
UNIPROT_STRUCTURES = "https://www.uniprot.org/uniprotkb/{id}/entry#structure"
RCSB_ENTRY = "https://www.rcsb.org/structure/{id}"
ALPHAFOLD_ENTRY = "https://alphafold.ebi.ac.uk/entry/{id}"
REACTOME_PATHWAY = "https://reactome.org/content/detail/{id}"  # ticket SCI2
ALLOWED_HOSTS = ("www.rcsb.org", "www.uniprot.org", "alphafold.ebi.ac.uk")

# L10, the box title and its line. signed Shreshth 2026-12-17.
TITLE = "For scientists"
LINE = "Ids, lab-measured structures and binding sites."

# Ticket SCI2, the line built from what the page has. signed Shreshth 2026-12-26. With neither part it is LINE.
LINE_ITEMS = ("Ids", "lab-measured structures", "binding sites")
LINE_PATHWAYS = "pathways"
LINE_COUNTS = "gene-change counts"

# Ticket SCI2, pathways. signed Shreshth 2026-12-26.
PATHWAYS_HEADING = "Pathways"
PATHWAYS_LINE = "The chains of steps this protein takes part in, as mapped by Reactome."
ALL_PATHWAYS = "Show all {n} pathways"
PATHWAY_GROUP = "{name} ({n})"
SOURCE_REACTOME = "Source: Reactome, read through Open Targets. CC0 1.0."
PATHWAYS_SHOWN = 10

# Ticket SCI2, gene-change counts. signed Shreshth 2026-12-26.
COUNTS_HEADING = "Changes that switch this gene off, counted"
COUNTS_SENTENCE = "{seen} seen in gnomAD, about {expected} expected."
FAR_FEWER = "Far fewer than expected."
FEWER = "Fewer than expected."
AS_MANY = "About as many as expected, or more."
COUNTS_COPIES = ("Most people counted carry one switched-off copy and are usually well. Losing both copies can cause "
                 "disease.")
COUNTS_SMALL = ("These are counts of gene changes seen in a large study of people. They say nothing about any one person, "
                "or about a medicine.")
SOURCE_GNOMAD = "Source: gnomAD, read through Open Targets. CC0 1.0."

# L11, ids and size. signed Shreshth 2026-12-17. "UniProt id:" is protein_page.P10.
IDS_HEADING = "Ids and size"
ENSEMBL_ID = "Ensembl id:"
HGNC_ID = "HGNC id:"
ALPHAFOLD_ID = "AlphaFold id:"
LENGTH = "Length: {n} amino acids"
MASS = "Mass: {n} daltons"
NONE_LISTED = "None listed"

# L12, structures. signed Shreshth 2026-12-17.
STRUCTURES_HEADING = "Structures measured in a lab"
STRUCTURES_LINE = "{n} entries in the Protein Data Bank, according to UniProt. Sharpest first, by resolution."
METHOD_WORDS = {"X-ray": "X-ray", "NMR": "NMR", "EM": "Electron microscope"}
CHAIN = "Chain {c} · amino acids {a} to {b}"
ALL_ON_UNIPROT = "All {n} on UniProt"

# L13, binding sites. signed Shreshth 2026-12-17. ("Show on the shape" and "Shown in gold" are SCI1d's.)
SITES_HEADING = "Binding sites"
SITES_LINE = "The amino acids that hold another molecule or do the chemical step, according to UniProt."
AMINO_ACID = "Amino acid {n}"
AMINO_ACIDS = "Amino acids {list}"
ACTIVE = "does the chemical step"
# Ticket POLISH1, the opener of a long list. signed Shreshth 2026-12-26.
ALL_SITES = "Show all {n} binding sites"
SITES_SHOWN = 10

# L14, the source lines. signed Shreshth 2026-12-17.
SOURCE_UNIPROT = "Source: UniProt. CC BY 4.0. Ensembl id from Open Targets."
SOURCE_PDB = "Source: Protein Data Bank, as listed by UniProt. CC0 1.0."

# L15, the empty lines. signed Shreshth 2026-12-17.
NO_STRUCTURE = "UniProt lists no lab-measured structure for {symbol}."
NO_SITE = "UniProt lists no binding site for {symbol}."

# L20 to L22, SCI1d's button, its "on" word and the 3D view's caption. signed Shreshth 2026-12-17. {place} is AMINO_ACID or AMINO_ACIDS.
SHOW_ON_SHAPE = "Show on the shape"
SHOWN_IN_GOLD = "Shown in gold"
PLACE_IN_GOLD = "{place} in gold."

DOT = " · "


def _link(url: str, text: str) -> str:
    return f'<a href="{esc(url)}" rel="noopener">{esc(text)}</a>'


def _id_row(label: str, value: Optional[str], url: str = "") -> str:
    if not value:
        shown = f'<span class="sci-none">{esc(NONE_LISTED)}</span>'
    elif url:
        shown = _link(url.format(id=value), value)
    else:
        shown = esc(value)
    return f'<div class="sci-id"><dt>{esc(label)}</dt><dd>{shown}</dd></div>'


def _size_row(word: str, value) -> str:
    if value in (None, ""):
        label = word.split("{n}")[0].strip()
        return f'<div class="sci-id"><dt>{esc(label)}</dt><dd><span class="sci-none">{esc(NONE_LISTED)}</span></dd></div>'
    return f'<div class="sci-id sci-size">{esc(word.format(n=num(int(value))))}</div>'


def _expected(facts: Optional[dict]) -> int:
    """Ticket SCI2: the expected count as a whole number, a half rounding up; 0 with no figures."""
    lof = (facts or {}).get("lof")
    return int(lof["expected"] + 0.5) if lof else 0


def has_pathways(facts: Optional[dict]) -> bool:
    return bool(facts and facts["pathways"])


def has_counts(facts: Optional[dict]) -> bool:
    """Ticket SCI2: figures, and an expected count that does not round to 0 (too small to say anything)."""
    return _expected(facts) > 0


def has_parts(facts: Optional[dict]) -> bool:
    return has_pathways(facts) or has_counts(facts)


def closed_line(pathways: bool, counts: bool) -> str:
    items = LINE_ITEMS + ((LINE_PATHWAYS,) if pathways else ()) + ((LINE_COUNTS,) if counts else ())
    return f"{', '.join(items[:-1])} and {items[-1]}."


def _path_fold(kind: str, title: str, inside: str) -> str:
    return (f'<details class="sci sci-fold {kind}"><summary class="sci-sum"><i class="sci-tri" aria-hidden="true"></i>'
            f'<span class="sci-t"><span>{esc(title)}</span></span>'
            f'<span class="sci-tap sci-tap-open">{TAP_OPEN}</span><span class="sci-tap sci-tap-close">{TAP_CLOSE}</span>'
            f'</summary>{inside}</details>')


def pathways_section(facts: Optional[dict]) -> str:
    if not has_pathways(facts):
        return ""
    paths = sorted(facts["pathways"], key=lambda p: (p[1].casefold(), p[0]))

    def links(some: List[list]) -> str:
        return (f'<ul class="sci-paths">'
                f'{"".join(f"<li>{_link(REACTOME_PATHWAY.format(id=i), name)}</li>" for i, name, _top in some)}</ul>')
    if len(paths) <= PATHWAYS_SHOWN:
        shown = links(paths)
    else:
        groups = []
        for top in sorted({p[2] for p in paths}, key=str.casefold):
            mine = [p for p in paths if p[2] == top]
            groups.append(_path_fold("sci-paths-group", PATHWAY_GROUP.format(name=top, n=num(len(mine))), links(mine)))
        shown = _path_fold("sci-paths-all", ALL_PATHWAYS.format(n=num(len(paths))),
                           f'<div class="sci-groups">{"".join(groups)}</div>')
    return (f'<section class="sci-part" aria-labelledby="sci-paths-h"><h3 id="sci-paths-h">{esc(PATHWAYS_HEADING)}</h3>'
            f'<p class="sci-line">{esc(PATHWAYS_LINE)}</p>{shown}<p class="sci-src">{esc(SOURCE_REACTOME)}</p></section>')


def counts_section(facts: Optional[dict]) -> str:
    if not has_counts(facts):
        return ""
    lof = facts["lof"]
    band = FAR_FEWER if lof["upper"] < 0.35 else FEWER if lof["upper"] < 1 else AS_MANY
    said = COUNTS_SENTENCE.format(seen=num(lof["seen"]), expected=num(_expected(facts)))
    return (f'<section class="sci-part" aria-labelledby="sci-lof-h"><h3 id="sci-lof-h">{esc(COUNTS_HEADING)}</h3>'
            f'<p class="sci-say">{esc(said)}</p><p class="sci-say">{esc(band)}</p>'
            f'<p class="sci-say">{esc(COUNTS_COPIES)}</p><p class="sci-line">{esc(COUNTS_SMALL)}</p>'
            f'<p class="sci-src">{esc(SOURCE_GNOMAD)}</p></section>')


def ids_section(row: dict) -> str:
    from moonlight.protein_page import P10  # the protein page's own live word "UniProt id:" (imported late: no cycle)
    rows = [_id_row(ENSEMBL_ID, row.get("protein_id")),
            _id_row(P10, row.get("uniprot_id"), UNIPROT_ENTRY),
            _id_row(HGNC_ID, row.get("hgnc_id")),
            _id_row(ALPHAFOLD_ID, row.get("alphafold_id"), ALPHAFOLD_ENTRY)]
    sizes = _size_row(LENGTH, row.get("length")) + _size_row(MASS, row.get("mass"))
    return (f'<section class="sci-part" aria-labelledby="sci-ids-h"><h3 id="sci-ids-h">{esc(IDS_HEADING)}</h3>'
            f'<dl class="sci-ids">{"".join(rows)}{sizes}</dl></section>')


def _resolution(value) -> str:
    if value is None:
        return ""
    return f"{float(value):g} Å"


def _chains(chains: List[list]) -> str:
    out = []
    for chain, span in chains:
        a, _, b = str(span).partition("-")
        if not a or not b:
            continue
        out.append(f'<li>{esc(CHAIN.format(c=chain, a=a, b=b))}</li>')
    return f'<ul class="sci-chains">{"".join(out)}</ul>' if out else ""


def structures_section(row: dict, symbol: str) -> str:
    structures = sorted(row.get("structures") or [], key=lambda s: s["rank"])
    total = row.get("structures_total") or 0
    head = f'<h3 id="sci-pdb-h">{esc(STRUCTURES_HEADING)}</h3>'
    if not structures:
        return (f'<section class="sci-part" aria-labelledby="sci-pdb-h">{head}'
                f'<p class="sci-empty">{esc(NO_STRUCTURE.format(symbol=symbol))}</p></section>')
    items = []
    for s in structures:
        facts = [_link(RCSB_ENTRY.format(id=s["pdb_id"]), s["pdb_id"])]
        method = METHOD_WORDS.get(s.get("method") or "")
        if method:
            facts.append(esc(method))
        resolution = _resolution(s.get("resolution"))
        if resolution:
            facts.append(esc(resolution))
        items.append(f'<li class="sci-pdb"><span class="sci-pdb-top">{DOT.join(facts)}</span>'
                     f'{_chains(s.get("chains") or [])}</li>')
    more = ""
    if row.get("uniprot_id"):
        more = (f'<p class="sci-all">{_link(UNIPROT_STRUCTURES.format(id=row["uniprot_id"]), ALL_ON_UNIPROT.format(n=num(total)))}'
                f' <span aria-hidden="true">→</span></p>')
    return (f'<section class="sci-part" aria-labelledby="sci-pdb-h">{head}'
            f'<p class="sci-line">{esc(STRUCTURES_LINE.format(n=num(total)))}</p>'
            f'<ol class="sci-list">{"".join(items)}</ol>{more}'
            f'<p class="sci-src">{esc(SOURCE_PDB)}</p></section>')


def _place(site: dict) -> str:
    start, end = site.get("start"), site.get("end")
    if start is None:
        return ""
    if end is None or end == start:
        return AMINO_ACID.format(n=num(start))
    return AMINO_ACIDS.format(list=f"{num(start)}–{num(end)}")


def shown_sites(row: dict) -> List[dict]:
    """The sites the box lists: binding and active ones, by n, that have a place on this protein."""
    return [s for s in sorted(row.get("sites") or [], key=lambda s: s["n"])
            if s.get("kind") in ("binding", "active") and s.get("start") is not None]


def folds(row: Optional[dict]) -> bool:
    """Ticket POLISH1: does the box fold its binding sites (more than SITES_SHOWN)?"""
    return bool(row) and len(shown_sites(row)) > SITES_SHOWN


def can_show(row: Optional[dict], shape_length: Optional[int]) -> bool:
    """SCI1d: does the box show "Show on the shape"? Both switches on, a site listed, and the pinned backbone's
    number of amino acids (given only when the page shows "View in 3D") the same as the row's length."""
    if not row or not protein_science.enabled() or not protein_shape.enabled():
        return False
    if not isinstance(shape_length, int) or isinstance(shape_length, bool) or shape_length != row.get("length"):
        return False
    sites = shown_sites(row)
    return bool(sites) and all(1 <= s["start"] <= (s.get("end") or s["start"]) <= shape_length for s in sites)


def sites_section(row: dict, symbol: str, buttons: bool = False) -> str:
    head = f'<h3 id="sci-sites-h">{esc(SITES_HEADING)}</h3>'
    sites = shown_sites(row)
    if not sites:
        return (f'<section class="sci-part" aria-labelledby="sci-sites-h">{head}'
                f'<p class="sci-empty">{esc(NO_SITE.format(symbol=symbol))}</p></section>')
    items = []
    for s in sites:
        what = ACTIVE if s["kind"] == "active" else (s.get("ligand") or "")
        text = _place(s) + (DOT + what if what else "")
        if buttons:
            start = s["start"]
            end = s.get("end") or start
            items.append(f'<li data-gold="{start}-{end}" data-caption="{esc(PLACE_IN_GOLD.format(place=_place(s)))}">'
                         f'{esc(text)}</li>')
        else:
            items.append(f"<li>{esc(text)}</li>")
    if len(items) > SITES_SHOWN:  # ticket POLISH1: the rest, folded, inside the same list
        rest = (f'<li><details class="sci sci-more"><summary class="sci-sum"><i class="sci-tri" aria-hidden="true"></i>'
                f'<span class="sci-t"><span>{esc(ALL_SITES.format(n=num(len(items))))}</span></span>'
                f'<span class="sci-tap sci-tap-open">{TAP_OPEN}</span><span class="sci-tap sci-tap-close">{TAP_CLOSE}</span>'
                f'</summary><ul class="sci-sites">{"".join(items[SITES_SHOWN:])}</ul></details></li>')
        items = items[:SITES_SHOWN] + [rest]
    words = f' data-show="{esc(SHOW_ON_SHAPE)}" data-shown="{esc(SHOWN_IN_GOLD)}"' if buttons else ""
    return (f'<section class="sci-part" aria-labelledby="sci-sites-h">{head}'
            f'<p class="sci-line">{esc(SITES_LINE)}</p><ul class="sci-sites"{words}>{"".join(items)}</ul></section>')


def html(row: Optional[dict], symbol: str, shape_length: Optional[int] = None, facts: Optional[dict] = None,
         dosage: str = "", validity: str = "", tissue: str = "") -> str:
    """The closed "For scientists" box for one protein_science row; "" with no row or with the switch off.
    shape_length (SCI1d): the pinned backbone's number of amino acids, when the page shows "View in 3D".
    facts (SCI2): protein_pathways.facts_for this protein, or None.
    dosage (INT6): clingen_dosage.science_part for this protein, drawn after SCI2's parts, or "".
    validity (INT9): clingen_validity.science_part for this protein, drawn after INT6's part, or "".
    tissue (INT10): hpa_tissue.science_part for this protein, drawn after the two ClinGen parts, or ""."""
    if not row or not protein_science.enabled():
        return ""
    line = closed_line(has_pathways(facts), has_counts(facts))
    return (f'<details class="sci" id="{BOX_ID}"><summary class="sci-sum"><i class="sci-tri" aria-hidden="true"></i>'
            f'<span class="sci-t"><span>{esc(TITLE)}</span><small>{esc(line)}</small></span>'
            f'<span class="sci-tap sci-tap-open">{TAP_OPEN}</span><span class="sci-tap sci-tap-close">{TAP_CLOSE}</span>'
            f'</summary><div class="sci-in">{pathways_section(facts)}{counts_section(facts)}{dosage}{validity}{tissue}{ids_section(row)}{structures_section(row, symbol)}'
            f'{sites_section(row, symbol, can_show(row, shape_length))}<p class="sci-src">{esc(SOURCE_UNIPROT)}</p></div></details>')


CSS = """
/* Ticket SCI1c: the "For scientists" box. Colours from the page's own variables, so night mode follows them. */
.sci{background:var(--paper);border:1px solid var(--line);border-radius:12px;margin:14px 0;min-width:0}
.sci>summary{display:flex;align-items:center;gap:10px;min-height:60px;padding:8px 14px;cursor:pointer;list-style:none}
.sci>summary::-webkit-details-marker{display:none}
.sci>summary:focus-visible,.sci a:focus-visible{outline:3px solid var(--focus,#E9B45B);outline-offset:2px}
.sci-tri{width:9px;height:9px;flex:none;border-right:2px solid var(--teal-text);border-bottom:2px solid var(--teal-text);transform:rotate(-45deg)}
.sci[open]>summary .sci-tri{transform:rotate(45deg);margin-top:-4px}
.sci-t{flex:1;min-width:0;font-weight:700;font-size:16px;line-height:1.3}
.sci-t>span{display:block}.sci-t small{display:block;font-weight:400;font-size:12.5px;color:var(--muted);overflow-wrap:anywhere}
.sci-tap{font-size:12px;color:var(--teal-text);font-weight:650;white-space:nowrap}
.sci-tap-close{display:none}.sci[open]>summary .sci-tap-open{display:none}.sci[open]>summary .sci-tap-close{display:inline}
.sci-in{border-top:1px solid var(--line);padding:4px 14px 12px;min-width:0}
.sci-part{margin:0;padding:10px 0 2px;border-bottom:1px solid var(--line);min-width:0}
.sci-part h3{font-size:15px;font-weight:700;margin:0 0 4px}
.sci-line{font-size:13px;color:var(--muted);line-height:1.45;margin:0 0 6px;overflow-wrap:anywhere}
.sci-ids{margin:0;padding:0}
.sci-id{display:flex;flex-wrap:wrap;align-items:baseline;column-gap:6px;font-size:14px;line-height:1.5;min-height:24px;overflow-wrap:anywhere}
.sci-id dt{font-weight:650}.sci-id dd{margin:0;min-width:0}
.sci-id a{display:inline-block;padding:12px 0;margin:-12px 0;font-weight:650}
.sci-pdb a,.sci-all a{display:inline-flex;align-items:center;min-height:44px;font-weight:650}
.sci-none{color:var(--muted)}
.sci-list,.sci-sites,.sci-chains{list-style:none;margin:0;padding:0}
.sci-pdb{border-top:1px solid var(--line);padding:0 0 6px;font-size:14px;line-height:1.4;overflow-wrap:anywhere}
.sci-pdb:first-child{border-top:0}
.sci-chains li{font-size:13px;color:var(--muted)}
.sci-all{margin:2px 0 0;font-size:14px}
.sci-sites li{font-size:14px;line-height:1.45;padding:3px 0;border-top:1px solid var(--line);overflow-wrap:anywhere}
.sci-sites li:first-child{border-top:0}
.sci-empty{font-size:14px;margin:0 0 8px;overflow-wrap:anywhere}
.sci-src{font-size:12px;color:var(--muted);margin:8px 0 0;line-height:1.45;overflow-wrap:anywhere}
@media print{.sci{break-inside:avoid}}
@media print{.sci-tap{display:none!important}}
"""
# Ticket FIXP (V18): "Tap to open" and "Tap to close" never print.

# Ticket POLISH1: the fold in a long list of binding sites. Only on a page whose box folds, after CSS. It is the box's own
# fold (.sci) with no second frame, so its rows line up with the first ten.
FOLD_CSS = """
/* Ticket POLISH1: "Show all {n} binding sites". */
.sci-more{border:0;border-radius:0;margin:0}
.sci-more>summary{padding:8px 0}
.sci-more>ul{border-top:1px solid var(--line)}
@media print{.sci-more{break-inside:auto}.sci-more>summary{display:none}.sci-more>ul{border-top:0}}
"""

# Ticket SCI2: the two new parts. Only on a page that has one, after CSS. Its folds are the box's own (.sci), with no
# second frame; each level sits a little further in. Paper drops the opener and keeps the top-level headings.
PARTS_CSS = """
/* Ticket SCI2: pathways and gene-change counts. */
.sci-fold{border:0;border-radius:0;margin:0}
.sci-fold>summary{min-height:44px;padding:4px 0}
.sci-paths{list-style:none;margin:0;padding:0}
.sci-paths li{border-top:1px solid var(--line);min-width:0}
.sci-paths li:first-child{border-top:0}
.sci-paths a{display:flex;align-items:center;min-height:44px;padding:4px 0;font-size:14px;line-height:1.4;overflow-wrap:anywhere}
.sci-groups{padding-left:19px}
.sci-paths-group{border-top:1px solid var(--line)}
.sci-paths-group .sci-t{font-size:14px;overflow-wrap:anywhere}
.sci-paths-group .sci-paths{padding-left:19px}
.sci-say{font-size:14px;line-height:1.5;margin:0 0 6px;overflow-wrap:anywhere}
@media print{.sci-fold{break-inside:auto}.sci-paths-all>summary{display:none}.sci-groups{padding-left:0}.sci-paths a{min-height:0}}
"""

# Ticket SCI1d: the site buttons and the gold row. Only on a page whose box shows them (can_show), after CSS.
SHOW_CSS = """
/* Ticket SCI1d: "Show on the shape". The tap is 44 px; the row is gold while its site is shown. */
.sci-sites li[data-gold]{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;column-gap:12px;row-gap:2px;min-width:0}
.sci-show{min-height:44px;min-width:44px;margin:0;padding:0 14px;border:1px solid var(--teal);border-radius:999px;background:transparent;color:var(--teal-text);font:inherit;font-size:13px;font-weight:650;line-height:1.2;cursor:pointer;max-width:100%;white-space:normal;text-align:center}
.sci-show:focus-visible{outline:3px solid var(--focus,#E9B45B);outline-offset:2px}
.sci-sites li.sci-on{background:#FBF1DC;padding-left:10px;padding-right:6px;border-radius:6px}
.sci-sites li.sci-on .sci-show{border-color:#7A5208;color:#7A5208}
@media screen{html[data-mode="dark"] .sci-sites li.sci-on{background:#3A3320}html[data-mode="dark"] .sci-sites li.sci-on .sci-show{border-color:#E9B45B;color:#E9B45B}}
@media print{.sci-show{display:none!important}.sci-sites li.sci-on{background:none;padding-left:0}}
@media(max-width:480px){.sci-sites li[data-gold]{flex-direction:column;align-items:flex-start}}
"""
# Ticket FIXP (V17): at 480 px and under, "Show on the shape" always sits under its label, at the row's start.

# The page's small script for the buttons. It makes them (so with scripts off there are none), and a tap opens 3D1's
# view through window.Moonlight3D, loading the view script named on the "View in 3D" button first if it is not there yet.
SHOW_JS = (
    '(function(){var list=document.querySelector("ul.sci-sites[data-show]"),open=document.getElementById("shape-3d-open");'
    'if(!list||!open)return;var show=list.getAttribute("data-show"),shown=list.getAttribute("data-shown"),asked=false;'
    'function mark(li,on){li.classList.toggle("sci-on",on);li.querySelector(".sci-show").textContent=on?shown:show}'
    'function go(o){if(window.Moonlight3D)return window.Moonlight3D(open,o);if(asked)return;asked=true;'
    'var box=open.parentNode,msg=box.querySelector(".s3d-msg");box.classList.add("s3d-busy");msg.textContent=open.getAttribute("data-loading");'
    'var s=document.createElement("script");s.src=open.getAttribute("data-view");s.async=true;'
    's.onload=function(){asked=false;box.classList.remove("s3d-busy");if(window.Moonlight3D)window.Moonlight3D(open,o);else s.onerror()};'
    's.onerror=function(){asked=false;s.remove();box.classList.remove("s3d-busy");msg.textContent=open.getAttribute("data-error");o.back.focus()};'
    'document.head.appendChild(s)}'
    '[].forEach.call(list.querySelectorAll("li[data-gold]"),function(li){var b=document.createElement("button");'
    'b.type="button";b.className="sci-show";b.setAttribute("aria-haspopup","dialog");b.textContent=show;li.appendChild(b);'
    'b.addEventListener("click",function(){var g=li.getAttribute("data-gold").split("-");'
    'go({from:+g[0],to:+g[1],caption:li.getAttribute("data-caption"),back:b,'
    'on:function(){mark(li,true)},off:function(){mark(li,false)}})})})})();'
)
