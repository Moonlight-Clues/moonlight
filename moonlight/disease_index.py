"""Ticket IX1. /diseases: the disease index, drawn on the server, and its search.

The design is DW3 (INDEX_DESIGN.md and the mockups in docs/index_design/,
commit e35c004), copied, not redrawn. Like the contents pages at the front of
a big book: /diseases is the letter grid, /diseases/<letter> lists the names
that start with that letter, and /diseases/search finds a name.

Where the rows come from
    moonlight/disease_index/diseases.json, written while the image is built
    by scripts/build_disease_index.py from moonlight/pages.sqlite, with the
    sitemap's own function (build_sitemap.listed_rows). So the index lists
    exactly the pages the sitemap lists: 3,273 in the 26.09 build. Each row
    keeps the page's slug, its name and its "Also called" names (Open
    Targets' exact synonyms, as the disease page shows them). Nothing is
    asked over the network, when the file is built or when a page is asked for.

Every page works with scripts off: letters, names and the search box are plain
links and a plain form. The look is the live site's own CSS (web/index.html,
read by disease_page), plus the .ix- rules below, which are DW3's.
"""

import collections
import dataclasses
import json
import os
import pathlib
import re
import unicodedata
from typing import Dict, List, Optional, Sequence, Tuple

from moonlight import disease_page
from moonlight.disease_page import BRAND, DISEASE_GLYPH, SITE, W104, W207, esc, num

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_FILE = HERE / "disease_index" / "diseases.json"
FILE_ENV = "MOONLIGHT_INDEX_FILE"

DIGITS = "0-9"
KEYS = (DIGITS,) + tuple(chr(c) for c in range(ord("A"), ord("Z") + 1))  # 0-9 first (DA2 measure 8)
SPLIT_OVER = 200  # a letter with more names than this gets two-letter headings (MAIN 7: C, P, A, H, S, M)
MOST_RESULTS = 50
QUERY_LONGEST = 100  # the home page's box takes at most 100 characters too

# ---------------------------------------------------------------- the words
# DW3's proposed words (INDEX_DESIGN.md section 10). None is signed yet.
# AWAITING KASHISH (DW3 option A, MAIN 7): X2, X5 and the landing's title.
X1 = "Diseases, A to Z"
X2 = "A disease is something that goes wrong in the body and makes a person unwell."  # AWAITING KASHISH
X4 = "{n} diseases have at least one approved medicine or one trial in the database. Each has a page."
X5 = ("The database also files some signs, like pain, and some operations under diseases. "
      "They are on this list too.")  # AWAITING KASHISH
X6 = "Pick a letter"
X7 = "Or search every disease by name"
X8 = "Diseases: {letter}"
X9_MANY = "{n} diseases start with {letter}."
X9_ONE = "1 disease starts with {letter}."
X9_DIGITS = "{n} diseases start with a number."
X9_DIGITS_ONE = "1 disease starts with a number."
X10 = "Jump to"
X11 = "Top"
X12 = "Other letters"
X14 = "Skip to the list"
# Section 7, option 1 (DW3's recommendation, MAIN 7's option A). AWAITING KASHISH.
X15 = "Diseases A to Z: approved medicines and trials"
X16 = ("An A to Z list of {n} diseases with at least one approved medicine or trial, according to Open Targets "
       "and ClinicalTrials.gov. Not medical advice.")
X17 = "Diseases starting with {letter}"
X17_DIGITS = "Diseases starting with a number"
X18 = ("{n} diseases starting with {letter}, from {first} to {last}. Each page lists approved medicines and "
       "trials. Not medical advice.")
X18_ONE = "1 disease starting with {letter}: {first}. Its page lists approved medicines and trials. Not medical advice."
X18_DIGITS = ("{n} diseases starting with a number, from {first} to {last}. Each page lists approved medicines "
              "and trials. Not medical advice.")
X18_DIGITS_ONE = ("1 disease starting with a number: {first}. Its page lists approved medicines and trials. "
                  "Not medical advice.")
# Ticket IX1's search (MAIN 7). New words, not in DW3. Unsigned.
S_LABEL = "Search by disease name"  # the home page's own label, reused
S_BUTTON = "Search"
S_H1 = "Search the disease list"
S_FOUND = "Diseases matching “{q}”"
S_COUNT_MANY = "{n} found."
S_COUNT_ONE = "1 found."
S_COUNT_CAPPED = "Showing the first {n}."
S_ALSO = "also called {name}"
S_NONE = "No disease found"
S_BACK = "Back to " + X1
S_TITLE = "Search diseases"
# Ticket REFRESH1 (MAIN 14). The box's placeholder, signed by Shreshth 15 Dec 2026 (words.json).
S_HINT = "Type a name"
# Ticket HP-2. The landing pages link to each other and to the guide, in words the site already shows:
# the home page's browse lines (web/index.html; UI1's, api.py) and its guide line.
BROWSE_DISEASES = "Browse diseases, A to Z"
BROWSE_MEDICINES = "Browse medicines, A to Z"
GUIDE_LEAD, GUIDE_WORDS = "New here?", "How to use Moonlight."
# Ticket SCI3c (MAIN 18). One line under the protein index heading. UNSIGNED until Shreshth approves it.
SCI3C_PROTEIN_LINE = ("Each protein page has a For scientists tab: lab structures, binding sites, "
                      "genetics and tissue.")  # UNSIGNED

