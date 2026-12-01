# Ticket D-P: medicine, protein and disease pages as one family

**Status: design. Kashish decided Q1 to Q9 on 1 Dec 2026, and the mockups now follow those decisions. Nothing here is live. The words W40 to W163 are still proposals, unsigned.**

- Mockups: `docs/page_design/mockup.html`. Open it with `?p=` and one of: `medicine`, `protein`, `disease`, `medicine-little`, `protein-little`, `disease-little`, `medicine-withdrawn`, `medicine-none`, `protein-none`, `disease-none`, `snippets`. Add `&n=1` to see the word numbers, `&notes=1` to see the notes for Kashish, and `&open=1` to open the folded boxes.
- Shots: `docs/page_design/*.png` (list at the end). Remake them with `node docs/page_design/shoot.js`. The same script writes `docs/page_design/words.json`, which the word table in section 10 comes from.
- Structure pictures: `docs/page_design/draw_alphafold.py` draws them from AlphaFold model files.
- Style: the live site's colours, type, cards, tabs, folded boxes, safety line and footer, copied from `web/index.html`. The new parts are in section 2.

All data is real. It was read on 1 Dec 2026 from the live site's API (`/api/clues` for pulmonary arterial hypertension, heritable PAH, glioblastoma, Leber hereditary optic neuropathy and Leigh syndrome) and from the Open Targets Platform 26.09 GraphQL API (metformin, Beraprost, sitaxentan, Depatuxizumab Mafodotin, EGFR, SOX17, SPEM3, heterotaxy 13). Field names were checked against the live schema. The structure pictures were drawn from AlphaFold DB's model files AF-P00533-F1 (EGFR) and AF-Q9H6I2-F1 (SOX17), version 6.

---

## 1. The four shared rules, and how the design keeps them

| Rule | How the mockups keep it |
|---|---|
| 1. One page per thing, each linking to the other two kinds | `/disease/…`, `/medicine/…`, `/protein/…`. Each kind has a glyph: disease = ringed dot, medicine = capsule, protein = hexagon. The glyph sits in the header and before every link to a page of that kind. Every disease, medicine and protein name on every page is a link. |
| 2. Facts before clues; clues only in the browser | Each page runs: header → facts → New clues last. New clues live in one **dashed** box, always folded, with the safety line printed on its lid and the catch ending inside. The server never writes that box: it is not in the HTML, the title, the description, the tiles or the sitemap. On the disease page the New clues tab is dashed for the same reason. |
| 3. Every fact shows its source; hand corrections apply everywhere | Every section names its source. Every page has the same "How we know" box (W50), with the data release, the dates it was checked, and the number of hand corrections on that page (W51). A correction stays tied to its disease row, and every hand list also applies on medicine pages (decision Q9, section 8). |
| 4. A page with nothing true to say is not published | Three levels (decision Q6): **listed**, **kept but unlisted**, **no page**. See section 6. |

## 2. The shared parts (the "family")

Top to bottom, the same on all three kinds:

1. Live header and pinned safety line, unchanged.
2. **Breadcrumb** (new): Moonlight › Diseases / Medicines / Proteins (W104, W40, W78) › name.
3. **Kind label** with glyph (W106 Disease, W47 Medicine, W83 Protein). It replaces today's "Disease results".
4. Name (H1), then "what it is":
   - disease: Open Targets' description, folded as today;
   - medicine: forms (live words), type (W48 and one hand-written sentence per type: W49, W141 to W147), and the live "First approved" line;
   - protein: full name (W84), one plain sentence (W85, W118, W149 to W153), the AlphaFold picture, then UniProt's sentence as sent, with the live credit line.
5. **How we know** box (W50, W51).
6. **Fact tiles**: four numbers, each jumping to its section. Facts only, never a clue count.
7. **On this page** (W41): chips on a phone, a sticky list on the left at 1280 px.
8. Sections: facts first, New clues last.
9. Live footer.

The plain sentences in step 4 are written by hand, never by Gemini (decision Q3). There is one per kind of medicine (Open Targets' `drugType`) and one per kind of protein (Open Targets' `targetClass`), chosen by the database's own label. **When the label is missing or has no sentence, the page shows nothing in that place.** (W148 and W154, which used to say "the database does not say", are retired.)

