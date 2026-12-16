"""Ticket HP-3. One search for every kind of page: /search?q=...

Behind ONE_SEARCH_ENABLED (api.py). The answer page is drawn on the server
from Moonlight's own files, so it works with scripts off and asks Open
Targets nothing:

    pages.sqlite            every disease page: id, slug, the name the page shows,
                            its own "Also called" names, listed or not
    moonlight_ot.sqlite     the copy: each disease's exact synonyms, its direct
                            parents and whether it is filed under "measurement"
    medicines.sqlite        every medicine with a page: name, forms' names, ids
    abbreviations.json      the short-form hand list (kept)

The rules (HP1 study, step 2; MAIN 8, 5 Dec):

1. A page whose whole name, other name or short form equals what was typed
   goes on top under "Exact match", whatever its kind. An id (MONDO, ChEMBL)
   typed whole counts the same way. So do two names typed together, the
   second in brackets, "acid reflux (GERD)": each is looked up whole (added
   5 Dec to reach MAIN 8's 86 of DA8's 100; it never goes straight to a page).
   HP-7: a row of moonlight/everyday_words.json (the words as a person types
   them -> one page) is an exact match too, and its page goes first, except
   that a page whose own name is exactly what was typed comes before a row.
2. Then the groups, always in the order Diseases, Medicines, Proteins. An
   empty group is not shown.
3. Each group shows three rows, then "All N diseases.".
4. If only one page matches, and it matches whole: 303, straight to it.
   MEDS1: a medicine search with exactly one exact match (its own name or
   another name) goes straight to that medicine even when other pages only
   contain the words. Two or more exact matches stay on the list. A class
   word never goes straight to one medicine.
5. Moonlight never picks between meanings: every whole match is shown.
6. Typed text shorter than four letters matches whole names and short forms
   only, never the inside of another name. MEDS1: once the inside of a name
   is allowed, a word of six letters or fewer matches a whole word, not the
   middle or the front of a longer word. "cipro" does not match
   "reciprocating". "vitamin d" does not match "vitamin deficiency".
7. When nothing matches: H18 (and H19 for a question), "Did you mean:" if
   any, the A to Z links and the guide link.

Inside a group, SR1's order: starts with, then holds; listed before unlisted;
a parent before its subtype; a measurement never first.

Ticket LIST1: an unlisted process, trait or broad label (moonlight/not_diseases.json)
says its kind on its row ("Process", "Trait", "Label"; UNSIGNED words) in place of
"Disease". MAIN 9 (6 Dec): otherwise it is treated exactly as a measurement is: never
first (unless an everyday-words row chooses it), and never opened straight away (rule 4).

Ticket LIST1b (MAIN 9, 7 Dec): if every exact match is a measurement or such an entry, and a
listed disease is in the Diseases group, the Diseases group comes first and the "Exact match"
section follows it, still tagged; the other groups keep their places after it. Like moving the
real book to the top of the pile when the one named exactly is only a label. Not when an
everyday-words row chose the exact match, and not when a hand-list short form found it.

Proteins: with PROTEIN_PAGES_ENABLED on, every protein page (proteins.sqlite) is an entry named by its
symbol, so HP-7's protein rows (HER2 -> /protein/erbb2) have a page to open. With it off no protein
entry is read, and no protein row is used.

Ticket SEARCHP1 (MAIN 14, 14 Dec 2026): a protein is also found by its full name (proteins.sqlite's name)
and by its Open Targets synonyms (moonlight/protein_synonyms.json, made by
scripts/build_proteins.py synonyms; a missing file adds none). These names are found by, never shown:
the row shows the symbol, as before. British and American spellings are one key for these names
(haem/hem and ae/e, oe/e, -our/-or), so "haemoglobin" and "tumour protein p53" are found. They are used
only when nothing else matched whole, so a disease or medicine search answers exactly as before.
A family name, the first words of two or more proteins' names ("haemoglobin": hemoglobin subunit beta,
alpha 1, ...), offers its members as exact matches, the list a visitor picks from (rule 5). A family of
more than FAMILY_MOST members, a family met with a whole name, or one member alone, goes in the
Proteins group instead.

"Did you mean" keeps its side lane (api.py): the page never waits for it. On
the nothing-found page only (rule 7), a small script asks
/search/did-you-mean after the page is drawn. Gemini gives
names only; each is looked up here, in the same files, and only a page whose
whole name it is gets offered. Gemini is called through translate's one
function, with translate's time limit.

The words H14 to H19 were cleared by MAIN 8 on 5 Dec. They are UNSIGNED:
Kashish signs them before the switch goes on.
"""

import bisect
import dataclasses
import json
import pathlib
import re
import sqlite3
import threading
import time
import urllib.parse
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import requests

from moonlight import (
    abbreviations, brand_names, disease_index, disease_page, everyday_words, list_spellings, medicine_page,
    medicine_words, not_diseases, translate,
)
from moonlight.disease_index import fold, natural_key
from moonlight.disease_page import BRAND, esc, num

