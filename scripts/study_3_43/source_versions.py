"""Step 1: which ChEMBL did Open Targets 26.09 use, and which sources feed its medicine-disease links?
Reads two public Open Targets documentation pages and saves the sentences that say so.

  python -I scripts/study_3_43/source_versions.py
Writes fixtures/chembl_3_43/ot_docs_snippets.json.
"""
import html, json, pathlib, re, sys
import requests
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import EXTRACTS
pages = {"release_notes": "https://platform-docs.opentargets.org/release-notes",
         "datasets": "https://platform-docs.opentargets.org/data-access/datasets"}
out = {}
for k, u in pages.items():
    t = requests.get(u, timeout=60).text
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
    out[k] = {"url": u, "snippets": [t[max(0, m.start() - 120):m.start() + 260] for m in re.finditer(r"ChEMBL 37|ChEMBL curated indications", t)][:3]}
(EXTRACTS / "ot_docs_snippets.json").write_text(json.dumps(out, indent=1))
print({k: len(v["snippets"]) for k, v in out.items()})
