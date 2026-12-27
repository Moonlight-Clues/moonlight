"""Ticket INT9 (MAIN 18). Build moonlight/clingen_validity.json from ClinGen's gene-disease validity file.

    python scripts/build_clingen_validity.py download [--file F]
    python scripts/build_clingen_validity.py build    [--file F] [--out F]
    python scripts/build_clingen_validity.py counts   [--file F] [--pages F] [--proteins F]

Run by hand; the result is committed. Nothing asks ClinGen at image build or while the site runs.

The file (Clingen-Gene-Disease-Summary, CC0 1.0) has one row a curation: a gene, a disease, how ClinGen rates the
evidence that the one causes the other, the mode of inheritance curated, a link to the record and the date it was
classified. A row with a MONDO disease id and one of ClinGen's seven classifications becomes one row here; a row with
any other disease id is left out, since the pages are matched by exact MONDO id.

One pair of gene and disease keeps one row: the most recent record, then, where ClinGen classified the same pair under
two modes of inheritance on the same day, the one with the most evidence, then the file's own order. Which
classifications a page draws is decided in moonlight/clingen_validity.py, not here.

The mode of inheritance is ClinGen's two-letter code in the file. MODES below writes each one out in ClinGen's own
words, from the legend on its gene-validity page. A code that is not in that map stops the build.
A file whose columns or words are not the ones read on 27 Dec 2026 stops the build too.

counts reads a build's own pages.sqlite and proteins.sqlite and prints how many listed pages the file reaches.
"""

import argparse
import collections
import csv
import datetime
import hashlib
import json
import pathlib
import re
import sqlite3
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from moonlight.clingen_validity import DRAWN, EVIDENCE  # noqa: E402

URL = "https://search.clinicalgenome.org/kb/gene-validity/download"
REPORT = "https://search.clinicalgenome.org/kb/gene-validity/"  # every record's own page is under this
DEFAULT_FILE = ROOT / "Clingen-Gene-Disease-Summary.csv"
DEFAULT_OUT = ROOT / "moonlight" / "clingen_validity.json"
BANNER = "CLINGEN GENE DISEASE VALIDITY CURATIONS"
HEAD = ("GENE SYMBOL", "GENE ID (HGNC)", "DISEASE LABEL", "DISEASE ID (MONDO)", "MOI", "SOP", "CLASSIFICATION",
        "ONLINE REPORT", "CLASSIFICATION DATE", "GCEP")
# ClinGen's own classifications, strongest evidence first. EVIDENCE (the module) is this order; DRAWN says which draw.
CLASSIFICATIONS = EVIDENCE
# ClinGen's codes for the mode of inheritance, written out as the legend on its gene-validity page writes them.
# "UD" is "Undetermined": it names no inheritance, so no mode is kept and the page draws no inheritance line.
MODES = {"AD": "Autosomal dominant", "AR": "Autosomal recessive", "XL": "X-linked", "SD": "Semidominant",
         "MT": "Mitochondrial", "UD": None}
SYMBOL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
MONDO = re.compile(r"MONDO:(\d{7})")
PLUS = re.compile(r"\++")


class BuildError(RuntimeError):
    pass


def http_download(url: str, out: pathlib.Path) -> None:
    """The one outside call."""
    subprocess.run(["curl", "-sS", "-f", "-L", "--retry", "5", "-o", str(out), url], check=True)


def file_day(cell: str) -> str:
    """"FILE CREATED: 2026-12-27" -> "2026-12-27"."""
    found = re.fullmatch(r"FILE CREATED:\s*(\d{4})-(\d{2})-(\d{2})", cell.strip())
    if not found:
        raise BuildError(f"The file's date is not written as before: {cell!r}")
    return datetime.date(*(int(part) for part in found.groups())).isoformat()


def when(cell: str) -> datetime.datetime:
    """The classification date, as a moment. ClinGen writes some with a Z and some with none; those are UTC."""
    try:
        found = datetime.datetime.fromisoformat(cell.strip().replace("Z", "+00:00"))
    except ValueError as wrong:
        raise BuildError(f"A classification date is not written as before: {cell!r}") from wrong
    return found if found.tzinfo else found.replace(tzinfo=datetime.timezone.utc)


def curations(text: str):
    """(the file's day, one dict a curation)."""
    lines = [row for row in csv.reader(text.splitlines()) if row]
    if not lines or lines[0][0].strip() != BANNER:
        raise BuildError("This is not ClinGen's gene-disease validity file.")
    head = [n for n, row in enumerate(lines) if tuple(cell.strip() for cell in row[:len(HEAD)]) == HEAD]
    if len(head) != 1:
        raise BuildError(f"Columns missing or written another way: {lines[4] if len(lines) > 4 else lines}")
    rows = [dict(zip(HEAD, row)) for row in lines[head[0] + 1:]
            if row and row[0].strip() and not PLUS.fullmatch(row[0].strip())]
    if not rows:
        raise BuildError("The file holds no curation.")
    return file_day(lines[1][0]), rows


