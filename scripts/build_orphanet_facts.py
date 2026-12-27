"""Ticket INT8 (MAIN 18). Build moonlight/orphanet_facts.json from three Orphadata Science files.

    python scripts/build_orphanet_facts.py download [--folder D]
    python scripts/build_orphanet_facts.py build    [--folder D] [--out F]
    python scripts/build_orphanet_facts.py counts   [--folder D] [--pages F]

Run by hand; the result is committed. Nothing asks Orphanet at image build or while the site runs.

The files (CC BY 4.0): en_product1 (cross-references), en_product9_prev (prevalence), en_product9_ages (age of onset and
inheritance). The json has one row an Orphanet entry with a fact: the disease page ids it belongs to, its Orphanet page,
its point prevalence records for "Worldwide" and "Europe" with the file's ExpertValidation mark, and its ages of onset
and types of inheritance in the file's order. Which of these a page draws is decided in moonlight/orphanet_facts.py, not
here.

Page ids: Orphanet_<OrphaCode>, and MONDO_<seven digits> where the entry's own cross-reference to MONDO is marked "E"
(exact). The file writes some MONDO numbers without their leading zeros; they are put back. A MONDO id that two entries
both call exact goes to neither. An entry Orphanet marks as not active is left out.

A file whose columns or words are not the ones read on 27 Dec 2026 stops the build.

counts reads a build's own pages.sqlite and prints how many listed disease pages get a line, and how many would with the
expert mark ignored.
"""

import argparse
import collections
import hashlib
import json
import pathlib
import re
import sqlite3
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from moonlight import orphanet_facts  # noqa: E402

BASE = "https://www.orphadata.com/data/xml/"
FILES = ("en_product1.xml", "en_product9_prev.xml", "en_product9_ages.xml")
DEFAULT_FOLDER = ROOT / "orphadata"
DEFAULT_OUT = ROOT / "moonlight" / "orphanet_facts.json"
PAGE = "https://www.orpha.net/consor/cgi-bin/OC_Exp.php?lng=en&Expert={code}"  # the file's own ExpertLink
EXACT = "E (Exact mapping: the two concepts are equivalent)"
RELATIONS = frozenset({
    EXACT,
    "NTBT (ORPHAcode is narrower than the targeted code used to represent it)",
    "BTNT (ORPHAcode is broader than the targeted code used to represent it)",
    "BTNT/E (ORPHA code's Broader Term maps to a Narrower Term because of an Exact mapping with a synonym in the "
    "target terminology)",
    "ND (not yet decided/unable to decide: the alignment cannot be qualified by any of the existing labels)",
})
# Every child the three files had on 27 Dec 2026 at each level read here. A new one stops the build.
DISORDER = {
    "en_product1.xml": frozenset((
        "Name Active SynonymList DisorderAttributeList DisorderSummaryInformationAssociationList DisorderType "
        "DisorderExternalReferenceSourceAssociationList DisorderDisorderAssociationList OrphaCode DisorderGroup "
        "ExpertLinkList TextAutoList ReasonForInactivity").split()),
    "en_product9_prev.xml": frozenset(
        "Name DisorderType DisorderPrevalenceAssociationList OrphaCode DisorderGroup ExpertLinkList".split()),
    "en_product9_ages.xml": frozenset((
        "Name DisorderAverageAgeOfOnsetAssociationList DisorderType DisorderTypeOfInheritanceAssociationList "
        "OrphaCode DisorderGroup ExpertLinkList").split()),
}
REFERENCE = frozenset((
    "DisorderMappingProximityRelationship DisorderMappingICDSpecificityRelationship DisorderMappingICDRefExtCode "
    "DisorderMappingICDRefUrl DisorderMappingICD11RefUri Reference ExternalReferenceSource").split())
PREVALENCE = frozenset((
    "Country PrevalenceType AverageValue CaseNumber FamilyNumber OrphanetCalculation ExpertValidation "
    "PrevalenceExternalReferenceSourceAssociationList PrevalenceClass PrevalenceContinent").split())
TYPES = frozenset(("Point prevalence", "Prevalence at birth", "Lifetime Prevalence", "Annual incidence", "Case(s)",
                   "Family(ies)"))
CLASSES = frozenset((">1 / 1000", "6-9 / 10 000", "1-5 / 10 000", "1-9 / 100 000", "1-9 / 1 000 000",
                     "<1 / 1 000 000", "Unknown", "Not yet documented"))
