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
  (oeUpper), never in a fold. No figures, or an expected count that rounds to 0 (for example S1PR4, SSTR5): no part.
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

# Ticket SCI3a (MAIN 18, 28 Dec 2026). The fourth tab's sheet. The old closed box (html) stays for the MCP panel
# and for tests of that box; the protein page draws sheet() instead. No off switch of its own: the page shows the
# tab when SCIENTIST_VIEW_ENABLED is on and the protein has a science row.
SHEET_IDENTITY = "Identity"
SHEET_STRUCTURE = "Structure"
SHEET_GENETICS = "Genetics"
SHEET_BODY = "In the body"
SHARPNESS = "Sharpness (resolution)"
AMINO_ACIDS_HEAD = "Amino acids"
ACTIVE_STEP = "Chemical step (active site)"
LOF_HEAD = "Changes that switch this gene off (loss of function)"
LOF_COUNTS = "{n} seen, about {m} expected"
VALIDITY_HEAD = "Evidence that it causes a disease (gene-disease validity)"
TISSUE_HEAD = "Tissues with the most RNA (expression)"
MORE = "More"
ALL_N = "All {n}"
SHOW_ALL_N = "Show all {n}"
SOURCES_LINE = "Sources: {sources}. Licences and dates are in the Guide."
SIZE_LINE = "{n} amino acids · {m} daltons"
ID_UNIPROT = "UniProt"
ID_ENSEMBL = "Ensembl"
ID_HGNC = "HGNC"
STRUCTURES_SHOWN = 3
GUIDE_SOURCES = "/guide#sources"


def ranges(numbers) -> str:
    """Amino-acid numbers grouped into ranges: 726–734, 753."""
    nums = sorted({int(n) for n in numbers})
    if not nums:
        return ""
    out, start, prev = [], nums[0], nums[0]
    for n in nums[1:]:
        if n == prev + 1:
            prev = n
            continue
        out.append(str(start) if start == prev else f"{start}–{prev}")
        start = prev = n
    out.append(str(start) if start == prev else f"{start}–{prev}")
    return ", ".join(out)


def sharpness(value) -> str:
    """Resolution always to two decimals, with the angstrom sign."""
    if value is None:
        return ""
    return f"{float(value):.2f} Å"


def _span_numbers(span: str):
    a, _, b = str(span).partition("-")
    if not a.isdigit():
        return []
    start, end = int(a), int(b) if b.isdigit() else int(a)
    if end < start:
        start, end = end, start
    return list(range(start, end + 1))


def structure_acids(structure: dict) -> str:
    numbers = []
    for _chain, span in structure.get("chains") or []:
        numbers.extend(_span_numbers(span))
    return ranges(numbers)


def grouped_sites(row: dict) -> list:
    """One row per thing bound: ligand name (or the active-site label) and its amino-acid numbers."""
    groups, order = {}, []
    for site in shown_sites(row):
        if site["kind"] == "active":
            key = ("active", ACTIVE_STEP)
        else:
            key = ("binding", site.get("ligand") or "")
        if key not in groups:
            groups[key] = []
            order.append(key)
        start, end = site["start"], site.get("end") or site["start"]
        groups[key].extend(range(int(start), int(end) + 1))
    ordered = [key for key in order if key[0] != "active"] + [key for key in order if key[0] == "active"]
    return [(label, ranges(groups[key]), key[0], gold_spans(groups[key])) for key in ordered for label in (key[1],)]


def gold_spans(numbers) -> list:
    """Each listed stretch as start-end, the value SCI3b reads from data-gold."""
    nums = sorted({int(n) for n in numbers})
    if not nums:
        return []
    out, start, prev = [], nums[0], nums[0]
    for n in nums[1:]:
        if n == prev + 1:
            prev = n
            continue
        out.append(f"{start}-{prev}")
        start = prev = n
    out.append(f"{start}-{prev}")
    return out


def _sheet_link(url: str, text: str, extra: str = "") -> str:
    return f'<a href="{esc(url)}" rel="noopener"{extra}>{esc(text)}</a>'


