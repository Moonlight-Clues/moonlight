# Page structure study: disease, medicine and protein pages (ticket 3.51)

Study only. No code was changed. Written 1 Dec 2026 on Open Targets data 26.09.
The design ticket D-P designs the pages. This study plans what they hold,
how many there are, their addresses, how they are served, and the tickets to
build them.

## For Kashish, in five sentences

1. Today Moonlight is one room with a search box; this plan builds a library
   with three kinds of shelf (diseases, medicines, proteins), and every book
   points to books on the other two shelves.
2. We counted the books worth putting on the shelf: 3,356 disease pages,
   9,157 medicine pages and 1,511 protein pages have something true to say.
   The rest stay off Google's map.
3. The best way to serve them fast is to cook every page's facts once, from a
   downloaded copy of Open Targets, and keep the cooked facts in one file
   inside Moonlight, like a packed lunch instead of cooking at the table.
4. New clues still only appear in the reader's own browser, with the catch
   and the safety line, and never in what Google shows.
5. Three things need your decision before building: the browser tab title,
   pictures of proteins (a new source), and what a withdrawn medicine's own
   page does.

## The four shared rules (from the ticket)

1. Three page types, one page per thing: `/disease/<name>`, `/medicine/<name>`,
   `/protein/<symbol>`. Every page links to the other two kinds.
2. Facts before clues. Approved and trials can be drawn by the server and seen
   by Google. New clues are drawn only in the browser, always with the catch
   and the safety line, and never in titles, descriptions or snippets.
3. Every fact shows its source, and the hand corrections apply on every page type.
4. A page with nothing true to say is not published (noindex).

## Decisions this study needs from Kashish

These touch rules in CLAUDE.md or earlier decisions, so the study does not
choose them. Each has a safest default that the build tickets use until
Kashish answers.

| # | Question | Why it is a question | Safest default |
|---|----------|----------------------|----------------|
| Q1 | May the browser `<title>` name the disease, medicine or protein? | Ticket 3.29 (MAIN 5, 27 Nov) keeps the tab title "Moonlight" so a visit counter whose guard fails cannot learn the disease. Google shows the `<title>` in results; a site where every page is titled "Moonlight" will rank badly. Today Umami is sent `location.pathname` (`index.html`, `moonlightVisit`); with `/disease/<name>` the path itself names the disease. | Keep "Moonlight" until answered. If yes: the guard sends only the page type (`/disease`, `/medicine`, `/protein`) as `url`, and `title` stays "Moonlight" in what Umami receives. A test pins both (section 8). |
| Q2 | May protein pages show a structure picture from AlphaFold DB or the PDB? | CLAUDE.md allows two machine sources (Open Targets, the trials register). A picture is a third source. Open Targets does send PDB ids (`dbXrefs`, source "PDB"), but not images or model files. | No picture. The protein page links out to the PDB and AlphaFold DB pages by id. |
| Q3 | What does a withdrawn medicine's own page do? | Rule: a medicine withdrawn anywhere "is not shown anywhere on the page" unless a disease's own list holds a regulator approval for that disease. 246 medicine families are hidden this way on every page; 46 more are shown somewhere only by that exception. | No page for the 246 (404, not in the sitemap). The 46 get a page that lists only the diseases where the exception shows them, with the withdrawal line. |
| Q4 | Does the medicine page show Open Targets' "Black Box Warning" records? | Today warnings are read by hand from labels; the database's boxed warnings (631 of the 9,157 medicines) are not shown anywhere. | Not shown. Hand red warnings show, each on its own disease row. |
| Q5 | Do protein pages with no medicine on them get published? | 7,752 proteins are in the top 25 of a published disease but no shown medicine acts on them. Their page would hold the UniProt sentence and the linked diseases with scores: true, but thin, and close to a clue. | Built but noindex (section 2). |

## 1. What each page can hold today

Everything below was read from the 26.09 bulk files
(`ftp.ebi.ac.uk/pub/databases/opentargets/platform/26.09/output/`) and
checked against the live API (section 4, "the copy is the same data").

### Disease page (exists today, `/api/clues`)

Holds Open Targets' description and "also called" names, the Approved tab
(with narrower and wider-group boxes, red box, no-regulator box), In trials
(main list, "more in trials", "new in trials", ClinicalTrials.gov-only box,
Recruiting now), New clues, and every hand list. Nothing is missing for the
server side. What changes is the split: Approved and In trials go into the
server's HTML; New clues stay in the browser (section 4).

### Medicine page (new)

