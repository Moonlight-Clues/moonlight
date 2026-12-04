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
"""

import argparse
import collections
import datetime
import json
import os
import pathlib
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
from moonlight import explain, fetch, ot_copy  # noqa: E402
from moonlight.records import direction_from_action_types, stronger_stage  # noqa: E402

DEFAULT_PAGES = P4.DEFAULT_OUT
DEFAULT_OUT = ROOT / "moonlight" / "medicines.sqlite"
WITHDRAWALS = ROOT / "moonlight" / "withdrawals.json"
DISCONTINUED = ROOT / "moonlight" / "discontinued.json"

BOXES = ("approved", "no_regulator", "narrower", "wider_group", "red",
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
    diseases          text not null
);
create index medicine_by_listed on medicine(listed);
"""


class BuildError(RuntimeError):
    """Something the build must not guess about. Nothing is written."""


# ------------------------------------------------- the pages, inside out

def piles(facts: dict) -> List[Tuple[str, dict]]:
    """(box, card) for every card a disease page draws, as web/index.html draw() sorts them."""
    wrong = list(facts.get("wrong_approvals_box") or [])
    wrong_ids = set(wrong)
    no_record = set(facts.get("no_regulator_box") or [])
    approved = facts.get("approved") or []
    narrower = facts.get("narrower") or []
    wider = facts.get("wider_group") or []
    found: List[Tuple[str, dict]] = []
    for card in approved:
        if card["id"] not in wrong_ids:
            found.append(("no_regulator" if card["id"] in no_record else "approved", card))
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


def invert(pages: Iterable[Tuple[str, Optional[str], str, str, dict]]) -> Inverted:
    """pages: (disease id, slug, name, level, facts) from pages.sqlite."""
    found = Inverted()
    for disease_id, slug, name, level, facts in pages:
        found.pages += 1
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
            "name": explain._display(name),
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


def rows_for(found: Inverted, copy: ot_copy.Copy, withdrawals: Sequence[dict],
             discontinued: Sequence[dict], problems: Optional[List[str]] = None) -> Dict[str, dict]:
    """Every row, by medicine id. problems collects what does not fold cleanly."""
    problems = problems if problems is not None else []
    families = families_from_copy(copy)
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
        rows[medicine_id] = {
            "id": medicine_id, "name": name,
            "listed": int(bool(counts["n_approved"] or any(counts[f"n_{b}"] for b in TRIAL_BOXES))),
            "approved_anywhere": int(bool(family and family["best_stage"] == "APPROVAL")),
            "withdrawn": int(database or bool(hand) or bool(gone)),
            "type": None,
            "n_diseases": len({e["disease_id"] for entries in boxes.values() for e in entries}),
            **counts,
            "forms": forms,
            "proteins": family["proteins"] if family else [],
            "withdrawal": {"database": database, "by_hand": hand, "discontinued": gone},
            "diseases": {box: boxes[box] for box in BOXES if box in boxes},
        }
    slugs = slugs_for({i: r["name"] for i, r in rows.items()})
    for medicine_id, row in rows.items():
        row["slug"] = slugs[medicine_id]
    return rows


# --------------------------------------------------------------- the file

def _dumps(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def write_rows(out: pathlib.Path, rows: Dict[str, dict], record: Dict[str, str]) -> None:
    out = pathlib.Path(out)
    temporary = out.with_name(out.name + ".part")
    if temporary.exists():
        temporary.unlink()
    lite = sqlite3.connect(temporary)
    lite.executescript(SCHEMA)
    for row in rows.values():
        lite.execute("insert into medicine values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
            row["id"], row["slug"], row["name"], row["listed"], row["approved_anywhere"], row["withdrawn"],
            row["type"], row["n_diseases"], *[row[f"n_{box}"] for box in BOXES],
            _dumps(row["forms"]), _dumps(row["proteins"]), _dumps(row["withdrawal"]), _dumps(row["diseases"])))
    lite.executemany("insert into build values (?, ?)", sorted(record.items()))
    lite.commit()
    lite.execute("vacuum")
    lite.close()
    os.replace(temporary, out)


def build(pages: pathlib.Path, copy_path: pathlib.Path, out: pathlib.Path,
          log: Callable[[str], None] = print) -> Dict[str, str]:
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
    rows = rows_for(found, copy,
                    json.loads(WITHDRAWALS.read_text(encoding="utf-8")),
                    json.loads(DISCONTINUED.read_text(encoding="utf-8")), problems)
    record = {
        "release": copy.release, "pages_sha256": P4.sha256_of(pathlib.Path(pages)),
        "copy_sha256": copy_sha, "hand_lists_sha256": pages_record["hand_lists_sha256"],
        "pages_built": pages_record.get("built", ""), "pages": str(found.pages),
        "built": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "rows": str(len(rows)), "listed": str(sum(r["listed"] for r in rows.values())),
        "withdrawn": str(sum(r["withdrawn"] for r in rows.values())),
        "ctgov_only_names_not_attached": str(found.ctgov_only_names),
        "new_clues": "not built", "type": "not in the copy",
        "problems": _dumps(problems), "schema": "mp2-1",
    }
    write_rows(out, rows, record)
    log(f"medicines {len(rows)}: listed {record['listed']}, withdrawn {record['withdrawn']}; "
        f"{len(problems)} fold problems; {time.monotonic() - started:.0f} s")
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
    r = sub.add_parser("report")
    r.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.command == "build":
        started = time.monotonic()
        build(args.pages, args.copy, args.out)
        print(f"time {time.monotonic() - started:.1f} s, peak memory {P4._peak_mb():.0f} MB, "
              f"file {args.out.stat().st_size / 1e6:.1f} MB")
        return 0
    print(json.dumps(report(args.out), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
