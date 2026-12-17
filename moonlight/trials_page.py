"""Ticket TRIALS1. The trials page, version 1: /trials, drawn on the server, behind TRIALS_PAGE_ENABLED.

Design TRIALS-D1, direction A. Data: TRIALS0 (docs/reports/trials_page_inputs.md). Every word marked UNSIGNED is new;
Kashish signs the words before the switch goes on. The home page card's words are Shreshth's.

Off (the default): /trials is the plain 404 of an address the site never had, nothing else is drawn, and no other page
changes by a byte. On: the page lists trials the registry shows as recruiting, by disease and by country.

Like a card catalogue made once and read many times: the first time anyone asks, the whole trials file is read once
(about four seconds for 169,000 studies) and every count below is worked out from it, never typed in. The index is kept
until the file in use changes.

What the page shows, and where the numbers come from
    a "recruiting" trial   overallStatus RECRUITING only. The gold counts, the country counts and the chips count these.
    a "by invitation" one  ENROLLING_BY_INVITATION. Listed after the recruiting ones and counted apart, in the disease
                           pages' own words (tickets R6 and D7). NOT_YET_RECRUITING stays out, as on the disease pages.
    linked to a disease    the file's study_diseases rows, exact disease id (narrower diseases are not added), as TRIALS0.
                           Only a disease with a listed page can be picked, searched or shown as a chip.
    a medicine chip        only where an Open Targets clinical report names the trial's NCT number under an indication of
                           a medicine or one of its forms (TRIALS0's link). Trials that name a medicine only in their
                           intervention list get no chip.
    the order              the disease pages' order: recruiting first, newest start first, unknown dates last, ties to the
                           higher NCT number. The same twice in a row, so page 2 is always page 2.

Nothing here asks the network. Nothing is written. The page works with scripts off; the only script is a small
type-ahead for the disease box and a drop-down that sends itself.
"""

import collections
import dataclasses
import datetime
import html
import os
import re
import threading
import unicodedata
import urllib.parse
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from moonlight import disease_page, trials
from moonlight.disease_page import BRAND, capital, day_words, esc, num

SETTING = "TRIALS_PAGE_ENABLED"
PATH = "/trials"
PAGE_SIZE = 500            # ticket TRIALS1: rows to a page
CHIPS = 10                 # the diseases with the most recruiting trials
MATCHES = 50               # most diseases the typed words list; the type-ahead shows the first 8
LIVE_MATCHES = 8
FIELD = 100                # the longest typed words, as the site's searches
BACK_PARAM, BACK_DISEASE, BACK_COUNTRY, BACK_PAGE = "from", "td", "tc", "tp"
_DISEASE_ID = re.compile(r"[A-Za-z][A-Za-z0-9]{0,19}_[A-Za-z0-9]{1,30}")
_COUNTRY = re.compile(r"[^\W\d_][^<>\"\\{}\x00-\x1f]{0,59}")


def enabled() -> bool:
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


# ---------------------------------------------------------------- the words (UNSIGNED, but the home card)
TITLE = "Clinical trials recruiting"
# Ticket TRIALS1d (UNSIGNED): the landing page's own title and description, the second built from the page's own
# sentences (LINE, the second step's text, and the sentence in FOOT). Only the landing page with no filters is indexed.
LANDING_TITLE = "Clinical trials recruiting by disease and country"
DESCRIPTION = ("Search a disease. See the trials recruiting, and where. Narrow them by country. "
               "A trial is not a prediction that a medicine works.")
CANONICAL = disease_page.SITE + "/trials"
H1 = 'Which clinical trials are recruiting for <span class="t-gold">your disease?</span>'
H1_TEXT = "Which clinical trials are recruiting for your disease?"
LINE = "Search a disease. See the trials recruiting, and where."
BOX_LABEL = "Search by disease name"
BOX_HINT = "Type a disease"
BOX_BUTTON = "See trials"
CHIPS_LABEL = "Most trials recruiting"
COUNTRY_LABEL = "Country"
COUNTRY_GO = "Show"
ALL_COUNTRIES = "All countries ({n})"
BIG_LINE = "clinical trials recruiting, across {m}."
US_LINE = "{n} of them in the United States. "
CHECKED = "Checked on {date}."
STEPS_TITLE = "Three steps"
STEPS = (("Search your disease.", "Type its name and pick it from the list."),
         ("See the trials recruiting.", "Narrow them by country."),
         ("One tap to sites and contacts.", "The link opens the trial's record on ClinicalTrials.gov."))
SPONSORED_NUMBER = "0"
SPONSORED_TITLE = "sponsored listings."
SPONSORED_LINE = "No trial pays to be listed here or to be shown higher."
SOURCE_LINE = "Trial details from ClinicalTrials.gov, checked on {date}."
BAND = "Search your disease.<br>See who is recruiting."
BAND_TEXT = "Search your disease. See who is recruiting."
BAND_BUTTON = "Search trials"
LIST_TITLE = "Trials recruiting now"
BACK_TO_LANDING = "← Trials"
PICK_TITLE = "Diseases matching “{q}”"
PICK_COUNT = "{n} recruiting"
PICK_NONE = "No disease with a recruiting trial matches “{q}”."
CAUTION = disease_page.RECRUITING_CAUTION  # "Not every trial is listed. This is not advice to join one."
INVITE_ROW = "By invitation only. Your doctor can ask the trial team."  # the disease pages' own words (R6, W20)
WHERE = "Recruiting in {places}"
WHERE_INVITED = "Listed in {places}"
NO_PHASE = "Phase not given"
STARTED = "Started {year}"
STARTS = "Starts {year}"  # word L26 in MAIN's word log (FIXR, V25): words.json signed Shreshth 2026-12-17
DISEASE_TAG, MEDICINE_TAG = "Disease", "Medicine"
CONTACTS = "Sites and contacts on ClinicalTrials.gov"
ROW_CHECKED = "Checked on {date}"
FOOT = ("A trial is not a prediction that a medicine works. "
        "Whether you can join is for the trial team to decide.")
