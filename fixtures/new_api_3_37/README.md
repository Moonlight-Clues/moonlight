# fixtures/new_api_3_37 (ticket 3.37)

Copied from branch `ccr-7ead4a40-t4kd5c`, `fixtures/staging_3_36/` (saved 2026-11-29):

- `live/{version,targets,disease_drugs,target_drugs}`: live answers (old API). Only the first ask of each disease list is kept (the two asks were identical, STAGING_REPORT.md section 2).
- `staging/version/refused_with_iteration.json`: staging refusing the old version question. `with_revision.json`: the new one answering (26.12).
- `staging/targets`: staging answers with `datasourceScores`. `staging/disease_drugs`, `staging/target_drugs`: staging answers with the page asked for in one large page (size 1000 / 500), `drugWarnings { rows }`. They hold every row, so the tests cut them into pages.
- `staging/target_drugs/size1000_REFUSED_ENSG00000000938.json`: the word-for-word "Query is too complex." refusal.
- `schema/staging_full_schema.json`: the whole staging schema (the "second request"). Tests check every new question text against it.

Made in this ticket, from the LIVE API only (nothing was sent to staging): `live_evidence/` and `record_live_evidence.py`.
- `association_datasources.json`: live has `Query.associationDatasources`, but it answers an EMPTY list. So there is no source-to-kind list to read.
- `MONDO_*.json`: the 25 proteins of each of the 11 diseases with `datatypeScores` AND `datasourceScores` together (20 source ids, 8 kind ids).