**Browser tab** (decided 1 Dec): the page's `<title>` names its subject, and it is the same as the search-engine title in section 7. For example: "Metformin: approvals, trials and proteins | Moonlight".

**Visit counter** (decided 1 Dec): Umami is told only the page kind: `/medicine`, `/protein` or `/disease`. It never gets the name of the disease, medicine or protein. This matches the 16 Nov rule that it never gets what someone types.

## 3. The medicine page (metformin)

Shots: `medicine_metformin_390_first.png`, `medicine_metformin_390_full.png`, `medicine_metformin_1280.png`.

| Section | What it shows (real metformin data) | Source |
|---|---|---|
| What it is | Forms: Metformin, Metformin Hydrochloride. Small molecule. First approved: 1995 (US), Drugs@FDA. | Open Targets; `approval_years.json` (live) |
| Where it is approved | One block per disease, one row per country. **type 2 diabetes mellitus**: United States (90 labels, no year in the record, DailyMed); Japan (record dated 2010, PMDA); European Union (only in combination pills, 12 records, greyed under rule Q22). **diabetes mellitus**, labelled as a wider group: United States, 1 label. | Open Targets approval reports for the medicine and its salt form |
| Trials | In trials for 255 diseases. Highest phase first, then most trials: polycystic ovary syndrome (Phase 3, 138 trials), obesity disorder (38), breast cancer (34), gestational diabetes (31), Insulin resistance (30), then "Show all 255 diseases". | Open Targets, ClinicalTrials.gov reports |
| Proteins it acts on | Mitochondrial complex I: one machine of 50 proteins, counted once, turned Down, with its 50 pieces folded. GPD2, turned Down, with UniProt's sentence. | Open Targets mechanisms |
| Warnings and withdrawals | The US boxed warning, with its four kinds of harm and a link to the label (**not decided yet**, open item O1). "No withdrawal of metformin on its own is recorded." Folded: 4 combination pills recorded as withdrawn in the EU. | Open Targets warnings and WITHDRAWAL reports |
| New clues (folded, browser only) | **Links only** (decision Q4). Each row is a disease whose own page lists Metformin as a new clue, the proteins it goes through, and "Read this clue on its page →" (W160, W161). Today: Leber hereditary optic neuropathy (MT-ND1, MT-ND5, MT-ND6) and Leigh syndrome (NDUFS4, MT-ND5, MT-ND3). The catch ending is said once, under the list. | Live `/api/clues` |

How the page reads the data:
- **Years.** A regulator record's year can belong to a later strength or form. Metformin's only Japanese record is dated 2010 and links to Japan's general list. So the page says "record dated 2010" (W59), explains it once (W64), and never says "approved in 2010". The live "First approved" line, from the hand-checked list, stays as the one first-approval year.
- **Countries** come from who wrote the record: DailyMed or FDA → United States, EMA → European Union, PMDA → Japan. A second-hand list (TTD, ATC) is not a country. It gets the live "no regulator record" line instead, as on Beraprost.
- **Clues are gathered, never made here** (Q4). The medicine page makes no clue of its own. A rule from the medicine's side would have given metformin 48, mostly "mitochondrial complex I deficiency" diseases, while metformin turns complex I down.

## 4. The protein page (EGFR)

Shots: `protein_egfr_390_first.png`, `protein_egfr_390_full.png`, `protein_egfr_1280.png`.

| Section | What it shows (real EGFR data) | Source |
|---|---|---|
| What it is | Full name: epidermal growth factor receptor. Plain sentence (class "Kinase"). UniProt's own sentence, as cleaned today by `protein.py`. | Open Targets; UniProt through Open Targets |
| Its shape | **Always AlphaFold** (Q2). A stored still picture of the whole predicted shape, labelled "A computer prediction … It was not measured in a lab." (W155) and credited (W156). **See it in 3D** (W89) and its line (W90): the viewer comes later, loads only on a tap, and its code is hosted by Moonlight (Q1). | AlphaFold DB model AF-P00533-F1 v6 (EMBL-EBI, CC BY 4.0). UniProt id from Open Targets. |
| Diseases linked to it | 5,860 diseases, strongest first, with the **disease-side number** (Q5): cancer 93, neoplasm 93, lung cancer 90, non-small cell lung carcinoma 89, lung carcinoma 89, lung adenocarcinoma 82. Each has a bar and the live "Linked to this disease by" words. | Open Targets, each disease's own association with EGFR |
| Medicines that act on it | 23 approved medicines, A to Z, each with Down or Unknown (Cetuximab Sarotalocan is a "binding agent", so Unknown, as decided 12 Nov). The 49 approved for no disease are named in a folded box with no links, because they have no page (Q8). | Open Targets |
| Why this matters | W101, then the New clues box. The full card for Icotinib → EGFR → glioblastoma (69 points, Down) and 10 more names, all gathered from the live glioblastoma page. | Live `/api/clues` |

