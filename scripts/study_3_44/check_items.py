"""Steps 2 and 3: check every hand-list item against the newest ChEMBL release and keep only those still wrong.

  python -I scripts/study_3_44/check_items.py
Reads (read only): moonlight/salt_parents.json, moonlight/withdrawals.json, moonlight/corrections.json, the
ChEMBL extract of the newest release ($WORK/chembl37_extract.sqlite, ChEMBL 37, see newest_release.json),
and Open Targets' disease table (names and MeSH/EFO cross-references). Writes
  report_items.csv                      (top of the repo) one row per item kept
  fixtures/chembl_3_44/not_kept.csv     items not kept, each with the reason
  fixtures/chembl_3_44/summary.json
A source is never added: moonlight_source is the link already in the hand list. The ChEMBL columns
say what ChEMBL says (its own table rows and its own references). Stops if a hand-list entry has no https link.
"""
import collections, csv, json, re, sqlite3, sys, pathlib
import duckdb
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import REPO, OUT, DB, OT_LOCAL, CHEMBL_DIR

M = REPO / "moonlight"
RELEASE = "ChEMBL 37"
salts = json.loads((M / "salt_parents.json").read_text())
withdrawals = json.loads((M / "withdrawals.json").read_text())
corrections = json.loads((M / "corrections.json").read_text())
for what, link in ([("salt_parents " + e["id"], e.get("source")) for e in salts.values()]
                   + [("withdrawals " + e["id"], e.get("source")) for e in withdrawals]
                   + [("corrections " + e["id"], e.get("label")) for e in corrections]):
    if not str(link or "").startswith("https://"):
        sys.exit(f"STOP: hand-list entry {what} has no source link")

c = sqlite3.connect(DB)
mol = {r[1]: r for r in c.execute("select molregno, chembl_id, pref_name, withdrawn_flag, max_phase from molecule_dictionary")}  # by chembl id
by_reg = {r[0]: r for r in mol.values()}
hier = {r[0]: (r[1], r[2]) for r in c.execute("select molregno, parent_molregno, active_molregno from molecule_hierarchy")}
children = collections.defaultdict(list)
for reg, (par, act) in hier.items():
    if par is not None and par != reg:
        children[par].append(reg)
ind = collections.defaultdict(list)
for row in c.execute("select drugind_id, molregno, max_phase_for_ind, mesh_id, mesh_heading, efo_id, efo_term from drug_indication"):
    ind[row[1]].append(row)
refs = collections.defaultdict(list)
for did, rt, rid, url in c.execute("select drugind_id, ref_type, ref_id, ref_url from indication_refs"):
    refs[did].append((rt, rid, url))
warn = collections.defaultdict(list)
for reg, wt, wc, wy, wcountry in c.execute("select molregno, warning_type, warning_class, warning_year, warning_country from drug_warning"):
    warn[reg].append((wt, wc, wy, wcountry))
box = {r[0]: r[1] for r in c.execute("select molregno, black_box_warning from molecule_dictionary")}


def family(cid):
    reg = mol[cid][0] if cid in mol else None
    if reg is None:
        return set()
    par = hier.get(reg, (reg, None))[0] or reg
    return {par, reg} | set(children.get(par, []))


# disease names and every id each disease is known by
def words(text):
    return frozenset(re.findall(r"[a-z0-9]+", (text or "").casefold()))


dis, keys, names = {}, {}, {}
for did, name, x, o, syn in duckdb.sql(f"select id, name, dbXRefs, obsoleteXRefs, synonyms from read_parquet('{OT_LOCAL}/output/disease/*.parquet')").fetchall():
    dis[did] = name
    names[did] = {words(name)}  # the disease's own name only; exact synonyms are too loose (one lists Lambert-Eaton for myasthenia gravis)
    k = {did.replace("_", ":")}
    for ref in list(x or []) + list(o or []):
        head = ref.split(":", 1)[0].upper()
        if head in ("MESH", "EFO", "MONDO"):
            k.add(head + ":" + ref.split(":", 1)[1])
    keys[did] = k

kept, dropped, held, removed = [], [], [], []
SEND_WITHDRAWALS = False  # Kashish, 30 Nov 2026: the withdrawal rows are taken out of the report
SETID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def same_label(item):
    """yes if the DailyMed setid in moonlight_source is also among the setids of ChEMBL's own references for its row."""
    mine = re.search(r"setid=(" + SETID.pattern + ")", item.get("moonlight_source", ""))
    if not mine:
        return "no"
    return "yes" if mine.group(1) in set(SETID.findall(item.get("chembl_own_reference", "").lower())) else "no"


COLS = ["item", "kind", "hand_list_id", "hand_list_date", "chembl_release", "chembl_molecule_id", "medicine_name", "moonlight_medicine_id",
        "disease_id", "disease_name", "what_chembl_says", "what_the_hand_list_says", "moonlight_source", "chembl_table_and_row", "chembl_own_reference", "same_label_as_chembl"]