SEARCH_GLYPH = ('<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                'stroke-width="1.8" aria-hidden="true"><circle cx="11" cy="11" r="7.5"/><path d="m17 17 4.5 4.5"/>'
                '</svg>')

# DW3's .ix- rules (docs/index_design/make_mockups.py, IX_CSS), copied. The
# last block is new for IX1's search box: the live box, with every target 44 px.
IX_CSS = """
/* ---- Ticket IX1 (DW3): the index pages. Only the new parts. No script needed. ---- */
.ix-def{font-size:16px;line-height:1.5;max-width:60ch;margin:0 0 8px;color:var(--navy)}
.ix-scope{font-size:13px;line-height:1.5;color:var(--muted);max-width:68ch;margin:0 0 4px}
.ix-label{font-size:12px;color:var(--muted);margin:20px 0 8px}
.ix-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(58px,1fr));gap:6px;list-style:none;margin:0;padding:0}
.ix-grid a{display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:60px;min-width:44px;background:var(--paper);border:1px solid var(--line);border-radius:12px;text-decoration:none;color:var(--teal-text)}
.ix-grid a:hover{border-color:var(--teal)}.ix-grid a:active{background:var(--mist)}
.ix-grid b{font-family:"Space Grotesk",system-ui,sans-serif;font-size:20px;font-weight:650;line-height:1.15}
.ix-grid small{font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums}
.ix-grid a[aria-current]{background:#287D7C;border-color:#287D7C;color:#fff}.ix-grid a[aria-current] small{color:#fff}
.ix-search{margin:18px 0 0;font-size:14px}.ix-search a{display:inline-flex;align-items:center;min-height:44px;font-size:14px}
.ix-jump{display:flex;flex-wrap:wrap;gap:6px;list-style:none;margin:0;padding:0}
.ix-jump a{display:flex;align-items:center;justify-content:center;gap:5px;min-width:56px;min-height:44px;padding:0 10px;background:var(--paper);border:1px solid #C7D7D9;border-radius:999px;text-decoration:none;color:var(--teal-text);font-weight:650;font-size:14px}
.ix-jump small{font-weight:400;font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums}
.ix-sec{margin:22px 0 0;scroll-margin-top:70px}
.ix-head{display:flex;align-items:baseline;justify-content:space-between;gap:12px;border-bottom:2px solid var(--teal);padding:0 2px 2px}
.ix-head h2{margin:0;font-size:24px}
.ix-head h2 span{font-family:system-ui,sans-serif;font-size:12px;font-weight:400;letter-spacing:0;color:var(--muted);margin-left:6px}
.ix-head a{font-size:12px;display:inline-flex;align-items:center;justify-content:flex-end;min-height:44px;min-width:44px}
.ix-list{list-style:none;margin:0;padding:0}
.ix-list.plain{border-top:2px solid var(--teal);margin-top:18px}
.ix-list li{border-bottom:1px solid var(--line)}
.ix-list a{display:flex;align-items:center;min-height:56px;padding:10px 2px;text-decoration:none;color:var(--teal-text);font-size:16px;font-weight:500;line-height:1.35;overflow-wrap:anywhere}
.ix-list a:hover,.ix-list a:active{text-decoration:underline;text-underline-offset:3px}
.ix-step{display:flex;justify-content:space-between;gap:12px;margin:22px 0 0}
.ix-step a{display:inline-flex;align-items:center;justify-content:center;min-height:44px;min-width:44px;font-size:14px;font-weight:650}
.ix-skip{position:absolute;left:8px;top:-60px;z-index:20;display:inline-flex;align-items:center;min-height:44px;padding:0 14px;background:var(--paper);color:var(--teal-text);border:2px solid var(--teal);border-radius:9px;font-weight:650}
.ix-skip:focus{top:8px}
.ix-form{margin:14px 0 6px;max-width:760px}
.ix-form label{display:block;margin:0 0 6px}
.ix-form input{min-height:44px}
.ix-form .btn{min-height:44px;min-width:44px}
.ix-list a.ix-hit{flex-direction:column;align-items:flex-start;justify-content:center}
.ix-also{display:block;font-size:13px;font-weight:400;color:var(--muted)}
.ix-none{font-size:16px;font-weight:650;margin:18px 0 4px}
/* ---- Ticket REFRESH1 (MAIN 14): the index pages as drawn on the REFRESH1 canvas (Design Desk, 15 Dec).
   Every rule sits under .ix-page, so /search (one_search.py), which shares IX_CSS, is drawn as before. ---- */
.results.ix-page{margin-top:0}
.ix-band{background:#101F31;background:var(--night-band,#101F31);box-shadow:0 0 0 100vmax var(--night-band,#101F31);clip-path:inset(0 -100vmax);margin:0 0 20px;padding:6px 0 26px;color:#F5F0E8}
.ix-band .crumbs{display:flex;flex-wrap:wrap;align-items:center;gap:0 6px;margin:0;padding:0;list-style:none;font-size:13px;color:#C4D2D9}
.ix-band .crumbs li{display:inline-flex;align-items:center;gap:6px}
.ix-band .crumbs a{display:inline-flex;align-items:center;min-height:44px;min-width:44px;color:#C4D2D9}
.ix-band .crumbs [aria-current]{color:#C4D2D9}
.ix-band h1{font-family:"Space Grotesk",system-ui,sans-serif;font-size:40px;line-height:1.05;font-weight:700;letter-spacing:-.035em;margin:2px 0 12px;color:#F5F0E8;text-wrap:balance;overflow-wrap:break-word}
.ix-band h1 em{font-style:normal;color:#E9B45B}
.ix-band h1.ix-sm{font-size:30px;margin-bottom:4px}
.ix-band .ix-def{font-size:15.5px;line-height:1.5;margin:0 0 6px;color:#E6DFD3;max-width:56ch}
.ix-band .dv-way{font-size:14px;line-height:1.5;margin:0;color:#C4D2D9}
.ix-band .dv-way a{display:inline-flex;align-items:center;min-height:44px;min-width:44px;color:#F5F0E8;font-weight:650;text-decoration:underline}
.ix-num{display:block;font-family:"Space Grotesk",system-ui,sans-serif;font-weight:700;font-size:76px;line-height:.95;letter-spacing:-.04em;color:#E9B45B;margin-top:8px;font-variant-numeric:tabular-nums}
.ix-numl{font-family:"Space Grotesk",system-ui,sans-serif;font-weight:500;font-size:19px;line-height:1.3;letter-spacing:-.01em;margin:6px 0;color:#E6DFD3}
.ix-nums{font-size:13px;line-height:1.5;margin:0;color:#C4D2D9}
.ix-tools{margin-top:20px;min-width:0}.ix-band.ix-min .ix-tools{margin-top:12px}
.ix-page .ix-form{margin:0;max-width:620px}
.ix-page .ix-form label,.ix-band .ix-label.ix-by{display:block;font-size:12px;color:#C4D2D9;margin:0 0 5px}
.ix-band .ix-label.ix-by{margin-top:16px}
.ix-page .ix-form .search-box{min-height:58px;border-radius:14px;border-color:#C7D7D9;box-shadow:none}
.ix-page .ix-form input{font-size:16px;color:var(--navy)}
.ix-page .ix-form input::placeholder{color:var(--muted);opacity:1}
.ix-page .ix-form .btn{border-radius:9px;padding:0 16px;font-weight:650;font-size:14px;white-space:nowrap}
.ix-page .ix-form .search-box:focus-within{outline:3px solid #E9B45B;outline-offset:2px}
.ix-band a:focus-visible,.ix-band button:focus-visible{outline:3px solid #E9B45B;outline-offset:2px}
.ix-band .ix-jump{gap:8px}
.ix-band .ix-jump a{gap:6px;min-width:56px;padding:0 12px;background:transparent;border:1px solid #36507A;color:#F5F0E8;font-weight:650}
.ix-band .ix-jump small{font-size:14px;color:#C4D2D9}
.ix-page .ix-label{font-size:12px;color:var(--muted);margin:20px 0 8px}
.ix-page .ix-band+.ix-label,.ix-page .ix-band+#list .ix-sec:first-child,.ix-page .ix-band+#list>.ix-list:first-child{margin-top:0}
.ix-page .ix-grid{grid-template-columns:repeat(auto-fill,minmax(84px,1fr));gap:8px}
.ix-page .ix-grid a{flex-direction:row;align-items:baseline;justify-content:space-between;gap:6px;min-height:56px;padding:14px 12px 0;border-radius:14px}
.ix-page .ix-grid b{font-size:22px;font-weight:700;line-height:1;letter-spacing:-.02em}
.ix-page .ix-grid small{font-size:13px}
.ix-page .ix-search{margin:14px 0 0}
.ix-page .ix-sec{margin:22px 0 0}
.ix-page .ix-head{align-items:flex-end;border-bottom:0;padding:0;margin:0 0 8px}
.ix-page .ix-head h2{font-family:"Space Grotesk",system-ui,sans-serif;font-size:24px;line-height:1.15;font-weight:700;letter-spacing:-.02em;color:var(--teal-text);margin:0}
.ix-page .ix-head h2 span{font-size:13px;margin-left:8px;font-variant-numeric:tabular-nums}
.ix-page .ix-head a{font-size:13px}
.ix-page .ix-list,.ix-page .ix-list.plain{margin:0;padding:0 14px;background:var(--paper);border:1px solid var(--line);border-radius:14px}
.ix-page .ix-list li{border-bottom:1px solid var(--line);break-inside:avoid}
.ix-page .ix-list li:last-child{border-bottom:0}
.ix-page .ix-list a{flex-direction:column;align-items:flex-start;justify-content:center;min-height:56px;padding:9px 0;color:var(--teal-text);font-size:16px;font-weight:500;line-height:1.35}
.ix-page .ix-also{font-size:13px}
.ix-page .ix-found{font-family:"Space Grotesk",system-ui,sans-serif;font-size:20px;line-height:1.25;font-weight:700;letter-spacing:-.02em;color:var(--navy);margin:0 0 2px}
.ix-page .ix-count{font-size:13px;color:var(--muted);margin:0 0 10px}
.ix-page .ix-none{margin:10px 0 0}
.ix-page .ix-step{margin:18px 0 0}
@media(max-width:374px){.ix-band h1:not(.ix-sm){font-size:34px}.ix-num{font-size:64px}}
@media(min-width:768px){
.ix-band:not(.ix-min){display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);column-gap:48px;align-items:center;padding-top:14px;padding-bottom:34px}
.ix-band:not(.ix-min) .ix-count{grid-column:2;grid-row:1/3}
.ix-band:not(.ix-min) .ix-tools{grid-column:1;margin-top:8px}
.ix-band h1:not(.ix-sm){font-size:50px}
.ix-num{font-size:96px;margin-top:0}.ix-numl{font-size:21px}
.ix-page .ix-list.ix-cols{columns:2;column-gap:28px;column-rule:1px solid var(--line)}
.ix-page .ix-list.ix-cols li:last-child{border-bottom:1px solid var(--line)}
}
/* From 1100 px the list pages are 1016 wide, and the header, safety line and footer widen with them, as pages with
   a side rail already do (DS1 measure 4: one left edge and width). */
@media(min-width:1100px){.results.ix-page{max-width:1016px}body:has(.ix-page) .site-header .wrap,body:has(.ix-page) .safety-inner,body:has(.ix-page) .site-footer .wrap{max-width:1016px}}
@media(min-width:1280px){.ix-band h1:not(.ix-sm){font-size:64px}.ix-num{font-size:120px}.ix-page .ix-list.ix-cols{columns:3}}
/* The shared footer's short links ("Paper") are 44 px tall but narrower; here they are 44 wide too (DA2 measure 4). */
.site-footer a{min-width:44px;justify-content:center}
"""


