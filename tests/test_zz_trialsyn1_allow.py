"""Ticket TRIALSYN1. With the switch on, a synonym link is shown only when
its disease, trial, condition and synonym are on the allow list. A link the
hand read left out is not shown. With the switch off, nothing from the list
is added.
"""

import json
import pathlib

from moonlight import trial_synonyms

ALLOW = pathlib.Path(__file__).resolve().parents[1] / "moonlight" / "trial_synonym_allow.json"
LINKS = pathlib.Path(__file__).resolve().parents[1] / "moonlight" / "trial_synonym_links.json"
# On the allow list: narcolepsy type 1, five conditions or fewer.
RIGHT = ("MONDO_0016158", "NCT06457945", "Narcolepsy Type 1", "narcolepsy type 1")
# In the 232, marked wrong: preeclampsia is not an entry condition.
LEFT_OUT = ("MONDO_0005081", "NCT06821685", "Pre-Eclampsia", "pre-eclampsia")


def test_the_allow_list_has_the_201_right_links():
    data = json.loads(ALLOW.read_text(encoding="utf-8"))
    assert data["counts"] == {"read": 232, "right": 201, "wrong": 23, "unsure": 8}
    assert len(data["links"]) == 201
    keys = {(row["disease_id"], row["nct_id"], row["condition"], row["synonym"]) for row in data["links"]}
    assert len(keys) == 201
    assert RIGHT in keys
    assert LEFT_OUT not in keys


def test_a_right_link_is_shown_and_a_left_out_link_is_not(monkeypatch):
    monkeypatch.setenv("TRIALS_SYNONYMS_ENABLED", "1")
    trial_synonyms.forget()
    right = {item["nct_id"] for item in trial_synonyms.direct_items(RIGHT[0])}
    assert RIGHT[1] in right
    left = {item["nct_id"] for item in trial_synonyms.direct_items(LEFT_OUT[0])}
    assert LEFT_OUT[1] not in left
    # Every link in the 232 file is shown only when that exact row is allowed
    # and the trial is not hidden from the disease.
    allowed = trial_synonyms._allow()
    hidden = trial_synonyms._hidden()
    links = json.loads(LINKS.read_text(encoding="utf-8"))["links"]
    shown = {}
    for link in links:
        disease_id = link["disease_id"]
        if disease_id not in shown:
            shown[disease_id] = {item["nct_id"] for item in trial_synonyms.direct_items(disease_id)}
        nct = link["nct_id"]
        key = (disease_id, nct, link["condition"], link["synonym"])
        if key in allowed and nct not in hidden.get(disease_id, ()):
            assert nct in shown[disease_id]
        else:
            assert nct not in shown[disease_id]


def test_the_switch_off_shows_no_synonym_link(monkeypatch):
    monkeypatch.delenv("TRIALS_SYNONYMS_ENABLED", raising=False)
    trial_synonyms.forget()
    assert trial_synonyms.direct_items(RIGHT[0]) == []
    assert trial_synonyms.direct_items(LEFT_OUT[0]) == []
