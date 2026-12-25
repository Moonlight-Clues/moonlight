"""Ticket MP2. Build medicines.sqlite: one row per medicine, for the medicine pages.

    python scripts/build_medicines.py build  [--pages moonlight/pages.sqlite]
                                             [--copy moonlight/moonlight_ot.sqlite]
                                             [--out moonlight/medicines.sqlite]
    python scripts/build_medicines.py report [--out moonlight/medicines.sqlite] [--copy FILE]

The hard rule (DW1, the sildenafil / PAH case): a medicine page and a disease
page never disagree. So no medicine rule is written here. A row's diseases
are the built pages.sqlite turned inside out: every card on every disease
page (P4, scripts/build_pages.py) is put on its medicine's row, in the box
the page draws it in, with the card exactly as the page holds it (its source
link, its red words, its grey lines). Every hand list therefore applies
exactly as on the disease pages: it already did when the page was built.

The boxes, as web/index.html draw() sorts a page's cards (the same piles its
Report link names):

    approved        the main Approved list
    supporting      the folded "Not a treatment for this disease." box (ticket SAFE8)
    no_regulator    the folded "no regulator record" box
    narrower        approved for a narrower disease (folded box)
    wider_group     approved for a wider group (folded box)
    red             the red "looks like a mistake" box (corrections.json)
    in_trials       the In trials list ("Already being studied")
    more_in_trials  the first folded box under it
    new_in_trials   the second folded box under it (approved for nothing)

A ClinicalTrials.gov-only card (ticket T8) holds a name and no medicine id, so
it cannot be put on a row. They are counted in the build record, not attached.

New clues are not built. pages.sqlite keeps no clue (only the New clues
count, ticket D2-I), so they cannot be turned inside out from what is stored.

The rest of a row comes from the same Open Targets copy the pages were built
from (the build stops if pages.sqlite names another copy or other hand lists):

    forms       the medicine and its salt forms, folded exactly as the engine
                folds them (fetch._parent_of): Open Targets' parent, else
                salt_parents.json, repeated to the top (FOLD1), as the engine.
                Mirror-image medicines have no parent link, so stay apart.
                A deuterated form on deuterated_forms.json (ticket DEUT1) has
                no parent: it is its own medicine.
    type        None. The 26.09 copy holds no medicine type (its drug table
                is id, name, max_stage, parent_id, children). Not guessed.
    proteins    every form's mechanism rows, in order: each protein once,
                its direction from records.direction_from_action_types over
                every action on it, its machine (one mechanism row is one
                machine). symbol is None when the copy holds no row for it
                (the copy keeps only the proteins of the top 25s).
                A form with no name (Open Targets then sends its own id as its
                name, e.g. CHEMBL3094198) is left off this list (MP2b). It is
                still one of the medicine's forms for warnings and proteins.
    withdrawn   1 when any form has Open Targets' "Withdrawn" warning (as
                fetch._was_withdrawn), or withdrawals.json names a form, or
                discontinued.json does. Marked, never dropped.

Which medicines get a row: every medicine with a card on any disease page,
and every medicine approved for at least one disease in the copy (its best
stage is APPROVAL), so a withdrawn medicine hidden from every page still has
its row. "listed" is 1 when the row has at least one main Approved list or
at least one In trials card (list or box).

Slugs: the disease rule (build_addresses.slugify). When two medicines share
a slug, neither gets the bare slug: each gets the slug plus its id in small
letters ("insulin-chembl1").

Ticket MED3 adds what the medicine pages (moonlight/medicine_page.py) read.
Nothing MP2 wrote changes its meaning; these are new columns and tables:

    page         "full", "short" or "": which page the medicine gets.
                 ""      approved for no disease (no page, MP1 section 5), or
                         it has no pinned address;
                 "short" the database records a withdrawal and no disease page
                         shows the medicine anywhere: name, forms, where and
                         when, sources;
                 "full"  every other medicine approved for at least one disease.
                 Ticket EMP1: a "full" page that would show nothing at all (no
                 disease on its Approved tab or in either folded box under it,
                 none on In trials, no New clue row: medicine_page.shows_something)
                 gets "" instead. So no disease page links to it, its address
                 answers 404, and it is counted in the record (pages_empty).
    page_listed  1 when a full page has at least one card on its main Approved
                 list (K7 A), or (tickets EMP1b, SAFE8) at least one disease in its
                 no-regulator or supporting box that is not a wide group: medicine_page.is_listed.
                 Not MP2's "listed", which is kept as it was.
    extra        the page's other facts: the kind of medicine and whether it has
                 a SMILES, the boxed-warning link (the label checked, only for a "yes" in
                 boxed_warning_checks.json, MP2c), where and when it
                 was withdrawn (all from moonlight/medicine_facts.json, MP2b),
                 the first-approved year (approval_years.json, any form), the
                 proteins' full names, which of its approved and (EMP1b)
                 no-regulator diseases are wide groups (K1 A: an id the database
                 uses as a top group, or one on broad_groups.json), and its count
                 of hand corrections.
    clues        the New clues link rows: each disease page that lists the
                 medicine as a main New clue, with the proteins of that path and
                 their direction. From the clue file scripts/build_pages.py
                 writes beside pages.sqlite (--clue-links); "[]" without it.
    form         table: every form's ChEMBL id -> its medicine (for redirects).
    alias        table: the slug of each named form -> its medicine (a salt's
                 name redirects to the parent). A medicine's own address wins
                 over a form's name; a name two medicines share redirects nowhere.

Addresses (MED3 item 6) are pinned in moonlight/medicine_addresses.json, as
addresses.json pins the diseases': an id keeps its slug for good.

    python scripts/build_medicines.py addresses [--pages F] [--copy F] [--addresses F]

adds a slug for every medicine that gets a page and has none yet. The image's
build only reads the file: a medicine with no pinned address gets no page.
"""

import argparse
import collections
import datetime
import json
import os
import pathlib
import re
import sqlite3
import sys
import time
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

os.environ.setdefault("MOONLIGHT_FIRESTORE_CACHE", "0")

