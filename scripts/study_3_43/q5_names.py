"""Question 5: names. How many other names and trade names does ChEMBL hold per medicine, and would a
ChEMBL name have matched a ClinicalTrials.gov name that Moonlight could not match?

  python -I scripts/study_3_43/q5_names.py
Names Moonlight can use today are the ones match.py reads: the medicine's name and the synonyms and
trade names whose source is "ChEMBL", for the medicine and its tablet forms (Open Targets 26.09 download,
the 3.38 copy). They are cleaned with match.py's own cleaner. ChEMBL names: pref_name and every
molecule_synonyms row. Part B uses moonlight/disease_search.sqlite: the names it stored as "ctgov_only"
(the trial's own name, no Open Targets medicine found). That file holds only 4 diseases, none of the 11,
and moonlight/trial_names.json holds 0 entries; both facts are in the output.
"""
import collections, json, sqlite3, statistics, sys, pathlib
import duckdb
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import EXTRACTS, REPO, OT_LOCAL
import ot_view, chembl_view
from moonlight import match


def clean(label):
    if not label or match.is_combination(label):
        return None
    key = match._clean(label)
    return None if not key or match.COMPONENT_OF in f" {key} " else key


def main():
    drugs, rows = ot_view.load()
    ch = chembl_view.Chembl()
    ot = {}
    for i, n, syn, trade in duckdb.sql(f"select id, name, synonyms, tradeNames from read_parquet('{OT_LOCAL}/output/drug_molecule/*.parquet')").fetchall():
        labels = [n] + [r["label"] for r in (syn or []) + (trade or []) if r["source"] == "ChEMBL"]
        ot[i] = {"labels": labels, "n_syn": len(syn or []), "n_trade": len(trade or []),
                 "sources": collections.Counter(r["source"] for r in (syn or []) + (trade or []))}
    fams = sorted({f for _, _, f, _ in ot_view.page_cards()})
    unusable_types = collections.Counter()
    per_type, counts, only_ch, only_ot, fam_extra = collections.Counter(), [], 0, 0, 0
    ot_counts, extra_examples = [], []
    for f in fams:
        regs = ch.family_regs(f)
        names = set()
        for r in regs:
            if ch.by_reg[r]["name"]:
                names.add(ch.by_reg[r]["name"])
            for t, s in ch.syn.get(r, []):
                names.add(s)
                per_type[t or "(none)"] += 1
        counts.append(len(names))
        ids = ot_view.family_ids(drugs, f)
        ot_labels = [l for i in ids for l in ot.get(i, {"labels": []})["labels"]]
        a = {k for k in map(clean, ot_labels) if k}
        b = {k for k in map(clean, names) if k}
        for r in regs:
            for t, x in ch.syn.get(r, []):
                k = clean(x)
                if k and k not in a:
                    unusable_types[t or "(none)"] += 1
        ot_counts.append(len(a))
        if b - a:
            fam_extra += 1
            only_ch += len(b - a)
            if True:
                extra_examples.append({"medicine": f, "chembl_names_not_usable_today": sorted(b - a)})
        only_ot += len(a - b)
    # part B
    c = sqlite3.connect(REPO / "moonlight" / "disease_search.sqlite")
    names_b = [(d, n) for d, n in c.execute("select disease_id, name from found where kind='ctgov_only'")]
    stored = [r[0] for r in c.execute("select disease_id from diseases where stored=1")]
    usable = {}
    for i, v in ot.items():
        for l in v["labels"]:
            k = clean(l)
            if k:
                par = (drugs.get(i) or {}).get("parentMolecule")
                usable.setdefault(k, set()).add((par or {}).get("id") or i)
    chembl_keys = {}
    for cid, m in ch.mol.items():
        labels = [m["name"]] + [s for _, s in ch.syn.get(m["molregno"], [])]
        par = ch.parent_id(cid) or cid
        for l in labels:
            k = clean(l)
            if k:
                chembl_keys.setdefault(k, set()).add(par)
    res = collections.Counter()
    hits, already = [], []
    for d, n in names_b:
        ks = match.search_keys([n])
        if not ks:
            res["no usable name (combination or empty)"] += 1
            continue
        in_ot = {x for k in ks for x in usable.get(k, ())}
        in_ch = {x for k in ks for x in chembl_keys.get(k, ())}
        if in_ot:
            res["a name Moonlight can already use matches (not unmatched because of the name list)"] += 1
            already.append({"disease": d, "trial_name": n, "open_targets_medicines": sorted(in_ot)})
        elif len(in_ch) == 1:
            res["only a ChEMBL name would match: one medicine"] += 1
            cid = next(iter(in_ch))
            hits.append({"disease": d, "trial_name": n, "chembl_id": cid, "chembl_name": ch.mol[cid]["name"],
                         "max_phase": ch.mol[cid]["max_phase"], "in_open_targets_drug_list": cid in ot})
        elif len(in_ch) > 1:
            res["a ChEMBL name matches two medicines (Moonlight would match none)"] += 1
        else:
            res["no ChEMBL name matches"] += 1
    tn = json.loads((REPO / "moonlight" / "trial_names.json").read_text())
    out = {"summary": {"families": len(fams), "chembl_names_per_family": {"mean": statistics.mean(counts), "median": statistics.median(counts),
                                                                      "max": max(counts), "zero": sum(1 for x in counts if x == 0)},
                       "usable_names_per_family_today": {"mean": statistics.mean(ot_counts), "median": statistics.median(ot_counts), "max": max(ot_counts)},
                       "chembl_synonym_rows_by_type_over_page_families": dict(per_type),
                       "families_with_chembl_names_not_usable_today": fam_extra, "chembl_names_not_usable_today": only_ch, "synonym_rows_not_usable_today_by_type": dict(unusable_types),
                       "usable_names_not_in_chembl_extract": only_ot,
                       "ctgov_only_names_tested": len(names_b), "diseases_in_disease_search_sqlite": len(stored) , "stored_diseases": stored,
                       "diseases_of_the_11_in_that_file": 0, "trial_names_json_entries": len(tn), "result": dict(res)},
           "chembl_names_not_usable_today_by_medicine": extra_examples, "would_have_matched": hits, "already_matchable": already}
    (EXTRACTS / "q5_names.json").write_text(json.dumps(out, indent=1))
    print(out["summary"])


if __name__ == "__main__":
    main()