# ---------------------------------------------------------------- the words
H14 = "Pages matching “{q}”."
H15 = "Exact match"
H17 = "All {n} {kinds}."
H18 = "No page has the name “{q}”."
H19 = "Moonlight looks up names. It does not answer questions."
# Kept words, already on the site.
SEARCH = disease_index.S_BUTTON  # "Search": the heading, the box's label and the button
ALSO = disease_index.S_ALSO  # "also called {name}"
DID_YOU_MEAN = disease_page.DID_YOU_MEAN  # "Did you mean:"
GUIDE_LINE = 'New here? <a href="/?guide=1">How to use Moonlight.</a>'


@dataclasses.dataclass(frozen=True)
class Kind:
    key: str  # "disease"
    tag: str  # H16, on each row: "Disease"
    heading: str  # H16, over the group: "Diseases"
    plural: str  # H17: "diseases"
    item: str  # "/disease/"
    a_to_z: str  # the A to Z page
    a_to_z_words: str  # that page's own heading


DISEASE = Kind("disease", "Disease", "Diseases", "diseases", "/disease/", "/diseases", disease_index.X1)
MEDICINE = Kind("medicine", "Medicine", "Medicines", "medicines", "/medicine/", "/medicines", medicine_page.M14)
PROTEIN = Kind("protein", "Protein", "Proteins", "proteins", "/protein/", "/proteins", "")
KINDS = (DISEASE, MEDICINE, PROTEIN)  # rule 2: always this order
KIND = {kind.key: kind for kind in KINDS}

ROWS_SHOWN = 3  # rule 3
WHOLE_ONLY_UNDER = 4  # rule 6: fewer letters than this never match inside a name
SHORT_WORD = 6  # MEDS1: a word this short must start a word; under four letters it must be the whole word
_WORD = re.compile(r"[a-z0-9]+")
QUERY_LONGEST = disease_index.QUERY_LONGEST
MEASUREMENT_AREA = "EFO_0001444"  # Open Targets' "measurement" group (as api.py)
DID_YOU_MEAN_PATH = "/search/did-you-mean"
PROTEIN_SYNONYMS = pathlib.Path(__file__).resolve().parent / "protein_synonyms.json"  # SEARCHP1
FAMILY_MOST = 25  # SEARCHP1: a family name with more members than this lists them in the Proteins group
_BRITISH = ((re.compile(r"ae"), "e"), (re.compile(r"oe"), "e"), (re.compile(r"our(s?)\b"), r"or\1"))

# "acid reflux (GERD)": a name with a second name in brackets after it.
_TWO_NAMES = re.compile(r"\s*([^()]*?)\s*\(\s*([^()]*?)\s*\)\s*")
_ID = re.compile(r"[A-Za-z]+[_:]?[0-9]+")
_QUESTION_WORDS = frozenset(("what", "what's", "whats", "which", "why", "how", "who", "when", "where", "can",
                             "could", "does", "do", "is", "are", "should", "will", "would"))


@dataclasses.dataclass(frozen=True)
class Entry:
    """One page the search can find."""
    kind: str
    id: str
    slug: str
    name: str
    listed: bool = True
    parents: Tuple[str, ...] = ()
    measurement: bool = False
    tag: str = ""  # LIST1: "Process", "Trait" or "Label" for an unlisted entry of not_diseases.json

    @property
    def not_disease(self) -> bool:
        """A measurement, or (LIST1) an unlisted process, trait or broad label: one rule for both."""
        return self.measurement or bool(self.tag)

    @property
    def shown_tag(self) -> str:
        return self.tag or KIND[self.kind].tag

    @property
    def href(self) -> str:
        return KIND[self.kind].item + urllib.parse.quote(self.slug, safe="-")


@dataclasses.dataclass(frozen=True)
class Hit:
    entry: Entry
    also: Optional[str] = None  # the page's own other name it was found by
    everyday: bool = False  # found by an everyday-words row (HP-7): a person chose this page for these words


@dataclasses.dataclass(frozen=True)
class Found:
    exact: Tuple[Hit, ...] = ()
    groups: Tuple[Tuple[Kind, Tuple[Hit, ...]], ...] = ()  # only groups with a row, in KINDS order

    @property
    def rows(self) -> List[Hit]:
        return [hit for _heading, hits in self.sections() for hit in hits]

    def sections(self) -> List[Tuple[Optional[Kind], Tuple[Hit, ...]]]:
        """The sections in the order they are drawn: (None, exact) for "Exact match", then (kind, hits)
        for each group. LIST1b: with diseases_first, the Diseases group comes before "Exact match"."""
        exact = [(None, self.exact)] if self.exact else []
        groups = list(self.groups)
        if self.diseases_first and groups and groups[0][0].key == DISEASE.key:
            return groups[:1] + exact + groups[1:]
        return exact + groups

    @property
    def first(self) -> Optional[Hit]:
        rows = self.rows
        return rows[0] if rows else None

    by_part: bool = False  # found by one of two names typed together, "acid reflux (GERD)"
    diseases_first: bool = False  # LIST1b: the Diseases group is drawn above the exact-match section
    class_word: bool = False  # MEDS1: the query is an everyday class word. Never open one medicine.

    @property
    def only(self) -> Optional[Entry]:
        """Rule 4: the one page, when one page matches and all that was typed is its whole name."""
        if len(self.exact) != 1 or self.groups or self.by_part:
            return None
        if self.exact[0].entry.not_disease and not self.exact[0].everyday:
            return None  # a measurement (LIST1: or a process, trait or label) is never where a search lands by itself (SR1: never first),
            # unless a person put it in the everyday-words list for these words (HP-7)
        return self.exact[0].entry

    @property
    def straight_to(self) -> Optional[Entry]:
        """The one page a search opens by itself.

        Rule 4 still opens the single whole match when nothing else matched.
        MEDS1: when the only exact match is a medicine (its name or another
        name), open that medicine even if other pages merely contain the
        words. Two or more exact matches stay on the list. A class word
        stays on the list too: it shows the medicines, it does not pick one.
        """
        if self.class_word:
            return None
        if len(self.exact) == 1 and not self.by_part and self.exact[0].entry.kind == "medicine":
            return self.exact[0].entry
        return self.only