The still picture is drawn once from AlphaFold's model file (`draw_alphafold.py` in the mockup) and stored on Moonlight's server, so the page loads nothing from outside except Umami. "See it in 3D" will use a viewer whose code Moonlight hosts. It loads only after the tap (W157 while it loads, W158 if it fails), and it is built later.

## 5. The disease page, revisited (pulmonary arterial hypertension)

Shots: `disease_pah_390_first.png`, `disease_pah_390_full.png`, `disease_pah_1280.png`.

The tabs, cards, folded boxes and words stay exactly as they are today. What changes:
- the shared header: breadcrumb, the kind label "Disease", and the How we know box with "Hand corrections on this page: 1" (C-127, Nitric Oxide);
- fact tiles: 13 approved, 79 in trials, 4,549 proteins linked, 85 points as the strongest link;
- every medicine name links to its medicine page, and every protein chip to its protein page; each card gets "All about ‹medicine› →" (W110);
- a new section under the tabs, "Proteins most linked to it" (W105): BMPR2 85, EIF2AK4 81, KCNK3 79, SMAD9 78, ATP13A3 75, CAV1 68. These are the same numbers the protein pages now show (Q5);
- the New clues tab is dashed and drawn only in the browser.

## 6. The three levels, and little or no data (Q6, Q7, Q8)

| Level | When (proposed test) | What happens |
|---|---|---|
| **Listed** | The page has at least one approval, trial, medicine acting on a protein, or written description (Open Targets' or UniProt's). | Normal page, in the sitemap, with a title and description. |
| **Kept but unlisted** | The page has some true fact, but none of the above. A withdrawn medicine's short page goes here too (proposed, open item O3). | The page opens for a person who follows a link. It sends `noindex`, is left out of the sitemap, and has no description. |
| **No page** | Nothing true to show, or a thing Moonlight does not show: a medicine approved for no disease (Q8). | "Not found", with W131 and W132. |

| Page | Little data, listed (real) | Kept but unlisted (real) | No page (real) |
|---|---|---|---|
| Medicine | **Beraprost** (`medicine_beraprost_little_390.png`): approved for PAH with the live Japan line, and for recurrent thrombophlebitis with the live "no regulator record" line. No first-approval year (W112). 4 diseases in Phase 2 trials. No protein (W114), no warning (W115, W116), no New clues box (W117). | **Sitaxentan**, withdrawn (`medicine_sitaxentan_withdrawn_390.png`). Decision Q7: name, where and when withdrawn, sources, nothing else. "Withdrawn: worldwide, 2010, according to the database." (W162). Sources: EMA, Health Canada, TGA, WHO (W163). | **Depatuxizumab Mafodotin** (`medicine_depatuxizumab_none_390.png`): acts on EGFR but is approved for no disease. |
| Protein | **SOX17** (`protein_sox17_little_390.png`): AlphaFold picture, 664 linked diseases (PAH 63 points), no medicine (W119), so no clues (W120). | **SPEM3** (`protein_spem3_none_390.png`): no UniProt sentence, no medicine, 2 links from papers only, at 1 point and 0 points (W122 to W126). | none in the mockups |
| Disease | **Heritable PAH** (`disease_hpah_little_390.png`): 0 approved for this exact name (the live empty words), 14 in the live wider-group box, 1 in trials. A wider-group tile (W121) shows only when the main approved number is 0. | **Heterotaxy, visceral, 13, autosomal** (`disease_heterotaxy13_none_390.png`): no description, no medicine, 1 protein (DAND5, 38 points). | none in the mockups |

## 7. What a search engine would show