def identity_row(row: dict) -> str:
    length, mass = row.get("length"), row.get("mass")
    size = ""
    if length not in (None, "") and mass not in (None, ""):
        size = f'<p class="sci-size">{esc(SIZE_LINE.format(n=num(int(length)), m=num(int(mass))))}</p>'
    ids = []
    if row.get("uniprot_id"):
        ids.append(f'{esc(ID_UNIPROT)} {_sheet_link(UNIPROT_ENTRY.format(id=row["uniprot_id"]), row["uniprot_id"])}')
    if row.get("protein_id"):
        ids.append(f'{esc(ID_ENSEMBL)} {esc(row["protein_id"])}')
    if row.get("hgnc_id"):
        hgnc = str(row["hgnc_id"])
        ids.append(esc(hgnc if hgnc.startswith("HGNC") else f"{ID_HGNC} {hgnc}"))
    if not size and not ids:
        return ""
    id_line = f'<p class="sci-ids-line">{DOT.join(ids)}</p>' if ids else ""
    return (f'<div class="sci-row" id="sci-identity"><p class="sci-kicker">{esc(SHEET_IDENTITY)}</p>'
            f'<div class="sci-body">{size}{id_line}</div></div>')


def structure_row(row: dict, symbol: str, show_shape: bool) -> str:
    structures = sorted(row.get("structures") or [], key=lambda s: s["rank"])[:STRUCTURES_SHOWN]
    total = row.get("structures_total") or 0
    bits = []
    if structures:
        more = ""
        if row.get("uniprot_id") and total:
            more = (f'<a class="sci-more-link" href="{esc(UNIPROT_STRUCTURES.format(id=row["uniprot_id"]))}" '
                    f'rel="noopener">{esc(ALL_N.format(n=num(total)))} <span aria-hidden="true">→</span></a>')
        body = [f'<tr><th></th><th>{esc(SHARPNESS)}</th><th>{esc(AMINO_ACIDS_HEAD)}</th></tr>']
        for s in structures:
            method = METHOD_WORDS.get(s.get("method") or "")
            sharp = sharpness(s.get("resolution"))
            how = ", ".join(p for p in (method, sharp) if p)
            acids = structure_acids(s).replace(",", ", ")
            body.append(
                f'<tr><td>{_sheet_link(RCSB_ENTRY.format(id=s["pdb_id"]), s["pdb_id"])}</td>'
                f'<td>{esc(how)}</td><td>{esc(acids)}</td></tr>')
        bits.append(f'<div class="sci-block"><div class="sci-head"><h3>{esc(STRUCTURES_HEADING)}</h3>{more}</div>'
                    f'<table class="sci-table">{"".join(body)}</table></div>')
    else:
        bits.append(f'<div class="sci-block"><div class="sci-head"><h3>{esc(STRUCTURES_HEADING)}</h3></div>'
                    f'<p class="sci-empty">{esc(NO_STRUCTURE.format(symbol=symbol))}</p></div>')
    sites = grouped_sites(row)
    show = ""
    if show_shape and sites:
        show = (f'<button type="button" class="sci-more-link sci-shape-link" id="sci-show-shape">'
                f'{esc(SHOW_ON_SHAPE)} <span aria-hidden="true">→</span></button>')
    if sites:
        rows = [f'<div class="sci-sites-head"><span></span><span class="sci-acids-lab">{esc(AMINO_ACIDS_HEAD)}</span></div>']
        for label, acids, _kind, spans in sites:
            marks = "".join(f'<span data-gold="{esc(span)}" hidden></span>' for span in spans) if show_shape else ""
            rows.append(f'<div class="sci-site"><span class="sci-site-name">{esc(label)}</span>'
                        f'<span class="sci-site-acids">{esc(acids)}{marks}</span></div>')
        bits.append(f'<div class="sci-block"><div class="sci-head"><h3>{esc(SITES_HEADING)}</h3>{show}</div>'
                    f'{"".join(rows)}</div>')
    else:
        bits.append(f'<div class="sci-block"><div class="sci-head"><h3>{esc(SITES_HEADING)}</h3></div>'
                    f'<p class="sci-empty">{esc(NO_SITE.format(symbol=symbol))}</p></div>')
    return (f'<div class="sci-row" id="sci-structure"><p class="sci-kicker">{esc(SHEET_STRUCTURE)}</p>'
            f'<div class="sci-body">{"".join(bits)}</div></div>')


