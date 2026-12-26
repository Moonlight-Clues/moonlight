# MAP1: what I did not verify

Written 26 Dec 2026, with `report.md` and `numbers.json`. Everything here is a limit on that report, not a
finding. Where a number in the report rests on something listed below, the report says so in place.

## The ticket's own inputs, which I could not read

MAP1 says to build the counts from what OTDIR1, OTDIR1B and CLUE14 to CLUE18 produced. These exist nowhere
I can reach, so **nothing in this report comes from them**:

- **OTDIR1, OTDIR1B, GENCC1, PACK30** — 0 files and 0 commit messages across 432 refs and 2,143 commits.
- **Study `DIR-RULE` of 22 Dec** — referenced once (`DECISIONS.md:173`) and present nowhere. Without it the 47
  gene-level loss-of-function readings behind CLUE2 cannot be re-derived, listed or checked here, and CLUE2's
  50 rows stay without a gene.
- **CLUE14** — no commit, no PR, no test, no DECISIONS line. I do not know what it was for.
- **CLUE16 and CLUE17** — no commit, no PR, no test of their own. Their wrong-way CSV
  (`sha256 4485687e4ba482cb5534b1556258fc4251cd311fe6dc3a33e8c4fca0da023388`, PR 614) is not in git, so I
  cannot say how many pairs they read before narrowing to 189, nor whether that CSV carried a protein column.

I did **not** ask anyone for these, and I did not look outside the repository, the merged pull requests and
the live Moonlight MCP service for them. If PRODUCT holds them, points 1, 3, 4 and 6 should be re-run.

## Counts I could not compute

- **The live size of the relative reading on 26.12.** How many (gene, disease) pairs `one_way_proteins` yields
  today needs `pages.sqlite`, `medicines.sqlite` and `proteins.sqlite`. All three are build files not kept in
  git, and rebuilding them needs the Open Targets release download — outside a read-only job. The report's
  450 / 46 / 317 are a **26.09 measurement over 50 diseases from an unmerged branch**, not a current total.
- **Whether today's code reproduces that 450.** It probably does not exactly. `probe_p4` re-implemented the
  rule in its own `analyse.py:207-230` because `engine.one_way_proteins()` did not exist on the day it ran,
  and it applies no red-warning filter where the shipped function does. I did not quantify the gap.
- **A gene column over all 539 hand rows.** 190 (CLUE18) and 31 (CLUE15) have gene counts in their PR bodies,
  and CLUE3–CLUE13 name genes in prose. CLUE2's 50 and the 64 pre-CLUE rows have none. I did not attempt to
  infer a gene for any row from the medicine's targets: that would be a new reading, not a count.
- **A corpus-wide read-versus-added ratio.** Only CLUE5, CLUE6, CLUE7 and CLUE9 state both numbers. The 163 /
  90 / 73 in the report covers those four tickets only and must not be scaled to the other eleven.
- **How many left_out rows a reader could rebuild by diffing a public Open Targets release against the public
  New clues rows.** Same missing build files.
- **How many direction rows would rest on each action word on 26.12.** `moonlight_ot.sqlite` is not here. The
  28-words / 8-mapped / 20-unmapped figures are `probe_p4`'s, on 26.09.

## Judgements I did not make, and will not

- **Whether any direction reading is pharmacologically right.** Every up, down, mixed and unknown in this
  report is what Moonlight's code makes of an Open Targets `actionType` word, or what a CLUE ticket's hand
  reading says in its own words. I quoted the tickets rather than paraphrasing them for exactly this reason.
  Nothing here is labelled medically right or wrong.
- **Whether any flagged or left-out pair is a real problem or normal practice.** `WRONG_WAY_CLUES.md` says of
  its own rule that "some flags will be noise", and names EGFR on lung cancer, PIK3CA on glycogen storage
  disease II and CDK4 on melanoma as cases its rule cannot tell from the main story. I did not re-examine any
  of them.
- **Which direction any disease needs.** Neither prior study tried to work that out and neither did I.
  `probe_p4`'s own words: "Which direction each disease needs. The data does not say, and this study did not
  try to work it out."
- **What a direction file should cost, or whether it should be sold.** Out of scope and not mine.

## Things I checked against the live service, and things I did not