EMPTY_TITLE = "What you can try"
EMPTY_ALL = "See all countries ({n})"
EMPTY_OTHER = "Choose another country"
EMPTY_PAGE = "Open the disease page"
EMPTY_REGISTER = "Search this disease on ClinicalTrials.gov ↗"
EMPTY_NOTE = "A trial that has not started recruiting is left out."
NONE_FOR_DISEASE = "No trials are recruiting for {name}. " + CHECKED
SHOWING = "Showing {a} to {b} of {n}"
NEXT, PREVIOUS = "Next", "Previous"
BACK_LINK = "← Back to your trials list"
CLEAR = "Clear the disease"
HOME_CARD_KIND = "Clinical trials"                              # Shreshth's words, TRIALS1
HOME_CARD_REST = "· {n} recruiting · by disease and country"    # the row's grey part
PANEL_TITLE = "Recruiting now"

PHASE_TOKEN = re.compile(r"^(EARLY_)?PHASE_?(\d)$")


# ---------------------------------------------------------------- the index
@dataclasses.dataclass(frozen=True)
class Row:
    nct: str
    title: str
    phases: Tuple[str, ...]
    year: Optional[int]
    countries: Tuple[str, ...]
    invited: bool
    url: str
    diseases: Tuple[str, ...]


@dataclasses.dataclass
class Index:
    """What the trials file says, counted once."""
    checked: str
    rows: List[Row]                       # every shown trial, in the page's order
    recruiting: int
    invited: int
    countries: Dict[str, int]             # country -> recruiting trials there (a trial counts once in each)
    known_countries: frozenset            # every country any shown trial names, by invitation or not
    by_disease: Dict[str, List[int]]      # disease id -> positions in rows, in order, recruiting and by invitation
    disease_recruiting: Dict[str, int]    # disease id -> recruiting trials linked to it

    def of(self, disease: Optional[str]) -> List[Row]:
        if not disease:
            return self.rows
        return [self.rows[at] for at in self.by_disease.get(disease, ())]


_lock = threading.Lock()
_kept: Optional[Tuple[int, str, Index]] = None


def forget() -> None:
    global _kept
    with _lock:
        _kept = None


def index_for(file: Optional["trials.Trials"], today: datetime.date, use_by_days: int = 14,
              hidden: Optional[Mapping[str, frozenset]] = None) -> Optional[Index]:
    """The index for the file in use, or None: no file, a file checked more than use_by_days before today (as the
    disease pages' panel: an old file is not shown as "recruiting"), or a file that cannot be read."""
    global _kept
    if file is None:
        return None
    try:
        checked = datetime.date.fromisoformat(file.checked)
    except ValueError:
        return None
    if (today - checked).days > use_by_days:
        return None
    with _lock:
        if _kept is not None and _kept[0] == id(file) and _kept[1] == file.checked:
            return _kept[2]
        try:
            built = build(file, today, hidden or {})
        except Exception:  # a damaged file: no page, never a half page (the file's own reader logs why)
            return None
        _kept = (id(file), file.checked, built)
        return built


def build(file: "trials.Trials", today: datetime.date, hidden: Mapping[str, frozenset]) -> Index:
    items, links = file.shown_studies(today)
    rows: List[Row] = []
    by_disease: Dict[str, List[int]] = {}
    countries: collections.Counter = collections.Counter()
    known = set()
    recruiting = invited = 0
    for item in items:
        diseases = [d for d in links.get(item["nct_id"], ())
                    if item["nct_id"].upper() not in hidden.get(d, frozenset())]  # ticket TR3b, as the disease pages
        is_invited = item["status"] == trials.BY_INVITATION
        at = len(rows)
        rows.append(Row(item["nct_id"], item.get("title") or "", tuple(item["phases"]), item.get("start_year"),
                        tuple(item["countries"]), is_invited, item["url"], tuple(diseases)))
        if is_invited:
            invited += 1
        else:
            recruiting += 1
            for name in set(item["countries"]):
                countries[name] += 1
        known.update(item["countries"])
        for disease in diseases:
            by_disease.setdefault(disease, []).append(at)
    per_disease = {d: sum(1 for at in ats if not rows[at].invited) for d, ats in by_disease.items()}
    return Index(file.checked, rows, recruiting, invited, dict(countries), frozenset(known), by_disease, per_disease)


def counted(rows: Sequence[Row]) -> Tuple[int, int, Dict[str, int], Dict[str, int]]:
    """(recruiting, by invitation, recruiting per country, by invitation per country) for these rows."""
    recruiting = invited = 0
    here: collections.Counter = collections.Counter()
    there: collections.Counter = collections.Counter()
    for row in rows:
        if row.invited:
            invited += 1
            there.update(set(row.countries))
        else:
            recruiting += 1
            here.update(set(row.countries))
    return recruiting, invited, dict(here), dict(there)


# ---------------------------------------------------------------- small helpers
def _words(template: str, **more) -> str:
    return template.format(**more)


def _plural(n: int, one: str, many: str) -> str:
    return one if n == 1 else many.format(n=num(n))


def phase_words(tokens: Sequence[str]) -> str:
    """web/index.html's studyPhaseWords: "PHASE2","PHASE3" -> "Phase 2/3"; "NA" is left out."""
    found = []
    for token in tokens:
        hit = PHASE_TOKEN.match(token or "")
        if hit:
            found.append((bool(hit.group(1)), hit.group(2)))
    if found and not any(early for early, _ in found):
        return "Phase " + "/".join(number for _, number in found)
    return " / ".join(("Early " if early else "") + "Phase " + number for early, number in found)


def starts_later(year: Optional[int], checked: Optional[str], status: str = "") -> bool:
    """Ticket FIXR (V25): True when a trial has not started by the register's read date: its start year is after the
    year the register was read (checked, "2026-12-14"), or its status is Not yet recruiting. With no read date only
    the status says. Then its card says "Starts {year}" (L26) in place of "Started {year}"."""
    if status in ("Not yet recruiting", "NOT_YET_RECRUITING"):
        return True
    read = re.match(r"(\d{4})-\d{2}-\d{2}$", checked or "")
    return bool(read) and isinstance(year, int) and year > int(read.group(1))


