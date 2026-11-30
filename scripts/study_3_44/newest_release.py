"""Step 1 and 4: ChEMBL's newest release, and its official address for data errors.

  python -I scripts/study_3_44/newest_release.py
Reads the download folder listing (releases/ and latest/), takes the highest release number, checks that
latest/ is that release (identical checksums.txt and file list), and compares the newest release's
published SHA-256 of the MySQL tarball with the one 3.43 downloaded and checked. Then reads the newest
release's own release notes for the address. Writes fixtures/chembl_3_44/newest_release.json.
"""
import json, pathlib, re, sys
import requests
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import EXT3, OUT

BASE = "https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb"


def names(url):
    return [n for n in re.findall(r'<a href="([^"?/][^"?/]*/?)">', requests.get(url, timeout=60).text) if n != "Parent Directory"]


releases = sorted((int(m.group(1)), n) for n in names(f"{BASE}/releases/") if (m := re.match(r"chembl_(\d+)/?$", n)))
top_n, top = releases[-1]
latest_files = sorted(names(f"{BASE}/latest/"))
top_files = sorted(names(f"{BASE}/releases/{top}/"))
sums_latest = requests.get(f"{BASE}/latest/checksums.txt", timeout=60).text
sums_top = requests.get(f"{BASE}/releases/{top}/checksums.txt", timeout=60).text
notes_name = f"chembl_{top_n}_release_notes.txt"
notes = requests.get(f"{BASE}/releases/{top.rstrip('/')}/{notes_name}", timeout=60).text
addr = [{"line": i + 1, "text": l.strip()} for i, l in enumerate(notes.splitlines()) if re.search(r"[\w.-]+@[\w.-]+", l)]
check37 = json.loads((EXT3 / "download_check.json").read_text())
published = dict(reversed(l.split("\t")) for l in sums_top.splitlines() if "\t" in l and not l.startswith("SHA"))
res = {"releases_in_folder": [n.rstrip("/") for _, n in releases], "highest_release_number": top_n,
       "latest_folder_is_the_same_release": latest_files == top_files and sums_latest == sums_top,
       "latest_file_count": len(latest_files),
       "release_notes_file": f"{BASE}/releases/{top.rstrip('/')}/{notes_name}", "address_lines": addr,
       "newest_tarball_sha256_published": published.get(f"chembl_{top_n}_mysql.tar.gz"),
       "tarball_checked_in_3_43_sha256": check37["sha256_computed"],
       "newest_is_the_release_3_43_downloaded": published.get(f"chembl_{top_n}_mysql.tar.gz") == check37["sha256_computed"] and check37["sha256_matches"],
       "newer_than_37": top_n > 37}
(OUT).mkdir(exist_ok=True, parents=True)
(OUT / "newest_release.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
