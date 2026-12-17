"""Ticket COUNT1. Draw the .json routes without the approved_tab count again, so the older "the routes are byte for
byte what they were" proofs still hold.

COUNT1 added one count to a medicine route's counts: "approved_tab" with its line L35. An answer counts its own
tokens, so its "tokens" moves with it, and a route cut to stay under its cap could cut at another row. Swapping
bytes back is not enough, and LINK1's undo draws a route again from scratch. So the undo is to draw without it:
inside before_count1(), data_json.MEDICINE_COUNTS holds the counts it held on main, and every route and every
older undo draws what it drew before COUNT1. Nothing else in a route changed (tests/test_count1_approved_tile.py).
"""

import contextlib

from moonlight import api, data_json

KEY = "approved_tab"


@contextlib.contextmanager
def before_count1():
    """Inside: a medicine route's counts are main's (no approved_tab), in main's order."""
    saved = data_json.MEDICINE_COUNTS
    data_json.MEDICINE_COUNTS = {k: v for k, v in saved.items() if k != KEY}
    api.forget_answers()
    try:
        yield
    finally:
        data_json.MEDICINE_COUNTS = saved
        api.forget_answers()
