# WRONG_WAY_CLUES: new clues that turn a protein down when the disease may need it working (study only, ticket 3.52)

Study only. No code, test, fixture or hand list was changed. Base: `main` at `c993b73`. Open Targets Platform data release 26.09, read live on 1 Dec 2026. Everything below is "what the data fields say", never advice about a medicine.

---

## Plain summary (for Kashish)

**What we found.** The metformin clue **is** on both pages (Leber hereditary optic neuropathy and Leigh syndrome). On both, it is the only new clue. It turns 7 proteins (Leber) or 13 proteins (Leigh) **down**. All of them are pieces of one machine, mitochondrial complex I. Neither card has the "opposite way" line, and neither sits in the folded opposite-way box.

**Why the old check misses it.** The "opposite way" check is like looking at the arrows painted on the road by the medicines already approved for this disease, then warning about anything that drives against them. On the Leigh page there are **no** approved medicines, so there are no arrows. On the Leber page there is one approved medicine (idebenone), but the data links it to no protein, so it paints no arrow either. No arrows, no warning.

**Does Open Targets know which way the disease needs a protein?** Partly. There are evidence fields called `directionOnTarget` (`LoF` = loss of function, or `GoF` = gain of function) and `directionOnTrait` (`risk` or `protect`). A row that says `LoF` + `risk` means: the database records a change that makes the protein work less, and that change is linked to the disease. For Leigh, 8 of metformin's 13 proteins have such rows. For Leber, only 2 of its 7 do (MT-ND5 and NDUFS2). The rest are recorded with no direction. So the data is a helpful hint, but **it has big holes**: only about 1 in 20 of the protein-and-disease pairs we looked at has a `LoF` + `risk` row.

**How many clues would be flagged?** In 50 disease pages (20 rare genetic), **106 of 3,287 new clues** (3.2%) would be flagged by the strict rule. They are on 15 of the 50 pages: 55 clues on 8 of the 20 rare genetic diseases, 51 clues on 7 of the 30 other diseases. Two pages (Dravet syndrome and epilepsy) hold 70 of the 106. If the rule also counted mouse knock-out data it would flag 663 clues, which is far too many, so we recommend not doing that.

**What the card could do.** Three options are in section 4, each with its words. Our pick: **Option 2** (a folded box, like the opposite-way box) for the automatic cases, and **Option 3** (the hand list, `left_out.json`) as a quick stop-gap for the two metformin cards. Nothing is built.

### Short list for Kashish

1. Do you want a rule for clues that turn a protein down where the database records a loss-of-function link? (Rule A in section 3 is the strict one.)
2. Pick an option from section 4: new line, folded box, hand list, or a mix. The words in each are only proposals. Safety words need your yes.
3. Today's card ending says "Nobody knows from our information if the disease needs these proteins turned up or down" (explain.py:59). On a flagged card that sentence would sit beside a line that says the database does record something. Do you want a different ending for flagged cards?
4. The `LoF` data cannot tell a rare variant from the main story. Example: EGFR on the lung cancer page is flagged by one EVA frameshift row (6 clues). Do you want a stricter rule (2 or more rows or 2 or more sources: 81 clues instead of 106)?
5. Should the hand list take the two metformin clues now (one hand check each)? The rule is that only a hand check may remove a card (engine.py:2497).
6. Gemini was not reachable in this session (403), so the explanation text below is the app's own template. Please ask for a real Gemini run if its wording matters for the decision.

---

## 1. What the two metformin cards show today

How this was run: the app's own code, live. `fastapi.testclient.TestClient(moonlight.api.app)` calling `GET /api/search`, `GET /api/clues?disease_id=...` and `GET /api/explain?disease_id=...&clue_id=CHEMBL1431` (api.py:1057, api.py:1114, api.py:1310), with Open Targets answers read live (data version 26.09), Firestore cache off.

