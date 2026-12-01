# Ticket D-P: medicine, protein and disease pages as one family

**Status: design proposal. Nothing here is live. Every new line of words is numbered W40 to W159 for Kashish to sign.**

- Mockups: `docs/page_design/mockup.html`. Open it with `?p=medicine`, `?p=protein`, `?p=disease`, `?p=medicine-little`, `?p=protein-little`, `?p=disease-little`, `?p=medicine-none`, `?p=protein-none`, `?p=disease-none` or `?p=snippets`. Add `&n=1` to see the word numbers, `&notes=1` to see the notes for Kashish, and `&open=1` to open the New clues box.
- Shots: `docs/page_design/*.png` (list at the end). Remake them with `node docs/page_design/shoot.js`. The same script writes `docs/page_design/words.json`, which is where the word table below comes from.
- Style: the live site's colours, type, cards, tabs, folded boxes, safety line and footer, copied from `web/index.html`. The new parts are listed in section 2.

All data is real. It was read on 1 Dec 2026 from the live site's API (`/api/clues` for pulmonary arterial hypertension, heritable PAH, glioblastoma, Leber hereditary optic neuropathy and Leigh syndrome) and from the Open Targets Platform 26.09 GraphQL API (metformin, Beraprost, sitaxentan, EGFR, SOX17, SPEM3, heterotaxy 13). Field names were checked against the live schema. The structure pictures are PDBe's own images of PDB entries 7SYD and 4A3N.

---

## 1. The four shared rules, and how the design keeps them

| Rule | How the mockups keep it |
|---|---|
| 1. One page per thing, each linking to the other two kinds | `/disease/…`, `/medicine/…`, `/protein/…`. Each kind has a glyph: disease = ringed dot, medicine = capsule, protein = hexagon. The glyph sits in the header and before every link to a page of that kind, so a reader can see where a link goes before tapping it. Every disease, medicine and protein name on every page is a link. |
| 2. Facts before clues; clues only in the browser | Each page runs: header → facts → New clues last. New clues live in one **dashed** box, always folded, with the safety line printed on its lid (seen before it opens) and the usual catch ending on every card. The server never writes that box. It is not in the page's HTML, title, description, tiles or sitemap. On the disease page the New clues tab is dashed for the same reason. |
| 3. Every fact shows its source; hand corrections apply everywhere | Every section names its source. Every page has the same "How we know" box (W50) with the data release and check dates, and a count of hand corrections on that page (W51), linking to the live Corrections page. A correction written for a medicine on one disease shows on that disease's page *and* on the medicine's page (W159). Kashish's rules carry over too: the combination-pill rule Q22 is applied on the metformin page (W60, W61). |
| 4. A page with nothing true to say is not published | Such a page still opens for a person who follows a link, says plainly that it is not listed (W122) and what little the database has, and sends `noindex`. It is also left out of the sitemap. See Q6 for where the line is drawn. |

## 2. The shared parts (the "family")

Top to bottom, the same on all three kinds:

1. Live header and pinned safety line, unchanged.
2. **Breadcrumb** (new): Moonlight › Diseases / Medicines / Proteins (W104, W40, W78) › name.
3. **Kind label** with glyph (W106 Disease, W47 Medicine, W83 Protein). This replaces today's "Disease results".
4. Name (H1), then "what it is":
   - disease: Open Targets' description, folded as today;
   - medicine: forms (live words), type (W48 plus one hand-written sentence per type, W49 and W141 to W148), and the live "First approved" line;
   - protein: full name (W84), one plain sentence (W85, W118, W149 to W154), the structure picture, then UniProt's sentence as sent, with the live credit line.
5. **How we know** box (W50, W51).
6. **Fact tiles**: four numbers that jump to their section. They are facts only, never a clue count.
7. **On this page** (W41): chips on a phone, a sticky list on the left at 1280 px.
8. Sections, facts first, New clues last.
9. Live footer.

The "plain sentences" in step 4 are not written by Gemini. They are a short hand-written list, one sentence per kind of medicine (Open Targets' `drugType`) and one per kind of protein (Open Targets' `targetClass`), signed once by Kashish. The page picks the sentence by the database's own label. With no label, it says so (W148, W154).

