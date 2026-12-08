# AUDIT_N6: check of six hand lists against their sources

Report only. Nothing in `moonlight/combination_only.json`, `discontinued.json`, `diagnostic.json`, `left_out.json`, `wider_labels.json`, `approval_years.json`, or any other file was changed.
Checked on 3 Dec 2026. For learning and research exploration, not medical advice.

## Result

- Entries checked: **2114** in six files: combination_only 6, discontinued 0 (the file is an empty list), diagnostic 13, left_out 61, wider_labels 6, approval_years 2028.
- Each file answers a different question. The question is written at the top of its section.

| File | Entries | Link opens (y) | Right medicine (y) | Supports: yes | Supports: unclear | Supports: no |
|---|---|---|---|---|---|---|
| combination_only.json | 6 | 6 | 6 | 6 | 0 | 0 |
| discontinued.json | 0 | - | - | - | - | - |
| diagnostic.json | 13 | 13 | 13 | 13 | 0 | 0 |
| left_out.json | 61 | **0 (no link in the file)** | 61 | 57 | 4 | 0 |
| wider_labels.json | 6 | 6 | 6 | 6 (1 with a note) | 0 | 0 |
| approval_years.json | 2028 | 2028 | 2028 | 1815 | 213 | 0 |

- Pass all three checks (link opens = y, right medicine = y, supports = yes): **1,840** (6 + 13 + 0 + 6 + 1,815). Do not pass: **274** (the 61 left_out entries, which have no link, and the 213 approval_years entries marked unclear). Supports = "no": **0**.
- No link was dead, so no replacement link is suggested for any entry. The "Suggested fix" idea does not apply; every link in the five files that carry links opened.
- Nothing was changed for any problem entry below. They are for Kashish to decide.

**Problem entries and things Kashish should look at**

1. **left_out.json has no source at all (61 entries).** The file holds only a medicine id, a disease id and a date, so check 1 cannot be done for any entry. The reasons live in `DECISIONS.md`, commit messages and test comments.
   - 16 entries rest on notes that `DECISIONS.md` marks as "Spoken 24 Nov, to be signed", and no later signed line was found: R1 (the 10 blood thinners on hemophilia A, LO-38 to LO-47, and mifepristone on the Addison page, LO-48) and R6 (the 5 scan agents on prostate cancer, LO-49 to LO-53).
   - 37 entries have no line in `DECISIONS.md` at all: the 33 anaphylaxis entries (LO-05 to LO-37; the record is a commit message and a test comment, "Kashish's decision of 22 Nov") and the 4 Addison entries of 19 Nov (LO-01 to LO-04; the record is a test comment, "Kashish said yes to every id").
   - 4 entries are marked "unclear" because nothing but a name backs them: LO-06 (Celiprolol), LO-49 (Fapi GA-68), LO-51 (Acetic acid), LO-53 (Zirconium ZR-89-desferrioxamine-iab22m2c).
   - **LO-06 celiprolol (anaphylaxis)** looks wrong by the list's own rule. Open Targets lists it as a beta-2 receptor **partial agonist** as well as a blocker. Isoxsuprine (alpha-1 blocker plus beta-2 agonist) was kept on the same page because it "pushes both ways" (`tests/test_anaphylaxis_left_out.py`). Celiprolol looks like the same case.
   - The two prostate entries LO-50 (gozetotide) and LO-52 (trofolastat) are also on `diagnostic.json` (DX-11, DX-12). That is not a clash: `left_out.json` takes them out of New clues and the trial boxes, and `diagnostic.json` tags their Approved cards.
2. **approval_years.json: 213 of 2028 entries are "unclear".** In every one the page opens, names the medicine, and shows the recorded year as the date of an original approval. But the page itself, or SOURCES.md, says that date may not be the first approval of the ingredient:
   - **206 entries** cite a Drugs@FDA application whose own FDA class is not "Type 1 - New Molecular Entity": Type 2 (new active ingredient, 48), Type 3 (new dosage form, 88), Type 4 (new combination, 10) or Type 5 (new formulation or new manufacturer, 60). FDA's own words say an earlier approval of the ingredient, or of a related form, existed. The page does not show it. This is the same reason SOURCES.md gives for removing arginine ("FDA class Type 5 ... so an earlier approval existed"). Each is in the table, marked unclear.
   - **6 entries cite an ANDA page, not an NDA or BLA**: CHEMBL1200558 bacitracin (1948), CHEMBL262777 vancomycin (1964), CHEMBL267345 amphotericin B (1964), CHEMBL29 penicillin G (1947), CHEMBL372795 streptomycin (1946), CHEMBL3989751 neomycin (1964). SOURCES.md says ANDAs are never used as the year (it also says these old antibiotic records may be the true originals).
   - **CHEMBL4297955 follitropin (1997, US)**: the EMA list shows GONAL-f (follitropin alfa) authorised in the EU in 1995 and Puregon (follitropin beta) in 1996. The Gonal-f US page itself says "FOLLITROPIN ALFA/BETA". If the card is the follitropin family, the first year would be 1995, EU.
   - **CHEMBL1200929 zinc sulfate, CHEMBL2103742 manganese sulfate, CHEMBL604 cupric sulfate (all 1987) and CHEMBL1200928 zinc acetate (1997)**: openFDA lists zinc, manganese and cupric chloride applications approved 26 Jun 1986 (NDA 018959, 018962, 018960). Whether sulfate, chloride and acetate count as one moiety depends on the build's salt-word list, which this audit did not see.
3. **approval_years.json, other things to know (not counted as unclear):**
   - CHEMBL5315078 eptacog beta (2020): the Purple Book name is Sevenfact, "coagulation factor VIIa (recombinant)-jncw". Same medicine (US name), so it passes.
   - CHEMBL2109072 fibrinogen (human) 1947: the Federal Register notice says "licensed since 1947" and also that all licences were revoked as of 7 Dec 1977. The year is supported; the product was not licensed after 1977.
   - CHEMBL1201549 and CHEMBL525610 (teriparatide acetate, teriparatide, 1987): the source is the FDA orphan-drug page for Parathar (a diagnostic agent), not Drugs@FDA. SOURCES.md says this was a hand-set year.
   - 53 Purple Book links open one page that lists every product (2,262 rows). The BLA row has to be found by its number. The year was read from the row marked "Original".
4. **diagnostic.json (13 entries, all pass).** Two notes. DX-7 choline: the id CHEMBL920 is plain choline; the label is for Choline C 11 only. The entry is for every page, so any card of this id carries DIAGNOSTIC. Open Targets lists C-11 as one of its three child forms. DX-5 flutemetamol and DX-12 trofolastat: Open Targets lists top stages PHASE_3 and PHASE_2, though a US label and a UK approval exist.
5. **wider_labels.json (6 entries, all pass).** WL-3 (insulin human): the label is Humulin R U-500, for patients needing more than 200 units of insulin per day, a narrower product than the card. WL-6 (givosiran): the label's indication names "acute hepatic porphyria" and acute intermittent porphyria appears only in the clinical-studies text; Open Targets does not list acute hepatic porphyria above acute intermittent porphyria.
6. **combination_only.json (6 entries, all pass).** A label shows a product is a combination. It cannot show "never sold on its own". Open Targets trade names for all six are only "component of ..." names. The UK was not checked.
7. **discontinued.json is empty** (`[]`). There is nothing to check. The code accepts an empty list.

## How each check was done

1. **Link opens**: each link was fetched over HTTPS from the agent machine and the HTTP status read. Drugs@FDA pages answer HTTP 200 to a browser-style request and an "abuse detection" page (HTTP 404) to a plain command-line request without browser headers. They also answered HTTP 403 now and then when many pages were fetched fast; those were fetched again until they answered 200. The Drugs@FDA answers in the table are from the browser-style request. The FDA 1996 letter in diagnostic.json (DX-10) behaved the same way. Not tried in a real browser. "Opens" does not mean the page is the newest one.
2. **Right medicine**: every `medicine_id` was looked up on the Open Targets public GraphQL API (read only, data release 26.09) for its name, trade names, synonyms, parent and child forms, and mechanisms of action; each `disease_id` for its name and parents. The page text was then searched for the name, a form, a trade name or a synonym. For approval_years the products table of each Drugs@FDA page, the EMA page text, or the Purple Book row was searched.
3. **Supports**: each file has its own test, written under its question. Summary:
   - combination_only: the label says the product is a combination that holds the medicine.
   - diagnostic: the label or regulator page calls the medicine a diagnostic or imaging agent.
   - wider_labels: the label's indication holds the recorded group words (checked by code), and the group is wider than the disease.
   - left_out: no source link exists. The reason recorded in the repo was compared with the Open Targets mechanism, and the record was checked for a signed line in `DECISIONS.md`.
   - approval_years: the page shows an original approval in the recorded year (earliest dated "ORIG ... Approval" row on Drugs@FDA; "Marketing authorisation issued" on EMA; the "Original" row on the Purple Book; the stated year on the two special pages). Then, for the question "is it the first?", the FDA class of that row was read, and EU against US years were compared (below). "Unclear" means the page backs the year of that application but not that it is the first approval.
4. **Extra look at "first year" (approval_years)**, read only: (a) the EMA medicines list (the file `medicines-output-medicines-report_en.xlsx`, dated 3 Dec 2026) was searched for the same single active substance authorised in the EU before a US year; (b) for the 178 EU-year entries and for the entries with a FDA class other than Type 1, the openFDA drugsfda service was searched for an earlier single-ingredient NDA or BLA of the same name. Neither search is a source Moonlight's code uses. Both only produced flags, listed in the Result.
Quotes are shortened to under 15 words and not changed, except for spacing. Each quote was checked by code to appear in the page text. The Open Targets mechanism words in the left_out table are quoted from Open Targets, not from a label.

Sources used: DailyMed, Drugs@FDA, the FDA orphan drug page, the Purple Book page, a Federal Register PDF (read as text), the 1996 FDA letter, EMA pages, one UK MHRA press release; Open Targets Platform GraphQL for names and mechanisms; the EMA medicines list and openFDA for the extra look.

Ids: the lists have no ids, except that `approval_years.json` is keyed by medicine id. Rows in the other tables are numbered in file order (CO, DX, LO, WL).

## 1. combination_only.json

**Question this list answers:** is this medicine approved only inside a combination product, never sold on its own in the US, EU or UK? (tests/test_combination_only.py; DECISIONS.md 25N-6.) No code reads the file. It is only a list for people who read labels by hand. A medicine on it lets a combination label count for the medicine (the exception to Q22).

Entries: **6**. Keys per entry: `medicine_id`, `date`, `source`. No ids in the file, so rows are numbered CO-1 to CO-6 in file order.

| Id | Medicine (id) | What is recorded | Source link | Opens | Right medicine | Supports | Words found | Notes |
|---|---|---|---|---|---|---|---|---|
| CO-1 | Sacubitril (CHEMBL3137301) | Approved only in a combination, 2026-11-25 | [link](https://www.ema.europa.eu/en/medicines/human/EPAR/entresto) | y (HTTP 200) | y | yes | "Entresto contains the active substances sacubitril and valsartan" | EMA EPAR page for Entresto (sacubitril / valsartan). Only this product is named; OT trade-name list for sacubitril is only 'component of entresto'. A label can show it is a combination; it cannot show "never sold alone" (not checked in the UK). |
| CO-2 | Lumacaftor (CHEMBL2103870) | Approved only in a combination, 2026-11-25 | [link](https://www.ema.europa.eu/en/medicines/human/EPAR/orkambi) | y (HTTP 200) | y | yes | "Orkambi contains the active substances lumacaftor and ivacaftor" | EMA EPAR page for Orkambi (lumacaftor / ivacaftor). OT trade-name list is only 'component of orkambi'. A label can show it is a combination; it cannot show "never sold alone" (not checked in the UK). |
| CO-3 | Tezacaftor (CHEMBL3544914) | Approved only in a combination, 2026-11-25 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=302ae804-37db-44fd-ac2f-3dbdeda9aa4b) | y (HTTP 200) | y | yes | "SYMDEKO is a combination of tezacaftor and ivacaftor" | DailyMed Symdeko label. OT trade names for tezacaftor are only components (Symkevi, Trikafta). A label can show it is a combination; it cannot show "never sold alone" (not checked in the UK). |
| CO-4 | Elexacaftor (CHEMBL4298128) | Approved only in a combination, 2026-11-25 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f354423a-85c2-41c3-a9db-0f3aee135d8d) | y (HTTP 200) | y | yes | "TRIKAFTA is a combination of ivacaftor, a CFTR potentiator, tezacaftor, and elexacaftor" | DailyMed Trikafta label. OT trade name is 'component of trikafta' only. A label can show it is a combination; it cannot show "never sold alone" (not checked in the UK). |
| CO-5 | Vilanterol (CHEMBL1198857) | Approved only in a combination, 2026-11-25 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=96428df1-ea05-431a-98d3-1ec2c4b63878) | y (HTTP 200) | y | yes | "BREO ELLIPTA is a combination of fluticasone furoate, a corticosteroid, and vilanterol" | DailyMed Breo Ellipta label (vilanterol trifenatate). OT lists no trade name for vilanterol; its child form is vilanterol trifenatate. A label can show it is a combination; it cannot show "never sold alone" (not checked in the UK). |
| CO-6 | Foslevodopa (CHEMBL4594379) | Approved only in a combination, 2026-11-25 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=28e806e4-951c-40a9-9f0c-d0929caf054c) | y (HTTP 200) | y | yes | "VYALEV is a combination of foscarbidopa (an aromatic amino acid decarboxylation inhibitor) and foslevodopa" | DailyMed Vyalev label. OT trade name is 'component of vyalev' only. A label can show it is a combination; it cannot show "never sold alone" (not checked in the UK). |

## 2. discontinued.json

**Question this list answers:** is the product really discontinued (the maker stopped selling it) while its approval was never withdrawn? (engine.py ticket 2.65, W5: the card says "The maker stopped selling it. Its approval was never withdrawn.") An entry holds a medicine, a date and an https source, with no disease.

Entries: **0**. The file holds `[]`. There is nothing to check, so there are no rows. The code that reads it (`engine.discontinued_by_hand`) accepts an empty list. Only the code was read, not run.

## 3. diagnostic.json

**Question this list answers:** is this medicine a diagnostic or imaging agent (a scan or test), not a treatment? (engine.py ticket 3.10, decision 25N-1.) A matching Approved card gets the tag DIAGNOSTIC. The tag never moves or hides a card. `*` means the tag is on that medicine on every page; a disease id means only that page.

Entries: **13** (12 for every page, 1 for asthma only). Rows are numbered DX-1 to DX-13 in file order.