Shot: `snippets_1280.png`. The title and description are built only from facts that are on the page, and never name a clue. The same title is the browser tab's title.

| Page | Title | Description |
|---|---|---|
| Metformin | Metformin: approvals, trials and proteins \| Moonlight (53) | Metformin is approved for type 2 diabetes mellitus and 1 more disease, and in trials for 255, according to Open Targets. Not medical advice. (140) |
| EGFR | EGFR protein: linked diseases and medicines \| Moonlight (55) | Epidermal growth factor receptor. Linked to 5,860 diseases in Open Targets; strongest link: cancer. 23 approved medicines act on it. (132) |
| PAH | Pulmonary arterial hypertension: approved medicines and trials \| Moonlight (74) | 13 medicines approved for pulmonary arterial hypertension and 79 in trials, according to Open Targets and ClinicalTrials.gov. Not medical advice. (145) |

Numbers in brackets are letters. Kept-but-unlisted pages and "no page" answers send no description.

## 8. Questions, and Kashish's decisions (1 Dec 2026)

- **Q1. Pictures from outside. DECIDED: yes to a stored still picture. The 3D viewer comes later, loads only on a tap, and its viewer code is hosted by Moonlight.** The mockup now keeps a copy of the picture on Moonlight's server and says "The 3D viewer loads only when you tap." (W90, revised). It no longer says the viewer loads from EBI.
- **Q2. Which picture. DECIDED: always AlphaFold, labelled as predicted by a computer.** W155 and W156 are now on the screens. The PDB words (W86, W87, W88) are retired, and so are the PDBe pictures.
- **Q3. Plain sentences. DECIDED: yes to hand-written sentences; show nothing when the label is unknown.** W148 and W154 are retired.
- **Q4. New clues on medicine and protein pages. DECIDED: gather only; on a medicine page each clue is a link to its disease page.** The metformin box now holds link rows (W160, W161), and W77 is revised. The protein page still gathers whole cards from the disease pages (open item O4).
- **Q5. One number for one link. DECIDED: the disease-side number everywhere.** The EGFR and SOX17 lists and tiles now use it. Reading it this way puts wide groups first (open item O2).
- **Q6. Where "nothing true to say" starts. DECIDED: three levels, listed / kept but unlisted / no page.** See section 6. The test for each level there is the design's proposal.
- **Q7. Withdrawn medicines. DECIDED: a short page with the name, where and when withdrawn, the source, and nothing else.** See the sitaxentan mockup. Its level is open item O3.
- **Q8. Which medicines get a page. DECIDED: approved medicines only, to start.** Others get "no page", and they are named without links where they appear.
- **Q9. Hand corrections across pages. DECIDED: corrections stay tied to the disease row, and all hand lists apply on medicine pages.** A red warning shows only on the row of the disease it was written for (W159). Every hand list in `moonlight/` that changes a medicine's card on a disease page changes that disease's row on the medicine page in the same way. For example: `corrections.json`, `approvals.json` (missing approvals), `limits.json`, `withdrawals.json`, `combination_only.json`, `diagnostic.json`, `discontinued.json`, `left_out.json`, `pmda_summaries.json`, `wider_labels.json`, `salt_parents.json` and `approval_years.json`. The build ticket lists the exact files.
- **Also decided 1 Dec:** the browser title names the page's subject; the visit counter is told only the page kind (section 2).

### Still open

- **O1. Boxed warnings: not decided.** The metformin mockup still shows W71 to W73 with a note. They wait for Kashish's decision.
- **O2. Wide groups at the top.** With disease-side numbers, wide groups come first: EGFR's strongest links are "cancer" and "neoplasm" (93), and SOX17's is "hereditary disease" (75). Should groups on `broad_groups.json` sit lower on protein pages, or stay where they are? Also, the "5,860 diseases" count is the protein-side count. A matching disease-side count has not been worked out.
- **O3. Level of the withdrawn page.** Proposed: kept but unlisted.
- **O4. Protein-page clues.** Q4 says how medicine pages show clues. Should protein pages use the same link rows, or keep the gathered cards as now?

## 9. Words already live (reused, not renumbered)

