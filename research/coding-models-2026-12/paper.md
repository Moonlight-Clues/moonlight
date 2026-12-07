---
title: "19 coding models, two real jobs: best score, and best score per list-price dollar"
---

<p class="sub">Paper &middot; 7 Dec 2026 &middot; <b>Shreshth Dugar and Kashish Dugar</b> &middot; Prices read 7 Dec 2026 &middot; <b>No per-run cost was measured.</b></p>

## Abstract

We run fleets of coding agents on a real codebase and wanted to know which models give the most for the money. We gave the same two jobs to 19 models in Cursor cloud agents: a build (replaying a change that had already merged) and a read-only review of a real pull request with known problems. The study was designed with Claude Fable 5.2. The judge was a Claude reasoning model: Claude Fable 5.2 in round 1 and Claude Opus 5.5 in round 2, which scored blind from letter labels. Quality tied at 9.5: Claude Sonnet 5.5 and Grok 4.7. The value standout is DeepSeek V4.1 Flash, average 9.0, the only 10 on the build, and 17.1 score points per list-price dollar, about 5 times Grok 4.7 and about 7 times Claude Sonnet 5.5, first among the six models averaging 8 or more. GLM 5.3 Flash leads the raw per-dollar ranking at 18.9 and averages only 4.5, so cheap alone is not value. We cannot say what any run cost, because Cursor showed no token counts per run, so those figures are a list-price index, not a cost. Two jobs, one codebase and one run per model make this a small sample, not a ranking of vendors.

## 1. Why, and the testbed

We wanted numbers from our own code, on jobs where we already knew the right answer, instead of a score from someone else's benchmark, and we wanted them in a form a person running many agents can use: quality, and quality per dollar. The authors set up the jobs and wrote this; AI agents did the runs and the scoring. Kashish Dugar builds Moonlight with her father ([her builder log](https://kashishdugar2017.github.io/moonlight/)).

**Moonlight** (moonlightclues.com) is an open-source (MIT) Python web site that puts public research on diseases, medicines and proteins on one readable page, with the source behind every card. Its data comes from Open Targets, ChEMBL, ClinicalTrials.gov, UniProt, AlphaFold and the FDA, EMA and PMDA labels. It is built for learning, never treatment advice. Under the hood: 38 modules and 241 test files at the base commit; a full suite of roughly 7,600 tests that CI runs as four parallel jobs with the network blocked; real-browser tests; data built by scripts into SQLite files pinned by checksum; and a rule that every new public sentence is signed off or marked UNSIGNED. So the jobs are ordinary maintenance on a production codebase with a real test suite, and the repository is public, so anyone can replay them.

## 2. Method

**Job A, build.** Replay a ticket that had already merged: on the protein page, make the top Print and New search buttons match the medicine page (underlined links on phones at 540 px and below, boxed buttons from 541 px up), with a test written first, shown failing, then passing, and the full suite run. Base commit `dc3ebbf191a5e62bc4f0464d17ee664c19a963a7` in `Moonlight-Clues/moonlight`. Each run worked on its own branch and could not open a pull request, merge or touch the live site.

**Job B, review.** A read-only pre-review of PR 329, a deploy-files-and-runbook change for a separate small service, reported as numbered findings (ticket points, changed tests, new public sentences, hard rules, build risks) ending in a verdict. The pull request has four problems we already knew: (1) the branch forks before two changes that merged to main, with a conflict in `CLAUDE.md` (a project notes file that a test checks); (2) the rate limit is per instance, so up to 180 calls a minute across three instances; (3) new public strings not marked UNSIGNED; (4) a module name for a not-yet-merged dependency was guessed. A fifth problem was found in round 1: the runbook takes the image tag from the live site's image, which lacks the new file, so the new service would never start. The judge counted it as an extra catch in round 1 and listed it with the known findings from round 2. The brief named head `1258fde47ca703ca05bfb149eb4f14c3971e8ebe`; one round 1 run (DeepSeek V4.1 Flash) found it stale and reviewed the newer head `19e2506`, so the judge said its review could not be scored against the key.

**Models and rounds.** The same brief went to every model word for word. Round 1 ran six models on 6 Dec 2026 (launched about 23:27 IST). Round 2 ran the other thirteen on 7 Dec 2026. In round 2, 11 of 13 first build attempts did not finish and were relaunched once after Cursor credit top-ups; the scores use the completed runs.

**Judging.** Outputs were labelled with letters only; the judge (a Claude reasoning model) saw no model names and the key was revealed after scoring. It read every build diff and review and scored each from 0 to 10 on correctness, evidence and honesty about what had not been checked. For the build, sharing the medicine page's class scored above copying its CSS; a real-browser check at 540 and 541 pixels was the strongest evidence. For the review, scoring was against the known findings; the verdict alone did not set the score (a "ready with nits" review scored 10 in round 1, a plain "ready" scored 1 in round 2). There is no separate written rubric beyond that ask; the full version quotes it.