import build_pages as P4  # noqa: E402  (its fingerprints and its copy schema)
from build_addresses import slugify  # noqa: E402  (the disease slug rule)
from moonlight import (approval_years, disease_index, engine, explain, fetch, medicine_names,  # noqa: E402
                       medicine_page, ot_copy)
from moonlight.records import direction_from_action_types, stronger_stage  # noqa: E402

DEFAULT_PAGES = P4.DEFAULT_OUT
DEFAULT_OUT = ROOT / "moonlight" / "medicines.sqlite"
WITHDRAWALS = ROOT / "moonlight" / "withdrawals.json"
DISCONTINUED = ROOT / "moonlight" / "discontinued.json"
CORRECTIONS = ROOT / "moonlight" / "corrections.json"
DEFAULT_FACTS = ROOT / "moonlight" / "medicine_facts.json"  # MP2b
DEFAULT_CHECKS = ROOT / "moonlight" / "boxed_warning_checks.json"  # MP2c (BW1/BW1b)
LABEL_LINK = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="
DEFAULT_ADDRESSES = ROOT / "moonlight" / "medicine_addresses.json"  # MED3: the pinned slugs

BOXES = ("approved", "supporting", "no_regulator", "narrower", "wider_group", "red",
         "in_trials", "more_in_trials", "new_in_trials")
TRIAL_BOXES = ("in_trials", "more_in_trials", "new_in_trials")
WITHDRAWN = "withdrawn"  # fetch.WITHDRAWN: the warning type, in small letters

SCHEMA = """
create table build(key text primary key, value text not null);
create table medicine(
    id                text primary key,
    slug              text unique not null,
    name              text not null,
    listed            integer not null,
    approved_anywhere integer not null,
    withdrawn         integer not null,
    type              text,
    n_diseases        integer not null,
    n_approved        integer not null,
    n_supporting      integer not null,
    n_no_regulator    integer not null,
    n_narrower        integer not null,
    n_wider_group     integer not null,
    n_red             integer not null,
    n_in_trials       integer not null,
    n_more_in_trials  integer not null,
    n_new_in_trials   integer not null,
    forms             text not null,
    proteins          text not null,
    withdrawal        text not null,
    diseases          text not null,
    page              text not null check (page in ('full', 'short', '')),
    page_listed       integer not null,
    extra             text not null,
    clues             text not null
);
create index medicine_by_listed on medicine(listed);
create index medicine_by_page on medicine(page_listed, page);
create table form(id text primary key, medicine_id text not null);
create table alias(slug text primary key, medicine_id text not null);
create table clue(disease_id text not null, medicine_id text not null, primary key (disease_id, medicine_id)) without rowid;
"""
# Ticket OT2 (MAIN 9). A pinned address whose medicine has no page in this release keeps answering:
# to_slug set, a 301 to the page of the medicine its id is now a form of; else a short page (gone_rows).
GONE_SCHEMA = """create table gone(slug text primary key, medicine_id text not null, name text not null, to_slug text);
"""
SCHEMA += GONE_SCHEMA


class BuildError(RuntimeError):
    """Something the build must not guess about. Nothing is written."""


# ------------------------------------------------- the pages, inside out

def piles(facts: dict) -> List[Tuple[str, dict]]:
    """(box, card) for every card a disease page draws, as web/index.html draw() sorts them."""
    wrong = list(facts.get("wrong_approvals_box") or [])
    wrong_ids = set(wrong)
    no_record = set(facts.get("no_regulator_box") or [])
    beside = set(facts.get("supporting_box") or [])  # ticket SAFE8
    approved = facts.get("approved") or []
    narrower = facts.get("narrower") or []
    wider = facts.get("wider_group") or []
    found: List[Tuple[str, dict]] = []
    for card in approved:
        if card["id"] not in wrong_ids:
            found.append(("supporting" if card["id"] in beside else
                          "no_regulator" if card["id"] in no_record else "approved", card))
    found += [("narrower", c) for c in narrower if c["id"] not in wrong_ids]
    found += [("wider_group", c) for c in wider if c["id"] not in wrong_ids]
    card_of: Dict[str, dict] = {}
    for items in (approved, narrower, wider):  # Map.set in draw(): a later list's card wins
        for card in items:
            card_of[card["id"]] = card
    found += [("red", card_of[i]) for i in wrong if i in card_of]
    found += [("in_trials", c) for c in facts.get("being_studied") or []]
    found += [("more_in_trials", c) for c in facts.get("more_in_trials") or []]
    found += [("new_in_trials", c) for c in facts.get("new_in_trials") or []]
    return found


class Inverted:
    """Every disease page's cards, by medicine id and box."""

    def __init__(self):
        self.by_medicine: Dict[str, Dict[str, List[dict]]] = {}
        self.ctgov_only_names = 0
        self.pages = 0
        self.names: Dict[str, Tuple[Optional[str], str]] = {}  # disease id -> (slug, name)
        self.levels: Dict[str, str] = {}  # disease id -> level (listed, or not)


def invert(pages: Iterable[Tuple[str, Optional[str], str, str, dict]]) -> Inverted:
    """pages: (disease id, slug, name, level, facts) from pages.sqlite."""
    found = Inverted()
    for disease_id, slug, name, level, facts in pages:
        found.pages += 1
        found.names[disease_id] = (slug, name)
        found.levels[disease_id] = level
        found.ctgov_only_names += len((facts.get("ctgov_only") or {}).get("cards") or [])
        seen = set()
        for box, card in piles(facts):
            if (box, card["id"]) in seen:
                raise BuildError(f"{disease_id}: {card['id']} is twice in the box {box}")
            seen.add((box, card["id"]))
            found.by_medicine.setdefault(card["id"], {}).setdefault(box, []).append({
                "disease_id": disease_id, "disease_slug": slug, "disease_name": name,
                "disease_level": level, "card": card})
    for boxes in found.by_medicine.values():
        for entries in boxes.values():
            entries.sort(key=lambda e: (e["disease_name"].casefold(), e["disease_name"], e["disease_id"]))
    return found