def _short_word_bounds(name: str, query: str) -> bool:
    """True when some copy of query in name keeps every short word on a whole word.

    A word of SHORT_WORD letters or fewer must start at the start of a word
    (MEDS1b). A word of four letters or more may run on to the end of that
    word ("ulcer" finds "ulcerative"); a shorter word must end there too
    ("d" never finds "deficiency"). Longer words may sit inside a word.
    """
    start = 0
    while True:
        at = name.find(query, start)
        if at < 0:
            return False
        if _bounds_at(name, query, at):
            return True
        start = at + 1


def _bounds_at(name: str, query: str, at: int) -> bool:
    for word in _WORD.finditer(query):
        if letters(word.group()) > SHORT_WORD:
            continue
        begin, end = at + word.start(), at + word.end()
        if begin > 0 and name[begin - 1].isalnum():
            return False
        if letters(word.group()) < WHOLE_ONLY_UNDER and end < len(name) and name[end].isalnum():
            return False
    return True


def us_spelling(folded: str) -> str:
    """SEARCHP1. One key for British and American spellings of a folded protein name: haem/hem (ae/e),
    oe/e and -our/-or. "haemoglobin" -> "hemoglobin", "tumour protein p53" -> "tumor protein p53".
    Both the names and what was typed go through it, so a word it changes on both sides still matches."""
    for pattern, american in _BRITISH:
        folded = pattern.sub(american, folded)
    return folded


def protein_synonyms(path: pathlib.Path = PROTEIN_SYNONYMS) -> Dict[str, List[str]]:
    """SEARCHP1. Open Targets id -> the protein's synonyms (found by, never shown). {} with no file."""
    try:
        data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    found = data.get("synonyms") if isinstance(data, dict) else None
    if not isinstance(found, dict):
        raise ValueError(f"{path}: no synonyms object")
    return {protein_id: [n for n in names if isinstance(n, str) and n.strip()]
            for protein_id, names in found.items() if isinstance(names, list)}


def id_key(text: str) -> str:
    """An id as it is looked up: "mondo:0005148" and "MONDO_0005148" are one id."""
    return text.strip().upper().replace(":", "_")


def letters(text: str) -> int:
    return sum(1 for char in text if char.isalnum())


def is_question(text: str) -> bool:
    """A question mark, or a question word followed by at least two more words."""
    words = fold(text).split()
    return "?" in text or (len(words) >= 3 and words[0] in _QUESTION_WORDS)


