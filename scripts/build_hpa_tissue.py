"""Ticket INT10 (MAIN 18). Build moonlight/hpa_tissue.json from the Human Protein Atlas's own RNA tissue file.

    python scripts/build_hpa_tissue.py download [--file F]
    python scripts/build_hpa_tissue.py build    [--file F] [--out F] [--version V]
    python scripts/build_hpa_tissue.py counts   [--file F] [--proteins F]

Run by hand; the result is committed. Nothing asks the Atlas at image build or while the site runs.

The file is rna_tissue_hpa.tsv.zip (CC BY 4.0), the Atlas's own RNA data, read as downloaded. Never
rna_tissue_consensus.tsv.zip: that blends in another project's data under different terms.

It holds one row a gene and tissue, with the Atlas's TPM, pTPM and nTPM. Only nTPM is kept, the figure the Atlas
normalises across its tissues. Each gene becomes one row here, with the FIVE tissues of its highest nTPM, highest
first, and the Atlas's own name for each; a tie keeps the tissue whose name comes first, so a rebuild reads the same.

Five is all a page can use: moonlight/hpa_tissue.py lists at most the five highest at or above 1 nTPM, and the only
other figure it reads is the second highest, for "found mostly in". The whole file is 40 tissues a gene, 15.7 MB as
JSON, which the repository does not need; a later ticket that wants more rebuilds from the same download.

A file whose columns, gene ids or tissue count are not the ones read on 27 Dec 2026 stops the build.

counts reads a build's own proteins.sqlite and prints how many listed protein pages the file reaches.
"""

import argparse
import collections
import csv
import hashlib
import io
import json
import pathlib
import re
import sqlite3
import subprocess
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from moonlight.hpa_tissue import SHOWN, level  # noqa: E402

URL = "https://www.proteinatlas.org/download/tsv/rna_tissue_hpa.tsv.zip"
PAGE = "https://www.proteinatlas.org/{gene}-{name}"  # the Atlas's own page for the gene
DEFAULT_FILE = ROOT / "rna_tissue_hpa.tsv.zip"
DEFAULT_OUT = ROOT / "moonlight" / "hpa_tissue.json"
INSIDE = "rna_tissue_hpa.tsv"
HEAD = ("Gene", "Gene name", "Tissue", "TPM", "pTPM", "nTPM")
TISSUES = 40  # every gene in the file of 27 Dec 2026 has a row for each of the Atlas's 40 tissues
# The version the Atlas's download page gave on 27 Dec 2026. The file itself names no version.
VERSION = "26.0"
ENSEMBL = re.compile(r"ENSG\d{11}")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._()/-]*")
TISSUE = re.compile(r"[a-z0-9][a-zA-Z0-9 ,'()./-]*")


class BuildError(RuntimeError):
    pass


def http_download(url: str, out: pathlib.Path) -> None:
    """The one outside call."""
    subprocess.run(["curl", "-sS", "-f", "-L", "--retry", "5", "-o", str(out), url], check=True)


def opened(data: bytes):
    """(the day the Atlas wrote the file, its bytes, one dict a row). The zip holds the one tsv."""
    try:
        zipped = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as wrong:
        raise BuildError(f"Not the Atlas's zip file: {wrong}") from None
    if [one.filename for one in zipped.infolist()] != [INSIDE]:
        raise BuildError(f"The zip holds {[one.filename for one in zipped.infolist()]}, not {INSIDE!r}.")
    inside = zipped.infolist()[0]
    text = zipped.read(INSIDE)
    rows = csv.DictReader(io.StringIO(text.decode("utf-8")), delimiter="\t")
    if tuple(rows.fieldnames or ()) != HEAD:
        raise BuildError(f"Columns not read before: {rows.fieldnames}")
    day = "%04d-%02d-%02d" % inside.date_time[:3]
    return day, text, rows


