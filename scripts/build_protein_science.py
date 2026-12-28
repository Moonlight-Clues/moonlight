"""Ticket SCI1a (MAIN 14), widened by SCI3d. Build protein_science.sqlite: UniProt's facts for each protein page.

    python scripts/build_protein_science.py download [--file uniprot_sprot_human.dat.gz] [--pin F]
    python scripts/build_protein_science.py build    [--proteins moonlight/proteins.sqlite]
                                                     [--uniprot-ids moonlight/protein_uniprot.json]
                                                     [--file uniprot_sprot_human.dat.gz] [--pin F]
                                                     [--out moonlight/protein_science.sqlite]
    python scripts/build_protein_science.py export   [--sqlite moonlight/protein_science.sqlite]
                                                     [--out moonlight/protein_science.json.gz] [--pin F]

Ticket SCI1b: `export` writes the built sqlite file as moonlight/protein_science.json.gz, the file the site
reads and git keeps, and writes its sha256 and bytes into the pin's "committed" entry. The same sqlite file
always gives the same JSON inside (sorted keys). The gzip bytes around it, and so the sha256, can differ between
zlib builds, so a check of the export compares the unpacked JSON, never the gzip bytes. It reads no network.

The source is UniProt's human reviewed file (UniProtKB/Swiss-Prot, Homo sapiens, flat-file format, CC BY 4.0),
pinned in moonlight/protein_science_pin.json by release, address, size and sha256. The build reads the file only
when its size and sha256 are the pin's; anything else stops it and nothing is written. `download` fetches the
pinned address and keeps the file only when it is the pinned one. EBI keeps this file at current_release only,
so once UniProt publishes its next release the address answers a different file, and the pin must be moved by a
ticket.

Which proteins: every protein page (proteins.sqlite, listed and unlisted, 12,578 on Open Targets 26.12) whose
Open Targets id has exactly one accession in protein_uniprot.json "ids". The join is on that accession, the
entry's primary one (its first AC). Ticket SCI3d: the same rule as SCI1a, now for every page, not listed only.
No row for:

    a protein in protein_uniprot.json more_than_one      not guessed (counted: no_row_more_than_one)
    a protein with no accession there (EPHB6, IGHG3)      counted: no_row_no_accession
    an accession that is not an entry's primary one       counted: no_row_not_in_file

Two proteins may name the same accession (HBA1 and HBA2, P69905; SMN1 and SMN2; the two IL3RA genes):
each has exactly one, so each gets a row with that entry's facts (counted: shared_accession). IFNA1 and IFNA13
both name P01562, which is not that entry's primary accession, so neither gets a row.

Each row (table protein):

    protein_id        the Open Targets id, which is the Ensembl gene id (ENSG...)
    uniprot_id        the accession
    hgnc_id           the entry's DR HGNC id when it names exactly one, else null (a read-through gene names two)
    alphafold_id      the entry's DR AlphaFoldDB id when it names exactly one, else null (TTN has none)
    length            SQ, amino acids
    mass              SQ, daltons, as UniProt writes it
    structures_total  every DR PDB line of the entry

structure: at most 5 of the entry's PDB entries (SCI0), sharpest resolution first, those with no resolution last,
then PDB id A to Z; rank 1 to 5; method as UniProt writes it (X-ray, EM, NMR, Neutron, IR, Other); resolution in
angstroms or null; chains a JSON list of [chains, residues] pairs, as UniProt writes them ("A/C", "2-147").

site: every BINDING and ACT_SITE feature, in the entry's order (n from 1): kind 'binding' or 'active', location as
UniProt writes it, start and end when that side is a plain residue number on the entry's own sequence (else null:
"<1", "?", or a site on another isoform such as "Q9H1K1-2:70"), and the qualifiers ligand, ligand_id,
ligand_label, ligand_note, ligand_part, ligand_part_id, ligand_part_note, note and evidence, as UniProt writes them.

SCI1a: no site code reads the sqlite file, no switch, no words. SCI1b: the site reads the exported
moonlight/protein_science.json.gz through moonlight/protein_science.py:

    {"build": {the build table, key -> value},
     "proteins": {protein_id: {protein_id, uniprot_id, hgnc_id, alphafold_id, length, mass, structures_total,
                               "structures": [{rank, pdb_id, method, resolution, chains}, ...] by rank,
                               "sites": [{n, kind, location, start, end, ligand, ..., evidence}, ...] by n}}}

chains is the JSON list itself, not its text.
"""

