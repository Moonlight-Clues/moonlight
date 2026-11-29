"""Shared paths for the ticket 3.43 study. Run every script with
    python -I scripts/study_3_43/<name>.py
Environment variables (defaults are for the study workspace):
  CHEMBL_DIR   folder with the ChEMBL 37 download          (not committed)
  OT_LOCAL     folder with the Open Targets 26.09 download (the 3.38 download)
  S36          folder holding fixtures/staging_3_36/       (from branch ccr-7ead4a40-t4kd5c)
  PAGES        folder with the 11 pages built from live answers (3.38 fixtures/local_copy_3_38/pages_live)
  LIVE_ANSWERS folder with the live answers recorded by 3.38's run_pages.py (not committed)
  WORK         scratch folder for the extract database
"""
import os, pathlib
REPO = pathlib.Path(__file__).resolve().parents[2]
EXTRACTS = REPO / "fixtures" / "chembl_3_43"
CHEMBL_DIR = pathlib.Path(os.environ.get("CHEMBL_DIR", "/tmp/chembl37"))
OT_LOCAL = pathlib.Path(os.environ.get("OT_LOCAL", "/tmp/ot_26_09"))
S36 = pathlib.Path(os.environ.get("S36", "/tmp/s36")) / "fixtures" / "staging_3_36"
PAGES = pathlib.Path(os.environ.get("PAGES", "/tmp/pages_live"))
LIVE_ANSWERS = pathlib.Path(os.environ.get("LIVE_ANSWERS", "/tmp/live_answers"))
WORK = pathlib.Path(os.environ.get("WORK", "/tmp/work_3_43"))
DB = WORK / "chembl37_extract.sqlite"
CHEMBL_URL = "https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/releases/chembl_37"
