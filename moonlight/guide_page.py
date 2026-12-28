"""Ticket HP-6. The guide at its own address, /guide, drawn on the server.

Behind GUIDE_PAGE_ENABLED (api.py). Off: /guide is the plain 404 of an address
the site never had, and every other page is byte for byte what it was.

The outline is step 4 of the HP1 study (MAIN 8, 5 Dec 2026). One short part for
each kind of page, in this order:

     1 idea           The idea                       kept
     2 kinds          Three kinds of page            new
     3 finding        Finding a page                 rewritten from "Three steps"
       departments    Browsing by hospital department (beta)   GUIDE1; only with DOCTOR_VIEW_ENABLED on
     4 tabs           The three tabs                 kept
     5 disease-page   Reading a disease page         kept, with the folded boxes added
     6 medicine-page  Reading a medicine page        new; only with MEDICINE_PAGES_ENABLED on
     7 protein-page   Reading a protein page         new; only with PROTEIN_PAGES_ENABLED on
     8 limits         What Moonlight can and cannot tell you   kept
     9 missing        Why a name may be missing      new, replaces "Missing a medicine?"
   10  typed          What Moonlight does with what you type   AF3: Words, Visits, Reports (was "Where the facts come from")
       what-changed   What changed                   GUIDE1
    11 corrections    Changes made by hand           new, short
       sources        Sources                        new (MAIN 8): one row per source, its licence and credit;
                                                     GUIDE1: a closed fold, after "Changes made by hand"
    12 contact        Contact                        kept

Kept words are never typed again here: they are read out of the guide inside
web/index.html (the same file, the same markup), so the two can never differ.
A part the switches leave out is not drawn at all: the guide never describes a
page the site does not have.

H21, "How to read this page", replaces "How to read a card" on a disease page
and is added to a medicine page, each landing on its own part. A protein page
gets protein_link() once protein pages exist.

Ticket GUIDE1 (MAIN 17; words signed by Shreshth, 26 Dec 2026): "Folded boxes" and "Sources" are closed folds, and a
link to /guide#sources opens Sources (FOLD_SCRIPT; with scripts off, GP_CSS shows the rows). A line about a page
or a box behind a switch is drawn only when render()'s `also` names it; also_on() reads the switches.

Every sentence below marked UNSIGNED is new. Kashish signs them before the
switch goes on.
"""

import functools
import html
import os
import re
from typing import FrozenSet, List

from moonlight import (approval_years, clingen_dosage, clingen_validity, department_pages, description_credits,
                       disease_page, drawings, hpa_tissue, medicine_page, orphanet_facts, science_box)
from moonlight.disease_page import BRAND, SITE, esc

SETTING = "GUIDE_PAGE_ENABLED"
PATH = "/guide"
# GUIDE1. What a new line is about -> the switch of that page or box.
ALSO = {"add": "AGENTS_PAGE_ENABLED", "trials": "TRIALS_PAGE_ENABLED", "expanded": "EXPANDED_ACCESS_ENABLED",
        "science": "SCIENTIST_VIEW_ENABLED", "departments": "DOCTOR_VIEW_ENABLED", "alerts": "DOCTOR_ALERTS_ENABLED"}
DISEASE_PART, MEDICINE_PART, PROTEIN_PART = "disease-page", "medicine-page", "protein-page"


def enabled() -> bool:
    return _on(SETTING)


def _on(setting: str) -> bool:
    return os.environ.get(setting, "").strip().lower() in ("1", "true", "on", "yes")


def also_on() -> FrozenSet[str]:
    """GUIDE1: the names in ALSO whose switch is on."""
    return frozenset(name for name, setting in ALSO.items() if _on(setting))


# ---------------------------------------------------------------- the words
# H21 is the HP1 study's draft (step 6). Every line in this block is UNSIGNED.
H21 = "How to read this page"
TITLE = "How to use Moonlight"  # kept: today's eyebrow and the guide's aria-label

KINDS_TITLE = "Three kinds of page"
KINDS_THREE = ("Moonlight has pages for diseases, medicines and proteins. "
               "They hold the same facts, seen from three ends.")
# Without protein pages the outline's sentence would not be true; this is the same sentence for two.
KINDS_TWO = ("Moonlight has pages for diseases and medicines. "
             "They hold the same facts, seen from two ends.")  # AF3 (MAIN 8): protein pages off
KINDS_PRINT = "Print this page gives a dated copy with the source of each card."  # GUIDE1
# Medicine pages off too: one kind is no "kinds of page". The part is not drawn.
NAMES = {"medicine": "Medicines", "protein": "Proteins", "disease": "Diseases"}  # H16, cleared 5 Dec

DOT = '<span class="gp-dot" aria-hidden="true">·</span>'
FINDING_TITLE = "Finding a page"
FINDING_1 = "Search by name, or browse A to Z."
FINDING_2 = "The search knows other names and short forms."
# Kept from "Three steps": "Not sure? Moonlight asks “Did you mean?”" and "Moonlight never picks for you."
FINDING_KEPT = ("Not sure? Moonlight asks “Did you mean?”", "Moonlight never picks for you.")
FINDING_ADD = ("An AI assistant can read the same pages through Moonlight's connector. "
               "How to add it: {link}.")  # GUIDE1

# GUIDE1. A part of its own, after "Finding a page".
DEPARTMENTS_TITLE = "Browsing by hospital department (beta)"
DEPARTMENTS_LINE = ("{link} groups diseases the way a hospital does, such as Cardiology. Each department page counts its "
                    "diseases with an approved medicine and with a recruiting trial. A disease page says which "
                    "department it is in.")