def phase_and_year(row: Row, checked: str = "") -> str:
    """"Phase 3 · Started 2026"; "Phase not given" when the register gives none. The year is the register's start
    date and nothing else: no date, no year. "Starts 2027" when 2027 is after the year the register was read
    (checked, ticket FIXR)."""
    parts = [phase_words(row.phases) or NO_PHASE]
    if row.year is not None:
        parts.append((STARTS if starts_later(row.year, checked) else STARTED).format(year=row.year))
    return " · ".join(parts)


def where_words(row: Row, chosen: str = "") -> str:
    """The disease pages' countriesWords, with "Recruiting in" in front: up to three, then "and n more"."""
    names = sorted(row.countries)
    if not names:
        return ""
    if chosen and chosen in names:
        names = [chosen] + [name for name in names if name != chosen]
    if len(names) > 3:
        places = ", ".join(names[:3]) + f" and {len(names) - 3} more"
    else:
        places = disease_page.listed(names)
    return (WHERE_INVITED if row.invited else WHERE).format(places=places)


def _place(country: str) -> str:
    return "the " + country if country in disease_page.THE_COUNTRIES else country


def country_slug(name: str) -> str:
    """Ticket TRIALS1e: a country's address part, lower case with hyphens: "United States" -> "united-states"."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")


def country_names(known: Iterable[str]) -> Dict[str, str]:
    """{country slug: country name} for the countries the file names. Two names with one slug: the first A to Z wins."""
    found: Dict[str, str] = {}
    for name in sorted(known):
        slug = country_slug(name)
        if slug:
            found.setdefault(slug, name)
    return found


def href(slug: str = "", country: str = "") -> str:
    """The page's address for a disease page's slug and a country's name (ticket TRIALS1e):
    /trials/<slug>/<country-slug>. A country with no disease has no path form: /trials?country=<name>."""
    return _href(slug, country)


def _href(slug: str = "", country: str = "", page: int = 1, q: str = "") -> str:
    """slug is a disease page's slug ("" for none). /trials/<slug>, /trials/<slug>/<country-slug>, ?page=N for page 2 on.
    Without a disease the country and the typed words are plain query parts, as before."""
    pairs: List[Tuple[str, str]] = []
    path = PATH
    if slug:
        path += "/" + urllib.parse.quote(slug, safe="-")
        if country and country_slug(country):
            path += "/" + country_slug(country)
    else:
        pairs += [(key, value) for key, value in (("country", country), ("q", q)) if value]
    if page > 1:
        pairs.append(("page", str(page)))
    return path + ("?" + urllib.parse.urlencode(pairs, quote_via=urllib.parse.quote_plus) if pairs else "")


def _back(disease: str, country: str, page: int) -> str:
    pairs = [(BACK_PARAM, "trials")]
    pairs += [(key, value) for key, value in ((BACK_DISEASE, disease), (BACK_COUNTRY, country)) if value]
    if page > 1:
        pairs.append((BACK_PAGE, str(page)))
    return "&amp;".join(f"{key}={urllib.parse.quote_plus(value)}" for key, value in pairs)


def with_back_link(page: str, query: Mapping[str, str], diseases: Optional[Mapping[str, Tuple[str, str]]] = None) -> str:
    """"← Back to your trials list" at the top of a disease or medicine page opened from /trials. Made only from
    parts that pass their own check (a disease id, a country name, a page number); anything else leaves the page as
    it was, so the link can never go anywhere but /trials. The same filters come back."""
    if query.get(BACK_PARAM) != "trials":
        return page
    disease = (query.get(BACK_DISEASE) or "").strip()
    country = (query.get(BACK_COUNTRY) or "").strip()
    number = (query.get("tp") or "1").strip()
    if disease and not _DISEASE_ID.fullmatch(disease):
        return page
    if country and not _COUNTRY.fullmatch(country):
        return page
    if not number.isdigit() or not 1 <= int(number) <= 99999:
        return page
    start = '<main class="wrap main">\n'
    if page.count(start) != 1:
        return page
    slug = (diseases or {}).get(disease, ("", ""))[0] if disease else ""
    if disease and not slug:
        return page
    link = _href(slug, country, int(number)).replace("&", "&amp;")
    return page.replace(start, f'{start}<p class="t-back"><a href="{link}">{BACK_LINK}</a></p>\n', 1)


# ---------------------------------------------------------------- what the page needs to know about the site
@dataclasses.dataclass
class Site:
    """The site's own facts, handed in by api.py."""
    diseases: Mapping[str, Tuple[str, str]]                                # listed disease id -> (slug, shown name)
    names: Optional[object] = None                                         # one_search.Names (diseases), or None
    medicines: Callable[[Sequence[str]], Mapping[str, Sequence[Tuple[str, str]]]] = lambda ncts: {}
    extras: Mapping[str, str] = dataclasses.field(default_factory=dict)    # the footer's facts
    now: Optional[datetime.datetime] = None


def listed_diseases(pages) -> Dict[str, Tuple[str, str]]:
    """{id: (slug, shown name)} for every disease whose page is listed."""
    if pages is None:
        return {}
    rows = pages._all("select id, slug, name from page where level = 'listed' and slug is not null")
    return {row[0]: (row[1], disease_page.display_name(row[0], row[2])) for row in rows}


# Ticket TRIALS1b. Broad groups the chips leave out (Shreshth's choice, 10 Dec): Open Targets' 26 top-level groups (the
# therapeutic areas of release 26.12) and the two broad labels Cancer and Pain. A group still has its page and
# can be searched and picked; only the "Most trials recruiting" chips skip it, so the next specific diseases fill.
CHIP_BROAD_GROUPS = frozenset((
    "EFO_0000651", "EFO_0001444", "EFO_0002571", "EFO_0010282", "GO_0008150", "MONDO_0002025", "MONDO_0002051",
    "MONDO_0002118", "MONDO_0002515", "MONDO_0004995", "MONDO_0005046", "MONDO_0005071", "MONDO_0005151",
    "MONDO_0005550", "MONDO_0005570", "MONDO_0005583", "MONDO_0021205", "MONDO_0024458", "MONDO_0045024",
    "OTAR_0000006", "OTAR_0000009", "OTAR_0000010", "OTAR_0000014", "OTAR_0000017", "OTAR_0000018", "OTAR_0000020",
    "MONDO_0004992",   # cancer
    "HP_0012531",      # pain
))


