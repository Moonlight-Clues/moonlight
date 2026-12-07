"""Ticket MED3. The small test site both MED3 files share.

The 18 proof diseases are built by P4's own build from the cut of the 26.09
copy (tests/fixtures/pages_p4/proof_cut_26_09.sqlite.xz), with every hand list
on. Nothing here touches the network.

make_before.py (run once on main, before MED3) uses only the parts of this
file that exist on main, so it can draw "today's" disease pages.
"""

import hashlib
import importlib.util
import json
import lzma
import pathlib

import pytest

from moonlight import api, disease_search, fetch, ot_copy

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
FIX = ROOT / "tests" / "fixtures" / "pages_p4"
CUT = FIX / "proof_cut_26_09.sqlite.xz"
CUT_26_12 = FIX / "proof_cut_26_12.sqlite.xz"  # ticket OT2: the same 18 diseases from the 26.12 copy
# Ticket OT2: moonlight/disease_search.sqlite is 26.12's now. A page built from the 26.09 cut reads the
# 26.09 search file, as it reads the 26.09 medicine facts.
SEARCH_26_09 = ROOT / "tests" / "fixtures" / "disease_search_26_09.sqlite"
LIVE = FIX / "live_answers.json.gz"
BEFORE = pathlib.Path(__file__).resolve().parent / "disease_pages_before.json"
FIXED_FINGERPRINT = "000000000000"
# Every address a disease page answers at: the three tabs, and A to Z.
VIEWS = ("", "?tab=approved&order=az", "?tab=trials", "?tab=clues")

MARKS = [pytest.mark.salt_parents, pytest.mark.wider_labels, pytest.mark.pmda_summaries,
         pytest.mark.approval_years]


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


P4 = load_script("build_pages")


def proof_slugs():
    slugs = json.loads(P4.ADDRESSES.read_text())["slugs"]
    return [(d, slugs[d]) for d in sorted(P4.PROOF_DISEASES)]


def build_pages(folder, cut_xz=CUT, **more):
    """pages.sqlite for the 18 proof diseases. Returns (cut, pages).
    cut_xz (OT2): which proof cut, 26.09's (CUT, the default) or 26.12's (CUT_26_12)."""
    import conftest
    cut = folder / "proof_cut.sqlite"
    cut.write_bytes(lzma.decompress(pathlib.Path(cut_xz).read_bytes()))
    out = folder / "pages.sqlite"
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(fetch, "_post_json", fetch._post_json)
        mp.setattr(fetch, "_send", fetch._send)
        mp.setenv(ot_copy.FILE_ENV, str(cut))
        mp.setattr(conftest, "_years_on", True)
        if pathlib.Path(cut_xz) == CUT:
            mp.setattr(disease_search, "SEARCH_PATH", SEARCH_26_09)
        try:
            P4.build(cut, out, proof_slugs(), workers=1, log=lambda line: None, **more)
        finally:
            P4.stop_app()
            ot_copy.forget()
            api.forget_answers()
    return cut, out


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
