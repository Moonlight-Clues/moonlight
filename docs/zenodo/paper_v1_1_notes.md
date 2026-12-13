# Paper v1.1: notes on what changed since the paper (DRAFT, not published)

Ticket ZEN1. Facts only, each with its pull request number in the main repository. Read from `main` at
`08896a6` (13 Dec 2026). Nothing here is on Zenodo.

**Where "since the paper" starts is not in the repo.** The paper's DOI (10.5281/zenodo.24549100) is first in the README
from PR #120 (26 Nov 2026). The paper says "506 corrections". The hand lists held 506 rows exactly after PR #440
(11 Dec) and 344 on 26 Nov. Shreshth to say which date the paper's count was taken. The table in section 1 has a running
total after every PR, so the notes can be cut at either date.

## 1. Corrections

**What the paper's 506 can be.** On `main` there are 557 hand-list rows today, of which 430 carry a C-number (C-001 to C-431;
C-xxx numbers are never reused, one number is unused). The 506 equals the row total after #440, counting every list including
the two unnumbered ones. It does not equal the 430 numbered entries at any point. The full breakdown is in the ZEN1 report.

Rows by list today (what /corrections draws): corrections 203, salt_parents 76, pmda_summaries 54, confirmed 43, approvals 39,
source_overrides 111 (no C-number), card_notes 16 (no C-number), limits 7, withdrawals 6, trial_remaps 2. Total 557.

Every PR since 26 Nov that changed the number of rows (rows = all lists; numbered = rows with a C-number):

| PR | Date | Title | Rows | Numbered |
|---|---|---|---|---|
| #156 | 27 Nov | Permanent ids for the seven hand lists | 344 | 0 → 287 |
| #177 | 1 Dec | Ticket 3.49: desk batch A corrections | 349 | 292 |
| #181 | 1 Dec | Ticket 3.55: kidney fixes K1 to K5 | 362 | 305 |
| #186 | 1 Dec | Ticket 3.64: C3 glomerulopathy approvals | 364 | 307 |
| #226 | 3 Dec | Task N9a: three new red lines | 367 | 310 |
| #228 | 3 Dec | Ticket G14: tetrabenazine red line | 368 | 311 |
| #276 | 4 Dec | FOLD1: salts and esters fold into their medicine (66 salt_parents rows) | 434 | 377 |
| #382 | 9 Dec | Ticket LBL1: combination note, lithium note | 436 | 377 |
| #390 | 9 Dec | CORR2a batch 1 (10 source_overrides) | 446 | 377 |
| #391 | 9 Dec | CORR2a batch 2 (2) | 448 | 377 |
| #392 | 9 Dec | CORR2a batch 3 (10) | 458 | 377 |
| #393 | 9 Dec | CORR2a batch 4 (10) | 468 | 377 |
| #394 | 9 Dec | CORR2a batch 5 (9) | 477 | 377 |
| #403 | 10 Dec | CORR1: hand corrections verified against labels | 486 | 386 |
| #407 | 10 Dec | COMBO1: ten combination card notes | 496 | 386 |
| #419 | 10 Dec | COMBO2: five more combination card notes | 501 | 386 |
| #423 | 10 Dec | CORR4a: swap four combination Source links (3 added, 1 note removed) | 503 | 386 |
| #440 | 11 Dec | CORR4c: three cards to their own medicine's DailyMed label | 506 | 386 |
| #454 | 12 Dec | CORR6: READ2's verdicts | 514 | 387 |
| #456 | 12 Dec | CORR5: 38 wrong approvals to corrections | 552 | 425 |
| #458 | 12 Dec | CORR7: kit rows | 555 | 428 |
| #470 | 13 Dec | REMAP1: two samarium trials remapped to lexidronam | 557 | 430 |

The 344 on 26 Nov is after #125. Rows added before #156 that same week (#48 to #125, 22 to 26 Nov) had no C-number; #156 gave
287 of them one.

## 2. Doctor View (beta)

- Department data, 16 hospital departments, as data only: #453 (DOCTOR1a, 12 Dec). Its hand list names 520 diseases that
  are in no Open Targets department; each row is signed by Shreshth.
- Page builder, counts worked out from the built files: #460 (DOCTOR1c, 12 Dec).
- Pages `/departments` and `/departments/<slug>`, each carrying the Beta label "Beta: these lists are subject to review and
  change.": #464 (DOCTOR1b, 13 Dec).
- Ways in to Doctor View: #474 (DOCTOR1f, 13 Dec).
- Off unless `DOCTOR_VIEW_ENABLED` is set. That switch is not named in `deploy/` or `cloudbuild.yaml` on `main`. Pages are
  noindex and in no sitemap (#464).

## 3. MCP tools

Ten `moonlight_*` tools exist in code on `main`. Which are listed depends on switches.

| Tool | PR | Date |
|---|---|---|
| moonlight_search, _get_disease, _get_medicine, _get_protein, _list_corrections | #338 (AG3) | 7 Dec |
| moonlight_find_trials | #405 (MCPTRIALS1, off by default) | 10 Dec |
| moonlight_get_status | #420 (MCP5-C) | 10 Dec |
| moonlight_get_trial | #422 (MCP5-B2a) | 10 Dec |
| moonlight_check_claim | #449 (CHECK1, off by default) | 11 Dec |
| moonlight_show_protein_shape | #451 (SHAPE3); its panel #443 (SHAPE2) and picture #447 (SHAPE1), off by default | 11 Dec |

Around them: the agent service `mcp.moonlightclues.com` #329 (AG4, 6 Dec); one counting line per call, never the words of the
call #325 (AG6); the Add page `/add` and `/privacy` #342 (AG7b); `.json` data addresses #315 (DATA1); every merge deploys the MCP
too #452 (DEPLOY4).

## 4. Terms

- "Privacy and terms" is one page, `/privacy`, with a Terms of use section; `/terms` answers 301 to `/privacy#terms`: #461 (TERMS1,
  12 Dec). Shreshth signed the terms words on 12 Dec.
- The privacy lines were signed and a retention sentence added: #455 (PRIV2, 12 Dec).

## Not covered

- Counts of diseases, medicines and proteins are not in these notes. They are read from the built pages, which this ticket did
  not build.
- Most of the roughly 345 PRs merged since 26 Nov are not in these notes. They are in `git log --first-parent`.
