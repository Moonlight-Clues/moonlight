"""Ticket CHG1. Take the What changed box and its feed link out of a drawn page.

The pins from before CHG1 hash a page without those two pieces. A page drawn
now, with the pieces taken out, hashes to that pin. They are the only change.
"""

import re

_LINK = re.compile(
    r'[ \t]*<link rel="alternate" type="application/atom\+xml" title="What changed" href="[^"]*">\n?'
)
_BOX = re.compile(r'<details class="wider-box" id="what-changed">.*?</details>\n?', re.S)


def without_what_changed(page: str) -> str:
    """The page with the feed link and the What changed box taken out."""
    return _BOX.sub("", _LINK.sub("", page))