def top_diseases(index: Index, site: Site, n: int = CHIPS) -> List[Tuple[str, int]]:
    """The specific diseases with the most recruiting trials, ties to the lower id: (id, count). Broad groups
    (CHIP_BROAD_GROUPS) are skipped, so the list fills with the next ones."""
    have = [(d, c) for d, c in index.disease_recruiting.items()
            if c >= 1 and d in site.diseases and d not in CHIP_BROAD_GROUPS]
    have.sort(key=lambda pair: (-pair[1], pair[0]))
    return have[:n]


def matches(index: Index, site: Site, query: str) -> List[Tuple[str, str, int]]:
    """(id, name, recruiting trials) for the listed diseases the one search finds for these words that have at least
    one recruiting trial; most trials first, ties by name. The same finder as the home page's box (HP-3)."""
    query = (query or "").strip()[:FIELD]
    if not query or site.names is None:
        return []
    seen, found = set(), []
    for hit in site.names.search(query).rows:
        entry = hit.entry
        if entry.kind != "disease" or entry.id in seen or entry.id not in site.diseases:
            continue
        seen.add(entry.id)
        count = index.disease_recruiting.get(entry.id, 0)
        if count >= 1:
            found.append((entry.id, site.diseases[entry.id][1], count))
    found.sort(key=lambda row: (-row[2], row[1].lower()))
    return found


# ---------------------------------------------------------------- drawing
SEARCH_GLYPH = ('<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
                'aria-hidden="true" focusable="false"><circle cx="11" cy="11" r="7.5"/><path d="m17 17 4.5 4.5"/></svg>')