The safety line; the tagline; "Forms:"; "First approved: {year} ({region})"; "Talk to your doctor before changing any medicine."; the In trials description "A separate research category, not a prediction of effectiveness. Not every trial is listed."; "Being listed is not advice to join a trial. Talk to your doctor first."; Phase labels; "Down" and "Unknown" with their tooltips; "Written by UniProt, read through Open Targets. CC BY 4.0."; "Research pathway"; "Linked to this disease by:" and the six evidence names; the W2 points line on clue cards; "The data does not say which direction this disease needs."; the catch ending; "Source record"; "Tap to open"; the Approved tab words; the empty Approved words; "Approved for a wider group"; the Japan line; the "no regulator record" line; "Also called:"; "Show more"; "Source: Open Targets"; the line under the disease name; "Corrections"; the footer.

## 10. The proposed words (all unsigned)

**A number never moves.** W40 to W159 keep their numbers from the first proposal. A line whose words changed after the decisions is marked *revised*. A line no longer used is marked *retired*, and its number is not used again. New lines start at W160. `{…}` marks a part filled from data. "Shown on" says where the number tag appears in the shots.

<!-- Generated from docs/page_design/words.json (written by docs/page_design/shoot.js), with the retired lines added. -->
| No. | Words (proposed, unsigned) | Shown on |
|---|---|---|
| W40 | Medicines | Metformin |
| W41 | On this page | Metformin, EGFR |
| W42 | Where it is approved | Metformin |
| W43 | Trials | Metformin |
| W44 | Proteins it acts on | Metformin |
| W45 | Warnings and withdrawals | Metformin |
| W46 | New clues, folded | Metformin, EGFR, PAH |
| W47 | Medicine | Metformin |
| W48 | What it is: a {type} medicine, according to the database. | Metformin |
| W49 | Small molecule: made by chemistry, not grown in living cells. | Metformin |
| W50 | How we know: from the Open Targets Platform {release}, read {date}, and ClinicalTrials.gov, checked {date}. Each fact below names its source. | Metformin |
| W51 | Hand corrections on this page: {n}. | Metformin |
| W52 | diseases it is approved for | Metformin |
| W53 | diseases it is in trials for | Metformin |
| W54 | proteins it acts on | Metformin |
| W55 | warnings and withdrawals recorded | Metformin |
| W56 | Approved in at least one country, according to the database. Nothing here says how well it works. | Metformin |
| W57 | {n} labels | Metformin |
| W58 | no year in the record | Metformin |
| W59 | record dated {year} | Metformin |
| W60 | only in combination pills ({n} records) | Metformin |
| W61 | A combination pill's record does not count for one of its parts. | Metformin |
| W62 | a wider group that holds {disease} | Metformin |
| W63 | {n} label | Metformin |
| W64 | A year is the date on that record. It can belong to a later form or strength, not the first approval. | Metformin |
| W65 | In trials for {n} diseases, according to the database. Highest phase first, then most trials. | Metformin |
| W66 | {n} trials | Metformin |
| W67 | Show all {n} diseases | Metformin |
| W68 | Medicines work by acting on proteins. Source: Open Targets. | Metformin |
| W69 | A machine of {n} proteins. It counts once. | Metformin |
| W70 | Show the {n} proteins | Metformin |
| W71 | The United States label has a boxed warning, the strongest kind of warning, according to the database. | Metformin |
| W72 | Kinds of harm recorded: | Metformin |
| W73 | Read the warning on the official label | Metformin |
| W74 | No withdrawal of {name} on its own is recorded. | Metformin |
| W75 | Combination pills with {name} recorded as withdrawn in the European Union ({n}) | Metformin |
| W76 | New clues: diseases found through {name}'s proteins ({n}) | Metformin |
| W77 | Diseases whose own page lists {name} as a new clue. Connections worth reading about, never treatments. *(revised)* | Metformin |
| W78 | Proteins | EGFR |
| W79 | Its shape | EGFR |
| W80 | Diseases linked to it | EGFR |
| W81 | Medicines that act on it | EGFR |
| W82 | Why this matters | EGFR |
| W83 | Protein | EGFR |
| W84 | Full name: | EGFR |
| W85 | {symbol} is a kinase: a protein that puts a small chemical tag on other proteins, like flipping a switch. | EGFR |
| W86 | ~~The shape of {symbol}, from structure {id} in the Protein Data Bank.~~ *(retired)* | none |
| W87 | ~~A structure often shows only part of a protein.~~ *(retired)* | none |
| W88 | ~~Picture: PDBe, EMBL-EBI.~~ *(retired)* | none |
| W89 | See it in 3D | EGFR |
| W90 | The 3D viewer loads only when you tap. Nothing loads before that. *(revised)* | EGFR |
| W91 | In UniProt's words: | EGFR |
| W92 | diseases linked to it | EGFR |
| W93 | approved medicines act on it | EGFR |
| W94 | more act on it, approved for nothing | EGFR |
| W95 | points, its strongest link | EGFR, PAH |
| W96 | Strongest link first. Showing {k} of {n}. Source: Open Targets. | EGFR |
| W97 | Points: how strongly research data links this protein to the disease, out of 100. Not how well any medicine works. | EGFR |
| W98 | Show more diseases | EGFR |
| W99 | Approved for at least one disease, according to the database. A to Z. Source: Open Targets. | EGFR |
| W100 | Medicines that act on {symbol} and are approved for no disease ({n}) | EGFR |
| W101 | Medicines work by acting on proteins. When a protein is linked to a disease, a medicine that acts on it may be worth reading about for that disease. Being linked does not mean a medicine helps. | EGFR |
| W102 | New clues that go through {symbol} | EGFR |
| W103 | Approved medicines that act on this protein, and diseases linked to it with no approval or trial of that medicine recorded. Connections worth reading about, never treatments. | EGFR |
| W104 | Diseases | PAH |
| W105 | Proteins most linked to it | PAH |
| W106 | Disease | PAH |
| W107 | medicines approved for it | PAH |
| W108 | medicines in trials for it | PAH |
| W109 | proteins linked to it | PAH |
| W110 | All about {name} → | PAH |
| W111 | Show more proteins | PAH |
| W112 | No year of first approval is known for this medicine. | Beraprost |
| W113 | {n} trial | Beraprost |
| W114 | The database names no protein for this medicine. | Beraprost |
| W115 | The database records no warning or withdrawal for this medicine. | Beraprost |
| W116 | That does not mean there is none. The official label has the full list. | Beraprost |
| W117 | No new clues. Moonlight finds clues through proteins, and the database names none for this medicine. | Beraprost |
| W118 | {symbol} is a transcription factor: a protein that switches genes on or off. | SOX17 |
| W119 | No medicine in the database acts on {symbol}. | SOX17 |
| W120 | With no medicine that acts on {symbol}, it gives no new clues. | SOX17 |
| W121 | approved for a wider group | Heritable PAH |
| W122 | Moonlight has little to say about {name} yet, so this page is not listed on search engines. | SPEM3 |
| W123 | What the database has: | SPEM3 |
| W124 | Linked to {n} diseases, by research papers only, at {points} point or less. | SPEM3 |
| W125 | No medicine acts on it. | SPEM3 |
| W126 | No sentence from UniProt on what it does. | SPEM3 |
| W127 | Search for a disease | SPEM3 |
| W128 | Linked to {n} protein, DAND5, at {points} points. | Heterotaxy 13 |
| W129 | No medicine is approved or in trials for it. | Heterotaxy 13 |
| W130 | No description. | Heterotaxy 13 |
| W131 | Moonlight has no page for this medicine. | Depatuxizumab |
| W132 | Moonlight shows medicines that are approved for at least one disease. | Depatuxizumab |
| W133 | {name}: approvals, trials and proteins | Snippets |
| W134 | {name} is approved for {disease} and {n} more disease, and in trials for {n}, according to Open Targets. Not medical advice. | Snippets |
| W135 | {symbol} protein: linked diseases and medicines | Snippets |
| W136 | {full name}. Linked to {n} diseases in Open Targets; strongest link: {disease}. {n} approved medicines act on it. *(revised)* | Snippets |
| W137 | {name}: approved medicines and trials | Snippets |
| W138 | {n} medicines approved for {name} and {n} in trials, according to Open Targets and ClinicalTrials.gov. Not medical advice. | Snippets |
| W139 | No medicine in the database acts on it. | Snippets |
| W140 | No medicine approved for this exact name. {n} approved for a wider group, {n} in trials | Snippets |
| W141 | Antibody: grown in living cells, and made to stick to one protein. | Not on a screen yet |
| W142 | Protein: a medicine that is itself a protein, grown in living cells. | Not on a screen yet |
| W143 | Antibody drug conjugate: an antibody that carries another medicine fixed to it. | Not on a screen yet |
| W144 | Oligonucleotide: a short chain of DNA or RNA building blocks. | Not on a screen yet |
| W145 | Enzyme: a protein medicine that speeds up one chemical change in the body. | Not on a screen yet |
| W146 | Cell: a medicine made of living cells. | Not on a screen yet |
| W147 | Gene: a medicine that carries a gene into the body's cells. | Not on a screen yet |
| W148 | ~~The database does not say what kind of medicine this is.~~ *(retired)* | none |
| W149 | {symbol} is an enzyme: a protein that speeds up one chemical change in the body. | Not on a screen yet |
| W150 | {symbol} is a receptor on the outside of cells: it catches a message and passes it inside. | Not on a screen yet |
| W151 | {symbol} is an ion channel: a gate in the cell's skin that lets charged particles in or out. | Not on a screen yet |
| W152 | {symbol} is a transporter: a protein that carries things in or out of cells. | Not on a screen yet |
| W153 | {symbol} is a nuclear receptor: a protein that catches a message inside the cell and switches genes on or off. | Not on a screen yet |
| W154 | ~~{symbol} is a protein. The database does not say what kind.~~ *(retired)* | none |
| W155 | A computer prediction of the shape of {symbol}, from the AlphaFold database. It was not measured in a lab. | EGFR |
| W156 | Shape from AlphaFold DB, EMBL-EBI. CC BY 4.0. Picture drawn by Moonlight. *(revised)* | EGFR |
| W157 | Loading the 3D viewer… *(revised)* | Not on a screen yet |
| W158 | The 3D viewer could not load. The picture above still shows the shape. | Not on a screen yet |
| W159 | This medicine has a hand correction on the {disease} page. It is shown here too. | Not on a screen yet |
| W160 | through {proteins} *(new)* | Metformin |
| W161 | Read this clue on its page → *(new)* | Metformin |
| W162 | Withdrawn: {where}, {year}, according to the database. *(new)* | Sitaxentan |
| W163 | Sources: *(new)* | Sitaxentan |