| What | Where it comes from | Have it today? |
|------|--------------------|----------------|
| Name, salt forms, parent | `drug_molecule` (`name`, `parentId`, `childChemblIds`) + `salt_parents.json` | Yes, as fetch.py reads it per form |
| Approved for which diseases | `clinical_indication` rows with `maxClinicalStage = APPROVAL` (= the disease's `drugAndClinicalCandidates`), + `approvals.json` (hand), with each disease's corrections, withdrawals, limits, wider labels, diagnostic tags, source overrides, PMDA summaries | Rows yes; today only read per disease, never per medicine |
| Approval proof per disease | `clinical_report` (`clinicalStage`, `source`, `url`) | Yes (DISEASE_DRUGS_QUERY reads `clinicalReports`) |
| In trials for which diseases, with phase | `clinical_indication` trial rows + `trials.sqlite` (`study_diseases`, by NCT id) | Rows yes; trials file is keyed by disease, so it needs an index by medicine (new) |
| Proteins it acts on, and direction | `drug_mechanism_of_action` (`actionType`, `targets`, `mechanismOfAction` text, `references`) | Partly: TARGET_DRUGS_QUERY reads `actionType` and `targets` only for the top 25 proteins of a searched disease |
| Withdrawals | `drug_warning` `warningType = Withdrawn` (with `country`, `year`), withdrawal reports (`clinicalStage = WITHDRAWAL`), `withdrawals.json`, `discontinued.json` | Yes, but only as flags on a disease's list |
| Warnings | Hand red warnings (`corrections.json`), per disease. Open Targets also has 1,024 "Black Box Warning" rows (Q4) | Hand ones yes; boxed warnings no |
| First approved year | `approval_years.json` (hand table) + PMDA | 1,996 of 9,157 medicines |
| Brand names, ChEMBL's description | `drug_molecule.tradeNames` (2,174 of 9,157), `description` (9,045 of 9,157) | Not fetched today |

Missing: no dose, no side effects, no label text (labels are read by hand,
never by code), no approval year for 7,161 medicines, no brand name for
6,983. Open Targets has an openFDA side-effects table; it is not used, by the
rule that labels are read by hand.

### Protein page (new)

| What | Where it comes from | Have it today? |
|------|--------------------|----------------|
| Symbol, name | `target` (`approvedSymbol`, `approvedName`) | Yes |
| One sentence on what it does | `functionDescriptions`, cleaned by protein.py (1,501 of 1,511 have text) | Yes |
| Medicines that act on it, with stage and direction | `clinical_target` (= the live `target.drugAndClinicalCandidates`), `drug_mechanism_of_action` | Yes, for proteins in a searched disease's top 25 |
| Linked diseases with scores and evidence kinds | `association_overall_indirect` (score), `association_by_datatype_*` (kinds) | Per disease only (top 25), never per protein |
| Old symbols (for redirects) | `target.obsoleteSymbols` (616 of 1,511) | Not fetched |
| Structures | PDB ids in `target.dbXrefs` (sent by Open Targets); images and models come from PDB / AlphaFold DB (Q2) | No |

Missing: the protein page has no fact tying a medicine to a disease (that is
a clue), so its disease list and its medicine list are side by side, never
joined on the server.

### The stop condition

The ticket says to stop and ask if 26.09 cannot give medicine-side data
without new queries that would slow the disease page. It can: every field
above is in the 26.09 bulk files, and the medicine and protein pages are built
from them offline (section 4). The disease page asks Open Targets nothing new.
So the study did not stop.

## 2. How many pages (26.09)

Counted from the 26.09 bulk files with Moonlight's rules, approximately (see
"how counted"). "Index" means the page passes rule 4.

### Diseases: 45,896 entries in Open Targets

| Group | Pages | Published? |
|-------|------:|-----------|
| A. At least one approved medicine on its own list (or a hand approval) | 1,312 | index |
| B. No approved medicine, at least one medicine in a trial on its own list | 2,044 | index |
| C. Only a parent's or child's approvals (the folded boxes) | 4,995 | noindex |
| D. Only linked proteins, so only clues | 10,252 | noindex |
| E. Nothing at all | 1,959 | noindex |
| Measurement only (hidden from search today) | 25,334 | no page |
| **Index total** | **3,356** | |
| **Noindex total** | **17,206** | |

Group A (1,312) matches the audit's 1,313 disease pages (README), a good
cross-check. 3,235 of the 3,356 have an Open Targets description. The median
indexed disease has 6 medicines on its list; the largest (type 2 diabetes,
MONDO_0005070) has 1,442 rows. 34 measurement-only entries have medicine rows
("mortality", "disease recurrence", "Miscarriage"...); they stay hidden, as
search hides them today.

Group C is noindex because the same facts are on the parent's or child's own
page; publishing them twice would look copied to Google. A noindex page still
works when someone follows a link to it.