def genetics_row(facts: Optional[dict], validity: Optional[list] = None) -> str:
    bits = []
    if has_counts(facts):
        lof = facts["lof"]
        said = LOF_COUNTS.format(n=num(lof["seen"]), m=num(_expected(facts)))
        bits.append(f'<div class="sci-block"><h3>{esc(LOF_HEAD)}</h3>'
                    f'<p class="sci-counts">{esc(said)}</p>'
                    f'<p class="sci-line">{esc(COUNTS_SMALL)}</p></div>')
    kept = [item for item in (validity or []) if item.get("name") and item.get("classification")]
    if kept:
        rank = {"Definitive": 0, "Strong": 1, "Moderate": 2, "Limited": 3, "Disputed": 4, "Refuted": 5}
        kept.sort(key=lambda item: (rank.get(item["classification"], 9), item["name"].casefold()))
        rows = []
        for item in kept:
            rating = _sheet_link(item["report"], item["classification"]) if item.get("report") else esc(item["classification"])
            rows.append(f'<div class="sci-site"><span class="sci-site-name">{esc(item["name"])}</span>'
                        f'<span class="sci-rating">{rating}</span></div>')
        modes = []
        for item in kept:
            mode = item.get("mode") or ""
            if mode and mode not in modes:
                modes.append(mode)
        inherited = ""
        if len(modes) == 1:
            from moonlight.clingen_validity import INHERITED
            inherited = f'<p class="sci-line">{esc(INHERITED.format(mode=modes[0]))}</p>'
        bits.append(f'<div class="sci-block"><h3>{esc(VALIDITY_HEAD)}</h3>{"".join(rows)}{inherited}</div>')
    if not bits:
        return ""
    return (f'<div class="sci-row" id="sci-genetics"><p class="sci-kicker">{esc(SHEET_GENETICS)}</p>'
            f'<div class="sci-body">{"".join(bits)}</div></div>')


def body_row(symbol: str, facts: Optional[dict], tissue: Optional[dict] = None) -> str:
    from moonlight import hpa_tissue
    bits = []
    if tissue:
        found = hpa_tissue.tissues_of(tissue)
        more = ""
        if tissue.get("page"):
            more = (f'<a class="sci-more-link" href="{esc(tissue["page"])}" rel="noopener">'
                    f'{esc(MORE)} <span aria-hidden="true">→</span></a>')
        if found:
            by_level = []
            for level_name, _floor in hpa_tissue.LEVELS:
                names = [name for name, said in found if said == level_name]
                if names:
                    by_level.append(f'<div class="sci-site"><span class="sci-level">{esc(level_name.capitalize())}</span>'
                                    f'<span class="sci-tissues">{esc(", ".join(names))}</span></div>')
            listing = "".join(by_level)
        else:
            listing = f'<p class="sci-line">{esc(hpa_tissue.NOT_DETECTED.format(gene=symbol))}</p>'
        bits.append(f'<div class="sci-block"><div class="sci-head"><h3>{esc(TISSUE_HEAD)}</h3>{more}</div>'
                    f'{listing}<p class="sci-line">{esc(hpa_tissue.SMALL_PRINT)}</p></div>')
    if has_pathways(facts):
        paths = sorted(facts["pathways"], key=lambda p: (p[1].casefold(), p[0]))
        links = "".join(f'<li>{_sheet_link(REACTOME_PATHWAY.format(id=i), name)}</li>' for i, name, _top in paths)
        if len(paths) > PATHWAYS_SHOWN:
            listing = (f'<details class="sci-paths-all"><summary><span>{esc(PATHWAYS_HEADING)}</span>'
                       f'<span class="sci-more-link">{esc(SHOW_ALL_N.format(n=num(len(paths))))} '
                       f'<span aria-hidden="true">⌄</span></span></summary>'
                       f'<ul class="sci-paths">{links}</ul></details>')
        else:
            listing = (f'<h3>{esc(PATHWAYS_HEADING)}</h3><ul class="sci-paths">{links}</ul>')
        bits.append(f'<div class="sci-block sci-paths-block">{listing}</div>')
    if not bits:
        return ""
    return (f'<div class="sci-row" id="sci-body"><p class="sci-kicker">{esc(SHEET_BODY)}</p>'
            f'<div class="sci-body">{"".join(bits)}</div></div>')