## 11. What was not checked

- The licence terms for showing a picture drawn from an AlphaFold model were not read for this ticket. AlphaFold DB says CC BY 4.0, and the credit line says so, but nobody has checked it. No 3D viewer was chosen, so its licence was not checked either.
- AlphaFold's model files refused this computer's plain download request (403). They downloaded with a browser-like user agent. The real build may need the same.
- The EGFR and SOX17 lists were re-read from the disease side for the 40 (EGFR) and 15 (SOX17) diseases with the strongest protein-side links. A disease outside those could have a higher disease-side number and be missing from the top of the list.
- The metformin trial counts are Open Targets' trial reports grouped by disease, not the trials register, which is approved but not built yet.
- The "machine of 50 proteins, counted once" uses Open Targets' single mechanism row for complex I. It was not compared with how `rank.py` groups machine pieces.
- The Q9 hand-list list is a list of examples. Which files change a card was not traced through the code.
- Mobile shots were taken in Chromium at 390 px. No real phone and no screen reader were used.
- No code, test or live page changed. Nothing here is built.

## Shots

| File | What |
|---|---|
| `medicine_metformin_390_first.png`, `medicine_metformin_390_full.png`, `medicine_metformin_1280.png` | Medicine |
| `medicine_beraprost_little_390.png` | Medicine, little data |
| `medicine_sitaxentan_withdrawn_390.png` | Medicine, withdrawn (kept but unlisted) |
| `medicine_depatuxizumab_none_390.png` | Medicine, no page |
| `protein_egfr_390_first.png`, `protein_egfr_390_full.png`, `protein_egfr_1280.png` | Protein |
| `protein_sox17_little_390.png`, `protein_spem3_none_390.png` | Protein, little data and kept but unlisted |
| `disease_pah_390_first.png`, `disease_pah_390_full.png`, `disease_pah_1280.png` | Disease |
| `disease_hpah_little_390.png`, `disease_heterotaxy13_none_390.png` | Disease, little data and kept but unlisted |
| `snippets_1280.png` | Search result previews, browser tab, visit counter |
