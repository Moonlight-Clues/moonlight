"""Ticket 2.64. Three list fixes (sheet D1, Part 3 rows 9-10).

Lists only: one entry in moonlight/approvals.json, two in moonlight/confirmed.json.

  * Imatinib (CHEMBL941) on the pre-B acute lymphoblastic leukaemia page
    (MONDO_0020511, the page tests/test_family.py calls PRE_B_ALL) leaves
    "Already being studied" for the Approved main list, marked "limited", from
    the DailyMed Gleevec label (it names Philadelphia chromosome positive ALL).
    The card says, in Kashish's signed words:
        The label covers only some people with this disease.
  * Anagliptin (Suiny) and tofogliflozin (Deberza) on type 2 diabetes
    (MONDO_0005148) keep their place on Approved; their Source record opens
    the Japanese package insert (PMDA). Product opened both links: each is the
    Japanese label and names type 2 diabetes (2型糖尿病).

Saved answers, no network: fixtures/list_fixes_2_64/before/<disease>.clues.json
is the live /api/clues answer of 2026-11-26 on main 401018f, and .../after/ the
answer with the three entries, both saved as sent (Open Targets data 26.09).
"""

import json

from hand_ids import without_correction_id, own_entries, own_in_order, by_id
import pathlib

import pytest

from moonlight import engine

ROOT = pathlib.Path(__file__).resolve().parent.parent
LISTS = ROOT / "moonlight"
SAVED = ROOT / "fixtures" / "list_fixes_2_64"
THE_DAY = "2026-11-26"

PRE_B_ALL = "MONDO_0020511"
T2D = "MONDO_0005148"
IMATINIB = "CHEMBL941"
ANAGLIPTIN = "CHEMBL1929396"
TOFOGLIFLOZIN = "CHEMBL2110731"

# Kashish's words, exactly (26 Nov sheet).
LIMIT_LINE = "The label covers only some people with this disease."
ADDED_LINE = "This approval is missing from the database. We added it from the official label."

GLEEVEC = ("https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm"
           "?setid=211ef2da-2868-4a77-8055-1cb2cd78e24b")
SUINY = "https://www.pmda.go.jp/PmdaSearch/iyakuDetail/ResultDataSetPDF/300297_3969016F1023_1_12"
DEBERZA = "https://www.pmda.go.jp/PmdaSearch/iyakuDetail/ResultDataSetPDF/270072_3969021F1032_1_12"

IMATINIB_ENTRY = {"medicine_id": IMATINIB, "name": "Imatinib", "disease_id": PRE_B_ALL,
                  "date": THE_DAY, "label": GLEEVEC, "limited": True}
CONFIRMED_ENTRIES = [
    {"medicine_id": ANAGLIPTIN, "disease_id": T2D, "date": THE_DAY, "label": SUINY},
    {"medicine_id": TOFOGLIFLOZIN, "disease_id": T2D, "date": THE_DAY, "label": DEBERZA},
]
APPROVALS_ROWS = [IMATINIB_ENTRY]  # the rows this ticket adds to approvals.json
CONFIRMED_ROWS = CONFIRMED_ENTRIES  # the rows this ticket adds to confirmed.json
BECAPLERMIN = "CHEMBL1201556"
# Kashish, 26 Nov: becaplermin's marker is right. Imatinib, now approved, turns
# PDGFRB down and becaplermin turns it up; that is what the rule is for.
OPPOSITE_WAY = "Opposite way to the approved medicines for this disease."


def load(path):
    return without_correction_id(json.loads(path.read_text(encoding="utf-8")))


def answer(state, disease_id):
    return load(SAVED / state / f"{disease_id}.clues.json")


def cards(page):
    """(tab, card) for every card of the page; box tabs holding bare ids are skipped."""
    return [(tab, card) for tab, value in page.items() if isinstance(value, list)
            for card in value if isinstance(card, dict) and "id" in card]


def places(page, medicine_id):
    return [tab for tab, card in cards(page) if card["id"] == medicine_id]


def card(page, tab, medicine_id):
    (found,) = [c for t, c in cards(page) if t == tab and c["id"] == medicine_id]
    return found


# ---- the files ----

def test_approvals_json_ends_with_the_imatinib_entry_and_keeps_the_older_imatinib_entry():
    entries = load(LISTS / "approvals.json")
    # Ticket 2.64 appends one entry at the very end.
    # Ticket 3.49 (desk batch A) adds two after it: sarilumab and secukinumab on PMR.
    # Ticket 3.55 adds three after those: sparsentan, obinutuzumab, atacicept.
    # Ticket 3.64 adds one more after those: iptacopan on C3 glomerulopathy.
    # Ticket 3.65: found by id, no end slice.
    (mine,) = own_entries("approvals", [(IMATINIB, PRE_B_ALL)])
    assert without_correction_id(mine) == IMATINIB_ENTRY
    older = [e for e in entries[:entries.index(IMATINIB_ENTRY)] if e["medicine_id"] == IMATINIB]
    assert [(e["disease_id"], e.get("limited")) for e in older] == [("MONDO_0016586", True)]
    pairs = [(e["medicine_id"], e["disease_id"]) for e in entries]
    assert len(pairs) == len(set(pairs))


def test_confirmed_json_ends_with_the_two_japanese_labels():
    entries = load(LISTS / "confirmed.json")
    # Ticket 3.65: found by id, as one block, no end slice.
    assert [without_correction_id(e) for e in own_in_order("confirmed", CONFIRMED_ENTRIES, adjacent=True)] == CONFIRMED_ENTRIES
    pairs = [(e["medicine_id"], e["disease_id"]) for e in entries]
    assert len(pairs) == len(set(pairs))


