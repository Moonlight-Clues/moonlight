#!/bin/bash
# Ticket 3.43: every step in order. Needs a venv with duckdb and requests (study tools, NOT added to
# requirements.txt) and the 3.36 / 3.38 inputs below. Run from the repo root.
#   WORK=<scratch> bash scripts/study_3_43/run_all.sh
set -euo pipefail
WORK=${WORK:?set WORK to a scratch folder}
PY=${PY:-$WORK/venv/bin/python}
export CHEMBL_DIR=$WORK/chembl37 WORK_DIR=$WORK OT_LOCAL=${OT_LOCAL:-$WORK/ot_26_09} S36=${S36:-$WORK/s36}
export WORK=$WORK/work_3_43 PAGES=${PAGES:-$WORK/../pages_live} LIVE_ANSWERS=${LIVE_ANSWERS:-$WORK/../live_answers}
run() { "$PY" -I scripts/study_3_43/"$@"; }
# inputs from earlier tickets (not on this branch): 3.36 saved live answers (branch ccr-7ead4a40-t4kd5c) and the
# 3.38 download of Open Targets 26.09, pages and recorded live answers (branch ccr-aa2c19e9-c44uy1: scripts/study_3_38/run_all.sh)

run source_versions.py                 # which ChEMBL Open Targets 26.09 used
run download_check.py                  # folder listing, ONE curl stream with resume, SHA-256
run licence.py                         # LICENSE, REQUIRED.ATTRIBUTION, README into fixtures/chembl_3_43/release_folder_texts
run mysql_dump.py                      # test of the dump reader
run extract_chembl.py                  # stream the seven tables out of the tarball, nothing unpacked
run q1_indications.py
run q2_first_approval.py
run q3_withdrawn.py
run q4_families.py
run q5_names.py
run q6_corrections.py
run build_extract_size.py
run make_report.py