# Screen only. Colours are the site's variables, so the night view follows; the sky and the gold are the home page's.
CSS = """
/* Ticket TRIALS1: the trials page (design TRIALS-D1, direction A). */
.t-page-wrap{display:flex;flex-direction:column;gap:18px}
.t-sky{background:var(--night-band,#101F31);box-shadow:0 0 0 100vmax var(--night-band,#101F31);clip-path:inset(0 -100vmax);margin-top:-28px;padding:28px 0 32px;display:flex;flex-direction:column;gap:22px;color:#F5F0E8}
.t-sky h1{font-size:35px;line-height:1.1;font-weight:700;letter-spacing:-.035em;color:#F5F0E8;margin:0}
.t-gold{color:#E9B45B}
.t-sky p,.t-sky label{color:#C4D2D9}
.t-line{margin:0;font-size:17px}
.t-lead{display:flex;flex-direction:column;gap:14px;min-width:0}
.t-label{display:block;font-size:12px;margin:0 0 5px;color:#C4D2D9}
.t-box{display:flex;align-items:center;gap:8px;background:var(--paper,#fff);border:1px solid #C7D7D9;border-radius:14px;padding:7px 8px;color:#2F7778}
.t-box svg{flex:none;margin-left:6px;color:#2F7778}
.t-box input{min-width:0;flex:1;border:0;outline:0;background:transparent;color:var(--navy);font-size:16px;min-height:44px;box-sizing:border-box;padding:0}
.t-box .t-see,.t-go,.t-btn.t-main{border:0;border-radius:9px;background:var(--night-fill,#287D7C);color:var(--night-fill-text,#fff);padding:0 16px;font-weight:650;font-size:14px;min-height:44px;white-space:nowrap}
.t-box:focus-within,.t-select:focus-visible,.t-sky a:focus-visible,.t-box button:focus-visible,.t-go:focus-visible{outline:3px solid #E9B45B;outline-offset:2px}
.t-chips{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.t-chip{display:inline-flex;align-items:center;gap:6px;min-height:44px;padding:0 12px;border-radius:999px;border:1px solid #36507A;color:#F5F0E8;font-size:14px;text-decoration:none;box-sizing:border-box}
.t-chip b{font-weight:650}.t-n{font-variant-numeric:tabular-nums}
.t-chip .t-n{color:#C4D2D9}
.t-chip:hover{border-color:#E9B45B}
.t-pick{max-width:340px}
.t-select{display:block;width:100%;min-height:48px;padding:8px 10px;border:1px solid #C7D7D9;border-radius:10px;background:var(--paper,#fff);color:var(--navy,#101F31);font-size:16px;box-sizing:border-box}
.t-select option{background:var(--paper,#fff);color:var(--navy,#101F31)}
.t-go{margin-top:8px;display:inline-block}
.js .t-go{display:none}
.t-live{margin:0}
.t-live:empty{display:none}
.t-matches{list-style:none;margin:0;padding:6px;background:var(--paper);border:1px solid var(--line);border-radius:12px;max-width:720px}
.t-matches li+li{border-top:1px solid var(--line)}
.t-match{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:44px;padding:8px 10px;border-radius:8px;color:var(--navy);text-decoration:none}
.t-match:hover,.t-match:focus-visible{background:var(--mist)}
.t-match .t-n{color:var(--muted);font-size:13px;white-space:nowrap}
.t-big{display:flex;flex-direction:column;gap:6px}
.t-number{font-family:"Space Grotesk",system-ui,-apple-system,"Segoe UI",sans-serif;font-weight:700;font-size:72px;line-height:.95;letter-spacing:-.04em;color:#E9B45B;margin-top:10px}
.t-number-line{font-family:"Space Grotesk",system-ui,-apple-system,"Segoe UI",sans-serif;font-weight:600;font-size:22px;line-height:1.25;letter-spacing:-.02em;color:#F5F0E8;margin:0}
.t-number-fact{font-size:14px;margin:0}
.t-steps{list-style:none;margin:0;padding:0;display:grid;gap:12px}
.t-steps li{display:flex;gap:14px;align-items:flex-start;background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:16px}
.t-step-n{flex:none;width:40px;height:40px;border-radius:50%;background:var(--night-band,#101F31);color:#E9B45B;display:flex;align-items:center;justify-content:center;font-family:"Space Grotesk",system-ui,sans-serif;font-weight:700;font-size:22px}
.t-steps b{display:block;font-family:"Space Grotesk",system-ui,sans-serif;font-size:18px;letter-spacing:-.02em;line-height:1.25}
.t-steps span span,.t-steps li>span:last-child span{font-size:14px;color:var(--muted)}
.t-promise{display:flex;align-items:center;gap:18px;background:var(--night-band,#101F31);color:#F5F0E8;border-radius:16px;padding:18px 20px}
.t-promise .t-zero{font-family:"Space Grotesk",system-ui,sans-serif;font-weight:700;font-size:64px;line-height:.9;color:#E9B45B}
.t-promise b{display:block;font-family:"Space Grotesk",system-ui,sans-serif;font-size:22px;letter-spacing:-.03em;line-height:1.2}
.t-promise span span{font-size:14px;color:#C4D2D9}
.t-small{margin:0;font-size:13px;line-height:1.5;color:var(--muted)}
.t-band{background:#E9B45B;box-shadow:0 0 0 100vmax #E9B45B;clip-path:inset(0 -100vmax);color:#101F31;padding:40px 0;display:flex;flex-direction:column;align-items:flex-start;gap:20px;margin-top:10px}
.t-band div{font-family:"Space Grotesk",system-ui,sans-serif;font-weight:700;font-size:30px;line-height:1.12;letter-spacing:-.035em}
.t-band a{background:#101F31;color:#F5F0E8;text-decoration:none;font-weight:650;font-size:15px;padding:0 20px;min-height:48px;border-radius:10px;display:inline-flex;align-items:center;gap:8px}
.t-band a:focus-visible{outline:3px solid #101F31;outline-offset:3px}
.t-top{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:2px 8px}
.t-crumb{display:inline-flex;align-items:center;min-height:44px;font-size:13px}
.t-page-wrap h1.t-h1{font-size:29px;line-height:1.12;margin:0}
.t-filters{display:flex;flex-direction:column;gap:12px}
.t-picked-box{display:flex;align-items:center;gap:8px;min-height:48px;box-sizing:border-box;border:1px solid #C7D7D9;border-radius:10px;background:var(--paper);padding:0 0 0 12px;color:var(--teal-text)}
.t-picked{flex:1;min-width:0;font-size:16px;color:var(--navy);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.t-clear{flex:none;display:inline-flex;align-items:center;justify-content:center;width:44px;height:44px;color:var(--muted);font-size:22px;text-decoration:none}
.t-filters .t-select,.t-filters .t-box{border-color:#C7D7D9}
.t-filters .t-label{color:var(--muted)}
.t-filters .t-box{padding:0 0 0 12px;border-radius:10px;min-height:48px;box-sizing:border-box}
.t-filters .t-box:focus-within,.t-filters .t-select:focus-visible,.t-clear:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.t-panel{margin-top:0}
.t-panel .r-head{padding-bottom:18px}
.t-panel .r-name h2{white-space:normal}
.t-list{background:var(--paper);border:1px solid var(--line);border-radius:16px;padding:0 16px;list-style:none;margin:0}
.t-row{padding:16px 0;display:flex;flex-direction:column;gap:6px;min-width:0}
.t-row+.t-row{border-top:1px solid var(--line)}
.t-nct{font-size:13px;font-weight:700;color:var(--teal-text)}
.t-phase{font-size:13px;font-weight:700;color:var(--neutral);white-space:nowrap}
.t-title{font-family:"Space Grotesk",system-ui,sans-serif;font-weight:600;font-size:17px;line-height:1.3;letter-spacing:-.02em;overflow-wrap:anywhere}
.t-invite{font-size:13px;font-weight:700;color:var(--navy)}
.t-where{font-size:14px;color:var(--muted)}
.t-rowchips{display:flex;flex-wrap:wrap;gap:8px;margin-top:2px}
.t-row .t-chip{border-color:var(--line);background:var(--mist);color:var(--teal-text);font-size:13px}
.t-row .t-chip span:first-child{color:var(--muted)}
.t-more{display:inline-flex;align-items:center;min-height:44px;font-size:13px;color:var(--muted)}
.t-foot{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:4px 16px}
.t-link{font-size:15px;font-weight:650;text-decoration:underline;text-underline-offset:3px;display:inline-flex;align-items:center;min-height:44px}
.t-checked{font-size:12px;color:var(--muted)}
.t-pager{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px 16px}
.t-pager p{margin:0;font-size:13px;color:var(--muted)}
.t-pages{display:flex;gap:8px}
.t-pages a{display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:0 20px;border:1px solid var(--teal);border-radius:10px;color:var(--teal-text);font-weight:700;text-decoration:none}
.t-pages a:hover{background:var(--mist)}
.t-try{background:var(--paper);border:1px solid var(--line);border-radius:16px;padding:18px 16px;display:flex;flex-direction:column;gap:12px}
.t-try h2{font-family:"Space Grotesk",system-ui,sans-serif;margin:0;font-size:20px;letter-spacing:-.02em}
.t-buttons{display:flex;flex-direction:column;gap:10px}
.t-btn{display:flex;align-items:center;min-height:48px;padding:10px 18px;border-radius:10px;border:1px solid #C7D7D9;background:var(--paper);color:var(--navy);font-size:16px;font-weight:650;text-decoration:none;box-sizing:border-box}
.t-btn.t-main{padding:10px 18px;font-size:16px}
.t-try .t-link{align-self:flex-start}
.t-back{margin:0 0 6px}
.t-back a{display:inline-flex;align-items:center;min-height:44px;font-size:14px;font-weight:650}
@media(min-width:760px){
.t-sky{margin-top:-44px;padding:44px 0 44px;flex-direction:row;align-items:center;gap:48px}
.t-sky h1{font-size:clamp(35px,4.375vw,50px)}
.t-lead{flex:1 1 0}.t-big{flex:0 0 280px}
.t-number{font-size:96px}
.t-steps{grid-template-columns:repeat(3,minmax(0,1fr))}
.t-band{flex-direction:row;align-items:center;justify-content:space-between}
.t-band div{font-size:34px}
body[data-page="trials"] .main:has(.t-band){padding-bottom:0}
.t-filters{flex-direction:row;align-items:flex-end}
.t-filters>div:first-child{flex:2 1 0;min-width:0}.t-filters>div+div{flex:1 1 0;min-width:0}
.t-buttons{flex-direction:row;flex-wrap:wrap}
}
@media print{.t-live,.t-go,.t-band a{display:none!important}}
"""