class Names:
    """Every name the one search reads, held in memory."""

    def __init__(self, entries: Iterable[Entry], other_names: Optional[Dict[Tuple[str, str], Sequence[str]]] = None,
                 hidden_names: Optional[Dict[Tuple[str, str], Sequence[str]]] = None,
                 ids: Optional[Dict[str, Tuple[str, str]]] = None,
                 short_forms: Optional[Dict[str, Tuple[str, str]]] = None,
                 everyday: Iterable["everyday_words.Row"] = (),
                 classes: Optional[Dict[str, Sequence[str]]] = None,
                 protein_names: Optional[Dict[str, Sequence[str]]] = None):
        """other_names: (kind, id) -> names the page itself shows ("Also called", a medicine's forms).
        hidden_names: (kind, id) -> the copy's other exact synonyms: found by, never shown.
        ids: an extra id (a form's ChEMBL id) -> (kind, id). short_forms: SHORT -> (kind, id).
        everyday: HP-7's rows. A row whose page is not here is ignored.
        protein_names: protein id -> its full name and synonyms (SEARCHP1): found by, never shown."""
        self.entries: List[Entry] = sorted(entries, key=lambda e: (natural_key(e.name), e.kind, e.slug))
        self._at: Dict[Tuple[str, str], int] = {(e.kind, e.id): at for at, e in enumerate(self.entries)}
        self._folded: List[str] = [fold(e.name) for e in self.entries]
        # folded name -> (place, the shown other name or None, step: 0 its name, 1 a shown other name, 2 a hidden one)
        self._whole: Dict[str, List[Tuple[int, Optional[str], int]]] = {}
        self._ids: Dict[str, int] = {}
        self._short: Dict[str, int] = {}
        self._everyday: Dict[str, List[int]] = {}  # folded typed words -> places, in the list's order
        self._everyday_rows: List["everyday_words.Row"] = []
        for at, entry in enumerate(self.entries):
            self._whole.setdefault(self._folded[at], []).append((at, None, 0))
            self._ids[id_key(entry.id)] = at
        for names, shown in ((other_names or {}, True), (hidden_names or {}, False)):
            for key, others in names.items():
                at = self._at.get(key)
                if at is None:
                    continue
                for other in others:
                    folded = fold(other)
                    found = self._whole.setdefault(folded, []) if folded else None
                    if found is not None and all(seen[0] != at for seen in found):
                        found.append((at, other if shown else None, 1 if shown else 2))
        for extra, key in (ids or {}).items():
            if key in self._at:
                self._ids.setdefault(id_key(extra), self._at[key])
        for short, key in (short_forms or {}).items():
            if key in self._at:
                self._short[short.strip().upper()] = self._at[key]

        for row in everyday:
            self._everyday_rows.append(row)
            at = self._at.get((row.kind, row.page_id))
            if at is not None and fold(row.typed):
                self._everyday.setdefault(fold(row.typed), []).append(at)
        # SEARCHP1: a protein's full name and synonyms, by their American-spelling key.
        self._alias: Dict[str, List[int]] = {}
        self._own: Dict[str, List[int]] = {}  # SEARCHP2: full names only, the names a family list may use
        for protein_id, aliases in (protein_names or {}).items():
            at = self._at.get(("protein", protein_id))
            if at is None:
                continue
            for alias in aliases:
                key = us_spelling(fold(alias))
                if key and at not in self._alias.setdefault(key, []):
                    self._alias[key].append(at)
            own = us_spelling(fold(aliases[0])) if aliases else ""  # SEARCHP2: the first is the full name
            if own and at not in self._own.setdefault(own, []):
                self._own[own].append(at)
        self._alias_keys: List[str] = sorted(self._alias)
        self._classes: Dict[str, List[str]] = {}
        for words, medicine_ids in (classes or {}).items():
            key = fold(words)
            if not key:
                continue
            bucket = self._classes.setdefault(key, [])
            for medicine_id in medicine_ids:
                if medicine_id not in bucket:
                    bucket.append(medicine_id)

    def missing_everyday(self) -> List["everyday_words.Row"]:
        """HP-7's rows whose page is not in these files (protein rows are left out when no protein
        entries were read: protein pages off). The search ignores such a row; a release change must not leave one."""
        return [row for row in self._everyday_rows
                if (row.kind, row.page_id) not in self._at
                and (row.kind != "protein" or any(e.kind == "protein" for e in self.entries))]

    def __len__(self) -> int:
        return len(self.entries)

    def count(self, kind: str) -> int:
        return sum(1 for entry in self.entries if entry.kind == kind)

    # ------------------------------------------------------------ the search
    def _order(self, hits: List[Tuple[int, int, Optional[str]]]) -> List[Hit]:
        """SR1's order for (step, place, also) rows: the step first (its own name before another
        name; starts with before holds), listed before unlisted, natural order; then a parent
        before its subtype; then a measurement is never first."""
        hits = sorted(hits, key=lambda hit: (hit[0], not self.entries[hit[1]].listed, hit[1]))
        here = {(self.entries[at].kind, self.entries[at].id): (step, at, also) for step, at, also in hits}
        ordered: List[Hit] = []
        placed = set()

        def place(step: int, at: int, also: Optional[str], above: frozenset) -> None:
            if at in placed:
                return
            entry = self.entries[at]
            for parent in entry.parents:  # a parent that also matched goes just above
                found = here.get((entry.kind, parent))
                if found is not None and found[1] not in above:  # a loop in the data cannot hang
                    place(*found, above | {at})
            if at not in placed:
                placed.add(at)
                ordered.append(Hit(entry, also))

        for step, at, also in hits:
            place(step, at, also, frozenset())
        if ordered and ordered[0].entry.not_disease:
            other = next((i for i, hit in enumerate(ordered) if not hit.entry.not_disease), None)
            if other is not None:
                ordered.insert(0, ordered.pop(other))
        return ordered

    def _family(self, key: str) -> Tuple[List[int], List[int]]:
        """SEARCHP1. Every protein with a name that starts with these whole words ("hemoglobin" ->
        "hemoglobin subunit beta"), in A to Z order of the names. SEARCHP2: the first list holds the
        proteins whose own full name starts so (a family list takes only these); the second, those
        found only by a synonym ("haemoglobin scavenger receptor" -> CD163), for the Proteins group."""
        own: List[int] = []
        other: List[int] = []
        start = key + " "
        for name in self._alias_keys[bisect.bisect_left(self._alias_keys, start):]:
            if not name.startswith(start):
                break
            for at in self._alias[name]:
                if at in self._own.get(name, ()):
                    if at not in own:
                        own.append(at)
                elif at not in other:
                    other.append(at)
        return own, [at for at in other if at not in own]

    def search(self, text: str, families: bool = True) -> Found:
        text = (text or "").strip()[:QUERY_LONGEST]
        q = fold(text)
        if not q:
            return Found()
        whole: Dict[int, Tuple[int, Optional[str]]] = {}  # place -> (step, shown other name)
        for at, also, step in self._whole.get(q, []):
            whole.setdefault(at, (step, also))
        if text.upper() in self._short:  # the short-form hand list
            whole.setdefault(self._short[text.upper()], (0, None))
        if _ID.fullmatch(text) and id_key(text) in self._ids:
            whole.setdefault(self._ids[id_key(text)], (0, None))
        # Two names typed together, "acid reflux (GERD)": a page whose whole name, other name or
        # short form is either one is a whole match too, after any match of all that was typed.
        by_part = False
        # HP-7: a person's own row for exactly these words. A page whose own name is exactly what was
        # typed is never outranked by a row (MAIN 8, 5 Dec), so such a page keeps its own place.
        chosen = [at for at in self._everyday.get(q, []) if self._folded[at] != q]
        for at in chosen:
            whole[at] = (-1, None)
        for at in self._everyday.get(q, []):
            whole.setdefault(at, (0, None))
        two = _TWO_NAMES.fullmatch(text)
        if two and all(two.groups()):
            for step, part in enumerate(two.groups(), start=3):
                found = [(at, also) for at, also, _step in self._whole.get(fold(part), [])]
                if part.upper() in self._short:
                    found.append((self._short[part.upper()], None))
                for at, also in found:
                    if at not in whole:
                        whole[at] = (step, also)
                        by_part = True
        # SEARCHP1: a protein's full name or synonym, and a family name, only when nothing matched whole.
        family_rows: List[Tuple[int, int, Optional[str]]] = []
        if not whole and self._alias:
            key = us_spelling(q)
            named = self._alias.get(key, [])
            for at in named:
                whole[at] = (2, None)  # found by, never shown
            family, by_synonym = self._family(key) \
                if families and letters(q) >= WHOLE_ONLY_UNDER else ([], [])
            family = [at for at in family if at not in whole]
            by_synonym = [at for at in by_synonym if at not in whole]
            if not named and 2 <= len(family) <= FAMILY_MOST:
                for at in family:
                    whole[at] = (3, None)  # the members to pick from
                family = []
            family_rows = [(0, at, None) for at in family + by_synonym]  # SEARCHP2: synonym-only go here
        exact: List[Hit] = []
        for kind in KINDS:  # rule 1: whatever its kind; SR1's order inside the diseases
            exact += self._order([(step, at, also) for at, (step, also) in whole.items()
                                  if self.entries[at].kind == kind.key])
        if chosen:  # own-name pages, then the everyday-words rows (whatever their kind), then the rest
            first = [dataclasses.replace(hit, everyday=True) for at in chosen for hit in exact
                     if hit.entry is self.entries[at]]
            taken = {h.entry for h in first}
            own = [hit for hit in exact if hit.entry not in taken and self._folded[self._at[(hit.entry.kind, hit.entry.id)]] == q]
            exact = own + first + [hit for hit in exact if hit.entry not in taken and hit not in own]
        if exact and not exact[0].everyday and exact[0].entry.not_disease:
            other = next((i for i, hit in enumerate(exact) if not hit.entry.not_disease), None)
            if other is not None:
                exact.insert(0, exact.pop(other))
        inside: Dict[str, List[Tuple[int, int, Optional[str]]]] = {}
        if letters(q) >= WHOLE_ONLY_UNDER:  # rule 6. Short words must sit on a whole word (MEDS1).
            for at, name in enumerate(self._folded):
                if q in name and at not in whole and _short_word_bounds(name, q):
                    if disease_index._starts(name, q):
                        inside.setdefault(self.entries[at].kind, []).append((0, at, None))
                    elif disease_index._holds(name, q):
                        inside.setdefault(self.entries[at].kind, []).append((1, at, None))
        if family_rows:  # SEARCHP1: the rest of a family goes in the Proteins group
            bucket = inside.setdefault("protein", [])
            seen = {row[1] for row in bucket}
            bucket += [row for row in family_rows if row[1] not in seen]
        # A class word lists its medicines. They are not exact matches, so the
        # search cannot walk to just one of them.
        for medicine_id in self._classes.get(q, ()):
            at = self._at.get(("medicine", medicine_id))
            if at is None or at in whole:
                continue
            bucket = inside.setdefault("medicine", [])
            if all(seen[1] != at for seen in bucket):
                bucket.append((2, at, None))
        groups = [(kind, tuple(self._order(inside[kind.key]))) for kind in KINDS if inside.get(kind.key)]
        short = self._short.get(text.upper())
        diseases_first = (bool(exact) and all(hit.entry.not_disease and not hit.everyday for hit in exact)
                          and not (short is not None and any(hit.entry is self.entries[short] for hit in exact))
                          and any(hit.entry.listed and not hit.entry.not_disease
                                  for kind, hits in groups if kind.key == DISEASE.key for hit in hits))
        return Found(tuple(exact), tuple(groups), by_part, diseases_first, class_word=q in self._classes)

    def shown_other_name(self, text: str, entry: Entry) -> Optional[str]:
        """Ticket OLD1. The page's own shown other name ("Also called", a form's name) that is exactly
        what was typed, or None. Only reads: /search's answer is not changed by it."""
        for at, also, _step in self._whole.get(fold(text), []):
            if also and self.entries[at] is entry:
                return also
        return None

    def whole_matches(self, name: str) -> List[Entry]:
        """Every page whose whole name, other name or short form is this. For "Did you mean"."""
        return [hit.entry for hit in self.search(name, families=False).exact]

    # ------------------------------------------------------------- the files
    @classmethod
    def build(cls, pages: Optional[disease_page.Pages], copy=None,
              medicines: Optional[medicine_page.Medicines] = None,
              measurements: Iterable[str] = (), proteins=None) -> Optional["Names"]:
        """Read every name once, when the app starts. None with no pages file."""
        if pages is None:
            return None
        measurements = set(measurements)
        entries: List[Entry] = []
        other: Dict[Tuple[str, str], Sequence[str]] = {}
        hidden: Dict[Tuple[str, str], Sequence[str]] = {}
        ids: Dict[str, Tuple[str, str]] = {}
        protein_names: Dict[str, List[str]] = {}
        try:
            rows = pages._all("select id, slug, name, level, json_extract(facts, '$.about_disease.also_called') "
                              "from page where slug is not null")
            links = {}
            if copy is not None:
                links = {row[0]: row[1:] for row in copy.rows(
                    "select id, exact, parents, therapeutic_areas from disease")}
            for disease_id, slug, name, level, also in rows:
                exact, parents, areas = links.get(disease_id) or (None, None, None)
                measurement = disease_id in measurements or MEASUREMENT_AREA in json.loads(areas or "[]")
                shown_name = disease_page.display_name(disease_id, name)
                listed = level == "listed" and not measurement
                entries.append(Entry("disease", disease_id, slug, shown_name, listed=listed,
                                     parents=tuple(json.loads(parents or "[]")), measurement=measurement,
                                     tag=not_diseases.tag(disease_id, listed)))
                shown = [n for n in json.loads(also or "[]") if isinstance(n, str) and n.strip()]
                if shown:
                    other[("disease", disease_id)] = shown
                kept = list(json.loads(exact)) if exact else []
                # The database name stays findable when the page shows a different one.
                if fold(shown_name) != fold(name) and all(fold(other_name) != fold(name) for other_name in kept):
                    kept.append(name)
                if kept:
                    hidden[("disease", disease_id)] = kept
            if medicines is not None:
                for row in medicines._all("select id, slug, name, page, page_listed, forms from medicine "
                                          "where page != ''"):
                    key = ("medicine", row["id"])
                    entries.append(Entry("medicine", row["id"], row["slug"], row["name"],
                                         listed=row["page"] == medicine_page.FULL and bool(row["page_listed"])))
                    other[key] = [f for f in json.loads(row["forms"] or "[]") if isinstance(f, str)]
                for row in medicines._all("select f.id, f.medicine_id from form f join medicine m "
                                          "on m.id = f.medicine_id where m.page != ''"):
                    ids[row["id"]] = ("medicine", row["medicine_id"])
            if proteins is not None:
                for row in proteins._all("select id, slug, symbol, level from protein"):
                    entries.append(Entry("protein", row["id"], row["slug"], row["symbol"],
                                         listed=row["level"] == "listed"))
                try:  # SEARCHP1: the full name, found by and never shown
                    for row in proteins._all("select id, name from protein"):
                        if isinstance(row["name"], str) and row["name"].strip():
                            protein_names.setdefault(row["id"], []).append(row["name"])
                except sqlite3.Error:
                    pass
                for protein_id, synonyms in protein_synonyms().items():
                    protein_names.setdefault(protein_id, [""]).extend(synonyms)  # the first is the full name
        except (sqlite3.Error, ValueError, TypeError):
            return None
        short = {a.abbreviation: ("disease", a.disease_id) for a in abbreviations.by_hand().values()}
        for other_name, medicine_id in _other_names_on():
            bucket = hidden.setdefault(("medicine", medicine_id), [])
            if not isinstance(bucket, list):
                bucket = hidden[("medicine", medicine_id)] = list(bucket)
            if other_name not in bucket:
                bucket.append(other_name)
        return cls(entries, other, hidden, ids, short, everyday_words.rows(proteins_on=proteins is not None),
                   medicine_words.classes_for_search(), protein_names)


