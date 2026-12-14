"""Ticket PP-1. Build proteins.sqlite: one row per protein that gets a protein page.

    python scripts/build_proteins.py build     [--pages moonlight/pages.sqlite]
                                               [--medicines moonlight/medicines.sqlite]
                                               [--copy moonlight/moonlight_ot.sqlite]
                                               [--addresses moonlight/protein_addresses.json]
                                               [--symbols moonlight/protein_symbols.json]
                                               [--uniprot moonlight/protein_uniprot.json]
                                               [--out moonlight/proteins.sqlite]
    python scripts/build_proteins.py check     [--pages F] [--medicines F] [--proteins F] [--copy F]
                                               [--uniprot moonlight/protein_uniprot.json]
                                               [--render 20]
    python scripts/build_proteins.py addresses [--pages F] [--medicines F] [--copy F] [--addresses F] [--symbols F]
    python scripts/build_proteins.py synonyms  [--addresses F] [--out moonlight/protein_synonyms.json]

The hard rule, as for medicine pages (DW1): a protein page never disagrees with a disease
page or a medicine page. So the rows are read from the two files those pages are drawn
from, already built in the image, and from nothing else except the Open Targets copy they
were built from (for the protein's own name and UniProt's sentence) and, ticket PROT1,
moonlight/protein_uniprot.json (each protein's one Swiss-Prot accession, taken from Open
Targets 26.12 target proteinIds). Ticket PROT2: when that file lists two or more, the
accession the shape drawing uses is stored when it is one of those ids. The shape list
stays drawings only:

    diseases    pages.sqlite "proteins": each disease page's top-proteins box (the top 25,
                strongest first). One row per (protein, disease page with an address), with
                its rank: its place on that page's list, 1 to 25. The rank is kept for
                order only; no page prints it (Kashish, PP-1 answer 1). No score is kept.
    wide        1 when that disease is a wide group: the same ids as the medicine pages
                (build_medicines.wide_group_ids, K1 A). The page puts them in their own box (O2).
    medicines   medicines.sqlite rows with a full page (page = 'full') whose "proteins" list
                holds this protein, with the direction from that row (the same word the medicine
                page shows). Only full-page medicines (PP-1 answer 3). Their names, forms
                (FOLD1) and Approved diseases are not copied: the page reads them from that row.
    clues       the New clue link rows (O4, PP-1 answer 2a): one row per disease, holding the
                medicines of that disease's main New clues whose path goes through this protein.
                From the clue rows medicines.sqlite already holds (the medicine page's own New
                clues), so a protein's clue rows are exactly its medicines' clue rows. A clue's
                protein is named by symbol only; it is matched to an id through that disease's
                own top 25, where every symbol is one protein.

Levels (PP-1 answer 4):

    listed      at least one of its medicines has page_listed = 1 (a card on the main Approved
                list of some disease page)
    unlisted    otherwise, if it shows anything: a disease, a medicine or a New clue row. The
                page sends noindex and is left out of the sitemap.
    no page     nothing to show (EMP1), or no symbol in the copy (PP-1 answer 5), or no pinned
                address. Such a protein has no row here. Each is counted in the build record.

Symbols the copy leaves out (ticket PP-1b): moonlight/protein_symbols.json, a hand list of Ensembl
id, symbol, name and source (an HGNC id). An entry is used only for an id the copy has no symbol
for (no row in its target table, or a row with an empty symbol); where the copy has one, the copy
wins. Such a protein would otherwise have no page (PP-1 answer 5). The record counts the entries
and how many pages got their symbol from the list.

Addresses: /protein/<slug>, pinned for good in moonlight/protein_addresses.json, as the
diseases' and medicines' are. The slug is the symbol in small letters; when two proteins in the
copy share that, each gets it plus its id in small letters ("cd99-ensg00000002586", PP-1
answer 6). The image's build only reads the file: `addresses` adds the new ones.

`synonyms` (ticket SEARCHP1, run by hand, never by the image build): moonlight/protein_synonyms.json,
each pinned protein's Open Targets symbolSynonyms and nameSynonyms (HGNC and UniProt names), asked of
Open Targets' GraphQL API at its pinned 26.12 address. It stops, writing nothing, when that API is not
at ot_pin.json's release or answers with errors. The one search (moonlight/one_search.py) finds a
protein by them and never shows them.

`check` reads the three files back. Every protein, both ways (each disease and medicine on a
protein's row shows that protein, and each disease page and full medicine page that shows a
protein is on its row), then --render N proteins drawn as the site draws the disease and
medicine pages, looking for the symbol in those pages' protein sections.
"""

import argparse
import collections
import datetime
import json
import os
import pathlib
import re
import sqlite3
import sys
import time
from typing import Callable, Dict, List, Optional, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

os.environ.setdefault("MOONLIGHT_FIRESTORE_CACHE", "0")

import build_pages as P4  # noqa: E402  (its fingerprints)
from build_medicines import wide_group_ids  # noqa: E402  (K1 A, the medicine pages' wide groups)
from moonlight import ot_copy, protein, protein_shape  # noqa: E402

