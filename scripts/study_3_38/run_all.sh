#!/bin/bash
# Ticket 3.38: every step in order. Needs: a venv with duckdb, requests, fastapi,
# httpx, pyarrow (study tools; NOT added to requirements.txt), network for the
# first block. Run from the repo root.   WORK=<scratch dir> bash scripts/study_3_38/run_all.sh
set -euo pipefail
WORK=${WORK:?set WORK to a scratch folder}
PY=${PY:-$WORK/venv/bin/python}
export OT_LOCAL=$WORK/ot_26_09 S36=$WORK/s36
F=fixtures/local_copy_3_38
run() { "$PY" -I scripts/study_3_38/"$@"; }

# 0. the 3.36 live answers (not on this branch): branch ccr-7ead4a40-t4kd5c
mkdir -p "$S36"; git fetch origin ccr-7ead4a40-t4kd5c
git archive FETCH_HEAD fixtures/staging_3_36 | tar -x -C "$S36"  # gives $S36/fixtures/staging_3_36

# 1. what exists, then the downloads (ONE stream at a time: the proxy resets parallel ones)
run list_sizes.py
run download.py output/disease output/target output/clinical_indication output/clinical_report \
    output/clinical_target output/drug_molecule output/drug_mechanism_of_action output/drug_warning \
    output/association_overall_indirect output/association_by_datatype_indirect \
    view/association_otf view/search_disease
run disk_sizes.py
run version_check.py
run map_questions.py

# 3/4. the live side (network): the 11 pages, kept answer by answer
run run_pages.py live "$WORK/pages_live" "$WORK/live_answers"
run live_vs_local_targets.py "$WORK/live_answers" $F/live_vs_local_target_drugs.json --reask 4
run compare_answers.py "$WORK/live_answers" $F/answer_compare.json
run compare_answers.py "$WORK/live_answers" $F/answer_compare_output_datasets.json output
run fit_weights.py $F/fit_weights.json
run otf_check.py $F/otf_check.json
run otf_check.py $F/otf_check_equal_weights.json equal

# 4. the local side (offline) and the comparisons
run run_pages.py local "$WORK/pages_local"
ASSOC=output run run_pages.py local "$WORK/pages_local_output"
run compare_pages.py "$WORK/pages_live" "$WORK/pages_local" $F/page_compare.json
run compare_pages.py "$WORK/pages_live" "$WORK/pages_local_output" $F/page_compare_output_datasets.json
"$PY" -I - <<PYEOF
import json
d = json.load(open("$F/live_vs_local_target_drugs.json"))
json.dump([e["protein"] for e in d["differ"] if e["live_reports_kept"] < e["local_reports"]], open("$WORK/short.json", "w"))
json.dump([e["protein"] for e in d["differ"]], open("$WORK/all9.json", "w"))
PYEOF
run run_pages.py livepatch "$WORK/pages_patch_short" "$WORK/live_answers" "$WORK/short.json"
run run_pages.py livepatch "$WORK/pages_patch_all" "$WORK/live_answers" "$WORK/all9.json"
run compare_pages.py "$WORK/pages_patch_short" "$WORK/pages_local" $F/page_compare_live_short_answers_replaced.json
run compare_pages.py "$WORK/pages_patch_all" "$WORK/pages_local" $F/page_compare_live_9_proteins_replaced.json
mkdir -p $F/pages_live $F/pages_local
cp "$WORK"/pages_live/*.json $F/pages_live/; cp "$WORK"/pages_local/*.json $F/pages_local/

# 5/6. search, size, build cost
run search_study.py $F/search_study.json
run build_release_db.py "$WORK/release_26_09.sqlite"
run otf_timing.py $F/otf_timing.json 150

# report
run make_report.py