DEPARTMENTS_EMAIL = "You can ask for one email a week about a department."

TABS_SAME = "They mean the same on disease and medicine pages."  # AF3 C: protein pages have no tabs
# GUIDE1. Under "New clues". The last sentence is this one because /corrections does not list the left-out pairs.
CLUES_LEFT_OUT = ("Some medicines are left out because they push the protein the wrong way for this disease. The page "
                  "says how many. The full list is in Moonlight's public code.")

DISEASE_TITLE = "Reading a disease page"
TILES_TITLE = "The numbers at the top"
TILES_LINE = "Each number counts what is on the page. Tap one to go there."
BOXES_TITLE = "Folded boxes"
BOXES_LINE = "Some medicines are kept in folded boxes at the bottom of the Approved tab. Tap a box to open it."
BOX_WIDER = "Approved for a group this disease belongs to, not for this exact disease. Not a new clue."
BOX_NO_REGULATOR = "Kept apart from the main list. The box never opens by itself."
BOX_WRONG = "Each card carries a red warning. This box never opens by itself."  # AF3: not the sentence of the box above
# GUIDE1. The other boxes, each a line of its own.
BOXES_MORE = (
    ("Approved for a narrower disease:", "medicines approved for a kind of this disease, not for all of it."),
    ("On the In trials tab,", "three more boxes, some open and some folded: medicines not acting on the most linked "
                              "proteins; medicines not approved anywhere yet; medicines found only on "
                              "ClinicalTrials.gov."),
    ("On New clues:", "clues that push the opposite way to the approved medicines sit in a folded box at the bottom."),
)
TRIALS_PAGE_LINE = "The {link} page lists recruiting trials for any disease, by country."
TRIAL_ROW_LINES = (
    "A row names the trial's sponsor, as the register gives it. A sponsor's name is not a recommendation.",
    "If a trial stopped early, was paused or was withdrawn, the row may give the reason in a few words. The sponsor "
    "wrote the reason on the register, and Open Targets' program sorted it into a group. We read every reason sorted "
    "under safety, and removed those the register's words did not support. One trial stopping says nothing certain "
    "about the medicine.",
)
EXPANDED_TITLE = "Expanded access records"
EXPANDED_LINE = ("Some disease pages have a box with this name. Each record is a register entry saying a company or "
                 "hospital may give a medicine that is still being studied to a patient outside a trial. A record is "
                 "not an offer and not advice. A doctor has to ask. All records: {link}.")

MEDICINE_TITLE = "Reading a medicine page"
MEDICINE_LINE = ("A medicine page is a disease page turned around. The same three tabs list diseases "
                 "where a disease page lists medicines.")
MEDICINE_EXAMPLE = "A real medicine page, from the top. Follow the gold letters."
MEDICINE_KEY = (
    ("A", "The medicine. Its salt forms are the same medicine, listed inside it."),
    ("B", "The first approval the database records, with its source"),
    ("C", "The molecule. A medicine made of protein says “{protein}” instead."),
)
MEDICINE_WIDER = "On a medicine page, “{title}” holds the diseases that list it only for a wider group."
MEDICINE_SHORT = ("A medicine withdrawn in some country that no disease page shows has a short page: "
                  "where and when it was withdrawn, and the sources.")
EXAMPLE_MEDICINE = ("CHEMBL192", "Sildenafil")  # a medicine with a page, a drawing and a first-approved year

PROTEIN_TITLE = "Reading a protein page"
PROTEIN_LINES = (
    "The medicines that act on it, each with Up, Down or Unknown. Up or down is not good or bad.",
    "The diseases whose own pages list it among their most linked proteins.",  # AF3 D
    "The picture is a computer prediction.",
)
PROTEIN_VIEW = "View in 3D opens the shape so you can turn it."  # GUIDE1
# Ticket SCI3c (MAIN 18, 28 Dec 2026): "For scientists" is a tab, linked to the ERBB2 example.
# GUIDE1: only with the scientist view on. MAIN confirms Shreshth's signature on the new sentence before merge.
PROTEIN_SCIENCE_EXAMPLE = "/protein/erbb2?box=science"
PROTEIN_SCIENCE = (
    "{link} is a tab with the protein's ids, its size, structures measured in a lab, and its binding "
    "sites.",
    "Show on the shape marks the site in gold.",
)

MISSING_TITLE = "Why a name may be missing"
MISSING_LINES = (
    ("Not approved for any disease.", "Moonlight shows only medicines approved for at least one disease."),
    ("Withdrawn.", "A medicine withdrawn in any country is left out, unless a regulator approved it for that "
                   "disease."),
    ("A brand name.", "Moonlight does not list brand names."),  # H20; K6 still open
    ("Not recorded yet.", "The database does not have it yet."),
    ("Not in the A to Z.", "Some pages exist but are not listed. The search still finds them."),
)