### Medicines: 19,170 forms in 17,370 families (a medicine and its salts are one family)

| Group | Pages | Published? |
|-------|------:|-----------|
| Approved anywhere, shown on at least one indexed disease page | 4,049 | index |
| Approved for nothing, in a trial on an indexed disease page ("new in trials") | 5,108 | index |
| Withdrawn somewhere, hidden everywhere (Q3) | 246 | no page by default |
| Approved, but on no disease's list | 253 | noindex |
| Not approved and in no trial | 7,714 | no page |
| **Index total** | **9,157** | |
| Salt or child forms that redirect to their family's page | 2,008 | redirect |

### Proteins: 78,733 targets (20,107 protein-coding)

| Group | Pages | Published? |
|-------|------:|-----------|
| A. A shown medicine acts on it | 1,511 | index |
| B. In the top 25 of an indexed disease, no shown medicine (Q5) | 7,752 | noindex by default |
| C. Any other disease link | 22,336 | no page |
| D. No link at all | 47,134 | no page |

7 of the 1,511 are not protein-coding (Open Targets lists medicines on them).

### Summary

| Type | Index | Noindex | Redirects |
|------|------:|--------:|----------:|
| Disease | 3,356 | 17,206 | (old ids, section 3) |
| Medicine | 9,157 | 253 (+246 no page) | 2,008 salt forms |
| Protein | 1,511 | 7,752 | old symbols, section 3 |
| **All** | **14,024** | | |

How counted: a family takes the strongest stage of its forms; a family with a
"Withdrawn" warning on any form is hidden unless the disease's row is an
approval and a regulator approval report (DailyMed, FDA, EMA Human Drugs,
PMDA) names that form and disease; trial means a `PHASE_*` or `EARLY_PHASE_*`
stage; `approvals.json` adds approvals; `left_out.json` removes from trials.
Not modelled: the R6 imaging-tracer rule, the eight "approval cannot be
told" medicines, T7 matched medicines from ClinicalTrials.gov, and the
`broad_groups.json` box rule. Each can move a count by a few, not by
hundreds. The script is reproducible from the bulk files; the method is in
the appendix.

## 3. Addresses

### The scheme

| Type | Address | Key behind it |
|------|---------|---------------|
| Disease | `/disease/pulmonary-arterial-hypertension` | Open Targets disease id (`MONDO_0015924`) |
| Medicine | `/medicine/imatinib` | Family id: the parent's ChEMBL id |
| Protein | `/protein/EGFR` | Ensembl gene id (`ENSG00000146648`) |

The name in the address is a "slug": small letters, numbers and hyphens,
accents dropped. Proteins keep their symbol's capitals (`/protein/EGFR`), and
`/protein/egfr` redirects to it.

### One file decides every address: `addresses.json`

A slug is worked out once and written into a hand-kept file, `addresses.json`
(id -> slug, plus old slug -> id). It only grows. The page never works out
a slug at request time. Then:

- A name that changes in Open Targets does not move the page. The new name
  shows on the page, the address stays, and a later ticket may add the new
  slug with the old one kept as a redirect.
- A new data release cannot silently give an address to a different thing.

### Same names (measured on the indexed pages)

| Type | Slugs shared by more than one id | Examples |
|------|------:|---------|
| Disease | 2 slugs (4 ids) | "hypotonia-cystinuria syndrome" (Orphanet_163690, MONDO_0011669); "PIK3CA-related overgrowth spectrum" (MONDO_1040002, EFO_0009146) |
| Medicine | 19 slugs (53 ids) | 14 ChEMBL entries named "cis-diammineplatinum(II) complex"; two "epicatechin"; two "tranylcypromine" |
| Protein | 1 symbol (2 ids) | IL3RA on chromosome X (ENSG00000185291) and Y (ENSG00000292332) |

Rule: when two ids share a slug, neither gets the bare slug by a machine.
Each gets the slug plus a short tail chosen by hand in `addresses.json`
(for example `-orphanet` / `-mondo`, or `-x` / `-y` for the protein copies on
the X and Y chromosomes), and the bare slug becomes a small "Did you mean"
page listing both, noindex. Twenty cases is a small hand job.

Long names: 29 disease slugs and 13 medicine slugs are over 60 letters (the
longest is 142). They are kept whole; Google does not need short addresses,
and a cut name could clash.

### Salt forms

A salt's own address (`/medicine/tranylcypromine-sulfate`) is a permanent
redirect (308) to its family (`/medicine/tranylcypromine`). The family page
shows every form inside it, as the cards do today. 2,008 forms redirect.

### Protein symbols that change