def _other_names_on() -> List[Tuple[str, str]]:
    """Spellings and brand names search should find. A missing brand file adds none."""
    found = [(other_name, medicine_id) for other_name, medicine_id, _slug in list_spellings.pairs()]
    try:
        found.extend(brand_names.pairs())
    except FileNotFoundError:
        pass
    return found


# ---------------------------------------------------------------- "Did you mean"

PROMPT = """A person typed these words into a search box for diseases and medicines:
{words}

Which disease names or medicine names might they mean? Give at most 3, most likely first.
Use the plain medical name of each disease, or the generic name of each medicine, with the spelling corrected.
Only correct spelling or wording. Never turn a brand name into a generic name.
If the words are a question, a brand name, or not about a disease or a medicine, give an empty list.
Answer with a JSON list of strings and nothing else.
"""

REMEMBERED = translate.REMEMBERED
_lock = threading.Lock()
_guesses: Dict[str, List[str]] = {}


def forget_everything() -> None:
    with _lock:
        _guesses.clear()


def suggest_names(text: str) -> List[str]:
    """Up to three names the words might mean, from Gemini. Only ever used as
    search words for Moonlight's own files; never shown. [] if Gemini cannot
    be asked or gives no list."""
    key = fold(text)
    if not key:
        return []
    with _lock:
        if key in _guesses:
            return list(_guesses[key])
    deadline = time.monotonic() + translate.GEMINI_SECONDS
    try:
        # The words go in as quoted data, so they cannot pose as instructions.
        answer = translate._ask_gemini(PROMPT.format(words=json.dumps(text)), deadline)
    except (translate._NoAnswer, requests.RequestException):
        return []
    names = translate._names_in(answer)
    if names is None:
        return []
    with _lock:
        if len(_guesses) >= REMEMBERED:
            _guesses.clear()
        _guesses[key] = names
    return list(names)


