"""Ticket DISC2. /apple-touch-icon.png at the site root, and glama.json at the repo root.

No <link> tag is added anywhere: web/index.html must stay byte for byte as it was.
"""

import hashlib
import json
import pathlib
import struct

from fastapi.testclient import TestClient

import handnote1_restore  # ticket HANDNOTE1: the newest change, undone first (tests/handnote1_restore.py)
from moonlight import api, mcp_service

ROOT = pathlib.Path(__file__).resolve().parent.parent
ICON = ROOT / "moonlight" / "apple-touch-icon.png"
HOME_SHA256 = "59d6361d5bbcd6f799df7c2a419e3f34460ca5dfbfc71fdff6cfe5552e3f1397"  # web/index.html after HUMAN1
client = TestClient(api.app)


def test_icon_is_served_as_png_with_the_committed_bytes():
    r = client.get("/apple-touch-icon.png")
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    assert r.content == ICON.read_bytes()


def test_icon_is_180_square_rgb_without_alpha():
    data = ICON.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    width, height, depth, color_type = struct.unpack(">IIBB", data[16:26])
    assert (width, height, depth) == (180, 180, 8)
    assert color_type == 2  # truecolour, no alpha channel


def test_homepage_is_unchanged_and_names_no_icon():
    home = handnote1_restore.restore((ROOT / "web" / "index.html").read_bytes().decode("utf-8")).encode("utf-8")
    assert hashlib.sha256(home).hexdigest() == HOME_SHA256
    assert b"apple-touch-icon" not in home


def test_glama_json_is_exactly_schema_and_maintainers():
    assert json.loads((ROOT / "glama.json").read_text(encoding="utf-8")) == {
        "$schema": "https://glama.ai/mcp/schemas/server.json",
        "maintainers": ["shreshthdugar-dot"],
    }


def test_mcp_service_has_no_glama_route():
    assert "glama" not in pathlib.Path(mcp_service.__file__).read_text(encoding="utf-8").lower()
