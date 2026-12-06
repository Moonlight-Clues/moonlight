"""Ticket NAME1. A medicine's plain name: the database name without a water-form word at the end.

"Tacrolimus Anhydrous" is shown as "Tacrolimus". Only the last whole word is ever taken off, and
only when it is one of WORDS (MAIN 9 added Octahydrate). Salts and esters ("Hydrochloride",
"Sodium") are FOLD1's job and are never touched here.

A name changes only when every one of these holds (decide()):

  1. its last whole word is one of WORDS, and the name has a word before it;
  2. the words before it do not end in a comma ("Lactose, Anhydrous" stays: MAIN 9);
  3. the medicine is not on the keep list, moonlight/medicine_names_kept.json;
  4. guard one (MAIN 9: the folded-form check only): the plain name is already the name of one of
     the medicine's own folded forms in Moonlight's Open Targets copy;
  5. no collision: the plain name, or its slug, is not already another medicine page's name,
     address, or one of its forms' names, and no other medicine strips to the same name or slug.
     In a collision none of them changes.

What decide() finds is pinned in moonlight/medicine_names.json by scripts/build_medicine_names.py
(run by hand, as the addresses are), so a name never changes by itself in a later build. The
server and the builds read only that file, through shown(): by medicine id, never by name.
"""

import json
import pathlib
from typing import Callable, Dict, List, Optional

HERE = pathlib.Path(__file__).resolve().parent
NAMES_FILE = HERE / "medicine_names.json"
KEPT_FILE = HERE / "medicine_names_kept.json"

WORDS = ("Anhydrous", "Hydrate", "Hemihydrate", "Sesquihydrate", "Monohydrate", "Dihydrate", "Trihydrate",
         "Tetrahydrate", "Pentahydrate", "Hexahydrate", "Heptahydrate", "Octahydrate")
_WORDS = {w.casefold() for w in WORDS}

# Why a name was kept, as the list in docs/ and the PR body say it.
KEPT_BY_HAND = "on the keep list"
KEPT_COMMA = "a comma before the form word (MAIN 9: stays as it is)"
KEPT_NO_FORM = "guard one: no folded form in the Open Targets copy already has the plain name"


def form_word(name: str) -> Optional[str]:
    """The water-form word at the end of the name, as written there; None if there is none. A name
    that is only the word ("Hydrate") has nothing before it and gives None."""
    words = (name or "").split()
    if len(words) < 2 or words[-1].casefold() not in _WORDS:
        return None
    return words[-1]


def plain_of(name: str) -> Optional[str]:
    """The name without its last word, if that word is a water-form word. None otherwise."""
    if form_word(name) is None:
        return None
    return " ".join(name.split()[:-1])


def decide(medicines: Dict[str, dict], kept: Dict[str, str], slugify: Callable[[str], str]) -> dict:
    """Which medicine pages change name.

    medicines: medicine id -> {"name": the name shown today (display form), "slug": its address
    today, "forms": the display names of its folded forms in the copy, its own included}, for every
    medicine with a page. kept: id -> reason (the keep list).

    Returns {"renamed": {id: {database_name, name, old_slug, slug}}, "kept": [{id, database_name,
    plain_name, reason}], "collisions": [{id, database_name, plain_name, slug, reason}]}, each list
    in id order."""
    renamed: Dict[str, dict] = {}
    kept_rows: List[dict] = []
    collisions: List[dict] = []
    wanted: Dict[str, dict] = {}
    for medicine_id in sorted(medicines):
        row = medicines[medicine_id]
        name = row["name"]
        plain = plain_of(name)
        if plain is None:
            continue
        reason = None
        if medicine_id in kept:
            reason = f"{KEPT_BY_HAND}: {kept[medicine_id]}"
        elif plain.rstrip().endswith(","):
            reason = KEPT_COMMA
        elif plain.casefold() not in {f.casefold() for f in row.get("forms") or () if f != name}:
            reason = KEPT_NO_FORM
        if reason:
            kept_rows.append({"id": medicine_id, "database_name": name, "plain_name": plain, "reason": reason})
            continue
        wanted[medicine_id] = {"database_name": name, "name": plain, "old_slug": row["slug"], "slug": slugify(plain)}

    # Who already holds each name and address: every page's name, address and forms' names.
    holders_of_name: Dict[str, set] = {}
    holders_of_slug: Dict[str, set] = {}
    for medicine_id, row in medicines.items():
        for text in [row["name"], *(row.get("forms") or ())]:
            holders_of_name.setdefault(text.casefold(), set()).add(medicine_id)
            holders_of_slug.setdefault(slugify(text), set()).add(medicine_id)
        holders_of_slug.setdefault(row["slug"], set()).add(medicine_id)
    by_plain: Dict[str, set] = {}
    by_slug: Dict[str, set] = {}
    for medicine_id, change in wanted.items():
        by_plain.setdefault(change["name"].casefold(), set()).add(medicine_id)
        by_slug.setdefault(change["slug"], set()).add(medicine_id)

    for medicine_id, change in wanted.items():
        others_name = holders_of_name.get(change["name"].casefold(), set()) - {medicine_id}
        others_slug = holders_of_slug.get(change["slug"], set()) - {medicine_id}
        twins = (by_plain[change["name"].casefold()] | by_slug[change["slug"]]) - {medicine_id}
        reasons = []
        if twins:
            reasons.append("strips to the same name or address as " + ", ".join(sorted(twins)))
        if others_name:
            reasons.append("the plain name is already a name on the page of " + ", ".join(sorted(others_name)))
        if others_slug:
            reasons.append(f"the address /medicine/{change['slug']} already belongs to "
                           + ", ".join(sorted(others_slug)))
        if not change["slug"]:
            reasons.append("the plain name has no address")
        if reasons:
            collisions.append({"id": medicine_id, "database_name": change["database_name"],
                               "plain_name": change["name"], "slug": change["slug"], "reason": "; ".join(reasons)})
        else:
            renamed[medicine_id] = change
    return {"renamed": dict(sorted(renamed.items())), "kept": kept_rows, "collisions": collisions}


