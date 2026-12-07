"""Ticket MEDS1. Draft moonlight/medicine_words.json from the WHO ATC/DDD index.

Each class word is paired with ATC groups. The script reads those pages, checks
the heading, and keeps every 5th-level name that matches a medicine page we
already have. A combination name adds each matched medicine. It does not pick one.

    python scripts/build_medicine_words.py
"""
import json
import pathlib
import re
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from moonlight import brand_names, medicine_words  # noqa: E402

GAP = 0.35
OUT = ROOT / "moonlight" / "medicine_words.json"
BASE = "https://atcddd.fhi.no/atc_ddd_index/?code={code}&showdescription=no"
# words, and the ATC groups whose heading must contain this text (checked on the page, not assumed).
CLASSES = (
    ("statins", (("C10AA", "hmg coa reductase inhibitors"),)),
    ("antibiotics", (("J01", "antibacterials for systemic use"),)),
    ("the pill", (("G03A", "hormonal contraceptives for systemic use"),)),
    ("birth control", (("G03A", "hormonal contraceptives for systemic use"),)),
    ("blood thinner", (("B01A", "antithrombotic agents"),)),
    ("water pill", (("C03", "diuretics"),)),
    ("painkiller", (("N02", "analgesics"),)),
    ("antacid", (("A02A", "antacids"),)),
    ("iron tablets", (("B03A", "iron preparations"),)),
    ("inhaler", (("R03", "drugs for obstructive airway diseases"),)),
    ("antidepressant", (("N06A", "antidepressants"),)),
    ("blood pressure medicine", (
        ("C02", "antihypertensives"),
        ("C07", "beta blocking agents"),
        ("C08", "calcium channel blockers"),
        ("C09", "agents acting on the renin-angiotensin system"),
    )),
    ("steroid", (("H02AB", "glucocorticoids"),)),
    ("vitamin D", (("A11CC", "vitamin d and analogues"),)),
    ("vitamin C", (("A11GA", "ascorbic acid"),)),
)
ROW = re.compile(r"<td>\s*([A-Za-z0-9]+)&nbsp;</td><td><a[^>]*>([^<]+)</a>", re.I)
# Parent groups are not table rows. They are written "J01A <b><a>TETRACYCLINES</a></b>".
GROUP = re.compile(r"([A-Za-z0-9]+)\s*<b><a[^>]*>([^<]+)</a></b>", re.I)


def page(code: str) -> str:
    request = urllib.request.Request(BASE.format(code=code), headers={"User-Agent": "Moonlight-MEDS1-draft/1.0"})
    with urllib.request.urlopen(request, timeout=60) as answer:
        return answer.read().decode("utf-8", "replace")


def heading_of(html: str, code: str) -> str:
    """The group's own heading: the bold link written right after its code."""
    found = re.search(re.escape(code) + r"\s*<b><a[^>]*>([^<]+)</a></b>", html)
    return found.group(1).strip() if found else ""


def drugs_under(code: str, cache: dict, walking: set = None) -> list:
    """5th-level (code, name) rows under this ATC code. Shorter codes are walked."""
    if code in cache:
        return cache[code]
    walking = set() if walking is None else walking
    if code in walking:
        return []
    walking.add(code)
    time.sleep(GAP)
    html = page(code)
    rows = [(found.group(1), found.group(2).strip()) for found in list(ROW.finditer(html)) + list(GROUP.finditer(html))]
    drugs = []
    seen = set()
    for child, name in rows:
        if not child.startswith(code) or len(child) <= len(code):
            continue
        if child in seen or child.upper() == "ATC" or child == code:
            continue
        seen.add(child)
        if len(child) >= 7:
            drugs.append((child, name))
        else:
            drugs.extend(drugs_under(child, cache, walking))
    cache[code] = drugs
    return drugs


def main() -> int:
    cache: dict = {}
    headings = {}
    index = brand_names.name_index()
    classes = []
    for words, groups in CLASSES:
        substances = []
        sources = []
        for code, expect in groups:
            if code not in headings:
                time.sleep(GAP)
                html = page(code)
                found = heading_of(html, code)
                headings[code] = found
                if expect not in found.casefold():
                    print(f"{code}: heading {found!r} does not contain {expect!r}", file=sys.stderr)
                    return 1
                print(f"{code}: {found}", flush=True)
            for drug in drugs_under(code, cache):
                if drug not in substances:
                    substances.append(drug)
            sources.append(f"{code} {headings[code]} ({BASE.format(code=code)})")
        medicines = medicine_words.medicines_from_atc(substances, index)
        if not medicines:
            print(f"{words}: no medicine page matched", file=sys.stderr)
            return 1
        classes.append({
            "words": words,
            "source": (
                "UNSIGNED draft. WHO ATC/DDD index, Norwegian Institute of Public Health "
                "(WHO Collaborating Centre for Drug Statistics Methodology), read 2026-12-06. "
                + "; ".join(sources)
                + ". Each medicine is an ATC name from those pages that matches a Moonlight page by name. "
                "A class word lists them. It does not open one."
            ),
            "medicines": medicines,
        })
        print(f"{words}: {len(medicines)} medicines", flush=True)
    body = {
        "unsigned": True,
        "note": (
            "UNSIGNED. Kashish has not signed these words. They are on so a class word can be tried. "
            "A class word lists the medicines. It never opens one medicine by itself."
        ),
        "classes": classes,
    }
    OUT.write_text(json.dumps(body, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {len(classes)} class rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