# Ticket HP-6, MAIN 8's change: the Sources part. One row per source: its name, MAIN 8's descriptor
# (exact), then the licence and the credit that licence asks for, in small type. No sentence, no logo,
# nothing that suggests a source endorses, checks or partners with Moonlight.
# Where each licence and credit line comes from:
#   Open Targets   CC0 1.0: platform-docs.opentargets.org/licence (read 5 Dec). CC0 asks for no credit.
#   ClinicalTrials.gov  its terms page draws only with a script and could not be read: the row names the
#                  page, and no licence is claimed until a person reads it.
#   ChEMBL         DR1's own credit line (drawing_words.json); CC BY-SA 3.0 confirmed on ChEMBL's About page.
#   UniProt        the guide's kept line "Written by UniProt, read through Open Targets. CC BY 4.0."
#   AlphaFold      PV-1's W156 credit (protein_shape_words.json), as it stands; PV-1 still checks it.
#   Reactome, gnomAD  SCI2's two source lines (science_box.SOURCE_REACTOME, SOURCE_GNOMAD).
#   FDA            openFDA: CC0 1.0 (open.fda.gov/license, read 5 Dec), the approval years' US source.
#                  Labels and boxed warnings are read on DailyMed; NLM asks for "Source: National Library
#                  of Medicine." (nlm.nih.gov/web_policies.html, read 5 Dec).
#   EMA            "provided that EMA is always acknowledged as the source" (ema.europa.eu legal notice).
#   PMDA           Public Data License 1.0; "Source: Pharmaceuticals and Medical Devices Agency (PMDA)
#                  website (relevant page URL)" (pmda.go.jp/english/0013.html). Each card links its page.
# The regulators named are the three the hand lists and approval_years.json cite for approvals and
# boxed warnings.
#   HGNC           the protein symbols and names (protein pages only). CC0, as AF3 states it; SRC2 writes it
#                  CC0 1.0, its full name.
SOURCES_TITLE = "Sources"
SOURCES = (
    ("Open Targets", "Diseases, medicines, proteins, links", "CC0 1.0."),
    ("ClinicalTrials.gov", "Trials and recruiting status",
     'Terms: <a href="https://clinicaltrials.gov/about-site/terms-conditions">ClinicalTrials.gov terms and conditions</a>.'),
    ("ChEMBL", "Molecule structures for drawings", "Drawn by Moonlight from ChEMBL data (CC BY-SA 3.0)."),
    # SCI3c: these two credits stay here when they leave the protein page. Both CC BY 4.0.
    ("UniProt", "What each protein does", "Written by UniProt, read through Open Targets. CC BY 4.0."),
    ("HGNC", "Protein symbols and names", "CC0 1.0."),  # SRC2: the licence's full name
    ("AlphaFold", "Predicted protein shapes",
     "Shape from AlphaFold DB, EMBL-EBI. CC BY 4.0. Picture drawn by Moonlight."),
    # SRC4: what the For scientists box reads (ticket SCI2), with that box's own source lines, imported.
    ("Reactome", "The pathways each protein takes part in", science_box.SOURCE_REACTOME),
    ("gnomAD", "How often a gene is found switched off in people", science_box.SOURCE_GNOMAD),
    # SRC2: one row per regulator, where the one "FDA, EMA, PMDA" row was. UNSIGNED: the three descriptors.
    ("FDA", "Approvals and boxed warnings, United States",
     "openFDA: CC0 1.0. Labels read on DailyMed. Source: National Library of Medicine."),
    ("EMA", "Approvals, European Union", "Source: European Medicines Agency."),
    ("PMDA", "Approvals, Japan",
     "Public Data License 1.0. Source: Pharmaceuticals and Medical Devices Agency (PMDA) website, "
     "linked on each card."),
)
PROTEIN_ONLY_SOURCES = ("HGNC", "AlphaFold", "Reactome", "gnomAD")
# Ticket SRC2. A licence name is never broken across a line on /guide and /add: its spaces become
# no-break spaces (U+00A0) and its hyphen a non-breaking hyphen (U+2011), as the characters themselves,
# never as entity codes. unbroken() is the one helper both pages call when they draw a Sources row.
# The MCP's plain text (data_json) keeps plain spaces.
LICENCE_NAMES = ("CC BY-SA 3.0", "CC BY 4.0", "CC0 1.0", "Public Data License 1.0")


def unbroken(text: str) -> str:
    """The text with every licence name in LICENCE_NAMES held together on one line."""
    for name in LICENCE_NAMES:
        text = text.replace(name, name.replace(" ", "\u00a0").replace("-", "\u2011"))
    return text


def credit_plain(credit: str) -> str:
    """A Sources credit as plain text: a link is its words, then its address in brackets."""
    credit = re.sub(r'<a href="([^"]+)">([^<]*)</a>', r"\2 (\1)", credit)
    return html.unescape(re.sub(r"<[^>]+>", "", credit))


def llms_sources_block() -> str:
    """Ticket SRC3: llms.txt Sources bullets, one per SOURCES row."""
    return "\n".join(f"- {name}: {what}. {credit_plain(credit)}" for name, what, credit in SOURCES)


def source_row(name: str, what: str, credit: str, what_class: str) -> str:
    """One Sources row, the markup /guide (gp-what) and /add (add-what) have always drawn."""
    return f'<li><b>{name}</b> <span class="{what_class}">{what}</span><small>{unbroken(credit)}</small></li>'

# Ticket SRC1. Description authors, drawn on /guide only, and only while
# description_credits.enabled() is on. Not in SOURCES: /add and every MCP
# answer read that tuple and must stay as they were.
# UNSIGNED: the two descriptors. The credit lines are imported, never retyped.
DESCRIPTION_SOURCES = (
    ("Orphanet", "Rare disease descriptions", description_credits.ORPHANET_LINE),  # UNSIGNED
    ("NCI Thesaurus", "Disease descriptions", description_credits.NCIT_LINE),  # UNSIGNED
)

