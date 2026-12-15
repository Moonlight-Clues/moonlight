"""Ticket SCI0 (MAIN 14): scientist-view data report. Report only. No site code reads this.

For the listed protein pages (the live sitemap-proteins.xml), count how many have, in UniProt's
human reviewed download (uniprot_sprot_human.dat.gz, pinned by sha256 below):
  lab structures   one or more "DR   PDB;" lines (experimental structures in the PDB)
  binding sites    one or more "FT   BINDING" features
  an AlphaFold id  a "DR   AlphaFoldDB;" line
measure the real added size of that data per protein and in total (compact JSON bytes, and the
bytes it adds to a SQLite file built the way scripts/build_proteins.py builds proteins.sqlite),
and list Open Targets 26.12 tractability labels in the order they appear in the release file.

Which accession a protein page uses: the same rule as scripts/build_proteins.py (PROT1, PROT2):
moonlight/protein_uniprot.json "ids"; for a protein in "more_than_one", the accession in
moonlight/protein_shape_ids.json when it is one of those; otherwise no accession.

Run (no network; every input is a local file whose hash is checked first):

    python research/sci0/sci0_report.py \
        --sitemap sitemap-proteins.xml \
        --uniprot uniprot_sprot_human.dat.gz \
        --tractability target_tractability.parquet \
        --out research/sci0

pyarrow is needed only for the tractability file (a build-workflow tool, not in requirements.txt).
"""
import argparse
import collections
import gzip
import hashlib
import json
import os
import pathlib
import re
import sqlite3
import statistics
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]

# The pins. A file that does not match is refused: nothing is counted.
PINS = {
    # UniProt release 2026_04, knowledgebase/taxonomic_divisions/uniprot_sprot_human.dat.gz,
    # Last-Modified Wed, 04 Nov 2026 14:16:55 GMT, 119,015,991 bytes.
    "uniprot_sha256": "01a6dff2d9cd50910e30e8f6389f236880a1ef3bf4fb3459c667c3e25a9c4cda",
    # Open Targets 26.12 output/target_tractability/00000000.parquet; the sha1 is the one in the
    # release's own release_data_integrity file.
    "tractability_sha1": "59fa5db55a0eb26dd390a045b30b58df9ff047d1",
}

SITEMAP_LOC = re.compile(r"<loc>https://moonlightclues\.com/protein/([a-z0-9][a-z0-9-]*)</loc>")


def digest(path, name):
    h = hashlib.new(name)
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ------------------------------------------------------------------ the listed pages

def listed_proteins(sitemap_path):
    """slug -> Open Targets id, for every /protein/<slug> in the sitemap."""
    slugs = SITEMAP_LOC.findall(pathlib.Path(sitemap_path).read_text())
    by_slug = {s: i for i, s in json.loads((ROOT / "moonlight/protein_addresses.json").read_text())["slugs"].items()}
    missing = [s for s in slugs if s not in by_slug]
    if missing or len(set(slugs)) != len(slugs):
        sys.exit(f"sitemap slugs not in protein_addresses.json or repeated: {missing[:5]}")
    return {s: by_slug[s] for s in slugs}


def accession_of():
    """Open Targets id -> the one Swiss-Prot accession its page uses (PROT1, PROT2), or no entry."""
    uni = json.loads((ROOT / "moonlight/protein_uniprot.json").read_text())
    shapes = json.loads((ROOT / "moonlight/protein_shape_ids.json").read_text())["ids"]
    out = dict(uni["ids"])
    for pid, accs in uni.get("more_than_one", {}).items():
        if shapes.get(pid) in accs:
            out[pid] = shapes[pid]
    return out, uni.get("more_than_one", {})


# ------------------------------------------------------------------ UniProt flat file

