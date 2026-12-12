"""Ticket CORR5 (MAIN 13, 12 Dec). Set CORR5's hand-list rows aside for older tests, so their pins still hold.

CORR5 appended C-387 to C-424 to moonlight/corrections.json and wrote moonlight/source_unlinks.json. Two of the
38 rows sit on pages older tests pin: menthol on asthma (C-407, one of the 18 proof diseases) and deferiprone on
sickle cell disease (C-396, the saved page of tests/test_withdrawal_region_3_19.py). Those pins were recorded
before the rows existed. As with the other hand lists (salt_parents, wider_labels, pmda_summaries, card_notes),
tests/conftest.py sets these rows aside for every test that is not marked corr5; a test that needs them opts in
with @pytest.mark.corr5. tests/test_zz_corr5_wrong_and_narrower.py is marked, and checks the rows themselves and
that setting them aside gives the asthma page back as pinned.
"""

CORR5_IDS = frozenset(f"C-{n}" for n in range(387, 425))
# Ticket CORR7 (MAIN 13, 12 Dec): CORR7's four new corrections, C-426 to C-429, are set aside the same way, for
# the same reason: older tests pin pages and answers recorded before them. tests/test_zz_corr7_kit_rows.py is
# marked corr5 and checks them.
CORR7_IDS = frozenset(f"C-{n}" for n in range(426, 430))
SET_ASIDE = CORR5_IDS | CORR7_IDS


def without_corr5(rows):
    """The corrections list without CORR5's rows and CORR7's new rows. Anything else is returned as it is."""
    if not isinstance(rows, list):
        return rows
    return [row for row in rows if not (isinstance(row, dict) and row.get("id") in SET_ASIDE)]