import argparse
import gzip
import hashlib
import json
import os
import pathlib
import re
import sqlite3
import sys
from typing import Callable, Dict, Iterable, Iterator, List, Optional, TextIO

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_PIN = ROOT / "moonlight" / "protein_science_pin.json"
DEFAULT_PROTEINS = ROOT / "moonlight" / "proteins.sqlite"
DEFAULT_UNIPROT_IDS = ROOT / "moonlight" / "protein_uniprot.json"
DEFAULT_FILE = ROOT / "uniprot_sprot_human.dat.gz"
DEFAULT_OUT = ROOT / "moonlight" / "protein_science.sqlite"
DEFAULT_JSON = ROOT / "moonlight" / "protein_science.json.gz"

LISTED = "listed"
KEEP_STRUCTURES = 5  # SCI0
SITE_KINDS = {"BINDING": "binding", "ACT_SITE": "active"}
QUALIFIERS = ("ligand", "ligand_id", "ligand_label", "ligand_note", "ligand_part", "ligand_part_id",
              "ligand_part_note", "note", "evidence")
SQ = re.compile(r"^SQ   SEQUENCE\s+(\d+) AA;\s+(\d+) MW;")
NUMBER = re.compile(r"\d+")

SCHEMA = """
create table build(key text primary key, value text not null);
create table protein(
    protein_id       text primary key,
    uniprot_id       text not null,
    hgnc_id          text,
    alphafold_id     text,
    length           integer not null,
    mass             integer not null,
    structures_total integer not null
);
create table structure(
    protein_id text not null,
    rank       integer not null check (rank between 1 and 5),
    pdb_id     text not null,
    method     text not null,
    resolution real,
    chains     text not null,
    primary key (protein_id, rank)
) without rowid;
create table site(
    protein_id       text not null,
    n                integer not null check (n >= 1),
    kind             text not null check (kind in ('binding', 'active')),
    location         text not null,
    start            integer,
    end              integer,
    ligand           text,
    ligand_id        text,
    ligand_label     text,
    ligand_note      text,
    ligand_part      text,
    ligand_part_id   text,
    ligand_part_note text,
    note             text,
    evidence         text,
    primary key (protein_id, n)
) without rowid;
"""


class BuildError(RuntimeError):
    """Something the build must not guess about. Nothing is written."""


# ------------------------------------------------------------------ the pinned file

def _sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def check_file(path: pathlib.Path, pin: dict) -> None:
    path = pathlib.Path(path)
    if not path.is_file():
        raise BuildError(f"{path} is missing: run `download` first")
    size, sha = path.stat().st_size, _sha256(path)
    if size != pin["bytes"] or sha != pin["sha256"]:
        raise BuildError(f"{path} is not UniProt {pin['release']} as pinned: {size} bytes, sha256 {sha}; "
                         f"the pin says {pin['bytes']} bytes, sha256 {pin['sha256']}")


def _get(url: str, out: pathlib.Path) -> None:
    """The one network call: stream the pinned address to out."""
    with requests.get(url, stream=True, timeout=120) as answer:
        answer.raise_for_status()
        with open(out, "wb") as handle:
            for block in answer.iter_content(1 << 20):
                handle.write(block)


def download(out: pathlib.Path, pin: dict) -> pathlib.Path:
    out = pathlib.Path(out)
    temporary = out.with_name(out.name + ".part")
    _get(pin["url"], temporary)
    try:
        check_file(temporary, pin)
    except BuildError:
        temporary.unlink(missing_ok=True)
        raise
    os.replace(temporary, out)
    return out


# ------------------------------------------------------------------ reading UniProt's flat file

def _entries(handle: TextIO, wanted: Optional[set] = None) -> Iterator[List[str]]:
    """Each entry's lines. With wanted, an entry whose primary accession is not in it is skipped unread."""
    lines: List[str] = []
    skip = False
    for line in handle:
        if line.startswith("//"):
            if lines and not skip:
                yield lines
            lines, skip = [], False
            continue
        if skip:
            continue
        if wanted is not None and line.startswith("AC   ") and not any(l.startswith("AC   ") for l in lines):
            if _first_accession(line) not in wanted:
                skip, lines = True, []
                continue
        lines.append(line.rstrip("\n"))


def _first_accession(line: str) -> str:
    return line[5:].split(";", 1)[0].strip()


def _resolution(text: str) -> Optional[float]:
    if text == "-":
        return None
    if not text.endswith(" A"):
        raise BuildError(f"a PDB resolution UniProt does not write: {text!r}")
    return float(text[:-2])


