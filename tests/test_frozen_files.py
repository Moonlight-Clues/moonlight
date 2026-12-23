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
    # Ticket FTR3, 23 Dec 2026. Shreshth's words: "Change the footer to only Dataset and have our latest V2.0 dataset
    # hyperlinked. Then in the investor page, we can have a section titled Research and link both our papers."
    "web/index.html": "f8f55660aead0ac8bfe800d49ec798b3224b060750e3eb5e1161d6dd2ea510ec",
    ".github/workflows/refresh-trials.yml": "5275a7cfe2585888901a5787e23f469afdec0282424c45a4967a4347f70375cb",
}

MESSAGE = (
    "Frozen file changed. Only Shreshth's exact words unfreeze it; "
    "update the pin in the same PR."
)


@pytest.mark.parametrize("path", sorted(FROZEN))
def test_frozen_file_is_unchanged(path):
    digest = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
    assert digest == FROZEN[path], f"{path}: {MESSAGE}"
