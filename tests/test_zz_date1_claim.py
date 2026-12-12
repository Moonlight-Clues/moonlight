"""Ticket DATE1. moonlight_check_claim hand_checks: source_overrides shows the label read date, not label_date.

Omeprazole on duodenal ulcer (corr4_list.md): source_overrides.json holds 2024-04-15 as the DailyMed
version date; the label was read on 2026-12-10. No network.
"""

from moonlight import claim_check


def test_omeprazole_hand_check_shows_the_label_read_date():
    checks = claim_check.hand_checks(["CHEMBL1503"], "MONDO_0005412", [])
    override = [c for c in checks if c["list"] == "source_overrides"]
    assert len(override) == 1
    assert override[0]["date"] == "2026-12-10"
    assert override[0]["date"] != "2024-04-15"