def read_pages(pages: pathlib.Path) -> Tuple[Dict[str, str], Iterable[tuple]]:
    lite = sqlite3.connect(f"{pathlib.Path(pages).resolve().as_uri()}?mode=ro", uri=True)
    record = dict(lite.execute("select key, value from build").fetchall())

    def rows():
        try:
            for disease_id, slug, name, level, facts in lite.execute(
                    "select id, slug, name, level, facts from page order by id"):
                yield disease_id, slug, name, level, json.loads(facts)
        finally:
            lite.close()
    return record, rows()


# ---------------------------------------------------- medicines from the copy

def has_name(drug_id: str, name: Optional[str]) -> bool:
    """False for a form Open Targets gives no name: nothing, or its own id as the name."""
    return bool(name and name.strip() and name.strip().upper() != drug_id.upper())


def families_from_copy(copy: ot_copy.Copy) -> Dict[str, dict]:
    """Every medicine family in the copy, folded as fetch._parent_of folds a form."""
    drugs = {i: (name, stage, parent) for i, name, stage, parent in copy.rows(
        "select id, name, max_stage, parent_id from drug")}
    salts = fetch._salt_parents()
    withdrawn = {i for (i,) in copy.rows("select distinct drug_id from drug_warning "
                                         "where lower(trim(warning_type)) = ?", (WITHDRAWN,))}
    members: Dict[str, List[str]] = {}
    parent_name: Dict[str, str] = {}
    for drug_id in drugs:
        # FOLD1: to the top. Each step: Open Targets' parent (sent only when the
        # copy holds it), else salt_parents.json; a parent already met stops it.
        root, seen = drug_id, {drug_id}
        while True:
            parent = drugs[root][2] if root in drugs else None
            if fetch.own_ingredient(root):
                parent = None  # ticket DEUT1: a deuterated form on the list is its own medicine
            if parent and parent in drugs:
                step = parent
            elif root in salts:
                step = salts[root]["parent"]
                parent_name.setdefault(step, salts[root]["parent_name"])
            else:
                break
            if step in seen:
                break
            seen.add(step)
            root = step
        members.setdefault(root, [])
        if drug_id != root:
            members[root].append(drug_id)
    families = {}
    for root, forms in members.items():
        forms = sorted(forms, key=lambda i: (explain._display(drugs[i][0]).casefold(), i))
        ids = ([root] if root in drugs else []) + forms
        name = drugs[root][0] if root in drugs else parent_name[root]
        best = None
        for form in ids:
            best = stronger_stage(best, drugs[form][1])
        families[root] = {
            "name": medicine_names.shown(root, explain._display(name)),  # NAME1: the plain name, when pinned
            "database_name": explain._display(name),
            "form_ids": ids,
            "forms": [explain._display(drugs[i][0]) for i in ids if has_name(i, drugs[i][0])],
            "best_stage": best,
            "withdrawn": any(i in withdrawn for i in ids),
            "proteins": proteins_of(copy, ids),
            "root_in_copy": root in drugs,
        }
    return families


def proteins_of(copy: ot_copy.Copy, form_ids: Sequence[str]) -> List[dict]:
    """Each protein once, in mechanism order, with its direction and machine."""
    actions: Dict[str, List[str]] = {}
    machine: Dict[str, Tuple[int, bool]] = {}
    machines: Dict[Tuple[str, ...], int] = {}
    order: List[str] = []
    for form in form_ids:
        for action, targets in copy.rows("select action_type, targets from moa where drug_id = ? order by seq",
                                         (form,)):
            ids = [t for t in json.loads(targets or "[]") if t]
            if not ids:
                continue
            key = tuple(sorted(set(ids)))
            number = machines.setdefault(key, len(machines) + 1)
            for target in ids:
                if target not in actions:
                    actions[target] = []
                    order.append(target)
                    machine[target] = (number, len(key) > 1)
                if action and action not in actions[target]:
                    actions[target].append(action)
    symbols = {}
    for target in order:
        found = copy.one("select symbol from target where id = ?", (target,))
        symbols[target] = found[0] if found else None
    return [{"id": t, "symbol": symbols[t], "direction": direction_from_action_types(actions[t]),
             "machine": machine[t][0], "piece_of_machine": machine[t][1]} for t in order]


def slugs_for(names: Dict[str, str]) -> Dict[str, str]:
    """id -> slug. Ids that share a slug each get the slug plus their id in small letters."""
    bare = {i: slugify(n) for i, n in names.items()}
    counted = collections.Counter(bare.values())
    out = {}
    for medicine_id, slug in bare.items():
        if not slug:
            out[medicine_id] = medicine_id.lower()
        elif counted[slug] > 1:
            out[medicine_id] = f"{slug}-{medicine_id.lower()}"
        else:
            out[medicine_id] = slug
    if len(set(out.values())) != len(out):
        raise BuildError("two medicines would share an address even with their ids as tails")
    return out


def _form_family(families: Dict[str, dict]) -> Dict[str, str]:
    return {form: root for root, family in families.items() for form in family["form_ids"]}


def wide_group_ids(copy: ot_copy.Copy) -> set:
    """K1 A. The groups too wide to count as one exact disease on a medicine page: every id the
    database uses as a top group (a disease's therapeutic area), and the ids on broad_groups.json."""
    tops = set()
    for (areas,) in copy.rows("select therapeutic_areas from disease where therapeutic_areas is not null"):
        tops.update(a for a in json.loads(areas or "[]") if a)
    return tops | set(engine.broad_group_ids())


def first_approved_of(form_ids: Sequence[str], years: Dict[str, dict]) -> Optional[dict]:
    """The earliest hand-listed first approval of any form (3 Dec, Decisions 2 and 3); the
    medicine's own entry wins a tie. None when no form has one."""
    best = None
    for form in form_ids:
        entry = years.get(form)
        if entry is not None and (best is None or entry["year"] < best["year"]):
            best = entry
    return best


