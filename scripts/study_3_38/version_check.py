"""Step 1 (DataVersion): where does a local copy learn its release? Reads the
"version" field of croissant.json (a 621 KB file at the top of the release
folder). Writes fixtures/local_copy_3_38/release_version.json.

  python -I scripts/study_3_38/version_check.py
"""
import json, pathlib, sys
import requests
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import BASE, EXTRACTS
r = requests.get(f"{BASE}/croissant.json", timeout=120)
r.raise_for_status()
d = r.json()
out = {"file": "croissant.json", "file_bytes": len(r.content), "version": d.get("version"),
       "datePublished": d.get("datePublished")}
(EXTRACTS / "release_version.json").write_text(json.dumps(out, indent=1))
print(out)
