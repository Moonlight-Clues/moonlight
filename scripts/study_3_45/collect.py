"""Step 1 and 5: the rows to check, and the names to look them up by.

  python -I scripts/study_3_45/collect.py
Rows: the 198 "different year" entries from ticket 3.43 (fixtures/chembl_3_43/q2_first_approval.json on
branch ticket-3-43-chembl-crosscheck, read with git show), marked when the medicine is on a main Approved
card, and the Approved cards where ChEMBL has a year and approval_years.json has none (ADD rows).
Names: the medicine's own name and the names of its salt forms. Salt forms come from
moonlight/salt_parents.json and from ChEMBL 37's molecule_hierarchy (only the NAMES of molecules ChEMBL
files under the parent are used, as a pointer; no year is taken from ChEMBL here or anywhere).
Writes fixtures/year_check_3_45/rows.json.
"""
import json, os, pathlib, sqlite3, subprocess
REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = REPO / "fixtures" / "year_check_3_45"
DB = pathlib.Path(os.environ.get("WORK", "/tmp/work_3_43")) / "chembl37_extract.sqlite"

q2 = json.loads(subprocess.run(["git", "show", "ticket-3-43-chembl-crosscheck:fixtures/chembl_3_43/q2_first_approval.json"],
                               cwd=REPO, capture_output=True, text=True, check=True).stdout)
years = json.loads((REPO / "moonlight" / "approval_years.json").read_text())
salts = json.loads((REPO / "moonlight" / "salt_parents.json").read_text())
diff = [r for r in q2["differences"] if r["category"] == "different year"]
cards = {}
for r in q2["page_differences"]:
    cards.setdefault((r["medicine"], r["category"]), []).append(r)

c = sqlite3.connect(DB)
reg = {cid: (m, n) for m, cid, n in c.execute("select molregno, chembl_id, pref_name from molecule_dictionary")}
by_reg = {m: (cid, n) for cid, (m, n) in reg.items()}
kids = {}
for m, p in c.execute("select molregno, parent_molregno from molecule_hierarchy"):
    if p is not None and p != m:
        kids.setdefault(p, []).append(m)


def names_for(cid):
    out = {}
    m, n = reg.get(cid, (None, None))
    if n:
        out[n.upper()] = "own name"
    for k in kids.get(m, []):
        if by_reg[k][1]:
            out.setdefault(by_reg[k][1].upper(), "salt form filed under it in ChEMBL (name only)")
    for sid, e in salts.items():
        if e["parent"] == cid and sid in reg and reg[sid][1]:
            out.setdefault(reg[sid][1].upper(), f"salt form from salt_parents.json ({e['id']})")
    return out


rows = []
for r in diff:
    e = years.get(r["medicine"])
    cs = cards.get((r["medicine"], "different year"), [])
    rows.append({"kind": "different year", "chembl_id": r["medicine"], "name": r["name"], "region": e["region"] if e else r["moonlight_region"],
                 "file_year": e["year"] if e else None, "file_year_in_3_43": r["moonlight_year"], "file_source": e["source"] if e else None,
                 "chembl_year": r["chembl_year"], "on_card": bool(cs), "card_diseases": sorted({x["disease"] for x in cs}),
                 "names": names_for(r["medicine"])})
seen = set()
for r in q2["page_differences"]:
    if r["category"] != "ChEMBL has a year, Moonlight has no entry" or r["medicine"] in seen:
        continue
    seen.add(r["medicine"])
    cs = cards[(r["medicine"], r["category"])]
    rows.append({"kind": "no entry", "chembl_id": r["medicine"], "name": reg.get(r["medicine"], (None, r["name"]))[1] or r["name"], "region": None,
                 "file_year": None, "file_year_in_3_43": None, "file_source": None, "chembl_year": r["chembl_year"], "on_card": True,
                 "card_diseases": sorted({x["disease"] for x in cs}), "names": names_for(r["medicine"]),
                 "in_file_now": r["medicine"] in years})
OUT.mkdir(parents=True, exist_ok=True)
summary = {"different_year_rows": len(diff), "different_year_card_cards": sum(len(v) for (m, k), v in cards.items() if k == "different year"),
           "different_year_card_medicines": sum(1 for r in rows if r["kind"] == "different year" and r["on_card"]),
           "no_entry_cards": sum(len(v) for (m, k), v in cards.items() if k == "ChEMBL has a year, Moonlight has no entry"),
           "no_entry_medicines": len(seen),
           "file_year_changed_since_3_43": sum(1 for r in rows if r["kind"] == "different year" and r["file_year"] != r["file_year_in_3_43"])}
(OUT / "rows.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=1))
print(summary)