## 3. The medicine page (metformin)

Shots: `medicine_metformin_390_first.png`, `medicine_metformin_390_full.png`, `medicine_metformin_1280.png`.

| Section | What it shows (real metformin data) | Source |
|---|---|---|
| What it is | Forms: Metformin, Metformin Hydrochloride. Small molecule. First approved: 1995 (US), Drugs@FDA. | Open Targets; `approval_years.json` (live) |
| Where it is approved | One block per disease, one row per country. **type 2 diabetes mellitus**: United States (90 labels, no year in the record, DailyMed), Japan (record dated 2010, PMDA), European Union (only in combination pills, 12 records, shown greyed). **diabetes mellitus**, labelled as a wider group: United States, 1 label. | Open Targets approval reports for the medicine and its salt form |
| Trials | In trials for 255 diseases. Highest phase first, then most trials: polycystic ovary syndrome (Phase 3, 138 trials), obesity disorder (38), breast cancer (34), gestational diabetes (31), Insulin resistance (30), then "Show all 255 diseases". | Open Targets, ClinicalTrials.gov reports |
| Proteins it acts on | Mitochondrial complex I: one machine of 50 proteins, counted once, turned Down, with its 50 pieces folded. GPD2, turned Down, with UniProt's sentence. | Open Targets mechanisms |
| Warnings and withdrawals | US boxed warning, with the four kinds of harm the database records and a link to the label. "No withdrawal of metformin on its own is recorded." Folded: 4 combination pills recorded as withdrawn in the EU (Avandamet, Glubrava, Qtrilmet, Sitagliptin/Metformin hydrochloride Accord). | Open Targets warnings and WITHDRAWAL reports |
| New clues (folded, browser only) | Leber hereditary optic neuropathy (MT-ND1, MT-ND5, MT-ND6, Down, 75/75/74 points) and Leigh syndrome. These are the two live disease pages where Metformin is a new clue today. | Live `/api/clues` |

Two design choices to point out:
- **Years.** A regulator record's year can belong to a later strength or form. Metformin's only Japanese record is dated 2010, and it links to Japan's general list. So the page says "record dated 2010" (W59) and explains it once (W64). It never says "approved in 2010". The live "First approved" line, from the hand-checked list, stays as the one first-approval year.
- **Countries** come from who wrote the record: DailyMed or FDA → United States, EMA → European Union, PMDA → Japan. A second-hand list (TTD, ATC) is not a country. It gets the live "no regulator record" line instead, as on Beraprost.

## 4. The protein page (EGFR)

Shots: `protein_egfr_390_first.png`, `protein_egfr_390_full.png`, `protein_egfr_1280.png`.

| Section | What it shows (real EGFR data) | Source |
|---|---|---|
| What it is | Full name: epidermal growth factor receptor. Plain sentence: "EGFR is a kinase: a protein that puts a small chemical tag on other proteins, like flipping a switch." (Open Targets class "Kinase"). UniProt's own sentence, as cleaned today by `protein.py`. | Open Targets, UniProt through Open Targets |
| Its shape | A still picture of PDB 7SYD, credited "Picture: PDBe, EMBL-EBI." A **See it in 3D** button, with the line that the viewer loads from EBI only when tapped. | PDB id from Open Targets' own list (385 entries for EGFR); picture from PDBe |
| Diseases linked to it | 5,860 diseases. Strongest first, with a bar, points and the live "Linked to this disease by" words: non-small cell lung carcinoma 85, lung adenocarcinoma 77, cancer 74, head and neck squamous cell carcinoma 73, lung cancer 72, breast cancer 68. | Open Targets associations |
| Medicines that act on it | 23 approved medicines, A to Z, each with Down or Unknown (Cetuximab Sarotalocan is a "binding agent", so it shows Unknown, as decided on 12 Nov). The 49 that are approved for no disease are in a folded box. | Open Targets |
| Why this matters | W101, then the New clues box: Icotinib → EGFR → glioblastoma (69 points, Down), plus 10 more from the live glioblastoma page. | Live `/api/clues` |

