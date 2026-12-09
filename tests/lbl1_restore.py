"""Ticket LBL1. Put the old words back into a drawn page, so older "taking X out gives the old hash" proofs still hold.

LBL1 changed two sentences and added two hand notes (all UNSIGNED, see tests/test_lbl1_labels.py). A page drawn
now holds the new words; every older pin of the chain (CHROME1, SEO2, SHARE1, SRCH1, NAME1, PRT1, PRT3) was
recorded with the old ones. restore() is the newest change's undo, so it is applied first, before the
undo of any older change. The wider-group and withdrawal sentences are put back with scripts/lbl1_repin.py's own
inverse (the one the saved-fixture re-pin is proved with), and a hand note's line is taken out.
"""

import importlib.util
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("lbl1_repin", ROOT / "scripts" / "lbl1_repin.py")
repin = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(repin)

HAND_NOTE = re.compile(r'<p class="proof-note" data-slot="hand-note">[^<]*</p>')


def restore(page: str) -> str:
    """The page with the two old sentences back, and no hand note."""
    return HAND_NOTE.sub("", repin.backward(page))
