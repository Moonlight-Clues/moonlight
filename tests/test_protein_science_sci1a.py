"""Ticket SCI1a (MAIN 14). The science build file, protein_science.sqlite.

scripts/build_protein_science.py reads UniProt's human reviewed file (Swiss-Prot, Homo sapiens), pinned by
release, address, size and sha256 in moonlight/protein_science_pin.json, and writes one row per protein page
(listed or unlisted) whose Open Targets id has exactly one accession in protein_uniprot.json "ids".
A protein in more_than_one, or with no accession (EPHB6, IGHG3), gets no row. Ticket SCI3d: unlisted pages
are read too.

Each row: the ids (UniProt, Ensembl from Open Targets, HGNC, AlphaFold), length, mass, at most 5 PDB structures
(SCI0: sharpest resolution first, those with no resolution last, then PDB id A to Z) with structures_total,
and every binding site and active site.

The worked examples are HBB, TP53 and TTN. Ticket SCI3d: the build gives a row to every page with one
accession, so TP53 and TTN get a row as well as HBB.

"Equal UniProt's pinned file": fixtures/sci1a/entries.dat.gz holds the three entries cut byte for byte from the
pinned file; fixtures/sci1a/uniprot_rest_2026_04.json.gz is UniProt's own JSON of the same three entries, same
release (2026_04). The parser reads the flat file; the test reads the JSON, a second format UniProt writes, and
the two must agree on every field. No network.
"""

import gzip
import hashlib
import json
import pathlib
import sqlite3
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402

SCI = helper.load_script("build_protein_science")
PP1 = helper.load_script("build_proteins")

ROOT = helper.ROOT
FIX = ROOT / "fixtures" / "sci1a"
ENTRIES = FIX / "entries.dat.gz"
REST = FIX / "uniprot_rest_2026_04.json.gz"
PIN = ROOT / "moonlight" / "protein_science_pin.json"
UNIPROT_IDS = ROOT / "moonlight" / "protein_uniprot.json"

HBB = ("ENSG00000244734", "P68871")
TP53 = ("ENSG00000141510", "P04637")
TTN = ("ENSG00000155657", "Q8WZ42")
EPHB6 = "ENSG00000106123"
IGHG3 = "ENSG00000211897"
GNAS = "ENSG00000087460"  # three accessions in more_than_one


def _rest() -> dict:
    return json.loads(gzip.decompress(REST.read_bytes()))


def _parsed() -> dict:
    with gzip.open(ENTRIES, "rt", encoding="utf-8") as handle:
        return {entry["uniprot_id"]: entry for entry in SCI.read_entries(handle)}


# ------------------------------------------------------------- what UniProt's JSON says, read independently

def _evidence(items) -> str:
    return ", ".join(e["evidenceCode"] + (f"|{e['source']}:{e['id']}" if e.get("source") else "")
                     for e in items or [])


def _resolution(text: str):
    return None if text == "-" else float(text.removesuffix(" A"))


def _chains(text: str):
    if text == "-":
        return []
    return [part.split("=") for part in text.split(", ")]


def _from_rest(accession: str) -> dict:
    entry = _rest()[accession]
    refs = entry["uniProtKBCrossReferences"]
    one = lambda db: [r["id"] for r in refs if r["database"] == db]  # noqa: E731
    structures = []
    for r in refs:
        if r["database"] != "PDB":
            continue
        p = {x["key"]: x["value"] for x in r["properties"]}
        structures.append({"pdb_id": r["id"], "method": p["Method"], "resolution": _resolution(p["Resolution"]),
                           "chains": _chains(p["Chains"])})
    sites = []
    for f in entry["features"]:
        ligand, part = f.get("ligand") or {}, f.get("ligandPart") or {}
        start, end = f["location"]["start"], f["location"]["end"]
        sites.append({
            "kind": {"Binding site": "binding", "Active site": "active"}[f["type"]],
            "start": start["value"] if start["modifier"] == "EXACT" else None,
            "end": end["value"] if end["modifier"] == "EXACT" else None,
            "ligand": ligand.get("name"), "ligand_id": ligand.get("id"),
            "ligand_label": ligand.get("label"), "ligand_note": ligand.get("note"),
            "ligand_part": part.get("name"), "ligand_part_id": part.get("id"), "ligand_part_note": part.get("note"),
            "note": f.get("description") or None, "evidence": _evidence(f.get("evidences")) or None,
        })
    return {"uniprot_id": entry["primaryAccession"], "hgnc_ids": one("HGNC"), "alphafold_ids": one("AlphaFoldDB"),
            "length": entry["sequence"]["length"], "mass": entry["sequence"]["molWeight"],
            "structures": structures, "sites": sites}


