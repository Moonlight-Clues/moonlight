# DN1: display-names list (draft for Kashish to sign)

*Written by Sonnet for MAIN 7, 4 Dec 2026. Report only. No code or data changes. **AWAITING KASHISH: these are new words on the site, so nothing here goes live until she signs.***

## What this is

Thirty diseases whose Open Targets name is hard for a family to read, each with the plain name Moonlight would show as the big heading. Rules for every row:

- The original Open Targets name stays on the page, under the heading, as **"Also called"** (or the "Database name" line of ticket 3.14). Nothing is removed.
- No row says anything about treatment, cause or outlook. Each plain name is only a plainer way of saying what the database name already says.
- 21 of the 30 proposed names are already one of Open Targets' own **exact synonyms** for that disease ("Yes" in the Exact synonym column), so Moonlight would show words Open Targets already sent. 2 are only on its looser synonym lists ("related only"), and 7 are my own wording ("mine"); those 9 need a closer read.

## How I checked what Open Targets 26.12 already fixes

1. **Release.** The live API (`api.platform.opentargets.org`, `meta.dataVersion`) still answers **26.09** today (4 Dec 2026). The 26.12 release is already on the EBI file server, so I read it from there: `https://ftp.ebi.ac.uk/pub/databases/opentargets/platform/26.12/output/disease/00000000.parquet` (46,288 diseases) and, for comparison, the same file under `26.09` (45,896 diseases).
2. **Which diseases Moonlight shows.** `moonlight/addresses.json` (pages for 26.09), kept to ids with at least one indication row (any stage) in `.../output/clinical_indication/` of 26.09, and minus the measurement ids on the skip list. That is 3,597 diseases. (The real "listed" file, `pages.sqlite`, is not in the repo, so this is a close stand-in, not the same list.)
3. **Compared each of the 3,597 in 26.12**, by id: is the id still there, and is the name the same?
   - **Names changed: 1 of 3,597** (HP_0010865 "Oppositional defiant disorder" becomes "Age-inappropriate oppositional behavior"). So 26.12 does not make names plainer in bulk.
   - **Ids retired and replaced by another id: 54** (found through the new record's `obsoleteTerms` list). Each of these is left out of my list, because its page address and name will change by themselves. Examples: EFO_0007411 "Orthomyxoviridae infectious disease" becomes MONDO_0005812 "influenza"; EFO_1000869 "chronic interstitial cystitis" becomes "interstitial cystitis"; EFO_0008559 "American trypanosomiasis" becomes "Chagas disease"; EFO_1000822 "ascorbic acid deficiency" becomes "scurvy". One of the 54 has no replacement.
   - **Multiple sclerosis**, the example in the brief: in 26.09 the name sat on EFO_0803536 "multiple sclerosis symptom measurement". In 26.12 MONDO_0005301 "multiple sclerosis" is back, with "Disseminated Sclerosis", "MS" and others as synonyms, and EFO_0803536 has lost the "multiple sclerosis" synonym. Left out, as asked.
4. **Every one of the 30 rows below** has the same id and the same name in 26.12 as in 26.09, so each is still hard to read after the release.

Files read: the two `disease` parquet files and the two `clinical_indication` parquet files above, plus `moonlight/addresses.json`. No other source.

## What I could not do

- **MS-2's examples.** I searched the repo (code, tests, docs, `DECISIONS.md`, the other branches' commit messages) for "MS-2", "display name" and "plain name" and found nothing under that label. The closest is ticket 3.14 (multiple sclerosis; `tests/test_disease_heading_3_14.py`). **I did not have MS-2's own list**, so the picks below are mine. If MS-2 names diseases that are not here, tell me and I will add them.
- **Which pages are really live.** I opened all 30 page addresses; each answered HTTP 200. I did not read the page text.
- **Moonlight's own list of listed pages** (see step 2 above).

## The list

Page address = `https://moonlightclues.com/disease/<slug>`. "Exact synonym" says whether the proposed name is already one of Open Targets' exact synonyms for that disease.

