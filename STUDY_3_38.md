# STUDY_3_38.md: can Moonlight answer from its own copy of Open Targets 26.09?

Study only, ticket 3.38. Written from `main` at b568d5c (this branch holds only this file, `scripts/study_3_38/` and `fixtures/local_copy_3_38/`). No change to `moonlight/`, `web/` or `tests/`. No pull request. No large download is committed. Release read: 26.09 (the `version` field of `croissant.json`, published 2026-09-18). Every number below was written by `scripts/study_3_38/make_report.py` from the saved outputs in `fixtures/local_copy_3_38/`; `scripts/study_3_38/run_all.sh` lists every step in order.

## Ten-line answer

1. **Nearly yes.** Moonlight's own engine, run offline on answers built from the downloads, gave 8 of 11 pages identical to the pages built from live answers, on every card and every line. The medicine side matches completely; the protein side matches only if the scores are added up from `view/association_otf` (line 5); search is missing (line 6).
2. The other 3 pages differ only on report counts, first links and card order. Cause: live gave short, shifting lists of reports for 6 of 246 proteins. With those live answers replaced by local ones, 11 of 11 pages are identical.
3. Medicine lists (rows, stages, reports, forms, warnings) are identical to live in 3359 of 3359 rows; withdrawn warnings flag the same rows in 11 of 11 diseases; mechanisms of action identical for 3709 of 3709 medicines on 246 proteins; protein descriptions identical for 275 of 275.
4. **The ready-made association datasets do not match live.** `output/association_overall_indirect` and `association_by_datatype_indirect` give scores up to 0.0073 away and top-25 lists in a different order for 8 of 11 diseases; only 1 of 11 pages is identical. They also name the clinical evidence kind `known_drug` where live says `clinical`.
5. **The dataset that does match is `view/association_otf` (evidence row by row), added up the way the API adds it:** top-25 in the same order for 10 of 11 diseases, same set for 11 of 11, 274 of 275 scores within 0.0001 of live (largest difference 0.0005). Not exact to the last digit, and the datasource weights had to be fitted (see section 3).
6. **Missing from the downloads:** the search ranking (only its raw material, `view/search_disease`, is there), the API's row order (it is ascending `id`, found by test, not written down), and the exact score weights.
7. Disease search: names, "also called" names and groups are all in the files (192 of 192 live hits have identical "also called" lists, 192 of 192 identical groups). Ranking, partial-word matches and counts are not (1 of 21 live totals reproduced by a plain word match). Typos return nothing live too.
8. Size: the datasets Moonlight needs weigh 1.31 GB on disk (9 datasets). A per-release database holding only what Moonlight reads is 143.7 MB (41.2 MB gzipped), 2.9 times the 49.1 MB trial file.
9. Build cost: adding up `association_otf` one disease at a time took 0.12 s per disease on a sample of 150, so about 0.9 h for the 27,845 diseases that have associations (a multiplication, not a full run).
10. Not done or not checked: search is not built; the live API is not steady (see section 5); the 26.12 release, checksums, Gemini and the HTML rendering were not touched. Section 8 lists everything.

## 1. Moonlight's questions, mapped to the downloads

Every dataset and column below was checked against the real Parquet schema of the downloaded files (`map_questions.py`). "Same as live" is what the comparison scripts found (sections 3 and 4).