DEFAULT_PAGES = P4.DEFAULT_OUT
DEFAULT_MEDICINES = ROOT / "moonlight" / "medicines.sqlite"
DEFAULT_OUT = ROOT / "moonlight" / "proteins.sqlite"
DEFAULT_ADDRESSES = ROOT / "moonlight" / "protein_addresses.json"
DEFAULT_SYMBOLS = ROOT / "moonlight" / "protein_symbols.json"
# Ticket PROT1. Open Targets id -> one Swiss-Prot accession (target proteinIds, source
# uniprot_swissprot). The image build only reads it. Shape drawings stay in protein_shape_ids.json.
# Ticket PROT2 reads that shape list only to store its accession when Open Targets names two or more
# and the accession is one of those ids.
DEFAULT_UNIPROT = ROOT / "moonlight" / "protein_uniprot.json"
# Ticket SEARCHP1. Open Targets id -> its symbol and name synonyms, for the one search only.
DEFAULT_SYNONYMS = ROOT / "moonlight" / "protein_synonyms.json"
OT_PIN = ROOT / "moonlight" / "ot_pin.json"
GRAPHQL = "https://api.2612.platform.opentargets.org/graphql"  # ticket OT2's pinned 26.12 address
SYNONYM_BATCH = 100
SYNONYM_QUERY = ("query($ids:[String!]!,$size:Int!){targets(ensemblIds:$ids,page:{index:0,size:$size})"
                 "{count rows{id approvedSymbol symbolSynonyms{label source} nameSynonyms{label source}}}}")
RELEASE_QUERY = "{meta{dataVersion{year month}}}"
DEFAULT_SHAPES = ROOT / "moonlight" / "protein_shape_ids.json"
SWISSPROT = "uniprot_swissprot"

LISTED = "listed"
UNLISTED = "unlisted"
SLUG = re.compile(r"[a-z0-9][a-z0-9-]*")
ENSEMBL = re.compile(r"ENSG\d{11}")
HGNC = re.compile(r"HGNC:\d+")
SYMBOL_FIELDS = {"ensembl_id", "symbol", "name", "source"}
NO_PAGE_COUNTS = ("no_page_nothing_to_show", "no_page_no_symbol", "no_page_no_symbol_listed",
                  "no_page_no_symbol_unlisted", "no_page_no_address", "no_page_on_no_page_in_copy")

SCHEMA = """
create table build(key text primary key, value text not null);
create table protein(
    id        text primary key,
    slug      text unique not null,
    symbol    text not null,
    name      text not null,
    sentence  text,
    level     text not null check (level in ('listed', 'unlisted'))
);
create index protein_by_level on protein(level);
create table protein_disease(
    protein_id text not null,
    disease_id text not null,
    rank       integer not null check (rank >= 1),
    wide       integer not null check (wide in (0, 1)),
    primary key (protein_id, disease_id)
) without rowid;
create table protein_medicine(
    protein_id  text not null,
    medicine_id text not null,
    direction   text,
    primary key (protein_id, medicine_id)
) without rowid;
create table protein_clue(
    protein_id text not null,
    disease_id text not null,
    medicines  text not null,
    primary key (protein_id, disease_id)
) without rowid;
"""
# Ticket OT2 (MAIN 9). A pinned address whose protein has no page in this release keeps a short page.
GONE_SCHEMA = """create table gone(slug text primary key, protein_id text not null, symbol text not null, name text not null);
"""
SCHEMA += GONE_SCHEMA
# Ticket PROT1. One row per protein that has a Swiss-Prot accession to show.
# Exactly one Open Targets id: that accession. Two or more: the shape file's accession, and only
# when it is one of those ids (ticket PROT2). Anything else has no row. Nothing is guessed.
SCHEMA += """
create table protein_uniprot(
    protein_id text primary key,
    uniprot_id text not null
) without rowid;
"""


class BuildError(RuntimeError):
    """Something the build must not guess about. Nothing is written."""


# ------------------------------------------------------------------ reading

def _ro(path: pathlib.Path) -> sqlite3.Connection:
    con = sqlite3.connect(f"{pathlib.Path(path).resolve().as_uri()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def _record(path: pathlib.Path) -> Dict[str, str]:
    con = _ro(path)
    try:
        return dict(con.execute("select key, value from build").fetchall())
    finally:
        con.close()


def load_symbols(path: pathlib.Path = DEFAULT_SYMBOLS) -> Dict[str, dict]:
    """PP-1b. The hand list of symbols, by Ensembl id. Every entry has all four fields and a
    source; an id is written once, and so is a symbol (two would share an address). Anything else
    stops the build."""
    entries = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    found: Dict[str, dict] = {}
    symbols = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != SYMBOL_FIELDS or not all(
                isinstance(v, str) for v in entry.values()):
            raise BuildError(f"protein_symbols.json: an entry needs exactly {sorted(SYMBOL_FIELDS)}: {entry!r}")
        where = entry["ensembl_id"]
        if not ENSEMBL.fullmatch(where):
            raise BuildError(f"protein_symbols.json: {where!r} is not an Ensembl gene id")
        if not HGNC.fullmatch(entry["source"]):
            raise BuildError(f"protein_symbols.json: {where} needs an HGNC id as its source, not {entry['source']!r}")
        if not entry["symbol"].strip() or not entry["name"].strip():
            raise BuildError(f"protein_symbols.json: {where} has no symbol or no name")
        if where in found:
            raise BuildError(f"protein_symbols.json: {where} is written twice")
        if entry["symbol"].strip().lower() in symbols:
            raise BuildError(f"protein_symbols.json: the symbol {entry['symbol']} is written twice")
        symbols.add(entry["symbol"].strip().lower())
        found[where] = {"symbol": entry["symbol"].strip(), "name": entry["name"].strip(), "source": entry["source"]}
    return found


def one_swissprot(protein_ids) -> Optional[str]:
    """The accession when proteinIds names exactly one uniprot_swissprot. None for none or several
    (two reviewed proteins of one gene are not guessed). Other sources (TrEMBL, Ensembl) are ignored."""
    found = []
    for item in protein_ids or []:
        if not isinstance(item, dict) or item.get("source") != SWISSPROT:
            continue
        accession = item.get("id")
        if isinstance(accession, str) and protein_shape._ACC.fullmatch(accession):
            found.append(accession)
    return found[0] if len(found) == 1 else None


def load_uniprot(path: pathlib.Path) -> dict:
    """The pinned file: {"release", "ids": {ENSG: accession}, "more_than_one": {ENSG: [accessions]}}.
    ids holds the proteins with exactly one Swiss-Prot accession. more_than_one holds the rest that
    name two or more. The build does not pick between those; ticket PROT2 stores one only when the
    shape file already names it. BuildError on a bad file."""
    data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("release"), str) or not isinstance(data.get("ids"), dict):
        raise BuildError(f"{path}: needs release and ids")
    ids: Dict[str, str] = {}
    for protein_id, accession in data["ids"].items():
        if not ENSEMBL.fullmatch(protein_id) or not isinstance(accession, str) or not protein_shape._ACC.fullmatch(accession):
            raise BuildError(f"{path}: {protein_id!r} -> {accession!r} is not an Ensembl id and one Swiss-Prot accession")
        ids[protein_id] = accession
    more: Dict[str, List[str]] = {}
    raw_more = data.get("more_than_one") or {}
    if not isinstance(raw_more, dict):
        raise BuildError(f"{path}: more_than_one must be an object")
    for protein_id, accessions in raw_more.items():
        if (not ENSEMBL.fullmatch(protein_id) or not isinstance(accessions, list) or len(accessions) < 2
                or not all(isinstance(a, str) and protein_shape._ACC.fullmatch(a) for a in accessions)):
            raise BuildError(f"{path}: {protein_id!r} needs two or more Swiss-Prot accessions")
        more[protein_id] = list(accessions)
    both = set(ids) & set(more)
    if both:
        raise BuildError(f"{path}: {sorted(both)[:3]} is both one accession and more than one")
    return {"release": data["release"], "ids": ids, "more_than_one": more}