def did_you_mean(names: Names, text: str) -> List[dict]:
    """Pages the words might mean, of any kind. Each is a page in Moonlight's
    own files whose whole name is one of Gemini's names; a name with two
    meanings offers both. Nothing for a question."""
    text = (text or "").strip()[:QUERY_LONGEST]
    if not text or is_question(text):
        return []
    found: List[Entry] = []
    for name in suggest_names(text):
        for entry in names.whole_matches(name):
            if entry not in found:
                found.append(entry)
    return [{"kind": e.shown_tag, "name": e.name, "href": e.href} for e in found if (e.name or "").strip()]


# ------------------------------------------------------------------ the page

OS_CSS = """
/* ---- Ticket HP-3: the one search's answer page. Only the new parts. ---- */
.os-said{font-size:14px;line-height:1.5;color:var(--muted);margin:14px 0 0}
.os-group{margin:26px 0 0;font-size:20px}
.os-group+.ix-list.plain{margin-top:8px}
.ix-list a.os-row{flex-direction:row;align-items:center;justify-content:space-between;gap:12px}
.os-row .os-name{min-width:0}
.os-tag{flex:none;font-size:12px;font-weight:650;color:var(--muted);border:1px solid var(--line);border-radius:999px;padding:3px 10px;white-space:nowrap}
.os-all{margin:0}.os-all a{display:inline-flex;align-items:center;min-height:44px;font-size:14px;font-weight:650}
.os-ways{list-style:none;margin:14px 0 0;padding:0}
.os-ways a{display:inline-flex;align-items:center;min-height:44px;font-size:15px;font-weight:650}
.os-dym{margin:18px 0 0}.os-dym .chip-label{margin:0 0 2px;font-size:13px;font-weight:700;color:var(--navy)}
.os-dym .ix-list.plain{margin-top:6px}
.os-page .guide-line{font-size:14px;margin:18px 0 0}.os-page .guide-line a{display:inline-flex;align-items:center;min-height:44px}
"""

