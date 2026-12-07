# OT2: the move to Open Targets 26.12

*Written by Claude Code for ticket OT2, 6 Dec 2026. Base: `main` at `f07ff48`. OT1's report (`docs/OT1_26_12_diff.md`) is the yardstick: every figure below that OT1 also gave is within 5% of it (most are exact), so nothing here stops for a question (ticket item 7).*

**What is in this PR, and what is not.** The code and committed files for the move. Nothing was uploaded, pinned to a bucket object, dispatched or put live. `moonlight/ot_pin.json` and `moonlight/trials_pin.json` still name 26.09's copy and the 3 Dec trials file, because a pin must name the bucket object a workflow run publishes (section 8).

## 1. The copy, built from 26.12 (item 1)

| Step | Command | Result |
|---|---|---|
| version | `build_ot_copy.py version --release 26.12 --work W` | `croissant.json version 26.12: matches` |
| download | `build_ot_copy.py download --release 26.12 --work W` | 9 datasets, every size and SHA-1 checked |
| build | `build_ot_copy.py build --release 26.12 --work W --out W/moonlight_ot.sqlite --memory 9GB` | `SQLite filled: disease 46288, drug 12430, indication 67972, moa 9941, top_target 468389, ...`; **175,321,088 bytes** in 98 s |
| check | `build_ot_copy.py check --release 26.12 --file W/moonlight_ot.sqlite ...` | **every gate passed**: 11 of 11 same top-25 set, 11 of 11 same order (9 of 11 exactly; the other two differ only inside tied scores), 273 of 275 scores within 0.0001, 11 of 11 medicine lists identical, 175,321,088 bytes |

`moa` now has NP1's column, `target_name` (the mechanism row's `targetName`, as the file gives it): 9,941 of 9,941 rows have it. NP1 has not merged and no NP1 branch exists, so there was nothing to rebase onto; the column is added here.

OT1 built 175,054,848 bytes with the same counts; the 266,240 extra bytes are the new column.