# Ticket DA2 / DA1-01: 5px above the Country label, matching the other 5px gaps in this box.
DA2_CSS = ".t-chips{margin-bottom:5px}"
CSS += DA2_CSS

# The night view's own touches, written for the sun and moon button too: it sets html[data-mode=dark] and the
# night style element's media, and a phone in dark mode matches (prefers-color-scheme: dark) on its own.
NIGHT_CSS = """
"""

# Type-ahead and the self-sending drop-down. Both are only help: the form is a plain GET without them.
SCRIPT = """<script>(function(){
var f=document.getElementById("trials-form"),q=document.getElementById("trials-q"),live=document.getElementById("t-live"),
s=document.getElementById("trials-country"),timer=0,last="";
if(s)s.addEventListener("change",function(){var o=s.options[s.selectedIndex],h=o&&o.getAttribute("data-href");if(h)location.href=h;else f.submit()});
if(!q||!live)return;
q.addEventListener("input",function(){clearTimeout(timer);var v=q.value.trim();
if(v.length<2||v===last){if(v.length<2){live.innerHTML="";last=""}return}
timer=setTimeout(function(){last=v;var c=s?s.value:"";
fetch("/trials?frag=1&q="+encodeURIComponent(v)+(c?"&country="+encodeURIComponent(c):""),{credentials:"same-origin"})
.then(function(r){return r.ok?r.text():""}).then(function(t){if(q.value.trim()===v)live.innerHTML=t}).catch(function(){})},150)});
q.addEventListener("keydown",function(e){if(e.key==="Escape")live.innerHTML=""});
})()</script>"""


def _pick_list(found: Sequence[Tuple[str, str, int]], country: str, limit: int, site: Site) -> str:
    items = "".join(
        f'<li><a class="t-match" href="{esc(_href(site.diseases[d][0], country))}" rel="nofollow"><span class="t-name">{esc(name)}</span>'
        f'<span class="t-n">{esc(PICK_COUNT.format(n=num(count)))}</span></a></li>'
        for d, name, count in found[:limit])
    return f'<ul class="t-matches">{items}</ul>' if items else ""


def fragment(index: Index, site: Site, query: str, country: str = "") -> str:
    """The type-ahead's list: the same matches the no-script page lists, the first few."""
    return _pick_list(matches(index, site, query), country, LIVE_MATCHES, site)


def _country_options(counts: Mapping[str, int], invited_only: Sequence[str], total: int, country: str,
                     slug: str = "") -> str:
    """"All countries (n)" first, then the countries by trial count, most first; the chosen one stays in the box even
    with no trial there (design: "South Korea (0)")."""
    order = sorted(counts, key=lambda name: (-counts[name], name))
    def go(name: str) -> str:  # ticket TRIALS1e: with a disease chosen, a pick goes straight to its readable address
        return f' data-href="{esc(_href(slug, name))}"' if slug else ""

    out = [f'<option value=""{go("")}{" selected" if not country else ""}>{esc(ALL_COUNTRIES.format(n=num(total)))}</option>']
    if country and country not in counts and country not in invited_only:
        out.append(f'<option value="{esc(country)}"{go(country)} selected>{esc(country)} (0)</option>')
    for name in order:
        out.append(f'<option value="{esc(name)}"{go(name)}{" selected" if name == country else ""}>'
                   f'{esc(name)} ({num(counts[name])})</option>')
    for name in sorted(invited_only):
        out.append(f'<option value="{esc(name)}"{go(name)}{" selected" if name == country else ""}>'
                   f'{esc(name)} (by invitation only)</option>')
    return "".join(out)


def _country_box(options: str) -> str:
    return (f'<div class="t-pick" id="trials-country-box"><label class="t-label" for="trials-country">{COUNTRY_LABEL}'
            f'</label><select class="t-select" id="trials-country" name="country">{options}</select>'
            f'<button class="t-go" type="submit">{COUNTRY_GO}</button></div>')


def _head(title: str, robots: str = "noindex", description: Optional[str] = None) -> str:
    """Ticket TRIALS1d: every trials page names /trials as its canonical; only the landing page asks to be indexed."""
    return disease_page._head(f"{title} | {BRAND}", description, CANONICAL, robots, extra_css=CSS + NIGHT_CSS)


def _page(title: str, main: str, extras: Mapping[str, str], script: bool = True, indexable: bool = False) -> str:
    footer = disease_page._footer(**extras)
    tail = disease_page._umami_only() + (SCRIPT if script else "")
    head = _head(title, "index", DESCRIPTION) if indexable else _head(title)
    return disease_page._shell(head, main, footer, ' data-page="trials"', tail)


def sitemap_text() -> str:
    """sitemap-trials.xml: /trials and nothing else (ticket TRIALS1d). No short address, no filtered address."""
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"<url><loc>{esc(CANONICAL)}</loc></url>\n</urlset>\n")


def _panel(count: int, fact: str) -> str:
    head = disease_page.live_parts()["recruiting_head"]
    shown = "d4" if count > 999 else "d3" if count > 99 else ""
    return (f'<section class="recruiting t-panel" id="recruiting-panel" aria-labelledby="recruiting-heading">'
            f'<div class="r-head">{head}<span class="r-number {shown}" aria-hidden="true">{num(count)}</span></div>'
            f'<p class="r-fact" aria-live="polite">{esc(fact)}</p>'
            f'<p class="r-caution">{CAUTION}</p></div></section>')