def _chains(text: str) -> List[List[str]]:
    if text == "-":
        return []
    pairs = []
    for part in text.split(", "):
        chains, sep, residues = part.partition("=")
        if not sep:
            raise BuildError(f"PDB chains UniProt does not write: {text!r}")
        pairs.append([chains, residues])
    return pairs


def _structure(line: str) -> dict:
    # DR   PDB; 1A00; X-ray; 2.00 A; A/C=2-147, B/D=2-147.
    fields = line[5:].rstrip(".").split("; ")
    if len(fields) != 5:
        raise BuildError(f"a PDB line UniProt does not write: {line!r}")
    _, pdb_id, method, resolution, chains = fields
    return {"pdb_id": pdb_id, "method": method, "resolution": _resolution(resolution), "chains": _chains(chains)}


def _side(text: str) -> Optional[int]:
    return int(text) if NUMBER.fullmatch(text) else None


def _location(text: str):
    if ":" in text:  # a site on another isoform
        return None, None
    first, _, last = text.partition("..")
    return _side(first), _side(last or first)


def _features(ft_lines: List[str]) -> List[dict]:
    """BINDING and ACT_SITE features. A qualifier value that runs on to the next line is joined with a space,
    or with nothing when the line ends in a hyphen, as UniProt wraps it."""
    sites: List[dict] = []
    current: Optional[dict] = None
    name: Optional[str] = None
    for line in ft_lines:
        key, text = line[5:21].strip(), line[21:]
        if key:
            current, name = None, None
            if key in SITE_KINDS:
                start, end = _location(text.strip())
                current = {"kind": SITE_KINDS[key], "location": text.strip(), "start": start, "end": end,
                           **{q: None for q in QUALIFIERS}}
                sites.append(current)
            continue
        if current is None:
            continue
        if text.startswith("/"):
            name, _, value = text[1:].partition("=")
            if name not in QUALIFIERS:
                name = None
                continue
            current[name] = value
        elif name is not None:
            before = current[name]
            current[name] = before + ("" if before.endswith("-") else " ") + text
    for site in sites:
        for q in QUALIFIERS:
            value = site[q]
            if value is not None and len(value) >= 2 and value[0] == value[-1] == '"':
                site[q] = value[1:-1]
    return sites


def parse_entry(lines: List[str]) -> dict:
    accession = next(_first_accession(l) for l in lines if l.startswith("AC   "))
    entry = {"uniprot_id": accession, "hgnc_ids": [], "alphafold_ids": [], "ensembl_genes": set(),
             "length": None, "mass": None, "structures": [], "sites": []}
    ft_lines = []
    for line in lines:
        if line.startswith("DR   PDB; "):
            entry["structures"].append(_structure(line))
        elif line.startswith("DR   HGNC; "):
            entry["hgnc_ids"].append(line[5:].split("; ")[1])
        elif line.startswith("DR   AlphaFoldDB; "):
            entry["alphafold_ids"].append(line[5:].split("; ")[1])
        elif line.startswith("DR   Ensembl; "):
            entry["ensembl_genes"].update(re.findall(r"ENSG\d{11}", line))
        elif line.startswith("SQ   "):
            found = SQ.match(line)
            if not found:
                raise BuildError(f"{accession}: an SQ line UniProt does not write: {line!r}")
            entry["length"], entry["mass"] = int(found.group(1)), int(found.group(2))
        elif line.startswith("FT   "):
            ft_lines.append(line)
    if entry["length"] is None:
        raise BuildError(f"{accession}: no SQ line")
    entry["sites"] = _features(ft_lines)
    return entry


def read_entries(handle: TextIO, wanted: Optional[set] = None) -> Iterator[dict]:
    for lines in _entries(handle, wanted):
        yield parse_entry(lines)


def kept_structures(structures: Iterable[dict]) -> List[dict]:
    """SCI0: at most 5, sharpest resolution first, those with none last, then PDB id A to Z."""
    ordered = sorted(structures, key=lambda s: (s["resolution"] is None, s["resolution"] or 0.0, s["pdb_id"]))
    return ordered[:KEEP_STRUCTURES]


def one_or_none(ids: List[str]) -> Optional[str]:
    return ids[0] if len(ids) == 1 else None


# ------------------------------------------------------------------ the build

