"""Ticket PP-1, report part. Study the proteins a protein page could show, before any build.

    python docs/pp1/protein_study.py [--pages moonlight/pages.sqlite]
                                    [--medicines moonlight/medicines.sqlite]
                                    [--copy moonlight/moonlight_ot.sqlite]
                                    [--out-dir DIR]

Reads only files the image already builds (pages.sqlite, medicines.sqlite) and the
Open Targets copy they were built from. Writes nothing into moonlight/. It writes trial
files into --out-dir so their size and memory can be measured, and prints one JSON report.

The sets (a protein is an Open Targets target id; its address would be its symbol):

    on_pages     in at least one disease page's top-proteins box (pages.proteins) or on a
                 card's protein list (Approved, narrower, wider group, In trials), on a page
                 that has an address
    medicines    at least one medicine with a full medicine page lists it under its proteins
                 (medicines.sqlite, page = 'full')
    neither      in the copy's target table, but in neither set above

Proposed "listed": at least one medicine acting on it has page_listed = 1 (a card on the main
Approved list of some disease page). Unlisted: shows something but is not listed. No page:
nothing to show (EMP1).

This is a study, not the build. Nothing here is served.
"""

import argparse
import collections
import gc
import json
import os
import pathlib
import random
import resource
import sqlite3
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent  # docs/pp1/ -> the repo
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("MOONLIGHT_FIRESTORE_CACHE", "0")

from moonlight import medicine_page, ot_copy, protein  # noqa: E402

CARD_BOXES = ("approved", "narrower", "wider_group", "being_studied")


