# MAP1: what the direction map would hold if it were one file

**Job** MAP1 (v1), ordered by MAIN 17 for PRODUCT, 26 Dec 2026. Model: Grok 4.7.
**Kind** Read-only description and count. No change to the site, no pull request, nothing published.
**Base** `main` at `707ba395`; desk branch `claude/nifty-hamilton-wcwk4w`. Open Targets 26.12; live build
`8d469b0e59dd`, as the `build` field of the MCP answers listed in `MANIFEST.md` reports it.
**Rules kept** No lead, sealed idea or held clue is named. No ranking. No claim that any medicine is likelier
to work. No file for sale is produced; this is a description and a count.

---

## The one-paragraph answer

**There is no direction map.** Nothing in Moonlight stores, or has ever stored, a row that says *this disease
needs this protein turned up* or *down*. (Two build files, neither kept in git, do store a medicine's
direction on a gene for a disease — section 1 — but neither says what the disease needs.) The site says the
opposite out loud: every New clue carries the sentence
**"Nobody knows from our information if the disease needs this protein turned up or down."**
(`moonlight/explain.py:58-62`, and on the card `web/index.html:1043` as "The data does not say which direction
this disease needs."). What exists is two different things that are easy to mistake for a direction map, and a
third that would have to be built:

1. **A relative reading, worked out fresh on every page view.** `engine.one_way_proteins()` looks at the
   medicines already approved for that disease and asks: do they all push this protein the same way? If they
   do, the page can warn that a new clue pushes against them. That is an arrow painted on the road by the
   approved medicines — not a statement about what the disease needs. It is never written to a file.
2. **539 hand readings, stored as their consequence only.** `moonlight/left_out.json` holds 539
   medicine-and-disease pairs that Kashish and Shreshth read and took off the pages. The *reading* behind each
   one — which protein, which way, why — lives in ticket prose and pull-request bodies, never in a field. The
   file has no gene column and no direction column.
3. **The expert records Moonlight does not read.** Open Targets *does* carry `directionOnTarget`
   (loss or gain of function) and `directionOnTrait` (risk or protect), on eight types — the `Evidence`
   interface and seven concrete evidence types, among them Gene2Phenotype, Orphanet and EVA. Moonlight has
   never asked for them. One unmerged study measured the coverage: **5% of the (disease, protein) pairs it
   looked at had a human loss-of-function-plus-risk row.**

So the honest shape of the answer to "what would the file hold" is: *a file that does not yet exist, whose
rows would be derived, whose per-row confidence is mostly unknown, and 5% of which could be checked against
an expert record today.*

### A blocker MAIN 17 should know about before reading the counts

MAP1 says to build the counts from what **OTDIR1, OTDIR1B and CLUE14 to CLUE18 already produced**. Four of
those produced nothing this session can reach:

| Named in the ticket | Found in the repository? |
|---|---|
| OTDIR1 | **No.** 0 commits, 0 files, across all 432 branches (2,143 commits on HEAD, 2,280 across every ref). |
| OTDIR1B | **No.** Same. |
| GENCC1 | **No.** Same. The strings `GenCC` / `gencc` appear nowhere in the repository in any form. |
| PACK30 | **No.** Same. |
| study `DIR-RULE` of 22 Dec | **No.** Only the one-line reference to it at `DECISIONS.md:173`. |
| CLUE14 | **No.** No commit, no PR, no test, no DECISIONS line. No trace at all. |
| CLUE15 | Yes. PR 612, commit `e74ff843`, 31 rows. |
| CLUE16, CLUE17 | **Only as CLUE18's input.** No commit, no PR, no test of their own. Their 189 pairs exist as inline literals inside CLUE18's test; the CSV they came from (`sha256 4485687e…023388`, PR 614) is not in git. |
| CLUE18 | Yes. PR 614, commit `aafc583f`, 190 rows. |

Method: `git fetch --unshallow` plus every remote head, then `git log --all --grep` and `git grep` over all
432 refs. Commands are in `MANIFEST.md`.

**What this costs the report.** Points 1, 3 and 6 cannot be answered as a total. They are answered below as
(a) what the repository can prove, (b) what the one measured study found, and (c) exactly what is missing and
where it must come from. No number in this report is estimated or carried over from a source I could not open.

---

## 1. Rows: how many gene-and-disease pairs have a direction reading of ours

### Stored as data: zero

No file in the repository holds a (gene, disease, direction) row. Checked exhaustively:

- No hand list has both a protein field and a disease field. The 25 lists were field-dumped from the real
  `moonlight/*.json` files, not only from `fixtures/hand_lists_snapshot.json` — the snapshot stores each
  list's identity fields alone (`tests/hand_ids.py:54-75`), so an absent field there would prove nothing.
  `left_out`, `source_overrides`, `diagnostic`, `wider_labels`, `card_notes`, `narrower_hand`,
  `source_unlinks` and `label_lines` are medicine+disease; `broad_groups` and `trial_link_drops` are
  disease-keyed; **`protein_symbols` is the only protein-keyed list** (`ensembl_id`, `symbol`, `name`,
  `source`) and it has no disease field at all.
- `proteins.sqlite` has two gene+disease tables and neither has a direction column:
  `protein_disease(protein_id, disease_id, rank, wide)` and `protein_clue(protein_id, disease_id, medicines)`
  (`scripts/build_proteins.py:138-155`). Its one direction column is `protein_medicine.direction` — protein
  and **medicine**, not disease.
- `pages.sqlite` has no direction **column**, and the New clues tab, the opposite-way box and the wrong-way
  line are in `NEVER_KEYS`, so they never enter it (`scripts/build_pages.py:106`); of the New clues tab only
  the integer `clues_opposite` survives (`:128`). But its `facts` text column **does** carry a direction: the
  Approved, narrower, wider-group and being-studied card lists are in `FACT_KEYS` (`:102-105`), and each of
  their cards' `proteins[]` carries `"direction"` as `moonlight/api.py:1113` writes it. Only `points` is
  stripped. So pages.sqlite holds a (disease, medicine, gene, direction) row for the Approved and In-trials
  tabs — again the **medicine's** direction, and again in a build file that is not in git.
- Moonlight's Open Targets copy has no direction column either. Its one direction-bearing column is
  `moa.action_type` — the medicine's action (`scripts/build_ot_copy.py:588`).
- No `moonlight/*.json` holds one. All 81 were scanned for a key naming a protein, target, gene, symbol or
  Ensembl id alongside a disease key, or any direction key: three matched and all three are false positives
  (disease names used as keys in `expanded_access_pages.json`, the wording file `mcp_words.json`, and slugs
  in `moved_addresses.json`).

### Three build files that come close, and are the right place to put a direction column

Three build artefacts **do** store a (medicine, disease, gene, direction) row. None is kept in git, and in all
three the direction is still the **medicine's** action on the protein — but between them they are the nearest
thing Moonlight has to the file MAP1 describes, and they are where a disease-direction column would belong.

- **`pages.sqlite`'s `facts` column**, as just described: the Approved and In-trials cards with each card's
  proteins and their direction.

- **MED3's clue-links file**, written beside `pages.sqlite` when `build_pages.py` is run with
  `--clue-links`: one JSON line per disease, and for each main New clue on that page the medicine's id and
  *"the proteins of its path with their direction"*, plus `machine` and `piece_of_machine`
  (`scripts/build_pages.py:341-350`, `write_clue_links` at `:472`, wired into `build()` at `:503-554`). It is
  deliberately kept **out** of `pages.sqlite`, and it deliberately leaves out the opposite-way box rows
  (`if clue["id"] not in boxed`).
- **`medicines.sqlite`'s `clues` column** (`scripts/build_medicines.py:180`), described by its own docstring
  as *"the New clues link rows: each disease page that lists the medicine as a main New clue, with the
  proteins of that path and their direction"*, read from that same file; `"[]"` when the file was not built
  (`build_medicines.py:96-99`). Its `proteins` column holds each protein once with its direction over every
  action on it (`build_medicines.py:46-52`).

So the raw material for a one-file map is already assembled once per build, and two of the three are then
discarded. What is missing from all three is the **disease's** direction, the provenance and the
confidence — and the New clues grain, which only the clue-links file and `medicines.sqlite` hold.

### Population A — the relative reading (machine, derived per request)

`engine.one_way_proteins(approved, wrong)` → `{protein_id: "up" | "down"}`, `moonlight/engine.py:3688-3714`.
It reads the **main Approved list only**, drops medicines carrying the red warning, ignores a medicine that is
mixed or unknown on the protein, and leaves out any protein the approved medicines push both ways. It is
computed at `moonlight/api.py:3759` and thrown away; no answer key ever holds it.

**Its size on 26.12 is not measurable in this session.** It needs `pages.sqlite`, `medicines.sqlite` and
`proteins.sqlite`, which are build files not kept in git, and rebuilding them needs the Open Targets release
download. The one measurement that exists:

| Measured | Value | Where |
|---|---|---|
| One-way (disease, protein) rows | **450** | `fixtures/probe_p4/analysis.json`, branch `origin/probe-direction`, commit `d4007566` |
| …over distinct diseases | 46 | same |
| …over distinct protein symbols | 317 | same |
| …direction split | up 88, down 362 | same |
| Both-ways (disease, protein) rows | 8, over 6 diseases and 6 proteins | `both_ways_proteins.csv` |
| Disease pages the study covered | 50 (23 common, 7 cancer, 20 rare) | `REPORT.md` |
| Diseases with at least one one-way protein | 46 of 50 | same |
| Diseases with no up-or-down path at all | 4 of 50 | same |

Three cautions on reusing 450:

- It is **Open Targets 26.09**, read 18 Nov 2026, against Moonlight commit `1f0f639`. The site runs 26.12.
- The study **re-implemented the rule** in its own `analyse.py:207-230` rather than calling
  `engine.one_way_proteins()`, which did not exist yet (its first commit, `da8d6aa6`, ticket 3.7, is dated the
  day after the run). It applies no red-warning filter, which the shipped function does.
- **223 of the 450 rest on a single approved medicine.** "Every approved medicine agrees" is trivially true
  when there is one. The histogram of medicines behind a row is
  1 → 223, 2 → 101, 3 → 52, 4 → 19, 5 → 13, 6 → 8, 7 → 7, 8 → 2, 9 → 10, 10 → 2, 11 → 2, 14 → 1, 15 → 1,
  16 → 5, 21 → 2, 27 → 1, 30 → 1 (450 in all).

The 450 rows also carry **no ids** — their keys are `approved, counts, direction, disease, target`, names only.

### Population B — the hand readings (people, stored as pairs)

`moonlight/left_out.json`, measured on HEAD today:

| | Count |
|---|---|
| Rows (all distinct medicine-and-disease pairs) | **539** |
| Distinct medicine ids | **298** |
| Distinct disease ids | **130** |
| Rows carrying a `source` | 478 |
| Rows with no `source` field | 61 (all of them predate CLUE1) |
| Disease ids with a public page address | 130 of 130 |
| Page addresses in the site | 20,902 — 15,850 MONDO, 2,304 HP, 1,603 EFO, 573 Orphanet, 470 GO, 102 others. Not all are diseases: the HP ids are symptom terms, the GO ids body processes |
| Rows carrying a gene | **0** |
| Rows carrying a direction | **0** |
| Rows carrying a C-number | **0** |

Attributed ticket by ticket, by diffing the file at every one of the 24 commits that touch it:

| Ticket | Rows | Diseases | Medicines | Dated |
|---|---|---|---|---|
| Ticket 2.18 | 4 | — | — | 2026-11-19 |
| Ticket 2.20 | 33 | — | — | 2026-11-22 |
| Ticket 2.43 (R1–R6) | 16 | — | — | 2026-11-24 |
| Ticket 2.54 | 6 | — | — | 2026-11-25 |
| Ticket 3.54 | 2 | — | — | 2026-12-01 |
| TRIALGAP2 | 3 | — | — | 2026-12-10 |
| **before CLUE1, total** | **64** | 11 | 63 | |
| CLUE1 | 9 | 6 | 9 | 2026-12-22 |
| CLUE2 | 50 | 13 | 49 | 2026-12-22 |
| CLUE3 | 14 | 2 | 14 | 2026-12-22 |
| CLUE4 | 14 | 1 | 14 | 2026-12-22 |
| CLUE5 | 43 | 5 | 34 | 2026-12-23 |
| CLUE6 | 16 | 10 | 13 | 2026-12-23 |
| CLUE7 | 10 | 6 | 9 | 2026-12-23 |
| CLUE8 | 23 | 7 | 10 | 2026-12-24 |
| CLUE9 | 21 | 2 | 21 | 2026-12-24 |
| CLUE10 | 22 | 6 | 21 | 2026-12-24 |
| CLUE11 | 1 | 1 | 1 | 2026-12-24 |
| CLUE12B | 6 | 1 | 6 | 2026-12-24 |
| CLUE13 | 25 | 4 | 9 | 2026-12-25 |
| CLUE15 | 31 | 6 | 14 | 2026-12-25 |
| CLUE18 | 190 | 66 | 65 | 2026-12-25 |
| **CLUE1–CLUE18, total** | **475** | **122** | **243** | |

There is no CLUE12 (plain) and no CLUE14 row.

### Can population B be turned into gene-and-disease rows?

Partly, and only by reading prose. The genes are stated per ticket, never per row:

| Ticket | Genes stated, and where |
|---|---|
| CLUE3 | KCNJ11 and ABCC8 (one channel), two diseases, opposite ways — test docstring |
| CLUE4 | INSR — test docstring |
| CLUE5 | CACNA1S, TPO, AR, the PTH/PTHrP pathway — test docstring |
| CLUE6 | VWF, fibrinogen, plasmin, the beta-2 integrins, factor VIII — test docstring, per group |
| CLUE7 | the calcium-sensing pathway, the V2 receptor, osteoclast resorption, GH receptor and IGF1R — test docstring |
| CLUE8 | F10, ITGA2B/ITGB3, FGA, the tyrosine and tryptophan hydroxylases — test docstring |
| CLUE9 | SCN5A, BTK — test docstring |
| CLUE10 | F2, F5, F8, F10, VWF, ITGA2B, ITGB3, ACVR1, the calcium channel of SCA6 — test docstring |
| CLUE11 | SLC6A1 — test docstring, with Gene2Phenotype G2P00319 "loss of function, confidence definitive" |
| CLUE12B | AR — test docstring |
| CLUE13 | KCNJ11 with ABCC8, TSHR — test docstring |
| CLUE15 | ATP1A3 (15 rows), TSHR (1), JAK3 (15) — PR 612 body, with counts |
| CLUE18 | 16 protein families with counts — PR 614 body: FGFR2 64, CSF3R 21, MPL 20, KEAP1 18, CHRNA1;CHRNB1;CHRND;CHRNE 11, AR 10, PDGFRA 10, NFE2L2 9, FGFR1 8, HDAC8 4, EPHA2 3, KCNC1 3, KCNJ11 3, PSMB8 3, TACR3 2, JAK3 1 (190 in all) |
| CLUE1 | none stated |
| **CLUE2** | **none stated per row.** Its docstring says "Gene2Phenotype or Orphanet states each disease is a loss of function in the named protein", and `DECISIONS.md:173` says that for **47 of the 50** rows. The named proteins are in study `DIR-RULE`, which is not in the repository. |

And the corpus's own rule says the judgement is deliberately *not* gene-level:

> "A pair is wrong-way when the medicine's action is wrong for the disease as named, **whichever gene causes
> it**." — `tests/test_zz_clue7_left_out.py:4`

So a gene column over all 539 rows cannot be filled from this repository. Counted by ticket,
**416 of the 539 rows have a gene or a gene family on record somewhere in prose**: CLUE18's 190 (PR 614,
with per-family counts), CLUE15's 31 (PR 612, with per-arm counts) and CLUE3–CLUE13's 195 (test docstrings).
**123 do not**: CLUE2's 50 (the named protein is in `DIR-RULE`), CLUE1's 9, and the 64 pre-CLUE rows.

