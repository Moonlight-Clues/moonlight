"""Ticket WORDS2: no word may be left "Pending V2.0" when the V2.0 freeze is on.

Skipped unless V2_FREEZE=1. Fails while any row of moonlight/words.json is signed_by "Pending V2.0".
"""
import json
import os
import pathlib

import pytest

WORDS = pathlib.Path(__file__).resolve().parent.parent / "moonlight" / "words.json"


@pytest.mark.skipif(os.environ.get("V2_FREEZE") != "1", reason="runs only with V2_FREEZE=1")
def test_no_word_is_pending_v2():
    rows = json.loads(WORDS.read_text(encoding="utf-8"))
    pending = [f"{r['key']} ({r.get('log')})" for r in rows if r.get("signed_by") == "Pending V2.0"]
    assert not pending, "Words still Pending V2.0:\n" + "\n".join(pending)