def landing(index: Index, site: Site, query: str = "", country: str = "", indexable: bool = False) -> str:
    """The sky band, the three steps, the promise and the gold band. With query: the diseases that match it too.
    indexable (ticket TRIALS1d): the plain /trials only; a typed or filtered landing is never indexed."""
    date = day_words(index.checked)
    big = BIG_LINE.format(m=_plural(len(index.countries), "1 country", "{n} countries"))
    us = index.countries.get(disease_page.RECRUITING_US, 0)
    fact = (US_LINE.format(n=num(us)) if us else "") + CHECKED.format(date=date)
    chips = "".join(
        f'<li><a class="t-chip" href="{esc(_href(site.diseases[d][0], country))}" rel="nofollow"><b>{esc(site.diseases[d][1])}</b> '
        f'<span class="t-n">{num(count)}</span></a></li>' for d, count in top_diseases(index, site))
    chips = (f'<div><div class="t-label">{CHIPS_LABEL}</div><ul class="t-chips">{chips}</ul></div>' if chips else "")
    options = _country_options(index.countries, [c for c in index.known_countries if c not in index.countries],
                               index.recruiting, country)
    found = matches(index, site, query) if query else []
    picked = ""
    if query:
        if found:
            picked = (f'<section class="t-found" id="t-found" aria-labelledby="t-found-title">'
                      f'<h2 id="t-found-title">{esc(PICK_TITLE.format(q=query))}</h2>{_pick_list(found, country, MATCHES, site)}'
                      f'</section>')
        else:
            picked = f'<p class="t-small" role="status" id="t-found">{esc(PICK_NONE.format(q=query))}</p>'
    steps = "".join(f'<li><span class="t-step-n" aria-hidden="true">{at}</span><span><b>{esc(title)}</b>'
                    f'<span>{esc(text)}</span></span></li>' for at, (title, text) in enumerate(STEPS, start=1))
    main = (
        f'<div class="t-page-wrap" id="trials">'
        f'<section class="t-sky" aria-labelledby="t-h1"><div class="t-lead"><h1 id="t-h1">{H1}</h1>'
        f'<p class="t-line">{LINE}</p>'
        f'<form id="trials-form" method="get" action="{PATH}" role="search" autocomplete="off">'
        f'<label class="t-label" for="trials-q">{BOX_LABEL}</label>'
        f'<div class="t-box">{SEARCH_GLYPH}<input id="trials-q" name="q" type="search" maxlength="{FIELD}" '
        f'placeholder="{BOX_HINT}" value="{esc(query)}"><button class="t-see" type="submit">{BOX_BUTTON}</button></div>'
        f'<div class="t-live" id="t-live" aria-live="polite"></div>{chips}{_country_box(options)}</form></div>'
        f'<div class="t-big"><div class="t-number">{num(index.recruiting)}</div>'
        f'<p class="t-number-line">{esc(big)}</p><p class="t-number-fact">{esc(fact)}</p></div></section>'
        f'{picked}'
        f'<h2 class="t-steps-title">{STEPS_TITLE}</h2><ol class="t-steps">{steps}</ol>'
        f'<div class="t-promise"><span class="t-zero" aria-hidden="true">{SPONSORED_NUMBER}</span>'
        f'<span><b>{SPONSORED_NUMBER} {SPONSORED_TITLE}</b><span>{SPONSORED_LINE}</span></span></div>'
        f'<p class="t-small">{SOURCE_LINE.format(date=date)}</p><p class="t-small">{FOOT} {CAUTION}</p>'
        f'<section class="t-band"><div>{BAND}</div><a href="#trials-q">{BAND_BUTTON} <span aria-hidden="true">→</span>'
        f'</a></section></div>')
    return _page(LANDING_TITLE, main, site.extras, indexable=indexable and not query and not country)


def _fact(disease_name: str, country: str, scope: Sequence[Row], whole: Sequence[Row], date: str) -> Tuple[int, str]:
    """(the gold count, the fact line). The disease pages' sentences, then TRIALS1's empty one."""
    n, invited, here, _ = counted(scope)
    day = CHECKED.format(date=date)
    inv = disease_page._invitation_words(invited)
    if country:
        place = _place(country)
        if n == 0 and invited >= 1:
            return 0, (f"No trials are recruiting in {place}. " + ("1 is" if invited == 1 else f"{num(invited)} are")
                       + f" by invitation only. {day}")
        if n == 0:
            others = sum(1 for row in whole if not row.invited)
            if others == 0:
                return 0, f"No trials are recruiting in {place}. {day}"
            return 0, (f"No trials are recruiting in {place}. "
                       + ("1 is recruiting in another country. " if others == 1
                          else f"{num(others)} are recruiting in other countries. ") + day)
        return n, _plural(n, "1 trial is", "{n} trials are") + f" recruiting in {place}. {inv}{day}"
    if n == 0 and invited == 0:
        return 0, NONE_FOR_DISEASE.format(name=disease_name, date=date)
    m = len(here)
    return n, (_plural(n, "1 trial is", "{n} trials are") + " recruiting in "
               + _plural(m, "1 country", "{n} countries") + f". {inv}{day}")