@dataclasses.dataclass(frozen=True)
class Kind:
    """Ticket MED3. What one list is a list of. /diseases was the only list; /medicines is drawn
    by the same code with its own words and addresses (moonlight/medicine_page.py holds them).
    The defaults are the disease list's own, so /diseases is drawn exactly as before."""
    base: str = "/diseases"          # the landing page; letters and the search hang under it
    item: str = "/disease/"          # a row links to this plus its slug
    glyph: str = DISEASE_GLYPH
    crumb: str = W104
    h1: str = X1
    definition: str = X2             # "" leaves the line out
    scope: str = X4
    scope_more: str = X5             # "" leaves it out
    pick: str = X6
    search_link: str = X7
    search_link_href: str = "/"
    letter_h1: str = X8
    count_many: str = X9_MANY
    count_one: str = X9_ONE
    count_digits: str = X9_DIGITS
    count_digits_one: str = X9_DIGITS_ONE
    landing_title: str = X15
    landing_description: Optional[str] = X16
    letter_title: str = X17
    letter_title_digits: str = X17_DIGITS
    letter_description: Optional[str] = X18     # None: the letter pages get no description
    letter_description_one: str = X18_ONE
    letter_description_digits: str = X18_DIGITS
    letter_description_digits_one: str = X18_DIGITS_ONE
    search_label: str = S_LABEL
    search_h1: str = S_H1
    search_found: str = S_FOUND
    search_none: str = S_NONE
    search_back: str = S_BACK
    search_title: str = S_TITLE
    search_hint: str = S_HINT               # REFRESH1: the box's placeholder
    split_over: Optional[int] = SPLIT_OVER  # REFRESH1: None, a letter is one list with no "Jump to" chips
    other_href: str = "/medicines"          # HP-2: the other list's landing page
    other_words: str = BROWSE_MEDICINES