HGNC renames genes (616 of the 1,511 have old symbols, for example NR3C1 was
GRL, ADORA2A was ADORA2). An old symbol redirects to today's page. When an old
symbol is today's symbol of another gene, it does not redirect; it goes to a
"Did you mean" page instead. The key is the Ensembl id, so a rename never
breaks a page.

### Disease ids that change

Open Targets sometimes retires an id and moves a disease to a new one (for
example EFO to MONDO). Their `obsoleteTerms` list says which old ids went
where (1,956 indexed diseases carry one). A link `?disease=<old id>` follows
that list to the new page.

### Today's links: `/?disease=<id>&tab=<tab>&order=az`

These links are in WhatsApp messages, the audit report and the paper, so they
must keep working forever.

- `/?disease=MONDO_0015924` -> 301 to `/disease/pulmonary-arterial-hypertension`.
- `&tab=trials` and `&order=az` are kept on the new address
  (`/disease/pulmonary-arterial-hypertension?tab=trials&order=az`), because
  they choose a view, not a page. The canonical address drops them.
- An unknown id goes to the home page, as it does today, with no error.
- `/?guide=1` stays as it is.
- `/api/clues?disease_id=` stays, so the page's own script and old clients work.

Redirect codes: 301 for the old `?disease=` links (old links, a GET), 308 for
salt forms and old symbols.

## 4. Drawing on the server

### Today