def shape_accessions(path: Optional[pathlib.Path] = None) -> Dict[str, str]:
    """Open Targets id -> the accession protein_shape_ids.json names. {} when that file is absent.
    BuildError when the file is there and its ids are not an object of strings."""
    path = pathlib.Path(path or DEFAULT_SHAPES)
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    raw = data.get("ids") if isinstance(data, dict) else None
    if not isinstance(raw, dict):
        raise BuildError(f"{path}: needs ids")
    found: Dict[str, str] = {}
    for protein_id, accession in raw.items():
        if (not isinstance(protein_id, str) or not ENSEMBL.fullmatch(protein_id)
                or not isinstance(accession, str) or not protein_shape._ACC.fullmatch(accession)):
            raise BuildError(f"{path}: {protein_id!r} -> {accession!r} is not an Ensembl id and one accession")
        found[protein_id] = accession
    return found


def accession_to_store(pinned: dict, protein_id: str, shapes: Dict[str, str]) -> Optional[str]:
    """The Swiss-Prot accession to store for this protein.

    The one Open Targets names, when it names exactly one. When the protein is in more_than_one,
    the shape file's accession, and only when that accession is one of those Open Targets ids.
    Otherwise None. Nothing is guessed."""
    one = pinned["ids"].get(protein_id)
    if one:
        return one
    several = pinned["more_than_one"].get(protein_id) or ()
    named = shapes.get(protein_id)
    if named and named in several:
        return named
    return None


def targets_of(copy: ot_copy.Copy, hand: Optional[Dict[str, dict]] = None) -> Dict[str, dict]:
    """id -> symbol, name (trimmed: some end in a space), UniProt's sentence (protein.py).
    hand (PP-1b, load_symbols): fills an id the copy has no symbol for, marked "from_hand_list";
    the copy always wins where it has a symbol. The sentence is the copy's alone (None without)."""
    found = {}
    for target_id, symbol, name, texts in copy.rows("select id, symbol, name, function_texts from target"):
        found[target_id] = {"symbol": (symbol or "").strip() or None, "name": (name or "").strip(),
                            "sentence": protein.sentence(json.loads(texts) if texts else [])}
    for target_id, entry in (hand or {}).items():
        have = found.get(target_id)
        if have is not None and have["symbol"]:
            continue
        found[target_id] = {"symbol": entry["symbol"], "name": (have or {}).get("name") or entry["name"],
                            "sentence": (have or {}).get("sentence"), "from_hand_list": True}
    return found


class Gathered:
    """Every link a protein page could show, by protein id."""

    def __init__(self):
        self.diseases: Dict[str, Dict[str, int]] = collections.defaultdict(dict)  # protein -> disease -> rank
        self.medicines: Dict[str, Dict[str, Optional[str]]] = collections.defaultdict(dict)  # -> medicine -> direction
        self.listed_by: Dict[str, set] = collections.defaultdict(set)  # protein -> medicines with page_listed
        self.clues: Dict[str, Dict[str, set]] = collections.defaultdict(lambda: collections.defaultdict(set))
        self.pages = 0
        self.medicines_full = 0
        self.shared_symbol_chips = 0  # card chips whose symbol two of that page's top 25 share
        self.shared_symbol_clues = 0  # clue proteins put on two proteins that share a symbol