# Ticket SCI1h. Two rows for the scientist view, drawn on /guide only, right after UniProt's own row, and only
# while SCIENTIST_VIEW_ENABLED is on. Not in SOURCES: /add, llms.txt and every MCP answer read that tuple and
# stay as they were. Words signed Shreshth 2026-12-17, logs L18 (UniProt) and L19 (Protein Data Bank).
SCIENTIST_SETTING = ALSO["science"]
SCIENTIST_SOURCES = (
    ("UniProt", "Protein ids, sizes and binding sites", science_box.SOURCE_UNIPROT),  # L18; GUIDE1: L14's line
    ("Protein Data Bank", "Lab-measured protein structures", science_box.SOURCE_PDB),  # L19; GUIDE1: L14's line
)


# Ticket INT6 (MAIN 18). ClinGen's row, after those two, only while CLINGEN_DOSAGE_ENABLED is on. Not in SOURCES, for the
# same reason. Words signed Shreshth 2026-12-26, log L42.
CLINGEN_SOURCE = ("ClinGen", "Gene dosage rulings", "CC0 1.0.")


def _clingen_source():
    """Ticket INT9 (MAIN 18): one ClinGen row, never two. Its descriptor names what each switch draws, in the order the
    two tickets came: INT6's gene dosage rulings, then INT9's gene and disease validity (clingen_validity.GUIDE_WHAT,
    UNSIGNED). None while both switches are off; with INT6's alone the row is byte for byte INT6's."""
    name, what, credit = CLINGEN_SOURCE
    said = [part for part, on in ((what, clingen_dosage.enabled()),
                                  (clingen_validity.GUIDE_WHAT, clingen_validity.enabled())) if on]
    return (name, ", ".join(said), credit) if said else None


# Ticket INT8 (MAIN 18). The credit line Orphanet asks for, drawn only while ORPHANET_FACTS_ENABLED is on, with the date of
# the files read. It joins the small print of the Orphanet row where that row is drawn, and has a row of its own, with no
# descriptor, where it is not. Not in SOURCES, for the same reason.
ORPHANET_FACTS_SOURCE = ("Orphanet", "Orphadata Science: Free access data from Orphanet. © INSERM 1999. "
                         "Available on https://sciences.orphadata.com/. Data version {version}.")


def scientist_view_enabled() -> bool:
    """The switch. Unset, empty, or anything but 1/true/on/yes: off."""
    return _on(SCIENTIST_SETTING)

# GUIDE1. Words /guide adds to a source's credit. Not in SOURCES: /add, llms.txt and the MCP read that tuple.
GUIDE_CREDITS = {"FDA": "Approval years also read from the FDA Purple Book."}
# GUIDE1. The smaller list under the sources.
LINKED_TITLE = "Records we link to"
LINKED_LINE = "These are linked from cards as evidence. Moonlight does not copy their data."
LINKED_SOURCES = ("Therapeutic Target Database", "USAN drug-name finder", "eMC, the UK medicines compendium",
                  "Federal Register", "Company statements")


# AF3 F, G. Sources is the one LIST of sources. The rows of "Where the facts come from" that named one
# (Facts, Trials, Protein descriptions) are gone, and "Recruiting now" is not moved anywhere: what it said is on
# the tab. Words, Visits and Reports are a part of their own. UNSIGNED: the part's heading and the Words row.
# G (MAIN 8): "may be sent", because /search sends typed text to Gemini only from its nothing-found page,
# while the older /api/search sends it to Gemini and Open Targets on every search.
TYPED_TITLE = "What Moonlight does with what you type"
TYPED_WORDS = "What you type may be sent to Gemini and to Open Targets to find names. So type no names or private details."

# GUIDE1. A part of its own, before "Changes made by hand".
CHANGED_TITLE = "What changed"
CHANGED_LINE = ("What changed lists the differences between two releases of the database, and our own corrections. "
                "It is not news of new approvals. Every change: {link}.")

CORRECTIONS_TITLE = "Changes made by hand"
CORRECTIONS_LINES = (
    "Some entries are changed by hand, after a person reads a regulator's official label.",
    "Every change made by hand is listed: {link}.",  # H11
    "A red warning on a card means the database's entry looks like a mistake. "
    "A person has read the official label, or a doctor has told us.",
    "Seen a mistake? Tap Report on a card, or write to us.",
)

