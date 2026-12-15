"""Ticket HOST2. Carousel PNGs for the Claude directory listing.

Four fixed names under /directory/<name>.png, served from moonlight/directory/.
Not in the sitemap; no page links them.
"""

import pathlib
from typing import Optional

DIR = pathlib.Path(__file__).resolve().parent / "directory"

# The four Claude directory carousel images (basename without .png).
NAMES = (
    "disease-approved",
    "claim-approved",
    "trials",
    "medicine-metformin",
)


def png_bytes(name: str) -> Optional[bytes]:
    """The committed PNG for a fixed name, or None when the name is unknown."""
    if name not in NAMES:
        return None
    path = DIR / f"{name}.png"
    if not path.is_file():
        return None
    return path.read_bytes()