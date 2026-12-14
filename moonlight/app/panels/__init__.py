"""Ticket APP1. The panels: one file each in this folder, found by scanning it. Each file defines PANEL, a
frame.Panel. A file whose name starts with "_" is not a panel."""

import importlib
import pathlib
from typing import List

FOLDER = pathlib.Path(__file__).resolve().parent


def names() -> List[str]:
    """The panel files' names, A to Z."""
    return sorted(p.stem for p in FOLDER.glob("*.py") if not p.name.startswith("_"))


def all_panels() -> list:
    """Every panel, A to Z by file name."""
    return [importlib.import_module(f"{__name__}.{name}").PANEL for name in names()]