def clues_by_medicine(clue_links: Optional[Dict[str, list]], pages: Dict[str, Tuple[Optional[str], str]],
                      levels: Optional[Dict[str, str]] = None) -> Dict[str, List[dict]]:
    """medicine id -> its New clue link rows, A to Z by disease name. Only pages with an address.
    levels (disease id -> listed or not) lets a medicine page leave a noindex disease unlinked (LINK1)."""
    levels = levels or {}
    found: Dict[str, List[dict]] = {}
    for disease_id, clues in (clue_links or {}).items():
        slug, name = pages.get(disease_id, (None, ""))
        if not slug:
            continue
        for clue in clues:
            row = {"disease_id": disease_id, "disease_slug": slug, "disease_name": name,
                   "proteins": [{"symbol": p.get("symbol"), "direction": p.get("direction")}
                                for p in clue.get("proteins") or []]}
            if levels.get(disease_id):
                row["disease_level"] = levels[disease_id]
            found.setdefault(clue["id"], []).append(row)
    for rows in found.values():
        rows.sort(key=lambda r: (r["disease_name"].casefold(), r["disease_name"], r["disease_id"]))
    return found


def _id_order(chembl_id: str):
    """CHEMBL9 before CHEMBL12: by the number, as ids are read."""
    digits = "".join(ch for ch in chembl_id if ch.isdigit())
    return (int(digits) if digits else 0, chembl_id)


def boxed_label_of(medicine_id: str, form_ids: Sequence[str], boxed_checks: Dict[str, dict]) -> Optional[str]:
    """MAIN 8 (FOLD1). The setid of the checked label behind a medicine's boxed-warning line.

    The line follows the folded forms: it shows if any form's check is "yes". The link is the
    medicine's own label when its own check is "yes", else the first "yes" form by id. None: no
    form has a "yes"."""
    def yes(form_id):
        check = boxed_checks.get(form_id) or {}
        return check.get("setid") if check.get("result") == "yes" else None
    if yes(medicine_id):
        return yes(medicine_id)
    for form_id in sorted(set(form_ids) - {medicine_id}, key=_id_order):
        if yes(form_id):
            return yes(form_id)
    return None


def _read_list(name: str) -> list:
    """The one place a hand list is read here. Tests replace this."""
    return json.loads((ROOT / "moonlight" / f"{name}.json").read_text(encoding="utf-8"))


def _hand_corrections() -> list:
    """The entries a medicine page counts as "Hand corrections on this page": corrections.json,
    label_lines.json (ticket SAFE8), and (ticket CORR3) source_overrides.json and card_notes.json. Each entry names its medicine."""
    return (_read_list("corrections") + _read_list("source_overrides") + _read_list("card_notes")
            + _read_list("label_lines"))


def rows_for(found: Inverted, copy: ot_copy.Copy, withdrawals: Sequence[dict],
             discontinued: Sequence[dict], problems: Optional[List[str]] = None, *,
             facts: Optional[Dict[str, dict]] = None, addresses: Optional[Dict[str, str]] = None,
             clue_links: Optional[Dict[str, list]] = None, years: Optional[Dict[str, dict]] = None,
             corrections: Sequence[dict] = (),
             boxed_checks: Optional[Dict[str, dict]] = None) -> Dict[str, dict]:
    """Every row, by medicine id. problems collects what does not fold cleanly.

    Ticket MED3. facts is medicine_facts.json's "medicines" (None: no kind, no boxed warning, no
    withdrawal details). addresses is the pinned id -> slug (None: MP2's own slugs, and every
    medicine the rule gives a page gets one; given: a medicine not in it gets no page).
    clue_links is disease id -> its clue link rows (build_pages.clue_links_of). years is
    approval_years.load(). corrections is corrections.json.
    Ticket MP2c. boxed_checks is boxed_warning_checks.json's "medicines". When given, the boxed-warning
    link is the DailyMed label that was checked, and only for a "yes"; "no" and a medicine the file
    does not list get none. FOLD1 (MAIN 8): the checks of all its folded forms count (boxed_label_of). When None, the facts file's own link is used, as before."""
    problems = problems if problems is not None else []
    facts = facts or {}
    years = years or {}
    families = families_from_copy(copy)
    wide = wide_group_ids(copy)
    page_names = {e["disease_id"]: (e["disease_slug"], e["disease_name"])
                  for boxes in found.by_medicine.values() for entries in boxes.values() for e in entries}
    page_names.update(getattr(found, "names", {}))
    page_levels = {e["disease_id"]: e["disease_level"]
                   for boxes in found.by_medicine.values() for entries in boxes.values() for e in entries
                   if e.get("disease_level")}
    page_levels.update({i: level for i, level in getattr(found, "levels", {}).items() if level})
    clues = clues_by_medicine(clue_links, page_names, page_levels)
    family_of = _form_family(families)
    wanted = set(found.by_medicine) | {i for i, f in families.items() if f["best_stage"] == "APPROVAL"}
    by_hand: Dict[str, List[dict]] = {}
    for entry in withdrawals:
        by_hand.setdefault(family_of.get(entry["medicine_id"], entry["medicine_id"]), []).append(entry)
    stopped: Dict[str, List[dict]] = {}
    for entry in discontinued:
        stopped.setdefault(family_of.get(entry["medicine_id"], entry["medicine_id"]), []).append(entry)

    rows: Dict[str, dict] = {}
    for medicine_id in sorted(wanted):
        boxes = found.by_medicine.get(medicine_id, {})
        family = families.get(medicine_id)
        cards = [e["card"] for entries in boxes.values() for e in entries]
        names = collections.Counter(c["medicine"] for c in cards)
        if family is None:
            if medicine_id in family_of:
                problems.append(f"{medicine_id}: a page has a card under a form id, not its family "
                                f"{family_of[medicine_id]}")
            else:
                problems.append(f"{medicine_id}: on a page but not in the copy")
            name = names.most_common(1)[0][0]
            forms = sorted({f for c in cards for f in c.get("forms") or []}, key=str.casefold)
        else:
            name, forms = family["name"], family["forms"]
            if len(names) > 1:
                problems.append(f"{medicine_id}: its cards carry {len(names)} names: {sorted(names)}")
            card_forms = {f for c in cards for f in c.get("forms") or [] if has_name(f, f)}
            extra = sorted(card_forms - set(forms))
            if extra:
                problems.append(f"{medicine_id} ({name}): cards name forms the copy does not fold in: {extra}")
        hand = by_hand.get(medicine_id, [])
        gone = stopped.get(medicine_id, [])
        database = bool(family and family["withdrawn"])
        counts = {f"n_{box}": len(boxes.get(box, [])) for box in BOXES}
        form_ids = family["form_ids"] if family else [medicine_id]
        fact = facts.get(medicine_id) or {}
        approved_anywhere = bool(family and family["best_stage"] == "APPROVAL")
        diseases = {box: boxes[box] for box in BOXES if box in boxes}
        wide_here = sorted({e["disease_id"] for box in ("approved", "supporting", "no_regulator")  # EMP1b, SAFE8
                            for e in diseases.get(box, []) if e["disease_id"] in wide})
        if not approved_anywhere or (addresses is not None and medicine_id not in addresses):
            page = ""
        elif database and not cards:
            page = "short"
        else:
            page = "full"
        sources = fact.get("boxed_warning_sources") or []
        if boxed_checks is not None:
            setid = boxed_label_of(medicine_id, form_ids, boxed_checks)  # FOLD1: every folded form
            sources = [LABEL_LINK + setid] if setid else []
        names_of = {}
        for protein in (family["proteins"] if family else []):
            full = copy.one("select name from target where id = ?", (protein["id"],))
            if full and full[0]:
                names_of[protein["id"]] = full[0]
        extra = {
            "drug_type": fact.get("drugType"), "has_smiles": bool(fact.get("smiles")),
            "boxed_warning_source": sources[0] if sources else None,
            "database_withdrawal": database, "withdrawn_details": fact.get("withdrawn") or [],
            "first_approved": first_approved_of(form_ids, years),
            "protein_names": names_of, "wide_groups": wide_here,
            "corrections": sum(1 for c in corrections if c.get("medicine_id") in set(form_ids)),
        }
        if family and family["database_name"] != name:  # NAME1: the page's "Database name" line
            extra["database_name"] = family["database_name"]
        clues_here = clues.get(medicine_id, []) if page == "full" else []
        empty = page == "full" and not medicine_page.shows_something(
            {"page": page, "diseases": diseases, "extra": extra, "proteins": [], "clues": clues_here})
        if empty:  # ticket EMP1
            page, clues_here = "", []
        rows[medicine_id] = {
            "id": medicine_id, "name": name,
            "listed": int(bool(counts["n_approved"] or counts["n_supporting"] or any(counts[f"n_{b}"] for b in TRIAL_BOXES))),
            "approved_anywhere": int(approved_anywhere),
            "withdrawn": int(database or bool(hand) or bool(gone)),
            "type": fact.get("drugType"),
            "n_diseases": len({e["disease_id"] for entries in boxes.values() for e in entries}),
            **counts,
            "forms": forms,
            "proteins": family["proteins"] if family else [],
            "withdrawal": {"database": database, "by_hand": hand, "discontinued": gone},
            "diseases": diseases,
            "page": page, "page_listed": int(medicine_page.is_listed({"page": page, "diseases": diseases,
                                                                      "extra": extra, "proteins": []})),
            "extra": extra, "clues": clues_here,
            "form_ids": list(form_ids), "empty": empty,
        }
    # MED3: a pinned address is the medicine's slug. The others keep MP2's rule, with a tail if
    # the rule's slug is already someone's pinned address (the column is unique).
    pinned = {i: addresses[i] for i in rows if addresses and i in addresses}
    taken = set(pinned.values())
    slugs = slugs_for({i: r["name"] for i, r in rows.items() if i not in pinned})
    for medicine_id, row in rows.items():
        slug = pinned.get(medicine_id) or slugs[medicine_id]
        if medicine_id not in pinned and slug in taken:
            slug = f"{slug}-{medicine_id.lower()}"
        row["slug"] = slug
    return rows


