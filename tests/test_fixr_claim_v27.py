"""Ticket FIXR, item 14 (V27): the claim check tries US spellings on a miss, from a fixed list kept as data.

"imatinib is approved for chronic myeloid leukaemia" must match, on CHECK1's small site (tests/med3/helper.py). A
misspelling the list does not hold is never guessed. No network.
"""

import test_zz_check1_claim as check1
from test_zz_check1_claim import built, site  # noqa: F401  (fixtures: CHECK1's small site)

pytestmark = check1.pytestmark


def test_v27_imatinib_is_approved_for_chronic_myeloid_leukaemia(site, monkeypatch):  # noqa: F811
    check1.on(monkeypatch)
    us, uk, guess = check1.call([
        ("moonlight_check_claim", {"medicine": "imatinib", "disease": "chronic myeloid leukemia"}),
        ("moonlight_check_claim", {"medicine": "imatinib", "disease": "chronic myeloid leukaemia"}),
        ("moonlight_check_claim", {"medicine": "imatinib", "disease": "chronic myelloid leukaemia"})])
    assert us["standing"]["value"] == "approved", us
    assert uk["standing"] == us["standing"] and uk["disease"] == us["disease"] and uk["medicine"] == us["medicine"]
    assert guess.get("error") in ("no_match", "no_match_choices"), guess  # never a guess beyond the list
