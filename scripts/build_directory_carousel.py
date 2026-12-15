#!/usr/bin/env python3
"""Ticket HOST2. Render moonlight/directory/*.png from the JSON fixtures with tests/host2/probe.js (APP9 panels at 390).

    python3 scripts/build_directory_carousel.py
    NODE_PATH=/tmp/node_modules python3 scripts/build_directory_carousel.py  # if playwright is not global

Needs Node and playwright's chromium (same as tests/test_app_hosts_app7.py).
"""

import json
import os
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
HERE = ROOT / "tests" / "host2"
DIR = ROOT / "moonlight" / "directory"
KEY = "moonlight/app"

FIXTURES = (
    ("disease-approved", "disease"),
    ("claim-approved", "claim"),
    ("trials", "trials"),
    ("medicine-metformin", "medicine"),
)


def node():
    return shutil.which("node") or shutil.which("nodejs")


def playwright_ready(node_bin):
    check = subprocess.run([node_bin, "-e", "require('playwright')"], capture_output=True, cwd=str(ROOT))
    if check.returncode:
        return None
    check = subprocess.run([node_bin, "-e",
                            "require('fs').accessSync(require('playwright').chromium.executablePath())"],
                           capture_output=True)
    return node_bin if check.returncode == 0 else None


def main():
    node_bin = playwright_ready(node())
    if not node_bin:
        raise SystemExit("needs node with playwright and chromium (see .github/workflows/tests.yml)")
    from moonlight.app import frame, panels  # noqa: WPS433 — build script

    panel_html = {}
    for p in panels.all_panels():
        name = p.name.replace("moonlight_app_", "")
        panel_html[name] = frame.html_text(p)
    runs = []
    for stem, panel in FIXTURES:
        fixture = DIR / f"{stem}.json"
        if not fixture.is_file():
            raise SystemExit("missing %s — run scripts/fetch_directory_fixtures.py" % fixture)
        answer = json.loads(fixture.read_text(encoding="utf-8"))
        meta = answer.get("_meta") or {}
        if KEY not in meta:
            raise SystemExit("%s has no %s in _meta" % (fixture, KEY))
        runs.append({
            "panel": panel,
            "result": {"content": answer.get("content") or [], "_meta": meta},
            "out": str(DIR / f"{stem}.png"),
        })
    tmp = ROOT / ".directory-build"
    tmp.mkdir(exist_ok=True)
    files = {name: str(tmp / f"{name}.html") for name in panel_html}
    for name, text in panel_html.items():
        pathlib.Path(files[name]).write_text(text, encoding="utf-8")
    plan = {
        "panels": files,
        "runs": runs,
        "canvas": 600,
        "canvasHeight": 500,
        "panelWidth": 390,
        "scale": 2,
        "background": "#FAF9F5",
    }
    nm = os.environ.get("HOST2_NODE_MODULES")
    if nm:
        plan["nodeModules"] = nm
    plan_path = tmp / "plan.json"
    plan_path.write_text(json.dumps(plan), encoding="utf-8")
    done = subprocess.run([node_bin, str(HERE / "probe.js"), str(plan_path)], cwd=str(ROOT), capture_output=True, text=True)
    if done.stderr:
        sys.stderr.write(done.stderr)
    if done.returncode:
        raise SystemExit(done.returncode)
    for stem, _panel in FIXTURES:
        png = DIR / f"{stem}.png"
        if not png.is_file():
            raise SystemExit("probe did not write %s" % png)
        print("wrote", png.relative_to(ROOT))


if __name__ == "__main__":
    main()