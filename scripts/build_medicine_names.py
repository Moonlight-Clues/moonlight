"""Ticket NAME1. Pin which medicine pages show a plain name, and move their addresses.

    python scripts/build_medicine_names.py [--copy moonlight/moonlight_ot.sqlite]

Run by hand, as `build_medicines.py addresses` is. It reads:

    the Open Targets copy          every medicine family, folded as the engine folds it
                                   (build_medicines.families_from_copy): its name and its forms' names
    moonlight/medicine_addresses.json   which medicines have a page, and their addresses
    moonlight/medicine_names_kept.json  the keep list (guard two)

and applies moonlight/medicine_names.decide(). It writes:

    moonlight/medicine_names.json       the renamed medicines (the only file the site reads),
                                        and the kept names and the collisions, for the record
    moonlight/medicine_addresses.json   each renamed medicine's address moved to its plain slug
                                        (the old one answers with a 301: medicine_names.old_slugs)
    docs/NAME1_renames.md               the list MAIN and Kashish read: every renamed medicine,
                                        every kept name, every collision

Run again, it gives the same answer: a medicine renamed before is read with its old name and its
old address, as the first run saw it.
"""

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import build_medicines as MED  # noqa: E402
from build_addresses import slugify  # noqa: E402
from moonlight import medicine_names, ot_copy  # noqa: E402

DEFAULT_COPY = ROOT / "moonlight" / "moonlight_ot.sqlite"
DEFAULT_DOC = ROOT / "docs" / "NAME1_renames.md"
SITE = "https://moonlightclues.com"


def medicines_with_pages(families: dict, addresses: dict, before: dict) -> dict:
    """medicine id -> {name, slug, forms} for every medicine with a pinned address whose family's top
    is in the copy. A medicine renamed before is given with its database name and old address."""
    out = {}
    for medicine_id, slug in addresses.items():
        family = families.get(medicine_id)
        if family is None or not family["root_in_copy"]:
            continue
        earlier = before.get(medicine_id)
        out[medicine_id] = {"name": family["database_name"], "slug": earlier["old_slug"] if earlier else slug,
                            "forms": list(family["forms"])}
    return out


def other_water_words(names) -> list:
    """Words in the copy's names that hold HYDRAT but are not one of the listed words, with an example."""
    found = {}
    for name in sorted(names):
        for word in (name or "").split():
            bare = word.strip(",.;:()").casefold()
            if "hydrat" in bare and bare not in {w.casefold() for w in medicine_names.WORDS}:
                found.setdefault(bare.upper(), name)
            elif "hydrat" in bare and word != name.split()[-1]:
                found.setdefault(f"{bare.upper()} (not the last word)", name)
    return sorted(found.items())


