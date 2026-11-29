"""Step 2: size on disk of every dataset downloaded into $OT_LOCAL (the real
files, counted now). Writes fixtures/local_copy_3_38/downloaded_sizes.json.

  python -I scripts/study_3_38/disk_sizes.py
"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import LOCAL, EXTRACTS

out = {}
for group in sorted(p for p in LOCAL.iterdir() if p.is_dir()):
    for ds in sorted(p for p in group.iterdir() if p.is_dir()):
        files = [f for f in ds.iterdir() if f.is_file() and not f.name.endswith(".part")]
        out[f"{group.name}/{ds.name}"] = {"files": len(files), "bytes_on_disk": sum(f.stat().st_size for f in files)}
out["_total_bytes_on_disk"] = sum(v["bytes_on_disk"] for k, v in out.items() if not k.startswith("_"))
(EXTRACTS / "downloaded_sizes.json").write_text(json.dumps(out, indent=1))
for k, v in out.items():
    print(k, v)
