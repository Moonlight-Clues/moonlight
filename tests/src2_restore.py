"""Ticket SRC2. Draw the .json routes with main's sources again, so the older "the routes are byte for byte what
they were" proofs still hold.

SRC2 changed only the sources an answer carries: HGNC's licence is "CC0 1.0." and the one "FDA, EMA, PMDA"
source is three, FDA, EMA and PMDA. An answer counts its own tokens, so its "tokens" moves with them, and a route
cut to stay under its cap could cut at another row. Swapping bytes back is not enough, and LINK1's undo draws a
route again from scratch. So the undo is to draw with main's sources: inside main_sources(), data_json holds
main's HGNC, REGULATORS and SOURCES, and every route and every older undo draws what it drew before SRC2.
tests/test_zz_src2.py proves that sources (and the token count that measures them) are the only change.
"""

import contextlib

from moonlight import api, data_json

MAIN_REGULATORS = {"name": "FDA, EMA, PMDA", "used_for": "Approvals and boxed warnings, read by hand",
                   "licence": "FDA (openFDA): CC0 1.0. FDA labels, read on DailyMed: Source: National Library "
                              "of Medicine. EMA: Source: European Medicines Agency. PMDA: Public Data License "
                              "1.0. Source: Pharmaceuticals and Medical Devices Agency (PMDA) website, linked on "
                              "each card."}
MAIN_HGNC = {"name": "HGNC", "used_for": "Protein symbols and names", "licence": "CC0."}


def main_source_lists() -> dict:
    return {
        "disease": [data_json.OPEN_TARGETS, data_json.CLINICAL_TRIALS, MAIN_REGULATORS],
        "medicine": [data_json.OPEN_TARGETS, data_json.CLINICAL_TRIALS, MAIN_REGULATORS],
        "protein": [data_json.OPEN_TARGETS, MAIN_HGNC, MAIN_REGULATORS],
    }


@contextlib.contextmanager
def main_sources():
    """Inside: data_json's sources are main's (corrections lists the one regulator source again)."""
    saved = data_json.HGNC, data_json.REGULATORS, data_json.SOURCES
    data_json.HGNC, data_json.REGULATORS, data_json.SOURCES = MAIN_HGNC, (MAIN_REGULATORS,), main_source_lists()
    api.forget_answers()
    try:
        yield
    finally:
        data_json.HGNC, data_json.REGULATORS, data_json.SOURCES = saved
        api.forget_answers()
