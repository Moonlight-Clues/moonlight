"""Ticket CHG2. Point All changes back at the raw feed, so older pins still hold.

CHG2 sends the reader to the readable page. A pin drawn before that still has
the feed address on the same link. restore() is the newest change's undo, so
it is applied first, before the undo of any older change.
"""

import re

# The All changes anchor only. The head's feed link already ends in changes.xml.
_LINK = re.compile(
    r'(<a href="/(?:disease|medicine)/[^"]+)/changes(" style="display:inline;min-height:0;'
    r'padding:12\.5px 0;margin:-12\.5px 0">All changes</a>)'
)


def restore(page: str) -> str:
    """The page with All changes opening the feed again. A page without that link is unchanged."""
    return _LINK.sub(r"\1/changes.xml\2", page)