# Asks the side lane once the page is drawn, and lists what comes back. Names
# are written as text, never as HTML. With scripts off the page is complete without it.
_SCRIPT = """<script>
(function () {
  var box = document.getElementById('os-dym');
  if (!box || !window.fetch) { return; }
  fetch(box.getAttribute('data-ask'), {headers: {'Accept': 'application/json'}})
    .then(function (answer) { return answer.ok ? answer.json() : {did_you_mean: []}; })
    .then(function (data) {
      var found = (data && data.did_you_mean) || [];
      if (!found.length) { return; }
      var list = box.querySelector('ul');
      found.forEach(function (one) {
        if (typeof one.href !== 'string' || one.href.charAt(0) !== '/' || one.href.charAt(1) === '/') { return; }
        if (typeof one.name !== 'string' || !one.name.trim()) { return; }  // a link is only ever drawn with its text
        var li = document.createElement('li'), a = document.createElement('a');
        var name = document.createElement('span'), tag = document.createElement('span');
        a.className = 'os-row'; a.setAttribute('href', one.href);
        name.className = 'os-name'; name.textContent = one.name;
        tag.className = 'os-tag'; tag.textContent = one.kind;
        a.appendChild(name); a.appendChild(tag); li.appendChild(a); list.appendChild(li);
      });
      if (list.children.length) { box.hidden = false; }
    })
    .catch(function () {});
})();
</script>"""


def path(query: str, all_of: str = "") -> str:
    kept = [("q", query)] + ([("all", all_of)] if all_of else [])
    return "/search?" + urllib.parse.urlencode(kept, quote_via=urllib.parse.quote)


def search_form(value: str = "") -> str:
    """A plain form: it works with scripts off."""
    filled = f' value="{esc(value)}"' if value else ""
    return (f'<form class="ix-form" method="get" action="/search" role="search">'
            f'<label for="ix-q" class="fine muted">{SEARCH}</label>'
            f'<div class="search-box">{disease_index.SEARCH_GLYPH}'
            f'<input id="ix-q" name="q" type="search" maxlength="{QUERY_LONGEST}"{filled}>'
            f'<button class="btn" type="submit">{SEARCH}</button></div></form>')


def _row(hit: Hit) -> str:
    also = f'<span class="ix-also">{esc(ALSO.format(name=hit.also))}</span>' if hit.also else ""
    return (f'<li><a class="os-row" href="{esc(hit.entry.href)}"><span class="os-name">{esc(hit.entry.name)}{also}'
            f'</span><span class="os-tag">{hit.entry.shown_tag}</span></a></li>')


def _list(hits: Sequence[Hit]) -> str:
    return f'<ul class="ix-list plain">{"".join(_row(hit) for hit in hits)}</ul>'


def _result(hit: Hit) -> dict:
    row = {"type": hit.entry.kind, "id": hit.entry.id, "name": hit.entry.name, "address": hit.entry.href}
    if hit.also:
        row["also"] = hit.also  # the page's own other name it was found by, as /search shows it
    return row