The 3D viewer is drawn as a button only. When tapped, it would load the PDBe Molstar viewer from EBI (W157 while it loads, W158 if it fails). Before the tap, nothing is loaded from EBI. The still picture is a copy kept on Moonlight's own server, so the page still loads nothing from outside except Umami (decision of 16 Nov).

## 5. The disease page, revisited (pulmonary arterial hypertension)

Shots: `disease_pah_390_first.png`, `disease_pah_390_full.png`, `disease_pah_1280.png`.

The tabs, cards, folded boxes and words stay exactly as they are today. What changes:
- the shared header: breadcrumb, the kind label "Disease", the How we know box with "Hand corrections on this page: 1" (C-127, Nitric Oxide);
- fact tiles: 13 approved, 79 in trials, 4,549 proteins linked, 85 points as the strongest link;
- every medicine name links to its medicine page, and every protein chip to its protein page. Each card gets "All about ‹medicine› →" (W110);
- a new section under the tabs, "Proteins most linked to it" (W105): BMPR2 85, EIF2AK4 81, KCNK3 79, SMAD9 78, ATP13A3 75, CAV1 68, using the same rows as the protein page;
- the New clues tab is dashed and drawn only in the browser.

## 6. Little or no data

| Page | Little data (real) | No data, not listed (real) |
|---|---|---|
| Medicine | **Beraprost** (`medicine_beraprost_little_390.png`): approved for PAH with the live Japan line, and for recurrent thrombophlebitis with the live "no regulator record" line. No first-approval year (W112). 4 diseases in Phase 2 trials. No protein (W114), no warning (W115, W116), no New clues box at all (W117). | **Sitaxentan** (`medicine_sitaxentan_none_390.png`): withdrawn worldwide in 2010. By Kashish's rule it is shown nowhere, so `/medicine/sitaxentan` answers "not found" with W131 and W132, and `noindex`. See Q7. |
| Protein | **SOX17** (`protein_sox17_little_390.png`): picture (PDB 4A3N), 664 linked diseases (PAH 48 points), no medicine (W119), so no clues (W120). | **SPEM3** (`protein_spem3_none_390.png`): no UniProt sentence, no medicine, 2 links from papers only at 1 point and 0 points. Not listed (W122 to W126). |
| Disease | **Heritable PAH** (`disease_hpah_little_390.png`): 0 approved for this exact name (the live empty words), 14 in the live wider-group box, 1 in trials. A wider-group tile (W121) shows only when the main approved number is 0, so a 0 never stands alone. | **Heterotaxy, visceral, 13, autosomal** (`disease_heterotaxy13_none_390.png`): no description, no medicine, 1 protein (DAND5, 38 points). Not listed under rule B. See Q6. |

## 7. What a search engine would show

Shot: `snippets_1280.png`. The title and description are built only from facts that are on the page. They never name a clue.

| Page | Title | Description |
|---|---|---|
| Metformin | Metformin: approvals, trials and proteins \| Moonlight (53) | Metformin is approved for type 2 diabetes mellitus and 1 more disease, and in trials for 255, according to Open Targets. Not medical advice. (140) |
| EGFR | EGFR protein: linked diseases and medicines \| Moonlight (55) | Epidermal growth factor receptor. Linked to 5,860 diseases in Open Targets, most strongly non-small cell lung carcinoma. 23 approved medicines act on it. (153) |
| PAH | Pulmonary arterial hypertension: approved medicines and trials \| Moonlight (74) | 13 medicines approved for pulmonary arterial hypertension and 79 in trials, according to Open Targets and ClinicalTrials.gov. Not medical advice. (145) |

Numbers in brackets are letters. A long disease name can push the title past about 60 letters, and a search engine may cut it there. The disease name comes first, so the cut never loses it. Pages that are not listed send no description.

## 8. Questions for Kashish

Each question gives the choice the mockup makes first.

