"""Ticket MEDS1. Brand names drafted from openFDA label brand_name fields.

The file is UNSIGNED: Kashish has not signed the words. They are on so a
brand can be found. Search uses a brand as a hidden name of the one medicine
the label's substance names. A brand whose labels name two active substances
(a combination) is left out and listed. Nothing here is typed from memory:
scripts/build_brand_names.py reads the brand_name field and writes the file.
"""

import json
import pathlib
import re
from typing import Dict, Iterable, List, Sequence

from moonlight.disease_index import fold

FILE = pathlib.Path(__file__).resolve().parent / "brand_names.json"

# Words that are part of a salt or a dose, not a second medicine. Used only to
# tell "metformin hydrochloride" from "sitagliptin and metformin".
SALT_WORDS = frozenset("""
acetate anhydrous axetil benzoate besilate besylate bicarbonate bitartrate
bromide calcium camsylate capsule capsules carbonate chloride cilexetil citrate
cream dihydrochloride dihydrate dipropionate disodium edisylate er estolate
ethylsuccinate extended fumarate furoate gluconate hemihydrate hexahydrate
hcl hyclate hydrobromide hydrochloride hydroxide iodide injection lactate
magnesium maleate medoxomil meglumine mesilate mesylate mg ml monohydrate
nitrate nitrite ointment oral oxide palmitate pentahydrate phosphate pivalate
pivoxil potassium propionate release salicylate sesquihydrate sodium solution
bisulfate bisulphate stearate succinate sulfate sulphate suspension syrup tablet tablets tartrate
tetrahydrate trihydrate tromethamine valerate xr
""".split())

_AND = re.compile(r"\s+and\s+|\s*/\s*", re.I)


def _read() -> object:
    """The one place the file is read. Tests replace this."""
    return json.loads(FILE.read_text(encoding="utf-8"))


def _rows(kind: str) -> List[dict]:
    found = _read()
    if not isinstance(found, dict) or found.get("unsigned") is not True or not str(found.get("source") or "").strip():
        raise ValueError("brand_names.json must be unsigned and must name its openFDA source.")
    rows = found.get(kind)
    if not isinstance(rows, list):
        raise ValueError(f"brand_names.json must list {kind}.")
    return rows


def pairs() -> List[tuple]:
    """(brand, medicine id) for brands that name one medicine."""
    kept = []
    seen = set()
    for item in _rows("brands"):
        if not isinstance(item, dict):
            raise ValueError(f"A brand row must be an object: {item!r}")
        brand, medicine_id = item.get("brand"), item.get("medicine_id")
        if not isinstance(brand, str) or not brand.strip() or brand != brand.strip():
            raise ValueError(f"A brand needs its openFDA brand_name: {item!r}")
        if not isinstance(medicine_id, str) or not medicine_id.strip():
            raise ValueError(f"A brand needs one medicine id: {item!r}")
        key = fold(brand)
        if key in seen:
            raise ValueError(f"This brand is written twice: {item!r}")
        seen.add(key)
        kept.append((brand, medicine_id))
    return kept


def left_out() -> List[dict]:
    """Brands the draft did not keep, each with a reason."""
    rows = []
    for item in _rows("left_out"):
        if not isinstance(item, dict) or not str(item.get("brand") or "").strip() or not str(item.get("reason") or "").strip():
            raise ValueError(f"A left-out brand needs a brand and a reason: {item!r}")
        rows.append(item)
    return rows


def core_of(text: str) -> str:
    """The substance with salt and dose words taken off: 'metformin hydrochloride' -> 'metformin'."""
    words = [word for word in fold(text).replace("-", " ").split() if word not in SALT_WORDS and not word.isdigit()]
    return " ".join(words)


def substances_of(openfda: dict) -> List[str]:
    """Active substances as the label lists them. substance_name when it is there, otherwise the generic name split on 'and'."""
    names = openfda.get("substance_name") or []
    if not isinstance(names, list) or not any(isinstance(name, str) and name.strip() for name in names):
        generic = openfda.get("generic_name") or []
        if isinstance(generic, str):
            generic = [generic]
        text = " ".join(part for part in generic if isinstance(part, str))
        names = _AND.split(text) if text.strip() else []
    split = []
    for name in names:
        if not isinstance(name, str) or not name.strip():
            continue
        parts = [part.strip() for part in name.split(",")] if "," in name else [name.strip()]
        split.extend(part for part in parts if part)
    return split