# Only the new parts. Everything else is web/index.html's own guide CSS.
GP_CSS = """
/* ---- Ticket HP-6: the guide at /guide. Only the new parts. ---- */
body[data-page="guide"] .main{padding-top:24px}
.guide.gp{margin-block:0}
.guide>.gp-part{scroll-margin-top:16px}
.gp-kinds{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:14px 0 0;font-weight:700}
.gp-kinds a{display:inline-flex;align-items:center;min-height:44px;color:var(--teal-text)}
.gp-kinds .arrow{color:var(--teal)}
.gp-lines{display:grid;gap:8px}
.gp-lines li{color:var(--muted);font-size:14px;line-height:1.45}
.gp-lines b{color:var(--navy);font-weight:700}
.gp-lines a{display:inline-flex;align-items:center;min-height:44px;color:var(--teal-text)}
.gp-az{display:inline-block;white-space:nowrap;vertical-align:middle}
.gp-az-item{display:inline-flex;align-items:center}
.gp-az-item .gp-dot{margin:0 8px}
.gp-med{background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}
.gp-med h3{font-size:22px;letter-spacing:-.035em}
.gp-med .med-head{gap:12px}
.gp-med .med-drawing{width:auto;max-width:50%}
.gp-med .mol,.gp-med .mol-pic svg.mol-svg{width:160px;max-width:100%}
.gp-med .mol-pic>.k{position:absolute;top:0;left:-6px}
.gp-med .med-drawing .mol-credit{white-space:normal;text-align:left}
.gp-sources{list-style:none;margin:0;padding:0;border-top:1px solid var(--line)}
.gp-sources li{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 10px;padding:10px 0;border-bottom:1px solid var(--line);font-size:14px}
.gp-sources b{font-weight:700;color:var(--navy)}
.gp-sources .gp-what{color:var(--muted)}
.gp-sources small{flex-basis:100%;font-size:12px;line-height:1.45;color:var(--muted)}
.gp-sources small a{display:inline-flex;align-items:center;min-height:44px;margin:-13px 0;color:var(--teal-text)}  /* FTR1: the 44 px tap area overlaps the row's padding, so the row is as tall as ChEMBL's */
/* ---- Ticket GUIDE1 ---- */
.guide a.gp-in{display:inline;min-height:0;padding:14px 0;color:var(--teal-text)}  /* a 44 px tap inside a sentence */
.guide .gp-fold>summary :is(h2,h3){display:inline;margin:0}
.guide .gp-fold>.guide-trial-line{margin:0 0 8px}
.gp-tri{display:inline-block;width:10px;height:12px;margin:0 11px 0 3px;background:currentColor;clip-path:polygon(0 0,100% 50%,0 100%)}
.gp-fold[open]>summary .gp-tri{transform:rotate(90deg)}
.gp-boxes{margin:26px 0 0!important}
.gp-fold:not([open])>summary .gp-close,.gp-fold[open]>summary .gp-open{display:none!important}
.gp-linked h3{margin:20px 0 4px;color:var(--navy)}
.gp-linked p,.gp-linked li{font-size:12px;line-height:1.45;color:var(--muted)}
.gp-linked ul{list-style:none;margin:6px 0 0;padding:0;display:grid;gap:4px}
/* Paper has both folds' words, and so has a visitor with scripts off who comes for /guide#sources. */
@media print{.gp-fold::details-content{content-visibility:visible!important;display:block!important;height:auto!important}}
@media (scripting:none){#sources:target .gp-fold::details-content{content-visibility:visible;display:block;height:auto}}
"""

# GUIDE1. A link to /guide#sources opens the fold: from another page, from this page's own footer, and again after
# a visitor has closed it.
FOLD_SCRIPT = """<script>
(function () {
  var part = document.getElementById("sources"), fold = part && part.querySelector("details");
  if (!fold) return;
  function arrive() {
    if (location.hash !== "#sources") return;
    fold.open = true;
    part.scrollIntoView({behavior: "instant"});
  }
  document.addEventListener("click", function (event) {
    if (event.target.closest && event.target.closest('a[href$="#sources"]')) fold.open = true;
  });
  window.addEventListener("hashchange", arrive);
  arrive();
})();
</script>
"""


# ------------------------------------------------- today's guide, read once

HOME_FILE = disease_page.PAGE_FILE


@functools.lru_cache(maxsize=1)
def _today() -> str:
    page = HOME_FILE.read_text(encoding="utf-8")
    return page[page.index('<section id="guide"'):page.index("<!-- end of the guide -->")]


def _kept(pattern: str) -> str:
    found = re.search(pattern, _today(), re.S)
    if found is None:  # the home file changed under the guide: fail loudly, never draw a guide with a hole
        raise ValueError(f"web/index.html's guide has no {pattern!r}")
    return found.group(1)


def _with_evidence(card: str) -> str:
    """Today's card writes its gene line with the page script. Here it is written on the server,
    with the disease page's own words (engine.EVIDENCE_START and EVIDENCE_NAMES)."""
    def write(found):  # the data attribute is only for today's script: none runs here
        line = disease_page._evidence_line({"evidence": found.group(2).split()})
        return '<p class="protein-evidence">' + line
    return re.sub(r'(<p class="protein-evidence" data-guide-evidence="([^"]*)">)', write, card, count=1)


# ------------------------------------------------------------------ the parts

def _part(key: str, title: str, body: str, extra_class: str = "") -> str:
    return (f'<section id="{key}" class="gp-part{extra_class}" aria-labelledby="{key}-title">'
            f'<h2 id="{key}-title">{title}</h2>{body}</section>')


def _lines(lines) -> str:
    return '<ul class="gp-lines">' + "".join(f"<li>{line}</li>" for line in lines) + "</ul>"


def _link(href: str, name: str) -> str:
    """GUIDE1: a link inside a sentence."""
    return f'<a class="gp-in" href="{href}">{name}</a>'


def _para(text: str) -> str:
    return f'<p class="guide-trial-line">{text}</p>'


def _fold(heading: str, body: str, extra_class: str = "") -> str:
    """GUIDE1: a closed fold, the site's own folded box."""
    return (f'<details class="wider-box gp-fold{extra_class}"><summary><i class="gp-tri" aria-hidden="true"></i>{heading}'
            f'<span data-part="tap" class="gp-open">{disease_page.TAP_OPEN}</span>'
            f'<span data-part="tap" class="gp-close">{disease_page.TAP_CLOSE}</span></summary>{body}</details>')


def _after(text: str, line: str, new: str) -> str:
    """The text with `new` straight after the kept paragraph that holds `line`."""
    if text.count(line + "</p>") != 1:  # as _kept: never a guide with a hole
        raise ValueError(f"web/index.html's guide does not have this line once: {line!r}")
    return text.replace(line + "</p>", f"{line}</p>{new}", 1)