def gone_rows(pinned: Dict[str, str], rows: Dict[str, dict], names: Dict[str, str]) -> Dict[str, dict]:
    """Ticket OT2 (MAIN 9): slug -> {"medicine_id", "name", "to_slug"} for every pinned address
    whose medicine has no page now: no row, or a row approved nowhere. An approved row with no page is
    EMP1's empty medicine, which answers 404 (EMP1), so it is not here.
    to_slug: the slug of the medicine with a page whose forms now hold this id (a 301 goes there).
    name: the row's name, else names (the copy's, for an id that has no row), else ""."""
    form_of = {form: row["slug"] for row in rows.values() if row.get("page")
               for form in row.get("form_ids") or [row["id"]]}
    gone: Dict[str, dict] = {}
    for medicine_id, slug in sorted(pinned.items()):
        row = rows.get(medicine_id)
        if row is not None and (row.get("page") or row.get("approved_anywhere")):
            continue  # a page, or EMP1's empty medicine (approved, nothing to show): it answers 404, as EMP1 rules
        to_slug = form_of.get(medicine_id)
        name = row["name"] if row is not None else names.get(medicine_id, "")
        gone[slug] = {"medicine_id": medicine_id, "name": name or "", "to_slug": to_slug}
    return gone


def deuterated_parent_aliases(rows: Dict[str, dict]) -> Dict[str, str]:
    """Ticket DEUT2. The address of a deuterated form's Open Targets parent -> the form, when the form has
    a page and the parent has a row but no page: everything the parent's page showed was the form's
    (cravacitinib's page was all deucravacitinib's), so its old address goes there for good."""
    aliases: Dict[str, str] = {}
    for form_id, entry in sorted(fetch._deuterated_forms().items()):
        form, parent = rows.get(form_id), rows.get(entry["open_targets_parent"])
        if form is not None and form["page"] and parent is not None and not parent["page"]:
            aliases[parent["slug"]] = form_id
    return aliases


def aliases_of(rows: Dict[str, dict]) -> Tuple[Dict[str, str], Dict[str, int]]:
    """slug of a form's name -> the medicine it redirects to, for medicines with a page.
    A medicine's own address wins over a form's name; a name two medicines share goes nowhere.
    NAME1: a renamed medicine's old address always goes to it (medicine_names.old_slugs)."""
    own = {row["slug"] for row in rows.values()}
    claims: Dict[str, set] = {}
    for medicine_id, row in rows.items():
        if not row["page"]:
            continue
        for form in row["forms"]:
            slug = slugify(form)
            if slug and slug != row["slug"]:
                claims.setdefault(slug, set()).add(medicine_id)
    aliases = {slug: next(iter(ids)) for slug, ids in claims.items() if len(ids) == 1 and slug not in own}
    for slug, medicine_id in medicine_names.old_slugs().items():
        if medicine_id in rows and rows[medicine_id]["page"] and slug not in own:
            aliases[slug] = medicine_id
    aliases.update(deuterated_parent_aliases(rows))
    return aliases, {"lost_to_a_medicine": sum(1 for s in claims if s in own),
                     "shared": sum(1 for s, ids in claims.items() if len(ids) > 1 and s not in own)}