DISEASES = Kind()


class IndexBuildError(RuntimeError):
    """Something the index build must not guess about. Nothing is written."""


# ------------------------------------------------------------ sorting rules

def natural_key(text: str) -> list:
    """Numbers inside a name sort as numbers (type 2 before type 10); capitals
    do not matter. The same rule as DW3's count.py."""
    return [(0, int(part)) if part.isdigit() else (1, part) for part in re.findall(r"\d+|\D+", text.casefold())]


def _base_letter(char: str) -> str:
    """The plain letter under an accent: É -> E."""
    return unicodedata.normalize("NFKD", char)[:1].upper()


# Ticket EMP1b (MAIN 8, 5 Dec). What is skipped at the front of a name that does not start with a
# letter or a number, before it is filed: punctuation and brackets ("(+)-", "(+/-)"), a Greek-letter
# prefix ("ALPHA" in ChEMBL's ".ALPHA.1-..."), and a number that only marks a place ("1-").
_FILING_PREFIX = re.compile(r"(?i)^(?:[^0-9a-z\u00c0-\u024f]+|(?:alpha|beta|gamma|delta|epsilon|kappa|lambda|omega)(?=[^a-z])"
                            r"|[0-9]+(?:,[0-9]+)*(?=-))")


def filing_name(name: str) -> str:
    """The name as it is filed and sorted. A name that starts with a letter or a number is filed as
    it is (every disease name does: the disease index never changes). Any other name loses the
    prefixes above, one after another: "(+)-PENTAZOCINE" -> "PENTAZOCINE",
    ".ALPHA.1-PROTEINASE Inhibitor Human" -> "PROTEINASE Inhibitor Human". "" if nothing is left."""
    text = (name or "").strip()
    if text[:1].isalnum():
        return name
    while text:
        found = _FILING_PREFIX.match(text)
        if not found or not found.group(0):
            break
        text = text[found.end():]
    return text


