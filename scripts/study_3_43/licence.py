"""Step 7: copy the ChEMBL licence texts shipped in the release folder into fixtures/chembl_3_43/ (they are
small) and pick out the lines the report quotes.

  python -I scripts/study_3_43/licence.py
Downloads LICENSE, REQUIRED.ATTRIBUTION, README, checksums.txt, chembl_37_release_notes.txt (small files).
"""
import json, pathlib, re, sys
import requests
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import CHEMBL_URL, EXTRACTS
d = EXTRACTS / "release_folder_texts"
d.mkdir(exist_ok=True)
for name in ("LICENSE", "REQUIRED.ATTRIBUTION", "README", "checksums.txt"):
    r = requests.get(f"{CHEMBL_URL}/{name}", timeout=120)
    r.raise_for_status()
    (d / name).write_bytes(r.content)
lic = (d / "LICENSE").read_text(errors="replace")
text = re.sub(r"[ \t]*\n", "\n", lic)
paras = [p.strip().replace("\n", " ") for p in re.split(r"\n\s*\n", text)]
want = {"title": [p for p in paras if p.startswith("Creative Commons") or "Attribution-ShareAlike" in p][:1],
        "share_alike": [p for p in paras if "You may Distribute or Publicly Perform an Adaptation only under" in p],
        "attribution": [p for p in paras if p.startswith("If You Distribute, or Publicly Perform the Work")],
        "adaptation_def": [p for p in paras if p.startswith('a. "Adaptation"') or p.startswith('a.\t"Adaptation"') or '"Adaptation" means' in p][:1],
        "compatible": [p for p in paras if "Creative Commons Compatible License" in p][:1]}
(d / "quoted_paragraphs.json").write_text(json.dumps(want, indent=1))
print({k: len(v) for k, v in want.items()})
