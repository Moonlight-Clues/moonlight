"""Ticket FTR1. Draws the screenshots for the PR: the home page's footer and /guide#sources, at 390 and 1280 px, day and
night. Run by hand:  python tests/ftr1/shots.py <folder>   (saved files only, no network; needs node with playwright)"""
import json
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
import os  # noqa: E402

os.environ["GUIDE_PAGE_ENABLED"] = "1"
from fastapi.testclient import TestClient  # noqa: E402

from moonlight import api  # noqa: E402


def main(folder):
    folder = pathlib.Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    work = pathlib.Path(tempfile.mkdtemp())
    client = TestClient(api.app, follow_redirects=False)
    files = {}
    for name, address in (("home", "/"), ("guide", "/guide")):
        f = work / f"{name}.html"
        f.write_text(client.get(address).text, encoding="utf-8")
        files[name] = str(f)
    cfg = work / "cfg.json"
    cfg.write_text(json.dumps({"pages": files, "widths": [390, 1280], "shots": str(folder), "footer": True}))
    run = subprocess.run(["node", str(ROOT / "tests" / "ftr1" / "probe.js"), str(cfg)], capture_output=True, text=True)
    print(run.stderr[-2000:])
    print(sorted(p.name for p in folder.iterdir()))


if __name__ == "__main__":
    main(sys.argv[1])
