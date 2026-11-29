# Open Targets issue tracker: study for Moonlight

Written 29 Nov 2026. This is a study only. Nothing was posted, starred, forked or opened.
All issue links point to https://github.com/opentargets/issues unless stated otherwise.
"Inference" marks our reading of the evidence. Anything else is stated in the source that is linked.

## 1. Ten-line summary

1. **Threat, now (26.12, expected "next week" per [t/2106](https://community.opentargets.org/t/2106)): approvals will drop.** TTD-only approvals are downgraded ([curation#54](https://github.com/opentargets/curation/pull/54), [#55](https://github.com/opentargets/curation/pull/55)), ATC no longer gives approval on its own ([#4682](https://github.com/opentargets/issues/issues/4682)), and DailyMed and EMA diseases are corrected ([curation#56](https://github.com/opentargets/curation/pull/56), [#57](https://github.com/opentargets/curation/pull/57), [#58](https://github.com/opentargets/curation/pull/58)). Moonlight's Approved tabs and its hand lists will move.
2. **Threat, now (26.12): the API is rewritten in Rust** ([#4355](https://github.com/opentargets/issues/issues/4355), [#4596](https://github.com/opentargets/issues/issues/4596)). Missing diseases on `indications` and `drugAndClinicalCandidates` now return an error instead of nothing ([#4512](https://github.com/opentargets/issues/issues/4512)), and Moonlight stops on any error.
3. **Threat, 2027 (not dated): `drugWarnings` may be dropped** in favour of `SAFETY` clinical reports ([#4522](https://github.com/opentargets/issues/issues/4522)). That field is how Moonlight hides withdrawn medicines.
4. **Opportunity, now: Open Targets made its 26.12 corrections with an AI judge, and says "none of the rows is manually reviewed"** ([curation#55](https://github.com/opentargets/curation/pull/55)). A careful human check against labels is exactly what Moonlight already does.
5. **Opportunity, now to March 2027: rerun the label audit and the 124-disease study on 26.12** and publish the difference. The 26.12 notes have not yet said whether they will link our thread or audit ([t/2106](https://community.opentargets.org/t/2106)).
6. **Opportunity, 2027: missing regulators and withdrawal dates.** Staff wrote that real approvals outside the US and EU "will show a lower stage until we add more regulators", and that withdrawals since 2012 are still missing ([t/2106](https://community.opentargets.org/t/2106), [#4666](https://github.com/opentargets/issues/issues/4666)). Nobody is assigned to build a new regulator source in the tracker (inference, from the 279 open titles).
7. Also changing in 26.12: a parent medicine now takes the best stage of its salt forms ([#4684](https://github.com/opentargets/issues/issues/4684)). This matches Kashish's salt rule.
8. Approval years now exist on about 9% of approval records ([release notes 26.09](https://platform-docs.opentargets.org/release-notes)), and the date work is done ([#4448](https://github.com/opentargets/issues/issues/4448), [#4521](https://github.com/opentargets/issues/issues/4521)).
9. Outside users do file issues and get answers. Two outside reports about approvals were fixed within days ([#4665](https://github.com/opentargets/issues/issues/4665), [#4573](https://github.com/opentargets/issues/issues/4573)).
10. Nothing in the tracker mentions Moonlight or our threads (searches below). The Platform asks for data reports on the forum, not on GitHub ([docs front page](https://platform-docs.opentargets.org/)).

## 2. Part 1 tables

Columns: issue | opened by, date | last activity | status, milestone | what changes | Moonlight dependency | type | what Moonlight should do | how sure.
"Activity" is the issue's `updated_at` date. Comments could not be read (see section 5).

### 2a. Immediate: could land in 26.12 or before March 2027

| Issue | Opened | Last activity | Status | What changes | Dependency | Type | Do | Sure |
|---|---|---|---|---|---|---|---|---|
| [#4662](https://github.com/opentargets/issues/issues/4662) Drug maximumClinicalStage reaches APPROVAL from TTD-only approvals and flagged Phase 4 trials | d0choa, 2026-11-09 | 2026-11-13 | closed (completed), no milestone | Medicines approved only through TTD or a flagged Phase 4 trial lose `APPROVAL`. | `maximumClinicalStage`, `maxClinicalStage`, TTD reports | Both | Use the new data. Rerun the 124-disease study on 26.12. Check that hand lists (`approvals.json`, `confirmed.json`) still match. | Stated: fix listed in run [#4690](https://github.com/opentargets/issues/issues/4690) as TTD curation; [t/2105](https://community.opentargets.org/t/2105) says "For the next release we reviewed every TTD approval…" |
| [#4682](https://github.com/opentargets/issues/issues/4682) ATC references set clinicalStage = APPROVAL regardless of the ChEMBL phase | d0choa, 2026-11-12 | 2026-11-12 | closed (completed) | An ATC code alone no longer makes a medicine approved. 173 drugs were approved only through ATC. | `clinicalStage`, source `ATC` | Both | Build a fallback: some medicines approved only in parts of Europe will fall to a lower stage. The issue names alverine as an example. Use the hand list of missing approvals for these. | Stated: [pipeline#322](https://github.com/opentargets/pipeline/pull/322) merged 2026-11-12; [t/2105](https://community.opentargets.org/t/2105) |
| [#4684](https://github.com/opentargets/issues/issues/4684) Drug maximumClinicalStage is not rolled up from salts and forms to the parent molecule | d0choa, 2026-11-14 | 2026-11-14 | closed (completed) | A parent medicine now takes the best stage of its salts and forms. Indications are not rolled up. | `maximumClinicalStage`, `parentMolecule`, `childMolecules` | Both | Watch. Moonlight already does this itself; check its salt code still agrees, and that it does not count twice. | Stated: [#4690](https://github.com/opentargets/issues/issues/4690) lists pipeline#336; [#4702](https://github.com/opentargets/issues/issues/4702) says "this change does not roll up indications" |
| [#4665](https://github.com/opentargets/issues/issues/4665) Drug indications reach maxClinicalStage = APPROVAL on SPL Section 1 Limitations of Use… | steph4n-gh (outside user, inference), 2026-11-09 | 2026-11-13 | closed (completed) | Disease links that the label excludes are removed (DailyMed, EMA). | `maxClinicalStage`, sources `DailyMed`, `EMA Human Drugs` | Both | Use the new data. Compare with our label audit; some of our "partly supports" cards may change. | Stated: fixed by [curation#56](https://github.com/opentargets/curation/pull/56), [#57](https://github.com/opentargets/curation/pull/57), [#58](https://github.com/opentargets/curation/pull/58) (all merged 13–14 Nov 2026) |
| [#4688](https://github.com/opentargets/issues/issues/4688) ClinicalTrials.gov drug–disease evidence links drugs to diseases they aren't tested for | d0choa, 2026-11-16 | 2026-11-16 | closed (completed) | Trial links are rebuilt so that only the tested drug is linked to the disease. About a quarter were wrong. | The trial list Moonlight matches to ClinicalTrials.gov; "Being studied" box | Both | Use the new data. Expect fewer "Already being studied" cards. Rerun the trial match tests on 26.12 data. | Stated: [#4690](https://github.com/opentargets/issues/issues/4690) lists "AACT trial extraction with tested drug–indication links" |
| [#4687](https://github.com/opentargets/issues/issues/4687) Observational studies from ClinicalTrials.gov are used as clinical precedence evidence and indications | d0choa, 2026-11-15 | 2026-11-15 | closed (completed) | Observational studies are flagged and left out of indications. | Trial list; `indications` | Opportunity | Use the new data. | Stated: [#4690](https://github.com/opentargets/issues/issues/4690) |
| [#4512](https://github.com/opentargets/issues/issues/4512) List of breaking changes from the API rewrite | jdhayhurst, 2026-08-27 | 2026-09-29 | open, milestone "26.06 release" (out of date, inference) | `indications` and `drugAndClinicalCandidates` now return an Error when not found, instead of nothing. Also renames `ClinRepDrugListItem` → `ClinicalReportDrugListItem`. | `indications`, disease `drugAndClinicalCandidates` | Threat | Build a fallback: today `_ask` in `moonlight/fetch.py` stops on any `errors`. Test the queries against the staging API before 26.12 goes live. | Stated |
| [#4355](https://github.com/opentargets/issues/issues/4355) New API (Rust rewrite) | buniello, 2026-04-14 | 2026-10-20 | open, milestone "26.12 release" | The whole API is replaced by a new one written in Rust. | Every query | Threat | Run all six Moonlight queries against `https://api.staging.platform.opentargets.xyz/api/v4/graphql` now and save the answers as fixtures. | Stated: milestone; [#4596](https://github.com/opentargets/issues/issues/4596) says "Frontend migration … for the 26.12 release" |
| [#4612](https://github.com/opentargets/issues/issues/4612) API rewrite release checklist | jdhayhurst, 2026-10-27 | 2026-11-27 | open | Rollout steps still open: staging period, then production. Adds query "complexity and depth limits". | Every query, especially the batched `Drugs` query in `fetch.py` | Threat | Watch. The checklist warns that limits must not reject "normal pages"; Moonlight's batched query could be refused (inference). | Stated (checklist); limit risk is inference |
| [#4764](https://github.com/opentargets/issues/issues/4764) API: clinicalReport returns "disease not found" error instead of null | d0choa, 2026-11-27 | 2026-11-27 | open | On the new API, a disease that cannot be resolved gives an error, not `null`. | `indications { rows { disease { id } } }` (inference: same pattern may apply) | Threat | Build a fallback: accept partial data when `errors` mention "not found". Possible short comment (see e). | Bug stated; effect on Moonlight is inference |
| [#4697](https://github.com/opentargets/issues/issues/4697) API: aliased `interactions` fields on one target return empty or wrong results on the new API | IViol, 2026-11-21 | 2026-11-27 | open | Repeated aliased fields can return wrong data on the new API. | Batched `Drugs` query uses aliases (`id0: drug(chemblId: …)`) | Threat | Test the batched query on staging. The issue says aliasing other fields "works as expected", so the risk is low (inference). | Stated for `interactions` only |
| [#4671](https://github.com/opentargets/issues/issues/4671) API: schema changes for 26.12 | jdhayhurst, 2026-11-10 | 2026-11-16 | open | Lists all dataset changes in 26.12. Drug side: new `curation` column on mechanisms, new `targetType` value `other`, new `chembl_bioactivity`, `pharmacovigilance` replaces the openFDA dataset. | `mechanismsOfAction` | Both | Watch. Nothing Moonlight reads is renamed in this list. | Stated |
| [#4660](https://github.com/opentargets/issues/issues/4660) Infer drug mechanisms of action electronically to cover clinical candidates | d0choa, 2026-11-07 | 2026-11-26 | closed (completed) | New mechanisms of action inferred from trial text, marked in `curation`. Release rule excludes approved drugs. | `mechanismsOfAction` (`actionType`, `targets`) | Both | Watch. Moonlight only uses approved medicines, so it should see few of these. If any appear, show their source honestly. | Stated; effect on Moonlight is inference |
| [#4762](https://github.com/opentargets/issues/issues/4762) Remove comments from GraphQL queries before release | d0choa, 2026-11-27 | 2026-11-27 | open, "26.12 release" | Web page only. | None | – | Nothing. | Stated |
| [#4445](https://github.com/opentargets/issues/issues/4445) Remove deprecated `expressions` API field | d0choa, 2026-06-26 | closed 2026-09-21 | closed | Shows that deprecated fields are removed, not kept. | None directly | Threat (pattern) | Watch for any field Moonlight reads being marked deprecated. | Stated |
| [#4535](https://github.com/opentargets/issues/issues/4535) Mechanism of action references are pooled across every drug sharing a mechanism | d0choa, 2026-09-17 | closed 2026-09-17 | closed | MoA references were mixed between drugs in 26.09 candidates; fixed. | `mechanismsOfAction` | Threat (past) | Nothing; Moonlight does not read MoA references. | Stated |

### 2b. Medium: 2027

| Issue | Opened | Last activity | Status | What changes | Dependency | Type | Do | Sure |
|---|---|---|---|---|---|---|---|---|
| [#4522](https://github.com/opentargets/issues/issues/4522) Phase out `drug_warning` in favour of clinical_report safety reports | ireneisdoomed, 2026-09-03 | 2026-09-03 | open, no milestone, assigned DSuveges | The `drug_warning` dataset goes. Withdrawals become `SAFETY` reports with `clinicalStage = "WITHDRAWAL"`. Whether `drugWarnings` stays is undecided. | `drugWarnings { warningType }` on drug, parent and child | Threat | Build a fallback now: read withdrawals from `SAFETY` reports too, and keep `withdrawals.json`. Comment (see e). | Stated: task "Decide whether we want to keep the `drugWarnings` endpoint…". No date given. Timing is inference. |
| [#4666](https://github.com/opentargets/issues/issues/4666) Post-2012 FDA withdrawals missing drugWarnings Withdrawn entries & multi-jurisdiction / per-indication status | steph4n-gh (outside, inference), 2026-11-09 | 2026-11-12 | open, assigned d0choa | Asks for FDA withdrawals since 2012, and approval and withdrawal dates per country and per disease. | `drugWarnings`, `maxClinicalStage` | Both | Comment (see e). Moonlight's `withdrawals.json` holds hand-checked rows that could help. | Stated: staff wrote "Withdrawals since 2012, and per-indication withdrawals, are still missing" ([t/2106](https://community.opentargets.org/t/2106)). No date given. |
| [#4579](https://github.com/opentargets/issues/issues/4579) Approved indications derived from multi-drug labels and abbreviations | quimqu (outside, inference), 2026-10-12 | 2026-10-13 | open, assigned vivienho | Asks to stop false approvals from labels that name several drugs, and from short abbreviations such as "ad". | `maxClinicalStage`; sources `FDA`, `PMDA` | Both | Comment (see e): Moonlight's audit has more cases of the same kind. | Stated (report); fix status unclear |
| [#4547](https://github.com/opentargets/issues/issues/4547) Drug Warnings contain links to obsolete EFO ids | inessmit, 2025-09-25 | 2026-11-27 | open, unassigned | Warning disease ids are out of date. Linked to #4522. | `drugWarnings` (Moonlight reads only `warningType`) | Threat (low) | Watch. | Stated |
| [#4492](https://github.com/opentargets/issues/issues/4492) List of API model problems and improvements | javfg, 2026-08-18 | 2026-10-29 | open | Proposes renaming disease synonym `relation` values (`hasExactSynonym` etc.) to an enum `EXACT`, `RELATED`… | `synonyms { relation terms }` in search and disease queries (not in the brief's list, but `fetch.py` reads it) | Threat | Build a fallback: accept both spellings of the exact-synonym value. | Stated as a proposal ("we should look into them and evaluate"). Timing unclear. |
| [#4273](https://github.com/opentargets/issues/issues/4273) Consolidate disease schema | DSuveges, 2026-01-28 | 2026-11-02 | open | Flattens disease synonyms. "API (?)" is listed as impacted. | `synonyms` | Threat | Watch. | Stated that API impact is unsure ("API (?)") |
| [#4581](https://github.com/opentargets/issues/issues/4581) Make clinical indication and clinical target views rather than outputs | Tobi1kenobi, 2026-10-14 | 2026-10-14 | open, unassigned | Download datasets change shape. API effect unclear. | `indications` (downloads only, inference) | – | Watch. | Stated (proposal) |
| [#4233](https://github.com/opentargets/issues/issues/4233) Add data revision mechanics | javfg, 2026-01-12 | 2026-09-29 | open, milestone "26.03 release" (out of date, inference) | Hotfix releases would get numbers like `25.12.1`. | `meta { dataVersion }`, which Moonlight reads | Both | Watch. Moonlight should record the revision once it exists. | Stated (scoping) |
| [#4381](https://github.com/opentargets/issues/issues/4381) Inconsistent error responses from GraphQL API | kpto, 2026-04-28 | 2026-11-27 | open, unassigned | Asks for JSON errors in every case. | How `fetch.py` handles errors | Both | Watch. | Stated |
| [#4544](https://github.com/opentargets/issues/issues/4544) Measure confidence of trial LLM extractions | ireneisdoomed, 2026-09-24 | 2026-10-26 | open | Checks the AI that reads trials for drift. | Trial list | Opportunity | Our trial-match fixtures could serve as a check set (inference). | Stated |
| [#4606](https://github.com/opentargets/issues/issues/4606) Make documentation clearer where and how AI is used | emcdonagh-OT, 2026-10-22 | 2026-10-22 | open; on the 26.12 docs list [#4702](https://github.com/opentargets/issues/issues/4702) | Docs will say which data came from AI. | Source and evidence lines Moonlight shows | Opportunity | Use the new data: show it on cards if it reaches the API. | Stated |
| [#4553](https://github.com/opentargets/issues/issues/4553), [#3851](https://github.com/opentargets/issues/issues/3851), [#4528](https://github.com/opentargets/issues/issues/4528) | various | 2025–2026 | open | Smaller items: OTAR ids; tracking one trial through ChEMBL; showing the synonym that matched a search. | #4528 touches search (`translate.py`) | Opportunity (small) | Nothing now. | Stated |

### 2c. Long: later, or direction only

| Issue | Opened | Last activity | Status | What changes | Dependency | Type | Do | Sure |
|---|---|---|---|---|---|---|---|---|
| [#4676](https://github.com/opentargets/issues/issues/4676) Bioactivity sections on the target, drug and disease pages | polrus, 2026-11-11 | 2026-11-11 | open, draft | Adds ChEMBL potency data. The data set already exists in 26.12 ([#4671](https://github.com/opentargets/issues/issues/4671)). | New data beside `mechanismsOfAction` | Opportunity | Watch. A future ticket for Kashish could show it, but it is not a protein–disease link. | Stated (draft) |
| [#3457](https://github.com/opentargets/issues/issues/3457) Consider downweighting evidence from inherited terms in target prioritisation | Tobi1kenobi, 2024-09-12 | 2026-08-28 | open, milestone "26.06 release" | Scores from narrower diseases may count less. [#4612](https://github.com/opentargets/issues/issues/4612) says the new API can "expose the indirect weighting". | Association scores (top 25 proteins) | Both | Watch. The top 25 could change if the default changes. | Stated; default change is unclear |
| [#2841](https://github.com/opentargets/issues/issues/2841) Unexpected behaviour for the `enable indirect` API endpoint | buniello, 2023-01-19 | 2026-08-28 | open | Indirect association bug. | Association scores | Threat (low) | Nothing: Moonlight does not use `enableIndirect` (inference from `fetch.py`). | Stated |
| [#4554](https://github.com/opentargets/issues/issues/4554) Explore migrating from GitHub to Codeberg | javfg, 2026-09-29 | 2026-10-06 | open | The tracker might move. | Where Moonlight watches and contributes | Threat (low) | Watch. | Stated (exploratory) |
| [#4282](https://github.com/opentargets/issues/issues/4282) ChEMBL references to molecular structures | d0choa, 2026-02-05 | 2026-10-30 | open | Links medicines to protein structures. | None now | Opportunity (low) | Nothing. | Stated |
| [#3887](https://github.com/opentargets/issues/issues/3887) Link relevant traits to drugs and vice versa | emcdonagh-OT, 2025-04-29 | 2026-10-12 | open | "Response to drug" traits linked to drug pages. | Disease search (`translate.py`) | Opportunity (low) | Nothing. | Stated |
| [#4016](https://github.com/opentargets/issues/issues/4016), [#4252](https://github.com/opentargets/issues/issues/4252), [#4255](https://github.com/opentargets/issues/issues/4255), [#4013](https://github.com/opentargets/issues/issues/4013) | kpto (outside, inference), 2025–2026 | 2025–2026 | open | Asks for clearer dataset descriptions, example records and enum meanings, aimed at AI use. | Field meanings Moonlight relies on | Opportunity | Moonlight's `docs/schema-notes.md` could be offered as worked examples (inference). | Stated |

Issues dropped as not touching Moonlight: the genetics, fine-mapping, GWAS, L2G, expression, web page bug and infrastructure issues (most of the 279 open issues; full list of titles read is in section 5).

## 3. Answers a to f

### a. API fields Moonlight reads that are at risk

Fields read by `moonlight/fetch.py` (checked in the file): `search`, disease `synonyms { relation terms }`, `parents`, `children`, `therapeuticAreas`, `associatedTargets` (`score`, `datatypeScores`), target `functionDescriptions`, `drugAndClinicalCandidates` (target and disease), drug `maximumClinicalStage`, `drugWarnings { warningType }`, `parentMolecule`, `childMolecules`, `mechanismsOfAction { rows { actionType targets } }`, `indications { rows { maxClinicalStage disease } }`, `clinicalReports { url clinicalStage source }`, `meta { dataVersion }`. `fetch.py` does not ask for clinical report `type` (inference from reading the queries), although the brief lists it.

| Field | Risk | By when | Link |
|---|---|---|---|
| `drugWarnings { warningType }` | May be dropped, or rebuilt on `SAFETY` clinical reports | Undecided; no date | [#4522](https://github.com/opentargets/issues/issues/4522) |
| `indications`, `drugAndClinicalCandidates` | Not removed, but return an Error when not found on the new API | 26.12 (new API) | [#4512](https://github.com/opentargets/issues/issues/4512), [#4355](https://github.com/opentargets/issues/issues/4355) |
| `indications.rows.disease` | May give "disease not found" errors (inference from the same pattern) | 26.12 | [#4764](https://github.com/opentargets/issues/issues/4764) |
| `synonyms.relation` values | Proposed rename to an enum | Unclear | [#4492](https://github.com/opentargets/issues/issues/4492), [#4273](https://github.com/opentargets/issues/issues/4273) |
| Any batched or aliased query | New "complexity and depth limits"; alias bug on one field | 26.12 | [#4612](https://github.com/opentargets/issues/issues/4612), [#4697](https://github.com/opentargets/issues/issues/4697) |
| `maximumClinicalStage`, `maxClinicalStage`, `clinicalStage` | Not renamed. Values change: fewer `APPROVAL` (TTD, ATC), parent takes salt's stage | 26.12 | [#4662](https://github.com/opentargets/issues/issues/4662), [#4682](https://github.com/opentargets/issues/issues/4682), [#4684](https://github.com/opentargets/issues/issues/4684) |
| `source` values | No rename seen. Drugs@FDA approvals are added to `clinical_report` | 26.12 | [#4690](https://github.com/opentargets/issues/issues/4690) |

No issue found that renames `parentMolecule`, `childMolecules`, `mechanismsOfAction`, `functionDescriptions` or `associatedTargets`. Searches for `parentMolecule`, `childMolecules` and `deprecat` in closed issues returned 0 (section 5).

### b. New data coming

- **More regulators:** no new regulator is planned in any issue found. PMDA was added in early 2026 ([#4188](https://github.com/opentargets/issues/issues/4188)), and its source file was refreshed for 26.12: "It has 1,325 approvals, up from 1,263" ([#4645](https://github.com/opentargets/issues/issues/4645)). Drugs@FDA is added to `clinical_report` in 26.12 ([#4690](https://github.com/opentargets/issues/issues/4690)). Staff wrote "until we add more regulators" but named none ([t/2106](https://community.opentargets.org/t/2106)).
- **Approval dates:** done for some records. PMDA and EMA approvals "now carry the approval year (~9% of approval records)" ([release notes 26.09](https://platform-docs.opentargets.org/release-notes)). The `year` field covers about 80% of clinical reports overall ([#4521](https://github.com/opentargets/issues/issues/4521)).
- **Withdrawal details:** asked for, not built. Per-country and per-disease withdrawal dates ([#4666](https://github.com/opentargets/issues/issues/4666)). `SAFETY` reports already carry `countries` and `year` ([#4522](https://github.com/opentargets/issues/issues/4522)).
- **Trial status:** trial sponsor was added ([#4442](https://github.com/opentargets/issues/issues/4442)); trial links rebuilt in 26.12 ([#4688](https://github.com/opentargets/issues/issues/4688)). No issue on recruiting status was found.
- **Label text:** Open Targets now reads DailyMed "Indications and Usage" sections itself, to remove wrong links ([curation#56](https://github.com/opentargets/curation/pull/56), [#58](https://github.com/opentargets/curation/pull/58)). No issue proposes publishing label text in the API.

### c. Do outside users file issues, and are they answered?

Yes. Whether someone is "outside" is our inference: they are not among the people assigned to tracker issues, and their account shows `author_association` "NONE".
1. [#4573](https://github.com/opentargets/issues/issues/4573), quimqu: multiple sclerosis merged into a measurement term. Assigned to d0choa, 5 comments, closed as completed on 2026-11-02.
2. [#4665](https://github.com/opentargets/issues/issues/4665), steph4n-gh: label limitations giving false approvals. 5 comments, closed as completed on 2026-11-13, fixed by curation#56–58.
3. [#4497](https://github.com/opentargets/issues/issues/4497), madaraviv: gene burden evidence silently dropped. Assigned to remo87, 3 comments, closed as completed on 2026-09-16.
Also: [#4604](https://github.com/opentargets/issues/issues/4604) (Shwetagulia, labelled "Community", closed 2026-11-02), [#4559](https://github.com/opentargets/issues/issues/4559) (closed the next day). Some outside reports stay open, for example [#4579](https://github.com/opentargets/issues/issues/4579) and [#4550](https://github.com/opentargets/issues/issues/4550).

### d. Issue template and contribution rules

The tracker has two templates (found by code search: `.github/ISSUE_TEMPLATE/bug_report.md` and `standard-issue-template.md` in [opentargets/issues](https://github.com/opentargets/issues)). Only parts could be read:
- Bug report: "about: Create a report to help us improve". Headings: "**Describe the bug** A clear and concise description of what the bug is.", "**Expected behaviour** A clear and concise description of what you expected to happen.", "**To Reproduce** Steps to reproduce the behaviour:". Filed bugs also show "Observed behaviour" and "Additional context" (e.g. [#4579](https://github.com/opentargets/issues/issues/4579)).
- Standard issue: "As a **[user|developer|etc]** I want **<describe feature>** because **<reason>**", then "## Background". Filed issues also show "## Tasks" and "## Acceptance tests" (e.g. [#4521](https://github.com/opentargets/issues/issues/4521)).
- Where to report: the Platform docs say "to report bugs, data issues, or submit a feature request, please post on the Open Targets Community", and "If the request you would like to make has already been posted, please like the post" ([platform-docs](https://platform-docs.opentargets.org/)). The forum has a "Community Feedback" category: "Report bugs and data issues related to either the Open Targets Platform or Open Targets Genetics", with a "Data issue" sub-category ([community.opentargets.org](https://community.opentargets.org/)).
- Code: [platform-webapp CONTRIBUTING.md](https://github.com/opentargets/platform-webapp/blob/main/CONTRIBUTING.md): "Open Targets follows the usual open-source project conventions for external contributions." Steps quoted: "Find an issue you are interested in addressing. Consider posting in the issue to inform us about your work."; "Fork the relevant repository…"; "open a pull request (PR) when you are done. Follow the PR template…"; "Wait for the pull request to be reviewed by a maintainer." Other files exist in [gentropy](https://github.com/opentargets/gentropy/blob/main/docs/development/contributing.md) and [otai](https://github.com/opentargets/otai/blob/main/CONTRIBUTING.md) (not read in full).

### e. Five issues where a short Moonlight comment would be welcome (no drafts)

1. [#4522](https://github.com/opentargets/issues/issues/4522): the `drugWarnings` decision is open. Moonlight is an outside user that depends on `warningType`; one line saying so tells them the field has users.
2. [#4666](https://github.com/opentargets/issues/issues/4666): staff named this issue in [t/2106](https://community.opentargets.org/t/2106) as the place for missing withdrawals. Moonlight's hand-checked `withdrawals.json` rows are direct examples.
3. [#4579](https://github.com/opentargets/issues/issues/4579): same problem type (multi-drug labels, abbreviations) as the cases in our audit, and still open.
4. [#4764](https://github.com/opentargets/issues/issues/4764): the issue says "every client of this field is affected". A note that an outside client uses `indications.rows.disease` adds evidence (only after we test it on staging).
5. [#4512](https://github.com/opentargets/issues/issues/4512): a list of breaking changes, unassigned. If our staging test finds a difference not on the list, adding it is useful.

### f. Mentions of Moonlight, our threads or our records

None found. Searches for `Moonlight`, `"t/2105"`, `"t/2106"` and `community.opentargets.org/t/2105` returned 0 issues. The issues our threads led to are linked from the forum, not the other way: [t/2105](https://community.opentargets.org/t/2105) cites issues #4662 and #4682, curation#54 and #55, pipeline#320 and #322; [t/2106](https://community.opentargets.org/t/2106) cites #4666. Those issues do not name us; #4662 says it was found by "A hand-check of approved drugs for #4660". [#4579](https://github.com/opentargets/issues/issues/4579) is from someone "building a drug-repurposing tool"; it is not Moonlight (inference: different account, filed 12 Oct, before our threads).

## 4. Answers g to n

### g. Unowned work

Rule used: open, no assignee, opened before 29 Aug 2026, about data quality, clinical stage, approvals, indications, withdrawals, salt forms or drug names.
- **Strict result: none.** The 15 old unassigned issues are about the API, genetics, docs and infrastructure.
- Closest matches (they break one rule, so listed separately):
  - [#4512](https://github.com/opentargets/issues/issues/4512) List of breaking changes (API, unassigned, 3 months old). Outside help: test Moonlight's queries on staging and report differences.
  - [#4381](https://github.com/opentargets/issues/issues/4381) Inconsistent error responses (API, unassigned, 7 months). Outside help: a table of the errors an outside client sees.
  - [#4547](https://github.com/opentargets/issues/issues/4547) Drug Warnings with obsolete disease ids (unassigned, but 2 months old). Outside help: a list of affected warnings.
  - [#4581](https://github.com/opentargets/issues/issues/4581) Clinical indication as views (unassigned, 1.5 months). Outside help: unclear.
- Not an issue, but unowned in practice: the 26.12 curation rows were made by an AI judge, and "none of the rows is manually reviewed" ([curation#55](https://github.com/opentargets/curation/pull/55); also [#54](https://github.com/opentargets/curation/pull/54), [#56](https://github.com/opentargets/curation/pull/56), [#57](https://github.com/opentargets/curation/pull/57), [#58](https://github.com/opentargets/curation/pull/58)). An outside team could hand-check a sample against official labels (inference).

### h. Open code: repos that accept outside pull requests

Method: GitHub search of merged pull requests in `opentargets` repos. "Outside" means the author is not an org member and not seen as staff in the tracker (inference).
- [platform-webapp](https://github.com/opentargets/platform-webapp): has CONTRIBUTING.md inviting outside work. Merged examples: [#764](https://github.com/opentargets/platform-webapp/pull/764), [#913](https://github.com/opentargets/platform-webapp/pull/913) and [#946](https://github.com/opentargets/platform-webapp/pull/946) by raskolnikov-rodion (moving components to TypeScript, 2025–2026); [#1139](https://github.com/opentargets/platform-webapp/pull/1139) by RobinM-code (Docker base image, 2026-11-19). Kind accepted: small code clean-ups.
- [gentropy](https://github.com/opentargets/gentropy): [#1020](https://github.com/opentargets/gentropy/pull/1020) and [#1023](https://github.com/opentargets/gentropy/pull/1023) by ffrnz (bug fix, smaller Docker image, 2025); [#1072](https://github.com/opentargets/gentropy/pull/1072) by Germline-Methods (compatibility changes, 2025-07-30).
- [platform-api](https://github.com/opentargets/platform-api) (old API): [#331](https://github.com/opentargets/platform-api/pull/331), [#343](https://github.com/opentargets/platform-api/pull/343) by RobinM-code (build settings).
- [curation](https://github.com/opentargets/curation), where the drug data fixes live: all 59 pull requests are by staff. No outside pull request has been merged there.
- [pipeline](https://github.com/opentargets/pipeline), [OnToma](https://github.com/opentargets/OnToma), [platform-api-nextgen](https://github.com/opentargets/platform-api-nextgen): no outside merged pull requests found in 2025–2026.

### i. Missing regulators

- Issues found about a regulator outside the US and EU: only PMDA. [#4188](https://github.com/opentargets/issues/issues/4188) "Parse approvals from the Japanese regulatory agency (PMDA)" (closed 2026-01-09, done). [#4645](https://github.com/opentargets/issues/issues/4645) refreshed it for 26.12. [#4579](https://github.com/opentargets/issues/issues/4579) reports PMDA abbreviation errors ("ad" read as Alzheimer disease).
- Searches for `regulator` (3 closed hits, none about a new agency), `Japan`, `"regulatory agencies"`, and titles containing "regulator" found no issue for Health Canada, TGA, MHRA, Swissmedic, NMPA, CDSCO or any other agency.
- Is anyone building one? No issue says so. Staff wrote only "until we add more regulators" ([t/2106](https://community.opentargets.org/t/2106)).
- Could Moonlight offer its 54 PMDA records? Possibly. The fixtures show every PMDA report links to one general list page (`fixtures/approval_proof/README.md`: all 52 PMDA reports have the same `url`). Moonlight's 54 hand links point to each medicine's own PMDA summary. That fills a gap Open Targets has not raised (inference). The route would be the forum "Data issue" category, since [curation](https://github.com/opentargets/curation) has taken no outside pull requests.

### j. Release checks

- Inside checks exist: every release has tracked pipeline runs with counts ([#4690](https://github.com/opentargets/issues/issues/4690), [#4648](https://github.com/opentargets/issues/issues/4648)), an "L2G health check per release" ([#4703](https://github.com/opentargets/issues/issues/4703)), and end-to-end web tests ([#4710](https://github.com/opentargets/issues/issues/4710)). The 26.12 drug corrections were checked with an AI judge and small control sets ([curation#54](https://github.com/opentargets/curation/pull/54)).
- Outside checks: none found in the tracker. Outside reports arrive after a release (e.g. [#4573](https://github.com/opentargets/issues/issues/4573) on 26.09).
- Could Moonlight's 124-disease study, rerun on each release, fill that gap? It fits (inference). It checks approval proof per disease, it is reproducible from saved fixtures, and staff invited a rerun: "26.12 … should help you revise your assessment with the latest data" ([t/2106](https://community.opentargets.org/t/2106)). A run against the staging API before release would be earlier still ([#4596](https://github.com/opentargets/issues/issues/4596) names the staging address).

### k. Named credit

| Kind | Real example | Link |
|---|---|---|
| Release notes | None that names a person. Closest: 24.06, "removing categorical burden tests from Genebass data based on community feedback". | [release notes](https://platform-docs.opentargets.org/release-notes) |
| Blog case study | Yes. "Case study: an Open Targets Platform MCP server" (July 2025), about an outside engineer who shared a tool on the forum. Same series: gget, otargen (seen in search results only). | [MCP case study](https://blog.opentargets.org/case-study-mcp-server/), [case studies tag](https://blog.opentargets.org/tag/case-studies/) |
| Acknowledgements | Yes, but not by name: "The authors would like to thank the Platform users, data providers and open-source contributors to the codebase." (NAR 2025) | [NAR 2025 paper](https://academic.oup.com/nar/article/53/D1/D1467/7917353) |
| Co-authorship | None found for outside contributors. | – |
| Community badges | Standard forum badges only: "Open Targets staff" (25 holders), Solved! (21), Thank You (5), Appreciated (6), Champion (0)… None is for data or code contributions. | [badges.json](https://community.opentargets.org/badges.json) |

Also asked in our own thread: whether the 26.12 notes could link the thread or our audit (DOI 10.5281/zenodo.24549100). No staff answer yet ([t/2106](https://community.opentargets.org/t/2106)).

### l. Roles

- **Champion or ambassador programme:** none found for Open Targets.
- **Outside curator role:** none found. Every [curation](https://github.com/opentargets/curation) pull request is by staff.
- **Scientific Advisory Board:** exists: "an external group of respected scientists from academia and industry that review the Open Targets research programme". The page names no members and gives no way to join ([opentargets.org/people](https://www.opentargets.org/people)).
- **Research programme:** for partners only: "Senior scientists at the academic institutes and industry partners submit project ideas" ([blog](https://blog.opentargets.org/how-open-targets-bridges-academia-and-pharma/)).
- **Hackathon:** Open Targets held one on 21–22 Oct 2025, but its page now returns 404, so the rules are unconfirmed (https://www.opentargets.org/hackathon). The forum has an empty "Hackathon" category ([forum](https://community.opentargets.org/)). BioHackathon Europe 2026 lists no Open Targets project ([projects](https://biohackathon-europe.org/projects/2026)).
- **Internships:** EMBL undergraduate interns contact a group leader directly. "Payment therefore remains at the discretion of the Group Leader." Applicants need "contact details of a faculty member of your home university" ([EMBL](https://www.embl.org/about/info/undergraduates/how-to-apply/)). EMBL-EBI's own pages returned errors (unconfirmed).
- **Google Summer of Code:** EMBL-EBI has been a mentoring organisation ([2022 list post](https://lists.ensembl.org/pipermail/dev_ensembl.org/2022-March/008926.html)). No Open Targets project was found. Contributors must be "18+ years old at registration" and "a student or an open source beginner" ([GSoC FAQ](https://developers.google.com/open-source/gsoc/faq)).
- **Student programme for children:** none found.

### m. Grants

Every scheme found needs an adult or a legal body as the applicant. Two state an age minimum of 18 (GSoC, GitHub Secure Open Source Fund). No scheme states that a support letter from an upstream project is required or helps.

| Funder | Link | Who may apply; India? | Amount | Deadline | Support letter | Status |
|---|---|---|---|---|---|---|
| CZI Essential Open Source Software | [CZI EOSS](https://chanzuckerberg.com/rfa/essential-open-source-software-for-science/) | Organisations only ("Grants are not permitted to individuals") | Cycle 6: $50k–$200k a year | "This RFA closed on October 17, 2023". No later cycle | Not mentioned | Confirmed closed |
| Open Source for Science Fund, life sciences call | [announcement](https://www.renaissancephilanthropy.org/insights/open-source-for-science-fund-launches) | "software project contributors and maintainers"; countries not stated | Track 1 up to $250k; Track 2 up to $1M | LOIs "beginning May 11, 2026"; next round unclear | Not stated | Partly confirmed |
| NumFOCUS Small Development Grants | [NumFOCUS](https://numfocus.org/programs/small-development-grants) | Only "NumFOCUS Fiscally Sponsored or Affiliated" projects | Up to $10,000 | 2026 dates unclear | Not stated | Confirmed; needs affiliation first |
| Wellcome Discovery Awards | [Wellcome](https://wellcome.org/research-funding/schemes/wellcome-discovery-awards) | Established researchers at a host organisation; India unconfirmed | Average £3.5M | Unclear (page conflicts) | Not stated | Not realistic for a small team |
| Wellcome / DBT India Alliance | [indiaalliance.org](https://www.indiaalliance.org/) | Researchers at Indian institutions (unconfirmed: site did not load) | Unclear | Unclear | Unclear | Unconfirmed |
| NLnet (NGI Zero and others) | [eligibility](https://nlnet.nl/commonsfund/eligibility/), [propose](https://nlnet.nl/propose/) | Should "(mostly) be from Horizon Europe-eligible countries"; others need "a clear European dimension" | €5,000–€50,000 first grant | 3 Jan 2027, 12:00 CET | Not stated | Confirmed rules; India likely not eligible (inference) |
| Sovereign Tech Fund | [fund](https://www.sovereign.tech/programs/fund), [FAQ](https://www.sovereign.tech/faq) | Worldwide; not for "user-facing applications" | Minimum €50,000 project | Not stated | Not stated | Confirmed; poor fit |
| Mozilla Open Source Support | [MOSS](https://www.mozilla.org/moss) | – | – | "on indefinite hiatus" | – | Confirmed closed |
| GitHub Secure Open Source Fund | [GitHub](https://github.com/open-source/github-secure-open-source-fund) | Maintainers, 18+; India not checked | $10,000 + Azure credits | Rolling | Not stated | Confirmed |
| Google Summer of Code | [FAQ](https://developers.google.com/open-source/gsoc/faq), [stipends](https://developers.google.com/open-source/gsoc/help/student-stipends) | Contributors 18+, India eligible; mentoring orgs need "a solid community" | India stipend $750 / $1,500 / $3,000 | 2027 dates unclear | Not applicable | Confirmed |
| OBF Event Fellowship | [OBF](https://www.open-bio.org/event-awards/) | No age or country limit stated | Up to USD 1,500, after the event | Unclear (pages disagree) | Not stated | Confirmed |
| Code for Science & Society | [Event Fund](https://www.codeforsociety.org/eventfund), [Incubator](https://www.codeforsociety.org/incubator) | Not stated | Unclear | Unclear | Unclear | Unconfirmed |
| BIRAC BIG | [BIRAC](https://birac.nic.in/desc_new.php?id=275) | "supports young startups"; full rules in a PDF not read | INR 50 lakh over 18 months | Calls 1 Jan and 1 Jul | Unclear | Eligibility unconfirmed |
| ANRF AI for Science and Engineering | [ANRF](https://anrfonline.in/ANRF/aise_anrf) | PI with a post at an institution, PhD or MD; "startups … can not apply as lead" | Up to Rs 30 crore | Not stated | Not stated | Confirmed; not feasible |
| Open Targets / EMBL-EBI | [blog](https://blog.opentargets.org/how-open-targets-bridges-academia-and-pharma/) | Partners only | – | – | – | No outside call found |

Closest fits (inference): OBF Event Fellowship (small, open), and NumFOCUS after affiliation. The large funds want mature software with many users.

### n. The ladder (smallest first)

Each step leaves a public record of Moonlight doing something Open Targets needs. All are proposals for Kashish to decide; none has been done.

1. **Test the new API before it goes live (weeks, before 26.12 production).** Run Moonlight's six queries against the staging address in [#4596](https://github.com/opentargets/issues/issues/4596). If an answer differs from the old API and is not on the breaking-change list [#4512](https://github.com/opentargets/issues/issues/4512), report it with a minimal query, in the bug template's format (section d). Public record: one issue or comment with a reproduction. Draws on h and j.
2. **Rerun the 124-disease study and the label audit on 26.12, and post the result (by March 2027).** Post on the forum "Data issue" category, as staff invited ([t/2106](https://community.opentargets.org/t/2106)). Include a hand check of a sample of the AI-made curation rows that say "none of the rows is manually reviewed" ([curation#55](https://github.com/opentargets/curation/pull/55)). Public record: a forum post and a new Zenodo version. Draws on g, j and k.
3. **Offer a reader-checked list for missing regulators and withdrawals (2027).** Offer the 54 hand-linked PMDA summaries (each to its own page, where Open Targets links one general list) and the hand-checked withdrawal rows, as a file in the shape of the curation TSVs, on [#4666](https://github.com/opentargets/issues/issues/4666) or the forum. Public record: the first outside contribution to the drug curation, if accepted (none so far, see h). Draws on g, i and k.

## 5. What could not be read or checked

**How the tracker was read.** GitHub refused this session's API list and issue addresses for `opentargets/issues` (HTTP 403 from the session's GitHub policy), through `gh`, WebFetch and curl. GitHub search worked, so the tracker was read through search instead. This differs from the brief in two ways:
- Open issues were listed in pages of 100 from search, not 15 from the list address. GitHub said `incomplete_results: false` for each page, and the total matched (279).
- **Comments could not be read on any issue.** Search returns each issue's body and comment count, not the comments. Decisions made in comments (for example on #4662, 4 comments, and #4522) are missing. Fix status was taken from the issue state, linked pull requests and run notes ([#4690](https://github.com/opentargets/issues/issues/4690)).

**Counts.**
- Open issue list: 3 search pages (100 + 100 + 79) = **279 open issues; every title read**.
- Open issues read in full or in large part: **43** (4764, 4762, 4697, 4690, 4676, 4673, 4671, 4670, 4666, 4612, 4522, 4512, 4579, 4547, 4544, 4581, 4492, 4488, 4596, 4606, 4553, 4541, 4528, 4466, 4381, 4355, 4282, 4273, 4233, 3905, 3887, 3851, 3457, 2841, 4554, 4702, 4550, 4013, 4016, 4252, 4255, 4709, 4725). The longest bodies were cut after 1,800–5,000 characters: 4676, 4488, 4596, 3457, 2841, 4252, 4255, 4612.
- Closed-issue searches: **26** with the brief's words, limited to closed since 2026-05-29, plus **12** extra (`Moonlight`, `"t/2105"`, `"t/2106"`, `community.opentargets.org/t/2105`, `repurposing`, `deprecated`, `salt`, `withdrawal`, `4521`, `in:title regulator`, `Japan`, `"regulatory agencies"`) over all dates. **38 searches**, 220 distinct issues found, of which **125 were closed in the last 6 months**. All 125 titles were read.
- Closed issues read in full or in part: **30** (4662, 4682, 4684, 4645, 4688, 4687, 4665, 4521, 4448, 4444, 4286, 4604, 4573, 4559, 4497, 4477, 4535, 4530, 4635, 4487, 4447, 4446, 4445, 4442, 4460, 4478, 4660, 4268, 4267, 4188). Most were cut after 1,100–2,600 characters.
- Searches with 0 results: `drugWarnings`, `parentMolecule`, `childMolecules`, `deprecat`, `27.03`, and all four Moonlight and thread searches.
- Pull requests: 5 org-wide search pages (500 merged PRs, 7 Oct–28 Nov 2026) and per-repo searches for 9 repos (2025-01-01 to 2026-10-07). Curation PRs 54–58 read in part. 8 code searches for templates and contribution files (fragments only).

**Not read or not checked.**
- Comments on every issue (see above). Answers in c say "assigned" and "closed", not what staff wrote.
- Closed issues not matched by the 38 searches. The brief limited closed issues to the word searches.
- The issue templates and CONTRIBUTING files in full; only search fragments were seen.
- Whether the "outside" authors in c and h are really outside Open Targets. This is inference from `author_association` and from who is assigned issues.
- The 26.12 release notes (not published yet). The 26.09 notes were read in full only up to the 24.06 section; the rest came as a summary.
- In [t/2105](https://community.opentargets.org/t/2105), the first post's author was not visible in the fetched text.
- Funder pages that failed: ebi.ac.uk internships and GSoC pages (503), opentargets.org/hackathon (404), elixir-europe.org (403), indiaalliance.org (did not render), os4science.org (not reached), the BIRAC BIG rules PDF (not opened). Rows marked "unconfirmed" or "unclear" in m depend on these.
- Nothing was tested against the staging API. The threats in a are read from issues, not measured.
- Release dates: 26.12 has no published date. Staff wrote "26.12 will hopefully be public next week" on 26 Nov 2026 ([t/2106](https://community.opentargets.org/t/2106)). No date for #4522 or #4666 work was found.