# ------------------------------------------------------------ the pinned file

_PINNED: Optional[Dict[str, dict]] = None


def _read(path: pathlib.Path) -> dict:
    found = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(found, dict) or not isinstance(found.get("renamed"), dict):
        raise ValueError(f"{path} must hold an object with a 'renamed' object")
    for medicine_id, change in found["renamed"].items():
        if set(change) != {"database_name", "name", "old_slug", "slug"}:
            raise ValueError(f"{path}: {medicine_id} must have database_name, name, old_slug and slug")
    return found


def renamed() -> Dict[str, dict]:
    """medicine id -> {database_name, name, old_slug, slug}, from medicine_names.json. The one place
    the file is read; tests replace this."""
    global _PINNED
    if _PINNED is None:
        _PINNED = _read(NAMES_FILE)["renamed"] if NAMES_FILE.is_file() else {}
    return _PINNED


def shown(medicine_id: Optional[str], name: str) -> str:
    """The name to show for this medicine: its plain name when NAME1 renamed it, else name as given."""
    change = renamed().get(medicine_id or "")
    return change["name"] if change else name


def database_name(medicine_id: Optional[str]) -> Optional[str]:
    """The database name of a renamed medicine (the medicine page's "Database name" line); None otherwise."""
    change = renamed().get(medicine_id or "")
    return change["database_name"] if change else None


def shown_forms(medicine_id: Optional[str], forms):
    """A medicine's forms' names as the site shows them (MAIN 9): a renamed medicine's database
    name is left out (any capitals), so it shows only in the medicine page's "Database name" line
    and in search, which reads the forms from medicines.sqlite. Every other form stays, in order."""
    gone = database_name(medicine_id)
    forms = list(forms or [])
    if not gone:
        return forms
    return [f for f in forms if not (isinstance(f, str) and f.strip().casefold() == gone.casefold())]


def old_slugs() -> Dict[str, str]:
    """old address -> medicine id, for the 301 from a renamed medicine's old address."""
    return {change["old_slug"]: medicine_id for medicine_id, change in renamed().items()}


def read_kept(path: pathlib.Path = KEPT_FILE) -> Dict[str, str]:
    """The keep list: id -> its one-line reason."""
    found = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    out = {}
    for entry in found.get("kept") or []:
        if set(entry) != {"id", "name", "reason"} or not str(entry["reason"]).strip():
            raise ValueError(f"{path}: every entry needs id, name and a reason")
        out[entry["id"]] = entry["reason"]
    return out


def read_kept_names(path: pathlib.Path = KEPT_FILE) -> Dict[str, str]:
    """The keep list: id -> the name written beside it (for the list in docs/)."""
    return {e["id"]: e["name"] for e in json.loads(pathlib.Path(path).read_text(encoding="utf-8")).get("kept") or []}
