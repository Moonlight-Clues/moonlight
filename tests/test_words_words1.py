"""Ticket WORDS1: moonlight/words.json lists every public word constant on a live page or MCP answer.

Each entry's text must equal its source exactly (key = source name + JSON pointer). A mismatch FAILS the test.
A live word with an empty signature is not a failure yet: the test then ends as an expected failure (xfail) whose
message names every unsigned word. No network.
"""
import importlib
import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORDS = ROOT / "moonlight" / "words.json"


def _unesc(part):
    return part.replace("~1", "/").replace("~0", "~")


def _source(key):
    head, slash, ptr = key.partition("/")
    parts = [_unesc(p) for p in ptr.split("/")] if slash else []
    if head.endswith(".json"):
        node = json.loads((ROOT / "moonlight" / head).read_text(encoding="utf-8"))
    else:
        module, name = head.split(".", 1)
        node = getattr(importlib.import_module(f"moonlight.{module}"), name)
    for p in parts:
        node = node[int(p)] if isinstance(node, (list, tuple)) else node[p]
    return node


def test_words_match_their_source_and_unsigned_live_words_are_named():
    rows = json.loads(WORDS.read_text(encoding="utf-8"))
    keys = [r["key"] for r in rows]
    assert len(keys) == len(set(keys)), "a key is listed twice"
    wrong = []
    for r in rows:
        assert set(r) == {"key", "file", "text", "signed_by", "signed_on"}, r["key"]
        assert r["signed_by"] in ("", "Shreshth", "Kashish"), r["key"]
        if r["signed_by"] != "Kashish":  # a Kashish comment may give no date
            assert (r["signed_by"] == "") == (r["signed_on"] == ""), f"{r['key']}: half a signature"
        else:
            assert r["signed_on"] == "" or r["signed_on"][:2] == "20", r["key"]
        try:
            ok = _source(r["key"]) == r["text"]
        except (KeyError, IndexError, AttributeError, ValueError):
            ok = False
        if not ok:
            wrong.append(r["key"])
    assert not wrong, "words.json differs from its source for: " + ", ".join(wrong)
    unsigned = [r["key"] for r in rows if not r["signed_by"]]
    if unsigned:
        pytest.xfail(f"{len(unsigned)} live words have no signature yet:\n" + "\n".join(unsigned))