| Id | Medicine (id) | What is recorded | Source link | Opens | Right medicine | Supports | Words found | Notes |
|---|---|---|---|---|---|---|---|---|
| DX-1 | Ioflupane (CHEMBL1945778) | Diagnostic tag, every page, 2026-11-25 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ef7804d7-c691-495b-8aaf-5bc54fd5d9f6) | y (HTTP 200) | y | yes | "DATSCAN is a radioactive diagnostic agent" | DailyMed Datscan (ioflupane I-123). SPECT brain imaging. |
| DX-2 | Florbetaben (CHEMBL1908906) | Diagnostic tag, every page, 2026-11-25 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b0915068-cfd4-4d72-b9f8-7e31fe83cd1e) | y (HTTP 200) | y | yes | "NEURACEQ is a radioactive diagnostic drug indicated for positron emission tomography" | DailyMed Neuraceq (florbetaben F 18). OT stage APPROVAL. |
| DX-3 | Florbetapir (CHEMBL1908919) | Diagnostic tag, every page, 2026-11-25 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=bb5a5043-0f51-11df-8a39-0800200c9a66) | y (HTTP 200) | y | yes | "AMYVID is a radioactive diagnostic drug indicated for positron emission tomography" | DailyMed Amyvid (florbetapir F 18). |
| DX-4 | Flortaucipir (CHEMBL3546271) | Diagnostic tag, every page, 2026-11-25 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b483abad-5230-462a-adfb-1a65160f01d0) | y (HTTP 200) | y | yes | "TAUVID is a radioactive diagnostic agent indicated for positron emission tomography" | DailyMed Tauvid (flortaucipir F 18). |
| DX-5 | Flutemetamol (CHEMBL579205) | Diagnostic tag, every page, 2026-11-25 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b3558f16-8f9a-4e55-8d9c-836427ebaa57) | y (HTTP 200) | y | yes | "VIZAMYL is a radioactive diagnostic drug indicated for positron emission tomography" | DailyMed Vizamyl (flutemetamol F 18). OT lists the medicine's top stage as PHASE_3, not APPROVAL, although the US label exists: an Open Targets gap, not an entry problem. |
| DX-6 | Methacholine (CHEMBL978) | Diagnostic tag, every page, 2026-11-25 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e8983096-65e6-41f2-8b6f-bbf0a7227307) | y (HTTP 200) | y | yes | "indicated for the diagnosis of bronchial airway hyperreactivity" | DailyMed Provocholine (methacholine chloride). Wording: a test agent, which fits the tag. |
| DX-7 | Choline (CHEMBL920) | Diagnostic tag, every page, 2026-11-25 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e817ab8b-ba2c-4226-b37f-c6d75e4d94cd) | y (HTTP 200) | y | yes | "Choline C 11 Injection is a radioactive diagnostic agent" | DailyMed Choline C11 Injection. The id CHEMBL920 is plain choline; OT lists CHOLINE C-11 as one of its three child forms (with choline chloride and methyl-D9-choline). The label is for the C-11 form only. The entry is for every page (*), so any choline card on any page would carry the tag. |
| DX-8 | Fluciclovine (CHEMBL1908917) | Diagnostic tag, every page, 2026-11-25 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=389a502e-a7d5-43dd-b6bf-f022ff23f3b9) | y (HTTP 200) | y | yes | "Axumin is a radioactive diagnostic agent indicated for positron emission tomography" | DailyMed Axumin (fluciclovine F 18). |
| DX-9 | Piflufolastat (CHEMBL4299851) | Diagnostic tag, every page, 2026-11-25 | [link](https://www.ema.europa.eu/en/medicines/human/EPAR/pylclari) | y (HTTP 200) | y | yes | "This medicinal product is for diagnostic use only" | EMA EPAR page for Pylclari (piflufolastat F-18). Page also says: Pylclari is a diagnostic medicine used in adults with prostate cancer. |
| DX-10 | Capromab (CHEMBL2108285) | Diagnostic tag, every page, 2026-11-25 | [link](https://www.accessdata.fda.gov/drugsatfda_docs/appletter/1996/capcyt102896L.htm) | y (browser-style HTTP 200; plain client HTTP 404) | y | yes | "used as a diagnostic imaging agent in newly diagnosed patients with biopsy-proven prostate cancer" | FDA 1996 approval letter (a licence letter, not a current label), not DailyMed. The letter spells indium as 'lndium'. |
| DX-11 | Gozetotide (CHEMBL3578202) | Diagnostic tag, every page, 2026-11-25 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=d4643b31-9b4f-673f-e053-2a95a90a559d) | y (HTTP 200) | y | yes | "ILLUCCIX, after radiolabeling with Ga 68, is a radioactive diagnostic agent" | DailyMed Illuccix (gozetotide kit for Ga 68). Also on left_out.json for prostate cancer. |
| DX-12 | Technetium TC-99M trofolastat chloride (CHEMBL4297855) | Diagnostic tag, every page, 2026-11-25 | [link](https://www.gov.uk/government/news/world-first-as-mhra-approves-trofolastat-for-diagnostic-imaging-of-prostate-cancer-in-men) | y (HTTP 200) | y | yes | "World first as MHRA approves trofolastat for diagnostic imaging of prostate cancer in men" | UK MHRA press release (a news page, not a label). OT lists the medicine's top stage as PHASE_2, so it may not show as approved in Moonlight; the tag only matters on an Approved card. Also on left_out.json for prostate cancer. |
| DX-13 | Mannitol (CHEMBL689) | Diagnostic tag, asthma (MONDO_0004979) only, 2026-11-25 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=5387a4fb-b894-4cba-88a3-a947217d34da) | y (HTTP 200) | y | yes | "ARIDOL is indicated for the assessment of bronchial hyperresponsiveness" | DailyMed Aridol bronchial challenge test kit (mannitol). The entry is for asthma only (MONDO_0004979), not every page: mannitol also has treatment uses (OT trade names Osmitrol, Bronchitol). |

## 4. left_out.json

**Question this list answers:** does this medicine push the disease's protein the wrong way (or is it a scan agent, not a treatment), so it should not be shown as a New clue (or in the two trial boxes) on that disease's page? (engine.py `pushes_wrong_way`; Kashish's rule of 19 Nov: only a hand check may remove a card.) The list never touches the Approved tab.

Entries: **61**. Keys per entry: `medicine_id`, `disease_id`, `date` only. **The file holds no source link and no reason**, so check 1 (the link opens) cannot be done for any entry: every row says "n (no link in the file)". The reasons were taken from the places the repo does record them: `DECISIONS.md`, the commit messages of `moonlight/left_out.json`, and the comments in `tests/test_anaphylaxis_left_out.py`, `tests/test_second_warning.py`, `tests/test_left_out_r1_r6.py`, `tests/test_sheet_25_nov_lists.py` and `tests/test_left_out_3_54.py`. "Right medicine" compares the Open Targets name for the id with the name written beside it in those tests. "Supports" compares the stated reason with the mechanism of action Open Targets lists (read only), and says in Notes whether `DECISIONS.md` has a signed line. Rows are numbered LO-01 to LO-61 in file order.

| Id | Medicine (id) | What is recorded | Source link | Opens | Right medicine | Supports | Words found (Open Targets mechanism) | Notes |
|---|---|---|---|---|---|---|---|---|
| LO-01 | Levoketoconazole (CHEMBL295698) | Left out on Addison disease page (chronic primary adrenal insufficiency) (MONDO_0015129), 2026-11-19 | none in the file | n (no link in the file) | y | yes | "Cytochrome P450 11B1 inhibitor; Cytochrome P450 11B2 inhibitor; Cytochrome P450 17A1 inhibitor" | Ticket 2.18 (19 Nov) for the four; R1 (24 Nov) for mifepristone. `DECISIONS.md` R1 says 'Spoken 24 Nov, to be signed'. No later signed line found. The four of 19 Nov have only a test comment 'Kashish said yes to every id'. OT mechanism: blocks the enzymes that make cortisol. Repo names it: levoketoconazole. |
| LO-02 | Mitotane (CHEMBL1670) | Left out on Addison disease page (chronic primary adrenal insufficiency) (MONDO_0015129), 2026-11-19 | none in the file | n (no link in the file) | y | yes | "Cytochrome P450 11A1 inhibitor; Cytochrome P450 11B1 inhibitor" | Ticket 2.18 (19 Nov) for the four; R1 (24 Nov) for mifepristone. `DECISIONS.md` R1 says 'Spoken 24 Nov, to be signed'. No later signed line found. The four of 19 Nov have only a test comment 'Kashish said yes to every id'. OT mechanism: blocks the enzymes that make cortisol. Repo names it: mitotane. |
| LO-03 | Osilodrostat (CHEMBL3099695) | Left out on Addison disease page (chronic primary adrenal insufficiency) (MONDO_0015129), 2026-11-19 | none in the file | n (no link in the file) | y | yes | "Cytochrome P450 11B1 inhibitor" | Ticket 2.18 (19 Nov) for the four; R1 (24 Nov) for mifepristone. `DECISIONS.md` R1 says 'Spoken 24 Nov, to be signed'. No later signed line found. The four of 19 Nov have only a test comment 'Kashish said yes to every id'. OT mechanism: blocks the enzymes that make cortisol. Repo names it: osilodrostat. |
| LO-04 | Metyrapone (CHEMBL934) | Left out on Addison disease page (chronic primary adrenal insufficiency) (MONDO_0015129), 2026-11-19 | none in the file | n (no link in the file) | y | yes | "Cytochrome P450 11B1, mitochondrial inhibitor" | Ticket 2.18 (19 Nov) for the four; R1 (24 Nov) for mifepristone. `DECISIONS.md` R1 says 'Spoken 24 Nov, to be signed'. No later signed line found. The four of 19 Nov have only a test comment 'Kashish said yes to every id'. OT mechanism: blocks the enzymes that make cortisol. Repo names it: metyrapone. |
| LO-05 | Bucindolol (CHEMBL321582) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Beta-1 adrenergic receptor antagonist; Beta-2 adrenergic receptor antagonist; Adrenergic receptor alpha-1 antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: bucindolol. |
| LO-06 | Celiprolol (CHEMBL27810) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | unclear | "Beta-2 adrenergic receptor partial agonist; Adrenergic receptor alpha-2 antagonist; Beta-1 adrenergic receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. CELIPROLOL: OT also lists "Beta-2 adrenergic receptor partial agonist", which pushes the same way as epinephrine. Isoxsuprine (alpha-1 blocker plus beta-2 agonist) was kept on this page because it pushes both ways; celiprolol looks like the same case. Repo names it: celiprolol. |
| LO-07 | Timolol (CHEMBL499) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Beta-1 adrenergic receptor antagonist; Beta-2 adrenergic receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: timolol. |
| LO-08 | Nebivolol (CHEMBL434394) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Beta-1 adrenergic receptor antagonist; Beta-2 adrenergic receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: nebivolol. |
| LO-09 | Sotalol (CHEMBL471) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Beta-1 adrenergic receptor antagonist; HERG blocker; Beta-2 adrenergic receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: sotalol. |
| LO-10 | Propafenone (CHEMBL631) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Beta-1 adrenergic receptor antagonist; Beta-2 adrenergic receptor antagonist; Sodium channel alpha subunit blocker" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: propafenone. |
| LO-11 | Nadolol (CHEMBL521606) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Beta-1 adrenergic receptor antagonist; Beta-2 adrenergic receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: nadolol. |
| LO-12 | Levobunolol (CHEMBL1201237) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Beta-1 adrenergic receptor antagonist; Beta-2 adrenergic receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: levobunolol. |
| LO-13 | Oxprenolol (CHEMBL546) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Beta-1 adrenergic receptor antagonist; Beta-2 adrenergic receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: oxprenolol. |
| LO-14 | Penbutolol (CHEMBL1290) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Beta-1 adrenergic receptor antagonist; Beta-2 adrenergic receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: penbutolol. |
| LO-15 | Labetalol (CHEMBL429) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Adrenergic receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: labetalol. |
| LO-16 | Carteolol (CHEMBL839) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Adrenergic receptor beta antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: carteolol. |
| LO-17 | Atenolol (CHEMBL24) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Beta-1 adrenergic receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: atenolol. |
| LO-18 | Landiolol (CHEMBL1742466) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Beta-1 adrenergic receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: landiolol. |
| LO-19 | Betaxolol (CHEMBL423) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Beta-1 adrenergic receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: betaxolol. |
| LO-20 | Acebutolol (CHEMBL642) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Beta-1 adrenergic receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: acebutolol. |
| LO-21 | Levobetaxolol (CHEMBL1201274) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Beta-1 adrenergic receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: levobetaxolol. |
| LO-22 | Tamsulosin (CHEMBL836) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Adrenergic receptor alpha-1 antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: tamsulosin. |
| LO-23 | Phentolamine (CHEMBL597) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Adrenergic receptor alpha antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: phentolamine. |
| LO-24 | Doxazosin (CHEMBL707) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Adrenergic receptor alpha-1 antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: doxazosin. |
| LO-25 | Prazosin (CHEMBL2) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Adrenergic receptor alpha-1 antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: prazosin. |
| LO-26 | Terazosin (CHEMBL611) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Adrenergic receptor alpha-1 antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: terazosin. |
| LO-27 | Phenoxybenzamine (CHEMBL753) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Adrenergic receptor alpha antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: phenoxybenzamine. |
| LO-28 | Silodosin (CHEMBL24778) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Alpha-1a adrenergic receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: silodosin. |
| LO-29 | Rauwolfia serpentina (CHEMBL3559672) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Adrenergic receptor alpha antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: rauwolfia serpentina. |
| LO-30 | Ergoloid (CHEMBL2364968) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Serotonin 1b (5-HT1b) receptor agonist; Serotonin 1a (5-HT1a) receptor agonist; Dopamine receptor agonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Also lists agonists of other proteins (histamine, or dopamine and serotonin); the adrenergic row is a blocker. OT top stage UNKNOWN, not approved. Repo names it: ergoloid. |
| LO-31 | Trimipramine (CHEMBL644) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Histamine H1 receptor antagonist; Dopamine D2 receptor antagonist; Serotonin 2a (5-HT2a) receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Also lists "Norepinephrine transporter inhibitor" (raises norepinephrine). Not an adrenergic receptor agonist, so left as yes. Repo names it: trimipramine. |
| LO-32 | Tolazoline (CHEMBL770) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Histamine H1 receptor agonist; Histamine H2 receptor agonist; Adrenergic receptor alpha antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Also lists agonists of other proteins (histamine, or dopamine and serotonin); the adrenergic row is a blocker. Repo names it: tolazoline. |
| LO-33 | Alseroxylon (CHEMBL1201454) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Adrenergic receptor alpha antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: alseroxylon. |
| LO-34 | Naftopidil (CHEMBL142635) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Alpha-1d adrenergic receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: naftopidil. |
| LO-35 | Bunazosin (CHEMBL188185) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Adrenergic receptor alpha-1 antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: bunazosin. |
| LO-36 | Dapiprazole (CHEMBL1201216) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Alpha-1a adrenergic receptor antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Repo names it: dapiprazole. |
| LO-37 | Mirtazapine (CHEMBL654) | Left out on anaphylaxis page (MONDO_0100053), 2026-11-22 | none in the file | n (no link in the file) | y | yes | "Serotonin 2a (5-HT2a) receptor antagonist; Serotonin 2c (5-HT2c) receptor antagonist; Adrenergic receptor alpha-2 antagonist" | Ticket 2.20, 'Kashish's decision of 22 Nov' (commit message and test). No line in `DECISIONS.md`. Alpha-2 blocker (and serotonin blockers). Repo names it: mirtazapine. |
| LO-38 | Rivaroxaban (CHEMBL198362) | Left out on hemophilia A page (MONDO_0010602), 2026-11-24 | none in the file | n (no link in the file) | y | yes | "Coagulation factor X inhibitor" | R1 (24 Nov), `DECISIONS.md`: 'Spoken 24 Nov, to be signed'. No later signed line for R1 found. (Q10, signed 25 Nov, is about dicumarol's red warning, a different thing.) OT mechanism: blocks clotting (anticoagulant). Repo names it: rivaroxaban. |
| LO-39 | Apixaban (CHEMBL231779) | Left out on hemophilia A page (MONDO_0010602), 2026-11-24 | none in the file | n (no link in the file) | y | yes | "Coagulation factor X inhibitor" | R1 (24 Nov), `DECISIONS.md`: 'Spoken 24 Nov, to be signed'. No later signed line for R1 found. (Q10, signed 25 Nov, is about dicumarol's red warning, a different thing.) OT mechanism: blocks clotting (anticoagulant). Repo names it: apixaban. |
| LO-40 | Edoxaban (CHEMBL1269025) | Left out on hemophilia A page (MONDO_0010602), 2026-11-24 | none in the file | n (no link in the file) | y | yes | "Coagulation factor X inhibitor" | R1 (24 Nov), `DECISIONS.md`: 'Spoken 24 Nov, to be signed'. No later signed line for R1 found. (Q10, signed 25 Nov, is about dicumarol's red warning, a different thing.) OT mechanism: blocks clotting (anticoagulant). Repo names it: edoxaban. |
| LO-41 | Heparin (CHEMBL4650299) | Left out on hemophilia A page (MONDO_0010602), 2026-11-24 | none in the file | n (no link in the file) | y | yes | "Antithrombin-III activator" | R1 (24 Nov), `DECISIONS.md`: 'Spoken 24 Nov, to be signed'. No later signed line for R1 found. (Q10, signed 25 Nov, is about dicumarol's red warning, a different thing.) OT mechanism: blocks clotting (anticoagulant). Repo names it: heparin. |
| LO-42 | Heparin sodium (CHEMBL1201657) | Left out on hemophilia A page (MONDO_0010602), 2026-11-24 | none in the file | n (no link in the file) | y | yes | "Antithrombin-III activator" | R1 (24 Nov), `DECISIONS.md`: 'Spoken 24 Nov, to be signed'. No later signed line for R1 found. (Q10, signed 25 Nov, is about dicumarol's red warning, a different thing.) OT mechanism: blocks clotting (anticoagulant). Repo names it: heparin sodium (its own card). |
| LO-43 | Heparin calcium (CHEMBL1201513) | Left out on hemophilia A page (MONDO_0010602), 2026-11-24 | none in the file | n (no link in the file) | y | yes | "Antithrombin-III activator" | R1 (24 Nov), `DECISIONS.md`: 'Spoken 24 Nov, to be signed'. No later signed line for R1 found. (Q10, signed 25 Nov, is about dicumarol's red warning, a different thing.) OT mechanism: blocks clotting (anticoagulant). Repo names it: heparin calcium (its own card). |
| LO-44 | Enoxaparin sodium (CHEMBL1201476) | Left out on hemophilia A page (MONDO_0010602), 2026-11-24 | none in the file | n (no link in the file) | y | yes | "Antithrombin-III activator" | R1 (24 Nov), `DECISIONS.md`: 'Spoken 24 Nov, to be signed'. No later signed line for R1 found. (Q10, signed 25 Nov, is about dicumarol's red warning, a different thing.) OT mechanism: blocks clotting (anticoagulant). Repo names it: enoxaparin sodium. |
| LO-45 | Dalteparin sodium (CHEMBL1201460) | Left out on hemophilia A page (MONDO_0010602), 2026-11-24 | none in the file | n (no link in the file) | y | yes | "Antithrombin-III activator" | R1 (24 Nov), `DECISIONS.md`: 'Spoken 24 Nov, to be signed'. No later signed line for R1 found. (Q10, signed 25 Nov, is about dicumarol's red warning, a different thing.) OT mechanism: blocks clotting (anticoagulant). Repo names it: dalteparin sodium. |
| LO-46 | Tinzaparin sodium (CHEMBL1201414) | Left out on hemophilia A page (MONDO_0010602), 2026-11-24 | none in the file | n (no link in the file) | y | yes | "Antithrombin-III activator" | R1 (24 Nov), `DECISIONS.md`: 'Spoken 24 Nov, to be signed'. No later signed line for R1 found. (Q10, signed 25 Nov, is about dicumarol's red warning, a different thing.) OT mechanism: blocks clotting (anticoagulant). Repo names it: tinzaparin sodium. |
| LO-47 | Fondaparinux (CHEMBL1201202) | Left out on hemophilia A page (MONDO_0010602), 2026-11-24 | none in the file | n (no link in the file) | y | yes | "Antithrombin-III activator" | R1 (24 Nov), `DECISIONS.md`: 'Spoken 24 Nov, to be signed'. No later signed line for R1 found. (Q10, signed 25 Nov, is about dicumarol's red warning, a different thing.) OT mechanism: blocks clotting (anticoagulant). Repo names it: fondaparinux. |
| LO-48 | Mifepristone (CHEMBL1276308) | Left out on Addison disease page (chronic primary adrenal insufficiency) (MONDO_0015129), 2026-11-24 | none in the file | n (no link in the file) | y | yes | "Glucocorticoid receptor antagonist" | Ticket 2.18 (19 Nov) for the four; R1 (24 Nov) for mifepristone. `DECISIONS.md` R1 says 'Spoken 24 Nov, to be signed'. No later signed line found. The four of 19 Nov have only a test comment 'Kashish said yes to every id'. OT mechanism: blocks the cortisol receptor. Repo names it: mifepristone. |
| LO-49 | Fapi GA-68 (CHEMBL4650356) | Left out on prostate cancer page (MONDO_0008315), 2026-11-24 | none in the file | n (no link in the file) | y | unclear | no mechanism row | R6 (24 Nov), `DECISIONS.md`: 'Spoken 24 Nov, to be signed'. No later signed line for R6 found. OT name "FAPI GA-68" (a gallium-68 tracer name). OT lists no mechanism, and shows top stage APPROVAL with prostate cancer at PHASE_2. Nothing in the file or in OT states it is a scan agent besides the name. Repo names it: "Fapi GA-68". |
| LO-50 | Gozetotide (CHEMBL3578202) | Left out on prostate cancer page (MONDO_0008315), 2026-11-24 | none in the file | n (no link in the file) | y | yes | "ILLUCCIX ... is a radioactive diagnostic agent" | R6 (24 Nov), `DECISIONS.md`: 'Spoken 24 Nov, to be signed'. No later signed line for R6 found. Label on diagnostic.json (DX-11) says diagnostic. Repo names it: gozetotide: "Gallium Ga 68 Gozetotide". |
| LO-51 | Acetic acid (CHEMBL539) | Left out on prostate cancer page (MONDO_0008315), 2026-11-24 | none in the file | n (no link in the file) | y | unclear | no mechanism row | R6 (24 Nov), `DECISIONS.md`: 'Spoken 24 Nov, to be signed'. No later signed line for R6 found. Id is plain acetic acid. The card on this page is "Acetic Acid C-11" (test comment), which the file cannot show. The entry works on the prostate page only, so other pages are not touched. Name in OT is "ACETIC ACID", with no sign of a scan agent. Repo names it: acetic acid: its only form here is "Acetic Acid C-. |
| LO-52 | Technetium TC-99M trofolastat chloride (CHEMBL4297855) | Left out on prostate cancer page (MONDO_0008315), 2026-11-24 | none in the file | n (no link in the file) | y | yes | "MHRA approves trofolastat for diagnostic imaging" | R6 (24 Nov), `DECISIONS.md`: 'Spoken 24 Nov, to be signed'. No later signed line for R6 found. Source on diagnostic.json (DX-12) says diagnostic imaging. OT stage PHASE_2. Repo names it: "Technetium TC-99M Trofolastat Chloride". |
| LO-53 | Zirconium ZR-89-desferrioxamine-iab22m2c (CHEMBL4650432) | Left out on prostate cancer page (MONDO_0008315), 2026-11-24 | none in the file | n (no link in the file) | y | unclear | no mechanism row | R6 (24 Nov), `DECISIONS.md`: 'Spoken 24 Nov, to be signed'. No later signed line for R6 found. OT name holds "ZIRCONIUM ZR-89" (a tracer name). No mechanism row; nothing but the name says it is a scan agent. Repo names it: "Zirconium ZR-89-DESFERRIOXAMINE-IAB22M2C". |
| LO-54 | Thyrotropin (CHEMBL1201532) | Left out on Graves disease page (MONDO_0005364), 2026-11-25 | none in the file | n (no link in the file) | y | yes | "Thyroid stimulating hormone receptor agonist" | Q5, signed 25 Nov (`DECISIONS.md`): thyrotropin, thyrotropin alfa and ipilimumab left out on Graves disease. Graves disease is over-active TSH receptor signalling; this medicine turns that receptor up. Repo names it: thyrotropin. |
| LO-55 | Thyrotropin alfa (CHEMBL1201533) | Left out on Graves disease page (MONDO_0005364), 2026-11-25 | none in the file | n (no link in the file) | y | yes | "Thyroid stimulating hormone receptor agonist" | Q5, signed 25 Nov (`DECISIONS.md`): thyrotropin, thyrotropin alfa and ipilimumab left out on Graves disease. Graves disease is over-active TSH receptor signalling; this medicine turns that receptor up. Repo names it: thyrotropin alfa. |
| LO-56 | Ipilimumab (CHEMBL1789844) | Left out on Graves disease page (MONDO_0005364), 2026-11-25 | none in the file | n (no link in the file) | y | yes | "Cytotoxic T-lymphocyte protein 4 inhibitor" | Q5, signed 25 Nov (`DECISIONS.md`): thyrotropin, thyrotropin alfa and ipilimumab left out on Graves disease. Open Targets lists it as a CTLA-4 inhibitor. This audit did not find which direction Graves disease needs. Repo names it: ipilimumab. |
| LO-57 | Testosterone propionate (CHEMBL1170) | Left out on prostate cancer page (MONDO_0008315), 2026-11-25 | none in the file | n (no link in the file) | y | yes | "Androgen Receptor agonist" | Q5, signed 25 Nov (`DECISIONS.md`): testosterone medicines left out on prostate cancer. Androgen receptor agonist, the opposite of the usual treatment. Repo names it: testosterone propionate. |
| LO-58 | Methyltestosterone (CHEMBL1395) | Left out on prostate cancer page (MONDO_0008315), 2026-11-25 | none in the file | n (no link in the file) | y | yes | "Androgen Receptor agonist" | Q5, signed 25 Nov (`DECISIONS.md`): testosterone medicines left out on prostate cancer. Androgen receptor agonist, the opposite of the usual treatment. Repo names it: methyltestosterone. |
| LO-59 | Terlipressin (CHEMBL2135460) | Left out on ADPKD page (MONDO_0004691), 2026-11-25 | none in the file | n (no link in the file) | y | yes | "Vasopressin V1 receptor binding agent; Vasopressin V2 receptor binding agent" | Q20, signed 25 Nov (`DECISIONS.md`): terlipressin left out for ADPKD only. OT says "binding agent" and gives no direction (agonist or blocker); the vasopressin V2 receptor is the one tolvaptan blocks in ADPKD. Repo names it: terlipressin. |
| LO-60 | Metformin (CHEMBL1431) | Left out on Leber hereditary optic neuropathy page (MONDO_0010788), 2026-12-01 | none in the file | n (no link in the file) | y | yes | "Mitochondrial complex I (NADH dehydrogenase) inhibitor; Mitochondrial glycerol-3-phosphate dehydrogenase inhibitor" | Signed 2 Dec (`DECISIONS.md`, 4.10-4.16): "Metformin is left out on Leber and Leigh." Test comment: the disease comes from complex I not working well enough; this medicine turns complex I down. Repo names it: metformin (named in tests/test_left_out_3_54.py). |
| LO-61 | Metformin (CHEMBL1431) | Left out on Leigh syndrome page (MONDO_0009723), 2026-12-01 | none in the file | n (no link in the file) | y | yes | "Mitochondrial complex I (NADH dehydrogenase) inhibitor; Mitochondrial glycerol-3-phosphate dehydrogenase inhibitor" | Signed 2 Dec (`DECISIONS.md`, 4.10-4.16): "Metformin is left out on Leber and Leigh." Test comment: the disease comes from complex I not working well enough; this medicine turns complex I down. Repo names it: metformin (named in tests/test_left_out_3_54.py). |

## 5. wider_labels.json

**Question this list answers:** does the official label name a wider group of diseases (the words in `group`) that includes this disease? (engine.py ticket 2.63, signed words W1.) The card then says: "The label names {group}, which includes this disease." The medicine is not approved for the exact disease in the database.

Entries: **6**. Rows are numbered WL-1 to WL-6 in file order.

| Id | Medicine (id) and disease (id) | What is recorded | Source link | Opens | Right medicine | Supports | Words found | Notes |
|---|---|---|---|---|---|---|---|---|
| WL-1 | Insulin degludec (CHEMBL2107869) on type 2 diabetes mellitus (MONDO_0005148) | Group "diabetes mellitus", 2026-11-26 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=456c5e87-3dfd-46fa-8ac0-c6128d4c97c6) | y (HTTP 200) | y | yes | "improve glycemic control in patients 1 year of age and older with diabetes mellitus" | DailyMed Tresiba (insulin degludec). The page uses 'diabetes mellitus' for both type 1 and type 2. |
| WL-2 | Insulin glargine (CHEMBL1201497) on type 2 diabetes mellitus (MONDO_0005148) | Group "diabetes mellitus", 2026-11-26 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3a97c40f-0c83-42d7-a8ee-484b208db4e3) | y (HTTP 200) | y | yes | "improve glycemic control in adult and pediatric patients with diabetes mellitus" | DailyMed Lantus (insulin glargine). |
| WL-3 | Insulin human (CHEMBL1201631) on type 2 diabetes mellitus (MONDO_0005148) | Group "diabetes mellitus", 2026-11-26 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=b60e8dd0-1d48-4dc9-87fd-e14675255e8c) | y (HTTP 200) | y | yes | "patients with diabetes mellitus requiring more than 200 units of insulin per day" | DailyMed Humulin R U-500. This is the concentrated product, for people needing more than 200 units a day, so the label covers only some people with diabetes. The card is for insulin human as a whole; a label for the ordinary human insulin products would fit the wording better. |
| WL-4 | Insulin icodec (CHEMBL4594581) on type 2 diabetes mellitus (MONDO_0005148) | Group "diabetes mellitus", 2026-11-26 | [link](https://www.ema.europa.eu/en/medicines/human/EPAR/awiqli) | y (HTTP 200) | y | yes | "Treatment of diabetes mellitus in adults" | EMA EPAR page for Awiqli (insulin icodec), 'Therapeutic indication'. The page also says Awiqli can be given alone to adults with type 2 diabetes mellitus. |
| WL-5 | Tranexamic acid (CHEMBL877) on hemophilia A (MONDO_0010602) | Group "hemophilia", 2026-11-26 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=19f3483e-da9f-4a11-b2eb-b3c6d5d92fc8) | y (HTTP 200) | y | yes | "indicated in patients with hemophilia for short-term use" | DailyMed tranexamic acid injection. Says 'hemophilia', not 'hemophilia A'. Open Targets lists hemophilia as a wider group of hemophilia A. |
| WL-6 | Givosiran (CHEMBL4297760) on acute intermittent porphyria (MONDO_0008294) | Group "acute hepatic porphyria", 2026-11-26 | [link](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=167e663c-11e1-497b-a3fc-951d65d58eaa) | y (HTTP 200) | y | yes (see notes) | "indicated for the treatment of adults with acute hepatic porphyria (AHP)" | DailyMed Givlaari (givosiran). The disease on the entry is acute intermittent porphyria. The label's indication does not name it; only the clinical studies text says AHP patients included 'AIP'. Open Targets does not list acute hepatic porphyria as a wider group of AIP (its parents are HMBS-related hepatic porphyria and hepatic porphyria). |

## 6. approval_years.json

**Question this list answers:** is this the first approval year of the medicine? The year means the year the active ingredient (moiety) was first approved in any salt or form, earliest US or EU approval (SOURCES.md; ticket 3.22). The file is keyed by medicine id; each entry holds `year`, `region` (US or EU) and `source`. The card shows "first approved <year>, <region>".

Entries: **2028**. Sources: Drugs@FDA application pages 1794 (NDA 1564, BLA 224, ANDA 6), EMA EPAR pages 178, Purple Book 53, FDA orphan drug page 2, Federal Register 1. Regions recorded: US 1,850, EU 178.

Columns: Id is the medicine id (the key in the file). Source gives the application or product the link points at. "Words found" is the approval row on the page (or the year words on the two special pages). "Notes" is empty when nothing needs saying.

| Id | Medicine | Recorded | Source | Opens | Right medicine | Supports | Words found | Notes |
|---|---|---|---|---|---|---|---|---|
| CHEMBL1000 | Cetirizine | 1995 US | NDA 019835 | y | y | yes | 12/08/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL100116 | Pentazocine | 1967 US | NDA 016194 | y | y | yes | 07/24/1967 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1002 | Levosalbutamol | 1999 US | NDA 020837 | y | y | unclear | 03/25/1999 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1004 | Doxylamine | 1948 US | NDA 006412 | y | y | yes | 04/07/1948 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1006 | Amifostine | 1995 US | NDA 020221 | y | y | yes | 12/08/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1008 | Bepridil | 1990 US | NDA 019001 | y | y | unclear | 12/28/1990 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1009 | Levodopa | 1970 US | NDA 016912 | y | y | yes | 06/04/1970 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1013 | Loracarbef anhydrous | 1991 US | NDA 050667 | y | y | yes | 12/31/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1014 | Candesartan cilexetil | 1998 US | NDA 020838 | y | y | yes | 06/04/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1016 | Candesartan | 1998 US | NDA 020838 | y | y | yes | 06/04/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1017 | Telmisartan | 1998 US | NDA 020850 | y | y | yes | 11/10/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1020 | Tolmetin | 1976 US | NDA 017628 | y | y | yes | 03/24/1976 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1021 | Nepafenac | 2005 US | NDA 021862 | y | y | yes | 08/19/2005 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1023 | Bexarotene | 1999 US | NDA 021055 | y | y | yes | 12/29/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1024 | Ifosfamide | 1987 US | NDA 019763 | y | y | yes | 08/14/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1025 | Isoflurophate | 1957 US | NDA 010656 | y | y | unclear | 04/02/1957 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1027 | Tiagabine | 1997 US | NDA 020646 | y | y | yes | 09/30/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1029 | Miglustat | 2002 EU | EPAR zavesca | y | y | yes | Marketing authorisation issued 20/11/2002 |  |
| CHEMBL103 | Progesterone | 1974 US | NDA 009238 | y | y | unclear | 11/01/1974 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1037 | Guanadrel | 1982 US | NDA 018104 | y | y | yes | 12/29/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL104 | Clotrimazole | 1975 US | NDA 017613 | y | y | yes | 02/03/1975 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1040 | Calcifediol anhydrous | 1980 US | NDA 018312 | y | y | yes | 08/05/1980 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1043 | Dapsone | 2005 US | NDA 021794 | y | y | unclear | 07/07/2005 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1046 | Aminocaproic acid | 1964 US | NDA 015197 | y | y | yes | 06/03/1964 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1051 | Latanoprost | 1996 US | NDA 020597 | y | y | yes | 06/05/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1054 | Trichlormethiazide | 1960 US | NDA 012265 | y | y | yes | 03/09/1960 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1055 | Chlorthalidone | 1960 US | NDA 012283 | y | y | yes | 04/07/1960 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1059 | Pregabalin | 2004 US | NDA 021446 | y | y | yes | 12/30/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL106 | Fluconazole | 1990 US | NDA 019949 | y | y | yes | 01/29/1990 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1060 | Sodium phosphate, dibasic, anhydrous | 1957 US | NDA 010927 | y | y | unclear | 05/02/1957 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. The page is the radioactive form (P-32, I-131, N-13, F-18). Open Targets lists that form as a child of this card. |
| CHEMBL1064 | Simvastatin | 1991 US | NDA 019766 | y | y | yes | 12/23/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1065 | Methysergide | 1962 US | NDA 012516 | y | y | yes | 02/12/1962 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1068 | Oxcarbazepine | 2000 US | NDA 021014 | y | y | yes | 01/14/2000 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1069 | Valsartan | 1996 US | NDA 020665 | y | y | yes | 12/23/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL107 | Colchicine | 2009 US | NDA 022352 | y | y | yes | 07/29/2009 ORIG-1 Approval Type 7 - Drug Already Marketed without Approved NDA | FDA class Type 7: already marketed before it had an approved NDA. This is its first approval. |
| CHEMBL1070 | Nabumetone | 1991 US | NDA 019583 | y | y | yes | 12/24/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1071 | Oxaprozin | 1992 US | NDA 018841 | y | y | yes | 10/29/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1072 | Bumetanide | 1983 US | NDA 018225 | y | y | yes | 02/28/1983 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1073 | Glipizide | 1984 US | NDA 017783 | y | y | yes | 05/08/1984 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1075 | Moricizine | 1990 US | NDA 019753 | y | y | yes | 06/19/1990 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1076903 | Varenicline | 2006 US | NDA 021928 | y | y | yes | 05/10/2006 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1077 | Bromfenac | 2005 US | NDA 021664 | y | y | unclear | 03/24/2005 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1077896 | Ropivacaine | 1996 US | NDA 020533 | y | y | yes | 09/24/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1078178 | Momelotinib | 2023 US | NDA 216873 | y | y | yes | 09/15/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1079 | Tizanidine | 1996 US | NDA 020397 | y | y | yes | 11/27/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1079604 | Metaxalone | 1962 US | NDA 013217 | y | y | yes | 08/13/1962 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL108 | Carbamazepine | 1968 US | NDA 016608 | y | y | yes | 03/11/1968 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1082 | Amoxicillin | 1974 US | NDA 050459 | y | y | yes | 01/18/1974 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1082407 | Enzalutamide | 2012 US | NDA 203415 | y | y | yes | 08/31/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1083659 | Suvorexant | 2014 US | NDA 204569 | y | y | yes | 08/13/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1085 | Acetophenazine | 1961 US | NDA 012254 | y | y | yes | 04/05/1961 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1086440 | Triclabendazole | 2019 US | NDA 208711 | y | y | yes | 02/13/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1087 | Mepivacaine | 1960 US | NDA 012125 | y | y | unclear | 01/06/1960 ORIG-1 Approval Type 4 - New Combination | FDA class "Type 4 - New Combination": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL10878 | Agomelatine | 2009 EU | EPAR thymanax | y | y | yes | Marketing authorisation issued 19/02/2009 | EMA status: Withdrawn. |
| CHEMBL1088 | Mesoridazine | 1970 US | NDA 016774 | y | y | yes | 02/27/1970 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1089 | Phenelzine | 1961 US | NDA 011909 | y | y | yes | 06/09/1961 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1089318 | Opicapone | 2016 EU | EPAR ongentys | y | y | yes | Marketing authorisation issued 24/06/2016 |  |
| CHEMBL109 | Valproic acid | 1978 US | NDA 018081 | y | y | yes | 02/28/1978 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1090 | Vidarabine | 1976 US | NDA 050486 | y | y | yes | 11/26/1976 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1091 | Hydrocortisone acetate | 1951 US | NDA 008228 | y | y | unclear | 12/21/1951 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1091250 | Indigotindisulfonate | 2022 US | NDA 216264 | y | y | yes | 07/08/2022 ORIG-1 Approval Type 7 - Drug Already Marketed without Approved NDA | FDA class Type 7: already marketed before it had an approved NDA. This is its first approval. |
| CHEMBL1094 | Felbamate | 1993 US | NDA 020189 | y | y | yes | 07/29/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1094636 | Niraparib | 2017 US | NDA 208447 | y | y | yes | 03/27/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1094966 | Pirbuterol | 1986 US | NDA 019009 | y | y | yes | 12/30/1986 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1095 | Ethotoin | 1957 US | NDA 010841 | y | y | yes | 04/22/1957 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1095097 | Eplerenone | 2002 US | NDA 021437 | y | y | yes | 09/27/2002 ORIG-1 Approval Type 1 - New Molecular Entity UNKNOWN |  |
| CHEMBL1095777 | Indacaterol | 2009 EU | EPAR onbrez-breezhaler | y | y | yes | Marketing authorisation issued 29/11/2009 |  |
| CHEMBL1095930 | Cefuroxime axetil | 1983 US | NDA 050558 | y | y | yes | 10/19/1983 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "ZINACEF CEFUROXIME SODIUM EQ 750MG BASE/VIAL **Federal Register determ". |
| CHEMBL1096 | Amlexanox | 1996 US | NDA 020511 | y | y | yes | 12/17/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1096146 | Ponesimod | 2021 US | NDA 213498 | y | y | yes | 03/18/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1096562 | Methyl aminolevulinate | 2004 US | NDA 021415 | y | y | unclear | 07/27/2004 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1096882 | Fludarabine phosphate | 1991 US | NDA 020038 | y | y | yes | 04/18/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1096885 | Valrubicin | 1998 US | NDA 020892 | y | y | yes | 09/25/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1098 | Bupivacaine | 1972 US | NDA 016964 | y | y | yes | 10/03/1972 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1098319 | 2-mercaptoethanesulfonic acid | 1988 US | NDA 019884 | y | y | yes | 12/30/1988 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL11 | Imipramine | 1959 US | NDA 011836 | y | y | yes | 04/16/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL110 | Benznidazole | 2017 US | NDA 209570 | y | y | yes | 08/29/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1100 | Paramethadione | 1949 US | NDA 006800 | y | y | yes | 06/15/1949 ORIG-1 Approval |  |
| CHEMBL1101 | Biperiden | 1959 US | NDA 012003 | y | y | yes | 09/08/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1102 | Glutethimide | 1957 US | NDA 009519 | y | y | yes | 04/16/1957 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1103 | Furazolidone | 1958 US | NDA 011323 | y | y | unclear | 01/20/1958 ORIG-1 Approval Type 4 - New Combination | FDA class "Type 4 - New Combination": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1104 | Edrophonium | 1951 US | NDA 007959 | y | y | yes | 05/03/1951 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL110458 | Migalastat | 2016 EU | EPAR galafold | y | y | yes | Marketing authorisation issued 25/05/2016 |  |
| CHEMBL1106 | Epinastine | 2003 US | NDA 021565 | y | y | yes | 10/16/2003 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1107 | Halofantrine | 1992 US | NDA 020250 | y | y | yes | 07/24/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1108 | Droperidol | 1970 US | NDA 016796 | y | y | unclear | 06/11/1970 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1110 | Alosetron | 2000 US | NDA 021107 | y | y | yes | 02/09/2000 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1111 | Ambrisentan | 2007 US | NDA 022081 | y | y | yes | 06/15/2007 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1112 | Aripiprazole | 2002 US | NDA 021436 | y | y | yes | 11/15/2002 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1113 | Amoxapine | 1980 US | NDA 018021 | y | y | yes | 09/22/1980 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1115 | Pyridostigmine | 1955 US | NDA 009829 | y | y | yes | 04/06/1955 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1117 | Idarubicin | 1990 US | NDA 050661 | y | y | yes | 09/27/1990 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1118 | Desvenlafaxine | 2008 US | NDA 021992 | y | y | yes | 02/29/2008 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL112 | Acetaminophen | 1968 US | NDA 016401 | y | y | unclear | 11/07/1968 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1123 | Dicyclomine | 1950 US | NDA 007409 | y | y | yes | 05/11/1950 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1129 | Trifluridine | 1980 US | NDA 018299 | y | y | yes | 04/10/1980 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL113 | Caffeine | 1999 US | NDA 020793 | y | y | unclear | 09/21/1999 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1131 | Acitretin | 1996 US | NDA 019821 | y | y | unclear | 10/28/1996 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL11359 | Cisplatin | 1978 US | NDA 018057 | y | y | yes | 12/19/1978 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1136 | Telithromycin | 2001 EU | EPAR ketek | y | y | yes | Marketing authorisation issued 09/07/2001 | EMA status: Withdrawn. |
| CHEMBL1138 | Ezetimibe | 2002 US | NDA 021445 | y | y | yes | 10/25/2002 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1139 | Epoprostenol | 1995 US | NDA 020444 | y | y | yes | 09/20/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL114 | Saquinavir | 1995 US | NDA 020628 | y | y | yes | 12/06/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1141 | Potassium iodide | 1979 US | NDA 018307 | y | y | yes | 11/09/1979 ORIG-1 Approval |  |
| CHEMBL1144 | Pravastatin | 1991 US | NDA 019898 | y | y | yes | 10/31/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1148 | Torsemide | 1993 US | NDA 020136 | y | y | yes | 08/23/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1149 | Levocarnitine | 1985 US | NDA 018948 | y | y | yes | 12/27/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL115 | Indinavir anhydrous | 1996 US | NDA 020685 | y | y | yes | 03/13/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1152 | Prednisolone acetate | 1955 US | NDA 010255 | y | y | unclear | 05/22/1955 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1159 | Pinacidil anhydrous | 1989 US | NDA 019456 | y | y | yes | 12/28/1989 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1159650 | Clobetasol propionate | 1985 US | NDA 019322 | y | y | yes | 12/27/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL116 | Amprenavir | 1999 US | NDA 021007 | y | y | yes | 04/15/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1160819 | Ammonia solution, strong | 2007 US | NDA 022119 | y | y | yes | 08/23/2007 ORIG-1 Approval Type 1 - New Molecular Entity | The page is the radioactive form (P-32, I-131, N-13, F-18). Open Targets lists that form as a child of this card. |
| CHEMBL1161 | Mometasone furoate | 1987 US | NDA 019543 | y | y | yes | 04/30/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1161681 | Nitrous acid | 2012 US | NDA 203922 | y | y | unclear | 02/14/2012 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1163 | Atazanavir | 2003 US | NDA 021567 | y | y | yes | 06/20/2003 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1164729 | Febuxostat | 2008 EU | EPAR adenuric | y | y | yes | Marketing authorisation issued 21/04/2008 |  |
| CHEMBL1165 | Moexipril | 1995 US | NDA 020312 | y | y | yes | 04/19/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1165268 | Iodipamide | 1954 US | NDA 009321 | y | y | unclear | 04/27/1954 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1166 | Argatroban | 2000 US | NDA 020883 | y | y | yes | 06/30/2000 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1167 | Spectinomycin | 1971 US | NDA 050347 | y | y | yes | 06/30/1971 ORIG-1 Approval |  |
| CHEMBL1168 | Ramipril | 1991 US | NDA 019901 | y | y | yes | 01/28/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1171837 | Ponatinib | 2012 US | NDA 203469 | y | y | yes | 12/14/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1172 | Desloratadine | 2001 US | NDA 021165 | y | y | yes | 12/21/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL117287 | Prucalopride | 2009 EU | EPAR resolor | y | y | yes | Marketing authorisation issued 14/10/2009 |  |
| CHEMBL1173055 | Rucaparib | 2016 US | NDA 209115 | y | y | yes | 12/19/2016 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1173655 | Afatinib | 2013 US | NDA 201292 | y | y | yes | 07/12/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1174 | Eptifibatide | 1998 US | NDA 020718 | y | y | yes | 05/18/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1175 | Duloxetine | 2004 US | NDA 021427 | y | y | yes | 08/03/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL117785 | Tetrabenazine | 2008 US | NDA 021894 | y | y | yes | 08/15/2008 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL118 | Celecoxib | 1998 US | NDA 020998 | y | y | yes | 12/31/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1180725 | Propantheline | 1953 US | NDA 008732 | y | y | yes | 04/02/1953 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1183349 | Isavuconazonium | 2015 US | NDA 207500 | y | y | yes | 03/06/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1185 | Zolmitriptan | 1997 US | NDA 020768 | y | y | yes | 11/25/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1186579 | Methylnaltrexone | 2008 US | NDA 021964 | y | y | yes | 04/24/2008 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1186610 | Anisotropine | 1962 US | NDA 013428 | y | y | unclear | 11/23/1962 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1187833 | Umeclidinium | 2014 US | NDA 205382 | y | y | unclear | 04/30/2014 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1189432 | Olopatadine | 1996 US | NDA 020688 | y | y | yes | 12/18/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1189679 | Palonosetron | 2003 US | NDA 021372 | y | y | yes | 07/25/2003 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL119 | Trimetrexate | 1993 US | NDA 020326 | y | y | yes | 12/17/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1194 | Prilocaine | 1965 US | NDA 014763 | y | y | yes | 11/18/1965 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1194325 | Aclidinium | 2012 US | NDA 202450 | y | y | yes | 07/23/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1194666 | Diethylpropion | 1959 US | NDA 011722 | y | y | yes | 08/06/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1199324 | Fosaprepitant | 2008 US | NDA 022023 | y | y | yes | 01/25/2008 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL12 | Diazepam | 1963 US | NDA 013263 | y | y | yes | 11/15/1963 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200335 | Testosterone enanthate | 1953 US | NDA 009165 | y | y | unclear | 12/24/1953 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1200346 | Gadodiamide | 1993 US | NDA 020123 | y | y | yes | 01/08/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200356 | Cyclacillin | 1979 US | NDA 050509 | y | y | unclear | 09/13/1979 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1200359 | Sulfameter | 1966 US | NDA 016000 | y | y | yes | 07/01/1966 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200368 | Bentiromide | 1983 US | NDA 018366 | y | y | yes | 12/29/1983 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200370 | Benzoyl peroxide | 2022 US | NDA 214510 | y | y | yes | 04/22/2022 ORIG-1 Approval |  |
| CHEMBL1200374 | Exemestane | 1999 US | NDA 020753 | y | y | yes | 10/21/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200375 | Edetate calcium disodium anhydrous | 1953 US | NDA 008922 | y | y | yes | 07/16/1953 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "CALCIUM DISODIUM VERSENATE EDETATE CALCIUM DISODIUM 200MG/ML **Federal". |
| CHEMBL1200376 | Betamethasone benzoate | 1961 US | NDA 012657 | y | y | yes | 04/17/1961 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "CELESTONE BETAMETHASONE 0.6MG TABLET;ORAL Discontinued None No No ". |
| CHEMBL1200384 | Betamethasone dipropionate | 1961 US | NDA 012657 | y | y | yes | 04/17/1961 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "CELESTONE BETAMETHASONE 0.6MG TABLET;ORAL Discontinued None No No ". |
| CHEMBL1200386 | Prednicarbate | 1991 US | NDA 019568 | y | y | unclear | 09/23/1991 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1200391 | Tromethamine | 1965 US | NDA 013025 | y | y | unclear | 12/16/1965 ORIG-1 Approval Type 4 - New Combination | FDA class "Type 4 - New Combination": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1200430 | Estradiol acetate | 1954 US | NDA 009402 | y | y | yes | 07/15/1954 ORIG-1 Approval | Page names a different salt, ester or name: "DELESTROGEN ESTRADIOL VALERATE 10MG/ML INJECTABLE;INJECTION Prescripti". |
| CHEMBL1200431 | Gadopentetate dimeglumine | 1988 US | NDA 019596 | y | y | yes | 06/02/1988 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200438 | Tioconazole | 1983 US | NDA 018682 | y | y | yes | 02/18/1983 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200453 | Docosanol | 2000 US | NDA 020941 | y | y | yes | 07/25/2000 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200457 | Gadoversetamide | 1999 US | NDA 020937 | y | y | yes | 12/08/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200458 | Potassium citrate anhydrous | 1985 US | NDA 019071 | y | y | unclear | 08/30/1985 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1200468 | Malathion | 1982 US | NDA 018613 | y | y | yes | 08/02/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200472 | Quazepam | 1985 US | NDA 018708 | y | y | yes | 12/27/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200490 | Cetrorelix | 1999 EU | EPAR cetrotide | y | y | yes | Marketing authorisation issued 12/04/1999 |  |
| CHEMBL1200500 | Beclomethasone dipropionate | 1976 US | NDA 017573 | y | y | yes | 05/12/1976 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200507 | Iodixanol | 1996 US | NDA 020351 | y | y | yes | 03/22/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200515 | Deserpidine | 1957 US | NDA 010796 | y | y | yes | 04/19/1957 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200535 | Thallous chloride TL 201 | 1977 US | NDA 017806 | y | y | yes | 12/16/1977 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200538 | Betamethasone acetate | 1961 US | NDA 012657 | y | y | yes | 04/17/1961 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "CELESTONE BETAMETHASONE 0.6MG TABLET;ORAL Discontinued None No No ". |
| CHEMBL1200545 | Diflorasone diacetate | 1977 US | NDA 017741 | y | y | yes | 09/14/1977 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200558 | Bacitracin | 1948 US | ANDA 060734 | y | y | unclear | 09/08/1948 ORIG-1 Approval | The page is an ANDA (generic-type application). SOURCES.md says only NDA and BLA applications count and ANDAs are never used as the year. This is an old antibiotic record, which SOURCES.md says may be the historical original approval. |
| CHEMBL1200571 | Gadobenate dimeglumine | 2004 US | NDA 021357 | y | y | yes | 11/23/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200574 | Sodium chloride | 1970 US | NDA 016733 | y | y | unclear | 08/12/1970 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1200585 | Oxymetholone | 1972 US | NDA 016848 | y | y | unclear | 01/18/1972 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1200593 | Gadoteridol | 1992 US | NDA 020131 | y | y | yes | 11/16/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200596 | Chloroxine | 1976 US | NDA 017594 | y | y | yes | 10/19/1976 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200604 | Tropicamide | 1960 US | NDA 012111 | y | y | yes | 02/23/1960 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200614 | Ioversol | 1988 US | NDA 019710 | y | y | yes | 12/30/1988 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200617 | Rimexolone | 1994 US | NDA 020474 | y | y | yes | 12/30/1994 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200622 | Paricalcitol | 1998 US | NDA 020819 | y | y | yes | 04/17/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200627 | Propiolactone | 1959 US | NDA 011657 | y | y | yes | 06/12/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200656 | Natamycin | 1978 US | NDA 050514 | y | y | unclear | 10/30/1978 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1200666 | Calcipotriene | 1993 US | NDA 020273 | y | y | yes | 12/29/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200668 | Calcium chloride | 2000 US | NDA 021117 | y | y | unclear | 01/28/2000 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1200679 | Zinc chloride | 1986 US | NDA 018959 | y | y | unclear | 06/26/1986 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1200680 | Selenium sulfide | 1951 US | NDA 007936 | y | y | unclear | 05/17/1951 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1200686 | Pimecrolimus | 2001 US | NDA 021302 | y | y | yes | 12/13/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200688 | Erythromycin ethylsuccinate | 1965 US | NDA 050207 | y | y | yes | 04/02/1965 ORIG-1 Approval |  |
| CHEMBL1200689 | Nitric oxide | 1999 US | NDA 020845 | y | y | yes | 12/23/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200692 | Olmesartan medoxomil | 2002 US | NDA 021286 | y | y | yes | 04/25/2002 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200696 | Potassium perchlorate | 1974 US | NDA 017551 | y | y | yes | 11/21/1974 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200711 | Omega-3-acid ethyl esters | 2004 US | NDA 021654 | y | y | yes | 11/10/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200727 | Rubidium chloride RB 82 | 1989 US | NDA 019414 | y | y | yes | 12/29/1989 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200732 | Amcinonide | 1979 US | NDA 018116 | y | y | yes | 10/18/1979 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200770 | Iocetamic acid | 1973 US | NDA 017129 | y | y | yes | 05/16/1973 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200790 | Methyprylon | 1955 US | NDA 009660 | y | y | yes | 01/18/1955 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200799 | Travoprost | 2001 US | NDA 021257 | y | y | yes | 03/16/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200800 | Calcium acetate | 1990 US | NDA 019976 | y | y | unclear | 12/10/1990 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1200802 | Talbutal | 1954 US | NDA 009410 | y | y | yes | 09/21/1954 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200810 | Doxercalciferol | 1999 US | NDA 020862 | y | y | yes | 06/09/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200823 | Iron sucrose | 2000 US | NDA 021135 | y | y | unclear | 11/06/2000 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1200826 | Lithium carbonate | 1970 US | NDA 016782 | y | y | yes | 04/06/1970 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200845 | Halcinonide | 1974 US | NDA 017556 | y | y | yes | 11/27/1974 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200854 | Fluphenazine decanoate | 1959 US | NDA 012034 | y | y | yes | 09/09/1959 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "PERMITIL FLUPHENAZINE HYDROCHLORIDE 0.25MG TABLET;ORAL Discontinued No". |
| CHEMBL1200857 | Technetium TC 99M tetrofosmin | 1996 US | NDA 020372 | y | y | yes | 02/09/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200862 | Metyrosine | 1979 US | NDA 017871 | y | y | yes | 10/03/1979 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200865 | Loteprednol etabonate | 1998 US | NDA 020583 | y | y | yes | 03/09/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200878 | Triamcinolone hexacetonide | 1969 US | NDA 016466 | y | y | unclear | 07/29/1969 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1200907 | Trilostane | 1984 US | NDA 018719 | y | y | yes | 12/31/1984 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200908 | Halobetasol propionate | 1990 US | NDA 019968 | y | y | yes | 12/17/1990 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200928 | Zinc acetate anhydrous | 1997 US | NDA 020458 | y | y | unclear | 01/28/1997 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. openFDA (read for this audit) lists a same-ingredient chloride-salt application approved 1986-06-26 (NDA018959), earlier than this year. Whether chloride, sulfate and acetate count as one moiety depends on the build's strip list, which this audit did not see. |
| CHEMBL1200929 | Zinc sulfate | 1987 US | NDA 019229 | y | y | unclear | 05/05/1987 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. openFDA (read for this audit) lists a same-ingredient chloride-salt application approved 1986-06-26 (NDA018959), earlier than this year. Whether chloride, sulfate and acetate count as one moiety depends on the build's strip list, which this audit did not see. |
| CHEMBL1200931 | Technetium TC 99M medronate | 1977 US | NDA 017972 | y | y | unclear | 12/16/1977 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1200932 | Iopamidol | 1985 US | NDA 018735 | y | y | yes | 12/31/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200953 | Hydrocortisone probutate | 1951 US | NDA 008228 | y | y | unclear | 12/21/1951 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. Page names a different salt, ester or name: "HYDROCORTONE HYDROCORTISONE ACETATE 25MG/ML INJECTABLE;INJECTION Disco". |
| CHEMBL1200963 | Bimatoprost | 2001 US | NDA 021275 | y | y | yes | 03/16/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200969 | Dutasteride | 2001 US | NDA 021319 | y | y | yes | 11/20/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200971 | Cephaloglycin | 1970 US | NDA 050219 | y | y | yes | 06/12/1970 ORIG-1 Approval |  |
| CHEMBL1200983 | Gallium nitrate | 1991 US | NDA 019961 | y | y | yes | 01/17/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1200986 | Haloperidol decanoate | 1967 US | NDA 015921 | y | y | yes | 04/12/1967 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "HALDOL HALOPERIDOL 0.5MG **Federal Register determination that product". |
| CHEMBL1200989 | Alclometasone dipropionate | 1982 US | NDA 018702 | y | y | yes | 12/14/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201 | Thiothixene | 1967 US | NDA 016584 | y | y | yes | 07/24/1967 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201010 | Fludrocortisone acetate | 1955 US | NDA 010060 | y | y | unclear | 08/18/1955 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201012 | Flurandrenolide | 1963 US | NDA 013790 | y | y | unclear | 03/19/1963 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201016 | Cefpodoxime proxetil | 1992 US | NDA 050674 | y | y | yes | 08/07/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201046 | Ceforanide | 1984 US | NDA 050554 | y | y | yes | 05/24/1984 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201056 | Sulfacytine | 1975 US | NDA 017569 | y | y | yes | 09/12/1975 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201058 | Potassium acetate | 1984 US | NDA 018896 | y | y | unclear | 07/20/1984 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201087 | Cabergoline | 1996 US | NDA 020664 | y | y | yes | 12/23/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201096 | Krypton KR 81M | 1980 US | NDA 018088 | y | y | unclear | 06/12/1980 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201101 | Testosterone cypionate | 1953 US | NDA 009165 | y | y | unclear | 12/24/1953 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. Page names a different salt, ester or name: "DELATESTRYL TESTOSTERONE ENANTHATE 200MG/ML **Federal Register determi". |
| CHEMBL1201109 | Desonide | 1972 US | NDA 017010 | y | y | yes | 01/04/1972 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201112 | Nelarabine | 2005 US | NDA 021877 | y | y | yes | 10/28/2005 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201129 | Decitabine | 2006 US | NDA 021790 | y | y | yes | 05/02/2006 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201134 | Lubiprostone | 2006 US | NDA 021908 | y | y | yes | 01/31/2006 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201139 | Megestrol acetate | 1971 US | NDA 016979 | y | y | yes | 08/18/1971 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201165 | Quinestrol | 1996 US | NDA 016768 | y | y | yes | 04/26/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201168 | Isocarboxazid | 1959 US | NDA 011961 | y | y | yes | 07/01/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201173 | Medrysone | 1969 US | NDA 016624 | y | y | yes | 11/28/1969 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201182 | Temsirolimus | 2007 US | NDA 022088 | y | y | yes | 05/30/2007 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201185 | Lanreotide | 2007 US | NDA 022074 | y | y | yes | 08/30/2007 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201191 | Levocetirizine | 2007 US | NDA 022064 | y | y | unclear | 05/25/2007 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201192 | Armodafinil | 2007 US | NDA 021875 | y | y | unclear | 06/15/2007 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201195 | Cefmetazole | 1989 US | NDA 050637 | y | y | yes | 12/11/1989 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201196 | Sertaconazole | 2003 US | NDA 021385 | y | y | yes | 12/10/2003 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201198 | Pemirolast | 1999 US | NDA 021079 | y | y | yes | 09/24/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201199 | Leuprolide | 1985 US | NDA 019010 | y | y | yes | 04/09/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201201 | Methamphetamine | 1943 US | NDA 005378 | y | y | yes | 12/31/1943 ORIG-1 Approval |  |
| CHEMBL1201202 | Fondaparinux | 2001 US | NDA 021345 | y | y | yes | 12/07/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201203 | Benztropine | 1954 US | NDA 009193 | y | y | yes | 03/05/1954 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201204 | Cefpiramide | 1989 US | NDA 050633 | y | y | yes | 01/31/1989 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201206 | Pipecuronium | 1990 US | NDA 019638 | y | y | yes | 06/26/1990 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201207 | Betamethasone phosphoric acid | 1961 US | NDA 012657 | y | y | yes | 04/17/1961 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "CELESTONE BETAMETHASONE 0.6MG TABLET;ORAL Discontinued None No No ". |
| CHEMBL1201210 | Propiomazine | 1960 US | NDA 012382 | y | y | yes | 12/05/1960 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201212 | Midodrine | 1996 US | NDA 019815 | y | y | yes | 09/06/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201216 | Dapiprazole | 1990 US | NDA 019849 | y | y | yes | 12/31/1990 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201219 | Vecuronium | 1984 US | NDA 018776 | y | y | yes | 04/30/1984 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201220 | Diatrizoic acid | 1954 US | NDA 009561 | y | y | yes | 11/26/1954 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201222 | Lisdexamfetamine | 2007 US | NDA 021977 | y | y | yes | 02/23/2007 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201224 | Cefmenoxime | 1987 US | NDA 050571 | y | y | yes | 12/30/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201227 | Cycrimine | 1953 US | NDA 008951 | y | y | yes | 07/22/1953 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201229 | Demecarium | 1959 US | NDA 011860 | y | y | yes | 08/05/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201231 | Prednisolone phosphoric acid | 1955 US | NDA 010255 | y | y | unclear | 05/22/1955 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. Page names a different salt, ester or name: "METICORTELONE PREDNISOLONE ACETATE 25MG/ML INJECTABLE;INJECTION Discon". |
| CHEMBL1201232 | Isopropamide | 1957 US | NDA 010744 | y | y | unclear | 10/09/1957 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201233 | Methyldopate | 1962 US | NDA 013401 | y | y | unclear | 12/20/1962 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201234 | Mephentermine | 1951 US | NDA 008248 | y | y | unclear | 12/29/1951 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201236 | Carbidopa anhydrous | 1977 US | NDA 017830 | y | y | unclear | 04/25/1977 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201237 | Levobunolol | 1985 US | NDA 019219 | y | y | yes | 12/19/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201239 | Iodamide | 1978 US | NDA 017902 | y | y | unclear | 07/25/1978 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201243 | Ipodate | 1962 US | NDA 012968 | y | y | unclear | 03/15/1962 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201244 | Rocuronium | 1994 US | NDA 020214 | y | y | yes | 03/17/1994 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201247 | Goserelin | 1989 US | NDA 019726 | y | y | yes | 12/29/1989 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201248 | Cisatracurium | 1995 US | NDA 020551 | y | y | unclear | 12/15/1995 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201250 | Benzquinamide | 1974 US | NDA 016820 | y | y | yes | 03/12/1974 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201251 | Arbutamine | 1997 US | NDA 020420 | y | y | yes | 09/12/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201255 | Histrelin | 1991 US | NDA 019836 | y | y | yes | 12/24/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201256 | Trimethobenzamide | 1974 US | NDA 017530 | y | y | unclear | 07/12/1974 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201260 | Bethanidine | 1981 US | NDA 017675 | y | y | yes | 05/29/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201261 | Tyropanoic acid | 1969 US | NDA 013731 | y | y | yes | 10/24/1969 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201262 | Dipivefrin | 1980 US | NDA 018239 | y | y | unclear | 05/02/1980 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201263 | Hydrocortamate | 1956 US | NDA 010554 | y | y | yes | 10/15/1956 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201264 | Methantheline | 1951 US | NDA 007390 | y | y | yes | 07/03/1951 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201265 | Methylprednisolone hemisuccinate | 1957 US | NDA 011153 | y | y | yes | 10/24/1957 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "MEDROL METHYLPREDNISOLONE 4MG TABLET;ORAL Prescription AB Yes No MEDRO". |
| CHEMBL1201266 | Lodoxamide | 1993 US | NDA 020191 | y | y | yes | 09/23/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201270 | Methenamine | 1967 US | NDA 016151 | y | y | unclear | 07/05/1967 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201271 | Buclizine | 1957 US | NDA 010911 | y | y | unclear | 04/08/1957 ORIG-1 Approval Type 4 - New Combination | FDA class "Type 4 - New Combination": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201281 | Chloramphenicol succinic acid | 1951 US | NDA 050143 | y | y | yes | 06/01/1951 ORIG-1 Approval | Page names a different salt, ester or name: "CHLOROMYCETIN CHLORAMPHENICOL 25MG/VIAL FOR SOLUTION;OPHTHALMIC Discon". |
| CHEMBL1201284 | Cinacalcet | 2004 US | NDA 021688 | y | y | yes | 03/08/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201288 | Dantrolene | 1974 US | NDA 017443 | y | y | yes | 01/15/1974 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201289 | Clindamycin palmitate | 1970 US | NDA 050162 | y | y | yes | 02/22/1970 ORIG-1 Approval | Page names a different salt, ester or name: "CLEOCIN HYDROCHLORIDE CLINDAMYCIN HYDROCHLORIDE EQ 75MG BASE CAPSULE;O". |
| CHEMBL1201293 | Acamprosate | 2004 US | NDA 021431 | y | y | yes | 07/29/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201295 | Bitolterol | 1984 US | NDA 018770 | y | y | yes | 12/28/1984 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201300 | Iothalamic acid | 1962 US | NDA 013295 | y | y | yes | 08/16/1962 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "CONRAY IOTHALAMATE MEGLUMINE 60% INJECTABLE;INJECTION Discontinued Non". |
| CHEMBL1201302 | Dexamethasone phosphoric acid | 1958 US | NDA 011664 | y | y | yes | 10/30/1958 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "DECADRON DEXAMETHASONE 0.5MG **Federal Register determination that pro". |
| CHEMBL1201304 | Indocyanine green acid form | 1959 US | NDA 011525 | y | y | yes | 02/09/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201309 | Nafarelin | 1990 US | NDA 019886 | y | y | yes | 02/13/1990 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201314 | Valganciclovir | 2001 US | NDA 021304 | y | y | unclear | 03/29/2001 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201319 | Metaraminol | 1954 US | NDA 009509 | y | y | unclear | 09/29/1954 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201320 | Esomeprazole | 2001 US | NDA 021153 | y | y | unclear | 02/20/2001 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201325 | Hexocyclium | 1957 US | NDA 010599 | y | y | yes | 02/13/1957 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201329 | Trimethaphan | 1954 US | NDA 008983 | y | y | yes | 04/26/1954 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201334 | Triptorelin | 2000 US | NDA 020715 | y | y | yes | 06/15/2000 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201335 | Glycopyrronium | 1961 US | NDA 012827 | y | y | yes | 08/11/1961 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "ROBINUL GLYCOPYRROLATE 1MG TABLET;ORAL Prescription AA Yes No ROBINUL ". |
| CHEMBL1201336 | Fosphenytoin | 1996 US | NDA 020450 | y | y | yes | 08/05/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201341 | Echothiophate | 1960 US | NDA 011963 | y | y | yes | 06/27/1960 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201345 | Tetradecyl sulfuric acid | 1946 US | NDA 005970 | y | y | yes | 08/13/1946 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201346 | Balsalazide | 2000 US | NDA 020610 | y | y | yes | 07/18/2000 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201348 | Menadiol diphosphoric acid | 1941 US | NDA 003718 | y | y | yes | 07/15/1941 ORIG-1 Approval |  |
| CHEMBL1201354 | Tridihexethyl | 1954 US | NDA 009489 | y | y | yes | 09/15/1954 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201356 | Methylergonovine | 1946 US | NDA 006035 | y | y | yes | 11/19/1946 ORIG-1 Approval |  |
| CHEMBL1201361 | Alclometasone | 1982 US | NDA 018702 | y | y | yes | 12/14/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201362 | Clobetasol | 1985 US | NDA 019322 | y | y | yes | 12/27/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201396 | Fluticasone | 1990 US | NDA 019957 | y | y | yes | 12/14/1990 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201414 | Tinzaparin sodium | 2000 US | NDA 020484 | y | y | yes | 07/14/2000 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201419 | Lutropin alfa | 2000 EU | EPAR luveris | y | y | yes | Marketing authorisation issued 29/11/2000 |  |
| CHEMBL1201420 | Urokinase | 1978 US | BLA 021846 | y | y | yes | 01/16/1978 ORIG-1 Approval |  |
| CHEMBL1201421 | Pegaptanib sodium | 2004 US | NDA 021756 | y | y | yes | 09/17/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201431 | Dornase alfa | 1993 US | BLA 103532 | y | y | yes | 12/30/1993 ORIG-1 Approval |  |
| CHEMBL1201438 | Aldesleukin | 1992 US | BLA 103293 | y | y | yes | 05/05/1992 ORIG-1 Approval |  |
| CHEMBL1201439 | Basiliximab | 1998 US | BLA 103764 | y | y | yes | 05/12/1998 ORIG-1 Approval |  |
| CHEMBL1201446 | Bentoquatam | 1996 US | NDA 020532 | y | y | yes | 08/26/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201447 | Calfactant | 1998 US | BLA 020521 | y | y | yes | 07/01/1998 ORIG-1 Approval |  |
| CHEMBL1201451 | Albumin human | 1942 US | Purple Book 101138 | y | y | yes | BLA 101138 Albuked Original, October 21, 1942 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL1201457 | Cellulose sodium phosphate | 1982 US | NDA 018757 | y | y | yes | 12/28/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201458 | Ethiodized oil | 1954 US | NDA 009190 | y | y | yes | 03/31/1954 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201460 | Dalteparin sodium | 1994 US | NDA 020287 | y | y | yes | 12/22/1994 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201464 | Choriogonadotropin alfa | 2000 US | BLA 021149 | y | y | yes | 09/20/2000 ORIG-1 Approval |  |
| CHEMBL1201466 | Estrogens, conjugated synthetic a | 1999 US | NDA 020992 | y | y | unclear | 03/24/1999 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201467 | Synthetic conjugated estrogens, b | 2004 US | NDA 021443 | y | y | unclear | 05/10/2004 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. Page names a different salt, ester or name: "ENJUVIA ESTROGENS, CONJUGATED SYNTHETIC B 0.3MG TABLET;ORAL Discontinu". |
| CHEMBL1201471 | Hydroxypropyl cellulose | 1981 US | NDA 018771 | y | y | unclear | 06/01/1981 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201472 | Icodextrin | 2002 US | NDA 021321 | y | y | yes | 12/20/2002 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201474 | Colestipol hydrochloride | 1977 US | NDA 017563 | y | y | yes | 04/04/1977 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201476 | Enoxaparin sodium | 1993 US | NDA 020164 | y | y | yes | 03/29/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201477 | Polyestradiol phosphate | 1957 US | NDA 010753 | y | y | yes | 04/17/1957 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201479 | Polyethylene glycol 3350 | 1999 US | NDA 020698 | y | y | unclear | 02/18/1999 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201481 | Porfimer sodium | 1995 US | NDA 020451 | y | y | yes | 12/27/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201484 | Sodium polystyrene sulfonate | 1958 US | NDA 011287 | y | y | yes | 06/05/1958 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201485 | Soybean oil | 1975 US | NDA 017643 | y | y | unclear | 10/07/1975 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201492 | Sevelamer hydrochloride | 1998 US | NDA 020926 | y | y | yes | 10/30/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201493 | Simethicone-cellulose | 1998 US | NDA 020773 | y | y | unclear | 10/29/1998 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201494 | Sodium ferric gluconate complex | 1999 US | NDA 020955 | y | y | yes | 02/18/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201496 | Insulin aspart | 1999 EU | EPAR novorapid | y | y | yes | Marketing authorisation issued 07/09/1999 |  |
| CHEMBL1201497 | Insulin glargine | 2000 US | BLA 021081 | y | y | yes | 04/20/2000 ORIG-1 Approval |  |
| CHEMBL1201498 | Amino acids | 1971 US | NDA 016822 | y | y | unclear | 09/24/1971 ORIG-1 Approval Type 4 - New Combination | FDA class "Type 4 - New Combination": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201502 | Ferumoxides | 1996 US | NDA 020416 | y | y | yes | 08/30/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201503 | Ferumoxsil | 1996 US | NDA 020410 | y | y | yes | 12/06/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201506 | Gemtuzumab ozogamicin | 2017 US | BLA 761060 | y | y | yes | 09/01/2017 ORIG-1 Approval |  |
| CHEMBL1201507 | Glatiramer acetate | 1996 US | NDA 020622 | y | y | yes | 12/20/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201512 | Fomivirsen sodium | 1998 US | NDA 020961 | y | y | yes | 08/26/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201513 | Heparin calcium | 1939 US | NDA 000552 | y | y | yes | 02/09/1939 ORIG-1 Approval | Page names a different salt, ester or name: "HEPARIN SODIUM HEPARIN SODIUM 1,000 UNITS/ML INJECTABLE;INJECTION Disc". |
| CHEMBL1201514 | Pegademase bovine | 1990 US | BLA 019818 | y | y | yes | 03/21/1990 ORIG-1 Approval |  |
| CHEMBL1201515 | Pegvisomant | 2002 EU | EPAR somavert | y | y | yes | Marketing authorisation issued 12/11/2002 |  |
| CHEMBL1201516 | Pentosan polysulfate sodium | 1996 US | NDA 020193 | y | y | yes | 09/26/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201520 | Urofollitropin | 1986 US | NDA 019415 | y | y | unclear | 09/18/1986 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201529 | Technetium TC 99M sulfur colloid | 1974 US | NDA 016923 | y | y | unclear | 06/10/1974 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201533 | Thyrotropin alfa | 1998 US | BLA 020898 | y | y | yes | 11/30/1998 ORIG-1 Approval |  |
| CHEMBL1201534 | Danaparoid sodium | 1996 US | NDA 020430 | y | y | yes | 12/24/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201538 | Insulin lispro | 1996 US | Purple Book 020563 | y | y | yes | BLA 020563 Humalog Original, June 14, 1996 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL1201544 | Iron dextran | 1957 US | NDA 010787 | y | y | unclear | 04/25/1957 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201549 | Teriparatide acetate | 1987 US | Orphan database | y | y | yes | Marketing Approval Date: 12/23/1987 | FDA orphan-drug page for Parathar (generic name teriparatide), an orphan diagnostic agent. Not Drugs@FDA (which, per SOURCES.md, has no date for NDA 019498). The same page serves both teriparatide cards. |
| CHEMBL1201550 | Denileukin diftitox | 1999 US | BLA 103767 | y | y | yes | 02/05/1999 ORIG-1 Approval |  |
| CHEMBL1201554 | Antithrombin alfa | 2006 EU | EPAR atryn | y | y | yes | Marketing authorisation issued 28/07/2006 | EMA status: Withdrawn. |
| CHEMBL1201556 | Becaplermin | 1997 US | BLA 103691 | y | y | yes | 12/16/1997 ORIG-1 Approval |  |
| CHEMBL1201557 | Interferon alfacon-1 | 1999 EU | EPAR infergen | y | y | yes | Marketing authorisation issued 01/02/1999 | EMA status: Withdrawn. |
| CHEMBL1201558 | Interferon alfa-2b | 1986 US | BLA 103132 | y | y | yes | 06/04/1986 ORIG-1 Approval |  |
| CHEMBL1201560 | Peginterferon alfa-2a | 2002 US | BLA 103964 | y | y | yes | 10/16/2002 ORIG-1 Approval |  |
| CHEMBL1201561 | Peginterferon alfa-2b | 2000 EU | EPAR pegintron | y | y | yes | Marketing authorisation issued 24/05/2000 | EMA status: Withdrawn. |
| CHEMBL1201562 | Interferon beta-1a | 1996 US | BLA 103628 | y | y | yes | 05/17/1996 ORIG-1 Approval |  |
| CHEMBL1201563 | Interferon beta-1b | 1993 US | BLA 103471 | y | y | yes | 07/23/1993 ORIG-1 Approval |  |
| CHEMBL1201564 | Interferon gamma-1b | 1999 US | BLA 103836 | y | y | yes | 02/25/1999 ORIG-1 Approval |  |
| CHEMBL1201565 | Epoetin alfa | 1989 US | BLA 103234 | y | y | yes | 06/01/1989 ORIG-1 Approval |  |
| CHEMBL1201566 | Darbepoetin alfa | 2001 US | BLA 103951 | y | y | yes | 09/17/2001 ORIG-1 Approval |  |
| CHEMBL1201567 | Filgrastim | 1991 US | BLA 103353 | y | y | yes | 02/20/1991 ORIG-1 Approval |  |
| CHEMBL1201568 | Pegfilgrastim | 2002 US | BLA 125031 | y | y | yes | 01/31/2002 ORIG-1 Approval |  |
| CHEMBL1201569 | Rimabotulinumtoxinb | 2000 US | BLA 103846 | y | y | yes | 12/08/2000 ORIG-1 Approval | Page names a different salt, ester or name: "MYOBLOC Botulinum Toxin Type B 5000IU/VIAL VIAL Prescription None No N". |
| CHEMBL1201570 | Anakinra | 2001 US | BLA 103950 | y | y | yes | 11/14/2001 ORIG-1 Approval |  |
| CHEMBL1201571 | Alefacept | 2003 US | Purple Book 125036 | y | y | yes | BLA 125036 Amevive Original, January 30, 2003 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL1201572 | Etanercept | 1998 US | BLA 103795 | y | y | yes | 11/02/1998 ORIG-1 Approval |  |
| CHEMBL1201573 | Oprelvekin | 1997 US | Purple Book 103694 | y | y | yes | BLA 103694 Neumega Original, November 25, 1997 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL1201576 | Rituximab | 1997 US | BLA 103705 | y | y | yes | 11/26/1997 ORIG-1 Approval |  |
| CHEMBL1201577 | Cetuximab | 2004 US | BLA 125084 | y | y | yes | 02/12/2004 ORIG-1 Approval |  |
| CHEMBL1201580 | Adalimumab | 2002 US | BLA 125057 | y | y | yes | 12/31/2002 ORIG-1 Approval |  |
| CHEMBL1201581 | Infliximab | 1998 US | BLA 103772 | y | y | yes | 08/24/1998 ORIG-1 Approval |  |
| CHEMBL1201583 | Bevacizumab | 2004 US | BLA 125085 | y | y | yes | 02/26/2004 ORIG-1 Approval |  |
| CHEMBL1201584 | Abciximab | 1994 US | BLA 103575 | y | y | yes | 12/22/1994 ORIG-1 Approval |  |
| CHEMBL1201585 | Trastuzumab | 1998 US | BLA 103792 | y | y | yes | 09/25/1998 ORIG-1 Approval |  |
| CHEMBL1201586 | Palivizumab | 1998 US | BLA 103770 | y | y | yes | 06/19/1998 ORIG-1 Approval |  |
| CHEMBL1201587 | Alemtuzumab | 2001 US | BLA 103948 | y | y | yes | 05/07/2001 ORIG-1 Approval |  |
| CHEMBL1201589 | Omalizumab | 2003 US | BLA 103976 | y | y | yes | 06/20/2003 ORIG-1 Approval |  |
| CHEMBL1201591 | Corticorelin ovine triflutate | 1996 US | BLA 020162 | y | y | yes | 05/23/1996 ORIG-1 Approval |  |
| CHEMBL1201593 | Alteplase | 1987 US | BLA 103172 | y | y | yes | 11/13/1987 ORIG-1 Approval |  |
| CHEMBL1201594 | Rasburicase | 2001 EU | EPAR fasturtec | y | y | yes | Marketing authorisation issued 23/02/2001 |  |
| CHEMBL1201595 | Laronidase | 2003 US | BLA 125058 | y | y | yes | 04/30/2003 ORIG-1 Approval |  |
| CHEMBL1201605 | Daclizumab | 1999 EU | EPAR zenapax | y | y | yes | Marketing authorisation issued 26/02/1999 | EMA status: Withdrawn. |
| CHEMBL1201606 | Ibritumomab tiuxetan | 2002 US | BLA 125019 | y | y | yes | 02/19/2002 ORIG-1 Approval |  |
| CHEMBL1201607 | Natalizumab | 2004 US | BLA 125104 | y | y | yes | 11/23/2004 ORIG-1 Approval |  |
| CHEMBL1201609 | Corticotropin zinc hydroxide | 1955 US | NDA 009854 | y | y | unclear | 07/29/1955 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201610 | Corticotropin | 1950 US | NDA 007504 | y | y | yes | 07/03/1950 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201613 | Insulin glulisine | 2004 US | BLA 021629 | y | y | yes | 04/16/2004 ORIG-1 Approval |  |
| CHEMBL1201621 | Somatropin | 1986 US | BLA 019640 | y | y | yes | 10/16/1986 ORIG-1 Approval |  |
| CHEMBL1201622 | Poractant alfa | 1999 US | BLA 020744 | y | y | yes | 11/18/1999 ORIG-1 Approval |  |
| CHEMBL1201624 | Beractant | 1991 US | BLA 020032 | y | y | yes | 07/01/1991 ORIG-1 Approval |  |
| CHEMBL1201625 | Cholestyramine | 1973 US | NDA 016640 | y | y | unclear | 08/03/1973 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201631 | Insulin human | 1982 US | BLA 018780 | y | y | yes | 10/28/1982 ORIG-1 Approval |  |
| CHEMBL1201632 | Imiglucerase | 1994 US | BLA 020367 | y | y | yes | 05/23/1994 ORIG-1 Approval |  |
| CHEMBL1201649 | Estrogens, conjugated | 1942 US | NDA 004782 | y | y | yes | 05/08/1942 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201651 | Protamine sulfate | 1969 US | NDA 006460 | y | y | unclear | 08/13/1969 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201657 | Heparin sodium | 1939 US | NDA 000552 | y | y | yes | 02/09/1939 ORIG-1 Approval |  |
| CHEMBL1201660 | Safflower oil | 1979 US | NDA 018203 | y | y | yes | 05/16/1979 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201662 | Desirudin | 1997 EU | EPAR revasc | y | y | yes | Marketing authorisation issued 09/07/1997 | EMA status: Withdrawn. |
| CHEMBL1201666 | Lepirudin | 1997 EU | EPAR refludan | y | y | yes | Marketing authorisation issued 13/03/1997 | EMA status: Withdrawn. |
| CHEMBL1201668 | Nesiritide | 2001 US | NDA 020920 | y | y | yes | 08/10/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201670 | Sargramostim | 1991 US | BLA 103362 | y | y | yes | 03/05/1991 ORIG-1 Approval |  |
| CHEMBL1201688 | Fomivirsen | 1998 US | NDA 020961 | y | y | yes | 08/26/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201692 | Follitropin alfa | 1995 EU | EPAR gonal-f | y | y | yes | Marketing authorisation issued 20/10/1995 |  |
| CHEMBL1201716 | Mecasermin | 2005 US | BLA 021839 | y | y | yes | 08/30/2005 ORIG-1 Approval |  |
| CHEMBL1201718 | Hyaluronidase (human recombinant) | 2005 US | BLA 021859 | y | y | yes | 12/02/2005 ORIG-1 Approval | Page names a different salt, ester or name: "HYLENEX RECOMBINANT HYALURONIDASE RECOMBINANT HUMAN 150 UNITS/ML INJEC". |
| CHEMBL1201723 | Sinecatechins | 2006 US | NDA 021902 | y | y | yes | 10/31/2006 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201724 | Povidone-iodine | 1985 US | NDA 019240 | y | y | unclear | 11/29/1985 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201746 | Pralatrexate | 2009 US | NDA 022468 | y | y | yes | 09/24/2009 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201747 | Alcaftadine | 2010 US | NDA 022134 | y | y | yes | 07/28/2010 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201748 | Cabazitaxel | 2010 US | NDA 201023 | y | y | yes | 06/17/2010 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201749 | Difluprednate | 2008 US | NDA 022212 | y | y | yes | 06/23/2008 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201752 | Ixabepilone | 2007 US | NDA 022065 | y | y | yes | 10/16/2007 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201753 | Pitavastatin | 2009 US | NDA 022363 | y | y | yes | 08/03/2009 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201754 | Rufinamide | 2007 EU | EPAR inovelon | y | y | yes | Marketing authorisation issued 16/01/2007 |  |
| CHEMBL1201758 | Bepotastine | 2009 US | NDA 022288 | y | y | yes | 09/08/2009 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201760 | Besifloxacin | 2009 US | NDA 022308 | y | y | yes | 05/28/2009 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201764 | Fesoterodine | 2007 EU | EPAR toviaz | y | y | yes | Marketing authorisation issued 20/04/2007 |  |
| CHEMBL1201772 | Prasugrel | 2009 US | NDA 022307 | y | y | yes | 07/10/2009 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201774 | Sapropterin | 2007 US | NDA 022181 | y | y | yes | 12/13/2007 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201776 | Tapentadol | 2008 US | NDA 022304 | y | y | yes | 11/20/2008 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1201779 | Benzylpenicilloyl polylysine | 1974 US | BLA 050114 | y | y | yes | 07/25/1974 ORIG-1 Approval |  |
| CHEMBL1201780 | Carglumic acid | 2003 EU | EPAR carbaglu | y | y | yes | Marketing authorisation issued 24/01/2003 |  |
| CHEMBL1201784 | Hexaminolevulinate | 2010 US | NDA 022555 | y | y | unclear | 05/28/2010 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201794 | Riboflavin 5'-phosphate | 2016 US | NDA 203324 | y | y | unclear | 04/15/2016 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201821 | Palifermin | 2004 US | BLA 125103 | y | y | yes | 12/15/2004 ORIG-1 Approval |  |
| CHEMBL1201822 | Galsulfase | 2005 US | BLA 125117 | y | y | yes | 05/31/2005 ORIG-1 Approval |  |
| CHEMBL1201823 | Abatacept | 2005 US | BLA 125118 | y | y | yes | 12/23/2005 ORIG-1 Approval |  |
| CHEMBL1201824 | Alglucosidase alfa | 2006 US | BLA 125141 | y | y | yes | 04/28/2006 ORIG-1 Approval |  |
| CHEMBL1201825 | Ranibizumab | 2006 US | BLA 125156 | y | y | yes | 06/30/2006 ORIG-1 Approval |  |
| CHEMBL1201826 | Idursulfase | 2006 US | BLA 125151 | y | y | yes | 07/24/2006 ORIG-1 Approval |  |
| CHEMBL1201827 | Panitumumab | 2006 US | BLA 125147 | y | y | yes | 09/27/2006 ORIG-1 Approval |  |
| CHEMBL1201828 | Eculizumab | 2007 US | BLA 125166 | y | y | yes | 03/16/2007 ORIG-1 Approval |  |
| CHEMBL1201830 | Rilonacept | 2008 US | BLA 125249 | y | y | yes | 02/27/2008 ORIG-1 Approval |  |
| CHEMBL1201831 | Certolizumab pegol | 2008 US | BLA 125160 | y | y | yes | 04/22/2008 ORIG-1 Approval |  |
| CHEMBL1201832 | Romiplostim | 2008 US | BLA 125268 | y | y | yes | 08/22/2008 ORIG-1 Approval |  |
| CHEMBL1201833 | Golimumab | 2009 US | BLA 125289 | y | y | yes | 04/24/2009 ORIG-1 Approval |  |
| CHEMBL1201834 | Canakinumab | 2009 US | BLA 125319 | y | y | yes | 06/17/2009 ORIG-1 Approval |  |
| CHEMBL1201835 | Ustekinumab | 2009 US | BLA 125261 | y | y | yes | 09/25/2009 ORIG-1 Approval |  |
| CHEMBL1201836 | Ofatumumab | 2009 US | BLA 125326 | y | y | yes | 10/26/2009 ORIG-1 Approval |  |
| CHEMBL1201837 | Ecallantide | 2009 US | BLA 125277 | y | y | yes | 12/01/2009 ORIG-1 Approval |  |
| CHEMBL1201863 | Dexlansoprazole | 2009 US | NDA 022287 | y | y | unclear | 01/30/2009 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201865 | Velaglucerase alfa | 2010 US | BLA 022575 | y | y | yes | 02/26/2010 ORIG-1 Approval |  |
| CHEMBL1201867 | Ferumoxytol | 2009 US | NDA 022180 | y | y | unclear | 06/30/2009 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1201891 | Deflazacort | 2017 US | NDA 208684 | y | y | yes | 02/09/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1206690 | Parecoxib | 2002 EU | EPAR dynastat | y | y | yes | Marketing authorisation issued 22/03/2002 |  |
| CHEMBL1208 | Cinoxacin | 1980 US | NDA 018067 | y | y | yes | 06/13/1980 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1208155 | Elagolix | 2018 US | NDA 210450 | y | y | yes | 07/23/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1208642 | Thiosulfuric acid | 1992 US | NDA 020166 | y | y | yes | 02/14/1992 ORIG-1 Approval Type 7 - Drug Already Marketed without Approved NDA | FDA class Type 7: already marketed before it had an approved NDA. This is its first approval. |
| CHEMBL121 | Rosiglitazone | 1999 US | NDA 021071 | y | y | yes | 05/25/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1213252 | Clorazepic acid | 1972 US | NDA 017105 | y | y | yes | 06/23/1972 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1213351 | Propoxyphene | 1957 US | NDA 010997 | y | y | yes | 08/16/1957 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1213492 | Givinostat | 2024 US | NDA 217865 | y | y | yes | 03/21/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1214124 | Perampanel | 2012 US | NDA 202834 | y | y | yes | 10/22/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1215 | Phenylephrine | 2012 US | NDA 203826 | y | y | yes | 12/20/2012 ORIG-1 Approval Type 7 - Drug Already Marketed without Approved NDA | FDA class Type 7: already marketed before it had an approved NDA. This is its first approval. |
| CHEMBL1218 | Ramelteon | 2005 US | NDA 021782 | y | y | yes | 07/22/2005 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1219 | Rabeprazole | 1999 US | NDA 020973 | y | y | yes | 08/19/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1220 | Tinidazole | 2004 US | NDA 021618 | y | y | yes | 05/17/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1221 | Sulconazole | 1985 US | NDA 018738 | y | y | yes | 08/30/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1222250 | Dextrose | 1971 US | NDA 016694 | y | y | unclear | 01/25/1971 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1229 | Oseltamivir | 1999 US | NDA 021087 | y | y | yes | 10/27/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1229211 | Dolutegravir | 2013 US | NDA 204790 | y | y | yes | 08/12/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1229517 | Vemurafenib | 2011 US | NDA 202429 | y | y | yes | 08/17/2011 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1230314 | Estetrol anhydrous | 2026 EU | EPAR fylrevy | y | y | yes | Marketing authorisation issued 26/03/2026 |  |
| CHEMBL1231 | Oxybutynin | 1975 US | NDA 017577 | y | y | yes | 07/16/1975 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1233 | Carisoprodol | 1959 US | NDA 011792 | y | y | yes | 04/09/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1234579 | Nitrous oxide | 2013 US | NDA 205704 | y | y | yes | 06/16/2013 ORIG-1 Approval |  |
| CHEMBL1235452 | Sulfur | 1940 US | NDA 002918 | y | y | yes | 09/17/1940 ORIG-1 Approval |  |
| CHEMBL1237 | Lisinopril anhydrous | 1987 US | NDA 019558 | y | y | yes | 12/29/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1237021 | Lurasidone | 2010 US | NDA 200603 | y | y | yes | 10/28/2010 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1237022 | Tocilizumab | 2009 EU | EPAR roactemra | y | y | yes | Marketing authorisation issued 16/01/2009 |  |
| CHEMBL1237023 | Denosumab | 2010 US | BLA 125320 | y | y | yes | 06/01/2010 ORIG-1 Approval |  |
| CHEMBL1237024 | Sipuleucel-t | 2010 US | Purple Book 125197 | y | y | yes | BLA 125197 Provenge Original, April 29, 2010 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL1237025 | Pegloticase | 2010 US | BLA 125293 | y | y | yes | 09/14/2010 ORIG-1 Approval |  |
| CHEMBL1237026 | Tesamorelin | 2010 US | BLA 022505 | y | y | yes | 11/10/2010 ORIG-1 Approval |  |
| CHEMBL1237044 | Tramadol | 1995 US | NDA 020281 | y | y | yes | 03/03/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1237054 | Plicamycin | 1970 US | NDA 050109 | y | y | yes | 05/05/1970 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1237072 | Dirithromycin | 1995 US | NDA 050678 | y | y | yes | 06/19/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1237111 | Technetium TC 99M bicisate | 1994 US | NDA 020256 | y | y | yes | 11/23/1994 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1237119 | Treprostinil | 2002 US | NDA 021272 | y | y | yes | 05/21/2002 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1237122 | Carboprost | 1979 US | NDA 017989 | y | y | yes | 01/09/1979 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1237123 | Doxacurium | 1991 US | NDA 019946 | y | y | yes | 03/07/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1237132 | Clevidipine | 2008 US | NDA 022156 | y | y | yes | 08/01/2008 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1238 | Azelaic acid | 1995 US | NDA 020428 | y | y | yes | 09/13/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1241 | Tripelennamine | 1948 US | NDA 005914 | y | y | yes | 02/19/1948 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1241951 | Letermovir | 2017 US | NDA 209939 | y | y | yes | 11/08/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL125 | Miltefosine | 2014 US | NDA 204684 | y | y | yes | 03/19/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1251 | Ganirelix | 1999 US | NDA 021057 | y | y | yes | 07/29/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1252 | Abarelix | 2003 US | NDA 021320 | y | y | yes | 11/25/2003 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1255653 | Sepiapterin | 2025 US | NDA 219666 | y | y | yes | 07/28/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1255800 | Fidaxomicin | 2011 US | NDA 201699 | y | y | yes | 05/27/2011 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1256391 | Pirfenidone | 2011 EU | EPAR esbriet | y | y | yes | Marketing authorisation issued 28/02/2011 |  |
| CHEMBL1256786 | Formoterol | 2001 US | NDA 020831 | y | y | yes | 02/16/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1257051 | Tedizolid | 2014 US | NDA 205435 | y | y | yes | 06/20/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1257073 | Tecovirimat | 2018 US | NDA 208627 | y | y | yes | 07/13/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1259059 | Sofosbuvir | 2013 US | NDA 204671 | y | y | yes | 12/06/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL126 | Linezolid | 2000 US | NDA 021130 | y | y | yes | 04/18/2000 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1262 | Oxiconazole | 1988 US | NDA 019828 | y | y | yes | 12/30/1988 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1263 | Salmeterol | 1994 US | NDA 020236 | y | y | yes | 02/04/1994 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1265 | Adapalene | 1996 US | NDA 020338 | y | y | yes | 05/31/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1269025 | Edoxaban | 2015 US | NDA 206316 | y | y | yes | 01/08/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL127 | Meropenem | 1996 US | NDA 050706 | y | y | yes | 06/21/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1272 | Repaglinide | 1997 US | NDA 020741 | y | y | yes | 12/22/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1274 | Nilutamide | 1996 US | NDA 020169 | y | y | yes | 09/19/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1276308 | Mifepristone | 2000 US | NDA 020687 | y | y | yes | 09/28/2000 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1278 | Naratriptan | 1998 US | NDA 020763 | y | y | yes | 02/10/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1279 | Frovatriptan | 2001 US | NDA 021006 | y | y | yes | 11/08/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL128 | Sumatriptan | 1992 US | NDA 020080 | y | y | yes | 12/28/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1282 | Imiquimod | 1997 US | NDA 020723 | y | y | yes | 02/27/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL12856 | Inamrinone | 1984 US | NDA 018700 | y | y | yes | 07/31/1984 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1286 | Levetiracetam | 1999 US | NDA 021035 | y | y | yes | 11/30/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1287853 | Fedratinib | 2019 US | NDA 212327 | y | y | yes | 08/16/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1289 | Haloprogin | 1971 US | NDA 016942 | y | y | yes | 08/06/1971 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1289494 | Tivozanib | 2017 EU | EPAR fotivda | y | y | yes | Marketing authorisation issued 24/08/2017 |  |
| CHEMBL1289601 | Lenvatinib | 2015 US | NDA 206947 | y | y | yes | 02/13/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1289926 | Axitinib | 2012 US | NDA 202324 | y | y | yes | 01/27/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL129 | Zidovudine | 1987 US | NDA 019655 | y | y | yes | 03/19/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1290 | Penbutolol | 1987 US | NDA 018976 | y | y | yes | 12/30/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1292 | Clofazimine | 1986 US | NDA 019500 | y | y | yes | 12/15/1986 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1294 | Quinidine | 1950 US | NDA 007529 | y | y | unclear | 07/12/1950 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1296 | Cefotiam | 1988 US | NDA 050601 | y | y | yes | 12/30/1988 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1297 | Fenoprofen | 1976 US | NDA 017604 | y | y | yes | 03/16/1976 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL13 | Metoprolol | 1978 US | NDA 017963 | y | y | yes | 08/07/1978 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1301 | Hydroxystilbamidine | 1953 US | NDA 009166 | y | y | unclear | 12/22/1953 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1303 | Rotigotine | 2006 EU | EPAR neupro | y | y | yes | Marketing authorisation issued 15/02/2006 |  |
| CHEMBL1308 | Fomepizole | 1997 US | NDA 020696 | y | y | yes | 12/04/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL131 | Prednisolone | 1955 US | NDA 010255 | y | y | unclear | 05/22/1955 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1311 | Isosorbide mononitrate | 1991 US | NDA 019091 | y | y | yes | 12/30/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1314 | Tiopronin | 1988 US | NDA 019569 | y | y | yes | 08/11/1988 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1316 | Carprofen | 1987 US | NDA 018550 | y | y | yes | 12/31/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1321 | Procarbazine | 1969 US | NDA 016785 | y | y | yes | 07/22/1969 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1323 | Darunavir | 2006 US | NDA 021976 | y | y | yes | 06/23/2006 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1324 | Tolcapone | 1997 EU | EPAR tasmar | y | y | yes | Marketing authorisation issued 27/08/1997 |  |
| CHEMBL1336 | Sorafenib | 2005 US | NDA 021923 | y | y | yes | 12/01/2005 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1337 | Nitisinone | 2002 US | NDA 021232 | y | y | yes | 01/18/2002 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL134 | Clonidine | 1974 US | NDA 017407 | y | y | unclear | 09/03/1974 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1342 | Oxybate | 2002 US | NDA 021196 | y | y | yes | 07/17/2002 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1346 | Darifenacin | 2004 US | NDA 021513 | y | y | yes | 12/22/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1349 | Valacyclovir | 1995 US | NDA 020487 | y | y | unclear | 06/23/1995 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL135 | Estradiol | 1954 US | NDA 009402 | y | y | yes | 07/15/1954 ORIG-1 Approval |  |
| CHEMBL1350 | Tiludronic acid | 1997 US | NDA 020707 | y | y | yes | 03/07/1997 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "SKELID TILUDRONATE DISODIUM EQ 200MG BASE **Federal Register determina". |
| CHEMBL1351 | Carboplatin | 1989 US | NDA 019880 | y | y | yes | 03/03/1989 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1353 | Sodium bicarbonate | 1986 US | NDA 019443 | y | y | unclear | 06/03/1986 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1354 | Sodium acetate | 1983 US | NDA 018893 | y | y | unclear | 05/04/1983 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1357 | Sodium lactate | 1971 US | NDA 016692 | y | y | unclear | 03/22/1971 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1358 | Fulvestrant | 2002 US | NDA 021344 | y | y | yes | 04/25/2002 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1359 | Ertapenem | 2001 US | NDA 021337 | y | y | yes | 11/21/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1363 | Arformoterol | 2006 US | NDA 021912 | y | y | unclear | 10/06/2006 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1364144 | Methylprednisolone acetate | 1957 US | NDA 011153 | y | y | yes | 10/24/1957 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "MEDROL METHYLPREDNISOLONE 4MG TABLET;ORAL Prescription AB Yes No MEDRO". |
| CHEMBL1366 | Auranofin | 1985 US | NDA 018689 | y | y | yes | 05/24/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL137 | Metronidazole | 1963 US | NDA 012623 | y | y | yes | 07/18/1963 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1370 | Budesonide | 1994 US | NDA 020233 | y | y | yes | 02/14/1994 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1373 | Modafinil | 1998 US | NDA 020717 | y | y | yes | 12/24/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1374379 | Benzonatate | 1958 US | NDA 011210 | y | y | yes | 02/10/1958 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1378 | Thiethylperazine | 1961 US | NDA 012753 | y | y | yes | 07/18/1961 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1380 | Abacavir | 1998 US | NDA 020977 | y | y | yes | 12/17/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1382 | Tolterodine | 1998 US | NDA 020771 | y | y | yes | 03/25/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1388 | Monobenzone | 1952 US | NDA 008173 | y | y | yes | 11/10/1952 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1389 | Levonorgestrel | 1990 US | NDA 019897 | y | y | unclear | 12/10/1990 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL139 | Diclofenac | 1988 US | NDA 019201 | y | y | yes | 07/28/1988 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1393 | Spironolactone | 1960 US | NDA 012151 | y | y | yes | 01/21/1960 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL139367 | Peramivir anhydrous | 2014 US | NDA 206426 | y | y | yes | 12/19/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1397 | Posaconazole | 2005 EU | EPAR noxafil | y | y | yes | Marketing authorisation issued 25/10/2005 |  |
| CHEMBL1399 | Anastrozole | 1995 US | NDA 020541 | y | y | yes | 12/27/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1401 | Nitazoxanide | 2002 US | NDA 021498 | y | y | yes | 11/22/2002 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1404 | Ranolazine | 2006 US | NDA 021526 | y | y | yes | 01/27/2006 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL141 | Lamivudine | 1995 US | NDA 020564 | y | y | yes | 11/17/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1410 | Nonoxynol 9 | 1963 US | NDA 014349 | y | y | unclear | 12/10/1963 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1413 | Ciclopirox | 1982 US | NDA 018748 | y | y | yes | 12/30/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1420 | Pralidoxime | 1964 US | NDA 014134 | y | y | yes | 03/11/1964 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1421 | Dasatinib anhydrous | 2006 US | NDA 021986 | y | y | yes | 06/28/2006 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1422 | Sitagliptin | 2006 US | NDA 021995 | y | y | yes | 10/16/2006 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1423 | Pimozide | 1984 US | NDA 017473 | y | y | yes | 07/31/1984 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1425 | Mercaptopurine anhydrous | 1953 US | NDA 009053 | y | y | yes | 09/11/1953 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL142703 | Vildagliptin | 2007 EU | EPAR galvus | y | y | yes | Marketing authorisation issued 25/09/2007 |  |
| CHEMBL1428 | Nimodipine | 1988 US | NDA 018869 | y | y | yes | 12/28/1988 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1429 | Desmopressin | 1978 US | NDA 017922 | y | y | yes | 02/21/1978 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1430 | Penicillamine | 1970 US | NDA 019853 | y | y | yes | 12/04/1970 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1431 | Metformin | 1995 US | NDA 020357 | y | y | yes | 03/03/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1433 | Doxycycline anhydrous | 1967 US | NDA 050007 | y | y | yes | 12/05/1967 ORIG-1 Approval |  |
| CHEMBL1434 | Minocycline | 1971 US | NDA 050315 | y | y | yes | 06/30/1971 ORIG-1 Approval |  |
| CHEMBL1435 | Cefazolin | 1973 US | NDA 050461 | y | y | yes | 10/04/1973 ORIG-1 Approval |  |
| CHEMBL1436 | Cefuroxime | 1983 US | NDA 050558 | y | y | yes | 10/19/1983 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1437 | Norepinephrine | 1950 US | NDA 007513 | y | y | yes | 07/13/1950 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL14376 | Iloperidone | 2009 US | NDA 022192 | y | y | yes | 05/06/2009 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1440 | Tetracycline | 1953 US | NDA 050273 | y | y | yes | 11/19/1953 ORIG-1 Approval |  |
| CHEMBL1441 | Ethionamide | 1965 US | NDA 013026 | y | y | yes | 04/30/1965 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1443 | Nafcillin | 1965 US | NDA 050199 | y | y | yes | 10/11/1965 ORIG-1 Approval |  |
| CHEMBL1444 | Letrozole | 1997 US | NDA 020726 | y | y | yes | 07/25/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1445 | Fluoxymesterone | 1956 US | NDA 010611 | y | y | yes | 10/15/1956 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1447 | Lincomycin | 1964 US | NDA 050316 | y | y | yes | 12/29/1964 ORIG-1 Approval |  |
| CHEMBL1449 | Ticarcillin | 1976 US | NDA 050497 | y | y | yes | 11/09/1976 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1450 | Atovaquone | 1992 US | NDA 020259 | y | y | yes | 11/25/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1451 | Triamcinolone | 1957 US | NDA 011161 | y | y | yes | 12/03/1957 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1455 | Altretamine | 1990 US | NDA 019926 | y | y | yes | 12/26/1990 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1457 | Hydrocodone | 2013 US | NDA 202880 | y | y | unclear | 10/25/2013 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1460 | Didanosine | 1991 US | NDA 020154 | y | y | yes | 10/09/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1463 | Flucytosine | 1971 US | NDA 017001 | y | y | yes | 11/26/1971 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1464 | Warfarin | 1954 US | NDA 009218 | y | y | yes | 06/08/1954 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1465 | Phenprocoumon | 1957 US | NDA 011228 | y | y | unclear | 12/30/1957 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1467 | Allopurinol | 1966 US | NDA 016084 | y | y | yes | 08/19/1966 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1469 | Phenylbutanoic acid | 1996 US | NDA 020573 | y | y | yes | 04/30/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1471 | Aprepitant | 2003 US | NDA 021549 | y | y | yes | 03/26/2003 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1472 | Protirelin | 1976 US | NDA 017638 | y | y | yes | 11/05/1976 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1473 | Fluticasone propionate | 1990 US | NDA 019957 | y | y | yes | 12/14/1990 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1475 | Trioxsalen | 1964 US | NDA 012697 | y | y | yes | 07/24/1964 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1479 | Danazol | 1976 US | NDA 017557 | y | y | yes | 06/21/1976 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1480 | Felodipine | 1991 US | NDA 019834 | y | y | yes | 07/25/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1481 | Glimepiride | 1995 US | NDA 020496 | y | y | yes | 11/30/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1482 | Bethanechol | 1948 US | NDA 006536 | y | y | yes | 10/12/1948 ORIG-1 Approval |  |
| CHEMBL1483 | Albendazole | 1996 US | NDA 020666 | y | y | yes | 06/11/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1484 | Nicardipine | 1988 US | NDA 019488 | y | y | yes | 12/21/1988 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1487 | Atorvastatin | 1996 US | NDA 020702 | y | y | yes | 12/17/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1488 | Uracil mustard | 1962 US | NDA 012892 | y | y | yes | 09/13/1962 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1489 | Azacitidine | 2004 US | NDA 050794 | y | y | yes | 05/19/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1490 | Trihexyphenidyl | 1949 US | NDA 006773 | y | y | yes | 05/13/1949 ORIG-1 Approval |  |
| CHEMBL1491 | Amlodipine | 1992 US | NDA 019787 | y | y | yes | 07/31/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1493 | Flavoxate | 1970 US | NDA 016769 | y | y | yes | 01/15/1970 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1496 | Rosuvastatin | 2003 US | NDA 021366 | y | y | yes | 08/12/2003 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1497 | Betamethasone valerate | 1961 US | NDA 012657 | y | y | yes | 04/17/1961 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "CELESTONE BETAMETHASONE 0.6MG TABLET;ORAL Discontinued None No No ". |
| CHEMBL1499 | Cortisone | 1950 US | NDA 007110 | y | y | yes | 06/13/1950 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1501 | Fluocinonide | 1971 US | NDA 016908 | y | y | yes | 06/30/1971 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1502 | Pantoprazole | 2000 US | NDA 020987 | y | y | yes | 02/02/2000 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1503 | Omeprazole | 1989 US | NDA 019810 | y | y | yes | 09/14/1989 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1504 | Triamcinolone acetonide | 1958 US | NDA 011601 | y | y | unclear | 10/23/1958 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1505 | Almotriptan | 2001 US | NDA 021001 | y | y | yes | 05/07/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1508 | Escitalopram | 2002 US | NDA 021323 | y | y | unclear | 08/14/2002 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1509 | Drospirenone | 2019 US | NDA 211367 | y | y | unclear | 05/23/2019 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1510 | Eletriptan | 2002 US | NDA 021016 | y | y | yes | 12/26/2002 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1511 | Estradiol valerate | 1954 US | NDA 009402 | y | y | yes | 07/15/1954 ORIG-1 Approval |  |
| CHEMBL1512 | Flunisolide | 1981 US | NDA 018148 | y | y | yes | 09/24/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1513 | Irbesartan | 1997 US | NDA 020757 | y | y | yes | 09/30/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1515 | Methimazole | 1950 US | NDA 007517 | y | y | yes | 06/21/1950 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1516 | Olmesartan | 2002 US | NDA 021286 | y | y | yes | 04/25/2002 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1517 | Oxytetracycline | 1964 US | NDA 050286 | y | y | yes | 09/08/1964 ORIG-1 Approval |  |
| CHEMBL1518 | Propylthiouracil | 1947 US | NDA 006188 | y | y | yes | 07/28/1947 ORIG-1 Approval |  |
| CHEMBL1519 | Trandolapril | 1996 US | NDA 020528 | y | y | yes | 04/26/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL152 | Cidofovir anhydrous | 1996 US | NDA 020638 | y | y | yes | 06/26/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1520 | Vardenafil | 2003 US | NDA 021400 | y | y | yes | 08/19/2003 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1521 | Zaleplon | 1999 US | NDA 020859 | y | y | yes | 08/13/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1522 | Eszopiclone | 2004 US | NDA 021476 | y | y | yes | 12/15/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1528 | Sodium fluoride | 1972 US | NDA 017042 | y | y | yes | 02/24/1972 ORIG-1 Approval Type 1 - New Molecular Entity | The page is the radioactive form (P-32, I-131, N-13, F-18). Open Targets lists that form as a child of this card. |
| CHEMBL1531 | Etonogestrel | 2006 US | NDA 021529 | y | y | unclear | 07/17/2006 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1532 | Quinethazone | 1963 US | NDA 013264 | y | y | yes | 04/10/1963 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1535 | Hydroxychloroquine | 1955 US | NDA 009768 | y | y | yes | 04/18/1955 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1536 | Ergocalciferol | 1941 US | NDA 003444 | y | y | yes | 01/11/1941 ORIG-1 Approval |  |
| CHEMBL1538 | Tenofovir disoproxil | 2001 US | NDA 021356 | y | y | yes | 10/26/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL154 | Naproxen | 1976 US | NDA 017581 | y | y | yes | 03/11/1976 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1540 | Penciclovir | 1996 US | NDA 020629 | y | y | yes | 09/24/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1541 | Cefixime | 1989 US | NDA 050621 | y | y | yes | 04/28/1989 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1542 | Azathioprine | 1968 US | NDA 016324 | y | y | yes | 03/20/1968 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1544 | Liothyronine | 1956 US | NDA 010379 | y | y | yes | 05/08/1956 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1546 | Hydroxyamphetamine | 1969 US | NDA 000004 | y | y | yes | 07/16/1969 ORIG-1 Approval |  |
| CHEMBL1550 | Phytonadione | 1955 US | NDA 010104 | y | y | unclear | 09/30/1955 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1551 | Ursodiol | 1987 US | NDA 019594 | y | y | yes | 12/31/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1554 | Dactinomycin | 1964 US | NDA 050682 | y | y | yes | 12/10/1964 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1560 | Captopril | 1981 US | NDA 018343 | y | y | yes | 04/06/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1561 | Miglitol | 1996 US | NDA 020682 | y | y | yes | 12/18/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1568 | Fludarabine | 1991 US | NDA 020038 | y | y | yes | 04/18/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1568698 | Ganaxolone | 2022 US | NDA 215904 | y | y | yes | 03/18/2022 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1571 | Testolactone | 1969 US | NDA 016119 | y | y | yes | 06/03/1969 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL157101 | Ketoconazole | 1981 US | NDA 018533 | y | y | yes | 06/12/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1572 | Netilmicin | 1983 US | NDA 050544 | y | y | yes | 02/28/1983 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1574 | Phentermine | 1959 US | NDA 011613 | y | y | yes | 05/04/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1575 | Estramustine | 1981 US | NDA 018045 | y | y | yes | 12/24/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1576 | Ethinamate | 1955 US | NDA 009750 | y | y | yes | 03/18/1955 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1577 | Methyclothiazide | 1960 US | NDA 012524 | y | y | yes | 10/21/1960 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL15770 | Sulindac | 1978 US | NDA 017911 | y | y | yes | 09/27/1978 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1579 | Paramethasone | 1961 US | NDA 012772 | y | y | yes | 04/17/1961 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL158 | Aztreonam | 1986 US | NDA 050580 | y | y | yes | 12/31/1986 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1580 | Pentostatin | 1991 US | NDA 020122 | y | y | yes | 10/11/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1581 | Perindopril | 1993 US | NDA 020184 | y | y | yes | 12/30/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1583 | Bacampicillin | 1980 US | NDA 050520 | y | y | yes | 12/22/1980 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1584 | Piperacetazine | 1969 US | NDA 013615 | y | y | yes | 02/03/1969 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1585 | Pipobroman | 1966 US | NDA 016245 | y | y | yes | 07/01/1966 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1586 | Beclomethasone | 1976 US | NDA 017573 | y | y | yes | 05/12/1976 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1587 | Polythiazide | 1961 US | NDA 012845 | y | y | yes | 09/26/1961 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1589 | Acetohexamide | 1964 US | NDA 013378 | y | y | yes | 12/23/1964 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL159 | Vinblastine | 1965 US | NDA 012665 | y | y | yes | 11/25/1965 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1590 | Pseudoephedrine | 1975 US | NDA 017603 | y | y | unclear | 08/29/1975 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1591 | Demeclocycline | 1960 US | NDA 050262 | y | y | yes | 01/14/1960 ORIG-1 Approval |  |
| CHEMBL1592 | Quinapril | 1991 US | NDA 019885 | y | y | yes | 11/19/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1596 | Carbenicillin indanyl | 1972 US | NDA 050435 | y | y | yes | 10/26/1972 ORIG-1 Approval |  |
| CHEMBL16 | Phenytoin | 1953 US | NDA 008762 | y | y | unclear | 01/06/1953 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL160 | Cyclosporine | 1983 US | NDA 050573 | y | y | yes | 11/14/1983 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1605 | Ceftibuten | 1995 US | NDA 050685 | y | y | yes | 12/20/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL161 | Ceftriaxone | 1984 US | NDA 050585 | y | y | yes | 12/21/1984 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1614701 | Selumetinib | 2020 US | NDA 213756 | y | y | yes | 04/10/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1615438 | Levocabastine | 1993 US | NDA 020219 | y | y | yes | 11/10/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1615487 | Iodoxamic acid | 1981 US | NDA 018076 | y | y | unclear | 08/14/1981 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1617 | Rifaximin | 2004 US | NDA 021361 | y | y | yes | 05/25/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1619 | Cladribine | 1993 US | NDA 020229 | y | y | yes | 02/26/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1621 | Paliperidone | 2006 US | NDA 021999 | y | y | yes | 12/19/2006 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1621597 | Ipratropium | 1986 US | NDA 019085 | y | y | yes | 12/29/1986 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1622 | Folic acid | 1947 US | NDA 006135 | y | y | yes | 06/02/1947 ORIG-1 Approval |  |
| CHEMBL1623 | Meclizine | 1957 US | NDA 010721 | y | y | yes | 02/14/1957 ORIG-1 Approval |  |
| CHEMBL1624 | Levothyroxine | 2000 US | NDA 021210 | y | y | yes | 08/21/2000 ORIG-1 Approval Type 7 - Drug Already Marketed without Approved NDA | FDA class Type 7: already marketed before it had an approved NDA. This is its first approval. |
| CHEMBL1626 | Clemastine | 1977 US | NDA 017661 | y | y | yes | 02/25/1977 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1627367 | Fluoroestradiol | 2020 US | NDA 212155 | y | y | yes | 05/20/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1628227 | Doxepin | 1969 US | NDA 016798 | y | y | yes | 09/23/1969 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1628502 | Gabapentin enacarbil | 2011 US | NDA 022399 | y | y | yes | 04/06/2011 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL163 | Ritonavir | 1996 US | NDA 020659 | y | y | yes | 03/01/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1630575 | Caspofungin | 2001 US | NDA 021227 | y | y | yes | 01/26/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1631694 | Fexinidazole | 2021 US | NDA 214429 | y | y | yes | 07/16/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1639 | Aliskiren | 2007 US | NDA 021985 | y | y | yes | 03/05/2007 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1643 | Ribavirin | 1985 US | NDA 018859 | y | y | yes | 12/31/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1644 | Cefadroxil | 1978 US | NDA 050512 | y | y | yes | 02/17/1978 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1644695 | Sodium iodide | 1957 US | NDA 010929 | y | y | unclear | 05/02/1957 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. The page is the radioactive form (P-32, I-131, N-13, F-18). Open Targets lists that form as a child of this card. |
| CHEMBL1648 | Isradipine | 1990 US | NDA 019546 | y | y | yes | 12/20/1990 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1650 | Cortisone acetate | 1950 US | NDA 007110 | y | y | yes | 06/13/1950 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1650559 | Plazomicin | 2018 US | NDA 210303 | y | y | yes | 06/25/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1650818 | Amdinocillin pivoxil | 2024 US | NDA 216483 | y | y | unclear | 04/24/2024 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. Page names a different salt, ester or name: "PIVYA PIVMECILLINAM HYDROCHLORIDE EQ 185MG BASE TABLET;ORAL Prescripti". |
| CHEMBL1652 | Ambenonium | 1956 US | NDA 010155 | y | y | yes | 05/01/1956 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1652606 | Ceftobiprole medocaril free acid | 2024 US | NDA 218275 | y | y | yes | 04/03/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1655 | Toremifene | 1996 EU | EPAR fareston | y | y | yes | Marketing authorisation issued 14/02/1996 |  |
| CHEMBL1657 | Tazarotene | 1997 US | NDA 020600 | y | y | yes | 06/13/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1658 | Retapamulin | 2007 US | NDA 022055 | y | y | yes | 04/12/2007 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1660 | Rifapentine | 1998 US | NDA 021024 | y | y | yes | 06/22/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1661 | Lactitol | 2020 US | NDA 211281 | y | y | yes | 02/12/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1664 | Fosamprenavir | 2003 US | NDA 021548 | y | y | unclear | 10/20/2003 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1668 | Rescinnamine | 1956 US | NDA 010686 | y | y | unclear | 10/31/1956 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1670 | Mitotane | 1970 US | NDA 016885 | y | y | yes | 07/08/1970 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1676 | Fluticasone furoate | 2007 US | NDA 022051 | y | y | unclear | 04/27/2007 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. openFDA lists fluticasone propionate from 1990. Per SOURCES.md furoate is not merged with other fluticasone forms, so this is left as FDA Type 2 only. |
| CHEMBL167731 | Pixantrone | 2012 EU | EPAR pixuvri | y | y | yes | Marketing authorisation issued 10/05/2012 | EMA status: Expired. |
| CHEMBL1679 | Leucovorin | 1952 US | NDA 008107 | y | y | yes | 06/20/1952 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1680 | Octreotide | 1988 US | NDA 019667 | y | y | yes | 10/21/1988 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1682 | Sorbitol | 1978 US | NDA 016741 | y | y | unclear | 02/16/1978 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1683 | Hydrocortisone butyrate | 1951 US | NDA 008228 | y | y | unclear | 12/21/1951 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. Page names a different salt, ester or name: "HYDROCORTONE HYDROCORTISONE ACETATE 25MG/ML INJECTABLE;INJECTION Disco". |
| CHEMBL1683590 | Eribulin | 2010 US | NDA 201532 | y | y | yes | 11/15/2010 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1684 | Bendroflumethiazide | 1959 US | NDA 012164 | y | y | unclear | 12/07/1959 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL168815 | Cevimeline | 2000 US | NDA 020989 | y | y | yes | 01/11/2000 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1688530 | Oritavancin | 2014 US | NDA 206334 | y | y | yes | 08/06/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1689772 | Omadacycline | 2018 US | NDA 209816 | y | y | yes | 10/02/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1697785 | Betamethasone butyrate propionate | 1961 US | NDA 012657 | y | y | yes | 04/17/1961 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "CELESTONE BETAMETHASONE 0.6MG TABLET;ORAL Discontinued None No No ". |
| CHEMBL17 | Dichlorphenamide | 1958 US | NDA 011366 | y | y | yes | 07/22/1958 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL170 | Quinine | 2005 US | NDA 021799 | y | y | unclear | 08/12/2005 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1714574 | Terconazole | 1987 US | NDA 019579 | y | y | yes | 12/31/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1726 | Nisoldipine | 1995 US | NDA 020356 | y | y | yes | 02/02/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1727 | Cephalexin anhydrous | 1971 US | NDA 050405 | y | y | yes | 01/04/1971 ORIG-1 Approval |  |
| CHEMBL1730 | Cefotaxime | 1981 US | NDA 050547 | y | y | yes | 03/11/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1731 | Mezlocillin | 1981 US | NDA 050549 | y | y | yes | 09/21/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1732 | Dihydroergotamine | 1946 US | NDA 005929 | y | y | yes | 04/12/1946 ORIG-1 Approval |  |
| CHEMBL1734 | Solifenacin | 2004 US | NDA 021518 | y | y | yes | 11/19/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1738 | Dexrazoxane | 1995 US | NDA 020212 | y | y | yes | 05/26/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1738797 | Alectinib | 2015 US | NDA 208434 | y | y | yes | 12/11/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1738990 | Levopropoxyphene | 1962 US | NDA 012928 | y | y | unclear | 03/21/1962 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1741 | Clarithromycin | 1991 US | NDA 050662 | y | y | yes | 10/31/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1742466 | Landiolol | 2024 US | NDA 217202 | y | y | yes | 11/22/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1742982 | Aflibercept | 2011 US | BLA 125387 | y | y | yes | 11/18/2011 ORIG-1 Approval |  |
| CHEMBL1742990 | Belatacept | 2011 US | BLA 125288 | y | y | yes | 06/15/2011 ORIG-1 Approval |  |
| CHEMBL1742991 | Benralizumab | 2017 US | BLA 761070 | y | y | yes | 11/14/2017 ORIG-1 Approval |  |
| CHEMBL1742992 | Blinatumomab | 2014 US | BLA 125557 | y | y | yes | 12/03/2014 ORIG-1 Approval |  |
| CHEMBL1742994 | Brentuximab vedotin | 2011 US | BLA 125388 | y | y | yes | 08/19/2011 ORIG-1 Approval |  |
| CHEMBL1742996 | Brodalumab | 2017 US | BLA 761032 | y | y | yes | 02/15/2017 ORIG-1 Approval |  |
| CHEMBL1743007 | Daratumumab | 2015 US | BLA 761036 | y | y | yes | 11/16/2015 ORIG-1 Approval |  |
| CHEMBL1743010 | Elotuzumab | 2015 US | BLA 761035 | y | y | yes | 11/30/2015 ORIG-1 Approval |  |
| CHEMBL1743029 | Ibalizumab | 2018 US | BLA 761065 | y | y | yes | 03/06/2018 ORIG-1 Approval |  |
| CHEMBL1743034 | Ixekizumab | 2016 US | BLA 125521 | y | y | yes | 03/22/2016 ORIG-1 Approval |  |
| CHEMBL1743035 | Lebrikizumab | 2023 EU | EPAR ebglyss | y | y | yes | Marketing authorisation issued 16/11/2023 |  |
| CHEMBL1743041 | Mogamulizumab | 2018 US | BLA 761051 | y | y | yes | 08/08/2018 ORIG-1 Approval |  |
| CHEMBL1743043 | Moxetumomab pasudotox | 2018 US | BLA 761104 | y | y | yes | 09/13/2018 ORIG-1 Approval |  |
| CHEMBL1743047 | Necitumumab | 2015 US | BLA 125547 | y | y | yes | 11/24/2015 ORIG-1 Approval |  |
| CHEMBL1743048 | Obinutuzumab | 2013 US | BLA 125486 | y | y | yes | 11/01/2013 ORIG-1 Approval |  |
| CHEMBL1743049 | Olaratumab | 2016 US | BLA 761038 | y | y | yes | 10/19/2016 ORIG-1 Approval |  |
| CHEMBL1743062 | Ramucirumab | 2014 US | BLA 125477 | y | y | yes | 04/21/2014 ORIG-1 Approval |  |
| CHEMBL1743068 | Secukinumab | 2015 US | BLA 125504 | y | y | yes | 01/21/2015 ORIG-1 Approval |  |
| CHEMBL1743070 | Siltuximab | 2014 US | BLA 125496 | y | y | yes | 04/23/2014 ORIG-1 Approval |  |
| CHEMBL1743073 | Sotatercept | 2024 US | BLA 761363 | y | y | yes | 03/26/2024 ORIG-1 Approval |  |
| CHEMBL1743078 | Teplizumab | 2022 US | BLA 761183 | y | y | yes | 11/17/2022 ORIG-1 Approval |  |
| CHEMBL1743079 | Teprotumumab | 2020 US | BLA 761143 | y | y | yes | 01/21/2020 ORIG-1 Approval |  |
| CHEMBL1743081 | Tralokinumab | 2021 US | BLA 761180 | y | y | yes | 12/27/2021 ORIG-1 Approval |  |
| CHEMBL1743082 | Trastuzumab emtansine | 2013 US | BLA 125427 | y | y | yes | 02/22/2013 ORIG-1 Approval |  |
| CHEMBL1743087 | Vedolizumab | 2014 US | BLA 125476 | y | y | yes | 05/20/2014 ORIG-1 Approval |  |
| CHEMBL1747 | Tobramycin | 1975 US | NDA 050477 | y | y | yes | 06/11/1975 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1750 | Clofarabine | 2004 US | NDA 021673 | y | y | yes | 12/28/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1751 | Digoxin | 1954 US | NDA 009330 | y | y | yes | 11/16/1954 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1752 | Dyphylline | 1951 US | NDA 007794 | y | y | yes | 03/07/1951 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL175247 | Orlistat | 1998 EU | EPAR xenical | y | y | yes | Marketing authorisation issued 29/07/1998 |  |
| CHEMBL1753 | Clindamycin | 1970 US | NDA 050162 | y | y | yes | 02/22/1970 ORIG-1 Approval |  |
| CHEMBL1754 | Doxapram | 1965 US | NDA 014879 | y | y | yes | 06/23/1965 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1755 | Conivaptan | 2005 US | NDA 021697 | y | y | yes | 12/29/2005 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1756 | Estramustine phosphate | 1981 US | NDA 018045 | y | y | yes | 12/24/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL175691 | Rilpivirine | 2011 US | NDA 202022 | y | y | yes | 05/20/2011 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1757 | Fosfomycin | 1996 US | NDA 050717 | y | y | yes | 12/19/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1760 | Terbutaline | 1974 US | NDA 017466 | y | y | yes | 03/25/1974 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1762 | Tocainide | 1984 US | NDA 018257 | y | y | yes | 11/09/1984 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1763 | Hydroflumethiazide | 1959 US | NDA 011949 | y | y | yes | 07/22/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1766 | Desoximetasone | 1977 US | NDA 017856 | y | y | yes | 02/28/1977 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1770248 | Ertugliflozin | 2017 US | NDA 209803 | y | y | yes | 12/19/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1770916 | Nirogacestat | 2023 US | NDA 217677 | y | y | yes | 11/27/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1771 | Clopidogrel | 1997 US | NDA 020839 | y | y | yes | 11/17/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1773 | Capecitabine | 1998 US | NDA 020896 | y | y | yes | 04/30/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL178 | Daunorubicin | 1979 US | NDA 050484 | y | y | yes | 12/19/1979 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL17860 | Lofexidine | 2018 US | NDA 209229 | y | y | yes | 05/16/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1789843 | Belimumab | 2011 US | BLA 125370 | y | y | yes | 03/09/2011 ORIG-1 Approval |  |
| CHEMBL1789844 | Ipilimumab | 2011 US | BLA 125377 | y | y | yes | 03/25/2011 ORIG-1 Approval |  |
| CHEMBL1789941 | Ruxolitinib | 2011 US | NDA 202192 | y | y | yes | 11/16/2011 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1790041 | Ranitidine | 1983 US | NDA 018703 | y | y | yes | 06/09/1983 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1796998 | Sulfur hexafluoride | 2014 US | NDA 203684 | y | y | yes | 10/10/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1800159 | Relugolix | 2020 US | NDA 214621 | y | y | yes | 12/18/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL180022 | Neratinib | 2017 US | NDA 208051 | y | y | yes | 07/17/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1808388 | Bexagliflozin | 2023 US | NDA 214373 | y | y | yes | 01/20/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL181 | Diazoxide | 1973 US | NDA 016996 | y | y | yes | 01/22/1973 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL182 | Ganciclovir | 1989 US | NDA 019661 | y | y | yes | 06/23/1989 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL184 | Acyclovir | 1982 US | NDA 018604 | y | y | yes | 03/29/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL184412 | Dronedarone | 2009 US | NDA 022425 | y | y | yes | 07/01/2009 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL18442 | Plerixafor | 2008 US | NDA 022311 | y | y | yes | 12/15/2008 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL185 | Fluorouracil | 1962 US | NDA 012209 | y | y | yes | 04/25/1962 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1852688 | Infigratinib | 2021 US | NDA 214622 | y | y | yes | 05/28/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL186 | Cefepime | 1996 US | NDA 050679 | y | y | yes | 01/18/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1863513 | Ingenol mebutate | 2012 US | NDA 202833 | y | y | yes | 01/23/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1863514 | Asparaginase erwinia chrysanthemi | 2011 US | Purple Book 125359 | y | y | yes | BLA 125359 Erwinaze Original, November 18, 2011 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL1873475 | Ibrutinib | 2013 US | NDA 205552 | y | y | yes | 11/13/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1888176 | Trospium | 2004 US | NDA 021595 | y | y | yes | 05/28/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL189 | Milrinone | 1987 US | NDA 019436 | y | y | yes | 12/31/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL189963 | Palbociclib | 2015 US | NDA 207103 | y | y | yes | 02/03/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL19 | Methazolamide | 1959 US | NDA 011721 | y | y | unclear | 01/26/1959 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL190 | Theophylline anhydrous | 1940 US | NDA 002386 | y | y | unclear | 04/19/1940 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1900528 | Tiotropium | 2004 US | NDA 021395 | y | y | yes | 01/30/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL19019 | Naltrexone | 1984 US | NDA 018932 | y | y | yes | 11/20/1984 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL190461 | Cannabidiol | 2018 US | NDA 210365 | y | y | yes | 06/25/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1908359 | Sodium monofluorophosphate | 1986 US | NDA 019518 | y | y | unclear | 08/06/1986 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1908360 | Everolimus | 2009 US | NDA 022334 | y | y | yes | 03/30/2009 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1908370 | Finafloxacin | 2014 US | NDA 206307 | y | y | yes | 12/17/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1908841 | Levoleucovorin | 2008 US | NDA 020140 | y | y | unclear | 03/07/2008 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL1908906 | Florbetaben | 2014 US | NDA 204677 | y | y | yes | 03/19/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1908917 | Fluciclovine | 2016 US | NDA 208054 | y | y | yes | 05/27/2016 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1908919 | Florbetapir | 2012 US | NDA 202008 | y | y | yes | 04/06/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL191 | Losartan | 1995 US | NDA 020386 | y | y | yes | 04/14/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL191083 | Methylene blue cation | 2011 EU | EPAR methylthioninium-chloride-proveblue | y | y | yes | Marketing authorisation issued 06/05/2011 |  |
| CHEMBL192 | Sildenafil | 1998 US | NDA 020895 | y | y | yes | 03/27/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL193 | Nifedipine | 1981 US | NDA 018482 | y | y | yes | 12/31/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL193240 | Roflumilast | 2010 EU | EPAR daxas | y | y | yes | Marketing authorisation issued 05/07/2010 |  |
| CHEMBL1945778 | Ioflupane | 2000 EU | EPAR datscan | y | y | yes | Marketing authorisation issued 27/07/2000 |  |
| CHEMBL1946170 | Regorafenib | 2012 US | NDA 203085 | y | y | yes | 09/27/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1951095 | Eravacycline | 2018 US | NDA 211109 | y | y | yes | 08/27/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL196 | Ascorbic acid | 2017 US | NDA 209112 | y | y | yes | 10/02/2017 ORIG-1 Approval Type 7 - Drug Already Marketed without Approved NDA | FDA class Type 7: already marketed before it had an approved NDA. This is its first approval. |
| CHEMBL1963681 | Avanafil | 2012 US | NDA 202276 | y | y | yes | 04/27/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1963683 | Tafluprost | 2012 US | NDA 202514 | y | y | yes | 02/10/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1963685 | Lucinactant | 2012 US | NDA 021746 | y | y | yes | 03/06/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1964120 | Taliglucerase alfa | 2012 US | BLA 022458 | y | y | yes | 05/01/2012 ORIG-1 Approval |  |
| CHEMBL197084 | Trofinetide | 2023 US | NDA 217026 | y | y | yes | 03/10/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1977579 | Streptozocin | 1982 US | NDA 050577 | y | y | yes | 05/07/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1983268 | Entrectinib | 2019 US | NDA 212725 | y | y | yes | 08/15/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL1983350 | Stiripentol | 2007 EU | EPAR diacomit | y | y | yes | Marketing authorisation issued 03/01/2007 |  |
| CHEMBL198362 | Rivaroxaban | 2008 EU | EPAR xarelto | y | y | yes | Marketing authorisation issued 30/09/2008 |  |
| CHEMBL2 | Prazosin | 1976 US | NDA 017442 | y | y | yes | 06/23/1976 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL20 | Acetazolamide | 1953 US | NDA 008943 | y | y | yes | 07/27/1953 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2005186 | Belumosudil | 2021 US | NDA 214783 | y | y | yes | 07/16/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2007641 | Pertuzumab | 2012 US | BLA 125409 | y | y | yes | 06/08/2012 ORIG-1 Approval |  |
| CHEMBL2010601 | Ivacaftor | 2012 US | NDA 203188 | y | y | yes | 01/31/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2021423 | Magnesium sulfate anhydrous | 1986 US | NDA 019316 | y | y | unclear | 09/08/1986 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL2023898 | Daclatasvir | 2014 EU | EPAR daklinza | y | y | yes | Marketing authorisation issued 22/08/2014 | EMA status: Expired. |
| CHEMBL2028019 | Cariprazine | 2015 US | NDA 204370 | y | y | yes | 09/17/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2028661 | Azilsartan medoxomil | 2011 US | NDA 200796 | y | y | yes | 02/25/2011 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2028663 | Dabrafenib | 2013 US | NDA 202806 | y | y | yes | 05/29/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2028850 | Icatibant | 2008 EU | EPAR firazyr | y | y | yes | Marketing authorisation issued 11/07/2008 |  |
| CHEMBL203321 | Brincidofovir | 2021 US | NDA 214460 | y | y | unclear | 06/04/2021 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL2035187 | Pacritinib | 2022 US | NDA 208712 | y | y | yes | 02/28/2022 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2040682 | Ciclesonide | 2006 US | NDA 022004 | y | y | yes | 10/20/2006 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2043437 | Glasdegib | 2018 US | NDA 210656 | y | y | yes | 11/21/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL204656 | Elvitegravir | 2013 EU | EPAR vitekta | y | y | yes | Marketing authorisation issued 13/11/2013 | EMA status: Withdrawn. |
| CHEMBL2048028 | Lifitegrast | 2016 US | NDA 208073 | y | y | yes | 07/11/2016 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2048484 | Canagliflozin anhydrous | 2013 US | NDA 204042 | y | y | yes | 03/29/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL205596 | Cholic acid | 2013 EU | EPAR orphacol | y | y | yes | Marketing authorisation issued 12/09/2013 |  |
| CHEMBL2070241 | Bremelanotide | 2019 US | NDA 210557 | y | y | yes | 06/21/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL207538 | Brexanolone | 2019 US | NDA 211371 | y | y | yes | 03/19/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2079130 | Vonoprazan | 2023 US | NDA 215151 | y | y | yes | 11/01/2023 ORIG-1 Approval |  |
| CHEMBL2079587 | Stanozolol | 1962 US | NDA 012885 | y | y | yes | 01/09/1962 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL20835 | Aceclidine | 2025 US | NDA 218585 | y | y | yes | 07/31/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2095208 | Cobicistat | 2013 EU | EPAR tybost | y | y | yes | Marketing authorisation issued 19/09/2013 |  |
| CHEMBL2095209 | Icosapent ethyl | 2012 US | NDA 202057 | y | y | unclear | 07/26/2012 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL2095212 | Mirabegron | 2012 US | NDA 202611 | y | y | yes | 06/28/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2095222 | Ocriplasmin | 2012 US | BLA 125422 | y | y | yes | 10/17/2012 ORIG-1 Approval |  |
| CHEMBL2096634 | Sodium chromate CR 51 | 1971 US | NDA 016708 | y | y | unclear | 12/23/1971 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL2096647 | Lanthanum carbonate | 2004 US | NDA 021468 | y | y | yes | 10/26/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2096656 | Technetium TC 99M pentetate | 1974 US | NDA 017264 | y | y | unclear | 02/14/1974 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL2096660 | Samarium SM 153 lexidronam pentasodium | 1997 US | NDA 020570 | y | y | yes | 03/28/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2097081 | Nitroprusside | 1974 US | NDA 017546 | y | y | yes | 05/10/1974 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL21 | Sulfanilamide | 1965 US | NDA 006530 | y | y | yes | 06/05/1965 ORIG-1 Approval |  |
| CHEMBL2103737 | Hydroxocobalamin | 2006 US | NDA 022041 | y | y | unclear | 12/15/2006 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL2103742 | Manganese sulfate | 1987 US | NDA 019228 | y | y | unclear | 05/05/1987 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. openFDA (read for this audit) lists a same-ingredient chloride-salt application approved 1986-06-26 (NDA018962), earlier than this year. Whether chloride, sulfate and acetate count as one moiety depends on the build's strip list, which this audit did not see. |
| CHEMBL2103758 | Pramlintide | 2005 US | NDA 021332 | y | y | yes | 03/16/2005 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2103784 | Cosyntropin | 1970 US | NDA 016750 | y | y | yes | 04/22/1970 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2103800 | Colestilan chloride | 2013 EU | EPAR bindren | y | y | yes | Marketing authorisation issued 21/01/2013 | EMA status: Withdrawn. |
| CHEMBL2103822 | Tasimelteon | 2014 US | NDA 205677 | y | y | yes | 01/31/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2103827 | Droxidopa | 2014 US | NDA 203202 | y | y | yes | 02/18/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2103830 | Fostamatinib | 2018 US | NDA 209299 | y | y | yes | 04/17/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2103837 | Tafamidis | 2011 EU | EPAR vyndaqel | y | y | yes | Marketing authorisation issued 16/11/2011 |  |
| CHEMBL2103846 | Ulipristal | 2009 EU | EPAR ellaone | y | y | yes | Marketing authorisation issued 15/05/2009 |  |
| CHEMBL2103867 | Plecanatide | 2017 US | NDA 208745 | y | y | yes | 01/19/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2103873 | Macitentan | 2013 US | NDA 204410 | y | y | yes | 10/18/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2103875 | Trametinib | 2013 US | NDA 204114 | y | y | yes | 05/29/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2103877 | Efinaconazole | 2014 US | NDA 203567 | y | y | yes | 06/06/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2103883 | Avatrombopag | 2018 US | NDA 210238 | y | y | yes | 05/21/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2104391 | Insulin detemir | 2004 EU | EPAR levemir | y | y | yes | Marketing authorisation issued 01/06/2004 |  |
| CHEMBL2104415 | Moxidectin | 2018 US | NDA 210867 | y | y | yes | 06/13/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2104906 | Nandrolone cyclotate | 1959 US | NDA 011891 | y | y | yes | 10/30/1959 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "DURABOLIN NANDROLONE PHENPROPIONATE 25MG/ML INJECTABLE;INJECTION Disco". |
| CHEMBL2104987 | Teduglutide | 2012 US | NDA 203441 | y | y | yes | 12/21/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2104993 | Vortioxetine | 2013 US | NDA 204447 | y | y | yes | 09/30/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2105395 | Ospemifene | 2013 US | NDA 203505 | y | y | yes | 02/26/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2105637 | Delafloxacin | 2017 US | NDA 208610 | y | y | yes | 06/19/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2105648 | Palovarotene | 2023 US | NDA 215559 | y | y | yes | 08/16/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2105669 | Tedizolid phosphate | 2014 US | NDA 205435 | y | y | yes | 06/20/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2105689 | Luliconazole | 2013 US | NDA 204153 | y | y | yes | 11/14/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2105695 | Telotristat ethyl | 2017 US | NDA 208794 | y | y | yes | 02/28/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2105717 | Cabozantinib | 2012 US | NDA 203756 | y | y | yes | 11/29/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2105720 | Lesinurad | 2015 US | NDA 207988 | y | y | yes | 12/22/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2105737 | Sonidegib | 2015 US | NDA 205266 | y | y | yes | 07/24/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2105745 | Glycerol phenylbutyrate | 2013 US | NDA 203284 | y | y | unclear | 02/01/2013 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL2105755 | Naldemedine | 2017 US | NDA 208854 | y | y | yes | 03/23/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2105759 | Baricitinib | 2017 EU | EPAR olumiant | y | y | yes | Marketing authorisation issued 13/02/2017 |  |
| CHEMBL2105760 | Brexpiprazole | 2015 US | NDA 205422 | y | y | yes | 07/10/2015 ORIG-1 Approval |  |
| CHEMBL2105897 | Barium sulfate | 2016 US | NDA 208036 | y | y | yes | 01/11/2016 ORIG-1 Approval Type 7 - Drug Already Marketed without Approved NDA | FDA class Type 7: already marketed before it had an approved NDA. This is its first approval. |
| CHEMBL2106119 | Calcium gluconate | 2017 US | NDA 208418 | y | y | yes | 06/15/2017 ORIG-1 Approval Type 7 - Drug Already Marketed without Approved NDA | FDA class Type 7: already marketed before it had an approved NDA. This is its first approval. |
| CHEMBL2106939 | Polihexanide | 2024 EU | EPAR akantior | y | y | yes | Marketing authorisation issued 22/08/2024 |  |
| CHEMBL2107067 | Testosterone undecanoate | 2014 US | NDA 022219 | y | y | unclear | 03/05/2014 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL2107214 | Iomeprol | 2024 US | NDA 216016 | y | y | yes | 11/27/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2107333 | Dimethyl fumarate | 2013 US | NDA 204063 | y | y | yes | 03/27/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2107360 | Paliperidone palmitate | 2006 US | NDA 021999 | y | y | yes | 12/19/2006 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "INVEGA PALIPERIDONE 3MG TABLET, EXTENDED RELEASE;ORAL Prescription AB ". |
| CHEMBL2107381 | Uridine triacetate | 2015 US | NDA 208169 | y | y | yes | 09/04/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2107486 | Tebipenem pivoxil | 2026 US | NDA 215960 | y | y | yes | 06/17/2026 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2107726 | Arimoclomol | 2024 US | NDA 214927 | y | y | yes | 09/20/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2107797 | Norgestrel | 1973 US | NDA 017031 | y | y | unclear | 10/23/1973 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL2107816 | Radium RA 223 dichloride | 2013 US | NDA 203971 | y | y | yes | 05/15/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2107825 | Tenofovir alafenamide | 2016 US | NDA 208464 | y | y | unclear | 11/10/2016 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL2107826 | Vibegron | 2020 US | NDA 213006 | y | y | yes | 12/23/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2107830 | Empagliflozin | 2014 US | NDA 204629 | y | y | yes | 08/01/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2107831 | Lusutrombopag | 2018 US | NDA 210923 | y | y | yes | 07/31/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2107834 | Riociguat | 2013 US | NDA 204819 | y | y | yes | 10/08/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2107840 | Patiromer calcium | 2015 US | NDA 205739 | y | y | yes | 10/21/2015 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "VELTASSA PATIROMER SORBITEX CALCIUM EQ 8.4GM BASE/PACKET POWDER;ORAL P". |
| CHEMBL2107841 | Albiglutide | 2014 US | BLA 125431 | y | y | yes | 04/15/2014 ORIG-1 Approval |  |
| CHEMBL2107856 | Imetelstat | 2024 US | NDA 217779 | y | y | yes | 06/06/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2107857 | Metreleptin | 2014 US | BLA 125390 | y | y | yes | 02/24/2014 ORIG-1 Approval |  |
| CHEMBL2107869 | Insulin degludec | 2013 EU | EPAR tresiba | y | y | yes | Marketing authorisation issued 20/01/2013 |  |
| CHEMBL2107873 | Vonicog alfa | 2018 EU | EPAR veyvondi | y | y | yes | Marketing authorisation issued 31/08/2018 |  |
| CHEMBL2107874 | Romosozumab | 2019 US | BLA 761062 | y | y | yes | 04/09/2019 ORIG-1 Approval |  |
| CHEMBL2107875 | Patiromer | 2015 US | NDA 205739 | y | y | yes | 10/21/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2107884 | Reslizumab | 2016 US | BLA 761033 | y | y | yes | 03/23/2016 ORIG-1 Approval |  |
| CHEMBL2107885 | Reteplase | 1996 US | Purple Book 103786 | y | y | yes | BLA 103786 Retavase Original, October 30, 1996 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL2107891 | Tasonermin | 1999 EU | EPAR beromun | y | y | yes | Marketing authorisation issued 12/04/1999 |  |
| CHEMBL2107909 | Rabies vaccine | 1997 US | Purple Book 103334 | y | y | yes | BLA 103334 Rabavert Original, October 20, 1997 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL2108021 | Besilesomab | 2010 EU | EPAR scintimun | y | y | yes | Marketing authorisation issued 11/01/2010 |  |
| CHEMBL2108027 | Dulaglutide | 2014 US | BLA 125469 | y | y | yes | 09/18/2014 ORIG-1 Approval |  |
| CHEMBL2108035 | Incobotulinumtoxina | 2010 US | BLA 125360 | y | y | yes | 07/30/2010 ORIG-1 Approval |  |
| CHEMBL2108041 | Ocrelizumab | 2017 US | BLA 761053 | y | y | yes | 03/28/2017 ORIG-1 Approval |  |
| CHEMBL2108074 | Pancrelipase | 1996 US | Purple Book 020580 | y | y | yes | BLA 020580 Cotazym Original, December 9, 1996 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL2108078 | Parathyroid hormone | 2006 EU | EPAR preotact | y | y | yes | Marketing authorisation issued 24/04/2006 | EMA status: Withdrawn. |
| CHEMBL2108106 | Tocofersolan | 2009 EU | EPAR vedrop | y | y | yes | Marketing authorisation issued 23/07/2009 |  |
| CHEMBL2108157 | Votumumab | 1998 EU | EPAR humaspect | y | y | yes | Marketing authorisation issued 25/09/1998 | EMA status: Withdrawn. |
| CHEMBL2108175 | Human coagulation factor viii | 1974 US | Purple Book 101130 | y | y | yes | BLA 101130 Koate Original, January 24, 1974 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL2108184 | Crofelemer | 2012 US | NDA 202292 | y | y | yes | 12/31/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2108185 | Corifollitropin alfa | 2010 EU | EPAR elonva | y | y | yes | Marketing authorisation issued 25/01/2010 |  |
| CHEMBL2108214 | Agalsidase alfa | 2001 EU | EPAR replagal | y | y | yes | Marketing authorisation issued 03/08/2001 |  |
| CHEMBL2108253 | Arcitumomab | 1996 EU | EPAR cea-scan | y | y | yes | Marketing authorisation issued 04/10/1996 | EMA status: Withdrawn. |
| CHEMBL2108278 | Eteplirsen | 2016 US | NDA 206488 | y | y | yes | 09/19/2016 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2108282 | Catridecacog | 2012 EU | EPAR novothirteen | y | y | yes | Marketing authorisation issued 03/09/2012 |  |
| CHEMBL2108286 | Turoctocog alfa | 2013 US | Purple Book 125466 | y | y | yes | BLA 125466 Novoeight Original, October 15, 2013 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL2108290 | Epoetin theta | 2009 EU | EPAR biopoin | y | y | yes | Marketing authorisation issued 23/10/2009 |  |
| CHEMBL2108304 | Alipogene tiparvovec | 2012 EU | EPAR glybera | y | y | yes | Marketing authorisation issued 25/10/2012 | EMA status: Expired. |
| CHEMBL2108311 | Asfotase alfa | 2015 US | BLA 125513 | y | y | yes | 10/23/2015 ORIG-1 Approval |  |
| CHEMBL2108319 | Simoctocog alfa | 2014 EU | EPAR nuwiq | y | y | yes | Marketing authorisation issued 22/07/2014 |  |
| CHEMBL2108334 | Eptacog alfa (activated) | 1996 EU | EPAR novoseven | y | y | yes | Marketing authorisation issued 23/02/1996 |  |
| CHEMBL2108336 | Lixisenatide | 2013 EU | EPAR lyxumia | y | y | yes | Marketing authorisation issued 31/01/2013 | EMA status: Withdrawn. |
| CHEMBL2108348 | Nonacog beta pegol | 2017 EU | EPAR refixia | y | y | yes | Marketing authorisation issued 02/06/2017 |  |
| CHEMBL2108350 | Conestat alfa | 2010 EU | EPAR ruconest | y | y | yes | Marketing authorisation issued 28/10/2010 |  |
| CHEMBL2108354 | Ublituximab | 2022 US | BLA 761238 | y | y | yes | 12/28/2022 ORIG-1 Approval |  |
| CHEMBL2108396 | Defibrotide | 2013 EU | EPAR defitelio | y | y | yes | Marketing authorisation issued 18/10/2013 |  |
| CHEMBL2108427 | Menotropins | 1975 US | Purple Book 017646 | y | y | yes | BLA 017646 Pergonal Original, August 22, 1975 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL2108429 | Mepolizumab | 2015 US | BLA 125526 | y | y | yes | 11/04/2015 ORIG-1 Approval |  |
| CHEMBL2108546 | Pegaspargase | 1994 US | BLA 103411 | y | y | yes | 02/01/1994 ORIG-1 Approval |  |
| CHEMBL2108570 | Abobotulinumtoxina | 2009 US | BLA 125274 | y | y | yes | 04/29/2009 ORIG-1 Approval |  |
| CHEMBL2108574 | Antithrombin iii human | 1991 US | Purple Book 103196 | y | y | yes | BLA 103196 Thrombate Iii Original, December 30, 1991 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL2108581 | Catumaxomab | 2009 EU | EPAR removab | y | y | yes | Marketing authorisation issued 20/04/2009 | EMA status: Withdrawn. |
| CHEMBL2108593 | Epoetin zeta | 2007 EU | EPAR retacrit | y | y | yes | Marketing authorisation issued 18/12/2007 |  |
| CHEMBL2108594 | Eptotermin alfa | 2001 EU | EPAR osigraft | y | y | yes | Marketing authorisation issued 17/05/2001 | EMA status: Withdrawn. |
| CHEMBL2108597 | Ferric carboxymaltose | 2013 US | NDA 203565 | y | y | unclear | 07/25/2013 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL2108611 | Inotuzumab ozogamicin | 2017 US | BLA 761040 | y | y | yes | 08/17/2017 ORIG-1 Approval |  |
| CHEMBL2108638 | Raxibacumab | 2012 US | BLA 125349 | y | y | yes | 12/14/2012 ORIG-1 Approval |  |
| CHEMBL2108658 | Tremelimumab | 2022 US | BLA 761289 | y | y | yes | 10/21/2022 ORIG-1 Approval |  |
| CHEMBL2108670 | Bezlotoxumab | 2016 US | BLA 761046 | y | y | yes | 10/21/2016 ORIG-1 Approval |  |
| CHEMBL2108675 | Dupilumab | 2017 US | BLA 761055 | y | y | yes | 03/28/2017 ORIG-1 Approval |  |
| CHEMBL2108676 | Elosulfase alfa | 2014 US | BLA 125460 | y | y | yes | 02/14/2014 ORIG-1 Approval |  |
| CHEMBL2108677 | Peginterferon beta-1a | 2014 US | BLA 125499 | y | y | yes | 08/15/2014 ORIG-1 Approval |  |
| CHEMBL2108681 | Tildrakizumab | 2018 US | BLA 761067 | y | y | yes | 03/20/2018 ORIG-1 Approval |  |
| CHEMBL2108702 | Imetelstat sodium | 2024 US | NDA 217779 | y | y | yes | 06/06/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2108709 | Collagenase clostridium histolyticum | 1965 US | BLA 101995 | y | y | yes | 06/04/1965 ORIG-1 Approval | Page names a different salt, ester or name: "SANTYL COLLAGENASE 250U/GRAM OINTMENT;TOPICAL Prescription None No No ". |
| CHEMBL2108724 | Semaglutide | 2017 US | NDA 209637 | y | y | yes | 12/05/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2108726 | Technetium TC 99M tilmanocept | 2013 US | NDA 202207 | y | y | yes | 03/13/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2108727 | Talimogene laherparepvec | 2015 US | Purple Book 125518 | y | y | yes | BLA 125518 Imlygic Original, October 27, 2015 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL2108728 | Calaspargase pegol | 2018 US | BLA 761102 | y | y | yes | 12/20/2018 ORIG-1 Approval |  |
| CHEMBL2108730 | Sarilumab | 2017 US | BLA 761037 | y | y | yes | 05/22/2017 ORIG-1 Approval |  |
| CHEMBL2108738 | Nivolumab | 2014 US | BLA 125554 | y | y | yes | 12/22/2014 ORIG-1 Approval |  |
| CHEMBL2108791 | Tenecteplase | 2000 US | BLA 103909 | y | y | yes | 06/02/2000 ORIG-1 Approval |  |
| CHEMBL2108809 | Sulesomab | 1997 EU | EPAR leukoscan | y | y | yes | Marketing authorisation issued 14/02/1997 | EMA status: Withdrawn. |
| CHEMBL2108822 | Typhoid vi polysaccharide vaccine | 2000 US | Purple Book 103936 | y | y | yes | BLA 103936 Typhim Vi Original, February 4, 2000 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL2108888 | Agalsidase beta | 2001 EU | EPAR fabrazyme | y | y | yes | Marketing authorisation issued 03/08/2001 |  |
| CHEMBL2108905 | Bcg vaccine | 1989 US | Purple Book 103050 | y | y | yes | BLA 103050 N/A Original, June 21, 1989 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL2108931 | Crisantaspase | 2021 US | BLA 761179 | y | y | yes | 06/30/2021 ORIG-1 Approval | Page names a different salt, ester or name: "RYLAZE ASPARAGINASE ERWINIA CHRYSANTHEMI (RECOMBINANT)-RYWN 10MG/0.5ML". |
| CHEMBL2108989 | Asparaginase | 1978 US | BLA 101063 | y | y | yes | 01/10/1978 ORIG-1 Approval |  |
| CHEMBL2109036 | Igovomab | 1996 EU | EPAR indimacis-125 | y | y | yes | Marketing authorisation issued 04/10/1996 | EMA status: Withdrawn. |
| CHEMBL2109042 | Influenza virus vaccine | 1998 US | Purple Book 103837 | y | y | yes | BLA 103837 Fluvirin Original, November 3, 1998 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL2109047 | Interferon alfa-n3 | 1989 US | BLA 103158 | y | y | yes | 10/10/1989 ORIG-1 Approval |  |
| CHEMBL2109065 | Drotrecogin alfa (activated) | 2001 US | Purple Book 125029 | y | y | yes | BLA 125029 Xigris Original, November 21, 2001 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL2109072 | Fibrinogen, human | 1947 US | Federal Register 1978 | y | y | yes | has been licensed since 1947 | Federal Register notice (page 1132 of the 6 Jan 1978 issue, found at page 82 of the 204-page PDF). The same notice says all fibrinogen (human) licences were revoked as of 7 Dec 1977, so 1947 is a first-licence year for a product no longer licensed then. |
| CHEMBL2109092 | Epoetin beta | 1997 EU | EPAR neorecormon | y | y | yes | Marketing authorisation issued 16/07/1997 |  |
| CHEMBL2109093 | Epoetin delta | 2002 EU | EPAR dynepo | y | y | yes | Marketing authorisation issued 18/03/2002 | EMA status: Withdrawn. |
| CHEMBL2109137 | Moroctocog alfa | 1999 EU | EPAR refacto-af | y | y | yes | Marketing authorisation issued 13/04/1999 |  |
| CHEMBL2109171 | Dibotermin alfa | 2002 EU | EPAR inductos | y | y | yes | Marketing authorisation issued 09/09/2002 |  |
| CHEMBL2109201 | Mumps virus vaccine live | 1967 US | Purple Book 101072 | y | y | yes | BLA 101072 MumpsVax Original, December 28, 1967 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL2109205 | Coagulation factor ix recombinant human | 1997 EU | EPAR benefix | y | y | yes | Marketing authorisation issued 27/08/1997 |  |
| CHEMBL2109334 | Inebilizumab | 2020 US | BLA 761142 | y | y | yes | 06/11/2020 ORIG-1 Approval |  |
| CHEMBL2109427 | Zolbetuximab | 2024 US | BLA 761365 | y | y | yes | 10/18/2024 ORIG-1 Approval |  |
| CHEMBL2109540 | Alirocumab | 2015 US | BLA 125559 | y | y | yes | 07/24/2015 ORIG-1 Approval |  |
| CHEMBL2109624 | Caplacizumab | 2018 EU | EPAR cablivi | y | y | yes | Marketing authorisation issued 30/08/2018 |  |
| CHEMBL2109636 | Vilobelimab | 2025 EU | EPAR gohibic | y | y | yes | Marketing authorisation issued 13/01/2025 |  |
| CHEMBL2110553 | Gallium citrate | 1976 US | NDA 017478 | y | y | yes | 05/17/1976 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2110563 | Cyanocobalamin | 1949 US | NDA 007012 | y | y | yes | 09/15/1949 ORIG-1 Approval |  |
| CHEMBL2110588 | Eliglustat | 2014 US | NDA 205494 | y | y | yes | 08/19/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2110725 | Vinflunine | 2009 EU | EPAR javlor | y | y | yes | Marketing authorisation issued 21/09/2009 |  |
| CHEMBL2110732 | Dacomitinib anhydrous | 2018 US | NDA 211288 | y | y | yes | 09/27/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2111097 | Levamlodipine | 2019 US | NDA 212895 | y | y | unclear | 12/19/2019 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL2111100 | Mifamurtide acid | 2009 EU | EPAR mepact | y | y | yes | Marketing authorisation issued 06/03/2009 |  |
| CHEMBL2111101 | Pimavanserin | 2016 US | NDA 207318 | y | y | yes | 04/29/2016 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2111112 | Vernakalant | 2010 EU | EPAR brinavess | y | y | yes | Marketing authorisation issued 01/09/2010 |  |
| CHEMBL211456 | Ephedrine | 2016 US | NDA 208289 | y | y | yes | 04/29/2016 ORIG-1 Approval Type 7 - Drug Already Marketed without Approved NDA | FDA class Type 7: already marketed before it had an approved NDA. This is its first approval. |
| CHEMBL2135460 | Terlipressin | 2022 US | NDA 022231 | y | y | yes | 09/14/2022 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2141296 | Ixazomib | 2015 US | NDA 208462 | y | y | yes | 11/20/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2146883 | Cobimetinib | 2015 US | NDA 206192 | y | y | yes | 11/10/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2159122 | Eluxadoline | 2015 US | NDA 206940 | y | y | yes | 05/27/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2165326 | Aprocitentan | 2024 US | NDA 217686 | y | y | yes | 03/19/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL21731 | Maprotiline | 1980 US | NDA 017543 | y | y | yes | 12/01/1980 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2178422 | Rimegepant | 2020 US | NDA 212728 | y | y | yes | 02/27/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2181927 | Finerenone | 2021 US | NDA 215341 | y | y | yes | 07/09/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL218394 | Boceprevir | 2011 US | NDA 202258 | y | y | unclear | 05/13/2011 ORIG-1 Approval Type 4 - New Combination | FDA class "Type 4 - New Combination": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL218490 | Dorzolamide | 1994 US | NDA 020408 | y | y | yes | 12/09/1994 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL218650 | Delamanid | 2014 EU | EPAR deltyba | y | y | yes | Marketing authorisation issued 27/04/2014 |  |
| CHEMBL22 | Trimethoprim | 1980 US | NDA 017943 | y | y | unclear | 05/30/1980 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL220491 | Brinzolamide | 1998 US | NDA 020816 | y | y | yes | 04/01/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL220492 | Topiramate | 1996 US | NDA 020505 | y | y | yes | 12/24/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2205807 | Abametapir | 2020 US | NDA 206966 | y | y | yes | 07/24/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2216870 | Idelalisib | 2014 US | NDA 205858 | y | y | yes | 07/23/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2218896 | Nabilone | 1985 US | NDA 018677 | y | y | yes | 12/26/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2219418 | Naloxegol | 2014 US | NDA 204760 | y | y | yes | 09/16/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2219425 | Aripiprazole lauroxil | 2015 US | NDA 207533 | y | y | yes | 10/05/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2219536 | Mipomersen | 2013 US | NDA 203568 | y | y | yes | 01/29/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL221959 | Tofacitinib | 2012 US | NDA 203214 | y | y | yes | 11/06/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2219640 | Strontium chloride | 1993 US | NDA 020134 | y | y | yes | 06/18/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2220442 | Fluvastatin | 1993 US | NDA 020261 | y | y | yes | 12/31/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2221250 | Capreomycin | 1971 US | NDA 050095 | y | y | yes | 06/02/1971 ORIG-1 Approval |  |
| CHEMBL2221312 | Gadoxetic acid | 2008 US | NDA 022090 | y | y | yes | 07/03/2008 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL222559 | Tipranavir | 2005 US | NDA 021814 | y | y | yes | 06/22/2005 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL222813 | Zanamivir | 1999 US | NDA 021036 | y | y | yes | 07/26/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL223228 | Efavirenz | 1998 US | NDA 020972 | y | y | yes | 09/17/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL225072 | Pemetrexed | 2004 US | NDA 021462 | y | y | yes | 02/04/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL227875 | Pretomanid | 2019 US | NDA 212862 | y | y | yes | 08/14/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL23 | Diltiazem | 1982 US | NDA 018602 | y | y | yes | 11/05/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL230158 | Seladelpar | 2024 US | NDA 217899 | y | y | yes | 08/14/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL231068 | Flibanserin | 2015 US | NDA 022526 | y | y | yes | 08/18/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL231779 | Apixaban | 2011 EU | EPAR eliquis | y | y | yes | Marketing authorisation issued 18/05/2011 |  |
| CHEMBL231813 | Telaprevir | 2011 US | NDA 201917 | y | y | unclear | 05/23/2011 ORIG-1 Approval Type 4 - New Combination | FDA class "Type 4 - New Combination": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL2325741 | Capivasertib | 2023 US | NDA 218197 | y | y | yes | 11/16/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2336071 | Siponimod | 2019 US | NDA 209884 | y | y | yes | 03/26/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2338329 | Roxadustat | 2021 EU | EPAR evrenzo | y | y | yes | Marketing authorisation issued 18/08/2021 |  |
| CHEMBL2338675 | Fosdenopterin | 2021 US | NDA 214018 | y | y | yes | 02/26/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2348780 | Vamorolone | 2023 US | NDA 215239 | y | y | yes | 10/26/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2355051 | Clomiphene | 1967 US | NDA 016131 | y | y | yes | 02/01/1967 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2364608 | Doravirine | 2018 US | NDA 210806 | y | y | yes | 08/30/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2364612 | Latanoprostene bunod | 2017 US | NDA 207795 | y | y | yes | 11/02/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2364632 | Sarecycline | 2018 US | NDA 209521 | y | y | yes | 10/01/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2364638 | Ubrogepant | 2019 US | NDA 211765 | y | y | yes | 12/23/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2364639 | Valbenazine | 2017 US | NDA 209241 | y | y | yes | 04/11/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2364648 | Guselkumab | 2017 US | BLA 761061 | y | y | yes | 07/13/2017 ORIG-1 Approval |  |
| CHEMBL2364649 | Margetuximab | 2020 US | BLA 761150 | y | y | yes | 12/16/2020 ORIG-1 Approval |  |
| CHEMBL2364653 | Anifrolumab | 2021 US | BLA 761123 | y | y | yes | 07/30/2021 ORIG-1 Approval |  |
| CHEMBL2364655 | Evolocumab | 2015 US | BLA 125522 | y | y | yes | 08/27/2015 ORIG-1 Approval |  |
| CHEMBL2364968 | Ergoloid | 1953 US | NDA 009087 | y | y | yes | 11/05/1953 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2368925 | Dolasetron | 1997 US | NDA 020623 | y | y | yes | 09/11/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL237500 | Linagliptin | 2011 US | NDA 201280 | y | y | yes | 05/02/2011 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL238804 | Selexipag | 2015 US | NDA 207947 | y | y | yes | 12/21/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2396661 | Alpelisib | 2019 US | NDA 212526 | y | y | yes | 05/24/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2397415 | Zavegepant | 2023 US | NDA 216386 | y | y | yes | 03/09/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL24 | Atenolol | 1981 US | NDA 018240 | y | y | yes | 08/19/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2403108 | Ceritinib | 2014 US | NDA 205755 | y | y | yes | 04/29/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2403238 | Cabotegravir | 2020 EU | EPAR vocabria | y | y | yes | Marketing authorisation issued 17/12/2020 |  |
| CHEMBL240597 | Chenodiol | 1983 US | NDA 018513 | y | y | yes | 07/28/1983 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL243712 | Amisulpride | 2020 US | NDA 209510 | y | y | yes | 02/26/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL2443262 | Oliceridine | 2020 US | NDA 210730 | y | y | yes | 08/07/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL24778 | Silodosin | 2008 US | NDA 022206 | y | y | yes | 10/08/2008 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL24828 | Vandetanib | 2011 US | NDA 022405 | y | y | yes | 04/06/2011 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL25 | Aspirin | 1965 US | NDA 016030 | y | y | unclear | 06/25/1965 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL252556 | Idebenone | 2015 EU | EPAR raxone | y | y | yes | Marketing authorisation issued 08/09/2015 |  |
| CHEMBL254316 | Raltegravir | 2007 US | NDA 022145 | y | y | yes | 10/12/2007 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL254328 | Abiraterone | 2011 US | NDA 202379 | y | y | yes | 04/28/2011 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL255863 | Nilotinib | 2007 US | NDA 022068 | y | y | yes | 10/29/2007 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL256907 | Maraviroc | 2007 US | NDA 022128 | y | y | yes | 08/06/2007 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL256997 | Ataluren | 2014 EU | EPAR translarna | y | y | yes | Marketing authorisation issued 31/07/2014 | EMA status: Expired. |
| CHEMBL259209 | Milnacipran | 2009 US | NDA 022256 | y | y | yes | 01/14/2009 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL259571 | Tapinarof | 2022 US | NDA 215272 | y | y | yes | 05/23/2022 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL262777 | Vancomycin | 1964 US | ANDA 060180 | y | y | unclear | 11/06/1964 ORIG-1 Approval | The page is an ANDA (generic-type application). SOURCES.md says only NDA and BLA applications count and ANDAs are never used as the year. This is an old antibiotic record, which SOURCES.md says may be the historical original approval. |
| CHEMBL264241 | Anidulafungin | 2006 US | NDA 021632 | y | y | yes | 02/17/2006 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL267345 | Amphotericin b | 1964 US | ANDA 060570 | y | y | unclear | 11/12/1964 ORIG-1 Approval | The page is an ANDA (generic-type application). SOURCES.md says only NDA and BLA applications count and ANDAs are never used as the year. This is an old antibiotic record, which SOURCES.md says may be the historical original approval. |
| CHEMBL267936 | Mecamylamine | 1956 US | NDA 010251 | y | y | yes | 03/01/1956 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL269732 | Tacrolimus anhydrous | 1994 US | NDA 050708 | y | y | yes | 04/08/1994 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL27 | Propranolol | 1967 US | NDA 016418 | y | y | yes | 11/13/1967 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL270190 | Alvimopan | 2008 US | NDA 021775 | y | y | yes | 05/20/2008 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL271227 | Abiraterone acetate | 2011 US | NDA 202379 | y | y | yes | 04/28/2011 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL276568 | Cefprozil anhydrous, (e)- | 1991 US | NDA 050664 | y | y | yes | 12/23/1991 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "CEFZIL CEFPROZIL 250MG **Federal Register determination that product w". |
| CHEMBL276832 | Hydralazine | 1953 US | NDA 008303 | y | y | yes | 01/15/1953 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL278020 | Neostigmine | 2013 US | NDA 204078 | y | y | unclear | 05/31/2013 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL284092 | Gepirone | 2023 US | NDA 021164 | y | y | yes | 09/22/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL284348 | Dalfampridine | 2010 US | NDA 022250 | y | y | yes | 01/22/2010 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL285674 | Estazolam | 1990 US | NDA 019080 | y | y | yes | 12/26/1990 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL288441 | Bosutinib | 2012 US | NDA 203341 | y | y | yes | 09/04/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL289469 | Granisetron | 1993 US | NDA 020239 | y | y | yes | 12/29/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL29 | Penicillin g | 1947 US | ANDA 060074 | y | y | unclear | 02/06/1947 ORIG-1 Approval | The page is an ANDA (generic-type application). SOURCES.md says only NDA and BLA applications count and ANDAs are never used as the year. This is an old antibiotic record, which SOURCES.md says may be the historical original approval. |
| CHEMBL290916 | Edaravone | 2017 US | NDA 209176 | y | y | yes | 05/05/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL290960 | Nifurtimox | 2020 US | NDA 213464 | y | y | yes | 08/06/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL291657 | Crinecerfont | 2024 US | NDA 218808 | y | y | yes | 12/13/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL294199 | Capsaicin | 2009 US | NDA 022395 | y | y | yes | 11/16/2009 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL295698 | Levoketoconazole | 2021 US | NDA 214133 | y | y | unclear | 12/30/2021 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL296306 | Lactulose | 1976 US | NDA 017657 | y | y | yes | 03/25/1976 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL298470 | Tafenoquine | 2018 US | NDA 210795 | y | y | yes | 07/20/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL298734 | Lonafarnib | 2020 US | NDA 213969 | y | y | yes | 11/20/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3 | Nicotine | 1984 US | NDA 018612 | y | y | yes | 01/13/1984 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL30 | Cimetidine | 1977 US | NDA 017920 | y | y | yes | 08/16/1977 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL301265 | Pramipexole | 1997 US | NDA 020667 | y | y | yes | 07/01/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3039502 | Duvelisib | 2018 US | NDA 211155 | y | y | yes | 09/24/2018 ORIG-1 Approval |  |
| CHEMBL3039507 | Sotagliflozin | 2019 EU | EPAR zynquista | y | y | yes | Marketing authorisation issued 26/04/2019 | EMA status: Withdrawn. |
| CHEMBL3039520 | Lasmiditan | 2019 US | NDA 211280 | y | y | yes | 10/11/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3039537 | Sebelipase alfa | 2015 US | BLA 125561 | y | y | yes | 12/08/2015 ORIG-1 Approval |  |
| CHEMBL3039540 | Aducanumab | 2021 US | BLA 761178 | y | y | yes | 06/07/2021 ORIG-1 Approval |  |
| CHEMBL3039545 | Luspatercept | 2019 US | BLA 761136 | y | y | yes | 11/08/2019 ORIG-1 Approval |  |
| CHEMBL3039598 | Fosinopril | 1991 US | NDA 019915 | y | y | yes | 05/16/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL306700 | Viloxazine | 2021 US | NDA 211964 | y | y | yes | 04/02/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL308954 | Etravirine | 2008 US | NDA 022187 | y | y | yes | 01/18/2008 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3099695 | Osilodrostat | 2020 US | NDA 212801 | y | y | yes | 03/06/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL31 | Gatifloxacin | 2003 US | NDA 021493 | y | y | unclear | 03/28/2003 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL3137309 | Venetoclax | 2016 US | NDA 208573 | y | y | yes | 04/11/2016 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3137312 | Dasabuvir | 2015 EU | EPAR exviera | y | y | yes | Marketing authorisation issued 14/01/2015 | EMA status: Withdrawn. |
| CHEMBL3137320 | Talazoparib | 2018 US | NDA 211651 | y | y | yes | 10/16/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3137327 | Omega-3-carboxylic acids | 2014 US | NDA 205060 | y | y | unclear | 05/05/2014 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL3137342 | Dinutuximab | 2015 US | BLA 125516 | y | y | yes | 03/10/2015 ORIG-1 Approval |  |
| CHEMBL3137343 | Pembrolizumab | 2014 US | BLA 125514 | y | y | yes | 09/04/2014 ORIG-1 Approval |  |
| CHEMBL313972 | Masoprocol | 1992 US | NDA 019940 | y | y | yes | 09/04/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL314854 | Fingolimod | 2010 US | NDA 022527 | y | y | yes | 09/21/2010 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL315985 | Eslicarbazepine | 2009 EU | EPAR exalief | y | y | yes | Marketing authorisation issued 21/04/2009 | EMA status: Lapsed. |
| CHEMBL317052 | Regadenoson anhydrous | 2008 US | NDA 022161 | y | y | yes | 04/10/2008 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3183075 | Nizatidine | 1988 US | NDA 019508 | y | y | yes | 04/12/1988 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3183409 | Apalutamide | 2018 US | NDA 210951 | y | y | yes | 02/14/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3184512 | Clindamycin phosphate | 1970 US | NDA 050162 | y | y | yes | 02/22/1970 ORIG-1 Approval | Page names a different salt, ester or name: "CLEOCIN HYDROCHLORIDE CLINDAMYCIN HYDROCHLORIDE EQ 75MG BASE CAPSULE;O". |
| CHEMBL3187365 | Asenapine | 2009 US | NDA 022117 | y | y | yes | 08/13/2009 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3187723 | Binimetinib | 2018 US | NDA 210498 | y | y | yes | 06/27/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3188267 | Capmatinib | 2020 US | NDA 213591 | y | y | yes | 05/06/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL32 | Moxifloxacin | 1999 US | NDA 021085 | y | y | yes | 12/10/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3218576 | Copanlisib | 2017 US | NDA 209936 | y | y | yes | 09/14/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL325041 | Bortezomib | 2003 US | NDA 021602 | y | y | yes | 05/13/2003 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3261331 | Resmetirom | 2024 US | NDA 217785 | y | y | yes | 03/14/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL328190 | Lasofoxifene | 2009 EU | EPAR fablyn | y | y | yes | Marketing authorisation issued 24/02/2009 | EMA status: Lapsed. |
| CHEMBL3286830 | Lorlatinib | 2018 US | NDA 210868 | y | y | yes | 11/02/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3291398 | Lefamulin | 2019 US | NDA 211672 | y | y | yes | 08/19/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL33 | Levofloxacin anhydrous | 1996 US | NDA 020634 | y | y | unclear | 12/20/1996 ORIG-1 Approval Type 3 - New Dosage Form N/A | FDA class "Type 3 - New Dosage Form N/A": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL3301572 | Nusinersen | 2016 US | NDA 209531 | y | y | yes | 12/23/2016 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3301574 | Tisagenlecleucel | 2017 US | Purple Book 125646 | y | y | yes | BLA 125646 Kymriah Original, August 30, 2017 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL3301581 | Abaloparatide | 2017 US | NDA 208743 | y | y | yes | 04/28/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3301582 | Polatuzumab vedotin | 2019 US | BLA 761121 | y | y | yes | 06/10/2019 ORIG-1 Approval |  |
| CHEMBL3301587 | Durvalumab | 2017 US | BLA 761069 | y | y | yes | 05/01/2017 ORIG-1 Approval |  |
| CHEMBL3301589 | Enfortumab vedotin | 2019 US | BLA 761137 | y | y | yes | 12/18/2019 ORIG-1 Approval |  |
| CHEMBL3301592 | Sodium zirconium cyclosilicate | 2018 US | NDA 207078 | y | y | yes | 05/18/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3301594 | Fostemsavir | 2020 US | NDA 212950 | y | y | yes | 07/02/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3301597 | Ferric citrate | 2014 US | NDA 205874 | y | y | unclear | 09/05/2014 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL3301607 | Filgotinib | 2020 EU | EPAR jyseleca | y | y | yes | Marketing authorisation issued 24/09/2020 |  |
| CHEMBL3301610 | Abemaciclib | 2017 US | NDA 208716 | y | y | yes | 09/28/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3301612 | Encorafenib | 2018 US | NDA 210496 | y | y | yes | 06/27/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3301622 | Gilteritinib | 2018 US | NDA 211349 | y | y | yes | 11/28/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3301624 | Setmelanotide | 2020 US | NDA 213793 | y | y | yes | 11/25/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3301669 | Dalbavancin | 2014 US | NDA 021883 | y | y | yes | 05/23/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3301675 | Linaclotide | 2012 US | NDA 202811 | y | y | yes | 08/30/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3301800 | Cefprozil | 1991 US | NDA 050664 | y | y | yes | 12/23/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3304485 | Tenapanor | 2019 US | NDA 211801 | y | y | yes | 09/12/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3306803 | Lumateperone | 2019 US | NDA 209500 | y | y | yes | 12/20/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3311228 | Oteseconazole | 2022 US | NDA 215888 | y | y | yes | 04/26/2022 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3317856 | Gepotidacin | 2025 US | NDA 218230 | y | y | yes | 03/25/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3348923 | Tovorafenib | 2024 US | NDA 217700 | y | y | yes | 04/23/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3349607 | Pasireotide | 2012 US | NDA 200677 | y | y | yes | 12/14/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL334966 | Cangrelor | 2015 US | NDA 204958 | y | y | yes | 06/22/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3353410 | Osimertinib | 2015 US | NDA 208065 | y | y | yes | 11/13/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3358920 | Etrasimod | 2023 US | NDA 216956 | y | y | yes | 10/12/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL33986 | Butorphanol | 1978 US | NDA 017857 | y | y | yes | 08/22/1978 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3402762 | Tepotinib | 2021 US | NDA 214096 | y | y | yes | 02/03/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3414621 | Tazemetostat | 2020 US | NDA 211723 | y | y | yes | 01/23/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL34259 | Methotrexate | 1953 US | NDA 008085 | y | y | yes | 12/07/1953 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL343448 | Romidepsin | 2009 US | NDA 022393 | y | y | yes | 11/05/2009 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL344159 | Tolvaptan | 2009 US | NDA 022275 | y | y | yes | 05/19/2009 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL35 | Furosemide | 1966 US | NDA 016273 | y | y | yes | 07/01/1966 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL354077 | Amifampridine | 2009 EU | EPAR firdapse | y | y | yes | Marketing authorisation issued 23/12/2009 |  |
| CHEMBL3544921 | Cerliponase alfa | 2017 US | BLA 761052 | y | y | yes | 04/27/2017 ORIG-1 Approval |  |
| CHEMBL3544926 | Obiltoxaximab | 2016 US | BLA 125509 | y | y | yes | 03/18/2016 ORIG-1 Approval |  |
| CHEMBL3544988 | Daprodustat | 2023 US | NDA 216951 | y | y | yes | 02/01/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3544994 | Volanesorsen | 2019 EU | EPAR waylivra | y | y | yes | Marketing authorisation issued 03/05/2019 |  |
| CHEMBL3544996 | Idarucizumab | 2015 US | BLA 761025 | y | y | yes | 10/16/2015 ORIG-1 Approval |  |
| CHEMBL3545110 | Ribociclib | 2017 US | NDA 209092 | y | y | yes | 03/13/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3545131 | Isatuximab | 2020 US | BLA 761113 | y | y | yes | 03/02/2020 ORIG-1 Approval |  |
| CHEMBL3545132 | Mirvetuximab soravtansine | 2022 US | BLA 761310 | y | y | yes | 11/14/2022 ORIG-1 Approval |  |
| CHEMBL3545184 | Etelcalcetide | 2016 EU | EPAR parsabiv | y | y | yes | Marketing authorisation issued 11/11/2016 |  |
| CHEMBL3545185 | Selinexor | 2019 US | NDA 212306 | y | y | yes | 07/03/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3545189 | Lanadelumab | 2018 US | BLA 761090 | y | y | yes | 08/23/2018 ORIG-1 Approval |  |
| CHEMBL3545191 | Evinacumab | 2021 US | BLA 761181 | y | y | yes | 02/11/2021 ORIG-1 Approval |  |
| CHEMBL3545262 | Sacituzumab govitecan | 2020 US | BLA 761115 | y | y | yes | 04/22/2020 ORIG-1 Approval |  |
| CHEMBL3545311 | Brigatinib | 2017 US | NDA 208772 | y | y | yes | 04/28/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3545313 | Bempedoic acid | 2020 US | NDA 211616 | y | y | yes | 02/21/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3545367 | Lemborexant | 2019 US | NDA 212028 | y | y | yes | 12/20/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3545376 | Erdafitinib | 2019 US | NDA 212018 | y | y | yes | 04/12/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL354541 | Lomitapide | 2012 US | NDA 203858 | y | y | yes | 12/21/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3545432 | Ixazomib citrate | 2015 US | NDA 208462 | y | y | yes | 11/20/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3545985 | Benzphetamine | 1960 US | NDA 012427 | y | y | yes | 10/26/1960 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3546271 | Flortaucipir | 2020 US | NDA 212123 | y | y | yes | 05/28/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3590187 | Clascoterone | 2020 US | NDA 213433 | y | y | yes | 08/26/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL36 | Pyrimethamine | 1953 US | NDA 008578 | y | y | yes | 01/23/1953 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3608680 | Fezolinetant | 2023 US | NDA 216578 | y | y | yes | 05/12/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL361497 | Artesunate | 2020 US | NDA 213036 | y | y | yes | 05/26/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3622821 | Upadacitinib | 2019 US | NDA 211675 | y | y | yes | 08/16/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL363392 | Maralixibat | 2021 US | NDA 214662 | y | y | yes | 09/29/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3643413 | Leniolisib | 2023 US | NDA 217759 | y | y | yes | 03/24/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3646221 | Vadadustat | 2023 EU | EPAR vafseo | y | y | yes | Marketing authorisation issued 24/04/2023 |  |
| CHEMBL3655081 | Abrocitinib | 2021 EU | EPAR cibinqo | y | y | yes | Marketing authorisation issued 09/12/2021 |  |
| CHEMBL3668014 | Linzagolix | 2022 EU | EPAR yselty | y | y | yes | Marketing authorisation issued 14/06/2022 |  |
| CHEMBL3701238 | Futibatinib | 2022 US | NDA 214801 | y | y | yes | 09/30/2022 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3702854 | Rilzabrutinib | 2025 US | NDA 219685 | y | y | yes | 08/29/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3707224 | Sofpironium | 2024 US | NDA 217347 | y | y | yes | 06/18/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3707226 | Defibrotide sodium | 2013 EU | EPAR defitelio | y | y | yes | Marketing authorisation issued 18/10/2013 |  |
| CHEMBL3707227 | Atezolizumab | 2016 US | BLA 761034 | y | y | yes | 05/18/2016 ORIG-1 Approval |  |
| CHEMBL3707229 | Tezepelumab | 2021 US | BLA 761224 | y | y | yes | 12/17/2021 ORIG-1 Approval |  |
| CHEMBL3707247 | Ozanimod | 2020 US | NDA 209899 | y | y | yes | 03/25/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3707275 | Voretigene neparvovec | 2017 US | Purple Book 125610 | y | y | yes | BLA 125610 Luxturna Original, December 19, 2017 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL3707276 | Vosoritide | 2021 US | NDA 214938 | y | y | yes | 11/19/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3707290 | Somapacitan | 2020 US | BLA 761156 | y | y | yes | 08/28/2020 ORIG-1 Approval |  |
| CHEMBL3707306 | Strontium ranelate | 2004 EU | EPAR osseor | y | y | yes | Marketing authorisation issued 20/09/2004 | EMA status: Withdrawn. |
| CHEMBL3707310 | Lotilaner | 2023 US | NDA 217603 | y | y | yes | 07/24/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3707312 | Etripamil | 2025 US | NDA 218571 | y | y | yes | 12/12/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3707313 | Trifarotene | 2019 US | NDA 211527 | y | y | yes | 10/04/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3707314 | Methoxy polyethylene glycol-epoetin beta | 2007 US | BLA 125164 | y | y | yes | 11/14/2007 ORIG-1 Approval |  |
| CHEMBL3707322 | Letibotulinumtoxina | 2024 US | BLA 761225 | y | y | yes | 02/29/2024 ORIG-1 Approval |  |
| CHEMBL3707326 | Burosumab | 2018 US | BLA 761068 | y | y | yes | 04/17/2018 ORIG-1 Approval |  |
| CHEMBL3707328 | Galcanezumab | 2018 US | BLA 761063 | y | y | yes | 09/27/2018 ORIG-1 Approval |  |
| CHEMBL3707331 | Rolapitant | 2015 US | NDA 206500 | y | y | yes | 09/01/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3707348 | Acalabrutinib | 2017 US | NDA 210259 | y | y | yes | 10/31/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3707357 | Brolucizumab | 2019 US | BLA 761125 | y | y | yes | 10/07/2019 ORIG-1 Approval |  |
| CHEMBL3707358 | Olipudase alfa | 2022 US | BLA 761261 | y | y | yes | 08/31/2022 ORIG-1 Approval |  |
| CHEMBL3707359 | Daxibotulinumtoxina | 2022 US | BLA 761127 | y | y | yes | 09/07/2022 ORIG-1 Approval |  |
| CHEMBL3707382 | Vestronidase alfa | 2017 US | BLA 761047 | y | y | yes | 11/15/2017 ORIG-1 Approval |  |
| CHEMBL3707395 | Elafibranor | 2024 US | NDA 218860 | y | y | yes | 06/10/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3716057 | Gefapixant | 2023 EU | EPAR lyfnua | y | y | yes | Marketing authorisation issued 15/09/2023 |  |
| CHEMBL372795 | Streptomycin | 1946 US | ANDA 060076 | y | y | unclear | 02/18/1946 ORIG-1 Approval | The page is an ANDA (generic-type application). SOURCES.md says only NDA and BLA applications count and ANDAs are never used as the year. This is an old antibiotic record, which SOURCES.md says may be the historical original approval. |
| CHEMBL373742 | Vasopressin | 2014 US | NDA 204485 | y | y | yes | 04/17/2014 ORIG-1 Approval Type 7 - Drug Already Marketed without Approved NDA | FDA class Type 7: already marketed before it had an approved NDA. This is its first approval. |
| CHEMBL374478 | Rifampin | 1971 US | NDA 050420 | y | y | yes | 05/21/1971 ORIG-1 Approval |  |
| CHEMBL374731 | Telbivudine | 2006 US | NDA 022011 | y | y | yes | 10/25/2006 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL376140 | Tigecycline | 2005 US | NDA 021821 | y | y | yes | 06/15/2005 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL376359 | Alogliptin | 2013 US | NDA 022271 | y | y | yes | 01/25/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL376488 | Bedaquiline | 2012 US | NDA 204384 | y | y | yes | 12/28/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL376897 | Methscopolamine | 1953 US | NDA 008848 | y | y | yes | 04/09/1953 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL38 | Tretinoin | 1971 US | NDA 016921 | y | y | yes | 10/20/1971 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3813873 | Pexidartinib | 2019 US | NDA 211810 | y | y | yes | 08/02/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3833307 | Satralizumab | 2020 US | BLA 761149 | y | y | yes | 08/14/2020 ORIG-1 Approval |  |
| CHEMBL3833317 | Ferric pyrophosphate citrate | 2015 US | NDA 206317 | y | y | unclear | 01/23/2015 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL3833319 | Revefenacin | 2018 US | NDA 210598 | y | y | yes | 11/09/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3833320 | Eptinezumab | 2020 US | BLA 761119 | y | y | yes | 02/21/2020 ORIG-1 Approval |  |
| CHEMBL3833321 | Lecanemab | 2023 US | BLA 761269 | y | y | yes | 01/06/2023 ORIG-1 Approval |  |
| CHEMBL3833329 | Erenumab | 2018 US | BLA 761077 | y | y | yes | 05/17/2018 ORIG-1 Approval |  |
| CHEMBL3833346 | Tofersen | 2023 US | NDA 215887 | y | y | yes | 04/25/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3833373 | Avelumab | 2017 US | BLA 761049 | y | y | yes | 03/23/2017 ORIG-1 Approval |  |
| CHEMBL3833384 | Eflapegrastim | 2022 US | BLA 761148 | y | y | yes | 09/09/2022 ORIG-1 Approval |  |
| CHEMBL3833393 | Emicizumab | 2017 US | BLA 761083 | y | y | yes | 11/16/2017 ORIG-1 Approval |  |
| CHEMBL384467 | Dexamethasone | 1958 US | NDA 011664 | y | y | yes | 10/30/1958 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL385517 | Saxagliptin anhydrous | 2009 US | NDA 022350 | y | y | yes | 07/31/2009 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL386630 | Testosterone | 1953 US | NDA 009165 | y | y | unclear | 12/24/1953 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL387675 | Daptomycin | 2003 US | NDA 021572 | y | y | yes | 09/12/2003 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3889654 | Larotrectinib | 2018 US | NDA 210861 | y | y | yes | 11/26/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3894860 | Trilaciclib | 2021 US | NDA 214200 | y | y | yes | 02/12/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL389621 | Hydrocortisone | 1951 US | NDA 008228 | y | y | unclear | 12/21/1951 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL3900409 | Brensocatib | 2025 US | NDA 217673 | y | y | yes | 08/12/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3936761 | Zanubrutinib | 2019 US | NDA 213217 | y | y | yes | 11/14/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3940890 | Acoramidis | 2024 US | NDA 216540 | y | y | yes | 11/22/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3948730 | Umbralisib | 2021 US | NDA 213176 | y | y | yes | 02/05/2021 ORIG-1 Approval |  |
| CHEMBL395091 | Esketamine | 2019 US | NDA 211243 | y | y | unclear | 03/05/2019 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL396778 | Safinamide | 2015 EU | EPAR xadago | y | y | yes | Marketing authorisation issued 23/02/2015 |  |
| CHEMBL398435 | Ticagrelor | 2010 EU | EPAR brilique | y | y | yes | Marketing authorisation issued 03/12/2010 |  |
| CHEMBL398707 | Hydromorphone | 1984 US | NDA 019034 | y | y | unclear | 01/11/1984 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL3989529 | Ethanolamine oleate | 1988 US | NDA 019357 | y | y | yes | 12/22/1988 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3989751 | Neomycin | 1964 US | ANDA 060304 | y | y | unclear | 09/02/1964 ORIG-1 Approval | The page is an ANDA (generic-type application). SOURCES.md says only NDA and BLA applications count and ANDAs are never used as the year. This is an old antibiotic record, which SOURCES.md says may be the historical original approval. |
| CHEMBL3989756 | Talc | 1997 US | NDA 020587 | y | y | yes | 12/24/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3989843 | Tranylcypromine | 1961 US | NDA 012342 | y | y | yes | 02/21/1961 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3989868 | Tucatinib | 2020 US | NDA 213411 | y | y | yes | 04/17/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3989871 | Avacopan | 2021 US | NDA 214487 | y | y | yes | 10/07/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3989908 | Enasidenib | 2017 US | NDA 209606 | y | y | yes | 08/01/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3989915 | Difelikefalin | 2021 US | NDA 214916 | y | y | yes | 08/23/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3989944 | Diroximel fumarate | 2019 US | NDA 211855 | y | y | unclear | 10/29/2019 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL3989945 | Rezafungin | 2023 US | NDA 217417 | y | y | yes | 03/22/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3989949 | Cenobamate | 2019 US | NDA 212839 | y | y | yes | 11/21/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3989958 | Ivosidenib | 2018 US | NDA 211192 | y | y | yes | 07/20/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3989974 | Cefiderocol | 2019 US | NDA 209445 | y | y | yes | 11/14/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3989977 | Emapalumab | 2018 US | BLA 761107 | y | y | yes | 11/20/2018 ORIG-1 Approval |  |
| CHEMBL3989986 | Ravulizumab | 2018 US | BLA 761108 | y | y | yes | 12/21/2018 ORIG-1 Approval |  |
| CHEMBL3989987 | Patisiran | 2018 US | NDA 210922 | y | y | yes | 08/10/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3989989 | Axicabtagene ciloleucel | 2017 US | Purple Book 125643 | y | y | yes | BLA 125643 Yescarta Original, October 18, 2017 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL3990008 | Tabelecleucel | 2022 EU | EPAR ebvallo | y | y | yes | Marketing authorisation issued 16/12/2022 |  |
| CHEMBL3990014 | Mirikizumab | 2023 US | BLA 761279 | y | y | yes | 10/26/2023 ORIG-1 Approval |  |
| CHEMBL3990026 | Elapegademase | 2018 US | BLA 761092 | y | y | yes | 10/05/2018 ORIG-1 Approval |  |
| CHEMBL3990029 | Risankizumab | 2019 US | BLA 761105 | y | y | yes | 04/23/2019 ORIG-1 Approval |  |
| CHEMBL3990033 | Inclisiran | 2020 EU | EPAR leqvio | y | y | yes | Marketing authorisation issued 09/12/2020 |  |
| CHEMBL3990034 | Fidanacogene elaparvovec | 2024 US | Purple Book 125786 | y | y | yes | BLA 125786 BEQVEZ Original, April 25, 2024 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL3990039 | Marstacimab | 2024 US | BLA 761369 | y | y | yes | 10/11/2024 ORIG-1 Approval |  |
| CHEMBL3990047 | Ozenoxacin | 2017 US | NDA 208945 | y | y | yes | 12/11/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL3991065 | Atogepant | 2021 US | NDA 215206 | y | y | yes | 09/28/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4 | Ofloxacin | 1990 US | NDA 019735 | y | y | yes | 12/28/1990 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL40 | Phenobarbital | 2022 US | NDA 215910 | y | y | unclear | 11/17/2022 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL404271 | Acarbose | 1995 US | NDA 020482 | y | y | yes | 09/06/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL404520 | Chlortetracycline | 1950 US | NDA 050404 | y | y | yes | 01/23/1950 ORIG-1 Approval |  |
| CHEMBL405 | Amphetamine | 2016 US | NDA 204326 | y | y | unclear | 01/27/2016 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL406 | Indapamide | 1983 US | NDA 018538 | y | y | yes | 07/06/1983 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4065616 | Remdesivir | 2020 US | NDA 214787 | y | y | yes | 10/22/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4066936 | Vericiguat | 2021 US | NDA 214377 | y | y | yes | 01/19/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL408350 | Edotreotide | 2016 EU | EPAR somakit-toc | y | y | yes | Marketing authorisation issued 08/12/2016 |  |
| CHEMBL408403 | Angiotensin ii | 2017 US | NDA 209360 | y | y | yes | 12/21/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4084119 | Liraglutide | 2009 EU | EPAR victoza | y | y | yes | Marketing authorisation issued 30/06/2009 |  |
| CHEMBL408513 | Belinostat | 2014 US | NDA 206256 | y | y | yes | 07/03/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4085457 | Ritlecitinib | 2023 US | NDA 215830 | y | y | yes | 06/23/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL409 | Bicalutamide | 1995 US | NDA 020498 | y | y | yes | 10/04/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL409153 | Isavuconazole | 2015 EU | EPAR cresemba | y | y | yes | Marketing authorisation issued 15/10/2015 |  |
| CHEMBL41 | Fluoxetine | 1987 US | NDA 018936 | y | y | yes | 12/29/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4101807 | Voxelotor | 2019 US | NDA 213137 | y | y | yes | 11/25/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4105630 | Zuranolone | 2023 US | NDA 217369 | y | y | yes | 08/04/2023 ORIG-2 Approval Type 1 - New Molecular Entity |  |
| CHEMBL413 | Sirolimus | 1999 US | NDA 021083 | y | y | yes | 09/15/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL41355 | Ezogabine | 2011 US | NDA 022345 | y | y | yes | 06/10/2011 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL414357 | Exenatide | 2005 US | NDA 021773 | y | y | yes | 04/28/2005 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL414804 | Oxaliplatin | 2002 US | NDA 021492 | y | y | yes | 08/09/2002 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL415 | Clomipramine | 1989 US | NDA 019906 | y | y | yes | 12/29/1989 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL415606 | Degarelix | 2008 US | NDA 022201 | y | y | yes | 12/24/2008 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL416 | Methoxsalen | 1954 US | NDA 009048 | y | y | yes | 12/03/1954 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL41632 | Tiratricol | 2025 EU | EPAR emcitate | y | y | yes | Marketing authorisation issued 12/02/2025 |  |
| CHEMBL416956 | Mefloquine | 1989 US | NDA 019578 | y | y | yes | 05/02/1989 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL417 | Epirubicin | 1999 US | NDA 050778 | y | y | yes | 09/15/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL419 | Mafenide | 1969 US | NDA 016763 | y | y | unclear | 01/24/1969 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL42 | Clozapine | 1989 US | NDA 019758 | y | y | yes | 09/26/1989 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL420 | Guanabenz | 1982 US | NDA 018587 | y | y | yes | 09/07/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4204794 | Avapritinib | 2020 US | NDA 212608 | y | y | yes | 01/09/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4208229 | Asciminib | 2021 US | NDA 215358 | y | y | yes | 10/29/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL421 | Sulfasalazine | 1950 US | NDA 007073 | y | y | yes | 06/20/1950 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4216467 | Ripretinib | 2020 US | NDA 213973 | y | y | yes | 05/15/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL422 | Trifluoperazine | 1959 US | NDA 011552 | y | y | yes | 04/16/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL423 | Betaxolol | 1985 US | NDA 019270 | y | y | yes | 08/30/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL425 | Olsalazine | 1990 US | NDA 019715 | y | y | yes | 07/31/1990 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4250860 | Danicopan | 2024 US | NDA 218037 | y | y | yes | 03/29/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL427 | Mechlorethamine | 1949 US | NDA 006695 | y | y | yes | 03/15/1949 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4279047 | Vorasidenib | 2024 US | NDA 218784 | y | y | yes | 08/06/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL428647 | Paclitaxel | 1992 US | NDA 020262 | y | y | yes | 12/29/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL428880 | Cromolyn | 1982 US | NDA 018596 | y | y | unclear | 05/28/1982 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL429 | Labetalol | 1984 US | NDA 018686 | y | y | yes | 08/01/1984 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297065 | Spinosad | 2011 US | NDA 022408 | y | y | yes | 01/18/2011 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297185 | Darolutamide | 2019 US | NDA 212099 | y | y | yes | 07/30/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297229 | Prabotulinumtoxin a | 2019 US | BLA 761085 | y | y | yes | 02/01/2019 ORIG-1 Approval | Page names a different salt, ester or name: "JEUVEAU PRABOTULINUMTOXINA-XVFS 100 UNITS INJECTABLE;INJECTION Prescri". |
| CHEMBL4297236 | Lisocabtagene maraleucel | 2021 US | Purple Book 125714 | y | y | yes | BLA 125714 Breyanzi Original, February 5, 2021 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4297240 | Onasemnogene abeparvovec | 2019 US | Purple Book 125694 | y | y | yes | BLA 125694 Zolgensma Original, May 24, 2019 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4297245 | Donanemab | 2024 US | BLA 761248 | y | y | yes | 07/02/2024 ORIG-1 Approval |  |
| CHEMBL4297310 | Dordaviprone | 2025 US | NDA 219876 | y | y | yes | 08/06/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297339 | Copper oxodotreotide CU-64 | 2020 US | NDA 213227 | y | y | yes | 09/03/2020 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "DETECTNET COPPER CU-64 DOTATATE 4mL (1mCi/ML) SOLUTION;INTRAVENOUS Pre". |
| CHEMBL4297503 | Baloxavir marboxil | 2018 US | NDA 210854 | y | y | yes | 10/24/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297507 | Delgocitinib | 2024 EU | EPAR anzupgo | y | y | yes | Marketing authorisation issued 19/09/2024 |  |
| CHEMBL4297509 | Elacestrant | 2023 US | NDA 217639 | y | y | yes | 01/27/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297513 | Ibrexafungerp | 2021 US | NDA 214900 | y | y | yes | 06/01/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297516 | Lurbinectedin | 2020 US | NDA 213702 | y | y | yes | 06/15/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297517 | Mavacamten | 2022 US | NDA 214998 | y | y | yes | 04/28/2022 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297522 | Pemigatinib | 2020 US | NDA 213736 | y | y | yes | 04/17/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297528 | Risdiplam | 2020 US | NDA 213535 | y | y | yes | 08/07/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297535 | Fish oil triglycerides | 2018 US | NDA 210589 | y | y | unclear | 07/27/2018 ORIG-1 Approval Type 4 - New Combination | FDA class "Type 4 - New Combination": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL4297536 | Patisiran sodium | 2018 US | NDA 210922 | y | y | yes | 08/10/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297551 | Efgartigimod alfa | 2021 US | BLA 761195 | y | y | yes | 12/17/2021 ORIG-1 Approval |  |
| CHEMBL4297566 | Casimersen | 2021 US | NDA 213026 | y | y | yes | 02/25/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297573 | Tagraxofusp | 2018 US | BLA 761116 | y | y | yes | 12/21/2018 ORIG-1 Approval |  |
| CHEMBL4297575 | Nirsevimab | 2022 EU | EPAR beyfortus | y | y | yes | Marketing authorisation issued 31/10/2022 |  |
| CHEMBL4297579 | Valoctocogene roxaparvovec | 2022 EU | EPAR roctavian | y | y | yes | Marketing authorisation issued 24/08/2022 |  |
| CHEMBL4297588 | Odevixibat | 2021 US | NDA 215498 | y | y | yes | 07/20/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297590 | Daridorexant | 2022 US | NDA 214985 | y | y | yes | 01/07/2022 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297610 | Olutasidenib | 2022 US | NDA 215814 | y | y | yes | 12/01/2022 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297620 | Solriamfetol | 2019 US | NDA 211230 | y | y | yes | 03/20/2019 ORIG-1 Approval |  |
| CHEMBL4297666 | Omidenepag isopropyl | 2022 US | NDA 215092 | y | y | yes | 09/22/2022 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297700 | Bimekizumab | 2021 EU | EPAR bimzelx | y | y | yes | Marketing authorisation issued 20/08/2021 |  |
| CHEMBL4297711 | Bulevirtide | 2020 EU | EPAR hepcludex | y | y | yes | Marketing authorisation issued 31/07/2020 |  |
| CHEMBL4297723 | Cemiplimab | 2018 US | BLA 761097 | y | y | yes | 09/28/2018 ORIG-1 Approval |  |
| CHEMBL4297729 | Cosibelimab | 2024 US | BLA 761297 | y | y | yes | 12/13/2024 ORIG-1 Approval |  |
| CHEMBL4297730 | Concizumab | 2024 US | BLA 761315 | y | y | yes | 12/20/2024 ORIG-1 Approval |  |
| CHEMBL4297731 | Copper histidine | 2026 US | NDA 211241 | y | y | yes | 01/12/2026 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "ZYCUBO COPPER HISTIDINATE 2.9MG/VIAL POWDER;SUBCUTANEOUS Prescription ". |
| CHEMBL4297734 | Crizanlizumab | 2019 US | BLA 761128 | y | y | yes | 11/15/2019 ORIG-1 Approval |  |
| CHEMBL4297741 | Dasiglucagon | 2021 US | NDA 214231 | y | y | yes | 03/22/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297750 | Faricimab | 2022 US | BLA 761235 | y | y | yes | 01/28/2022 ORIG-1 Approval |  |
| CHEMBL4297754 | Fitusiran | 2025 US | NDA 219019 | y | y | yes | 03/28/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297756 | Fremanezumab | 2018 US | BLA 761089 | y | y | yes | 09/14/2018 ORIG-1 Approval |  |
| CHEMBL4297760 | Givosiran | 2019 US | NDA 212194 | y | y | yes | 11/20/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297762 | Golodirsen | 2019 US | NDA 211970 | y | y | yes | 12/12/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297770 | Inotersen | 2018 US | NDA 211172 | y | y | yes | 10/05/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297774 | Amivantamab | 2021 US | BLA 761210 | y | y | yes | 05/21/2021 ORIG-1 Approval |  |
| CHEMBL4297778 | Loncastuximab tesirine | 2021 US | BLA 761196 | y | y | yes | 04/23/2021 ORIG-1 Approval |  |
| CHEMBL4297779 | Lumasiran | 2020 US | NDA 214103 | y | y | yes | 11/23/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297788 | Mosunetuzumab | 2022 US | BLA 761263 | y | y | yes | 12/22/2022 ORIG-1 Approval |  |
| CHEMBL4297794 | Nemolizumab | 2024 US | BLA 761390 | y | y | yes | 08/12/2024 ORIG-1 Approval |  |
| CHEMBL4297801 | Pegunigalsidase alfa | 2023 US | BLA 761161 | y | y | yes | 05/09/2023 ORIG-1 Approval |  |
| CHEMBL4297802 | Pegvaliase | 2018 US | BLA 761079 | y | y | yes | 05/24/2018 ORIG-1 Approval |  |
| CHEMBL4297803 | Pegzilarginase | 2023 EU | EPAR loargys | y | y | yes | Marketing authorisation issued 15/12/2023 |  |
| CHEMBL4297809 | Elranatamab | 2023 US | BLA 761345 | y | y | yes | 08/14/2023 ORIG-1 Approval |  |
| CHEMBL4297819 | Ropeginterferon alfa-2b | 2019 EU | EPAR besremi | y | y | yes | Marketing authorisation issued 15/02/2019 |  |
| CHEMBL4297820 | Rozanolixizumab | 2023 US | BLA 761286 | y | y | yes | 06/26/2023 ORIG-1 Approval |  |
| CHEMBL4297830 | Somatrogon | 2022 EU | EPAR ngenla | y | y | yes | Marketing authorisation issued 14/02/2022 |  |
| CHEMBL4297832 | Sutimlimab | 2022 US | BLA 761164 | y | y | yes | 02/04/2022 ORIG-1 Approval |  |
| CHEMBL4297839 | Tirzepatide | 2022 US | NDA 215866 | y | y | yes | 05/13/2022 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297840 | Tislelizumab | 2023 EU | EPAR tevimbra | y | y | yes | Marketing authorisation issued 15/09/2023 |  |
| CHEMBL4297841 | Tisotumab vedotin | 2021 US | BLA 761208 | y | y | yes | 09/20/2021 ORIG-1 Approval |  |
| CHEMBL4297843 | Toripalimab | 2023 US | BLA 761240 | y | y | yes | 10/27/2023 ORIG-1 Approval |  |
| CHEMBL4297844 | Trastuzumab deruxtecan | 2019 US | BLA 761139 | y | y | yes | 12/20/2019 ORIG-1 Approval |  |
| CHEMBL4297852 | Cenegermin | 2017 EU | EPAR oxervate | y | y | yes | Marketing authorisation issued 06/07/2017 |  |
| CHEMBL4297862 | Botulinum toxin type a | 2019 EU | EPAR nuceiva | y | y | yes | Marketing authorisation issued 27/09/2019 |  |
| CHEMBL4297873 | Octocog alfa | 1992 US | Purple Book 103375 | y | y | yes | BLA 103375 Bioclate (Armour) Original, December 10, 1992 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4297889 | Avacincaptad pegol sodium | 2023 US | NDA 217225 | y | y | yes | 08/04/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4297911 | Spesolimab | 2022 US | BLA 761244 | y | y | yes | 09/01/2022 ORIG-1 Approval |  |
| CHEMBL4297939 | Datopotamab deruxtecan | 2025 US | BLA 761394 | y | y | yes | 01/17/2025 ORIG-1 Approval |  |
| CHEMBL4297945 | Efmoroctocog alfa | 2014 US | Purple Book 125487 | y | y | yes | BLA 125487 Eloctate Original, June 6, 2014 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4297950 | Efbemalenograstim alfa | 2023 US | BLA 761134 | y | y | yes | 11/16/2023 ORIG-1 Approval |  |
| CHEMBL4297951 | Coagulation factor x human | 2015 US | Purple Book 125506 | y | y | yes | BLA 125506 Coagadex Original, October 20, 2015 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4297953 | Anti-inhibitor coagulant complex | 1979 US | Purple Book 101447 | y | y | yes | BLA 101447 Autoplex Original, December 21, 1979 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4297955 | Follitropin | 1997 US | BLA 020378 | y | y | unclear | 09/29/1997 ORIG-1 Approval | EMA list (read for this audit) shows GONAL-f (follitropin alfa) authorised in the EU in 1995 and Puregon (follitropin beta) in 1996, before this US year (1997). If the card's moiety is follitropin, the first year may be 1995, EU. |
| CHEMBL4297981 | Imlifidase | 2020 EU | EPAR idefirix | y | y | yes | Marketing authorisation issued 25/08/2020 |  |
| CHEMBL4297984 | Naxitamab | 2020 US | BLA 761171 | y | y | yes | 11/25/2020 ORIG-1 Approval |  |
| CHEMBL4297986 | Coagulation factor ix human | 1990 US | Purple Book 103249 | y | y | yes | BLA 103249 Alphanine Original, December 31, 1990 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4297990 | Tebentafusp | 2022 US | BLA 761228 | y | y | yes | 01/25/2022 ORIG-1 Approval |  |
| CHEMBL4298010 | Velmanase alfa | 2018 EU | EPAR lamzede | y | y | yes | Marketing authorisation issued 23/03/2018 |  |
| CHEMBL4298025 | Zenocutuzumab | 2024 US | BLA 761352 | y | y | yes | 12/04/2024 ORIG-1 Approval |  |
| CHEMBL4298037 | Retifanlimab | 2023 US | BLA 761334 | y | y | yes | 03/22/2023 ORIG-1 Approval |  |
| CHEMBL4298047 | Tafasitamab | 2020 US | BLA 761163 | y | y | yes | 07/31/2020 ORIG-1 Approval |  |
| CHEMBL4298054 | Stem bromelain | 2022 US | BLA 761192 | y | y | yes | 12/28/2022 ORIG-1 Approval | Page names a different salt, ester or name: "NEXOBRID ANACAULASE-BCDB 8.8% GEL;TOPICAL Prescription None No No ". |
| CHEMBL4298062 | Viltolarsen | 2020 US | NDA 212154 | y | y | yes | 08/12/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4298064 | Berdazimer sodium | 2024 US | NDA 217424 | y | y | yes | 01/05/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4298084 | Odronextamab | 2024 EU | EPAR ordspono | y | y | yes | Marketing authorisation issued 22/08/2024 |  |
| CHEMBL4298086 | Pozelimab | 2023 US | BLA 761339 | y | y | yes | 08/18/2023 ORIG-1 Approval |  |
| CHEMBL4298092 | Glofitamab | 2023 US | BLA 761309 | y | y | yes | 06/15/2023 ORIG-1 Approval |  |
| CHEMBL4298110 | Ferric maltol | 2016 EU | EPAR feraccru | y | y | yes | Marketing authorisation issued 18/02/2016 |  |
| CHEMBL4298124 | Dostarlimab | 2021 US | BLA 761174 | y | y | yes | 04/22/2021 ORIG-1 Approval |  |
| CHEMBL4298138 | Repotrectinib | 2023 US | NDA 218213 | y | y | yes | 11/15/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4298185 | Lonapegsomatropin | 2021 US | BLA 761177 | y | y | yes | 08/25/2021 ORIG-1 Approval |  |
| CHEMBL4298187 | Ferric derisomaltose | 2020 US | NDA 208171 | y | y | unclear | 01/16/2020 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL4298189 | Eladocagene exuparvovec | 2022 EU | EPAR upstaza | y | y | yes | Marketing authorisation issued 18/07/2022 |  |
| CHEMBL4298190 | Omidubicel | 2023 US | Purple Book 125738 | y | y | yes | BLA 125738 OMISIRGE Original, April 17, 2023 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4298199 | Idecabtagene vicleucel | 2021 US | Purple Book 125736 | y | y | yes | BLA 125736 Abecma Original, March 3, 2021 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4298200 | Lifileucel | 2024 US | Purple Book 125773 | y | y | yes | BLA 125773 AMTAGVI Original, February 16, 2024 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4298207 | Zilucoplan | 2023 US | NDA 216834 | y | y | yes | 10/17/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4298209 | Belantamab mafodotin | 2020 US | Purple Book 761158 | y | y | yes | BLA 761158 Blenrep Original, August 5, 2020 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4298211 | Pegcetacoplan | 2021 US | NDA 215014 | y | y | yes | 05/14/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL429910 | Dapagliflozin | 2012 EU | EPAR forxiga | y | y | yes | Marketing authorisation issued 11/11/2012 |  |
| CHEMBL4299851 | Piflufolastat | 2021 US | NDA 214793 | y | y | yes | 05/26/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4299940 | Mitapivat | 2022 US | NDA 216196 | y | y | yes | 02/17/2022 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL430 | Gemifloxacin | 2003 US | NDA 021158 | y | y | yes | 04/04/2003 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4301175 | Ferric ammonium citrate | 1997 US | NDA 020292 | y | y | unclear | 10/14/1997 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL4302409 | Lutetium oxodotreotide | 2017 EU | EPAR lutathera | y | y | yes | Marketing authorisation issued 26/09/2017 |  |
| CHEMBL4303060 | Melphalan flufenamide | 2022 EU | EPAR pepaxti | y | y | yes | Marketing authorisation issued 17/08/2022 |  |
| CHEMBL4303214 | Fruquintinib | 2023 US | NDA 217564 | y | y | yes | 11/08/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4303525 | Omaveloxolone | 2023 US | NDA 216718 | y | y | yes | 02/28/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL431770 | Istradefylline | 2019 US | NDA 022075 | y | y | yes | 08/27/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL434394 | Nebivolol | 2007 US | NDA 021742 | y | y | yes | 12/17/2007 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL43452 | Pomalidomide | 2013 US | NDA 204026 | y | y | yes | 02/08/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL435 | Hydrochlorothiazide | 1959 US | NDA 011793 | y | y | yes | 02/12/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL437765 | Rifamycin | 2018 US | NDA 210910 | y | y | yes | 11/16/2018 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL439 | Sulfadiazine | 1941 US | NDA 004054 | y | y | yes | 08/11/1941 ORIG-1 Approval |  |
| CHEMBL439849 | Vilazodone | 2011 US | NDA 022567 | y | y | yes | 01/21/2011 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL441738 | Afamelanotide | 2014 EU | EPAR scenesse | y | y | yes | Marketing authorisation issued 22/12/2014 |  |
| CHEMBL442 | Ergotamine | 1960 US | NDA 012102 | y | y | unclear | 01/13/1960 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL443 | Sulfamethoxazole | 1965 US | NDA 013664 | y | y | unclear | 07/01/1965 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL443052 | Tavaborole | 2014 US | NDA 204427 | y | y | yes | 07/07/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL44354 | Ceftazidime | 1985 US | NDA 050578 | y | y | yes | 07/19/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL444633 | Rifabutin | 1992 US | NDA 050689 | y | y | yes | 12/23/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL445 | Nortriptyline | 1964 US | NDA 014684 | y | y | yes | 11/06/1964 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL44657 | Etoposide | 1983 US | NDA 018768 | y | y | yes | 11/10/1983 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4483575 | Remibrutinib | 2025 US | NDA 218436 | y | y | yes | 09/30/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL44884 | Ethambutol | 1967 US | NDA 016320 | y | y | yes | 11/06/1967 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL449 | Butabarbital | 1939 US | NDA 000793 | y | y | yes | 06/05/1939 ORIG-1 Approval |  |
| CHEMBL45 | Melatonin | 2007 EU | EPAR circadin | y | y | yes | Marketing authorisation issued 29/06/2007 |  |
| CHEMBL450449 | Trabectedin | 2007 EU | EPAR yondelis | y | y | yes | Marketing authorisation issued 17/09/2007 |  |
| CHEMBL451 | Chlordiazepoxide | 1960 US | NDA 012249 | y | y | yes | 02/24/1960 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL451887 | Carfilzomib | 2012 US | NDA 202714 | y | y | yes | 07/20/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL452 | Clonazepam | 1975 US | NDA 017533 | y | y | yes | 06/04/1975 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL452231 | Teniposide | 1992 US | NDA 020119 | y | y | yes | 07/14/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL453 | Sulfisoxazole | 1948 US | NDA 006525 | y | y | yes | 07/29/1948 ORIG-1 Approval |  |
| CHEMBL4535757 | Sotorasib | 2021 US | NDA 214665 | y | y | yes | 05/28/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL454446 | Cefditoren pivoxil | 2001 US | NDA 021222 | y | y | yes | 08/29/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL455 | Sulfacetamide | 1946 US | NDA 005963 | y | y | yes | 07/21/1946 ORIG-1 Approval |  |
| CHEMBL455186 | Treosulfan | 2019 EU | EPAR trecondi | y | y | yes | Marketing authorisation issued 20/06/2019 |  |
| CHEMBL4558324 | Lazertinib | 2024 US | NDA 219008 | y | y | yes | 08/19/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4559134 | Selpercatinib | 2020 US | NDA 213246 | y | y | yes | 05/08/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL456 | Ethacrynic acid | 1967 US | NDA 016092 | y | y | yes | 01/10/1967 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL457 | Gemfibrozil | 1981 US | NDA 018422 | y | y | yes | 12/21/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL457547 | Micafungin | 2005 US | NDA 021506 | y | y | yes | 03/16/2005 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4582651 | Pralsetinib | 2020 US | NDA 213721 | y | y | yes | 09/04/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4585668 | Belzutifan | 2021 US | NDA 215383 | y | y | yes | 08/13/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL459 | Methyldopa | 1962 US | NDA 013400 | y | y | yes | 12/20/1962 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4594214 | Ziconotide | 2004 US | NDA 021060 | y | y | yes | 12/28/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4594230 | Lipegfilgrastim | 2013 EU | EPAR lonquex | y | y | yes | Marketing authorisation issued 25/07/2013 |  |
| CHEMBL4594248 | Calcitonin human | 1986 US | NDA 018470 | y | y | yes | 10/31/1986 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4594250 | Netarsudil | 2017 US | NDA 208254 | y | y | yes | 12/18/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4594265 | Givosiran sodium | 2019 US | NDA 212194 | y | y | yes | 11/20/2019 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4594284 | Padeliporfin | 2017 EU | EPAR tookad | y | y | yes | Marketing authorisation issued 10/11/2017 |  |
| CHEMBL4594287 | Ensifentrine | 2024 US | NDA 217389 | y | y | yes | 06/26/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4594310 | Nipocalimab | 2025 US | BLA 761430 | y | y | yes | 04/29/2025 ORIG-1 Approval |  |
| CHEMBL4594311 | Betibeglogene autotemcel | 2019 EU | EPAR zynteglo | y | y | yes | Marketing authorisation issued 29/05/2019 | EMA status: Withdrawn. |
| CHEMBL4594316 | Crovalimab | 2024 US | BLA 761388 | y | y | yes | 06/20/2024 ORIG-1 Approval |  |
| CHEMBL4594320 | Avalglucosidase alfa | 2021 US | BLA 761194 | y | y | yes | 08/06/2021 ORIG-1 Approval |  |
| CHEMBL4594326 | Apitegromab | 2026 US | BLA 761463 | y | y | yes | 09/11/2026 ORIG-1 Approval |  |
| CHEMBL4594328 | Beremagene geperpavec | 2023 US | Purple Book 125774 | y | y | yes | BLA 125774 VYJUVEK Original, May 19, 2023 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4594329 | Cipaglucosidase alfa | 2023 US | BLA 761204 | y | y | yes | 09/28/2023 ORIG-1 Approval |  |
| CHEMBL4594332 | Donislecel | 2023 US | Purple Book 125734 | y | y | yes | BLA 125734 Lantidra Original, June 28, 2023 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4594333 | Elivaldogene autotemcel | 2021 EU | EPAR skysona | y | y | yes | Marketing authorisation issued 16/07/2021 | EMA status: Withdrawn. |
| CHEMBL4594334 | Eplontersen | 2023 US | NDA 217388 | y | y | yes | 12/21/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4594335 | Eplontersen sodium | 2023 US | NDA 217388 | y | y | yes | 12/21/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4594338 | Nedosiran sodium | 2023 US | NDA 215842 | y | y | yes | 09/29/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4594345 | Pegulicianine acetate | 2024 US | NDA 214511 | y | y | yes | 04/17/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4594350 | Adagrasib | 2022 US | NDA 216340 | y | y | yes | 12/12/2022 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4594388 | Ansuvimab | 2020 US | BLA 761172 | y | y | yes | 12/21/2020 ORIG-1 Approval |  |
| CHEMBL4594438 | Lenacapavir | 2022 US | NDA 215973 | y | y | yes | 12/22/2022 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4594448 | Iptacopan | 2023 US | NDA 218276 | y | y | yes | 12/05/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4594503 | Talquetamab | 2023 US | BLA 761342 | y | y | yes | 08/09/2023 ORIG-1 Approval |  |
| CHEMBL4594505 | Teclistamab | 2022 US | BLA 761291 | y | y | yes | 10/25/2022 ORIG-1 Approval |  |
| CHEMBL4594511 | Vutrisiran | 2022 US | NDA 215515 | y | y | yes | 06/13/2022 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4594535 | Sugemalimab | 2024 EU | EPAR cejemly | y | y | yes | Marketing authorisation issued 24/07/2024 |  |
| CHEMBL4594550 | Serplulimab | 2025 EU | EPAR hetronifly | y | y | yes | Marketing authorisation issued 03/02/2025 |  |
| CHEMBL4594581 | Insulin icodec | 2024 EU | EPAR awiqli | y | y | yes | Marketing authorisation issued 17/05/2024 |  |
| CHEMBL4594584 | Antihemophilic factor, pegylated (MW 20000) human sequence recombinant | 2015 US | Purple Book 125566 | y | y | yes | BLA 125566 Adynovate Original, November 13, 2015 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4594598 | Eftrenonacog alfa | 2016 EU | EPAR alprolix | y | y | yes | Marketing authorisation issued 12/05/2016 |  |
| CHEMBL4594603 | Lonoctocog alfa | 2016 US | Purple Book 125591 | y | y | yes | BLA 125591 Afstyla Original, May 25, 2016 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4594608 | Axatilimab | 2024 US | BLA 761411 | y | y | yes | 08/14/2024 ORIG-1 Approval |  |
| CHEMBL4594614 | Sibeprenlimab | 2025 US | BLA 761434 | y | y | yes | 11/25/2025 ORIG-1 Approval |  |
| CHEMBL4594618 | Brexucabtagene autoleucel | 2020 US | Purple Book 125703 | y | y | yes | BLA 125703 Tecartus Original, July 24, 2020 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4594730 | Vipivotide tetraxetan lutetium | 2022 US | NDA 215833 | y | y | yes | 03/23/2022 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL46 | Ondansetron | 1991 US | NDA 020007 | y | y | yes | 01/04/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL460 | Molindone | 1974 US | NDA 017111 | y | y | yes | 01/18/1974 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL461101 | Eltrombopag | 2008 US | NDA 022291 | y | y | yes | 11/20/2008 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL462394 | Metrizamide | 1978 US | NDA 017982 | y | y | yes | 08/23/1978 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL462605 | Pitolisant | 2016 EU | EPAR wakix | y | y | yes | Marketing authorisation issued 31/03/2016 |  |
| CHEMBL46286 | Omacetaxine mepesuccinate | 2012 US | NDA 203585 | y | y | yes | 10/26/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL463 | Aminohippuric acid | 1944 US | NDA 005619 | y | y | yes | 12/30/1944 ORIG-1 Approval |  |
| CHEMBL465 | Dronabinol | 1985 US | NDA 018651 | y | y | yes | 05/31/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4650215 | Inavolisib | 2024 US | NDA 219249 | y | y | yes | 10/10/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4650235 | Donidalorsen | 2025 US | NDA 219407 | y | y | yes | 08/21/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4650241 | Delandistrogene moxeparvovec | 2023 US | Purple Book 125781 | y | y | yes | BLA 125781 ELEVIDYS Original, June 22, 2023 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4650244 | Nedosiran | 2023 US | NDA 215842 | y | y | yes | 09/29/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4650246 | Birch triterpenes | 2023 US | NDA 215064 | y | y | yes | 12/18/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4650256 | Zanidatamab | 2024 US | BLA 761416 | y | y | yes | 11/20/2024 ORIG-1 Approval |  |
| CHEMBL4650269 | Lovotibeglogene autotemcel | 2023 US | Purple Book 125788 | y | y | yes | BLA 125788 LYFGENIA Original, December 8, 2023 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4650274 | Dasiglucagon hydrochloride | 2021 US | NDA 214231 | y | y | yes | 03/22/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4650299 | Heparin | 1939 US | NDA 000552 | y | y | yes | 02/09/1939 ORIG-1 Approval |  |
| CHEMBL4650319 | Mobocertinib | 2021 US | NDA 215310 | y | y | yes | 09/15/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4650393 | Epcoritamab | 2023 US | BLA 761324 | y | y | yes | 05/19/2023 ORIG-1 Approval |  |
| CHEMBL4650438 | Olezarsen | 2024 US | NDA 218614 | y | y | yes | 12/19/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4650469 | Depemokimab | 2025 US | BLA 761458 | y | y | yes | 12/16/2025 ORIG-1 Approval |  |
| CHEMBL4650485 | Pirtobrutinib | 2023 US | NDA 216059 | y | y | yes | 01/27/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4650827 | Revumenib | 2024 US | NDA 218944 | y | y | yes | 11/15/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL467 | Hydroxyurea | 1967 US | NDA 016295 | y | y | yes | 12/07/1967 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL46740 | Bazedoxifene | 2009 EU | EPAR conbriza | y | y | yes | Marketing authorisation issued 17/04/2009 |  |
| CHEMBL468 | Thalidomide | 1998 US | NDA 020785 | y | y | yes | 07/16/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL469 | Ketorolac | 1989 US | NDA 019698 | y | y | yes | 11/30/1989 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL471 | Sotalol | 1992 US | NDA 019865 | y | y | yes | 10/30/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL471737 | Ivabradine | 2005 EU | EPAR corlentor | y | y | yes | Marketing authorisation issued 25/10/2005 |  |
| CHEMBL472 | Glyburide | 1984 US | NDA 017498 | y | y | yes | 05/01/1984 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL473 | Dofetilide | 1999 US | NDA 020931 | y | y | yes | 10/01/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL473417 | Vismodegib | 2012 US | NDA 203388 | y | y | yes | 01/30/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL474579 | Cefotetan | 1985 US | NDA 050588 | y | y | yes | 12/27/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL476 | Dacarbazine | 1975 US | NDA 017575 | y | y | yes | 05/27/1975 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4761468 | Aumolertinib | 2026 EU | EPAR aumseqa-0 | y | y | yes | Marketing authorisation issued 12/02/2026 | EMA status: Revoked. |
| CHEMBL477 | Adenosine | 1989 US | NDA 019937 | y | y | yes | 10/30/1989 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL477772 | Pazopanib | 2009 US | NDA 022465 | y | y | yes | 10/19/2009 ORIG-1 Approval Type 1 - New Molecular Entity UNKNOWN Summary |  |
| CHEMBL480 | Lansoprazole | 1995 US | NDA 020406 | y | y | yes | 05/10/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4802157 | Elinzanetant | 2025 US | NDA 219469 | y | y | yes | 10/24/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL4802224 | Ferric oxyhydroxide | 2013 US | NDA 205109 | y | y | unclear | 11/27/2013 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL4802254 | Afamitresgene autoleucel | 2024 US | Purple Book 125789 | y | y | yes | BLA 125789 tecelra Original, June 17, 2026 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL4802262 | Atidarsagene autotemcel | 2020 EU | EPAR libmeldy | y | y | yes | Marketing authorisation issued 17/12/2020 |  |
| CHEMBL4802263 | Ciltacabtagene autoleucel | 2022 US | Purple Book 125746 | y | y | yes | BLA 125746 Carvykti Original, February 28, 2022 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL481 | Irinotecan | 1996 US | NDA 020571 | y | y | yes | 06/14/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL483254 | Panobinostat | 2015 US | NDA 205353 | y | y | yes | 02/23/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL48449 | Cantharidin | 2023 US | NDA 212905 | y | y | unclear | 07/21/2023 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL4847050 | Aficamten | 2025 US | NDA 219083 | y | y | yes | 12/19/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL484785 | Crisaborole | 2016 US | NDA 207695 | y | y | yes | 12/14/2016 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL485 | Codeine | 2009 US | NDA 022402 | y | y | yes | 07/16/2009 ORIG-1 Approval Type 7 - Drug Already Marketed without Approved NDA | FDA class Type 7: already marketed before it had an approved NDA. This is its first approval. |
| CHEMBL487253 | Bendamustine | 2008 US | NDA 022249 | y | y | yes | 03/20/2008 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL488 | Aminoglutethimide | 1980 US | NDA 018202 | y | y | yes | 10/29/1980 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL49 | Buspirone | 1986 US | NDA 018731 | y | y | yes | 09/29/1986 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL490 | Paroxetine | 1992 US | NDA 020031 | y | y | yes | 12/29/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL491571 | Doripenem | 2007 US | NDA 022106 | y | y | yes | 10/12/2007 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL492 | Etidocaine | 1976 US | NDA 017751 | y | y | yes | 08/30/1976 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL493 | Bromocriptine | 1978 US | NDA 017962 | y | y | yes | 06/28/1978 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL493982 | Vorapaxar | 2014 US | NDA 204886 | y | y | yes | 05/08/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL494 | Iloprost | 2003 EU | EPAR ventavis | y | y | yes | Marketing authorisation issued 15/09/2003 |  |
| CHEMBL494753 | Estrone sulfuric acid | 1941 US | NDA 003977 | y | y | yes | 06/12/1941 ORIG-1 Approval | Page names a different salt, ester or name: "THEELIN ESTRONE 1MG/ML INJECTABLE;INJECTION Discontinued None No No TH". |
| CHEMBL495 | Alprostadil | 1981 US | NDA 018484 | y | y | yes | 10/16/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL498 | Chlorpropamide | 1958 US | NDA 011641 | y | y | yes | 10/28/1958 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL498847 | Secnidazole | 2017 US | NDA 209363 | y | y | yes | 09/15/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL499 | Timolol | 1978 US | NDA 018086 | y | y | yes | 08/17/1978 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5 | Nalidixic acid | 1964 US | NDA 014214 | y | y | yes | 03/06/1964 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL500 | Pindolol | 1982 US | NDA 018285 | y | y | yes | 09/03/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL500576 | Temoporfin | 2001 EU | EPAR foscan | y | y | yes | Marketing authorisation issued 24/10/2001 |  |
| CHEMBL501122 | Ceftaroline fosamil | 2010 US | NDA 200327 | y | y | yes | 10/29/2010 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL501849 | Simeprevir | 2013 US | NDA 205123 | y | y | yes | 11/22/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL502 | Donepezil | 1996 US | NDA 020690 | y | y | yes | 11/25/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL502835 | Nintedanib | 2014 US | NDA 205832 | y | y | yes | 10/15/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL503 | Lovastatin | 1987 US | NDA 019643 | y | y | yes | 08/31/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL504 | Dimethyl sulfoxide | 1978 US | NDA 017788 | y | y | yes | 04/04/1978 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL505 | Chlorpheniramine | 1949 US | NDA 006921 | y | y | yes | 07/13/1949 ORIG-1 Approval |  |
| CHEMBL506 | Primaquine | 1952 US | NDA 008316 | y | y | unclear | 01/23/1952 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL507361 | Mirdametinib | 2025 US | NDA 219379 | y | y | yes | 02/11/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL507674 | Cefoperazone | 1982 US | NDA 050551 | y | y | yes | 11/18/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL507870 | Telavancin | 2009 US | NDA 022110 | y | y | yes | 09/11/2009 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL509 | Meclofenamic acid | 1980 US | NDA 018006 | y | y | yes | 06/25/1980 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5095030 | Motixafortide | 2023 US | NDA 217159 | y | y | yes | 09/08/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5095052 | Inclisiran sodium | 2020 EU | EPAR leqvio | y | y | yes | Marketing authorisation issued 09/12/2020 |  |
| CHEMBL5095056 | Benzgalantamine | 2024 US | NDA 218549 | y | y | unclear | 07/26/2024 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL5095183 | Imlunestrant | 2025 US | NDA 218881 | y | y | yes | 09/25/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5095202 | Vimseltinib | 2025 US | NDA 219304 | y | y | yes | 02/14/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5095248 | Sebetralstat | 2025 US | NDA 219301 | y | y | yes | 07/03/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5095275 | Efanesoctocog alfa | 2023 US | Purple Book 125771 | y | y | yes | BLA 125771 ALTUVIIIO Original, February 22, 2023 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL5095292 | Tarlatamab | 2024 US | BLA 761344 | y | y | yes | 05/16/2024 ORIG-1 Approval |  |
| CHEMBL5095303 | Vutrisiran sodium | 2022 US | NDA 215515 | y | y | yes | 06/13/2022 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5095373 | Linvoseltamab | 2025 US | BLA 761400 | y | y | yes | 07/02/2025 ORIG-1 Approval |  |
| CHEMBL5095440 | Obecabtagene autoleucel | 2024 US | Purple Book 125813 | y | y | yes | BLA 125813 Aucatzyl Original, November 8, 2024 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL5095449 | Motixafortide acetate | 2023 US | NDA 217159 | y | y | yes | 09/08/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5095451 | Etranacogene dezaparvovec | 2022 US | Purple Book 125772 | y | y | yes | BLA 125772 Hemgenix Original, November 22, 2022 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL5095474 | Exagamglogene autotemcel | 2023 US | Purple Book 125787 | y | y | yes | BLA 125787 Casgevy Original, December 8, 2023 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL5095475 | Palopegteriparatide | 2023 EU | EPAR yorvipath | y | y | yes | Marketing authorisation issued 17/11/2023 |  |
| CHEMBL511142 | Buprenorphine | 1981 US | NDA 018401 | y | y | yes | 12/29/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL512351 | Betrixaban | 2017 US | NDA 208383 | y | y | yes | 06/23/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL513 | Carmustine | 1977 US | NDA 017422 | y | y | yes | 03/07/1977 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL514 | Lomustine | 1976 US | NDA 017588 | y | y | yes | 08/04/1976 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL514800 | Apremilast | 2014 US | NDA 205437 | y | y | yes | 03/21/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL515 | Chlorambucil | 1957 US | NDA 010669 | y | y | yes | 03/18/1957 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL515408 | Maribavir | 2021 US | NDA 215596 | y | y | yes | 11/23/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL516 | Cyproheptadine | 1961 US | NDA 012649 | y | y | yes | 10/17/1961 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL517 | Disopyramide | 1977 US | NDA 017447 | y | y | yes | 09/01/1977 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL517712 | Atropine | 1973 US | NDA 017106 | y | y | unclear | 05/15/1973 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL5183847 | Ensitrelvir | 2026 US | NDA 220442 | y | y | yes | 05/29/2026 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL518924 | Mavorixafor | 2024 US | NDA 218709 | y | y | yes | 04/26/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5189739 | Berotralstat | 2020 US | NDA 214094 | y | y | yes | 12/03/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL521 | Ibuprofen | 1974 US | NDA 017463 | y | y | yes | 09/19/1974 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL521606 | Nadolol | 1979 US | NDA 018063 | y | y | yes | 12/10/1979 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL521686 | Olaparib | 2014 US | NDA 206162 | y | y | yes | 12/19/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL524 | Methoxamine | 1949 US | NDA 006772 | y | y | yes | 03/28/1949 ORIG-1 Approval |  |
| CHEMBL524004 | Mepenzolate | 1956 US | NDA 010679 | y | y | yes | 11/14/1956 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL52440 | Dextromethorphan | 1982 US | NDA 018658 | y | y | unclear | 10/08/1982 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL525076 | Enfuvirtide | 2003 US | NDA 021481 | y | y | yes | 03/13/2003 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL525610 | Teriparatide | 1987 US | Orphan database | y | y | yes | Marketing Approval Date: 12/23/1987 | FDA orphan-drug page for Parathar (generic name teriparatide), an orphan diagnostic agent. Not Drugs@FDA (which, per SOURCES.md, has no date for NDA 019498). The same page serves both teriparatide cards. |
| CHEMBL5267842 | Paltusotine | 2025 US | NDA 219070 | y | y | yes | 09/25/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL527 | Piroxicam | 1982 US | NDA 018147 | y | y | yes | 04/06/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL528 | Ceftizoxime | 1983 US | NDA 050560 | y | y | yes | 09/15/1983 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL529 | Azithromycin | 1991 US | NDA 050670 | y | y | yes | 11/01/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL53 | Apomorphine | 2001 EU | EPAR ixense | y | y | yes | Marketing authorisation issued 28/05/2001 | EMA status: Withdrawn. |
| CHEMBL5314341 | Glucagon | 1960 US | NDA 012122 | y | y | yes | 11/14/1960 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5314346 | Verteporfin | 2000 US | NDA 021119 | y | y | yes | 04/12/2000 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5314348 | Bivalirudin | 2000 US | NDA 020873 | y | y | yes | 12/15/2000 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5314349 | Sevelamer | 1998 US | NDA 020926 | y | y | yes | 10/30/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5314371 | Manganese chloride | 1986 US | NDA 018962 | y | y | yes | 06/26/1986 ORIG-1 Approval |  |
| CHEMBL5314379 | Voclosporin | 2021 US | NDA 213716 | y | y | yes | 01/22/2021 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5314544 | Tegomil fumarate | 2025 EU | EPAR riulvy | y | y | yes | Marketing authorisation issued 28/07/2025 |  |
| CHEMBL5314588 | Perfluorohexyloctane | 2023 US | NDA 216675 | y | y | yes | 05/18/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5315048 | Zilucoplan sodium | 2023 US | NDA 216834 | y | y | yes | 10/17/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5315064 | Follitropin delta | 2016 EU | EPAR rekovelle | y | y | yes | Marketing authorisation issued 12/12/2016 |  |
| CHEMBL5315068 | Dinutuximab beta | 2017 EU | EPAR qarziba | y | y | yes | Marketing authorisation issued 08/05/2017 |  |
| CHEMBL5315069 | Damoctocog alfa pegol | 2018 US | Purple Book 125661 | y | y | yes | BLA 125661 Jivi Original, August 29, 2018 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL5315071 | Turoctocog alfa pegol | 2019 US | Purple Book 125671 | y | y | yes | BLA 125671 Esperoct Original, February 19, 2019 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL5315075 | Susoctocog alfa | 2015 EU | EPAR obizur | y | y | yes | Marketing authorisation issued 11/11/2015 |  |
| CHEMBL5315076 | Albutrepenonacog alfa | 2016 EU | EPAR idelvion | y | y | yes | Marketing authorisation issued 11/05/2016 |  |
| CHEMBL5315077 | Tilmanocept | 2014 EU | EPAR lymphoseek | y | y | yes | Marketing authorisation issued 19/11/2014 | EMA status: Withdrawn. |
| CHEMBL5315078 | Eptacog beta (activated) | 2020 US | Purple Book 125641 | y | y | yes | BLA 125641 Sevenfact Original, April 1, 2020 | The link opens a page listing every product; the BLA row was found by its number. Page names the product Sevenfact ("coagulation factor VIIa (recombinant)-jncw"), the US name of this medicine (eptacog beta, EU name Cevenfacta). |
| CHEMBL5315081 | Patiromer sorbitex calcium | 2015 US | NDA 205739 | y | y | yes | 10/21/2015 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5315087 | Protein c concentrate (human) | 2007 US | Purple Book 125234 | y | y | yes | BLA 125234 Ceprotin Original, March 30, 2007 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL5315089 | Defatted powder of arachis hypogaea l., semen (peanuts) | 2020 EU | EPAR palforzia | y | y | yes | Marketing authorisation issued 17/12/2020 |  |
| CHEMBL5315092 | Autologous cultured chondrocytes | 1997 US | Purple Book 103661 | y | y | yes | BLA 103661 Carticel Sm Service Original, August 22, 1997 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL5315093 | Autologous cd34+ enriched cell fraction that contains cd34+ cells transduced with retroviral vector that encodes for the human ada cdna sequence | 2016 EU | EPAR strimvelis | y | y | yes | Marketing authorisation issued 26/05/2016 |  |
| CHEMBL5315099 | Ex vivo expanded autologous human corneal epithelial cells containing stem cells | 2015 EU | EPAR holoclar | y | y | yes | Marketing authorisation issued 17/02/2015 |  |
| CHEMBL5315113 | Spheroids of human autologous matrix-associated chondrocytes | 2017 EU | EPAR spherox | y | y | yes | Marketing authorisation issued 10/07/2017 |  |
| CHEMBL5315126 | Follitropin beta | 1996 EU | EPAR puregon | y | y | yes | Marketing authorisation issued 02/05/1996 |  |
| CHEMBL532 | Erythromycin | 1964 US | NDA 050182 | y | y | yes | 06/25/1964 ORIG-1 Approval |  |
| CHEMBL533 | Ibutilide | 1995 US | NDA 020491 | y | y | yes | 12/28/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL534 | Ketotifen | 1999 US | NDA 021066 | y | y | yes | 07/02/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL53463 | Doxorubicin | 1974 US | NDA 050467 | y | y | yes | 08/07/1974 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL535 | Sunitinib | 2006 US | NDA 021938 | y | y | yes | 01/26/2006 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL539 | Acetic acid | 1960 US | NDA 012179 | y | y | unclear | 05/17/1960 ORIG-1 Approval Type 4 - New Combination | FDA class "Type 4 - New Combination": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL539423 | Sparsentan | 2023 US | NDA 216403 | y | y | yes | 02/17/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL539697 | Dabigatran etexilate | 2008 EU | EPAR pradaxa | y | y | yes | Marketing authorisation issued 17/03/2008 |  |
| CHEMBL54 | Haloperidol | 1967 US | NDA 015921 | y | y | yes | 04/12/1967 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL545 | Alcohol | 2018 US | NDA 207987 | y | y | unclear | 06/21/2018 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL547 | Isotretinoin | 1982 US | NDA 018662 | y | y | yes | 05/07/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL5483015 | Arsenic trioxide | 2000 US | NDA 021248 | y | y | yes | 09/25/2000 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL549 | Citalopram | 1998 US | NDA 020822 | y | y | yes | 07/17/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL55 | Pentamidine | 1984 US | NDA 019264 | y | y | yes | 10/16/1984 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL550 | Pilocarpine | 1974 US | NDA 017431 | y | y | unclear | 07/29/1974 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL550348 | Deferasirox | 2005 US | NDA 021882 | y | y | yes | 11/02/2005 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL553 | Erlotinib | 2004 US | NDA 021743 | y | y | yes | 11/18/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL553025 | Vinorelbine | 1994 US | NDA 020388 | y | y | yes | 12/23/1994 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL554 | Lapatinib | 2007 US | NDA 022059 | y | y | yes | 03/13/2007 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL556 | Deferoxamine | 1968 US | NDA 016267 | y | y | yes | 04/01/1968 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL558 | Mexiletine | 1985 US | NDA 018873 | y | y | yes | 12/30/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL559 | Dextrothyroxine | 1967 US | NDA 012302 | y | y | unclear | 04/14/1967 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL56021 | Levacetylleucine | 2024 US | NDA 219132 | y | y | yes | 09/24/2024 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL561 | Lomefloxacin | 1992 US | NDA 020013 | y | y | yes | 02/21/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL562 | Griseofulvin | 1962 US | NDA 050051 | y | y | yes | 08/22/1962 ORIG-1 Approval |  |
| CHEMBL563 | Flurbiprofen | 1986 US | NDA 019404 | y | y | yes | 12/31/1986 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL564 | Promazine | 1956 US | NDA 010349 | y | y | yes | 04/13/1956 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL566315 | Obeticholic acid | 2016 US | NDA 207999 | y | y | yes | 05/27/2016 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL567 | Perphenazine | 1957 US | NDA 010775 | y | y | yes | 02/27/1957 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL568 | Oxazepam | 1965 US | NDA 015539 | y | y | yes | 06/04/1965 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL569713 | Scopolamine | 1979 US | NDA 017874 | y | y | unclear | 12/31/1979 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL57 | Nevirapine | 1996 US | NDA 020636 | y | y | yes | 06/21/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL570 | Triflupromazine | 1957 US | NDA 011123 | y | y | yes | 09/16/1957 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL571 | Ketoprofen | 1986 US | NDA 018754 | y | y | yes | 01/09/1986 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL571546 | Tirbanibulin | 2020 US | NDA 213189 | y | y | yes | 12/14/2020 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL572 | Nitrofurantoin | 1953 US | NDA 008693 | y | y | yes | 02/06/1953 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL57242 | Azilsartan | 2011 US | NDA 200796 | y | y | yes | 02/25/2011 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL573 | Niacin | 1957 US | NDA 011073 | y | y | unclear | 07/24/1957 ORIG-1 Approval Type 4 - New Combination | FDA class "Type 4 - New Combination": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL576982 | Quizartinib | 2023 US | NDA 216993 | y | y | yes | 07/20/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL577 | Enalaprilat anhydrous | 1988 US | NDA 019309 | y | y | unclear | 02/09/1988 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL578 | Enalapril | 1985 US | NDA 018998 | y | y | yes | 12/24/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL579205 | Flutemetamol | 2013 US | NDA 203137 | y | y | yes | 10/25/2013 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL58 | Mitoxantrone | 1987 US | NDA 019297 | y | y | yes | 12/23/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL580 | Lorazepam | 1977 US | NDA 017794 | y | y | yes | 09/30/1977 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL582 | Isopropyl alcohol | 2019 US | NDA 210872 | y | y | unclear | 04/26/2019 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL58323 | Lacosamide | 2008 US | NDA 022253 | y | y | yes | 10/28/2008 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL584 | Nelfinavir | 1997 US | NDA 020778 | y | y | unclear | 03/14/1997 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL585 | Triamterene | 1964 US | NDA 013174 | y | y | yes | 08/10/1964 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL588 | Fenoldopam | 1997 US | NDA 019922 | y | y | yes | 09/23/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL589 | Ropinirole | 1997 US | NDA 020658 | y | y | yes | 09/19/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL589586 | Monomethyl fumarate | 2020 US | NDA 210296 | y | y | unclear | 04/28/2020 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL59 | Dopamine | 1974 US | NDA 017395 | y | y | yes | 02/25/1974 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL591 | Ethchlorvynol | 1961 US | NDA 010021 | y | y | unclear | 05/10/1961 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL592 | Levorphanol | 1953 US | NDA 008719 | y | y | unclear | 01/08/1953 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL593 | Delavirdine | 1997 US | NDA 020705 | y | y | yes | 04/04/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL594 | Emedastine | 1997 US | NDA 020706 | y | y | yes | 12/29/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL595 | Pioglitazone | 1999 US | NDA 021073 | y | y | yes | 07/15/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL596 | Fentanyl | 1968 US | NDA 016619 | y | y | unclear | 02/19/1968 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL597 | Phentolamine | 1952 US | NDA 008278 | y | y | yes | 01/30/1952 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL599 | Meloxicam | 2000 US | NDA 020938 | y | y | yes | 04/13/2000 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL6 | Indomethacin | 1965 US | NDA 016059 | y | y | yes | 06/10/1965 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL600 | Acetylcysteine | 1963 US | NDA 013601 | y | y | yes | 09/14/1963 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL601 | Aminolevulinic acid | 1999 US | NDA 020965 | y | y | yes | 12/03/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL601719 | Crizotinib | 2011 US | NDA 202570 | y | y | yes | 08/26/2011 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL602 | Cysteamine | 1994 US | NDA 020392 | y | y | yes | 08/15/1994 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL603 | Zafirlukast | 1996 US | NDA 020547 | y | y | yes | 09/26/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL604 | Cupric sulfate | 1987 US | NDA 019350 | y | y | unclear | 05/05/1987 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. openFDA (read for this audit) lists a same-ingredient chloride-salt application approved 1986-06-26 (NDA018960), earlier than this year. Whether chloride, sulfate and acetate count as one moiety depends on the build's strip list, which this audit did not see. |
| CHEMBL605846 | Olodaterol | 2014 US | NDA 203108 | y | y | yes | 07/31/2014 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL606 | Misoprostol | 1988 US | NDA 019268 | y | y | yes | 12/27/1988 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL6066833 | Monoctanoin | 1985 US | NDA 019368 | y | y | yes | 10/29/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL6067483 | Colistimethate | 1970 US | NDA 050108 | y | y | yes | 06/04/1970 ORIG-1 Approval |  |
| CHEMBL6067485 | Gentamicin | 1970 US | NDA 050039 | y | y | yes | 06/19/1970 ORIG-1 Approval |  |
| CHEMBL6067487 | Ivermectin | 1996 US | NDA 050742 | y | y | yes | 11/22/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL6067492 | Bleomycin | 1973 US | NDA 050443 | y | y | yes | 07/31/1973 ORIG-1 Approval Type 1 - New Molecular Entity UNKNOWN |  |
| CHEMBL6067961 | Polidocanol | 2010 US | NDA 021201 | y | y | yes | 03/30/2010 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL6067975 | Crotamiton | 1949 US | NDA 006927 | y | y | yes | 07/06/1949 ORIG-1 Approval |  |
| CHEMBL6067977 | Technetium TC 99M sestamibi | 1990 US | NDA 019785 | y | y | yes | 12/21/1990 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL6067980 | Sucralfate | 1981 US | NDA 018333 | y | y | yes | 10/30/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL6068331 | Colesevelam | 2000 US | NDA 021141 | y | y | unclear | 05/26/2000 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL6068345 | Characterised viable autologous cartilage cells expanded ex vivo expressing specific marker proteins | 2009 EU | EPAR chondrocelect | y | y | yes | Marketing authorisation issued 05/10/2009 | EMA status: Withdrawn. |
| CHEMBL6068500 | Fecal microbiota spores, live | 2023 US | Purple Book 125757 | y | y | yes | BLA 125757 Vowst Original, April 26, 2023 | The link opens a page listing every product; the BLA row was found by its number. |
| CHEMBL6068573 | Avacincaptad pegol | 2023 US | NDA 217225 | y | y | yes | 08/04/2023 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL607 | Meperidine | 1942 US | NDA 005010 | y | y | yes | 11/10/1942 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL607400 | Brivaracetam | 2016 US | NDA 205836 | y | y | yes | 02/18/2016 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL607710 | Chlorphenesin carbamate | 1965 US | NDA 014217 | y | y | unclear | 06/14/1965 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL608533 | Midostaurin | 2017 US | NDA 207997 | y | y | yes | 04/28/2017 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL609 | Trientine | 1985 US | NDA 019194 | y | y | yes | 11/08/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL61 | Podofilox | 1990 US | NDA 019795 | y | y | unclear | 12/13/1990 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL611 | Terazosin | 1987 US | NDA 019057 | y | y | yes | 08/07/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL612 | Dextroamphetamine | 1976 US | NDA 017078 | y | y | unclear | 08/02/1976 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL61593 | Cyclothiazide | 1963 US | NDA 013157 | y | y | yes | 08/20/1963 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL617 | Cephalothin | 1974 US | NDA 050482 | y | y | unclear | 12/18/1974 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL621 | Trazodone | 1981 US | NDA 018207 | y | y | yes | 12/24/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL622 | Etodolac | 1991 US | NDA 018922 | y | y | yes | 01/31/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL623 | Nefazodone | 1994 US | NDA 020152 | y | y | yes | 12/22/1994 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL625 | Thiabendazole | 1967 US | NDA 016096 | y | y | yes | 04/07/1967 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL626 | Naftifine | 1988 US | NDA 019599 | y | y | yes | 02/29/1988 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL628 | Pentoxifylline | 1984 US | NDA 018631 | y | y | yes | 08/30/1984 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL629 | Amitriptyline | 1961 US | NDA 012703 | y | y | yes | 04/07/1961 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL631 | Propafenone | 1989 US | NDA 019151 | y | y | yes | 11/27/1989 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL632 | Betamethasone | 1961 US | NDA 012657 | y | y | yes | 04/17/1961 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL633 | Amiodarone | 1985 US | NDA 018972 | y | y | yes | 12/24/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL635 | Prednisone | 1955 US | NDA 009766 | y | y | yes | 02/21/1955 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL636 | Rivastigmine | 1998 EU | EPAR exelon | y | y | yes | Marketing authorisation issued 11/05/1998 |  |
| CHEMBL637 | Venlafaxine | 1993 US | NDA 020151 | y | y | yes | 12/28/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL638 | Voriconazole | 2002 US | NDA 021266 | y | y | yes | 05/24/2002 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL639 | Azelastine | 1996 US | NDA 020114 | y | y | yes | 11/01/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL640 | Procainamide | 1950 US | NDA 007335 | y | y | yes | 06/02/1950 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL641 | Atomoxetine | 2002 US | NDA 021411 | y | y | yes | 11/26/2002 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL642 | Acebutolol | 1984 US | NDA 018917 | y | y | yes | 12/28/1984 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL643 | Promethazine | 1951 US | NDA 007935 | y | y | unclear | 03/29/1951 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL64391 | Itraconazole | 1992 US | NDA 020083 | y | y | yes | 09/11/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL644 | Trimipramine | 1979 US | NDA 016792 | y | y | yes | 06/12/1979 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL645 | Bisoprolol | 1992 US | NDA 019982 | y | y | yes | 07/31/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL646 | Triazolam | 1982 US | NDA 017892 | y | y | yes | 11/15/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL647 | Apraclonidine | 1987 US | NDA 019779 | y | y | yes | 12/31/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL648 | Cyclizine | 1954 US | NDA 009495 | y | y | unclear | 09/24/1954 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL650 | Methylprednisolone | 1957 US | NDA 011153 | y | y | yes | 10/24/1957 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL651 | Methadone | 1947 US | NDA 006134 | y | y | yes | 08/13/1947 ORIG-1 Approval |  |
| CHEMBL652 | Flecainide | 1985 US | NDA 018830 | y | y | yes | 10/31/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL654 | Mirtazapine | 1996 US | NDA 020415 | y | y | yes | 06/14/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL655 | Midazolam | 1985 US | NDA 018654 | y | y | yes | 12/20/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL656 | Oxycodone | 1998 US | NDA 020932 | y | y | unclear | 10/26/1998 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL657 | Diphenhydramine | 1946 US | NDA 005845 | y | y | yes | 03/04/1946 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL658 | Sufentanil | 1984 US | NDA 019050 | y | y | yes | 05/04/1984 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL659 | Galantamine | 2001 US | NDA 021169 | y | y | yes | 02/28/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL660 | Amantadine | 1968 US | NDA 016023 | y | y | unclear | 02/14/1968 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL661 | Alprazolam | 1981 US | NDA 018276 | y | y | yes | 10/16/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL6622 | Isosorbide dinitrate | 1959 US | NDA 012093 | y | y | yes | 11/09/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL666 | Foscarnet | 1991 US | NDA 020068 | y | y | yes | 09/27/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL667 | Acetylcholine | 1973 US | NDA 016211 | y | y | yes | 10/09/1973 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL668 | Protriptyline | 1967 US | NDA 016012 | y | y | yes | 09/27/1967 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL669 | Cyclobenzaprine | 1977 US | NDA 017821 | y | y | yes | 08/26/1977 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL671 | Thiotepa | 1959 US | NDA 011683 | y | y | yes | 03/09/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL672 | Fenofibrate | 1993 US | NDA 019304 | y | y | yes | 12/31/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL679 | Epinephrine | 1951 US | NDA 007942 | y | y | unclear | 06/08/1951 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL680 | Cefaclor anhydrous | 1979 US | NDA 050521 | y | y | yes | 04/04/1979 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL684 | Diethylcarbamazine | 1950 US | NDA 006459 | y | y | yes | 11/13/1950 ORIG-1 Approval |  |
| CHEMBL685 | Mebendazole | 1974 US | NDA 017481 | y | y | yes | 06/28/1974 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL686 | Mefenamic acid | 1967 US | NDA 015034 | y | y | yes | 03/28/1967 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL689 | Mannitol | 1964 US | NDA 013684 | y | y | unclear | 06/08/1964 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL691 | Ethinyl estradiol | 1943 US | NDA 005292 | y | y | yes | 06/25/1943 ORIG-1 Approval |  |
| CHEMBL695 | Trimethadione | 1946 US | NDA 005856 | y | y | yes | 01/25/1946 ORIG-1 Approval |  |
| CHEMBL696 | Ethosuximide | 1960 US | NDA 012380 | y | y | yes | 11/02/1960 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL6966 | Verapamil | 1981 US | NDA 018485 | y | y | yes | 08/12/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL697 | Methsuximide | 1957 US | NDA 010596 | y | y | yes | 02/08/1957 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL698 | Tetracaine | 2016 US | NDA 208135 | y | y | yes | 02/29/2016 ORIG-1 Approval Type 7 - Drug Already Marketed without Approved NDA | FDA class Type 7: already marketed before it had an approved NDA. This is its first approval. |
| CHEMBL70 | Morphine | 1984 US | NDA 018565 | y | y | unclear | 09/18/1984 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL700 | Sulfapyridine | 1939 US | NDA 000159 | y | y | yes | 03/09/1939 ORIG-1 Approval |  |
| CHEMBL701 | Baclofen | 1977 US | NDA 017851 | y | y | yes | 11/22/1977 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL702 | Piperacillin | 1981 US | NDA 050545 | y | y | yes | 12/29/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL703 | Suxamethonium | 1952 US | NDA 008453 | y | y | yes | 08/20/1952 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL704 | Mesalamine | 1987 US | NDA 019618 | y | y | yes | 12/24/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL70418 | Clobazam | 2011 US | NDA 202067 | y | y | yes | 10/21/2011 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL705 | Alitretinoin | 1999 US | NDA 020886 | y | y | yes | 02/02/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL707 | Doxazosin | 1990 US | NDA 019668 | y | y | yes | 11/02/1990 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL708 | Ziprasidone | 2001 US | NDA 020825 | y | y | yes | 02/05/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL709 | Alfuzosin | 2003 US | NDA 021287 | y | y | yes | 06/12/2003 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL70927 | Deferiprone | 1999 EU | EPAR ferriprox | y | y | yes | Marketing authorisation issued 25/08/1999 |  |
| CHEMBL71 | Chlorpromazine | 1957 US | NDA 011120 | y | y | unclear | 09/18/1957 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL710 | Finasteride | 1992 US | NDA 020180 | y | y | yes | 06/19/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL712 | Anisindione | 1957 US | NDA 010909 | y | y | yes | 04/05/1957 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL713 | Entecavir anhydrous | 2005 US | NDA 021797 | y | y | yes | 03/29/2005 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL714 | Albuterol | 1981 US | NDA 017559 | y | y | yes | 05/01/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL715 | Olanzapine | 1996 US | NDA 020592 | y | y | yes | 09/30/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL71595 | Hydrogen peroxide | 2017 US | NDA 209305 | y | y | unclear | 12/14/2017 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL716 | Quetiapine | 1997 US | NDA 020639 | y | y | yes | 09/26/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL717 | Medroxyprogesterone acetate | 1959 US | NDA 011839 | y | y | yes | 06/18/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL719 | Mupirocin | 1987 US | NDA 050591 | y | y | yes | 12/31/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL72 | Desipramine | 1964 US | NDA 014399 | y | y | unclear | 11/20/1964 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL720 | Benzyl alcohol | 2009 US | NDA 022129 | y | y | yes | 04/09/2009 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL723 | Carvedilol | 1995 US | NDA 020297 | y | y | yes | 09/14/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL726 | Fluphenazine | 1959 US | NDA 012034 | y | y | yes | 09/09/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL727 | Thioguanine | 1966 US | NDA 012429 | y | y | yes | 01/18/1966 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL728 | Prochlorperazine | 1956 US | NDA 010571 | y | y | yes | 10/23/1956 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL730 | Nitroglycerin | 1981 US | NDA 018537 | y | y | unclear | 09/30/1981 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL734 | Acetohydroxamic acid | 1983 US | NDA 018749 | y | y | yes | 05/31/1983 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL741 | Lamotrigine | 1994 US | NDA 020241 | y | y | yes | 12/27/1994 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL744 | Riluzole | 1995 US | NDA 020599 | y | y | yes | 12/12/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL746 | Nedocromil | 1992 US | NDA 019660 | y | y | yes | 12/30/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL750 | Zonisamide | 2000 US | NDA 020789 | y | y | yes | 03/27/2000 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL753 | Phenoxybenzamine | 1953 US | NDA 008708 | y | y | yes | 01/26/1953 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL757 | Nandrolone | 1959 US | NDA 011891 | y | y | yes | 10/30/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL76 | Chloroquine | 1949 US | NDA 006002 | y | y | yes | 10/31/1949 ORIG-1 Approval |  |
| CHEMBL760 | Anagrelide | 1997 US | NDA 020333 | y | y | yes | 03/14/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL762 | Oxymetazoline | 1986 US | NDA 018471 | y | y | unclear | 05/30/1986 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL76370 | Tegaserod | 2002 US | NDA 021200 | y | y | yes | 07/24/2002 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL765 | Guanethidine | 1960 US | NDA 012329 | y | y | yes | 07/05/1960 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL768 | Esmolol | 1986 US | NDA 019386 | y | y | yes | 12/31/1986 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL770 | Tolazoline | 1948 US | NDA 006403 | y | y | yes | 03/17/1948 ORIG-1 Approval |  |
| CHEMBL773 | Glycine | 1976 US | NDA 017633 | y | y | unclear | 05/25/1976 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL776 | Metaproterenol | 1973 US | NDA 016402 | y | y | yes | 07/31/1973 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL778 | Dexmedetomidine | 1999 US | NDA 021038 | y | y | yes | 12/17/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL779 | Tadalafil | 2002 EU | EPAR cialis | y | y | yes | Marketing authorisation issued 12/11/2002 |  |
| CHEMBL780 | Pentetic acid | 2004 US | NDA 021749 | y | y | yes | 08/11/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL781 | Mazindol | 1973 US | NDA 017247 | y | y | yes | 06/14/1973 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL782 | Tolbutamide | 1957 US | NDA 010670 | y | y | yes | 05/31/1957 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL783 | Nateglinide | 2000 US | NDA 021204 | y | y | yes | 12/22/2000 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL787 | Montelukast | 1998 US | NDA 020829 | y | y | yes | 02/20/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL788 | Idoxuridine | 1963 US | NDA 013935 | y | y | yes | 06/11/1963 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL79 | Lidocaine | 1948 US | NDA 006488 | y | y | yes | 11/19/1948 ORIG-1 Approval |  |
| CHEMBL790 | Chlorhexidine | 1976 US | NDA 017768 | y | y | unclear | 09/17/1976 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL796 | Methylphenidate | 1955 US | NDA 010187 | y | y | unclear | 12/05/1955 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL797 | Phensuximide | 1953 US | NDA 008855 | y | y | yes | 09/08/1953 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL799 | Cilostazol | 1999 US | NDA 020863 | y | y | yes | 01/15/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL8 | Ciprofloxacin | 1987 US | NDA 019537 | y | y | yes | 10/22/1987 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL80 | Naloxone | 1971 US | NDA 016636 | y | y | yes | 04/13/1971 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL802 | Minoxidil | 1979 US | NDA 018154 | y | y | yes | 10/18/1979 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL803 | Cytarabine | 1969 US | NDA 016793 | y | y | yes | 06/17/1969 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL806 | Flutamide | 1989 US | NDA 018554 | y | y | yes | 01/27/1989 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL807 | Memantine | 2002 EU | EPAR ebixa | y | y | yes | Marketing authorisation issued 15/05/2002 |  |
| CHEMBL808 | Econazole | 1982 US | NDA 018751 | y | y | yes | 12/23/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL809 | Sertraline | 1991 US | NDA 019839 | y | y | yes | 12/30/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL81 | Raloxifene | 1997 US | NDA 020815 | y | y | yes | 12/09/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL810 | Temozolomide | 1999 US | NDA 021029 | y | y | yes | 08/11/1999 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL811 | Brompheniramine | 1957 US | NDA 010799 | y | y | unclear | 08/23/1957 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL813 | Eprosartan | 1997 US | NDA 020738 | y | y | yes | 12/22/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL814 | Fluvoxamine | 1994 US | NDA 020243 | y | y | yes | 12/05/1994 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL817 | Tolazamide | 1966 US | NDA 015500 | y | y | yes | 07/18/1966 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL818 | Iobenguane | 1994 US | NDA 020084 | y | y | yes | 03/25/1994 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL820 | Busulfan | 1954 US | NDA 009386 | y | y | yes | 06/26/1954 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL821 | Guanidine | 1939 US | NDA 001546 | y | y | yes | 10/02/1939 ORIG-1 Approval |  |
| CHEMBL822 | Terbinafine | 1992 US | NDA 020192 | y | y | yes | 12/30/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL826 | Enoxacin | 1991 US | NDA 019616 | y | y | yes | 12/31/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL827 | Dexmethylphenidate | 2001 US | NDA 021278 | y | y | unclear | 11/13/2001 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL83 | Tamoxifen | 1977 US | NDA 017970 | y | y | yes | 12/30/1977 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL830 | Eflornithine | 1990 US | NDA 019879 | y | y | yes | 11/28/1990 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL831 | Loxapine | 1975 US | NDA 017525 | y | y | yes | 02/25/1975 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL832 | Sulfinpyrazone | 1959 US | NDA 011556 | y | y | yes | 05/13/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL833 | Ticlopidine | 1991 US | NDA 019979 | y | y | yes | 10/31/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL834 | Pamidronic acid | 1991 US | NDA 020036 | y | y | yes | 10/31/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL836 | Tamsulosin | 1997 US | NDA 020579 | y | y | yes | 04/15/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL838 | Benazepril | 1991 US | NDA 019851 | y | y | yes | 06/25/1991 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL839 | Carteolol | 1988 US | NDA 019204 | y | y | yes | 12/28/1988 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL84 | Topotecan | 1996 US | NDA 020671 | y | y | yes | 05/28/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL841 | Loperamide | 1976 US | NDA 017690 | y | y | unclear | 12/28/1976 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL842 | Chlorothiazide | 1958 US | NDA 011145 | y | y | yes | 09/04/1958 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL844 | Brimonidine | 1996 US | NDA 020613 | y | y | yes | 09/06/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL846 | Calcitriol | 1978 US | NDA 018044 | y | y | yes | 08/17/1978 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL847 | Oxamniquine | 1980 US | NDA 018069 | y | y | yes | 07/23/1980 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL848 | Lenalidomide | 2005 US | NDA 021880 | y | y | yes | 12/27/2005 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL85 | Risperidone | 1993 US | NDA 020272 | y | y | yes | 12/29/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL850 | Sparfloxacin | 1996 US | NDA 020677 | y | y | yes | 12/19/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL852 | Melphalan | 1964 US | NDA 014691 | y | y | yes | 01/17/1964 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL853 | Zalcitabine | 1992 US | NDA 020199 | y | y | yes | 06/19/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL856 | Primidone | 1954 US | NDA 009170 | y | y | yes | 03/08/1954 ORIG-1 Approval |  |
| CHEMBL86 | Metoclopramide | 1979 US | NDA 017862 | y | y | yes | 02/07/1979 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL861 | Mephenytoin | 1946 US | NDA 006008 | y | y | yes | 10/23/1946 ORIG-1 Approval |  |
| CHEMBL862 | Guanfacine | 1986 US | NDA 019032 | y | y | yes | 10/27/1986 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL863 | Cysteine | 1986 US | NDA 019523 | y | y | unclear | 10/22/1986 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL866 | Mycophenolic acid | 1995 US | NDA 050722 | y | y | yes | 05/03/1995 ORIG-1 Approval Type 1 - New Molecular Entity | Page names a different salt, ester or name: "CELLCEPT MYCOPHENOLATE MOFETIL 250MG CAPSULE;ORAL Prescription AB Yes ". |
| CHEMBL867 | Iopanoic acid | 1951 US | NDA 008032 | y | y | yes | 07/16/1951 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL86715 | Procyclidine | 1955 US | NDA 009818 | y | y | yes | 07/27/1955 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL870 | Alendronic acid | 1995 US | NDA 020560 | y | y | yes | 09/29/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL871 | Etidronic acid | 1977 US | NDA 017831 | y | y | yes | 09/01/1977 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL87493 | Fenfluramine | 2020 US | NDA 212102 | y | y | unclear | 06/25/2020 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL877 | Tranexamic acid | 1986 US | NDA 019280 | y | y | yes | 12/30/1986 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL878 | Metolazone | 1973 US | NDA 017386 | y | y | yes | 11/27/1973 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL87992 | Eslicarbazepine acetate | 2009 EU | EPAR exalief | y | y | yes | Marketing authorisation issued 21/04/2009 | EMA status: Lapsed. |
| CHEMBL88 | Cyclophosphamide anhydrous | 1959 US | NDA 012141 | y | y | yes | 11/16/1959 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL880 | Famciclovir | 1994 US | NDA 020363 | y | y | yes | 06/29/1994 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL885 | Emtricitabine | 2003 US | NDA 021500 | y | y | yes | 07/02/2003 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL887 | Rasagiline | 2005 EU | EPAR azilect | y | y | yes | Marketing authorisation issued 21/02/2005 |  |
| CHEMBL888 | Gemcitabine | 1996 US | NDA 020509 | y | y | yes | 05/15/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL893 | Dicloxacillin | 1968 US | NDA 050092 | y | y | yes | 04/22/1968 ORIG-1 Approval |  |
| CHEMBL894 | Bupropion | 1985 US | NDA 018644 | y | y | yes | 12/30/1985 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL895 | Nalbuphine | 1979 US | NDA 018024 | y | y | yes | 05/15/1979 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL89598 | Vigabatrin | 2009 US | NDA 020427 | y | y | yes | 08/21/2009 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL896 | Hydroxyzine | 1956 US | NDA 010392 | y | y | yes | 04/12/1956 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL897 | Probenecid | 1951 US | NDA 007898 | y | y | yes | 04/26/1951 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL898 | Diflunisal | 1982 US | NDA 018445 | y | y | yes | 04/19/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL9 | Norfloxacin | 1986 US | NDA 019384 | y | y | yes | 10/31/1986 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL90 | Histamine | 1939 US | NDA 000734 | y | y | yes | 04/25/1939 ORIG-1 Approval |  |
| CHEMBL900 | Orphenadrine | 1957 US | NDA 010653 | y | y | yes | 05/10/1957 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL902 | Famotidine | 1986 US | NDA 019462 | y | y | yes | 10/15/1986 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL905 | Rizatriptan | 1998 US | NDA 020864 | y | y | yes | 06/29/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL90555 | Vincristine | 1963 US | NDA 014103 | y | y | yes | 07/10/1963 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL90593 | Prasterone | 2016 US | NDA 208470 | y | y | yes | 11/16/2016 ORIG-1 Approval |  |
| CHEMBL908 | Chlorprothixene | 1962 US | NDA 012487 | y | y | unclear | 03/23/1962 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL91 | Miconazole | 1974 US | NDA 017494 | y | y | unclear | 01/08/1974 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL911 | Zolpidem | 1992 US | NDA 019908 | y | y | yes | 12/16/1992 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL914 | Fexofenadine | 1996 US | NDA 020625 | y | y | yes | 07/25/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL916 | Tirofiban | 1998 US | NDA 020912 | y | y | yes | 05/14/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL917 | Floxuridine | 1970 US | NDA 016929 | y | y | yes | 12/18/1970 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL918 | Phenacemide | 1951 US | NDA 007707 | y | y | yes | 06/28/1951 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL9194 | Atrasentan | 2025 US | NDA 219208 | y | y | yes | 04/02/2025 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL92 | Docetaxel anhydrous | 1995 EU | EPAR taxotere | y | y | yes | Marketing authorisation issued 27/11/1995 |  |
| CHEMBL920 | Choline | 2012 US | NDA 203155 | y | y | yes | 09/12/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL922 | Adefovir dipivoxil | 2002 US | NDA 021449 | y | y | yes | 09/20/2002 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL923 | Risedronic acid | 1998 US | NDA 020835 | y | y | yes | 03/27/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL924 | Zoledronic acid anhydrous | 2001 US | NDA 021223 | y | y | yes | 08/20/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL926 | Dobutamine | 1978 US | NDA 017820 | y | y | yes | 07/18/1978 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL927 | Cefdinir | 1997 US | NDA 050739 | y | y | yes | 12/04/1997 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL93 | Zileuton | 1996 US | NDA 020471 | y | y | yes | 12/09/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL930 | Glutamine | 2004 US | NDA 021667 | y | y | yes | 06/10/2004 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL932 | Dipyridamole | 1961 US | NDA 012836 | y | y | yes | 12/06/1961 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL936 | Diphenidol | 1967 US | NDA 016033 | y | y | yes | 04/05/1967 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL939 | Gefitinib | 2003 US | NDA 021399 | y | y | yes | 05/05/2003 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL940 | Gabapentin | 1993 US | NDA 020235 | y | y | yes | 12/30/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL941 | Imatinib | 2001 US | NDA 021335 | y | y | yes | 05/10/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL945 | Amiloride | 1981 US | NDA 018200 | y | y | yes | 10/05/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL946 | Azatadine | 1977 US | NDA 017601 | y | y | yes | 03/29/1977 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL95 | Tacrine | 1993 US | NDA 020070 | y | y | yes | 09/09/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL953 | Entacapone | 1998 EU | EPAR comtess | y | y | yes | Marketing authorisation issued 16/09/1998 | EMA status: Withdrawn. |
| CHEMBL957 | Bosentan | 2001 US | NDA 021290 | y | y | yes | 11/20/2001 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL95889 | Betaine | 1996 US | NDA 020576 | y | y | yes | 10/25/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL959 | Rimantadine | 1993 US | NDA 019649 | y | y | yes | 09/17/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL960 | Leflunomide | 1998 US | NDA 020905 | y | y | yes | 09/10/1998 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL963 | Oxymorphone | 1959 US | NDA 011707 | y | y | unclear | 04/02/1959 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL964 | Disulfiram | 1951 US | NDA 007883 | y | y | yes | 08/28/1951 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL965 | Carbamoylcholine | 1972 US | NDA 016968 | y | y | yes | 09/28/1972 ORIG-1 Approval |  |
| CHEMBL967 | Temazepam | 1981 US | NDA 018163 | y | y | yes | 02/27/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL968 | Flurazepam | 1970 US | NDA 016721 | y | y | yes | 04/07/1970 ORIG-1 Approval |  |
| CHEMBL970 | Halazepam | 1981 US | NDA 017736 | y | y | yes | 09/24/1981 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL972 | Selegiline | 1989 US | NDA 019334 | y | y | yes | 06/05/1989 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL973 | Teriflunomide | 2012 US | NDA 202992 | y | y | yes | 09/12/2012 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL976 | Praziquantel | 1982 US | NDA 018714 | y | y | yes | 12/29/1982 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL977 | Hydrocortisone hemisuccinate anhydrous | 1951 US | NDA 008228 | y | y | unclear | 12/21/1951 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. Page names a different salt, ester or name: "HYDROCORTONE HYDROCORTISONE ACETATE 25MG/ML INJECTABLE;INJECTION Disco". |
| CHEMBL978 | Methacholine | 1986 US | NDA 019193 | y | y | yes | 10/31/1986 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL979 | Meprobamate | 1955 US | NDA 009698 | y | y | unclear | 04/28/1955 ORIG-1 Approval Type 5 - New Formulation or New Manufacturer | FDA class "Type 5 - New Formulation or New Manufacturer": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL98 | Vorinostat | 2006 US | NDA 021991 | y | y | yes | 10/06/2006 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL980 | Guaifenesin | 2002 US | NDA 021282 | y | y | unclear | 07/12/2002 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL981 | Fenofibric acid | 2008 US | NDA 022224 | y | y | unclear | 12/15/2008 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL982 | Nalmefene | 1995 US | NDA 020459 | y | y | yes | 04/17/1995 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL985 | Urea | 1966 US | NDA 012154 | y | y | unclear | 10/05/1966 ORIG-1 Approval Type 3 - New Dosage Form | FDA class "Type 3 - New Dosage Form": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |
| CHEMBL986 | Retinol | 1949 US | NDA 006823 | y | y | yes | 05/18/1949 ORIG-1 Approval | Page names a different salt, ester or name: "AQUASOL A VITAMIN A PALMITATE EQ 50,000 UNITS BASE/ML INJECTABLE;INJEC". |
| CHEMBL989 | Fluocinolone acetonide | 1963 US | NDA 012787 | y | y | yes | 02/15/1963 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL990 | Butenafine | 1996 US | NDA 020524 | y | y | yes | 10/18/1996 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL991 | Stavudine | 1994 US | NDA 020412 | y | y | yes | 06/24/1994 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL996 | Cefoxitin | 1978 US | NDA 050517 | y | y | yes | 10/18/1978 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL997 | Ibandronic acid | 1996 EU | EPAR bondronat | y | y | yes | Marketing authorisation issued 25/06/1996 |  |
| CHEMBL998 | Loratadine | 1993 US | NDA 019658 | y | y | yes | 04/12/1993 ORIG-1 Approval Type 1 - New Molecular Entity |  |
| CHEMBL99946 | Levomilnacipran | 2013 US | NDA 204168 | y | y | unclear | 07/25/2013 ORIG-1 Approval Type 2 - New Active Ingredient | FDA class "Type 2 - New Active Ingredient": FDA's own words say the ingredient (or a related form) was approved before. The page does not show that earlier approval. |

## What this audit did not check

- Whether each label or page is the newest one. Only that it opens and says what is quoted.
- Any page in a real browser. Drugs@FDA (browser-style request only), the FDA 1996 letter and the Purple Book page were read by script.
- The decisions behind left_out.json. The file holds no source, so only the repo's own records (DECISIONS.md, commit messages, test comments) and the Open Targets mechanisms were read. Whether Kashish did decide the 33 anaphylaxis, the 4 Addison and the R1/R6 entries is shown in a commit message or a test comment, not in a signed line.
- "Never sold on its own in the US, EU or UK" for combination_only.json. Only the linked label, and Open Targets trade names, were read. The UK was not checked.
- Whether a medicine on diagnostic.json also has a treatment use in some country. Only the linked page was read.
- Every earlier approval of every ingredient in approval_years.json. The extra look (EMA list and openFDA) matched names by script, only for the groups named in the method, and may have missed or wrongly matched an ingredient. Plasma-derived products (CBER) are not in openFDA. The build's salt-word list, and the files `fault2_unsure_removed.json` and `no_entry.md` that SOURCES.md says are kept outside the repository, were not seen.
- That the "Original" row on the Purple Book is the first licence for the product, beyond reading the row.
- Whether the EU approvals in approval_years.json (178) are in force today. The EMA status is in the notes only when it is not "Authorised".
- Whether the lines and tags (DIAGNOSTIC, "The label names ...", the first-approved line) show correctly on the pages. The code was read, not run.
- The `date` fields of all six files. The dates on left_out, diagnostic, combination_only and wider_labels match the commit days; none was compared with a source date.