| | Leber hereditary optic neuropathy (`MONDO_0010788`) | Leigh syndrome (`MONDO_0009723`) |
|---|---|---|
| Metformin on the page? | Yes. New clues tab, `CHEMBL1431`, 1 of 1 new clues | Yes. New clues tab, `CHEMBL1431`, 1 of 1 new clues |
| Forms shown | Metformin, Metformin Hydrochloride | same |
| Proteins and direction (points out of 100) | MT-ND1 75, MT-ND5 75, MT-ND6 74, MT-ND4 73, MT-ND2 69, MT-ND4L 67, NDUFS2 44. All **down** | NDUFS4 77, MT-ND5 76, MT-ND3 76, MT-ND6 73, NDUFAF2 73, NDUFS8 71, MT-ND2 69, NDUFS7 69, NDUFA10 67, MT-ND4 66, NDUFS3 64, MT-ND1 64, NDUFV1 64. All **down** |
| Machines | All 7 are one machine (`machine: 1`), counted once. Strongest link 75 | All 13 are one machine (`machine: 1`), counted once. Strongest link 77 |
| Reports / trial phase | 10,213 reports; no trial phase | 18,967 reports; no trial phase |
| Source link on the card | EMA page for Avandamet (a combination pill) | EMA page for Qtrilmet (a combination pill) |
| "Opposite way" line on a protein? | **No.** No protein carries `opposite_way` | **No.** |
| In the folded opposite-way box? | **No.** The answer has no `opposite_way_box` key | **No.** |
| Left out by hand? | No. No `left_out.json` entry for this disease | No. |
| Why no opposite-way line | `one_way_proteins(found.approved, wrong)` is empty (engine.py:2531, api.py:1157). The Approved tab holds one medicine, idebenone (`CHEMBL252556`), and it has no linked protein in the top 25 (`clue is None`), so no protein is "one-way" | The Approved tab is empty, so `one_way` is empty |
| Direction note on the card | "The data does not say which direction this disease needs." (web/index.html:698 and :874) | same |
| Card ending | "But there is a catch. Nobody knows from our information if the disease needs these proteins turned up or down. So this is a clue to read about. Never start, stop or change any medicine without a doctor." (explain.py:59 ENDING_MANY) | same |

Where the logic lives: `opposite_way` at engine.py:2560 compares a clue only with `one_way_proteins`, which reads the **main Approved list only** (engine.py:2531). `opposite_box` is at engine.py:2576. The API puts the line on a protein at api.py:683 and the box ids at api.py:1204 to 1207.

**Explanation text.** `source: "template"`, `model: null` on both pages. This is the app's code-built fallback (explain.py:358), not Gemini. Gemini returned 403 PERMISSION_DENIED here (`GET /v1beta/models` and `generateContent`), so the app fell back. **UNSURE:** what Gemini would write. It may only repeat the same records, but I could not see it. The template text for Leber, in full:

> Metformin is a medicine. Doctors already use it for something else. It comes in more than one form. The forms are called Metformin and Metformin Hydrochloride. Metformin grabs more than one protein. A protein is a tiny machine in your body. One protein is called MT-ND1. Metformin turns MT-ND1 down, like a volume knob. MT-ND1 is linked to Leber hereditary optic neuropathy. The link score is 0.75. That is like 75 points out of 100. (the same four sentences for MT-ND5 0.75, MT-ND6 0.74, MT-ND4 0.73, MT-ND2 0.69, MT-ND4L 0.67, NDUFS2 0.44) Metformin has no link to this disease in the database. The database is a huge web with lots of information. But there is a catch. Nobody knows from our information if the disease needs these proteins turned up or down. So this is a clue to read about. Never start, stop or change any medicine without a doctor.

Leigh syndrome's text has the same shape for its 13 proteins (NDUFS4 0.77 first, NDUFV1 0.64 last) and the same ending. Both texts say, in words, that nobody knows which way the disease needs the proteins. Section 2 shows the database does hold something for some of those proteins, which this sentence does not use.

---

## 2. Does Open Targets say which way the disease needs a protein?

Yes in places, and mostly no. Checked on the live schema (`__type(name:"Evidence")`) and on evidence rows (query in section 6).

### Fields that carry direction

