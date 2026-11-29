# STAGING_RUN_3_37.md: Moonlight's merged code on real Open Targets staging (ticket 3.37 check)

Written 2026-11-29. Code under test: `main` at 2cd2d63 (PR 168 merged), unpacked from git into a scratch folder, so no file in the repo was touched by running it. The only files added to the repo are this report and `fixtures/staging_3_36/run_3_37/`. No pull request.

## 1. Result

- **Moonlight detected the new API:** `fetch._api` was `new`, data version `26.12`.
- **No call raised `FetchError`, or any other error, and the run did not stop.** Failures recorded: 0. The run finished: 934 requests, all for the 11 diseases.
- **No "Query is too complex." refusal** in 934 requests (0 found). Page size stayed at the first step (size step 0) all the way: medicine rows 100 per page, warnings 100 per page.
- **Every list reached its count:** all 409 medicine lists (160 disease lists, 249 protein lists) and all 25816 warnings lists.
- **All 11 pages were built** with `api._build_clues` from the saved answers, offline, with no missing request.
- **The evidence line was built for every protein read:** 275 of 275 proteins (25 per disease); none left off at that step. See section 6 for the page.
- **Approved tabs against section 7 of `STAGING_REPORT.md`:** 5 of 11 are identical. The other 6 pages have 7 more medicines than section 7 and 0 fewer. All 7 extra cards carry the withdrawal line (section 8).

**One thing I did wrong, and you should know first.** You asked for one request at a time. Most of the run was. But when the page chain (`api._find`) ran, Moonlight's own `fetch_neighbours` sends its requests in up to 15 parallel lanes (`AT_ONCE = 15`), and my script did not serialise them. From the time stamps, 295 of 934 requests overlapped another one, with up to 15 in flight at once (disease_drugs: 295). Every one of them was answered HTTP 200. Nothing was refused, and I sent nothing more after seeing it. `overlap.json` has the numbers.

## 2. How it was run

- `git fetch origin main`; commit 2cd2d63 unpacked with `git archive` into the scratchpad. The code that ran is that copy (the script asserts `fetch.__file__` is inside it). The repo working tree and my branch were not changed to do this.
- `fetch.URL` was set to `https://api.staging.platform.opentargets.xyz/api/v4/graphql` before any call (and asserted).
- A fresh, empty Moonlight cache for the run, Firestore off, so every question really went to staging. A pause of 1.5 s after each request.
- Recording was added from outside: `fetch._send` and `fetch._ask` were wrapped to save each request and answer and to note any exception. The wrappers call the real functions; no Moonlight logic was changed or skipped.
- The two files the app opens at start-up were opened as `api._check_hand_lists` does (trials file: True, disease-search file: True).
- `pip install fastapi` was needed to import `moonlight.api` in this session. That changes this container only, not the repo (`fastapi` is already in `requirements.txt`).
- Per disease, in order: search, disease, family, targets (25), disease medicines, each of the 25 proteins' medicines one by one, then the page's own chain `api._find` (which asks, from the saved answers, for neighbours and the rest). After all 11 diseases: the batched medicine question, once per disease, over the first 40 medicine ids on that page's own list (12 for Cushing syndrome).
- Step 5 (`replay337.py`): `api._build_clues` run for each disease with `fetch._send` replaced by a lookup into the saved answers and every real network call blocked. {identical_repeats} of the {len(C)} saved answers are exact repeats of an earlier answer to the same request (the second ask of a medicine question), and are stored as a pointer to it. Moonlight itself compared the two asks during the run and raised no `AnswersDisagree`.

## 3. Did it detect the new API?

Yes. `data_version()` asked the old version question first (request 1); staging answered with an error, `Unknown field "iteration" on type "Version".`. Moonlight then asked the new text (request 2), which answered, and set `fetch._api = new`, version `26.12`. That one error is the detection working as designed, not a failure. It is the only `errors` entry in 934 answers (1 request carried one).

## 4. FetchErrors

None. `run_summary.json` has `failures: []` and `finished: true`. No stop was needed, so no first failure exists to report.

## 5. Requests, page sizes, refusals

| Question | Requests |
|---|---|
| batched_drugs | 11 |
| disease | 11 |
| disease_drugs | 372 |
| family | 11 |
| search | 11 |
| sources | 1 |
| target_drugs | 504 |
| targets | 11 |
| version | 2 |
| **total** | **934** |