def write_doc(path: pathlib.Path, decided: dict, release: str, extra_words: list, not_a_page: list = ()) -> None:
    lines = [
        "# NAME1: medicine names without a water-form word",
        "",
        "*Made by `scripts/build_medicine_names.py` from the Open Targets copy "
        f"({release}), `moonlight/medicine_addresses.json` and `moonlight/medicine_names_kept.json`. "
        "Do not edit by hand: run the script again.*",
        "",
        "The words: " + ", ".join(medicine_names.WORDS) + ". Only the last whole word of the name is taken off.",
        "Guard one (MAIN 9): the plain name must already be the name of one of the medicine's own folded "
        "forms in the copy. Only medicines with a page are looked at.",
        "",
        f"## Renamed ({len(decided['renamed'])})",
        "",
        "| Id | Old name | New name | Old address | New address |",
        "|---|---|---|---|---|",
    ]
    for medicine_id, change in decided["renamed"].items():
        lines.append(f"| {medicine_id} | {change['database_name']} | {change['name']} | "
                     f"/medicine/{change['old_slug']} | /medicine/{change['slug']} |")
    lines += ["", f"## Kept by a guard ({len(decided['kept'])})", "",
              "| Id | Name | Plain name it would have had | Why kept |", "|---|---|---|---|"]
    for row in decided["kept"]:
        lines.append(f"| {row['id']} | {row['database_name']} | {row['plain_name']} | {row['reason']} |")
    if not_a_page:
        lines += ["", "Keep-list entries that are not a medicine with a page of their own (nothing to rename; "
                  "kept on the list in case that changes):", ""]
        lines += [f"- {medicine_id} {name}: {why}" for medicine_id, name, why in not_a_page]
    lines += ["", f"## Collisions ({len(decided['collisions'])})", "",
              "None of these changes."]
    if decided["collisions"]:
        lines += ["", "| Id | Name | Plain name | Plain address | Why |", "|---|---|---|---|---|"]
        for row in decided["collisions"]:
            lines.append(f"| {row['id']} | {row['database_name']} | {row['plain_name']} | "
                         f"/medicine/{row['slug']} | {row['reason']} |")
    lines += ["", "## Other water-form words in the copy (not added)", ""]
    lines += [f"- {word}: for example \"{example}\"" for word, example in extra_words] or ["- none"]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--copy", type=pathlib.Path, default=DEFAULT_COPY)
    parser.add_argument("--addresses", type=pathlib.Path, default=MED.DEFAULT_ADDRESSES)
    parser.add_argument("--kept", type=pathlib.Path, default=medicine_names.KEPT_FILE)
    parser.add_argument("--out", type=pathlib.Path, default=medicine_names.NAMES_FILE)
    parser.add_argument("--doc", type=pathlib.Path, default=DEFAULT_DOC)
    args = parser.parse_args(argv)

    copy = ot_copy.Copy(args.copy)
    families = MED.families_from_copy(copy)
    pinned = json.loads(args.addresses.read_text(encoding="utf-8"))
    before = (json.loads(args.out.read_text(encoding="utf-8")).get("renamed") or {}) if args.out.is_file() else {}
    medicines = medicines_with_pages(families, pinned["slugs"], before)
    decided = medicine_names.decide(medicines, medicine_names.read_kept(args.kept), slugify)

    slugs = dict(pinned["slugs"])
    for medicine_id, change in before.items():  # undo an earlier run first, so a dropped rename moves back
        slugs[medicine_id] = change["old_slug"]
    for medicine_id, change in decided["renamed"].items():
        slugs[medicine_id] = change["slug"]
    if len(set(slugs.values())) != len(slugs):
        raise SystemExit("two medicines would share an address")
    args.addresses.write_text(json.dumps({"slugs": dict(sorted(slugs.items()))}, indent=0, ensure_ascii=False)
                              + "\n", encoding="utf-8")
    args.out.write_text(json.dumps({
        "note": "Ticket NAME1. Made by scripts/build_medicine_names.py; do not edit by hand. Only 'renamed' "
                "is read by the site (moonlight/medicine_names.py). 'kept' and 'collisions' are the record.",
        "release": copy.release,
        "words": list(medicine_names.WORDS),
        **decided,
    }, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    names = [n for (n,) in copy.rows("select name from drug") if n]
    form_of = {form: root for root, family in families.items() for form in family["form_ids"]}
    not_a_page = []
    for medicine_id, reason in sorted(medicine_names.read_kept(args.kept).items()):
        if medicine_id in medicines:
            continue
        top = form_of.get(medicine_id)
        where = (f"a form of {top} ({families[top]['database_name']}), whose page is /medicine/{slugs[top]}"
                 if top and top != medicine_id and top in slugs else "no page")
        not_a_page.append((medicine_id, medicine_names.read_kept_names(args.kept).get(medicine_id, ""), where))
    write_doc(args.doc, decided, copy.release, other_water_words(names), not_a_page)
    print(f"{len(decided['renamed'])} renamed, {len(decided['kept'])} kept, "
          f"{len(decided['collisions'])} collisions; wrote {args.out}, {args.addresses}, {args.doc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