Row counts in the "Who fills it" column are rows recorded against the page's own disease, for the down proteins of new clues on the 52 pages (50 sampled plus the two metformin pages), unless said otherwise.

All are on the `Evidence` type, read through `disease(efoId){ evidences(ensemblIds:[...], datasourceIds:[...]) { rows { ... } } }`.

| Field | Values seen | What it says | Who fills it |
|---|---|---|---|
| `directionOnTarget` | `LoF`, `GoF` | The variant makes the protein work less (LoF) or more (GoF) | `eva` 2,369 of 13,034 rows (18%), `impc` all 2,182, `gene_burden` 31 of 31, `gene2phenotype` 6 of 13, `intogen` 19 of 19 (17 GoF, 2 LoF), `cancer_gene_census` 4 of 5 (GoF), `eva_somatic` 2 of 12, `orphanet` 1 of 16. Nothing from `genomics_england`, `clingen`, `gwas_credible_sets`, `uniprot_*`, `reactome`, the CRISPR sources or `europepmc` |
| `directionOnTrait` | `risk`, `protect` | Whether that change raises or lowers the disease risk | `eva` 4,443 rows, `impc` 2,182, `orphanet` 16, `gene2phenotype` 13, `intogen` 19, `gene_burden` 27, `eva_somatic` 10, `cancer_gene_census` 5. All `risk` in these sources |
| `targetModulation` | `up_or_down`, `loss_of_function`, `gain_of_function` | Pathway and variant notes | `uniprot_variants` 1,426 rows and `uniprot_literature` 59 (all `up_or_down`: says nothing), `reactome` 24 (10 `loss_of_function`, 8 `gain_of_function`, 6 `up_or_down`). These three counts include rows recorded against child diseases |
| `variantFunctionalConsequence { label }` | e.g. `frameshift_variant`, `missense_variant`, `stop_gained`, `splice_acceptor_variant` | The kind of DNA change. Missense rows have no `directionOnTarget` | `eva`, `gene2phenotype` |
| `allelicRequirements`, `clinicalSignificances`, `variantAminoacidDescriptions` | lists | Extra detail, not direction | various |

Not present in this release: there is no `variantEffect` field on `Evidence`. The association level (`AssociatedTarget`, `AssociatedDisease`) holds only `score`, `datasourceScores`, `datatypeScores` and `novelty`: **no direction at all**. The `Disease` type has no direction field.

**Careful, a trap.** The source `clinical_precedence` (the drug evidence) also fills `directionOnTarget` (LoF 26,809 and GoF 10,225 of 37,963 rows) and always says `protect`. That is what existing **medicines** do, not what genetics says the disease needs. It must not be used for this check. (Measured in a first pass over 50 of the 52 pages, see section 5.) The same goes for `europepmc` (168,505 rows in that pass, no direction field filled).

### How complete is it?

Counted over the **459 distinct (disease, protein) pairs** where some new clue on the 50 sampled pages turns the protein down, using only evidence recorded against that exact disease (no child diseases):

| Pairs that have... | Number | Share |
|---|---|---|
| any evidence row from a non-text-mining source | 211 | 46% |
| a row from a human genetics or somatic source (`eva`, `eva_somatic`, `gene2phenotype`, `gene_burden`, `orphanet`, `intogen`, `cancer_gene_census`) | 72 | 16% |
| a human row with `directionOnTarget` filled | 41 | 9% |
| a human row that is `LoF` + `risk` | 23 | 5% |
| a human row that is `GoF` | 9 | 2% |
| a human row that says `protect` | 0 | 0% |
| a mouse `impc` row (`LoF` + `risk`) | 67 | 15% |

So: where the database has direction, it is real data. But for 95% of pairs there is no `LoF` + `risk` human row. No row does not mean "fine". It means "not recorded". The two metformin pages show the gap: Leber's MT-ND1, MT-ND6, MT-ND4, MT-ND2 and MT-ND4L have only missense, upstream-gene or no-direction rows, and no `LoF` + `risk` human row (MT-ND6 has a mouse `impc` row).