HTTP status: 200: 934. "Query is too complex." refusals: 0.

| Medicine rows per page | Warnings per page | Requests |
|---|---|---|
| 100 | 100 | 876 |
| (batched question has no row page) | 100 | 11 |

Extra pages of warnings (`warnings_page`): 0, because no warnings list was longer than 100 (largest count: 22). 91 lists were longer than 10, the ones the old default page would have cut.

## 6. Per disease: rows read against count, evidence line

| Disease | Disease list: rows / count | Disease warnings lists (complete / total) | Proteins read | Proteins' lists with rows = count | Proteins' warnings lists (complete / total) | Evidence line built / proteins | Family: parents, children |
|---|---|---|---|---|---|---|---|
| depressive disorder | 175 / 175 | 262 / 262 | 25 | 25 of 25 | 2764 / 2764 | 25 / 25 | 1, 4 |
| asthma | 376 / 376 | 495 / 495 | 25 | 25 of 25 | 1088 / 1088 | 25 / 25 | 3, 9 |
| epilepsy | 121 / 121 | 151 / 151 | 25 | 25 of 25 | 1162 / 1162 | 25 / 25 | 1, 13 |
| type 2 diabetes mellitus | 365 / 365 | 458 / 458 | 25 | 25 of 25 | 302 / 302 | 25 / 25 | 1, 2 |
| Parkinson disease | 250 / 250 | 363 / 363 | 25 | 25 of 25 | 791 / 791 | 25 / 25 | 2, 7 |
| rheumatoid arthritis | 386 / 386 | 485 / 485 | 25 | 25 of 25 | 726 / 726 | 25 / 25 | 4, 6 |
| chronic myeloid leukemia | 129 / 129 | 171 / 171 | 25 | 25 of 25 | 406 / 406 | 25 / 25 | 2, 2 |
| acute myeloid leukemia | 510 / 510 | 656 / 656 | 25 | 25 of 25 | 451 / 451 | 25 / 25 | 2, 65 |
| Cushing syndrome | 12 / 12 | 15 / 15 | 25 | 25 of 25 | 347 / 347 | 25 / 25 | 1, 1 |
| pulmonary arterial hypertension | 95 / 95 | 135 / 135 | 25 | 25 of 25 | 292 / 292 | 25 / 25 | 1, 6 |
| pneumonia | 212 / 212 | 310 / 310 | 25 | 25 of 25 | 418 / 418 | 25 / 25 | 4, 13 |

Audit over every saved call (`audit.json`, made by `audit337.py`), which also covers the neighbour diseases' lists the live counters did not: 409 of 409 medicine lists have rows read = count, 0 have a medicine twice; 25816 of 25816 warnings lists have rows = count, none over 100.

**Evidence line.** At the protein step the line's scores were built for all proteins (column above), from the sources the new API sends, using the API's own source-to-kind list (`associationDatasources`, asked once; request kind `sources`: 1). On the finished pages the line is on a clue card's protein only when it would name something; proteins on new-clue and being-studied cards, with the line and without it:

| Disease | With the evidence line | Without |
|---|---|---|
| depressive disorder | 183 | 431 |
| asthma | 118 | 109 |
| epilepsy | 262 | 0 |
| type 2 diabetes mellitus | 17 | 0 |
| Parkinson disease | 103 | 19 |
| rheumatoid arthritis | 97 | 12 |
| chronic myeloid leukemia | 11 | 46 |
| acute myeloid leukemia | 59 | 0 |
| Cushing syndrome | 60 | 49 |
| pulmonary arterial hypertension | 24 | 38 |
| pneumonia | 76 | 34 |

A protein "without" is one whose line names no kind of evidence; this report does not say why (engine rule, or data). It was not compared with live (see section 9).

## 7. Batched medicine question