The page is one static file. The browser asks `/api/clues`, which asks Open
Targets (about 60 to 80 questions for a cold disease: 25 proteins asked two or
three times each, the disease's list twice, parents' and children's lists),
then keeps the answer in memory (200 diseases) and the raw answers in memory,
disk and Firestore for one day. Measured on 1 Dec, PAH from the live site:
the page's own HTML took 1.58 s to arrive, because it asks Open Targets for
the disease name to fill og:title, and `/api/clues` took 1.6 s (warm).

### Three routes

| Route | How | Speed for Google | Load on Open Targets | Verdict |
|-------|-----|------------------|---------------------|---------|
| 1. From the cache | Build each page on demand, as `/api/clues` does, and keep it | A cold page takes seconds. A crawl of 14,024 pages would ask Open Targets roughly 250,000+ questions per crawl, and the one-day use-by would repeat that | Heavy, and medicine and protein pages need new questions too | No |
| 2. Nightly snapshot from the live API | A job asks the live API for every page each night | Fast to serve | The same 250,000+ questions every night, for data that changes four times a year | No |
| 3. From 3.39's local copy (recommended) | Download the release's bulk files once, cook every page's facts into one file, ship the file inside the container | Every page is a file lookup: milliseconds | Zero at request time; one download per release | Yes |

I could not find ticket 3.39 in the repo, its branches or its pull requests.
This study takes "3.39's local copy" to mean a local copy of the Open Targets
release, as used here.

### The copy is the same data

On 1 Dec, with the live API on 26.09:
- PAH (MONDO_0015924): the live disease list has 118 rows; the bulk
  `clinical_indication` file has the same 118 (drug id and stage pairs equal).
- Breast cancer (MONDO_0007254): 1,032 and 1,032, equal.
- NR3C1 (ENSG00000113580): live `target.drugAndClinicalCandidates` 71 rows;
  bulk `clinical_target` the same 71.
- PAH's top 25 proteins: the same 25 in the live API and the bulk
  `association_overall_indirect` file (order differs where scores tie; the
  build ticket must copy the API's tie order and check it).

### The recommended route in detail

```
Open Targets release (bulk files, ~2.5 GB)        trials.sqlite, hand lists
              \                                       /
               '-- build step (scripts/, CI) --------'
                              |
                     pages.sqlite (one row per page: facts as JSON)
                              |
                 container image  -->  Cloud Run  -->  Cloudflare edge cache
```

- Build step: reads the bulk files with the same rules as engine.py and
  writes `pages.sqlite`. It is run when (a) Open Targets releases (four times
  a year), (b) a hand list changes (already a deploy), (c) the trials file is
  refreshed (at most every 14 days, the R2 rule). "Nightly" is not needed:
  nothing changes nightly.
- Size: PAH's whole answer is 12.5 KB gzipped for 118 rows. The indexed
  disease pages hold 85,727 rows, so the disease facts are roughly 9 MB
  compressed, the medicine side about the same, proteins less: an estimate of
  20 to 40 MB, next to the 49 MB trials.sqlite already shipped.
- Request: look up one row, fill the HTML template, send it. The data
  version is in the file, so the page can say "Open Targets 26.09" exactly.
- New clues: the browser asks `/api/clues` as now (or a slimmer
  `/api/clues?only=clues`). They are never in `pages.sqlite`'s HTML.
- Explanations: unchanged (Gemini, saved per data version).
- The one-day use-by (Kashish, 13 Nov) protects against short live answers.
  A release file is complete and fixed, so it does not apply to it. That
  needs Kashish to agree (it is her rule), noted in ticket P2.

### Cloud Run costs

Prices are Google's list prices for request-based billing in Tier 1 regions
as I know them: $0.000024 per vCPU-second, $0.0000025 per GiB-second,
$0.40 per million requests, with a monthly free allowance of 180,000
vCPU-seconds, 360,000 GiB-seconds and 2 million requests. I could not load
the pricing page on 1 Dec (its tables are drawn by script), so these figures
are not checked today. Check them on cloud.google.com/run/pricing before
ticket P4.

| Monthly traffic (people + crawlers) | Route 3: ~30 ms CPU, 0.5 GiB each | Cost |
|-------------------------------------|------------------------------------|------|
| 150,000 pages | 4,500 vCPU-s, 2,250 GiB-s | inside the free allowance: $0 |
| 1,000,000 pages | 30,000 vCPU-s, 15,000 GiB-s | inside the free allowance: $0 |
| 10,000,000 pages | 300,000 vCPU-s, 150,000 GiB-s, 10 M requests | about $2.90 CPU + $3.20 requests = about $6 |

Route 1 for the same 1,000,000 pages would spend seconds of CPU and waiting
per cold page, plus Firestore reads, and lean on Open Targets for every cold
page. The cost there is not money first; it is speed and Open Targets' goodwill.

Cloudflare already answers for moonlightclues.com, so it can keep a copy of
each page at the edge for an hour; most visits then never reach Cloud Run.
An always-on instance (minimum instances 1) would be the biggest cost and is
not needed: a page from a file starts fast.

## 5. Reuse

| Part | Already computes | Reuse for |
|------|------------------|-----------|
| `engine.sort_into_tabs` | Approved / In trials / New clues for one disease | Disease page: unchanged. Medicine page: run per disease, then keep the rows naming this medicine |
| `engine.looks_wrong`, `warning_words`, `pushes_wrong_way`, `limit_notes`, `wider_label_notes`, `withdrawal_notes`, `hand_withdrawal_notes`, `discontinued_notes`, `diagnostic_ids`, `override_sources`, `link_pmda_summaries`, `confirm_by_label`, `added_by_hand` | Every hand correction, each keyed by (disease, medicine) | All three page types. Because every list is keyed by the pair, a medicine page applies the same correction on the same disease row (rule 3) |
| `engine.ApprovedMedicine.source_record`, `proof_note` | Which link is the Source record; the no-regulator and Japan lines | Medicine page's approval rows |
| `engine.one_way_proteins`, `opposite_way` | Direction per protein | Protein page's medicine list (direction) |
| `fetch._was_withdrawn`, `_parent_of`, `salt_parents.json` | Salt families and the withdrawn flag | Medicine families and redirects |
| `records.Path.direction`, `UP/DOWN_ACTION_TYPES` | Turns up / down / unknown | Medicine and protein pages |
| `protein.sentence` | UniProt's sentence | Protein page |
| `api._approved_json`, `_more_in_trials_json`, `_clue_json`, `_add_trials`, `_recruiting` | Card JSON for the page | Disease page HTML from the server; medicine page trial rows |
| `api._about_json`, `_og_title` | Description, also called, og:title | Disease page head (from the file, not live) |
| `approval_years`, `pmda_original_approvals`, `earliest_first_approved` | First approved year | Medicine page |
| `trials.Trials` (`trials.sqlite`) | Trials by disease | Needs an index by medicine (new, small) |
| `corrections_page.py` | A server-drawn HTML page with no network | The pattern for server-drawn pages |

New: the bulk reader (parquet -> the same records fetch.py makes), the build
step and `pages.sqlite`, the three page templates and routes, `addresses.json`
and the redirects, the medicine-side and protein-side groupings (approved
for, in trials for, acts on, linked diseases), sitemaps, robots and
structured data, and the browser-only clue block on medicine and protein
pages. One reader dependency is new: reading parquet needs `pyarrow` or
`duckdb`, at build time only (not in the running container).

## 6. Search basics per page type

| | Disease | Medicine | Protein |
|-|---------|----------|---------|
| `<title>` (if Q1 is yes) | `Pulmonary arterial hypertension: approved medicines and trials · Moonlight` | `Imatinib: what it is approved for and what it acts on · Moonlight` | `EGFR (epidermal growth factor receptor): medicines that act on it · Moonlight` |
| `meta description` | Counts from facts only: "4 approved medicines and 31 in trials, from Open Targets 26.09, each with its source." | "Approved for 6 diseases and in trials for 40, from Open Targets 26.09." | "12 medicines in Open Targets 26.09 act on it." plus the UniProt sentence if it fits |
| Never in title, description or snippet | Any New clue medicine or protein path | Any disease reached only through a protein (a clue) | Any disease + medicine pair |
| `canonical` | `https://www.moonlightclues.com/disease/<slug>` | `/medicine/<family slug>` | `/protein/<SYMBOL>` |
| `robots` | `index` for groups A and B, else `noindex` (also as an `X-Robots-Tag` header) | `index` for the 9,157 | `index` for the 1,511 |
| schema.org | `MedicalWebPage` about a `MedicalCondition` (`name`, `alternateName`, `code` with `codingSystem` "MONDO") | `Drug` (`name`, `alternateName` for salts, `mechanismOfAction` text) | `Protein` (bioschemas profile: `name`, `identifier`, `alternateName`) |
| Sitemap | `sitemap-diseases.xml` | `sitemap-medicines.xml` | `sitemap-proteins.xml` |

- `sitemap.xml` is an index of the three. Each holds only indexed pages, with
  `lastmod` set to the build date of the facts. All three are under 50,000
  addresses, so one file each.
- `robots.txt` allows the pages and the sitemaps and disallows `/api/`.
- `schema.org` must never use `MedicalTherapy`, `drug.indication` lists of
  clues, or anything that says "treats". `Drug` lists only approved diseases
  as plain text. The safety line is in the page, not hidden in structured data.
- Rule 2 safeguard: snippets are cut by Google from the visible text, so clues
  must not be in the server's HTML at all, not just hidden. The clue block is
  filled by the browser and marked `data-nosnippet`.
- Found on 1 Dec: `moonlightclues.com` and `www.moonlightclues.com` answer
  with a 302 (temporary) redirect to `moonlight-1038733794937.asia-south1.run.app`.
  Google then treats the run.app address as the real one, which would split
  every page between two hosts. Before any page is published, the custom
  domain must serve the site itself (Cloudflare proxying to Cloud Run, or a
  Cloud Run domain mapping, whichever the region allows), and run.app must
  send a 301 to it or a canonical pointing at it. This is ticket P0.

## 7. The protein picture

### Licence and credit (read on 1 Dec)

| Source | Licence | Credit |
|--------|---------|--------|
| AlphaFold DB models | CC-BY 4.0: credit is a condition of the licence | "Structure predicted by AlphaFold. AlphaFold Data Copyright (2022) DeepMind Technologies Limited, CC-BY 4.0, from the AlphaFold Protein Structure Database (EMBL-EBI)." Cite: Bertoni D. et al., AlphaFold Protein Structure Database 2025, Nucleic Acids Research (2025). |
| PDB data (wwPDB, RCSB, PDBe) | CC0 1.0: credit is asked for, not required | "Structure <PDB id> from the Protein Data Bank (CC0), <the entry's publication>." For a PDBe image add "image from PDBe (Armstrong et al. 2020, NAR 48:D335)"; for an RCSB image, "Image from the RCSB PDB (RCSB.org) of PDB ID <id>." |
| Mol* (if we draw the image or show 3D) | MIT; pdbe-molstar is Apache-2.0 | Cite Sehnal et al. 2021, Mol* Viewer, NAR 49:W431-W437. |

Moonlight would credit even where it is only asked for, the way every card
shows its source.

### Storage size of one still image

- AlphaFold DB has no ready-made picture, only model files, so a picture
  would be drawn by us at build time (with Mol*).
- PDBe's ready-made 800x800 PNGs, five drug-bound entries measured: 164 to
  348 KB each.
- The same pictures as WebP, measured: 49 to 108 KB at 800 px, 37 to 72 KB at
  480 px (a phone-sized picture at 2x is 480 px wide on a 240 px slot).
- For 1,511 protein pages at about 50 KB each: about 75 MB. Better served from
  a Cloud Storage bucket behind Cloudflare than inside the container.

### "See it in 3D", loaded only on tap

- The page shows the still image with a button "See it in 3D". Nothing else
  loads until the tap.
- On tap, the page adds one `<script>` for the viewer and fetches one model
  file. The viewer (pdbe-molstar 3.12.0, measured): 6.1 MB, 1.76 MB gzipped,
  plus 17 KB of CSS. The model, measured as BinaryCIF from the RCSB model
  server: 32 KB (1t46) and 73 KB (2hyy) compressed. AlphaFold DB's model
  files could not be fetched from this session (the file host answered 403
  through the session's proxy), so their size is not measured.
- The viewer is served from Moonlight's own address (a pinned copy), because
  the page loads nothing from outside except Umami (16 Nov decision).
- A phone on slow 4G pays the 1.8 MB only if it taps. Lighthouse never sees it.

### How many proteins have an experimental structure bound to a medicine

| Of the 1,511 indexed protein pages | Count |
|-----------------------------------|------:|
| Have a Swiss-Prot accession | 1,508 |
| Have any experimental PDB structure | 1,285 |
| Have a PDB structure with one of their own shown medicines bound in it | 331 |

Most structures: ADORA2A (100 entries with one of its medicines), ESR1 (51),
EGFR (38), CA2 (31), FDPS (29). Method: ChEMBL -> PDB ligand codes from
UniChem (EBI), PDB entries per ligand from the PDBe API, chains -> UniProt
from SIFTS (PDB 47.26). A protein counts only when the same entry holds both
its chain and the ligand of a medicine shown as acting on it. This does not
check that the ligand sits in the protein's pocket; it only checks they are
in the same entry.

So: 331 pages could show "this medicine, bound to this protein" from an
experiment; 954 more have a structure without one of their medicines; about
223 would need AlphaFold's prediction or no picture.

## 8. Tests

Tests that pin today's addresses or titles, and what happens to each:

| Test file | What it pins | Change |
|-----------|--------------|--------|
| `test_address_back_3_27.py` | A search writes `?disease=<id>&tab=approved`; Back and Forward; `&order=az` | Re-pinned to `/disease/<slug>?tab=...`, and a new test that the old address redirects with tab and order kept. This follows a decision (the new scheme), so it needs Kashish's approval first |
| `test_page_title_3_29.py` | Browser `<title>` stays "Moonlight"; og:title is the disease name | Unchanged unless Q1 is yes. If yes, its title tests are re-pinned, and its privacy purpose moves to `test_umami.py` |
| `test_umami.py` | Umami receives `url == "/"` and `title == "Moonlight"` | Kept, plus new tests: on `/disease/...`, `/medicine/...`, `/protein/...` Umami receives only the type path and "Moonlight" |
| `test_approval_year_3_22.py`, `test_by_invitation_r6.py`, `test_card_words_3_10.py`, `test_caution_once.py`, `test_ctgov_only_t8.py`, `test_disease_heading_3_14.py`, `test_eu_register_line_3_41.py`, `test_focus_ctgov_only_3_42.py`, `test_gene_evidence.py` and about 25 more browser tests | They open `SITE + "/?disease=" + id` to reach a card | Keep working through the redirect. They should be moved to the new address in one ticket, but nothing they check changes |
| `test_api.py` (line 1335) | The page script reads `get("disease")` and `get("tab")` | Re-pinned when the script reads the path |
| `test_speed_pages.py`, `test_snapshot_page.py`, `test_print_page.py` | The page loads; print view | Run on the new address too |

New tests the build tickets bring: one per page type that the server HTML
holds no New clue name; that every published page has the safety line,
source and data version; that a noindex page says so in a header and a meta
tag; that the sitemap holds exactly the index set; that every salt and old
symbol redirects; that `addresses.json` never loses an entry; and fixture
files cut from the 26.09 bulk files (a few rows each), so tests stay off the
network as CLAUDE.md asks.

## 9. Build plan

In order. Each is one branch and one pull request. "Model" is the suggested
agent model.

| # | Ticket | What | Model |
|---|--------|------|-------|
| P0 | Custom domain serves the site | Remove the 302 to run.app; run.app 301s or canonicals to www.moonlightclues.com. Config only, with a check script | Sonnet |
| P1 | Kashish's answers | Q1 to Q5 written in DECISIONS.md | (Kashish) |
| P2 | Local copy of the release (3.39) | Download a release's bulk files, check them against the live API for 10 diseases (as in section 4), record the version | Opus |
| P3 | Bulk reader | Parquet -> the same records fetch.py makes, so engine.py runs unchanged; tests that a fixture disease gives the same tabs from both | Opus |
| P4 | `pages.sqlite` build step for disease pages | Every disease page's server facts (Approved, In trials), with all hand lists, and the index/noindex group | Opus |
| P5 | `addresses.json` and redirects | Slugs, hand-chosen tails for the 20 clashes, `?disease=` -> 301, salts and old symbols -> 308 | Sonnet |
| P6 | Server-drawn disease page | `/disease/<slug>` from `pages.sqlite`; New clues stay in the browser; title, description, canonical, robots; Lighthouse after vs. before | Opus |
| P7 | Sitemaps, robots.txt, structured data | Three sitemaps and the index; `MedicalWebPage`/`MedicalCondition` | Sonnet |
| P8 | Medicine page | Build-step rows per family; `/medicine/<slug>`; approvals with every correction per disease row; trials index by medicine; links to disease and protein pages; `Drug` | Opus |
| P9 | Protein page | `/protein/<SYMBOL>`; medicines that act on it with direction; linked diseases with scores; UniProt sentence; links out; `Protein` | Opus |
| P10 | Clues on medicine and protein pages | Browser-only clue block with the catch and safety line; tests that the server HTML has none | Opus |
| P11 | Protein picture (only if Q2 is yes) | Still images in a bucket with credit lines; "See it in 3D" on tap | Sonnet |
| P12 | Move old-address tests to the new addresses | Mechanical, with Kashish's approval of the decision behind it | Haiku |
| P13 | Release-day runbook | One script: new release -> P2 check -> build -> deploy; the counts of section 2 printed as a check | Sonnet |

D-P (design) runs alongside P4 to P10 and is not in this list.

## Lighthouse "before" (1 Dec 2026)

One disease page as it is today: `https://moonlightclues.com/?disease=MONDO_0015924`
(pulmonary arterial hypertension). Lighthouse 13.6.0, default mobile profile
(Moto G Power, slow 4G, 4x CPU slowdown), headless Chromium, three runs from
this session's network.

| Run | Performance | Accessibility | Best practices | SEO | FCP | LCP | TBT | CLS | Speed Index |
|-----|------------:|--------------:|---------------:|----:|----:|----:|----:|----:|------------:|
| 1 | 69 | 95 | 96 | 100 | 3.5 s | 3.5 s | 10 ms | 0.224 | 5.3 s |
| 2 | 70 | 95 | 96 | 100 | 3.5 s | 3.5 s | 10 ms | 0.224 | 5.2 s |
| 3 | 68 | 95 | 96 | 100 | 3.6 s | 3.6 s | 20 ms | 0.224 | 5.3 s |
| **Median** | **69** | **95** | **96** | **100** | **3.5 s** | **3.5 s** | **10 ms** | **0.224** | **5.3 s** |

What the report says:
- The 302 from moonlightclues.com to run.app costs about 0.5 s on its own
  (Lighthouse: "Avoid multiple page redirects", est. 1,000 ms).
- The page's HTML took 1.58 s to arrive ("Reduce initial server response
  time"), because the server asks Open Targets for og:title before answering.
- The largest thing painted is the home page's line "Type a disease name to
  begin...", not the disease. The disease's content arrives later from
  `/api/clues` (12.5 KB, done at about 4.0 s) and pushes things down: that is
  the layout shift of 0.224 (Google's "good" is under 0.1).
- SEO 100 only means the basic tags are present. Google sees "Moonlight" as
  the title and no disease content in the HTML.
- The whole page is 81 KB. Size is not the problem; waiting is.

What P0 and P6 should move: no redirect, HTML from a file in milliseconds,
the disease's facts in the first paint (LCP is the disease name), and no
layout shift from the swap.

## What this study did not verify

- Cloud Run prices: from memory, not checked against the pricing page today.
- AlphaFold DB model file sizes (the file host answered 403 from this session).
- Whether a Cloud Run domain mapping is offered in asia-south1.
- The counts do not model the R6 tracer rule, the eight hidden medicines,
  T7 matched medicines or broad groups (section 2, "how counted").
- The tie order of the top 25 proteins in the bulk copy.
- Ticket 3.39 itself: not found in the repo, its branches or pull requests.
- Live GraphQL field names for a `drug(chemblId)` medicine-page query were not
  checked; the plan reads the bulk files, whose field names were read from
  the files themselves.

## Appendix: how the numbers were made

- Files: `clinical_indication`, `clinical_report`, `clinical_target`,
  `drug_molecule`, `drug_mechanism_of_action`, `drug_warning`, `disease`,
  `target`, `association_overall_indirect`, all from
  `ftp.ebi.ac.uk/pub/databases/opentargets/platform/26.09/output/`, read with
  duckdb in a scratch folder (nothing added to the repo).
- Hand lists read from the repo at `e490222`: `approvals.json`,
  `left_out.json`, `salt_parents.json`, `approval_years.json`.
- Structures: UniChem `src1src3` (ChEMBL -> PDB ligand), PDBe API
  `/pdb/compound/in_pdb/<code>` (884 ligand codes, all answered), SIFTS
  `pdb_chain_uniprot.tsv` (dated 2026/11/22, PDB 47.26, UniProt 2026.04).
- Lighthouse 13.6.0 from npm, Chromium from this session, JSON reports kept
  in the session's scratch folder.