def letter_of(name: str) -> Optional[str]:
    """The group a name sits in: "A" to "Z", or "0-9", after filing_name. None if nothing is left
    (the build stops on that rather than guess)."""
    first = _base_letter(filing_name(name).strip()[:1])
    if "A" <= first <= "Z":
        return first
    if first.isdigit():
        return DIGITS
    return None


def shown_key(key: str) -> str:
    return "0–9" if key == DIGITS else key


def letter_path(key: str, kind: "Kind" = None) -> str:
    return (kind.base if kind is not None else "/diseases") + "/" + key.lower()


def two_letter_key(name: str) -> str:
    """"Cachexia" -> "Ca", "C3 glomerulonephritis" -> "C3" (DW3). EMP1b: of the filing name."""
    name = filing_name(name)
    return _base_letter(name[:1]) + name[1:2].lower()


def _section_id(key: str) -> str:
    """"Ca" -> "ca" (DW3's #ca). A key with any other character gets a plain-word id."""
    low = key.lower()
    if low.isascii() and low.isalnum():
        return low
    return "s-" + "".join(c if c.isascii() and c.isalnum() else f"x{ord(c):x}" for c in low)


# ------------------------------------------------------------------ the file

def _index_row(row: dict) -> dict:
    """A row as the index keeps it. "exact" (ticket SR1) only when it holds a name."""
    kept = {"slug": row["slug"], "name": row["name"], "also_called": list(row.get("also_called") or [])}
    if row.get("detail"):  # ticket PP-3: a protein's full name, shown under its symbol
        kept["detail"] = row["detail"]
    if row.get("exact"):
        kept["exact"] = list(row["exact"])
    return kept


class Index:
    """The listed pages, in natural order, grouped by letter."""

    def __init__(self, rows: Sequence[dict], release: str = ""):
        self.release = release
        self.rows = sorted((_index_row(r) for r in rows), key=lambda r: (natural_key(filing_name(r["name"])), r["slug"]))
        self.groups: "collections.OrderedDict[str, List[dict]]" = collections.OrderedDict((k, []) for k in KEYS)
        for row in self.rows:
            key = letter_of(row["name"])
            if key is None:
                raise IndexBuildError(f"the name of {row['slug']} starts with neither a letter nor a number")
            self.groups[key].append(row)
        self.keys = [k for k, found in self.groups.items() if found]
        self._exact_names: Dict[str, List[dict]] = collections.defaultdict(list)
        self._exact_also: Dict[str, List[Tuple[dict, str]]] = collections.defaultdict(list)
        # Ticket SR1. The copy's other exact synonyms: found, but never shown.
        self._exact_hidden: Dict[str, List[dict]] = collections.defaultdict(list)
        for row in self.rows:
            self._exact_names[fold(row["name"])].append(row)
            seen = {fold(row["name"])}
            for other in row["also_called"]:
                folded = fold(other)
                if folded and folded not in seen:
                    seen.add(folded)
                    self._exact_also[folded].append((row, other))
            for other in row.get("exact", ()):
                folded = fold(other)
                if folded and folded not in seen:
                    seen.add(folded)
                    self._exact_hidden[folded].append(row)

    @classmethod
    def open(cls, path: Optional[pathlib.Path] = None) -> Optional["Index"]:
        """None when the file is missing or cannot be read: then no index page exists."""
        path = pathlib.Path(path or os.environ.get(FILE_ENV) or DEFAULT_FILE)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return cls(data["rows"], data.get("release") or "")
        except (OSError, ValueError, KeyError, TypeError, IndexBuildError):
            return None

    def __len__(self) -> int:
        return len(self.rows)

    def slugs(self) -> List[str]:
        return [r["slug"] for r in self.rows]

    # ------------------------------------------------------------ search
    def search(self, query: str) -> List[Tuple[dict, Optional[str]]]:
        """(row, the "also called" name it was found by, or None), best first:
        exact name, then exact synonym shown on the page, then any other exact
        synonym in the Open Targets copy (ticket SR1: found by it, but the row
        shows only the page's own name), then names starting with the query,
        then names holding it. Natural order inside each group. At most 50."""
        q = fold(query)
        if not q:
            return []
        found: List[Tuple[dict, Optional[str]]] = []
        taken = set()

        def add(rows):
            for row, via in sorted(rows, key=lambda hit: (natural_key(hit[0]["name"]), hit[0]["slug"])):
                if row["slug"] not in taken:
                    taken.add(row["slug"])
                    found.append((row, via))

        add([(row, None) for row in self._exact_names.get(q, [])])
        add(self._exact_also.get(q, []))
        add([(row, None) for row in self._exact_hidden.get(q, [])])
        add([(row, None) for row in self.rows if _starts(fold(row["name"]), q)])
        add([(row, None) for row in self.rows if _holds(fold(row["name"]), q)])
        return found[:MOST_RESULTS]


def fold(text: str) -> str:
    """Small letters, single spaces, one kind of apostrophe: "Huntington’s" and
    "huntington's" are the same query."""
    text = (text or "").replace("’", "'").replace("‘", "'").replace("`", "'")
    return " ".join(text.split()).casefold()