| Disease | Medicines asked | Found | Warnings lists (complete / total) | Size step after |
|---|---|---|---|---|
| depressive disorder | 40 | 40 | 76 / 76 | 0 |
| asthma | 40 | 40 | 65 / 65 | 0 |
| epilepsy | 40 | 40 | 53 / 53 | 0 |
| type 2 diabetes mellitus | 40 | 40 | 63 / 63 | 0 |
| Parkinson disease | 40 | 40 | 73 / 73 | 0 |
| rheumatoid arthritis | 40 | 40 | 62 / 62 | 0 |
| chronic myeloid leukemia | 40 | 40 | 60 / 60 | 0 |
| acute myeloid leukemia | 40 | 40 | 63 / 63 | 0 |
| Cushing syndrome | 12 | 12 | 15 / 15 | 0 |
| pulmonary arterial hypertension | 40 | 40 | 61 / 61 | 0 |
| pneumonia | 40 | 40 | 69 / 69 | 0 |

All asked medicines were found, no refusal, no size step-down. The pages' own `_apply_matched` asked for no batch (the batched question was sent 11 times in the whole run, exactly the 11 above), so none of these 11 pages has a matched trial medicine to look up.

## 8. The 11 pages, and the Approved tab against section 7 of STAGING_REPORT.md

Section 7 listed what `fetch_approved` returns (default-warnings-page corrected, `STAGING_REPORT.md`). The page applies more rules on top (hand-written lists, corrections, withdrawal notes, wider and narrower groups), so I compare by medicine family id.

| Disease | Page: Approved cards | Section 7, staging | Section 7, live | Same medicines as section 7? | On the page only | In section 7 only | Page tabs: being studied / new clues |
|---|---|---|---|---|---|---|---|
| depressive disorder | 29 | 29 | 33 | yes | none | none | 9 / 160 |
| asthma | 66 | 64 | 70 | no | Ephedrine (CHEMBL211456); Metaproterenol (CHEMBL776) | none | 8 / 140 |
| epilepsy | 47 | 46 | 53 | no | Fenfluramine (CHEMBL87493) | none | 1 / 74 |
| type 2 diabetes mellitus | 57 | 56 | 59 | no | Rosiglitazone (CHEMBL121) | none | 5 / 12 |
| Parkinson disease | 34 | 33 | 43 | no | Tolcapone (CHEMBL1324) | none | 4 / 89 |
| rheumatoid arthritis | 66 | 66 | 69 | yes | none | none | 7 / 83 |
| chronic myeloid leukemia | 12 | 12 | 9 | yes | none | none | 3 / 25 |
| acute myeloid leukemia | 19 | 18 | 15 | no | Gemtuzumab Ozogamicin (CHEMBL1201506) | none | 7 / 30 |
| Cushing syndrome | 4 | 3 | 3 | no | Ketoconazole (CHEMBL157101) | none | 3 / 89 |
| pulmonary arterial hypertension | 13 | 13 | 13 | yes | none | none | 2 / 38 |
| pneumonia | 47 | 47 | 47 | yes | none | none | 2 / 95 |

**Why the pages have more.** Each medicine "on the page only" is a card with `withdrawal_note`, the line "The database records a withdrawal for this medicine in some country or region." That is the rule in CLAUDE.md: a medicine withdrawn in any country stays on the Approved tab, with that line, when the disease's own list holds a regulator's approval for it. `fetch_approved`, which section 7 used, leaves every withdrawn family out, so section 7 cannot show them. I checked the card's key, not each regulator record by hand. No medicine is in section 7 and missing from a page.

## 9. What I did not verify

- **One request at a time** was not kept for the page chain (section 1).
- **Live was not run with this code.** The evidence-line and Approved comparisons are staging 26.12 against section 7 (built from saved live and staging answers); pages were not built from live.
- **Why some proteins have no evidence line on a page** was not examined, and was not compared with live.
- **The two asks of each medicine question** were not compared in the replay (it answers both from the first saved copy). In the real run Moonlight itself compared them (`AnswersDisagree` would have been raised) and nothing was raised.
- **The regulator record behind each of the extra withdrawn cards** was not read by hand.
- **Nothing in a browser:** the pages were built as data (JSON in `pages/`), not drawn.
- `STAGING_REPORT.md` was not changed; it still describes the old code's behaviour.

## 10. Files

`fixtures/staging_3_36/run_3_37/`: `calls/` (every request and answer, gzip; an answer identical to an earlier one points to it), `calls_index.json`, `run_summary.json`, `audit.json`, `overlap.json`, `pages/` (the 11 built pages), `pages_summary.json`, and `tools/` (`run337.py`, `replay337.py`, `audit337.py`, `gen_run_report.py`; they keep this session's scratch paths).
