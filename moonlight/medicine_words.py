"""Ticket MEDS1. Everyday medicine words: a class, not one chosen medicine.

moonlight/medicine_words.json is UNSIGNED. Kashish has not signed the words.
They are on so a class word can be tried. A class word opens search results
that list the medicines in that class. It never opens one medicine by itself.

The medicines are the WHO ATC/DDD names in that group which match a page we
already have. scripts/build_medicine_words.py reads those pages and writes
the file. A combination name adds each medicine it names. It does not pick one.
"""

import json
import pathlib
import re
from typing import Dict, List, Sequence

from moonlight.disease_index import fold

FILE = pathlib.Path(__file__).resolve().parent / "medicine_words.json"
_AND = re.compile(r"\s+and\s+|\s+with\s+", re.I)


def _read() -> object:
    """The one place the file is read. Tests replace this."""
    return json.loads(FILE.read_text(encoding="utf-8"))


def rows() -> List[dict]:
    """The class rows in the file's order. A bad row raises ValueError."""
    found = _read()
    if not isinstance(found, dict) or found.get("unsigned") is not True or not str(found.get("note") or "").strip():
        raise ValueError("medicine_words.json must be unsigned and must say so in its note.")
    classes = found.get("classes")
    if not isinstance(classes, list):
        raise ValueError("medicine_words.json must hold a list of classes.")
    kept: List[dict] = []
    seen = set()
    for item in classes:
        if not isinstance(item, dict):
            raise ValueError(f"A class row must be an object: {item!r}")
        words, source, medicines = item.get("words"), item.get("source"), item.get("medicines")
        if not isinstance(words, str) or not words.strip() or words != words.strip() or not fold(words):
            raise ValueError(f"A class needs the words a person types: {item!r}")
        if not isinstance(source, str) or not source.strip():
            raise ValueError(f"A class needs a source: {item!r}")
        if not isinstance(medicines, list) or not medicines:
            raise ValueError(f"A class needs at least one medicine: {item!r}")
        ids = []
        clean = []
        for medicine in medicines:
            if not isinstance(medicine, dict):
                raise ValueError(f"A medicine in a class must be an object: {medicine!r}")
            medicine_id = medicine.get("id")
            atc_name = medicine.get("atc_name")
            if not isinstance(medicine_id, str) or not medicine_id.strip():
                raise ValueError(f"A class medicine needs an id: {medicine!r}")
            if not isinstance(atc_name, str) or not atc_name.strip():
                raise ValueError(f"A class medicine needs the ATC name it was matched from: {medicine!r}")
            if medicine_id in ids:
                raise ValueError(f"This medicine is in the class twice: {item!r}")
            ids.append(medicine_id)
            clean.append({"id": medicine_id, "atc": medicine.get("atc") or "", "atc_name": atc_name})
        key = fold(words)
        if key in seen:
            raise ValueError(f"These class words are written twice: {item!r}")
        seen.add(key)
        kept.append({"words": words, "source": source, "medicines": clean})
    return kept


def classes_for_search() -> Dict[str, List[str]]:
    """Folded typed words -> medicine ids, in the file's order."""
    return {fold(row["words"]): [medicine["id"] for medicine in row["medicines"]] for row in rows()}


def medicines_from_atc(substances: Sequence[tuple], name_to_id: Dict[str, str]) -> List[dict]:
    """ATC drug rows (code, name) -> the pages whose names are in those rows.

    A combination name ('levonorgestrel and ethinylestradiol') adds each part
    that is one of our pages. It does not choose one of them.
    """
    found: Dict[str, dict] = {}
    for code, atc_name in substances:
        if not isinstance(atc_name, str) or not atc_name.strip():
            continue
        parts = _AND.split(fold(atc_name))
        for part in parts:
            part = re.sub(r"\([^)]*\)", " ", part)
            key = " ".join(part.replace("-", " ").split())
            medicine_id = name_to_id.get(key)
            if medicine_id and medicine_id not in found:
                found[medicine_id] = {"id": medicine_id, "atc": code, "atc_name": atc_name.strip()}
    return sorted(found.values(), key=lambda row: (row["atc_name"].casefold(), row["id"]))
