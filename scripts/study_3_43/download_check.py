"""Step 2: the ChEMBL 37 folder listing (what exists and how big), the download of the one file used
(one curl stream, with resume), and its SHA-256 against the folder's checksums.txt.

  python -I scripts/study_3_43/download_check.py [--no-download]
Writes fixtures/chembl_3_43/download_check.json.
"""
import hashlib, json, re, subprocess, sys, pathlib
import requests
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import CHEMBL_URL, CHEMBL_DIR, EXTRACTS

CHEMBL_DIR.mkdir(parents=True, exist_ok=True)
names = re.findall(r'<a href="([^"?/][^"?/]*)">', requests.get(CHEMBL_URL + "/", timeout=60).text)
listing = {}
for n in names:
    if n == "Parent Directory":
        continue
    listing[n] = int(requests.head(f"{CHEMBL_URL}/{n}", timeout=60).headers["Content-Length"])
USED = "chembl_37_mysql.tar.gz"
if "--no-download" not in sys.argv:
    subprocess.run(["curl", "-sS", "-f", "-L", "--retry", "30", "--retry-delay", "15", "--retry-all-errors", "-C", "-",
                    "-o", str(CHEMBL_DIR / USED), f"{CHEMBL_URL}/{USED}"], check=True)
    for small in ("checksums.txt", "schema_documentation.txt", "chembl_37_release_notes.txt"):
        subprocess.run(["curl", "-sS", "-f", "-o", str(CHEMBL_DIR / small), f"{CHEMBL_URL}/{small}"], check=True)
sums = dict(reversed(l.split("\t")) for l in (CHEMBL_DIR / "checksums.txt").read_text().splitlines() if "\t" in l and not l.startswith("SHA"))
h = hashlib.sha256()
with open(CHEMBL_DIR / USED, "rb") as f:
    while chunk := f.read(1 << 24):
        h.update(chunk)
res = {"folder": CHEMBL_URL + "/", "listing_bytes": listing, "file_used": USED, "bytes_on_disk": (CHEMBL_DIR / USED).stat().st_size,
       "sha256_computed": h.hexdigest(), "sha256_published": sums.get(USED), "sha256_matches": h.hexdigest() == sums.get(USED),
       "small_files_bytes": {n: (CHEMBL_DIR / n).stat().st_size for n in ("checksums.txt", "schema_documentation.txt", "chembl_37_release_notes.txt")}}
(EXTRACTS / "download_check.json").write_text(json.dumps(res, indent=1))
print({k: v for k, v in res.items() if k != "listing_bytes"})
