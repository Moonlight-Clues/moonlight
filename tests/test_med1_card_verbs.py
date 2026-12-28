"""Ticket MED1 step 2. A disease-page medicine card says what the medicine does.

EXAMPLE (Kashish, signed 2026-12-28):
- ANTAGONIST on AR reads "Blocks AR, the androgen receptor".
- A no-path card that holds a protein and an action type gets that same line, the
  direction label, and "GNRHR is not among the 25 proteins most linked to this disease."
- No action type held: "Acts on {SYMBOL}, the {full name}".
- A card with a protein name but no ENSG, and a card with neither, stay as today.
- Every action type in the 26.12 copy has an entry in the one verb table.

No network. The action types are the distinct moa.action_type values of Open Targets 26.12,
saved in tests/fixtures/med1/action_types.json.
"""
import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
TYPES = json.loads((ROOT / "tests" / "fixtures" / "med1" / "action_types.json").read_text(encoding="utf-8"))

SIGNED = {
    "INHIBITOR": "Blocks",
    "ANTAGONIST": "Blocks",
    "BLOCKER": "Blocks",
    "ALLOSTERIC ANTAGONIST": "Blocks",
    "AGONIST": "Activates",
    "ACTIVATOR": "Activates",
    "PARTIAL AGONIST": "Partly activates",
    "POSITIVE MODULATOR": "Boosts",
    "POSITIVE ALLOSTERIC MODULATOR": "Boosts",
    "NEGATIVE MODULATOR": "Dampens",
    "NEGATIVE ALLOSTERIC MODULATOR": "Dampens",
    "ANTISENSE INHIBITOR": "Lowers",
    "RNAI INHIBITOR": "Lowers",
    "GENE EDITING NEGATIVE MODULATOR": "Lowers",
    "INVERSE AGONIST": "Lowers",
    "OPENER": "Opens",
    "DEGRADER": "Breaks down",
    "HYDROLYTIC ENZYME": "Breaks down",
    "PROTEOLYTIC ENZYME": "Breaks down",
    "STABILISER": "Stabilises",
    "DISRUPTING AGENT": "Disrupts",
    "BINDING AGENT": "Binds to",
    "MODULATOR": "Acts on",
    "OTHER": "Acts on",
    "EXOGENOUS GENE": "Acts on",
    "EXOGENOUS PROTEIN": "Acts on",
    "VACCINE ANTIGEN": "Acts on",
    "SUBSTRATE": "Acts on",
    "RELEASING AGENT": "Acts on",
    "CROSS-LINKING AGENT": "Acts on",
}

NOTE = "{symbol} is not among the 25 proteins most linked to this disease."
NO_PATH = ("This medicine does not act on one of the 25 proteins most linked to this disease, "
           "so no path is shown.")


def test_every_action_type_in_the_data_has_a_verb():
    from moonlight import medicine_action
    missing = [kind for kind in TYPES if kind not in medicine_action.VERBS]
    assert not missing, "action type in the data with no verb: " + ", ".join(missing)
    assert set(TYPES) == set(SIGNED)


@pytest.mark.parametrize("kind,verb", sorted(SIGNED.items()))
def test_the_signed_verb(kind, verb):
    from moonlight import medicine_action
    assert medicine_action.VERBS[kind] == verb
    assert medicine_action.verb_for([kind]) == verb


def test_an_unknown_type_and_a_missing_type_both_say_acts_on():
    from moonlight import medicine_action
    assert medicine_action.verb_for(["NOT A REAL TYPE"]) == "Acts on"
    assert medicine_action.verb_for([]) == "Acts on"
    assert medicine_action.verb_for(["ANTAGONIST", "AGONIST"]) == "Acts on"


def test_the_card_line_and_the_note():
    from moonlight import medicine_action
    assert medicine_action.line("Blocks", "AR", "androgen receptor") == "Blocks AR, the androgen receptor"
    assert medicine_action.note("GNRHR") == "GNRHR is not among the 25 proteins most linked to this disease."
    assert medicine_action.NOTE == NOTE


def test_the_signed_words_are_in_words_json():
    rows = {row["key"]: row for row in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    for verb in sorted(set(SIGNED.values())):
        found = [row for row in rows.values() if row["text"] == verb and row["file"] == "moonlight/medicine_action.py"]
        assert found, verb
        assert found[0]["signed_by"] == "Kashish" and found[0]["signed_on"] == "2026-12-28"
    note = rows["medicine_action.NOTE"]
    assert note["text"] == NOTE
    assert note["signed_by"] == "Kashish" and note["signed_on"] == "2026-12-28"


def test_the_old_no_path_sentence_is_unchanged():
    from moonlight import disease_page
    assert disease_page.NO_PATH == NO_PATH
