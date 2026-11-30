"""Shared paths for the ticket 3.44 scripts. Run each with  python -I scripts/study_3_44/<name>.py
  WORK      scratch folder holding chembl37_extract.sqlite (made by scripts/study_3_43/extract_chembl.py)
  OT_LOCAL  the Open Targets 26.09 download (only the disease table is read: names and cross-references)
"""
import os, pathlib
REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = REPO / "fixtures" / "chembl_3_44"
EXT3 = REPO / "fixtures" / "chembl_3_43"
WORK = pathlib.Path(os.environ.get("WORK", "/tmp/work_3_43"))
DB = WORK / "chembl37_extract.sqlite"
OT_LOCAL = pathlib.Path(os.environ.get("OT_LOCAL", "/tmp/ot_26_09"))
CHEMBL_DIR = pathlib.Path(os.environ.get("CHEMBL_DIR", "/tmp/chembl37"))
