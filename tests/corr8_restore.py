"""Ticket CORR8a (MAIN 13, 13 Dec). Set CORR8a's hand-list rows aside for older tests.

CORR8a appended C-434 to C-580 to moonlight/corrections.json (147 UNSIGNED wrong-approval
rows). Older tests pin pages and answers recorded before them.

tests/conftest.py sets these rows aside for every test that is not marked corr8; a test
that needs them opts in with @pytest.mark.corr8.
"""

CORR8_IDS = frozenset(f"C-{n}" for n in range(434, 581))


def without_corr8(rows):
    """The corrections list without CORR8a's rows. Anything else is returned as it is."""
    if not isinstance(rows, list):
        return rows
    return [row for row in rows if not (isinstance(row, dict) and row.get("id") in CORR8_IDS)]


def without_corr5_and_corr8(rows):
    """For older tests that load moonlight/corrections.json directly (not engine._read_corrections)."""
    from corr5_restore import without_corr5

    return without_corr8(without_corr5(rows))