def _digit_edge(name: str, at: int, end: int) -> bool:
    """A query that ends in a number does not stop inside a longer one:
    "type 2" is not found inside "type 21"."""
    before_ok = at == 0 or not (name[at - 1].isdigit() and name[at].isdigit())
    after_ok = end >= len(name) or not (name[end - 1].isdigit() and name[end].isdigit())
    return before_ok and after_ok


def _starts(name: str, q: str) -> bool:
    return name.startswith(q) and _digit_edge(name, 0, len(q))


def _holds(name: str, q: str) -> bool:
    at = name.find(q)
    while at != -1:
        if _digit_edge(name, at, at + len(q)):
            return True
        at = name.find(q, at + 1)
    return False


# --------------------------------------------------------------- the pages

def _head(title: str, description: Optional[str], canonical: Optional[str], robots: str) -> str:
    return disease_page._head(title, description, canonical, robots, extra_css=IX_CSS)


def _page(title: str, description: Optional[str], canonical: Optional[str], robots: str, main: str,
          fingerprint: str = "", paper_url: str = "", release: str = "") -> str:
    head = _head(title, description, canonical, robots)
    footer = disease_page._footer(fingerprint, paper_url, release)
    page = disease_page._shell(head, main, footer, ' data-page="disease"', disease_page._umami_only())
    # The skip link is the first thing Tab reaches (DW3, DA2 measure 6).
    return page.replace('<body data-page="disease">\n', f'<body data-page="disease">\n<a class="ix-skip" href="#list">{X14}</a>\n', 1)


def _crumbs(*tail: Tuple[str, Optional[str]]) -> str:
    items = [f'<li><a href="/">{BRAND}</a><span class="sep" aria-hidden="true">›</span></li>']
    for words, href in tail[:-1]:
        items.append(f'<li><a href="{esc(href)}">{esc(words)}</a><span class="sep" aria-hidden="true">›</span></li>')
    items.append(f'<li><span aria-current="page">{esc(tail[-1][0])}</span></li>')
    return f'<nav aria-label="{W207}"><ol class="crumbs">{"".join(items)}</ol></nav>'


def _kind(kind: Kind = DISEASES) -> str:
    return f'<p class="kind">{kind.glyph}<span>{kind.crumb}</span></p>'


def search_form(value: str = "", kind: Kind = DISEASES) -> str:
    """A plain form: it works with scripts off. REFRESH1: the placeholder is the Kind's own."""
    filled = f' value="{esc(value)}"' if value else ""
    return (f'<form class="ix-form" method="get" action="{kind.base}/search" role="search">'
            f'<label for="ix-q" class="fine muted">{kind.search_label}</label>'
            f'<div class="search-box">{SEARCH_GLYPH}'
            f'<input id="ix-q" name="q" type="search" maxlength="{QUERY_LONGEST}"{filled}'
            f' placeholder="{esc(kind.search_hint)}">'
            f'<button class="btn" type="submit">{S_BUTTON}</button></div></form>')


def _gold_h1(words: str, attrs: str = "") -> str:
    """REFRESH1: the heading with its last part in gold ("Diseases, <em>A to Z</em>", "Diseases: <em>A</em>").
    The words are the Kind's own, unchanged; only the part after the last ", " or ": " is wrapped."""
    cut = max(words.rfind(", "), words.rfind(": "))
    if cut < 0:
        return f"<h1{attrs}>{esc(words)}</h1>"
    return f"<h1{attrs}>{esc(words[:cut + 2])}<em>{esc(words[cut + 2:])}</em></h1>"


def _count_block(line: str, more: str = "") -> str:
    """REFRESH1: the count sentence as one gold number, then the rest of the sentence. The sentence is the Kind's
    own: "3,114 diseases have ... in the database. Each has a page." -> 3,114 | "diseases have ... database." |
    "Each has a page." plus the second sentence (more), word for word."""
    n, _, rest = line.partition(" ")
    head, dot, tail = rest.partition(". ")
    first = head + ("." if dot else "")
    small = " ".join(part for part in (tail.strip(), more.strip()) if part)
    small_html = f'<p class="ix-nums">{small}</p>' if small else ""
    return f'<div class="ix-count"><b class="ix-num">{n}</b><p class="ix-numl">{first}</p>{small_html}</div>'


def grid(index: Index, current: Optional[str] = None, kind: Kind = DISEASES) -> str:
    cells = []
    for key in index.keys:
        now = ' aria-current="page"' if key == current else ""
        cells.append(f'<li><a href="{letter_path(key, kind)}"{now}><b>{shown_key(key)}</b>'
                     f'<small>{num(len(index.groups[key]))}</small></a></li>')
    return f'<nav aria-label="Letters"><ol class="ix-grid">{"".join(cells)}</ol></nav>'


def _row_link(r: dict, kind: Kind) -> str:
    """One row of a list. A row with a "detail" (a protein's full name, ticket PP-3) shows it under the
    name, in the search hit's own style; no other row has one, so /diseases and /medicines are as before."""
    if r.get("detail"):
        return (f'<li><a class="ix-hit" href="{kind.item}{esc(r["slug"])}"><span>{esc(r["name"])}</span>'
                f'<span class="ix-also">{esc(r["detail"])}</span></a></li>')
    return f'<li><a href="{kind.item}{esc(r["slug"])}">{esc(r["name"])}</a></li>'


