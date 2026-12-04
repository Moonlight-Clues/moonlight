# OT1: Open Targets 26.12 beside 26.09 (report only)

*Written by Claude Code for OT1, 4 Dec 2026. Base: `main` at `f3e8a8f`. Report only: this PR adds this file and nothing else. Nothing was uploaded, pinned, dispatched or put live. No hand-list entry was retired.*

**Scratch folder.** Everything was built in a scratch folder outside the repository: two copies of `main` (`git archive`), the 26.12 download, both `pages.sqlite` files and the sitemaps. The only patches (section 0) were made to the scratch copy.

**Context read.** I read `docs/DN1_display_names.md` (its 54 retired ids are reproduced exactly in section 1). I could not find the handover doc ("Kashish's three Open Targets threads") in the repo or in any branch's tree (`grep -ri handover` finds nothing). So I took the three threads to be the three named in this brief: ids (multiple sclerosis back on MONDO_0005301), the hand lists, and the API change. See section 7.

## Summary

| # | Finding | Where |
|---:|---|---|
| 1 | The copy pipeline itself works on 26.12: download (9 datasets, sizes and SHA-1 checked), build (175,054,848 bytes, 1 min 46 s), no schema change in any column it reads. | §0 |
| 2 | The gates fail by design: they compare with live answers saved from **26.09**. Against the **live 26.12 API**, the 26.12 copy matches 11 of 11 top-25 sets, 273 of 275 scores and 11 of 11 medicine lists (drug, stage and report links). The order gate would still fail (9 of 11, needs 10), only because tied scores are ordered differently. | §0 |
| 3 | **`build_pages.py` stops on 26.12**: "117 pages failed; nothing was written". Every id that has a slug must be in the copy, and 117 are retired. In the Dockerfile this fails the deploy. | §0, §1 |
| 4 | **`build_addresses.py` stops on 26.12** in 48 places: 29 renamed ids whose slug would move, 18 new ids whose slug is held (15 of them by the retired id they replace), and EFO_0803536 (today's multiple sclerosis page) becoming a measurement. | §1 |
| 5 | Multiple sclerosis: MONDO_0005301 "multiple sclerosis" is back (slug `multiple-sclerosis`, listed, 34 main Approved cards). EFO_0803536 becomes a pure measurement, so it gets no page. | §1, §2 |
| 6 | Approvals: 1,835 database approval pairs gone and 948 new, over 752 diseases. On the pages: 384 diseases change their main Approved list (264 cards out, 517 in). | §2 |
| 7 | Hand lists: 72 corrections, 15 approvals, 6 confirmed, 6 left_out, 7 source_overrides, 1 withdrawal, 8 PMDA summaries and 4 trial drops change nothing on 26.12 (redundant). **C-195** (lincomycin, MS) and **C-296** (tafamidis, hATTR) and **L-479** (aphasia) point at ids 26.12 retires or turns into a measurement. | §3 |
| 8 | Pages: listed 3,273 → **3,118** (570 lost, 415 gained). 505 of the lost are trials-only pages that lost every trial card; for 438 of them the disease has no medicine rows at all in 26.12. The sitemap loses 155 disease addresses and `/diseases/q`. | §4 |
| 9 | **Live calls: on 1 Feb 2027 every live Open Targets call stops**, because `fetch.URL` is still the old address (`/api/v4/graphql`), which serves 26.09 only until 31 Jan 2027. On the new address, every query text that `fetch.for_new_api` already writes gets an answer; the plain texts fail on `drugWarnings`. | §5 |

## 0. What was run, and what breaks in the pipeline

| Step | Command (scratch) | Result |
|---|---|---|
| version | `build_ot_copy.py version --release 26.12` | `croissant.json version 26.12: matches` |
| download | `build_ot_copy.py download --release 26.12` | 9 datasets, every size and SHA-1 checked; `view/association_otf` 6 files, 1,661,648,346 bytes (1,326 s; the EBI server reset connections many times and curl resumed) |
| build | `build_ot_copy.py build --release 26.12` | `SQLite filled: disease 46288, drug 12430, indication 67972, top_target 468389 ...`; 175,054,848 bytes |
| check | `build_ot_copy.py check --release 26.12` | `FAILED top25_set, top25_order, scores, medicines` (0 of 11, 0 of 11, 26 of 275, 0 of 11) against the 26.09 reference |
| check against live 26.12 (my script, read-only) | same 11 diseases, `/graphql` | set 11/11, order 9/11 (ties only: CML ranks 16-17, Cushing 9-10 and 20-24), scores 273/275 within 0.0001 (rheumatoid arthritis ranks 5, 10, 11), medicines and report links 11/11 |
| pages, unchanged code | `build_pages.py build --copy <26.12 copy>` | `BuildError: 117 pages failed; nothing was written` |
| addresses, unchanged rules | `build_addresses` rules over the 26.12 disease file | 48 stops (§1) |
| pages, scratch patch | same, with the patch below and the scratch addresses | `rows 20905: listed 3118, kept but unlisted 17787`; 406 s; 139.7 MB |
| sitemap and index | `build_sitemap.py`, `build_disease_index.py` | 3,118 `/disease/` lines, index 3,118, missing 0, extra 0 |

**Every change needed (none made in the repo):**

| # | File | What 26.12 needs | Kind |
|---:|---|---|---|
| C1 | `fixtures/ot_copy_p2/` (gate reference) | A new reference cut from live 26.12 answers on `/graphql` (`cut-reference` reads the 3.36 layout; it needs a new-API source). | data |
| C2 | `scripts/build_ot_copy.py` gate `top25_order` | Tied scores: the copy breaks ties by protein id, the new API another way. Either a tie-aware order gate or matching the API's tie order. Decision. | rule |
| C3 | `scripts/build_pages.py` `pages_wanted` / `build_row` | A retired id (slug kept, not in the copy) must not stop the build. Scratch patch: skip it (no row). | code |
| C4 | `scripts/build_addresses.py` | 29 "address would move" stops, 18 "slug held" stops, 1 "now a measurement" stop, each needs a person's rule (§1). Scratch: renamed keep the old slug; a held slug gets a prefix tail (`-mondo`); EFO_0803536 moved to measurements. | rule |
| C5 | `moonlight/api.py` redirects | Today an id without a page row is served "as today" or 404. 117 retired ids need a moved-to rule (old slug → new slug, 301). None exists. | code |
| C6 | `scripts/build_trials.py` `OT_RELEASE = "26.09"`; `moonlight/trials.sqlite` | The trials file is built from 26.09's links: 3,284 of its 255,279 links point at 59 retired ids. It needs a 26.12 rebuild. Not done here (it calls ClinicalTrials.gov). | data |
| C7 | `moonlight/fetch.py` `URL` | Old address stops after 31 Jan 2027 (§5). | code |
| C8 | `scripts/build_names.py` (`RELEASE = "26.09"`, old `ENDPOINT`), `scripts/probe_schema.py` (old URL, `iteration`) | Both stop on 26.12 / after 31 Jan. | code |
| C9 | `moonlight/ot_pin.json` | A 26.12 pin, after C1 to C5 pass. Not done (no pin). | data |
| C10 | `moonlight/fetch.py` `KNOWN_SOURCES` | New report source `Drugs@FDA` (5,820 reports, APPROVAL stage). In 26.12 it sits only on medicine→protein rows, never on a disease's own list, so it does not change regulator records. Whether to name it a regulator is Kashish's call. | rule |

The scratch patch to `build_pages.py` (C3), the only code patch made:

```diff
359c359,365
<     return sorted(wanted.items())
---
>     # OT1 SCRATCH PATCH: an id the copy does not hold (retired in this release)
>     # gets no row, instead of failing the whole build.
>     import sqlite3 as _s
>     _c = _s.connect(f"{(ROOT / 'moonlight' / 'moonlight_ot.sqlite').resolve().as_uri()}?mode=ro", uri=True)
>     _held = {r[0] for r in _c.execute("select id from disease")}
>     _c.close()
>     return sorted((i, s) for i, s in wanted.items() if i in _held)
```

## 1. Ids and names

**Counts (page ids = the 20,559 ids with a slug in `moonlight/addresses.json`):**

| | Number |
|---|---:|
| Diseases in 26.09 / 26.12 | 45,896 / 46,288 |
| All ids gone in 26.12 / new in 26.12 | 118 / 510 |
| Page ids retired (not in 26.12) | **117** (52 listed today, 65 unlisted) |
| … merged into a new id (26.12 `obsoleteTerms`) | 114 (94 get a new slug, 15 want the retired id's own slug, 5 merge into an id that already had a page) |
| … merged into an id that already had a page | 5 (included above) |
| … no replacement | 3 |
| DN1's stand-in list (3,597 ids with a medicine row): retired | 54 (DN1 found 54: same) |
| Page ids renamed (same id, new name) | 30 (29 would move their slug) |
| Page id turned into a measurement | 1: EFO_0803536 |
| New ids that get a page | 461 (scratch addresses) |

**Multiple sclerosis.**

| | 26.09 | 26.12 |
|---|---|---|
| EFO_0803536 "multiple sclerosis symptom measurement" | therapeutic areas `EFO_0001444, MONDO_0005046, MONDO_0005071, EFO_0000651`; listed page `multiple-sclerosis-symptom-measurement` (32 main Approved, 214 In trials) | areas `EFO_0001444` only: a measurement, so no page; `build_addresses` stops ("already has the address … but is now a measurement") |
| MONDO_0005301 "multiple sclerosis" | not in the release | back; `obsoleteTerms: EFO_0003885`; exact synonyms "Disseminated Sclerosis", "MS", …; new slug `multiple-sclerosis`; listed (34 main Approved, 36 on the tab, 145 In trials) |
| Live search "multiple sclerosis" (first hit) | old address: EFO_0803536 | new address: MONDO_0005301 |
| Redirect that follows | — | `/disease/multiple-sclerosis-symptom-measurement` → `/disease/multiple-sclerosis` (301): needs C5 and a decision, because EFO_0803536 is not retired, only a measurement |

**Redirects that follow, as the code stands:** none. `/disease/<old slug>` finds no row and answers 404. `/?disease=<old id>` has a slug but no page row, so it is "served as today" (a live page, which asks the old address and so ends on 31 Jan 2027). `/disease/<OLD_ID>` has no row and answers 404. Each line in the last column below is a 301 that a C5 rule would add.

**New ids whose slug is already held** (`build_addresses` stop "slug held"):

| New id | 26.12 name | Wanted slug | Held today by | Holder in 26.12 |
|---|---|---|---|---|
| HP_0012410 | Pure red cell aplasia | `pure-red-cell-aplasia` | MONDO_0001705 (pure red-cell aplasia) | still there (same name, two ids) |
| MONDO_0000466 | first-degree atrioventricular block | `first-degree-atrioventricular-block` | HP_0011705 (First degree atrioventricular block) | still there (same name, two ids) |
| MONDO_0000467 | second-degree atrioventricular block | `second-degree-atrioventricular-block` | HP_0011706 (Second degree atrioventricular block) | still there (same name, two ids) |
| MONDO_0000598 | aphasia | `aphasia` | HP_0002381 (Aphasia) | retired; merged into MONDO_0000598 |
| MONDO_0001286 | exotropia | `exotropia` | HP_0000577 (Exotropia) | retired; merged into MONDO_0001286 |
| MONDO_0001339 | portal vein thrombosis | `portal-vein-thrombosis` | HP_0030242 (Portal vein thrombosis) | retired; merged into MONDO_0001339 |
| MONDO_0002905 | mutism | `mutism` | HP_0002300 (Mutism) | retired; merged into MONDO_0002905 |
| MONDO_0002922 | pyoderma | `pyoderma` | HP_0000999 (Pyoderma) | retired; merged into MONDO_0002922 |
| MONDO_0009614 | methylmalonic aciduria, cblB type | `methylmalonic-aciduria-cblb-type` | EFO_0009074 (methylmalonic aciduria cblb type) | retired; merged into MONDO_0009614 |
| MONDO_0018824 | pyoderma gangrenosum | `pyoderma-gangrenosum` | EFO_0006835 (pyoderma gangrenosum) | retired; merged into MONDO_0018824 |
| MONDO_0020808 | testicular sertoli cell tumor | `testicular-sertoli-cell-tumor` | EFO_1000572 (Testicular Sertoli Cell Tumor) | retired; merged into MONDO_0020808 |
| MONDO_1010154 | adult hypophosphatasia | `adult-hypophosphatasia` | EFO_0021431 (adult hypophosphatasia) | retired; merged into MONDO_1010154 |
| MONDO_1010169 | infantile hypophosphatasia | `infantile-hypophosphatasia` | EFO_0021797 (infantile hypophosphatasia) | retired; merged into MONDO_1010169 |
| MONDO_1060180 | brain stem glioblastoma | `brain-stem-glioblastoma` | EFO_1000141 (Brain Stem Glioblastoma) | retired; merged into MONDO_1060180 |
| MONDO_1060199 | hemorrhagic stroke | `hemorrhagic-stroke` | EFO_0020921 (hemorrhagic stroke) | retired; merged into MONDO_1060199 |
| MONDO_1060204 | menstrual disorder | `menstrual-disorder` | EFO_0010270 (Menstrual disorder) | retired; merged into MONDO_1060204 |
| MONDO_7770003 | cystic fibrosis-related diabetes | `cystic-fibrosis-related-diabetes` | EFO_0801077 (cystic fibrosis-related diabetes) | retired; merged into MONDO_7770003 |
| MONDO_7770749 | kyphoscoliotic Ehlers-Danlos syndrome | `kyphoscoliotic-ehlers-danlos-syndrome` | EFO_0700133 (kyphoscoliotic Ehlers-Danlos syndrome) | retired; merged into MONDO_7770749 |

**Renamed page ids** (all keep their slug, because addresses never move; 29 make `build_addresses` stop):

| Id | 26.09 name | 26.12 name | Slug today (kept) | Slug the new name would give | build_addresses |
|---|---|---|---|---|---|
| HP_0006480 | Premature loss of teeth | Spontaneous tooth loss | `premature-loss-of-teeth` | `spontaneous-tooth-loss` | STOP (address would move) |
| HP_0010865 | Oppositional defiant disorder | Age-inappropriate oppositional behavior | `oppositional-defiant-disorder` | `age-inappropriate-oppositional-behavior` | STOP (address would move) |
| MONDO_0008090 | cyclic hematopoiesis | cyclic neutropenia | `cyclic-hematopoiesis` | `cyclic-neutropenia` | STOP (address would move) |
| MONDO_0009271 | geroderma osteodysplastica | geroderma osteodysplasticum | `geroderma-osteodysplastica` | `geroderma-osteodysplasticum` | STOP (address would move) |
| MONDO_0010829 | CARASIL syndrome | cerebral arteriopathy, autosomal recessive, with subcortical infarcts and leukoencephalopathy 2 | `carasil-syndrome` | `cerebral-arteriopathy-autosomal-recessive-with-subcortical-infarcts-and-leukoencephalopathy-2` | STOP (address would move) |
| MONDO_0011099 | human HOXA1 syndromes | HOXA1-related syndrome | `human-hoxa1-syndromes` | `hoxa1-related-syndrome` | STOP (address would move) |
| MONDO_0012873 | Ehlers-Danlos syndrome, spondylocheirodysplastic type | Ehlers-Danlos syndrome, spondylodysplastic type, 3 | `ehlers-danlos-syndrome-spondylocheirodysplastic-type` | `ehlers-danlos-syndrome-spondylodysplastic-type-3` | STOP (address would move) |
| MONDO_0012953 | colorectal cancer, susceptibility to, 10 | POLD1-related polyposis and colorectal cancer syndrome | `colorectal-cancer-susceptibility-to-10` | `pold1-related-polyposis-and-colorectal-cancer-syndrome` | STOP (address would move) |
| MONDO_0013805 | intellectual disability, autosomal dominant 13 | cortical dysplasia, complex, with other brain malformations 13 | `intellectual-disability-autosomal-dominant-13` | `cortical-dysplasia-complex-with-other-brain-malformations-13` | STOP (address would move) |
| MONDO_0014486 | intellectual disability, autosomal dominant 30 | intellectual developmental disorder, autosomal dominant 30, with speech delay and behavioral abnormalities | `intellectual-disability-autosomal-dominant-30` | `intellectual-developmental-disorder-autosomal-dominant-30-with-speech-delay-and-behavioral-abnormalities` | STOP (address would move) |
| MONDO_0014757 | macrothrombocytopenia-lymphedema-developmental delay-facial dysmorphism-camptodactyly syndrome | Takenouchi-Kosaki syndrome | `macrothrombocytopenia-lymphedema-developmental-delay-facial-dysmorphism-camptodactyly-syndrome` | `takenouchi-kosaki-syndrome` | STOP (address would move) |
| MONDO_0014904 | congenital disorder of glycosylation, type IAA | congenital disorder of glycosylation, type Iaa | `congenital-disorder-of-glycosylation-type-iaa` | same | passes |
| MONDO_0014996 | intellectual disability, autosomal recessive 58 | intellectual developmental disorder, autosomal recessive 58 | `intellectual-disability-autosomal-recessive-58` | `intellectual-developmental-disorder-autosomal-recessive-58` | STOP (address would move) |
| MONDO_0017389 | tetrahydrobiopterin-responsive hyperphenylalaninemia/phenylketonuria | tetrahydrobiopterin-responsive phenylketonuria | `tetrahydrobiopterin-responsive-hyperphenylalaninemia-phenylketonuria` | `tetrahydrobiopterin-responsive-phenylketonuria` | STOP (address would move) |
| MONDO_0020521 | Ehlers-Danlos syndrome type 7A | Ehlers-Danlos syndrome arthrochalasia type 1 | `ehlers-danlos-syndrome-type-7a` | `ehlers-danlos-syndrome-arthrochalasia-type-1` | STOP (address would move) |
| MONDO_0020738 | multiple benign circumferential skin creases on limbs 1 | skin creases, congenital symmetric circumferential, 1 | `multiple-benign-circumferential-skin-creases-on-limbs-1` | `skin-creases-congenital-symmetric-circumferential-1` | STOP (address would move) |
| MONDO_0030910 | intellectual disability, autosomal dominant 45 | intellectual developmental disorder, autosomal dominant 45 | `intellectual-disability-autosomal-dominant-45` | `intellectual-developmental-disorder-autosomal-dominant-45` | STOP (address would move) |
| MONDO_0030919 | intellectual disability, autosomal dominant 53 | intellectual developmental disorder, autosomal dominant 53 | `intellectual-disability-autosomal-dominant-53` | `intellectual-developmental-disorder-autosomal-dominant-53` | STOP (address would move) |
| MONDO_0030921 | intellectual disability, autosomal dominant 55, with seizures | intellectual developmental disorder, autosomal dominant 55, with seizures | `intellectual-disability-autosomal-dominant-55-with-seizures` | `intellectual-developmental-disorder-autosomal-dominant-55-with-seizures` | STOP (address would move) |
| MONDO_0030947 | neurodegeneration, childhood-onset, with hypotonia, respiratory insufficiency, and brain imaging abnormalities | neuronal ceroid lipofuscinosis 15 | `neurodegeneration-childhood-onset-with-hypotonia-respiratory-insufficiency-and-brain-imaging-abnormalities` | `neuronal-ceroid-lipofuscinosis-15` | STOP (address would move) |
| MONDO_0032659 | mucocutaneous ulceration, chronic | autoinflammatory disease, familial, Behcet-like-3 | `mucocutaneous-ulceration-chronic` | `autoinflammatory-disease-familial-behcet-like-3` | STOP (address would move) |
| MONDO_0054861 | intellectual disability, autosomal recessive 63 | intellectual developmental disorder, autosomal recessive 63 | `intellectual-disability-autosomal-recessive-63` | `intellectual-developmental-disorder-autosomal-recessive-63` | STOP (address would move) |
| MONDO_0100009 | structural congenital heart disease, multiple types - GATA4 | GATA4-related congenital heart disease with or without pancreatic hypoplasia or diabetes | `structural-congenital-heart-disease-multiple-types-gata4` | `gata4-related-congenital-heart-disease-with-or-without-pancreatic-hypoplasia-or-diabetes` | STOP (address would move) |
| MONDO_0100089 | GATA1-Related X-Linked Cytopenia | GATA1-related cytopenia | `gata1-related-x-linked-cytopenia` | `gata1-related-cytopenia` | STOP (address would move) |
| MONDO_0100100 | SELENON-related myopathy | congenital myopathy 3 with rigid spine | `selenon-related-myopathy` | `congenital-myopathy-3-with-rigid-spine` | STOP (address would move) |
| MONDO_0100540 | GATA6-related congenital heart disease with or without pancreatic agenesis or neonatal diabetes | GATA6-related congenital heart disease with or without pancreatic hypoplasia or diabetes | `gata6-related-congenital-heart-disease-with-or-without-pancreatic-agenesis-or-neonatal-diabetes` | `gata6-related-congenital-heart-disease-with-or-without-pancreatic-hypoplasia-or-diabetes` | STOP (address would move) |
| MONDO_0100586 | B3GALT6-congenital disorder of glycosylation | B3GALT6-related congenital disorder of glycosylation | `b3galt6-congenital-disorder-of-glycosylation` | `b3galt6-related-congenital-disorder-of-glycosylation` | STOP (address would move) |
| MONDO_0800446 | bleeding diathesis due to thromboxane synthesis deficiency | bleeding diathesis due to thromboxane A2 receptor variants | `bleeding-diathesis-due-to-thromboxane-synthesis-deficiency` | `bleeding-diathesis-due-to-thromboxane-a2-receptor-variants` | STOP (address would move) |
| OBA_1000312 | vitamin D metabolic process quality | vitamin D metabolic process characteristic | `vitamin-d-metabolic-process-quality` | `vitamin-d-metabolic-process-characteristic` | STOP (address would move) |
| OBA_2040037 | trait in response to platinum | trait in response to platinum atom | `trait-in-response-to-platinum` | `trait-in-response-to-platinum-atom` | STOP (address would move) |

**Every retired page id** (listed first), with new id, name, slug and redirect:

| Old id | Old name | Old slug | Listed today | New id | New name (26.12) | New slug | Slug note | Redirect that follows |
|---|---|---|---|---|---|---|---|---|
| EFO_0000266 | aortic stenosis | `aortic-stenosis` | yes | MONDO_0042981 | aortic valve stenosis | `aortic-valve-stenosis` | new slug | `/disease/aortic-stenosis` → `/disease/aortic-valve-stenosis` (301) |
| EFO_0003759 | pervasive developmental disorder - not otherwise specified | `pervasive-developmental-disorder-not-otherwise-specified` | yes | MONDO_0016052 | atypical autism | `atypical-autism` | new slug | `/disease/pervasive-developmental-disorder-not-otherwise-specified` → `/disease/atypical-autism` (301) |
| EFO_0003826 | salivary gland neoplasm | `salivary-gland-neoplasm` | yes | MONDO_0021357 | tumor of salivary gland | `tumor-of-salivary-gland` | new slug | `/disease/salivary-gland-neoplasm` → `/disease/tumor-of-salivary-gland` (301) |
| EFO_0003837 | calcification | `calcification` | yes | MONDO_0002123 | calcinosis | `calcinosis` | new slug | `/disease/calcification` → `/disease/calcinosis` (301) |
| EFO_0003967 | vascular sarcoma | `vascular-sarcoma` | yes | MONDO_0002095 | vascular cancer | `vascular-cancer` | new slug | `/disease/vascular-sarcoma` → `/disease/vascular-cancer` (301) |
| EFO_0004149 | neuropathy | `neuropathy` | yes | MONDO_0005244 | peripheral neuropathy | `peripheral-neuropathy` | new slug | `/disease/neuropathy` → `/disease/peripheral-neuropathy` (301) |
| EFO_0004199 | dysplastic nevus | `dysplastic-nevus` | yes | MONDO_0007964 | melanoma, cutaneous malignant, susceptibility to, 2 | `melanoma-cutaneous-malignant-susceptibility-to-2` | new slug | `/disease/dysplastic-nevus` → `/disease/melanoma-cutaneous-malignant-susceptibility-to-2` (301) |
| EFO_0004229 | Dupuytren Contracture | `dupuytren-contracture` | yes | MONDO_0006345 | palmar fibromatosis | `palmar-fibromatosis` | new slug | `/disease/dupuytren-contracture` → `/disease/palmar-fibromatosis` (301) |
| EFO_0004230 | endometrial neoplasm | `endometrial-neoplasm` | yes | MONDO_0021251 | endometrium neoplasm | `endometrium-neoplasm` | new slug | `/disease/endometrial-neoplasm` → `/disease/endometrium-neoplasm` (301) |
| EFO_0004251 | myeloproliferative disorder | `myeloproliferative-disorder` | yes | MONDO_0020076 | myeloproliferative neoplasm | `myeloproliferative-neoplasm` | new slug | `/disease/myeloproliferative-disorder` → `/disease/myeloproliferative-neoplasm` (301) |
| EFO_0004269 | cardiac arrhythmia | `cardiac-arrhythmia` | yes | MONDO_0007263 | cardiac rhythm disease | `cardiac-rhythm-disease` | new slug | `/disease/cardiac-arrhythmia` → `/disease/cardiac-rhythm-disease` (301) |
| EFO_0005757 | vaginal inflammation | `vaginal-inflammation` | yes | MONDO_0002234 | vaginitis | `vaginitis` | new slug | `/disease/vaginal-inflammation` → `/disease/vaginitis` (301) |
| EFO_0005878 | vitamin deficiency | `vitamin-deficiency` | yes | MONDO_0024298 | vitamin deficiency disorder | `vitamin-deficiency-disorder` | new slug | `/disease/vitamin-deficiency` → `/disease/vitamin-deficiency-disorder` (301) |
| EFO_0006461 | ovarian granulosa tumour | `ovarian-granulosa-tumour` | yes | MONDO_0023283 | ovarian granulosa cell tumor | `ovarian-granulosa-cell-tumor` | new slug | `/disease/ovarian-granulosa-tumour` → `/disease/ovarian-granulosa-cell-tumor` (301) |
| EFO_0006835 | pyoderma gangrenosum | `pyoderma-gangrenosum` | yes | MONDO_0018824 | pyoderma gangrenosum | `pyoderma-gangrenosum` | STOP: wants the retired id's own slug | same slug passes to the new id |
| EFO_0007299 | hemorrhagic fever with renal syndrome | `hemorrhagic-fever-with-renal-syndrome` | yes | MONDO_0005784 | hantavirus hemorrhagic fever with renal syndrome | `hantavirus-hemorrhagic-fever-with-renal-syndrome` | new slug | `/disease/hemorrhagic-fever-with-renal-syndrome` → `/disease/hantavirus-hemorrhagic-fever-with-renal-syndrome` (301) |
| EFO_0007411 | Orthomyxoviridae infectious disease | `orthomyxoviridae-infectious-disease` | yes | MONDO_0005812 | influenza | `influenza` | new slug | `/disease/orthomyxoviridae-infectious-disease` → `/disease/influenza` (301) |
| EFO_0007459 | pyruvate decarboxylase deficiency | `pyruvate-decarboxylase-deficiency` | yes | MONDO_0019169 | pyruvate dehydrogenase deficiency | `pyruvate-dehydrogenase-deficiency` | new slug | `/disease/pyruvate-decarboxylase-deficiency` → `/disease/pyruvate-dehydrogenase-deficiency` (301) |
| EFO_0008559 | American trypanosomiasis | `american-trypanosomiasis` | yes | MONDO_0001444 | Chagas disease | `chagas-disease` | new slug | `/disease/american-trypanosomiasis` → `/disease/chagas-disease` (301) |
| EFO_0008572 | malnutrition | `malnutrition` | yes | MONDO_0006873 | nutritional deficiency disease | `nutritional-deficiency-disease` | new slug | `/disease/malnutrition` → `/disease/nutritional-deficiency-disease` (301) |
| EFO_0008618 | Medullary Cystic Kidney Disease Type II | `medullary-cystic-kidney-disease-type-ii` | yes | MONDO_0008073 | familial juvenile hyperuricemic nephropathy type 1 | `familial-juvenile-hyperuricemic-nephropathy-type-1` | new slug | `/disease/medullary-cystic-kidney-disease-type-ii` → `/disease/familial-juvenile-hyperuricemic-nephropathy-type-1` (301) |
| EFO_0009086 | arteriosclerosis | `arteriosclerosis` | yes | MONDO_0002277 | arteriosclerosis disorder | `arteriosclerosis-disorder` | new slug | `/disease/arteriosclerosis` → `/disease/arteriosclerosis-disorder` (301) |
| EFO_0009316 | protein c deficiency | `protein-c-deficiency` | yes | MONDO_0019145 | hereditary thrombophilia due to congenital protein C deficiency | `hereditary-thrombophilia-due-to-congenital-protein-c-deficiency` | new slug | `/disease/protein-c-deficiency` → `/disease/hereditary-thrombophilia-due-to-congenital-protein-c-deficiency` (301) |
| EFO_0009429 | Mycobacterium infection | `mycobacterium-infection` | yes | MONDO_0020590 | mycobacterial infectious disease | `mycobacterial-infectious-disease` | new slug | `/disease/mycobacterium-infection` → `/disease/mycobacterial-infectious-disease` (301) |
| EFO_0010830 | lobular capilliary hemangioma | `lobular-capilliary-hemangioma` | yes | MONDO_0022096 | pyogenic granuloma | `pyogenic-granuloma` | new slug | `/disease/lobular-capilliary-hemangioma` → `/disease/pyogenic-granuloma` (301) |
| EFO_0020921 | hemorrhagic stroke | `hemorrhagic-stroke` | yes | MONDO_1060199 | hemorrhagic stroke | `hemorrhagic-stroke` | STOP: wants the retired id's own slug | same slug passes to the new id |
| EFO_0700065 | hereditary ATTR amyloidosis | `hereditary-attr-amyloidosis` | yes | MONDO_0007100 | familial amyloid neuropathy | `familial-amyloid-neuropathy` | new slug | `/disease/hereditary-attr-amyloidosis` → `/disease/familial-amyloid-neuropathy` (301) |
| EFO_0801077 | cystic fibrosis-related diabetes | `cystic-fibrosis-related-diabetes` | yes | MONDO_7770003 | cystic fibrosis-related diabetes | `cystic-fibrosis-related-diabetes` | STOP: wants the retired id's own slug | same slug passes to the new id |
| EFO_1000016 | anaplastic lung carcinoma | `anaplastic-lung-carcinoma` | yes | MONDO_0003050 | lung large cell carcinoma | `lung-large-cell-carcinoma` | new slug | `/disease/anaplastic-lung-carcinoma` → `/disease/lung-large-cell-carcinoma` (301) |
| EFO_1000069 | Adamantinomatous Craniopharyngioma | `adamantinomatous-craniopharyngioma` | yes | MONDO_0002787 | adamantinous craniopharyngioma | `adamantinous-craniopharyngioma` | new slug | `/disease/adamantinomatous-craniopharyngioma` → `/disease/adamantinous-craniopharyngioma` (301) |
| EFO_1000082 | Anaplastic (Malignant) Meningioma | `anaplastic-malignant-meningioma` | yes | MONDO_0020635 | anaplastic meningioma | `anaplastic-meningioma` | new slug | `/disease/anaplastic-malignant-meningioma` → `/disease/anaplastic-meningioma` (301) |
| EFO_1000643 | infantile epileptic encephalopathy | `infantile-epileptic-encephalopathy` | yes | MONDO_0800491 | early-infantile DEE | `early-infantile-dee` | new slug | `/disease/infantile-epileptic-encephalopathy` → `/disease/early-infantile-dee` (301) |
| EFO_1000822 | ascorbic acid deficiency | `ascorbic-acid-deficiency` | yes | MONDO_0009412 | scurvy | `scurvy` | new slug | `/disease/ascorbic-acid-deficiency` → `/disease/scurvy` (301) |
| EFO_1000869 | chronic interstitial cystitis | `chronic-interstitial-cystitis` | yes | MONDO_0018301 | interstitial cystitis | `interstitial-cystitis` | new slug | `/disease/chronic-interstitial-cystitis` → `/disease/interstitial-cystitis` (301) |
| EFO_1001005 | Klatskin's tumor | `klatskins-tumor` | yes | MONDO_0003345 | hilar cholangiocarcinoma | `hilar-cholangiocarcinoma` | new slug | `/disease/klatskins-tumor` → `/disease/hilar-cholangiocarcinoma` (301) |
| EFO_1001017 | limited scleroderma | `limited-scleroderma` | yes | MONDO_0016358 | limited cutaneous systemic sclerosis | `limited-cutaneous-systemic-sclerosis` | new slug | `/disease/limited-scleroderma` → `/disease/limited-cutaneous-systemic-sclerosis` (301) |
| EFO_1001106 | pigmented villonodular synovitis | `pigmented-villonodular-synovitis` | yes | MONDO_0024686 | tenosynovial giant cell tumor, diffuse type | `tenosynovial-giant-cell-tumor-diffuse-type` | new slug | `/disease/pigmented-villonodular-synovitis` → `/disease/tenosynovial-giant-cell-tumor-diffuse-type` (301) |
| EFO_1001248 | non-alcoholic fatty liver | `non-alcoholic-fatty-liver` | yes | MONDO_0013209 | metabolic dysfunction-associated steatotic liver disease | `metabolic-dysfunction-associated-steatotic-liver-disease` | new slug | `/disease/non-alcoholic-fatty-liver` → `/disease/metabolic-dysfunction-associated-steatotic-liver-disease` (301) |
| EFO_1001271 | Atrophic Vaginitis | `atrophic-vaginitis` | yes | MONDO_0001410 | postmenopausal atrophic vaginitis | `postmenopausal-atrophic-vaginitis` | new slug | `/disease/atrophic-vaginitis` → `/disease/postmenopausal-atrophic-vaginitis` (301) |
| EFO_1001311 | End Stage Liver Disease | `end-stage-liver-disease` | yes | MONDO_0100193 | chronic liver failure | `chronic-liver-failure` | new slug | `/disease/end-stage-liver-disease` → `/disease/chronic-liver-failure` (301) |
| EFO_1001321 | extrinsic allergic alveolitis | `extrinsic-allergic-alveolitis` | yes | MONDO_0017853 | hypersensitivity pneumonitis | `hypersensitivity-pneumonitis` | new slug | `/disease/extrinsic-allergic-alveolitis` → `/disease/hypersensitivity-pneumonitis` (301) |
| EFO_1001332 | Giant Lymph Node Hyperplasia | `giant-lymph-node-hyperplasia` | yes | MONDO_0015564 | Castleman disease | `castleman-disease` | new slug | `/disease/giant-lymph-node-hyperplasia` → `/disease/castleman-disease` (301) |
| EFO_1001350 | Immunoblastic Lymphadenopathy | `immunoblastic-lymphadenopathy` | yes | MONDO_0004977 | angioimmunoblastic T-cell lymphoma | `angioimmunoblastic-t-cell-lymphoma` | new slug | `/disease/immunoblastic-lymphadenopathy` → `/disease/angioimmunoblastic-t-cell-lymphoma` (301) |
| EFO_1001352 | Kartagener Syndrome | `kartagener-syndrome` | yes | MONDO_0016575 | primary ciliary dyskinesia | `primary-ciliary-dyskinesia` | new slug | `/disease/kartagener-syndrome` → `/disease/primary-ciliary-dyskinesia` (301) |
| EFO_1001373 | Multiple Organ Failure | `multiple-organ-failure` | yes | MONDO_0043726 | multiple organ dysfunction syndrome | `multiple-organ-dysfunction-syndrome` | new slug | `/disease/multiple-organ-failure` → `/disease/multiple-organ-dysfunction-syndrome` (301) |
| EFO_1001474 | pneumococcal pneumonia | `pneumococcal-pneumonia` | yes | MONDO_0005972 | streptococcal pneumonia | `streptococcal-pneumonia` | new slug | `/disease/pneumococcal-pneumonia` → `/disease/streptococcal-pneumonia` (301) |
| EFO_1001904 | oral mucositis | `oral-mucositis` | yes | MONDO_0004842 | stomatitis | `stomatitis` | new slug | `/disease/oral-mucositis` → `/disease/stomatitis` (301) |
| EFO_1001941 | bronchioloalveolar carcinoma | `bronchioloalveolar-carcinoma` | yes | MONDO_0004991 | minimally invasive lung adenocarcinoma | `minimally-invasive-lung-adenocarcinoma` | new slug | `/disease/bronchioloalveolar-carcinoma` → `/disease/minimally-invasive-lung-adenocarcinoma` (301) |
| HP_0000999 | Pyoderma | `pyoderma` | yes | MONDO_0002922 | pyoderma | `pyoderma` | STOP: wants the retired id's own slug | same slug passes to the new id |
| HP_0002381 | Aphasia | `aphasia` | yes | MONDO_0000598 | aphasia | `aphasia` | STOP: wants the retired id's own slug | same slug passes to the new id |
| HP_0030242 | Portal vein thrombosis | `portal-vein-thrombosis` | yes | MONDO_0001339 | portal vein thrombosis | `portal-vein-thrombosis` | STOP: wants the retired id's own slug | same slug passes to the new id |
| MONDO_0020250 | autosomal dominant optic atrophy | `autosomal-dominant-optic-atrophy` | yes | — | — | — | no replacement | none: no replacement (404) |
| EFO_0000625 | nevus | `nevus` | no | MONDO_0005073 | melanocytic nevus | `melanocytic-nevus` | new slug | `/disease/nevus` → `/disease/melanocytic-nevus` (301) |
| EFO_0005560 | hereditary multiple exostoses | `hereditary-multiple-exostoses` | no | MONDO_0005508 | hereditary multiple osteochondromas | `hereditary-multiple-osteochondromas` | new slug | `/disease/hereditary-multiple-exostoses` → `/disease/hereditary-multiple-osteochondromas` (301) |
| EFO_0007373 | mixed cell type cancer | `mixed-cell-type-cancer` | no | MONDO_0005853 | malignant mixed neoplasm | `malignant-mixed-neoplasm` | new slug | `/disease/mixed-cell-type-cancer` → `/disease/malignant-mixed-neoplasm` (301) |
| EFO_0007540 | animal viral hepatitis | `animal-viral-hepatitis` | no | MONDO_0006011 | viral hepatitis | `viral-hepatitis` | new slug | `/disease/animal-viral-hepatitis` → `/disease/viral-hepatitis` (301) |
| EFO_0009014 | 3-methylglutaconic aciduria with cataracts, neurologic involvement, and neutropenia | `3-methylglutaconic-aciduria-with-cataracts-neurologic-involvement-and-neutropenia` | no | MONDO_0014561 | 3-methylglutaconic aciduria, type VIIB | `3-methylglutaconic-aciduria-type-viib` | new slug | `/disease/3-methylglutaconic-aciduria-with-cataracts-neurologic-involvement-and-neutropenia` → `/disease/3-methylglutaconic-aciduria-type-viib` (301) |
| EFO_0009017 | Autosomal recessive spastic paraplegia type 57 | `autosomal-recessive-spastic-paraplegia-type-57` | no | MONDO_0014295 | hereditary spastic paraplegia 57 | `hereditary-spastic-paraplegia-57` | new slug | `/disease/autosomal-recessive-spastic-paraplegia-type-57` → `/disease/hereditary-spastic-paraplegia-57` (301) |
| EFO_0009060 | Spinocerebellar ataxia type 43 | `spinocerebellar-ataxia-type-43` | no | MONDO_0014867 | spinocerebellar ataxia 43 | `spinocerebellar-ataxia-43` | new slug | `/disease/spinocerebellar-ataxia-type-43` → `/disease/spinocerebellar-ataxia-43` (301) |
| EFO_0009074 | methylmalonic aciduria cblb type | `methylmalonic-aciduria-cblb-type` | no | MONDO_0009614 | methylmalonic aciduria, cblB type | `methylmalonic-aciduria-cblb-type` | STOP: wants the retired id's own slug | same slug passes to the new id |
| EFO_0009075 | neuropathy, hereditary motor and sensory, type vib | `neuropathy-hereditary-motor-and-sensory-type-vib` | no | MONDO_0014671 | neuropathy, hereditary motor and sensory, type 6B | `neuropathy-hereditary-motor-and-sensory-type-6b` | new slug | `/disease/neuropathy-hereditary-motor-and-sensory-type-vib` → `/disease/neuropathy-hereditary-motor-and-sensory-type-6b` (301) |
| EFO_0009079 | white-sutton syndrome | `white-sutton-syndrome` | no | MONDO_0014606 | intellectual disability-microcephaly-strabismus-behavioral abnormalities syndrome | `intellectual-disability-microcephaly-strabismus-behavioral-abnormalities-syndrome` | new slug | `/disease/white-sutton-syndrome` → `/disease/intellectual-disability-microcephaly-strabismus-behavioral-abnormalities-syndrome` (301) |
| EFO_0009081 | Heterotaxia | `heterotaxia` | no | MONDO_0018677 | visceral heterotaxy | `visceral-heterotaxy` | new slug | `/disease/heterotaxia` → `/disease/visceral-heterotaxy` (301) |
| EFO_0009118 | female reproductive endometrioid cancer | `female-reproductive-endometrioid-cancer` | no | MONDO_0002480 | endometrioid tumor | `endometrioid-tumor` | new slug | `/disease/female-reproductive-endometrioid-cancer` → `/disease/endometrioid-tumor` (301) |
| EFO_0009136 | heterotaxy, visceral, x-linked | `heterotaxy-visceral-x-linked` | no | MONDO_0010607 | heterotaxy, visceral, 1, X-linked | `heterotaxy-visceral-1-x-linked` | new slug | `/disease/heterotaxy-visceral-x-linked` → `/disease/heterotaxy-visceral-1-x-linked` (301) |
| EFO_0009144 | Lethal neonatal spasticity-epileptic encephalopathy syndrome | `lethal-neonatal-spasticity-epileptic-encephalopathy-syndrome` | no | MONDO_0013784 | neonatal-onset encephalopathy with rigidity and seizures | `neonatal-onset-encephalopathy-with-rigidity-and-seizures` | new slug | `/disease/lethal-neonatal-spasticity-epileptic-encephalopathy-syndrome` → `/disease/neonatal-onset-encephalopathy-with-rigidity-and-seizures` (301) |
| EFO_0009145 | limb-girdle muscular dystrophy-dystroglycanopathy, type c1 | `limb-girdle-muscular-dystrophy-dystroglycanopathy-type-c1` | no | MONDO_0012248 | autosomal recessive limb-girdle muscular dystrophy type 2K | `autosomal-recessive-limb-girdle-muscular-dystrophy-type-2k` | new slug | `/disease/limb-girdle-muscular-dystrophy-dystroglycanopathy-type-c1` → `/disease/autosomal-recessive-limb-girdle-muscular-dystrophy-type-2k` (301) |
| EFO_0009153 | lymphedema, hereditary, iii | `lymphedema-hereditary-iii` | no | MONDO_0014797 | lymphatic malformation 6 | `lymphatic-malformation-6` | new slug | `/disease/lymphedema-hereditary-iii` → `/disease/lymphatic-malformation-6` (301) |
| EFO_0009162 | charcot-marie-tooth disease, axonal, type 2t | `charcot-marie-tooth-disease-axonal-type-2t` | no | MONDO_0044640 | Charcot-Marie-Tooth disease type 2T | `charcot-marie-tooth-disease-type-2t` | new slug | `/disease/charcot-marie-tooth-disease-axonal-type-2t` → `/disease/charcot-marie-tooth-disease-type-2t` (301) |
| EFO_0009295 | polyarteritis nodosa, childhoood-onset | `polyarteritis-nodosa-childhoood-onset` | no | MONDO_0014306 | deficiency of adenosine deaminase 2 | `deficiency-of-adenosine-deaminase-2` | new slug | `/disease/polyarteritis-nodosa-childhoood-onset` → `/disease/deficiency-of-adenosine-deaminase-2` (301) |
| EFO_0009296 | mutyh-associated polyposis | `mutyh-associated-polyposis` | no | MONDO_0012041 | familial adenomatous polyposis 2 | `familial-adenomatous-polyposis-2` | new slug | `/disease/mutyh-associated-polyposis` → `/disease/familial-adenomatous-polyposis-2` (301) |
| EFO_0010267 | autosomal dominant intermediate Charcot-Marie-Tooth disease type G | `autosomal-dominant-intermediate-charcot-marie-tooth-disease-type-g` | no | MONDO_0036484 | Charcot-Marie-Tooth disease, dominant intermediate G | `charcot-marie-tooth-disease-dominant-intermediate-g` | new slug | `/disease/autosomal-dominant-intermediate-charcot-marie-tooth-disease-type-g` → `/disease/charcot-marie-tooth-disease-dominant-intermediate-g` (301) |
| EFO_0010270 | Menstrual disorder | `menstrual-disorder` | no | MONDO_1060204 | menstrual disorder | `menstrual-disorder` | STOP: wants the retired id's own slug | same slug passes to the new id |
| EFO_0010644 | Developmental delay with variable intellectual impairment and behavioural abnormalities | `developmental-delay-with-variable-intellectual-impairment-and-behavioural-abnormalities` | no | MONDO_0032745 | developmental delay with variable intellectual impairment and behavioral abnormalities | `developmental-delay-with-variable-intellectual-impairment-and-behavioral-abnormalities` | new slug | `/disease/developmental-delay-with-variable-intellectual-impairment-and-behavioural-abnormalities` → `/disease/developmental-delay-with-variable-intellectual-impairment-and-behavioral-abnormalities` (301) |
| EFO_0021431 | adult hypophosphatasia | `adult-hypophosphatasia` | no | MONDO_1010154 | adult hypophosphatasia | `adult-hypophosphatasia` | STOP: wants the retired id's own slug | same slug passes to the new id |
| EFO_0021797 | infantile hypophosphatasia | `infantile-hypophosphatasia` | no | MONDO_1010169 | infantile hypophosphatasia | `infantile-hypophosphatasia` | STOP: wants the retired id's own slug | same slug passes to the new id |
| EFO_0700103 | trichorhinophalangeal syndrome type I or III | `trichorhinophalangeal-syndrome-type-i-or-iii` | no | MONDO_0008596 | trichorhinophalangeal syndrome type I | `trichorhinophalangeal-syndrome-type-i` | new slug | `/disease/trichorhinophalangeal-syndrome-type-i-or-iii` → `/disease/trichorhinophalangeal-syndrome-type-i` (301) |
| EFO_0700104 | inborn disorder of gamma-aminobutyric acid metabolism | `inborn-disorder-of-gamma-aminobutyric-acid-metabolism` | no | MONDO_0000698 | gamma-amino butyric acid metabolism disorder | `gamma-amino-butyric-acid-metabolism-disorder` | new slug | `/disease/inborn-disorder-of-gamma-aminobutyric-acid-metabolism` → `/disease/gamma-amino-butyric-acid-metabolism-disorder` (301) |
| EFO_0700105 | myoclonic epilepsy of infancy | `myoclonic-epilepsy-of-infancy` | no | MONDO_0100566 | myoclonic epilepsy in infancy | `myoclonic-epilepsy-in-infancy` | new slug | `/disease/myoclonic-epilepsy-of-infancy` → `/disease/myoclonic-epilepsy-in-infancy` (301) |
| EFO_0700106 | hypomyelination-hypogonadotropic hypogonadism-hypodontia syndrome | `hypomyelination-hypogonadotropic-hypogonadism-hypodontia-syndrome` | no | MONDO_0011897 | leukodystrophy, hypomyelinating, 7, with or without oligodontia and/or hypogonadotropic hypogonadism | `leukodystrophy-hypomyelinating-7-with-or-without-oligodontia-and-or-hypogonadotropic-hypogonadism` | new slug | `/disease/hypomyelination-hypogonadotropic-hypogonadism-hypodontia-syndrome` → `/disease/leukodystrophy-hypomyelinating-7-with-or-without-oligodontia-and-or-hypogonadotropic-hypogonadism` (301) |
| EFO_0700133 | kyphoscoliotic Ehlers-Danlos syndrome | `kyphoscoliotic-ehlers-danlos-syndrome` | no | MONDO_7770749 | kyphoscoliotic Ehlers-Danlos syndrome | `kyphoscoliotic-ehlers-danlos-syndrome` | STOP: wants the retired id's own slug | same slug passes to the new id |
| EFO_1000090 | Appendix Goblet Cell Carcinoid | `appendix-goblet-cell-carcinoid` | no | MONDO_0018017 | goblet cell carcinoma | `goblet-cell-carcinoma` | new slug | `/disease/appendix-goblet-cell-carcinoid` → `/disease/goblet-cell-carcinoma` (301) |
| EFO_1000111 | Benign Kidney Neoplasm | `benign-kidney-neoplasm` | no | MONDO_0002513 | kidney benign neoplasm | `kidney-benign-neoplasm` | new slug | `/disease/benign-kidney-neoplasm` → `/disease/kidney-benign-neoplasm` (301) |
| EFO_1000118 | Benign Renal Pelvis Neoplasm | `benign-renal-pelvis-neoplasm` | no | MONDO_0021467 | benign neoplasm of renal pelvis | `benign-neoplasm-of-renal-pelvis` | new slug | `/disease/benign-renal-pelvis-neoplasm` → `/disease/benign-neoplasm-of-renal-pelvis` (301) |
| EFO_1000141 | Brain Stem Glioblastoma | `brain-stem-glioblastoma` | no | MONDO_1060180 | brain stem glioblastoma | `brain-stem-glioblastoma` | STOP: wants the retired id's own slug | same slug passes to the new id |
| EFO_1000213 | Cystic Nephroma | `cystic-nephroma` | no | MONDO_0002385 | benign cystic nephroma | `benign-cystic-nephroma` | new slug | `/disease/cystic-nephroma` → `/disease/benign-cystic-nephroma` (301) |
| EFO_1000572 | Testicular Sertoli Cell Tumor | `testicular-sertoli-cell-tumor` | no | MONDO_0020808 | testicular sertoli cell tumor | `testicular-sertoli-cell-tumor` | STOP: wants the retired id's own slug | same slug passes to the new id |
| EFO_1000622 | VIP-Producing Neuroendocrine Tumor | `vip-producing-neuroendocrine-tumor` | no | MONDO_0019960 | VIPoma | `vipoma` | new slug | `/disease/vip-producing-neuroendocrine-tumor` → `/disease/vipoma` (301) |
| EFO_1000638 | Isaacs syndrome | `isaacs-syndrome` | no | MONDO_0016227 | hereditary episodic ataxia | `hereditary-episodic-ataxia` | new slug | `/disease/isaacs-syndrome` → `/disease/hereditary-episodic-ataxia` (301) |
| EFO_1000806 | angiomyoma | `angiomyoma` | no | MONDO_0006646 | angioleiomyoma | `angioleiomyoma` | new slug | `/disease/angiomyoma` → `/disease/angioleiomyoma` (301) |
| EFO_1000817 | apparent mineralocorticoid excess syndrome | `apparent-mineralocorticoid-excess-syndrome` | no | MONDO_0009025 | apparent mineralocorticoid excess | `apparent-mineralocorticoid-excess` | new slug | `/disease/apparent-mineralocorticoid-excess-syndrome` → `/disease/apparent-mineralocorticoid-excess` (301) |
| EFO_1000947 | gastric outlet obstruction | `gastric-outlet-obstruction` | no | MONDO_0001561 | pyloric stenosis | `pyloric-stenosis` | new slug | `/disease/gastric-outlet-obstruction` → `/disease/pyloric-stenosis` (301) |
| EFO_1000952 | glycogen storage disease VIII | `glycogen-storage-disease-viii` | no | MONDO_0010598 | glycogen storage disease IXa1 | `glycogen-storage-disease-ixa1` | new slug | `/disease/glycogen-storage-disease-viii` → `/disease/glycogen-storage-disease-ixa1` (301) |
| EFO_1000968 | hydrophthalmos | `hydrophthalmos` | no | MONDO_0020366 | congenital glaucoma | `congenital-glaucoma` | new slug | `/disease/hydrophthalmos` → `/disease/congenital-glaucoma` (301) |
| EFO_1001002 | kernicterus | `kernicterus` | no | MONDO_0018477 | bilirubin encephalopathy | `bilirubin-encephalopathy` | new slug | `/disease/kernicterus` → `/disease/bilirubin-encephalopathy` (301) |
| EFO_1001151 | renal glycosuria | `renal-glycosuria` | no | MONDO_0009297 | familial renal glucosuria | `familial-renal-glucosuria` | new slug | `/disease/renal-glycosuria` → `/disease/familial-renal-glucosuria` (301) |
| EFO_1001197 | subependymal glioma | `subependymal-glioma` | no | MONDO_0007667 | subependymoma | `subependymoma` | new slug | `/disease/subependymal-glioma` → `/disease/subependymoma` (301) |
| EFO_1001257 | acute erythroblastic leukemia | `acute-erythroblastic-leukemia` | no | MONDO_0017858 | acute erythroid leukemia | `acute-erythroid-leukemia` | new slug | `/disease/acute-erythroblastic-leukemia` → `/disease/acute-erythroid-leukemia` (301) |
| EFO_1001369 | Meningomyelocele | `meningomyelocele` | no | MONDO_0017069 | spina bifida cystica | `spina-bifida-cystica` | new slug | `/disease/meningomyelocele` → `/disease/spina-bifida-cystica` (301) |
| EFO_1001477 | Systemic capillary leak syndrome | `systemic-capillary-leak-syndrome` | no | MONDO_0001956 | capillary leak syndrome | `capillary-leak-syndrome` | new slug | `/disease/systemic-capillary-leak-syndrome` → `/disease/capillary-leak-syndrome` (301) |
| EFO_1001826 | Poroma | `poroma` | no | MONDO_0006738 | eccrine acrospiroma | `eccrine-acrospiroma` | new slug | `/disease/poroma` → `/disease/eccrine-acrospiroma` (301) |
| EFO_1001971 | thyroid gland sarcoma | `thyroid-gland-sarcoma` | no | MONDO_0003028 | thyroid sarcoma | `thyroid-sarcoma` | new slug | `/disease/thyroid-gland-sarcoma` → `/disease/thyroid-sarcoma` (301) |
| EFO_1001985 | congenital fibrosis of the extraocular muscles | `congenital-fibrosis-of-the-extraocular-muscles` | no | MONDO_0007614 | congenital fibrosis of extraocular muscles | `congenital-fibrosis-of-extraocular-muscles` | new slug | `/disease/congenital-fibrosis-of-the-extraocular-muscles` → `/disease/congenital-fibrosis-of-extraocular-muscles` (301) |
| EFO_1002004 | drug hypersensitivity syndrome | `drug-hypersensitivity-syndrome` | no | MONDO_0015340 | drug rash with eosinophilia and systemic symptoms | `drug-rash-with-eosinophilia-and-systemic-symptoms` | new slug | `/disease/drug-hypersensitivity-syndrome` → `/disease/drug-rash-with-eosinophilia-and-systemic-symptoms` (301) |
| EFO_1002024 | streptococcal pharyngitis | `streptococcal-pharyngitis` | no | MONDO_0021783 | streptococcal sore throat | `streptococcal-sore-throat` | new slug | `/disease/streptococcal-pharyngitis` → `/disease/streptococcal-sore-throat` (301) |
| HP_0000577 | Exotropia | `exotropia` | no | MONDO_0001286 | exotropia | `exotropia` | STOP: wants the retired id's own slug | same slug passes to the new id |
| HP_0002300 | Mutism | `mutism` | no | MONDO_0002905 | mutism | `mutism` | STOP: wants the retired id's own slug | same slug passes to the new id |
| HP_0007476 | Anhidrotic ectodermal dysplasia | `anhidrotic-ectodermal-dysplasia` | no | — | — | — | no replacement | none: no replacement (404) |
| MONDO_0008002 | mirror movements 1 | `mirror-movements-1` | no | MONDO_0100515 | mirror movements 1 and/or agenesis of the corpus callosum | `mirror-movements-1-and-or-agenesis-of-the-corpus-callosum` | already had this slug in 26.09 | `/disease/mirror-movements-1` → `/disease/mirror-movements-1-and-or-agenesis-of-the-corpus-callosum` (301) |
| MONDO_0011271 | rigid spine muscular dystrophy 1 | `rigid-spine-muscular-dystrophy-1` | no | — | — | — | no replacement | none: no replacement (404) |
| MONDO_0019398 | desmin-related myopathy with Mallory body-like inclusions | `desmin-related-myopathy-with-mallory-body-like-inclusions` | no | MONDO_0100100 | congenital myopathy 3 with rigid spine | `selenon-related-myopathy` | already had this slug in 26.09 | `/disease/desmin-related-myopathy-with-mallory-body-like-inclusions` → `/disease/selenon-related-myopathy` (301) |
| MONDO_0030528 | immunodeficiency 93 and hypertrophic cardiomyopathy | `immunodeficiency-93-and-hypertrophic-cardiomyopathy` | no | MONDO_0100432 | FNIP1-associated syndrome | `fnip1-associated-syndrome` | already had this slug in 26.09 | `/disease/immunodeficiency-93-and-hypertrophic-cardiomyopathy` → `/disease/fnip1-associated-syndrome` (301) |
| MONDO_0034021 | spondylodysplastic Ehlers-Danlos syndrome | `spondylodysplastic-ehlers-danlos-syndrome` | no | MONDO_0007526 | Ehlers-Danlos syndrome, spondylodysplastic type | `ehlers-danlos-syndrome-spondylodysplastic-type` | already had this slug in 26.09 | `/disease/spondylodysplastic-ehlers-danlos-syndrome` → `/disease/ehlers-danlos-syndrome-spondylodysplastic-type` (301) |
| MONDO_0035551 | cathepsin a-related arteriopathy-strokes-leukoencephalopathy | `cathepsin-a-related-arteriopathy-strokes-leukoencephalopathy` | no | MONDO_0980711 | brain small vessel disease 6 with leukoencephalopathy | `brain-small-vessel-disease-6-with-leukoencephalopathy` | new slug | `/disease/cathepsin-a-related-arteriopathy-strokes-leukoencephalopathy` → `/disease/brain-small-vessel-disease-6-with-leukoencephalopathy` (301) |
| MONDO_0975834 | immunodeficiency 128 | `immunodeficiency-128` | no | MONDO_0800136 | non-severe combined immunodeficiency due to COPG1 deficiency | `non-severe-combined-immunodeficiency-due-to-copg1-deficiency` | new slug | `/disease/immunodeficiency-128` → `/disease/non-severe-combined-immunodeficiency-due-to-copg1-deficiency` (301) |
| MONDO_0976228 | immunodeficiency 132b | `immunodeficiency-132b` | no | MONDO_0100513 | TRAF3 haploinsufficiency | `traf3-haploinsufficiency` | already had this slug in 26.09 | `/disease/immunodeficiency-132b` → `/disease/traf3-haploinsufficiency` (301) |
| Orphanet_251262 | Familial osteochondritis dissecans | `familial-osteochondritis-dissecans` | no | MONDO_0100462 | short stature and advanced bone age, with or without early-onset osteoarthritis and/or osteochondritis dissecans | `short-stature-and-advanced-bone-age-with-or-without-early-onset-osteoarthritis-and-or-osteochondritis-dissecans` | new slug | `/disease/familial-osteochondritis-dissecans` → `/disease/short-stature-and-advanced-bone-age-with-or-without-early-onset-osteoarthritis-and-or-osteochondritis-dissecans` (301) |

## 2. Approvals removed and added

| Level | 26.09 | 26.12 | Removed | Added | Diseases changed |
|---|---:|---:|---:|---:|---:|
| Database: (medicine form, disease) rows at APPROVAL (`clinical_indication`) | 10,952 | 10,065 | 1,835 | 948 | 752 |
| … of the removed, the same pair under the merged id | | | 94 | | |
| Diseases with any APPROVAL row | 1,313 | 1,396 | | | |
| Pages: main Approved cards, Moonlight's rules (20,444 pages on both) | 5,275 | 5,528 | 264 | 517 | 384 |

The 25 pages with the biggest change in the main Approved list:

| Disease | Main Approved cards gone | Main Approved cards new |
|---|---|---|
| diabetes mellitus (MONDO_0005015) | 19: Candesartan cilexetil, Telmisartan, Chlorthalidone, Valsartan, Ramipril, Duloxetine, Olmesartan medoxomil, Omega-3-acid ethyl esters, Lisinopril anhydrous, Felodipine, Amlodipine, Quinapril, Prazosin, Atenolol, Dasiglucagon, Hydrochlorothiazide, Fenofibrate, Verapamil, Benazepril | 6: Vildagliptin, Ertugliflozin, Canagliflozin anhydrous, Empagliflozin, Dulaglutide, Tirzepatide |
| cancer (MONDO_0004992) | 17: Palonosetron, Fosaprepitant, Darbepoetin alfa, Clonidine, Aprepitant, Netupitant, Samarium sm 153 lexidronam pentasodium, Epoetin theta, Epoetin beta, Nabilone, Dolasetron, Granisetron, Amifampridine, Erdafitinib, Ondansetron, Dronabinol, Metoclopramide | 7: Trastuzumab, Samarium lexidronam pentasodium, Selpercatinib, Padeliporfin, Carmustine, Olaparib, Doxorubicin |
| hemorrhage (MP_0001914) | 5: Celecoxib, Prasugrel, Diclofenac, Tipranavir, Misoprostol | 17: Vonicog alfa, Turoctocog alfa, Simoctocog alfa, Eptacog alfa (activated), Nonacog beta pegol, Coagulation factor ix recombinant human, Andexanet alfa, Octocog alfa, Efmoroctocog alfa, Coagulation factor x human, Antihemophilic factor, pegylated (mw 20000) human sequence recombinant, Eftrenonacog alfa, Lonoctocog alfa, Damoctocog alfa pegol, Turoctocog alfa pegol, Albutrepenonacog alfa, Eptacog beta (activated) |
| drug dependence (MONDO_0005303) | 14: Acetaminophen, Caffeine, Lisdexamfetamine, Tramadol, Hydrocodone, Aspirin, Butorphanol, Hydromorphone, Butalbital, Codeine, Meperidine, Dextroamphetamine, Oxycodone, Morphine | 0: — |
| stroke disorder (MONDO_0005098) | 10: Candesartan cilexetil, Eplerenone, Torsemide, Celecoxib, Olmesartan medoxomil, Quinapril, Aliskiren, Azilsartan medoxomil, Propranolol, Nebivolol | 1: Colchicine |
| neoplasm (MONDO_0005070) | 6: Palonosetron, Testosterone cypionate, Netupitant, Testosterone undecanoate, Amifampridine, Testosterone | 5: Nivolumab, Durvalumab, Tagraxofusp, Trastuzumab deruxtecan, Selpercatinib |
| colorectal cancer (MONDO_0005575) | 0: — | 9: Cetuximab, Gimeracil, Ramucirumab, Capecitabine, Ipilimumab, Oteracil, Tegafur, Encorafenib, Fruquintinib |
| prostate cancer (MONDO_0008315) | 1: Radium ra 223 dichloride | 8: Niraparib, Fluciclovine, Radium dichloride, Abiraterone, Talazoparib, Gozetotide, Piflufolastat, Docetaxel anhydrous |
| infection (EFO_0000544) | 2: Sarecycline, Dimethyl sulfoxide | 6: Posaconazole, Delafloxacin, Vaborbactam, Cefiderocol, Enmetazobactam, Ceftaroline fosamil |
| ventilator-associated pneumonia (EFO_1001865) | 0: — | 8: Imipenem anhydrous, Aztreonam, Avibactam, Ceftolozane, Relebactam anhydrous, Tazobactam, Ceftazidime, Cilastatin |
| gastric cancer (MONDO_0001056) | 0: — | 8: Trifluridine, Trastuzumab, Gimeracil, Capecitabine, Oteracil, Tegafur, Tipiracil, Trastuzumab deruxtecan |
| non-small cell lung carcinoma (MONDO_0005233) | 1: Aumolertinib | 6: Dabrafenib, Trametinib, Binimetinib, Encorafenib, Cemiplimab, Trastuzumab deruxtecan |
| breast cancer (MONDO_0007254) | 1: Denosumab | 6: Bevacizumab, Elacestrant, Datopotamab deruxtecan, Inavolisib, Imlunestrant, Olaparib |
| coronary artery disorder (MONDO_0005010) | 3: Thallous chloride tl 201, Rubidium chloride rb 82, Technetium tc 99m sestamibi | 4: Colchicine, Rubidium chloride, Thallous chloride, Technetium sestamibi |
| juvenile idiopathic arthritis (MONDO_0011429) | 1: Etodolac | 5: Anakinra, Secukinumab, Baricitinib, Tofacitinib, Upadacitinib |
| Pain (HP_0012531) | 3: Samarium sm 153 lexidronam pentasodium, Naloxegol, Prasterone | 3: Phenylephrine, Samarium lexidronam pentasodium, Butorphanol |
| acute lymphoblastic leukemia (MONDO_0004967) | 0: — | 6: Crisantaspase, Asparaginase, Tisagenlecleucel, Brexucabtagene autoleucel, Obecabtagene autoleucel, Imatinib |
| HIV infectious disease (MONDO_0005109) | 5: Epoetin alfa, Ganciclovir, Rifabutin, Azithromycin, Isoniazid | 0: — |
| renal cell adenocarcinoma (MONDO_0005549) | 0: — | 5: Bevacizumab, Tivozanib, Axitinib, Cabozantinib, Avelumab |
| ST Elevation Myocardial Infarction (EFO_0008585) | 0: — | 5: Fondaparinux, Enoxaparin sodium, Prasugrel, Clopidogrel, Aspirin |
| colorectal carcinoma (MONDO_0024331) | 0: — | 5: Trifluridine, Ipilimumab, Regorafenib, Tipiracil, Encorafenib |
| orchitis (MONDO_0006882) | 5: Testosterone enanthate, Testosterone cypionate, Methyltestosterone, Testosterone undecanoate, Testosterone | 0: — |
| macular degeneration (MONDO_0003004) | 0: — | 5: Bevacizumab, Ranibizumab, Aflibercept, Brolucizumab, Faricimab |
| chronic rhinosinusitis with nasal polyps (EFO_1002029) | 0: — | 5: Omalizumab, Mepolizumab, Dupilumab, Tezepelumab, Depemokimab |
| follicular lymphoma (MONDO_0018906) | 0: — | 5: Rituximab, Idelalisib, Tisagenlecleucel, Zanubrutinib, Epcoritamab |

### The ten audited diseases, in full

Every Approved-tab card on either release, and where it sits. "main" is the main Approved list; the boxes are the folded boxes. Multiple sclerosis compares EFO_0803536 (26.09) with MONDO_0005301 (26.12).

**pulmonary arterial hypertension (MONDO_0015924)**

| Medicine | 26.09 page | 26.12 page | Changed |
|---|---|---|---|
| Ambrisentan (CHEMBL1111) | main | main |  |
| Beraprost (CHEMBL1207745) | no-regulator box | no-regulator box |  |
| Bosentan (CHEMBL957) | main | main |  |
| Epoprostenol (CHEMBL1139) | main | main |  |
| Iloprost (CHEMBL494) | main | main |  |
| Macitentan (CHEMBL2103873) | main | main |  |
| Nitric Oxide (CHEMBL1200689) | red box | red box |  |
| Riociguat (CHEMBL2107834) | main | main |  |
| Selexipag (CHEMBL238804) | main | main |  |
| Sildenafil (CHEMBL192) | main | main |  |
| Sotatercept (CHEMBL1743073) | main | main |  |
| Tadalafil (CHEMBL779) | main | main |  |
| Tolazoline (CHEMBL770) | wider box | wider box |  |
| Treprostinil (CHEMBL1237119) | main | main |  |

**Huntington disease (MONDO_0007739)**

| Medicine | 26.09 page | 26.12 page | Changed |
|---|---|---|---|
| Atomoxetine (CHEMBL641) | red box | - | **yes** |
| Guanfacine (CHEMBL862) | red box | - | **yes** |
| Ioflupane (CHEMBL1945778) | wider box | wider box |  |
| Lisdexamfetamine (CHEMBL1201222) | red box | - | **yes** |
| Methylphenidate (CHEMBL796) | red box | - | **yes** |
| Penicillamine (CHEMBL1430) | wider box | wider box |  |
| Tetrabenazine (CHEMBL117785) | main | main |  |
| Trientine (CHEMBL609) | wider box | wider box |  |
| Valbenazine (CHEMBL2364639) | main | main |  |
| Zinc Acetate Anhydrous (CHEMBL1200928) | wider box | wider box |  |

**limb-girdle muscular dystrophy (MONDO_0016971)**

| Medicine | 26.09 page | 26.12 page | Changed |
|---|---|---|---|
| (no Approved cards on either release) | | | |

**IgA glomerulonephritis (MONDO_0005342)**

| Medicine | 26.09 page | 26.12 page | Changed |
|---|---|---|---|
| Atacicept (CHEMBL1742986) | main | main |  |
| Atrasentan (CHEMBL9194) | main | main |  |
| Budesonide (CHEMBL1370) | main | main |  |
| Chlorothiazide (CHEMBL842) | wider box | wider box |  |
| Chlorthalidone (CHEMBL1055) | wider box | wider box |  |
| Hydrochlorothiazide (CHEMBL435) | wider box | wider box |  |
| Iptacopan (CHEMBL4594448) | main | main |  |
| Pegcetacoplan (CHEMBL4298211) | - | wider box | **yes** |
| Sibeprenlimab (CHEMBL4594614) | main | main |  |
| Sparsentan (CHEMBL539423) | main | main |  |

**neuromyelitis optica (MONDO_0019100)**

| Medicine | 26.09 page | 26.12 page | Changed |
|---|---|---|---|
| Amifampridine (CHEMBL354077) | wider box | - | **yes** |
| Eculizumab (CHEMBL1201828) | no-regulator box | main | **yes** |
| Inebilizumab (CHEMBL2109334) | main | main |  |
| Ravulizumab (CHEMBL3989986) | main | main |  |
| Regramostim (CHEMBL2107881) | wider box | - | **yes** |
| Satralizumab (CHEMBL3833307) | main | main |  |

**essential tremor (MONDO_0003233)**

| Medicine | 26.09 page | 26.12 page | Changed |
|---|---|---|---|
| Ioflupane (CHEMBL1945778) | wider box | wider box |  |
| Penicillamine (CHEMBL1430) | wider box | wider box |  |
| Primidone (CHEMBL856) | main | main |  |
| Propranolol (CHEMBL27) | main | main |  |
| Tetrabenazine (CHEMBL117785) | wider box (red) | - | **yes** |
| Trientine (CHEMBL609) | wider box | wider box |  |
| Valbenazine (CHEMBL2364639) | wider box | wider box |  |
| Zinc Acetate Anhydrous (CHEMBL1200928) | wider box | wider box |  |

**AL amyloidosis (MONDO_0019438)**

| Medicine | 26.09 page | 26.12 page | Changed |
|---|---|---|---|
| Acoramidis (CHEMBL3940890) | - | wider box | **yes** |
| Amifampridine (CHEMBL354077) | wider box | - | **yes** |
| Daratumumab (CHEMBL1743007) | main | main |  |
| Diflunisal (CHEMBL898) | - | wider box | **yes** |
| Eplontersen (CHEMBL4594334) | - | wider box | **yes** |
| Inotersen (CHEMBL4297770) | wider box | wider box |  |
| Ixazomib (CHEMBL2141296) | wider box | - | **yes** |
| Patisiran (CHEMBL3989987) | wider box | wider box |  |
| Regramostim (CHEMBL2107881) | wider box | - | **yes** |
| Tafamidis (CHEMBL2103837) | red box | red box |  |
| Vutrisiran (CHEMBL4594511) | - | wider box | **yes** |

**autosomal dominant polycystic kidney disease (MONDO_0004691)**

| Medicine | 26.09 page | 26.12 page | Changed |
|---|---|---|---|
| Tolvaptan (CHEMBL344159) | main | main |  |

**multiple sclerosis symptom measurement (EFO_0803536) → multiple sclerosis (MONDO_0005301)**

| Medicine | 26.09 page | 26.12 page | Changed |
|---|---|---|---|
| Alemtuzumab (CHEMBL1201587) | main | main |  |
| Azathioprine (CHEMBL1542) | - | main | **yes** |
| Baclofen (CHEMBL701) | main | main |  |
| Cladribine (CHEMBL1619) | main | main |  |
| Corticotropin (CHEMBL1201610) | main | main |  |
| Dalfampridine (CHEMBL284348) | main | main |  |
| Dantrolene (CHEMBL1201288) | main | main |  |
| Dexamethasone (CHEMBL384467) | main | main |  |
| Dimethyl Fumarate (CHEMBL2107333) | main | main |  |
| Diroximel Fumarate (CHEMBL3989944) | main | main |  |
| Fingolimod (CHEMBL314854) | main | main |  |
| Glatiramer Acetate (CHEMBL1201507) | main | main |  |
| Interferon BETA-1A (CHEMBL1201562) | main | main |  |
| Interferon BETA-1B (CHEMBL1201563) | main | main |  |
| Leflunomide (CHEMBL960) | no-regulator box | - | **yes** |
| Lincomycin (CHEMBL1447) | red box | main | **yes** |
| Methylprednisolone (CHEMBL650) | main | main |  |
| Methylprednisolone Hemisuccinate (CHEMBL1201265) | main | main |  |
| Mitoxantrone (CHEMBL58) | main | main |  |
| Monomethyl Fumarate (CHEMBL589586) | main | main |  |
| Mycophenolic Acid (CHEMBL866) | main | main |  |
| Natalizumab (CHEMBL1201607) | main | main |  |
| Ocrelizumab (CHEMBL2108041) | main | main |  |
| Ofatumumab (CHEMBL1201836) | main | main |  |
| Ozanimod (CHEMBL3707247) | main | main |  |
| Peginterferon BETA-1A (CHEMBL2108677) | main | main |  |
| Ponesimod (CHEMBL1096146) | main | main |  |
| Prednisolone (CHEMBL131) | main | main |  |
| Prednisolone Acetate (CHEMBL1152) | main | main |  |
| Prednisolone Phosphoric Acid (CHEMBL1201231) | main | main |  |
| Prednisone (CHEMBL635) | main | main |  |
| Siponimod (CHEMBL2336071) | main | main |  |
| Sodium PHOSPHATE, DIBASIC, Anhydrous (CHEMBL1060) | no-regulator box | - | **yes** |
| Tegomil Fumarate (CHEMBL5314544) | narrower box | narrower box |  |
| Teriflunomide (CHEMBL973) | main | main |  |
| Tolebrutinib (CHEMBL4650323) | - | narrower box | **yes** |
| Triamcinolone Acetonide (CHEMBL1504) | main | main |  |
| Ublituximab (CHEMBL2108354) | main | main |  |

**cystic fibrosis (MONDO_0009061)**

| Medicine | 26.09 page | 26.12 page | Changed |
|---|---|---|---|
| Acetylcysteine (CHEMBL600) | main | main |  |
| Azithromycin (CHEMBL529) | red box | - | **yes** |
| Aztreonam (CHEMBL158) | main | main |  |
| Colistimethate (CHEMBL6067483) | main | main |  |
| Dornase Alfa (CHEMBL1201431) | main | main |  |
| Elexacaftor (CHEMBL4298128) | main | main |  |
| Interferon GAMMA-1B (CHEMBL1201564) | no-regulator box | - | **yes** |
| Ivacaftor (CHEMBL2010601) | main | main |  |
| Levofloxacin Anhydrous (CHEMBL33) | main | main |  |
| Lumacaftor (CHEMBL2103870) | main | main |  |
| Mannitol (CHEMBL689) | main | main |  |
| N-monoacetylcystine (CHEMBL4297406) | - | no-regulator box | **yes** |
| Phytonadione (CHEMBL1550) | main | main |  |
| Tezacaftor (CHEMBL3544914) | main | main |  |
| Tobramycin (CHEMBL1747) | main | main |  |
| Vanzacaftor (CHEMBL5314934) | main | main |  |

## 3. Hand lists against 26.12

**How each entry was tested.** For every entry I built its disease page with Moonlight's own code (`api.clues`, as `build_pages.py` does) twice on the 26.12 copy, once with the full list and once with that one entry removed. **Redundant**: the page is identical without it. **Still needed**: the page changes without it. **Wrong under 26.12**: it names an id 26.12 retires or turns into a measurement, and the fact it records now belongs to another id (or is gone there). **Unclear**: could not be tested page by page. The same test on 26.09 gives an effect for every entry except C-219 and source_overrides #57 (both givosiran on acute hepatic porphyria, already no change on 26.09) and the broad_groups list (not tested: its ids are wider groups, not pages). Entries with no `id` in their file (left_out, wider_labels, source_overrides) are named `<list>#<place in the file>`.

The evidence line gives the disease's own list in each release ("APPROVAL DailyMed" = an approval row whose regulator report sources are DailyMed) and where the card sits on each page.

| List | Entries | Redundant | Wrong under 26.12 | Still needed | Unclear |
|---|---:|---:|---:|---:|---:|
| corrections | 157 | 72 | 1 | 84 | 0 |
| left_out | 61 | 6 | 0 | 55 | 0 |
| approvals | 39 | 15 | 0 | 24 | 0 |
| confirmed | 38 | 6 | 1 | 31 | 0 |
| limits | 7 | 0 | 0 | 7 | 0 |
| withdrawals | 6 | 1 | 0 | 5 | 0 |
| wider_labels | 6 | 0 | 0 | 6 | 0 |
| source_overrides | 57 | 7 | 0 | 50 | 0 |
| hidden_descriptions | 1 | 0 | 0 | 1 | 0 |
| pmda_summaries | 54 | 8 | 0 | 46 | 0 |
| diagnostic | 13 | 0 | 0 | 1 | 12 |
| trial_link_drops | 549 | 4 | 1 | 544 | 0 |

The 12 "unclear" diagnostic entries are the `"*"` (every page) entries; each would need a page-by-page run over every page that shows the medicine.

**Trial drop list** (built into the trials file, not tested on a page): a drop removes a register-name link, which is made when a trial's condition equals the disease's own name. So each drop was read against 26.12's disease names and 26.12's own trial links. All 549 pairs are absent from today's trials file (the drops work on 26.09).

### Every entry

| List | Entry | Medicine | Disease | Verdict | Evidence (one line) |
|---|---|---|---|---|---|
| corrections | C-195 | Lincomycin (CHEMBL1447) | multiple sclerosis symptom measurement (EFO_0803536) | wrong under 26.12 | EFO_0803536 becomes a measurement in 26.12 (no page); 26.12 lists lincomycin as APPROVAL (FDA) for MONDO_0005301 multiple sclerosis and the card is on that page's Approved tab: the red line must follow to MONDO_0005301 |
| corrections | C-003 | Lisdexamfetamine (CHEMBL1201222) | Alzheimer disease (MONDO_0004975) | redundant | 26.09: APPROVAL PMDA; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-004 | Methylphenidate (CHEMBL796) | Alzheimer disease (MONDO_0004975) | redundant | 26.09: APPROVAL PMDA; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-005 | Atomoxetine (CHEMBL641) | Huntington disease (MONDO_0007739) | redundant | 26.09: APPROVAL PMDA; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-006 | Guanfacine (CHEMBL862) | Huntington disease (MONDO_0007739) | redundant | 26.09: APPROVAL PMDA; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-007 | Lisdexamfetamine (CHEMBL1201222) | Huntington disease (MONDO_0007739) | redundant | 26.09: APPROVAL PMDA; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: New clues; the 26.12 page is identical without the entry |
| corrections | C-008 | Methylphenidate (CHEMBL796) | Huntington disease (MONDO_0007739) | redundant | 26.09: APPROVAL PMDA; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-009 | Atomoxetine (CHEMBL641) | atopic eczema (MONDO_0004980) | redundant | 26.09: APPROVAL PMDA; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-010 | Guanfacine (CHEMBL862) | atopic eczema (MONDO_0004980) | redundant | 26.09: APPROVAL PMDA; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-011 | Lisdexamfetamine (CHEMBL1201222) | atopic eczema (MONDO_0004980) | redundant | 26.09: APPROVAL PMDA; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-012 | Methylphenidate (CHEMBL796) | atopic eczema (MONDO_0004980) | redundant | 26.09: APPROVAL PMDA; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-023 | Deferoxamine (CHEMBL556) | hemochromatosis (EFO_1000642) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-035 | Cholestyramine (CHEMBL1201625) | hypothyroidism (MONDO_0005420) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-036 | Fenofibrate (CHEMBL672) | hypothyroidism (MONDO_0005420) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-037 | Mecasermin (CHEMBL1201716) | hypothyroidism (MONDO_0005420) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-038 | Omega-3-acid ethyl esters (CHEMBL1200711) | hypothyroidism (MONDO_0005420) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-040 | Butalbital (CHEMBL454) | migraine disorder (MONDO_0005277) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: New clues; the 26.12 page is identical without the entry |
| corrections | C-041 | Fentanyl (CHEMBL596) | migraine disorder (MONDO_0005277) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-043 | Guanidine (CHEMBL821) | myasthenia gravis (MONDO_0009688) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: New clues; the 26.12 page is identical without the entry |
| corrections | C-044 | Pralidoxime (CHEMBL1420) | myasthenia gravis (MONDO_0009688) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: New clues; the 26.12 page is identical without the entry |
| corrections | C-045 | Trientine (CHEMBL609) | rheumatoid arthritis (MONDO_0008383) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-047 | Fenofibric acid (CHEMBL981) | type 2 diabetes mellitus (MONDO_0005148) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-049 | Prasterone (CHEMBL90593) | rheumatoid arthritis (MONDO_0008383) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-066 | Ofloxacin (CHEMBL4) | acne (MONDO_0011438) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-070 | Cladribine (CHEMBL1619) | anemia (MONDO_0002280) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-071 | Felbamate (CHEMBL1094) | anemia (MONDO_0002280) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-074 | Pentostatin (CHEMBL1580) | anemia (MONDO_0002280) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-075 | Candesartan cilexetil (CHEMBL1014) | angina pectoris (EFO_0003913) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-076 | Chlorthalidone (CHEMBL1055) | angina pectoris (EFO_0003913) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-077 | Hydrochlorothiazide (CHEMBL435) | angina pectoris (EFO_0003913) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-085 | Griseofulvin (CHEMBL562) | candidiasis (MONDO_0002026) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-086 | Ceftaroline fosamil (CHEMBL501122) | chronic kidney disease (MONDO_0005300) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-087 | Oseltamivir (CHEMBL1229) | chronic kidney disease (MONDO_0005300) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-092 | Buspirone (CHEMBL49) | depressive disorder (MONDO_0002050) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: New clues; the 26.12 page is identical without the entry |
| corrections | C-093 | Lisdexamfetamine (CHEMBL1201222) | glaucoma (MONDO_0005041) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-094 | Doxorubicin (CHEMBL53463) | heart failure (MONDO_0005252) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-095 | Olmesartan medoxomil (CHEMBL1200692) | heart failure (MONDO_0005252) | redundant | 26.09: APPROVAL DailyMed; 26.12: PHASE_3; card on 26.09 page: red box; on 26.12 page: In trials; the 26.12 page is identical without the entry |
| corrections | C-100 | Clindamycin phosphate (CHEMBL3184512) | irritable bowel syndrome (MONDO_0005052) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-102 | Candesartan cilexetil (CHEMBL1014) | myocardial infarction (MONDO_0005068) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: New clues; the 26.12 page is identical without the entry |
| corrections | C-103 | Doxazosin (CHEMBL707) | myocardial infarction (MONDO_0005068) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: New clues; the 26.12 page is identical without the entry |
| corrections | C-104 | Hydrochlorothiazide (CHEMBL435) | myocardial infarction (MONDO_0005068) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-105 | Nadolol (CHEMBL521606) | myocardial infarction (MONDO_0005068) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: New clues; the 26.12 page is identical without the entry |
| corrections | C-106 | Olmesartan medoxomil (CHEMBL1200692) | myocardial infarction (MONDO_0005068) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: New clues; the 26.12 page is identical without the entry |
| corrections | C-107 | Spironolactone (CHEMBL1393) | myocardial infarction (MONDO_0005068) | redundant | 26.09: APPROVAL DailyMed; 26.12: PHASE_3; card on 26.09 page: red box; on 26.12 page: In trials; the 26.12 page is identical without the entry |
| corrections | C-108 | Torsemide (CHEMBL1148) | myocardial infarction (MONDO_0005068) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-109 | Amifampridine (CHEMBL354077) | nervous system neoplasm (MONDO_0021248) | redundant | 26.09: APPROVAL EMA Human Drugs; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-110 | Posaconazole (CHEMBL1397) | neutropenia (MONDO_0001475) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-111 | Prasterone (CHEMBL90593) | osteoarthritis (MONDO_0005178) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-112 | Celecoxib (CHEMBL118) | peptic ulcer disease (MONDO_0004247) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: New clues; the 26.12 page is identical without the entry |
| corrections | C-113 | Dexamethasone (CHEMBL384467) | peptic ulcer disease (MONDO_0004247) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-114 | Dexamethasone phosphoric acid (CHEMBL1201302) | peptic ulcer disease (MONDO_0004247) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-115 | Prednisolone (CHEMBL131) | peptic ulcer disease (MONDO_0004247) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-116 | Prednisone (CHEMBL635) | peptic ulcer disease (MONDO_0004247) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-117 | Chlorothiazide (CHEMBL842) | preeclampsia (MONDO_0005081) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-118 | Chlorthalidone (CHEMBL1055) | preeclampsia (MONDO_0005081) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-120 | Indapamide (CHEMBL406) | preeclampsia (MONDO_0005081) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-121 | Metolazone (CHEMBL878) | preeclampsia (MONDO_0005081) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-122 | Spironolactone (CHEMBL1393) | preeclampsia (MONDO_0005081) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-123 | Triamterene (CHEMBL585) | preeclampsia (MONDO_0005081) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-124 | Penicillamine (CHEMBL1430) | spondylitis (MONDO_0003937) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-125 | Ziprasidone (CHEMBL708) | ventricular tachycardia (MONDO_0005477) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-136 | Dicumarol (CHEMBL1466) | hemophilia A (MONDO_0010602) | redundant | 26.09: not listed; 26.12: not listed; card on 26.09 page: wider box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-189 | Candesartan cilexetil (CHEMBL1014) | type 2 diabetes mellitus (MONDO_0005148) | redundant | 26.09: not listed; 26.12: not listed; card on 26.09 page: wider box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-190 | Olmesartan medoxomil (CHEMBL1200692) | type 2 diabetes mellitus (MONDO_0005148) | redundant | 26.09: not listed; 26.12: not listed; card on 26.09 page: wider box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-191 | Atenolol (CHEMBL24) | type 2 diabetes mellitus (MONDO_0005148) | redundant | 26.09: not listed; 26.12: not listed; card on 26.09 page: wider box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-192 | Chlorthalidone (CHEMBL1055) | type 2 diabetes mellitus (MONDO_0005148) | redundant | 26.09: not listed; 26.12: not listed; card on 26.09 page: wider box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-193 | Hydrochlorothiazide (CHEMBL435) | type 2 diabetes mellitus (MONDO_0005148) | redundant | 26.09: PHASE_2; 26.12: not listed; card on 26.09 page: wider box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-194 | Lisinopril anhydrous (CHEMBL1237) | type 2 diabetes mellitus (MONDO_0005148) | redundant | 26.09: UNKNOWN; 26.12: not listed; card on 26.09 page: wider box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-202 | Mannitol (CHEMBL689) | chronic obstructive pulmonary disease (MONDO_0005002) | redundant | 26.09: PHASE_1_2; 26.12: not listed; card on 26.09 page: narrower box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-203 | Codeine (CHEMBL485) | migraine disorder (MONDO_0005277) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-204 | Pseudoephedrine (CHEMBL1590) | migraine disorder (MONDO_0005277) | redundant | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-291 | Ezogabine (CHEMBL41355) | Behcet disease (MONDO_0007191) | redundant | 26.09: APPROVAL; 26.12: UNKNOWN; card on 26.09 page: red box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-311 | Tetrabenazine (CHEMBL117785) | essential tremor (MONDO_0003233) | redundant | 26.09: not listed; 26.12: not listed; card on 26.09 page: wider box; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| corrections | C-001 | Atomoxetine (CHEMBL641) | Alzheimer disease (MONDO_0004975) | still needed | 26.09: APPROVAL PMDA; 26.12: PHASE_3; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| corrections | C-002 | Guanfacine (CHEMBL862) | Alzheimer disease (MONDO_0004975) | still needed | 26.09: APPROVAL PMDA; 26.12: PHASE_3; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| corrections | C-013 | Pacritinib (CHEMBL2035187) | acquired polycythemia vera (MONDO_0009891) | still needed | 26.09: APPROVAL FDA; 26.12: APPROVAL FDA; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-014 | Pacritinib (CHEMBL2035187) | erythroid neoplasm (MONDO_0020703) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: narrower box; the 26.12 page changes without the entry |
| corrections | C-015 | Pacritinib (CHEMBL2035187) | familial polycythemia (MONDO_0001115) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: narrower box; the 26.12 page changes without the entry |
| corrections | C-016 | Pacritinib (CHEMBL2035187) | hereditary disorder of connective tissue (MONDO_0023603) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: narrower box; the 26.12 page changes without the entry |
| corrections | C-017 | Momelotinib (CHEMBL1078178) | acquired polycythemia vera (MONDO_0009891) | still needed | 26.09: APPROVAL FDA; 26.12: APPROVAL FDA; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-018 | Momelotinib (CHEMBL1078178) | erythroid neoplasm (MONDO_0020703) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: narrower box; the 26.12 page changes without the entry |
| corrections | C-019 | Momelotinib (CHEMBL1078178) | familial polycythemia (MONDO_0001115) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: narrower box; the 26.12 page changes without the entry |
| corrections | C-020 | Momelotinib (CHEMBL1078178) | hereditary disorder of connective tissue (MONDO_0023603) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: narrower box; the 26.12 page changes without the entry |
| corrections | C-021 | Momelotinib (CHEMBL1078178) | essential thrombocythemia (MONDO_0005029) | still needed | 26.09: APPROVAL FDA; 26.12: APPROVAL FDA; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-022 | Momelotinib (CHEMBL1078178) | thrombocytosis disease (MONDO_0002249) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: narrower box; the 26.12 page changes without the entry |
| corrections | C-024 | Tafamidis (CHEMBL2103837) | AL amyloidosis (MONDO_0019438) | still needed | 26.09: APPROVAL FDA; 26.12: APPROVAL FDA; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-039 | Hydroxyurea (CHEMBL467) | melanoma (MONDO_0005105) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-042 | Amifampridine (CHEMBL354077) | myasthenia gravis (MONDO_0009688) | still needed | 26.09: APPROVAL DailyMed/FDA; 26.12: APPROVAL FDA; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-046 | Fenofibrate (CHEMBL672) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-048 | Ticagrelor (CHEMBL398435) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.12 page: wider box; the 26.12 page changes without the entry |
| corrections | C-067 | Chlorambucil (CHEMBL515) | acute lymphoblastic leukemia (MONDO_0004967) | still needed | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.12 page: narrower box; the 26.12 page changes without the entry |
| corrections | C-068 | Plerixafor (CHEMBL18442) | acute lymphoblastic leukemia (MONDO_0004967) | still needed | 26.09: APPROVAL DailyMed; 26.12: PHASE_1; card on 26.12 page: wider box; the 26.12 page changes without the entry |
| corrections | C-069 | Tagraxofusp (CHEMBL4297573) | acute myeloid leukemia (MONDO_0018874) | still needed | 26.09: APPROVAL FDA; 26.12: APPROVAL FDA; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-072 | Imiglucerase (CHEMBL1201632) | anemia (MONDO_0002280) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-073 | Levoleucovorin (CHEMBL1908841) | anemia (MONDO_0002280) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-078 | Dexamethasone (CHEMBL384467) | aplastic anemia (MONDO_0015909) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-079 | Dexamethasone phosphoric acid (CHEMBL1201302) | aplastic anemia (MONDO_0015909) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-080 | Prednisolone (CHEMBL131) | aplastic anemia (MONDO_0015909) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-081 | Prednisone (CHEMBL635) | aplastic anemia (MONDO_0015909) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-082 | Flunisolide (CHEMBL1512) | asthma (MONDO_0004979) | still needed | 26.09: APPROVAL FDA; 26.12: APPROVAL FDA; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-083 | Bempedoic acid (CHEMBL3545313) | atherosclerosis (MONDO_0005311) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-084 | Promethazine (CHEMBL643) | atopic eczema (MONDO_0004980) | still needed | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.12 page: wider box; the 26.12 page changes without the entry |
| corrections | C-088 | Resmetirom (CHEMBL3261331) | cirrhosis of liver (MONDO_0005155) | still needed | 26.09: APPROVAL EMA Human Drugs; 26.12: PHASE_3; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| corrections | C-089 | Ribavirin (CHEMBL1643) | cirrhosis of liver (MONDO_0005155) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-090 | Semaglutide (CHEMBL2108724) | cirrhosis of liver (MONDO_0005155) | still needed | 26.09: APPROVAL EMA Human Drugs; 26.12: PHASE_2; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| corrections | C-091 | Azithromycin (CHEMBL529) | cystic fibrosis (MONDO_0009061) | still needed | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| corrections | C-096 | Sodium chloride (CHEMBL1200574) | heart failure (MONDO_0005252) | still needed | 26.09: APPROVAL DailyMed; 26.12: PHASE_3; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| corrections | C-097 | Tolvaptan (CHEMBL344159) | heart failure (MONDO_0005252) | still needed | 26.09: APPROVAL DailyMed/PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-098 | Mirtazapine (CHEMBL654) | insomnia (MONDO_0013600) | still needed | 26.09: APPROVAL DailyMed; 26.12: PHASE_1; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| corrections | C-099 | Bivalirudin (CHEMBL5314348) | intermediate coronary syndrome (MONDO_0006805) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-101 | Ibrutinib (CHEMBL1873475) | mantle cell lymphoma (MONDO_0018876) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs; 26.12: APPROVAL EMA Human Drugs; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-119 | Hydrochlorothiazide (CHEMBL435) | preeclampsia (MONDO_0005081) | still needed | 26.09: APPROVAL DailyMed; 26.12: PHASE_3; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| corrections | C-126 | Susoctocog alfa (CHEMBL5315075) | hemophilia A (MONDO_0010602) | still needed | 26.09: APPROVAL EMA Human Drugs/PMDA; 26.12: APPROVAL EMA Human Drugs/PMDA; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-127 | Nitric oxide (CHEMBL1200689) | pulmonary arterial hypertension (MONDO_0015924) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-128 | Biotin (CHEMBL857) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-129 | Cyanocobalamin (CHEMBL2110563) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-130 | Folic acid (CHEMBL1622) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-131 | Omega-3-acid ethyl esters (CHEMBL1200711) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-132 | Pyridoxine (CHEMBL1364) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-133 | Tyrosine (CHEMBL925) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-134 | Simvastatin (CHEMBL1064) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-135 | Misoprostol (CHEMBL606) | duodenal ulcer (MONDO_0005412) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-137 | Phenylbutanoic acid (CHEMBL1469) | amyotrophic lateral sclerosis (MONDO_0004976) | still needed | 26.09: APPROVAL; 26.12: APPROVAL; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-138 | Isopropyl alcohol (CHEMBL582) | ulcerative colitis (MONDO_0005101) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-139 | Conivaptan (CHEMBL1755) | heart failure (MONDO_0005252) | still needed | 26.09: APPROVAL DailyMed; 26.12: PHASE_2; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| corrections | C-140 | Amlodipine (CHEMBL1491) | heart failure (MONDO_0005252) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-141 | Brimonidine (CHEMBL844) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: APPROVAL DailyMed; 26.12: not listed; card on 26.12 page: narrower box; the 26.12 page changes without the entry |
| corrections | C-142 | Latanoprost (CHEMBL1051) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-196 | Indacaterol (CHEMBL1095777) | asthma (MONDO_0004979) | still needed | 26.09: APPROVAL EMA Human Drugs/PMDA; 26.12: APPROVAL EMA Human Drugs/PMDA; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-197 | Umeclidinium (CHEMBL1187833) | asthma (MONDO_0004979) | still needed | 26.09: APPROVAL DailyMed/PMDA; 26.12: APPROVAL DailyMed/PMDA; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-198 | Glycopyrronium (CHEMBL1201335) | asthma (MONDO_0004979) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-199 | Beclomethasone dipropionate (CHEMBL1200500) | chronic obstructive pulmonary disease (MONDO_0005002) | still needed | 26.09: APPROVAL EMA Human Drugs; 26.12: APPROVAL EMA Human Drugs; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-200 | Beclomethasone (CHEMBL1586) | chronic obstructive pulmonary disease (MONDO_0005002) | still needed | 26.09: APPROVAL EMA Human Drugs; 26.12: APPROVAL EMA Human Drugs; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-201 | Fluticasone furoate (CHEMBL1676) | chronic obstructive pulmonary disease (MONDO_0005002) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-205 | Isopropyl alcohol (CHEMBL582) | psoriasis (MONDO_0005083) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-206 | Zinc oxide (CHEMBL3988900) | psoriasis (MONDO_0005083) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-207 | Menthol (CHEMBL256087) | psoriasis (MONDO_0005083) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-208 | Isopropyl alcohol (CHEMBL582) | rheumatoid arthritis (MONDO_0008383) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-209 | Esomeprazole (CHEMBL1201320) | rheumatoid arthritis (MONDO_0008383) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-210 | Omeprazole (CHEMBL1503) | rheumatoid arthritis (MONDO_0008383) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-211 | Famotidine (CHEMBL902) | rheumatoid arthritis (MONDO_0008383) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-212 | Misoprostol (CHEMBL606) | rheumatoid arthritis (MONDO_0008383) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-213 | Dexbrompheniramine (CHEMBL1201287) | rheumatoid arthritis (MONDO_0008383) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: wider box; the 26.12 page changes without the entry |
| corrections | C-214 | Zinc sulfate (CHEMBL1200929) | Wilson disease (MONDO_0010200) | still needed | 26.09: APPROVAL EMA Human Drugs; 26.12: APPROVAL EMA Human Drugs; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-290 | Diphenhydramine (CHEMBL657) | Meniere disease (MONDO_0007972) | still needed | 26.09: APPROVAL; 26.12: APPROVAL; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-297 | Ascorbic acid (CHEMBL196) | chronic kidney disease (MONDO_0005300) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-298 | Biotin (CHEMBL857) | chronic kidney disease (MONDO_0005300) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-299 | Cyanocobalamin (CHEMBL2110563) | chronic kidney disease (MONDO_0005300) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-300 | Folic acid (CHEMBL1622) | chronic kidney disease (MONDO_0005300) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-301 | Niacin (CHEMBL573) | chronic kidney disease (MONDO_0005300) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-302 | Pantothenic acid (CHEMBL1594) | chronic kidney disease (MONDO_0005300) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-303 | Pyridoxine (CHEMBL1364) | chronic kidney disease (MONDO_0005300) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-304 | Riboflavin (CHEMBL1534) | chronic kidney disease (MONDO_0005300) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-305 | Thiamine ion (CHEMBL1547) | chronic kidney disease (MONDO_0005300) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| corrections | C-308 | Dorzolamide (CHEMBL218490) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: narrower box; the 26.12 page changes without the entry |
| corrections | C-309 | Brinzolamide (CHEMBL220491) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: narrower box; the 26.12 page changes without the entry |
| corrections | C-310 | Pilocarpine (CHEMBL550) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: narrower box; the 26.12 page changes without the entry |
| left_out | left_out#49 | Chembl4650356 (CHEMBL4650356) | prostate cancer (MONDO_0008315) | redundant | 26.09: PHASE_2; 26.12: not listed; card on 26.09 page: not on the page; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| left_out | left_out#5 | Chembl321582 (CHEMBL321582) | anaphylaxis (MONDO_0100053) | redundant | 26.09: not listed; 26.12: not listed; card on 26.09 page: not on the page; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| left_out | left_out#50 | Chembl3578202 (CHEMBL3578202) | prostate cancer (MONDO_0008315) | redundant | 26.09: PHASE_2; 26.12: APPROVAL EMA Human Drugs/PMDA; card on 26.09 page: not on the page; on 26.12 page: Approved; the 26.12 page is identical without the entry (26.12 now records it as approved here) |
| left_out | left_out#51 | Chembl539 (CHEMBL539) | prostate cancer (MONDO_0008315) | redundant | 26.09: EARLY_PHASE_1; 26.12: not listed; card on 26.09 page: not on the page; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| left_out | left_out#53 | Chembl4650432 (CHEMBL4650432) | prostate cancer (MONDO_0008315) | redundant | 26.09: PHASE_1; 26.12: not listed; card on 26.09 page: not on the page; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| left_out | left_out#57 | Chembl1170 (CHEMBL1170) | prostate cancer (MONDO_0008315) | redundant | 26.09: not listed; 26.12: not listed; card on 26.09 page: not on the page; on 26.12 page: not on the page; the 26.12 page is identical without the entry |
| left_out | left_out#1 | Chembl295698 (CHEMBL295698) | chronic primary adrenal insufficiency (MONDO_0015129) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#10 | Chembl631 (CHEMBL631) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#11 | Nadolol (CHEMBL521606) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#12 | Chembl1201237 (CHEMBL1201237) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#13 | Chembl546 (CHEMBL546) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#14 | Chembl1290 (CHEMBL1290) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#15 | Chembl429 (CHEMBL429) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#16 | Chembl839 (CHEMBL839) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#17 | Atenolol (CHEMBL24) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#18 | Chembl1742466 (CHEMBL1742466) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#19 | Chembl423 (CHEMBL423) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#2 | Chembl1670 (CHEMBL1670) | chronic primary adrenal insufficiency (MONDO_0015129) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#20 | Chembl642 (CHEMBL642) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#21 | Chembl1201274 (CHEMBL1201274) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#22 | Chembl836 (CHEMBL836) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#23 | Chembl597 (CHEMBL597) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#24 | Doxazosin (CHEMBL707) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#25 | Chembl2 (CHEMBL2) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#26 | Chembl611 (CHEMBL611) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#27 | Chembl753 (CHEMBL753) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#28 | Chembl24778 (CHEMBL24778) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#29 | Chembl3559672 (CHEMBL3559672) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#3 | Chembl3099695 (CHEMBL3099695) | chronic primary adrenal insufficiency (MONDO_0015129) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#30 | Chembl2364968 (CHEMBL2364968) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#31 | Chembl644 (CHEMBL644) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#32 | Chembl770 (CHEMBL770) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#33 | Chembl1201454 (CHEMBL1201454) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#34 | Chembl142635 (CHEMBL142635) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#35 | Chembl188185 (CHEMBL188185) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#36 | Chembl1201216 (CHEMBL1201216) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#37 | Mirtazapine (CHEMBL654) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#38 | Chembl198362 (CHEMBL198362) | hemophilia A (MONDO_0010602) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#39 | Chembl231779 (CHEMBL231779) | hemophilia A (MONDO_0010602) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#4 | Chembl934 (CHEMBL934) | chronic primary adrenal insufficiency (MONDO_0015129) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#40 | Chembl1269025 (CHEMBL1269025) | hemophilia A (MONDO_0010602) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#41 | Chembl4650299 (CHEMBL4650299) | hemophilia A (MONDO_0010602) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#42 | Chembl1201657 (CHEMBL1201657) | hemophilia A (MONDO_0010602) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#43 | Chembl1201513 (CHEMBL1201513) | hemophilia A (MONDO_0010602) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#44 | Chembl1201476 (CHEMBL1201476) | hemophilia A (MONDO_0010602) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#45 | Chembl1201460 (CHEMBL1201460) | hemophilia A (MONDO_0010602) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#46 | Chembl1201414 (CHEMBL1201414) | hemophilia A (MONDO_0010602) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#47 | Chembl1201202 (CHEMBL1201202) | hemophilia A (MONDO_0010602) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#48 | Chembl1276308 (CHEMBL1276308) | chronic primary adrenal insufficiency (MONDO_0015129) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#52 | Chembl4297855 (CHEMBL4297855) | prostate cancer (MONDO_0008315) | still needed | 26.09: PHASE_2; 26.12: PHASE_2; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#54 | Chembl1201532 (CHEMBL1201532) | Graves disease (MONDO_0005364) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#55 | Chembl1201533 (CHEMBL1201533) | Graves disease (MONDO_0005364) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#56 | Chembl1789844 (CHEMBL1789844) | Graves disease (MONDO_0005364) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#58 | Chembl1395 (CHEMBL1395) | prostate cancer (MONDO_0008315) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#59 | Chembl2135460 (CHEMBL2135460) | autosomal dominant polycystic kidney disease (MONDO_0004691) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#6 | Chembl27810 (CHEMBL27810) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#60 | Chembl1431 (CHEMBL1431) | Leber hereditary optic neuropathy (MONDO_0010788) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#61 | Chembl1431 (CHEMBL1431) | Leigh syndrome (MONDO_0009723) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#7 | Chembl499 (CHEMBL499) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#8 | Chembl434394 (CHEMBL434394) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| left_out | left_out#9 | Chembl471 (CHEMBL471) | anaphylaxis (MONDO_0100053) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: not on the page; the 26.12 page changes without the entry |
| approvals | C-030 | Ravulizumab (CHEMBL3989986) | neuromyelitis optica (MONDO_0019100) | redundant | 26.12 now records the approval itself (26.09: PHASE_3; 26.12: APPROVAL EMA Human Drugs) |
| approvals | C-031 | Avapritinib (CHEMBL4204794) | systemic mastocytosis (MONDO_0016586) | redundant | 26.12 now records the approval itself (26.09: PHASE_2; 26.12: APPROVAL EMA Human Drugs) |
| approvals | C-050 | Eculizumab (CHEMBL1201828) | myasthenia gravis (MONDO_0009688) | redundant | 26.12 now records the approval itself (26.09: PHASE_3; 26.12: APPROVAL EMA Human Drugs) |
| approvals | C-051 | Secukinumab (CHEMBL1743068) | hidradenitis suppurativa (MONDO_0006559) | redundant | 26.12 now records the approval itself (26.09: PHASE_3; 26.12: APPROVAL EMA Human Drugs) |
| approvals | C-052 | Bimekizumab (CHEMBL4297700) | hidradenitis suppurativa (MONDO_0006559) | redundant | 26.12 now records the approval itself (26.09: PHASE_3; 26.12: APPROVAL EMA Human Drugs) |
| approvals | C-053 | Elafibranor (CHEMBL3707395) | primary biliary cholangitis (MONDO_0005388) | redundant | 26.12 now records the approval itself (26.09: PHASE_3; 26.12: APPROVAL EMA Human Drugs) |
| approvals | C-054 | Seladelpar (CHEMBL230158) | primary biliary cholangitis (MONDO_0005388) | redundant | 26.12 now records the approval itself (26.09: PHASE_3; 26.12: APPROVAL EMA Human Drugs) |
| approvals | C-056 | Ravulizumab (CHEMBL3989986) | atypical hemolytic-uremic syndrome (MONDO_0016244) | redundant | 26.12 now records the approval itself (26.09: PHASE_3; 26.12: APPROVAL EMA Human Drugs) |
| approvals | C-057 | Dupilumab (CHEMBL2108675) | eosinophilic esophagitis (MONDO_0005361) | redundant | 26.12 now records the approval itself (26.09: PHASE_3; 26.12: APPROVAL EMA Human Drugs) |
| approvals | C-058 | Budesonide (CHEMBL1370) | eosinophilic esophagitis (MONDO_0005361) | redundant | 26.12 now records the approval itself (26.09: PHASE_3; 26.12: APPROVAL EMA Human Drugs) |
| approvals | C-061 | Avatrombopag (CHEMBL2103883) | autoimmune thrombocytopenic purpura (MONDO_0008558) | redundant | 26.12 now records the approval itself (26.09: PHASE_3; 26.12: APPROVAL EMA Human Drugs) |
| approvals | C-215 | Givosiran (CHEMBL4297760) | acute intermittent porphyria (MONDO_0008294) | redundant | 26.12 now records the approval itself (26.09: PHASE_1_2; 26.12: APPROVAL) |
| approvals | C-288 | Sarilumab (CHEMBL2108730) | polymyalgia rheumatica (MONDO_0019735) | redundant | 26.12 now records the approval itself (26.09: PHASE_3; 26.12: APPROVAL EMA Human Drugs) |
| approvals | C-294 | Obinutuzumab (CHEMBL1743048) | lupus nephritis (MONDO_0005556) | redundant | 26.12 now records the approval itself (26.09: PHASE_3; 26.12: APPROVAL EMA Human Drugs) |
| approvals | C-306 | Iptacopan (CHEMBL4594448) | complement 3 glomerulopathy (MONDO_0018013) | redundant | 26.12 now records the approval itself (26.09: PHASE_3; 26.12: APPROVAL EMA Human Drugs) |
| approvals | C-025 | Propranolol (CHEMBL27) | essential tremor (MONDO_0003233) | still needed | 26.09: UNKNOWN; 26.12: not listed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-026 | Methimazole (CHEMBL1515) | Graves disease (MONDO_0005364) | still needed | 26.09: PHASE_3; 26.12: PHASE_3; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-027 | Daratumumab (CHEMBL1743007) | AL amyloidosis (MONDO_0019438) | still needed | 26.09: PHASE_3; 26.12: PHASE_3; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-028 | Atrasentan (CHEMBL9194) | IgA glomerulonephritis (MONDO_0005342) | still needed | 26.09: PHASE_3; 26.12: PHASE_3; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-029 | Sibeprenlimab (CHEMBL4594614) | IgA glomerulonephritis (MONDO_0005342) | still needed | 26.09: PHASE_3; 26.12: PHASE_3; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-032 | Valbenazine (CHEMBL2364639) | Huntington disease (MONDO_0007739) | still needed | 26.09: not listed; 26.12: PHASE_3; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-033 | Imatinib (CHEMBL941) | systemic mastocytosis (MONDO_0016586) | still needed | 26.09: PHASE_2; 26.12: PHASE_2; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-034 | Propylthiouracil (CHEMBL1518) | Graves disease (MONDO_0005364) | still needed | 26.09: PHASE_3; 26.12: PHASE_3; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-055 | Ravulizumab (CHEMBL3989986) | myasthenia gravis (MONDO_0009688) | still needed | 26.09: PHASE_3; 26.12: PHASE_3; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-059 | Delandistrogene moxeparvovec (CHEMBL4650241) | Duchenne muscular dystrophy (MONDO_0010679) | still needed | 26.09: PHASE_1; 26.12: PHASE_1; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-060 | Corticotropin (CHEMBL1201610) | dermatomyositis (MONDO_0016367) | still needed | 26.09: PHASE_2; 26.12: PHASE_2; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-143 | Apitegromab (CHEMBL4594326) | spinal muscular atrophy (MONDO_0001516) | still needed | 26.09: PHASE_3; 26.12: PHASE_3; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-144 | Hemin (CHEMBL1200662) | acute intermittent porphyria (MONDO_0008294) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-145 | Fitusiran (CHEMBL4297754) | hemophilia A (MONDO_0010602) | still needed | 26.09: PHASE_3; 26.12: PHASE_3; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-146 | Anti-inhibitor coagulant complex (CHEMBL4297953) | hemophilia A (MONDO_0010602) | still needed | 26.09: PHASE_3; 26.12: not listed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-147 | Human coagulation factor viii (CHEMBL2108175) | hemophilia A (MONDO_0010602) | still needed | 26.09: PHASE_3; 26.12: PHASE_3; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-148 | Desmopressin (CHEMBL1429) | hemophilia A (MONDO_0010602) | still needed | 26.09: UNKNOWN; 26.12: not listed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-149 | Ciprofloxacin (CHEMBL8) | otitis media with effusion (MONDO_0005892) | still needed | 26.09: not listed; 26.12: PHASE_3; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-150 | Hydrocortisone (CHEMBL389621) | chronic primary adrenal insufficiency (MONDO_0015129) | still needed | 26.09: PHASE_2_3; 26.12: PHASE_2_3; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-151 | Primidone (CHEMBL856) | essential tremor (MONDO_0003233) | still needed | 26.09: UNKNOWN; 26.12: not listed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-216 | Imatinib (CHEMBL941) | precursor B-cell acute lymphoblastic leukemia (MONDO_0020511) | still needed | 26.09: PHASE_3; 26.12: not listed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-289 | Secukinumab (CHEMBL1743068) | polymyalgia rheumatica (MONDO_0019735) | still needed | 26.09: PHASE_3; 26.12: PHASE_3; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-293 | Sparsentan (CHEMBL539423) | focal segmental glomerulosclerosis (MONDO_0100313) | still needed | 26.09: PHASE_3; 26.12: PHASE_3; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| approvals | C-295 | Atacicept (CHEMBL1742986) | IgA glomerulonephritis (MONDO_0005342) | still needed | 26.09: PHASE_3; 26.12: PHASE_3; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-296 | Tafamidis (CHEMBL2103837) | hereditary ATTR amyloidosis (EFO_0700065) | wrong under 26.12 | EFO_0700065 is retired in 26.12 and merged into MONDO_0007100 hereditary ATTR amyloidosis; on MONDO_0007100, 26.12 lists tafamidis only as PHASE_3, so there is no database approval left to confirm |
| confirmed | C-158 | Tiotropium (CHEMBL1900528) | asthma (MONDO_0004979) | redundant | card stays on Approved; 26.12's own records (26.09: APPROVAL DailyMed/PMDA; 26.12: APPROVAL DailyMed/PMDA) give the same source and no grey line, so the page is identical without the entry |
| confirmed | C-159 | Imiquimod (CHEMBL1282) | basal cell carcinoma (MONDO_0020804) | redundant | card stays on Approved; 26.12's own records (26.09: APPROVAL DailyMed/EMA Human Drugs; 26.12: APPROVAL DailyMed/EMA Human Drugs) give the same source and no grey line, so the page is identical without the entry |
| confirmed | C-163 | Etodolac (CHEMBL622) | juvenile idiopathic arthritis (MONDO_0011429) | redundant | 26.12 no longer lists the approval (26.09: APPROVAL DailyMed; 26.12: not listed); the confirmed card is gone |
| confirmed | C-165 | Quinidine (CHEMBL1294) | malaria (MONDO_0005136) | redundant | 26.12 no longer lists the approval (26.09: APPROVAL DailyMed; 26.12: not listed); the confirmed card is gone |
| confirmed | C-184 | Azathioprine (CHEMBL1542) | ulcerative colitis (MONDO_0005101) | redundant | card stays on Approved; 26.12's own records (26.09: APPROVAL PMDA; 26.12: APPROVAL EMA Human Drugs/PMDA) give the same source and no grey line, so the page is identical without the entry |
| confirmed | C-219 | Givosiran (CHEMBL4297760) | Acute hepatic porphyria (Orphanet_95157) | redundant | card stays on Approved; 26.12's own records (26.09: APPROVAL; 26.12: APPROVAL EMA Human Drugs) give the same source and no grey line, so the page is identical without the entry (note: this entry already changed nothing on 26.09) |
| confirmed | C-063 | Omaveloxolone (CHEMBL4303525) | Friedreich ataxia (MONDO_0100339) | still needed | 26.09: APPROVAL EMA Human Drugs/FDA; 26.12: APPROVAL EMA Human Drugs/FDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-064 | Ursodiol (CHEMBL1551) | primary biliary cholangitis (MONDO_0005388) | still needed | 26.09: APPROVAL; 26.12: APPROVAL; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-065 | Dextroamphetamine (CHEMBL612) | narcolepsy (MONDO_0021107) | still needed | 26.09: APPROVAL; 26.12: APPROVAL; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-156 | Pasireotide (CHEMBL3349607) | acromegaly (MONDO_0019933) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-157 | Fluticasone propionate (CHEMBL1473) | allergic rhinitis (MONDO_0011786) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-160 | Efgartigimod alfa (CHEMBL4297551) | chronic inflammatory demyelinating polyradiculoneuropathy (MONDO_0006702) | still needed | 26.09: APPROVAL EMA Human Drugs; 26.12: APPROVAL EMA Human Drugs; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-161 | Eplerenone (CHEMBL1095097) | heart failure (MONDO_0005252) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-162 | Lisinopril anhydrous (CHEMBL1237) | heart failure (MONDO_0005252) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-164 | Doxycycline anhydrous (CHEMBL1433) | malaria (MONDO_0005136) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-166 | Acetaminophen (CHEMBL112) | migraine disorder (MONDO_0005277) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-167 | Aspirin (CHEMBL25) | migraine disorder (MONDO_0005277) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-168 | Caffeine (CHEMBL113) | migraine disorder (MONDO_0005277) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-169 | Ibuprofen (CHEMBL521) | migraine disorder (MONDO_0005277) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-170 | Telmisartan (CHEMBL1017) | myocardial infarction (MONDO_0005068) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-171 | Valsartan (CHEMBL1069) | myocardial infarction (MONDO_0005068) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-172 | Paroxetine (CHEMBL490) | obsessive-compulsive disorder (MONDO_0008114) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-173 | Paroxetine (CHEMBL490) | panic disorder (MONDO_0005383) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-174 | Venlafaxine (CHEMBL637) | panic disorder (MONDO_0005383) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-175 | Paroxetine (CHEMBL490) | post-traumatic stress disorder (MONDO_0005146) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-176 | Dabigatran etexilate (CHEMBL539697) | pulmonary embolism (MONDO_0005279) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed/EMA Human Drugs; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-177 | Ciprofloxacin (CHEMBL8) | typhoid fever (MONDO_0005619) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-178 | Risankizumab (CHEMBL3990029) | ulcerative colitis (MONDO_0005101) | still needed | 26.09: APPROVAL EMA Human Drugs/PMDA; 26.12: APPROVAL EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-179 | Liraglutide (CHEMBL4084119) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-180 | Canagliflozin anhydrous (CHEMBL2048484) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-181 | Ertugliflozin (CHEMBL1770248) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL EMA Human Drugs/FDA; 26.12: APPROVAL EMA Human Drugs/FDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-182 | Tetrabenazine (CHEMBL117785) | Huntington disease (MONDO_0007739) | still needed | 26.09: APPROVAL DailyMed/PMDA; 26.12: APPROVAL DailyMed/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-183 | Hydroxychloroquine (CHEMBL1535) | systemic lupus erythematosus (MONDO_0007915) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-185 | Neostigmine (CHEMBL278020) | myasthenia gravis (MONDO_0009688) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-220 | Anagliptin (CHEMBL1929396) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-221 | Tofogliflozin anhydrous (CHEMBL2110731) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| confirmed | C-307 | Pegcetacoplan (CHEMBL4298211) | complement 3 glomerulopathy (MONDO_0018013) | still needed | 26.09: APPROVAL; 26.12: APPROVAL EMA Human Drugs; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| limits | C-062 | Tetrabenazine (CHEMBL117785) | Huntington disease (MONDO_0007739) | still needed | 26.09: APPROVAL DailyMed/PMDA; 26.12: APPROVAL DailyMed/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| limits | C-152 | Valoctocogene roxaparvovec (CHEMBL4297579) | hemophilia A (MONDO_0010602) | still needed | 26.09: APPROVAL FDA; 26.12: APPROVAL EMA Human Drugs/FDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| limits | C-153 | Gemtuzumab ozogamicin (CHEMBL1201506) | acute myeloid leukemia (MONDO_0018874) | still needed | 26.09: APPROVAL EMA Human Drugs; 26.12: APPROVAL EMA Human Drugs; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| limits | C-154 | Tolcapone (CHEMBL1324) | Parkinson disease (MONDO_0005180) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs; 26.12: APPROVAL DailyMed/EMA Human Drugs; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| limits | C-155 | Azathioprine (CHEMBL1542) | ulcerative colitis (MONDO_0005101) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| limits | C-217 | Eptacog alfa (activated) (CHEMBL2108334) | hemophilia A (MONDO_0010602) | still needed | 26.09: APPROVAL EMA Human Drugs; 26.12: APPROVAL EMA Human Drugs; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| limits | C-218 | Eptacog beta (activated) (CHEMBL5315078) | hemophilia A (MONDO_0010602) | still needed | 26.09: APPROVAL EMA Human Drugs; 26.12: APPROVAL EMA Human Drugs; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| withdrawals | C-292 | Ezogabine (CHEMBL41355) | Behcet disease (MONDO_0007191) | redundant | card on 26.09 page: red box; on 26.12 page: not on the page; the page is identical without the entry; Open Targets warnings 26.12: ['Black Box Warning'] |
| withdrawals | C-186 | Valoctocogene roxaparvovec (CHEMBL4297579) | hemophilia A (MONDO_0010602) | still needed | 26.09: APPROVAL FDA; 26.12: APPROVAL EMA Human Drugs/FDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| withdrawals | C-187 | Phenylbutanoic acid (CHEMBL1469) | amyotrophic lateral sclerosis (MONDO_0004976) | still needed | 26.09: APPROVAL; 26.12: APPROVAL; card on 26.12 page: red box; the 26.12 page changes without the entry |
| withdrawals | C-188 | Aducanumab (CHEMBL3039540) | Alzheimer disease (MONDO_0004975) | still needed | 26.09: APPROVAL FDA; 26.12: APPROVAL FDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| withdrawals | C-222 | Tolazamide (CHEMBL817) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| withdrawals | C-223 | Tolbutamide (CHEMBL782) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| wider_labels | wider_labels#1 | Chembl2107869 (CHEMBL2107869) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL EMA Human Drugs; 26.12: APPROVAL EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| wider_labels | wider_labels#2 | Chembl1201497 (CHEMBL1201497) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| wider_labels | wider_labels#3 | Chembl1201631 (CHEMBL1201631) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| wider_labels | wider_labels#4 | Chembl4594581 (CHEMBL4594581) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL EMA Human Drugs; 26.12: APPROVAL EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| wider_labels | wider_labels#5 | Chembl877 (CHEMBL877) | hemophilia A (MONDO_0010602) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| wider_labels | wider_labels#6 | Givosiran (CHEMBL4297760) | acute intermittent porphyria (MONDO_0008294) | still needed | 26.09: PHASE_1_2; 26.12: APPROVAL; card on 26.12 page: no-regulator box; the 26.12 page changes without the entry |
| source_overrides | source_overrides#19 | Prasterone (CHEMBL90593) | rheumatoid arthritis (MONDO_0008383) | redundant | card on 26.09 page: red box; on 26.12 page: not on the page; the page is identical without the entry |
| source_overrides | source_overrides#20 | Tetrabenazine (CHEMBL117785) | essential tremor (MONDO_0003233) | redundant | card on 26.09 page: wider box; on 26.12 page: not on the page; the page is identical without the entry |
| source_overrides | source_overrides#21 | Chlorthalidone (CHEMBL1055) | type 2 diabetes mellitus (MONDO_0005148) | redundant | card on 26.09 page: wider box; on 26.12 page: not on the page; the page is identical without the entry |
| source_overrides | source_overrides#24 | Lisinopril anhydrous (CHEMBL1237) | type 2 diabetes mellitus (MONDO_0005148) | redundant | card on 26.09 page: wider box; on 26.12 page: not on the page; the page is identical without the entry |
| source_overrides | source_overrides#28 | Atenolol (CHEMBL24) | type 2 diabetes mellitus (MONDO_0005148) | redundant | card on 26.09 page: wider box; on 26.12 page: not on the page; the page is identical without the entry |
| source_overrides | source_overrides#30 | Hydrochlorothiazide (CHEMBL435) | type 2 diabetes mellitus (MONDO_0005148) | redundant | card on 26.09 page: wider box; on 26.12 page: not on the page; the page is identical without the entry |
| source_overrides | source_overrides#57 | Givosiran (CHEMBL4297760) | Acute hepatic porphyria (Orphanet_95157) | redundant | card still on 26.12 page (Approved) and its source record is the same without the entry (note: this entry already changed nothing on 26.09) |
| source_overrides | source_overrides#1 | Chembl1161 (CHEMBL1161) | asthma (MONDO_0004979) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#10 | Chembl4297879 (CHEMBL4297879) | chronic obstructive pulmonary disease (MONDO_0005002) | still needed | 26.09: PHASE_3; 26.12: PHASE_3; card on 26.12 page: In trials, narrower box; the 26.12 page changes without the entry |
| source_overrides | source_overrides#11 | Chembl605846 (CHEMBL605846) | chronic obstructive pulmonary disease (MONDO_0005002) | still needed | 26.09: APPROVAL DailyMed/PMDA; 26.12: APPROVAL DailyMed/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#12 | Chembl1200384 (CHEMBL1200384) | psoriasis (MONDO_0005083) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#13 | Chembl2108232 (CHEMBL2108232) | psoriasis (MONDO_0005083) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#14 | Chembl424 (CHEMBL424) | psoriasis (MONDO_0005083) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#15 | Chembl1009 (CHEMBL1009) | Parkinson disease (MONDO_0005180) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#16 | Chembl1201236 (CHEMBL1201236) | Parkinson disease (MONDO_0005180) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#17 | Chembl442 (CHEMBL442) | migraine disorder (MONDO_0005277) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#18 | Chembl139 (CHEMBL139) | rheumatoid arthritis (MONDO_0008383) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#2 | Chembl1201404 (CHEMBL1201404) | asthma (MONDO_0004979) | still needed | 26.09: APPROVAL EMA Human Drugs; 26.12: APPROVAL EMA Human Drugs; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#22 | Simvastatin (CHEMBL1064) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| source_overrides | source_overrides#23 | Omega-3-acid ethyl esters (CHEMBL1200711) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| source_overrides | source_overrides#25 | Folic acid (CHEMBL1622) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| source_overrides | source_overrides#26 | Chembl2107869 (CHEMBL2107869) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL EMA Human Drugs; 26.12: APPROVAL EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#27 | Cyanocobalamin (CHEMBL2110563) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| source_overrides | source_overrides#29 | Chembl376359 (CHEMBL376359) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#3 | Chembl1263 (CHEMBL1263) | asthma (MONDO_0004979) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#31 | Chembl2103873 (CHEMBL2103873) | pulmonary arterial hypertension (MONDO_0015924) | still needed | 26.09: APPROVAL EMA Human Drugs/PMDA; 26.12: APPROVAL EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#32 | Valsartan (CHEMBL1069) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#33 | Chembl1165 (CHEMBL1165) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#34 | Olmesartan medoxomil (CHEMBL1200692) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: APPROVAL DailyMed/PMDA; 26.12: APPROVAL DailyMed/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#35 | Lisinopril anhydrous (CHEMBL1237) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: APPROVAL DailyMed/FDA; 26.12: APPROVAL DailyMed/FDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#36 | Chembl134 (CHEMBL134) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#37 | Chembl1513 (CHEMBL1513) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#38 | Chembl1581 (CHEMBL1581) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#39 | Chembl1592 (CHEMBL1592) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#4 | Chembl211456 (CHEMBL211456) | asthma (MONDO_0004979) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#40 | Chembl1639 (CHEMBL1639) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#41 | Dorzolamide (CHEMBL218490) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: narrower box; the 26.12 page changes without the entry |
| source_overrides | source_overrides#42 | Brinzolamide (CHEMBL220491) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: narrower box; the 26.12 page changes without the entry |
| source_overrides | source_overrides#43 | Hydrochlorothiazide (CHEMBL435) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#44 | Nadolol (CHEMBL521606) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#45 | Pilocarpine (CHEMBL550) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: not listed; 26.12: not listed; card on 26.12 page: narrower box; the 26.12 page changes without the entry |
| source_overrides | source_overrides#46 | Chembl645 (CHEMBL645) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: APPROVAL DailyMed/PMDA; 26.12: APPROVAL DailyMed/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#47 | Chembl838 (CHEMBL838) | hypertensive disorder (MONDO_0005044) | still needed | 26.09: APPROVAL DailyMed/FDA; 26.12: APPROVAL DailyMed/FDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#48 | Isopropyl alcohol (CHEMBL582) | ulcerative colitis (MONDO_0005101) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: red box; the 26.12 page changes without the entry |
| source_overrides | source_overrides#49 | Valsartan (CHEMBL1069) | heart failure (MONDO_0005252) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#5 | Chembl714 (CHEMBL714) | asthma (MONDO_0004979) | still needed | 26.09: APPROVAL DailyMed/FDA; 26.12: APPROVAL DailyMed/FDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#50 | Chembl429910 (CHEMBL429910) | heart failure (MONDO_0005252) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs; 26.12: APPROVAL DailyMed/EMA Human Drugs; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#51 | Hydrochlorothiazide (CHEMBL435) | heart failure (MONDO_0005252) | still needed | 26.09: APPROVAL DailyMed; 26.12: PHASE_3; card on 26.12 page: In trials, narrower box; the 26.12 page changes without the entry |
| source_overrides | source_overrides#52 | Chembl1201585 (CHEMBL1201585) | breast cancer (MONDO_0007254) | still needed | 26.09: APPROVAL DailyMed/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#53 | Chembl1444 (CHEMBL1444) | breast cancer (MONDO_0007254) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#54 | Chembl3545110 (CHEMBL3545110) | breast cancer (MONDO_0007254) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed/EMA Human Drugs; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#55 | Chembl121 (CHEMBL121) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL DailyMed/FDA; 26.12: APPROVAL DailyMed/FDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#56 | Valoctocogene roxaparvovec (CHEMBL4297579) | hemophilia A (MONDO_0010602) | still needed | 26.09: APPROVAL FDA; 26.12: APPROVAL EMA Human Drugs/FDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#6 | Umeclidinium (CHEMBL1187833) | chronic obstructive pulmonary disease (MONDO_0005002) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#7 | Glycopyrronium (CHEMBL1201335) | chronic obstructive pulmonary disease (MONDO_0005002) | still needed | 26.09: APPROVAL DailyMed/EMA Human Drugs/PMDA; 26.12: APPROVAL DailyMed/EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#8 | Chembl1263 (CHEMBL1263) | chronic obstructive pulmonary disease (MONDO_0005002) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| source_overrides | source_overrides#9 | Tiotropium (CHEMBL1900528) | chronic obstructive pulmonary disease (MONDO_0005002) | still needed | 26.09: APPROVAL DailyMed/PMDA; 26.12: APPROVAL DailyMed/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| hidden_descriptions | HD-001 |   | fragile X syndrome (MONDO_0010383) | still needed | 26.12 still sends a description for it, so the entry still hides it |
| pmda_summaries | C-234 | Ramucirumab (CHEMBL1743062) | gastric cancer (MONDO_0001056) | redundant | 26.12 adds a non-Japan regulator report (26.09: APPROVAL PMDA; 26.12: APPROVAL EMA Human Drugs/PMDA), so the card no longer carries the Japan line that this entry replaces |
| pmda_summaries | C-240 | Baricitinib (CHEMBL2105759) | atopic eczema (MONDO_0004980) | redundant | 26.12 adds a non-Japan regulator report (26.09: APPROVAL PMDA; 26.12: APPROVAL EMA Human Drugs/PMDA), so the card no longer carries the Japan line that this entry replaces |
| pmda_summaries | C-241 | Riociguat (CHEMBL2107834) | chronic thromboembolic pulmonary hypertension (EFO_0022954) | redundant | 26.12 adds a non-Japan regulator report (26.09: APPROVAL PMDA; 26.12: APPROVAL EMA Human Drugs/PMDA), so the card no longer carries the Japan line that this entry replaces |
| pmda_summaries | C-245 | Alirocumab (CHEMBL2109540) | Hypercholesterolemia (HP_0003124) | redundant | 26.12 adds a non-Japan regulator report (26.09: APPROVAL PMDA; 26.12: APPROVAL EMA Human Drugs/PMDA), so the card no longer carries the Japan line that this entry replaces |
| pmda_summaries | C-251 | Siponimod (CHEMBL2336071) | secondary progressive multiple sclerosis (MONDO_0000450) | redundant | 26.12 adds a non-Japan regulator report (26.09: APPROVAL PMDA; 26.12: APPROVAL EMA Human Drugs/PMDA), so the card no longer carries the Japan line that this entry replaces |
| pmda_summaries | C-270 | Cemiplimab (CHEMBL4297723) | cervical cancer (MONDO_0002974) | redundant | 26.12 adds a non-Japan regulator report (26.09: APPROVAL PMDA; 26.12: APPROVAL EMA Human Drugs/PMDA), so the card no longer carries the Japan line that this entry replaces |
| pmda_summaries | C-272 | Trabectedin (CHEMBL450449) | soft tissue sarcoma (MONDO_0018078) | redundant | 26.12 adds a non-Japan regulator report (26.09: APPROVAL PMDA; 26.12: APPROVAL EMA Human Drugs/PMDA), so the card no longer carries the Japan line that this entry replaces |
| pmda_summaries | C-275 | Pazopanib (CHEMBL477772) | soft tissue sarcoma (MONDO_0018078) | redundant | 26.12 adds a non-Japan regulator report (26.09: APPROVAL PMDA; 26.12: APPROVAL EMA Human Drugs/PMDA), so the card no longer carries the Japan line that this entry replaces |
| pmda_summaries | C-224 | Topiroxostat (CHEMBL1078685) | hyperuricemia (EFO_0009104) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-225 | Topiroxostat (CHEMBL1078685) | gout (MONDO_0005393) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-226 | Dutasteride (CHEMBL1200969) | androgenetic alopecia (MONDO_0005339) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-227 | Adalimumab (CHEMBL1201580) | panuveitis (MONDO_0017255) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-228 | Bevacizumab (CHEMBL1201583) | colorectal cancer (MONDO_0005575) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-229 | Sargramostim (CHEMBL1201670) | autoimmune pulmonary alveolar proteinosis (MONDO_0012579) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-230 | Trelagliptin (CHEMBL1650443) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-231 | Brodalumab (CHEMBL1742996) | psoriatic arthritis (MONDO_0011849) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-232 | Brodalumab (CHEMBL1742996) | pustular psoriasis (MONDO_0022205) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-233 | Ixekizumab (CHEMBL1743034) | pustular psoriasis (MONDO_0022205) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-235 | Relugolix (CHEMBL1800159) | uterine corpus leiomyoma (MONDO_0007886) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL EMA Human Drugs/PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-236 | Ipragliflozin (CHEMBL2018096) | type 2 diabetes mellitus (MONDO_0005148) | still needed | 26.09: PHASE_3; 26.12: PHASE_3; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-237 | Vonoprazan (CHEMBL2079130) | gastric ulcer (MONDO_0001126) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-238 | Vonoprazan (CHEMBL2079130) | duodenal ulcer (MONDO_0005412) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-239 | Efinaconazole (CHEMBL2103877) | tinea unguium (MONDO_0001628) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-242 | Nivolumab (CHEMBL2108738) | gastric cancer (MONDO_0001056) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-243 | Nivolumab (CHEMBL2108738) | pleural mesothelioma (MONDO_0003308) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-244 | Nivolumab (CHEMBL2108738) | head and neck cancer (MONDO_0005627) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-246 | Garenoxacin (CHEMBL215303) | tonsillitis (MONDO_0001039) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-247 | Garenoxacin (CHEMBL215303) | pneumonia (MONDO_0005249) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-248 | Garenoxacin (CHEMBL215303) | otitis media (MONDO_0005441) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-249 | Garenoxacin (CHEMBL215303) | peritonsillar abscess (MONDO_0005906) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-250 | Garenoxacin (CHEMBL215303) | sinusitis (MONDO_0005961) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-252 | Mecobalamin (CHEMBL2359370) | amyotrophic lateral sclerosis (MONDO_0004976) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-253 | Guselkumab (CHEMBL2364648) | pustular psoriasis (MONDO_0022205) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-254 | Pemafibrate (CHEMBL247951) | familial hyperlipidemia (MONDO_0001336) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-255 | Peficitinib (CHEMBL3137308) | rheumatoid arthritis (MONDO_0008383) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-256 | Tenapanor (CHEMBL3304485) | hyperphosphatemia (MONDO_0000328) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-257 | Risankizumab (CHEMBL3990029) | pustular psoriasis (MONDO_0022205) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-258 | Sirolimus (CHEMBL413) | Venous malformation (HP_0012721) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-259 | Sirolimus (CHEMBL413) | lymphangioma (MONDO_0002013) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-260 | Sirolimus (CHEMBL413) | lymphangiectasis (MONDO_0006840) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-261 | Sirolimus (CHEMBL413) | blue rubber bleb nevus (MONDO_0007203) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-262 | Sirolimus (CHEMBL413) | Gorham-Stout disease (MONDO_0007414) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-263 | Sirolimus (CHEMBL413) | tufted angioma (MONDO_0011927) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-264 | Sirolimus (CHEMBL413) | lymphatic malformation (MONDO_0019313) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-265 | Sirolimus (CHEMBL413) | hemangioendothelioma (MONDO_0021121) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-266 | Sirolimus (CHEMBL413) | vascular malformation (MONDO_0024291) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-267 | Sirolimus (CHEMBL413) | vascular neoplasm (MONDO_0024296) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-268 | Amenamevir (CHEMBL4297592) | herpes zoster (MONDO_0005609) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-269 | Evocalcet (CHEMBL4297621) | secondary hyperparathyroidism (MONDO_0006964) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-271 | Cetuximab sarotalocan (CHEMBL4298088) | head and neck cancer (MONDO_0005627) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-273 | Pabinafusp alfa (CHEMBL4594565) | mucopolysaccharidosis type 2 (MONDO_0010674) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-274 | Valemetostat (CHEMBL4597193) | adult T-cell leukemia/lymphoma (MONDO_0019471) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-276 | Bendamustine (CHEMBL487253) | mantle cell lymphoma (MONDO_0018876) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| pmda_summaries | C-277 | Zonisamide (CHEMBL750) | Parkinson disease (MONDO_0005180) | still needed | 26.09: APPROVAL PMDA; 26.12: APPROVAL PMDA; card on 26.12 page: Approved; the 26.12 page changes without the entry |
| diagnostic | diagnostic#1 | Ioflupane (CHEMBL1945778) | every page (*) | unclear | every-page entry (disease "*"): not tested page by page |
| diagnostic | diagnostic#10 | Capromab (CHEMBL2108285) | every page (*) | unclear | every-page entry (disease "*"): not tested page by page |
| diagnostic | diagnostic#11 | Gozetotide (CHEMBL3578202) | every page (*) | unclear | every-page entry (disease "*"): not tested page by page |
| diagnostic | diagnostic#12 | Technetium tc-99m trofolastat chloride (CHEMBL4297855) | every page (*) | unclear | every-page entry (disease "*"): not tested page by page |
| diagnostic | diagnostic#2 | Florbetaben (CHEMBL1908906) | every page (*) | unclear | every-page entry (disease "*"): not tested page by page |
| diagnostic | diagnostic#3 | Florbetapir (CHEMBL1908919) | every page (*) | unclear | every-page entry (disease "*"): not tested page by page |
| diagnostic | diagnostic#4 | Flortaucipir (CHEMBL3546271) | every page (*) | unclear | every-page entry (disease "*"): not tested page by page |
| diagnostic | diagnostic#5 | Flutemetamol (CHEMBL579205) | every page (*) | unclear | every-page entry (disease "*"): not tested page by page |
| diagnostic | diagnostic#6 | Methacholine (CHEMBL978) | every page (*) | unclear | every-page entry (disease "*"): not tested page by page |
| diagnostic | diagnostic#7 | Choline (CHEMBL920) | every page (*) | unclear | every-page entry (disease "*"): not tested page by page |
| diagnostic | diagnostic#8 | Fluciclovine (CHEMBL1908917) | every page (*) | unclear | every-page entry (disease "*"): not tested page by page |
| diagnostic | diagnostic#9 | Piflufolastat (CHEMBL4299851) | every page (*) | unclear | every-page entry (disease "*"): not tested page by page |
| diagnostic | diagnostic#13 | Mannitol (CHEMBL689) | asthma (MONDO_0004979) | still needed | 26.09: APPROVAL DailyMed; 26.12: APPROVAL DailyMed; changes the page |

### Trial drop list, every entry

| Entry | Disease | Trial | Verdict | Evidence |
|---|---|---|---|---|
| L-479 | HP_0002381 | NCT06140940 | wrong under 26.12 | HP_0002381 retired in 26.12; merged into MONDO_0000598 'aphasia'; same name, so the register name link would come back on the new id; to keep the trial off the page the drop must name MONDO_0000598 |
| L-206 | EFO_1001904 | NCT05413096 | redundant | EFO_1001904 retired in 26.12; merged into MONDO_0004842 'stomatitis'; the old name is not a disease name in 26.12, so the register-name link this drop removes is never made (26.12 Open Targets links for the trial: MONDO_0005318) |
| L-321 | EFO_0004251 | NCT00588666 | redundant | EFO_0004251 retired in 26.12; merged into MONDO_0020076 'myeloproliferative neoplasm'; the old name is not a disease name in 26.12, so the register-name link this drop removes is never made (26.12 Open Targets links for the trial: MONDO_0040679) |
| L-453 | EFO_1001474 | NCT06699433 | redundant | EFO_1001474 retired in 26.12; merged into MONDO_0005972 'streptococcal pneumonia'; the old name is not a disease name in 26.12, so the register-name link this drop removes is never made (26.12 Open Targets links for the trial: none) |
| L-502 | HP_0011499 | NCT04396301 | redundant | 26.12 links NCT04396301 to HP_0011499 through Open Targets itself; G19 drops touch only register-name links, so this entry cannot remove it (it would need a different rule) |
| L-001 | EFO_0000483 | NCT06138106 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-002 | MONDO_0002794 | NCT02967380 | still needed | name unchanged in 26.12 ('adult medulloblastoma'); not an Open Targets link for it in 26.12 |
| L-003 | GO_0007610 | NCT07613307 | still needed | name unchanged in 26.12 ('behavior'); not an Open Targets link for it in 26.12 |
| L-004 | MONDO_0000491 | NCT00453531 | still needed | name unchanged in 26.12 ('limb ischemia'); not an Open Targets link for it in 26.12 |
| L-005 | MONDO_0001056 | NCT07175155 | still needed | name unchanged in 26.12 ('gastric cancer'); not an Open Targets link for it in 26.12 |
| L-006 | HP_0001824 | NCT05439772 | still needed | name unchanged in 26.12 ('Weight loss'); not an Open Targets link for it in 26.12 |
| L-007 | MONDO_0004956 | NCT00942331 | still needed | name unchanged in 26.12 ('metastatic prostate carcinoma'); not an Open Targets link for it in 26.12 |
| L-008 | MONDO_0005252 | NCT06271577 | still needed | name unchanged in 26.12 ('heart failure'); not an Open Targets link for it in 26.12 |
| L-009 | EFO_0009444 | NCT05119335 | still needed | name unchanged in 26.12 ('hypoxia'); not an Open Targets link for it in 26.12 |
| L-010 | MONDO_0001340 | NCT06971848 | still needed | name unchanged in 26.12 ('heart cancer'); not an Open Targets link for it in 26.12 |
| L-011 | MONDO_0002280 | NCT06124586 | still needed | name unchanged in 26.12 ('anemia'); not an Open Targets link for it in 26.12 |
| L-012 | MONDO_0004970 | NCT01784861 | still needed | name unchanged in 26.12 ('adenocarcinoma'); not an Open Targets link for it in 26.12 |
| L-013 | HP_0012532 | NCT01215643 | still needed | name unchanged in 26.12 ('Chronic pain'); not an Open Targets link for it in 26.12 |
| L-014 | EFO_0009642 | NCT05774652 | still needed | name unchanged in 26.12 ('follow-up'); not an Open Targets link for it in 26.12 |
| L-015 | MONDO_0005027 | NCT06975800 | still needed | name unchanged in 26.12 ('epilepsy'); not an Open Targets link for it in 26.12 |
| L-016 | HP_0012378 | NCT02871219 | still needed | name unchanged in 26.12 ('Fatigue'); not an Open Targets link for it in 26.12 |
| L-017 | MONDO_0001126 | NCT05517408 | still needed | name unchanged in 26.12 ('gastric ulcer'); not an Open Targets link for it in 26.12 |
| L-018 | MONDO_0005043 | NCT03182959 | still needed | name unchanged in 26.12 ('hyperplasia'); not an Open Targets link for it in 26.12 |
| L-019 | HP_0012531 | NCT06644573 | still needed | name unchanged in 26.12 ('Pain'); not an Open Targets link for it in 26.12 |
| L-020 | EFO_0000483 | NCT05896579 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-021 | MONDO_0003004 | NCT06305416 | still needed | name unchanged in 26.12 ('macular degeneration'); not an Open Targets link for it in 26.12 |
| L-022 | MONDO_0005249 | NCT03829618 | still needed | name unchanged in 26.12 ('pneumonia'); not an Open Targets link for it in 26.12 |
| L-023 | GO_0030431 | NCT04120363 | still needed | name unchanged in 26.12 ('sleep'); not an Open Targets link for it in 26.12 |
| L-024 | MONDO_0005249 | NCT06692400 | still needed | name unchanged in 26.12 ('pneumonia'); not an Open Targets link for it in 26.12 |
| L-025 | MONDO_0001056 | NCT05517408 | still needed | name unchanged in 26.12 ('gastric cancer'); not an Open Targets link for it in 26.12 |
| L-026 | MONDO_0008233 | NCT00002641 | still needed | name unchanged in 26.12 ('pheochromocytoma'); not an Open Targets link for it in 26.12 |
| L-027 | MONDO_0005246 | NCT03594344 | still needed | name unchanged in 26.12 ('osteomyelitis'); not an Open Targets link for it in 26.12 |
| L-028 | MONDO_0008383 | NCT03329885 | still needed | name unchanged in 26.12 ('rheumatoid arthritis'); not an Open Targets link for it in 26.12 |
| L-029 | MONDO_0005178 | NCT04839315 | still needed | name unchanged in 26.12 ('osteoarthritis'); not an Open Targets link for it in 26.12 |
| L-030 | MONDO_0005136 | NCT01810731 | still needed | name unchanged in 26.12 ('malaria'); not an Open Targets link for it in 26.12 |
| L-031 | MONDO_0100096 | NCT06485752 | still needed | name unchanged in 26.12 ('COVID-19'); not an Open Targets link for it in 26.12 |
| L-032 | MONDO_0010108 | NCT00410657 | still needed | name unchanged in 26.12 ('testicular germ cell tumor'); not an Open Targets link for it in 26.12 |
| L-033 | MONDO_0005062 | NCT01239797 | still needed | name unchanged in 26.12 ('lymphoma'); not an Open Targets link for it in 26.12 |
| L-034 | EFO_0000483 | NCT06977321 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-035 | MONDO_0019471 | NCT07159620 | still needed | name unchanged in 26.12 ('adult T-cell leukemia/lymphoma'); not an Open Targets link for it in 26.12 |
| L-036 | MONDO_0006811 | NCT03276494 | still needed | name unchanged in 26.12 ('intracranial hypotension'); not an Open Targets link for it in 26.12 |
| L-037 | MONDO_0005550 | NCT06024421 | still needed | name unchanged in 26.12 ('infectious disease'); not an Open Targets link for it in 26.12 |
| L-038 | MONDO_0004985 | NCT01168674 | still needed | name unchanged in 26.12 ('bipolar disorder'); not an Open Targets link for it in 26.12 |
| L-039 | GO_0007610 | NCT06862193 | still needed | name unchanged in 26.12 ('behavior'); not an Open Targets link for it in 26.12 |
| L-040 | MONDO_0001402 | NCT04425291 | still needed | name unchanged in 26.12 ('vaginal cancer'); not an Open Targets link for it in 26.12 |
| L-041 | MONDO_0002280 | NCT03878524 | still needed | name unchanged in 26.12 ('anemia'); not an Open Targets link for it in 26.12 |
| L-042 | MONDO_0005300 | NCT07577817 | still needed | name unchanged in 26.12 ('chronic kidney disease'); not an Open Targets link for it in 26.12 |
| L-043 | HP_0100806 | NCT06692400 | still needed | name unchanged in 26.12 ('Sepsis'); not an Open Targets link for it in 26.12 |
| L-044 | HP_0002045 | NCT07150559 | still needed | name unchanged in 26.12 ('Hypothermia'); not an Open Targets link for it in 26.12 |
| L-045 | GO_0007610 | NCT05201534 | still needed | name unchanged in 26.12 ('behavior'); not an Open Targets link for it in 26.12 |
| L-046 | MONDO_0011962 | NCT00002641 | still needed | name unchanged in 26.12 ('endometrial cancer'); not an Open Targets link for it in 26.12 |
| L-047 | MONDO_0002898 | NCT07510061 | still needed | name unchanged in 26.12 ('skin cancer'); not an Open Targets link for it in 26.12 |
| L-048 | HP_0002045 | NCT02722473 | still needed | name unchanged in 26.12 ('Hypothermia'); not an Open Targets link for it in 26.12 |
| L-049 | EFO_0002950 | NCT07531277 | still needed | name unchanged in 26.12 ('pregnancy'); not an Open Targets link for it in 26.12 |
| L-050 | HP_0100806 | NCT00016523 | still needed | name unchanged in 26.12 ('Sepsis'); not an Open Targets link for it in 26.12 |
| L-051 | MP_0001845 | NCT02198924 | still needed | name unchanged in 26.12 ('inflammation'); not an Open Targets link for it in 26.12 |
| L-052 | MONDO_0005066 | NCT03089723 | still needed | name unchanged in 26.12 ('metabolic disease'); not an Open Targets link for it in 26.12 |
| L-053 | MONDO_0000956 | NCT00569309 | still needed | name unchanged in 26.12 ('small intestine cancer'); not an Open Targets link for it in 26.12 |
| L-054 | MONDO_0005065 | NCT06538376 | still needed | name unchanged in 26.12 ('mesothelioma'); not an Open Targets link for it in 26.12 |
| L-055 | MONDO_0006270 | NCT01849250 | still needed | name unchanged in 26.12 ('lobular breast carcinoma in situ'); not an Open Targets link for it in 26.12 |
| L-056 | MONDO_0024292 | NCT05518929 | still needed | name unchanged in 26.12 ('gastrointestinal polyp'); not an Open Targets link for it in 26.12 |
| L-057 | MONDO_0005059 | NCT02385110 | still needed | name unchanged in 26.12 ('leukemia'); not an Open Targets link for it in 26.12 |
| L-058 | MONDO_0021108 | NCT04325685 | still needed | name unchanged in 26.12 ('meningitis'); not an Open Targets link for it in 26.12 |
| L-059 | EFO_0007585 | NCT04001010 | still needed | name unchanged in 26.12 ('Cannabis use'); not an Open Targets link for it in 26.12 |
| L-060 | MONDO_0021074 | NCT00006348 | still needed | name unchanged in 26.12 ('precancerous condition'); not an Open Targets link for it in 26.12 |
| L-061 | MONDO_0000918 | NCT07664956 | still needed | name unchanged in 26.12 ('endometritis'); not an Open Targets link for it in 26.12 |
| L-062 | MONDO_0005046 | NCT05507242 | still needed | name unchanged in 26.12 ('immune system disorder'); not an Open Targets link for it in 26.12 |
| L-063 | HP_0030834 | NCT07123805 | still needed | name unchanged in 26.12 ('Shoulder pain'); not an Open Targets link for it in 26.12 |
| L-064 | GO_0042697 | NCT01457937 | still needed | name unchanged in 26.12 ('menopause'); not an Open Targets link for it in 26.12 |
| L-065 | MONDO_0005266 | NCT06124586 | still needed | name unchanged in 26.12 ('diabetic retinopathy'); not an Open Targets link for it in 26.12 |
| L-066 | MONDO_0004907 | NCT01929330 | still needed | name unchanged in 26.12 ('alopecia'); not an Open Targets link for it in 26.12 |
| L-067 | MONDO_0005091 | NCT04444700 | still needed | name unchanged in 26.12 ('severe acute respiratory syndrome'); not an Open Targets link for it in 26.12 |
| L-068 | MONDO_0008087 | NCT01401257 | still needed | name unchanged in 26.12 ('hereditary neuropathy with liability to pressure palsies'); not an Open Targets link for it in 26.12 |
| L-069 | EFO_0000483 | NCT06652828 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-070 | MONDO_0024644 | NCT07732283 | still needed | name unchanged in 26.12 ('myocardial ischemia'); not an Open Targets link for it in 26.12 |
| L-071 | EFO_0010064 | NCT07277907 | still needed | name unchanged in 26.12 ('Pharmacotherapy'); not an Open Targets link for it in 26.12 |
| L-072 | MONDO_0005059 | NCT01222195 | still needed | name unchanged in 26.12 ('leukemia'); not an Open Targets link for it in 26.12 |
| L-073 | MONDO_0005015 | NCT06871293 | still needed | name unchanged in 26.12 ('diabetes mellitus'); not an Open Targets link for it in 26.12 |
| L-074 | MONDO_0005091 | NCT04402060 | still needed | name unchanged in 26.12 ('severe acute respiratory syndrome'); not an Open Targets link for it in 26.12 |
| L-075 | HP_0000093 | NCT01760096 | still needed | name unchanged in 26.12 ('Proteinuria'); not an Open Targets link for it in 26.12 |
| L-076 | EFO_0003953 | NCT04273035 | still needed | name unchanged in 26.12 ('circumcision'); not an Open Targets link for it in 26.12 |
| L-077 | MONDO_0005059 | NCT00132015 | still needed | name unchanged in 26.12 ('leukemia'); not an Open Targets link for it in 26.12 |
| L-078 | MONDO_0008315 | NCT04446429 | still needed | name unchanged in 26.12 ('prostate cancer'); not an Open Targets link for it in 26.12 |
| L-079 | HP_0011106 | NCT03894800 | still needed | name unchanged in 26.12 ('Hypovolemia'); not an Open Targets link for it in 26.12 |
| L-080 | MONDO_0001325 | NCT00955929 | still needed | name unchanged in 26.12 ('penile cancer'); not an Open Targets link for it in 26.12 |
| L-081 | MONDO_0021074 | NCT00879879 | still needed | name unchanged in 26.12 ('precancerous condition'); not an Open Targets link for it in 26.12 |
| L-082 | MONDO_0002683 | NCT02967380 | still needed | name unchanged in 26.12 ('adult choroid plexus neoplasm'); not an Open Targets link for it in 26.12 |
| L-083 | MONDO_0005362 | NCT01230762 | still needed | name unchanged in 26.12 ('erectile dysfunction'); not an Open Targets link for it in 26.12 |
| L-084 | MONDO_0004979 | NCT00452400 | still needed | name unchanged in 26.12 ('asthma'); not an Open Targets link for it in 26.12 |
| L-085 | MONDO_0003233 | NCT05317390 | still needed | name unchanged in 26.12 ('essential tremor'); not an Open Targets link for it in 26.12 |
| L-086 | MONDO_0005089 | NCT00253552 | still needed | name unchanged in 26.12 ('sarcoma'); not an Open Targets link for it in 26.12 |
| L-087 | EFO_0008585 | NCT03858777 | still needed | name unchanged in 26.12 ('ST Elevation Myocardial Infarction'); not an Open Targets link for it in 26.12 |
| L-088 | EFO_0000195 | NCT07383220 | still needed | name unchanged in 26.12 ('metabolic syndrome'); not an Open Targets link for it in 26.12 |
| L-089 | MONDO_0005133 | NCT06426316 | still needed | name unchanged in 26.12 ('endometriosis'); not an Open Targets link for it in 26.12 |
| L-090 | MONDO_0001056 | NCT05518929 | still needed | name unchanged in 26.12 ('gastric cancer'); not an Open Targets link for it in 26.12 |
| L-091 | MONDO_0005083 | NCT04843631 | still needed | name unchanged in 26.12 ('psoriasis'); not an Open Targets link for it in 26.12 |
| L-092 | GO_0007613 | NCT05929898 | still needed | name unchanged in 26.12 ('memory'); not an Open Targets link for it in 26.12 |
| L-093 | MONDO_0005027 | NCT07713706 | still needed | name unchanged in 26.12 ('epilepsy'); not an Open Targets link for it in 26.12 |
| L-094 | MONDO_0004979 | NCT05443321 | still needed | name unchanged in 26.12 ('asthma'); not an Open Targets link for it in 26.12 |
| L-095 | MONDO_0005627 | NCT00790569 | still needed | name unchanged in 26.12 ('head and neck cancer'); not an Open Targets link for it in 26.12 |
| L-096 | HP_0012532 | NCT06893822 | still needed | name unchanged in 26.12 ('Chronic pain'); not an Open Targets link for it in 26.12 |
| L-097 | EFO_0000483 | NCT06280924 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-098 | GSSO_000414 | NCT05617859 | still needed | name unchanged in 26.12 ('sexuality'); not an Open Targets link for it in 26.12 |
| L-099 | MONDO_0002814 | NCT07901582 | still needed | name unchanged in 26.12 ('adrenal carcinoma'); not an Open Targets link for it in 26.12 |
| L-100 | EFO_0009444 | NCT06226168 | still needed | name unchanged in 26.12 ('hypoxia'); not an Open Targets link for it in 26.12 |
| L-101 | MONDO_0002367 | NCT00790569 | still needed | name unchanged in 26.12 ('kidney cancer'); not an Open Targets link for it in 26.12 |
| L-102 | HP_0100749 | NCT01823185 | still needed | name unchanged in 26.12 ('Chest pain'); not an Open Targets link for it in 26.12 |
| L-103 | EFO_0000513 | NCT05623059 | still needed | name unchanged in 26.12 ('genotype'); not an Open Targets link for it in 26.12 |
| L-104 | MONDO_0018896 | NCT04588194 | still needed | name unchanged in 26.12 ('thrombotic thrombocytopenic purpura'); not an Open Targets link for it in 26.12 |
| L-105 | MONDO_0005068 | NCT00418288 | still needed | name unchanged in 26.12 ('myocardial infarction'); not an Open Targets link for it in 26.12 |
| L-106 | EFO_0000483 | NCT07496203 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-107 | MONDO_0007576 | NCT03174275 | still needed | name unchanged in 26.12 ('esophageal cancer'); not an Open Targets link for it in 26.12 |
| L-108 | HP_0000238 | NCT03513757 | still needed | name unchanged in 26.12 ('Hydrocephalus'); not an Open Targets link for it in 26.12 |
| L-109 | EFO_0022597 | NCT02042196 | still needed | name unchanged in 26.12 ('aging'); not an Open Targets link for it in 26.12 |
| L-110 | MONDO_0005011 | NCT07724990 | still needed | name unchanged in 26.12 ('Crohn disease'); not an Open Targets link for it in 26.12 |
| L-111 | GO_0002524 | NCT06348849 | still needed | name unchanged in 26.12 ('hypersensitivity'); not an Open Targets link for it in 26.12 |
| L-112 | HP_0100543 | NCT06242535 | still needed | name unchanged in 26.12 ('Cognitive impairment'); not an Open Targets link for it in 26.12 |
| L-113 | EFO_0009473 | NCT05480436 | still needed | name unchanged in 26.12 ('hemolysis'); not an Open Targets link for it in 26.12 |
| L-114 | EFO_0000513 | NCT00629967 | still needed | name unchanged in 26.12 ('genotype'); not an Open Targets link for it in 26.12 |
| L-115 | EFO_0009444 | NCT07936006 | still needed | name unchanged in 26.12 ('hypoxia'); not an Open Targets link for it in 26.12 |
| L-116 | MONDO_0005129 | NCT04635020 | still needed | name unchanged in 26.12 ('cataract'); not an Open Targets link for it in 26.12 |
| L-117 | MONDO_0005129 | NCT04057053 | still needed | name unchanged in 26.12 ('cataract'); not an Open Targets link for it in 26.12 |
| L-118 | MONDO_0004580 | NCT06305416 | still needed | name unchanged in 26.12 ('retinal degeneration'); not an Open Targets link for it in 26.12 |
| L-119 | MONDO_0005383 | NCT02615119 | still needed | name unchanged in 26.12 ('panic disorder'); not an Open Targets link for it in 26.12 |
| L-120 | MONDO_0007576 | NCT00790569 | still needed | name unchanged in 26.12 ('esophageal cancer'); not an Open Targets link for it in 26.12 |
| L-121 | GO_0007588 | NCT00881062 | still needed | name unchanged in 26.12 ('excretion'); not an Open Targets link for it in 26.12 |
| L-122 | MONDO_0005076 | NCT02946801 | still needed | name unchanged in 26.12 ('periodontitis'); not an Open Targets link for it in 26.12 |
| L-123 | MONDO_0005091 | NCT04839146 | still needed | name unchanged in 26.12 ('severe acute respiratory syndrome'); not an Open Targets link for it in 26.12 |
| L-124 | MONDO_0001627 | NCT00914095 | still needed | name unchanged in 26.12 ('dementia'); not an Open Targets link for it in 26.12 |
| L-125 | MONDO_0011849 | NCT01988103 | still needed | name unchanged in 26.12 ('psoriatic arthritis'); not an Open Targets link for it in 26.12 |
| L-126 | EFO_0000483 | NCT06943898 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-127 | HP_0000752 | NCT05618470 | still needed | name unchanged in 26.12 ('Hyperactivity'); not an Open Targets link for it in 26.12 |
| L-128 | MP_0001845 | NCT04774159 | still needed | name unchanged in 26.12 ('inflammation'); not an Open Targets link for it in 26.12 |
| L-129 | MONDO_0005526 | NCT00307567 | still needed | name unchanged in 26.12 ('tetanus'); not an Open Targets link for it in 26.12 |
| L-130 | EFO_0000544 | NCT01226069 | still needed | name unchanged in 26.12 ('infection'); not an Open Targets link for it in 26.12 |
| L-131 | HP_0002180 | NCT04480333 | still needed | name unchanged in 26.12 ('Neurodegeneration'); not an Open Targets link for it in 26.12 |
| L-132 | MONDO_0021074 | NCT00661999 | still needed | name unchanged in 26.12 ('precancerous condition'); not an Open Targets link for it in 26.12 |
| L-133 | MONDO_0005084 | NCT07497711 | still needed | name unchanged in 26.12 ('mental disorder'); not an Open Targets link for it in 26.12 |
| L-134 | EFO_0000483 | NCT05234125 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-135 | MP_0001845 | NCT03889743 | still needed | name unchanged in 26.12 ('inflammation'); not an Open Targets link for it in 26.12 |
| L-136 | MONDO_0004658 | NCT02954874 | still needed | name unchanged in 26.12 ('breast carcinoma in situ'); not an Open Targets link for it in 26.12 |
| L-137 | MONDO_0005148 | NCT00888238 | still needed | name unchanged in 26.12 ('type 2 diabetes mellitus'); not an Open Targets link for it in 26.12 |
| L-138 | MONDO_0021074 | NCT00811408 | still needed | name unchanged in 26.12 ('precancerous condition'); not an Open Targets link for it in 26.12 |
| L-139 | HP_0012531 | NCT00796458 | still needed | name unchanged in 26.12 ('Pain'); not an Open Targets link for it in 26.12 |
| L-140 | MONDO_0006058 | NCT04040231 | still needed | name unchanged in 26.12 ('Wilms tumor'); not an Open Targets link for it in 26.12 |
| L-141 | MONDO_0010811 | NCT04446429 | still needed | name unchanged in 26.12 ('benign prostatic hyperplasia'); not an Open Targets link for it in 26.12 |
| L-142 | MONDO_0004992 | NCT00075179 | still needed | name unchanged in 26.12 ('cancer'); not an Open Targets link for it in 26.12 |
| L-143 | MONDO_0000956 | NCT00025441 | still needed | name unchanged in 26.12 ('small intestine cancer'); not an Open Targets link for it in 26.12 |
| L-144 | MONDO_0005091 | NCT04515147 | still needed | name unchanged in 26.12 ('severe acute respiratory syndrome'); not an Open Targets link for it in 26.12 |
| L-145 | MONDO_0006592 | NCT02330237 | still needed | name unchanged in 26.12 ('parapsoriasis'); not an Open Targets link for it in 26.12 |
| L-146 | MONDO_0005325 | NCT07263295 | still needed | name unchanged in 26.12 ('radius fracture'); not an Open Targets link for it in 26.12 |
| L-147 | MONDO_0016982 | NCT01042379 | still needed | name unchanged in 26.12 ('angiosarcoma'); not an Open Targets link for it in 26.12 |
| L-148 | MONDO_0005526 | NCT00463437 | still needed | name unchanged in 26.12 ('tetanus'); not an Open Targets link for it in 26.12 |
| L-149 | MONDO_0007915 | NCT02151409 | still needed | name unchanged in 26.12 ('systemic lupus erythematosus'); not an Open Targets link for it in 26.12 |
| L-150 | HP_0100749 | NCT07579182 | still needed | name unchanged in 26.12 ('Chest pain'); not an Open Targets link for it in 26.12 |
| L-151 | HP_0012532 | NCT04172272 | still needed | name unchanged in 26.12 ('Chronic pain'); not an Open Targets link for it in 26.12 |
| L-152 | GO_0007610 | NCT06414668 | still needed | name unchanged in 26.12 ('behavior'); not an Open Targets link for it in 26.12 |
| L-153 | MONDO_0005667 | NCT07421011 | still needed | name unchanged in 26.12 ('biliary dyskinesia'); not an Open Targets link for it in 26.12 |
| L-154 | MONDO_0005249 | NCT04298606 | still needed | name unchanged in 26.12 ('pneumonia'); not an Open Targets link for it in 26.12 |
| L-155 | EFO_0000483 | NCT07952074 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-156 | HP_0025502 | NCT03407079 | still needed | name unchanged in 26.12 ('Overweight'); not an Open Targets link for it in 26.12 |
| L-157 | EFO_0022597 | NCT06792877 | still needed | name unchanged in 26.12 ('aging'); not an Open Targets link for it in 26.12 |
| L-158 | MONDO_0005059 | NCT00093366 | still needed | name unchanged in 26.12 ('leukemia'); not an Open Targets link for it in 26.12 |
| L-159 | HP_0001336 | NCT05317390 | still needed | name unchanged in 26.12 ('Myoclonus'); not an Open Targets link for it in 26.12 |
| L-160 | MONDO_0018906 | NCT01118845 | still needed | name unchanged in 26.12 ('follicular lymphoma'); not an Open Targets link for it in 26.12 |
| L-161 | EFO_1002005 | NCT07721220 | still needed | name unchanged in 26.12 ('lumbar disc herniation'); not an Open Targets link for it in 26.12 |
| L-162 | MONDO_0005059 | NCT00488605 | still needed | name unchanged in 26.12 ('leukemia'); not an Open Targets link for it in 26.12 |
| L-163 | MONDO_0005091 | NCT04357730 | still needed | name unchanged in 26.12 ('severe acute respiratory syndrome'); not an Open Targets link for it in 26.12 |
| L-164 | MONDO_0008170 | NCT00002641 | still needed | name unchanged in 26.12 ('ovarian cancer'); not an Open Targets link for it in 26.12 |
| L-165 | MONDO_0006624 | NCT01737684 | still needed | name unchanged in 26.12 ('overactive bladder'); not an Open Targets link for it in 26.12 |
| L-166 | MONDO_0018975 | NCT01125046 | still needed | name unchanged in 26.12 ('neurofibromatosis type 1'); not an Open Targets link for it in 26.12 |
| L-167 | EFO_0022597 | NCT04970888 | still needed | name unchanged in 26.12 ('aging'); not an Open Targets link for it in 26.12 |
| L-168 | EFO_0000483 | NCT07439224 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-169 | MONDO_0005105 | NCT01272609 | still needed | name unchanged in 26.12 ('melanoma'); not an Open Targets link for it in 26.12 |
| L-170 | EFO_0003940 | NCT05641116 | still needed | name unchanged in 26.12 ('physical activity'); not an Open Targets link for it in 26.12 |
| L-171 | MONDO_0007576 | NCT06081647 | still needed | name unchanged in 26.12 ('esophageal cancer'); not an Open Targets link for it in 26.12 |
| L-172 | HP_0002027 | NCT00240123 | still needed | name unchanged in 26.12 ('Abdominal pain'); not an Open Targets link for it in 26.12 |
| L-173 | EFO_0022597 | NCT06399900 | still needed | name unchanged in 26.12 ('aging'); not an Open Targets link for it in 26.12 |
| L-174 | MONDO_0001056 | NCT00790569 | still needed | name unchanged in 26.12 ('gastric cancer'); not an Open Targets link for it in 26.12 |
| L-175 | MONDO_0018177 | NCT00354913 | still needed | name unchanged in 26.12 ('glioblastoma'); not an Open Targets link for it in 26.12 |
| L-176 | MONDO_0005249 | NCT06593756 | still needed | name unchanged in 26.12 ('pneumonia'); not an Open Targets link for it in 26.12 |
| L-177 | MONDO_0005133 | NCT07508358 | still needed | name unchanged in 26.12 ('endometriosis'); not an Open Targets link for it in 26.12 |
| L-178 | MONDO_0008903 | NCT00957424 | still needed | name unchanged in 26.12 ('lung cancer'); not an Open Targets link for it in 26.12 |
| L-179 | MONDO_0005362 | NCT00210704 | still needed | name unchanged in 26.12 ('erectile dysfunction'); not an Open Targets link for it in 26.12 |
| L-180 | MONDO_0005011 | NCT06426316 | still needed | name unchanged in 26.12 ('Crohn disease'); not an Open Targets link for it in 26.12 |
| L-181 | MONDO_0968951 | NCT04398251 | still needed | name unchanged in 26.12 ('hypouricemia, renal'); not an Open Targets link for it in 26.12 |
| L-182 | MONDO_0004496 | NCT07482865 | still needed | name unchanged in 26.12 ('myocarditis'); not an Open Targets link for it in 26.12 |
| L-183 | HP_0001920 | NCT02476526 | still needed | name unchanged in 26.12 ('Renal artery stenosis'); not an Open Targets link for it in 26.12 |
| L-184 | MONDO_0005180 | NCT07105384 | still needed | name unchanged in 26.12 ('Parkinson disease'); not an Open Targets link for it in 26.12 |
| L-185 | MONDO_0004981 | NCT04157881 | still needed | name unchanged in 26.12 ('atrial fibrillation'); not an Open Targets link for it in 26.12 |
| L-186 | MONDO_0005091 | NCT04324463 | still needed | name unchanged in 26.12 ('severe acute respiratory syndrome'); not an Open Targets link for it in 26.12 |
| L-187 | MONDO_0008383 | NCT02151409 | still needed | name unchanged in 26.12 ('rheumatoid arthritis'); not an Open Targets link for it in 26.12 |
| L-188 | EFO_0022597 | NCT06953375 | still needed | name unchanged in 26.12 ('aging'); not an Open Targets link for it in 26.12 |
| L-189 | MONDO_0011962 | NCT00003939 | still needed | name unchanged in 26.12 ('endometrial cancer'); not an Open Targets link for it in 26.12 |
| L-190 | MONDO_0006451 | NCT00003662 | still needed | name unchanged in 26.12 ('thymic carcinoma'); not an Open Targets link for it in 26.12 |
| L-191 | MONDO_0018177 | NCT00615927 | still needed | name unchanged in 26.12 ('glioblastoma'); not an Open Targets link for it in 26.12 |
| L-192 | EFO_0003925 | NCT07709364 | still needed | name unchanged in 26.12 ('cognition'); not an Open Targets link for it in 26.12 |
| L-193 | MONDO_0006085 | NCT00792766 | still needed | name unchanged in 26.12 ('angiolipoma'); not an Open Targets link for it in 26.12 |
| L-194 | MONDO_0003004 | NCT02032173 | still needed | name unchanged in 26.12 ('macular degeneration'); not an Open Targets link for it in 26.12 |
| L-195 | HP_0002315 | NCT03513757 | still needed | name unchanged in 26.12 ('Headache'); not an Open Targets link for it in 26.12 |
| L-196 | HP_0001824 | NCT02871219 | still needed | name unchanged in 26.12 ('Weight loss'); not an Open Targets link for it in 26.12 |
| L-197 | MONDO_0005937 | NCT06644573 | still needed | name unchanged in 26.12 ('REM sleep behavior disorder'); not an Open Targets link for it in 26.12 |
| L-198 | MONDO_0019200 | NCT05147701 | still needed | name unchanged in 26.12 ('retinitis pigmentosa'); not an Open Targets link for it in 26.12 |
| L-199 | MONDO_0011918 | NCT06374277 | still needed | name unchanged in 26.12 ('anxiety'); not an Open Targets link for it in 26.12 |
| L-200 | MONDO_0004695 | NCT04115631 | still needed | name unchanged in 26.12 ('liver lymphoma'); not an Open Targets link for it in 26.12 |
| L-201 | HP_0002716 | NCT02506933 | still needed | name unchanged in 26.12 ('Lymphadenopathy'); not an Open Targets link for it in 26.12 |
| L-202 | MONDO_0005300 | NCT05294458 | still needed | name unchanged in 26.12 ('chronic kidney disease'); not an Open Targets link for it in 26.12 |
| L-203 | MONDO_0001056 | NCT07139366 | still needed | name unchanged in 26.12 ('gastric cancer'); not an Open Targets link for it in 26.12 |
| L-204 | EFO_1001280 | NCT03309358 | still needed | name unchanged in 26.12 ('Burkholderia Infections'); not an Open Targets link for it in 26.12 |
| L-205 | HP_0031217 | NCT00335478 | still needed | name unchanged in 26.12 ('Hot flashes'); not an Open Targets link for it in 26.12 |
| L-207 | GO_0030431 | NCT07676110 | still needed | name unchanged in 26.12 ('sleep'); not an Open Targets link for it in 26.12 |
| L-208 | MONDO_0005062 | NCT00132015 | still needed | name unchanged in 26.12 ('lymphoma'); not an Open Targets link for it in 26.12 |
| L-209 | MONDO_0005311 | NCT00368576 | still needed | name unchanged in 26.12 ('atherosclerosis'); not an Open Targets link for it in 26.12 |
| L-210 | GO_0007610 | NCT05400837 | still needed | name unchanged in 26.12 ('behavior'); not an Open Targets link for it in 26.12 |
| L-211 | GO_0044850 | NCT03908320 | still needed | name unchanged in 26.12 ('menstrual cycle'); not an Open Targets link for it in 26.12 |
| L-212 | MONDO_0005252 | NCT01318811 | still needed | name unchanged in 26.12 ('heart failure'); not an Open Targets link for it in 26.12 |
| L-213 | MONDO_0021667 | NCT02616523 | still needed | name unchanged in 26.12 ('neuralgia'); not an Open Targets link for it in 26.12 |
| L-214 | GO_0007610 | NCT06500988 | still needed | name unchanged in 26.12 ('behavior'); not an Open Targets link for it in 26.12 |
| L-215 | MONDO_0008420 | NCT07890415 | still needed | name unchanged in 26.12 ('seborrheic keratosis'); not an Open Targets link for it in 26.12 |
| L-216 | MONDO_0005091 | NCT04449276 | still needed | name unchanged in 26.12 ('severe acute respiratory syndrome'); not an Open Targets link for it in 26.12 |
| L-217 | MONDO_0021074 | NCT00424242 | still needed | name unchanged in 26.12 ('precancerous condition'); not an Open Targets link for it in 26.12 |
| L-218 | GO_0042697 | NCT00697463 | still needed | name unchanged in 26.12 ('menopause'); not an Open Targets link for it in 26.12 |
| L-219 | EFO_0010702 | NCT07886944 | still needed | name unchanged in 26.12 ('opioid use disorder'); not an Open Targets link for it in 26.12 |
| L-220 | MONDO_1040026 | NCT04460937 | still needed | name unchanged in 26.12 ('metastatic malignant neoplasm in the brain'); not an Open Targets link for it in 26.12 |
| L-221 | MONDO_0005180 | NCT05317390 | still needed | name unchanged in 26.12 ('Parkinson disease'); not an Open Targets link for it in 26.12 |
| L-222 | MONDO_0005700 | NCT00002315 | still needed | name unchanged in 26.12 ('chickenpox'); not an Open Targets link for it in 26.12 |
| L-223 | EFO_0000483 | NCT02150434 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-224 | MONDO_0005091 | NCT04318015 | still needed | name unchanged in 26.12 ('severe acute respiratory syndrome'); not an Open Targets link for it in 26.12 |
| L-225 | MONDO_0005015 | NCT07115953 | still needed | name unchanged in 26.12 ('diabetes mellitus'); not an Open Targets link for it in 26.12 |
| L-226 | MONDO_0010621 | NCT07248748 | still needed | name unchanged in 26.12 ('CHILD syndrome'); not an Open Targets link for it in 26.12 |
| L-227 | MONDO_0004323 | NCT01373697 | still needed | name unchanged in 26.12 ('muscular atrophy'); not an Open Targets link for it in 26.12 |
| L-228 | MONDO_0005306 | NCT03329885 | still needed | name unchanged in 26.12 ('ankylosing spondylitis'); not an Open Targets link for it in 26.12 |
| L-229 | MONDO_0005575 | NCT02386826 | still needed | name unchanged in 26.12 ('colorectal cancer'); not an Open Targets link for it in 26.12 |
| L-230 | MONDO_0005091 | NCT04335786 | still needed | name unchanged in 26.12 ('severe acute respiratory syndrome'); not an Open Targets link for it in 26.12 |
| L-231 | MONDO_0005386 | NCT06775028 | still needed | name unchanged in 26.12 ('peripheral arterial disease'); not an Open Targets link for it in 26.12 |
| L-232 | EFO_0000483 | NCT03808584 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-233 | HP_0012735 | NCT07411417 | still needed | name unchanged in 26.12 ('Cough'); not an Open Targets link for it in 26.12 |
| L-234 | EFO_0000513 | NCT06892171 | still needed | name unchanged in 26.12 ('genotype'); not an Open Targets link for it in 26.12 |
| L-235 | MONDO_0002280 | NCT02101944 | still needed | name unchanged in 26.12 ('anemia'); not an Open Targets link for it in 26.12 |
| L-236 | MONDO_0044753 | NCT02625194 | still needed | name unchanged in 26.12 ('lumbar spinal stenosis'); not an Open Targets link for it in 26.12 |
| L-237 | EFO_0005762 | NCT03540095 | still needed | name unchanged in 26.12 ('neuropathic pain'); not an Open Targets link for it in 26.12 |
| L-238 | MONDO_0013600 | NCT00886314 | still needed | name unchanged in 26.12 ('insomnia'); not an Open Targets link for it in 26.12 |
| L-239 | MONDO_0005146 | NCT06073886 | still needed | name unchanged in 26.12 ('post-traumatic stress disorder'); not an Open Targets link for it in 26.12 |
| L-240 | MONDO_0005627 | NCT00056004 | still needed | name unchanged in 26.12 ('head and neck cancer'); not an Open Targets link for it in 26.12 |
| L-241 | MONDO_0004992 | NCT04110756 | still needed | name unchanged in 26.12 ('cancer'); not an Open Targets link for it in 26.12 |
| L-242 | MONDO_0005015 | NCT06623396 | still needed | name unchanged in 26.12 ('diabetes mellitus'); not an Open Targets link for it in 26.12 |
| L-243 | MONDO_0013098 | NCT04601909 | still needed | name unchanged in 26.12 ('noise induced hearing loss'); not an Open Targets link for it in 26.12 |
| L-244 | MONDO_0004994 | NCT07116525 | still needed | name unchanged in 26.12 ('cardiomyopathy'); not an Open Targets link for it in 26.12 |
| L-245 | EFO_0000483 | NCT05216042 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-246 | MONDO_0005150 | NCT01638858 | still needed | name unchanged in 26.12 ('age-related macular degeneration'); not an Open Targets link for it in 26.12 |
| L-247 | EFO_0022597 | NCT06032065 | still needed | name unchanged in 26.12 ('aging'); not an Open Targets link for it in 26.12 |
| L-248 | MONDO_0004979 | NCT01007721 | still needed | name unchanged in 26.12 ('asthma'); not an Open Targets link for it in 26.12 |
| L-249 | MONDO_0003004 | NCT00308477 | still needed | name unchanged in 26.12 ('macular degeneration'); not an Open Targets link for it in 26.12 |
| L-250 | MONDO_0040677 | NCT03676101 | still needed | name unchanged in 26.12 ('invasive carcinoma'); not an Open Targets link for it in 26.12 |
| L-251 | EFO_0020988 | NCT04750070 | still needed | name unchanged in 26.12 ('blood transfusion'); not an Open Targets link for it in 26.12 |
| L-252 | MONDO_0005059 | NCT00790569 | still needed | name unchanged in 26.12 ('leukemia'); not an Open Targets link for it in 26.12 |
| L-253 | MONDO_0000448 | NCT06377033 | still needed | name unchanged in 26.12 ('paraganglioma'); not an Open Targets link for it in 26.12 |
| L-254 | EFO_0000651 | NCT06892171 | still needed | name unchanged in 26.12 ('phenotype'); not an Open Targets link for it in 26.12 |
| L-255 | MONDO_0001402 | NCT04895020 | still needed | name unchanged in 26.12 ('vaginal cancer'); not an Open Targets link for it in 26.12 |
| L-256 | MONDO_0004110 | NCT01769911 | still needed | name unchanged in 26.12 ('refractory hairy cell leukemia'); not an Open Targets link for it in 26.12 |
| L-257 | MONDO_0001437 | NCT04326036 | still needed | name unchanged in 26.12 ('pulmonary alveolar proteinosis'); not an Open Targets link for it in 26.12 |
| L-258 | HP_0025502 | NCT02553915 | still needed | name unchanged in 26.12 ('Overweight'); not an Open Targets link for it in 26.12 |
| L-259 | HP_0001873 | NCT03355742 | still needed | name unchanged in 26.12 ('Thrombocytopenia'); not an Open Targets link for it in 26.12 |
| L-260 | MONDO_0000956 | NCT00410462 | still needed | name unchanged in 26.12 ('small intestine cancer'); not an Open Targets link for it in 26.12 |
| L-261 | HP_0100543 | NCT06180902 | still needed | name unchanged in 26.12 ('Cognitive impairment'); not an Open Targets link for it in 26.12 |
| L-262 | MONDO_0006687 | NCT00001524 | still needed | name unchanged in 26.12 ('burning mouth syndrome'); not an Open Targets link for it in 26.12 |
| L-263 | MONDO_0008903 | NCT02293005 | still needed | name unchanged in 26.12 ('lung cancer'); not an Open Targets link for it in 26.12 |
| L-264 | MP_0001845 | NCT05979207 | still needed | name unchanged in 26.12 ('inflammation'); not an Open Targets link for it in 26.12 |
| L-265 | MONDO_0002280 | NCT01392989 | still needed | name unchanged in 26.12 ('anemia'); not an Open Targets link for it in 26.12 |
| L-266 | MONDO_0002268 | NCT05742568 | still needed | name unchanged in 26.12 ('dyspepsia'); not an Open Targets link for it in 26.12 |
| L-267 | MP_0001845 | NCT02151409 | still needed | name unchanged in 26.12 ('inflammation'); not an Open Targets link for it in 26.12 |
| L-268 | MONDO_0008233 | NCT00002764 | still needed | name unchanged in 26.12 ('pheochromocytoma'); not an Open Targets link for it in 26.12 |
| L-269 | EFO_0003940 | NCT07009223 | still needed | name unchanged in 26.12 ('physical activity'); not an Open Targets link for it in 26.12 |
| L-270 | EFO_0003940 | NCT07024966 | still needed | name unchanged in 26.12 ('physical activity'); not an Open Targets link for it in 26.12 |
| L-271 | MONDO_0019087 | NCT03924466 | still needed | name unchanged in 26.12 ('cholangiocarcinoma'); not an Open Targets link for it in 26.12 |
| L-272 | MONDO_0005252 | NCT07632027 | still needed | name unchanged in 26.12 ('heart failure'); not an Open Targets link for it in 26.12 |
| L-273 | MONDO_0005311 | NCT01352702 | still needed | name unchanged in 26.12 ('atherosclerosis'); not an Open Targets link for it in 26.12 |
| L-274 | EFO_0004327 | NCT03830762 | still needed | name unchanged in 26.12 ('electrocardiography'); not an Open Targets link for it in 26.12 |
| L-275 | EFO_0010064 | NCT03485417 | still needed | name unchanged in 26.12 ('Pharmacotherapy'); not an Open Targets link for it in 26.12 |
| L-276 | MONDO_0005627 | NCT00957424 | still needed | name unchanged in 26.12 ('head and neck cancer'); not an Open Targets link for it in 26.12 |
| L-277 | GO_0042697 | NCT07356479 | still needed | name unchanged in 26.12 ('menopause'); not an Open Targets link for it in 26.12 |
| L-278 | EFO_0000513 | NCT05916287 | still needed | name unchanged in 26.12 ('genotype'); not an Open Targets link for it in 26.12 |
| L-279 | EFO_0002950 | NCT07467694 | still needed | name unchanged in 26.12 ('pregnancy'); not an Open Targets link for it in 26.12 |
| L-280 | EFO_0000195 | NCT07361887 | still needed | name unchanged in 26.12 ('metabolic syndrome'); not an Open Targets link for it in 26.12 |
| L-281 | MONDO_0018905 | NCT01144403 | still needed | name unchanged in 26.12 ('diffuse large B-cell lymphoma'); not an Open Targets link for it in 26.12 |
| L-282 | MONDO_0005083 | NCT07258745 | still needed | name unchanged in 26.12 ('psoriasis'); not an Open Targets link for it in 26.12 |
| L-283 | MONDO_0005015 | NCT07083388 | still needed | name unchanged in 26.12 ('diabetes mellitus'); not an Open Targets link for it in 26.12 |
| L-284 | HP_0002315 | NCT00957996 | still needed | name unchanged in 26.12 ('Headache'); not an Open Targets link for it in 26.12 |
| L-285 | MONDO_0005072 | NCT00947167 | still needed | name unchanged in 26.12 ('neuroblastoma'); not an Open Targets link for it in 26.12 |
| L-286 | MONDO_0008383 | NCT06426316 | still needed | name unchanged in 26.12 ('rheumatoid arthritis'); not an Open Targets link for it in 26.12 |
| L-287 | MONDO_0005091 | NCT04838847 | still needed | name unchanged in 26.12 ('severe acute respiratory syndrome'); not an Open Targets link for it in 26.12 |
| L-288 | MONDO_0005173 | NCT03122457 | still needed | name unchanged in 26.12 ('actinic keratosis'); not an Open Targets link for it in 26.12 |
| L-289 | MONDO_0017373 | NCT00307567 | still needed | name unchanged in 26.12 ('poliomyelitis'); not an Open Targets link for it in 26.12 |
| L-290 | MONDO_0002367 | NCT00002764 | still needed | name unchanged in 26.12 ('kidney cancer'); not an Open Targets link for it in 26.12 |
| L-291 | MONDO_0004619 | NCT00828022 | still needed | name unchanged in 26.12 ('measles'); not an Open Targets link for it in 26.12 |
| L-292 | MONDO_0005066 | NCT03543540 | still needed | name unchanged in 26.12 ('metabolic disease'); not an Open Targets link for it in 26.12 |
| L-293 | MONDO_0968951 | NCT06310967 | still needed | name unchanged in 26.12 ('hypouricemia, renal'); not an Open Targets link for it in 26.12 |
| L-294 | MONDO_0005386 | NCT07619885 | still needed | name unchanged in 26.12 ('peripheral arterial disease'); not an Open Targets link for it in 26.12 |
| L-295 | MONDO_0100096 | NCT05868239 | still needed | name unchanged in 26.12 ('COVID-19'); not an Open Targets link for it in 26.12 |
| L-296 | EFO_0000195 | NCT03921086 | still needed | name unchanged in 26.12 ('metabolic syndrome'); not an Open Targets link for it in 26.12 |
| L-297 | MONDO_0005339 | NCT04446429 | still needed | name unchanged in 26.12 ('androgenetic alopecia'); not an Open Targets link for it in 26.12 |
| L-298 | MONDO_0002691 | NCT00790569 | still needed | name unchanged in 26.12 ('liver cancer'); not an Open Targets link for it in 26.12 |
| L-299 | EFO_0000483 | NCT06657976 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-300 | MONDO_0002280 | NCT03010358 | still needed | name unchanged in 26.12 ('anemia'); not an Open Targets link for it in 26.12 |
| L-301 | GO_0007610 | NCT04756245 | still needed | name unchanged in 26.12 ('behavior'); not an Open Targets link for it in 26.12 |
| L-302 | MONDO_0005298 | NCT07546552 | still needed | name unchanged in 26.12 ('osteoporosis'); not an Open Targets link for it in 26.12 |
| L-303 | MONDO_0005627 | NCT00666978 | still needed | name unchanged in 26.12 ('head and neck cancer'); not an Open Targets link for it in 26.12 |
| L-304 | MONDO_0005002 | NCT04414267 | still needed | name unchanged in 26.12 ('chronic obstructive pulmonary disease'); not an Open Targets link for it in 26.12 |
| L-305 | MONDO_0000956 | NCT00621036 | still needed | name unchanged in 26.12 ('small intestine cancer'); not an Open Targets link for it in 26.12 |
| L-306 | MONDO_0011962 | NCT00002764 | still needed | name unchanged in 26.12 ('endometrial cancer'); not an Open Targets link for it in 26.12 |
| L-307 | MONDO_0016681 | NCT00615927 | still needed | name unchanged in 26.12 ('gliosarcoma'); not an Open Targets link for it in 26.12 |
| L-308 | MONDO_0013600 | NCT05393830 | still needed | name unchanged in 26.12 ('insomnia'); not an Open Targets link for it in 26.12 |
| L-309 | EFO_0009473 | NCT07755007 | still needed | name unchanged in 26.12 ('hemolysis'); not an Open Targets link for it in 26.12 |
| L-310 | MONDO_0000956 | NCT00589563 | still needed | name unchanged in 26.12 ('small intestine cancer'); not an Open Targets link for it in 26.12 |
| L-311 | MONDO_0005265 | NCT01918813 | still needed | name unchanged in 26.12 ('inflammatory bowel disease'); not an Open Targets link for it in 26.12 |
| L-312 | MONDO_0017373 | NCT00463437 | still needed | name unchanged in 26.12 ('poliomyelitis'); not an Open Targets link for it in 26.12 |
| L-313 | MONDO_0005101 | NCT07223424 | still needed | name unchanged in 26.12 ('ulcerative colitis'); not an Open Targets link for it in 26.12 |
| L-314 | EFO_0004319 | NCT00435370 | still needed | name unchanged in 26.12 ('smoking cessation'); not an Open Targets link for it in 26.12 |
| L-315 | EFO_0022597 | NCT04911491 | still needed | name unchanged in 26.12 ('aging'); not an Open Targets link for it in 26.12 |
| L-316 | MONDO_0001056 | NCT05742568 | still needed | name unchanged in 26.12 ('gastric cancer'); not an Open Targets link for it in 26.12 |
| L-317 | MONDO_0008433 | NCT02876081 | still needed | name unchanged in 26.12 ('small cell lung carcinoma'); not an Open Targets link for it in 26.12 |
| L-318 | MONDO_0004992 | NCT03830320 | still needed | name unchanged in 26.12 ('cancer'); not an Open Targets link for it in 26.12 |
| L-319 | MONDO_0013098 | NCT07304024 | still needed | name unchanged in 26.12 ('noise induced hearing loss'); not an Open Targets link for it in 26.12 |
| L-320 | MONDO_0001056 | NCT04678492 | still needed | name unchanged in 26.12 ('gastric cancer'); not an Open Targets link for it in 26.12 |
| L-322 | MONDO_0018906 | NCT00907348 | still needed | name unchanged in 26.12 ('follicular lymphoma'); not an Open Targets link for it in 26.12 |
| L-323 | MONDO_0005148 | NCT07807059 | still needed | name unchanged in 26.12 ('type 2 diabetes mellitus'); not an Open Targets link for it in 26.12 |
| L-324 | MONDO_0007254 | NCT04481230 | still needed | name unchanged in 26.12 ('breast cancer'); not an Open Targets link for it in 26.12 |
| L-325 | MONDO_0021085 | NCT03597581 | still needed | name unchanged in 26.12 ('gastric neoplasm'); not an Open Targets link for it in 26.12 |
| L-326 | EFO_0000513 | NCT01082796 | still needed | name unchanged in 26.12 ('genotype'); not an Open Targets link for it in 26.12 |
| L-327 | GO_0002524 | NCT06461143 | still needed | name unchanged in 26.12 ('hypersensitivity'); not an Open Targets link for it in 26.12 |
| L-328 | EFO_0022597 | NCT04800588 | still needed | name unchanged in 26.12 ('aging'); not an Open Targets link for it in 26.12 |
| L-329 | MONDO_0016129 | NCT05439772 | still needed | name unchanged in 26.12 ('eosinophilic gastroenteritis'); not an Open Targets link for it in 26.12 |
| L-330 | MONDO_0018044 | NCT06644573 | still needed | name unchanged in 26.12 ('idiopathic hypersomnia'); not an Open Targets link for it in 26.12 |
| L-331 | MONDO_0005062 | NCT07628634 | still needed | name unchanged in 26.12 ('lymphoma'); not an Open Targets link for it in 26.12 |
| L-332 | EFO_0022597 | NCT07330635 | still needed | name unchanged in 26.12 ('aging'); not an Open Targets link for it in 26.12 |
| L-333 | MONDO_0004982 | NCT04325685 | still needed | name unchanged in 26.12 ('pancreatitis'); not an Open Targets link for it in 26.12 |
| L-334 | HP_0001824 | NCT07540754 | still needed | name unchanged in 26.12 ('Weight loss'); not an Open Targets link for it in 26.12 |
| L-335 | HP_0012531 | NCT00390468 | still needed | name unchanged in 26.12 ('Pain'); not an Open Targets link for it in 26.12 |
| L-336 | MONDO_0005542 | NCT00768274 | still needed | name unchanged in 26.12 ('acute coronary syndrome'); not an Open Targets link for it in 26.12 |
| L-337 | EFO_0003913 | NCT02758912 | still needed | name unchanged in 26.12 ('angina pectoris'); not an Open Targets link for it in 26.12 |
| L-338 | MONDO_0007079 | NCT05620940 | still needed | name unchanged in 26.12 ('alcohol dependence'); not an Open Targets link for it in 26.12 |
| L-339 | GO_0042697 | NCT02997995 | still needed | name unchanged in 26.12 ('menopause'); not an Open Targets link for it in 26.12 |
| L-340 | MP_0001845 | NCT07261969 | still needed | name unchanged in 26.12 ('inflammation'); not an Open Targets link for it in 26.12 |
| L-341 | MONDO_0005385 | NCT07075185 | still needed | name unchanged in 26.12 ('vascular disorder'); not an Open Targets link for it in 26.12 |
| L-342 | EFO_0009444 | NCT06417177 | still needed | name unchanged in 26.12 ('hypoxia'); not an Open Targets link for it in 26.12 |
| L-343 | MONDO_0005133 | NCT06671639 | still needed | name unchanged in 26.12 ('endometriosis'); not an Open Targets link for it in 26.12 |
| L-344 | MONDO_0005526 | NCT01810731 | still needed | name unchanged in 26.12 ('tetanus'); not an Open Targets link for it in 26.12 |
| L-345 | HP_0025502 | NCT06735599 | still needed | name unchanged in 26.12 ('Overweight'); not an Open Targets link for it in 26.12 |
| L-346 | EFO_0004316 | NCT03604614 | still needed | name unchanged in 26.12 ('exploratory behavior'); not an Open Targets link for it in 26.12 |
| L-347 | MONDO_0006500 | NCT07890415 | still needed | name unchanged in 26.12 ('hemangioma'); not an Open Targets link for it in 26.12 |
| L-348 | EFO_0022597 | NCT05083546 | still needed | name unchanged in 26.12 ('aging'); not an Open Targets link for it in 26.12 |
| L-349 | HP_0012115 | NCT04846010 | still needed | name unchanged in 26.12 ('Hepatitis'); not an Open Targets link for it in 26.12 |
| L-350 | EFO_0000246 | NCT06514547 | still needed | name unchanged in 26.12 ('age'); not an Open Targets link for it in 26.12 |
| L-351 | MONDO_0005412 | NCT00284908 | still needed | name unchanged in 26.12 ('duodenal ulcer'); not an Open Targets link for it in 26.12 |
| L-352 | EFO_0009581 | NCT07676110 | still needed | name unchanged in 26.12 ('rehabilitation'); not an Open Targets link for it in 26.12 |
| L-353 | GO_0007610 | NCT05092100 | still needed | name unchanged in 26.12 ('behavior'); not an Open Targets link for it in 26.12 |
| L-354 | MONDO_0005559 | NCT07361887 | still needed | name unchanged in 26.12 ('neurodegenerative disease'); not an Open Targets link for it in 26.12 |
| L-355 | EFO_0000483 | NCT03551197 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-356 | MONDO_0007254 | NCT00759837 | still needed | name unchanged in 26.12 ('breast cancer'); not an Open Targets link for it in 26.12 |
| L-357 | MONDO_0002974 | NCT00790569 | still needed | name unchanged in 26.12 ('cervical cancer'); not an Open Targets link for it in 26.12 |
| L-358 | MONDO_0005541 | NCT02070484 | still needed | name unchanged in 26.12 ('spondylolysis'); not an Open Targets link for it in 26.12 |
| L-359 | HP_0012531 | NCT07258290 | still needed | name unchanged in 26.12 ('Pain'); not an Open Targets link for it in 26.12 |
| L-360 | MONDO_0005027 | NCT05435859 | still needed | name unchanged in 26.12 ('epilepsy'); not an Open Targets link for it in 26.12 |
| L-361 | MONDO_0005609 | NCT04523246 | still needed | name unchanged in 26.12 ('herpes zoster'); not an Open Targets link for it in 26.12 |
| L-362 | EFO_0000483 | NCT06916208 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-363 | EFO_1001478 | NCT05979207 | still needed | name unchanged in 26.12 ('systemic inflammatory response syndrome'); not an Open Targets link for it in 26.12 |
| L-364 | GO_0030431 | NCT05806112 | still needed | name unchanged in 26.12 ('sleep'); not an Open Targets link for it in 26.12 |
| L-365 | MONDO_0005068 | NCT00691613 | still needed | name unchanged in 26.12 ('myocardial infarction'); not an Open Targets link for it in 26.12 |
| L-366 | MONDO_0005504 | NCT00307567 | still needed | name unchanged in 26.12 ('diphtheria'); not an Open Targets link for it in 26.12 |
| L-367 | MONDO_0005362 | NCT00229073 | still needed | name unchanged in 26.12 ('erectile dysfunction'); not an Open Targets link for it in 26.12 |
| L-368 | EFO_0009373 | NCT02876107 | still needed | name unchanged in 26.12 ('edema'); not an Open Targets link for it in 26.12 |
| L-369 | EFO_0009581 | NCT06755697 | still needed | name unchanged in 26.12 ('rehabilitation'); not an Open Targets link for it in 26.12 |
| L-370 | EFO_0000544 | NCT00132080 | still needed | name unchanged in 26.12 ('infection'); not an Open Targets link for it in 26.12 |
| L-371 | EFO_0000433 | NCT07510542 | still needed | name unchanged in 26.12 ('duration'); not an Open Targets link for it in 26.12 |
| L-372 | HP_0031273 | NCT05443321 | still needed | name unchanged in 26.12 ('Shock'); not an Open Targets link for it in 26.12 |
| L-373 | MP_0001845 | NCT04227769 | still needed | name unchanged in 26.12 ('inflammation'); not an Open Targets link for it in 26.12 |
| L-374 | MONDO_0002244 | NCT05651061 | still needed | name unchanged in 26.12 ('factor VII deficiency'); not an Open Targets link for it in 26.12 |
| L-375 | MONDO_0005059 | NCT00112983 | still needed | name unchanged in 26.12 ('leukemia'); not an Open Targets link for it in 26.12 |
| L-376 | MONDO_0004975 | NCT03969732 | still needed | name unchanged in 26.12 ('Alzheimer disease'); not an Open Targets link for it in 26.12 |
| L-377 | GO_0002524 | NCT07352813 | still needed | name unchanged in 26.12 ('hypersensitivity'); not an Open Targets link for it in 26.12 |
| L-378 | MONDO_0000956 | NCT00006379 | still needed | name unchanged in 26.12 ('small intestine cancer'); not an Open Targets link for it in 26.12 |
| L-379 | MONDO_0000190 | NCT03715556 | still needed | name unchanged in 26.12 ('ventricular fibrillation'); not an Open Targets link for it in 26.12 |
| L-380 | HP_0001260 | NCT04604444 | still needed | name unchanged in 26.12 ('Dysarthria'); not an Open Targets link for it in 26.12 |
| L-381 | HP_0003419 | NCT06977919 | still needed | name unchanged in 26.12 ('Low back pain'); not an Open Targets link for it in 26.12 |
| L-382 | MONDO_0008170 | NCT00321932 | still needed | name unchanged in 26.12 ('ovarian cancer'); not an Open Targets link for it in 26.12 |
| L-383 | EFO_0000483 | NCT04120363 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-384 | EFO_0009520 | NCT05910580 | still needed | name unchanged in 26.12 ('contraception'); not an Open Targets link for it in 26.12 |
| L-385 | MONDO_0004992 | NCT05142605 | still needed | name unchanged in 26.12 ('cancer'); not an Open Targets link for it in 26.12 |
| L-386 | GO_0007610 | NCT05912270 | still needed | name unchanged in 26.12 ('behavior'); not an Open Targets link for it in 26.12 |
| L-387 | EFO_0000483 | NCT07897253 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-388 | MONDO_0021074 | NCT00589563 | still needed | name unchanged in 26.12 ('precancerous condition'); not an Open Targets link for it in 26.12 |
| L-389 | MONDO_0006916 | NCT07421011 | still needed | name unchanged in 26.12 ('postcholecystectomy syndrome'); not an Open Targets link for it in 26.12 |
| L-390 | EFO_0009444 | NCT07671638 | still needed | name unchanged in 26.12 ('hypoxia'); not an Open Targets link for it in 26.12 |
| L-391 | MONDO_0004619 | NCT01346293 | still needed | name unchanged in 26.12 ('measles'); not an Open Targets link for it in 26.12 |
| L-392 | MONDO_0005015 | NCT01863914 | still needed | name unchanged in 26.12 ('diabetes mellitus'); not an Open Targets link for it in 26.12 |
| L-393 | MONDO_0008903 | NCT05071014 | still needed | name unchanged in 26.12 ('lung cancer'); not an Open Targets link for it in 26.12 |
| L-394 | HP_0100806 | NCT04445220 | still needed | name unchanged in 26.12 ('Sepsis'); not an Open Targets link for it in 26.12 |
| L-395 | MONDO_0011849 | NCT03410992 | still needed | name unchanged in 26.12 ('psoriatic arthritis'); not an Open Targets link for it in 26.12 |
| L-396 | HP_0003124 | NCT00437892 | still needed | name unchanged in 26.12 ('Hypercholesterolemia'); not an Open Targets link for it in 26.12 |
| L-397 | GO_0007586 | NCT06398340 | still needed | name unchanged in 26.12 ('digestion'); not an Open Targets link for it in 26.12 |
| L-398 | MONDO_0020673 | NCT06095050 | still needed | name unchanged in 26.12 ('arterial occlusion'); not an Open Targets link for it in 26.12 |
| L-399 | MONDO_0005059 | NCT02530463 | still needed | name unchanged in 26.12 ('leukemia'); not an Open Targets link for it in 26.12 |
| L-400 | EFO_0022597 | NCT05522075 | still needed | name unchanged in 26.12 ('aging'); not an Open Targets link for it in 26.12 |
| L-401 | MONDO_0019087 | NCT02027311 | still needed | name unchanged in 26.12 ('cholangiocarcinoma'); not an Open Targets link for it in 26.12 |
| L-402 | MONDO_0005180 | NCT02263235 | still needed | name unchanged in 26.12 ('Parkinson disease'); not an Open Targets link for it in 26.12 |
| L-403 | HP_0012743 | NCT07383220 | still needed | name unchanged in 26.12 ('Abdominal obesity'); not an Open Targets link for it in 26.12 |
| L-404 | MONDO_0005076 | NCT02124655 | still needed | name unchanged in 26.12 ('periodontitis'); not an Open Targets link for it in 26.12 |
| L-405 | HP_0003419 | NCT03175913 | still needed | name unchanged in 26.12 ('Low back pain'); not an Open Targets link for it in 26.12 |
| L-406 | EFO_0000483 | NCT06986668 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-407 | EFO_0009444 | NCT05048680 | still needed | name unchanged in 26.12 ('hypoxia'); not an Open Targets link for it in 26.12 |
| L-408 | MONDO_0013662 | NCT00411151 | still needed | name unchanged in 26.12 ('Barrett esophagus'); not an Open Targets link for it in 26.12 |
| L-409 | HP_0000020 | NCT02916693 | still needed | name unchanged in 26.12 ('Urinary incontinence'); not an Open Targets link for it in 26.12 |
| L-410 | EFO_0000483 | NCT06871852 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-411 | MONDO_0008315 | NCT06144099 | still needed | name unchanged in 26.12 ('prostate cancer'); not an Open Targets link for it in 26.12 |
| L-412 | EFO_0000544 | NCT02924246 | still needed | name unchanged in 26.12 ('infection'); not an Open Targets link for it in 26.12 |
| L-413 | MONDO_0011918 | NCT04610697 | still needed | name unchanged in 26.12 ('anxiety'); not an Open Targets link for it in 26.12 |
| L-414 | HP_0002104 | NCT07884500 | still needed | name unchanged in 26.12 ('Apnea'); not an Open Targets link for it in 26.12 |
| L-415 | MONDO_0002367 | NCT00957424 | still needed | name unchanged in 26.12 ('kidney cancer'); not an Open Targets link for it in 26.12 |
| L-416 | HP_0000132 | NCT07664956 | still needed | name unchanged in 26.12 ('Menorrhagia'); not an Open Targets link for it in 26.12 |
| L-417 | MONDO_0008170 | NCT00410462 | still needed | name unchanged in 26.12 ('ovarian cancer'); not an Open Targets link for it in 26.12 |
| L-418 | MONDO_0003004 | NCT00050479 | still needed | name unchanged in 26.12 ('macular degeneration'); not an Open Targets link for it in 26.12 |
| L-419 | MONDO_0005292 | NCT00325013 | still needed | name unchanged in 26.12 ('colitis'); not an Open Targets link for it in 26.12 |
| L-420 | MONDO_0005059 | NCT02730884 | still needed | name unchanged in 26.12 ('leukemia'); not an Open Targets link for it in 26.12 |
| L-421 | MONDO_0019956 | NCT04325685 | still needed | name unchanged in 26.12 ('encephalitis'); not an Open Targets link for it in 26.12 |
| L-422 | MONDO_0011996 | NCT03455517 | still needed | name unchanged in 26.12 ('chronic myeloid leukemia'); not an Open Targets link for it in 26.12 |
| L-423 | MONDO_0005052 | NCT07421011 | still needed | name unchanged in 26.12 ('irritable bowel syndrome'); not an Open Targets link for it in 26.12 |
| L-424 | MONDO_0002974 | NCT00666978 | still needed | name unchanged in 26.12 ('cervical cancer'); not an Open Targets link for it in 26.12 |
| L-425 | HP_0012531 | NCT01250418 | still needed | name unchanged in 26.12 ('Pain'); not an Open Targets link for it in 26.12 |
| L-426 | MONDO_0021108 | NCT02881957 | still needed | name unchanged in 26.12 ('meningitis'); not an Open Targets link for it in 26.12 |
| L-427 | MONDO_0004110 | NCT02037256 | still needed | name unchanged in 26.12 ('refractory hairy cell leukemia'); not an Open Targets link for it in 26.12 |
| L-428 | EFO_0801084 | NCT06644573 | still needed | name unchanged in 26.12 ('cancer pain'); not an Open Targets link for it in 26.12 |
| L-429 | MONDO_0005066 | NCT05855577 | still needed | name unchanged in 26.12 ('metabolic disease'); not an Open Targets link for it in 26.12 |
| L-430 | EFO_0000483 | NCT07566507 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-431 | MONDO_0004992 | NCT04741880 | still needed | name unchanged in 26.12 ('cancer'); not an Open Targets link for it in 26.12 |
| L-432 | MONDO_0007576 | NCT00957424 | still needed | name unchanged in 26.12 ('esophageal cancer'); not an Open Targets link for it in 26.12 |
| L-433 | MONDO_0020325 | NCT00720135 | still needed | name unchanged in 26.12 ('anaplastic large cell lymphoma'); not an Open Targets link for it in 26.12 |
| L-434 | EFO_0000483 | NCT05002439 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-435 | MONDO_0007027 | NCT07334080 | still needed | name unchanged in 26.12 ('metabolic dysfunction-associated steatohepatitis'); not an Open Targets link for it in 26.12 |
| L-436 | MONDO_0008977 | NCT01560260 | still needed | name unchanged in 26.12 ('chondrosarcoma'); not an Open Targets link for it in 26.12 |
| L-437 | EFO_0009473 | NCT06806891 | still needed | name unchanged in 26.12 ('hemolysis'); not an Open Targets link for it in 26.12 |
| L-438 | HP_0012199 | NCT05780450 | still needed | name unchanged in 26.12 ('Cluster headache'); not an Open Targets link for it in 26.12 |
| L-439 | MONDO_0005306 | NCT07920861 | still needed | name unchanged in 26.12 ('ankylosing spondylitis'); not an Open Targets link for it in 26.12 |
| L-440 | MONDO_0018660 | NCT06345833 | still needed | name unchanged in 26.12 ('hemophilia'); not an Open Targets link for it in 26.12 |
| L-441 | MONDO_0004992 | NCT07046559 | still needed | name unchanged in 26.12 ('cancer'); not an Open Targets link for it in 26.12 |
| L-442 | EFO_0000721 | NCT07510347 | still needed | name unchanged in 26.12 ('time'); not an Open Targets link for it in 26.12 |
| L-443 | EFO_0000483 | NCT06462937 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-444 | MONDO_0005252 | NCT06775028 | still needed | name unchanged in 26.12 ('heart failure'); not an Open Targets link for it in 26.12 |
| L-445 | MONDO_0008433 | NCT01187615 | still needed | name unchanged in 26.12 ('small cell lung carcinoma'); not an Open Targets link for it in 26.12 |
| L-446 | MONDO_0008903 | NCT00666978 | still needed | name unchanged in 26.12 ('lung cancer'); not an Open Targets link for it in 26.12 |
| L-447 | HP_0001260 | NCT05741853 | still needed | name unchanged in 26.12 ('Dysarthria'); not an Open Targets link for it in 26.12 |
| L-448 | MONDO_0024881 | NCT02530515 | still needed | name unchanged in 26.12 ('secondary malignant neoplasm'); not an Open Targets link for it in 26.12 |
| L-449 | HP_0012532 | NCT07109843 | still needed | name unchanged in 26.12 ('Chronic pain'); not an Open Targets link for it in 26.12 |
| L-450 | MONDO_0010920 | NCT04230746 | still needed | name unchanged in 26.12 ('microtia'); not an Open Targets link for it in 26.12 |
| L-451 | MONDO_0005091 | NCT04745442 | still needed | name unchanged in 26.12 ('severe acute respiratory syndrome'); not an Open Targets link for it in 26.12 |
| L-452 | MONDO_0018076 | NCT01245036 | still needed | name unchanged in 26.12 ('tuberculosis'); not an Open Targets link for it in 26.12 |
| L-454 | MONDO_0005059 | NCT01034592 | still needed | name unchanged in 26.12 ('leukemia'); not an Open Targets link for it in 26.12 |
| L-455 | EFO_0022597 | NCT00303277 | still needed | name unchanged in 26.12 ('aging'); not an Open Targets link for it in 26.12 |
| L-456 | MONDO_0021074 | NCT01302834 | still needed | name unchanged in 26.12 ('precancerous condition'); not an Open Targets link for it in 26.12 |
| L-457 | MONDO_0006592 | NCT02425826 | still needed | name unchanged in 26.12 ('parapsoriasis'); not an Open Targets link for it in 26.12 |
| L-458 | MONDO_0006592 | NCT00106847 | still needed | name unchanged in 26.12 ('parapsoriasis'); not an Open Targets link for it in 26.12 |
| L-459 | MONDO_0000956 | NCT00005804 | still needed | name unchanged in 26.12 ('small intestine cancer'); not an Open Targets link for it in 26.12 |
| L-460 | EFO_0000544 | NCT02602977 | still needed | name unchanged in 26.12 ('infection'); not an Open Targets link for it in 26.12 |
| L-461 | MONDO_0003957 | NCT01119599 | still needed | name unchanged in 26.12 ('adult pineoblastoma'); not an Open Targets link for it in 26.12 |
| L-462 | EFO_0022597 | NCT04046029 | still needed | name unchanged in 26.12 ('aging'); not an Open Targets link for it in 26.12 |
| L-463 | MONDO_0018076 | NCT00741169 | still needed | name unchanged in 26.12 ('tuberculosis'); not an Open Targets link for it in 26.12 |
| L-464 | MONDO_0005027 | NCT00952081 | still needed | name unchanged in 26.12 ('epilepsy'); not an Open Targets link for it in 26.12 |
| L-465 | EFO_0010680 | NCT05210868 | still needed | name unchanged in 26.12 ('hematoma'); not an Open Targets link for it in 26.12 |
| L-466 | MONDO_0005810 | NCT04138875 | still needed | name unchanged in 26.12 ('infectious mononucleosis'); not an Open Targets link for it in 26.12 |
| L-467 | MONDO_0005252 | NCT00924833 | still needed | name unchanged in 26.12 ('heart failure'); not an Open Targets link for it in 26.12 |
| L-468 | MONDO_0005411 | NCT06123117 | still needed | name unchanged in 26.12 ('gallbladder cancer'); not an Open Targets link for it in 26.12 |
| L-469 | HP_0003124 | NCT00324350 | still needed | name unchanged in 26.12 ('Hypercholesterolemia'); not an Open Targets link for it in 26.12 |
| L-470 | MONDO_0005180 | NCT07863180 | still needed | name unchanged in 26.12 ('Parkinson disease'); not an Open Targets link for it in 26.12 |
| L-471 | MONDO_0005504 | NCT00463437 | still needed | name unchanged in 26.12 ('diphtheria'); not an Open Targets link for it in 26.12 |
| L-472 | MONDO_0004670 | NCT06426316 | still needed | name unchanged in 26.12 ('lupus erythematosus'); not an Open Targets link for it in 26.12 |
| L-473 | MONDO_0004982 | NCT06967701 | still needed | name unchanged in 26.12 ('pancreatitis'); not an Open Targets link for it in 26.12 |
| L-474 | HP_0012531 | NCT05666726 | still needed | name unchanged in 26.12 ('Pain'); not an Open Targets link for it in 26.12 |
| L-475 | MONDO_0005091 | NCT04674189 | still needed | name unchanged in 26.12 ('severe acute respiratory syndrome'); not an Open Targets link for it in 26.12 |
| L-476 | MONDO_0011996 | NCT05768711 | still needed | name unchanged in 26.12 ('chronic myeloid leukemia'); not an Open Targets link for it in 26.12 |
| L-477 | HP_0002045 | NCT02367755 | still needed | name unchanged in 26.12 ('Hypothermia'); not an Open Targets link for it in 26.12 |
| L-478 | MONDO_0005393 | NCT01472692 | still needed | name unchanged in 26.12 ('gout'); not an Open Targets link for it in 26.12 |
| L-480 | MONDO_0003619 | NCT04071574 | still needed | name unchanged in 26.12 ('salpingitis'); not an Open Targets link for it in 26.12 |
| L-481 | HP_0002835 | NCT03305757 | still needed | name unchanged in 26.12 ('Aspiration'); not an Open Targets link for it in 26.12 |
| L-482 | MONDO_0011786 | NCT04815187 | still needed | name unchanged in 26.12 ('allergic rhinitis'); not an Open Targets link for it in 26.12 |
| L-483 | MONDO_0005015 | NCT06775028 | still needed | name unchanged in 26.12 ('diabetes mellitus'); not an Open Targets link for it in 26.12 |
| L-484 | MONDO_0002268 | NCT04678492 | still needed | name unchanged in 26.12 ('dyspepsia'); not an Open Targets link for it in 26.12 |
| L-485 | EFO_0000483 | NCT07375420 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-486 | MONDO_0006192 | NCT05256225 | still needed | name unchanged in 26.12 ('endometrial endometrioid adenocarcinoma'); not an Open Targets link for it in 26.12 |
| L-487 | MONDO_0002367 | NCT00666978 | still needed | name unchanged in 26.12 ('kidney cancer'); not an Open Targets link for it in 26.12 |
| L-488 | EFO_0000483 | NCT01867502 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-489 | MONDO_0003916 | NCT05657860 | still needed | name unchanged in 26.12 ('overnutrition'); not an Open Targets link for it in 26.12 |
| L-490 | EFO_0000483 | NCT07634224 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-491 | MONDO_0018546 | NCT04876573 | still needed | name unchanged in 26.12 ('serotonin syndrome'); not an Open Targets link for it in 26.12 |
| L-492 | MONDO_0007576 | NCT07175155 | still needed | name unchanged in 26.12 ('esophageal cancer'); not an Open Targets link for it in 26.12 |
| L-493 | EFO_0000721 | NCT07165483 | still needed | name unchanged in 26.12 ('time'); not an Open Targets link for it in 26.12 |
| L-494 | HP_0002045 | NCT00667043 | still needed | name unchanged in 26.12 ('Hypothermia'); not an Open Targets link for it in 26.12 |
| L-495 | HP_0001945 | NCT03429738 | still needed | name unchanged in 26.12 ('Fever'); not an Open Targets link for it in 26.12 |
| L-496 | MONDO_0001056 | NCT00957424 | still needed | name unchanged in 26.12 ('gastric cancer'); not an Open Targets link for it in 26.12 |
| L-497 | EFO_0022597 | NCT06358118 | still needed | name unchanged in 26.12 ('aging'); not an Open Targets link for it in 26.12 |
| L-498 | MONDO_0005252 | NCT05443321 | still needed | name unchanged in 26.12 ('heart failure'); not an Open Targets link for it in 26.12 |
| L-499 | MONDO_0005062 | NCT00613665 | still needed | name unchanged in 26.12 ('lymphoma'); not an Open Targets link for it in 26.12 |
| L-500 | HP_0002486 | NCT06492057 | still needed | name unchanged in 26.12 ('Myotonia'); not an Open Targets link for it in 26.12 |
| L-501 | GO_0007610 | NCT05544084 | still needed | name unchanged in 26.12 ('behavior'); not an Open Targets link for it in 26.12 |
| L-503 | MONDO_0002974 | NCT00957424 | still needed | name unchanged in 26.12 ('cervical cancer'); not an Open Targets link for it in 26.12 |
| L-504 | MONDO_0011849 | NCT01690299 | still needed | name unchanged in 26.12 ('psoriatic arthritis'); not an Open Targets link for it in 26.12 |
| L-505 | MONDO_0005311 | NCT00324350 | still needed | name unchanged in 26.12 ('atherosclerosis'); not an Open Targets link for it in 26.12 |
| L-506 | MONDO_0018076 | NCT02380508 | still needed | name unchanged in 26.12 ('tuberculosis'); not an Open Targets link for it in 26.12 |
| L-507 | MONDO_0005397 | NCT07885605 | still needed | name unchanged in 26.12 ('goiter'); not an Open Targets link for it in 26.12 |
| L-508 | MONDO_0002280 | NCT03355742 | still needed | name unchanged in 26.12 ('anemia'); not an Open Targets link for it in 26.12 |
| L-509 | HP_0012531 | NCT06184945 | still needed | name unchanged in 26.12 ('Pain'); not an Open Targets link for it in 26.12 |
| L-510 | MONDO_0022394 | NCT00190983 | still needed | name unchanged in 26.12 ('cervical intraepithelial neoplasia'); not an Open Targets link for it in 26.12 |
| L-511 | MONDO_0005133 | NCT04567771 | still needed | name unchanged in 26.12 ('endometriosis'); not an Open Targets link for it in 26.12 |
| L-512 | MONDO_0005133 | NCT05726786 | still needed | name unchanged in 26.12 ('endometriosis'); not an Open Targets link for it in 26.12 |
| L-513 | MONDO_0008170 | NCT00002764 | still needed | name unchanged in 26.12 ('ovarian cancer'); not an Open Targets link for it in 26.12 |
| L-514 | MONDO_0002683 | NCT01119599 | still needed | name unchanged in 26.12 ('adult choroid plexus neoplasm'); not an Open Targets link for it in 26.12 |
| L-515 | MONDO_0004651 | NCT07379580 | still needed | name unchanged in 26.12 ('smallpox'); not an Open Targets link for it in 26.12 |
| L-516 | MONDO_0005091 | NCT03465085 | still needed | name unchanged in 26.12 ('severe acute respiratory syndrome'); not an Open Targets link for it in 26.12 |
| L-517 | EFO_0004319 | NCT05618769 | still needed | name unchanged in 26.12 ('smoking cessation'); not an Open Targets link for it in 26.12 |
| L-518 | MONDO_0005027 | NCT05014841 | still needed | name unchanged in 26.12 ('epilepsy'); not an Open Targets link for it in 26.12 |
| L-519 | MONDO_0021074 | NCT01084083 | still needed | name unchanged in 26.12 ('precancerous condition'); not an Open Targets link for it in 26.12 |
| L-520 | MONDO_0000956 | NCT00004904 | still needed | name unchanged in 26.12 ('small intestine cancer'); not an Open Targets link for it in 26.12 |
| L-521 | MONDO_0008487 | NCT03481582 | still needed | name unchanged in 26.12 ('polycystic ovary syndrome'); not an Open Targets link for it in 26.12 |
| L-522 | EFO_0000483 | NCT06741956 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-523 | EFO_0022597 | NCT07504068 | still needed | name unchanged in 26.12 ('aging'); not an Open Targets link for it in 26.12 |
| L-524 | MONDO_0002268 | NCT07139366 | still needed | name unchanged in 26.12 ('dyspepsia'); not an Open Targets link for it in 26.12 |
| L-525 | MONDO_0021074 | NCT00132015 | still needed | name unchanged in 26.12 ('precancerous condition'); not an Open Targets link for it in 26.12 |
| L-526 | HP_0012531 | NCT02669186 | still needed | name unchanged in 26.12 ('Pain'); not an Open Targets link for it in 26.12 |
| L-527 | MONDO_0004652 | NCT05417997 | still needed | name unchanged in 26.12 ('bacterial pneumonia'); not an Open Targets link for it in 26.12 |
| L-528 | HP_0002829 | NCT04494412 | still needed | name unchanged in 26.12 ('Arthralgia'); not an Open Targets link for it in 26.12 |
| L-529 | HP_0001945 | NCT02871219 | still needed | name unchanged in 26.12 ('Fever'); not an Open Targets link for it in 26.12 |
| L-530 | MONDO_0004972 | NCT04665206 | still needed | name unchanged in 26.12 ('adenoma'); not an Open Targets link for it in 26.12 |
| L-531 | MONDO_0005140 | NCT07282158 | still needed | name unchanged in 26.12 ('ovarian carcinoma'); not an Open Targets link for it in 26.12 |
| L-532 | MP_0001845 | NCT04675762 | still needed | name unchanged in 26.12 ('inflammation'); not an Open Targets link for it in 26.12 |
| L-533 | EFO_0003940 | NCT03721185 | still needed | name unchanged in 26.12 ('physical activity'); not an Open Targets link for it in 26.12 |
| L-534 | MONDO_0011918 | NCT06644573 | still needed | name unchanged in 26.12 ('anxiety'); not an Open Targets link for it in 26.12 |
| L-535 | MONDO_0005059 | NCT00666978 | still needed | name unchanged in 26.12 ('leukemia'); not an Open Targets link for it in 26.12 |
| L-536 | HP_0001714 | NCT07732283 | still needed | name unchanged in 26.12 ('Ventricular hypertrophy'); not an Open Targets link for it in 26.12 |
| L-537 | MONDO_0005477 | NCT01898221 | still needed | name unchanged in 26.12 ('ventricular tachycardia'); not an Open Targets link for it in 26.12 |
| L-538 | EFO_0000483 | NCT06354985 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-539 | MONDO_0005066 | NCT04937452 | still needed | name unchanged in 26.12 ('metabolic disease'); not an Open Targets link for it in 26.12 |
| L-540 | EFO_0000483 | NCT05364879 | still needed | name unchanged in 26.12 ('exercise'); not an Open Targets link for it in 26.12 |
| L-541 | MONDO_0041806 | NCT06224036 | still needed | name unchanged in 26.12 ('drug-resistant tuberculosis'); not an Open Targets link for it in 26.12 |
| L-542 | MONDO_0003541 | NCT02159495 | still needed | name unchanged in 26.12 ('adult acute lymphoblastic leukemia'); not an Open Targets link for it in 26.12 |
| L-543 | HP_0000678 | NCT00385216 | still needed | name unchanged in 26.12 ('Dental crowding'); not an Open Targets link for it in 26.12 |
| L-544 | MONDO_0001409 | NCT00284908 | still needed | name unchanged in 26.12 ('esophagitis'); not an Open Targets link for it in 26.12 |
| L-545 | HP_0003124 | NCT00536211 | still needed | name unchanged in 26.12 ('Hypercholesterolemia'); not an Open Targets link for it in 26.12 |
| L-546 | EFO_0022597 | NCT05911321 | still needed | name unchanged in 26.12 ('aging'); not an Open Targets link for it in 26.12 |
| L-547 | MONDO_0020799 | NCT06483555 | still needed | name unchanged in 26.12 ('basal cell neoplasm'); not an Open Targets link for it in 26.12 |
| L-548 | MONDO_0044740 | NCT01469429 | still needed | name unchanged in 26.12 ('salivary gland squamous cell carcinoma'); not an Open Targets link for it in 26.12 |
| L-549 | MONDO_0002794 | NCT01119599 | still needed | name unchanged in 26.12 ('adult medulloblastoma'); not an Open Targets link for it in 26.12 |

## 4. Pages: pages.sqlite from the 26.12 copy

Built in scratch with the patch of section 0 and scratch addresses (C3, C4), the 26.09-based trials file (C6) and today's hand lists.

| | 26.09 (today) | 26.12 |
|---|---:|---:|
| Rows | 20,562 | 20,905 |
| Listed | **3,273** | **3,118** |
| … with a main Approved card | 1,042 | 1,145 |
| … trials only | 2,231 | 1,973 |
| Kept but unlisted | 17,289 | 17,787 |
| Sitemap `/disease/` lines | 3,273 | 3,118 |
| Sitemap index lines (`/diseases`, letters) | 28 | 27 (`/diseases/q` gone: quadriplegia, the only listed Q page, loses its 4 trial cards) |
| File size | 161.3 MB | 139.7 MB |

| Listed pages lost: why | Number |
|---|---:|
| Now unlisted: no main Approved card and no In trials card | 517 |
| … of these, trials-only pages whose disease has **no medicine rows at all** in 26.12 (it had rows in 26.09, mostly ClinicalTrials.gov) | 438 |
| … other trials-only pages that lost their trial cards | 67 |
| … pages that lost their only main Approved card(s) (11 of them have no medicine rows in 26.12) | 12 |
| Retired in 26.12, merged into an id that is listed | 46 |
| Retired in 26.12, other | 7 |
| **Total lost** | **570** |

| Listed pages gained: why | Number |
|---|---:|
| Was unlisted; now has a main Approved or In trials card | 309 |
| New id in 26.12 replacing a retired id | 47 |
| Other new id in 26.12 | 59 |
| **Total gained** | **415** |

**Effect on the sitemap:** 570 addresses leave it and 415 join, so 155 fewer. Every lost address that belongs to a retired id answers 404 until C5 (redirects) exists. The 517 that become unlisted keep a page but get `noindex`.

### Every listed page lost

| Id | Name | Slug | Why it leaves the list | Detail |
|---|---|---|---|---|
| MONDO_0012081 | 15q11q13 microduplication syndrome | `15q11q13-microduplication-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0008692 | abetalipoproteinemia | `abetalipoproteinemia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0001892 | Abnormal bleeding | `abnormal-bleeding` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0003330 | Abnormal bone structure | `abnormal-bone-structure` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0800096 | abnormal mineralization disorder | `abnormal-mineralization-disorder` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0001939 | Abnormality of metabolism/homeostasis | `abnormality-of-metabolism-homeostasis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| HP_0003287 | Abnormality of mitochondrial metabolism | `abnormality-of-mitochondrial-metabolism` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0017617 | acquired adult-onset immunodeficiency | `acquired-adult-onset-immunodeficiency` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0020680 | acute bronchiolitis | `acute-bronchiolitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 6->0 |
| MONDO_0004598 | acute cor pulmonale | `acute-cor-pulmonale` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0002186 | acute maxillary sinusitis | `acute-maxillary-sinusitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0030955 | Addictive alcohol use | `addictive-alcohol-use` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 10->0 |
| MONDO_0005635 | adenomyoma | `adenomyoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0005636 | adenosarcoma | `adenosarcoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0006074 | adenosquamous carcinoma | `adenosquamous-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0014379 | ADNP-related multiple congenital anomalies - intellectual disability - autism spectrum disorder | `adnp-related-multiple-congenital-anomalies-intellectual-disability-autism-spectrum-disorder` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0041051 | Ageusia | `ageusia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0005414 | airway hyperresponsiveness | `airway-hyperresponsiveness` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| MONDO_0043209 | albinism | `albinism` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0012454 | alcohol sensitivity, acute | `alcohol-sensitivity-acute` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0006642 | alcohol withdrawal delirium | `alcohol-withdrawal-delirium` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0008752 | Alexander disease | `alexander-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0016734 | anaplastic ganglioglioma | `anaplastic-ganglioglioma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0005645 | ancylostomiasis | `ancylostomiasis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_0009659 | aneurysm | `aneurysm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0011782 | angioid streaks | `angioid-streaks` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_0009615 | ankle fracture | `ankle-fracture` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0019938 | anorectal malformation | `anorectal-malformation` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0021081 | anti-NMDA receptor encephalitis | `anti-nmda-receptor-encephalitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005561 | aortic disorder | `aortic-disorder` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0002647 | Aortic dissection | `aortic-dissection` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_1001268 | Aortic Rupture | `aortic-rupture` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0005648 | aortic valve insufficiency | `aortic-valve-insufficiency` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 7->0 |
| MONDO_0012084 | aromatic L-amino acid decarboxylase deficiency | `aromatic-l-amino-acid-decarboxylase-deficiency` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0006659 | arteriosclerosis obliterans | `arteriosclerosis-obliterans` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0010725 | aseptic loosening | `aseptic-loosening` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0002835 | Aspiration | `aspiration` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0021636 | astrocytic tumor | `astrocytic-tumor` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0010819 | Atonic seizure | `atonic-seizure` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0005202 | atopic IgE-mediated allergic disorder | `atopic-ige-mediated-allergic-disorder` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005479 | atrial tachycardia | `atrial-tachycardia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0004321 | attempted suicide | `attempted-suicide` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 8->0 |
| MONDO_0006095 | atypical carcinoid tumor | `atypical-carcinoid-tumor` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0000729 | Autistic behavior | `autistic-behavior` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0009411 | autoimmune polyendocrine syndrome type 1 | `autoimmune-polyendocrine-syndrome-type-1` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005623 | autoimmune thyroid disease | `autoimmune-thyroid-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0003061 | benign muscle neoplasm | `benign-muscle-neoplasm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0005165 | benign neoplasm | `benign-neoplasm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0021662 | bile duct neoplasm | `bile-duct-neoplasm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| MONDO_0004056 | bladder papillary urothelial carcinoma | `bladder-papillary-urothelial-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005671 | Blastocystis infectious disease | `blastocystis-infectious-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0019772 | blepharospasm-oromandibular dystonia syndrome | `blepharospasm-oromandibular-dystonia-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| GO_0007596 | blood coagulation | `blood-coagulation` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 7->0 |
| EFO_0010283 | blood disease | `blood-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0025085 | Bloody diarrhea | `bloody-diarrhea` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0021138 | bone marrow cancer | `bone-marrow-cancer` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0020662 | borderline ovarian serous tumor | `borderline-ovarian-serous-tumor` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0006683 | brachial plexus neuropathy | `brachial-plexus-neuropathy` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0004658 | breast carcinoma in situ | `breast-carcinoma-in-situ` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0006118 | breast fibrosis | `breast-fibrosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0009837 | bronchodilation | `bronchodilation` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0013892 | C3 glomerulonephritis | `c3-glomerulonephritis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0004724 | Calcium nephrolithiasis | `calcium-nephrolithiasis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| HP_0008672 | Calcium oxalate nephrolithiasis | `calcium-oxalate-nephrolithiasis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| EFO_0007585 | Cannabis use | `cannabis-use` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| MONDO_0011191 | capillary infantile hemangioma | `capillary-infantile-hemangioma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0001297 | cardiac tamponade | `cardiac-tamponade` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0010673 | cardiac transplant | `cardiac-transplant` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0011484 | catecholaminergic polymorphic ventricular tachycardia 1 | `catecholaminergic-polymorphic-ventricular-tachycardia-1` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005693 | cauda equina syndrome | `cauda-equina-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0007294 | central core myopathy | `central-core-myopathy` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0024619 | central nervous system infectious disorder | `central-nervous-system-infectious-disorder` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0018947 | centronuclear myopathy | `centronuclear-myopathy` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0700045 | cerebral malformation | `cerebral-malformation` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0100704 | Cerebral visual impairment | `cerebral-visual-impairment` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| Orphanet_3421 | Cerebroretinal vasculopathy | `cerebroretinal-vasculopathy` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0006134 | cervical adenosquamous carcinoma | `cervical-adenosquamous-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| MONDO_0006135 | cervical clear cell adenocarcinoma | `cervical-clear-cell-adenocarcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0006137 | cervical intraepithelial neoplasia grade 2/3 | `cervical-intraepithelial-neoplasia-grade-2-3` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0042491 | cervical squamous intraepithelial neoplasia | `cervical-squamous-intraepithelial-neoplasia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0003869 | childhood brain stem glioma | `childhood-brain-stem-glioma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0001082 | Cholecystitis | `cholecystitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_1001289 | Cholecystitis, Acute | `cholecystitis-acute` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| EFO_0009093 | choroidal melanoma | `choroidal-melanoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0006665 | chronic atrophic gastritis | `chronic-atrophic-gastritis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0002314 | chronic conjunctivitis | `chronic-conjunctivitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0044751 | chronic diarrheal disease | `chronic-diarrheal-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0004614 | chronic monocytic leukemia | `chronic-monocytic-leukemia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0022862 | chronic neck pain | `chronic-neck-pain` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| EFO_0022864 | chronic shoulder pain | `chronic-shoulder-pain` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0009528 | chylomicron retention disease | `chylomicron-retention-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_0003953 | circumcision | `circumcision` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0009258 | classic galactosemia | `classic-galactosemia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_0003959 | cleft lip | `cleft-lip` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0016064 | cleft palate | `cleft-palate` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| EFO_0003925 | cognition | `cognition` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| MONDO_0015131 | combined immunodeficiency | `combined-immunodeficiency` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0009478 | combined immunodeficiency due to DOCK8 deficiency | `combined-immunodeficiency-due-to-dock8-deficiency` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0010730 | combined immunodeficiency, X-linked | `combined-immunodeficiency-x-linked` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| GO_0006956 | complement activation | `complement-activation` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0009518 | complication | `complication` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0015993 | cone-rod dystrophy | `cone-rod-dystrophy` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005711 | congenital diaphragmatic hernia | `congenital-diaphragmatic-hernia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0015286 | congenital disorder of glycosylation | `congenital-disorder-of-glycosylation` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0019306 | congenital non-bullous ichthyosiform erythroderma | `congenital-non-bullous-ichthyosiform-erythroderma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0006173 | conjunctival squamous cell carcinoma | `conjunctival-squamous-cell-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0003900 | connective tissue disorder | `connective-tissue-disorder` | now unlisted: no main Approved card and no In trials card | approved 1->0, trials 0->0 |
| MONDO_0021581 | connective tissue neoplasm | `connective-tissue-neoplasm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0032660 | Convulsive status epilepticus | `convulsive-status-epilepticus` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0001740 | cornea squamous cell carcinoma | `cornea-squamous-cell-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0003776 | coronary artery bypass | `coronary-artery-bypass` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 7->0 |
| MONDO_0016063 | Cowden disease | `cowden-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0015469 | craniosynostosis | `craniosynostosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_1000211 | Cutaneous Follicular Lymphoma | `cutaneous-follicular-lymphoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0018592 | cutaneous polyarteritis nodosa | `cutaneous-polyarteritis-nodosa` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0024354 | cytomegalovirus pneumonia | `cytomegalovirus-pneumonia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0004804 | dacryoadenitis | `dacryoadenitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0006721 | de Quervain disease | `de-quervain-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| EFO_0020912 | decreased kidney function | `decreased-kidney-function` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0001410 | Decreased liver function | `decreased-liver-function` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0001913 | Decreased total granulocyte count | `decreased-total-granulocyte-count` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 6->0 |
| HP_0000823 | Delayed puberty | `delayed-puberty` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| HP_0000750 | Delayed speech and language development | `delayed-speech-and-language-development` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0000746 | Delusion | `delusion` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0020082 | dendritic cell tumor | `dendritic-cell-tumor` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0015612 | Dent disease | `dent-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0006722 | dental fluorosis | `dental-fluorosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0016711 | desmoplastic/nodular medulloblastoma | `desmoplastic-nodular-medulloblastoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| EFO_0010133 | diabetic maculopathy | `diabetic-maculopathy` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005017 | diffuse gastric adenocarcinoma | `diffuse-gastric-adenocarcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| MONDO_0015408 | diffuse lymphatic malformation | `diffuse-lymphatic-malformation` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_1060171 | diffuse midline glioma, H3 K27-altered | `diffuse-midline-glioma-h3-k27-altered` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0031987 | Diminished ability to concentrate | `diminished-ability-to-concentrate` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005504 | diphtheria | `diphtheria` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| EFO_0009541 | disease of peritoneum | `disease-of-peritoneum` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_0009521 | dislocation | `dislocation` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0008608 | Down syndrome | `down-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 18->0 |
| MONDO_0006736 | dysplasia of cervix | `dysplasia-of-cervix` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0001442 | dysthymic disorder | `dysthymic-disorder` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 8->0 |
| MONDO_0006189 | eccrine porocarcinoma | `eccrine-porocarcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0007523 | Ehlers-Danlos syndrome, hypermobility type | `ehlers-danlos-syndrome-hypermobility-type` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0017314 | Ehlers-Danlos syndrome, vascular type | `ehlers-danlos-syndrome-vascular-type` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005424 | elephantiasis | `elephantiasis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0004421 | Elevated systolic blood pressure | `elevated-systolic-blood-pressure` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0958119 | embryonal tumor with multilayered rosettes | `embryonal-tumor-with-multilayered-rosettes` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0003632 | endocervicitis | `endocervicitis` | now unlisted: no main Approved card and no In trials card | approved 1->0, trials 0->0 |
| MONDO_0957431 | endogenous Cushing syndrome | `endogenous-cushing-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0006193 | endometrial hyperplasia without atypia | `endometrial-hyperplasia-without-atypia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0005109 | energy expenditure | `energy-expenditure` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_0003939 | energy intake | `energy-intake` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0100288 | enhanced S-cone syndrome | `enhanced-s-cone-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0007239 | epidermolytic ichthyosis | `epidermolytic-ichthyosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0011097 | Epileptic spasm | `epileptic-spasm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0100014 | Epiretinal membrane | `epiretinal-membrane` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0003550 | esophageal adenosquamous carcinoma | `esophageal-adenosquamous-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| HP_0002032 | Esophageal atresia | `esophageal-atresia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 6->0 |
| MONDO_0006513 | estrogen-receptor negative breast cancer | `estrogen-receptor-negative-breast-cancer` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 9->0 |
| MONDO_0005134 | experimental autoimmune encephalomyelitis | `experimental-autoimmune-encephalomyelitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| EFO_0009746 | extended oligoarticular juvenile idiopathic arthritis | `extended-oligoarticular-juvenile-idiopathic-arthritis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_0010679 | eye swelling | `eye-swelling` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0002746 | fallopian tube adenocarcinoma | `fallopian-tube-adenocarcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 12->0 |
| MONDO_0002744 | fallopian tube mucinous adenocarcinoma | `fallopian-tube-mucinous-adenocarcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| MONDO_0007448 | familial dermatographia | `familial-dermatographia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| Orphanet_540 | Familial hemophagocytic lymphohistiocytosis | `familial-hemophagocytic-lymphohistiocytosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0008303 | familial male-limited precocious puberty | `familial-male-limited-precocious-puberty` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0008259 | familial spontaneous pneumothorax | `familial-spontaneous-pneumothorax` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_0002756 | fasting | `fasting` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0011968 | Feeding difficulties | `feeding-difficulties` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_1001793 | fetal hypoxia | `fetal-hypoxia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0005293 | flatfoot | `flatfoot` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0001030 | Fragile skin | `fragile-skin` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005766 | fungal lung infectious disease | `fungal-lung-infectious-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005775 | G6PD deficiency | `g6pd-deficiency` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0005767 | gas gangrene | `gas-gangrene` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0006221 | gastric adenoma | `gastric-adenoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| GO_0035483 | gastric emptying | `gastric-emptying` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0042982 | GATA2 deficiency with susceptibility to MDS/AML | `gata2-deficiency-with-susceptibility-to-mds-aml` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 6->0 |
| EFO_0008587 | gender identity disorder | `gender-identity-disorder` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| HP_0003324 | Generalized muscle weakness | `generalized-muscle-weakness` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| Orphanet_183469 | Genetic hypopigmentation of the skin | `genetic-hypopigmentation-of-the-skin` | now unlisted: no main Approved card and no In trials card | approved 1->0, trials 0->0 |
| MONDO_0002598 | germinoma | `germinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 7->0 |
| MONDO_0009904 | Gitelman syndrome | `gitelman-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| HP_0001263 | Global developmental delay | `global-developmental-delay` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| GO_0042593 | glucose homeostasis | `glucose-homeostasis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| GO_0006006 | glucose metabolic process | `glucose-metabolic-process` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0002413 | glycogen storage disease I | `glycogen-storage-disease-i` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0009288 | glycogen storage disease Ib | `glycogen-storage-disease-ib` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0009294 | glycogen storage disease VI | `glycogen-storage-disease-vi` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0009295 | glycogen storage disease VII | `glycogen-storage-disease-vii` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0020971 | gonococcal urethritis | `gonococcal-urethritis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0020634 | grade III meningioma | `grade-iii-meningioma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0006237 | granulocytic sarcoma | `granulocytic-sarcoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| GO_0040007 | growth | `growth` | now unlisted: no main Approved card and no In trials card | approved 1->0, trials 0->0 |
| HP_0002378 | Hand tremor | `hand-tremor` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0007699 | Hashimoto thyroiditis | `hashimoto-thyroiditis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 7->0 |
| MONDO_0002869 | heart valve disorder | `heart-valve-disorder` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 10->0 |
| HP_0002573 | Hematochezia | `hematochezia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0002334 | hematopoietic and lymphoid system neoplasm | `hematopoietic-and-lymphoid-system-neoplasm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 10->0 |
| MONDO_0005790 | hepatitis A virus infection | `hepatitis-a-virus-infection` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0002515 | hepatobiliary disorder | `hepatobiliary-disorder` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0002240 | Hepatomegaly | `hepatomegaly` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0011052 | hepatotoxicity | `hepatotoxicity` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0003847 | hereditary disease | `hereditary-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 8->0 |
| MONDO_0017366 | hereditary pheochromocytoma-paraganglioma | `hereditary-pheochromocytoma-paraganglioma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0009746 | hereditary sensory and autonomic neuropathy type 4 | `hereditary-sensory-and-autonomic-neuropathy-type-4` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0019350 | hereditary spherocytosis | `hereditary-spherocytosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0011071 | hereditary thrombocytopenia and hematologic cancer predisposition syndrome | `hereditary-thrombocytopenia-and-hematologic-cancer-predisposition-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0100083 | hereditary thrombocytopenia and hematological cancer predisposition syndrome associated with RUNX1 | `hereditary-thrombocytopenia-and-hematological-cancer-predisposition-syndrome-associated-with-runx1` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| Orphanet_71291 | Hereditary vascular retinopathy | `hereditary-vascular-retinopathy` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0017148 | heritable pulmonary arterial hypertension | `heritable-pulmonary-arterial-hypertension` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| Orphanet_63261 | HERNS syndrome | `herns-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005792 | herpes simplex virus gingivostomatitis | `herpes-simplex-virus-gingivostomatitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0015288 | herpes simplex virus keratitis | `herpes-simplex-virus-keratitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005794 | Herpesviridae infectious disease | `herpesviridae-infectious-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_1001958 | high grade ovarian serous adenocarcinoma | `high-grade-ovarian-serous-adenocarcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0018309 | Hirschsprung disease | `hirschsprung-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0018628 | HIV-associated cancer | `hiv-associated-cancer` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| HP_0001609 | Hoarse voice | `hoarse-voice` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0005187 | human herpesvirus 8 infection | `human-herpesvirus-8-infection` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0011759 | Hurler-Scheie syndrome | `hurler-scheie-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0000034 | Hydrocele testis | `hydrocele-testis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0018037 | hyper-IgE syndrome | `hyper-ige-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| Orphanet_413 | Hyperlipoproteinemia type 4 | `hyperlipoproteinemia-type-4` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0004891 | hyperopia | `hyperopia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0001276 | Hypertonia | `hypertonia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0004933 | hypoplastic left heart syndrome | `hypoplastic-left-heart-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0005345 | hypospadias | `hypospadias` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| HP_0002045 | Hypothermia | `hypothermia` | now unlisted: no main Approved card and no In trials card | approved 1->0, trials 0->0 |
| HP_0011106 | Hypovolemia | `hypovolemia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| EFO_0003881 | hysterectomy | `hysterectomy` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0011895 | idiopathic hypereosinophilic syndrome | `idiopathic-hypereosinophilic-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0002429 | idiopathic interstitial pneumonia | `idiopathic-interstitial-pneumonia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0000726 | idiopathic scoliosis | `idiopathic-scoliosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0018369 | immature ovarian teratoma | `immature-ovarian-teratoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0014005 | immunoglobulin-mediated membranoproliferative glomerulonephritis | `immunoglobulin-mediated-membranoproliferative-glomerulonephritis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0040182 | Inappropriate sinus tachycardia | `inappropriate-sinus-tachycardia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0005808 | inclusion conjunctivitis | `inclusion-conjunctivitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| HP_0032263 | Increased blood pressure | `increased-blood-pressure` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| MONDO_0006038 | indeterminate colitis | `indeterminate-colitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0004522 | infectious peritonitis | `infectious-peritonitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| GO_0006954 | inflammatory response | `inflammatory-response` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 6->0 |
| MONDO_0019276 | inherited epidermolysis bullosa | `inherited-epidermolysis-bullosa` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| GO_0030073 | insulin secretion | `insulin-secretion` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0011182 | Interictal epileptiform activity | `interictal-epileptiform-activity` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005189 | internal carotid artery stenosis | `internal-carotid-artery-stenosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0011611 | Interrupted aortic arch | `interrupted-aortic-arch` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0017014 | interstitial lung disease specific to childhood | `interstitial-lung-disease-specific-to-childhood` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0021533 | intestinal neuroendocrine tumor G1 | `intestinal-neuroendocrine-tumor-g1` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0006254 | intestinal type adenocarcinoma | `intestinal-type-adenocarcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| MONDO_0006255 | intimal sarcoma | `intimal-sarcoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 8->0 |
| EFO_0009574 | intoxication | `intoxication` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0850302 | intracranial meningioma | `intracranial-meningioma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0001425 | ischemic cardiomyopathy | `ischemic-cardiomyopathy` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005053 | ischemic disease | `ischemic-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0020655 | juvenile ankylosing spondylitis | `juvenile-ankylosing-spondylitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0018800 | Kallmann syndrome | `kallmann-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0010787 | Kearns-Sayre syndrome | `kearns-sayre-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0009617 | knee fracture | `knee-fracture` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0009499 | Krabbe disease | `krabbe-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| MONDO_0005232 | large cell carcinoma | `large-cell-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0005310 | Large vessel vasculitis | `large-vessel-vasculitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0002352 | larynx cancer | `larynx-cancer` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 8->0 |
| MONDO_0005822 | latent syphilis | `latent-syphilis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0003291 | leiomyoma cutis | `leiomyoma-cutis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0017570 | leukocyte adhesion deficiency | `leukocyte-adhesion-deficiency` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0006266 | Leydig cell tumor | `leydig-cell-tumor` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0700051 | liver abscess (disease) | `liver-abscess-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 8->0 |
| MONDO_0024477 | liver and intrahepatic bile duct neoplasm | `liver-and-intrahepatic-bile-duct-neoplasm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| EFO_0010177 | lobar intracerebral hemorrhage | `lobar-intracerebral-hemorrhage` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0012173 | long chain 3-hydroxyacyl-CoA dehydrogenase deficiency | `long-chain-3-hydroxyacyl-coa-dehydrogenase-deficiency` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0007185 | Loss of consciousness | `loss-of-consciousness` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_0009512 | lower extremity fracture | `lower-extremity-fracture` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0012514 | Lower limb pain | `lower-limb-pain` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0006041 | lung carcinoid tumor | `lung-carcinoid-tumor` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0006277 | lung lymphangioleiomyomatosis | `lung-lymphangioleiomyomatosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0006279 | lung sarcomatoid carcinoma | `lung-sarcomatoid-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0001082 | lymph node cancer | `lymph-node-cancer` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0004928 | lymph node disorder | `lymph-node-disorder` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0002561 | lysosomal storage disease | `lysosomal-storage-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| EFO_0004803 | male fertility | `male-fertility` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0006288 | malignant adrenal gland pheochromocytoma | `malignant-adrenal-gland-pheochromocytoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0004479 | malignant childhood germ cell neoplasm | `malignant-childhood-germ-cell-neoplasm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0018171 | malignant germ cell tumor of ovary | `malignant-germ-cell-tumor-of-ovary` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0044919 | malignant renal pelvis neoplasm | `malignant-renal-pelvis-neoplasm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0018172 | malignant sex cord stromal tumor of ovary | `malignant-sex-cord-stromal-tumor-of-ovary` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| MONDO_0006883 | malignant superior sulcus neoplasm | `malignant-superior-sulcus-neoplasm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 9->0 |
| MONDO_0021322 | malignant tumor of meninges | `malignant-tumor-of-meninges` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0021315 | malignant tumor of nasopharynx | `malignant-tumor-of-nasopharynx` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0007947 | Marfan syndrome | `marfan-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 7->0 |
| MONDO_0010785 | maternally-inherited diabetes and deafness | `maternally-inherited-diabetes-and-deafness` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0004619 | measles | `measles` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0021067 | mediastinal germ cell tumor | `mediastinal-germ-cell-tumor` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| MONDO_0004492 | mediastinitis | `mediastinitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| GO_0007613 | memory | `memory` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0010651 | Menkes disease | `menkes-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0010790 | MERRF syndrome | `merrf-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| GO_0008152 | metabolic process | `metabolic-process` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0004956 | metastatic prostate carcinoma | `metastatic-prostate-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 20->0 |
| MONDO_0010184 | methylmalonic aciduria and homocystinuria type cblC | `methylmalonic-aciduria-and-homocystinuria-type-cblc` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0100608 | Metrorrhagia | `metrorrhagia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0012341 | Microprolactinoma | `microprolactinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0006857 | middle cerebral artery infarction | `middle-cerebral-artery-infarction` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0012493 | Middle cerebral artery stenosis | `middle-cerebral-artery-stenosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0005850 | milker's nodule | `milkers-nodule` | now unlisted: no main Approved card and no In trials card | approved 1->0, trials 0->0 |
| MONDO_0000226 | mineral metabolism disease | `mineral-metabolism-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0018158 | mitochondrial DNA depletion syndrome | `mitochondrial-dna-depletion-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0003767 | mitral valve disorder | `mitral-valve-disorder` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0005852 | mitral valve stenosis | `mitral-valve-stenosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| EFO_1001371 | Mixed Tumor, Mesodermal | `mixed-tumor-mesodermal` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_0006889 | monoclonal B-cell lymphocytosis | `monoclonal-b-cell-lymphocytosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0100034 | Motor tics | `motor-tics` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0016820 | Moyamoya disease | `moyamoya-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0024338 | mucinous neoplasm | `mucinous-neoplasm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0009650 | mucolipidosis type II | `mucolipidosis-type-ii` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 8->0 |
| MONDO_0007540 | multiple endocrine neoplasia type 1 | `multiple-endocrine-neoplasia-type-1` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0000989 | mumps infectious disease | `mumps-infectious-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0004323 | muscular atrophy | `muscular-atrophy` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 6->0 |
| MONDO_0005272 | myelodysplastic syndrome with single lineage dysplasia | `myelodysplastic-syndrome-with-single-lineage-dysplasia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0019452 | myeloproliferative neoplasm, unclassifiable | `myeloproliferative-neoplasm-unclassifiable` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0001336 | Myoclonus | `myoclonus` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0011266 | myotonic dystrophy type 2 | `myotonic-dystrophy-type-2` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0006059 | nasal cavity squamous cell carcinoma | `nasal-cavity-squamous-cell-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0005870 | necatoriasis | `necatoriasis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0009426 | necrosis | `necrosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005169 | neoplasm of mature T-cells or NK-cells | `neoplasm-of-mature-t-cells-or-nk-cells` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0021348 | neoplasm of testis | `neoplasm-of-testis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0021350 | neoplasm of thorax | `neoplasm-of-thorax` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| Orphanet_654 | Nephroblastoma | `nephroblastoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 12->0 |
| MONDO_0957318 | nephrolithiasis, calcium oxalate | `nephrolithiasis-calcium-oxalate` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005471 | neurally mediated hypotension | `neurally-mediated-hypotension` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0012758 | Neurodevelopmental delay | `neurodevelopmental-delay` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0007450 | neurohypophyseal diabetes insipidus | `neurohypophyseal-diabetes-insipidus` | now unlisted: no main Approved card and no In trials card | approved 1->0, trials 1->0 |
| MONDO_0020124 | neuromuscular junction disease | `neuromuscular-junction-disease` | now unlisted: no main Approved card and no In trials card | approved 1->0, trials 0->0 |
| MONDO_0030055 | neuronopathy, distal hereditary motor, autosomal recessive 8 | `neuronopathy-distal-hereditary-motor-autosomal-recessive-8` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0009763 | obesity-hypoventilation syndrome | `obesity-hypoventilation-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0010645 | oculocerebrorenal syndrome | `oculocerebrorenal-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0018744 | oligodendroglial tumor | `oligodendroglial-tumor` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0010722 | ophthalmic procedure | `ophthalmic-procedure` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0012426 | Optic disc drusen | `optic-disc-drusen` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0006879 | optic papillitis | `optic-papillitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0009123 | orthostatic hypotension 1 | `orthostatic-hypotension-1` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| GO_0001503 | ossification | `ossification` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0800064 | osteogenesis imperfecta and a reduction of bone mineral density. | `osteogenesis-imperfecta-and-a-reduction-of-bone-mineral-density` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0002752 | ovarian adenocarcinoma | `ovarian-adenocarcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 14->0 |
| MONDO_0002229 | ovarian epithelial tumor | `ovarian-epithelial-tumor` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 10->0 |
| MONDO_0003874 | ovarian serous surface papillary adenocarcinoma | `ovarian-serous-surface-papillary-adenocarcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0003795 | ovarian small cell carcinoma | `ovarian-small-cell-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0020911 | overdose | `overdose` | now unlisted: no main Approved card and no In trials card | approved 2->0, trials 1->0 |
| GO_0030728 | ovulation | `ovulation` | now unlisted: no main Approved card and no In trials card | approved 1->0, trials 12->0 |
| EFO_1001905 | oxidative stress | `oxidative-stress` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 9->0 |
| MONDO_0000675 | pain agnosia | `pain-agnosia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 8->0 |
| MONDO_0006346 | pancreatic acinar cell carcinoma | `pancreatic-acinar-cell-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0006471 | pancreatic tubular adenocarcinoma | `pancreatic-tubular-adenocarcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_1001907 | panic disorder without agoraphobia | `panic-disorder-without-agoraphobia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0006884 | panophthalmitis | `panophthalmitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0006509 | papillary carcinoma | `papillary-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_1000447 | Papillary Craniopharyngioma | `papillary-craniopharyngioma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0003757 | paraplegia | `paraplegia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0100234 | paroxysmal familial ventricular fibrillation | `paroxysmal-familial-ventricular-fibrillation` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0001042 | patellar tendinitis | `patellar-tendinitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0001655 | Patent foramen ovale | `patent-foramen-ovale` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| MONDO_0000082 | pelvic organ prolapse | `pelvic-organ-prolapse` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 7->0 |
| HP_0005132 | Pericardial constriction | `pericardial-constriction` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0011096 | Peripheral demyelination | `peripheral-demyelination` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0011058 | peripheral neurotoxicity | `peripheral-neurotoxicity` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0003195 | peritoneal serous adenocarcinoma | `peritoneal-serous-adenocarcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0008228 | pernicious anemia | `pernicious-anemia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0008280 | Peutz-Jeghers syndrome | `peutz-jeghers-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0000536 | pharyngeal squamous cell carcinoma | `pharyngeal-squamous-cell-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0004625 | phlebitis | `phlebitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0100035 | Phonic tics | `phonic-tics` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0002183 | Phonophobia | `phonophobia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0016691 | pilocytic astrocytoma | `pilocytic-astrocytoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0016692 | pilomyxoid astrocytoma | `pilomyxoid-astrocytoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 6->0 |
| GO_0030168 | platelet activation | `platelet-activation` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| GO_0070527 | platelet aggregation | `platelet-aggregation` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0016690 | pleomorphic xanthoastrocytoma | `pleomorphic-xanthoastrocytoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0006294 | pleural cancer | `pleural-cancer` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0000986 | pleurisy | `pleurisy` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0001024 | pneumonic plague | `pneumonic-plague` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0024618 | poliovirus infection | `poliovirus-infection` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0005079 | polyp | `polyp` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0021392 | polyp of large intestine | `polyp-of-large-intestine` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0032072 | Popliteal synovial cyst | `popliteal-synovial-cyst` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 11->0 |
| EFO_0009954 | post-operative delirium | `post-operative-delirium` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| EFO_0009681 | post term pregnancy | `post-term-pregnancy` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_1001829 | Posterior Leukoencephalopathy Syndrome | `posterior-leukoencephalopathy-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0019640 | posterior urethral valve | `posterior-urethral-valve` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0000786 | Primary amenorrhea | `primary-amenorrhea` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0001868 | primary angle-closure glaucoma | `primary-angle-closure-glaucoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0015758 | primary cutaneous T-cell lymphoma | `primary-cutaneous-t-cell-lymphoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0013327 | primary hyperoxaluria type 3 | `primary-hyperoxaluria-type-3` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0017015 | primary interstitial lung disease specific to childhood | `primary-interstitial-lung-disease-specific-to-childhood` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0015914 | primary orthostatic hypotension | `primary-orthostatic-hypotension` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| MONDO_0021736 | proctosigmoiditis | `proctosigmoiditis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0000616 | progesterone-receptor negative breast cancer | `progesterone-receptor-negative-breast-cancer` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_0009782 | progesterone-receptor positive breast cancer | `progesterone-receptor-positive-breast-cancer` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0008890 | progressive bulbar palsy | `progressive-bulbar-palsy` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0009839 | progressive supranuclear palsy-parkinsonism syndrome | `progressive-supranuclear-palsy-parkinsonism-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0000529 | Progressive visual loss | `progressive-visual-loss` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| HP_0000520 | Proptosis | `proptosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0012865 | Pseudofolliculitis barbae | `pseudofolliculitis-barbae` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0018638 | pseudohypoaldosteronism | `pseudohypoaldosteronism` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0007078 | pseudohypoparathyroidism type 1A | `pseudohypoparathyroidism-type-1a` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_1001314 | pseudomembranous enterocolitis | `pseudomembranous-enterocolitis` | now unlisted: no main Approved card and no In trials card | approved 3->0, trials 0->0 |
| MONDO_0040732 | Pseudomonas aeruginosa infectious disease | `pseudomonas-aeruginosa-infectious-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_0005940 | psychotic symptoms | `psychotic-symptoms` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 8->0 |
| MONDO_0017623 | PTEN hamartoma tumor syndrome | `pten-hamartoma-tumor-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_0009866 | pulmonary vascular congestion | `pulmonary-vascular-congestion` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0001590 | quadriplegia | `quadriplegia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0021765 | radiculitis | `radiculitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0010622 | recessive X-linked ichthyosis | `recessive-x-linked-ichthyosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0002719 | Recurrent infections | `recurrent-infections` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0000010 | Recurrent urinary tract infections | `recurrent-urinary-tract-infections` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| HP_0012664 | Reduced left ventricular ejection fraction | `reduced-left-ventricular-ejection-fraction` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| HP_0012760 | Reduced social responsiveness | `reduced-social-responsiveness` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0007663 | Reduced visual acuity | `reduced-visual-acuity` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0036501 | refractory malignant neoplasm | `refractory-malignant-neoplasm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 6->0 |
| MONDO_0005519 | renal pelvis carcinoma | `renal-pelvis-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| GO_1901558 | response to metformin | `response-to-metformin` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0920045 | response to penicillin | `response-to-penicillin` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0002091 | Restrictive ventilatory defect | `restrictive-ventilatory-defect` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_1060213 | reticular pseudodrusen | `reticular-pseudodrusen` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0009711 | Retinal capillary hemangioma | `retinal-capillary-hemangioma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0013999 | retinal dystrophy, optic nerve edema, splenomegaly, anhidrosis, and migraine headache syndrome | `retinal-dystrophy-optic-nerve-edema-splenomegaly-anhidrosis-and-migraine-headache-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0004037 | retinal edema | `retinal-edema` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0030666 | Retinal neovascularization | `retinal-neovascularization` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0006950 | retinal vasculitis | `retinal-vasculitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0009620 | rib fracture | `rib-fracture` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 6->0 |
| HP_0005133 | Right ventricular dilatation | `right-ventricular-dilatation` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0009131 | Riley-Day syndrome | `riley-day-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0004656 | rubella | `rubella` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0003175 | salivary gland adenoid cystic carcinoma | `salivary-gland-adenoid-cystic-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0021009 | salivary gland mucoepidermoid carcinoma | `salivary-gland-mucoepidermoid-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0009965 | Schizoaffective disorder-bipolar type | `schizoaffective-disorder-bipolar-type` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0001087 | schizotypal personality disorder | `schizotypal-personality-disorder` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0005392 | scoliosis | `scoliosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0002375 | sebaceous adenoma | `sebaceous-adenoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0010857 | semantic dementia | `semantic-dementia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| GO_0019233 | sensory perception of pain | `sensory-perception-of-pain` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0005278 | serous adenocarcinoma | `serous-adenocarcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_0600064 | serum lipopolysaccharide activity | `serum-lipopolysaccharide-activity` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0009549 | severe early-childhood-onset retinal dystrophy | `severe-early-childhood-onset-retinal-dystrophy` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0001641 | severe pre-eclampsia | `severe-pre-eclampsia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_0004335 | short-term memory | `short-term-memory` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| EFO_0009727 | shortness of breath | `shortness-of-breath` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| EFO_0003765 | sign or symptom | `sign-or-symptom` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0001750 | Single ventricle | `single-ventricle` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0006973 | skin appendage carcinoma | `skin-appendage-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| EFO_0020927 | skin reaction | `skin-reaction` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0004251 | small intestine neoplasm | `small-intestine-neoplasm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0018510 | small intestine neuroendocrine neoplasm | `small-intestine-neuroendocrine-neoplasm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_1001504 | small vessel stroke | `small-vessel-stroke` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0008434 | Smith-Magenis syndrome | `smith-magenis-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0004318 | smoking behavior | `smoking-behavior` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 19->0 |
| MONDO_0006424 | soft tissue neoplasm | `soft-tissue-neoplasm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0011099 | Spastic hemiparesis | `spastic-hemiparesis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| HP_0001258 | Spastic paraplegia | `spastic-paraplegia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0006977 | spermatocele | `spermatocele` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0003473 | spinal cord ependymoma | `spinal-cord-ependymoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0002927 | spindle cell sarcoma | `spindle-cell-sarcoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| MONDO_0024475 | squamous cell intraepithelial neoplasia | `squamous-cell-intraepithelial-neoplasia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0008527 | steatosis | `steatosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 7->0 |
| EFO_0010098 | stress-related disorder | `stress-related-disorder` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0008501 | Sturge-Weber syndrome | `sturge-weber-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0019296 | subcutaneous tissue disorder | `subcutaneous-tissue-disorder` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0002491 | substance abuse | `substance-abuse` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0001699 | Sudden death | `sudden-death` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 5->0 |
| MONDO_0024268 | superficial mycosis | `superficial-mycosis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0850340 | supratentorial ependymoma | `supratentorial-ependymoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0010315 | T-B+ severe combined immunodeficiency due to gamma chain deficiency | `t-b-severe-combined-immunodeficiency-due-to-gamma-chain-deficiency` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0003539 | T-cell adult acute lymphocytic leukemia | `t-cell-adult-acute-lymphocytic-leukemia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 31->0 |
| MONDO_0100137 | telomere syndrome | `telomere-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 6->0 |
| MONDO_0006444 | teratoma with malignant transformation | `teratoma-with-malignant-transformation` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0002329 | testicular disorder | `testicular-disorder` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0001636 | Tetralogy of Fallot | `tetralogy-of-fallot` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 6->0 |
| HP_0012471 | Thick vermilion border | `thick-vermilion-border` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0001072 | Thickened skin | `thickened-skin` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 7->0 |
| MONDO_0010743 | thrombocytopenia 1 | `thrombocytopenia-1` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0002305 | thrombophilia | `thrombophilia` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0006458 | thymoma type B3 | `thymoma-type-b3` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0005980 | tick infestation | `tick-infestation` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0021337 | tonsil carcinoma | `tonsil-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| GO_0044691 | tooth eruption | `tooth-eruption` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_0009806 | total hip arthroplasty | `total-hip-arthroplasty` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 9->0 |
| EFO_0020975 | total knee arthroplasty | `total-knee-arthroplasty` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0001252 | toxic multinodular goitre | `toxic-multinodular-goitre` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0000153 | transposition of the great arteries | `transposition-of-the-great-arteries` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| EFO_1002006 | treatment-resistant hypertension | `treatment-resistant-hypertension` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0002870 | tricuspid valve insufficiency | `tricuspid-valve-insufficiency` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 6->0 |
| MONDO_0002872 | trophoblastic neoplasm | `trophoblastic-neoplasm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0021353 | tumor of uterus | `tumor-of-uterus` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| GO_0001806 | type IV hypersensitivity | `type-iv-hypersensitivity` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0002459 | type IV hypersensitivity disease | `type-iv-hypersensitivity-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_1000603 | Unclassified Renal Cell Carcinoma | `unclassified-renal-cell-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0005617 | undifferentiated carcinoma | `undifferentiated-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| MONDO_0006477 | undifferentiated ovarian carcinoma | `undifferentiated-ovarian-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 3->0 |
| MONDO_0005398 | upper aerodigestive tract neoplasm | `upper-aerodigestive-tract-neoplasm` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_0009514 | upper extremity fracture | `upper-extremity-fracture` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0007007 | Ureaplasma urethritis | `ureaplasma-urethritis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0007008 | uremia | `uremia` | now unlisted: no main Approved card and no In trials card | approved 1->0, trials 5->0 |
| MONDO_0008627 | ureter cancer | `ureter-cancer` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_1001973 | ureter urothelial carcinoma | `ureter-urothelial-carcinoma` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0006000 | Ureteral obstruction | `ureteral-obstruction` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0004192 | urethra cancer | `urethra-cancer` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| HP_0000791 | Uric acid nephrolithiasis | `uric-acid-nephrolithiasis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 4->0 |
| MONDO_0003330 | urinary tract obstruction | `urinary-tract-obstruction` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| EFO_0009276 | ventricular ectopy | `ventricular-ectopy` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 2->0 |
| HP_0031801 | Vocal cord dysfunction | `vocal-cord-dysfunction` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0018092 | Vogt-Koyanagi-Harada disease | `vogt-koyanagi-harada-disease` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0007019 | vulvovaginitis | `vulvovaginitis` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0010196 | Werner syndrome | `werner-syndrome` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_1001243 | wheat allergic reaction | `wheat-allergic-reaction` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_8000006 | WHIM syndrome 1 | `whim-syndrome-1` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0010211 | xeroderma pigmentosum group C | `xeroderma-pigmentosum-group-c` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0010214 | xeroderma pigmentosum variant type | `xeroderma-pigmentosum-variant-type` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| MONDO_0019609 | Zellweger spectrum disorders | `zellweger-spectrum-disorders` | now unlisted: no main Approved card and no In trials card | approved 0->0, trials 1->0 |
| EFO_1000082 | Anaplastic (Malignant) Meningioma | `anaplastic-malignant-meningioma` | retired in 26.12 | MONDO_0020635 |
| MONDO_0020250 | autosomal dominant optic atrophy | `autosomal-dominant-optic-atrophy` | retired in 26.12 |  |
| EFO_0020921 | hemorrhagic stroke | `hemorrhagic-stroke` | retired in 26.12 | MONDO_1060199 |
| EFO_1001017 | limited scleroderma | `limited-scleroderma` | retired in 26.12 | MONDO_0016358 |
| EFO_0008618 | Medullary Cystic Kidney Disease Type II | `medullary-cystic-kidney-disease-type-ii` | retired in 26.12 | MONDO_0008073 |
| EFO_0803536 | multiple sclerosis symptom measurement | `multiple-sclerosis-symptom-measurement` | retired in 26.12 |  |
| EFO_1001474 | pneumococcal pneumonia | `pneumococcal-pneumonia` | retired in 26.12 | MONDO_0005972 |
| EFO_1000069 | Adamantinomatous Craniopharyngioma | `adamantinomatous-craniopharyngioma` | retired; merged into a listed page | MONDO_0002787 |
| EFO_0008559 | American trypanosomiasis | `american-trypanosomiasis` | retired; merged into a listed page | MONDO_0001444 |
| EFO_1000016 | anaplastic lung carcinoma | `anaplastic-lung-carcinoma` | retired; merged into a listed page | MONDO_0003050 |
| EFO_0000266 | aortic stenosis | `aortic-stenosis` | retired; merged into a listed page | MONDO_0042981 |
| HP_0002381 | Aphasia | `aphasia` | retired; merged into a listed page | MONDO_0000598 |
| EFO_0009086 | arteriosclerosis | `arteriosclerosis` | retired; merged into a listed page | MONDO_0002277 |
| EFO_1000822 | ascorbic acid deficiency | `ascorbic-acid-deficiency` | retired; merged into a listed page | MONDO_0009412 |
| EFO_1001271 | Atrophic Vaginitis | `atrophic-vaginitis` | retired; merged into a listed page | MONDO_0001410 |
| EFO_1001941 | bronchioloalveolar carcinoma | `bronchioloalveolar-carcinoma` | retired; merged into a listed page | MONDO_0004991 |
| EFO_0003837 | calcification | `calcification` | retired; merged into a listed page | MONDO_0002123 |
| EFO_0004269 | cardiac arrhythmia | `cardiac-arrhythmia` | retired; merged into a listed page | MONDO_0007263 |
| EFO_1000869 | chronic interstitial cystitis | `chronic-interstitial-cystitis` | retired; merged into a listed page | MONDO_0018301 |
| EFO_0801077 | cystic fibrosis-related diabetes | `cystic-fibrosis-related-diabetes` | retired; merged into a listed page | MONDO_7770003 |
| EFO_0004229 | Dupuytren Contracture | `dupuytren-contracture` | retired; merged into a listed page | MONDO_0006345 |
| EFO_0004199 | dysplastic nevus | `dysplastic-nevus` | retired; merged into a listed page | MONDO_0007964 |
| EFO_1001311 | End Stage Liver Disease | `end-stage-liver-disease` | retired; merged into a listed page | MONDO_0100193 |
| EFO_0004230 | endometrial neoplasm | `endometrial-neoplasm` | retired; merged into a listed page | MONDO_0021251 |
| EFO_1001321 | extrinsic allergic alveolitis | `extrinsic-allergic-alveolitis` | retired; merged into a listed page | MONDO_0017853 |
| EFO_1001332 | Giant Lymph Node Hyperplasia | `giant-lymph-node-hyperplasia` | retired; merged into a listed page | MONDO_0015564 |
| EFO_0007299 | hemorrhagic fever with renal syndrome | `hemorrhagic-fever-with-renal-syndrome` | retired; merged into a listed page | MONDO_0005784 |
| EFO_0700065 | hereditary ATTR amyloidosis | `hereditary-attr-amyloidosis` | retired; merged into a listed page | MONDO_0007100 |
| EFO_1001350 | Immunoblastic Lymphadenopathy | `immunoblastic-lymphadenopathy` | retired; merged into a listed page | MONDO_0004977 |
| EFO_1000643 | infantile epileptic encephalopathy | `infantile-epileptic-encephalopathy` | retired; merged into a listed page | MONDO_0800491 |
| EFO_1001352 | Kartagener Syndrome | `kartagener-syndrome` | retired; merged into a listed page | MONDO_0016575 |
| EFO_1001005 | Klatskin's tumor | `klatskins-tumor` | retired; merged into a listed page | MONDO_0003345 |
| EFO_0010830 | lobular capilliary hemangioma | `lobular-capilliary-hemangioma` | retired; merged into a listed page | MONDO_0022096 |
| EFO_0008572 | malnutrition | `malnutrition` | retired; merged into a listed page | MONDO_0006873 |
| EFO_1001373 | Multiple Organ Failure | `multiple-organ-failure` | retired; merged into a listed page | MONDO_0043726 |
| EFO_0009429 | Mycobacterium infection | `mycobacterium-infection` | retired; merged into a listed page | MONDO_0020590 |
| EFO_0004251 | myeloproliferative disorder | `myeloproliferative-disorder` | retired; merged into a listed page | MONDO_0020076 |
| EFO_0004149 | neuropathy | `neuropathy` | retired; merged into a listed page | MONDO_0005244 |
| EFO_1001248 | non-alcoholic fatty liver | `non-alcoholic-fatty-liver` | retired; merged into a listed page | MONDO_0013209 |
| EFO_1001904 | oral mucositis | `oral-mucositis` | retired; merged into a listed page | MONDO_0004842 |
| EFO_0007411 | Orthomyxoviridae infectious disease | `orthomyxoviridae-infectious-disease` | retired; merged into a listed page | MONDO_0005812 |
| EFO_0006461 | ovarian granulosa tumour | `ovarian-granulosa-tumour` | retired; merged into a listed page | MONDO_0023283 |
| EFO_0003759 | pervasive developmental disorder - not otherwise specified | `pervasive-developmental-disorder-not-otherwise-specified` | retired; merged into a listed page | MONDO_0016052 |
| EFO_1001106 | pigmented villonodular synovitis | `pigmented-villonodular-synovitis` | retired; merged into a listed page | MONDO_0024686 |
| HP_0030242 | Portal vein thrombosis | `portal-vein-thrombosis` | retired; merged into a listed page | MONDO_0001339 |
| EFO_0009316 | protein c deficiency | `protein-c-deficiency` | retired; merged into a listed page | MONDO_0019145 |
| HP_0000999 | Pyoderma | `pyoderma` | retired; merged into a listed page | MONDO_0002922 |
| EFO_0006835 | pyoderma gangrenosum | `pyoderma-gangrenosum` | retired; merged into a listed page | MONDO_0018824 |
| EFO_0007459 | pyruvate decarboxylase deficiency | `pyruvate-decarboxylase-deficiency` | retired; merged into a listed page | MONDO_0019169 |
| EFO_0003826 | salivary gland neoplasm | `salivary-gland-neoplasm` | retired; merged into a listed page | MONDO_0021357 |
| EFO_0005757 | vaginal inflammation | `vaginal-inflammation` | retired; merged into a listed page | MONDO_0002234 |
| EFO_0003967 | vascular sarcoma | `vascular-sarcoma` | retired; merged into a listed page | MONDO_0002095 |
| EFO_0005878 | vitamin deficiency | `vitamin-deficiency` | retired; merged into a listed page | MONDO_0024298 |

### Every listed page gained

| Id | Name | Slug | Why it joins the list |
|---|---|---|---|
| MONDO_0002787 | adamantinous craniopharyngioma | `adamantinous-craniopharyngioma` | new id in 26.12 (replaces EFO_1000069) |
| HP_0009720 | Adenoma sebaceum | `adenoma-sebaceum` | new id in 26.12 |
| HP_0000846 | Adrenal insufficiency | `adrenal-insufficiency` | new id in 26.12 |
| MONDO_0850312 | anaplastic pleomorphic xanthoastrocytoma | `anaplastic-pleomorphic-xanthoastrocytoma` | new id in 26.12 |
| MONDO_0004977 | angioimmunoblastic T-cell lymphoma | `angioimmunoblastic-t-cell-lymphoma` | new id in 26.12 (replaces EFO_1001350) |
| HP_0001659 | Aortic regurgitation | `aortic-regurgitation` | new id in 26.12 |
| MONDO_0042981 | aortic valve stenosis | `aortic-valve-stenosis` | new id in 26.12 (replaces EFO_0000266) |
| MONDO_0000598 | aphasia | `aphasia-mondo` | new id in 26.12 (replaces HP_0002381) |
| HP_0011675 | Arrhythmia | `arrhythmia` | new id in 26.12 |
| MONDO_0002277 | arteriosclerosis disorder | `arteriosclerosis-disorder` | new id in 26.12 (replaces EFO_0009086) |
| HP_0001369 | Arthritis | `arthritis` | new id in 26.12 |
| HP_0001251 | Ataxia | `ataxia` | new id in 26.12 |
| MONDO_0016052 | atypical autism | `atypical-autism` | new id in 26.12 (replaces EFO_0003759) |
| HP_0002960 | Autoimmunity | `autoimmunity` | new id in 26.12 |
| HP_0000643 | Blepharospasm | `blepharospasm` | new id in 26.12 |
| MONDO_0002123 | calcinosis | `calcinosis` | new id in 26.12 (replaces EFO_0003837) |
| MONDO_0007263 | cardiac rhythm disease | `cardiac-rhythm-disease` | new id in 26.12 (replaces EFO_0004269) |
| MONDO_0015564 | Castleman disease | `castleman-disease` | new id in 26.12 (replaces EFO_1001332) |
| HP_0000863 | Central diabetes insipidus | `central-diabetes-insipidus` | new id in 26.12 |
| HP_0002181 | Cerebral edema | `cerebral-edema` | new id in 26.12 |
| HP_0002637 | Cerebral ischemia | `cerebral-ischemia` | new id in 26.12 |
| MONDO_0001444 | Chagas disease | `chagas-disease` | new id in 26.12 (replaces EFO_0008559) |
| HP_0002028 | Chronic diarrhea | `chronic-diarrhea` | new id in 26.12 |
| MONDO_0100193 | chronic liver failure | `chronic-liver-failure` | new id in 26.12 (replaces EFO_1001311) |
| HP_0001394 | Cirrhosis | `cirrhosis` | new id in 26.12 |
| MONDO_0000705 | Clostridium difficile colitis | `clostridium-difficile-colitis` | new id in 26.12 |
| HP_0001680 | Coarctation of aorta | `coarctation-of-aorta` | new id in 26.12 |
| HP_0007620 | Cutaneous leiomyoma | `cutaneous-leiomyoma` | new id in 26.12 |
| MONDO_7770003 | cystic fibrosis-related diabetes | `cystic-fibrosis-related-diabetes-mondo` | new id in 26.12 (replaces EFO_0801077) |
| HP_0003233 | Decreased circulating HDL-C concentration | `decreased-circulating-hdl-c-concentration` | new id in 26.12 |
| MONDO_0003707 | distal cholangiocarcinoma | `distal-cholangiocarcinoma` | new id in 26.12 |
| MONDO_0015340 | drug rash with eosinophilia and systemic symptoms | `drug-rash-with-eosinophilia-and-systemic-symptoms` | new id in 26.12 (replaces EFO_1002004) |
| MONDO_0800491 | early-infantile DEE | `early-infantile-dee` | new id in 26.12 (replaces EFO_1000643) |
| MONDO_0000755 | ectopic pregnancy | `ectopic-pregnancy` | new id in 26.12 |
| MONDO_0021251 | endometrium neoplasm | `endometrium-neoplasm` | new id in 26.12 (replaces EFO_0004230) |
| HP_0010628 | Facial palsy | `facial-palsy` | new id in 26.12 |
| Orphanet_269 | Facioscapulohumeral dystrophy | `facioscapulohumeral-dystrophy` | new id in 26.12 |
| MONDO_0007100 | familial amyloid neuropathy | `familial-amyloid-neuropathy` | new id in 26.12 (replaces EFO_0700065) |
| HP_0002020 | Gastroesophageal reflux | `gastroesophageal-reflux` | new id in 26.12 |
| MONDO_0005784 | hantavirus hemorrhagic fever with renal syndrome | `hantavirus-hemorrhagic-fever-with-renal-syndrome` | new id in 26.12 (replaces EFO_0007299) |
| HP_0001399 | Hepatic failure | `hepatic-failure` | new id in 26.12 |
| MONDO_0019145 | hereditary thrombophilia due to congenital protein C deficiency | `hereditary-thrombophilia-due-to-congenital-protein-c-deficiency` | new id in 26.12 (replaces EFO_0009316) |
| MONDO_0003345 | hilar cholangiocarcinoma | `hilar-cholangiocarcinoma` | new id in 26.12 (replaces EFO_1001005) |
| HP_0000540 | Hypermetropia | `hypermetropia` | new id in 26.12 |
| MONDO_0017853 | hypersensitivity pneumonitis | `hypersensitivity-pneumonitis` | new id in 26.12 (replaces EFO_1001321) |
| MONDO_1030007 | hypertensive urgency | `hypertensive-urgency` | new id in 26.12 |
| HP_0033748 | Hypoesthesia | `hypoesthesia` | new id in 26.12 |
| MONDO_0016098 | immune-mediated necrotizing myopathy | `immune-mediated-necrotizing-myopathy` | new id in 26.12 |
| HP_0002721 | Immunodeficiency | `immunodeficiency` | new id in 26.12 |
| MONDO_0005812 | influenza | `influenza` | new id in 26.12 (replaces EFO_0007411) |
| MONDO_0018301 | interstitial cystitis | `interstitial-cystitis` | new id in 26.12 (replaces EFO_1000869) |
| HP_0008419 | Intervertebral disk degeneration | `intervertebral-disk-degeneration` | new id in 26.12 |
| MONDO_1040017 | intestinal fistula | `intestinal-fistula` | new id in 26.12 |
| HP_0020101 | Invasive fungal infection | `invasive-fungal-infection` | new id in 26.12 |
| HP_0001097 | Keratoconjunctivitis sicca | `keratoconjunctivitis-sicca` | new id in 26.12 |
| HP_0100523 | Liver abscess | `liver-abscess` | new id in 26.12 |
| MONDO_0003050 | lung large cell carcinoma | `lung-large-cell-carcinoma` | new id in 26.12 (replaces EFO_1000016) |
| MONDO_0007964 | melanoma, cutaneous malignant, susceptibility to, 2 | `melanoma-cutaneous-malignant-susceptibility-to-2` | new id in 26.12 (replaces EFO_0004199) |
| MONDO_0013209 | metabolic dysfunction-associated steatotic liver disease | `metabolic-dysfunction-associated-steatotic-liver-disease` | new id in 26.12 (replaces EFO_1001248) |
| MONDO_0004991 | minimally invasive lung adenocarcinoma | `minimally-invasive-lung-adenocarcinoma` | new id in 26.12 (replaces EFO_1001941) |
| HP_0001653 | Mitral regurgitation | `mitral-regurgitation` | new id in 26.12 |
| HP_0006775 | Multiple myeloma | `multiple-myeloma` | new id in 26.12 |
| MONDO_0043726 | multiple organ dysfunction syndrome | `multiple-organ-dysfunction-syndrome` | new id in 26.12 (replaces EFO_1001373) |
| MONDO_0005301 | multiple sclerosis | `multiple-sclerosis` | new id in 26.12 |
| MONDO_0020590 | mycobacterial infectious disease | `mycobacterial-infectious-disease` | new id in 26.12 (replaces EFO_0009429) |
| MONDO_0020076 | myeloproliferative neoplasm | `myeloproliferative-neoplasm` | new id in 26.12 (replaces EFO_0004251) |
| HP_0100526 | Neoplasm of the lung | `neoplasm-of-the-lung` | new id in 26.12 |
| HP_0002894 | Neoplasm of the pancreas | `neoplasm-of-the-pancreas` | new id in 26.12 |
| HP_0000017 | Nocturia | `nocturia` | new id in 26.12 |
| MONDO_0006873 | nutritional deficiency disease | `nutritional-deficiency-disease` | new id in 26.12 (replaces EFO_0008572) |
| MONDO_0023283 | ovarian granulosa cell tumor | `ovarian-granulosa-cell-tumor` | new id in 26.12 (replaces EFO_0006461) |
| MONDO_0006345 | palmar fibromatosis | `palmar-fibromatosis` | new id in 26.12 (replaces EFO_0004229) |
| MONDO_0005244 | peripheral neuropathy | `peripheral-neuropathy` | new id in 26.12 (replaces EFO_0004149) |
| HP_0006767 | Pituitary prolactin cell adenoma | `pituitary-prolactin-cell-adenoma` | new id in 26.12 |
| MONDO_0001339 | portal vein thrombosis | `portal-vein-thrombosis-mondo` | new id in 26.12 (replaces HP_0030242) |
| MONDO_0001410 | postmenopausal atrophic vaginitis | `postmenopausal-atrophic-vaginitis` | new id in 26.12 (replaces EFO_1001271) |
| HP_0008209 | Premature ovarian insufficiency | `premature-ovarian-insufficiency` | new id in 26.12 |
| MONDO_1010182 | premenstrual dysphoric disorder | `premenstrual-dysphoric-disorder` | new id in 26.12 |
| MONDO_0016575 | primary ciliary dyskinesia | `primary-ciliary-dyskinesia` | new id in 26.12 (replaces EFO_1001352) |
| HP_0011736 | Primary hyperaldosteronism | `primary-hyperaldosteronism` | new id in 26.12 |
| HP_0012410 | Pure red cell aplasia | `pure-red-cell-aplasia-hp` | new id in 26.12 |
| MONDO_0018824 | pyoderma gangrenosum | `pyoderma-gangrenosum-mondo` | new id in 26.12 (replaces EFO_0006835) |
| MONDO_0002922 | pyoderma | `pyoderma-mondo` | new id in 26.12 (replaces HP_0000999) |
| MONDO_0022096 | pyogenic granuloma | `pyogenic-granuloma` | new id in 26.12 (replaces EFO_0010830) |
| MONDO_0019169 | pyruvate dehydrogenase deficiency | `pyruvate-dehydrogenase-deficiency` | new id in 26.12 (replaces EFO_0007459) |
| EFO_0920138 | refractory epilepsy | `refractory-epilepsy` | new id in 26.12 |
| HP_0000083 | Renal insufficiency | `renal-insufficiency` | new id in 26.12 |
| HP_0009726 | Renal neoplasm | `renal-neoplasm` | new id in 26.12 |
| HP_0000488 | Retinopathy | `retinopathy` | new id in 26.12 |
| MONDO_0009412 | scurvy | `scurvy` | new id in 26.12 (replaces EFO_1000822) |
| MONDO_0000467 | second-degree atrioventricular block | `second-degree-atrioventricular-block-mondo` | new id in 26.12 |
| HP_0000763 | Sensory neuropathy | `sensory-neuropathy` | new id in 26.12 |
| HP_0003202 | Skeletal muscle atrophy | `skeletal-muscle-atrophy` | new id in 26.12 |
| MONDO_0004842 | stomatitis | `stomatitis` | new id in 26.12 (replaces EFO_1001904) |
| HP_0100309 | Subdural hemorrhage | `subdural-hemorrhage` | new id in 26.12 |
| MONDO_0010096 | tardive dyskinesia | `tardive-dyskinesia` | new id in 26.12 |
| HP_0001009 | Telangiectasia | `telangiectasia` | new id in 26.12 |
| MONDO_0024686 | tenosynovial giant cell tumor, diffuse type | `tenosynovial-giant-cell-tumor-diffuse-type` | new id in 26.12 (replaces EFO_1001106) |
| HP_0100033 | Tics | `tics` | new id in 26.12 |
| HP_0000473 | Torticollis | `torticollis` | new id in 26.12 |
| MONDO_1010185 | transplant rejection | `transplant-rejection` | new id in 26.12 |
| HP_0005180 | Tricuspid regurgitation | `tricuspid-regurgitation` | new id in 26.12 |
| MONDO_0021357 | tumor of salivary gland | `tumor-of-salivary-gland` | new id in 26.12 (replaces EFO_0003826) |
| MONDO_0002234 | vaginitis | `vaginitis` | new id in 26.12 (replaces EFO_0005757) |
| MONDO_0002095 | vascular cancer | `vascular-cancer` | new id in 26.12 (replaces EFO_0003967) |
| MONDO_0024298 | vitamin deficiency disorder | `vitamin-deficiency-disorder` | new id in 26.12 (replaces EFO_0005878) |
| HP_0008066 | Abnormal blistering of the skin | `abnormal-blistering-of-the-skin` | was unlisted: approved 0->0, trials 0->1 |
| HP_0001760 | Abnormal foot morphology | `abnormal-foot-morphology` | was unlisted: approved 0->0, trials 0->1 |
| HP_0002242 | Abnormal intestine morphology | `abnormal-intestine-morphology` | was unlisted: approved 0->0, trials 0->4 |
| HP_0000464 | Abnormality of the neck | `abnormality-of-the-neck` | was unlisted: approved 0->0, trials 0->3 |
| HP_0000924 | Abnormality of the skeletal system | `abnormality-of-the-skeletal-system` | was unlisted: approved 0->0, trials 0->1 |
| HP_0000820 | Abnormality of the thyroid gland | `abnormality-of-the-thyroid-gland` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0020599 | acquired coagulation factor deficiency | `acquired-coagulation-factor-deficiency` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0021134 | acquired factor X deficiency | `acquired-factor-x-deficiency` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0019193 | acquired generalized lipodystrophy | `acquired-generalized-lipodystrophy` | was unlisted: approved 0->1, trials 0->0 |
| MONDO_0019139 | acquired hemophilia | `acquired-hemophilia` | was unlisted: approved 0->1, trials 0->2 |
| MONDO_0012104 | acquired partial lipodystrophy | `acquired-partial-lipodystrophy` | was unlisted: approved 0->1, trials 0->0 |
| EFO_0004347 | addictive behaviour | `addictive-behaviour` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0003218 | adenocarcinoma in situ | `adenocarcinoma-in-situ` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0004973 | adenosquamous lung carcinoma | `adenosquamous-lung-carcinoma` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0005488 | adolescent idiopathic scoliosis | `adolescent-idiopathic-scoliosis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0002814 | adrenal carcinoma | `adrenal-carcinoma` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0019470 | aggressive NK-cell leukemia | `aggressive-nk-cell-leukemia` | was unlisted: approved 0->0, trials 0->10 |
| HP_0001948 | Alkalosis | `alkalosis` | was unlisted: approved 0->0, trials 0->1 |
| EFO_0006804 | alloimmunization | `alloimmunization` | was unlisted: approved 0->0, trials 0->5 |
| MONDO_0001236 | appendiceal neoplasm | `appendiceal-neoplasm` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0000473 | arterial disorder | `arterial-disorder` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0020673 | arterial occlusion | `arterial-occlusion` | was unlisted: approved 0->0, trials 0->5 |
| EFO_0009085 | arterial occlusive disease | `arterial-occlusive-disease` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0001292 | autonomic nervous system disorder | `autonomic-nervous-system-disorder` | was unlisted: approved 0->0, trials 0->4 |
| MONDO_0011423 | autosomal recessive limb-girdle muscular dystrophy type 2E | `autosomal-recessive-limb-girdle-muscular-dystrophy-type-2e` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0016828 | autosomal recessive sideroblastic anemia | `autosomal-recessive-sideroblastic-anemia` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0004095 | B-cell neoplasm | `b-cell-neoplasm` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0004984 | basal-like breast carcinoma | `basal-like-breast-carcinoma` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0018883 | Berardinelli-Seip congenital lipodystrophy | `berardinelli-seip-congenital-lipodystrophy` | was unlisted: approved 0->1, trials 0->0 |
| MONDO_0004868 | biliary tract disorder | `biliary-tract-disorder` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0002751 | bladder adenocarcinoma | `bladder-adenocarcinoma` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0003225 | bone marrow disorder | `bone-marrow-disorder` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0002214 | brain germinoma | `brain-germinoma` | was unlisted: approved 0->0, trials 0->4 |
| EFO_0008492 | breast hyperplasia | `breast-hyperplasia` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0000552 | breast lobular carcinoma | `breast-lobular-carcinoma` | was unlisted: approved 0->0, trials 0->4 |
| MONDO_0002806 | bronchogenic carcinoma | `bronchogenic-carcinoma` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0001903 | calcific tendinitis | `calcific-tendinitis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0005688 | campylobacteriosis | `campylobacteriosis` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0005692 | cat-scratch disease | `cat-scratch-disease` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0017990 | catecholaminergic polymorphic ventricular tachycardia | `catecholaminergic-polymorphic-ventricular-tachycardia` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0002217 | central nervous system sarcoma | `central-nervous-system-sarcoma` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0000914 | cerebral arteriopathy, autosomal dominant, with subcortical infarcts and leukoencephalopathy, type 1 | `cerebral-arteriopathy-autosomal-dominant-with-subcortical-infarcts-and-leukoencephalopathy-type-1` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0018993 | Charcot-Marie-Tooth disease type 2 | `charcot-marie-tooth-disease-type-2` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0005483 | chemotherapy-induced alopecia | `chemotherapy-induced-alopecia` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0005568 | cholesterol embolism | `cholesterol-embolism` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0002360 | chondroma | `chondroma` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0015908 | chromomycosis | `chromomycosis` | was unlisted: approved 0->1, trials 0->0 |
| EFO_0700050 | chronic acquired demyelinating polyneuropathy | `chronic-acquired-demyelinating-polyneuropathy` | was unlisted: approved 0->1, trials 0->13 |
| MONDO_0850282 | chronic asthma | `chronic-asthma` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0017574 | chronic intestinal pseudoobstruction | `chronic-intestinal-pseudoobstruction` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0009813 | chronic recurrent multifocal osteomyelitis | `chronic-recurrent-multifocal-osteomyelitis` | was unlisted: approved 0->0, trials 0->1 |
| EFO_0007066 | chronic ulcer of skin | `chronic-ulcer-of-skin` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0000492 | chronic venous insufficiency | `chronic-venous-insufficiency` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0956989 | CIC-rearranged sarcoma | `cic-rearranged-sarcoma` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0016044 | cleft lip/palate | `cleft-lip-palate` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0005484 | colorectal adenoma | `colorectal-adenoma` | was unlisted: approved 0->0, trials 0->13 |
| MONDO_0014556 | congenital contractures of the limbs and face, hypotonia, and developmental delay | `congenital-contractures-of-the-limbs-and-face-hypotonia-and-developmental-delay` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0009326 | congenital heart block | `congenital-heart-block` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0017043 | congenital mesoblastic nephroma | `congenital-mesoblastic-nephroma` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0019950 | congenital muscular dystrophy | `congenital-muscular-dystrophy` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0019952 | congenital myopathy | `congenital-myopathy` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0005712 | congenital nystagmus | `congenital-nystagmus` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0006170 | conjunctival disorder | `conjunctival-disorder` | was unlisted: approved 0->0, trials 0->4 |
| MONDO_0020204 | conjunctival tumor | `conjunctival-tumor` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0001515 | corneal degeneration | `corneal-degeneration` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0018102 | corneal dystrophy | `corneal-dystrophy` | was unlisted: approved 0->0, trials 0->1 |
| HP_0007957 | Corneal opacity | `corneal-opacity` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0005355 | coronary restenosis | `coronary-restenosis` | was unlisted: approved 0->0, trials 0->5 |
| MONDO_0000879 | cutaneous candidiasis | `cutaneous-candidiasis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0002523 | cutaneous mucinosis | `cutaneous-mucinosis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0021077 | cystic neoplasm | `cystic-neoplasm` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0002562 | demyelinating disease | `demyelinating-disease` | was unlisted: approved 0->0, trials 0->6 |
| MONDO_0020800 | demyelinating disease of central nervous system | `demyelinating-disease-of-central-nervous-system` | was unlisted: approved 0->0, trials 0->1 |
| HP_0000689 | Dental malocclusion | `dental-malocclusion` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0003394 | dental pulp disorder | `dental-pulp-disorder` | was unlisted: approved 0->0, trials 0->4 |
| MONDO_0043424 | digestive system infectious disorder | `digestive-system-infectious-disorder` | was unlisted: approved 0->0, trials 0->1 |
| Orphanet_79161 | Disorder of carbohydrate metabolism | `disorder-of-carbohydrate-metabolism` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0001160 | dissociative disorder | `dissociative-disorder` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0015827 | distal renal tubular acidosis | `distal-renal-tubular-acidosis` | was unlisted: approved 0->2, trials 0->0 |
| MONDO_0000775 | drug allergy | `drug-allergy` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0002184 | drug-induced hepatitis | `drug-induced-hepatitis` | was unlisted: approved 0->0, trials 0->2 |
| EFO_0020003 | drug toxicity | `drug-toxicity` | was unlisted: approved 0->0, trials 0->11 |
| MONDO_0005738 | echinococcosis | `echinococcosis` | was unlisted: approved 0->0, trials 0->1 |
| EFO_1001308 | Embolism, Paradoxical | `embolism-paradoxical` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0005564 | embryonal neoplasm | `embryonal-neoplasm` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0019956 | encephalitis | `encephalitis` | was unlisted: approved 0->0, trials 0->6 |
| MONDO_0016715 | ependymoblastoma | `ependymoblastoma` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0017343 | Epstein-Barr virus-associated lymphoproliferative disorder | `epstein-barr-virus-associated-lymphoproliferative-disorder` | was unlisted: approved 0->0, trials 0->3 |
| EFO_1001786 | erythroplasia | `erythroplasia` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0003649 | esophageal neuroendocrine tumor | `esophageal-neuroendocrine-tumor` | was unlisted: approved 0->0, trials 0->3 |
| HP_0010450 | Esophageal stenosis | `esophageal-stenosis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0018201 | extragonadal germ cell tumor | `extragonadal-germ-cell-tumor` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0005551 | eye allergy | `eye-allergy` | was unlisted: approved 0->0, trials 0->1 |
| EFO_1001788 | Eye Burns | `eye-burns` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0021220 | eye neoplasm | `eye-neoplasm` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0003382 | eyelid disorder | `eyelid-disorder` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0002241 | factor XIII deficiency | `factor-xiii-deficiency` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0006207 | fallopian tube carcinosarcoma | `fallopian-tube-carcinosarcoma` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0003383 | fallopian tube clear cell adenocarcinoma | `fallopian-tube-clear-cell-adenocarcinoma` | was unlisted: approved 0->0, trials 0->3 |
| MONDO_0017182 | familial hyperinsulinism | `familial-hyperinsulinism` | was unlisted: approved 0->0, trials 0->4 |
| MONDO_0010808 | fatal familial insomnia | `fatal-familial-insomnia` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0019415 | fetal and neonatal alloimmune thrombocytopenia | `fetal-and-neonatal-alloimmune-thrombocytopenia` | was unlisted: approved 0->0, trials 0->3 |
| MONDO_0006552 | folliculitis | `folliculitis` | was unlisted: approved 0->0, trials 0->4 |
| MONDO_0001998 | Foster-Kennedy syndrome | `foster-kennedy-syndrome` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0009168 | Fowler syndrome | `fowler-syndrome` | was unlisted: approved 0->0, trials 0->1 |
| EFO_0009527 | frostbite | `frostbite` | was unlisted: approved 0->0, trials 0->1 |
| HP_0004448 | Fulminant hepatic failure | `fulminant-hepatic-failure` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0018116 | galactosemia | `galactosemia` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0005346 | gallstones | `gallstones` | was unlisted: approved 0->0, trials 0->1 |
| EFO_1000273 | Gastric Metaplasia | `gastric-metaplasia` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0006227 | gastric neuroendocrine tumor G1 | `gastric-neuroendocrine-tumor-g1` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0015062 | gastric neuroendocrine tumor, well differentiated, low or intermediate grade | `gastric-neuroendocrine-tumor-well-differentiated-low-or-intermediate-grade` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0003523 | gastrin-producing neuroendocrine tumor | `gastrin-producing-neuroendocrine-tumor` | was unlisted: approved 0->0, trials 0->2 |
| HP_0002579 | Gastrointestinal dysmotility | `gastrointestinal-dysmotility` | was unlisted: approved 0->0, trials 0->1 |
| EFO_1001891 | gastrointestinal mucositis | `gastrointestinal-mucositis` | was unlisted: approved 0->0, trials 0->2 |
| HP_0003249 | Genital ulcers | `genital-ulcers` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0002021 | gingival disorder | `gingival-disorder` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0100326 | Glanzmann thrombasthenia | `glanzmann-thrombasthenia` | was unlisted: approved 0->1, trials 0->0 |
| MONDO_0019722 | glomerular disorder | `glomerular-disorder` | was unlisted: approved 0->0, trials 0->3 |
| MONDO_0100184 | GTP cyclohydrolase I deficiency | `gtp-cyclohydrolase-i-deficiency` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0021945 | hearing disorder | `hearing-disorder` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0004664 | helminthiasis | `helminthiasis` | was unlisted: approved 0->0, trials 0->8 |
| MONDO_0021542 | hemangioma of choroid | `hemangioma-of-choroid` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0004431 | hemarthrosis | `hemarthrosis` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0016624 | hereditary anemia | `hereditary-anemia` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0100310 | hereditary cerebellar ataxia | `hereditary-cerebellar-ataxia` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0008185 | hereditary chronic pancreatitis | `hereditary-chronic-pancreatitis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0015514 | hereditary endocrine growth disease | `hereditary-endocrine-growth-disease` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0011445 | hereditary spastic paraplegia 11 | `hereditary-spastic-paraplegia-11` | was unlisted: approved 0->0, trials 0->1 |
| HP_0030838 | Hip pain | `hip-pain` | was unlisted: approved 0->0, trials 0->3 |
| EFO_0004595 | HIV mother to child transmission | `hiv-mother-to-child-transmission` | was unlisted: approved 0->0, trials 0->4 |
| HP_0011423 | Hyperchloremia | `hyperchloremia` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0009849 | hyperimmunoglobulinemia D with periodic fever | `hyperimmunoglobulinemia-d-with-periodic-fever` | was unlisted: approved 0->1, trials 0->0 |
| EFO_0002460 | hypertrophy | `hypertrophy` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0017773 | hypoalphalipoproteinemia | `hypoalphalipoproteinemia` | was unlisted: approved 0->0, trials 0->1 |
| HP_0002917 | Hypomagnesemia | `hypomagnesemia` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0019290 | hypopigmentation of the skin | `hypopigmentation-of-the-skin` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0005152 | hypopituitarism | `hypopituitarism` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0044211 | idiopathic urticaria | `idiopathic-urticaria` | was unlisted: approved 0->1, trials 0->0 |
| EFO_0010681 | ileostomy | `ileostomy` | was unlisted: approved 0->0, trials 0->1 |
| HP_0000859 | Increased circulating aldosterone concentration | `increased-circulating-aldosterone-concentration` | was unlisted: approved 0->0, trials 0->3 |
| HP_0001974 | Increased total leukocyte count | `increased-total-leukocyte-count` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0019261 | infantile neuronal ceroid lipofuscinosis | `infantile-neuronal-ceroid-lipofuscinosis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0005020 | intestinal disorder | `intestinal-disorder` | was unlisted: approved 0->0, trials 0->4 |
| MONDO_0021189 | intestinal motility disease | `intestinal-motility-disease` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0021118 | intestinal neoplasm | `intestinal-neoplasm` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0002883 | intestinal neuroendocrine neoplasm | `intestinal-neuroendocrine-neoplasm` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0006811 | intracranial hypotension | `intracranial-hypotension` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0024474 | intraepithelial neoplasia | `intraepithelial-neoplasia` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0002289 | iris disorder | `iris-disorder` | was unlisted: approved 0->0, trials 0->1 |
| HP_0001382 | Joint hypermobility | `joint-hypermobility` | was unlisted: approved 0->0, trials 0->1 |
| EFO_0010176 | keratinocyte carcinoma | `keratinocyte-carcinoma` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0004750 | language disorder | `language-disorder` | was unlisted: approved 0->0, trials 0->1 |
| HP_0001520 | Large for gestational age | `large-for-gestational-age` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0004382 | laryngeal disorder | `laryngeal-disorder` | was unlisted: approved 0->0, trials 0->5 |
| MONDO_0002647 | laryngitis | `laryngitis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0004696 | larynx carcinoma in situ | `larynx-carcinoma-in-situ` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0023619 | lentigo maligna melanoma | `lentigo-maligna-melanoma` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0021367 | leukemia, myeloid, accelerated-phase | `leukemia-myeloid-accelerated-phase` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0016566 | loiasis | `loiasis` | was unlisted: approved 0->0, trials 0->3 |
| MONDO_0006272 | low grade fibromyxoid sarcoma | `low-grade-fibromyxoid-sarcoma` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0000270 | lower respiratory tract disorder | `lower-respiratory-tract-disorder` | was unlisted: approved 0->3, trials 0->0 |
| MONDO_0021115 | luminal B breast carcinoma | `luminal-b-breast-carcinoma` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0005833 | lymphatic system disorder | `lymphatic-system-disorder` | was unlisted: approved 0->0, trials 0->3 |
| MONDO_0005834 | lymphogranuloma venereum | `lymphogranuloma-venereum` | was unlisted: approved 0->0, trials 0->1 |
| HP_0007754 | Macular dystrophy | `macular-dystrophy` | was unlisted: approved 0->0, trials 0->1 |
| HP_0002024 | Malabsorption | `malabsorption` | was unlisted: approved 0->0, trials 0->3 |
| MONDO_0005599 | malignant epithelioid mesothelioma | `malignant-epithelioid-mesothelioma` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0021321 | malignant tumor of extrahepatic bile duct | `malignant-tumor-of-extrahepatic-bile-duct` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0006295 | malignant urinary system neoplasm | `malignant-urinary-system-neoplasm` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0020500 | Marburg hemorrhagic fever | `marburg-hemorrhagic-fever` | was unlisted: approved 0->0, trials 0->1 |
| HP_0000265 | Mastoiditis | `mastoiditis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0018059 | meningococcal meningitis | `meningococcal-meningitis` | was unlisted: approved 0->1, trials 0->0 |
| MONDO_0012481 | mevalonic aciduria | `mevalonic-aciduria` | was unlisted: approved 0->1, trials 0->0 |
| MONDO_0005846 | microsporidiosis | `microsporidiosis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0005848 | miliary tuberculosis | `miliary-tuberculosis` | was unlisted: approved 0->0, trials 0->3 |
| MONDO_0006858 | mouth disorder | `mouth-disorder` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0009656 | mucopolysaccharidosis type 3B | `mucopolysaccharidosis-type-3b` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0023833 | multifocal choroiditis | `multifocal-choroiditis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0000334 | multinodular goiter | `multinodular-goiter` | was unlisted: approved 0->0, trials 0->1 |
| EFO_0010686 | muscle strain | `muscle-strain` | was unlisted: approved 0->0, trials 0->3 |
| MONDO_0002081 | musculoskeletal system disorder | `musculoskeletal-system-disorder` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0013296 | myeloid neoplasm associated with FGFR1 rearrangement | `myeloid-neoplasm-associated-with-fgfr1-rearrangement` | was unlisted: approved 0->0, trials 0->1 |
| EFO_0007053 | myelosuppression | `myelosuppression` | was unlisted: approved 0->0, trials 0->6 |
| EFO_0009476 | neck injury | `neck-injury` | was unlisted: approved 0->0, trials 0->1 |
| EFO_0009652 | neointimal hyperplasia | `neointimal-hyperplasia` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0001240 | neonatal anemia | `neonatal-anemia` | was unlisted: approved 0->0, trials 0->1 |
| HP_0001998 | Neonatal hypoglycemia | `neonatal-hypoglycemia` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0018075 | neural tube defect | `neural-tube-defect` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0002122 | neuritis | `neuritis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0001935 | neurogenic arthropathy | `neurogenic-arthropathy` | was unlisted: approved 0->0, trials 0->3 |
| MONDO_0013098 | noise induced hearing loss | `noise-induced-hearing-loss` | was unlisted: approved 0->0, trials 0->3 |
| MONDO_0045050 | nuclear cataract | `nuclear-cataract` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0005137 | nutritional disorder | `nutritional-disorder` | was unlisted: approved 0->0, trials 0->4 |
| MONDO_0008109 | ocular cicatricial pemphigoid | `ocular-cicatricial-pemphigoid` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0005552 | ocular vascular disorder | `ocular-vascular-disorder` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0019433 | oligoarticular juvenile idiopathic arthritis | `oligoarticular-juvenile-idiopathic-arthritis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0000371 | oral cavity carcinoma in situ | `oral-cavity-carcinoma-in-situ` | was unlisted: approved 0->0, trials 0->2 |
| HP_0200136 | Oral-pharyngeal dysphagia | `oral-pharyngeal-dysphagia` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0009393 | ornithine translocase deficiency | `ornithine-translocase-deficiency` | was unlisted: approved 0->1, trials 0->0 |
| MONDO_0000358 | orofacial cleft | `orofacial-cleft` | was unlisted: approved 0->0, trials 0->1 |
| EFO_1000411 | Osteochondroma | `osteochondroma` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0008146 | osteogenesis imperfecta type 1 | `osteogenesis-imperfecta-type-1` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0009804 | osteogenesis imperfecta type 3 | `osteogenesis-imperfecta-type-3` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0008148 | osteogenesis imperfecta type 4 | `osteogenesis-imperfecta-type-4` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0005558 | ovarian disorder | `ovarian-disorder` | was unlisted: approved 0->0, trials 0->7 |
| MONDO_0019716 | overgrowth syndrome | `overgrowth-syndrome` | was unlisted: approved 0->0, trials 0->1 |
| HP_0005206 | Pancreatic pseudocyst | `pancreatic-pseudocyst` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0005896 | Paramyxoviridae infectious disease | `paramyxoviridae-infectious-disease` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0000596 | paraphilic disorder | `paraphilic-disorder` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0005135 | parasitic infectious disease | `parasitic-infectious-disease` | was unlisted: approved 0->0, trials 0->3 |
| MONDO_0001223 | parathyroid gland disorder | `parathyroid-gland-disorder` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0021095 | parkinsonian disorder | `parkinsonian-disorder` | was unlisted: approved 0->0, trials 0->6 |
| MONDO_0006895 | penile neoplasm | `penile-neoplasm` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0004508 | periapical periodontitis | `periapical-periodontitis` | was unlisted: approved 0->0, trials 0->7 |
| MONDO_0001370 | pericardial effusion | `pericardial-effusion` | was unlisted: approved 0->0, trials 0->3 |
| MONDO_0015137 | periodic fever syndrome | `periodic-fever-syndrome` | was unlisted: approved 0->2, trials 0->0 |
| MONDO_0016122 | periodic paralysis | `periodic-paralysis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0003620 | peripheral nervous system disorder | `peripheral-nervous-system-disorder` | was unlisted: approved 0->0, trials 0->5 |
| MONDO_0015791 | peripheral precocious puberty | `peripheral-precocious-puberty` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0004900 | peripheral vertigo | `peripheral-vertigo` | was unlisted: approved 0->0, trials 0->4 |
| MONDO_0100164 | permanent neonatal diabetes mellitus | `permanent-neonatal-diabetes-mellitus` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0013968 | PGM1-congenital disorder of glycosylation | `pgm1-congenital-disorder-of-glycosylation` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0006597 | photosensitivity disease | `photosensitivity-disease` | was unlisted: approved 0->0, trials 0->3 |
| MONDO_0006598 | phototoxic dermatitis | `phototoxic-dermatitis` | was unlisted: approved 0->0, trials 0->2 |
| EFO_0700135 | PIK3CA-related overgrowth syndrome | `pik3ca-related-overgrowth-syndrome` | was unlisted: approved 0->1, trials 0->0 |
| HP_0010769 | Pilonidal sinus | `pilonidal-sinus` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0005917 | placenta disorder | `placenta-disorder` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0004846 | placental abruption | `placental-abruption` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0020552 | placental site trophoblastic tumor | `placental-site-trophoblastic-tumor` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0021065 | pleural neoplasm | `pleural-neoplasm` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0024280 | polyarticular arthritis | `polyarticular-arthritis` | was unlisted: approved 0->2, trials 0->2 |
| MONDO_0005571 | polycythemia | `polycythemia` | was unlisted: approved 0->1, trials 0->1 |
| EFO_0009952 | post-operative atrial fibrillation | `post-operative-atrial-fibrillation` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0850339 | posterior fossa ependymoma | `posterior-fossa-ependymoma` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0956992 | posterior fossa group A ependymoma | `posterior-fossa-group-a-ependymoma` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0003019 | potassium deficiency disease | `potassium-deficiency-disease` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0021074 | precancerous condition | `precancerous-condition` | was unlisted: approved 0->0, trials 0->6 |
| MONDO_0015374 | primary central nervous system vasculitis | `primary-central-nervous-system-vasculitis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0020074 | progressive myoclonus epilepsy | `progressive-myoclonus-epilepsy` | was unlisted: approved 0->0, trials 0->1 |
| HP_0002344 | Progressive neurologic deterioration | `progressive-neurologic-deterioration` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0002477 | prostate neuroendocrine neoplasm | `prostate-neuroendocrine-neoplasm` | was unlisted: approved 0->0, trials 0->2 |
| EFO_1001406 | Prosthesis-Related Infections | `prosthesis-related-infections` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0044013 | puerperal disorder | `puerperal-disorder` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0001927 | pulmonary valve insufficiency | `pulmonary-valve-insufficiency` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0002610 | purpura | `purpura` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0001031 | purulent acute otitis media | `purulent-acute-otitis-media` | was unlisted: approved 0->0, trials 0->1 |
| EFO_0006912 | Radiation-induced nausea and vomiting | `radiation-induced-nausea-and-vomiting` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0005325 | radius fracture | `radius-fracture` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0001593 | rectal disorder | `rectal-disorder` | was unlisted: approved 0->0, trials 0->5 |
| MONDO_0020641 | respiratory tract neoplasm | `respiratory-tract-neoplasm` | was unlisted: approved 0->0, trials 0->1 |
| HP_0002322 | Resting tremor | `resting-tremor` | was unlisted: approved 0->0, trials 0->1 |
| HP_0000573 | Retinal hemorrhage | `retinal-hemorrhage` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0001538 | retinal ischemia | `retinal-ischemia` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0004348 | retinal telangiectasia | `retinal-telangiectasia` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0006953 | Rh isoimmunization | `rh-isoimmunization` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0005194 | Rotavirus infection | `rotavirus-infection` | was unlisted: approved 0->0, trials 0->1 |
| EFO_1001419 | Schistosomiasis japonica | `schistosomiasis-japonica` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0002546 | schwannoma | `schwannoma` | was unlisted: approved 0->0, trials 0->7 |
| MONDO_0006962 | sebaceous adenocarcinoma | `sebaceous-adenocarcinoma` | was unlisted: approved 0->0, trials 0->2 |
| HP_0011706 | Second degree atrioventricular block | `second-degree-atrioventricular-block` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0015542 | secondary hemophagocytic lymphohistiocytosis | `secondary-hemophagocytic-lymphohistiocytosis` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0100100 | congenital myopathy 3 with rigid spine | `selenon-related-myopathy` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0007295 | self-limited epilepsy with centrotemporal spikes | `self-limited-epilepsy-with-centrotemporal-spikes` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0004847 | senile cataract | `senile-cataract` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0021681 | sexually transmitted disease | `sexually-transmitted-disease` | was unlisted: approved 0->0, trials 0->4 |
| MONDO_0009833 | Shwachman-Diamond syndrome | `shwachman-diamond-syndrome` | was unlisted: approved 0->0, trials 0->3 |
| HP_0003712 | Skeletal muscle hypertrophy | `skeletal-muscle-hypertrophy` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0005341 | skin basal cell carcinoma | `skin-basal-cell-carcinoma` | was unlisted: approved 0->1, trials 0->0 |
| MONDO_0002531 | skin neoplasm | `skin-neoplasm` | was unlisted: approved 0->0, trials 0->4 |
| MONDO_0019288 | skin pigmentation disorder | `skin-pigmentation-disorder` | was unlisted: approved 0->0, trials 0->1 |
| EFO_0005756 | skin wound | `skin-wound` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0010478 | SLC35A2-congenital disorder of glycosylation | `slc35a2-congenital-disorder-of-glycosylation` | was unlisted: approved 0->0, trials 0->1 |
| EFO_1000542 | Solid Pseudopapillary Neoplasm of the Pancreas | `solid-pseudopapillary-neoplasm-of-the-pancreas` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0003117 | somatoform disorder | `somatoform-disorder` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0019255 | sphingolipidosis | `sphingolipidosis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0002253 | spondylosis | `spondylosis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0041879 | staphylococcus aureus pneumonia | `staphylococcus-aureus-pneumonia` | was unlisted: approved 0->0, trials 0->2 |
| HP_0010307 | Stridor | `stridor` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0019475 | subcutaneous panniculitis-like T-cell lymphoma | `subcutaneous-panniculitis-like-t-cell-lymphoma` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0006989 | suppurative periapical periodontitis | `suppurative-periapical-periodontitis` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0005524 | sweat gland carcinoma | `sweat-gland-carcinoma` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0005254 | symptomatic heart failure | `symptomatic-heart-failure` | was unlisted: approved 0->0, trials 0->1 |
| HP_0001279 | Syncope | `syncope` | was unlisted: approved 0->0, trials 0->3 |
| MONDO_0024615 | T-cell and NK-cell neoplasm | `t-cell-and-nk-cell-neoplasm` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0003669 | testicular seminoma | `testicular-seminoma` | was unlisted: approved 0->0, trials 0->4 |
| MONDO_0005396 | thoracic aortic aneurysm | `thoracic-aortic-aneurysm` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0003274 | thoracic cancer | `thoracic-cancer` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0020516 | thymic neuroendocrine carcinoma | `thymic-neuroendocrine-carcinoma` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0003240 | thyroid gland disorder | `thyroid-gland-disorder` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0004126 | thyroiditis | `thyroiditis` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0006470 | tonsillar squamous cell carcinoma | `tonsillar-squamous-cell-carcinoma` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0006999 | tooth disorder | `tooth-disorder` | was unlisted: approved 0->0, trials 0->3 |
| MONDO_0021925 | tracheobronchitis | `tracheobronchitis` | was unlisted: approved 0->0, trials 0->5 |
| MONDO_0000471 | tricuspid valve disorder | `tricuspid-valve-disorder` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0004184 | urethral disorder | `urethral-disorder` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0006026 | urinary bladder disorder | `urinary-bladder-disorder` | was unlisted: approved 0->0, trials 0->5 |
| MONDO_0024647 | urolithiasis | `urolithiasis` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0002654 | uterine disorder | `uterine-disorder` | was unlisted: approved 0->0, trials 0->2 |
| MONDO_0006007 | vesicoureteral reflux | `vesicoureteral-reflux` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0002643 | vestibular disorder | `vestibular-disorder` | was unlisted: approved 0->0, trials 0->3 |
| MONDO_0006012 | viral pneumonia | `viral-pneumonia` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0024352 | viral respiratory tract infection | `viral-respiratory-tract-infection` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0021084 | vision disorder | `vision-disorder` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0043862 | voice disorders | `voice-disorders` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0008668 | von Willebrand disease 1 | `von-willebrand-disease-1` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0002187 | vulvar disease | `vulvar-disease` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0010247 | X-linked cerebral adrenoleukodystrophy | `x-linked-cerebral-adrenoleukodystrophy` | was unlisted: approved 0->0, trials 0->1 |
| MONDO_0005236 | xanthoma | `xanthoma` | was unlisted: approved 0->0, trials 0->1 |

## 5. Live calls against the migration guide

Sources: the Open Targets community post "The Platform GraphQL API has changed with the 26.12 release" (https://community.opentargets.org/t/platform-graphql-api-changes/2143, 3 Dec 2026), and the 26.12 release notes. Key words, quoted: *"The previous address, https://api.platform.opentargets.org/api/v4/graphql, keeps serving 26.09 data until 31st Jan 2027."* and *"We plan to deactivate 26.09 on 1st Feb 2027."* New address: `https://api.platform.opentargets.org/graphql` (pinned: `https://api.2612.platform.opentargets.org/graphql`). *"Target, disease, drug, variant and study identifiers are unchanged"* between the APIs.

I also sent each query, as the code writes it, to both addresses once (read-only, 4 Dec 2026), to check the guide against the real answers.

| Query (where) | Sent when | Old address today | New address, plain text | New address, `for_new_api` text | What breaks after 31 Jan 2027 | What it needs |
|---|---|---|---|---|---|---|
| DataVersion `meta.dataVersion {year month iteration}` (`fetch.data_version`; every page's version, `explain.py`) | every hour, every page | ok (26.09) | error: `Unknown field "iteration"` | the code's fallback `NEW_VERSION_TEXT` works: `revision: ""`, version "26.12" | old address gone: both texts fail, `FetchError` | C7: new URL; the fallback already handles it |
| DiseaseSearch `search(...)` (`search_matches`; the search box, `translate.py`) | every search | ok | ok | ok | stops | C7 only |
| DiseaseRecord `disease {id name description synonyms}` (`fetch_disease`; every `/api/clues`, copy pages too) | every page | ok | ok | ok | stops: every page answer fails | C7 only |
| DiseaseFamily `disease {parents children}` (`fetch_family`) | every page | ok | ok | ok | stops | C7 only |
| AssociatedTargets (`fetch_targets`; pages not in the copy) | live pages | ok | ok | ok (`datasourceScores`, kinds rebuilt from `associationDatasources`) | stops | C7 only |
| AssociationDatasources (`_source_kinds`; new API only) | live pages | ok (empty list) | ok | ok | — | none |
| TargetDrugs `drugAndClinicalCandidates` (`fetch_paths`) | live pages | ok | error: `Unknown field "warningType" on type "DrugWarningPage"` | ok (paged, sorted) | stops | C7 (the new text exists) |
| DiseaseDrugs `drugAndClinicalCandidates` (`fetch_listed_medicines` etc.; live pages and neighbours) | live pages | ok | same error | ok | stops | C7 |
| Drugs by id `drug(chemblId)` (`fetch_drug_facts`; T7 on live pages) | live pages | ok | same error | ok | stops | C7 |
| Warnings `drugWarnings(page:)` (`_complete_warnings`; new API only) | new API | error (no `Page` type) | ok | ok | — | none |
| `scripts/build_names.py` `{ meta { dataVersion { year month } } }` + `drug`/`disease` names | by hand | ok | not sent | not sent | old address gone; also refuses any release but 26.09 | C8 |
| `scripts/probe_schema.py` schema probe (`iteration`) | by hand | ok | not sent | not sent | stops | C8 |
| `scripts/source_record_study.py` (through `fetch`) | by hand | ok | — | — | as `fetch` | C7 |

**Two more things the guide and the probe show:**
- The switch decides which data the live calls see. On the old address, live search gives 26.09 ids (EFO_0803536 first for "multiple sclerosis"). On the new one it gives 26.12 ids (MONDO_0005301), which a 26.09 copy does not hold, so that page would be asked live. Switching `fetch.URL` and pinning the 26.12 copy belong together.
- The disease record and family are asked **live on every page**, copy pages included (`fetch_disease`, `fetch_family` use `_ask`, not `_ask_about`). So after 31 Jan 2027, with no change, every `/api/clues` fails, not only live pages. The server-drawn `/disease/<slug>` pages come from `pages.sqlite` and keep working.

## 6. The list for Kashish: entries to retire

Nothing here is retired yet. For each line, pick **A**, retire it when 26.12 goes live, or **B**, keep it. Each of these entries makes no difference to its page on 26.12 (tested as in section 3). 119 entries.

Three more need a different choice, because the disease they name moves in 26.12:

| # | Entry | In plain words | A | B |
|---:|---|---|---|---|
| M1 | C-195 (corrections) | Red line on **lincomycin** for multiple sclerosis. The old MS id becomes a measurement, and 26.12 lists lincomycin as approved on the new MS id, MONDO_0005301. | Move the red line to MONDO_0005301 | Retire it |
| M2 | C-296 (confirmed) | Label check of **tafamidis** for hereditary ATTR amyloidosis. The old id is retired; on the new id (MONDO_0007100) 26.12 lists tafamidis only as phase 3, so there is no approval left to confirm. | Retire it, and decide separately whether tafamidis needs a hand-added approval on MONDO_0007100 | Keep it as it is (it does nothing) |
| M3 | L-479 (trial drops) | Trial NCT06140940 kept off **aphasia**. The old id HP_0002381 is retired; the new id MONDO_0000598 has the same name, so the trial would come back. | Move the drop to MONDO_0000598 | Retire it |

Worth knowing before choosing: of the 72 red lines to retire, 12 medicines move elsewhere on the 26.12 page. 10 become **New clues** (for example lisdexamfetamine on Huntington disease, buspirone on depressive disorder) and 2 go to **In trials** (olmesartan on heart failure, spironolactone on myocardial infarction). The red line would not follow them there. The "Where the card goes" column says which.


**corrections: 72 to retire.** Why: 26.12 no longer says it is approved here, so there is no card for the red line to sit on. The page looks the same with or without it.

| # | Entry | In plain words | Where the card goes in 26.12 | A: retire when 26.12 goes live | B: keep |
|---:|---|---|---|---|---|
| 1 | C-003 | Red line on **Lisdexamfetamine** for **Alzheimer disease** | not on the page | A | B |
| 2 | C-004 | Red line on **Methylphenidate** for **Alzheimer disease** | not on the page | A | B |
| 3 | C-005 | Red line on **Atomoxetine** for **Huntington disease** | not on the page | A | B |
| 4 | C-006 | Red line on **Guanfacine** for **Huntington disease** | not on the page | A | B |
| 5 | C-007 | Red line on **Lisdexamfetamine** for **Huntington disease** | New clues | A | B |
| 6 | C-008 | Red line on **Methylphenidate** for **Huntington disease** | not on the page | A | B |
| 7 | C-009 | Red line on **Atomoxetine** for **atopic eczema** | not on the page | A | B |
| 8 | C-010 | Red line on **Guanfacine** for **atopic eczema** | not on the page | A | B |
| 9 | C-011 | Red line on **Lisdexamfetamine** for **atopic eczema** | not on the page | A | B |
| 10 | C-012 | Red line on **Methylphenidate** for **atopic eczema** | not on the page | A | B |
| 11 | C-023 | Red line on **Deferoxamine** for **hemochromatosis** | not on the page | A | B |
| 12 | C-035 | Red line on **Cholestyramine** for **hypothyroidism** | not on the page | A | B |
| 13 | C-036 | Red line on **Fenofibrate** for **hypothyroidism** | not on the page | A | B |
| 14 | C-037 | Red line on **Mecasermin** for **hypothyroidism** | not on the page | A | B |
| 15 | C-038 | Red line on **Omega-3-acid ethyl esters** for **hypothyroidism** | not on the page | A | B |
| 16 | C-040 | Red line on **Butalbital** for **migraine disorder** | New clues | A | B |
| 17 | C-041 | Red line on **Fentanyl** for **migraine disorder** | not on the page | A | B |
| 18 | C-043 | Red line on **Guanidine** for **myasthenia gravis** | New clues | A | B |
| 19 | C-044 | Red line on **Pralidoxime** for **myasthenia gravis** | New clues | A | B |
| 20 | C-045 | Red line on **Trientine** for **rheumatoid arthritis** | not on the page | A | B |
| 21 | C-047 | Red line on **Fenofibric acid** for **type 2 diabetes mellitus** | not on the page | A | B |
| 22 | C-049 | Red line on **Prasterone** for **rheumatoid arthritis** | not on the page | A | B |
| 23 | C-066 | Red line on **Ofloxacin** for **acne** | not on the page | A | B |
| 24 | C-070 | Red line on **Cladribine** for **anemia** | not on the page | A | B |
| 25 | C-071 | Red line on **Felbamate** for **anemia** | not on the page | A | B |
| 26 | C-074 | Red line on **Pentostatin** for **anemia** | not on the page | A | B |
| 27 | C-075 | Red line on **Candesartan cilexetil** for **angina pectoris** | not on the page | A | B |
| 28 | C-076 | Red line on **Chlorthalidone** for **angina pectoris** | not on the page | A | B |
| 29 | C-077 | Red line on **Hydrochlorothiazide** for **angina pectoris** | not on the page | A | B |
| 30 | C-085 | Red line on **Griseofulvin** for **candidiasis** | not on the page | A | B |
| 31 | C-086 | Red line on **Ceftaroline fosamil** for **chronic kidney disease** | not on the page | A | B |
| 32 | C-087 | Red line on **Oseltamivir** for **chronic kidney disease** | not on the page | A | B |
| 33 | C-092 | Red line on **Buspirone** for **depressive disorder** | New clues | A | B |
| 34 | C-093 | Red line on **Lisdexamfetamine** for **glaucoma** | not on the page | A | B |
| 35 | C-094 | Red line on **Doxorubicin** for **heart failure** | not on the page | A | B |
| 36 | C-095 | Red line on **Olmesartan medoxomil** for **heart failure** | In trials | A | B |
| 37 | C-100 | Red line on **Clindamycin phosphate** for **irritable bowel syndrome** | not on the page | A | B |
| 38 | C-102 | Red line on **Candesartan cilexetil** for **myocardial infarction** | New clues | A | B |
| 39 | C-103 | Red line on **Doxazosin** for **myocardial infarction** | New clues | A | B |
| 40 | C-104 | Red line on **Hydrochlorothiazide** for **myocardial infarction** | not on the page | A | B |
| 41 | C-105 | Red line on **Nadolol** for **myocardial infarction** | New clues | A | B |
| 42 | C-106 | Red line on **Olmesartan medoxomil** for **myocardial infarction** | New clues | A | B |
| 43 | C-107 | Red line on **Spironolactone** for **myocardial infarction** | In trials | A | B |
| 44 | C-108 | Red line on **Torsemide** for **myocardial infarction** | not on the page | A | B |
| 45 | C-109 | Red line on **Amifampridine** for **nervous system neoplasm** | not on the page | A | B |
| 46 | C-110 | Red line on **Posaconazole** for **neutropenia** | not on the page | A | B |
| 47 | C-111 | Red line on **Prasterone** for **osteoarthritis** | not on the page | A | B |
| 48 | C-112 | Red line on **Celecoxib** for **peptic ulcer disease** | New clues | A | B |
| 49 | C-113 | Red line on **Dexamethasone** for **peptic ulcer disease** | not on the page | A | B |
| 50 | C-114 | Red line on **Dexamethasone phosphoric acid** for **peptic ulcer disease** | not on the page | A | B |
| 51 | C-115 | Red line on **Prednisolone** for **peptic ulcer disease** | not on the page | A | B |
| 52 | C-116 | Red line on **Prednisone** for **peptic ulcer disease** | not on the page | A | B |
| 53 | C-117 | Red line on **Chlorothiazide** for **preeclampsia** | not on the page | A | B |
| 54 | C-118 | Red line on **Chlorthalidone** for **preeclampsia** | not on the page | A | B |
| 55 | C-120 | Red line on **Indapamide** for **preeclampsia** | not on the page | A | B |
| 56 | C-121 | Red line on **Metolazone** for **preeclampsia** | not on the page | A | B |
| 57 | C-122 | Red line on **Spironolactone** for **preeclampsia** | not on the page | A | B |
| 58 | C-123 | Red line on **Triamterene** for **preeclampsia** | not on the page | A | B |
| 59 | C-124 | Red line on **Penicillamine** for **spondylitis** | not on the page | A | B |
| 60 | C-125 | Red line on **Ziprasidone** for **ventricular tachycardia** | not on the page | A | B |
| 61 | C-136 | Red line on **Dicumarol** for **hemophilia A** | not on the page | A | B |
| 62 | C-189 | Red line on **Candesartan cilexetil** for **type 2 diabetes mellitus** | not on the page | A | B |
| 63 | C-190 | Red line on **Olmesartan medoxomil** for **type 2 diabetes mellitus** | not on the page | A | B |
| 64 | C-191 | Red line on **Atenolol** for **type 2 diabetes mellitus** | not on the page | A | B |
| 65 | C-192 | Red line on **Chlorthalidone** for **type 2 diabetes mellitus** | not on the page | A | B |
| 66 | C-193 | Red line on **Hydrochlorothiazide** for **type 2 diabetes mellitus** | not on the page | A | B |
| 67 | C-194 | Red line on **Lisinopril anhydrous** for **type 2 diabetes mellitus** | not on the page | A | B |
| 68 | C-202 | Red line on **Mannitol** for **chronic obstructive pulmonary disease** | not on the page | A | B |
| 69 | C-203 | Red line on **Codeine** for **migraine disorder** | not on the page | A | B |
| 70 | C-204 | Red line on **Pseudoephedrine** for **migraine disorder** | not on the page | A | B |
| 71 | C-291 | Red line on **Ezogabine** for **Behcet disease** | not on the page | A | B |
| 72 | C-311 | Red line on **Tetrabenazine** for **essential tremor** | not on the page | A | B |

**approvals: 15 to retire.** Why: 26.12 now records this approval itself, so we no longer need to add it by hand.

| # | Entry | In plain words | Where the card goes in 26.12 | A: retire when 26.12 goes live | B: keep |
|---:|---|---|---|---|---|
| 73 | C-030 | Hand-added approval of **Ravulizumab** for **neuromyelitis optica** | Approved | A | B |
| 74 | C-031 | Hand-added approval of **Avapritinib** for **systemic mastocytosis** | Approved | A | B |
| 75 | C-050 | Hand-added approval of **Eculizumab** for **myasthenia gravis** | Approved | A | B |
| 76 | C-051 | Hand-added approval of **Secukinumab** for **hidradenitis suppurativa** | Approved | A | B |
| 77 | C-052 | Hand-added approval of **Bimekizumab** for **hidradenitis suppurativa** | Approved | A | B |
| 78 | C-053 | Hand-added approval of **Elafibranor** for **primary biliary cholangitis** | Approved | A | B |
| 79 | C-054 | Hand-added approval of **Seladelpar** for **primary biliary cholangitis** | Approved | A | B |
| 80 | C-056 | Hand-added approval of **Ravulizumab** for **atypical hemolytic-uremic syndrome** | Approved | A | B |
| 81 | C-057 | Hand-added approval of **Dupilumab** for **eosinophilic esophagitis** | Approved | A | B |
| 82 | C-058 | Hand-added approval of **Budesonide** for **eosinophilic esophagitis** | Approved | A | B |
| 83 | C-061 | Hand-added approval of **Avatrombopag** for **autoimmune thrombocytopenic purpura** | Approved | A | B |
| 84 | C-215 | Hand-added approval of **Givosiran** for **acute intermittent porphyria** | no-regulator box | A | B |
| 85 | C-288 | Hand-added approval of **Sarilumab** for **polymyalgia rheumatica** | Approved | A | B |
| 86 | C-294 | Hand-added approval of **Obinutuzumab** for **lupus nephritis** | Approved | A | B |
| 87 | C-306 | Hand-added approval of **Iptacopan** for **complement 3 glomerulopathy** | Approved | A | B |

**confirmed: 6 to retire.** Why: The page looks the same without it in 26.12.

| # | Entry | In plain words | Where the card goes in 26.12 | A: retire when 26.12 goes live | B: keep |
|---:|---|---|---|---|---|
| 88 | C-158 | Label check ("confirmed") of **Tiotropium** for **asthma** | Approved | A | B |
| 89 | C-159 | Label check ("confirmed") of **Imiquimod** for **basal cell carcinoma** | Approved | A | B |
| 90 | C-163 | Label check ("confirmed") of **Etodolac** for **juvenile idiopathic arthritis** | wider box | A | B |
| 91 | C-165 | Label check ("confirmed") of **Quinidine** for **malaria** | not on the page | A | B |
| 92 | C-184 | Label check ("confirmed") of **Azathioprine** for **ulcerative colitis** | Approved | A | B |
| 93 | C-219 | Label check ("confirmed") of **Givosiran** for **Acute hepatic porphyria** | Approved | A | B |

**left_out: 6 to retire.** Why: The page looks the same without it in 26.12.

| # | Entry | In plain words | Where the card goes in 26.12 | A: retire when 26.12 goes live | B: keep |
|---:|---|---|---|---|---|
| 94 | left_out#49 | **Chembl4650356** left out of New clues for **prostate cancer** | not on the page | A | B |
| 95 | left_out#5 | **Chembl321582** left out of New clues for **anaphylaxis** | not on the page | A | B |
| 96 | left_out#50 | **Chembl3578202** left out of New clues for **prostate cancer** | Approved | A | B |
| 97 | left_out#51 | **Chembl539** left out of New clues for **prostate cancer** | not on the page | A | B |
| 98 | left_out#53 | **Chembl4650432** left out of New clues for **prostate cancer** | not on the page | A | B |
| 99 | left_out#57 | **Chembl1170** left out of New clues for **prostate cancer** | not on the page | A | B |

**source_overrides: 7 to retire.** Why: The card it changed is no longer on the page (or already shows the same link).

| # | Entry | In plain words | Where the card goes in 26.12 | A: retire when 26.12 goes live | B: keep |
|---:|---|---|---|---|---|
| 100 | source_overrides#19 | Chosen label link for **Prasterone** on **rheumatoid arthritis** | not on the page | A | B |
| 101 | source_overrides#20 | Chosen label link for **Tetrabenazine** on **essential tremor** | not on the page | A | B |
| 102 | source_overrides#21 | Chosen label link for **Chlorthalidone** on **type 2 diabetes mellitus** | not on the page | A | B |
| 103 | source_overrides#24 | Chosen label link for **Lisinopril anhydrous** on **type 2 diabetes mellitus** | not on the page | A | B |
| 104 | source_overrides#28 | Chosen label link for **Atenolol** on **type 2 diabetes mellitus** | not on the page | A | B |
| 105 | source_overrides#30 | Chosen label link for **Hydrochlorothiazide** on **type 2 diabetes mellitus** | not on the page | A | B |
| 106 | source_overrides#57 | Chosen label link for **Givosiran** on **Acute hepatic porphyria** | Approved | A | B |

**withdrawals: 1 to retire.** Why: 26.12 no longer lists this approval, so the card is gone.

| # | Entry | In plain words | Where the card goes in 26.12 | A: retire when 26.12 goes live | B: keep |
|---:|---|---|---|---|---|
| 107 | C-292 | Withdrawal line on **Ezogabine** for **Behcet disease** | not on the page | A | B |

**pmda_summaries: 8 to retire.** Why: 26.12 adds a US or EU approval record, so the card no longer needs the Japan line.

| # | Entry | In plain words | Where the card goes in 26.12 | A: retire when 26.12 goes live | B: keep |
|---:|---|---|---|---|---|
| 108 | C-234 | Japan summary link for **Ramucirumab** on **gastric cancer** | Approved | A | B |
| 109 | C-240 | Japan summary link for **Baricitinib** on **atopic eczema** | Approved | A | B |
| 110 | C-241 | Japan summary link for **Riociguat** on **chronic thromboembolic pulmonary hypertension** | Approved | A | B |
| 111 | C-245 | Japan summary link for **Alirocumab** on **Hypercholesterolemia** | Approved | A | B |
| 112 | C-251 | Japan summary link for **Siponimod** on **secondary progressive multiple sclerosis** | Approved | A | B |
| 113 | C-270 | Japan summary link for **Cemiplimab** on **cervical cancer** | Approved | A | B |
| 114 | C-272 | Japan summary link for **Trabectedin** on **soft tissue sarcoma** | Approved | A | B |
| 115 | C-275 | Japan summary link for **Pazopanib** on **soft tissue sarcoma** | Approved | A | B |

**trial_link_drops: 4 to retire.** Why: the drop can no longer do anything in 26.12.

| # | Entry | In plain words | A: retire when 26.12 goes live | B: keep |
|---:|---|---|---|---|
| 116 | L-206 | Trial NCT05413096 kept off **oral mucositis** | A | B |
| 117 | L-321 | Trial NCT00588666 kept off **myeloproliferative disorder** | A | B |
| 118 | L-453 | Trial NCT06699433 kept off **pneumococcal pneumonia** | A | B |
| 119 | L-502 | Trial NCT04396301 kept off **Mydriasis** | A | B |

## 7. What I could not check

| What | Why |
|---|---|
| The handover doc's "Kashish's three Open Targets threads" | Not in the repo or any branch tree. I worked from the threads named in the brief. |
| A trials file built from 26.12 (C6) | It reads ClinicalTrials.gov for ~170,000 studies; out of scope for a report. So the 26.12 In trials tabs and the trial drops use 26.09's register links, and the In trials counts in §4 are a mix. |
| The 26.12 gate reference (C1) | Built only as my own check of 11 diseases against live 26.12, not as committed fixtures. |
| The 12 every-page diagnostic entries and broad_groups | Not tested page by page. |
| Whether redundant red lines are medically right to retire | The test only shows the page is the same. It cannot say whether the database will put the approval back in 27.03. |
| The deployed site, Cloud Build, the bucket | Not touched. The live API was asked only read-only questions (§0, §5). |
| `disease_search.sqlite`, `names.json`, `abbreviations.json` against 26.12 | Not checked. |
| The test suite on 26.12 data | Tests use saved 26.09 fixtures; I ran the suite on `main` only (see the PR). |