def _idea() -> str:
    inner = _kept(r'<section class="idea" aria-labelledby="guide-idea-title">\s*(<h2.*?)\s*</section>')
    return f'<section id="idea" class="gp-part idea" aria-labelledby="guide-idea-title">{inner}</section>'


def _kinds(medicines_on: bool, proteins_on: bool) -> str:
    if not medicines_on:
        return ""
    sentence = KINDS_THREE if proteins_on else KINDS_TWO
    links = {"medicine": "/medicines" if medicines_on else None, "protein": "/proteins" if proteins_on else None,
             "disease": "/diseases"}
    shown = [k for k in ("medicine", "protein", "disease")
             if k == "disease" or (k == "medicine" and medicines_on) or (k == "protein" and proteins_on)]
    names = [f'<a href="{links[k]}">{NAMES[k]}</a>' if links[k] else f"<span>{NAMES[k]}</span>" for k in shown]
    picture = '<span class="arrow" aria-hidden="true">→</span>'.join(names)
    return _part("kinds", KINDS_TITLE, f'<p class="guide-sub">{sentence}</p><p class="gp-kinds">{picture}</p>'
                 + _para(KINDS_PRINT))


def _a_to_z(medicines_on: bool, proteins_on: bool) -> str:
    """The A to Z links as one group. Each item after the first carries its own dot, and the group
    never breaks across lines, so no line begins or ends with a dot."""
    kinds = [("disease", "/diseases")] + ([("medicine", "/medicines")] if medicines_on else []) \
        + ([("protein", "/proteins")] if proteins_on else [])
    items = "".join(f'<span class="gp-az-item">{"" if i == 0 else DOT}<a href="{href}">{NAMES[kind]}</a></span>'
                    for i, (kind, href) in enumerate(kinds))
    return f'<span class="gp-az">{items}</span>'


def _finding(medicines_on: bool, proteins_on: bool = False, add_on: bool = False) -> str:
    lists = _a_to_z(medicines_on, proteins_on)
    add = [FINDING_ADD.format(link=_link("/add", "Add"))] if add_on else []
    return _part("finding", FINDING_TITLE,
                 _lines([f"{FINDING_1} {lists}", f"{FINDING_2} {FINDING_KEPT[0]}", FINDING_KEPT[1], *add]))


def _departments(alerts_on: bool) -> str:
    text = DEPARTMENTS_LINE.format(link=_link(department_pages.PATH, "Departments"))
    return _part("departments", DEPARTMENTS_TITLE, _lines([text + (f" {DEPARTMENTS_EMAIL}" if alerts_on else "")]))


def _tabs(medicines_on: bool) -> str:
    notes = _kept(r'<h2 id="guide-tabs-title">The three tabs</h2>\s*(<div class="tab-notes">.*?</div>\s*</div>)'
                  r'\s*</section>')
    notes = _after(notes, "Worth reading about.", f"<p>{CLUES_LEFT_OUT}</p>")
    same = f'<p class="guide-sub">{TABS_SAME}</p>' if medicines_on else ""
    return _part("tabs", "The three tabs", same + notes)


# GUIDE1. Doxapram's number and records on the live page, 26 Dec 2026; web/index.html's picture still says 6 and 8.
EXAMPLE_RANK, EXAMPLE_RECORDS = 4, 5


def _disease(also: FrozenSet[str] = frozenset()) -> str:
    card = _kept(r'<h2 id="guide-card-title">How to read a card</h2>\s*(.*?)\s*</section>\s*<section '
                 r'aria-labelledby="guide-limits-title">')
    card = _with_evidence(card)
    card, found = re.subn(r'<span class="rank">\d+</span>', f'<span class="rank">{EXAMPLE_RANK}</span>', card)
    card, records = re.subn(r'<span class="reports">\d+ ', f'<span class="reports">{EXAMPLE_RECORDS} ', card)
    if (found, records) != (1, 1):
        raise ValueError("web/index.html's example card does not have one number and one count of records")
    if "trials" in also:
        card = _after(card, "Being listed is not advice to join a trial. Talk to your doctor first.",
                      _para(TRIALS_PAGE_LINE.format(link=_link("/trials", "Trials"))))
    card += "".join(_para(line) for line in TRIAL_ROW_LINES)
    if "expanded" in also:
        card += (f'<h3 class="guide-part-title">{EXPANDED_TITLE}</h3>'
                 + _para(EXPANDED_LINE.format(link=_link("/expanded-access", "Expanded access"))))
    boxes = _lines([f"<b>{disease_page.WIDER_TITLE}.</b> {BOX_WIDER}",
                    f"<b>{disease_page.NO_REGULATOR_TITLE}</b> {BOX_NO_REGULATOR}",
                    f"<b>{disease_page.WRONG_TITLE}</b> {BOX_WRONG}",
                    *(f"<b>{name}</b> {line}" for name, line in BOXES_MORE)])
    body = (f'<h3 class="guide-part-title">{TILES_TITLE}</h3><p class="guide-trial-line">{TILES_LINE}</p>'
            f'<h3 class="guide-part-title" id="guide-card-title">{disease_page.CARD_HELP}</h3>{card}'
            + _fold(f"<h3>{BOXES_TITLE}</h3>", f"{_para(BOXES_LINE)}{boxes}", " gp-boxes"))
    return _part(DISEASE_PART, DISEASE_TITLE, body)