def pin_addresses(names: Dict[str, str], existing: Optional[dict] = None) -> dict:
    """{"slugs": {id: slug}} with every id in names. An id already in existing keeps its slug
    for good. New ids get the disease rule's slug (build_addresses.slugify). New ids that share a
    slug each get it with their id as a tail ("insulin-chembl1"); a new id whose slug an older
    medicine already has gets the tail too, and the older one keeps its address."""
    slugs: Dict[str, str] = dict((existing or {}).get("slugs") or {})
    new = {i: slugify(n) for i, n in names.items() if i not in slugs}
    counted = collections.Counter(new.values())
    taken = set(slugs.values())
    for medicine_id in sorted(new):
        bare = new[medicine_id]
        if not bare:
            slug = medicine_id.lower()
        elif counted[bare] > 1 or bare in taken:
            slug = f"{bare}-{medicine_id.lower()}"
        else:
            slug = bare
        if slug in taken:
            raise BuildError(f"{medicine_id}: the address {slug!r} is already taken")
        slugs[medicine_id] = slug
        taken.add(slug)
    return {"slugs": dict(sorted(slugs.items()))}


# --------------------------------------------------------------- the file

def _dumps(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def write_rows(out: pathlib.Path, rows: Dict[str, dict], record: Dict[str, str],
               gone: Optional[Dict[str, dict]] = None) -> None:
    out = pathlib.Path(out)
    temporary = out.with_name(out.name + ".part")
    if temporary.exists():
        temporary.unlink()
    lite = sqlite3.connect(temporary)
    lite.executescript(SCHEMA)
    for row in rows.values():
        lite.execute("insert into medicine values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
            row["id"], row["slug"], row["name"], row["listed"], row["approved_anywhere"], row["withdrawn"],
            row["type"], row["n_diseases"], *[row[f"n_{box}"] for box in BOXES],
            _dumps(row["forms"]), _dumps(row["proteins"]), _dumps(row["withdrawal"]), _dumps(row["diseases"]),
            row.get("page", ""), row.get("page_listed", 0), _dumps(row.get("extra", {})),
            _dumps(row.get("clues", []))))
        if row.get("page"):
            lite.executemany("insert or ignore into form values (?, ?)",
                             [(form, row["id"]) for form in row.get("form_ids") or [row["id"]]])
        if row.get("page"):  # which medicines with a page a disease's New clues name (the links on its page)
            lite.executemany("insert or ignore into clue values (?, ?)",
                             [(clue["disease_id"], row["id"]) for clue in row.get("clues") or []])
    aliases, _lost = aliases_of(rows)
    lite.executemany("insert into alias values (?, ?)", sorted(aliases.items()))
    lite.executemany("insert into gone values (?, ?, ?, ?)",  # ticket OT2
                     [(slug, g["medicine_id"], g["name"], g["to_slug"]) for slug, g in sorted((gone or {}).items())])
    lite.executemany("insert into build values (?, ?)", sorted(record.items()))
    lite.commit()
    lite.execute("vacuum")
    lite.close()
    os.replace(temporary, out)


def check_listing(listed: Sequence[dict], sitemap_paths: Sequence[str], full_pages: int) -> None:
    """Ticket EMP1b (MAIN 8, 5 Dec). The build fails rather than ship a /medicines index or a
    medicine sitemap that is empty or shorter than the listed pages: one odd name used to empty
    both without a word (disease_index.Index refuses it, and index_of then gives None).

    listed: medicine_page.listed_rows. sitemap_paths: the paths medicine_page.sitemap_text names.
    full_pages: how many full medicine pages the build made."""
    if full_pages and not listed:
        raise BuildError(f"nothing is listed, though {full_pages} full medicine pages were built")
    if not listed:
        return
    try:
        index = disease_index.Index(listed)
    except disease_index.IndexBuildError as problem:
        raise BuildError(f"the /medicines index cannot be built: {problem}") from None
    filed = sum(len(rows) for rows in index.groups.values())
    if filed != len(listed):
        raise BuildError(f"the /medicines index holds {filed} of the {len(listed)} listed pages")
    wanted = {f"/medicine/{row['slug']}" for row in listed}
    named = {path for path in sitemap_paths if path.startswith("/medicine/")}
    if named != wanted:
        raise BuildError(f"the medicine sitemap names {len(named)} medicine pages, not the {len(wanted)} listed "
                         f"({len(wanted - named)} missing, {len(named - wanted)} extra)")
    letters = {disease_index.letter_path(key, medicine_page.INDEX_KIND) for key in index.keys}
    if not letters | {"/medicines"} <= set(sitemap_paths):
        raise BuildError("the medicine sitemap leaves out /medicines or a letter page")


def guard_file(out: pathlib.Path) -> None:
    """check_listing on the medicines.sqlite just written, read as the server reads it. On a
    failure the file is removed, so the image's build fails and the live site stays as it is."""
    out = pathlib.Path(out)
    try:
        medicines = medicine_page.Medicines.open(out)
        if medicines is None:
            raise BuildError(f"{out} cannot be opened as the server opens it")
        full = medicines._all("select count(*) from medicine where page = 'full'")[0][0]
        paths = [loc[len(medicine_page.SITE):] for loc in re.findall(r"<loc>([^<]+)</loc>",
                                                                       medicine_page.sitemap_text(medicines))]
        check_listing(medicine_page.listed_rows(medicines), paths, full_pages=full)
    except BuildError:
        out.unlink(missing_ok=True)
        raise