def json_answer(names: Names, query: str, all_of: str = "", found: Optional[Found] = None) -> dict:
    """Ticket AG2. /search.json?q=...: what answer_page draws, as data. The same Found, the same order, the
    same three rows to a group unless all_of names the group. When /search would send the visitor straight
    to one page (rule 4, and MEDS1's single exact medicine), "goes_to" is that page's address. The safety line is added by the caller."""
    query = (query or "").strip()[:QUERY_LONGEST]
    found = names.search(query) if found is None else found
    only = found.straight_to
    return {
        "query": query,
        "goes_to": only.href if only is not None else None,
        "exact": [_result(hit) for hit in found.exact],
        "groups": [{"type": kind.key, "heading": kind.heading, "total": len(hits),
                    "results": [_result(hit) for hit in (hits if all_of == kind.plural else hits[:ROWS_SHOWN])]}
                   for kind, hits in found.groups],
    }


def _did_you_mean_spot(query: str) -> str:
    ask = DID_YOU_MEAN_PATH + "?" + urllib.parse.urlencode([("q", query)], quote_via=urllib.parse.quote)
    return (f'<div class="os-dym" id="os-dym" data-ask="{esc(ask)}" hidden><p class="chip-label">{DID_YOU_MEAN}</p>'
            f'<ul class="ix-list plain"></ul></div>')


def page_title(stem: str, query: str) -> str:
    """The document title for /search.

    TITLE1: over 60 characters, drop boilerplate the title already has (the
    site suffix counts) and keep the query. If the quoted query itself will
    not fit in 60, the title stays as it was."""
    full = f"{stem} | {BRAND}"
    if len(full) <= disease_page.TITLE_LIMIT or not query:
        return full
    quoted = f"“{query}”"
    if stem not in {lead + quoted for lead in ("Pages matching ", "No page has the name ")}:
        return full
    candidates = (full, stem, quoted + f" | {BRAND}", quoted)
    fitting = [one for one in candidates if query in one and len(one) <= disease_page.TITLE_LIMIT]
    return max(fitting, key=len) if fitting else full


def _a_to_z_words(kind: Kind) -> str:
    """The A to Z link's words for a kind. Proteins (ticket FIXR, V23): protein_page.PX1 while protein pages are on,
    otherwise none, so no empty link is drawn."""
    if kind is not PROTEIN:
        return kind.a_to_z_words
    from moonlight import protein_page, protein_shape  # late, as only a no-result page needs them
    return protein_page.PX1 if protein_shape.enabled() else ""


def answer_page(names: Names, query: str, all_of: str = "", found: Optional[Found] = None,
                fingerprint: str = "", paper_url: str = "", release: str = "") -> str:
    """/search?q=...: noindex, never in a sitemap. all_of names the one group shown whole."""
    query = (query or "").strip()[:QUERY_LONGEST]
    found = names.search(query) if found is None else found
    kinds_here = [kind for kind in KINDS if names.count(kind.key)]
    body = (f'{disease_index._crumbs((SEARCH, None))}<h1>{SEARCH}</h1>{search_form(query)}')
    tail = ""
    title = SEARCH
    if query and found.rows:
        title = H14.format(q=query).rstrip(".")
        body += f'<p class="os-said" role="status">{esc(H14.format(q=query))}</p>'
        body += '<div id="list" tabindex="-1">'
        for kind, hits in found.sections():  # LIST1b: the Diseases group may come before "Exact match"
            if kind is None:
                body += f'<h2 class="os-group">{H15}</h2>{_list(hits)}'
                continue
            whole = all_of == kind.plural
            body += f'<h2 class="os-group" id="{kind.plural}">{kind.heading}</h2>'
            body += _list(hits if whole else hits[:ROWS_SHOWN])
            if len(hits) > ROWS_SHOWN and not whole:
                body += (f'<p class="os-all"><a href="{esc(path(query, kind.plural))}#{kind.plural}">'
                         f'{H17.format(n=num(len(hits)), kinds=kind.plural)}</a></p>')
        body += '</div>'
    elif query:
        title = H18.format(q=query).rstrip(".")
        body += f'<p class="ix-none" role="status">{esc(H18.format(q=query))}</p>'
        if is_question(query):
            body += f'<p class="os-said">{H19}</p>'
        else:
            body += _did_you_mean_spot(query)
            tail = _SCRIPT
        ways = "".join(f'<li><a href="{kind.a_to_z}">{_a_to_z_words(kind)}</a></li>' for kind in kinds_here
                       if _a_to_z_words(kind))
        body += f'<div id="list" tabindex="-1"><ul class="os-ways">{ways}</ul></div>'
        body += f'<p class="guide-line">{GUIDE_LINE}</p>'
    else:
        body += '<div id="list" tabindex="-1"></div>'
    main = f'<section class="results os-page"><div id="found">{body}</div></section>'
    head = disease_page._head(page_title(title, query), None, None, "noindex", extra_css=disease_index.IX_CSS + OS_CSS)
    footer = disease_page._footer(fingerprint, paper_url, release)
    page = disease_page._shell(head, main, footer, ' data-page="disease"', disease_page._umami_only() + tail)
    return page.replace('<body data-page="disease">\n',
                        f'<body data-page="disease">\n<a class="ix-skip" href="#list">{disease_index.X14}</a>\n', 1)