def gather(pages: pathlib.Path, medicines: pathlib.Path) -> Gathered:
    found = Gathered()
    top_of: Dict[str, Dict[str, set]] = {}  # disease -> symbol -> protein ids, its own top 25
    con = _ro(pages)
    try:
        for row in con.execute("select id, slug, facts, proteins from page where slug is not null order by id"):
            found.pages += 1
            listed = json.loads(row["proteins"])
            symbols: Dict[str, set] = collections.defaultdict(set)
            for rank, p in enumerate(listed, start=1):
                if row["id"] in found.diseases.get(p["id"], {}):
                    raise BuildError(f"{row['id']}: {p['id']} is twice in its top proteins")
                found.diseases[p["id"]][row["id"]] = rank
                symbols[p.get("symbol")].add(p["id"])
            top_of[row["id"]] = symbols
            facts = json.loads(row["facts"])
            for box in P4.PROTEIN_CARDS:  # a card's proteins are always from the page's own top 25
                for card in facts.get(box) or []:
                    for p in card.get("proteins") or []:
                        held = symbols.get(p.get("symbol"), ())
                        if not held:
                            raise BuildError(f"{row['id']}: a card names {p.get('symbol')}, not in its top 25")
                        if len(held) > 1:  # two copies of one gene in that top 25 (CSF2RA, IL3RA)
                            found.shared_symbol_chips += 1
    finally:
        con.close()

    con = _ro(medicines)
    try:
        for row in con.execute("select id, page_listed, proteins, clues from medicine where page = 'full' order by id"):
            found.medicines_full += 1
            mine = json.loads(row["proteins"])
            ids = {p["id"] for p in mine}
            for p in mine:
                found.medicines[p["id"]][row["id"]] = p.get("direction")
                if row["page_listed"]:
                    found.listed_by[p["id"]].add(row["id"])
            for clue in json.loads(row["clues"]):
                symbols = top_of.get(clue["disease_id"])
                if symbols is None:
                    raise BuildError(f"{row['id']}: a New clue on {clue['disease_id']}, which has no page here")
                for p in clue.get("proteins") or []:
                    # a symbol two of that top 25 share (two copies of one gene) is told apart by
                    # the medicine's own proteins; none left stops the build
                    choices = symbols.get(p.get("symbol"), set()) & ids
                    if not choices:
                        raise BuildError(f"{row['id']} on {clue['disease_id']}: the clue's protein "
                                         f"{p.get('symbol')} is not one of the medicine's proteins in that top 25")
                    if len(choices) > 1:  # the medicine acts on both copies (IL3RA): the row goes on each
                        found.shared_symbol_clues += 1
                    for target in choices:
                        found.clues[target][clue["disease_id"]].add(row["id"])
    finally:
        con.close()
    return found


def level_of(protein_id: str, found: Gathered) -> Optional[str]:
    if found.listed_by.get(protein_id):
        return LISTED
    if found.diseases.get(protein_id) or found.medicines.get(protein_id) or found.clues.get(protein_id):
        return UNLISTED
    return None


# ---------------------------------------------------------------- addresses

def bare_slug(symbol: str) -> str:
    return symbol.strip().lower()


def pin_addresses(wanted: Dict[str, str], every_symbol: Dict[str, Optional[str]],
                  existing: Optional[dict] = None) -> dict:
    """{"slugs": {id: slug}} with every id in wanted (id -> symbol). An id already pinned keeps
    its slug for good. A new id gets its symbol in small letters, unless another protein in the
    copy (every_symbol: id -> symbol, the whole target table) has the same, or an older protein
    already has that slug: then the symbol plus its id in small letters."""
    slugs: Dict[str, str] = dict((existing or {}).get("slugs") or {})
    counted = collections.Counter(bare_slug(s) for s in every_symbol.values() if s)
    taken = set(slugs.values())
    for protein_id in sorted(wanted):
        if protein_id in slugs:
            continue
        bare = bare_slug(wanted[protein_id])
        if not SLUG.fullmatch(bare):
            raise BuildError(f"{protein_id}: its symbol {wanted[protein_id]!r} does not make an address")
        slug = f"{bare}-{protein_id.lower()}" if counted[bare] > 1 or bare in taken else bare
        if slug in taken:
            raise BuildError(f"{protein_id}: the address {slug!r} is already taken")
        slugs[protein_id] = slug
        taken.add(slug)
    return {"slugs": dict(sorted(slugs.items()))}


# ------------------------------------------------------------------- rows

def rows_for(found: Gathered, targets: Dict[str, dict], wide: set,
             addresses: Optional[Dict[str, str]]) -> Tuple[Dict[str, dict], Dict[str, int]]:
    """id -> row for every protein that gets a page; and the counts of those that get none.
    addresses None: the slugs pin_addresses would give them, as if none were pinned (tests, and
    the `addresses` command)."""
    every = set(found.diseases) | set(found.medicines) | set(found.clues)
    counts = collections.Counter({key: 0 for key in NO_PAGE_COUNTS})  # each is in the record, 0 too
    eligible: Dict[str, str] = {}
    for protein_id in sorted(every):
        level = level_of(protein_id, found)
        target = targets.get(protein_id)
        if level is None:
            counts["no_page_nothing_to_show"] += 1
        elif target is None or not target["symbol"]:
            counts["no_page_no_symbol"] += 1
            counts[f"no_page_no_symbol_{level}"] += 1
        elif addresses is not None and protein_id not in addresses:
            counts["no_page_no_address"] += 1
        else:
            eligible[protein_id] = level
    if addresses is None:
        addresses = pin_addresses({i: targets[i]["symbol"] for i in eligible},
                                  {i: t["symbol"] for i, t in targets.items()})["slugs"]
    rows: Dict[str, dict] = {}
    for protein_id, level in eligible.items():
        target = targets[protein_id]
        rows[protein_id] = {
            "id": protein_id, "symbol": target["symbol"], "name": target["name"],
            "sentence": target["sentence"], "level": level, "slug": addresses[protein_id],
            "diseases": [(d, rank, int(d in wide)) for d, rank in sorted(found.diseases.get(protein_id, {}).items())],
            "medicines": sorted(found.medicines.get(protein_id, {}).items()),
            "clues": [(d, sorted(m)) for d, m in sorted(found.clues.get(protein_id, {}).items())],
        }
    counts["no_page_on_no_page_in_copy"] = sum(
        1 for t, v in targets.items() if t not in every and not v.get("from_hand_list"))
    if len({r["slug"] for r in rows.values()}) != len(rows):
        raise BuildError("two proteins would share an address")
    return rows, dict(counts)