def read_clue_links(path: pathlib.Path, pages_record: Dict[str, str]) -> Dict[str, list]:
    """disease id -> clue link rows, from the file build_pages wrote with these pages."""
    lines = pathlib.Path(path).read_text(encoding="utf-8").splitlines()
    head = json.loads(lines[0])["record"] if lines else {}
    for key in ("copy_sha256", "hand_lists_sha256", "built"):
        if head.get(key) != pages_record.get(key):
            raise BuildError(f"the clue links file was not written with this pages.sqlite ({key} differs)")
    found = {}
    for line in lines[1:]:
        item = json.loads(line)
        found[item["disease_id"]] = item["clues"]
    return found


def build(pages: pathlib.Path, copy_path: pathlib.Path, out: pathlib.Path,
          log: Callable[[str], None] = print, *, clue_links: Optional[pathlib.Path] = None,
          facts: Optional[pathlib.Path] = None, addresses: Optional[pathlib.Path] = None,
          checks: Optional[pathlib.Path] = None) -> Dict[str, str]:
    """MP2's build. Ticket MED3: clue_links (the file build_pages wrote), facts
    (medicine_facts.json) and addresses (the pinned slugs) are each optional; without them the
    rows are MP2's, with no clue row, no kind and MP2's own slugs."""
    started = time.monotonic()
    pages_record, page_rows = read_pages(pages)
    copy_sha = P4.sha256_of(pathlib.Path(copy_path))
    if pages_record.get("copy_sha256") != copy_sha:
        raise BuildError(f"pages.sqlite was built from another Open Targets copy "
                         f"({pages_record.get('copy_sha256', '')[:12]}, this copy is {copy_sha[:12]})")
    if pages_record.get("hand_lists_sha256") != P4.hand_lists_fingerprint():
        raise BuildError("pages.sqlite was built with other hand lists than moonlight/*.json now")
    copy = ot_copy.Copy(pathlib.Path(copy_path))
    found = invert(page_rows)
    problems: List[str] = []
    links = read_clue_links(clue_links, pages_record) if clue_links is not None else None
    facts_file = json.loads(pathlib.Path(facts).read_text(encoding="utf-8")) if facts is not None else None
    if facts_file is not None and facts_file.get("release") != copy.release:
        raise BuildError(f"medicine_facts.json is from release {facts_file.get('release')!r}, "
                         f"the copy from {copy.release!r}")
    boxed_checks = (json.loads(pathlib.Path(checks).read_text(encoding="utf-8"))["medicines"]
                    if checks is not None else None)
    pinned = (json.loads(pathlib.Path(addresses).read_text(encoding="utf-8"))["slugs"]
              if addresses is not None else None)
    rows = rows_for(found, copy,
                    json.loads(WITHDRAWALS.read_text(encoding="utf-8")),
                    json.loads(DISCONTINUED.read_text(encoding="utf-8")), problems,
                    facts=(facts_file or {}).get("medicines"), addresses=pinned, clue_links=links,
                    years=approval_years.load(), boxed_checks=boxed_checks,
                    corrections=_hand_corrections())
    _aliases, lost = aliases_of(rows)
    gone: Dict[str, dict] = {}
    if pinned is not None:  # ticket OT2: every pinned address keeps answering
        missing = sorted(i for i in pinned if i not in rows)
        names = {i: medicine_names.shown(i, explain._display(n)) for i, n in copy.rows(
            f"select id, name from drug where id in ({','.join('?' * len(missing))})", missing) if n} if missing else {}
        gone = gone_rows(pinned, rows, names)
    no_address = sorted(i for i, r in rows.items() if r["approved_anywhere"] and pinned is not None
                        and i not in pinned)
    record = {
        "release": copy.release, "pages_sha256": P4.sha256_of(pathlib.Path(pages)),
        "copy_sha256": copy_sha, "hand_lists_sha256": pages_record["hand_lists_sha256"],
        "pages_built": pages_record.get("built", ""), "pages": str(found.pages),
        "built": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "rows": str(len(rows)), "listed": str(sum(r["listed"] for r in rows.values())),
        "withdrawn": str(sum(r["withdrawn"] for r in rows.values())),
        "ctgov_only_names_not_attached": str(found.ctgov_only_names),
        "new_clues": "not built" if links is None else str(sum(len(r["clues"]) for r in rows.values())),
        "type": "not in the copy" if facts_file is None else "medicine_facts.json",
        "problems": _dumps(problems), "schema": "mp2-1",
        # Ticket MED3.
        "trials_checked": pages_record.get("trials_checked", ""), "copy_built": pages_record.get("copy_built", ""),
        "pages_full": str(sum(r["page"] == "full" for r in rows.values())),
        "pages_short": str(sum(r["page"] == "short" for r in rows.values())),
        "pages_listed": str(sum(r["page_listed"] for r in rows.values())),
        "pages_empty": str(sum(bool(r.get("empty")) for r in rows.values())),  # ticket EMP1: no page
        "approved_without_address": _dumps(no_address),
        "alias_lost_to_a_medicine": str(lost["lost_to_a_medicine"]), "alias_shared": str(lost["shared"]),
        "med3_schema": "med3-1",
        # Ticket OT2: pinned addresses with no page (a short "no approval" page, or a 301 to a form's medicine).
        "gone": str(sum(1 for g in gone.values() if not g["to_slug"])),
        "gone_to_a_form": str(sum(1 for g in gone.values() if g["to_slug"])),
    }
    write_rows(out, rows, record, gone)
    guard_file(out)  # ticket EMP1b
    log(f"medicines {len(rows)}: listed {record['listed']}, withdrawn {record['withdrawn']}; "
        f"{len(problems)} fold problems; pages {record['pages_full']} full ({record['pages_listed']} listed), "
        f"{record['pages_short']} short, {record['pages_empty']} empty (no page), {len(no_address)} approved with no pinned address; "
        f"{time.monotonic() - started:.0f} s")
    return record


# ------------------------------------------------------------- the report

# Ester words, for the report only (never folded here: folding is the
# engine's, through Open Targets and salt_parents.json). AUDIT_N7's list and
# the common ones.
ESTER_WORDS = ("acetate", "butyrate", "probutate", "hemisuccinate", "succinate", "sodium succinate",
               "phosphate", "sodium phosphate", "disodium phosphate", "cypionate", "enanthate",
               "phenpropionate", "mofetil", "propionate", "dipropionate", "valerate", "decanoate",
               "undecanoate", "palmitate", "furoate", "pivalate", "acetonide", "benzoate", "fumarate",
               "maleate", "stearate", "tebutate", "hexacetonide", "diacetate", "aceponate", "buciclate")