def sources_used(row: dict, facts: Optional[dict], validity: Optional[list], tissue: Optional[dict]) -> list:
    names = []
    if row:
        names.append("UniProt")
        if row.get("structures"):
            names.append("Protein Data Bank")
    if has_counts(facts):
        names.append("gnomAD")
    if validity:
        names.append("ClinGen")
    if tissue:
        from moonlight import hpa_tissue
        names.append(f"Human Protein Atlas {hpa_tissue.version()}")
    if has_pathways(facts):
        names.append("Reactome")
    return names


def sources_line(names: list) -> str:
    if not names:
        return ""
    if len(names) == 1:
        joined = names[0]
    else:
        joined = ", ".join(names[:-1]) + " and " + names[-1]
    text = SOURCES_LINE.format(sources=joined)
    safe = esc(text).replace("the Guide", f'the <a href="{GUIDE_SOURCES}">Guide</a>')
    return f'<p class="sci-sources">{safe}</p>'


def sheet(row: Optional[dict], symbol: str, shape_length: Optional[int] = None, facts: Optional[dict] = None,
          validity: Optional[list] = None, tissue: Optional[dict] = None) -> str:
    """The science sheet for one protein, or "" with no row or with the switch off."""
    if not row or not protein_science.enabled():
        return ""
    show = can_show(row, shape_length)
    rows = identity_row(row) + structure_row(row, symbol, show) + genetics_row(facts, validity) + body_row(symbol, facts, tissue)
    if not rows:
        return ""
    return (f'<div class="sci-sheet" id="{BOX_ID}">{rows}</div>'
            f'{sources_line(sources_used(row, facts, validity, tissue))}')