def _still_drawing(chembl_id: str, name: str) -> str:
    svg = drawings.load(chembl_id)
    if svg is None:
        return ""
    svg = re.sub(r' data-mol="[^"]*"', "", svg, count=1)
    svg = re.sub(r"<title>.*?</title>", lambda _: f"<title>{esc(drawings.title_for(name))}</title>", svg, count=1)
    return (f'<div class="med-drawing"><div class="mol"><div class="mol-pic">{svg.strip()}</div>'
            f'<p class="mol-credit">{esc(drawings.WORDS["credit"]["text"])}</p></div></div>')


def _medicine() -> str:
    chembl_id, name = EXAMPLE_MEDICINE
    first = approval_years.load().get(chembl_id)
    year = disease_page._first_year_line({"first_approved": first}) if first else ""
    year = re.sub(r'<a href="[^"]*" class="source-link">(.*?)</a>', r'<span class="source-link">\1</span>', year)  # a still
    kind = medicine_page._kind_label().replace(' id="kind"', "", 1)  # the page's own label; one id per page
    year = year.replace("</p>", ' <span class="k" aria-label="B">B</span></p>', 1)
    drawing = _still_drawing(chembl_id, name).replace(
        '<div class="mol-pic">', '<div class="mol-pic"><span class="k" aria-label="C">C</span>', 1)
    head = (f'<div class="med-head"><div class="med-title">{kind}'
            f'<h3>{esc(name)} <span class="k" aria-label="A">A</span></h3>{year}</div>{drawing}</div>')
    key = "".join(f'<li><span class="k" aria-hidden="true">{letter}</span>'
                  f'<span>{words.format(protein=medicine_page.PROTEIN_MEDICINE)}</span></li>'
                  for letter, words in MEDICINE_KEY)
    picture = (f'<div class="card-key"><div class="gp-med" role="img" aria-label="{esc(MEDICINE_EXAMPLE)}">{head}'
               f'</div><ul class="key">{key}</ul></div>')
    body = (f'<p class="guide-sub">{MEDICINE_LINE}</p><p class="guide-sub">{MEDICINE_EXAMPLE}</p>{picture}'
            f'<p class="guide-trial-line">{MEDICINE_WIDER.format(title=disease_page.WIDER_TITLE)} '
            f'{medicine_page.WIDER_FIRST_LINE}</p>'
            f'<p class="guide-trial-line">{MEDICINE_SHORT}</p>')
    return _part(MEDICINE_PART, MEDICINE_TITLE, body)


def _protein(science_on: bool = False) -> str:
    science = ()
    if science_on:
        science = (PROTEIN_SCIENCE[0].format(
            link=_link(PROTEIN_SCIENCE_EXAMPLE, "For scientists")), PROTEIN_SCIENCE[1])
    return _part(PROTEIN_PART, PROTEIN_TITLE,
                 _lines([*PROTEIN_LINES, PROTEIN_VIEW, *science]))


def _limits() -> str:
    pair = _kept(r'<h2 id="guide-limits-title">What Moonlight can and cannot tell you</h2>\s*'
                 r'(<div class="pair">.*?</ul></div>\s*</div>)')
    return _part("limits", "What Moonlight can and cannot tell you", pair)


def _missing() -> str:
    return _part("missing", MISSING_TITLE, _lines(f"<b>{a}</b> {b}" for a, b in MISSING_LINES))


def _row(name: str) -> str:
    """One kept row of today's "Where the facts come from", by its bold name."""
    return _kept(rf'(<li><div><b>{re.escape(name)}\.</b>.*?</li>)')


def _typed() -> str:
    """AF3 F: what is left of "Where the facts come from": Words (G), Visits and Reports, as they were."""
    words = f"<li><div><b>Words.</b> <span>{TYPED_WORDS}</span></div></li>"
    return _part("typed", TYPED_TITLE, f'<ul class="limits">{words}{_row("Visits")}{_row("Reports")}</ul>')


def _add_orphanet_facts(items: list) -> None:
    """Ticket INT8: ORPHANET_FACTS_SOURCE, in the Orphanet row already there or in one of its own."""
    name, credit = ORPHANET_FACTS_SOURCE
    credit = credit.format(version=orphanet_facts.data_day())
    for place, (other, what, said) in enumerate(items):
        if other == name:
            items[place] = (other, what, f"{said} {credit}")
            return
    items.append((name, "", credit))


def _sources(proteins_on: bool) -> str:
    items = []
    clingen = _clingen_source()
    for name, what, credit in SOURCES:
        if proteins_on or name not in PROTEIN_ONLY_SOURCES:
            items.append((name, what, f"{credit} {GUIDE_CREDITS[name]}" if name in GUIDE_CREDITS else credit))
        if name == "Open Targets" and description_credits.enabled():
            items.extend(DESCRIPTION_SOURCES)
        if name == "Open Targets" and orphanet_facts.enabled():
            _add_orphanet_facts(items)
        if name == "UniProt" and scientist_view_enabled():
            items.extend(SCIENTIST_SOURCES)
        if name == "UniProt" and clingen:  # INT9: one ClinGen row, with the descriptor of each switch that is on
            items.append(clingen)
        if name == "UniProt" and hpa_tissue.enabled():  # INT10, after ClinGen's row
            items.append(hpa_tissue.guide_source())
    rows = "".join(source_row(name, what, credit, "gp-what") for name, what, credit in items)
    linked = (f'<div class="gp-linked"><h3>{LINKED_TITLE}</h3><p>{LINKED_LINE}</p><ul>'
              + "".join(f"<li>{name}</li>" for name in LINKED_SOURCES) + "</ul></div>")
    # _part's own shape, with the heading inside the fold's opener
    fold = _fold(f'<h2 id="sources-title">{SOURCES_TITLE}</h2>', f'<ul class="gp-sources">{rows}</ul>{linked}')
    return f'<section id="sources" class="gp-part" aria-labelledby="sources-title">{fold}</section>'