def _kept_from_rest(structures):
    ordered = sorted(structures, key=lambda s: (s["resolution"] is None, s["resolution"] or 0, s["pdb_id"]))
    return ordered[:5]


# ------------------------------------------------------------- 1. the fixture is the pinned file's own bytes

def test_fixture_entries_are_the_ones_recorded():
    recorded = json.loads((FIX / "entries.json").read_text(encoding="utf-8"))["entries"]
    text = gzip.decompress(ENTRIES.read_bytes())
    found = {}
    for chunk in text.split(b"//\n")[:-1]:
        chunk += b"//\n"
        accession = chunk.split(b"\nAC   ", 1)[1].split(b";", 1)[0].decode()
        found[accession] = {"bytes": len(chunk), "sha256": hashlib.sha256(chunk).hexdigest()}
    assert found == recorded
    assert list(found) == [HBB[1], TP53[1], TTN[1]]
    assert {a: _rest()[a]["primaryAccession"] for a in found} == {a: a for a in found}


# ------------------------------------------------------------- 2. the parser equals UniProt, field by field

@pytest.mark.parametrize("accession", [HBB[1], TP53[1], TTN[1]])
def test_parsed_entry_equals_uniprot(accession):
    parsed, wanted = _parsed()[accession], _from_rest(accession)
    for field in ("uniprot_id", "hgnc_ids", "alphafold_ids", "length", "mass", "structures"):
        assert parsed[field] == wanted[field], field
    # location is the flat file's own text, which the JSON does not carry; start and end are compared
    assert [{k: v for k, v in s.items() if k != "location"} for s in parsed["sites"]] == wanted["sites"]


def test_the_worked_numbers_by_hand():
    """Read off the three SQ and DR lines by eye."""
    parsed = _parsed()
    hbb, tp53, ttn = parsed[HBB[1]], parsed[TP53[1]], parsed[TTN[1]]
    assert (hbb["length"], hbb["mass"], hbb["hgnc_ids"], hbb["alphafold_ids"]) == (147, 15998, ["HGNC:4827"], ["P68871"])
    assert (tp53["length"], tp53["mass"], tp53["hgnc_ids"], tp53["alphafold_ids"]) == (393, 43653, ["HGNC:11998"], ["P04637"])
    assert (ttn["length"], ttn["mass"], ttn["hgnc_ids"], ttn["alphafold_ids"]) == (34350, 3816030, ["HGNC:12403"], [])
    assert [s["kind"] for s in ttn["sites"]] == ["active", "binding", "binding"]
    assert (ttn["sites"][1]["start"], ttn["sites"][1]["end"], ttn["sites"][1]["ligand"]) == (32184, 32192, "ATP")
    heme = hbb["sites"][2]
    assert (heme["start"], heme["ligand"], heme["ligand_part"], heme["note"]) == (64, "heme b", "Fe", "distal binding residue")


@pytest.mark.parametrize("accession", [HBB[1], TP53[1], TTN[1]])
def test_at_most_five_structures_sharpest_first(accession):
    parsed, wanted = _parsed()[accession], _from_rest(accession)
    kept = SCI.kept_structures(parsed["structures"])
    assert kept == _kept_from_rest(wanted["structures"])
    assert len(kept) == 5 < len(wanted["structures"])


def test_no_resolution_goes_last():
    rows = [{"pdb_id": "1AAA", "method": "NMR", "resolution": None, "chains": []},
            {"pdb_id": "2BBB", "method": "X-ray", "resolution": 2.5, "chains": []},
            {"pdb_id": "1CCC", "method": "X-ray", "resolution": 2.5, "chains": []},
            {"pdb_id": "3DDD", "method": "EM", "resolution": 1.9, "chains": []}]
    assert [r["pdb_id"] for r in SCI.kept_structures(rows)] == ["3DDD", "1CCC", "2BBB", "1AAA"]


# ------------------------------------------------------------- 3. the build