**How many distinct genes.** The union of every gene symbol those tickets name is **at least 38**: ABCC8,
ACVR1, AR, ATP1A3, BTK, CACNA1S, CHRNA1, CHRNB1, CHRND, CHRNE, CSF3R, EPHA2, F2, F5, F8, F10, FGA, FGFR1,
FGFR2, HDAC8, IGF1R, INSR, ITGA2B, ITGB3, JAK3, KCNC1, KCNJ11, KEAP1, MPL, NFE2L2, PDGFRA, PSMB8, SCN5A,
SLC6A1, TACR3, TPO, TSHR, VWF. That is a **hand-read union of prose, not a computed field**, and it is a
floor: CLUE6, CLUE7, CLUE8 and CLUE10 also name proteins without a symbol ("the beta-2 integrins", "the
calcium-sensing pathway", "the tyrosine and tryptophan hydroxylases", "the lack of normal calcium channels"),
which are not counted here, and CLUE2's 50 rows add an unknown number more.

---

## 2. Each row's fields as they exist today

A row of the hypothetical one-file map, field by field, with the module that would supply it.

| Field | Value today | Supplied by | Exists? |
|---|---|---|---|
| `disease_id` | e.g. `MONDO_0010602` | the Open Targets copy | yes |
| `disease_name` | "Hemophilia A" | same | yes |
| `gene_id` | Ensembl, e.g. `ENSG00000185010` (F8) | `records.Target.id`, `moonlight/records.py:97` | yes |
| `gene_symbol` | "F8" | `records.Target.symbol` | yes |
| `gene_name` | the full protein name | `records.Target.name` | yes |
| **`reading`** | **`up` or `down` — and nothing else.** There is no `cannot tell` value: a protein the approved medicines push both ways, or where none is up or down, is simply **absent from the answer** | `engine.one_way_proteins`, `moonlight/engine.py:3688-3714` | derived per request, never stored |
| `reading_means` | *"every medicine already approved for this disease pushes this protein the same way"* — **not** "the disease needs it that way" | the function's own docstring, `engine.py:3691-3702` | yes |
| `link_score` | 0 to 1, how strongly the gene is linked to the disease | `records.Target.score` | yes |
| `evidence_kinds` | at most 3 of: inherited gene changes, gene changes found in tumours, studies in animals, a body process the gene is part of, how active the gene is in the disease, found together in research papers | `engine.evidence_ids` and `evidence_line`, `engine.py:914-941`; the words in `EVIDENCE_NAMES`, `engine.py:429-436`; `EVIDENCE_CUTOFF` 0.5 and `EVIDENCE_MOST` 3 at `engine.py:418-419` | yes, and already public |
| `behind_it` | the approved medicines that produced the reading, with their action words | `ApprovedMedicine.clue.paths`, `engine.py:651-700`; `Path.action_types`, `records.py:184-205` | yes |
| **`where_the_reading_came_from`** | — | — | **no field anywhere** |
| **`confidence`** | — | — | **no field anywhere** |
| **`evidence_it_cites`** | — | — | **no field anywhere** |
| **`cannot_tell` row** | — | — | **no such row** |

**How big "cannot tell" would be, if it had a row.** At the medicine-and-protein grain, `probe_p4` measured
all 6,992 pairs it saw: **down 4,661, up 1,636, unknown 694, mixed 1** — so about **1 in 10 pairs cannot be
read at all** from the action word, before any question about the disease. Of the 3,752 pairs that reached a
card: down 2,331, up 1,161, unknown 260. The 695 mixed-or-unknown pairs are listed with their action words in
`mixed_unknown_pairs.csv` on the same branch.

### How a direction is decided, exactly

`records.direction_from_action_types` (`moonlight/records.py:65-80`) maps Open Targets' `actionType` word:

- **down** (exactly three words): `INHIBITOR`, `ANTAGONIST`, `BLOCKER` — `records.py:29`
- **up** (exactly five): `AGONIST`, `OPENER`, `ACTIVATOR`, `POSITIVE MODULATOR`, `POSITIVE ALLOSTERIC MODULATOR` — `records.py:30-32`
- both lists hit → `mixed`; neither → `unknown`. A word on neither list is never guessed at.
- `BINDING AGENT` is on neither list **on purpose**: "Sticking to a protein does not say which way it turns"
  (`records.py:33-35`).
- Matching is on the **whole word**, so `INVERSE AGONIST`, `PARTIAL AGONIST`, `ALLOSTERIC ANTAGONIST`,
  `ANTISENSE INHIBITOR`, `RNAI INHIBITOR`, `NEGATIVE ALLOSTERIC MODULATOR` and `NEGATIVE MODULATOR` all come
  out `unknown` (measured in `fixtures/probe_p4/REPORT_NOTES.md`; 20 of 28 action words seen were unmapped).
- `Path.direction` is a read-only property, so a stored direction can never disagree with the action words
  (`records.py:202-205`).

### The ten real rows

All ten are pairs whose disease page is public. Columns are the row as it would stand; the **reading** column
quotes the ticket or the function, it is not my own reading. Rows 1 and 2 are the machine's relative reading;
rows 3 to 10 are hand readings.

| # | Gene | Disease (id) | Reading | Where the reading came from | What it cites |
|---|---|---|---|---|---|
| 1 | PLG | Hemophilia A (`MONDO_0010602`) | `down` — every approved medicine **with a path on PLG** turns it down. `one_way_proteins` ignores every approved medicine that has no path on the protein (`engine.py:3705-3709`), so the page's 21 approved medicines are not all behind this: at 26.09 the reading rested on **one**, tranexamic acid (`analysis.json`: `{"disease": "hemophilia A", "target": "PLG", "direction": "down", "approved": ["TRANEXAMIC ACID"]}`) | `engine.one_way_proteins`, worked out per request | That one medicine's Open Targets action word, `INHIBITOR`. **Verified live 26 Dec 2026** via `moonlight_get_disease`: three New clues (anistreplase, defibrotide, streptokinase, all PLG `up`) carry "Opposite way to the approved medicines for this disease."; `new_clues_opposite_way: 3`. The 26.09 study counted 4 opposite clues on the same pair |
| 2 | SCN1A | Dravet syndrome (`MONDO_0100135`) | **the only kind of row that could ever be group (a):** the database records loss-of-function-plus-risk rows for SCN1A on this disease, and 41 New clues on the page turn SCN1A down. There is no relative reading here — `one_way_proteins` has never been measured on this page | `WRONG_WAY_CLUES.md` Rule A (26.09, unmerged) | Open Targets `eva` and `gene2phenotype` evidence rows with `directionOnTarget = LoF` and `directionOnTrait = risk` |
| 3 | SLC6A1 | Epilepsy with myoclonic atonic seizures (`MONDO_0014633`) | "Gene2Phenotype G2P00319 records SLC6A1 with this disease, loss of function, confidence definitive. Tiagabine's label says it blocks GABA uptake, which raises GABA signalling at SLC6A1." | CLUE11, hand, MAIN 17, 24 Dec 2026 | `https://www.ebi.ac.uk/gene2phenotype/lgd/G2P00319` (the row's own `source`, `left_out.json:288`) |
| 4 | AR | Complete androgen insensitivity syndrome (`MONDO_0021023`) | "complete androgen insensitivity syndrome occurs when the body does not respond to androgens at all. Each of these six medicines reaches this page through AR alone, turns AR down" | CLUE12B, hand, 24 Dec 2026 | MedlinePlus Genetics, androgen-insensitivity-syndrome (on all 6 rows) |
| 5 | KCNJ11 + ABCC8 (one channel) | Congenital isolated hyperinsulinism (`MONDO_0019010`) | "Where it is lost…, the eleven that close it and raise insulin [push the wrong way]" | CLUE3, hand, 22 Dec 2026 | PMC3659902, 11 rows; NBK1447 for the sibling page |
| 6 | KCNJ11 + ABCC8 (same channel, **other way**) | Permanent neonatal diabetes (`MONDO_0100164`) | "Where it is stuck open…, the three medicines that open it push the wrong way" | CLUE3, hand, 22 Dec 2026 | NBK1447, 3 rows |
| 7 | INSR | Congenital isolated hyperinsulinism (`MONDO_0019010`) | "MONDO_0019010 is too much insulin, and the fourteen reach it as New clues through INSR." The same fourteen stay shown on permanent neonatal diabetes, where insulin is the treatment | CLUE4, hand, 22 Dec 2026 | PMC3659902, 14 rows |
| 8 | SCN5A | Brugada syndrome (`MONDO_0015263`) | "MedlinePlus Genetics says SCN5A mutations reduce the flow of sodium ions into cells"; thirteen SCN5A-down clues left out | CLUE9, hand, 24 Dec 2026 | MedlinePlus Genetics, plus BrugadaDrugs.org's avoid list or the medicine's own label, per row |
| 9 | BTK | Bruton-type agammaglobulinemia (`MONDO_0010421`) | "the absence of functional BTK protein blocks B cell development"; eight BTK-down clues left out | CLUE9, hand, 24 Dec 2026 | MedlinePlus Genetics (all 8 rows) |
| 10 | ATP1A3 | Optic atrophy (`MONDO_0003608`), optic nerve disorder (`MONDO_0002135`), syndromic genetic deafness (`Orphanet_90642`) | "Five cardiac glycosides that inhibit ATP1A3" left out on these three pages; digoxin stays shown on alternating hemiplegia `MONDO_0016241` | CLUE15, hand, 25 Dec 2026 | PubMed 30409907 — the same link on all 15 ATP1A3 rows, and nothing else. (CLUE15's DailyMed, EMA, JAPIC and Gene2Phenotype links belong to its other 16 rows, the JAK3 and TSHR arms) |

Rows 5 and 6 are the pair worth showing anyone who asks what the file is for: **the same channel, the same two
genes, opposite readings on two diseases.** No single-direction-per-gene file could hold both.

---

## 3. How sure: the four groups

MAP1 asks for a split into (a) agrees with an expert record in Open Targets, (b) disagrees with one, (c) only
our reading exists, (d) checked by hand in CLUE14–CLUE18.

**The split cannot be computed, and not for want of trying.** The reason is structural, not clerical:

> **Moonlight has never asked Open Targets for a direction record.** The fields exist upstream. They are
> `directionOnTarget` ("Gain or loss of function effect of the evidence on the target") and `directionOnTrait`
> ("Predicted direction of effect on the trait"), and they sit on **eight types each** — the `Evidence`
> interface plus seven concrete evidence types, among them `EvidenceGene2Phenotype`, `EvidenceOrphanet`,
> `EvidenceEva` and `EvidenceImpc`. Moonlight sends Open Targets
> **ten GraphQL queries** and reads **nine release datasets**, and **not one of them touches the `Evidence`
> type or any direction field** (`moonlight/fetch.py:119-138, 307-407, 451-462, 767-770, 1905-1912`;
> `scripts/build_ot_copy.py:63-73`). The level Moonlight does read, the association level, "holds only
> `score`, `datasourceScores`, `datatypeScores` and `novelty`: **no direction at all**"
> (`WRONG_WAY_CLUES.md:77`).

So on the data as Moonlight holds it, **every row would fall in group (c)**, and groups (a) and (b) are empty
— not uncounted, but uncountable. Please do not read them as countable-but-not-yet-counted.

### What the one measured study found

`WRONG_WAY_CLUES.md` (ticket 3.52, 302 lines, commit `4ecb731f`, branch
`origin/claude/ticket-3-52-wrong-way-clues-q41obo`, **not merged**, Open Targets 26.09, read live 1 Dec 2026)
is the only place anyone has measured how often an expert record exists at all. Over the **459 distinct
(disease, protein) pairs** where some New clue on 50 sampled pages turns the protein down:

| Pairs that have… | Number | Share |
|---|---|---|
| any evidence row from a non-text-mining source | 211 | 46% |
| a row from a human genetics or somatic source | 72 | 16% |
| **a human row with `directionOnTarget` filled** | **41** | **9%** |
| **a human row that is loss-of-function + risk** | **23** | **5%** |
| a human row that is gain-of-function | 9 | 2% |
| a human row that says "protect" | 0 | 0% |
| a mouse `impc` row (loss of function + risk) | 67 | 15% |

Read as the four groups, for that sample and that release: **(a) at most 41 of 459 (9%) could be compared at
all; (b) 0 disagreements were found, because 0 pairs had a human "protect" row; (c) 418 of 459 (91%); (d) 0.**

The study's own warning, which must travel with any packaged file:

> "**Careful, a trap.** The source `clinical_precedence` (the drug evidence) also fills `directionOnTarget`
> (LoF 26,809 and GoF 10,225 of 37,963 rows) and always says `protect`. That is what existing **medicines**
> do, not what genetics says the disease needs. It must not be used for this check."
> — `WRONG_WAY_CLUES.md:79`

A file that counted `clinical_precedence` as an expert record would be circular: it would be checking
Moonlight's reading of the medicines against Open Targets' reading of the same medicines.

The study also measured what a rule built on the real records would flag, on 50 pages, 3,287 New clues:

| Rule | Flagged clues | Pages |
|---|---|---|
| A — human loss-of-function + risk, same disease (strict) | **106** (3.2% of all; 5.5% of those with a down protein) | 15 of 50 |
| A, stricter: 2+ rows or 2+ sources | 81 | — |
| B — A plus mouse knock-out | 663 | 33 of 50 |
| C — A plus rows recorded against child diseases | 210 | 21 of 50 |

Two pages hold 70 of the 106 (Dravet syndrome 41, epilepsy 29). The study's own verdict on its own rule:
"some flags will be noise."

**The study's rows were never committed** (`WRONG_WAY_CLUES.md:301`), so none of this can be re-derived here;
its reproduction query is at lines 285-299.

### Group (d), the hand checks: zero gene-and-disease rows

Every hand check so far is a **medicine**-and-disease judgement. No hand list carries a protein field beside a
disease field, so group (d) is **0 gene-and-disease rows**.

Read at the grain the work was actually done at, and taking MAP1's "CLUE14 to CLUE18" literally: **221
medicine-and-disease rows over 71 distinct diseases and 78 distinct medicines** — CLUE15's 31 (6 diseases)
plus CLUE18's 190 (66 diseases), overlapping on melanoma susceptibility 2 `MONDO_0007964`. CLUE14, CLUE16 and
CLUE17 contribute no row of their own. Across all of CLUE1–CLUE18 it is **475 rows, 122 diseases, 243
medicines**. Of the 539 rows, only **9** cite an expert gene-disease
registry at all: 6 OMIM, 2 Gene2Phenotype, 1 Orphanet.

### What it would take to fill (a) and (b)

One addition: ask Open Targets the `Evidence` question. The query is already written out, tested against the
live API, and quoted at `WRONG_WAY_CLUES.md:285-299`. It would need a ticket, Shreshth's written yes under the
V2.0 freeze, and a decision on the `clinical_precedence` exclusion. Nothing about it is speculative.

---

## 4. Group (c): every hand check, with outcome counts

Group (c) is, as section 3 shows, all of it. The hand checks of rows in that group are CLUE1 to CLUE18.

**The outcome triple MAP1 asks for does not exist.** The corpus records exactly two outcomes — **wrong way**
(a row is added and the card comes off) and **left shown** (no row). It records **no "right way" verdict
anywhere**, and **no "cannot tell" row anywhere**. CLUE18's own words:

> "No cannot-tell row and no held lead is added." — PR 614, and `tests/test_zz_clue18_left_out.py:8-9`

Where both numbers are on record, read against added:

| Ticket | Pairs read | Added (wrong way) | Left shown | Where |
|---|---|---|---|---|
| CLUE5 | 44 (6 groups) | 43 | 1 (group E, afamelanotide on oculocutaneous albinism `MONDO_0018910` — "PMC1180688 does not say what was claimed") | PR 593, test docstring |
| CLUE6 | 56 | 16 | 40 | PR 596 ("40 of the 56 input pairs were not added") |
| CLUE7 | 10 | 10 | 0 | PR 597 ("All ten pairs were added") |
| CLUE9, Brugada arm | 45 | 13 | 32 | PR 599, named one by one |
| CLUE9, BTK arm | 8 | 8 | 0 | PR 599 |
| **Totals where both are stated** | **163** | **90** | **73** | |

Outcome counts for those 163, in MAP1's words: **right way 0, wrong way 90, cannot tell 0**, plus **73 left
shown** — which is not "right way". The tickets are explicit that leaving a card shown means the check did not
establish wrong-way, not that the direction was confirmed right. CLUE7 exists precisely because CLUE6's rule
"was too narrow" and ten of its 40 left-shown pairs turned out to be wrong-way on a second reading (PR 597).

For the other ten tickets (CLUE1–4, 8, 10–13, 15, 18) the PR bodies give pairs **added** and a prose list of
what was left shown, but no count of pairs read. Two of them pin the **page's** New clue count before and
after instead: CLUE4's test records "The count there goes 21 to 7" on `MONDO_0019010`
(`tests/test_zz_clue4_insulin.py:19-20`), and CLUE1's docstring records 10 → 9 and 26 → 25. Those say how
many cards were on the page; they are not a count of candidate pairs read, because the cards left behind were
a different mechanism, not candidates that were read and cleared. A corpus-wide read-versus-added ratio therefore cannot be
computed. The pairs CLUE16 and CLUE17 read before narrowing to 189 cannot be established: their CSV is not in
git.

**One thing the corpus does prove about quality.** Every CLUE pull request from CLUE5 onwards records a
before-and-after against the live site: CLUE15 states that "all 31 pairs were New clues on the rendered
disease pages and in `/api/clues`" on live `main` `a827e02e`, and CLUE18 the same for all 190 on live `main`
`c64a23d0`, fingerprint `babefd06f76b`. So every added row was a card a reader could actually see, and no
other New clue was lost. That is a real, checked property — but it is a property of the *removal*, not a
measure of whether the *direction reading* was right.

---

## 5. How much of the file is already public

| Part of a row | Public? | Where, exactly |
|---|---|---|
| The 539 medicine-and-disease wrong-way pairs, with date and source link | **Yes, in full** | `moonlight/left_out.json` ships in the MIT-licensed repository (`LICENSE:1-3`, `README.md:5`, `CITATION.cff:14`) |
| 61 of those rows, written out one by one with the ChEMBL id, the disease name and MONDO id, and the row's place in the file (`left_out#49`) | **Yes** | `docs/OT1_26_12_diff.md`, tracked on HEAD. The medicine-name column is a placeholder repeating the id on 57 of the 61 (`Chembl4650356 (CHEMBL4650356)`); only 4 give a real name. The ids, which is what identifies the pair, are all there |
| Per-ticket counts, disease names, gene names, sources, and the read-versus-added numbers | **Yes** | 15 merged CLUE pull requests (#587, 589, 590, 591, 593, 596–600, 603, 604, 606, 612, 614) and 24 commit messages |
| The CLUE2 method and its "47 of 50" figure | **Yes, as prose** | `DECISIONS.md:173` |
| A per-protein direction on a card | **Yes** | `.json` routes and MCP answers: `proteins[].symbol` + `proteins[].direction`, `moonlight/data_json.py:375-376, 473, 487, 549, 644, 697, 710`. **It is the medicine's direction**, and the page says so: `web/index.html` badge titles read "The medicine turns this protein up" |
| The relative reading, as a consequence | **Yes, indirectly** | `engine.OPPOSITE_LINE` "Opposite way to the approved medicines for this disease." rides in each row's `grey` array; `new_clues_opposite_way` is the count. A reader who collects every page's opposite-way rows can reconstruct which proteins are one-way and which way |
| 450 one-way (disease, protein) rows, 8 both-ways rows, 573 opposite-card rows, 477 doctor-review rows, **695 mixed-or-unknown pair rows** and 28 action-word rows | **Yes, if the GitHub repository is public** | branch `origin/probe-direction`, commit `d4007566`, `fixtures/probe_p4/` — pushed, not merged. 26.09, 50 diseases. The one-way rows carry names only, but `opposite_cards` (573) carries `disease_id`, `target_id` **and** `medicine_id`, and `both_ways_proteins` (8) carries `disease_id` and `target_id`, so a third of the material is already id-keyed |
| The 459-pair coverage measurement and the Rule A/B/C counts | **Yes, same** | branch `origin/claude/ticket-3-52-wrong-way-clues-q41obo`, `WRONG_WAY_CLUES.md` — pushed, not merged |
| **Which gene a wrong-way row goes through** | Partly | In the PR bodies for CLUE13, CLUE15 and CLUE18 with counts, and in test docstrings for CLUE3–CLUE12B. Not for CLUE2's 50 and not for the 64 pre-CLUE rows |
| **A wrong-way row on the /corrections page** | **No** | left_out has no C-number: 0 of 539 rows carry an `id`. It is absent from `correction_ids.HAND_LISTS` (`correction_ids.py:22-34`) and `corrections_page.LISTS` (`corrections_page.py:59-61`). **Verified live 26 Dec 2026**: `moonlight_list_corrections` for `MONDO_0021023` answers `rows_total: 0` and "No hand change names MONDO_0021023", although CLUE12B took six AR clues off that page |
| **The per-page wrong-way count** | Yes, on the page only | `engine.wrong_way_line` (`engine.py:3678-3685`): "N medicines left out because they push the wrong way for this disease." It names no medicine and no protein. It is in `/api/clues` (`api.py:3852-3855`) and drawn by `web/index.html:1868, 2992`, but **not** in `data_json.py` (0 occurrences), so **not** in the `.json` routes, **not** in the MCP answers and **not** in the Zenodo dataset |
| **The relative reading as a row** | **No** | never serialised, never stored |
| **"The disease needs this protein up / down"** | **No — the opposite is published** | `explain.ENDING` travels in every public `.json` and MCP clue row as the row's `ending`: "Nobody knows from our information if the disease needs this protein turned up or down." Verified live on both pages I checked, including the three PLG opposite-way rows, which carry it **as well as** the opposite-way line |

**The practical read.** A patient researcher with the public repository, the public pull requests, the two
pushed study branches and the `.json` routes can already rebuild: all 539 pairs with their sources, the gene
for most CLUE13/15/18 rows, a 50-disease snapshot of the relative reading on 26.09, and the full coverage
measurement. What they cannot get is a current, complete, gene-keyed direction reading over all 20,902 page
addresses — because nobody has one.

---

## 6. Held material

**This repository holds no list of sealed ideas and no list of held clues, so the overlap cannot be counted.**

- `PACK30` appears in 0 files and 0 commit messages across all 432 refs (2,143 commits on HEAD, 2,280 across
  every ref), and a pickaxe search of the whole history finds it in no diff either.
- "sealed" appears only as the name of a pytest fixture that blocks the network
  (`tests/test_old_search_old1.py:57`) — unrelated.
- "held lead" appears exactly once, and only in the negative: **"No cannot-tell row and no held lead is
  added."** (`tests/test_zz_clue18_left_out.py:8-9`, and PR 614). That is the repository's only evidence that
  held leads are a thing MAIN 17 tracks, and it says this ticket added none.
- `DECISIONS.md` and `GOVERNANCE.md` carry no rule about unpublished or held leads.

So the answer to "how many rows touch the 47 sealed ideas or the PACK30 held clues" is: **not computable
here.** To compute it, PRODUCT needs to supply the two lists as ids; a count against `left_out.json` and
against a rebuilt relative reading is then a few minutes' work, and no lead would need to be named to produce
it.

**One coincidence, flagged and not resolved.** MAP1 says "the 47 sealed ideas". `DECISIONS.md:173` says of
CLUE2: "For **47**, Gene2Phenotype or Orphanet states the disease is a loss of function in a protein". Nothing
in the repository links the two 47s. Treat it as unexplained, not as a match — if MAIN 17 meant CLUE2's 47,
the answer to point 6 changes completely and should be re-asked.

---

## 7. Sources each row draws on, and each licence line

### The machine part of a row

Traced through the code: the `actionType` word comes from the Open Targets release dataset
`output/drug_mechanism_of_action` (`scripts/build_ot_copy.py:70`, fetched from `ftp.ebi.ac.uk`, line 59) or
the same field over GraphQL (`moonlight/fetch.py:360`). The medicine-target link, the target-disease score,
the disease id and name, and the protein symbol and name all come from the same copy. **So the whole derived
reading sits under one licence line: Open Targets' CC0.**

Licence lines exactly as the Sources part states them. `README.md:48-56` and the guide's `SOURCES` tuple
(`moonlight/guide_page.py:138-154`) are word for word identical; the live `/guide` renders four more rows
because `DESCRIPTION_CREDITS_ENABLED` and `SCIENTIST_VIEW_ENABLED` are on.

| Source | What a direction row uses it for | Licence line, verbatim |
|---|---|---|
| **Open Targets** | the disease, the gene, the link score, the action word, the evidence kinds — **everything in the derived reading** | "Diseases, medicines, proteins, links. CC0 1.0." |
| **HGNC** | the protein symbol and name | "Protein symbols and names. CC0 1.0." |
| **ChEMBL** | the medicine id on every row | "Molecule structures for drawings. Drawn by Moonlight from ChEMBL data (CC BY-SA 3.0)." |
| **UniProt** | what the protein does, shown beside a row | "What each protein does. Written by UniProt, read through Open Targets. CC BY 4.0." |
| **ClinicalTrials.gov** | the trial links on 3 rows | "Trials and recruiting status. Terms: [ClinicalTrials.gov terms and conditions](https://clinicaltrials.gov/about-site/terms-conditions)." |
| **FDA** | 159 hand-read rows (157 DailyMed, 2 Drugs@FDA) | "Approvals and boxed warnings, United States. openFDA: CC0 1.0. Labels read on DailyMed. Source: National Library of Medicine." |
| **EMA** | 2 hand-read rows | "Approvals, European Union. Source: European Medicines Agency." |
| **PMDA** | **no direction row's evidence**: `grep -c pmda moonlight/left_out.json` is 0, so no hand row cites pmda.go.jp. It is on the row's page, for the medicine's approvals | "Approvals, Japan. Public Data License 1.0. Source: Pharmaceuticals and Medical Devices Agency (PMDA) website, linked on each card." |
| **Orphanet** (guide only) | 1 hand-read row, and CLUE2's method | "Description by Orphanet, a rare-disease database. © INSERM 1999. CC BY 4.0. http://www.orpha.net." |
| **NCI Thesaurus** (guide only) | 16 hand-read rows cite `api-evsrest.nci.nih.gov` | "Description by the NCI Thesaurus. CC BY 4.0. National Cancer Institute." |
| **UniProt** (scientist row, live guide only) | not used by a direction row | "CC BY 4.0." |
| **Protein Data Bank** (live guide only) | not used by a direction row | "CC0 1.0." |
| **AlphaFold** | not used by a direction row | "Predicted protein shapes. Shape from AlphaFold DB, EMBL-EBI. CC BY 4.0. Picture drawn by Moonlight." |

`moonlight/SOURCES.md` is **not** a licence document: it covers `approval_years.json`, `trials.sqlite`, the
hand-list id sequence and `names.json`, and states no data licence.

### Three licence problems a paid file would have to answer

**(1) 247 of the 539 hand rows cite a source with no licence line anywhere in Moonlight.** The full split:

| The row's evidence link | Rows | Licence line |
|---|---|---|
| DailyMed 157, Drugs@FDA 2, EMA 2, ClinicalTrials.gov 3 | **164** | stated on the site and in README |
| NCI EVS REST 16, Orphanet 1 | **17** | the publisher **is** named with a licence line, but only on the live `/guide`, and there for disease descriptions, not as a label source |
| MedlinePlus 72, PubMed 65, PMC 57, NCBI Bookshelf (GeneReviews) 28, MeSH 15, OMIM 6, EBI Gene2Phenotype 2, Frontiers 1, JAPIC 1 | **247** | **none anywhere in Moonlight** |
| no URL: 61 rows with no `source` field, 50 pointing at `DECISIONS.md 2026-12-22 CLUE2` | **111** | — |
| | **539** | |

**OMIM in particular is not open data and is the evidence behind 6 of CLUE1's 9 rows.** Selling a file whose
evidence column is mostly links to sources we have never named a licence for needs a lawyer, not a ticket.

**(2) ChEMBL's share-alike probably reaches the whole file.** The site credits ChEMBL only for drawings, but
the project's own Zenodo export takes the stricter view: it attaches a ChEMBL source row ("Medicine
identifiers", CC BY-SA 3.0 Unported) to every exported page record and states *"Moonlight's compilation and
the parts drawn from ChEMBL are released under CC BY-SA 3.0 Unported"*
(`scripts/build_zenodo_export.py:82-84, 201-203`). Every direction row carries a CHEMBL id. **By the
project's own export rule, a direction file would be share-alike — which is hard to square with selling it as
a closed file.** This is the single biggest commercial question on the page and it is not mine to answer.

**(3) One row cites JAPIC, not PMDA.** `pins.japic.or.jp` is a different publisher from the PMDA website the
licence line names, so the PMDA line as written does not cover it.

One smaller note: six parts of the nine Sources rows have no row in `words.json`, including the bare "CC0 1.0."
lines for Open Targets and HGNC. Why is not recorded; I report the absence, not its cause.

---

## What PRODUCT should take from this

1. **There is no file to price yet.** The thing described above is a *derivation*, not a dataset. Deciding to
   sell it is, in practice, deciding to build it — one ticket to keep the relative reading at build time
   (MED3's clue-links file and `medicines.sqlite`'s `clues` column already assemble everything but the
   disease's direction), and one to ask Open Targets the `Evidence` question so a confidence column can exist
   at all.
2. **The honest confidence column, today, would read "only our reading exists" on roughly 91% of rows**, and
   the 9% that could be checked come from a 50-disease sample on an older release.
3. **The hand work is the asset, and it is already public** — all 539 pairs, with sources, in an MIT
   repository, plus 61 rows written out by name in `docs/`. Whatever is sold cannot be those pairs.
4. **The share-alike question (section 7, problem 2) comes before everything else.**
5. **Point 6 needs the two held lists from PRODUCT** before it can be answered at all.
