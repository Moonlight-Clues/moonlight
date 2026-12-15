"""Ticket HOST2. /directory/<name>.png serves the four carousel PNGs; unknown names 404.

Frozen-file pins are unchanged (tests/test_frozen_files.py); this file does not touch them.
"""

import struct
from pathlib import Path

from fastapi.testclient import TestClient

from moonlight import api, directory as directory_png

ROOT = Path(__file__).resolve().parent.parent
client = TestClient(api.app)


def test_each_fixed_name_returns_its_png_with_image_png():
    for name in directory_png.NAMES:
        path = directory_png.DIR / f"{name}.png"
        r = client.get(f"/directory/{name}.png")
        assert r.status_code == 200, name
        assert r.headers["content-type"] == "image/png", name
        assert r.headers["cache-control"] == "public, max-age=31536000, immutable", name
        assert r.content == path.read_bytes(), name


def test_unknown_name_returns_404():
    assert client.get("/directory/not-a-carousel.png").status_code == 404
    assert client.get("/directory/disease-approved.png.evil").status_code == 404


def test_each_png_is_1200_by_1000():
    for name in directory_png.NAMES:
        data = (directory_png.DIR / f"{name}.png").read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n"
        width, height = struct.unpack(">II", data[16:24])
        assert (width, height) == (1200, 1000), (name, width, height)


def test_each_fixture_sits_beside_its_png():
    for name in directory_png.NAMES:
        assert (directory_png.DIR / f"{name}.json").is_file()
        assert (directory_png.DIR / f"{name}.png").is_file()