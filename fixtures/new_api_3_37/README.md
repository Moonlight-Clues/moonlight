# fixtures/new_api_3_37 (ticket 3.37)

Copied from branch `ccr-7ead4a40-t4kd5c`, `fixtures/staging_3_36/` (saved 2026-11-29):

- `live/{version,targets,disease_drugs,target_drugs}`: live answers (old API). Only the first ask of each disease list is kept (the two asks were identical, STAGING_REPORT.md section 2).
- `staging/version/refused_with_iteration.json`: staging refusing the old version question. `with_revision.json`: the new one answering (26.12).
- `staging/targets`: staging answers with `datasourceScores`. `staging/target_drugs`: staging answers in one page of 500 with the default warnings page (no `count`).
- `staging/disease_drugs_w100/`: from commit 0976e79 of that branch: the disease-drugs question 100 medicines at a time with `drugWarnings(page: {index: 0, size: 100}) { count rows }` on every drug, parent and child form (32 answers, 2 `_REFUSED` answers for 1000 medicines with 100 warnings). `report_section7.json`: the numbers of STAGING_REPORT.md section 7 (corrected) the tests compare against.
- `staging/probes/`: `associationDatasources.json` (the API's own source-to-kind list), `drug_warnings_paged.json`, `drug_warnings_default_diclofenac.json`.
- `staging/target_drugs/size1000_REFUSED_ENSG00000000938.json`: the word-for-word "Query is too complex." refusal.
- `schema/staging_full_schema.json`: the whole staging schema (the "second request"). Tests check every new question text against it.

Made in this ticket, from the LIVE API only (nothing was sent to staging): `live_evidence/` and `record_live_evidence.py`.
- `association_datasources.json`: live has `Query.associationDatasources` but answers an EMPTY list; the list is read from the staging answer in `staging/probes/` instead.
- `MONDO_*.json`: the 25 proteins of each of the 11 diseases with `datatypeScores` AND `datasourceScores` together (20 source ids, 8 kind ids).

`compare_evidence.py` (offline) writes `evidence_comparison.json`: each kind score rebuilt from its sources (the rule in `fetch.kind_scores_from_sources`, and the documented-weights variant kept as the record of why weights are not applied), and the evidence line built both ways for the 275 proteins of the 11 pages.