# ---- a. salts -------------------------------------------------------------------------------------
for sid, e in salts.items():
    row = mol.get(sid)
    par = mol.get(e["parent"])
    reg = row[0] if row else None
    h = hier.get(reg)
    own = bool(h) and h[0] == reg
    linked = par is not None and reg in children.get(par[0], [])
    via_active = bool(h) and par is not None and h[1] == par[0]  # ChEMBL links it to the medicine through active_molregno
    other = bool(h) and h[0] not in (None, reg) and not linked
    item = {"kind": "salt without parent link", "hand_list_id": e["id"], "hand_list_date": e["date"], "chembl_release": RELEASE,
            "chembl_molecule_id": sid, "medicine_name": row[2] if row else "", "moonlight_medicine_id": e["parent"], "disease_id": "", "disease_name": "",
            "what_the_hand_list_says": f"Moonlight's hand list (report {e['report']}) names {e['parent_name']} ({e['parent']}) as the medicine this salt form belongs to.",
            "moonlight_source": e["source"], "chembl_own_reference": ""}
    if row and own and not linked and not via_active:
        parent_children = [by_reg[r][1] for r in children.get(par[0], [])] if par else []
        item["what_chembl_says"] = (f"molecule_hierarchy gives {sid} as its own parent (parent_molregno equals its own molregno); "
                                    f"{e['parent']} ({par[2] if par else 'not found'}) has {len(parent_children)} molecule(s) filed under it, and {sid} is not one of them.")
        item["chembl_table_and_row"] = f"molecule_hierarchy molregno={reg} parent_molregno={h[0]} active_molregno={h[1]}"
        kept.append(item)
    else:
        item["reason"] = ("salt not in ChEMBL 37" if not row else "ChEMBL 37 links it to the parent" if linked else
                  "ChEMBL 37 links it to the medicine through active_molregno" if via_active else
                          "ChEMBL 37 gives it another parent" if other else "no hierarchy row")
        dropped.append(item)

# ---- b. withdrawals --------------------------------------------------------------------------------
defn = ""
txt = (CHEMBL_DIR / "schema_documentation.txt").read_text(errors="replace")
m = re.search(r"WITHDRAWN_FLAG\s+NUMBER\s+NOT NULL\s+(.*)", txt)
if m:
    defn = " ".join(m.group(1).split())
for e in withdrawals:
    cid = e["medicine_id"]
    row = mol.get(cid)
    regs = family(cid)
    flag = any((by_reg[r][3] or 0) == 1 for r in regs)
    wd = [w for r in regs for w in warn.get(r, []) if (w[0] or "").strip().lower() == "withdrawn"]
    others = sorted({w[0] for r in regs for w in warn.get(r, []) if w[0]})
    item = {"kind": "withdrawn but no withdrawn flag or warning", "hand_list_id": e["id"], "hand_list_date": e["date"], "chembl_release": RELEASE,
            "chembl_molecule_id": cid, "medicine_name": row[2] if row else "", "moonlight_medicine_id": cid, "disease_id": e["disease_id"],
            "disease_name": dis.get(e["disease_id"], ""),
            "what_the_hand_list_says": "Moonlight's hand list records a withdrawal for this medicine" + (f" (region: {e['region']})" if e.get("region") else "") + f", entered {e['date']}.",
            "moonlight_source": e["source"], "chembl_own_reference": ""}
    if row and not flag and not wd:
        item["what_chembl_says"] = (f"molecule_dictionary.withdrawn_flag = {row[3]} and no drug_warning row of type Withdrawn for {cid}"
                                    + (f" or its family; other warning types present: {', '.join(others)}" if others else "; no warning of any type")
                                    + f". ChEMBL defines the flag as: {defn}")
        item["chembl_table_and_row"] = f"molecule_dictionary molregno={row[0]} withdrawn_flag={row[3]}"
        (kept if SEND_WITHDRAWALS else removed).append(item)
    else:
        item["reason"] = "medicine not in ChEMBL 37" if not row else "ChEMBL 37 has a withdrawn flag or warning"
        dropped.append(item)