def _proteins_sqlite(path: pathlib.Path) -> pathlib.Path:
    """A proteins.sqlite written by build_proteins' own writer: HBB, EPHB6, IGHG3 and GNAS listed, TP53 and TTN
    unlisted."""
    def row(pid, symbol, level):
        return {"id": pid, "slug": symbol.lower(), "symbol": symbol, "name": symbol, "sentence": None,
                "level": level, "diseases": [], "medicines": [], "clues": []}
    rows = {r["id"]: r for r in (row(HBB[0], "HBB", "listed"), row(EPHB6, "EPHB6", "listed"),
                                 row(IGHG3, "IGHG3", "listed"), row(GNAS, "GNAS", "listed"),
                                 row(TP53[0], "TP53", "unlisted"), row(TTN[0], "TTN", "unlisted"))}
    PP1.write_rows(path, rows, {"release": "26.12"})
    return path


def _pin_for(path: pathlib.Path) -> dict:
    pin = json.loads(PIN.read_text(encoding="utf-8"))
    data = path.read_bytes()
    pin.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    return pin


@pytest.fixture()
def built(tmp_path):
    proteins = _proteins_sqlite(tmp_path / "proteins.sqlite")
    out = tmp_path / "protein_science.sqlite"
    record = SCI.build(proteins, UNIPROT_IDS, ENTRIES, out, pin=_pin_for(ENTRIES), log=lambda line: None)
    return out, record


def _rows(path: pathlib.Path):
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    try:
        return {t: [dict(r) for r in con.execute(f"select * from {t}")]
                for t in ("build", "protein", "structure", "site")}
    finally:
        con.close()


def test_hbb_tp53_and_ttn_get_a_row(built):
    out, record = built
    rows = _rows(out)
    assert sorted(r["protein_id"] for r in rows["protein"]) == sorted([HBB[0], TP53[0], TTN[0]])
    for table in ("structure", "site"):
        assert {r["protein_id"] for r in rows[table]} == {HBB[0], TP53[0], TTN[0]}
    assert record["listed"] == "4" and record["pages"] == "6" and record["rows"] == "3"
    assert record["no_row_no_accession"] == "2"         # EPHB6, IGHG3
    assert record["no_row_more_than_one"] == "1"        # GNAS
    assert record["no_row_not_in_file"] == "0"


def test_tp53_and_ttn_get_a_row_and_proteins_with_no_accession_do_not(built):
    out, _ = built
    stored = {r["protein_id"] for r in _rows(out)["protein"]}
    assert TP53[0] in stored and TTN[0] in stored
    assert EPHB6 not in stored and IGHG3 not in stored


def test_the_hbb_row_equals_uniprot(built):
    out, _ = built
    rows = _rows(out)
    wanted = _from_rest(HBB[1])
    hbb = next(r for r in rows["protein"] if r["protein_id"] == HBB[0])
    assert hbb == {
        "protein_id": HBB[0], "uniprot_id": HBB[1], "hgnc_id": "HGNC:4827", "alphafold_id": "P68871",
        "length": wanted["length"], "mass": wanted["mass"], "structures_total": len(wanted["structures"]),
    }
    kept = _kept_from_rest(wanted["structures"])
    hbb_structures = [r for r in rows["structure"] if r["protein_id"] == HBB[0]]
    assert [(r["rank"], r["pdb_id"], r["method"], r["resolution"], json.loads(r["chains"])) for r in hbb_structures] \
        == [(n, s["pdb_id"], s["method"], s["resolution"], s["chains"]) for n, s in enumerate(kept, start=1)]
    hbb_sites = [r for r in rows["site"] if r["protein_id"] == HBB[0]]
    stored_sites = [{k: v for k, v in r.items() if k not in ("protein_id", "n", "location")} for r in hbb_sites]
    assert stored_sites == wanted["sites"]
    assert [r["n"] for r in hbb_sites] == list(range(1, len(wanted["sites"]) + 1))
    assert [r["location"] for r in hbb_sites] == ["2", "3", "64", "83", "93", "144"]


def test_the_record_names_the_pinned_file(built):
    _, record = built
    pin = _pin_for(ENTRIES)
    assert record["uniprot_release"] == pin["release"] == "2026_04"
    assert record["uniprot_sha256"] == pin["sha256"]
    assert record["open_targets_release"] == "26.12"
    assert record["licence"] == "CC BY 4.0"