I made **four** read-only calls to Moonlight's own published MCP service on 26 Dec 2026, to make point 5
observed rather than inferred from code: `moonlight_get_disease` on `MONDO_0021023` and twice on
`MONDO_0010602`, and `moonlight_list_corrections` on `MONDO_0021023`. Those four results are the basis for the
"verified live" lines in the report, and for nothing else.

I did **not**:

- read any disease page beyond those two, so the 20,902-page site is described from code, not observation;
- check the rendered HTML pages, print layout, or `/corrections` in a browser;
- check whether `github.com/Moonlight-Clues/moonlight` is public **right now**. Every "already public" finding
  rests on documentary evidence inside the repository (`LICENSE` MIT, `README.md:5`, `GOVERNANCE.md:6, 28`
  "the public repository", `CITATION.cff:12`). **If the GitHub repository were private, every "already
  public" line in section 5 narrows to "ships in the repository".** This matters most for the two unmerged
  study branches;
- check what the published Zenodo archive version 2.0.0 actually contains. I read only what
  `scripts/build_zenodo_export.py` would write; its output folder is outside the repository;
- confirm which feature switches are on in production. `deploy/service.yaml:20` itself notes its 12 switches
  are "as read live on 11 Dec 2026", and CLAUDE.md records that Shreshth has flipped switches by hand outside
  the repository. `DATA_JSON_ENABLED` is absent from `deploy/service.yaml` but present in
  `deploy/mcp-service.yaml:83`;
- call Open Targets, ClinicalTrials.gov, Gemini, or any source. No fact in this report was read with a model,
  as the ticket requires.

## Licence questions I raised but cannot answer

- **Whether Open Targets passes `mechanismsOfAction` through as CC0, or passes ChEMBL's share-alike through to
  it.** The repository quotes only the Open Targets licence page's overall CC0 (`guide_page.py:121`,
  `build_zenodo_export.py:142-143`) and ChEMBL's own CC BY-SA 3.0 statement
  (`build_zenodo_export.py:201-203`). **This is the largest open licence question for a packaged direction
  file and it needs a person to read platform-docs.opentargets.org/licence.** I did not fetch it.
- **Whether the 264 hand rows citing MedlinePlus, PubMed, PMC, NCBI Bookshelf, NCI EVS, MeSH, OMIM,
  Gene2Phenotype, Frontiers, JAPIC and Orphanet may be redistributed as an evidence column.** No licence or
  terms line exists in Moonlight for any of them. OMIM in particular is not open data. I report the absence; I
  did not research any of their terms.
- **Why six parts of the nine Sources rows have no `words.json` row**, including the bare "CC0 1.0." lines for
  Open Targets and HGNC. I found no script or test defining the register's inclusion rule, so I report the
  absence, not its cause.

## Method limits

- Ticket and gene attributions for the 539 rows come from diffing `moonlight/left_out.json` at each of the 24
  commits that touch it, after `git fetch --unshallow` (the checkout arrived shallow, 182 commits; it now has
  2,143). The pre-CLUE attribution to tickets 2.18, 2.20, 2.43, 2.54, 3.54 and TRIALGAP2 is from that diff.
  Before the unshallow those 64 rows appeared as one block; a reader of an earlier draft of this work would
  have seen them unattributed.
- `fixtures/probe_p4/` and `WRONG_WAY_CLUES.md` were read with `git show` from commits that are **not
  ancestors of `main`**. Nothing from them describes the shipped product.
- `REPORT.md` in `probe_p4` has no B1–B4 headings: its order is A1, A2, A3, A4, then "PART B", "B7. The
  numbers, all diseases together", "B7. The numbers, disease by disease" (B7 twice), "B5 and B6. Every one-way
  protein, with its counts", B8, B9. The original Night watch P4 task text is not in the folder, so I could
  not establish what B1–B4 asked or whether the duplicated B7 heading is a slip.
- I did not read `probe_p4`'s 1,505 raw saved Open Targets answers. Direction material present only there and
  not carried into `analysis.json`, the CSVs or `results/` would not have been seen.
- The test suite was not run. Nothing under `moonlight/`, `web/`, `tests/` or `scripts/` was touched, so
  nothing it tests changed; `git status` is clean apart from this desk folder.