**Prices and the dollar ranking.** Each model's list price per million input and output tokens comes from the vendor's own pricing page, read on 7 Dec 2026. Blended price = (3 &times; input + 1 &times; output) &divide; 4, a mix we chose; score points per list dollar = Average &divide; blended price. We checked the mix: at 1:1 and 10:1 the first eight places and the last three keep their order; only the middle shuffles. Prices are list prices only: no discounts, caching or token counts per run.

## 3. Results

**Table 1. Overall quality.** Average of build and review (each out of 10); ties share a rank.

| Rank | Model | Build | Review | Average |
|:--|:--|--:|--:|--:|
| 1= | Claude Sonnet 5.5 | 9 | 10 | 9.5 |
| 1= | Grok 4.7 | 9 | 10 | 9.5 |
| 3= | Gemini 4 Carbon | 9 | 9 | 9.0 |
| 3= | Gemini 4 Neon | 9 | 9 | 9.0 |
| 3= | DeepSeek V4.1 Flash | 10 | 8 | 9.0 |
| 6 | Gemini 4 Hydrogen | 8 | 8 | 8.0 |
| 7= | Muse Wonder 1.0 | 5 | 9 | 7.0 |
| 7= | Grok 4.6 | 6 | 8 | 7.0 |
| 7= | GLM 5.3 | 7 | 7 | 7.0 |
| 7= | Kimi K3 | 7 | 7 | 7.0 |
| 7= | Muse Spark 1.3 | 7 | 7 | 7.0 |
| 12= | Composer 2.5 | 5 | 8 | 6.5 |
| 12= | Gemini 3.8 Flash | 6 | 7 | 6.5 |
| 14 | Grok 4.5 | 7 | 5 | 6.0 |
| 15 | Gemini 3.1 Pro | 7 | 4 | 5.5 |
| 16= | GLM 5.3 Flash | 5 | 4 | 4.5 |
| 16= | GLM 5.2 | 7 | 2 | 4.5 |
| 16= | Gemini 4 Argon | 8 | 1 | 4.5 |
| 19 | Kimi K2.7 Code | 5 | 2 | 3.5 |


**Table 2. Score points per list-price dollar.** A list-price index, not a cost per run.

| Rank | Model | Average | Blended list $/M | Score points per list $ |
|:--|:--|--:|--:|--:|
| 1 | GLM 5.3 Flash | 4.5 | 0.24 | 18.9 |
| 2 | DeepSeek V4.1 Flash | 9.0 | 0.52 | 17.1 |
| 3 | Composer 2.5 | 6.5 | 1.00 | 6.5 |
| 4 | Gemini 3.8 Flash | 6.5 | 1.50 | 4.3 |
| 5 | Muse Spark 1.3 | 7.0 | 2.00 | 3.5 |
| 6 | GLM 5.3 | 7.0 | 2.15 | 3.3 |
| 7 | Grok 4.7 | 9.5 | 3.00 | 3.2 |
| 8 | Gemini 4 Hydrogen | 8.0 | 3.00 | 2.7 |
| 9 | Claude Sonnet 5.5 | 9.5 | 4.00 | 2.4 |
| 10 | Grok 4.6 | 7.0 | 3.00 | 2.3 |
| 11 | GLM 5.2 | 4.5 | 2.15 | 2.1 |
| 12 | Kimi K2.7 Code | 3.5 | 1.71 | 2.0 |
| 13 | Grok 4.5 | 6.0 | 3.00 | 2.0 |
| 14 | Gemini 4 Neon | 9.0 | 6.00 | 1.5 |
| 15 | Gemini 3.1 Pro | 5.5 | 4.50 | 1.2 |
| 16 | Kimi K3 | 7.0 | 6.00 | 1.2 |
| 17 | Gemini 4 Carbon | 9.0 | 8.00 | 1.1 |
| 18 | Muse Wonder 1.0 | 7.0 | 8.00 | 0.9 |
| 19 | Gemini 4 Argon | 4.5 | 8.00 | 0.6 |


**Table 3. Score points per list-price dollar among models averaging 8+.** Same list-price index as Table 2; not a cost per run.

| Rank | Model | Average | Blended list $/M | Score points per list $ |
|:--|:--|--:|--:|--:|
| 1 | DeepSeek V4.1 Flash | 9.0 | 0.52 | 17.1 |
| 2 | Grok 4.7 | 9.5 | 3.00 | 3.2 |
| 3 | Gemini 4 Hydrogen | 8.0 | 3.00 | 2.7 |
| 4 | Claude Sonnet 5.5 | 9.5 | 4.00 | 2.4 |
| 5 | Gemini 4 Neon | 9.0 | 6.00 | 1.5 |
| 6 | Gemini 4 Carbon | 9.0 | 8.00 | 1.1 |