---

## 3. The count: 50 pages, 20 rare genetic

### The rule that was tested (Rule A, the headline)

A new clue on a page is **flagged** when at least one protein that the clue turns **down** (the app's own `direction == "down"`) has at least one Open Targets evidence row with all of:
- `directionOnTarget = "LoF"` and `directionOnTrait = "risk"`;
- `datasourceId` one of `eva`, `eva_somatic`, `gene2phenotype`, `gene_burden`, `orphanet`, `intogen`, `cancer_gene_census` (human sources);
- `disease.id` equal to the page's own disease (not a child disease).

Variants, same data: **B** adds the mouse source `impc`. **C** counts rows recorded against child diseases too.

The "new clues" are the app's own `new_clues` list from `/api/clues` for each page, after the hand left-out list.

### Result

| | Rare genetic (20 pages) | Other (30 pages) | All 50 |
|---|---|---|---|
| New clues | 1,249 | 2,038 | 3,287 |
| ...of which turn at least one protein down | 787 | 1,139 | 1,926 |
| **Rule A: flagged clues** | **55** | **51** | **106** (3.2% of all, 5.5% of those with a down protein) |
| Rule A: pages with at least one flagged clue | 8 of 20 | 7 of 30 | 15 of 50 |
| Rule B (adds mouse): flagged clues | 522 | 141 | 663 |
| Rule B: pages | 18 | 15 | 33 |
| Rule C (adds child diseases): flagged clues | 56 | 154 | 210 |
| Rule C: pages | 9 | 12 | 21 |

More about the 106: 78 different medicines. In 34 of the 106 every down protein is flagged, in 72 only some. Dravet syndrome (41) and epilepsy (29) hold 70 of them; without those two pages it is 36 clues on 13 pages. Rows used: `eva` (131 clue-protein hits), `eva_somatic` (44), `gene2phenotype` (32), `intogen` (5), `gene_burden` (3), `orphanet` (1). Stricter versions of Rule A: if a protein must also have no human `GoF` row, 105 clues (only CDK4 on the melanoma page drops out); if it needs 2 or more `LoF` rows or 2 or more sources, **81** clues.

The two seed pages, outside the 50: both metformin clues are flagged by Rule A (Leber through MT-ND5 and NDUFS2, both `eva`; Leigh through 8 of 13 proteins, `eva` and `gene2phenotype`).

### The 106 flagged clues (Rule A), by page

- **cystic fibrosis** (`MONDO_0009061`, rare): 1 of 2 new clues. Flagged through: CFTR (in 1).
  Medicines: Crofelemer.
- **glycogen storage disease II** (`MONDO_0009290`, rare): 5 of 114 new clues. Flagged through: PIK3CA (in 3), GAA (in 2).
  Medicines: Voglibose; Miglitol; Alpelisib; Copanlisib; Inavolisib.
- **hemophilia A** (`MONDO_0010602`, rare): 1 of 27 new clues. Flagged through: F8 (in 1).
  Medicines: Drotrecogin Alfa (ACTIVATED).
- **Wilson disease** (`MONDO_0010200`, rare): 3 of 18 new clues. Flagged through: CYP11A1 (in 3).
  Medicines: Mitotane; Levoketoconazole; Aminoglutethimide.
- **Marfan syndrome** (`MONDO_0007947`, rare): 1 of 83 new clues. Flagged through: TGFB2 (in 1).
  Medicines: Luspatercept.
- **retinitis pigmentosa** (`MONDO_0019200`, rare): 2 of 2 new clues. Flagged through: PDE6B (in 2), PDE6A (in 2).
  Medicines: Pentoxifylline; Dipyridamole.
- **hereditary angioedema** (`MONDO_0019623`, rare): 1 of 60 new clues. Flagged through: PLG (in 1).
  Medicines: Aminocaproic Acid.
- **Dravet syndrome** (`MONDO_0100135`, rare): 41 of 116 new clues. Flagged through: SCN1A (in 41).
  Medicines: Topiramate; Cenobamate; Primidone; Lidocaine; Ropivacaine; Lamotrigine; Lacosamide; Zonisamide; Oxcarbazepine; Carbamazepine; Riluzole; Prilocaine; Articaine; Phenytoin; Tetracaine; Quinidine; Mepivacaine; Mexiletine; Eslicarbazepine; Dronedarone; Chloroprocaine; Propafenone; Cocaine; Rufinamide; Fosphenytoin; Procainamide; Orphenadrine; Procaine; Disopyramide; Proparacaine; Benoxinate; Moricizine; Ethotoin; Mephenytoin; Dyclonine; Phenacemide; Tocainide; Etidocaine; Hexylcaine; Indecainide; Propoxycaine.
- **hypertensive disorder** (`MONDO_0005044`, other): 1 of 53 new clues. Flagged through: GUCY1A1 (in 1).
  Medicines: Methylene Blue Cation.
- **epilepsy** (`MONDO_0005027`, other): 29 of 74 new clues. Flagged through: SCN1A (in 26), SCN3A (in 26), GRIN2A (in 4).
  Medicines: Orphenadrine; Acamprosate; Lidocaine; Ropivacaine; Riluzole; Prilocaine; Articaine; Tetracaine; Quinidine; Mepivacaine; Mexiletine; Dronedarone; Chloroprocaine; Propafenone; Cocaine; Procainamide; Procaine; Disopyramide; Proparacaine; Benoxinate; Moricizine; Dyclonine; Tocainide; Etidocaine; Hexylcaine; Indecainide; Propoxycaine; Dextromethorphan; Amantadine.
- **lung cancer** (`MONDO_0008903`, other): 6 of 46 new clues. Flagged through: EGFR (in 6).
  Medicines: Neratinib; Vandetanib; Brigatinib; Amivantamab; Panitumumab; Mobocertinib.
- **colorectal cancer** (`MONDO_0005575`, other): 8 of 23 new clues. Flagged through: FGFR2 (in 3), FGFR3 (in 3), ERBB2 (in 3), POLE (in 2), POLD1 (in 2).
  Medicines: E-7090; Erdafitinib; Infigratinib; Cytarabine; Clofarabine; Margetuximab; Zenocutuzumab; Masoprocol.
- **melanoma** (`MONDO_0005105`, other): 1 of 8 new clues. Flagged through: CDK4 (in 1).
  Medicines: Trilaciclib.
- **glioblastoma** (`MONDO_0018177`, other): 4 of 43 new clues. Flagged through: FGFR1 (in 4).
  Medicines: Surufatinib; Erdafitinib; Futibatinib; E-7090.
- **systemic lupus erythematosus** (`MONDO_0007915`, other): 2 of 61 new clues. Flagged through: CTLA4 (in 2).
  Medicines: Ipilimumab; Tremelimumab.

Examples to read with care (what the rows say, nothing more): EGFR on the lung cancer page is flagged by one EVA frameshift row marked "likely pathogenic" (`RCV005860672`) and has no `GoF` human row recorded on that exact disease, so the rule cannot tell this from the main story. The PIK3CA flags on glycogen storage disease II come only from `eva_somatic`. A rule that is right for SCN1A in Dravet syndrome (several `eva` and `gene2phenotype` rows) is the same rule that makes the EGFR flag, so some flags will be noise.

### The sample: all 50 pages

How it was chosen: the 20 rare genetic diseases were picked by name for variety (enzyme, channel, structural and mitochondrial-adjacent types) before looking at any result. The other 30 are common conditions. The two seed pages are not in it. Each name was resolved with the app's own `/api/search` (first hit). Two hits needed care: "Pompe disease" gives glycogen storage disease II, and "multiple sclerosis" first gives a symptom-measurement entry (`EFO_0803536`), so relapsing-remitting multiple sclerosis (`MONDO_0005314`) was used instead. Columns: new clues, new clues with a down protein, then flagged clues under Rules A, B and C.

| Disease | id | Group | New | With down | A | B | C |
|---|---|---|---|---|---|---|---|
| cystic fibrosis | `MONDO_0009061` | rare | 2 | 2 | 1 | 2 | 1 |
| Duchenne muscular dystrophy | `MONDO_0010679` | rare | 68 | 13 | 0 | 0 | 0 |
| phenylketonuria | `MONDO_0009861` | rare | 68 | 53 | 0 | 43 | 0 |
| Gaucher disease | `MONDO_0018150` | rare | 23 | 21 | 0 | 15 | 0 |
| Fabry disease | `MONDO_0010526` | rare | 46 | 39 | 0 | 11 | 0 |
| glycogen storage disease II | `MONDO_0009290` | rare | 114 | 79 | 5 | 66 | 5 |
| spinal muscular atrophy | `MONDO_0001516` | rare | 0 | 0 | 0 | 0 | 0 |
| Huntington disease | `MONDO_0007739` | rare | 174 | 137 | 0 | 62 | 0 |
| sickle cell disease | `MONDO_0011382` | rare | 155 | 67 | 0 | 46 | 0 |
| hemophilia A | `MONDO_0010602` | rare | 27 | 7 | 1 | 3 | 1 |
| Wilson disease | `MONDO_0010200` | rare | 18 | 12 | 3 | 3 | 3 |
| tuberous sclerosis | `MONDO_0001734` | rare | 67 | 56 | 0 | 50 | 0 |
| Marfan syndrome | `MONDO_0007947` | rare | 83 | 47 | 1 | 1 | 1 |
| Rett syndrome | `MONDO_0010726` | rare | 116 | 81 | 0 | 68 | 0 |
| Friedreich ataxia | `MONDO_0100339` | rare | 20 | 6 | 0 | 4 | 0 |
| Niemann-Pick disease type C | `MONDO_0018982` | rare | 83 | 62 | 0 | 61 | 0 |
| retinitis pigmentosa | `MONDO_0019200` | rare | 2 | 2 | 2 | 2 | 2 |
| familial hypercholesterolemia | `MONDO_0005439` | rare | 7 | 2 | 0 | 2 | 1 |
| hereditary angioedema | `MONDO_0019623` | rare | 60 | 42 | 1 | 24 | 1 |
| Dravet syndrome | `MONDO_0100135` | rare | 116 | 59 | 41 | 59 | 41 |
| type 2 diabetes mellitus | `MONDO_0005148` | other | 11 | 1 | 0 | 1 | 0 |
| hypertensive disorder | `MONDO_0005044` | other | 53 | 29 | 1 | 1 | 2 |
| asthma | `MONDO_0004979` | other | 126 | 61 | 0 | 0 | 0 |
| chronic obstructive pulmonary disease | `MONDO_0005002` | other | 142 | 66 | 0 | 0 | 3 |
| rheumatoid arthritis | `MONDO_0008383` | other | 76 | 34 | 0 | 0 | 0 |
| psoriasis | `MONDO_0005083` | other | 65 | 20 | 0 | 2 | 0 |
| Crohn disease | `MONDO_0005011` | other | 61 | 14 | 0 | 0 | 0 |
| ulcerative colitis | `MONDO_0005101` | other | 100 | 57 | 0 | 0 | 0 |
| Alzheimer disease | `MONDO_0004975` | other | 41 | 36 | 0 | 0 | 0 |
| Parkinson disease | `MONDO_0005180` | other | 94 | 81 | 0 | 14 | 0 |
| relapsing-remitting multiple sclerosis | `MONDO_0005314` | other | 48 | 10 | 0 | 0 | 0 |
| epilepsy | `MONDO_0005027` | other | 74 | 36 | 29 | 29 | 36 |
| major depressive disorder | `MONDO_0002009` | other | 157 | 99 | 0 | 18 | 0 |
| schizophrenia | `MONDO_0005090` | other | 48 | 28 | 0 | 10 | 0 |
| breast cancer | `MONDO_0007254` | other | 27 | 11 | 0 | 0 | 1 |
| lung cancer | `MONDO_0008903` | other | 46 | 38 | 6 | 11 | 17 |
| colorectal cancer | `MONDO_0005575` | other | 23 | 17 | 8 | 9 | 8 |
| prostate cancer | `MONDO_0008315` | other | 16 | 10 | 0 | 0 | 0 |
| melanoma | `MONDO_0005105` | other | 8 | 8 | 1 | 1 | 1 |
| glioblastoma | `MONDO_0018177` | other | 43 | 39 | 4 | 6 | 4 |
| pulmonary arterial hypertension | `MONDO_0015924` | other | 50 | 37 | 0 | 1 | 1 |
| heart failure | `MONDO_0005252` | other | 112 | 75 | 0 | 0 | 0 |
| atrial fibrillation | `MONDO_0004981` | other | 71 | 61 | 0 | 35 | 36 |
| obesity disorder | `MONDO_0011122` | other | 95 | 57 | 0 | 0 | 0 |
| osteoporosis | `MONDO_0005298` | other | 50 | 10 | 0 | 1 | 0 |
| chronic kidney disease | `MONDO_0005300` | other | 48 | 34 | 0 | 0 | 0 |
| migraine disorder | `MONDO_0005277` | other | 164 | 94 | 0 | 0 | 43 |
| systemic lupus erythematosus | `MONDO_0007915` | other | 61 | 7 | 2 | 2 | 2 |
| atopic eczema | `MONDO_0004980` | other | 100 | 62 | 0 | 0 | 0 |
| non-alcoholic fatty liver | `EFO_1001248` | other | 28 | 7 | 0 | 0 | 0 |

Spinal muscular atrophy shows 0 new clues. That is real data from the app, not a failed call (it returned 200).

---

## 4. Options for the card (nothing built)

All words are proposals and need Kashish's yes before use (safety wording rule in CLAUDE.md). All say what the database records, never that a medicine is wrong or will not work. The source and evidence strength stay on every card.

### Option 1: a new line on the card, nothing moves

Same place and style as the opposite-way line (api.py:683). One line per flagged protein, under its row:

> The database records changes that make {protein} work less in {disease}. This medicine turns {protein} down.

Plus, on flagged cards only, a different ending so it no longer says "nobody knows" (needs approval):

> But there is a catch. The database links some of these proteins to this disease through changes that make them work less, and this medicine turns them down. So this is a clue to read about, carefully. Never start, stop or change any medicine without a doctor.

Effect today: Leber metformin gets the line on MT-ND5 and NDUFS2 (2 of 7). Leigh gets it on 8 of 13. 106 of 3,287 clues carry it in the sample. Nothing is hidden. Cost: the card is longer, and the ranking still lists these first on the page, which is the thing we are worried about.

### Option 2: a folded box at the bottom of New clues (like the opposite-way box) (recommended for the automatic cases)

A third folded box next to the opposite-way box (engine.py:2576, web/index.html:614). The cards keep the Option 1 line inside. Label:

> The database records changes that make a protein work less for this disease, and these medicines turn that protein down. (N)

Effect: both metformin cards leave the main list and sit in the box, so Leber and Leigh pages show "no new clues in the main list" with a folded box under them. 106 of 3,287 clues in the sample move; on Dravet syndrome 41 of 116 move, on epilepsy 29 of 74. Nothing is removed and the safety line stays. Cost: a rule from data with holes (95% of pairs have no `LoF` + `risk` human row), so it will miss similar cases and may box a few that are not a problem (see EGFR example). The box label must make clear it is a hint, not a finding.

### Option 3: leave them out by hand, for now (`left_out.json`)

Add the (medicine, disease) pairs by hand to `moonlight/left_out.json` (engine.py:2481, 2497). The page already shows Kashish's 19 Nov line at the bottom of the New clues list (engine.py:2521):

> 1 medicine left out because it pushes the wrong way for this disease.

or "N medicines left out because they push the wrong way for this disease." For the two pages that is one entry each (`CHEMBL1431` with `MONDO_0010788`, and with `MONDO_0009723`). The file holds 59 entries today. Cost: it needs a hand check per pair (the rule is that only a hand check may remove a card, engine.py:2497), it does not scale (106 pairs in this sample alone), and the wording "pushes the wrong way" is stronger than what the data says. I did not hand-check anything here.

### What I would do

Option 3 for the two metformin pages **only if** Kashish does the hand check, as a stop-gap. Option 2 as the real fix, with Rule A, after a decision on the stricter version. Option 1 can be used inside Option 2's box.

---

## 5. Not reproduced / UNSURE / limits

- **UNSURE: Gemini wording.** Gemini returned 403 in this session. The explanation text above is the template fallback (`source: "template"`).
- **UNSURE: whether any Rule A flag is "wrong" medically.** I make no medical claim. The rule only reads database fields. The EGFR, PIK3CA and CDK4 cases show it can be noisy.
- **Sample is not random.** Names were chosen by hand, once, before the counts. A different 50 could give a different number. The count (106) is for these 50 pages on 1 Dec 2026, data release 26.09.
- **Only top proteins.** The app looks at the top 25 proteins per disease (api.py:190). Flags are only for those.
- **First evidence pass failed for two cancers.** The first pull asked for all sources including `europepmc` and returned 0 rows for breast cancer and lung cancer (137,925 rows for EGFR alone on breast cancer). It was rerun with only the sources listed in section 3 and the filtered results are what the counts use. The `clinical_precedence` and `europepmc` figures in section 2 come from the first pass, so cover 50 of the 52 pages.
- **Rule B includes mouse knock-out data.** I label it as such. I do not know how Moonlight's rules treat animal-model data for this purpose.
- **PAGE_DESIGN.md is not on `main`.** PR 179 (branch `ccr-b68e5165-xqeywc`) is open. I read Q4 there only for the claim about metformin. Not merged, not edited.
- **Breast cancer** returned only 108 filtered rows for its 3 down proteins. Nearly all are recorded against child diseases, not breast cancer itself, and none is `LoF`. So breast cancer has no flag under Rule A, but Rule C could change that.

---

## 6. How to reproduce

Open Targets endpoint: `https://api.platform.opentargets.org/api/v4/graphql` (POST, JSON body with `query` and `variables`).

1. App answers: `GET /api/clues?disease_id=MONDO_0010788` and `...=MONDO_0009723` (via `TestClient`), then `GET /api/explain?disease_id=...&clue_id=CHEMBL1431`.
2. Fields: `{ __type(name:"Evidence") { fields { name type { name kind ofType { name } } } } }`.
3. Protein ids: `mapIds(queryTerms:[...], entityNames:["target"])`.
4. Evidence rows (one call per disease, up to 40 proteins at a time, paged with `cursor`):

```graphql
query($id:String!, $e:[String!]!, $cur:String) {
  disease(efoId:$id) {
    evidences(ensemblIds:$e, enableIndirect:true, size:2000, cursor:$cur,
      datasourceIds:["eva","eva_somatic","gene2phenotype","gene_burden","orphanet","clingen",
        "genomics_england","uniprot_literature","uniprot_variants","impc","intogen",
        "cancer_gene_census","cancer_biomarkers","crispr","crispr_screen","expression_atlas",
        "reactome","gwas_credible_sets"]) {
      cursor count
      rows { id datasourceId datatypeId score directionOnTrait directionOnTarget targetModulation
             target { id } disease { id } variantFunctionalConsequence { label } }
    }
  }
}
```

5. Flag test: see the rule at the top of section 3, applied to the app's `new_clues` proteins with `direction == "down"`. The probe scripts live in the session scratch folder and are not committed (the ticket says no code changes).
6. Leber, MT-ND5 (`ENSG00000198786`): `eva` `LoF` + `risk` rows for `frameshift_variant` and `start_lost`; NDUFS2 (`ENSG00000158864`): one `eva` `splice_acceptor_variant` row. Leigh, NDUFS4 (`ENSG00000164258`): 7 `eva` `frameshift_variant` rows with `LoF` + `risk`, and 6 `impc` rows.