def test_a_file_that_is_not_the_pinned_one_stops_the_build(tmp_path):
    proteins = _proteins_sqlite(tmp_path / "proteins.sqlite")
    out = tmp_path / "protein_science.sqlite"
    pin = _pin_for(ENTRIES)
    pin["sha256"] = "0" * 64
    with pytest.raises(SCI.BuildError, match="sha256"):
        SCI.build(proteins, UNIPROT_IDS, ENTRIES, out, pin=pin, log=lambda line: None)
    assert not out.exists()


def test_a_different_open_targets_release_stops_the_build(tmp_path):
    proteins = tmp_path / "proteins.sqlite"
    PP1.write_rows(proteins, {}, {"release": "26.09"})
    with pytest.raises(SCI.BuildError, match="26.09"):
        SCI.build(proteins, UNIPROT_IDS, ENTRIES, tmp_path / "out.sqlite", pin=_pin_for(ENTRIES),
                  log=lambda line: None)


def test_two_hgnc_ids_store_none():
    """A read-through gene names two HGNC ids. Neither is guessed."""
    assert SCI.one_or_none(["HGNC:1", "HGNC:2"]) is None
    assert SCI.one_or_none(["HGNC:1"]) == "HGNC:1" and SCI.one_or_none([]) is None


# ------------------------------------------------------------- 4. the pin

def test_the_pin():
    pin = json.loads(PIN.read_text(encoding="utf-8"))
    assert pin["ticket"] == "SCI1a"
    assert pin["release"] == "2026_04" and pin["release_date"] == "2026-11-04"
    assert pin["url"] == ("https://ftp.ebi.ac.uk/pub/databases/uniprot/current_release/knowledgebase/"
                          "taxonomic_divisions/uniprot_sprot_human.dat.gz")
    assert pin["sha256"] == "01a6dff2d9cd50910e30e8f6389f236880a1ef3bf4fb3459c667c3e25a9c4cda"
    assert pin["bytes"] == 119015991 and pin["entries"] == 20429
    assert pin["licence"] == "CC BY 4.0" and pin["open_targets_release"] == "26.12"


def test_download_checks_the_pin(tmp_path, monkeypatch):
    """The one network function is replaced; a wrong download is not kept."""
    data = ENTRIES.read_bytes()
    pin = _pin_for(ENTRIES)
    monkeypatch.setattr(SCI, "_get", lambda url, out: out.write_bytes(data))
    path = SCI.download(tmp_path / "f.dat.gz", pin)
    assert path.read_bytes() == data
    monkeypatch.setattr(SCI, "_get", lambda url, out: out.write_bytes(b"not it"))
    with pytest.raises(SCI.BuildError):
        SCI.download(tmp_path / "g.dat.gz", pin)
    assert not (tmp_path / "g.dat.gz").exists()


def test_two_proteins_with_one_shared_accession_each_get_a_row(tmp_path):
    """On 26.12 HBA1 and HBA2 both name P69905 (also SMN1 and SMN2, and the two IL3RA genes). Each protein has
    exactly one accession, so each gets its row. Here two listed ids share HBB's accession."""
    other = "ENSG00000000001"
    ids = json.loads(UNIPROT_IDS.read_text(encoding="utf-8"))
    ids["ids"][other] = HBB[1]
    ids_path = tmp_path / "protein_uniprot.json"
    ids_path.write_text(json.dumps(ids), encoding="utf-8")
    proteins = tmp_path / "proteins.sqlite"
    rows = {p: {"id": p, "slug": s, "symbol": s, "name": s, "sentence": None, "level": "listed",
                "diseases": [], "medicines": [], "clues": []} for p, s in ((HBB[0], "hbb"), (other, "other"))}
    PP1.write_rows(proteins, rows, {"release": "26.12"})
    out = tmp_path / "out.sqlite"
    record = SCI.build(proteins, ids_path, ENTRIES, out, pin=_pin_for(ENTRIES), log=lambda line: None)
    stored = _rows(out)
    assert sorted(r["protein_id"] for r in stored["protein"]) == sorted([HBB[0], other])
    assert {r["uniprot_id"] for r in stored["protein"]} == {HBB[1]}
    assert record["rows"] == "2" and record["shared_accession"] == "1"
    assert len(stored["structure"]) == 10 and len(stored["site"]) == 12


def test_every_protein_page_is_counted_once(built):
    _, record = built
    assert int(record["pages"]) == sum(int(record[k]) for k in
                                       ("rows", "no_row_no_accession", "no_row_more_than_one", "no_row_not_in_file"))
