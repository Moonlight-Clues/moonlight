#!/bin/bash
# Ticket 3.44, in order. Needs the ChEMBL 37 extract made by ticket 3.43 (scripts/study_3_43/extract_chembl.py)
# and the Open Targets 26.09 disease table; duckdb in the venv. Run from the repo root.
set -euo pipefail
PY=${PY:-python3}
$PY -I scripts/study_3_44/newest_release.py       # step 1 and 4: newest release, official address
$PY -I scripts/study_3_44/check_items.py          # steps 2 and 3: check every hand-list item
$PY -I scripts/study_3_44/make_email.py           # the draft email