| # | Disease id | Current name on Moonlight | Proposed display name | Exact synonym | Why | Page |
|---|---|---|---|---|---|---|
| 1 | MONDO_0009693 | plasma cell myeloma | multiple myeloma | yes | The name families hear is "multiple myeloma"; "plasma cell myeloma" is the lab word for the same disease. | [/disease/plasma-cell-myeloma](https://moonlightclues.com/disease/plasma-cell-myeloma) |
| 2 | MONDO_0005233 | non-small cell lung carcinoma | non-small cell lung cancer | yes | "Carcinoma" means a cancer of skin-like lining cells; "cancer" is the everyday word. Our busiest lung page. | [/disease/non-small-cell-lung-carcinoma](https://moonlightclues.com/disease/non-small-cell-lung-carcinoma) |
| 3 | MONDO_0009831 | malignant pancreatic neoplasm | pancreatic cancer | yes | "Malignant neoplasm" is two lab words for "cancer". | [/disease/malignant-pancreatic-neoplasm](https://moonlightclues.com/disease/malignant-pancreatic-neoplasm) |
| 4 | MONDO_0005044 | hypertensive disorder | high blood pressure | yes | "Hypertensive" is the lab word for high blood pressure. | [/disease/hypertensive-disorder](https://moonlightclues.com/disease/hypertensive-disorder) |
| 5 | MONDO_0004995 | cardiovascular disorder | heart and blood vessel disease | mine | "Cardiovascular" is not a word most families use; this says what it covers. | [/disease/cardiovascular-disorder](https://moonlightclues.com/disease/cardiovascular-disorder) |
| 6 | MONDO_0005098 | stroke disorder | stroke | yes | "Disorder" adds nothing; families say "stroke". | [/disease/stroke-disorder](https://moonlightclues.com/disease/stroke-disorder) |
| 7 | MONDO_0004980 | atopic eczema | eczema | yes | "Atopic" is a lab word; "eczema" is what families say. | [/disease/atopic-eczema](https://moonlightclues.com/disease/atopic-eczema) |
| 8 | MONDO_0004948 | B-cell chronic lymphocytic leukemia | chronic lymphocytic leukemia (CLL) | yes | Drops the "B-cell" prefix and adds the short name doctors and charities use. | [/disease/b-cell-chronic-lymphocytic-leukemia](https://moonlightclues.com/disease/b-cell-chronic-lymphocytic-leukemia) |
| 9 | MONDO_0008558 | autoimmune thrombocytopenic purpura | immune thrombocytopenia (ITP) | related only | The old name is a mouthful; "immune thrombocytopenia (ITP)" is the name patient groups use. | [/disease/autoimmune-thrombocytopenic-purpura](https://moonlightclues.com/disease/autoimmune-thrombocytopenic-purpura) |
| 10 | MONDO_0007027 | metabolic dysfunction-associated steatohepatitis | fatty liver disease with inflammation (MASH) | mine | "Steatohepatitis" is hard to say; this spells out what it means and keeps the short name. | [/disease/metabolic-dysfunction-associated-steatohepatitis](https://moonlightclues.com/disease/metabolic-dysfunction-associated-steatohepatitis) |
| 11 | HP_0000989 | Pruritus | itching | yes | "Pruritus" is the lab word for itching. | [/disease/pruritus](https://moonlightclues.com/disease/pruritus) |
| 12 | HP_0003074 | Hyperglycemia | high blood sugar | yes | "Hyperglycemia" is the lab word for high blood sugar. | [/disease/hyperglycemia](https://moonlightclues.com/disease/hyperglycemia) |
| 13 | HP_0001943 | Hypoglycemia | low blood sugar | yes | "Hypoglycemia" is the lab word for low blood sugar. | [/disease/hypoglycemia](https://moonlightclues.com/disease/hypoglycemia) |
| 14 | HP_0003124 | Hypercholesterolemia | high cholesterol | related only | "Hypercholesterolemia" is the lab word for high cholesterol. | [/disease/hypercholesterolemia](https://moonlightclues.com/disease/hypercholesterolemia) |
| 15 | HP_0000093 | Proteinuria | protein in the urine | mine | "Proteinuria" is the lab word for protein in the urine. | [/disease/proteinuria](https://moonlightclues.com/disease/proteinuria) |
| 16 | HP_0003326 | Myalgia | muscle pain | yes | "Myalgia" is the lab word for muscle pain. | [/disease/myalgia](https://moonlightclues.com/disease/myalgia) |
| 17 | HP_0002829 | Arthralgia | joint pain | yes | "Arthralgia" is the lab word for joint pain. | [/disease/arthralgia](https://moonlightclues.com/disease/arthralgia) |
| 18 | HP_0001873 | Thrombocytopenia | low platelet count | yes | Platelets help blood clot; this says in plain words what the lab word means. | [/disease/thrombocytopenia](https://moonlightclues.com/disease/thrombocytopenia) |
| 19 | MONDO_0001475 | neutropenia | low neutrophil count | yes | Says in plain words what "neutropenia" means (neutrophils are a kind of white blood cell). | [/disease/neutropenia](https://moonlightclues.com/disease/neutropenia) |
| 20 | MONDO_0005076 | periodontitis | gum disease | mine | "Periodontitis" is the lab word for gum disease. | [/disease/periodontitis](https://moonlightclues.com/disease/periodontitis) |
| 21 | MONDO_0005276 | dental caries | tooth decay | mine | "Caries" is the lab word for tooth decay (cavities). | [/disease/dental-caries](https://moonlightclues.com/disease/dental-caries) |
| 22 | MONDO_0007186 | gastroesophageal reflux disease | acid reflux (GERD) | yes | Long name; "acid reflux" is what families say, and "GERD" is what they will see on leaflets. | [/disease/gastroesophageal-reflux-disease](https://moonlightclues.com/disease/gastroesophageal-reflux-disease) |
| 23 | MONDO_0005113 | bacterial infectious disease | bacterial infection | yes | "Infectious disease" reads like a medical specialty; "infection" is the everyday word. | [/disease/bacterial-infectious-disease](https://moonlightclues.com/disease/bacterial-infectious-disease) |
| 24 | MONDO_0005108 | viral infectious disease | viral infection | yes | Same reason as the bacterial one. | [/disease/viral-infectious-disease](https://moonlightclues.com/disease/viral-infectious-disease) |
| 25 | MONDO_0006781 | Helicobacter pylori infectious disease | H. pylori infection | yes | The short form is the one used everywhere outside textbooks. | [/disease/helicobacter-pylori-infectious-disease](https://moonlightclues.com/disease/helicobacter-pylori-infectious-disease) |
| 26 | MONDO_0100073 | methicillin-resistant staphylococcus aureus infectious disease | MRSA infection | yes | The 62-character name is the long form of "MRSA". | [/disease/methicillin-resistant-staphylococcus-aureus-infectious-disease](https://moonlightclues.com/disease/methicillin-resistant-staphylococcus-aureus-infectious-disease) |
| 27 | MONDO_0010811 | benign prostatic hyperplasia | enlarged prostate (BPH) | mine | "Hyperplasia" is hard to read; "enlarged prostate" says it, and "BPH" is the short name. | [/disease/benign-prostatic-hyperplasia](https://moonlightclues.com/disease/benign-prostatic-hyperplasia) |
| 28 | MONDO_0007886 | uterine corpus leiomyoma | uterine fibroids | mine | "Leiomyoma" is the lab word for a fibroid. | [/disease/uterine-corpus-leiomyoma](https://moonlightclues.com/disease/uterine-corpus-leiomyoma) |
| 29 | MONDO_0005068 | myocardial infarction | heart attack | yes | "Myocardial infarction" is the lab name for a heart attack. | [/disease/myocardial-infarction](https://moonlightclues.com/disease/myocardial-infarction) |
| 30 | MONDO_0005070 | neoplasm | tumor (any kind) | yes | "Neoplasm" is the lab word for a tumor; the page covers every kind, so "any kind" keeps it from sounding like one disease. | [/disease/neoplasm](https://moonlightclues.com/disease/neoplasm) |

## Rows that need a closer read (not exact Open Targets synonyms)

- **#9 immune thrombocytopenia (ITP)** and **#14 high cholesterol**: on Open Targets' looser synonym lists only.
- **#10 fatty liver disease with inflammation (MASH)**: my wording, spelling out "steatohepatitis". 26.12 also has a separate, wider entry, "metabolic dysfunction-associated steatotic liver disease"; I did not touch it.
- **#5 heart and blood vessel disease**, **#15 protein in the urine**, **#20 gum disease**, **#21 tooth decay**, **#27 enlarged prostate (BPH)**, **#28 uterine fibroids**: my wording; each is the usual everyday name for the same thing.
- **#30 tumor (any kind)**: "tumor" is an exact Open Targets synonym; "(any kind)" is mine.

## Things to watch when signing

- **Same name twice.** I checked each proposed name against all 26.09 disease names: none repeats an existing name. A few other pages could later want the same plain name (for example "pancreatic ductal adenocarcinoma" and "exocrine pancreatic carcinoma" would also read "pancreatic cancer" if shortened). I left those out so no two pages share a heading. I dropped "shortness of breath" (Dyspnea, HP_0002094) for the same reason: another entry, EFO_0009727, already has that name.
- **Search.** The original name must stay searchable. These rows only change the big heading and the list name, as ticket 3.14 did.
- **Left out on purpose.** The 54 retired ids above; names that are already plain; names that are long but not hard to read; and rows where the plain name would have repeated another page's name.

## Sign-off

Kashish: tick the rows you accept, cross out the ones you do not, and change any wording. Nothing goes live until you sign.

- [ ] Signed by Kashish: ______  Date: ______