def _pages(proteins: pathlib.Path) -> (str, List[str], int, int):
    """Every protein page: Open Targets release, ids, listed count, unlisted count."""
    con = sqlite3.connect(f"{pathlib.Path(proteins).resolve().as_uri()}?mode=ro", uri=True)
    try:
        record = dict(con.execute("select key, value from build"))
        rows = list(con.execute("select id, level from protein order by id"))
    finally:
        con.close()
    ids = [r[0] for r in rows]
    listed = sum(1 for r in rows if r[1] == LISTED)
    return record.get("release", ""), ids, listed, len(ids) - listed


def _open(path: pathlib.Path) -> TextIO:
    return gzip.open(path, "rt", encoding="utf-8")


def write(out: pathlib.Path, rows: Dict[str, dict], record: Dict[str, str]) -> None:
    out = pathlib.Path(out)
    temporary = out.with_name(out.name + ".part")
    temporary.unlink(missing_ok=True)
    lite = sqlite3.connect(temporary)
    lite.executescript(SCHEMA)
    for protein_id, entry in sorted(rows.items()):
        lite.execute("insert into protein values (?,?,?,?,?,?,?)",
                     (protein_id, entry["uniprot_id"], one_or_none(entry["hgnc_ids"]),
                      one_or_none(entry["alphafold_ids"]), entry["length"], entry["mass"],
                      len(entry["structures"])))
        lite.executemany("insert into structure values (?,?,?,?,?,?)",
                         [(protein_id, rank, s["pdb_id"], s["method"], s["resolution"],
                           json.dumps(s["chains"], separators=(",", ":")))
                          for rank, s in enumerate(kept_structures(entry["structures"]), start=1)])
        lite.executemany(f"insert into site values ({','.join('?' * (6 + len(QUALIFIERS)))})",
                         [(protein_id, n, s["kind"], s["location"], s["start"], s["end"], *[s[q] for q in QUALIFIERS])
                          for n, s in enumerate(entry["sites"], start=1)])
    lite.executemany("insert into build values (?, ?)", sorted(record.items()))
    lite.commit()
    lite.execute("vacuum")
    lite.close()
    os.replace(temporary, out)


def build(proteins: pathlib.Path, uniprot_ids: pathlib.Path, uniprot_file: pathlib.Path, out: pathlib.Path,
          pin: Optional[dict] = None, log: Callable[[str], None] = print) -> Dict[str, str]:
    pin = pin if pin is not None else json.loads(DEFAULT_PIN.read_text(encoding="utf-8"))
    accessions = json.loads(pathlib.Path(uniprot_ids).read_text(encoding="utf-8"))
    release, pages, listed, unlisted = _pages(proteins)
    for name, found in (("proteins.sqlite", release), ("protein_uniprot.json", accessions["release"])):
        if found != pin["open_targets_release"]:
            raise BuildError(f"{name} is Open Targets {found}; the pin is for {pin['open_targets_release']}")
    check_file(uniprot_file, pin)

    wanted: Dict[str, List[str]] = {}  # accession -> protein ids (HBA1 and HBA2 share P69905)
    no_accession = more_than_one = 0
    for protein_id in pages:
        accession = accessions["ids"].get(protein_id)
        if accession is not None:
            wanted.setdefault(accession, []).append(protein_id)
        elif protein_id in accessions["more_than_one"]:
            more_than_one += 1
        else:
            no_accession += 1

    rows: Dict[str, dict] = {}
    with _open(uniprot_file) as handle:
        for entry in read_entries(handle, set(wanted)):
            for protein_id in wanted[entry["uniprot_id"]]:
                rows[protein_id] = entry
    found = {e["uniprot_id"] for e in rows.values()}
    not_in_file = sorted(set(wanted) - found)

    record = {
        "ticket": "SCI3d",
        "open_targets_release": pin["open_targets_release"],
        "uniprot_source": pin["source"],
        "uniprot_release": pin["release"],
        "uniprot_release_date": pin["release_date"],
        "uniprot_url": pin["url"],
        "uniprot_sha256": pin["sha256"],
        "licence": pin["licence"],
        "pages": str(len(pages)),
        "listed": str(listed),
        "unlisted": str(unlisted),
        "rows": str(len(rows)),
        "no_row_no_accession": str(no_accession),
        "no_row_more_than_one": str(more_than_one),
        "no_row_not_in_file": str(sum(len(wanted[a]) for a in not_in_file)),
        "not_in_file": ",".join(not_in_file),
        "shared_accession": str(sum(len(ps) > 1 for ps in wanted.values())),
        "hgnc_none": str(sum(one_or_none(e["hgnc_ids"]) is None for e in rows.values())),
        "alphafold_none": str(sum(one_or_none(e["alphafold_ids"]) is None for e in rows.values())),
        "ensembl_not_in_entry": str(sum(pid not in e["ensembl_genes"] for pid, e in rows.items())),
        "structures_total": str(sum(len(e["structures"]) for e in rows.values())),
        "structures_kept": str(sum(len(kept_structures(e["structures"])) for e in rows.values())),
        "sites": str(sum(len(e["sites"]) for e in rows.values())),
    }
    write(out, rows, record)
    log(f"protein_science: pages {record['pages']}, listed {record['listed']}, rows {record['rows']}; no row: no accession "
        f"{no_accession}, more than one {more_than_one}, not in file {record['no_row_not_in_file']}")
    return record


