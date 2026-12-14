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
    "moonlight/home_v3.py": "34b02433ba2717aa52029303d7aa5c2ba9f7253133dc19a101ea603ac4e5dc4d",
    "web/index.html": "1e28aca386c0de8d2a630b527751aae7c1462e724110ac88029be005912d62ec",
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