def document(text: str) -> dict:
    day, found = curations(text)
    best = {}
    for place, curation in enumerate(found):
        symbol = curation["GENE SYMBOL"].strip()
        if not SYMBOL.fullmatch(symbol):
            raise BuildError(f"Not a gene symbol: {symbol!r}")
        said = curation["CLASSIFICATION"].strip()
        if said not in CLASSIFICATIONS:
            raise BuildError(f"{symbol}: a classification ClinGen did not use before: {said!r}")
        code = curation["MOI"].strip()
        if code not in MODES:
            raise BuildError(f"{symbol}: a mode of inheritance ClinGen did not use before: {code!r}")
        report = curation["ONLINE REPORT"].strip()
        if not report.startswith(REPORT):
            raise BuildError(f"{symbol}: the record's link is not on ClinGen's own site: {report!r}")
        mondo = MONDO.fullmatch(curation["DISEASE ID (MONDO)"].strip())
        if not mondo:
            continue  # ClinGen names the disease by another id; the pages are matched by exact MONDO id only
        moment = when(curation["CLASSIFICATION DATE"])
        row = {"gene": symbol, "disease_id": f"MONDO_{mondo.group(1)}", "classification": said,
               "mode": MODES[code], "report": report, "date": moment.date().isoformat()}
        key = (symbol, row["disease_id"])
        # the most recent record; then, for two modes classified the same day, the one with the most evidence
        rank = (moment, -CLASSIFICATIONS.index(said), -place)
        if key not in best or rank > best[key][0]:
            best[key] = (rank, row)
    out = [row for _rank, row in best.values()]
    out.sort(key=lambda r: (r["gene"], r["disease_id"]))
    data = text.encode("utf-8")
    return {"ticket": "INT9", "source": "ClinGen Gene-Disease Validity", "url": URL, "licence": "CC0 1.0",
            "file_date": day, "records_in_file": len(found), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(), "rows": out}


def write(found: dict, out: pathlib.Path) -> None:
    """One row a line, so a refresh reads as a short diff."""
    head = json.dumps({k: v for k, v in found.items() if k != "rows"}, ensure_ascii=False, indent=1)
    rows = ",\n".join("  " + json.dumps(r, ensure_ascii=False) for r in found["rows"])
    out.write_text(f'{head[:-2]},\n "rows": [\n{rows}\n ]\n}}\n', encoding="utf-8")


def counts(text: str, pages: pathlib.Path, proteins: pathlib.Path) -> dict:
    _day, found = curations(text)
    rows = document(text)["rows"]
    with sqlite3.connect(f"file:{pages}?mode=ro", uri=True) as con:
        listed = {i for i, in con.execute("select id from page where level = 'listed'")}
        named = {i for i, in con.execute("select id from page")}
    with sqlite3.connect(f"file:{proteins}?mode=ro", uri=True) as con:
        symbols = {s for s, in con.execute("select symbol from protein where level = 'listed'")}
    drawn = [r for r in rows if r["classification"] in DRAWN]
    return {
        "curations in the file": len(found),
        "pairs of one gene and one disease": len(rows),
        "listed protein pages with a gene in the file, any classification":
            len(symbols & {c["GENE SYMBOL"].strip() for c in found}),
        "shown: listed disease pages with a line": len(listed & {r["disease_id"] for r in drawn}),
        "shown: listed protein pages with a line": len(symbols & {r["gene"] for r in drawn if r["disease_id"] in named}),
        "lines on listed disease pages, by classification":
            dict(collections.Counter(r["classification"] for r in drawn if r["disease_id"] in listed)),
        "lines on listed protein pages, by classification":
            dict(collections.Counter(r["classification"] for r in drawn
                                     if r["gene"] in symbols and r["disease_id"] in named)),
        "lines with no mode of inheritance": sum(1 for r in drawn if not r["mode"]),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=("download", "build", "counts"))
    parser.add_argument("--file", type=pathlib.Path, default=DEFAULT_FILE)
    parser.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
    parser.add_argument("--pages", type=pathlib.Path, default=ROOT / "moonlight" / "pages.sqlite")
    parser.add_argument("--proteins", type=pathlib.Path, default=ROOT / "moonlight" / "proteins.sqlite")
    args = parser.parse_args(argv)
    if args.step == "download":
        http_download(URL, args.file)
        return 0
    text = args.file.read_bytes().decode("utf-8")
    if args.step == "build":
        found = document(text)
        write(found, args.out)
        print(f"{len(found['rows'])} rows, file of {found['file_date']}, sha256 {found['sha256']}")
    else:
        print(json.dumps(counts(text, args.pages, args.proteins), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
