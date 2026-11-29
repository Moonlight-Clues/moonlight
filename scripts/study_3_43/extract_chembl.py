"""Step 2: pull only the tables the six questions need out of the ChEMBL 37 MySQL
dump, while streaming. Nothing is unpacked to disk and no database is restored.

  python -I scripts/study_3_43/extract_chembl.py

Method: `gzip -dc <tar.gz> | awk` keeps only the CREATE TABLE block and the INSERT
lines of the wanted tables (the tar header blocks do not match and fall away);
mysql_dump.rows() reads the values; sqlite3 stores them in $WORK/chembl37_extract.sqlite
with the dump's own column names. Writes fixtures/chembl_3_43/extract_log.json.
"""
import json, re, sqlite3, subprocess, sys, time
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import CHEMBL_DIR, DB, WORK, EXTRACTS
from mysql_dump import rows

TABLES = ["molecule_dictionary", "drug_indication", "indication_refs", "drug_warning",
          "warning_refs", "molecule_hierarchy", "molecule_synonyms"]
WORK.mkdir(parents=True, exist_ok=True)
if DB.exists():
    DB.unlink()
pattern = "|".join(TABLES)
awk = (f"/^CREATE TABLE `({pattern})`/ {{p=1}} p {{print}} /^\\) ENGINE/ {{p=0}} "
       f"/^INSERT INTO `({pattern})` / {{print}}")
src = CHEMBL_DIR / "chembl_37_mysql.tar.gz"
t0 = time.time()
cmd = f"LC_ALL=C gzip -dc '{src}' | LC_ALL=C awk '{awk}'"
proc = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, bufsize=1 << 20)
lite = sqlite3.connect(DB)
cols, current, counts = {}, None, {}
for raw in proc.stdout:
    line = raw.decode("utf-8", "replace")
    m = re.match(r"CREATE TABLE `([^`]+)`", line)
    if m:
        current = m.group(1)
        cols[current] = []
        continue
    if line.startswith("INSERT INTO"):
        table, data = rows(line)
        if table not in cols or not data:
            continue
        if counts.get(table) is None:
            lite.execute(f"create table {table} ({', '.join(cols[table])})")
            counts[table] = 0
        lite.executemany(f"insert into {table} values ({','.join('?' * len(cols[table]))})", data)
        counts[table] += len(data)
        continue
    c = re.match(r"\s+`([^`]+)`\s", line)
    if c and current in cols:
        cols[current].append(c.group(1))
proc.wait()
lite.commit()
for t in TABLES:
    if t not in counts:
        sys.exit(f"table {t} was not found in the dump")
log = {"seconds": round(time.time() - t0), "rows": counts, "columns": cols,
       "tarball_bytes": src.stat().st_size, "extract_bytes": DB.stat().st_size}
(EXTRACTS / "extract_log.json").write_text(json.dumps(log, indent=1))
print(json.dumps({k: v for k, v in log.items() if k != "columns"}, indent=1))