def read_uniprot(path):
    """accession (primary and secondary) -> entry dict, and the primary accessions in order."""
    entries, by_acc = [], {}
    cur = None
    in_binding = None
    with gzip.open(path, "rt") as f:
        for line in f:
            tag = line[:2]
            if tag == "ID":
                cur = {"id": line.split()[1], "acc": [], "pdb": [], "binding": [], "alphafold": None}
                in_binding = None
            elif tag == "AC":
                cur["acc"] += [a for a in line[5:].replace(";", " ").split()]
            elif line.startswith("DR   PDB;"):
                # DR   PDB; 1MFG; X-ray; 1.25 A; B=1247-1255.
                parts = [p.strip() for p in line[5:].rstrip().rstrip(".").split(";")]
                cur["pdb"].append(parts[1:5])
            elif line.startswith("DR   AlphaFoldDB;"):
                cur["alphafold"] = line[5:].split(";")[1].strip()
            elif line.startswith("FT   BINDING"):
                in_binding = {"at": line[21:].strip(), "ligand": None, "ligand_id": None}
                cur["binding"].append(in_binding)
            elif line.startswith("FT    ") and in_binding is not None:
                q = line[21:].strip()
                if in_binding.get("_open"):  # a quoted value that runs onto this line
                    k = in_binding["_open"]
                    in_binding[k] += " " + q.rstrip('"')
                    if q.endswith('"'):
                        del in_binding["_open"]
                    continue
                for key in ("ligand", "ligand_id"):
                    if q.startswith(f"/{key}="):
                        value = q.split("=", 1)[1]
                        in_binding[key] = value.strip('"')
                        if value.startswith('"') and (len(value) == 1 or not value.endswith('"')):
                            in_binding["_open"] = key
            elif line.startswith("FT   "):
                in_binding = None
            elif tag == "//":
                entries.append(cur)
                for i, a in enumerate(cur["acc"]):
                    if i == 0 or a not in by_acc:  # a primary accession always wins
                        by_acc[a] = cur
                cur, in_binding = None, None
    return entries, by_acc


# ------------------------------------------------------------------ added size

def record_of(entry):
    """What a page would store for one protein: every PDB line's fields, every binding site's
    position and ligand, and the AlphaFold id. Nothing added that UniProt does not send."""
    return {
        "pdb": entry["pdb"],
        "binding": [[b["at"], b["ligand"], b["ligand_id"]] for b in entry["binding"]],
        "alphafold": entry["alphafold"],
    }


def compact(obj):
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode()


def sqlite_bytes(rows):
    """Bytes a new table adds to a SQLite file, built and vacuumed like proteins.sqlite."""
    with tempfile.TemporaryDirectory() as tmp:
        sizes = []
        for with_rows in (False, True):
            p = os.path.join(tmp, f"{with_rows}.sqlite")
            con = sqlite3.connect(p)
            con.execute("create table protein_science(protein_id text primary key, uniprot_id text not null, "
                        "pdb text not null, binding text not null, alphafold text) without rowid")
            if with_rows:
                con.executemany("insert into protein_science values (?, ?, ?, ?, ?)", rows)
            con.commit()
            con.execute("vacuum")
            con.close()
            sizes.append(os.path.getsize(p))
    return sizes[1] - sizes[0]


def spread(values):
    v = sorted(values)
    return {"proteins": len(v), "total": sum(v), "min": v[0], "median": statistics.median(v),
            "mean": round(sum(v) / len(v), 1), "p90": v[int(0.9 * (len(v) - 1))], "max": v[-1]}


# ------------------------------------------------------------------ tractability

def tractability(path, listed_ids):
    import pyarrow.parquet as pq
    rows = pq.read_table(path).to_pylist()
    order, seen = [], set()
    true_all, true_listed, rows_listed = collections.Counter(), collections.Counter(), collections.Counter()
    targets_listed = set()
    for r in rows:
        key = (r["modality"], r["category"])
        if key not in seen:
            seen.add(key)
            order.append(key)
        if r["value"]:
            true_all[key] += 1
        if r["targetId"] in listed_ids:
            targets_listed.add(r["targetId"])
            rows_listed[key] += 1
            if r["value"]:
                true_listed[key] += 1
    return {
        "rows": len(rows),
        "targets": len({r["targetId"] for r in rows}),
        "listed_proteins_with_rows": len(targets_listed),
        "labels": [{"modality": m, "category": c,
                    "true_all_targets": true_all[(m, c)],
                    "listed_rows": rows_listed[(m, c)],
                    "true_listed": true_listed[(m, c)]} for m, c in order],
    }


