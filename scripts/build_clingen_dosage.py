"""Ticket INT6 (MAIN 18). Build moonlight/clingen_dosage.json from ClinGen's daily gene dosage file.

    python scripts/build_clingen_dosage.py download [--file F]
    python scripts/build_clingen_dosage.py build    [--file F] [--out F]
    python scripts/build_clingen_dosage.py counts   [--file F] [--pages F] [--proteins F]

Run by hand; the result is committed. Nothing asks ClinGen at image build or while the site runs.

The file (ClinGen_gene_curation_list_GRCh38.tsv, CC0 1.0) has one row a gene, with a score and a disease id for losing
one copy (haploinsufficiency) and another pair for gaining one (triplosensitivity). Each pair with a MONDO id and one of
ClinGen's six scores becomes one row here. A pair with no disease id, an OMIM id, "Not yet evaluated" or any other score
(VCAN's -1) is left out: ClinGen names no disease there, or gives no ruling. Each row also keeps the gene's chromosome, from the file's Genomic Location. Which scores a page shows is decided in
moonlight/clingen_dosage.py, not here. A file whose columns or words are not the ones read on 26 Dec 2026 stops the build.

counts reads a build's own pages.sqlite and proteins.sqlite and prints how many listed pages the file reaches, counted
the way the INT6S study counted them (any score) and the way the site shows them.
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

from moonlight.clingen_dosage import SHOWN  # noqa: E402

URL = "https://ftp.clinicalgenome.org/ClinGen_gene_curation_list_GRCh38.tsv"
REPORT = "https://search.clinicalgenome.org/kb/gene-dosage/{symbol}"  # ClinGen's own page for the gene, by symbol
DEFAULT_FILE = ROOT / "ClinGen_gene_curation_list_GRCh38.tsv"
DEFAULT_OUT = ROOT / "moonlight" / "clingen_dosage.json"
KINDS = (("loss", "Haploinsufficiency"), ("gain", "Triplosensitivity"))
# ClinGen's six scores and its own words for each. The words are copied from the file; this only checks them.
WORDING = {
    0: "No evidence available",
    1: "Little evidence for dosage pathogenicity",
    2: "Some evidence for dosage pathogenicity",
    3: "Sufficient evidence for dosage pathogenicity",
    30: "Gene associated with autosomal recessive phenotype",
    40: "Dosage sensitivity unlikely",
}
SYMBOL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
MONDO = re.compile(r"MONDO:(\d{7})")
PLACE = re.compile(r"chr(\d{1,2}|X|Y):(\d+)-(\d+)")
# The two ends of X (GRCh38) that Y carries too. A male has two copies of a gene there, so the page's X sentence would be
# untrue. ClinGen scores no gene there 3 or 2 today; if one comes, the build stops and a person decides.
SHARED_WITH_Y = ((10001, 2781479), (155701383, 156030895))
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


class BuildError(RuntimeError):
    pass


def http_download(url: str, out: pathlib.Path) -> None:
    """The one outside call."""
    subprocess.run(["curl", "-sS", "-f", "-L", "--retry", "5", "-o", str(out), url], check=True)


def file_day(line: str) -> str:
    """"#26 Dec,2026" -> "2026-12-26"."""
    found = re.fullmatch(r"#(\d{1,2}) ([A-Z][a-z]{2})[a-z]*,\s?(\d{4})", line.strip())
    if not found or found.group(2) not in MONTHS:
        raise BuildError(f"The file's date is not written as before: {line!r}")
    return datetime.date(int(found.group(3)), MONTHS.index(found.group(2)) + 1, int(found.group(1))).isoformat()


def genes(text: str):
    """(the file's day, one dict a gene)."""
    lines = text.splitlines()
    head = [n for n, line in enumerate(lines) if line.startswith("#Gene Symbol\t")]
    if len(head) != 1 or not lines[0].startswith("#ClinGen Gene Curation"):
        raise BuildError("This is not ClinGen's gene curation file.")
    rows = list(csv.DictReader([lines[head[0]][1:], *lines[head[0] + 1:]], delimiter="\t", quoting=csv.QUOTE_NONE))
    needed = {"Gene Symbol", "Genomic Location"} | {
        f"{name} {column}" for _kind, name in KINDS for column in ("Score", "Description", "Disease ID")}
    if not rows or needed - set(rows[0]):
        raise BuildError(f"Columns missing: {sorted(needed - set(rows[0] if rows else ()))}")
    return file_day(lines[1]), rows


def chromosome(gene: dict) -> str:
    symbol, place = gene["Gene Symbol"].strip(), PLACE.fullmatch(gene["Genomic Location"].strip())
    if not place:
        raise BuildError(f"{symbol}: no chromosome in {gene['Genomic Location']!r}")
    start, end = int(place.group(2)), int(place.group(3))
    shown = any(gene[f"{name} Score"].strip() in {str(s) for s in SHOWN} for _kind, name in KINDS)
    if place.group(1) == "X" and shown and any(start <= last and end >= first for first, last in SHARED_WITH_Y):
        raise BuildError(f"{symbol} is on the part of X that Y carries too: the X sentence would be untrue")
    return place.group(1)


def document(text: str) -> dict:
    day, found = genes(text)
    out = []
    for gene in found:
        symbol = gene["Gene Symbol"].strip()
        if not SYMBOL.fullmatch(symbol):
            raise BuildError(f"Not a gene symbol: {symbol!r}")
        for kind, name in KINDS:
            score, words = gene[f"{name} Score"].strip(), (gene[f"{name} Description"] or "").strip()
            mondo = MONDO.fullmatch((gene[f"{name} Disease ID"] or "").strip())
            if not mondo or not score.isdigit():
                continue
            if WORDING.get(int(score)) != words:
                raise BuildError(f"{symbol}: score {score} with the words {words!r}")
            out.append({"gene": symbol, "chromosome": chromosome(gene), "disease_id": f"MONDO_{mondo.group(1)}", "kind": kind,
                        "score": int(score), "wording": words, "report": REPORT.format(symbol=symbol)})
    out.sort(key=lambda r: (r["gene"], r["kind"] != "loss"))
    if len({(r["gene"], r["kind"]) for r in out}) != len(out):
        raise BuildError("A gene is in the file twice.")
    data = text.encode("utf-8")
    return {"ticket": "INT6", "source": "ClinGen Dosage Sensitivity", "url": URL, "licence": "CC0 1.0",
            "file_date": day, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "rows": out}


def write(found: dict, out: pathlib.Path) -> None:
    """One row a line, so a refresh reads as a short diff."""
    head = json.dumps({k: v for k, v in found.items() if k != "rows"}, ensure_ascii=False, indent=1)
    rows = ",\n".join("  " + json.dumps(r, ensure_ascii=False) for r in found["rows"])
    out.write_text(f'{head[:-2]},\n "rows": [\n{rows}\n ]\n}}\n', encoding="utf-8")


def counts(text: str, pages: pathlib.Path, proteins: pathlib.Path) -> dict:
    _day, found = genes(text)
    rows = document(text)["rows"]
    with sqlite3.connect(f"file:{pages}?mode=ro", uri=True) as con:
        listed = {i for i, in con.execute("select id from page where level = 'listed'")}
        named = {i for i, in con.execute("select id from page")}
    with sqlite3.connect(f"file:{proteins}?mode=ro", uri=True) as con:
        symbols = {s for s, in con.execute("select symbol from protein where level = 'listed'")}
    drawn = [r for r in rows if r["score"] in SHOWN]
    scored = {g["Gene Symbol"].strip() for g in found
              if any(g[f"{name} Score"].strip() in {str(s) for s in SHOWN} for _kind, name in KINDS)}
    return {
        "genes in the file": len(found),
        "INT6S: listed disease pages ClinGen names, any score": len(listed & {r["disease_id"] for r in rows}),
        "INT6S: listed protein pages with a gene in the file, any score":
            len(symbols & {g["Gene Symbol"].strip() for g in found}),
        "shown: listed disease pages with a line (score 3 or 2)": len(listed & {r["disease_id"] for r in drawn}),
        "shown: listed protein pages with a line": len(symbols & {r["gene"] for r in drawn if r["disease_id"] in named}),
        "listed protein pages scored 3 or 2 with no named disease page, so no line":
            sorted((symbols & scored) - {r["gene"] for r in drawn if r["disease_id"] in named}),
        "lines on listed disease pages, by score":
            dict(collections.Counter(r["score"] for r in drawn if r["disease_id"] in listed)),
        "lines on listed protein pages, by score":
            dict(collections.Counter(r["score"] for r in drawn if r["gene"] in symbols and r["disease_id"] in named)),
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
