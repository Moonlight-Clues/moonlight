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
    "moonlight/home_v3.py": "7c2714b0df0c178974624b2638c1d94b7a7c610b3b3995b3d0d8565f739faeee",
    "web/index.html": "57a4ae18674e1ddec5bb268fa2034affe60ecb00a38e5baac0e426196c198d29",
    ".github/workflows/refresh-trials.yml": "6fe915c7e59b9cbbae9de3519580049a1d08993ce7a267b7115b0b78ba400804",
}

MESSAGE = (
    "Frozen file changed. Only Shreshth's exact words unfreeze it; "
    "update the pin in the same PR."
)


@pytest.mark.parametrize("path", sorted(FROZEN))
def test_frozen_file_is_unchanged(path):
    digest = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
    assert digest == FROZEN[path], f"{path}: {MESSAGE}"