<p class="note">DeepSeek V4.1 Flash is at its peak price (off-peak is half, which would raise its figure); Gemini 3.1 Pro is the price up to 200K tokens; Gemini 3.8 Flash is at its promotional price through 31 Dec 2026.</p>

- **Spread.** Averages run from 3.5 (Kimi K2.7 Code) to 9.5 (Claude Sonnet 5.5 and Grok 4.7, each 9 on build and 10 on review). Gemini 4 Carbon, Gemini 4 Neon and DeepSeek V4.1 Flash average 9.0; DeepSeek has the only 10 on the build.
- **Value among the strong.** Of the six models averaging 8 or more, DeepSeek V4.1 Flash gives 17.1 points per list dollar, Grok 4.7 3.2, Gemini 4 Hydrogen 2.7, Claude Sonnet 5.5 2.4, Gemini 4 Neon 1.5 and Gemini 4 Carbon 1.1. Grok 4.7 matched Claude Sonnet 5.5's score at a blended list price of 3.00 against 4.00. The cheapest model, GLM 5.3 Flash, tops Table 2 (18.9) with a 4.5 average, so a model has to be good enough before cheap counts as value.
- **List price did not line up with score.** Gemini 4 Carbon and Gemini 4 Argon share a list price (4.00 / 20.00) and average 9.0 and 4.5. Kimi K3 (3.00 / 15.00) averages 7.0, below Grok 4.7 and Claude Sonnet 5.5, which list lower on both input and output.
- **Reviews separated models more than builds.** Build scores run 5 to 10 and review scores 1 to 10. Three reviews scored 1 or 2: Gemini 4 Argon (1, called the pull request "ready"), GLM 5.2 (2, "ready with nits") and Kimi K2.7 Code (2, "needs fixes" but it mistook stale-base deletions for the pull request's own changes and missed the serious problem). Muse Wonder 1.0 scored 5 on build and 9 on review; Gemini 4 Argon 8 and 1.
- **The runbook problem is a round 2 pattern, not a rule.** In round 2, every review that flagged it scored 7 to 9 (seven reviews); the five that clearly missed it scored 1, 2, 2, 4 and 4, and one unclear review scored 5. In round 1, the three reviews that flagged it scored 8, 10 and 10, but three that missed it (GLM 5.3, Kimi K3, Composer 2.5) still scored 7, 7 and 8, before it was on the known-findings list.

## 4. Limits

1. **Two jobs on one Python web codebase.** They say little about other languages or larger refactors. Round 2 reused the jobs: a second sample of models, not a new kind of work.
2. **One run per model per job.** Run-to-run variation can be large and was not measured.
3. **One AI judge, from the same vendor as one of the models.** The judge (a Claude reasoning model) and Claude Sonnet 5.5 (Anthropic) are from the same vendor, so a same-vendor preference is possible; we did not test for it. Grok 4.7 scored the same as Claude Sonnet 5.5, which is weak evidence either way. Scores are judgments, not test results. "Blind" means no model names; style can still give an output away.
4. **The judge also wrote the answer key and knows the codebase.** The review key gained the runbook problem after round 1; and the judge's model identity comes from our account of the session, not a saved log. The two rounds had different judges from the same vendor, so scores across rounds are less comparable.
5. **Conditions differed.** Round 2's non-Grok runs were relaunched after credits ran out, at different times, while Grok 4.6 and Grok 4.5 ran on their first attempt. Some builds ran real-browser tests and some did not. One round 1 review (DeepSeek V4.1 Flash, scored 8) read a newer head than assigned. Reviewers read the stale head differently (three-dot or two-dot diff).
6. **No per-run cost.** Table 2 is a list-price index. Models differ in tokens used per task, so a model cheaper per token can cost more per job; Cursor did not show tokens per run.
7. **Times are rough** (when we noticed a run had finished, not a measurement), so they are in the full version only and not used in any ranking.
8. **Prices move.** Gemini 4 Argon is deprecated and routes to Carbon rates from 15 Dec 2026; Gemini 3.8 Flash doubles on 1 Jan 2027; Moonshot plans to retire K2 models by the end of Dec 2026.
9. **Contamination.** The repository, the merged change and PR 329 are public, so a later model may have seen them. No vendor has seen or endorsed this.

## 5. Data and replication

In `research/coding-models-2026-12/` of `Moonlight-Clues/moonlight`: `scores.csv`, the two briefs (lightly redacted, marked), the blind key for both rounds, each run's branch and head, and the full version with a data dictionary. To rerun: same commit, same brief, your own judge (ideally two, one from a different vendor). Text and data CC BY 4.0, code MIT. Corrections: hello@moonlightclues.com or an issue on the repository; changes are logged in `CHANGELOG.md`.