def _cores(openfda: dict) -> List[str]:
    return [core for core in (core_of(name) for name in substances_of(openfda)) if core]


def _brand_strings(openfda: dict) -> List[str]:
    brands = openfda.get("brand_name") or []
    if isinstance(brands, str):
        brands = [brands]
    return [brand.strip() for brand in brands if isinstance(brand, str) and brand.strip()]


def _restatement(brand: str, cores: Sequence[str], generics: Sequence[str]) -> bool:
    """True when the brand field is the generic written again, not a nickname."""
    folded = fold(brand)
    brand_core = core_of(brand)
    if folded in cores or brand_core in cores:
        return True
    for generic in generics:
        if folded == fold(generic) or brand_core == core_of(generic):
            return True
    return False


def decide(openfda_rows: Iterable[dict], name_to_id: Dict[str, str]) -> dict:
    """Sort label openfda objects into one-medicine brands and brands left out.

    A brand whose labels name two different substances is left out. A brand
    that is only the generic name written again is not kept as a nickname.
    The medicine id comes from name_to_id (our own page names), never from a
    remembered brand.
    """
    grouped: Dict[str, List[dict]] = {}
    display: Dict[str, str] = {}
    for openfda in openfda_rows:
        if not isinstance(openfda, dict):
            continue
        product = " ".join(openfda.get("product_type") or []) if isinstance(openfda.get("product_type"), list) else str(openfda.get("product_type") or "")
        if "veterinary" in product.casefold():
            continue
        for brand in _brand_strings(openfda):
            key = fold(brand)
            grouped.setdefault(key, []).append(openfda)
            current = display.get(key, "")
            if not current or (current.isupper() and not brand.isupper()):
                display[key] = brand
    brands, left, skipped = [], [], []
    for key, rows in grouped.items():
        cores, generics = [], []
        for openfda in rows:
            for core in _cores(openfda):
                if core not in cores:
                    cores.append(core)
            for generic in openfda.get("generic_name") or []:
                if isinstance(generic, str) and generic.strip() and generic not in generics:
                    generics.append(generic.strip())
        shown = display[key]
        medicine_ids = [name_to_id[core] for core in cores if core in name_to_id]
        if len(cores) >= 2:
            left.append({"brand": shown, "reason": "shared by more than one active substance",
                         "substances": cores, "medicine_ids": medicine_ids,
                         "generic_name": generics[:4]})
            continue
        if len(cores) == 0 or cores[0] not in name_to_id:
            left.append({"brand": shown, "reason": "the substance is not a medicine page we have",
                         "substances": cores, "medicine_ids": [], "generic_name": generics[:4]})
            continue
        if _restatement(shown, cores, generics):
            skipped.append({"brand": shown, "reason": "the brand field repeats the generic name",
                            "medicine_id": name_to_id[cores[0]]})
            continue
        brands.append({"brand": shown, "medicine_id": name_to_id[cores[0]], "substance": cores[0],
                       "generic_name": generics[0] if generics else cores[0]})
    brands.sort(key=lambda row: fold(row["brand"]))
    left.sort(key=lambda row: fold(row["brand"]))
    return {"brands": brands, "left_out": left, "skipped_generic": skipped}


def name_index() -> Dict[str, str]:
    """Folded medicine name -> page id, from our address file and the spelling list.

    A slug is the page's own name. An everyday-word or spelling row fills a
    name the slug does not already use. The first writer wins, so a slug is
    not replaced.
    """
    from moonlight import everyday_words, list_spellings
    index: Dict[str, str] = {}

    def add(name: str, medicine_id: str) -> None:
        key = fold(name).replace("-", " ")
        if key and medicine_id:
            index.setdefault(key, medicine_id)

    addresses = json.loads((pathlib.Path(__file__).resolve().parent / "medicine_addresses.json").read_text(encoding="utf-8"))
    for medicine_id, slug in addresses["slugs"].items():
        add(slug.replace("-", " "), medicine_id)
    names = json.loads((pathlib.Path(__file__).resolve().parent / "names.json").read_text(encoding="utf-8"))
    for medicine_id, name in names.items():
        if isinstance(name, str):
            add(name, medicine_id)
    for row in everyday_words.rows(proteins_on=False):
        if row.kind == "medicine":
            add(row.typed, row.page_id)
    for other, medicine_id, _slug in list_spellings.pairs():
        add(other, medicine_id)
    return index