# ------------------------------------------------------------------ main

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sitemap", required=True)
    ap.add_argument("--uniprot", required=True)
    ap.add_argument("--tractability", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)

    got = {"uniprot_sha256": digest(a.uniprot, "sha256"), "tractability_sha1": digest(a.tractability, "sha1")}
    for k, want in PINS.items():
        if got[k] != want:
            sys.exit(f"{k}: {got[k]} is not the pinned {want}: stop")

    listed = listed_proteins(a.sitemap)
    acc, more = accession_of()
    entries, by_acc = read_uniprot(a.uniprot)

    per, sizes, rows = [], [], []
    for slug, pid in sorted(listed.items(), key=lambda kv: kv[1]):
        a_id = acc.get(pid)
        e = by_acc.get(a_id) if a_id else None
        row = {"protein_id": pid, "slug": slug, "uniprot": a_id,
               "uniprot_entry": e["id"] if e else None,
               "primary_accession": e["acc"][0] if e else None,
               "pdb": len(e["pdb"]) if e else 0,
               "binding_sites": len(e["binding"]) if e else 0,
               "alphafold": e["alphafold"] if e else None,
               "added_bytes": 0}
        if e:
            rec = record_of(e)
            row["added_bytes"] = len(compact(rec))
            rows.append((pid, a_id, compact(rec["pdb"]).decode(), compact(rec["binding"]).decode(), rec["alphafold"]))
            sizes.append(row["added_bytes"])
        per.append(row)

    with_acc = [r for r in per if r["uniprot"]]
    found = [r for r in per if r["uniprot_entry"]]
    pdb_methods = collections.Counter()
    for r in per:
        e = by_acc.get(r["uniprot"]) if r["uniprot"] else None
        for p in (e["pdb"] if e else []):
            pdb_methods[p[1]] += 1
    all_json = b"[" + b",".join(compact(record_of(by_acc[r["uniprot"]])) for r in found) + b"]"

    counts = {
        "ticket": "SCI0",
        "inputs": {
            "listed_pages": "https://moonlightclues.com/sitemap-proteins.xml, sha256 " + digest(a.sitemap, "sha256"),
            "uniprot": "UniProt release 2026_04, uniprot_sprot_human.dat.gz, sha256 " + got["uniprot_sha256"],
            "tractability": "Open Targets 26.12 output/target_tractability/00000000.parquet, sha1 " + got["tractability_sha1"],
            "accession_rule": "moonlight/protein_uniprot.json ids; more_than_one -> protein_shape_ids.json accession when it is one of them",
        },
        "uniprot_entries_in_file": len(entries),
        "listed_pages": len(per),
        "with_accession": len(with_acc),
        "more_than_one_not_resolved": sorted(r["protein_id"] for r in per if not r["uniprot"] and r["protein_id"] in more),
        "no_accession": sorted(r["protein_id"] for r in per if not r["uniprot"]),
        "accession_not_in_file": sorted(r["uniprot"] for r in with_acc if not r["uniprot_entry"]),
        "accession_is_secondary_in_file": sorted(r["uniprot"] for r in found if r["uniprot"] != r["primary_accession"]),
        "with_lab_structures": sum(r["pdb"] > 0 for r in per),
        "with_binding_sites": sum(r["binding_sites"] > 0 for r in per),
        "with_alphafold_id": sum(bool(r["alphafold"]) for r in per),
        "alphafold_id_differs_from_accession": sorted(r["uniprot"] for r in found if r["alphafold"] and r["alphafold"] != r["primary_accession"]),
        "with_all_three": sum(r["pdb"] > 0 and r["binding_sites"] > 0 and bool(r["alphafold"]) for r in per),
        "with_none": sum(r["pdb"] == 0 and r["binding_sites"] == 0 and not r["alphafold"] for r in found),
        "pdb_lines_total": sum(r["pdb"] for r in per),
        "pdb_lines_by_method": dict(pdb_methods.most_common()),
        "binding_sites_total": sum(r["binding_sites"] for r in per),
        "added_size": {
            "json_bytes_per_protein": spread(sizes),
            "json_bytes_all_one_file": len(all_json),
            "json_bytes_all_gzip9": len(gzip.compress(all_json, 9, mtime=0)),
            "sqlite_bytes_added": sqlite_bytes(rows),
            "largest": sorted(((r["added_bytes"], r["slug"]) for r in found), reverse=True)[:10],
        },
        "tractability": tractability(a.tractability, set(listed.values())),
    }
    out = pathlib.Path(a.out)
    (out / "sci0_counts.json").write_text(json.dumps(counts, indent=1) + "\n")
    with open(out / "sci0_per_protein.tsv", "w") as f:
        cols = list(per[0])
        f.write("\t".join(cols) + "\n")
        for r in per:
            f.write("\t".join("" if r[c] is None else str(r[c]) for c in cols) + "\n")
    print(json.dumps({k: v for k, v in counts.items() if k != "tractability"}, indent=1))


if __name__ == "__main__":
    main()
