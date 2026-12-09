"""Ticket UI3, fix 1: Share lines up left like Print this page and New search, and keeps its 44 px tap size."""

import re

from moonlight import disease_page


def _rule(selector_id: str) -> str:
    css = disease_page.SHARE_CSS
    return next(r for r in re.findall(r"([^{}]+)\{([^{}]*)\}", css) if selector_id in r[0].split(","))[1]


def test_share_is_left_aligned_like_its_neighbours_and_keeps_44px():
    for sid in ("#share-page", "#share-page-top"):
        body = _rule(sid)
        assert "justify-content:flex-start" in body, sid
        assert "justify-content:center" not in body, sid
        assert "min-width:44px" in body and "min-height:44px" in body, sid
    assert "justify-content:center" not in disease_page.SHARE_CSS