def _changed() -> str:
    return _part("what-changed", CHANGED_TITLE, _lines([CHANGED_LINE.format(link=_link("/changes", "All changes"))]))


def _corrections() -> str:
    link = '<a href="/corrections">Corrections</a>'
    return _part("corrections", CORRECTIONS_TITLE, _lines(line.format(link=link) for line in CORRECTIONS_LINES))


def _contact() -> str:
    inner = _kept(r'<section class="idea strip" aria-labelledby="guide-invite-title">\s*(<h2.*?)\s*</section>')
    return f'<section id="contact" class="gp-part idea strip" aria-labelledby="guide-invite-title">{inner}</section>'


def render(medicines_on: bool = False, proteins_on: bool = False, fingerprint: str = "",
           paper_url: str = "", release: str = "", also: FrozenSet[str] = frozenset()) -> str:
    """The whole /guide page. medicines_on and proteins_on are the two page switches: a part
    for pages the site does not have is not drawn. GUIDE1: also names the other pages and boxes the
    site has (also_on)."""
    intro = _kept(r'<section class="intro">\s*(<div class="eyebrow">.*?</h1>)')
    parts: List[str] = [_idea(), _kinds(medicines_on, proteins_on), _finding(medicines_on, proteins_on, "add" in also),
                        _departments("alerts" in also) if "departments" in also else "", _tabs(medicines_on),
                        _disease(also)]
    if medicines_on:
        parts.append(_medicine())
    if proteins_on:
        parts.append(_protein("science" in also))
    parts += [_limits(), _missing(), _typed(), _changed(), _corrections(), _sources(proteins_on), _contact()]
    parts = [part for part in parts if part]
    sep = "\n    "
    main = (f'<div id="guide" class="guide gp" data-slot="guide" aria-label="{TITLE}">\n    '
            f'<section class="intro">{intro}</section>{sep}{sep.join(parts)}\n  </div>')
    css = GP_CSS + (drawings.CSS + medicine_page.MED_CSS if medicines_on else "")
    head = disease_page._head(f"{TITLE} | {BRAND}", None, f"{SITE}{PATH}", "index", extra_css=css)
    footer = disease_page._footer(fingerprint, paper_url, release)  # HP-1: the one footer
    return disease_page._shell(head, main, footer, ' data-page="guide"', disease_page._umami_only() + FOLD_SCRIPT)


# ------------------------------------------------------- H21 on other pages

def _help(part: str) -> str:
    return f'<p class="card-help" id="card-help"><a href="{PATH}#{part}">{H21}</a></p>'


def protein_link() -> str:
    """For the protein page, once it exists: H21, landing on part 7."""
    return _help(PROTEIN_PART)


_CARD_HELP = f'<a href="/?guide=1">{disease_page.CARD_HELP}</a>'


def with_disease_link(page: str) -> str:
    """A drawn disease page: "How to read a card" becomes H21, landing on part 5. The rest is untouched."""
    if page.count(_CARD_HELP) != 1:
        return page
    return page.replace(_CARD_HELP, f'<a href="{PATH}#{DISEASE_PART}">{H21}</a>', 1)


_TABS_NAV = re.compile(r'(<nav class="tabs" data-slot="tabs" id="tabs"[^>]*>.*?</nav>)', re.S)
_SHORT_END = '</div><div class="page-actions"><a class="ghost-btn new-search"'


def with_medicine_link(page: str) -> str:
    """A drawn medicine page: H21 under the tabs, as on a disease page, landing on part 6. The short
    page of a withdrawn medicine has no tabs: H21 goes under its withdrawal lines."""
    if f"{PATH}#{MEDICINE_PART}" in page:  # HP-1: only its own link; the footer's Sources link is /guide#sources
        return page
    tabs = _TABS_NAV.findall(page)
    if len(tabs) == 1:
        return page.replace(tabs[0], tabs[0] + _help(MEDICINE_PART), 1)
    # R2-MEDICINE: the short page's one action row (Print, Share, New search) now follows its withdrawal lines.
    for end in (_SHORT_END, '</div><div class="page-actions top-actions">'):
        if page.count('<div id="withdrawn">') == 1 and page.count(end) == 1:
            return page.replace(end, _help(MEDICINE_PART) + end, 1)
    return page


_HOME_GUIDE = '<a href="#guide" data-guide>How to use Moonlight.</a>'
_HOME_CARD = f'<a href="#guide-card" data-guide>{disease_page.CARD_HELP}</a>'


def with_home_links(page: str) -> str:
    """The home page's two links into its own guide go to /guide instead. The words of
    "New here? How to use Moonlight." are kept; "How to read a card" becomes H21."""
    if page.count(_HOME_GUIDE) == 1:
        page = page.replace(_HOME_GUIDE, f'<a href="{PATH}">How to use Moonlight.</a>', 1)
    if page.count(_HOME_CARD) == 1:
        page = page.replace(_HOME_CARD, f'<a href="{PATH}#{DISEASE_PART}">{H21}</a>', 1)
    return page
