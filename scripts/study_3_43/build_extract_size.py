"""Step 6: what a per-release ChEMBL extract for Moonlight would weigh.

  python -I scripts/study_3_43/build_extract_size.py
The extract keeps only what the six questions read, only for molecules that are in Open Targets'
drug_molecule (the medicines Moonlight can reach), and only the columns used:
  molecule(chembl_id, pref_name, max_phase, first_approval, withdrawn_flag, parent chembl id),
  indication(molecule, phase, mesh_id, efo_id, ref_type, ref_url)  [one row per reference],
  warning(molecule, type, class, country, year, ref_type, ref_url), synonym(molecule, type, text).
Writes fixtures/chembl_3_43/extract_sizes.json. The database is not committed.
"""
import gzip, json, os, sqlite3, sys, pathlib
import duckdb
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import EXTRACTS, DB, WORK, OT_LOCAL, REPO
import chembl_view

out_db = WORK / "chembl37_for_moonlight.sqlite"
if out_db.exists():
    out_db.unlink()
ot_ids = {r[0] for r in duckdb.sql(f"select id from read_parquet('{OT_LOCAL}/output/drug_molecule/*.parquet')").fetchall()}
ch = chembl_view.Chembl()
keep = {m["molregno"] for cid, m in ch.mol.items() if cid in ot_ids}
o = sqlite3.connect(out_db)
o.executescript("""
create table meta(key text, value text);
create table molecule(chembl_id text primary key, pref_name text, max_phase real, first_approval integer, withdrawn_flag integer, parent_chembl_id text);
create table indication(chembl_id text, phase real, mesh_id text, efo_id text, ref_type text, ref_url text);
create table warning(chembl_id text, type text, class text, country text, year integer, ref_type text, ref_url text);
create table synonym(chembl_id text, type text, text text);
create index i_ind on indication(chembl_id); create index i_warn on warning(chembl_id); create index i_syn on synonym(chembl_id);
""")
o.execute("insert into meta values ('chembl_release','ChEMBL 37')")
for reg in keep:
    m = ch.by_reg[reg]
    par = ch.by_reg.get(ch.parent.get(reg))
    o.execute("insert into molecule values (?,?,?,?,?,?)", (m["id"], m["name"], m["max_phase"], m["first_approval"], m["withdrawn_flag"],
                                                           par["id"] if par and par["id"] != m["id"] else None))
    for drugind, phase, mesh, efo, term in ch.ind.get(reg, []):
        refs = ch.ind_refs.get(drugind) or [(None, None, None)]
        for rt, rid, url in refs:
            o.execute("insert into indication values (?,?,?,?,?,?)", (m["id"], phase, mesh, efo, rt, url))
    for w in ch.warn.get(reg, []):
        refs = ch.warn_refs.get(w["id"]) or [(None, None, None)]
        for rt, rid, url in refs:
            o.execute("insert into warning values (?,?,?,?,?,?,?)", (m["id"], w["type"], w["class"], w["country"], w["year"], rt, url))
    for t, s in ch.syn.get(reg, []):
        o.execute("insert into synonym values (?,?,?)", (m["id"], t, s))
o.commit()
o.execute("vacuum")
counts = {t: o.execute(f"select count(*) from {t}").fetchone()[0] for t in ("molecule", "indication", "warning", "synonym")}
parts = {}
try:
    parts = dict(o.execute("select name, sum(pgsize) from dbstat group by name").fetchall())
except sqlite3.Error:
    pass
o.close()
gz = out_db.with_suffix(".sqlite.gz")
with open(out_db, "rb") as f, gzip.open(gz, "wb", compresslevel=6) as g:
    while chunk := f.read(1 << 20):
        g.write(chunk)
log = json.loads((EXTRACTS / "extract_log.json").read_text())
res = {"molecules_in_chembl": len(ch.mol), "molecules_in_open_targets_drug_list": len(ot_ids), "molecules_kept": len(keep),
       "rows": counts, "extract_bytes": out_db.stat().st_size, "extract_gzip_bytes": gz.stat().st_size,
       "bytes_per_table_and_index": parts,
       "seven_tables_all_columns_all_molecules_bytes": log["extract_bytes"], "tarball_bytes": log["tarball_bytes"],
       "trials_sqlite_bytes": (REPO / "moonlight" / "trials.sqlite").stat().st_size}
os.remove(gz)
(EXTRACTS / "extract_sizes.json").write_text(json.dumps(res, indent=1))
print(json.dumps({k: v for k, v in res.items() if k != "bytes_per_table_and_index"}, indent=1))