def _rows(rows: Sequence[dict], plain: bool = False, kind: Kind = DISEASES) -> str:
    """REFRESH1: a letter page's rows run in columns from 768 px (ix-cols), reading down so A to Z holds."""
    items = "".join(_row_link(r, kind) for r in rows)
    return f'<ul class="ix-list{" plain" if plain else ""} ix-cols">{items}</ul>'


def landing_title_and_description(index: Index, kind: Kind = DISEASES) -> Tuple[str, Optional[str]]:
    description = kind.landing_description.format(n=num(len(index))) if kind.landing_description else None
    return f"{kind.landing_title} | {BRAND}", description


def _other_links(other: bool, kind: Kind) -> str:
    """HP-2: the other list (only when its pages exist) and the guide, at the landing's foot."""
    from moonlight import site_chrome  # here, as disease_page does
    out = f'<p class="ix-search"><a href="{kind.other_href}">{esc(kind.other_words)}</a></p>' if other else ""
    return out + (f'<p class="ix-search">{GUIDE_LEAD} <a href="{esc(site_chrome.guide_href())}">{GUIDE_WORDS}</a></p>')


def landing(index: Index, fingerprint: str = "", paper_url: str = "", kind: Kind = DISEASES,
            own_search: bool = True, other: bool = False, release: str = "") -> str:
    """/diseases: the letter grid (DW3 section 3 A), drawn as REFRESH1's canvas: the navy band holds the
    breadcrumb, the heading with its gold part, the definition line, one gold count and the white search box.
    REFRESH1: the box is on every landing page; own_search False (HOME_V2_ENABLED on) still leaves out the link
    under the grid when it goes to the list's own search (/medicines/search), since the box does that job; /diseases'
    link goes home and stays. other: link to the other list (HP-2); api.py says whether its pages exist."""
    search_link = f'<p class="ix-search"><a href="{kind.search_link_href}">{kind.search_link}</a></p>'
    if not own_search and kind.search_link_href == f"{kind.base}/search":
        search_link = ""
    # SCI3c: the protein index line under the heading.
    definition_words = SCI3C_PROTEIN_LINE if kind.base == "/proteins" else kind.definition
    definition = f'<p class="ix-def">{esc(definition_words)}</p>' if definition_words else ""
    band = (f'<div class="ix-band"><div class="ix-lead">{_crumbs((kind.h1, None))}{_gold_h1(kind.h1)}{definition}</div>'
            f'{_count_block(kind.scope.format(n=num(len(index))), kind.scope_more)}'
            f'<div class="ix-tools">{search_form(kind=kind)}</div></div>')
    main = (f'<section class="results ix-page"><div id="found">{band}'
            f'<p class="ix-label" id="pick">{kind.pick}</p><div id="list" tabindex="-1">{grid(index, kind=kind)}</div>'
            f'{search_link}'
            f'{_other_links(other, kind)}'
            f'</div></section>')
    title, description = landing_title_and_description(index, kind)
    return _page(title, description, f"{SITE}{kind.base}", "index", main, fingerprint, paper_url,
                 release or index.release)


def letter_title_and_description(index: Index, key: str, kind: Kind = DISEASES) -> Tuple[str, Optional[str]]:
    rows = index.groups[key]
    first, last = rows[0]["name"], rows[-1]["name"]
    if key == DIGITS:
        title = kind.letter_title_digits
        words = (kind.letter_description_digits_one if len(rows) == 1 else kind.letter_description_digits)
    else:
        title = kind.letter_title.format(letter=key)
        words = (kind.letter_description_one if len(rows) == 1 else kind.letter_description)
    if kind.letter_description is None:
        return f"{title} | {BRAND}", None
    return f"{title} | {BRAND}", words.format(n=num(len(rows)), letter=key, first=first, last=last)


def _count_line(key: str, n: int, kind: Kind = DISEASES) -> str:
    if key == DIGITS:
        return kind.count_digits_one if n == 1 else kind.count_digits.format(n=num(n))
    return kind.count_one.format(letter=key) if n == 1 else kind.count_many.format(n=num(n), letter=key)


def split(rows: Sequence[dict]) -> "collections.OrderedDict[str, List[dict]]":
    parts: "collections.OrderedDict[str, List[dict]]" = collections.OrderedDict()
    for row in rows:
        parts.setdefault(two_letter_key(row["name"]), []).append(row)
    return parts