# ---- c. corrections --------------------------------------------------------------------------------
for e in corrections:
    cid, did = e["medicine_id"], e["disease_id"]
    row = mol.get(cid)
    item = {"kind": "approved (phase 4) for a disease the label does not cover", "hand_list_id": e["id"], "hand_list_date": e["date"], "chembl_release": RELEASE,
            "chembl_molecule_id": cid, "medicine_name": row[2] if row else "", "moonlight_medicine_id": cid, "disease_id": did, "disease_name": dis.get(did, ""),
            "what_the_hand_list_says": e["note"], "moonlight_source": e["label"], "chembl_own_reference": ""}
    best, best_same_name = None, None
    for r in family(cid):
        for d in ind.get(r, []):
            drugind, reg, phase, mesh, heading, efo, term = d
            if (mesh and "MESH:" + mesh in keys.get(did, ())) or (efo and efo.replace("_", ":") in keys.get(did, ())):
                if best is None or (phase or 0) > (best[2] or 0):
                    best = d
                # Strong match only: the row's own MeSH id is one of the disease's MeSH ids, or its MeSH heading has the
                # same words as the disease's own name. A row reached only through an EFO id is held for review
                # (ChEMBL maps Lambert-Eaton and myasthenia gravis to one EFO id, for example).
                if ((mesh and "MESH:" + mesh in keys.get(did, ())) or words(heading) in names.get(did, ())) and \
                        (best_same_name is None or (phase or 0) > (best_same_name[2] or 0)):
                    best_same_name = d
    if row is None:
        item["reason"] = "medicine not in ChEMBL 37"
        dropped.append(item)
    elif best is None:
        item["reason"] = "ChEMBL 37 has no indication for this disease (fixed, or never ChEMBL's)"
        dropped.append(item)
    elif (best[2] or 0) < 4:
        item["reason"] = f"ChEMBL 37 lists it for this disease below approval (phase {best[2]:g})"
        dropped.append(item)
    elif best_same_name is None or (best_same_name[2] or 0) < 4:
        drugind, reg, phase, mesh, heading, efo, term = best
        item["reason"] = (f"HELD FOR REVIEW: ChEMBL 37 has phase {phase:g} for MeSH heading '{heading}' (MeSH {mesh or 'none'}; EFO {efo or 'none'}, term '{term}'); "
                          f"the MeSH id is not one of the MeSH ids of '{dis.get(did, did)}' and the heading is not its name, so it may be a related or different disease")
        item["chembl_molecule_id"] = by_reg[reg][1]
        item["chembl_table_and_row"] = f"drug_indication drugind_id={drugind}"
        held.append(item)
    else:
        best = best_same_name
        drugind, reg, phase, mesh, heading, efo, term = best
        rs = refs.get(drugind, [])
        item["chembl_molecule_id"] = by_reg[reg][1]
        item["medicine_name"] = by_reg[reg][2]
        item["what_chembl_says"] = (f"drug_indication lists {by_reg[reg][1]} for MeSH heading '{heading}' (MeSH {mesh or 'none'}; EFO {efo or 'none'}, term '{term}') "
                                    f"with max_phase_for_ind = {phase:g} (4 = approved).")
        item["chembl_table_and_row"] = f"drug_indication drugind_id={drugind}"
        item["chembl_own_reference"] = "; ".join(f"{rt} {url or rid}" for rt, rid, url in rs)
        kept.append(item)

kept.sort(key=lambda x: (["salt without parent link", "withdrawn but no withdrawn flag or warning", "approved (phase 4) for a disease the label does not cover"].index(x["kind"]), x["hand_list_id"]))
for i, k in enumerate(kept, 1):
    k["item"] = i
    k["same_label_as_chembl"] = same_label(k)
(REPO / "report_items.csv").write_text("")
with open(REPO / "report_items.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    for k in kept:
        w.writerow({c_: k.get(c_, "") for c_ in COLS})
OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / "not_kept.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["kind", "hand_list_id", "chembl_molecule_id", "medicine_name", "disease_id", "disease_name", "reason", "moonlight_source"])
    w.writeheader()
    for k in sorted(dropped, key=lambda x: (x["kind"], x["hand_list_id"])):
        w.writerow({c_: k.get(c_, "") for c_ in w.fieldnames})
with open(OUT / "held_for_review.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["hand_list_id", "chembl_molecule_id", "medicine_name", "disease_id", "disease_name", "reason", "chembl_table_and_row", "what_the_hand_list_says", "moonlight_source"])
    w.writeheader()
    for k in sorted(held, key=lambda x: x["hand_list_id"]):
        w.writerow({c_: k.get(c_, "") for c_ in w.fieldnames})
with open(OUT / "removed_by_decision.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["kind", "hand_list_id", "chembl_molecule_id", "medicine_name", "disease_id", "disease_name", "what_chembl_says", "moonlight_source"])
    w.writeheader()
    for k in removed:
        w.writerow({c_: k.get(c_, "") for c_ in w.fieldnames})
summ = {"removed_by_decision": len(removed), "same_label_yes": sum(1 for k in kept if k["same_label_as_chembl"] == "yes"), "held_for_review": len(held), "chembl_release": RELEASE, "entries_checked": {"salt_parents.json": len(salts), "withdrawals.json": len(withdrawals), "corrections.json": len(corrections)},
        "kept": dict(collections.Counter(k["kind"] for k in kept)), "not_kept": dict(collections.Counter((k["kind"], k["reason"]) .__str__() for k in dropped)),
        "corrections_kept_diseases": len({k["disease_id"] for k in kept if k["kind"].startswith("approved")}),
        "corrections_diseases_without_crossrefs": sorted(d for d in {e["disease_id"] for e in corrections} if len(keys.get(d, ())) <= 1),
        "withdrawn_flag_definition": defn}
(OUT / "summary.json").write_text(json.dumps(summ, indent=1))
print(json.dumps(summ, indent=1))
