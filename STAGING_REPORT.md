# STAGING_REPORT.md: Moonlight's questions on Open Targets staging (ticket 3.36)

Written 2026-11-29 from `main` at b568d5c. Nothing in `moonlight/`, `web/` or `tests/` was changed. No pull request. Every number below was computed from the saved requests and answers in `fixtures/staging_3_36/` (303 saved request/answer files).

Plain-language answer: **yes, Moonlight would break on the new API, and in one place it would not even notice.** Three renamed fields make staging reject Moonlight's questions outright (Moonlight stops with `FetchError`). A fourth change is silent: staging now returns only the first 10 medicines of a list unless `page` is asked for.

## 1. Headline findings

1. **Data version.** Live reports 26.09; staging reports 26.12 (revision ``). Staging does carry 26.12 data.
2. **Every one of Moonlight's calls fails today on staging.** Offline replay of `fetch.py`'s own reading code over all 70 saved staging answers: 70 raise an error, of which 70 are `FetchError` and 0 are any other kind. Reason: `data_version()` asks for `meta.dataVersion.iteration`, and staging has no such field (it has `revision`). This step runs before every question, so it hides everything behind it.
3. **With the version step bypassed** (to see each question's own behaviour): 36 of 70 still raise `FetchError`: batched_drugs (2), disease_drugs (11), target_drugs (12), targets (11). Only disease, family, search, version read fine (34 calls; the single `version` call only 'passes' because the replay pre-sets the version).
4. **Staging rejects whole questions, with no data.** Not one answer came with both data and errors (0 found). The errors are validation errors, so `data` is `null` every time; the `FetchError` rule is not what hurts, the missing fields are.
5. **Silent change, not in 4512:** `drugAndClinicalCandidates` now takes `page`, **default `{index: 0, size: 10}`**, and a default `sort`. Without `page` staging returns 10 rows whatever the count. Moonlight sends no `page`, so it would see 10 medicines where live gives hundreds. Details in section 6.
6. **Complexity limit:** staging refuses with `Query is too complex.` for a large page (target-drugs question at page size 1000; disease-drugs question at 100000). See section 5.
7. **Approved lists** (section 7, adapted and paged question, so not Moonlight's own; corrected to page `drugWarnings` at 100): across the 11 diseases 12 medicines gained and 39 lost on staging. No difference at all for: Cushing syndrome. Live is 26.09 and staging is 26.12, so some of this is plain new data. Paging the warnings moved 0 medicines between Approved and left out.
8. **Warnings are cut at 10 too** (change 7 in section 6): `drugWarnings` has the same default page.

## 2. How this was run, and where I departed from the ticket

- **11 diseases, not 12.** `fixtures/old_withdrawn_flag/` holds 9 diseases and one of them is `MONDO_0005148` (type 2 diabetes), which the ticket adds again. So there are 11 distinct diseases: depressive disorder (MONDO_0002050), asthma (MONDO_0004979), epilepsy (MONDO_0005027), type 2 diabetes mellitus (MONDO_0005148), Parkinson disease (MONDO_0005180), rheumatoid arthritis (MONDO_0008383), chronic myeloid leukemia (MONDO_0011996), acute myeloid leukemia (MONDO_0018874), Cushing syndrome (MONDO_0018912), pulmonary arterial hypertension (MONDO_0015924), pneumonia (MONDO_0005249). I did not invent a twelfth. Say which one you want added and I will run it.
- **Query texts are taken from `fetch.py` unchanged** (imported, not retyped): version, search, disease, family, targets, target-drugs, disease-drugs, and the batched many-medicines question built by `fetch_drug_facts` itself. Search was typed with each disease's name; targets with size 25 (`TOP_TARGETS`); disease-drugs asked twice, as `fetch.py` asks it (the two asks were identical on both sides: yes).
- **One request at a time, 1.5 s pause after each**, a plain `User-Agent: moonlight-staging-check`. Of 303 saved calls, 0 had an HTTP status other than 200. The stop rule (4 refusals in a row) was never reached.
- **Proteins and medicines.** The 11 pages need 246 distinct proteins (top 25 per disease, union of both sides) and the batched question would cover 2520 medicines in 63 batches of up to 40. Because staging checks a question's words before looking at the protein or medicine, and the first answer was a validation failure, I did **not** send 246 identical failing requests. I asked the top protein of each disease page, plus the first protein in the list (12 proteins in all) and the first and last batch (2 of 63) on both sides. Full lists are in `proteins_used.json` and `medicines_used.json`. No medicines are listed for these diseases in `moonlight/disease_search.sqlite`, so no page asks the batched question today; the batch ids are the medicines on the 11 live and staging Approved-list answers.
- **Extra probes, clearly not Moonlight's own text** (in separate folders, so they can't be mistaken):
  - `extra_introspection/`: schema questions about `Version`, `Drug`, `DrugWarning(Page)`, `TargetAssociation`, `Disease`, `Target`, on both sides.
  - `extra_variants/`: Moonlight's text with only `drugWarnings { warningType }` -> `drugWarnings { rows { warningType } }` and `datatypeScores { id score }` -> `datasourceScores { id score }`, plus a version question with `revision`. These show what is *behind* the rejected questions.
  - `extra_paged/`: the variant plus `drugAndClinicalCandidates(page: {index: 0, size: N})`; and `extra_paged/staging/disease_drugs_warnings100/`, the disease-drugs question with `drugWarnings(page: {index: 0, size: 100}) { count rows { warningType } }` on every drug, parent and child form, fetched 100 rows at a time (section 7).
  - `extra_introspection/staging/`: also `full_schema.json` and `full_schema_second_request.json` (full schema, two slightly different requests), `associationDatasources.json`, `drug_warnings_paged.json`, `drug_warnings_default_diclofenac.json`.
  - `extra_notfound/`: unknown disease, unknown target, a target with no medicines, an unknown medicine id (4512 says some calls now return an Error when not found).
- Saved files: live 81, staging 81, variants 37, not-found 10, paged 71, introspection 23.

## 3. Data versions (`meta { dataVersion }`)

| Side | Answer saved in | Version |
|---|---|---|
| live | `live/version/version.json` | year 26, month 09, iteration `None` -> 26.09 |
| staging, Moonlight's own text | `staging/version/version.json` | **refused**: Unknown field "iteration" on type "Version". |
| staging, adapted text | `extra_variants/staging/version/version.json` | year 26, month 12, revision `` -> 26.12 |

So live and staging are **different data releases** (26.09 and 26.12). Any difference in counts or medicine lists below can be a real data change as well as an API change. This report cannot tell the two apart.

## 4. The table: query, disease, live result, staging result, would Moonlight fail today?

*Would Moonlight fail today* = `fetch.py`'s own reading code, run offline on the saved staging answer, raised an error (replay file results are in `replay_results.json`). The last column asks the same with the version step bypassed, to show each question's own fault.

| Query | Disease (or protein, then the pages needing it) | Live result | Staging result | Fails today? | Fails with version step bypassed? |
|---|---|---|---|---|---|
| DataVersion | - | answered HTTP 200, data - 26.09 | answered HTTP 200, errors, no data: Unknown field "iteration" on type "Version". | yes (FetchError) | n/a (bypassed) |
| DiseaseSearch | depressive disorder (MONDO_0002050) | answered HTTP 200, data - 10 hits (total 12) | answered HTTP 200, data - 10 hits (total 12) | yes (FetchError) | no |
| DiseaseSearch | asthma (MONDO_0004979) | answered HTTP 200, data - 10 hits (total 302) | answered HTTP 200, data - 10 hits (total 346) | yes (FetchError) | no |
| DiseaseSearch | epilepsy (MONDO_0005027) | answered HTTP 200, data - 10 hits (total 1911) | answered HTTP 200, data - 10 hits (total 797) | yes (FetchError) | no |
| DiseaseSearch | type 2 diabetes mellitus (MONDO_0005148) | answered HTTP 200, data - 1 hits (total 1) | answered HTTP 200, data - 1 hits (total 1) | yes (FetchError) | no |
| DiseaseSearch | Parkinson disease (MONDO_0005180) | answered HTTP 200, data - 10 hits (total 259) | answered HTTP 200, data - 10 hits (total 271) | yes (FetchError) | no |
| DiseaseSearch | rheumatoid arthritis (MONDO_0008383) | answered HTTP 200, data - 10 hits (total 328) | answered HTTP 200, data - 10 hits (total 299) | yes (FetchError) | no |
| DiseaseSearch | chronic myeloid leukemia (MONDO_0011996) | answered HTTP 200, data - 10 hits (total 1182) | answered HTTP 200, data - 10 hits (total 384) | yes (FetchError) | no |
| DiseaseSearch | acute myeloid leukemia (MONDO_0018874) | answered HTTP 200, data - 10 hits (total 3064) | answered HTTP 200, data - 10 hits (total 1856) | yes (FetchError) | no |
| DiseaseSearch | Cushing syndrome (MONDO_0018912) | answered HTTP 200, data - 10 hits (total 19) | answered HTTP 200, data - 10 hits (total 20) | yes (FetchError) | no |
| DiseaseSearch | pulmonary arterial hypertension (MONDO_0015924) | answered HTTP 200, data - 10 hits (total 126) | answered HTTP 200, data - 10 hits (total 126) | yes (FetchError) | no |
| DiseaseSearch | pneumonia (MONDO_0005249) | answered HTTP 200, data - 10 hits (total 240) | answered HTTP 200, data - 10 hits (total 236) | yes (FetchError) | no |
| DiseaseRecord | depressive disorder (MONDO_0002050) | answered HTTP 200, data - 1 record | answered HTTP 200, data - 1 record | yes (FetchError) | no |
| DiseaseRecord | asthma (MONDO_0004979) | answered HTTP 200, data - 1 record | answered HTTP 200, data - 1 record | yes (FetchError) | no |
| DiseaseRecord | epilepsy (MONDO_0005027) | answered HTTP 200, data - 1 record | answered HTTP 200, data - 1 record | yes (FetchError) | no |
| DiseaseRecord | type 2 diabetes mellitus (MONDO_0005148) | answered HTTP 200, data - 1 record | answered HTTP 200, data - 1 record | yes (FetchError) | no |
| DiseaseRecord | Parkinson disease (MONDO_0005180) | answered HTTP 200, data - 1 record | answered HTTP 200, data - 1 record | yes (FetchError) | no |
| DiseaseRecord | rheumatoid arthritis (MONDO_0008383) | answered HTTP 200, data - 1 record | answered HTTP 200, data - 1 record | yes (FetchError) | no |
| DiseaseRecord | chronic myeloid leukemia (MONDO_0011996) | answered HTTP 200, data - 1 record | answered HTTP 200, data - 1 record | yes (FetchError) | no |
| DiseaseRecord | acute myeloid leukemia (MONDO_0018874) | answered HTTP 200, data - 1 record | answered HTTP 200, data - 1 record | yes (FetchError) | no |
| DiseaseRecord | Cushing syndrome (MONDO_0018912) | answered HTTP 200, data - 1 record | answered HTTP 200, data - 1 record | yes (FetchError) | no |
| DiseaseRecord | pulmonary arterial hypertension (MONDO_0015924) | answered HTTP 200, data - 1 record | answered HTTP 200, data - 1 record | yes (FetchError) | no |
| DiseaseRecord | pneumonia (MONDO_0005249) | answered HTTP 200, data - 1 record | answered HTTP 200, data - 1 record | yes (FetchError) | no |
| DiseaseFamily | depressive disorder (MONDO_0002050) | answered HTTP 200, data - 1 parents, 4 children | answered HTTP 200, data - 1 parents, 4 children | yes (FetchError) | no |
| DiseaseFamily | asthma (MONDO_0004979) | answered HTTP 200, data - 3 parents, 9 children | answered HTTP 200, data - 3 parents, 9 children | yes (FetchError) | no |
| DiseaseFamily | epilepsy (MONDO_0005027) | answered HTTP 200, data - 1 parents, 12 children | answered HTTP 200, data - 1 parents, 13 children | yes (FetchError) | no |
| DiseaseFamily | type 2 diabetes mellitus (MONDO_0005148) | answered HTTP 200, data - 1 parents, 2 children | answered HTTP 200, data - 1 parents, 2 children | yes (FetchError) | no |
| DiseaseFamily | Parkinson disease (MONDO_0005180) | answered HTTP 200, data - 2 parents, 7 children | answered HTTP 200, data - 2 parents, 7 children | yes (FetchError) | no |
| DiseaseFamily | rheumatoid arthritis (MONDO_0008383) | answered HTTP 200, data - 3 parents, 6 children | answered HTTP 200, data - 4 parents, 6 children | yes (FetchError) | no |
| DiseaseFamily | chronic myeloid leukemia (MONDO_0011996) | answered HTTP 200, data - 2 parents, 2 children | answered HTTP 200, data - 2 parents, 2 children | yes (FetchError) | no |
| DiseaseFamily | acute myeloid leukemia (MONDO_0018874) | answered HTTP 200, data - 2 parents, 65 children | answered HTTP 200, data - 2 parents, 65 children | yes (FetchError) | no |
| DiseaseFamily | Cushing syndrome (MONDO_0018912) | answered HTTP 200, data - 1 parents, 1 children | answered HTTP 200, data - 1 parents, 1 children | yes (FetchError) | no |
| DiseaseFamily | pulmonary arterial hypertension (MONDO_0015924) | answered HTTP 200, data - 1 parents, 6 children | answered HTTP 200, data - 1 parents, 6 children | yes (FetchError) | no |
| DiseaseFamily | pneumonia (MONDO_0005249) | answered HTTP 200, data - 4 parents, 11 children | answered HTTP 200, data - 4 parents, 13 children | yes (FetchError) | no |
| AssociatedTargets | depressive disorder (MONDO_0002050) | answered HTTP 200, data - 25 rows (count 6926) | answered HTTP 200, errors, no data: Unknown field "datatypeScores" on type "TargetAssociation". Did you mean "datasourceScores"? | yes (FetchError) | yes (FetchError) |
| AssociatedTargets | asthma (MONDO_0004979) | answered HTTP 200, data - 25 rows (count 7772) | answered HTTP 200, errors, no data: Unknown field "datatypeScores" on type "TargetAssociation". Did you mean "datasourceScores"? | yes (FetchError) | yes (FetchError) |
| AssociatedTargets | epilepsy (MONDO_0005027) | answered HTTP 200, data - 25 rows (count 7575) | answered HTTP 200, errors, no data: Unknown field "datatypeScores" on type "TargetAssociation". Did you mean "datasourceScores"? | yes (FetchError) | yes (FetchError) |
| AssociatedTargets | type 2 diabetes mellitus (MONDO_0005148) | answered HTTP 200, data - 25 rows (count 10206) | answered HTTP 200, errors, no data: Unknown field "datatypeScores" on type "TargetAssociation". Did you mean "datasourceScores"? | yes (FetchError) | yes (FetchError) |
| AssociatedTargets | Parkinson disease (MONDO_0005180) | answered HTTP 200, data - 25 rows (count 8994) | answered HTTP 200, errors, no data: Unknown field "datatypeScores" on type "TargetAssociation". Did you mean "datasourceScores"? | yes (FetchError) | yes (FetchError) |
| AssociatedTargets | rheumatoid arthritis (MONDO_0008383) | answered HTTP 200, data - 25 rows (count 8420) | answered HTTP 200, errors, no data: Unknown field "datatypeScores" on type "TargetAssociation". Did you mean "datasourceScores"? | yes (FetchError) | yes (FetchError) |
| AssociatedTargets | chronic myeloid leukemia (MONDO_0011996) | answered HTTP 200, data - 25 rows (count 4461) | answered HTTP 200, errors, no data: Unknown field "datatypeScores" on type "TargetAssociation". Did you mean "datasourceScores"? | yes (FetchError) | yes (FetchError) |
| AssociatedTargets | acute myeloid leukemia (MONDO_0018874) | answered HTTP 200, data - 25 rows (count 12979) | answered HTTP 200, errors, no data: Unknown field "datatypeScores" on type "TargetAssociation". Did you mean "datasourceScores"? | yes (FetchError) | yes (FetchError) |
| AssociatedTargets | Cushing syndrome (MONDO_0018912) | answered HTTP 200, data - 25 rows (count 1204) | answered HTTP 200, errors, no data: Unknown field "datatypeScores" on type "TargetAssociation". Did you mean "datasourceScores"? | yes (FetchError) | yes (FetchError) |
| AssociatedTargets | pulmonary arterial hypertension (MONDO_0015924) | answered HTTP 200, data - 25 rows (count 4549) | answered HTTP 200, errors, no data: Unknown field "datatypeScores" on type "TargetAssociation". Did you mean "datasourceScores"? | yes (FetchError) | yes (FetchError) |
| AssociatedTargets | pneumonia (MONDO_0005249) | answered HTTP 200, data - 25 rows (count 3587) | answered HTTP 200, errors, no data: Unknown field "datatypeScores" on type "TargetAssociation". Did you mean "datasourceScores"? | yes (FetchError) | yes (FetchError) |
| DiseaseDrugs | depressive disorder (MONDO_0002050) | answered HTTP 200, data - 301 rows (count 301) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| DiseaseDrugs | asthma (MONDO_0004979) | answered HTTP 200, data - 423 rows (count 423) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| DiseaseDrugs | epilepsy (MONDO_0005027) | answered HTTP 200, data - 139 rows (count 139) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| DiseaseDrugs | type 2 diabetes mellitus (MONDO_0005148) | answered HTTP 200, data - 613 rows (count 613) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| DiseaseDrugs | Parkinson disease (MONDO_0005180) | answered HTTP 200, data - 333 rows (count 333) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| DiseaseDrugs | rheumatoid arthritis (MONDO_0008383) | answered HTTP 200, data - 454 rows (count 454) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| DiseaseDrugs | chronic myeloid leukemia (MONDO_0011996) | answered HTTP 200, data - 179 rows (count 179) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| DiseaseDrugs | acute myeloid leukemia (MONDO_0018874) | answered HTTP 200, data - 587 rows (count 587) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| DiseaseDrugs | Cushing syndrome (MONDO_0018912) | answered HTTP 200, data - 14 rows (count 14) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| DiseaseDrugs | pulmonary arterial hypertension (MONDO_0015924) | answered HTTP 200, data - 118 rows (count 118) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| DiseaseDrugs | pneumonia (MONDO_0005249) | answered HTTP 200, data - 198 rows (count 198) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| TargetDrugs | ENSG00000000938 (pages: MONDO_0011996) | answered HTTP 200, data - 5 rows (count 5) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| TargetDrugs | ENSG00000097007 (pages: MONDO_0011996) | answered HTTP 200, data - 27 rows (count 27) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| TargetDrugs | ENSG00000105397 (pages: MONDO_0008383) | answered HTTP 200, data - 17 rows (count 17) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| TargetDrugs | ENSG00000113580 (pages: MONDO_0004979, MONDO_0005249, MONDO_0008383, MONDO_0018912) | answered HTTP 200, data - 71 rows (count 71) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| TargetDrugs | ENSG00000119772 (pages: MONDO_0018874) | answered HTTP 200, data - 2 rows (count 2) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| TargetDrugs | ENSG00000140691 (pages: MONDO_0018912) | answered HTTP 200, data - 0 rows (count 0) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| TargetDrugs | ENSG00000143631 (pages: MONDO_0004979) | answered HTTP 200, data - 0 rows (count 0) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| TargetDrugs | ENSG00000144285 (pages: MONDO_0002050, MONDO_0005027) | answered HTTP 200, data - 72 rows (count 72) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| TargetDrugs | ENSG00000149295 (pages: MONDO_0002050, MONDO_0005180) | answered HTTP 200, data - 111 rows (count 111) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| TargetDrugs | ENSG00000187486 (pages: MONDO_0005148) | answered HTTP 200, data - 15 rows (count 15) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| TargetDrugs | ENSG00000188906 (pages: MONDO_0005180) | answered HTTP 200, data - 0 rows (count 0) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| TargetDrugs | ENSG00000204217 (pages: MONDO_0015924) | answered HTTP 200, data - 2 rows (count 2) | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| Drugs (batched, 40 aliases) | batch_000: all 11 (medicines from the Approved-list answers) | answered HTTP 200, data - 40 of 40 medicines found | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |
| Drugs (batched, 40 aliases) | batch_062: all 11 (medicines from the Approved-list answers) | answered HTTP 200, data - 40 of 40 medicines found | answered HTTP 200, errors, no data: Unknown field "warningType" on type "DrugWarningPage". | yes (FetchError) | yes (FetchError) |

Control: the same offline replay on the saved **live** answers gives 70 of 70 calls fine and 0 errors, so the replay itself is sound.

Rows counted per side are in the cells above (the `rows` figures are read straight from each saved answer). Where staging rejected the question, the row counts come from the adapted question, in section 6.

## 5. Errors, word for word

Validation errors carry no `path`; they carry `locations` (line and column in the question text). Each is shown exactly as saved. 'Saved answers' = how many saved staging answers hold it. No answer was a refusal for size, depth or complexity **in Moonlight's own questions**; the `Query is too complex.` refusals below came only from my paged probes.

| Query | First error entry (verbatim) | Error entries in total | Saved answers holding it |
|---|---|---|---|
| Drugs (batched, 40 aliases) | `{"locations": [{"column": 20, "line": 5}], "message": "Unknown field \"warningType\" on type \"DrugWarningPage\"."}` | 240 | 2 |
| DiseaseDrugs | `{"locations": [{"column": 26, "line": 13}], "message": "Unknown field \"warningType\" on type \"DrugWarningPage\"."}` | 33 | 11 |
| TargetDrugs | `{"locations": [{"column": 26, "line": 12}], "message": "Unknown field \"warningType\" on type \"DrugWarningPage\"."}` | 36 | 12 |
| AssociatedTargets | `{"locations": [{"column": 9, "line": 10}], "message": "Unknown field \"datatypeScores\" on type \"TargetAssociation\". Did you mean \"datasourceScores\"?"}` | 11 | 11 |
| DataVersion | `{"locations": [{"column": 35, "line": 3}], "message": "Unknown field \"iteration\" on type \"Version\"."}` | 1 | 1 |

The batched question gets one entry per place `warningType` appears in the 40 aliases, all with the same message.

Live: no errors entries in any live answer.

Size and complexity refusals seen in the paged probes (`extra_paged/staging/size_probe/` and `.../disease_drugs`, `.../target_drugs`):

| Question | Page size | Result | File |
|---|---|---|---|
| TargetDrugs | 1000 | refused: Query is too complex. | `extra_paged/staging/size_probe/ENSG00000000938_size1000_REFUSED.json` |
| TargetDrugs | 1000 | refused: Query is too complex. | `extra_paged/staging/size_probe/ENSG00000097007_size1000_REFUSED.json` |
| TargetDrugs | 1000 | refused: Query is too complex. | `extra_paged/staging/size_probe/ENSG00000105397_size1000_REFUSED.json` |
| TargetDrugs | 1000 | refused: Query is too complex. | `extra_paged/staging/size_probe/ENSG00000113580_size1000_REFUSED.json` |
| TargetDrugs | 1000 | refused: Query is too complex. | `extra_paged/staging/size_probe/ENSG00000119772_size1000_REFUSED.json` |
| TargetDrugs | 1000 | refused: Query is too complex. | `extra_paged/staging/size_probe/ENSG00000140691_size1000_REFUSED.json` |
| TargetDrugs | 1000 | refused: Query is too complex. | `extra_paged/staging/size_probe/ENSG00000143631_size1000_REFUSED.json` |
| TargetDrugs | 1000 | refused: Query is too complex. | `extra_paged/staging/size_probe/ENSG00000144285_size1000_REFUSED.json` |
| TargetDrugs | 1000 | refused: Query is too complex. | `extra_paged/staging/size_probe/ENSG00000149295_size1000_REFUSED.json` |
| TargetDrugs | 500 | answered: 146 rows | `extra_paged/staging/size_probe/ENSG00000149295_size500.json` |
| TargetDrugs | 1000 | refused: Query is too complex. | `extra_paged/staging/size_probe/ENSG00000187486_size1000_REFUSED.json` |
| TargetDrugs | 1000 | refused: Query is too complex. | `extra_paged/staging/size_probe/ENSG00000188906_size1000_REFUSED.json` |
| TargetDrugs | 1000 | refused: Query is too complex. | `extra_paged/staging/size_probe/ENSG00000204217_size1000_REFUSED.json` |
| DiseaseDrugs | 100000 | refused: Query is too complex. | `extra_paged/staging/size_probe/MONDO_0005148_size100000.json` |
| DiseaseDrugs | 1000 (warnings page 100) | refused: Query is too complex. | `extra_paged/staging/disease_drugs_warnings100/MONDO_0002050_size1000_warnings100_REFUSED.json` |
| DiseaseDrugs | 1000 (warnings page 100) | refused: Query is too complex. | `extra_paged/staging/disease_drugs_warnings100/MONDO_0004979_size1000_warnings100_REFUSED.json` |

Medicine rows 1000 together with warnings 100: refused for the disease-drugs question; rows 100 with warnings 100: accepted. Between 500 (works) and 1000 (refused) for the target-drugs question; at least 1000 (works) and below 100000 (refused) for the disease-drugs question. The exact limit was not searched for (politeness).

## 6. Differences found, and whether issue 4512 names them

Issue 4512 ("List of breaking changes from the API rewrite") was read by a helper agent through its public page; I am relaying its summary, not the page itself. It names four changes: `Variant.chromsome` string -> `Chromosome` enum; `ProteinCodingCoordinate` -> `ProteinCodingCoordinates`; clinical indications now return an Error when not found (for `Drug.indications` and `Disease.drugAndClinicalCandidates`); `ClinRepDrugListItem` -> `ClinicalReportDrugListItem`. It links only the parent issue 4355 and does not mention 4612 or 4764. Moonlight asks for none of the first, second or fourth. Issues 4612 and 4764 were not read.

| # | Difference | Evidence (saved file) | In 4512? |
|---|---|---|---|
| 1 | `Version.iteration` is gone; staging's `Version` has `year`, `month`, `revision` (all non-null strings). Moonlight's version question is rejected, so `data_version()` raises `FetchError` before any other call. On live `iteration` is `null` and Moonlight's version string is `26.09`. | `staging/version/version.json`, `extra_introspection/staging/Version.json` | **No** |
| 2 | `TargetAssociation.datatypeScores` is gone (staging has `score`, `datasourceScores`, `target`). The targets question is rejected. Moonlight reads `datatypeScores` for each protein's evidence bars. Adapted to `datasourceScores`, it answers; whether the two carry the same meaning was not checked. | `staging/targets/*.json`, `extra_introspection/staging/TargetAssociation.json` | **No** |
| 3 | `drugWarnings` changed from a list of `{warningType}` to a page `{count, rows}` (type list -> object) on the drug, its parent and its child molecules. The disease-drugs, target-drugs and batched questions are rejected. Moonlight's withdrawal rule reads these warnings. | `staging/disease_drugs/*.json`, `extra_introspection/staging/DrugWarningPage.json` | **No** |
| 4 | **Silent 10-row cut.** `Disease.drugAndClinicalCandidates` and `Target.drugAndClinicalCandidates` now take `page` (default `{index: 0, size: 10}`) and `sort`; live takes no arguments and returns every row. On the adapted question without `page`, staging gave 10 rows for each of the 11 diseases where the count was far larger (table below). Moonlight would not see an error. | `extra_variants/staging/disease_drugs/*.json`, `extra_introspection/staging/args_Disease.json` | **No** |
| 5 | `Query is too complex.` refusal for large page sizes (section 5). Moonlight would have to page, in small pages. | `extra_paged/staging/size_probe/` | **No** |
| 6 | Default `sort` on staging lists (`MAX_CLINICAL_STAGE`, then `CLINICAL_REPORT_COUNT`, descending). Row order differs from live. Moonlight keeps "the order Open Targets first mentions them". | `extra_introspection/staging/args_Disease.json` | **No** |
| 7 | **Silent 10-row cut on warnings too.** `Drug.drugWarnings` takes `page` (default `{index: 0, size: 10}`) and returns `{count, rows}`. Diclofenac with no page: count 13, 10 rows. The eight drugs whose warning lists were exactly 10 rows long in the saved staging answers are tabulated just below. | `extra_introspection/staging/drug_warnings_default_diclofenac.json`, `drug_warnings_paged.json`, `full_schema_second_request.json` | **No** |
| 8 | Not-found behaviour: unknown disease, unknown target, a target with no medicines, and an unknown medicine id all gave `null` or empty rows with **no error**, same as live. 4512's "Error when not found" did **not** show up in these four cases (other `indications` cases were not tried). | `extra_notfound/` | Named, but not reproduced |

Change 7 in detail: the eight drugs, each asked with `drugWarnings(page: {index: 0, size: 100})` in one request (`drug_warnings_paged.json`; page size 100 was accepted on the first try, 50 was never needed). Their ids were found by scanning the saved staging answers for warning lists of exactly 10 rows.

| Drug | Id | Warnings (`count`) | Rows returned at page 100 | Rows in the earlier saved answer | Cut off by the default page? |
|---|---|---|---|---|---|
| EFALIZUMAB | CHEMBL1201575 | 10 | 10 | 10 | no, exactly 10 |
| DACLIZUMAB | CHEMBL1201605 | 17 | 17 | 10 | yes, 7 hidden |
| DICLOFENAC | CHEMBL139 | 13 | 13 | 10 | yes, 3 hidden |
| MYCOPHENOLATE MOFETIL | CHEMBL1456 | 10 | 10 | 10 | no, exactly 10 |
| METHOTREXATE SODIUM | CHEMBL3244648 | 10 | 10 | 10 | no, exactly 10 |
| METHOTREXATE | CHEMBL34259 | 20 | 20 | 10 | yes, 10 hidden |
| VALDECOXIB | CHEMBL865 | 14 | 14 | 10 | yes, 4 hidden |
| MYCOPHENOLIC ACID | CHEMBL866 | 10 | 10 | 10 | no, exactly 10 |

### Field-level comparison of the answered questions (live vs staging, same text)

- **DiseaseSearch**: fields missing in staging: 0; new in staging: 0; type changed: 0.
- **DiseaseRecord**: fields missing in staging: 0; new in staging: 0; type changed: 0.
- **DiseaseFamily**: fields missing in staging: 0; new in staging: 0; type changed: 0.

Values: of 33 (query, disease) pairs for search, disease and family, 15 are byte-identical. The rest differ like this (details per disease in the saved files):

| Query | Disease | What differs |
|---|---|---|
| Search | depressive disorder | hits in a different order or a different set; 2 hit(s): category order only |
| Search | asthma | hits in a different order or a different set; total 302 live vs 346 staging; 2 hit(s): category order only |
| Family | asthma | parents: same set, different order |
| Search | epilepsy | hits in a different order or a different set; total 1911 live vs 797 staging; 1 hit(s): category order only |
| Family | epilepsy | children: different set |
| Search | type 2 diabetes mellitus | 1 hit(s): category order only |
| Search | Parkinson disease | hits in a different order or a different set; total 259 live vs 271 staging; 7 hit(s): category content; 1 hit(s): object differs |
| Family | Parkinson disease | parents: same set, different order |
| Search | rheumatoid arthritis | hits in a different order or a different set; total 328 live vs 299 staging; 6 hit(s): category order only; 1 hit(s): object differs |
| Family | rheumatoid arthritis | parents: different set |
| Search | chronic myeloid leukemia | hits in a different order or a different set; total 1182 live vs 384 staging; 7 hit(s): category order only |
| Family | chronic myeloid leukemia | parents: same set, different order |
| Search | acute myeloid leukemia | hits in a different order or a different set; total 3064 live vs 1856 staging; 8 hit(s): category order only |
| Family | acute myeloid leukemia | parents: same set, different order; children: different set |
| Search | Cushing syndrome | hits in a different order or a different set; total 19 live vs 20 staging; 2 hit(s): category order only |
| Search | pulmonary arterial hypertension | hits in a different order or a different set; 4 hit(s): category order only |
| Search | pneumonia | hits in a different order or a different set; total 240 live vs 236 staging; 8 hit(s): category order only |
| Family | pneumonia | parents: same set, different order; children: different set |

Moonlight's search sorts and filters hits itself; the order and category-order differences are listed here for completeness, they are probably harmless but were not tested end to end.

### Disease and target medicine lists: rows returned (adapted question, no `page`, and with a large `page`)

| Question | Subject | Live rows (count) | Staging, default page: rows (count) | Staging, large page: rows (count) | Medicine ids only on live | Only on staging |
|---|---|---|---|---|---|---|
| DiseaseDrugs | MONDO_0002050 | 301 (301) | 10 (175) | 175 (175) | 142 | 16 |
| DiseaseDrugs | MONDO_0004979 | 423 (423) | 10 (376) | 376 (376) | 61 | 14 |
| DiseaseDrugs | MONDO_0005027 | 139 (139) | 10 (121) | 121 (121) | 31 | 13 |
| DiseaseDrugs | MONDO_0005148 | 613 (613) | 10 (365) | 365 (365) | 267 | 19 |
| DiseaseDrugs | MONDO_0005180 | 333 (333) | 10 (250) | 250 (250) | 92 | 9 |
| DiseaseDrugs | MONDO_0008383 | 454 (454) | 10 (386) | 386 (386) | 83 | 15 |
| DiseaseDrugs | MONDO_0011996 | 179 (179) | 10 (129) | 129 (129) | 66 | 16 |
| DiseaseDrugs | MONDO_0018874 | 587 (587) | 10 (510) | 510 (510) | 116 | 39 |
| DiseaseDrugs | MONDO_0018912 | 14 (14) | 10 (12) | 12 (12) | 6 | 4 |
| DiseaseDrugs | MONDO_0015924 | 118 (118) | 10 (95) | 95 (95) | 26 | 3 |
| DiseaseDrugs | MONDO_0005249 | 198 (198) | 10 (212) | 212 (212) | 67 | 81 |
| TargetDrugs | ENSG00000000938 | 5 (5) | 6 (6) | 6 (6) | 0 | 1 |
| TargetDrugs | ENSG00000097007 | 27 (27) | 10 (31) | 31 (31) | 0 | 4 |
| TargetDrugs | ENSG00000105397 | 17 (17) | 10 (19) | 19 (19) | 0 | 2 |
| TargetDrugs | ENSG00000113580 | 71 (71) | 10 (83) | 83 (83) | 2 | 14 |
| TargetDrugs | ENSG00000119772 | 2 (2) | 5 (5) | 5 (5) | 0 | 3 |
| TargetDrugs | ENSG00000140691 | 0 (0) | 0 (0) | 0 (0) | 0 | 0 |
| TargetDrugs | ENSG00000143631 | 0 (0) | 0 (0) | 0 (0) | 0 | 0 |
| TargetDrugs | ENSG00000144285 | 72 (72) | 10 (82) | 82 (82) | 1 | 11 |
| TargetDrugs | ENSG00000149295 | 111 (111) | 10 (146) | 146 (146) | 0 | 35 |
| TargetDrugs | ENSG00000187486 | 15 (15) | 10 (22) | 22 (22) | 0 | 7 |
| TargetDrugs | ENSG00000188906 | 0 (0) | 1 (1) | 1 (1) | 0 | 1 |
| TargetDrugs | ENSG00000204217 | 2 (2) | 2 (2) | 2 (2) | 0 | 0 |

The last two columns compare live with the large-page staging answer. They mix API change with the 26.09 -> 26.12 data change. Clinical-report counts per medicine also differ (many rows have fewer reports on staging, some have more). I looked for a hidden cap on `clinicalReports` and found none (counts reach the hundreds on both sides), so I treat this as a data difference, cause not proven.

### Associated targets (adapted question)

| Disease | Count live / staging | Same 25 proteins in the same order? | Proteins only on live | Only on staging | Score differences among shared rows |
|---|---|---|---|---|---|
| depressive disorder | 6926 / 7554 | no | 3 | 3 | 11 |
| asthma | 7772 / 8058 | no | 1 | 1 | 11 |
| epilepsy | 7575 / 6696 | no | 1 | 1 | 14 |
| type 2 diabetes mellitus | 10206 / 10796 | no | 4 | 4 | 9 |
| Parkinson disease | 8994 / 9353 | no | 1 | 1 | 19 |
| rheumatoid arthritis | 8420 / 8578 | no | 3 | 3 | 8 |
| chronic myeloid leukemia | 4461 / 4422 | no | 1 | 1 | 16 |
| acute myeloid leukemia | 12979 / 13016 | no | 1 | 1 | 17 |
| Cushing syndrome | 1204 / 530 | no | 6 | 6 | 8 |
| pulmonary arterial hypertension | 4549 / 3940 | no | 1 | 1 | 12 |
| pneumonia | 3587 / 3490 | no | 7 | 7 | 7 |

## 7. Approved lists, live against staging: medicines gained and lost

**Correction:** the first version of this section used the default warnings page (`{index: 0, size: 10}`) and has been corrected; its numbers are kept below, marked "default warnings page".

How it was made, so you can judge it: live = `fetch_approved` run offline on the saved live answer. Staging = `fetch_approved` run offline on the saved staging answer of the **adapted** question, with `drugWarnings` paged at 100 on every drug, parent and child form, and the medicine rows paged 100 at a time (`extra_paged/staging/disease_drugs_warnings100/`), with `drugWarnings` turned back into the old list shape so the reader can run. Rows and warnings at page size 1000 and 100 together were refused as too complex (the two `_REFUSED` files in that folder; I stopped after two refusals), so rows are fetched 100 at a time. Both go through Moonlight's real rules (withdrawal, salt forms, regulator records). Differences include the 26.09 -> 26.12 data change; they are not all API changes. **On the unmodified Moonlight question staging gives no Approved list at all.**

| Disease | Approved on live | Staging, default warnings page | Staging, warnings paged at 100 | Gained | Lost | Same medicine, different forms |
|---|---|---|---|---|---|---|
| depressive disorder (MONDO_0002050) | 33 | 29 | 29 | 2 | 6 | 5 |
| asthma (MONDO_0004979) | 70 | 64 | 64 | 2 | 8 | 2 |
| epilepsy (MONDO_0005027) | 53 | 46 | 46 | 0 | 7 | 0 |
| type 2 diabetes mellitus (MONDO_0005148) | 59 | 56 | 56 | 0 | 3 | 0 |
| Parkinson disease (MONDO_0005180) | 43 | 33 | 33 | 0 | 10 | 1 |
| rheumatoid arthritis (MONDO_0008383) | 69 | 66 | 66 | 0 | 3 | 2 |
| chronic myeloid leukemia (MONDO_0011996) | 9 | 12 | 12 | 3 | 0 | 0 |
| acute myeloid leukemia (MONDO_0018874) | 15 | 18 | 18 | 3 | 0 | 1 |
| Cushing syndrome (MONDO_0018912) | 3 | 3 | 3 | 0 | 0 | 0 |
| pulmonary arterial hypertension (MONDO_0015924) | 13 | 13 | 13 | 0 | 0 | 1 |
| pneumonia (MONDO_0005249) | 47 | 47 | 47 | 2 | 2 | 1 |

The gained, lost and different-forms lists of the default-warnings-page version are identical to the corrected ones: yes, for all 11 diseases.

### Did any medicine move between Approved and left out because of the change?

**No.** With `drugWarnings` paged at 100, the Approved list is the same as with the default warnings page for all 11 diseases, and the list of families withdrawn in any country is the same too.

Why nothing moved: only the warning lists longer than 10 rows could differ, and only a `Withdrawn` warning in a hidden row could change a decision. Across the 11 diseases these are the warning lists longer than 10 (the corrected answers have every list complete: `count` equals the rows returned, none over 100):

| Disease | Drug, parent or child with more than 10 warnings (id, role, name, count) |
|---|---|
| asthma | CHEMBL1201605 (drug) DACLIZUMAB: 17; CHEMBL34259 (drug) METHOTREXATE: 20 |
| rheumatoid arthritis | CHEMBL139 (parent) DICLOFENAC: 13; CHEMBL34259 (parent) METHOTREXATE: 20; CHEMBL865 (drug) VALDECOXIB: 14 |
| acute myeloid leukemia | CHEMBL34259 (drug) METHOTREXATE: 20 |

| Disease | Row pages (100 each) | Rows / count | Same medicines as the earlier large-page answer? | Families withdrawn, default / paged | Approved list identical? |
|---|---|---|---|---|---|
| depressive disorder | 2 | 175 / 175 | yes | 7 / 7 | yes |
| asthma | 4 | 376 / 376 | yes | 12 / 12 | yes |
| epilepsy | 2 | 121 / 121 | yes | 4 / 4 | yes |
| type 2 diabetes mellitus | 4 | 365 / 365 | yes | 7 / 7 | yes |
| Parkinson disease | 3 | 250 / 250 | yes | 2 / 2 | yes |
| rheumatoid arthritis | 4 | 386 / 386 | yes | 7 / 7 | yes |
| chronic myeloid leukemia | 2 | 129 / 129 | yes | 2 / 2 | yes |
| acute myeloid leukemia | 6 | 510 / 510 | yes | 3 / 3 | yes |
| Cushing syndrome | 1 | 12 / 12 | yes | 2 / 2 | yes |
| pulmonary arterial hypertension | 1 | 95 / 95 | yes | 2 / 2 | yes |
| pneumonia | 3 | 212 / 212 | yes | 4 / 4 | yes |

Medicines gained (on staging, not on live) and lost (on live, not on staging), by name and Open Targets id (the family id and its form ids, sorted):

### depressive disorder (MONDO_0002050)

- **Gained:** AGOMELATINE (CHEMBL10878); ZURANOLONE (CHEMBL4105630)
- **Lost:** APREPITANT (CHEMBL1471); BUSPIRONE (CHEMBL1200399, CHEMBL49); CYCLOBENZAPRINE (CHEMBL669); GLAZIOVINE (CHEMBL1980854); PROGABIDE (CHEMBL287631); URIDINE (CHEMBL100259)
- **Same name, different form ids:** CITALOPRAM (live CHEMBL1200781, CHEMBL549 / staging CHEMBL549); ESKETAMINE (live CHEMBL2364609, CHEMBL395091 / staging CHEMBL395091); FLUOXETINE (live CHEMBL1201082, CHEMBL41 / staging CHEMBL41); IMIPRAMINE (live CHEMBL11, CHEMBL1692 / staging CHEMBL11); TRAZODONE (live CHEMBL1200798, CHEMBL621 / staging CHEMBL621)

### asthma (MONDO_0004979)

- **Gained:** DYPHYLLINE (CHEMBL1752); OXITROPIUM (CHEMBL4297109, CHEMBL4297364)
- **Lost:** CINALUKAST (CHEMBL283754); ENPROFYLLINE (CHEMBL279898); IPRATROPIUM (CHEMBL1621597, CHEMBL2134724); KRYPTON KR 81M (CHEMBL1201096); LODOXAMIDE (CHEMBL1201266); OXITROPIUM BROMIDE (CHEMBL4297109); ROFLUMILAST (CHEMBL193240); THEOBROMINE (CHEMBL1114)
- **Same name, different form ids:** INDACATEROL (live CHEMBL1095777, CHEMBL1789842, CHEMBL4297657 / staging CHEMBL1095777, CHEMBL4297657); PROCATEROL (live CHEMBL1322218, CHEMBL160519 / staging CHEMBL160519)

### epilepsy (MONDO_0005027)

- **Gained:** none
- **Lost:** AMINO(DIPHENYLHYDANTOIN) VALERIC ACID (CHEMBL3707389); CARISBAMATE (CHEMBL2087003); ETEROBARB (CHEMBL327407); ETHADIONE (CHEMBL93047); GAMMA-AMINOBUTYRIC ACID (CHEMBL96); PROGABIDE (CHEMBL287631); VALPROMIDE (CHEMBL93836)

### type 2 diabetes mellitus (MONDO_0005148)

- **Gained:** none
- **Lost:** FENOFIBRIC ACID (CHEMBL981); FINERENONE (CHEMBL2181927); TICAGRELOR (CHEMBL398435)

### Parkinson disease (MONDO_0005180)

- **Gained:** none
- **Lost:** BUDIPINE (CHEMBL334491); DEXETIMIDE (CHEMBL1908364); DIHYDROERGOCRYPTINE (CHEMBL1743263, CHEMBL3707289); DOPAMINE (CHEMBL59); ETANAUTINE (CHEMBL3707215); ETHYBENZTROPINE (CHEMBL2104273); MAZATICOL (CHEMBL2105187); PHENGLUTARIMIDE (CHEMBL1096643); RIMABOTULINUMTOXINB (CHEMBL1201569); TROPATEPINE (CHEMBL2107294)
- **Same name, different form ids:** PIRIBEDIL (live CHEMBL1256997, CHEMBL1371770 / staging CHEMBL1371770)

### rheumatoid arthritis (MONDO_0008383)

- **Gained:** none
- **Lost:** CANAKINUMAB (CHEMBL1201834); INOSINE (CHEMBL1556, CHEMBL3833327); TRIENTINE (CHEMBL3989777, CHEMBL609)
- **Same name, different form ids:** DEXAMETHASONE PHOSPHORIC ACID (live CHEMBL1201302, CHEMBL2021430 / staging CHEMBL1201302, CHEMBL2021430); ESOMEPRAZOLE (live CHEMBL1201320, CHEMBL5314366 / staging CHEMBL1201320, CHEMBL5314366)

### chronic myeloid leukemia (MONDO_0011996)

- **Gained:** INTERFERON ALFA-N1 (CHEMBL2108509); OMACETAXINE MEPESUCCINATE (CHEMBL46286); PIPOBROMAN (CHEMBL1585)
- **Lost:** none

### acute myeloid leukemia (MONDO_0018874)

- **Gained:** CEDAZURIDINE (CHEMBL3237547); DECITABINE (CHEMBL1201129); VENETOCLAX (CHEMBL3137309)
- **Lost:** none
- **Same name, different form ids:** DAUNORUBICIN (live CHEMBL1563, CHEMBL178 / staging CHEMBL1200475, CHEMBL1563, CHEMBL178)

### Cushing syndrome (MONDO_0018912)

No difference.

### pulmonary arterial hypertension (MONDO_0015924)

- **Gained:** none
- **Lost:** none
- **Same name, different form ids:** TREPROSTINIL (live CHEMBL1237119, CHEMBL2107815, CHEMBL561157 / staging CHEMBL1237119, CHEMBL2107815)

### pneumonia (MONDO_0005249)

- **Gained:** DORIPENEM (CHEMBL491571); TELAVANCIN (CHEMBL507870)
- **Lost:** ASCORBIC ACID (CHEMBL196); FOSCARNET (CHEMBL666, CHEMBL754)
- **Same name, different form ids:** AZTREONAM (live CHEMBL158 / staging CHEMBL158, CHEMBL3833340)

Before Moonlight's own rules (rows whose own stage for the disease is `APPROVAL`, by medicine id), the same comparison gives:

| Disease | Live rows | Staging rows | Gained (id name) | Lost (id name) |
|---|---|---|---|---|
| depressive disorder | 42 | 39 | CHEMBL10878 AGOMELATINE; CHEMBL2104993 VORTIOXETINE; CHEMBL4105630 ZURANOLONE | CHEMBL100259 URIDINE; CHEMBL1200399 BUSPIRONE HYDROCHLORIDE; CHEMBL1471 APREPITANT; CHEMBL1980854 GLAZIOVINE; CHEMBL287631 PROGABIDE; CHEMBL669 CYCLOBENZAPRINE |
| asthma | 90 | 84 | CHEMBL1752 DYPHYLLINE | CHEMBL1114 THEOBROMINE; CHEMBL1201096 KRYPTON KR 81M; CHEMBL1201266 LODOXAMIDE; CHEMBL193240 ROFLUMILAST; CHEMBL2134724 IPRATROPIUM BROMIDE; CHEMBL279898 ENPROFYLLINE; CHEMBL283754 CINALUKAST |
| epilepsy | 60 | 53 | none | CHEMBL2087003 CARISBAMATE; CHEMBL287631 PROGABIDE; CHEMBL327407 ETEROBARB; CHEMBL3707389 AMINO(DIPHENYLHYDANTOIN) VALERIC ACID; CHEMBL93047 ETHADIONE; CHEMBL93836 VALPROMIDE; CHEMBL96 GAMMA-AMINOBUTYRIC ACID |
| type 2 diabetes mellitus | 70 | 67 | none | CHEMBL2181927 FINERENONE; CHEMBL398435 TICAGRELOR; CHEMBL981 FENOFIBRIC ACID |
| Parkinson disease | 57 | 47 | none | CHEMBL1096643 PHENGLUTARIMIDE; CHEMBL1201569 RIMABOTULINUMTOXINB; CHEMBL1908364 DEXETIMIDE; CHEMBL2104273 ETHYBENZTROPINE; CHEMBL2105187 MAZATICOL; CHEMBL2107294 TROPATEPINE; CHEMBL334491 BUDIPINE; CHEMBL3707215 ETANAUTINE; CHEMBL3707289 DIHYDROERGOCRYPTINE MESYLATE; CHEMBL59 DOPAMINE |
| rheumatoid arthritis | 81 | 77 | none | CHEMBL1201834 CANAKINUMAB; CHEMBL3833327 INOSINE PRANOBEX; CHEMBL3989777 TRIENTINE HYDROCHLORIDE; CHEMBL90593 PRASTERONE |
| chronic myeloid leukemia | 14 | 18 | CHEMBL1585 PIPOBROMAN; CHEMBL2108509 INTERFERON ALFA-N1; CHEMBL288441 BOSUTINIB; CHEMBL46286 OMACETAXINE MEPESUCCINATE | none |
| acute myeloid leukemia | 19 | 23 | CHEMBL1201129 DECITABINE; CHEMBL3137309 VENETOCLAX; CHEMBL3237547 CEDAZURIDINE; CHEMBL576982 QUIZARTINIB | none |
| Cushing syndrome | 5 | 5 | none | none |
| pulmonary arterial hypertension | 14 | 16 | CHEMBL192 SILDENAFIL; CHEMBL2105740 SITAXENTAN SODIUM | none |
| pneumonia | 51 | 52 | CHEMBL428 TROVAFLOXACIN; CHEMBL491571 DORIPENEM; CHEMBL507870 TELAVANCIN | CHEMBL196 ASCORBIC ACID; CHEMBL754 FOSCARNET SODIUM |

## 8. What I could not run, and why

- **Moonlight's own text on staging beyond the first failure.** Staging validates the whole question first, so nothing behind the rejected fields (`iteration`, `datatypeScores`, `warningType`) could be observed with Moonlight's own words. The adapted variants stand in; they are my guess at the new shape, not Moonlight's question.
- **All 246 proteins and all 63 batches on staging.** Not sent, to be polite, because the answer is the same validation error whatever the protein or medicine. One protein per disease page, and batches 0 and 62, were sent on both sides.
- **A twelfth disease** (see section 2).
- **Warning lists beyond 100.** None seen in the corrected answers (every `count` equals the rows returned), so one page of 100 was enough; only page index 0 of warnings was asked.
- **Target-drugs and batched questions with paged warnings.** Only the disease-drugs question was re-run with paged warnings; the others are rejected as written and were not needed for the Approved-list comparison.
- **The second ask of the target-drugs and batched questions.** `fetch.py` asks these twice (a third time if they differ); I asked them once. The disease-drugs question was asked twice on both sides; identical asks: yes. Because staging is rejecting these questions, `AnswersDisagree` could not be exercised on staging at all.
- **Moonlight's reading code on the adapted answers.** Not run as-is: `drugWarnings` is a different shape, so it would fail. I reshaped it only for the Approved comparison in section 7.
- **Reading the other 4512 items and issues 4612 and 4764.** Only 4512's page text was read, by a helper agent. The `Variant`, `ProteinCodingCoordinate` and `ClinRepDrugListItem` changes do not touch Moonlight's questions.
- **The `indications` Error-when-not-found case beyond the four not-found probes**, and any case that needs a medicine with no indications.
- **The exact page-size limit**, and whether paging past the first page works the same (only index 0 was used).
- **Whether staging's `datasourceScores` means what `datatypeScores` meant.** Not compared.
- **Anything about the web page or Gemini.** Out of scope.

## 9. Files

- `fixtures/staging_3_36/{live,staging}/<question>/<name>.json`: each file holds the request (text and variables), the HTTP status, the answer. Moonlight's own questions only.
- `fixtures/staging_3_36/extra_*`: my extra probes (section 2).
- `fixtures/staging_3_36/diseases.json`, `proteins_used.json`, `medicines_used.json`: the lists used.
- `fixtures/staging_3_36/replay_results.json`: the offline replay of `fetch.py`'s reading code (control on live, staging as is, staging with the version step bypassed).
- `fixtures/staging_3_36/analysis.json`: the computed comparisons the tables above are built from.
- `fixtures/staging_3_36/tools/`: the scripts that made and analysed these files (`probe.py`, `intro.py`, `intro2.py`, `variants.py`, `notfound.py`, `paged.py`, `paged_warnings.py`, `paged_warnings2.py`, `replay.py`, `analyze.py`, `analyze2.py`, `gen_report.py`). They keep this session's scratch paths in them. Three small requests were sent inline and have no script: the size probes below 1000 for the target-drugs question, the re-run of the twelve target-drugs at size 500, and the staging version question with `revision`; each one's request and answer is saved in its folder.
- `scripts/` and `moonlight/` were not touched.

