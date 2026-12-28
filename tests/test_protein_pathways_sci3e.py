"""Ticket SCI3e step 2. Pathways and gnomAD counts for every protein page with a science row.

EXAMPLE: TP53's For scientists box draws "Show all 47 pathways" and "12 seen in gnomAD, about 46 expected."
ZFX, one of the 173 science rows with neither part, draws neither heading.

The committed file is moonlight/protein_pathways.json.gz. No network.
"""

import pytest

from moonlight import protein_pathways, protein_science, science_box as box

TP53 = "ENSG00000141510"
ZFX = "ENSG00000005889"  # one of the 173 science rows with neither Pathways nor the counts part
PATHWAYS_HEADING = "Pathways"
COUNTS_HEADING = "Changes that switch this gene off, counted"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*_args, **_kwargs):
        raise AssertionError("SCI3e must not touch the network")

    import requests
    monkeypatch.setattr(requests, "get", refuse)
    monkeypatch.setattr(requests, "post", refuse)
    monkeypatch.setattr(requests, "Session", refuse)


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("SCIENTIST_VIEW_ENABLED", "1")


def _box(slug):
    row = protein_science.row_for_slug(slug)
    assert row is not None
    return box.html(row, slug.upper(), None, protein_pathways.facts_for(row["protein_id"]))


def test_tp53_draws_pathways_and_gnomad_counts(on):
    drawn = _box("tp53")
    assert "Show all 47 pathways" in drawn
    assert "12 seen in gnomAD, about 46 expected." in drawn
    facts = protein_pathways.facts_for(TP53)
    assert facts is not None and len(facts["pathways"]) == 47
    assert facts["lof"]["seen"] == 12 and round(facts["lof"]["expected"]) == 46


def test_zfx_draws_neither_pathways_nor_counts(on):
    facts = protein_pathways.facts_for(ZFX)
    assert facts is not None
    assert not box.has_pathways(facts) and not box.has_counts(facts)
    drawn = _box("zfx")
    assert PATHWAYS_HEADING not in drawn
    assert COUNTS_HEADING not in drawn
    assert "Show all" not in drawn
    assert "seen in gnomAD" not in drawn