def document(data: bytes, version: str = VERSION) -> dict:
    day, text, rows = opened(data)
    found, names = collections.defaultdict(list), {}
    for row in rows:
        gene, name, tissue = row["Gene"].strip(), row["Gene name"].strip(), row["Tissue"].strip()
        if not ENSEMBL.fullmatch(gene):
            raise BuildError(f"Not an Ensembl gene id: {gene!r}")
        if not NAME.fullmatch(name) or not TISSUE.fullmatch(tissue):
            raise BuildError(f"{gene}: a gene or tissue name not written as before: {name!r} {tissue!r}")
        if names.setdefault(gene, name) != name:
            raise BuildError(f"{gene}: two gene names, {names[gene]!r} and {name!r}")
        try:
            found[gene].append((tissue, float(row["nTPM"])))
        except (TypeError, ValueError):
            raise BuildError(f"{gene}, {tissue}: nTPM is not a number: {row['nTPM']!r}") from None
    if not found:
        raise BuildError("The file holds no gene.")
    out = []
    for gene in sorted(found):
        tissues = found[gene]
        if len(tissues) != TISSUES or len({t for t, _n in tissues}) != TISSUES:
            raise BuildError(f"{gene} has {len(tissues)} tissue rows, not {TISSUES} each named once")
        tissues.sort(key=lambda one: (-one[1], one[0]))  # highest first; a tie by name, so a rebuild reads the same
        out.append({"id": gene, "page": PAGE.format(gene=gene, name=names[gene]),
                    "tissues": [[t, n] for t, n in tissues[:SHOWN]]})
    return {"ticket": "INT10", "source": "Human Protein Atlas", "url": URL, "licence": "CC BY 4.0",
            "version": version, "file_date": day, "tissues_in_file": TISSUES, "tissues_kept": SHOWN,
            "zip_bytes": len(data), "zip_sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(text), "sha256": hashlib.sha256(text).hexdigest(), "rows": out}


def write(found: dict, out: pathlib.Path) -> None:
    """One row a line, so a refresh reads as a short diff."""
    head = json.dumps({k: v for k, v in found.items() if k != "rows"}, ensure_ascii=False, indent=1)
    rows = ",\n".join("  " + json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in found["rows"])
    out.write_text(f'{head[:-2]},\n "rows": [\n{rows}\n ]\n}}\n', encoding="utf-8")


def counts(found: dict, proteins: pathlib.Path) -> dict:
    with sqlite3.connect(f"file:{proteins}?mode=ro", uri=True) as con:
        listed = [i for i, in con.execute("select id from protein where level = 'listed'")]
    by_id = {row["id"]: row for row in found["rows"]}
    reached = [by_id[i] for i in listed if i in by_id]
    drawn = [[t for t in row["tissues"] if level(t[1])] for row in reached]
    mostly = sum(1 for row in reached if len(row["tissues"]) > 1 and level(row["tissues"][0][1])
                 and row["tissues"][0][1] >= 4 * row["tissues"][1][1])
    return {
        "genes in the file": len(found["rows"]),
        "listed protein pages": len(listed),
        "listed protein pages the file names": len(reached),
        "listed protein pages it does not name": sorted(set(listed) - set(by_id)),
        "as drawn": {
            "pages with a list": sum(1 for one in drawn if one),
            "pages that say not detected": sum(1 for one in drawn if not one),
            "pages with the mostly-in line": mostly,
            "tissues listed, by level": dict(collections.Counter(
                level(n) for one in drawn for _t, n in one)),
        },
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=("download", "build", "counts"))
    parser.add_argument("--file", type=pathlib.Path, default=DEFAULT_FILE)
    parser.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
    parser.add_argument("--version", default=VERSION)
    parser.add_argument("--proteins", type=pathlib.Path, default=ROOT / "moonlight" / "proteins.sqlite")
    args = parser.parse_args(argv)
    if args.step == "download":
        http_download(URL, args.file)
        return 0
    found = document(args.file.read_bytes(), args.version)
    if args.step == "build":
        write(found, args.out)
        print(f"{len(found['rows'])} genes, version {found['version']}, file of {found['file_date']}, "
              f"sha256 {found['sha256']}")
    else:
        print(json.dumps(counts(found, args.proteins), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
