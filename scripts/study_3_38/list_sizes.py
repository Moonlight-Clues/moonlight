"""Step 2a: exact size (bytes, from the server) of every file of the candidate
datasets, before anything is downloaded. Writes fixtures/local_copy_3_38/remote_sizes.json."""
import json, re, sys
import requests
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from common import BASE, EXTRACTS

CANDIDATES = {
    "output": ["disease", "target", "clinical_indication", "clinical_report", "clinical_target",
               "drug_molecule", "drug_mechanism_of_action", "drug_warning",
               "association_overall_indirect", "association_by_datatype_indirect",
               "association_overall_direct", "association_by_datatype_direct"],
    "view": ["search_disease", "search_drug", "search_target", "search_facet_disease", "association_otf"],
}

def files(url):
    html = requests.get(url, timeout=60).text
    return [h for h in re.findall(r'<a href="([^"?/][^"?/]*)">', html) if h != "Parent Directory"]

out = {}
for group, names in CANDIDATES.items():
    for name in names:
        url = f"{BASE}/{group}/{name}/"
        rows = {}
        for f in files(url):
            r = requests.head(url + f, timeout=60, allow_redirects=True)
            rows[f] = int(r.headers.get("Content-Length", -1))
        out[f"{group}/{name}"] = {"files": len(rows), "bytes": sum(rows.values()), "parts": rows}
        print(f"{group}/{name}: {len(rows)} files, {sum(rows.values())} bytes")
EXTRACTS.mkdir(parents=True, exist_ok=True)
(EXTRACTS / "remote_sizes.json").write_text(json.dumps(out, indent=1))
