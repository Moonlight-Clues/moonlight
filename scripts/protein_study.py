"""Ticket PP-1, report part. Study the proteins a protein page could show, before any build.

    python scripts/protein_study.py [--pages moonlight/pages.sqlite]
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

ROOT = pathlib.Path(__file__).resolve().parent.parent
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


def write_trial(path, rows):
    if path.exists():
        path.unlink()
    lite = sqlite3.connect(path)
    lite.execute("create table protein(id text primary key, slug text, symbol text, level text, row text)")
    lite.executemany("insert into protein values (?,?,?,?,?)",
                     [(r["id"], (r["symbol"] or r["id"]).lower(), r["symbol"],
                       r["level"], json.dumps(r, ensure_ascii=False, separators=(",", ":"))) for r in rows])
    lite.commit()
    lite.execute("vacuum")
    lite.close()
    return path.stat().st_size


def _rss_kb():
    with open("/proc/self/status") as f:
        for line in f:
            if line.startswith("VmRSS:"):
                return int(line.split()[1])
    return 0


def memory_of(path, n_queries=2000):
    """RSS growth for: opening the file read-only and serving n random rows (how medicine_page
    serves medicines.sqlite), and, for contrast, loading every row into Python."""
    gc.collect()
    before = _rss_kb()
    con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, check_same_thread=False)
    ids = [r[0] for r in con.execute("select id from protein")]
    random.seed(1)
    for tid in random.choices(ids, k=min(n_queries, len(ids) * 4)):
        json.loads(con.execute("select row from protein where id = ?", (tid,)).fetchone()[0])
    served = _rss_kb() - before
    gc.collect()
    before = _rss_kb()
    everything = {r[0]: json.loads(r[1]) for r in con.execute("select id, row from protein")}
    loaded = _rss_kb() - before
    del everything
    con.close()
    return {"served_from_file_mib": round(served / 1024, 1), "all_in_memory_mib": round(loaded / 1024, 1)}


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
        t0 = time.monotonic()
        size = write_trial(args.out_dir / f"proteins_{name}.sqlite", [rows[t] for t in sorted(ids)])
        files[name] = {"proteins": len(ids), "bytes": size, "mib": round(size / 2 ** 20, 1),
                       "write_s": round(time.monotonic() - t0, 1),
                       **memory_of(args.out_dir / f"proteins_{name}.sqlite")}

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