def _ro(path):
    con = sqlite3.connect(f"{pathlib.Path(path).resolve().as_uri()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def wide_group_ids(copy):
    import build_medicines
    return build_medicines.wide_group_ids(copy)


def gather(pages_path, medicines_path, copy_path):
    copy = ot_copy.Copy(pathlib.Path(copy_path))
    targets = {r[0]: {"symbol": r[1], "name": (r[2] or "").strip(), "texts": json.loads(r[3]) if r[3] else []}
               for r in copy.rows("select id, symbol, name, function_texts from target")}
    by_symbol = collections.defaultdict(list)
    for tid, t in targets.items():
        by_symbol[t["symbol"]].append(tid)
    wide = wide_group_ids(copy)

    proteins = collections.defaultdict(lambda: {"top": [], "card_diseases": set(), "medicines": [], "clues": []})
    card_symbols_unknown = collections.Counter()
    card_symbols_shared = collections.Counter()
    pages = _ro(pages_path)
    n_pages = 0
    for row in pages.execute("select id, slug, name, level, facts, proteins from page where slug is not null"):
        n_pages += 1
        for rank, p in enumerate(json.loads(row["proteins"]), start=1):
            proteins[p["id"]]["top"].append({"disease_id": row["id"], "disease_slug": row["slug"],
                                             "disease_name": row["name"], "rank": rank,
                                             "wide": row["id"] in wide})
        top_ids = {p["symbol"]: p["id"] for p in json.loads(row["proteins"])}
        facts = json.loads(row["facts"])
        for box in CARD_BOXES:
            for card in facts.get(box) or []:
                for p in card.get("proteins") or []:
                    symbol = p.get("symbol")
                    tid = top_ids.get(symbol)
                    if tid is None:
                        ids = by_symbol.get(symbol, [])
                        if len(ids) == 1:
                            tid = ids[0]
                        elif ids:
                            card_symbols_shared[symbol] += 1
                            continue
                        else:
                            card_symbols_unknown[symbol] += 1
                            continue
                    proteins[tid]["card_diseases"].add(row["id"])
    pages.close()

    meds = _ro(medicines_path)
    unknown_medicine_targets = set()
    for row in meds.execute("select id, slug, name, page, page_listed, forms, proteins, diseases, extra, clues "
                            "from medicine where page = 'full'"):
        diseases = json.loads(row["diseases"])
        extra = json.loads(row["extra"])
        main, wide_box = medicine_page.split_approved(diseases, extra.get("wide_groups"))
        clues = json.loads(row["clues"])
        for p in json.loads(row["proteins"]):
            if p["id"] not in targets:
                unknown_medicine_targets.add(p["id"])
            proteins[p["id"]]["medicines"].append({
                "id": row["id"], "slug": row["slug"], "name": row["name"], "direction": p["direction"],
                "page_listed": row["page_listed"], "forms": json.loads(row["forms"]),
                "approved": [{"id": e["disease_id"], "slug": e["disease_slug"], "name": e["disease_name"]}
                             for e in main],
                "approved_wide": [{"id": e["disease_id"], "slug": e["disease_slug"], "name": e["disease_name"]}
                                  for e in wide_box]})
            symbol = p.get("symbol")
            for clue in clues:
                if any(q.get("symbol") == symbol for q in clue.get("proteins") or []):
                    proteins[p["id"]]["clues"].append({"disease_id": clue["disease_id"],
                                                       "disease_slug": clue["disease_slug"],
                                                       "disease_name": clue["disease_name"],
                                                       "medicine_id": row["id"], "medicine_slug": row["slug"],
                                                       "medicine_name": row["name"]})
    meds.close()
    return targets, wide, dict(proteins), {
        "pages_with_address": n_pages,
        "card_symbols_unknown": dict(card_symbols_unknown), "card_symbols_shared": dict(card_symbols_shared),
        "medicine_targets_not_in_copy": sorted(unknown_medicine_targets)}


def row_of(tid, targets, found):
    t = targets.get(tid) or {"symbol": None, "name": "", "texts": []}
    top = sorted(found["top"], key=lambda e: (e["rank"], e["disease_name"].casefold(), e["disease_id"]))
    clues = sorted({(c["disease_id"], c["medicine_id"]): c for c in found["clues"]}.values(),
                   key=lambda c: (c["disease_name"].casefold(), c["medicine_name"].casefold()))
    return {
        "id": tid, "symbol": t["symbol"], "name": t["name"], "sentence": protein.sentence(t["texts"]),
        "medicines": sorted(found["medicines"], key=lambda m: (m["name"].casefold(), m["id"])),
        "diseases": [e for e in top if not e["wide"]],
        "wide_groups": [e for e in top if e["wide"]],
        "clues": clues,
    }


def classify(row):
    if any(m["page_listed"] for m in row["medicines"]):
        return "listed"
    if row["medicines"] or row["diseases"] or row["wide_groups"] or row["clues"]:
        return "unlisted"
    return "none"


CLUE_SHAPES = ("every_clue_row", "clues_by_disease", "no_clues")


def write_trial(path, rows, clues="every_clue_row"):
    """A trial file, one table per kind of link. Names, forms and Approved diseases are not
    copied: a page would read them from medicines.sqlite and pages.sqlite, as the disease and
    medicine pages do, so the protein file holds ids only and cannot drift from them."""
    if path.exists():
        path.unlink()
    lite = sqlite3.connect(path)
    lite.executescript("""
        create table protein(id text primary key, slug text, symbol text, name text, sentence text, level text);
        create table protein_disease(protein_id text, disease_id text, rank integer, wide integer,
                                     primary key (protein_id, disease_id)) without rowid;
        create table protein_medicine(protein_id text, medicine_id text, direction text,
                                      primary key (protein_id, medicine_id)) without rowid;
        create table protein_clue(protein_id text, disease_id text, medicine_id text,
                                  primary key (protein_id, disease_id, medicine_id)) without rowid;""")
    for r in rows:
        lite.execute("insert into protein values (?,?,?,?,?,?)", (
            r["id"], (r["symbol"] or r["id"]).lower(), r["symbol"], r["name"], r["sentence"], r["level"]))
        lite.executemany("insert or ignore into protein_disease values (?,?,?,?)",
                         [(r["id"], e["disease_id"], e["rank"], int(e["wide"])) for e in r["diseases"] + r["wide_groups"]])
        lite.executemany("insert or ignore into protein_medicine values (?,?,?)",
                         [(r["id"], m["id"], m["direction"]) for m in r["medicines"]])
        if clues == "every_clue_row":
            pairs = [(r["id"], c["disease_id"], c["medicine_id"]) for c in r["clues"]]
        elif clues == "clues_by_disease":
            pairs = [(r["id"], d, "") for d in sorted({c["disease_id"] for c in r["clues"]})]
        else:
            pairs = []
        lite.executemany("insert or ignore into protein_clue values (?,?,?)", pairs)
    lite.commit()
    lite.execute("vacuum")
    lite.close()
    return path.stat().st_size


MEMORY_PROBE = """
import json, random, sqlite3, sys
def rss():
    for line in open("/proc/self/status"):
        if line.startswith("VmRSS:"):
            return int(line.split()[1]) / 1024
base = rss()
con = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
ids = [r[0] for r in con.execute("select id from protein")]
worst = [r[0] for r in con.execute("select id from protein where symbol in ('SCN8A', 'EGFR', 'FGFR3', 'NR3C1')")]
random.seed(1)
for pid in worst + random.choices(ids, k=3000):
    for table in ("protein_disease", "protein_medicine", "protein_clue"):
        con.execute(f"select * from {table} where protein_id = ?", (pid,)).fetchall()
print(json.dumps({"growth_mib": round(rss() - base, 1),
                  "python_alone_mib": round(base, 1)}))
"""


def memory_of(path):
    """In a fresh process: open the file read-only (as medicine_page opens medicines.sqlite) and
    serve the four biggest proteins and 3,000 random ones. RSS growth. (Peak is not read here:
    a child started from this big process reports the parent's high-water mark.)"""
    import subprocess
    out = subprocess.run([sys.executable, "-I", "-c", MEMORY_PROBE, str(path)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pages", type=pathlib.Path, default=ROOT / "moonlight" / "pages.sqlite")
    parser.add_argument("--medicines", type=pathlib.Path, default=ROOT / "moonlight" / "medicines.sqlite")
    parser.add_argument("--copy", type=pathlib.Path, default=ot_copy.DEFAULT_FILE)
    parser.add_argument("--out-dir", type=pathlib.Path, required=True)
    args = parser.parse_args(argv)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    started = time.monotonic()
    targets, wide, found, notes = gather(args.pages, args.medicines, args.copy)
    on_pages = {t for t, f in found.items() if f["top"] or f["card_diseases"]}
    with_medicine = {t for t, f in found.items() if f["medicines"]}
    on_card_not_top = {t for t, f in found.items() if f["card_diseases"] and not f["top"]}
    every = set(targets) | set(found)
    neither = every - on_pages - with_medicine
    empty = {"top": [], "card_diseases": set(), "medicines": [], "clues": []}
    rows = {t: row_of(t, targets, found.get(t, empty)) for t in every}
    for r in rows.values():
        r["level"] = classify(r)
    gather_s = time.monotonic() - started

    levels = collections.Counter(r["level"] for r in rows.values())
    sets = {"on_pages": on_pages, "medicines": with_medicine, "on_pages_or_medicines": on_pages | with_medicine,
            "everything_in_copy": every}
    files = {}
    for name, ids in sets.items():
        files[name] = {"proteins": len(ids)}
        for shape in CLUE_SHAPES:
            t0 = time.monotonic()
            path = args.out_dir / f"proteins_{name}_{shape}.sqlite"
            size = write_trial(path, [rows[t] for t in sorted(ids)], shape)
            files[name][shape] = {"mib": round(size / 2 ** 20, 1), "write_s": round(time.monotonic() - t0, 1),
                                  **memory_of(path)}
    clue_rows = sorted(((len(r["clues"]), len({c["disease_id"] for c in r["clues"]}), r["symbol"] or r["id"])
                        for r in rows.values()), reverse=True)

    symbols = collections.Counter((rows[t]["symbol"] or "").lower() for t in on_pages | with_medicine)
    shared = sorted(s for s, n in symbols.items() if n > 1 and s)
    no_symbol = sorted(t for t in on_pages | with_medicine if not rows[t]["symbol"])
    with_sentence = sum(1 for t in on_pages | with_medicine if rows[t]["sentence"])
    report = {
        "counts": {
            "targets_in_copy": len(targets),
            "on_pages": len(on_pages), "on_pages_top_box": sum(1 for t in on_pages if found[t]["top"]),
            "on_a_card_but_not_in_any_top_box": len(on_card_not_top),
            "with_medicine_full_page": len(with_medicine),
            "with_medicine_and_on_pages": len(with_medicine & on_pages),
            "with_medicine_not_on_pages": len(with_medicine - on_pages),
            "on_pages_no_medicine": len(on_pages - with_medicine),
            "neither": len(neither),
            "union": len(on_pages | with_medicine),
        },
        "levels_proposed": dict(levels),
        "listed_with_clue_rows": sum(1 for r in rows.values() if r["level"] == "listed" and r["clues"]),
        "unlisted_with_clue_rows": sum(1 for r in rows.values() if r["level"] == "unlisted" and r["clues"]),
        "union_with_sentence": with_sentence,
        "union_shared_lowercase_symbols": shared,
        "union_without_symbol": no_symbol,
        "files": files,
        "clue_rows_total": sum(n for n, _d, _s in clue_rows),
        "clue_disease_rows_total": sum(d for _n, d, _s in clue_rows),
        "clue_rows_biggest": clue_rows[:8],
        "clue_rows_by_disease_biggest": sorted(clue_rows, key=lambda x: -x[1])[:8],
        "diseases_per_protein_max": max(len(r["diseases"]) + len(r["wide_groups"]) for r in rows.values()),
        "gather_s": round(gather_s, 1),
        "peak_mib": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
        "notes": notes,
        "wide_group_ids": len(wide),
        "examples": {s: rows[t] for s in ("EGFR", "SOX17", "BMPR2", "SPEM3")
                     for t in every if rows[t]["symbol"] == s},
    }
    json.dump(report, sys.stdout, indent=1, ensure_ascii=False, default=sorted)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