SHEET_CSS = """
/* Ticket SCI3a: the science sheet. */
.sci-sheet{background:var(--paper);border:1px solid var(--line);border-radius:16px;padding:6px 18px 8px;min-width:0}
.sci-row{display:grid;grid-template-columns:7.5rem minmax(0,1fr);gap:8px 18px;padding:16px 0;border-top:1px solid var(--line);min-width:0;align-items:start}
.sci-row:first-child{border-top:0}
.sci-kicker{margin:0;font-size:11px;font-weight:750;letter-spacing:.12em;text-transform:uppercase;color:var(--teal-text)}
.sci-body{min-width:0}
.sci-size{margin:0;font-size:15px;font-weight:650}
.sci-ids-line{margin:4px 0 0;font-size:13px;color:var(--muted);overflow-wrap:anywhere}
.sci-ids-line a{display:inline-flex;align-items:center;min-height:44px;color:var(--teal-text);font-weight:650}
.sci-block{margin:0 0 14px;min-width:0}
.sci-block:last-child{margin-bottom:0}
.sci-block h3,.sci-head h3{margin:0;font-size:15px;font-weight:700}
.sci-head{display:flex;flex-wrap:nowrap;align-items:baseline;justify-content:space-between;gap:6px 12px;margin:0 0 8px}
.sci-head h3{min-width:0}
.sci-head .sci-more-link{flex:none}
.sci-more-link{display:inline-flex;align-items:baseline;gap:4px;min-height:44px;padding:0;border:0;background:none;color:var(--teal-text);font:inherit;font-size:14px;font-weight:650;line-height:1.2;text-decoration:none;cursor:pointer}
.sci-table{width:auto;max-width:100%;border-collapse:collapse;font-size:14px}
.sci-table th{font-size:12px;font-weight:500;color:var(--muted);text-align:left;padding:0 16px 2px 0}
.sci-table td{padding:0 16px 0 0;vertical-align:baseline;overflow-wrap:anywhere}
.sci-table td:first-child a{display:inline-flex;align-items:center;min-height:44px;font-weight:750;color:var(--teal-text);text-decoration:none}
.sci-table th:last-child,.sci-table td:last-child{text-align:left;padding-right:0}
.sci-site{display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px 16px;padding:6px 0;border-top:1px solid var(--line);font-size:14px}
.sci-site:first-of-type{border-top:0}
.sci-site-name{font-weight:650}
.sci-site-acids,.sci-rating{text-align:right;min-width:0;overflow-wrap:anywhere}
.sci-block:has(> .sci-sites-head){display:grid;grid-template-columns:minmax(0,max-content) minmax(0,max-content);justify-content:start;column-gap:16px;align-items:baseline;max-width:100%}
.sci-block:has(> .sci-sites-head)> .sci-head{grid-column:1/-1}
.sci-sites-head,.sci-block:has(> .sci-sites-head)> .sci-site{grid-column:1/-1;display:grid;grid-template-columns:subgrid;align-items:baseline;min-width:0}
.sci-site:has(.sci-site-acids) .sci-site-acids,.sci-sites-head .sci-acids-lab{text-align:left;min-width:0}
@media(min-width:1440px){
  .sci-table td{padding:0 16px 0 0}
  .sci-table td:first-child a{min-height:32px}
}
.sci-tissues{text-align:left;min-width:0;overflow-wrap:anywhere}
.sci-site:has(.sci-tissues){justify-content:flex-start;gap:4px 12px}
.sci-site:has(.sci-rating){flex-wrap:nowrap;align-items:flex-start}
.sci-site:has(.sci-rating) .sci-site-name{flex:1 1 auto;min-width:0;line-height:1.45;padding-top:2px}
.sci-rating{flex:none}
.sci-rating a{display:inline-flex;align-items:flex-start;justify-content:flex-end;min-height:44px;color:var(--teal-text);font-weight:650;text-decoration:none;line-height:1.45}
.sci-sites-head{padding:0 0 2px}
.sci-acids-lab{display:block;font-size:12px;font-weight:500;color:var(--muted);text-align:left}
.sci-level{color:var(--muted);min-width:4.5rem}
.sci-counts{margin:4px 0;font-weight:700}
.sci-line,.sci-empty{margin:4px 0 0;font-size:13px;line-height:1.45;color:var(--muted);overflow-wrap:anywhere}
.sci-paths-all{margin:0}
.sci-paths-all>summary{display:flex;align-items:baseline;justify-content:space-between;gap:12px;min-height:44px;cursor:pointer;list-style:none;font-weight:700}
.sci-paths-all>summary>span:first-child{font-size:15px;line-height:1.2}
.sci-paths-all>summary::-webkit-details-marker{display:none}
.sci-paths{list-style:none;margin:0;padding:0}
.sci-paths li{border-top:1px solid var(--line);min-width:0}
.sci-paths li:first-child{border-top:0}
.sci-paths a{display:flex;align-items:center;min-height:44px;padding:4px 0;color:var(--teal-text);text-decoration:none}
.sci-paths a:hover{text-decoration:underline;text-underline-offset:3px}
.sci-sources{margin:12px 2px 0;font-size:12px;line-height:1.45;color:var(--muted)}
.sci-sources a{display:inline-flex;align-items:center;min-height:44px;color:var(--teal-text)}
@media(max-width:640px){
  .sci-row{grid-template-columns:1fr;gap:6px}
  .sci-site-acids,.sci-rating{text-align:right}
  .sci-site:has(.sci-site-acids) .sci-site-acids{text-align:left}
  .sci-site:has(.sci-tissues){flex-direction:column;align-items:flex-start;gap:2px}
  .sci-tissues{text-align:left;width:100%}
  .sci-table td:first-child a{min-height:44px}
  .sci-table th:last-child,.sci-table td:last-child{text-align:left}
}
@media print{
  .sci-sheet{break-inside:auto}
  .sci-shape-link,.sci-paths-all>summary .sci-more-link{display:none!important}
  .sci-paths-all>summary{display:block}
  .sci-paths-all .sci-paths{display:block!important}
}
"""

# One "Show on the shape" for every listed site. Load the gold view named in #shape-3d-open's data-view,
# then call Moonlight3D.showAll(the link). sites are omitted, so SCI3b reads every data-gold on the page.
# data-show-all-sites is not set: the function and the attribute together would open the view twice.
# Until that script is on the same build, showAll is missing and the tap opens the gold view as View in 3D does.
SHEET_JS = (
    '(function(){var b=document.getElementById("sci-show-shape"),open=document.getElementById("shape-3d-open");'
    'if(!b||!open)return;var asked=false;'
    'function ready(){if(window.Moonlight3D&&window.Moonlight3D.showAll)window.Moonlight3D.showAll(b);'
    'else if(window.Moonlight3D)window.Moonlight3D(open);else open.click()}'
    'b.addEventListener("click",function(){if(window.Moonlight3D){ready();return}if(asked)return;asked=true;'
    'var s=document.createElement("script");s.src=open.getAttribute("data-view");s.async=true;'
    's.onload=function(){asked=false;ready()};s.onerror=function(){asked=false;open.click()};'
    'document.head.appendChild(s)})})();'
)