def letter_page(index: Index, key: str, fingerprint: str = "", paper_url: str = "",
                kind: Kind = DISEASES, own_search: bool = True, release: str = "") -> str:
    """/diseases/<letter> (DW3 section 3 A), drawn as REFRESH1's canvas: the band holds the breadcrumb, the
    heading, the gold count, the box and the "Jump to" chips; below, one rounded list per group. REFRESH1: the box
    is always drawn (own_search is kept for api.py's calls and no longer changes this page)."""
    rows = index.groups[key]
    h1 = kind.letter_h1.format(letter=shown_key(key))
    split_here = kind.split_over is not None and len(rows) > kind.split_over
    parts = split(rows) if split_here else None
    chips = ""
    if parts:
        links = "".join(f'<li><a href="#{_section_id(k)}">{esc(k)}<small>{num(len(v))}</small></a></li>'
                        for k, v in parts.items())
        chips = f'<p class="ix-label ix-by">{X10}</p><nav aria-label="{X10}"><ol class="ix-jump">{links}</ol></nav>'
    body = (f'<div class="ix-band"><div class="ix-lead">{_crumbs((kind.crumb, kind.base), (h1, None))}'
            f'{_gold_h1(h1, ' id="top"')}</div>'
            f'{_count_block(_count_line(key, len(rows), kind))}'
            f'<div class="ix-tools">{search_form(kind=kind)}{chips}</div></div>')
    if parts:
        body += '<div id="list" tabindex="-1">'
        for k, v in parts.items():
            body += (f'<section class="ix-sec" id="{_section_id(k)}"><div class="ix-head"><h2>{esc(k)}'
                     f'<span>{num(len(v))}</span></h2><a href="#top">↑ {X11}</a></div>{_rows(v, kind=kind)}</section>')
    else:
        body += '<div id="list" tabindex="-1">' + _rows(rows, plain=True, kind=kind)
    body += "</div>"
    at = index.keys.index(key)
    before = (f'<a href="{letter_path(index.keys[at - 1], kind)}">← {shown_key(index.keys[at - 1])}</a>'
              if at else "<span></span>")
    after = (f'<a href="{letter_path(index.keys[at + 1], kind)}">{shown_key(index.keys[at + 1])} →</a>'
             if at + 1 < len(index.keys) else "<span></span>")
    body += (f'<div class="ix-step">{before}{after}</div><p class="ix-label">{X12}</p>'
             f'{grid(index, current=key, kind=kind)}')
    main = f'<section class="results ix-page"><div id="found">{body}</div></section>'
    title, description = letter_title_and_description(index, key, kind)
    return _page(title, description, f"{SITE}{letter_path(key, kind)}", "index", main, fingerprint, paper_url,
                 release or index.release)


def search_page(index: Index, query: str, fingerprint: str = "", paper_url: str = "",
                kind: Kind = DISEASES, release: str = "") -> str:
    """/diseases/search?q=...: noindex, never in the sitemap. REFRESH1: a short band (breadcrumb, heading, box),
    then the matches in one rounded list."""
    query = (query or "").strip()[:QUERY_LONGEST]
    found = index.search(query)
    body = (f'<div class="ix-band ix-min"><div class="ix-lead">{_crumbs((kind.crumb, kind.base), (kind.search_h1, None))}'
            f'<h1 class="ix-sm">{kind.search_h1}</h1></div>'
            f'<div class="ix-tools">{search_form(query, kind)}</div></div>')
    if query:
        body += f'<h2 class="ix-label ix-found">{esc(kind.search_found.format(q=query))}</h2>'
    if found:
        count = S_COUNT_ONE if len(found) == 1 else S_COUNT_MANY.format(n=num(len(found)))
        if len(found) >= MOST_RESULTS:
            count = S_COUNT_CAPPED.format(n=MOST_RESULTS)
        items = []
        for row, via in found:
            also = f'<span class="ix-also">{esc(S_ALSO.format(name=via))}</span>' if via else ""
            if row.get("detail"):  # ticket PP-3: a protein's full name
                also = f'<span class="ix-also">{esc(row["detail"])}</span>'
            items.append(f'<li><a class="ix-hit" href="{kind.item}{esc(row["slug"])}"><span>{esc(row["name"])}</span>'
                         f'{also}</a></li>')
        body += (f'<p class="ix-scope ix-count" role="status">{count}</p>'
                 f'<div id="list" tabindex="-1"><ul class="ix-list plain">{"".join(items)}</ul></div>')
    elif query:
        body += f'<p class="ix-none" role="status">{kind.search_none}</p><div id="list" tabindex="-1"></div>'
    else:
        body += '<div id="list" tabindex="-1"></div>'
    body += f'<p class="ix-search"><a href="{kind.base}">{kind.search_back}</a></p>'
    main = f'<section class="results ix-page"><div id="found">{body}</div></section>'
    return _page(f"{kind.search_title} | {BRAND}", None, None, "noindex", main, fingerprint, paper_url,
                 release or index.release)


# ------------------------------------------------------------------ the build

def rows_for_file(rows: Sequence[Tuple[str, str, str, Sequence[str]]],
                  exact: Optional[Dict[str, Sequence[str]]] = None) -> List[dict]:
    """(id, slug, name, also called) -> the file's rows: the name as the page
    shows it (a display-names row, else the first letter made a capital), in
    natural order. Ticket SR1: exact is id -> every exact synonym in the Open
    Targets copy; a row keeps those that are neither its name nor one of its
    "also called" names. A display name that differs keeps the database name
    findable too."""
    out = []
    for disease_id, slug, name, also in rows:
        shown = {fold(name)} | {fold(other) for other in also}
        hidden = []
        for other in (exact or {}).get(disease_id) or []:
            if fold(other) and fold(other) not in shown:
                shown.add(fold(other))
                hidden.append(other)
        display = disease_page.display_name(disease_id, name)
        # The database name stays findable when the page shows a different one.
        if fold(display) != fold(name) and fold(name) not in {fold(other) for other in hidden}:
            hidden.append(name)
        out.append({"slug": slug, "name": display, "also_called": list(also), "exact": hidden})
    return Index(out).rows
