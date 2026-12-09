"""Ticket LBL1. Put the old words back into an API answer, so a test can check that an answer differs from the one
it pinned before LBL1 only by LBL1's words (the way names_back_to_before does for NAME1 and the other "back to
before" helpers do for theirs).

back_to_before(value): a copy of an API answer (any part of it) in which the new wider-group sentence and the new
withdrawal line are the old ones again, and a card's "hand_note" is gone. Nothing else changes.
"""

import lbl1_restore


def back_to_before(value):
    if isinstance(value, str):
        return lbl1_restore.repin.backward(value)
    if isinstance(value, list):
        return [back_to_before(item) for item in value]
    if isinstance(value, dict):
        return {key: back_to_before(item) for key, item in value.items() if key != "hand_note"}
    return value


def old_route_bytes(content):
    """A .json route's bytes with LBL1's words put back (same writer as the route, tokens counted again)."""
    from moonlight import data_json
    value = __import__("json").loads(content.decode("utf-8"))
    assert data_json.body_of(value).encode("utf-8") == content, "the route's JSON is written some other way"
    old = back_to_before(value)
    if "tokens" in old:
        old = data_json.with_tokens({k: v for k, v in old.items() if k not in ("tokens", "token_method")})
    return data_json.body_of(old).encode("utf-8")