- **Q1. A third place for pictures.** CLAUDE.md says Moonlight reads facts from two machine sources only: Open Targets and the trials register. A structure picture is not a fact, but it comes from EBI (PDBe or AlphaFold), and the 3D viewer is code from EBI. Proposal: (a) a copy of the still picture is kept on Moonlight's server and credited; (b) the 3D viewer loads from EBI only after a tap, and says so first (W90). This needs your yes, because the 16 Nov decision says Umami is the only thing the page loads from outside. The licences have not been checked yet (see section 10).
- **Q2. Which picture.** Mockup: a lab-measured PDB structure when Open Targets lists one, picked by PDBe's "best structure" order (7SYD for EGFR, 4A3N for SOX17). Otherwise AlphaFold's predicted shape (W155, W156). Other choice: always AlphaFold. It shows the whole protein and exists for almost every human protein, but it is a prediction.
- **Q3. Plain sentences.** The kind-of-medicine and kind-of-protein sentences (W49, W85, W118, W141 to W154) are hand-written, picked by the database's own label, and never written by Gemini. Do you want them, or only the database's label word?
- **Q4. New clues on medicine and protein pages.** Mockup: they only **gather** what the live disease pages already call a new clue (metformin: 2, from the LHON and Leigh syndrome pages). Other choice: a rule from the medicine's side ("any linked disease at 50 points or more"). For metformin that rule gives 48 diseases, and most are named "mitochondrial complex I deficiency", while metformin turns complex I down. Gathering keeps one rule for clues everywhere.
- **Q5. One number for one link.** Open Targets gives EGFR and glioblastoma **66** points when asked from the protein's side, and **69** when asked from the disease's side, as the live glioblastoma page does. Proposal: every page shows the disease-side number, so a link has the same points everywhere. The EGFR mockup still shows the protein-side numbers, with a note.
- **Q6. Where "nothing true to say" starts.** Rule A: any fact at all keeps a page listed. Rule B (mockup, recommended): a page is listed only if it has at least one approval, trial, medicine acting on a protein, or written description (Open Targets' or UniProt's). Links alone do not count. Under B, heterotaxy 13 (one link at 38 points) and SPEM3 are not listed. Under A, heterotaxy 13 is listed.
- **Q7. Withdrawn medicines.** Mockup: no page ("Moonlight has no page for this medicine", W131), following your rule that a withdrawn medicine is not shown anywhere. Other choice: a short unlisted page that says the database records it as withdrawn.
- **Q8. Which medicines get a page.** Mockup: only medicines approved for at least one disease. The 49 EGFR medicines approved for nothing are named in a folded box with no links. On disease pages they keep their In trials cards as today.
- **Q9. Hand corrections across pages.** Proposal: a correction stays tied to its disease (decision of 17 Nov). The medicine's page shows the same red warning on that disease's row only, with W159.

## 9. Words already live (reused, not renumbered)

The safety line; the tagline; "Forms:"; "First approved: {year} ({region})"; "Talk to your doctor before changing any medicine."; the In trials description "A separate research category, not a prediction of effectiveness. Not every trial is listed."; "Being listed is not advice to join a trial. Talk to your doctor first."; Phase labels; "Down" and "Unknown" with their tooltips; "Written by UniProt, read through Open Targets. CC BY 4.0."; "Research pathway"; "Linked to this disease by:" and the six evidence names; the W2 points line on clue cards; "The data does not say which direction this disease needs."; the catch ending; "Source record"; "Tap to open"; the Approved tab words; the empty Approved words; "Approved for a wider group"; the Japan line; the "no regulator record" line; "Also called:"; "Show more"; "Source: Open Targets"; the line under the disease name; "Corrections"; the footer.

## 10. The proposed words

Numbers follow the order in which the words first appear in the mockup file: medicine page, protein page, disease page, little data, no data, snippets, and last the words no screen shows yet. `{…}` marks a part filled from data. "Shown on" says where the number tag appears in the shots.

