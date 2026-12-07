"""Ticket SRCH1. Draws the screenshots for the PR: the home page, and a disease page with the box closed and open,
at 390 and 1280 px, day and night. Run by hand:  python tests/srch1/shots.py <folder>
It uses the same saved proof diseases as the tests (no network)."""
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT))
os.environ["ONE_SEARCH_ENABLED"] = "1"
os.environ["HOME_V2_ENABLED"] = "1"

from fastapi.testclient import TestClient  # noqa: E402

import test_medicine_pages_med3 as med3  # noqa: E402,F401
from med3 import helper  # noqa: E402,F401


def main(folder):
    folder = pathlib.Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    import tempfile
    from moonlight import api, disease_page, fetch, ot_copy, trials, version
    work = pathlib.Path(tempfile.mkdtemp())
    cut, pages = helper.build_pages(work)
    os.environ[ot_copy.FILE_ENV] = str(cut)
    ot_copy.forget()
    fetch._send = helper.P4.refuse_http
    api._pages = disease_page.Pages.open(pages)
    api._trials = trials.Trials.open()
    api._today = lambda: med3.TODAY
    version.FINGERPRINT = helper.FIXED_FINGERPRINT
    client = TestClient(api.app, follow_redirects=False)
    html = {"home": client.get("/").text, "disease": client.get("/disease/asthma").text}
    files = {}
    for name, page in html.items():
        f = work / f"{name}.html"
        f.write_text(page, encoding="utf-8")
        files[name] = str(f)
    cfg = work / "cfg.json"
    cfg.write_text(json.dumps({"pages": files, "widths": [390, 1280], "shots": str(folder)}))
    run = subprocess.run(["node", str(ROOT / "tests" / "srch1" / "probe.js"), str(cfg)], capture_output=True, text=True)
    print(run.stderr[-2000:])
    print(sorted(p.name for p in folder.iterdir()))


if __name__ == "__main__":
    main(sys.argv[1])
