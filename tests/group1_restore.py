"""Ticket GROUP1. Put a .json route back to the bytes it had before this ticket.

GROUP1 changed one public sentence in a medicine route's counts (data_json.MEDICINE_COUNTS["proteins"], signed by
Shreshth 2026-12-15). The new sentence has exactly as many characters as the old one, so a route is cut at the same
row, and swapping the old sentence back gives the old bytes. LINK1's undo draws a route again with today's words,
so this one is applied after it.
"""

from moonlight import data_json

OLD = "Proteins it acts on. The pieces of one machine count once."
NEW = data_json.MEDICINE_COUNTS["proteins"]
assert len(OLD) == len(NEW)


def restore_bytes(content: bytes) -> bytes:
    return content.replace(NEW.encode("utf-8"), OLD.encode("utf-8"))