AGES = frozenset(("Antenatal", "Neonatal", "Infancy", "Childhood", "Adolescent", "Adult", "Elderly", "All ages",
                  "No data available", "Not yet documented"))
WAYS = frozenset(("Autosomal dominant", "Autosomal recessive", "X-linked dominant", "X-linked recessive", "Y-linked",
                  "Mitochondrial inheritance", "Semi-dominant", "Oligogenic", "Multigenic/multifactorial",
                  "Not applicable", "Unknown", "No data available", "Not yet documented"))


class BuildError(RuntimeError):
    pass


def http_download(url: str, out: pathlib.Path) -> None:
    """The one outside call."""
    subprocess.run(["curl", "-sS", "-f", "-L", "--retry", "5", "-o", str(out), url], check=True)


def read(name: str, data: bytes):
    """(the file's own date and version, one (code, element) a disorder)."""
    try:
        root = ET.fromstring(data)
    except ET.ParseError as error:
        raise BuildError(f"{name} is not XML: {error}") from None
    listed = root.find("DisorderList")
    stamp = re.match(r"(\d{4}-\d{2}-\d{2}) ", root.get("date", ""))
    if root.tag != "NJDBOR" or listed is None or not stamp or not root.get("version"):
        raise BuildError(f"{name} is not an Orphadata file as read before.")
    found, seen = [], set()
    for disorder in listed:
        unknown = {child.tag for child in disorder} - DISORDER[name]
        code = (disorder.findtext("OrphaCode") or "").strip()
        if disorder.tag != "Disorder" or unknown or not code.isdigit() or code in seen:
            raise BuildError(f"{name}: not a disorder as read before: {code!r} {sorted(unknown)}")
        seen.add(code)
        found.append((code, disorder))
    if not found or len(found) != int(listed.get("count", "-1")):
        raise BuildError(f"{name}: the list is not the length it says.")
    return {"date": stamp.group(1), "version": root.get("version"), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}, found


def _known(element, known, where: str):
    unknown = {child.tag for child in element} - known
    if unknown:
        raise BuildError(f"{where}: a column not read before: {sorted(unknown)}")
    return element


def _word(element, path: str, known, where: str) -> str:
    said = (element.findtext(path) or "").strip()
    if said not in known:
        raise BuildError(f"{where}: {path} is not a word read before: {said!r}")
    return said


def cross_references(found):
    """(the active codes, {code: [exact MONDO ids]}); a MONDO id two entries call exact is in neither's list."""
    active, exact, claimed = [], collections.defaultdict(list), collections.Counter()
    for code, disorder in found:
        if _word(disorder, "Active", {"true", "false"}, code) != "true":
            continue
        active.append(code)
        for ref in disorder.iterfind("DisorderExternalReferenceSourceAssociationList/*"):
            _known(ref, REFERENCE, code)
            relation = _word(ref, "DisorderMappingProximityRelationship/Name", RELATIONS, code)
            if ref.findtext("ExternalReferenceSource/Source") != "MONDO" or relation != EXACT:
                continue
            number = (ref.findtext("Reference") or "").strip()
            if not re.fullmatch(r"\d{1,7}", number):
                raise BuildError(f"{code}: not a MONDO number: {number!r}")
            mondo = f"MONDO_{int(number):07d}"
            if mondo not in exact[code]:
                exact[code].append(mondo)
                claimed[mondo] += 1
    return active, {code: [m for m in ids if claimed[m] == 1] for code, ids in exact.items()}


def point_prevalence(found):
    """{code: [[place, class, expert validated]]} for "Point prevalence" records for Worldwide and Europe."""
    out = {}
    for code, disorder in found:
        records = []
        for record in disorder.iterfind("DisorderPrevalenceAssociationList/*/Prevalence"):
            _known(record, PREVALENCE, code)
            kind = _word(record, "PrevalenceType/Name", TYPES, code)
            mark = _word(record, "ExpertValidation", {"", "true", "false"}, code)
            if kind != "Point prevalence":
                continue
            place = (record.findtext("PrevalenceContinent/Name") or "").strip()
            if place not in ("Worldwide", "Europe"):
                continue
            if record.find("PrevalenceClass") is None:
                continue
            records.append([place, _word(record, "PrevalenceClass/Name", CLASSES, code), mark == "true"])
        if len({(place, mark) for place, _said, mark in records}) != len(records):
            raise BuildError(f"{code}: two point prevalence records for one place")
        records.sort(key=lambda r: (r[0] != "Worldwide", not r[2]))
        if records:
            out[code] = records
    return out