def _row(row: Row, site: Site, index: Index, country: str, disease: str, page: int, date: str,
         medicines: Mapping[str, Sequence[Tuple[str, str]]]) -> str:
    back = _back(disease, country, page)
    shown = disease or _most_specific(row, site, index)
    chips = ""
    if shown and shown in site.diseases:
        slug, name = site.diseases[shown]
        chips += (f'<a class="t-chip t-disease" href="/disease/{urllib.parse.quote(slug, safe="-")}?{back}">'
                  f'<span>{DISEASE_TAG}</span><b>{esc(name)}</b><span aria-hidden="true">→</span></a>')
    linked = list(medicines.get(row.nct) or ())
    for name, slug in linked[:3]:
        chips += (f'<a class="t-chip t-medicine" href="/medicine/{urllib.parse.quote(slug, safe="-")}?{back}">'
                  f'<span>{MEDICINE_TAG}</span><b>{esc(name)}</b><span aria-hidden="true">→</span></a>')
    if len(linked) > 3:
        chips += f'<span class="t-more">and {len(linked) - 3} more</span>'
    where = where_words(row, country)
    return (f'<li class="t-row"><div class="t-top"><span class="t-nct">{esc(row.nct)}</span>'
            f'<span class="t-phase">{esc(phase_and_year(row, index.checked))}</span></div>'
            f'<div class="t-title">{esc(row.title)}</div>'
            + (f'<div class="t-invite">{INVITE_ROW}</div>' if row.invited else "")
            + (f'<div class="t-where">{esc(where)}</div>' if where else "")
            + (f'<div class="t-rowchips">{chips}</div>' if chips else "")
            + f'<div class="t-foot"><a class="t-link" href="{esc(row.url)}" target="_blank" '
              f'rel="noopener noreferrer">{CONTACTS} ↗</a>'
              f'<span class="t-checked">{esc(ROW_CHECKED.format(date=date))}</span></div></li>')


def _most_specific(row: Row, site: Site, index: Index) -> str:
    """For a list that is not about one disease: the row's disease chip is its listed disease with the fewest trials
    (the narrowest), ties to the lower id. "" when none of its diseases has a listed page."""
    listed = [d for d in row.diseases if d in site.diseases]
    return min(listed, key=lambda d: (len(index.by_disease.get(d, ())), d)) if listed else ""


def listing(index: Index, site: Site, disease: str, country: str, page: int) -> Optional[str]:
    """One list page. None when page is past the last one."""
    date = day_words(index.checked)
    name = site.diseases[disease][1] if disease else ""
    whole = index.of(disease)
    scope = [row for row in whole if not country or country in row.countries]
    count, fact = _fact(name, country, scope, whole, date)
    last = max(1, -(-len(scope) // PAGE_SIZE))
    if page > last:
        return None
    shown = scope[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]
    medicines = site.medicines([row.nct for row in shown]) or {}
    rows_html = "".join(_row(row, site, index, country, disease, page, date, medicines) for row in shown)
    # The country box: this disease's counts (or everything's), most first.
    n_all, _, here, there = counted(whole)
    slug = site.diseases[disease][0] if disease else ""
    options = _country_options(here, [c for c in there if c not in here], n_all, country, slug)
    if disease:
        box = (f'<div><span class="t-label">Disease</span><div class="t-picked-box">{SEARCH_GLYPH}'
               f'<span class="t-picked" id="trials-picked">{esc(name)}</span>'
               f'<a class="t-clear" href="{esc(_href("", country))}" aria-label="{CLEAR}"><span aria-hidden="true">×</span></a>'
               f'</div><input type="hidden" name="disease" value="{esc(disease)}"></div>')
    else:
        box = (f'<div><label class="t-label" for="trials-q">Disease</label><div class="t-box">{SEARCH_GLYPH}'
               f'<input id="trials-q" name="q" type="search" maxlength="{FIELD}" placeholder="{BOX_HINT}">'
               f'<button class="t-see" type="submit">{BOX_BUTTON}</button></div><div class="t-live" id="t-live" '
               f'aria-live="polite"></div></div>')
    filters = (f'<form id="trials-form" class="t-filters" method="get" action="{PATH}" role="search">{box}'
               f'{_country_box(options)}</form>')
    empty = ""
    if count == 0 and not shown:
        others = sum(1 for row in whole if not row.invited)
        buttons = ""
        if others:
            buttons += f'<a class="t-btn t-main" href="{esc(_href(slug))}">{esc(EMPTY_ALL.format(n=num(others)))}</a>'
        buttons += f'<a class="t-btn" href="#trials-country">{EMPTY_OTHER}</a>'
        if disease:
            buttons += (f'<a class="t-btn" href="/disease/{urllib.parse.quote(slug, safe="-")}'
                        f'?{_back(disease, country, 1)}">{EMPTY_PAGE}</a>')
        register = (f'<a class="t-link" href="{esc(trials.condition_search_url(name))}" target="_blank" '
                    f'rel="noopener noreferrer">{EMPTY_REGISTER}</a>') if name else ""
        empty = (f'<section class="t-try" aria-labelledby="t-try-title"><h2 id="t-try-title">{EMPTY_TITLE}</h2>'
                 f'<div class="t-buttons">{buttons}</div>{register}<p class="t-small">{EMPTY_NOTE}</p></section>')
    pager = ""
    if last > 1:
        a, b = (page - 1) * PAGE_SIZE + 1, min(page * PAGE_SIZE, len(scope))
        links = ""
        if page > 1:
            links += f'<a class="t-page" rel="prev" href="{esc(_href(slug, country, page - 1))}">{PREVIOUS}</a>'
        if page < last:
            links += f'<a class="t-page" rel="next" href="{esc(_href(slug, country, page + 1))}">{NEXT}</a>'
        pager = (f'<nav class="t-pager" aria-label="Pages"><p>{esc(SHOWING.format(a=num(a), b=num(b), n=num(len(scope))))}'
                 f'</p><div class="t-pages">{links}</div></nav>')
    title = (f"{name} trials recruiting" if name else TITLE) + (f" in {country}" if country else "")
    main = (f'<div class="t-page-wrap" id="trials"><div><a class="t-crumb" href="{PATH}">{BACK_TO_LANDING}</a>'
            f'<h1 class="t-h1">{LIST_TITLE}</h1></div>{filters}{_panel(count, fact)}{empty}'
            + (f'<ol class="t-list" id="t-list">{rows_html}</ol>' if rows_html else "")
            + f'{pager}<p class="t-small">{FOOT} {CAUTION}</p></div>')
    return _page(title, main, site.extras)


# ---------------------------------------------------------------- the home page card
def home_row(count: int) -> str:
    return HOME_CARD_REST.format(n=num(count))