def _dumps(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def gone_rows(pinned: Dict[str, str], rows: Dict[str, dict], targets: Dict[str, dict]) -> Dict[str, dict]:
    """Ticket OT2 (MAIN 9): slug -> {"protein_id", "symbol", "name"} for every pinned address whose
    protein has no page now. Symbol and name are the copy's (targets_of), "" when it has none."""
    gone: Dict[str, dict] = {}
    for protein_id, slug in sorted(pinned.items()):
        if protein_id in rows:
            continue
        target = targets.get(protein_id) or {}
        gone[slug] = {"protein_id": protein_id, "symbol": target.get("symbol") or "",
                      "name": target.get("name") or ""}
    return gone


def write_rows(out: pathlib.Path, rows: Dict[str, dict], record: Dict[str, str],
               gone: Optional[Dict[str, dict]] = None) -> None:
    out = pathlib.Path(out)
    temporary = out.with_name(out.name + ".part")
    if temporary.exists():
        temporary.unlink()
    lite = sqlite3.connect(temporary)
    lite.executescript(SCHEMA)
    for row in rows.values():
        lite.execute("insert into protein values (?,?,?,?,?,?)",
                     (row["id"], row["slug"], row["symbol"], row["name"], row["sentence"], row["level"]))
        lite.executemany("insert into protein_disease values (?,?,?,?)",
                         [(row["id"], d, rank, w) for d, rank, w in row["diseases"]])
        lite.executemany("insert into protein_medicine values (?,?,?)",
                         [(row["id"], m, direction) for m, direction in row["medicines"]])
        lite.executemany("insert into protein_clue values (?,?,?)",
                         [(row["id"], d, _dumps(m)) for d, m in row["clues"]])
    lite.executemany("insert into gone values (?, ?, ?, ?)",  # ticket OT2
                     [(slug, g["protein_id"], g["symbol"], g["name"]) for slug, g in sorted((gone or {}).items())])
    lite.executemany("insert into protein_uniprot values (?, ?)",  # ticket PROT1
                     [(row["id"], row["uniprot_id"]) for row in rows.values() if row.get("uniprot_id")])
    lite.executemany("insert into build values (?, ?)", sorted(record.items()))
    lite.commit()
    lite.execute("vacuum")
    lite.close()
    os.replace(temporary, out)


def _same_inputs(pages: pathlib.Path, medicines: pathlib.Path, copy_path: pathlib.Path,
                 hand_lists: bool = True) -> Dict[str, str]:
    pages_record, medicines_record = _record(pages), _record(medicines)
    pages_sha, copy_sha = P4.sha256_of(pathlib.Path(pages)), P4.sha256_of(pathlib.Path(copy_path))
    if medicines_record.get("pages_sha256") != pages_sha:
        raise BuildError("medicines.sqlite was built from another pages.sqlite")
    if pages_record.get("copy_sha256") != copy_sha or medicines_record.get("copy_sha256") != copy_sha:
        raise BuildError("pages.sqlite or medicines.sqlite was built from another Open Targets copy")
    if hand_lists and pages_record.get("hand_lists_sha256") != P4.hand_lists_fingerprint():
        raise BuildError("pages.sqlite was built with other hand lists than moonlight/*.json now")
    if medicines_record.get("new_clues", "not built") == "not built":
        raise BuildError("medicines.sqlite holds no New clue rows (built without --clue-links)")
    return {"pages_sha256": pages_sha, "copy_sha256": copy_sha,
            "medicines_sha256": P4.sha256_of(pathlib.Path(medicines)),
            "hand_lists_sha256": pages_record["hand_lists_sha256"],
            "pages_built": pages_record.get("built", ""), "medicines_built": medicines_record.get("built", "")}


def build(pages: pathlib.Path, medicines: pathlib.Path, copy_path: pathlib.Path, out: pathlib.Path,
          log: Callable[[str], None] = print, *, addresses: Optional[pathlib.Path] = None,
          symbols: Optional[pathlib.Path] = DEFAULT_SYMBOLS,
          uniprot: Optional[pathlib.Path] = None,
          shapes: Optional[pathlib.Path] = None) -> Dict[str, str]:
    """addresses: the pinned file. None: every protein that gets a page gets its bare slug (tests).
    symbols: the PP-1b hand list of symbols the copy leaves out. None: none.
    uniprot: ticket PROT1, the pinned Swiss-Prot accessions. None: no ids (tests). The command passes the file.
    shapes: ticket PROT2, protein_shape_ids.json. Used only when uniprot is set. None: that default file."""
    started = time.monotonic()
    inputs = _same_inputs(pages, medicines, copy_path)
    copy = ot_copy.Copy(pathlib.Path(copy_path))
    pinned_uniprot = load_uniprot(uniprot) if uniprot is not None else None
    named_shapes = shape_accessions(shapes) if pinned_uniprot is not None else {}
    if pinned_uniprot is not None and pinned_uniprot["release"] != copy.release:
        raise BuildError(f"UniProt ids are for Open Targets {pinned_uniprot['release']}, "
                         f"the copy is {copy.release}")
    found = gather(pages, medicines)
    pinned = (json.loads(pathlib.Path(addresses).read_text(encoding="utf-8"))["slugs"]
              if addresses is not None else None)
    hand = load_symbols(symbols) if symbols is not None else {}
    targets = targets_of(copy, hand)
    rows, counts = rows_for(found, targets, wide_group_ids(copy), pinned)
    if pinned_uniprot is not None:  # PROT1: the one id. PROT2: the shape file's, when it is one of two or more.
        for protein_id, row in rows.items():
            row["uniprot_id"] = accession_to_store(pinned_uniprot, protein_id, named_shapes)
    gone = gone_rows(pinned, rows, targets) if pinned is not None else {}  # ticket OT2
    record = {
        "release": copy.release, **inputs,
        "built": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "pages": str(found.pages), "medicines_full": str(found.medicines_full),
        "proteins": str(len(rows)),
        "listed": str(sum(r["level"] == LISTED for r in rows.values())),
        "unlisted": str(sum(r["level"] == UNLISTED for r in rows.values())),
        "disease_rows": str(sum(len(r["diseases"]) for r in rows.values())),
        "medicine_rows": str(sum(len(r["medicines"]) for r in rows.values())),
        "clue_rows": str(sum(len(r["clues"]) for r in rows.values())),
        "symbols_in_hand_list": str(len(hand)),
        "symbols_from_hand_list": str(sum(1 for i in rows if targets[i].get("from_hand_list"))),
        "shared_symbol_chips": str(found.shared_symbol_chips),
        "shared_symbol_clues": str(found.shared_symbol_clues),
        **{k: str(v) for k, v in sorted(counts.items())},
        "schema": "pp1-1",
        "gone": str(len(gone)),  # ticket OT2: pinned addresses with no page, a short page each
    }
    if pinned_uniprot is not None:
        record["uniprot_ids"] = str(sum(1 for row in rows.values() if row.get("uniprot_id")))
        record["uniprot_more_than_one"] = str(sum(1 for protein_id in rows if protein_id in pinned_uniprot["more_than_one"]))
    write_rows(out, rows, record, gone)
    log(f"proteins {record['proteins']}: listed {record['listed']}, unlisted {record['unlisted']}; no page: "
        f"{counts.get('no_page_no_symbol', 0)} no symbol, {counts.get('no_page_no_address', 0)} no pinned "
        f"address, {counts.get('no_page_on_no_page_in_copy', 0)} in the copy on no page; "
        f"{time.monotonic() - started:.0f} s")
    return record


# ------------------------------------------------------------------ check

def check(pages: pathlib.Path, medicines: pathlib.Path, proteins: pathlib.Path, copy_path: pathlib.Path,
          render: int = 0, log: Callable[[str], None] = print,
          uniprot: Optional[pathlib.Path] = None,
          shapes: Optional[pathlib.Path] = None) -> List[str]:
    """Problems ([] is a pass). Both ways, every protein, from the files the pages read.
    uniprot: ticket PROT1. When given, the stored accessions must be the ones the build would store
    for this release, including a shape-file accession that is one of two Open Targets ids (PROT2).
    shapes: that shape file. None: protein_shape_ids.json."""
    problems: List[str] = []
    record = _record(proteins)
    inputs = _same_inputs(pages, medicines, copy_path)
    for key in ("pages_sha256", "medicines_sha256", "copy_sha256"):
        if record.get(key) != inputs[key]:
            problems.append(f"proteins.sqlite was built from another {key[:-7]} file")
    found = gather(pages, medicines)
    con = _ro(proteins)
    stored = {r["id"]: dict(r) for r in con.execute("select * from protein")}
    by_table = {}
    for table, cols in (("protein_disease", "disease_id, rank"), ("protein_medicine", "medicine_id, direction"),
                        ("protein_clue", "disease_id, medicines")):
        found_rows = collections.defaultdict(dict)
        for r in con.execute(f"select protein_id, {cols} from {table}"):
            found_rows[r[0]][r[1]] = r[2]
        by_table[table] = found_rows
    if uniprot is not None:
        wanted = load_uniprot(uniprot)
        named_shapes = shape_accessions(shapes)
        if wanted["release"] != record.get("release"):
            problems.append(f"UniProt ids are for {wanted['release']}, this file is {record.get('release')}")
        stored_ids = dict(con.execute("select protein_id, uniprot_id from protein_uniprot"))
        expect = {}
        for protein_id in stored:
            accession = accession_to_store(wanted, protein_id, named_shapes)
            if accession:
                expect[protein_id] = accession
        if stored_ids != expect:
            problems.append("UniProt ids are not the pinned file's for these pages")
        # Ticket PROT2. Two Swiss-Prot ids stay blank unless the shape file names one of them.
        extra = [protein_id for protein_id, accession in stored_ids.items()
                 if protein_id in wanted["more_than_one"]
                 and accession != accession_to_store(wanted, protein_id, named_shapes)]
        if extra:
            problems.append("a protein with two Swiss-Prot accessions was given one the shape file "
                            f"does not name: {extra[:3]}")
    con.close()
    # both ways at once: for every protein with a page, its stored links are exactly what the
    # disease and medicine pages show; and no link is stored for a protein with no page
    for protein_id in stored:
        if by_table["protein_disease"].get(protein_id, {}) != found.diseases.get(protein_id, {}):
            problems.append(f"{protein_id}: its diseases are not the disease pages that show it")
        if by_table["protein_medicine"].get(protein_id, {}) != found.medicines.get(protein_id, {}):
            problems.append(f"{protein_id}: its medicines are not the medicine pages that show it")
        want = {d: _dumps(sorted(m)) for d, m in found.clues.get(protein_id, {}).items()}
        if by_table["protein_clue"].get(protein_id, {}) != want:
            problems.append(f"{protein_id}: its New clue rows are not its medicines' New clue rows")
    for table, links in by_table.items():
        for protein_id in set(links) - set(stored):
            problems.append(f"{protein_id}: {table} rows for a protein with no page")
    every = set(found.diseases) | set(found.medicines)
    missing = [p for p in every if p not in stored and level_of(p, found)]
    log(f"check: {len(stored)} proteins both ways; {len(missing)} shown somewhere with no protein page "
        f"(no symbol or no address); {len(problems)} problems")
    if render:
        problems += check_rendered(pages, medicines, stored, by_table, render, log)
    return problems


def sample_for_render(stored: Dict[str, dict], by_table: dict, n: int) -> List[str]:
    """n proteins, the same every time: the ones the report names, two that share a symbol, then
    evenly through the listed ones (which have medicines) until half are listed, then evenly
    through the unlisted ones, by id."""
    named = ("EGFR", "BMPR2", "SCN8A", "FGFR3", "SOX17", "NR3C1")
    picked = [i for s in named for i, r in sorted(stored.items()) if r["symbol"] == s]
    picked += sorted(i for i, r in stored.items() if "-" + i.lower() in r["slug"])[:2]  # shared symbols

    def evenly(ids: List[str], k: int) -> List[str]:
        ids = [i for i in ids if i not in picked]
        return ids[::max(1, len(ids) // k)][:k] if k > 0 else []
    listed = sorted(i for i, r in stored.items() if r["level"] == LISTED)
    picked += evenly(listed, n // 2 - sum(stored[i]["level"] == LISTED for i in picked))
    picked += evenly(sorted(i for i, r in stored.items() if r["level"] != LISTED), n - len(picked))
    return picked[:n]


def _section(html: str, section_id: str) -> str:
    start = html.find(f'id="{section_id}"')
    if start < 0:
        return ""
    end = html.find("</section>", start)
    return html[start:end]


def check_rendered(pages: pathlib.Path, medicines: pathlib.Path, stored: Dict[str, dict], by_table: dict,
                   n: int, log: Callable[[str], None] = print) -> List[str]:
    """n proteins: every disease page and full medicine page on its row, drawn as the site draws
    them, shows its symbol in its protein section; every clue row's disease is on that medicine
    page's New clue rows; and, the reverse, every disease page and full medicine page that shows
    the symbol in its protein section is on the protein's row."""
    from moonlight import disease_page, medicine_page
    problems: List[str] = []
    disease_pages = disease_page.Pages.open(pathlib.Path(pages))
    medicine_pages = medicine_page.Medicines.open(pathlib.Path(medicines))
    started = time.monotonic()
    drawn = 0
    con = _ro(pages)
    page_ids = [r[0] for r in con.execute("select id from page where slug is not null")]
    con.close()
    mcon = _ro(medicines)
    full_ids = [r[0] for r in mcon.execute("select id from medicine where page = 'full'")]
    mcon.close()
    for protein_id in sample_for_render(stored, by_table, n):
        symbol = stored[protein_id]["symbol"]
        mark = f"<b>{symbol}</b>"
        diseases = set(by_table["protein_disease"].get(protein_id, {}))
        medicines_here = set(by_table["protein_medicine"].get(protein_id, {}))
        # the reverse, from every disease page and full medicine page's own data
        showing = set()
        for disease_id in page_ids:
            row = disease_pages.by_slug(disease_pages.slug_of(disease_id))
            if any(p["id"] == protein_id for p in row["proteins"]):
                showing.add(disease_id)
                if mark not in _section(disease_page.render(row, disease_pages.record), "proteins"):
                    problems.append(f"{symbol}: the {disease_id} page does not draw it in its proteins")
                drawn += 1
        if showing != diseases:
            problems.append(f"{symbol}: disease pages showing it {len(showing)}, on its row {len(diseases)}")
        acting = set()
        for medicine_id in full_ids:
            row = medicine_pages.by_id(medicine_id)
            if any(p["id"] == protein_id for p in row["proteins"]):
                acting.add(medicine_id)
                html = medicine_page.render(row, medicine_pages.record)
                if symbol not in _section(html, "proteins"):
                    problems.append(f"{symbol}: the {medicine_id} page does not draw it in its proteins")
                drawn += 1
                for disease_id, held in by_table["protein_clue"].get(protein_id, {}).items():
                    if medicine_id in json.loads(held) and not any(
                            c["disease_id"] == disease_id for c in row["clues"]):
                        problems.append(f"{symbol}: {medicine_id} has no New clue row for {disease_id}")
        if acting != medicines_here:
            problems.append(f"{symbol}: medicine pages acting on it {len(acting)}, on its row {len(medicines_here)}")
        log(f"  {symbol:10} {stored[protein_id]['level']:8} diseases {len(diseases):5}  medicines "
            f"{len(medicines_here):4}  clue rows {len(by_table['protein_clue'].get(protein_id, {})):5}  "
            f"{'ok' if not [p for p in problems if p.startswith(symbol + ':')] else 'PROBLEM'}")
    log(f"check: drew {drawn} pages for {n} proteins in {time.monotonic() - started:.0f} s; "
        f"{len(problems)} problems")
    return problems


# ------------------------------------------------------------ synonyms

def _post(body: dict) -> dict:
    """The one network call of `synonyms`. Tests replace it."""
    import requests  # only `synonyms` asks the network

    answer = requests.post(GRAPHQL, json=body, timeout=60)
    answer.raise_for_status()
    return answer.json()


def synonyms_of(ids, release: str, post: Callable[[dict], dict] = None) -> Dict[str, List[str]]:
    """Ticket SEARCHP1. id -> its symbolSynonyms then nameSynonyms labels, in Open Targets' order, each
    once (small letters and spaces aside), without the protein's own symbol. BuildError (nothing is
    written) when the API is at another release than `release` or answers with errors."""
    post = post or _post
    version = post({"query": RELEASE_QUERY, "variables": {}})["data"]["meta"]["dataVersion"]
    if f"{version['year']}.{version['month']}" != release:
        raise BuildError(f"Open Targets is at {version['year']}.{version['month']}, the copy at {release}: stop")
    ids = sorted(set(ids))
    found: Dict[str, List[str]] = {}
    for start in range(0, len(ids), SYNONYM_BATCH):
        part = ids[start:start + SYNONYM_BATCH]
        data = post({"query": SYNONYM_QUERY, "variables": {"ids": part, "size": len(part)}})
        if data.get("errors"):
            raise BuildError(f"Open Targets answered with errors: {data['errors']}")
        targets = (data.get("data") or {}).get("targets") or {}
        for target in targets.get("rows") or []:
            seen = {" ".join((target.get("approvedSymbol") or "").split()).casefold()}
            kept = []
            for item in (target.get("symbolSynonyms") or []) + (target.get("nameSynonyms") or []):
                label = " ".join((item.get("label") or "").split())
                if label and label.casefold() not in seen:
                    seen.add(label.casefold())
                    kept.append(label)
            if kept:
                found[target["id"]] = kept
    return found


def write_synonyms(found: Dict[str, List[str]], out: pathlib.Path, release: str) -> None:
    """One protein a line, sorted, so a new release's change reads line by line."""
    head = {"ticket": "SEARCHP1", "release": release,
            "note": ("Open Targets id -> the protein's symbolSynonyms and nameSynonyms (HGNC and UniProt names), from "
                     "Open Targets " + release + " target. Written by scripts/build_proteins.py synonyms. The one "
                     "search finds a protein by them and never shows them.")}
    lines = [f" {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in sorted(found.items())]
    text = json.dumps(head, indent=1, ensure_ascii=False)[:-2] + ',\n "synonyms": {\n' + ",\n".join(
        " " + line for line in lines) + "\n }\n}\n"
    json.loads(text)  # never write a file that does not read back
    temporary = out.with_name(out.name + ".part")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(out)


# ------------------------------------------------------------------- main

def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("build", "check", "addresses"):
        p = sub.add_parser(name)
        p.add_argument("--pages", type=pathlib.Path, default=DEFAULT_PAGES)
        p.add_argument("--medicines", type=pathlib.Path, default=DEFAULT_MEDICINES)
        p.add_argument("--copy", type=pathlib.Path, default=ot_copy.DEFAULT_FILE)
        p.add_argument("--addresses", type=pathlib.Path, default=DEFAULT_ADDRESSES)
        p.add_argument("--symbols", type=pathlib.Path, default=DEFAULT_SYMBOLS)
        if name == "build":
            p.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
        if name == "check":
            p.add_argument("--proteins", type=pathlib.Path, default=DEFAULT_OUT)
            p.add_argument("--render", type=int, default=0, help="also draw the pages of this many proteins")
        if name in ("build", "check"):
            p.add_argument("--uniprot", type=pathlib.Path, default=DEFAULT_UNIPROT,
                           help="Swiss-Prot accessions from Open Targets target proteinIds (ticket PROT1); "
                                "a shape-file accession is kept when Open Targets names two (ticket PROT2)")
    p = sub.add_parser("synonyms")  # ticket SEARCHP1
    p.add_argument("--addresses", type=pathlib.Path, default=DEFAULT_ADDRESSES)
    p.add_argument("--out", type=pathlib.Path, default=DEFAULT_SYNONYMS)
    args = parser.parse_args(argv)
    if args.command == "synonyms":
        release = json.loads(OT_PIN.read_text(encoding="utf-8"))["release"]
        ids = json.loads(args.addresses.read_text(encoding="utf-8"))["slugs"]
        found = synonyms_of(ids, release)
        write_synonyms(found, args.out, release)
        print(f"synonyms: {len(found)} of {len(ids)} pinned proteins have one, "
              f"{sum(len(v) for v in found.values())} names, release {release}")
        return 0
    if args.command == "build":
        record = build(args.pages, args.medicines, args.copy, args.out, addresses=args.addresses,
                       symbols=args.symbols, uniprot=args.uniprot)
        print(json.dumps(record, indent=1))
        print(f"file {args.out.stat().st_size / 2 ** 20:.1f} MiB")
        return 0
    if args.command == "check":
        problems = check(args.pages, args.medicines, args.proteins, args.copy, render=args.render,
                         uniprot=args.uniprot)
        for line in problems[:50]:
            print("PROBLEM", line)
        return 1 if problems else 0
    # protein_addresses.json is one of the hand lists, so pinning changes their fingerprint;
    # the pages and medicines files must still be from the same copy
    _same_inputs(args.pages, args.medicines, args.copy, hand_lists=False)
    copy = ot_copy.Copy(pathlib.Path(args.copy))
    targets = targets_of(copy, load_symbols(args.symbols))
    found = gather(args.pages, args.medicines)
    rows, _ = rows_for(found, targets, set(), None)
    existing = json.loads(args.addresses.read_text(encoding="utf-8")) if args.addresses.is_file() else None
    pinned = pin_addresses({i: r["symbol"] for i, r in rows.items()},
                           {i: t["symbol"] for i, t in targets.items()}, existing)
    args.addresses.write_text(json.dumps(pinned, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"addresses: {len(pinned['slugs'])} pinned "
          f"({len(pinned['slugs']) - len((existing or {}).get('slugs') or {})} new)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