def onset_and_inheritance(found):
    """({code: ages}, {code: ways}), each in the file's own order."""
    ages, ways = {}, {}
    for code, disorder in found:
        for out, path, name, known in (
                (ages, "DisorderAverageAgeOfOnsetAssociationList/*", "AverageAgeOfOnset/Name", AGES),
                (ways, "DisorderTypeOfInheritanceAssociationList/*", "TypeOfInheritance/Name", WAYS)):
            said = [_word(one, name, known, code) for one in disorder.iterfind(path)]
            if said:
                out[code] = list(dict.fromkeys(said))
    return ages, ways


def document(files: dict) -> dict:
    """files: {file name: its bytes}."""
    stamps, lists = {}, {}
    for name in FILES:
        stamps[name], lists[name] = read(name, files[name])
    days = {s["date"] for s in stamps.values()}
    if len(days) != 1:
        raise BuildError(f"The three files are not of one date: {sorted(days)}")
    active, exact = cross_references(lists[FILES[0]])
    prevalence = point_prevalence(lists[FILES[1]])
    ages, ways = onset_and_inheritance(lists[FILES[2]])
    rows = []
    for code in sorted(active, key=int):
        facts = {"prevalence": prevalence.get(code, []), "ages": ages.get(code, []), "inheritance": ways.get(code, [])}
        if any(facts.values()):
            rows.append({"ids": [f"Orphanet_{code}", *sorted(exact.get(code, []))], "page": PAGE.format(code=code),
                         **facts})
    return {"ticket": "INT8", "source": "Orphadata Science (Orphanet)", "url": BASE, "licence": "CC BY 4.0",
            "data_date": days.pop(), "files": stamps, "rows": rows}


def write(found: dict, out: pathlib.Path) -> None:
    """One row a line, so a refresh reads as a short diff."""
    head = json.dumps({k: v for k, v in found.items() if k != "rows"}, ensure_ascii=False, indent=1)
    rows = ",\n".join("  " + json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in found["rows"])
    out.write_text(f'{head[:-2]},\n "rows": [\n{rows}\n ]\n}}\n', encoding="utf-8")


def counts(found: dict, pages: pathlib.Path) -> dict:
    with sqlite3.connect(f"file:{pages}?mode=ro", uri=True) as con:
        listed = [i for i, in con.execute("select id from page where level = 'listed'")]
    by_id = {i: row for row in found["rows"] for i in row["ids"]}
    reached = [by_id[i] for i in listed if i in by_id]
    lines = [orphanet_facts.lines_of(row) for row in reached]
    unmarked = [orphanet_facts.lines_of(dict(row, prevalence=[[p, c, True] for p, c, _mark in row["prevalence"]]))
                for row in reached]

    def tally(drawn):
        has = [tuple(k for k, _line in one) for one in drawn]
        return {
            "pages with the group": sum(1 for h in has if h),
            **{name: sum(1 for h in has if name in h) for name in ("common", "starts", "inherited")},
            "pages with all three": sum(1 for h in has if len(h) == 3),
            "pages with one": sum(1 for h in has if len(h) == 1),
        }

    return {
        "listed disease pages": len(listed),
        "listed pages Orphanet's ids reach": len(reached),
        "as drawn (How common: expert validated records only)": tally(lines),
        "if the expert mark were ignored": tally(unmarked),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=("download", "build", "counts"))
    parser.add_argument("--folder", type=pathlib.Path, default=DEFAULT_FOLDER)
    parser.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
    parser.add_argument("--pages", type=pathlib.Path, default=ROOT / "moonlight" / "pages.sqlite")
    args = parser.parse_args(argv)
    if args.step == "download":
        args.folder.mkdir(parents=True, exist_ok=True)
        for name in FILES:
            http_download(BASE + name, args.folder / name)
        return 0
    found = document({name: (args.folder / name).read_bytes() for name in FILES})
    if args.step == "build":
        write(found, args.out)
        print(f"{len(found['rows'])} rows, data of {found['data_date']}")
        for name, stamp in found["files"].items():
            print(f"{name}: version {stamp['version']}, sha256 {stamp['sha256']}")
    else:
        print(json.dumps(counts(found, args.pages), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
