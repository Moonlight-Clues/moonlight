"""Ticket DEUT2. Set DEUT2's four approved deuterated forms (and their salt row) aside,
so a test that pinned a page before DEUT2 can check it the way it did (the same way the
other "back to before" helpers check one ticket's change at a time).

DEUT2 (13 Dec) put deutetrabenazine, deucravacitinib, deutivacaftor and deuruxolitinib
(with deuruxolitinib phosphate) on moonlight/deuterated_forms.json, and joined the
phosphate to deuruxolitinib on moonlight/salt_parents.json (C-432). Before it, each
folded into the medicine Open Targets names as its parent: Huntington disease's
tetrabenazine card, for one, held deutetrabenazine's approval.

tests/conftest.py sets them aside for every test not marked deut2, like CORR5's rows;
without_deut2() does the same for as long as a with block lasts. Both leave the two
files and their readers alone: only the questions the engine asks of them
(fetch.own_ingredient and fetch._hand_step) answer as before DEUT2.
"""

from contextlib import ExitStack, contextmanager
from unittest.mock import patch

from moonlight import fetch

DEUT2_FORMS = frozenset({
    "CHEMBL3137326",  # deutetrabenazine
    "CHEMBL4435170",  # deucravacitinib
    "CHEMBL4297603",  # deutivacaftor
    "CHEMBL4594381",  # deuruxolitinib
    "CHEMBL4594382",  # deuruxolitinib phosphate
})
# Ticket DEUT2's row on moonlight/salt_parents.json (C-432): deuruxolitinib phosphate.
DEUT2_SALTS = frozenset({"CHEMBL4594382"})


def deut2_patches():
    """Unstarted patches that make the engine answer as before DEUT2."""
    own, step = fetch.own_ingredient, fetch._hand_step
    return [
        patch.object(fetch, "own_ingredient",
                     lambda drug_id, _real=own: drug_id not in DEUT2_FORMS and _real(drug_id)),
        patch.object(fetch, "_hand_step",
                     lambda drug_id, _real=step: None if drug_id in DEUT2_SALTS else _real(drug_id)),
    ]


@contextmanager
def without_deut2():
    with ExitStack() as stack:
        for one in deut2_patches():
            stack.enter_context(one)
        yield