| Moonlight question (`fetch.py`) | Dataset and columns | Same as live | What differs |
|---|---|---|---|
| `DataVersion` (version) | none in the Parquet files. `croissant.json` (top of the release folder, 636 KB): `version` = 26.09 | partly | No `iteration` field; a local copy reports the release, not a revision. |
| `DiseaseSearch` | no dataset under `output/`. `view/search_disease`: `id`, `name`, `category`, `keywords`, `terms`, `multiplier` (the search index's own fields) | partly | Search ranking and totals are not in the files. See section 6. |
| `DiseaseRecord` | `disease`: `id`, `name`, `description`, `synonyms` | yes (11 of 11 diseases identical) | The API lists all four "also called" groups, empty ones too; the file's struct has the same four. |
| `DiseaseFamily` | `disease`: `id`, `name`, `parents`, `children` | yes (11 of 11 identical) | `parents` and `children` hold ids only; names come from the same table. |
| `AssociatedTargets` (top 25, scores, evidence kinds, areas, descriptions) | scores: `view/association_otf`: `diseaseId`, `targetId`, `datasourceId`, `datatypeId`, `rowScore`, plus `output/disease`: `descendants`; areas: `output/disease`: `therapeuticAreas`; proteins: `output/target`: `id`, `approvedSymbol`, `approvedName`, `functionDescriptions` | partly: 10 of 11 same order, 11 of 11 same set; descriptions 275 of 275 identical; areas identical in 11 of 11 | Scores are rebuilt, not read: up to 0.0005 away, most within 0.0001. Weights fitted. The ready-made `association_*_indirect` datasets do **not** match (section 3). "count" differs for 2 diseases (Moonlight does not read it). |
| `TargetDrugs` (medicines on a protein) | `clinical_target`: `id`, `drugId`, `targetId`, `clinicalReportIds`; `drug_molecule`: `id`, `name`, `maximumClinicalStage`, `parentId`, `childChemblIds`; `drug_warning`: `chemblIds`, `warningType`; `drug_mechanism_of_action`: `chemblIds`, `actionType`, `targets`; `clinical_indication`: `id`, `drugId`, `diseaseId`, `maxClinicalStage`; `clinical_report`: `id`, `url` | yes for 237 of 246 proteins; no for 9 | Live answered with fewer reports than the files for 6 proteins; one link differs by one character for 3. Row order = ascending `id` of `clinical_target`. |
| `DiseaseDrugs` (a disease's own list) | `clinical_indication`: `id`, `drugId`, `diseaseId`, `maxClinicalStage`, `clinicalReportIds`; `drug_molecule`: `id`, `name`, `maximumClinicalStage`, `parentId`, `childChemblIds`; `drug_warning`: `chemblIds`, `warningType`; `clinical_report`: `id`, `url`, `clinicalStage`, `source` | yes (3359 of 3359 rows identical in every field, order too in 11 of 11 diseases) | Row order = ascending `id` of `clinical_indication`. |
| `Drugs` (batched, `fetch_drug_facts`) | `drug_molecule`: `id`, `name`, `maximumClinicalStage`, `parentId`, `childChemblIds`; `drug_warning`: `chemblIds`, `warningType` | yes (80 of 80 medicines in the 2 saved batches) | Only the batches 3.36 saved could be used; every medicine inside the other answers above was also identical. |

**Not in the downloads at all:** the API's search ranking and result counts; a revision number; the order in which the API lists rows (recoverable, see section 3); the datasource weights used for the overall score (recoverable by fitting, not confirmed by Open Targets). Nothing Moonlight reads is missing outright. No "stop and ask" condition was hit: every download location answered, no dataset was missing, and the biggest dataset (2.70 GB) fits easily.

## 2. Sizes: what was downloaded

Sizes are bytes on disk, counted by `disk_sizes.py` after the download (each file was also checked against the server's `Content-Length`).

| Dataset | Files | Size on disk | Why |
|---|---|---|---|
| `output/disease` | 1 | 6.3 MB | names, descriptions, also-called names, parents, children, areas, descendants |
| `output/target` | 3 | 21.6 MB | protein symbol, name, description |
| `output/clinical_indication` | 1 | 5.0 MB | a disease's medicine list; a medicine's stage per disease |
| `output/clinical_report` | 1 | 75.9 MB | report links, stages, sources |
| `output/clinical_target` | 1 | 2.8 MB | medicines acting on a protein |
| `output/drug_molecule` | 1 | 6.9 MB | medicine names, stages, parent and tablet forms |
| `output/drug_mechanism_of_action` | 1 | 0.3 MB | turns the protein up or down |
| `output/drug_warning` | 1 | 0.2 MB | withdrawn warnings |
| `view/association_otf` | 82 | 1,191.5 MB | evidence rows that the protein scores are added up from |
| `view/search_disease` | 1 | 110.4 MB | study of search only (not needed for pages) |
| `output/association_overall_indirect` | 39 | 2,411.9 MB | downloaded first and tested: does NOT match live |
| `output/association_by_datatype_indirect` | 41 | 2,695.5 MB | downloaded first and tested: does NOT match live |
| **Needed for pages** (9 datasets) | | **1.31 GB** | |
| Downloaded for the test, not needed (2 datasets) | | 5.11 GB | the precomputed scores |
| Everything on disk | | 6.53 GB | |

Not downloaded: `association_overall_direct` and `association_by_datatype_direct` (1.70 GB between them; the API's default is indirect, shown by the count of associated proteins matching). The two `disk_images` (ClickHouse, OpenSearch) are listed on the server but were not touched.

### Per-release Moonlight database

`build_release_db.py` builds one SQLite file holding only what Moonlight reads: all 45,896 diseases; the top 25 proteins of each disease with their evidence kinds (488,436 rows and 639,866 kind rows); only the 16,882 proteins that appear in a top 25; the 12,049 medicines reachable from them; 86,451 medicine-disease rows; 13,170 medicine-protein rows; 171,539 report links; warnings (type only) and mechanisms. Row order is kept as an integer instead of the long hash `id`.

| | Size |
|---|---|
| Database | **143.7 MB** |
| Database, gzipped | 41.2 MB |
| `moonlight/trials.sqlite` today | 49.1 MB |
| Database divided by the trial file | 2.9 times |

Largest parts: `top_target_kind` 39.2 MB, `top_target` 23.3 MB, `disease` 18.3 MB, `report` 14.7 MB, `target` 14.0 MB.

**Honest caveat on this number.** The top-25 rows in this database were taken from the `output/association_*_indirect` datasets, because adding up `association_otf` for all 27,845 diseases was not run in full (section 7 gives the measured cost per disease). The table has the same shape either way (25 rows per disease, a few kinds each), so the size is right; the scores inside it are the ones that do not match live. A real build would fill the same tables from `association_otf`.

## 3. The 11 diseases: answers from the files against live, question by question

Live side: the answers saved by ticket 3.36 in `fixtures/staging_3_36/live/` (branch `ccr-7ead4a40-t4kd5c`) where they exist; the other proteins' answers were asked live today by `run_pages.py` and kept in the scratch folder (not committed; 48 MB). Local side: `local_ot.py`, which answers Moonlight's own query texts from the Parquet files. Results: `answer_compare.json`.

### Medicine lists, withdrawn warnings, protein facts

| Disease | List rows live / local | Rows identical in every field | Same row order | Withdrawn-flag rows live / local | Top 25 same order / same set | Scores within 0.0001 | Evidence kinds within 0.0001 | Descriptions identical | UniProt sentence identical |
|---|---|---|---|---|---|---|---|---|---|
| depressive disorder | 301 / 301 | 301 | yes | 10 / 10 | yes / yes | 25 of 25 | 25 of 25 | 25 of 25 | 25 of 25 |
| asthma | 423 / 423 | 423 | yes | 15 / 15 | yes / yes | 25 of 25 | 25 of 25 | 25 of 25 | 25 of 25 |
| epilepsy | 139 / 139 | 139 | yes | 6 / 6 | yes / yes | 25 of 25 | 25 of 25 | 25 of 25 | 25 of 25 |
| type 2 diabetes mellitus | 613 / 613 | 613 | yes | 15 / 15 | yes / yes | 25 of 25 | 25 of 25 | 25 of 25 | 25 of 25 |
| Parkinson disease | 333 / 333 | 333 | yes | 2 / 2 | yes / yes | 25 of 25 | 24 of 25 | 25 of 25 | 25 of 25 |
| rheumatoid arthritis | 454 / 454 | 454 | yes | 7 / 7 | yes / yes | 24 of 25 | 22 of 25 | 25 of 25 | 25 of 25 |
| chronic myeloid leukemia | 179 / 179 | 179 | yes | 5 / 5 | yes / yes | 25 of 25 | 25 of 25 | 25 of 25 | 25 of 25 |
| acute myeloid leukemia | 587 / 587 | 587 | yes | 5 / 5 | yes / yes | 25 of 25 | 20 of 25 | 25 of 25 | 25 of 25 |
| Cushing syndrome | 14 / 14 | 14 | yes | 1 / 1 | no / yes | 25 of 25 | 25 of 25 | 25 of 25 | 25 of 25 |
| pulmonary arterial hypertension | 118 / 118 | 118 | yes | 4 / 4 | yes / yes | 25 of 25 | 25 of 25 | 25 of 25 | 25 of 25 |
| pneumonia | 198 / 198 | 198 | yes | 2 / 2 | yes / yes | 25 of 25 | 25 of 25 | 25 of 25 | 25 of 25 |

Each list is the disease's own medicine list as asked by `DiseaseDrugs`. "Rows identical in every field" covers the stage for this disease and for any disease, every report (link, stage, source) in the same order, the parent and tablet forms, and the warning types. Live asked twice gave the same list both times for 11 of 11 diseases. Rows flagged withdrawn by Moonlight's own `_was_withdrawn`: 72 in all, the same rows on both sides in 11 of 11 diseases. Withdrawal reports (stage `WITHDRAWAL`) per disease are in `answer_compare.json` and equal on both sides: 11 of 11.

### Mechanisms of action

Over the 246 proteins that the 11 pages needed (3709 medicine rows): mechanism rows identical in content and order for 3709; action types identical for 3709; each medicine's per-disease stages (`indications`) identical as a set for 3709 and in the same order for 3709. (Live side: the first live answer recorded for each protein. The 6 proteins with truncated reports are included and show no difference in mechanisms.)

### Which proteins' medicine answers differ from live

246 proteins, asked live; 237 answers identical to the files. The 9 that differ:

| Protein | Medicines live / local | Reports in live answer kept by Moonlight's rule | Reports per live ask recorded | Reports per fresh live ask today | Reports in the files |
|---|---|---|---|---|---|
| `ENSG00000065989` | 28 / 28 | 17 | [17, 8, 8] | [17, 8, 8, 17] | 754 |
| `ENSG00000103546` | 104 / 104 | 2898 | [2898, 2898] | [2898, 2898, 2898, 2898] | 2898 |
| `ENSG00000105650` | 28 / 28 | 327 | [327, 31, 327] | [327, 31, 327, 327] | 754 |
| `ENSG00000108576` | 67 / 67 | 2875 | [2875, 2875] | [2875, 2875, 2875, 2875] | 2875 |
| `ENSG00000113448` | 29 / 29 | 10 | [10, 4, 10] | [4, 10, 10, 4] | 763 |
| `ENSG00000138735` | 13 / 13 | 30 | [20, 30, 30] | [30, 20, 20, 20] | 894 |
| `ENSG00000142319` | 41 / 41 | 1434 | [1434, 1434] | [1434, 1434, 1434, 1434] | 1434 |
| `ENSG00000172572` | 18 / 18 | 151 | [5, 151, 5] | [151, 151, 5, 151] | 571 |
| `ENSG00000184588` | 28 / 28 | 136 | [136, 136] | [265, 136, 136, 265] | 754 |

For the 6 proteins whose live report count is below the files' count, live never reached the files' total in any ask, and it varied from ask to ask (the column of fresh asks). For the other 3, the report counts match and the medicines match; the only difference is in report links: 3 links in all differ, for example medicine CHEMBL3989830 on `ENSG00000103546`: live has the character(s) ['�'] where the file has ['"']. Neither of these reaches any of the 11 pages (section 4).

### Proteins: why `association_otf` and not the ready-made datasets

| Disease | Ready-made `output/` datasets: top 25 same order | same set | largest score difference | Rebuilt from `association_otf`: same order | same set | largest score difference |
|---|---|---|---|---|---|---|
| depressive disorder | no | no | 0.0063 | yes | yes | 0.00001 |
| asthma | no | yes | 0.0059 | yes | yes | 0.00001 |
| epilepsy | no | yes | 0.0073 | yes | yes | 0.00001 |
| type 2 diabetes mellitus | no | yes | 0.0060 | yes | yes | 0.00001 |
| Parkinson disease | no | yes | 0.0051 | yes | yes | 0.00001 |
| rheumatoid arthritis | no | no | 0.0061 | yes | yes | 0.00050 |
| chronic myeloid leukemia | yes | yes | 0.0029 | yes | yes | 0.00001 |
| acute myeloid leukemia | yes | yes | 0.0017 | yes | yes | 0.00001 |
| Cushing syndrome | no | yes | 0.0010 | no | yes | 0.00001 |
| pulmonary arterial hypertension | no | yes | 0.0012 | yes | yes | 0.00001 |
| pneumonia | yes | yes | 0.0041 | yes | yes | 0.00001 |

How the rebuilt scores are made (`otf_check.py`, `local_ot.py`): a disease's evidence is its own rows plus the rows of every disease in its `descendants` list; a datasource's score is the sum of rowScore/i² over its rows sorted high to low, divided by π²/6; the overall score is the same sum over all the datasource scores, each times its weight; an evidence kind's score is the same sum over its datasources' unweighted scores, divided by 1 + 1/4 + ... for as many terms as the kind has datasources. The last rule and the weights were found by fitting the saved live answers, not read from any document.

Weights: `europepmc`, `expression_atlas`, `impc` at 0.2; `cancer_biomarkers` at 0.5; every other datasource 1.0. `fit_weights.py` tried 0.2, 0.5, 1.0 for 10 datasources on 3 proteins (summed error 0.00052 for the best set, 0.00147 for the next). With every weight at 1.0 instead, only 1 of 275 scores are within 0.0001 of live (largest difference 0.512), so the weights matter. With the fitted weights 274 of 275 are. The 3 proteins used for fitting are among the 275, so that check is not fully independent.

What still differs: scores are not exact (smallest differences are about 0.00001 on every disease; the cause was not found, one guess is that the live index keeps unrounded evidence scores where the file holds two decimals, which was not tested). Evidence kinds: 266 of 275 proteins have the same kind names and scores within 0.0001. The exceptions: Parkinson disease: 1 x somatic_mutation: only in live; rheumatoid arthritis: 2 x rna_expression: only rebuilt; acute myeloid leukemia: 5 x genetic_association: only in live. Associated-protein counts: identical for 9 of 11 diseases (Moonlight reads the top 25, not the count). Live lists a protein's evidence kinds in an order the files do not give; Moonlight sorts them itself, so this shows nowhere. Top-25 order: Cushing syndrome: first different at position 20, where the rebuilt scores of the two proteins are 0.092394 and 0.092394 and the live scores are 0.092395 and 0.092395 (a near tie; the page is identical anyway).

## 4. Moonlight's own engine, offline: the 11 pages

`run_pages.py` calls `api._build_clues(disease_id)` (the function behind `/api/clues`) for each disease, twice: once with `fetch._send` (the one door to Open Targets) forwarding to the live API, once with it answering from the files through `LocalOT`. The local run refuses every network connection and finished with no connection made. Hand-written lists, `trials.sqlite` and `disease_search.sqlite` are the repo's own and are the same on both sides. A page is the JSON `/api/clues` sends (the HTML page only draws it); the page for each disease took at most 0.98 s to build locally.

| Disease | Page from files vs page from live | Approved | In trials | New clues | Left out (not approved / unclear link) |
|---|---|---|---|---|---|
| depressive disorder | **identical** | 33 / 33 | 31 / 31 | 169 / 169 | 128 / 128; 13 / 13 |
| asthma | 31 differences | 72 / 72 | 13 / 13 | 126 / 126 | 110 / 110; 0 / 0 |
| epilepsy | **identical** | 54 / 54 | 3 / 3 | 74 / 74 | 42 / 42; 1 / 1 |
| type 2 diabetes mellitus | **identical** | 60 / 60 | 10 / 10 | 11 / 11 | 65 / 65; 1 / 1 |
| Parkinson disease | **identical** | 44 / 44 | 9 / 9 | 94 / 94 | 68 / 68; 2 / 2 |
| rheumatoid arthritis | 23 differences | 70 / 70 | 21 / 21 | 76 / 76 | 111 / 111; 0 / 0 |
| chronic myeloid leukemia | **identical** | 9 / 9 | 14 / 14 | 28 / 28 | 50 / 50; 0 / 0 |
| acute myeloid leukemia | **identical** | 16 / 16 | 19 / 19 | 21 / 21 | 75 / 75; 0 / 0 |
| Cushing syndrome | **identical** | 4 / 4 | 2 / 2 | 102 / 102 | 78 / 78; 3 / 3 |
| pulmonary arterial hypertension | 15 differences | 13 / 13 | 4 / 4 | 50 / 50 | 74 / 74; 1 / 1 |
| pneumonia | **identical** | 47 / 47 | 6 / 6 | 74 / 74 | 60 / 60; 2 / 2 |

(Each pair is live / local.) "Identical" means the whole page JSON is equal: every card, every line on every card, the proteins, directions, evidence lines, sources, the folded boxes and the recruiting block.

| Test | Pages identical |
|---|---|
| Local pages (scores from `association_otf`) against live pages | 8 of 11 |
| Same, but the 6 proteins whose live answers had fewer reports than the files are answered from the files | 11 of 11 |
| Same, replacing all 9 proteins that differ | 11 of 11 |
| Local pages with the ready-made `association_*_indirect` datasets against live | 1 of 11 |

The first replaced-answers test is the proof that those 6 proteins are the whole explanation for the 3 pages below; the 3 one-character proteins change no page.

### asthma (MONDO_0004979): 31 differences, every one listed

| Where | Card | Field | Live | Local |
|---|---|---|---|---|
| approved | Roflumilast | `reports` | 5 | 492 |
| approved | Theophylline Anhydrous | `reports` | 1009 | 1250 |
| being_studied | Ensifentrine | `reports` | 50 | 132 |
| new_clues | all 126 shared cards | order of cards | | different order |
| new_clues | Pentoxifylline | `reports` | 535 | 1064 |
| new_clues | Pentoxifylline | `source` | https://clinicaltrials.gov/study/NCT03342950 | https://clinicaltrials.gov/study/NCT03060434 |
| new_clues | Ibudilast | `reports` | 1 | 120 |
| new_clues | Ibudilast | `source` | https://clinicaltrials.gov/study/NCT05513560 | https://ttd.idrblab.cn/data/drug/details/D03QJL |
| new_clues | Dyphylline | `reports` | 0 | 15 |
| new_clues | Dyphylline | `source` | null | https://ttd.idrblab.cn/data/drug/details/D02PWM |
| new_clues | Dipyridamole | `reports` | 89 | 240 |
| new_clues | Dipyridamole | `source` | https://clinicaltrials.gov/study/NCT00223717 | https://clinicaltrials.gov/study/NCT00129038 |
| new_clues | Apremilast | `reports` | 13 | 520 |
| new_clues | Apremilast | `source` | https://clinicaltrials.gov/study/NCT02735707 | https://clinicaltrials.gov/study/NCT02400749 |
| new_clues | Amlexanox | `reports` | 0 | 20 |
| new_clues | Amlexanox | `source` | null | https://ttd.idrblab.cn/data/drug/details/D0G5UB |
| new_clues | Crisaborole | `reports` | 0 | 184 |
| new_clues | Crisaborole | `source` | null | https://www.ema.europa.eu/en/medicines/human/EPAR/staquis |
| new_clues | Drotaverine | `reports` | 0 | 20 |
| new_clues | Drotaverine | `source` | null | https://clinicaltrials.gov/study/NCT00292747 |
| new_clues | Flavoxate | `reports` | 0 | 16 |
| new_clues | Flavoxate | `source` | null | https://clinicaltrials.gov/study/NCT00440739 |
| new_clues | Levosimendan | `reports` | 77 | 140 |
| new_clues | Anagrelide | `reports` | 22 | 44 |
| new_clues | Enoximone | `reports` | 6 | 10 |
| new_clues | Milrinone | `reports` | 10 | 43 |
| new_clues | Milrinone | `source` | https://clinicaltrials.gov/study/NCT05267886 | https://clinicaltrials.gov/study/NCT02640846 |
| new_clues | Inamrinone | `reports` | 1 | 3 |
| new_clues | Inamrinone | `source` | https://clinicaltrials.gov/study/NCT03691233 | https://www.whocc.no/atc_ddd_index/?code=C01CE01 |
| new_clues | Cilostazol | `reports` | 0 | 67 |
| new_clues | Cilostazol | `source` | null | https://clinicaltrials.gov/study/NCT00048763 |

### rheumatoid arthritis (MONDO_0008383): 23 differences, every one listed

| Where | Card | Field | Live | Local |
|---|---|---|---|---|
| being_studied | all 21 shared cards | order of cards | | different order |
| being_studied | Apremilast | `reports` | 3 | 130 |
| being_studied | Dipyridamole | `reports` | 2 | 40 |
| being_studied | Pentoxifylline | `reports` | 2 | 133 |
| being_studied | Roflumilast | `reports` | 2 | 123 |
| narrower | Apremilast | `reports` | 3 | 130 |
| new_clues | all 76 shared cards | order of cards | | different order |
| new_clues | Theophylline Anhydrous | `reports` | 6 | 125 |
| new_clues | Theophylline Anhydrous | `source` | https://clinicaltrials.gov/study/NCT03269318 | https://clinicaltrials.gov/study/NCT00756418 |
| new_clues | Ensifentrine | `reports` | 2 | 22 |
| new_clues | Ensifentrine | `source` | https://clinicaltrials.gov/study/NCT02427165 | https://www.accessdata.fda.gov/drugsatfda_docs/label/2024/217389s000lbl.pdf |
| new_clues | Amlexanox | `reports` | 0 | 5 |
| new_clues | Amlexanox | `source` | null | https://ttd.idrblab.cn/data/drug/details/D0G5UB |
| new_clues | Crisaborole | `reports` | 0 | 46 |
| new_clues | Crisaborole | `source` | null | https://www.ema.europa.eu/en/medicines/human/EPAR/staquis |
| new_clues | Drotaverine | `reports` | 0 | 5 |
| new_clues | Drotaverine | `source` | null | https://clinicaltrials.gov/study/NCT00292747 |
| new_clues | Dyphylline | `reports` | 0 | 3 |
| new_clues | Dyphylline | `source` | null | https://ttd.idrblab.cn/data/drug/details/D02PWM |
| new_clues | Flavoxate | `reports` | 0 | 4 |
| new_clues | Flavoxate | `source` | null | https://clinicaltrials.gov/study/NCT00440739 |
| new_clues | Ibudilast | `reports` | 0 | 24 |
| new_clues | Ibudilast | `source` | null | https://ttd.idrblab.cn/data/drug/details/D03QJL |

### pulmonary arterial hypertension (MONDO_0015924): 15 differences, every one listed

| Where | Card | Field | Live | Local |
|---|---|---|---|---|
| approved | Sildenafil | `reports` | 13 | 341 |
| approved | Tadalafil | `reports` | 13 | 202 |
| being_studied | all 4 shared cards | order of cards | | different order |
| being_studied | Udenafil | `reports` | 0 | 28 |
| being_studied | Udenafil | `source` | https://clinicaltrials.gov/study/NCT01553721 | https://clinicaltrials.gov/study/NCT02304198 |
| being_studied | Vardenafil | `reports` | 0 | 84 |
| new_clues | all 50 shared cards | order of cards | | different order |
| new_clues | Dipyridamole | `reports` | 2 | 40 |
| new_clues | Dipyridamole | `source` | https://clinicaltrials.gov/study/NCT00223717 | https://clinicaltrials.gov/study/NCT00129038 |
| new_clues | Pentoxifylline | `reports` | 2 | 133 |
| new_clues | Pentoxifylline | `source` | https://clinicaltrials.gov/study/NCT01214226 | https://clinicaltrials.gov/study/NCT03060434 |
| new_clues | Avanafil | `reports` | 0 | 15 |
| new_clues | Avanafil | `source` | null | https://clinicaltrials.gov/study/NCT01698684 |
| new_clues | Ibudilast | `reports` | 0 | 24 |
| new_clues | Ibudilast | `source` | null | https://ttd.idrblab.cn/data/drug/details/D03QJL |

In these differences `reports` is the number of report links on the card, `source` is the first link, and the card order follows the report count. Of the 69 differences: 39 are report counts (the live number is the smaller one in 39), 25 are a different first link, 5 are card order, 0 are anything else.

The pages are saved in `fixtures/local_copy_3_38/pages_live/` and `pages_local/`.

## 5. The live API is not a steady yardstick

For 6 proteins the live answer to "which medicines act on this protein?" has fewer reports than the files, and the count changes between asks (see the table in section 3; fresh asks made today are in the last-but-one column). Moonlight's "ask twice, keep the fullest" rule (3 asks at most) does not reach the files' count for any of them. So a page built from live can differ from one built a minute later, and the pages from files would be the more complete and the steadier ones.

One effect touches a safety rule ("every result shows its source"): across the 11 pages, cards with no source link are 14 of 3685 on the pages built from live and 0 of 3685 on the pages built from the files. A card loses its link when live's short answer holds none of that medicine's reports.

## 6. Disease search and "Did you mean"

`search_study.py` compared 23 saved live searches (21 with results; the 11 disease names of 3.36 and the 12 in `fixtures/search/`) with plain matches over the downloads. No search engine was built.

| What search needs | In the downloads? | How far it matches live |
|---|---|---|
| Disease names, ids | yes: `view/search_disease` has 45,896 entries, the same ids as `output/disease` (0 missing) | the live hit's id is in the local index for 192 of 192 hits |
| "Also called" names (`object.synonyms`) | yes: `output/disease.synonyms` | identical for 192 of 192 hits |
| Groups (`category`) | yes: `view/search_disease.category` | identical for 192 of 192 hits |
| The text typed equals the name or an exact also-called name (what Moonlight puts first) | yes | live's first hit is found this way for 21 of 21 searches |
| Ranking of the rest | no. The index holds `multiplier`, `keywords`, `terms`, `prefixes`, `ngrams`, but the scoring is the search engine's | a plain order (exact first, then `multiplier`) has the same first hit as live for 21 of 21 searches and 93 of 192 of live's top-10 hits |
| Total number of matches | no | a plain "every word is in the name or an also-called name" match gives live's total for 1 of 21 searches; the index's `terms` also hold protein names, which live seems to use (159 of 192 live hits contain all typed words in names plus `terms`) |
| Typos | no: live finds nothing too for `Diabaties, Zorblax fever` | none; "Did you mean" (Gemini names, each confirmed by a search) would still need a search by name |

What a local search would need: a text index over `name`, `keywords`, `terms` with a ranking rule chosen and tested by Kashish (the live one cannot be copied from the files), a rule for what counts as a match (whole words, prefixes, the protein names in `terms`), the measurement filter (`category` is there), and exact-name-first, which is already plain code. "Did you mean" needs only exact-name confirmation of each Gemini guess, which the files can do (an exact name or also-called name lookup). This was not built or tested end to end.

## 7. What a build ticket would need, in order

1. **Pick and pin one release.** Read the version from `croissant.json` (`26.09`). Download the 9 datasets of section 2 (1.31 GB), one stream at a time (the proxy here reset connections when several ran at once; a plain `curl -C -` per file with retries worked). Check each file's size against the server; the release's `release_data_integrity` checksums were not used and should be.
2. **Build the per-release database** with `build_release_db.py` as the starting point (143.7 MB for 26.09). Keep rows in ascending `id` order of `clinical_indication` and `clinical_target`: that is the order live lists them in (11 of 11 disease lists and 237 of 246 protein answers matched in order), and Moonlight's first link, form order and card order follow the order of the rows. Before the rows were put in that order, the first test pages differed in exactly those lines (those first runs were not saved). Index by disease id, protein id and medicine id.
3. **Fill the top-25 tables from `association_otf`**, not from `association_*_indirect`: the sums in section 3, with the datasource weights. Ask Open Targets for their real weights and normalisation and replace the fitted ones; until then, keep `otf_check.py` as a test that runs on each release. Cost measured: 0.12 s per disease on 150 sampled diseases, 0.9 h for 27,845 diseases one by one; batching by protein would be faster and was not tried.
4. **Put one local door behind `fetch._send`** that answers Moonlight's own query texts from the database, as `local_ot.py` does with Parquet. `fetch.py`'s reading code, the engine and `api.py` then stay unchanged, and the same fixtures-based tests apply (tests must not touch the network or the download).
5. **Decide what to do about live's short answers.** The files give complete, steady medicine-to-report lists where live does not. The ask-twice rule (ASKS_AT_FIRST, ASKS_AT_MOST) is not needed for a local copy. Kashish decides whether pages should follow the files or live when they differ (section 4).
6. **Search.** Keep the live search for now, or build a local one from `view/search_disease` after Kashish chooses the ranking (section 6). "Did you mean" can confirm Gemini's names by exact lookup in the files.
7. **A release check for every new release:** run `compare_answers.py`, `otf_check.py` and `compare_pages.py` against live before switching. Renamed fields (`known_drug` is now `clinical` live but not in the `output/` association files) and changed lists show up there. The 26.12 release was not read (out of scope).
8. **Keep the live API as a fallback and as the yardstick**, and record which release a page came from.

## 8. What I could not download, read or check, and why

- **Everything asked was downloadable.** No download location failed for good. Parallel downloads were reset by the proxy; the fix (one stream, `curl` with resume) is in `download.py`. The first two association datasets were fetched before I tested which ones match, which is why the table in section 2 lists them as downloaded but not needed.
- **Score weights and normalisation are fitted, not confirmed.** Fitted on 3 proteins of 2 diseases; checked on 275 proteins that include those three. Not confirmed by Open Targets. The remaining 0.00001 gap is unexplained.
- **Not exact:** 1 of 275 protein scores is off by more than 0.0001 (rheumatoid arthritis, one protein), and evidence kinds differ for 9 proteins (section 3).
- **Search was not built**, so the search and "Did you mean" answers above are measurements of what the files hold, not a test of a working replacement. No ranking was reproduced.
- **The live yardstick moved.** The live pages in this study are one snapshot (today). Live answers for 6 proteins changed between asks, so another run could differ in those places.
- **The batched medicine question was only partly saved by 3.36** (2 batches, 80 medicines). The other batches were not asked; the medicines they would cover appear in the other answers, where their fields were compared (identical).
- **The 12th disease** is not in this study either: 3.36 used 11 diseases, and so does this ticket.
- **Checksums not verified.** Files were checked by size against the server and by being readable end to end (every script reads all rows of the datasets it uses). `release_data_integrity` (4.9 MB) was not read.
- **HTML page not rendered.** The page compared is the JSON from `/api/clues`. `web/index.html` was not opened. `/api/explain` and Gemini were not called, so the plain-language explanations and the grounding check were not run against local data.
- **`run_all.sh` was not run in one go.** It lists the commands that were run, in order, but the steps ran one at a time over several hours (the live answers were recorded in the first run; a rerun replays them from disk and asks nobody).
- **26.12 and the staging API** were not touched (out of scope; 3.36 covers staging).
- **Nothing was posted anywhere.** No pull request. The study tools (`duckdb`, `pyarrow`) were installed into a scratch virtual environment and are not in `requirements.txt`.