def test_the_engine_reads_the_new_entries():
    hand = [e for e in engine.approvals_by_hand()
            if (e.medicine_id, e.disease_id) == (IMATINIB, PRE_B_ALL)]
    assert len(hand) == 1 and hand[0].limited is True
    labels = engine.confirmed_by_label()
    assert labels[(ANAGLIPTIN, T2D)] == SUINY
    assert labels[(TOFOGLIFLOZIN, T2D)] == DEBERZA


def test_both_new_confirmed_links_are_https_pmda_package_inserts():
    for entry in CONFIRMED_ENTRIES:
        assert entry["label"].startswith("https://www.pmda.go.jp/PmdaSearch/iyakuDetail/")


# ---- EXAMPLE: pre-B ALL, imatinib ----

def test_imatinib_before_was_only_in_trials():
    assert places(answer("before", PRE_B_ALL), IMATINIB) == ["being_studied"]


def test_imatinib_after_is_on_the_main_approved_list_and_nowhere_else():
    page = answer("after", PRE_B_ALL)
    assert places(page, IMATINIB) == ["approved"]


def test_imatinib_card_shows_the_limit_line_the_added_line_and_the_gleevec_label():
    c = card(answer("after", PRE_B_ALL), "approved", IMATINIB)
    assert c["limit_note"] == LIMIT_LINE == engine.LIMITED_LINE
    assert c["proof_note"] == ADDED_LINE
    assert c["source"] == GLEEVEC
    assert c["medicine"] == "Imatinib"


def test_the_pre_b_all_page_changes_only_where_imatinib_moves():
    before, after = answer("before", PRE_B_ALL), answer("after", PRE_B_ALL)
    old = {(t, c["id"]): c for t, c in cards(before)}
    new = {(t, c["id"]): c for t, c in cards(after)}
    gone = set(old) - set(new)
    added = set(new) - set(old)
    gone = {k for k in gone if k[0] != "opposite_way_box"}
    added = {k for k in added if k[0] != "opposite_way_box"}
    assert gone == {("being_studied", IMATINIB)}
    assert added == {("approved", IMATINIB)}
    for key in set(old) & set(new):
        if key == ("new_clues", BECAPLERMIN):
            continue  # the one allowed change, checked in the next test
        assert old[key] == new[key], key
    for key in before.keys() | after.keys():
        if isinstance(before.get(key), list) or key == "opposite_way_box":
            continue
        assert before.get(key) == after.get(key), key
    # The same rule that marks becaplermin's row also lists it in the folded box (approved by Kashish).
    assert after["opposite_way_box"] == [BECAPLERMIN] and "opposite_way_box" not in before


def test_becaplermin_gains_only_the_opposite_way_marker_on_its_pdgfrb_row():
    key = ("new_clues", BECAPLERMIN)
    old = card(answer("before", PRE_B_ALL), *key)
    new = card(answer("after", PRE_B_ALL), *key)
    assert places(answer("after", PRE_B_ALL), BECAPLERMIN) == ["new_clues"]
    marked = [p for p in new["proteins"] if "opposite_way" in p]
    assert [(p["symbol"], p["direction"], p["opposite_way"]) for p in marked] == [
        ("PDGFRB", "up", OPPOSITE_WAY)]
    stripped = [{k: v for k, v in p.items() if k != "opposite_way"} for p in new["proteins"]]
    assert stripped == old["proteins"]
    assert {k: v for k, v in new.items() if k != "proteins"} == \
        {k: v for k, v in old.items() if k != "proteins"}
    imatinib = card(answer("after", PRE_B_ALL), "approved", IMATINIB)
    assert {p["symbol"]: p["direction"] for p in imatinib["proteins"]}["PDGFRB"] == "down"


def test_pre_b_all_approved_list_is_still_a_to_z():
    approved = [c["medicine"] for c in answer("after", PRE_B_ALL)["approved"]]
    assert approved == sorted(approved, key=str.casefold)


# ---- EXAMPLE: type 2 diabetes, anagliptin and tofogliflozin ----

@pytest.mark.parametrize("medicine_id, label", [(ANAGLIPTIN, SUINY), (TOFOGLIFLOZIN, DEBERZA)])
def test_the_japanese_cards_keep_their_place_and_open_the_japanese_label(medicine_id, label):
    before, after = answer("before", T2D), answer("after", T2D)
    assert places(before, medicine_id) == places(after, medicine_id) == ["approved"]
    ids_before = [c["id"] for c in before["approved"]]
    ids_after = [c["id"] for c in after["approved"]]
    assert ids_before.index(medicine_id) == ids_after.index(medicine_id)
    assert ids_before == ids_after
    old, new = card(before, "approved", medicine_id), card(after, "approved", medicine_id)
    assert old["source"].startswith("https://ttd.idrblab.cn/")
    assert new["source"] == label
    assert {k: v for k, v in old.items() if k != "source"} == \
        {k: v for k, v in new.items() if k != "source"}


def test_the_japanese_cards_gain_no_grey_line():
    after = answer("after", T2D)
    for medicine_id in (ANAGLIPTIN, TOFOGLIFLOZIN):
        c = card(after, "approved", medicine_id)
        assert "proof_note" not in c and "limit_note" not in c and "warning" not in c


def test_nothing_else_on_the_type_2_diabetes_page_changes():
    before, after = answer("before", T2D), answer("after", T2D)
    changed = {ANAGLIPTIN, TOFOGLIFLOZIN}
    assert before.keys() == after.keys()
    for key in before:
        if key == "approved":
            old = {c["id"]: c for c in before[key] if c["id"] not in changed}
            new = {c["id"]: c for c in after[key] if c["id"] not in changed}
            assert old == new
        else:
            assert before[key] == after[key], key
