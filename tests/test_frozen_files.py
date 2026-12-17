"""Ticket GUARD1. Four files are frozen: only Shreshth's exact words unfreeze one.

Each file's sha256 is pinned here. A change to a frozen file fails this test until the
pin is updated in the same PR, so the change is seen and asked about.
"""
import hashlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

FROZEN = {
    "moonlight/home_page.py": "1d044004ef52961260eef50d71ee1336ff80935d1281b0b3767ac46b300e82b5",
    "moonlight/home_v3.py": "2bcf0d5f978eab8dc49cbb62755f8acae6dbe1e0c4a08145cff0805569043f36",
    "web/index.html": "b0a916f25594026fe423c2179536bcb060a3d19b14e07ca56ca87646071f28d3",
    ".github/workflows/refresh-trials.yml": "ce3a0f2b2e4807057cd366f7ec5696b2b7abed8934ea27a86b57e4b05518ef55",
}

MESSAGE = (
    "Frozen file changed. Only Shreshth's exact words unfreeze it; "
    "update the pin in the same PR."
)


@pytest.mark.parametrize("path", sorted(FROZEN))
def test_frozen_file_is_unchanged(path):
    digest = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
    assert digest == FROZEN[path], f"{path}: {MESSAGE}"
