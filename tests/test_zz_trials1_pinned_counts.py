"""Ticket TRIALS1. The page's counts equal TRIALS0's for the pinned trials file (2026-12-07).

Runs only when MOONLIGHT_PINNED_TRIALS_FILE names that file (fetch it with python -m moonlight.trials_fetch --out ...);
otherwise skipped, because the file is 52 MB and is not in git. The figures are TRIALS0's own
(docs/reports/trials_page_inputs.md), counted without the TR3b hide list, as TRIALS0 counted.
"""
import datetime
import os
import pathlib

import pytest

from moonlight import trials, trials_page

FILE = os.environ.get("MOONLIGHT_PINNED_TRIALS_FILE")
pytestmark = pytest.mark.skipif(not FILE, reason="MOONLIGHT_PINNED_TRIALS_FILE is not set")

TOP10 = (("MONDO_0007254", 1165), ("MONDO_0005233", 724), ("MONDO_0008315", 703), ("HP_0012531", 652),
         ("MONDO_0005575", 603), ("MONDO_0018874", 454), ("MONDO_0004992", 447), ("HP_0006775", 387),
         ("MONDO_0007256", 375), ("MONDO_0008170", 375))


def test_counts_equal_trials0():
    index = trials_page.build(trials.Trials.open(pathlib.Path(FILE)), datetime.date(2026, 12, 9), {})
    assert (index.recruiting, index.invited) == (27104, 1480)
    assert len(index.countries) == 158 and index.countries["United States"] == 11127
    assert len(index.known_countries) == 159  # by-invitation trials add the 159th (Venezuela)
    ranked = sorted(index.disease_recruiting.items(), key=lambda p: (-p[1], p[0]))
    assert tuple(ranked[:10]) == TOP10
    ms = index.of("MONDO_0005301")
    assert sum(1 for r in ms if not r.invited) == 205
    assert not any("South Korea" in r.countries for r in ms if not r.invited)