MIRROR_PREFIXES = ("es", "lev", "levo", "dex", "dextro", "ar")


def report(out: pathlib.Path) -> dict:
    lite = sqlite3.connect(f"{pathlib.Path(out).resolve().as_uri()}?mode=ro", uri=True)
    record = dict(lite.execute("select key, value from build").fetchall())
    q = lambda sql: lite.execute(sql).fetchone()[0]  # noqa: E731
    names = {i: n for i, n in lite.execute("select id, name from medicine")}
    by_name = {n.casefold(): i for i, n in names.items()}
    ester_apart = []
    for medicine_id, name in names.items():
        low = name.casefold()
        for word in ESTER_WORDS:
            if low.endswith(" " + word) and low[: -len(word) - 1] in by_name:
                ester_apart.append(f"{name} ({medicine_id}) beside {names[by_name[low[: -len(word) - 1]]]} "
                                   f"({by_name[low[: -len(word) - 1]]})")
                break
    mirrors = []
    for medicine_id, name in names.items():
        low = name.casefold()
        for prefix in MIRROR_PREFIXES:
            rest = low[len(prefix):]
            if low.startswith(prefix) and rest in by_name and by_name[rest] != medicine_id:
                mirrors.append(f"{name} / {names[by_name[rest]]}")
    folded_mirrors = []
    for medicine_id, forms in lite.execute("select id, forms from medicine"):
        lows = [f.casefold() for f in json.loads(forms)]
        for prefix in MIRROR_PREFIXES:
            if any(f.startswith(prefix) and f[len(prefix):].split(" ")[0] in {g.split(" ")[0] for g in lows}
                   for f in lows):
                folded_mirrors.append(f"{names[medicine_id]}: {json.loads(forms)}")
                break
    clashes = [s for (s,) in lite.execute("select slug from medicine where slug like '%-chembl%' order by slug")]
    found = {
        "medicines": q("select count(*) from medicine"),
        "listed": q("select count(*) from medicine where listed = 1"),
        "listed_approved_for_nothing": q("select count(*) from medicine where listed = 1 and approved_anywhere = 0"),
        "approved_anywhere": q("select count(*) from medicine where approved_anywhere = 1"),
        "approved_anywhere_no_card": q("select count(*) from medicine where approved_anywhere = 1 and n_diseases = 0"),
        "withdrawn": q("select count(*) from medicine where withdrawn = 1"),
        "withdrawn_with_a_card": q("select count(*) from medicine where withdrawn = 1 and n_diseases > 0"),
        "with_a_red_row": q("select count(*) from medicine where n_red > 0"),
        "type_known": q("select count(*) from medicine where type is not null"),
        "protein_ids_without_symbol": q("select count(*) from medicine, json_each(medicine.proteins) "
                                        "where json_extract(json_each.value, '$.symbol') is null"),
        "protein_ids": q("select count(*) from medicine, json_each(medicine.proteins)"),
        "broadest": [f"{n}: {d} diseases ({a} approved, {t} in trials list)" for n, d, a, t in lite.execute(
            "select name, n_diseases, n_approved, n_in_trials from medicine order by n_diseases desc, name limit 20")],
        "slug_clashes": clashes,
        "fold_problems": json.loads(record.get("problems", "[]")),
        "ester_names_kept_apart": sorted(ester_apart),
        "mirror_pairs_kept_apart": sorted(mirrors),
        "mirror_forms_folded_together": sorted(folded_mirrors),
        "ctgov_only_names_not_attached": record.get("ctgov_only_names_not_attached"),
    }
    lite.close()
    return found


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build")
    b.add_argument("--pages", type=pathlib.Path, default=DEFAULT_PAGES)
    b.add_argument("--copy", type=pathlib.Path, default=ot_copy.DEFAULT_FILE)
    b.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
    b.add_argument("--clue-links", type=pathlib.Path, default=None,
                   help="the New clue link rows build_pages.py wrote with these pages (--clue-links)")
    b.add_argument("--facts", type=pathlib.Path, default=DEFAULT_FACTS)
    b.add_argument("--addresses", type=pathlib.Path, default=DEFAULT_ADDRESSES)
    b.add_argument("--checks", type=pathlib.Path, default=DEFAULT_CHECKS,
                   help="boxed_warning_checks.json: the boxed-warning line shows only for a 'yes' (MP2c)")
    a = sub.add_parser("addresses", help="pin a slug for every medicine that gets a page and has none")
    a.add_argument("--pages", type=pathlib.Path, default=DEFAULT_PAGES)
    a.add_argument("--copy", type=pathlib.Path, default=ot_copy.DEFAULT_FILE)
    a.add_argument("--addresses", type=pathlib.Path, default=DEFAULT_ADDRESSES)
    r = sub.add_parser("report")
    r.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.command == "build":
        started = time.monotonic()
        build(args.pages, args.copy, args.out, clue_links=args.clue_links, facts=args.facts,
              addresses=args.addresses, checks=args.checks)
        print(f"time {time.monotonic() - started:.1f} s, peak memory {P4._peak_mb():.0f} MB, "
              f"file {args.out.stat().st_size / 1e6:.1f} MB")
        return 0
    if args.command == "addresses":
        _pages_record, page_rows = read_pages(args.pages)
        rows = rows_for(invert(page_rows), ot_copy.Copy(args.copy),
                        json.loads(WITHDRAWALS.read_text(encoding="utf-8")),
                        json.loads(DISCONTINUED.read_text(encoding="utf-8")))
        existing = json.loads(args.addresses.read_text(encoding="utf-8")) if args.addresses.is_file() else None
        made = pin_addresses({i: r["name"] for i, r in rows.items() if r["page"]}, existing)
        args.addresses.write_text(json.dumps(made, indent=0, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{len(made['slugs'])} addresses in {args.addresses} "
              f"({len(made['slugs']) - len((existing or {}).get('slugs') or {})} new)")
        return 0
    print(json.dumps(report(args.out), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