**The gates on 26.12.** The gates compared the copy with live answers saved from **26.09**, so a 26.12 copy could never pass (OT1's C1). Two changes, both in `scripts/build_ot_copy.py`:
- `cut-reference-live --release 26.12` cuts a new reference from the live 26.12 address for the same 11 diseases into `fixtures/ot_copy_p2/26.12/` (cut 6 Dec 2026). The new API orders a disease's medicine rows by the sort asked for, not by the copy's `clinical_indication` id, so this reference keeps rows by drug id and the gate compares both sides by drug id. Every row's own fields and its report order are still compared exactly. 26.09 keeps its own reference and its exact comparison.
- **For Kashish (OT1's C2):** `top25_order` now counts proteins with exactly equal live scores as one place. On 26.12, chronic myeloid leukemia and Cushing syndrome differ from live only inside ties (the copy breaks a tie by protein id, the API another way). The exact count is still written in the gate numbers (`top25_exactly_same_order`: 9). If you would rather keep the exact rule, the gate fails at 9 of 11 and needs 10.

**The P4 proof on 26.12.** `build_pages.py proof` on the 26.12 proof cut against live 26.12: 18 of 18 pages the same (cards, order, words, warnings, corrections). The live answers it read are saved in `tests/fixtures/pages_p4/live_answers_26_12.json.gz`.

## 2. Live calls (item 2)

Every live Open Targets call now goes to the pinned 26.12 address, `https://api.2612.platform.opentargets.org/graphql`: `moonlight/fetch.py` (`URL`), `scripts/build_names.py`, `scripts/probe_schema.py`, `scripts/pick_protein_shapes.py`. I chose the pinned address over `/graphql` (which follows each new release) so live answers stay on the same release as the copy; it serves exactly what `/graphql` serves today.
- `fetch.py` needed no other change: the old version question fails on the new API (HTTP 200 with an error), and the code's existing fallback asks the new one, so every query goes out in its new-API form (checked live: `revision: ""`, version 26.12).
- `probe_schema.py` asked fields 26.12 removed (the old version fields, `novelty`, and `ClinicalReport.type`); they are taken out, and its queries answer without errors on 26.12.
- `build_names.py` now checks for release 26.12. It was not run: `names.json` holds names for ids in the hand lists, and C-195/C-296 point at ids 26.12 moves, so a rebuild is Kashish's call (section 7).
- **Proof:** `tests/test_ot2_move_26_12.py::test_no_code_or_setting_names_the_old_api_path` reads every file under `moonlight/`, `scripts/`, `web/`, `deploy/`, `.github/`, `cli.py` and the `Dockerfile` and fails on any line holding `/api/v4`. It passes. (`moonlight/SOURCES.md` still says how `names.json` was made in 26.09, which stays true; docs and fixtures describe the past and are not searched.)

## 3. Redirects (item 3)

`scripts/build_addresses.py --moves moonlight/moved_addresses.json --release 26.12` (source: the 26.12 `output/disease` parquet) finds the moves and writes them to a new file, `moonlight/moved_addresses.json`. `addresses.json` keeps its own rules (and its tests are unchanged); a move happens only with `--moves`.

| Move | Number | Where the old address goes (302; 301 once `MOVED_ADDRESSES_PERMANENT` is on) |
|---|---:|---|
| Retired id, merged into a successor (26.12 `obsoleteTerms`) | 114 | the successor's page |
| Retired id, no successor | 3 | `/diseases` (A to Z): `anhidrotic-ectodermal-dysplasia` (HP_0007476), `rigid-spine-muscular-dystrophy-1` (MONDO_0011271), `autosomal-dominant-optic-atrophy` (MONDO_0020250) |
| Became a measurement: EFO_0803536 `multiple-sclerosis-symptom-measurement` | 1 | `/disease/multiple-sclerosis` (MONDO_0005301). A hand rule (`MEASUREMENT_MOVES`), as OT1 recommended. |
| Renamed: the id keeps its page under its new name's address | 29 | the new address |

- **302 for now (MAIN 9, 6 Dec).** Every OT2 moved address (disease, medicine and protein) answers 302 unless the setting `MOVED_ADDRESSES_PERMANENT` is on; then 301. It is off at merge; a later ticket turns it on once 26.12 has been live a week.
- Both the old address (`/disease/<old slug>`) and the old id (`/disease/<ID>`, `/?disease=<ID>`) redirect; `tab` and `order` are kept. A successor with no page sends the visitor to `/diseases`.
- Checked on the full 26.12 `pages.sqlite`: 118 retired slugs and 118 retired ids, and 29 renamed slugs, all answer a redirect; every target page answers 200.
- `addresses.json`: 20,559 → 20,902 slugs (−118 moved out, +461 new ids, as OT1 counted). An old address is never given to another id. **For Kashish:** when a new id's name gives an address another id holds or held, it gets that id's clash tail instead of the build stopping. So `aphasia` (retired HP_0002381) now redirects to `aphasia-mondo` (MONDO_0000598), and the 3 live same-name pairs (e.g. `pure-red-cell-aplasia-hp`) get tails. The other way, handing a retired id's address to its successor, would avoid 15 of these redirects but breaks the rule that an address belongs to one id for good; say if you want it.

## 4. Trials on 26.12 (item 4)

`scripts/build_trials.py` reads 26.12 (`OT_RELEASE`, `OT_SOURCE`, `OT_DISEASE_SOURCE`). Full fresh read, 6 Dec 2026: 823 calls to ClinicalTrials.gov, 0 refused, 1,670 s.

| | 3 Dec file (26.09) | 6 Dec file (26.12) |
|---|---:|---:|
| Studies kept (interventional) | 173,365 | **168,814** (−2.6%) |
| NCT numbers Open Targets links to a disease | (not recorded) | 163,249 |
| Disease–trial links (`study_diseases`) | 255,279 | 234,489 |
| Diseases with a trial link | 4,621 | 4,429 |
| Recruiting / by invitation | 25,657 / – | 27,104 / 1,480 |
| File | 55,169,024 bytes | 52,789,248 bytes |

**The publish gate stops on studies** (`publish_trials.py check`: −2.6%, limit 2%). Every other gate passes. The drop is 26.12's own: it links fewer trials. The refresh workflow takes an announced jump (`expected_studies`), so publishing needs Kashish to run `refresh-trials` by hand with `expected_studies=168814` (about; the count moves daily).

**Open Targets' quality flags and the trial hide list (635 entries).** 26.12 adds `qualityControls` to `clinical_report` rows: 46,153 of 172,433 ClinicalTrials.gov reports carry one or more of `INDIRECT_PRIMARY_PURPOSE` (17,752), `UNVALIDATED_INDICATION` (16,905), `PHASE_IV_NOT_APPROVED` (11,552), `OBSERVATIONAL_STUDY` (6,389). A flag is on the whole trial, never on one trial–disease pair, and none of the four means "linked to the wrong disease".

| Hide list entry (disease, trial) on 26.12 | Entries |
|---|---:|
| **Covered:** Open Targets still links the pair, and flags the trial | **55** (`INDIRECT_PRIMARY_PURPOSE` 28, `UNVALIDATED_INDICATION` 23, `PHASE_IV_NOT_APPROVED` 19; some carry two) |
| Open Targets still links the pair, no flag | 33 |
| Trial flagged, but Open Targets does not link the pair | 98 (1 still in the file as a register-name link) |
| Trial in 26.12, no flag, pair not linked by Open Targets | 203 (1 still in the file as a register-name link) |
| Trial not in 26.12's ClinicalTrials.gov reports | 246 |

So the flags **cover 55 of the 635**. Separately, 545 of the 635 pairs are no longer in the 26.12 trials file at all (the pair is not an Open Targets link and not a register-name link any more); 90 still are (88 Open Targets links, 2 register-name links), and 55 of those 88 are flagged. The hide list is not changed (as asked).

## 5. Pages before and after (item 5)

Both built with the Dockerfile's steps: before = `main` with the published 26.09 copy and the 3 Dec trials file; after = this branch with the 26.12 copy and the 6 Dec trials file.

| Disease pages | 26.09 | 26.12 | OT1 expected |
|---|---:|---:|---:|
| Rows | 20,562 | 20,905 | 20,905 |
| **Listed** | **3,273** | **3,120** | 3,118 (0.06% off) |
| … with a main Approved card | 1,042 | 1,145 | 1,145 |
| … trials only | 2,231 | 1,975 | 1,973 |
| Kept but unlisted | 17,289 | 17,785 | 17,787 |

| Listed pages lost: why | Number |
|---|---:|
| Now unlisted: no main Approved card and no In trials card | 516 |
| Retired in 26.12, or a measurement (now a 301) | 53 |
| **Total** | **569** (OT1: 570) |

| Listed pages gained: why | Number |
|---|---:|
| Was unlisted; now has a main Approved or In trials card | 310 |
| New id in 26.12, successor of a retired id | 48 |
| Other new id in 26.12 | 58 |
| **Total** | **416** (OT1: 415) |

| Medicine pages | 26.09 | 26.12 |
|---|---:|---:|
| Medicines (rows) | 9,170 | 8,751 |
| Full pages (listed) | 4,021 (3,388) | 3,166 (2,822) |
| Short pages (withdrawn) | 195 | 195 |
| Approved with no pinned address (so no page) | 0 | 0 (109 pinned in this PR; 29 more approved medicines have nothing to show, EMP1) |
| Lost pages kept at their address (MAIN 9) | – | 1,040: 955 short pages, 85 redirect to the medicine they are now a form of |

Of the 659 listed medicine pages that go: 373 medicines are approved nowhere in 26.12, 212 are on no 26.12 disease page (23 of them not in 26.12 at all), 60 keep a page but have no main Approved card (unlisted), 13 other, 1 withdrawn. OT1 gave no medicine figure, so the 5% rule has nothing to compare with; it is a big change and worth reading. The new medicines' addresses are pinned in this PR (109; the earlier 138 was counted before NAME1 and NP1 merged).

**Two counts, one change (for NB).** NB's 4,021 → 3,057 counted full medicine pages, listed and unlisted, on the first 26.12 build; this report's 3,388 → 2,768 counted listed full pages only. The 289 between them are unlisted full pages. On the final build (after NAME1, NP1 and the 109 new addresses) the same two counts are 3,166 and 2,822.

| Protein pages | 26.09 | 26.12 |
|---|---:|---:|
| Proteins | 13,288 | 12,578 |
| Listed | 1,025 | 998 |
| Lost pages kept at their address (MAIN 9) | – | 710 short pages |

**Every changed sitemap** (every address in `docs/ot2/sitemap_changes.csv`; the totals are the final build's, the left and joined lists are the first 26.12 build's, made before the 109 new medicine addresses):

| Sitemap | 26.09 | 26.12 | Left | Joined |
|---|---:|---:|---:|---:|
| `sitemap-1.xml` (`/disease/` pages, `/diseases` and its letters) | 3,301 | 3,147 | 571 (570 diseases and `/diseases/q`) | 417 |
| `sitemap-medicines.xml` (drawn by the server) | 3,416 | 2,850 | 659 | 39 |
| `sitemap-proteins.xml` (drawn by the server) | 1,049 | 1,022 | 44 | 15 |
| `sitemap.xml` (the index) | same | same | – | – |

`/diseases/q` goes because quadriplegia, the only listed Q page, loses its trial cards (as OT1 found).

**`medicine_facts.json` (MP2b) is rebuilt from 26.12** (`build_medicine_facts.py download/build`): the medicine build refuses facts from another release, so the image cannot build without it. 8,751 entries (9,236 before). The 26.09 file is kept as `tests/fixtures/medicine_facts_26_09.json` for the tests that build from the 26.09 proof cut. Molecule drawings (DR1, on no page yet) are not redrawn: none of the 5,365 drawn medicines changed structure; 506 drawn medicines have no 26.12 entry and 855 medicines with a structure in 26.12 have no drawing.

### Pinned pages, re-pinned on 26.12

`tests/ot2/disease_pages_26_12.json` pins the same 72 addresses as `tests/med3/disease_pages_before.json` (18 proof diseases x 4 views), drawn with the same code from the 26.12 proof cut (`tests/fixtures/pages_p4/proof_cut_26_12.sqlite.xz`), in its own commit. The 26.09 pins are unchanged, because every test of the code's behaviour keeps the 26.09 cut. All 72 differ; by reason:

- 18 of 18 pages: the release name in the footer (26.09 → 26.12);
- 18 of 18: the In trials tab (the disease's own trial-stage medicine rows changed);
- 11 of 18: the Approved tab (main list, narrower or wider-group box, no-regulator box);
- 18 of 18: the protein table (scores and totals; 16 with a different top set);
- heritable pulmonary arterial hypertension becomes unlisted (its one In trials card is gone).

Page by page (cards named by Open Targets' name; "..." = more than six):

| Page (4 addresses each) | Reasons the page differs on 26.12 |
|---|---|
| `depressive-disorder` | release name 26.09 -> 26.12; approved main 6 -> 9; approved narrower 46 -> 29; approved red 1 -> 0; approved no regulator 26 -> 20; trials tab 158 -> 91; proteins total 6926 -> 7554; approved: out (Uridine, Aprepitant, Glaziovine, Progabide, Buspirone, Cyclobenzaprine) in (Agomelatine, Zuranolone); narrower: out (Quinupramine, Agomelatine, Bifemelane, Lithium carbonate, Dimetacrine, Imipraminoxide)... in (none); being studied: out (Agomelatine, Isoflurane, Zaleplon, Droxidopa, Tranylcypromine, Amphetamine)... in (Aripiprazole, Guanfacine); proteins: out (GABRA5, SCN11A, SCN1A) in (ADRA2C, GABRD, GRIN2D) |
| `asthma` | release name 26.09 -> 26.12; approved no regulator 20 -> 14; trials tab 263 -> 225; proteins total 7772 -> 8058; approved: out (Theobromine, Krypton kr 81m, Lodoxamide, Ipratropium, Roflumilast, Enprofylline)... in (Dyphylline, Oxitropium); being studied: out (Deflazacort, Triamcinolone) in (Ipratropium, Roflumilast); proteins: out (IL33R) in (IL7R) |
| `epilepsy` | release name 26.09 -> 26.12; approved main 23 -> 24; approved no regulator 31 -> 23; trials tab 59 -> 53; proteins total 7581 -> 6702; approved: out (Carisbamate, Progabide, Eterobarb, Amino(diphenylhydantoin) valeric acid, Ethadione, Valpromide)... in (none); being studied: out (Memantine) in (none); proteins: out (PRRT2) in (SLC35A2) |
| `type-2-diabetes-mellitus` | release name 26.09 -> 26.12; approved main 44 -> 43; approved wider 36 -> 16; approved red 16 -> 9; trials tab 397 -> 234; proteins total 10206 -> 10796; approved: out (Finerenone, Ticagrelor, Fenofibric acid) in (none); wider group: out (Candesartan cilexetil, Telmisartan, Chlorthalidone, Valsartan, Luseogliflozin, Ramipril)... in (Ticagrelor); being studied: out (Insulin pork, Insulin susp isophane beef, Diazoxide, Insulin human, isophane, Gliclazide, Dorzagliatin)... in (Evogliptin, Teneligliptin); proteins: out (GIGYF1, IRS1, NDUFB8, TCF7L2) in (DPP4, NDUFS3, RFX6, SLC5A2) |
| `parkinson-disease` | release name 26.09 -> 26.12; approved narrower 0 -> 2; approved no regulator 23 -> 13; trials tab 228 -> 165; proteins total 8994 -> 9353; approved: out (Phenglutarimide, Rimabotulinumtoxinb, Dihydroergocryptine, Dexetimide, Ethybenztropine, Mazaticol)... in (none); narrower: out (none) in (Miglustat, Cipaglucosidase alfa); being studied: out (Benserazide, Eladocagene exuparvovec, Donepezil, Quetiapine, Ketamine) in (Metformin, Tavapadon, Foscarbidopa); proteins: out (ACHE) in (NDUFV2) |
| `pneumonia` | release name 26.09 -> 26.12; approved main 39 -> 37; approved narrower 13 -> 11; approved no regulator 6 -> 8; trials tab 95 -> 126; proteins total 3587 -> 3490; approved: out (Ascorbic acid, Foscarnet) in (Doripenem, Telavancin); narrower: out (Sulfadoxine, Pyrimethamine, Doripenem, Telavancin) in (Ceftolozane, Relebactam anhydrous); being studied: out (Triamcinolone, Hydroxychloroquine) in (Simvastatin, Anakinra, Tocilizumab, Ruxolitinib, Sarilumab); proteins: out (ARPP21, CHRNA5, IFIH1, IREB2, TLR7) in (CCER1, HMGCR, IFRD1, IL1R1, IL6R) |
| `breast-cancer` | release name 26.09 -> 26.12; approved main 40 -> 45; approved wider 5 -> 2; approved no regulator 33 -> 18; trials tab 818 -> 639; proteins total 18690 -> 18816; approved: out (Technetium tc 99m tetrofosmin, Quinestrol, Pralatrexate, Cabazitaxel, Denosumab, Nomegestrol acetate)... in (Technetium tetrofosmin, Inavolisib, Imlunestrant, Imlunestrant tosylate, Olaparib, Tilmanocept)...; wider group: out (Inavolisib, Elinzanetant, Imlunestrant, Olaparib) in (Camizestrant); being studied: out (Estriol, Regorafenib, Nimotuzumab, Osimertinib, Brigatinib, Trastuzumab duocarmazine)... in (Amivantamab, Camizestrant, Gedatolisib); proteins: same set, new order or scores |
| `rheumatoid-arthritis` | release name 26.09 -> 26.12; approved narrower 8 -> 10; approved wider 60 -> 27; approved red 8 -> 6; approved no regulator 12 -> 10; trials tab 308 -> 263; proteins total 8534 -> 8689; approved: out (Canakinumab, Inosine, Trientine, Prasterone) in (none); narrower: out (none) in (Bimekizumab, Cravacitinib); wider group: out (Sodium succinate, Zinc acetate anhydrous, Zinc sulfate, Rilonacept, Droxicam, Phenylephrine)... in (none); being studied: out (Triamcinolone, Briakinumab, Loxoprofen, Roflumilast, Levilimab, Apremilast)... in (Ofatumumab, Ocrelizumab, Teriflunomide); proteins: out (FCRL3, IRF5, PDE4A) in (DHODH, IL23R, MS4A1) |
| `cystic-fibrosis` | release name 26.09 -> 26.12; approved red 1 -> 0; trials tab 478 -> 466; proteins total 4603 -> 3933; approved: out (Interferon gamma-1b, Azithromycin) in (N-monoacetylcystine); proteins: out (IFNGR1, IFNGR2, RPL38) in (HMOX1, RPL4, RPL9) |
| `fragile-x-syndrome` | release name 26.09 -> 26.12; trials tab 28 -> 23; proteins total 1429 -> 1234; being studied: out (Roflumilast) in (none); proteins: same set, new order or scores |
| `chronic-myeloid-leukemia` | release name 26.09 -> 26.12; approved no regulator 1 -> 4; trials tab 143 -> 100; proteins total 4461 -> 4422; approved: out (none) in (Pipobroman, Interferon alfa-n1, Omacetaxine mepesuccinate); being studied: out (Fludarabine phosphate, Filgrastim, Pegfilgrastim, Regramostim, Interferon alfa-2a, Lenograstim)... in (none); proteins: out (CSF3R) in (ASXL1) |
| `pulmonary-arterial-hypertension` | release name 26.09 -> 26.12; trials tab 79 -> 66; proteins total 4549 -> 3940; being studied: out (Sorafenib) in (none); proteins: out (ABCC8) in (GUCY1B2) |
| `heritable-pulmonary-arterial-hypertension` | release name 26.09 -> 26.12; level listed -> unlisted; trials tab 1 -> 0; proteins total 1314 -> 421; being studied: out (Iloprost) in (none); proteins: out (HEY2, NR3C1, PTGIR) in (ABCA3, FBN1, HOXA5) |
| `complement-3-glomerulopathy` | release name 26.09 -> 26.12; trials tab 7 -> 9; proteins total 694 -> 356; proteins: out (B4GALT1, C5AR1, COL4A3, GDNF, GNE) in (C5, EMCN, FOXC2, MYO1E, MYO9A) |
| `sclerosing-cholangitis` | release name 26.09 -> 26.12; trials tab 80 -> 76; proteins total 2052 -> 1279; being studied: out (none) in (Ursodiol); proteins: out (CXCR2, FOSL2, FUT2, IL10, PTPN22) in (BCL2L11, CD226, JAZF1, NOD2, NR1H4) |
| `acute-myeloid-leukemia` | release name 26.09 -> 26.12; approved main 15 -> 18; approved narrower 7 -> 3; approved wider 5 -> 3; trials tab 491 -> 431; proteins total 12979 -> 13016; approved: out (none) in (Decitabine, Venetoclax, Cedazuridine); narrower: out (Uracil mustard, Apalutamide, Lestaurtinib, Doxecitine) in (none); wider group: out (Decitabine, Cedazuridine) in (none); being studied: out (Decitabine, Cediranib, Crizotinib, Lestaurtinib) in (Sotorasib); proteins: out (NSD1) in (BCL2) |
| `cushing-syndrome` | release name 26.09 -> 26.12; trials tab 5 -> 6; proteins total 1204 -> 530; being studied: out (none) in (Relacorilant); proteins: out (HDAC1, HDAC2, HDAC3, HDAC6, PPARG) in (CDK1, CDK2, CDK5, CDK7, CDK9) |
| `friedreich-ataxia` | release name 26.09 -> 26.12; trials tab 48 -> 47; proteins total 2674 -> 1204; being studied: out (Darbepoetin alfa, Epoetin beta) in (Leriglitazone); proteins: out (BRCA1, CD34, FANCA, FANCD2, IGHE) in (BDNF, CD28, DAO, FOXH1, IFNG) |


## 6. The hand lists (item 6, and MAIN 9's ruling of 6 Dec)

**The files are not edited.** The 119 redundant entries, and C-195, C-296 and L-479, are listed in the PR body for Kashish, from OT1 section 6.

**Hand lists follow their disease (MAIN 9, a safety ruling).** `moonlight/hand_list_moves.py`: when `confirmed.json`, `corrections.json`, `trials_hidden.json` or `trial_link_drops.json` is read, an entry keyed by a disease id 26.12 retired applies to that id's successor too (from `moved_addresses.json`). It keeps applying to its own id, which has no page in 26.12, so a page drawn from 26.09 is unchanged. A successor's own entry for the same medicine or trial wins. An entry on an id that is now a measurement, or that was retired with no successor, gains no successor: it applies nowhere in 26.12. Readers: `engine._corrections_with_notes`, `engine.confirmed_by_label`, `api.read_hidden_trials`, `build_pages._corrections_by_disease`, `build_trials.drops_for_this_release`.

Every entry keyed by a moved id (`hand_list_moves.report()`):

| List | Entry | Medicine or trial | Old disease | Successor | Applied |
|---|---|---|---|---|---|
| confirmed.json | C-296 | tafamidis (CHEMBL2103837) | EFO_0700065 | MONDO_0007100 | yes |
| corrections.json | C-195 | lincomycin (CHEMBL1447) | EFO_0803536 | none: a measurement in 26.12 | no |
| trials_hidden.json | — | NCT05545384 | EFO_0803536 | none: a measurement | no |
| trials_hidden.json | — | NCT06888973 | EFO_0803536 | none: a measurement | no |
| trials_hidden.json | — | NCT07022197 | EFO_0803536 | none: a measurement | no |
| trial_link_drops.json | L-206 | NCT05413096 | EFO_1001904 | MONDO_0004842 | yes |
| trial_link_drops.json | L-321 | NCT00588666 | EFO_0004251 | MONDO_0020076 | yes |
| trial_link_drops.json | L-453 | NCT06699433 | EFO_1001474 | MONDO_0005972 | yes |
| trial_link_drops.json | L-479 | NCT06140940 | HP_0002381 | MONDO_0000598 | yes |
| trial_link_drops.json | L-554 | NCT07125196 | EFO_0008572 | MONDO_0006873 | yes |
| trial_link_drops.json | L-555 | NCT07702916 | EFO_0008572 | MONDO_0006873 | yes |

None of the three hidden trials on EFO_0803536 links to multiple sclerosis (MONDO_0005301) in 26.12, so no hidden trial moves to a successor page in the real data.

## 7. Other files the move touched

| File | Why |
|---|---|
| `moonlight/everyday_words.json` | Four rows pointed at pages 26.12 moves: MS and multiple sclerosis → MONDO_0005301 (their own `review_at_release` said so), vaginitis → MONDO_0002234, peripheral neuropathy → MONDO_0005244 (successors). Own commit. |
| `tests/test_everyday_words_hp7.py` | Its MS-row checks follow that re-pointing. |
| `tests/test_build_trials_t2.py` | Two lines pinned the release name 26.09. |
| `tests/test_disease_index_ix1_real.py` | Reads a 26.09 page list with today's measurements; it undoes the one 26.12 measurement move, and its browser server answers no 26.12 redirects (the list's addresses are 26.09's). |
| `tests/test_search_order_sr1.py` | Its saved pages and DA8 rows are 26.09's: it maps their slugs with 26.09's addresses (today's plus `moved_addresses.json`) and 26.09's measurements. Scores unchanged (88, 80). |
| `tests/test_pages_p4.py` | One count pinned 26.09's 20,562 rows; 26.12 has 20,905 (20,902 addresses + 3 skipped). |
| `tests/test_medicine_facts_mp2b.py` | One test said dexamethasone phosphoric acid keeps its own entry "until FOLD1". FOLD1 and salt row C-312 (Kashish, 4 Dec) have landed, so the rebuilt file folds it into dexamethasone; the test now checks that. |
| 9 test files + `tests/hp1/dump_pages.py` | Read the 26.09 medicine facts fixture instead of `moonlight/medicine_facts.json` (they build from the 26.09 cut). |

## 8. Still blocking the move going live (not done here)

1. **Publish the copy first:** `ot-copy` by hand, release 26.12, `dry_run` false. Then this branch sets `moonlight/ot_pin.json` to the manifest it uploads (the sha256 of the local build, `1a1ae96a...`, will differ: the file holds its build time).
2. **Then the trials file:** `refresh-trials` by hand with `expected_studies` (168,814 on 6 Dec; the count moves daily). The new guard refuses while `ot_pin.json` still pins 26.09, so step 1's pin must be pushed first. Then `moonlight/trials_pin.json` is set to its manifest.
3. Done in this PR since the first report: the Tocophersolan row is removed, the 109 new medicine addresses are pinned, `names.json` and `disease_search.sqlite` are rebuilt from 26.12, lost medicine and protein pages keep their addresses, and moved addresses answer 302.

## 9. The search files on 26.12 (MAIN 9)

- `disease_search.sqlite` (T6) is rebuilt from the 26.12 files (6 Dec). Its four diseases (MONDO_0018646, MONDO_0100339, MONDO_0007254, MONDO_0009061) are all kept in 26.12; none is retired. Matched 245 → 243, only on ClinicalTrials.gov 465 → 467; breast cancer's own search count 7,765 → 7,774 (ClinicalTrials.gov moved, not 26.12). One medicine id it names, CHEMBL6068547 (a cystic fibrosis trial match), is not in the 26.12 copy; it was in the 26.09 file too.
- `names.json` (for /corrections) is rebuilt from 26.12. One name changes: EFO_0700065 (retired, C-296's id) is named through its successor, MONDO_0007100. 26.12 calls it "familial amyloid neuropathy"; `scripts/build_names.py` keeps "hereditary ATTR amyloidosis" for it in one KEPT row, like Factor VIII's (MAIN 9, 7 Dec: the name patients, doctors and tafamidis' label use), so C-296 keeps its words. UNSIGNED: on Kashish's sheet as a kept name.
- No file a search reads holds a retired id (test: `tests/test_ot2_search_no_retired_ids.py`), and every retired id answers a redirect. `/api/search` asks Open Targets 26.12 itself, whose index holds no retired id.