# ------------------------------------------------------------------ ticket SCI1b: the committed file

def read_sqlite(path: pathlib.Path) -> dict:
    """The built sqlite file as the committed file's document."""
    con = sqlite3.connect(f"{pathlib.Path(path).resolve().as_uri()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        proteins: Dict[str, dict] = {}
        for r in con.execute("select * from protein order by protein_id"):
            proteins[r["protein_id"]] = {**dict(r), "structures": [], "sites": []}
        for r in con.execute("select * from structure order by protein_id, rank"):
            row = dict(r)
            row["chains"] = json.loads(row["chains"])
            proteins[row.pop("protein_id")]["structures"].append(row)
        for r in con.execute("select * from site order by protein_id, n"):
            row = dict(r)
            proteins[row.pop("protein_id")]["sites"].append(row)
        record = dict(con.execute("select key, value from build"))
    finally:
        con.close()
    return {"build": record, "proteins": proteins}


def json_bytes(document: dict) -> bytes:
    """The same document always gives the same JSON (sorted keys), packed with gzip with no file name and
    mtime 0. The gzip bytes can differ between zlib builds: compare the unpacked JSON, not these bytes."""
    text = json.dumps(document, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return gzip.compress(text, compresslevel=9, mtime=0)


def export(sqlite_path: pathlib.Path, out: pathlib.Path, pin_path: pathlib.Path) -> dict:
    """Write the sqlite file's document to out as gzipped JSON and its sha256 and bytes into the pin's
    "committed" entry. The same sqlite file always gives the same unpacked JSON; the gzip bytes, and so the
    sha256, can differ between zlib builds, so compare the unpacked JSON, not the gzip bytes."""
    data = json_bytes(read_sqlite(sqlite_path))
    out = pathlib.Path(out)
    temporary = out.with_name(out.name + ".part")
    temporary.write_bytes(data)
    os.replace(temporary, out)
    pin = json.loads(pathlib.Path(pin_path).read_text(encoding="utf-8"))
    pin["committed"] = {"ticket": "SCI3d", "path": f"moonlight/{out.name}",
                        "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    pathlib.Path(pin_path).write_text(json.dumps(pin, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return pin["committed"]


# ------------------------------------------------------------------ main

def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    exporting = sub.add_parser("export")
    exporting.add_argument("--sqlite", type=pathlib.Path, default=DEFAULT_OUT)
    exporting.add_argument("--out", type=pathlib.Path, default=DEFAULT_JSON)
    exporting.add_argument("--pin", type=pathlib.Path, default=DEFAULT_PIN)
    for name in ("download", "build"):
        p = sub.add_parser(name)
        p.add_argument("--file", type=pathlib.Path, default=DEFAULT_FILE)
        p.add_argument("--pin", type=pathlib.Path, default=DEFAULT_PIN)
        if name == "build":
            p.add_argument("--proteins", type=pathlib.Path, default=DEFAULT_PROTEINS)
            p.add_argument("--uniprot-ids", type=pathlib.Path, default=DEFAULT_UNIPROT_IDS)
            p.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.command == "export":
        print(json.dumps(export(args.sqlite, args.out, args.pin), indent=1))
        return 0
    pin = json.loads(args.pin.read_text(encoding="utf-8"))
    try:
        if args.command == "download":
            download(args.file, pin)
            print(f"{args.file}: UniProt {pin['release']}, sha256 {pin['sha256']}")
            return 0
        record = build(args.proteins, args.uniprot_ids, args.file, args.out, pin=pin)
    except BuildError as problem:
        print(f"STOP {problem}", file=sys.stderr)
        return 1
    print(json.dumps(record, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
