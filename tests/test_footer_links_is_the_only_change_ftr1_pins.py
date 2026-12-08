"""Ticket FTR1. The same proof for the two other sets of pinned pages: OT2's 26.12 disease pages
(tests/ot2/disease_pages_26_12.json) and 3D1's four protein pages (tests/3d1/protein_pages_before.json).
Each page drawn now has FTR1's pieces taken out (tests/test_footer_links_is_the_only_change_ftr1.py) and must hash
to the pins as they were before FTR1, kept in tests/ot2/disease_pages_26_12_before_ftr1.json and
tests/3d1/protein_pages_before_ftr1.json. Saved files only, no network."""

import json
import test_footer_is_the_only_change_ftr2 as ftr2  # FTR2 (8 Dec): its pieces are the newest, taken out first
import pathlib

import test_ot2_pinned_pages_26_12 as ot2
import test_shape3d_3d1 as shape3d_test
import pytest
from test_protein_pages_pp2 import built  # noqa: F401  (fixture: 3D1's small site)
from test_shape3d_3d1 import pages  # noqa: F401  (fixture: its four protein pages)
from test_footer_links_is_the_only_change_ftr1 import without_ftr1

helper = ot2.helper
pytestmark = helper.MARKS
HERE = pathlib.Path(__file__).resolve().parent
OT2_OLD = HERE / "ot2" / "disease_pages_26_12_before_ftr1.json"
P3D_OLD = HERE / "3d1" / "protein_pages_before_ftr1.json"


@pytest.fixture(scope="module")
def built_26_12(tmp_path_factory):
    return helper.build_pages(tmp_path_factory.mktemp("ftr1_ot2"), cut_xz=helper.CUT_26_12)


def test_taking_out_the_footer_links_group_gives_back_ot2s_26_12_pins(built_26_12, monkeypatch, no_hidden_trials):
    sha = helper.sha
    monkeypatch.setattr(ot2.helper, "sha", lambda text: sha(without_ftr1(ftr2.without_ftr2(text))))
    found = ot2.draw(built_26_12, monkeypatch)
    assert found == json.loads(OT2_OLD.read_text(encoding="utf-8")) and len(found) == 72


def test_taking_out_the_footer_links_group_gives_back_3d1s_protein_pins(pages):
    old = json.loads(P3D_OLD.read_text(encoding="utf-8"))
    assert len(old) == 4
    for address, wanted in old.items():
        page = without_ftr1(ftr2.without_ftr2(pages["pages"][address]))
        if address == "/protein/nr3c1":
            page = shape3d_test.without_3d(page)
        assert shape3d_test.pp2.helper.sha(page) == wanted, address