<!-- Generated from docs/page_design/words.json (written by docs/page_design/shoot.js). -->
| No. | Words (proposed) | Shown on |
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
| W77 | Diseases linked to a protein this medicine acts on, with no approval or trial of it recorded for them. Connections worth reading about, never treatments. | Metformin |
| W78 | Proteins | EGFR |
| W79 | Its shape | EGFR |
| W80 | Diseases linked to it | EGFR |
| W81 | Medicines that act on it | EGFR |
| W82 | Why this matters | EGFR |
| W83 | Protein | EGFR |
| W84 | Full name: | EGFR |
| W85 | {symbol} is a kinase: a protein that puts a small chemical tag on other proteins, like flipping a switch. | EGFR |
| W86 | The shape of {symbol}, from structure {id} in the Protein Data Bank. | EGFR |
| W87 | A structure often shows only part of a protein. | EGFR |
| W88 | Picture: PDBe, EMBL-EBI. | EGFR |
| W89 | See it in 3D | EGFR |
| W90 | The 3D viewer loads from EBI, the European Bioinformatics Institute, only when you tap. Nothing loads before that. | EGFR |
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
| W131 | Moonlight has no page for this medicine. | Sitaxentan |
| W132 | Moonlight shows medicines that are approved for at least one disease. | Sitaxentan |
| W133 | {name}: approvals, trials and proteins | Snippets |
| W134 | {name} is approved for {disease} and {n} more disease, and in trials for {n}, according to Open Targets. Not medical advice. | Snippets |
| W135 | {symbol} protein: linked diseases and medicines | Snippets |
| W136 | {full name}. Linked to {n} diseases in Open Targets, most strongly {disease}. {n} approved medicines act on it. | Snippets |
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
| W148 | The database does not say what kind of medicine this is. | Not on a screen yet |
| W149 | {symbol} is an enzyme: a protein that speeds up one chemical change in the body. | Not on a screen yet |
| W150 | {symbol} is a receptor on the outside of cells: it catches a message and passes it inside. | Not on a screen yet |
| W151 | {symbol} is an ion channel: a gate in the cell's skin that lets charged particles in or out. | Not on a screen yet |
| W152 | {symbol} is a transporter: a protein that carries things in or out of cells. | Not on a screen yet |
| W153 | {symbol} is a nuclear receptor: a protein that catches a message inside the cell and switches genes on or off. | Not on a screen yet |
| W154 | {symbol} is a protein. The database does not say what kind. | Not on a screen yet |
| W155 | A computer prediction of the shape of {symbol}, from the AlphaFold database. It was not measured in a lab. | Not on a screen yet |
| W156 | Picture: AlphaFold DB, EMBL-EBI. | Not on a screen yet |
| W157 | Loading the 3D viewer from EBI… | Not on a screen yet |
| W158 | The 3D viewer could not load. The picture above still shows the shape. | Not on a screen yet |
| W159 | This medicine has a hand correction on the {disease} page. It is shown here too. | Not on a screen yet |

## 11. What was not checked

- The licence terms for showing PDBe pictures on another site, and for loading the PDBe Molstar viewer, have not been read. AlphaFold DB is CC BY 4.0, but that was not checked for this ticket.
- The metformin trial counts are Open Targets' trial reports grouped by disease, not the trials register. The register is approved but not built yet. Some trials are counted under more than one disease.
- The rule "machine of 50 proteins, counted once" uses Open Targets' single mechanism row for complex I. It was not compared with how `rank.py` groups machine pieces.
- Mobile shots were taken in Chromium at 390 px. No real phone and no screen reader were used.
- No code, test or live page changed. Nothing here is built.

## Shots

| File | What |
|---|---|
| `medicine_metformin_390_first.png` | Medicine, first phone screen |
| `medicine_metformin_390_full.png` | Medicine, whole page, numbers and notes on, clues opened |
| `medicine_metformin_1280.png` | Medicine at 1280 px |
| `medicine_beraprost_little_390.png` | Medicine, little data |
| `medicine_sitaxentan_none_390.png` | Medicine, no page |
| `protein_egfr_390_first.png`, `protein_egfr_390_full.png`, `protein_egfr_1280.png` | Protein |
| `protein_sox17_little_390.png`, `protein_spem3_none_390.png` | Protein, little and no data |
| `disease_pah_390_first.png`, `disease_pah_390_full.png`, `disease_pah_1280.png` | Disease |
| `disease_hpah_little_390.png`, `disease_heterotaxy13_none_390.png` | Disease, little and no data |
| `snippets_1280.png` | Search result previews |
