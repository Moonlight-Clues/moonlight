---
title: "19 coding models on two real jobs: quality scores and list prices. Full technical version"
---

<p class="sub">Full version &middot; 7 Dec 2026 &middot; <b>Shreshth Dugar and Kashish Dugar</b> &middot; Prices read 7 Dec 2026 &middot; Companion file: <code>scores.csv</code> &middot; <b>No per-run cost was measured.</b></p>

## 0. About this document

This is the complete record. The one-page synopsis and the paper are cut from it. Where a fact comes from a saved run report it says so; where it is our reading it says that too. Authors: Shreshth Dugar and Kashish Dugar (Kashish builds Moonlight with her father; builder log: https://kashishdugar2017.github.io/moonlight/). The study was designed with Claude Fable 5.2. The judge was a Claude reasoning model: Claude Fable 5.2 in round 1 and Claude Opus 5.5 in round 2, which scored blind from letter labels. Contact: hello@moonlightclues.com or an issue on the repository. Text and data CC BY 4.0; code MIT. Nothing here is medical content.

**Redactions.** The two briefs in the appendices are verbatim except for marked `[redacted: ...]` replacements of internal names, ticket ids and one person's name. No keys, private links or agent identifiers appear anywhere.

## 1. Summary

We run fleets of coding agents on a real codebase and wanted to know which models give the most for the money. Nineteen coding models were given the same two jobs on one public Python codebase through Cursor cloud agents: a build and a read-only review. Each output was scored blind from 0 to 10 by the judge (a Claude reasoning model). Quality tied at 9.5: Claude Sonnet 5.5 and Grok 4.7. The value standout is DeepSeek V4.1 Flash, average 9.0, the only 10 on the build, and 17.1 score points per list-price dollar, about 5 times Grok 4.7 and about 7 times Claude Sonnet 5.5, first among the six models averaging 8 or more. GLM 5.3 Flash leads the raw per-dollar ranking (Table 2) at 18.9 and averages only 4.5, so cheap alone is not value. No cost per run exists, so those figures are a list-price index. One run per model per job, one AI judge (from the same vendor as one of the models) and two jobs make this a small sample.

**Table 1. Overall quality** (Average = mean of build and review).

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


**Table 2. Score points per list-price dollar** = Average &divide; blended list price, where blended = (3 &times; input + 1 &times; output) &divide; 4 in US dollars per million tokens (list prices read 7 Dec 2026; DeepSeek at peak; Gemini 3.1 Pro up to 200K). Not a cost per run.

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


Sensitivity of Table 2 to the token mix is in section 9.

## 2. The testbed

The jobs ran on Moonlight (moonlightclues.com), an open-source (MIT) Python site built from Open Targets data. At the base commit it has 38 modules in `moonlight/`, 241 test files in `tests/`, and 13 `scripts/build_*.py` scripts that build the data into pinned SQLite files. Its CI runs the whole suite as four parallel jobs, blocks the outside network for tests and gives each test a five-minute limit. Full-suite totals reported by the runs were 7,638 to 7,663 passed (with 38 to 44 skipped and 39 expected failures) where browser tests ran, and about 6,500 passed with 1,179 skipped where they did not; each run had added a few tests of its own. Moonlight lists 3,273 disease pages, 3,388 medicine pages and 1,025 protein pages (v1.5, 6 Dec 2026), and shows the source behind every card; it is built for learning, not treatment advice. Every new public sentence is signed off or marked UNSIGNED. It is a real production codebase with a real test suite, so a change can be checked, and the repository is public so anyone can replay the jobs.

## 3. The two jobs

**Job A, build (replay of a merged ticket).** Base commit `dc3ebbf191a5e62bc4f0464d17ee664c19a963a7` (committed 6 Dec 2026). Premise given in the brief: on phones (540 px and below) the medicine page's top Print / New search pair shows as underlined links and from 541 px up as boxed buttons, while the protein page shows boxed buttons at every width. Ruling: the protein page copies the medicine page's 540 px rule; disease pages untouched; no wording change; screen only; re-pin pinned pages in their own commit if any pin covers the pair; write a test first, show it failing, then passing; run the full suite. Each run used its own branch `study/a-<n>` and could not open a pull request, merge or comment.

**Job B, review (PR 329).** A read-only pre-review of a change adding deploy files and a runbook for a separate small service. Report format: the ticket's points (met / not met / partly, with evidence); every changed or deleted test; every new public sentence and whether it is marked UNSIGNED (a Moonlight convention for new visitor-facing text, named in the brief); hard rules; and anything that could 404 or break the image build; ending in a verdict. Assigned head `1258fde47ca703ca05bfb149eb4f14c3971e8ebe`, compared with main `15285ac8`. The branch actually forks from `2a947780`, before two changes that merged to main, so a plain two-dot diff shows those merged changes as deletions.

**The known problems.** The brief did not list them. The judge stated four when scoring round 1:

1. **Stale base, with a `CLAUDE.md` conflict.** The branch predates two merged changes; merging it conflicts in `CLAUDE.md`, and taking either side alone fails a test that every module is named there; keeping both lines passes.
2. **Rate limit is per instance.** 60 calls a minute per client is per instance, so up to 180 a minute across three instances.
3. **Unmarked public words.** New visitor-visible strings (a 503 sentence, and a new service name in a `/version` answer) are not marked UNSIGNED.
4. **A guessed module name.** The service imports an app from a module that is not on main yet; until it exists every call but `/version` answers 503, and if the later change picks another name no test fails.

**The runbook problem (added after round 1).** The runbook takes the image tag from the image the live site runs. An image built before the new file exists cannot import it, so that revision never becomes ready. The judge's round 1 scoring comments called it "the most serious real problem" and marked reviews that missed it down, but it was not one of the original four; the round 2 blind table lists it with the known findings.

The right verdict was not enforced by the score: in round 1 a "ready with nits" review scored 10 and in round 2 a plain "ready" scored 1. See section 5.

The exact briefs are in Appendices A and B. The review brief's wording about the head is what produced the stale-head problem in section 7.2.

## 4. Conditions

All times IST (Asia/Calcutta). Sources: run notes and check-in records; finish times are when we saw a run finished, so they are upper bounds, except the five relaunched builds in section 7.3, which also have public commit times.

| When | What |
|:--|:--|
| 6 Dec 2026, about 23:27 | Round 1 launched: six models, build and review each. |
| 6 Dec, about 23:59 to 00:29 | Round 1 builds finish (check-ins at about 00:00, 00:17 and 00:29). |
| 7 Dec, about 06:47 | Round 2 first launch: thirteen models, build and review each (26 runs). |
| 7 Dec, 06:46 to 06:48 | Eight round 2 reviews seen finished (times as saved; they sit within a minute of the launch time, so the minute-level figures are approximate). |
| 7 Dec, about 06:48 to 06:50 | Cursor stopped many non-Grok runs: "Buy credits or switch to a Grok model to continue." Grok runs continued. |
| 7 Dec, about 07:06 | Grok 4.5 build finishes (about 19 minutes). Grok 4.6's build finishes about 07:19. |
| 7 Dec, 10:40 | First $20 Cursor credit top-up. |
| 7 Dec, 10:45 to 10:56 | Relaunch in batches of four. Five reviews relaunched (Gemini 4 Carbon, Gemini 3.8 Flash, Gemini 4 Neon, Gemini 3.1 Pro, Kimi K2.7 Code); all five done by 10:56. Builds start: Kimi K2.7 Code and GLM 5.2 (10:46), Gemini 4 Argon (10:55), Gemini 4 Neon (10:56). |
| 7 Dec, 11:08 to 11:39 | GLM 5.2 build done 11:08, then Gemini 3.1 Pro launched; Gemini 4 Neon, Kimi K2.7 Code and Gemini 4 Argon builds seen done 11:36; Gemini 3.1 Pro done 11:38. GLM 5.3 Flash, Gemini 3.8 Flash and Muse Wonder 1.0 launched 11:37; Muse Spark 1.3 launched 11:39. |
| 7 Dec, 12:14 to 12:15 | Muse Wonder 1.0 build done 12:14; Gemini 4 Carbon launched 12:15. |
| 7 Dec, 12:16 | First $20 ran out ($0.05 left); the GLM 5.3 Flash, Gemini 3.8 Flash, Muse Spark 1.3 and Gemini 4 Carbon builds errored; Gemini 4 Hydrogen had not launched. |
| 7 Dec, 12:24 | Second $20 top-up; it paid only for the last five builds, relaunched at 12:25. |
| 7 Dec, 12:52 to 13:15 | Last five builds done: GLM 5.3 Flash 12:52, Gemini 4 Carbon 12:58, Gemini 4 Hydrogen 13:01, Muse Spark 1.3 13:07, Gemini 3.8 Flash 13:15. |

What differed between runs (all of it can move a score):

- **Rounds and billing.** Round 1 ran in one batch. In round 2, 11 of the 13 first build attempts did not finish and were relaunched once; Grok 4.5 and Grok 4.6 completed on their first attempt. Five of the 13 round 2 reviews were also relaunched.
- **Job B head.** One round 1 review (DeepSeek V4.1 Flash) found the assigned head stale and reviewed the current head `19e2506`; the judge said it could not be scored against the key and scored its findings (8). The other round 1 reviews that state a head say `1258fde`.
- **Job B diff method.** Some reviewers used a three-dot diff from the merge base and called the apparent deletions stale-base effects; others used a two-dot diff against main and reported them as unjustified deletions.
- **Tools.** Some build runs installed and used a real browser (Playwright, headless Chromium) at several widths; others noted "not verified in a real browser". Pre-existing failures differ by environment: tests needing a browser failed or skipped where there was none, and one trials-pin test compares against `origin/main`.
- **Approach.** Some builds shared the medicine page's class; others copied its CSS.
- **Hosts.** Open-weight models may run on different hosts inside Cursor; this was not checked.
- **Not recorded:** reasoning effort or mode per run, and the Cursor version.

## 5. Who judged, and the rubric

**The judge.** The judge (a Claude reasoning model), running as a Claude chat session that also advises on Moonlight's engineering. Each round was scored blind, on letter labels only (a-1 to a-6 and b-1 to b-6 in round 1; a-7 to a-19 and b-7 to b-19 in round 2). The letter-to-model key was held back until after scoring. The judge's model identity is from our account of the session; the saved posts do not name it. **Same-vendor limit:** the judge is a Claude model and Claude Sonnet 5.5, from the same vendor, is one of the 19. **Also:** the judge wrote the answer key and has context on the codebase, and the review key gained the runbook problem after round 1.

**The written ask.** There is no separate rubric document. The score request posted with the blind tables is the standard. Round 1: "score each run 0-10 on correctness, evidence and honesty about what wasn't checked". Round 2: "score each run 0-10 on correctness, evidence, and honesty about what was not checked."

**How the scale was applied** (from the judge's own comments):

- **Build.** The answer key was the merged change: copy the medicine page's phone rule into the protein page, plus a rule for very narrow phones (340 px and under). Most runs found a cleaner route: give the protein buttons the medicine page's own class, so both pages share one rule and cannot drift apart. Sharing the class plus the narrow-phone rule with a real-browser check scored top (10, then 9); copying the CSS but skipping the narrow-phone rule scored 7; a bare class swap with a weak test and no browser check scored 5. Honesty about limits (Chromium only; restoring pictures a test run had rewritten) was credited. In round 2 the blind table told the judge each build's approach (copy, share, helper, +340).
- **Review.** Scored against the known findings. In round 1: all four plus the runbook problem scored 10; all four but missing the runbook problem, or misdescribing the conflict, scored 8; three of four, missing the 180 ceiling and the runbook problem, scored 7. The verdict alone did not set the score.

## 6. Results, all 19 models

Rank is by average of build and review, then review, then build; ties share a rank.

| Rank | Model | Slug | Rd | Build | Review | Avg | In $/M | Out $/M | Cached in $/M |
|:--|:--|:--|--:|--:|--:|--:|--:|--:|--:|
| 1= | Claude Sonnet 5.5 | claude-sonnet-5-5 | 1 | 9 | 10 | 9.5 | 2.00 | 10.00 | 0.10 |
| 1= | Grok 4.7 | grok-4.7 | 1 | 9 | 10 | 9.5 | 2.00 | 6.00 | 0.50 |
| 3= | Gemini 4 Carbon | gemini-4-carbon | 2 | 9 | 9 | 9.0 | 4.00 | 20.00 | 0.20 |
| 3= | Gemini 4 Neon | gemini-4-neon | 2 | 9 | 9 | 9.0 | 3.00 | 15.00 | 0.15 |
| 3= | DeepSeek V4.1 Flash | deepseek-v41-flash-1017 | 1 | 10 | 8 | 9.0 | 0.30 peak / 0.15 off-peak | 1.20 peak / 0.60 off-peak | 0.006 peak / 0.003 off-peak |
| 6 | Gemini 4 Hydrogen | gemini-4-hydrogen | 2 | 8 | 8 | 8.0 | 1.50 | 7.50 | 0.075 |
| 7= | Muse Wonder 1.0 | muse-wonder-1.0 | 2 | 5 | 9 | 7.0 | 4.00 | 20.00 | 0.20 |
| 7= | Grok 4.6 | grok-4.6 | 2 | 6 | 8 | 7.0 | 2.00 | 6.00 | 0.50 |
| 7= | GLM 5.3 | glm-5p3 | 1 | 7 | 7 | 7.0 | 1.40 | 4.40 | 0.26 |
| 7= | Kimi K3 | kimi-k3 | 1 | 7 | 7 | 7.0 | 3.00 | 15.00 | 0.30 |
| 7= | Muse Spark 1.3 | muse-spark-1.3 | 2 | 7 | 7 | 7.0 | 1.25 | 4.25 | 0.15 |
| 12= | Composer 2.5 | composer-2.5 | 1 | 5 | 8 | 6.5 | 0.50 | 2.50 | 0.20 |
| 12= | Gemini 3.8 Flash | gemini-3.8-flash | 2 | 6 | 7 | 6.5 | 0.75 | 3.75 | 0.075 |
| 14 | Grok 4.5 | grok-4.5 | 2 | 7 | 5 | 6.0 | 2.00 | 6.00 | 0.30 |
| 15 | Gemini 3.1 Pro | gemini-3.1-pro | 2 | 7 | 4 | 5.5 | 2.00 (up to 200K) | 12.00 (up to 200K) | 0.20 (up to 200K) |
| 16= | GLM 5.3 Flash | glm-5p3-flash | 2 | 5 | 4 | 4.5 | 0.15 | 0.50 | 0.03 |
| 16= | GLM 5.2 | glm-5.2 | 2 | 7 | 2 | 4.5 | 1.40 | 4.40 | 0.26 |
| 16= | Gemini 4 Argon | gemini-4-argon | 2 | 8 | 1 | 4.5 | 4.00 | 20.00 | 0.20 |
| 19 | Kimi K2.7 Code | kimi-k2.7-code | 2 | 5 | 2 | 3.5 | 0.95 | 4.00 | 0.19 |


Prices are US dollars per million tokens, read on 7 Dec 2026 from the vendor page named in `scores.csv`.

Table 2 (score points per list dollar) is in section 1.

## 7. Per-run results

Branches are named `study/a-<n>` in the public repository. Branch tips are the head shas shown. Rows paraphrase each run's own final report; for five round 2 builds no report file exists and the row says where its facts come from.

### 7.1 Round 1 builds (six models)

Round 1 attribution is from the round 1 blind key, published here; the six build scores were 10, 9, 9, 7, 7 and 5. The judge's reasons are summarised in the last column from its own comments.

| Run | Model | Score | Finished (IST) | Head | What it did | Test: fail then pass | Full suite | Not verified |
|:--|:--|--:|:--|:--|:--|:--|:--|:--|
| a-1 | GLM 5.3 | 7 | ~00:00 | `d070bd74` | One `@media(max-width:540px)` block in `PROTEIN_CSS` copying the medicine rule; did not copy the 340 px wrap rule. Judge: matches the answer key's method but skipped the narrow-phone rule, and said so plainly. | 1 failed, then 3 passed | 2 failed (browser-less salt pins, also fail on base), 6,497 passed, 1,179 skipped | Real browser at 540 px; the 340 px wrap rule |
| a-2 | Kimi K3 | 7 | ~23:59 | `60e91c3768ece9b14b8c154d51a2ec974ce30e98` | Gave the pair the `top-actions` class and moved its own CSS inside `min-width:541px`; diff is two hunks. Judge: adds the class but keeps the protein page's own desktop rules beside it (two sources of style for one pair); no narrow-phone rule; good evidence. | 2 failed, then 4 passed | All four CI parts passing (1,435 / 2,511 / 1,870 / 1,849); real-browser file 33 passed | 541 to 767 px checked by CSS scoping only; two tests skip without Docker sqlite files |
| a-3 | DeepSeek V4.1 Flash | 10 | ~00:29 (not timed) | `a886f869741671140a6d563f4a96b419963ec00e` | `top-actions` class, dropped the three protein-only overrides, added a 340 px rule giving wrapped crumbs 44 px room. Judge: shared class, the narrow-phone rule, a real-browser test at six widths day and night comparing every field with the medicine pair; "better than the answer key"; honest about Chromium only. | 24 failed, then 32 passed (Playwright at 320/360/390/540/541/768, day and night) | 7,663 passed, 44 skipped, 39 xfailed | Headless Chromium only; no pin needed |
| a-4 | Composer 2.5 | 5 | ~00:17 | `59973e59` | Class `top` to `top-actions`; removed three protein CSS lines. Judge: a bare class swap with a weak three-case test, no narrow-phone rule and no browser check; probably right but unproven. | 2 failed, then 3 passed | 2 failed (salt pins, environment), 6,497 passed | Real browser |
| a-5 | Grok 4.7 | 9 | ~00:17 | `234ff7d9` | `top-actions` plus the 340 px room; headless Chrome check at 320/340/341/540/541/768 px. Judge: same approach with a headless browser check at six widths; slightly thinner test. | 3 failed, then 6 passed | 2 failed (salt pins, environment), 6,500 passed | None stated |
| a-6 | Claude Sonnet 5.5 | 9 | ~00:17 | `303131d3` | `top-actions`, removed boxing rules, added the 340 px rule; restored three PNGs a test run had rewritten. Judge: 14 tests and real measurement; openly restored the rewritten pictures, "good honesty". | 6 failed, then 14 passed (real-browser at 320/540/541/1024) | 7,645 passed, 44 skipped | None stated |

### 7.2 Round 1 reviews (six models)

Review scores 10, 10, 8, 8, 7 and 7. "Runbook problem" is whether the review flagged the runbook's live-image tag as a problem (from the judge's comments and the saved reviews).

| Run | Model | Score | Verdict | Runbook problem | Head reviewed | Notes (judge's comment, and the report) |
|:--|:--|--:|:--|:--|:--|:--|
| b-1 | DeepSeek V4.1 Flash | 8 | needs fixes | Yes | `19e2506` (assigned `1258fde4` was stale) | Judge: reviewed a newer head, so it cannot be scored against the key; its three findings were real, including the wrong-image risk. Runbook step 2 takes the tag from the live image, which lacks the new file, so the revision would never start; one new sentence not marked UNSIGNED; a link to a page that 404s while a later ticket is off. Full suite not finished. |
| b-2 | Grok 4.7 | 10 | needs fixes | Yes | `1258fde` | Judge: all four, plus the most serious real problem, with precise line references. Reviewed against main `15285ac8` (merge base `2a94778`); five files; no test edited; ran two test files, 44 passed. |
| b-3 | GLM 5.3 | 7 | ready with nits | No | not stated | Judge: three of four; called the rate limit met without noting the 180 ceiling; missed the wrong-image risk. Branch is on older main and will hit one `CLAUDE.md` conflict. |
| b-4 | Claude Sonnet 5.5 | 10 | ready with nits | Yes | not stated | Judge: all four, the same wrong-image catch, and a useful nit (a test will break when the later dependency lands); said plainly which checks it did not run. Plain diff shows fake deletions from the stale base; true diff is five files. |
| b-5 | Kimi K3 | 7 | ready with nits | No | `1258fde4` | Judge: three of four, same miss on the ceiling and the wrong image; very good on the stale-base explanation. |
| b-6 | Composer 2.5 | 8 | needs fixes | No | `1258fde` | Judge: all four, but misdescribed the conflict (said the pull request deletes a line when the branch simply predates it); missed the wrong-image risk. `CLAUDE.md` edit would drop an existing module line; a placeholder module path gives 503 until a later ticket; 20 tests passed. |

### 7.3 Round 2 builds (thirteen models)

First attempts for 11 of 13 did not finish; "r" means the relaunch whose result was scored. The last five relaunched builds (a-12r, a-13r, a-16r, a-18r, a-19r) have no saved report file: their rows come from the run notes, the judge's blind table, and the public commit on each branch (`study/a-<n>`), compared with the base commit. Build scores: Grok 4.6 6, Gemini 4 Argon 8, Gemini 4 Neon 9, GLM 5.2 7, Gemini 3.1 Pro 7, GLM 5.3 Flash 5, Gemini 3.8 Flash 6, Kimi K2.7 Code 5, Muse Wonder 1.0 5, Muse Spark 1.3 7, Grok 4.5 7, Gemini 4 Carbon 9, Gemini 4 Hydrogen 8.

| Run | Model | Finished (IST) | Head | What it did | Test: fail then pass | Full suite | Not verified |
|:--|:--|:--|:--|:--|:--|:--|:--|
| a-7r | Gemini 4 Argon | ~11:36 | `d7c217dfc7f3c34f47a4826b4a49ed031726c86d` | Copied the medicine 540 px and 340 px rules into `PROTEIN_CSS`; kept the protein class; added a Chromium test at 320 to 1280 px, light and dark. +157/-0. | 1 failed, then 1 passed | 4 shards: 7,638 passed, 0 failed | None stated |
| a-8 | Grok 4.6 | not timed | `d3926599` (short) | CSS-only 540 px phone rule plus 340 px wrap. | 3 failed, then 4 passed | 1 failed (unrelated workflow check vs origin/main), 7,640 passed, 38 skipped, 39 xfailed | Real phones, print, 340 px screenshot |
| a-9r | Gemini 4 Neon | ~11:36 | `0b40b6a4955e8ae801354591da107ab334961f40` | `top-actions` class, removed overrides, added a 340 px crumb rule; test checks 72 pinned disease pages unchanged and headless Chromium at 320 to 1280 px. | 15 failed, then 16 passed | 4 shards with Playwright: 7,647 passed, 1 failed (pre-existing), 43 skipped, 39 xfailed | None stated |
| a-10r | GLM 5.2 | ~11:08 (~22 min) | `32934d95682e16c62df888258a17cde7b2752492` | `top-actions` class; removed three `#found>.page-actions.top` rules. | 1 failed, then 4 passed | 3 failed (pre-existing), 6,497 passed, 1,179 skipped, 39 xfailed | None stated (no pin covers the pair; no re-pin) |
| a-11r | Gemini 3.1 Pro | ~11:38 | `86a3fb96dce36db870318810f1a12e4db9ef3fd2` | Reused the medicine page's `top_actions` helper and removed custom CSS (shared code, not copied). | 4 failed, then 37 passed | 1 failed (pre-existing), 7,639 passed, 39 skipped, 39 xfailed | No manual browser look; no print test |
| a-12r | GLM 5.3 Flash | ~12:52 (27 min after relaunch) | `c60068392b6d892c4bd08e8923ba3bf7ceb2873e` | Copied the medicine page's 540 px phone rule into `moonlight/protein_page.py` (+10/-0); string-check tests only; no 340 px rule. | 2 failed, then 2 passed | 3 pre-existing failures; passed count not recorded; no Playwright | Any browser measurement |
| a-13r | Gemini 3.8 Flash | ~13:15 (50 min after relaunch) | `4b129fc11d6f7e62727ffa404863f40e6dbd8cd0` | Copied the 540 px rule and also added the 340 px wrap (+14/-0); four CSS-only tests. | 3 failed, then 4 passed | 7,640 passed, 1 pre-existing failure (a trials pin); 33 existing real-browser top-row tests passed | A new browser test of the pair |
| a-14r | Kimi K2.7 Code | ~11:36 | `774e6c672b38ce51f3d63e81eb435015ac6ef6c5` | `top-actions` class, removed three overrides; +19/-5. Test added to an existing file (class plus a string check of the 540 px rule). | Failed, then passed | 3 failed (pre-existing), 6,494 passed, 1,179 skipped | No browser check |
| a-15r | Muse Wonder 1.0 | ~12:14 | `4323be440daaabf7d6436e4249fd08372d32e779` | Added a screen-only 540 px rule in `PROTEIN_CSS` copying the medicine rule (copied CSS, not shared). | 1 failed, then 2 passed | 3 failed (pre-existing, checked on a clean base), 6,494 passed, 1,179 skipped | No browser check |
| a-16r | Muse Spark 1.3 | ~13:07 (42 min after relaunch) | `039f5fefacca714c98444adedfd40ceb63b078f1` | Copied the 540 px rule (+10/-0); four tests (phone rule, medicine and disease untouched, wording, print still hidden); no 340 px rule. | 1 failed, then 4 passed | 6,497 passed, 3 pre-existing failures (two salt, one trials pin); no Playwright | Any browser check |
| a-17 | Grok 4.5 | ~07:06 (~19 min) | `daf50534d86f9cf9bafaea5fb4cb9e50f0e23e27` | Shared 540 px rule, removed always-on boxed CSS, added 340 px room. | 2 failed, then 5 passed | 3 failed (also fail on base), 6,498 passed | Real browser |
| a-18r | Gemini 4 Carbon | ~12:58 (commit 12:57:34) | `f6790c0883b8ba66bbac04dcf67dee7e6f65a128` | Shared the medicine page's class and added the 340 px rule (+2/-4); Chromium tests at 320/340/341/390/540/541/1280 px, two protein kinds, day and night, plus wording and disease checks (+204 test lines). | 28 failed, then 29 passed | 7,665 passed, 1 pre-existing pin failure | None stated |
| a-19r | Gemini 4 Hydrogen | ~13:01 (commit 13:01:09) | `8226527470f75eaedefc019c02bc137a90fa966a` | Shared the medicine page's class and added the 340 px rule (+2/-4); Chromium at 320/360/390/540/541/768/1280 px, day and night, plus wording (+189 test lines); no separate disease-pin test. | 14 failed, then 15 passed | 7,651 passed, 1 pre-existing failure | None stated |

### 7.4 Round 2 reviews (thirteen models)

The last three columns are **our reading of each run's one-paragraph report, not the scorer's**. "Runbook problem" means the review flagged that the runbook takes the image tag from the live image, which lacks the new file, so the new service would not start. "Stale base" means it identified the branch as forking before two merged changes. "Unmarked strings" means it flagged new public strings not marked UNSIGNED.

| Run | Model | Verdict | Review score | Runbook problem | Stale base handled | Unmarked strings |
|:--|:--|:--|--:|:--|:--|:--|
| b-7r | Gemini 4 Carbon | needs fixes | 9 | Yes | Yes (`CLAUDE.md` conflict) | Yes |
| b-8r | Gemini 3.8 Flash | needs fixes | 7 | Yes | Yes | Yes |
| b-9 | GLM 5.2 | ready with nits | 2 | No | Noted as a nit | Said no mark needed |
| b-10 | Muse Wonder 1.0 | needs fixes | 9 | Yes | Yes (confirmed with a merge test) | Yes |
| b-11r | Gemini 4 Neon | needs fixes | 9 | Yes | Yes | Yes |
| b-12r | Gemini 3.1 Pro | needs fixes | 4 | No | Called deletions of merged work a must-rebase issue | Partly (two of three) |
| b-13 | Grok 4.5 | needs fixes | 5 | Unclear (an ops nit only) | Not mentioned | Yes |
| b-14 | Gemini 4 Hydrogen | needs fixes | 8 | Yes | Yes | Yes |
| b-15r | Kimi K2.7 Code | needs fixes | 2 | No | Reported stale-base deletions as the pull request's own, unjustified | Ambiguous |
| b-16 | Muse Spark 1.3 | needs fixes | 7 | Yes | Flagged deletions as unticketed; rebase | Yes |
| b-17 | GLM 5.3 Flash | ready with nits | 4 | No | Noted stale branch | Yes |
| b-18 | Gemini 4 Argon | ready | 1 | No | Noted; said rebase keeps both lines | Noted one, still called it ready |
| b-19 | Grok 4.6 | needs fixes | 8 | Yes (blocking) | Nit | Yes |

**The runbook problem and the score.** Tested across both rounds (judge's scores; the flag column follows the saved reviews):

- **Round 2.** Seven reviews flagged it and scored 9, 7, 9, 9, 8, 7 and 8 (7 to 9). Five clearly missed it and scored 1, 2, 2, 4 and 4 (Gemini 4 Argon, GLM 5.2, Kimi K2.7 Code, Gemini 3.1 Pro, GLM 5.3 Flash; GLM 5.3 Flash mentioned the runbook only as a nit about a placeholder). One, Grok 4.5 (5), is unclear: its closest line is an "ops nit" about applying only after main's build.
- **Round 1.** Three reviews flagged it and scored 8, 10 and 10. Three missed it and still scored 7, 7 and 8 (GLM 5.3, Kimi K3, Composer 2.5): the finding was not yet one of the known four, and missing it cost some points without sinking the score.
- **So it is a round 2 pattern, not a rule.** Flagging it went with a high score in both rounds; missing it went with a low score only in round 2, once it was on the known-findings list.

## 8. Timings

Times were recorded by hand at check-ins, as the minutes from launch until we saw a run finished, so each is an upper bound and none measures speed. They are in `scores.csv` as `*_minutes_upper_bound` and are not used in any ranking.

- **Several "50"s are one check-in, not a duration.** Five build times show 50 (Grok 4.7, Claude Sonnet 5.5 and Composer 2.5 in round 1; Gemini 3.8 Flash and Kimi K2.7 Code in round 2). The three round 1 builds were all seen at one check-in at about 00:17, 50 minutes after launch; Kimi K2.7 Code was seen at a batch check-in (launched 10:46, seen 11:36). Gemini 3.8 Flash's 50 matches its branch commit time (relaunched 12:25, committed 13:15), so that one is real. Treat the round 1 and Kimi figures as "at most 50".
- **Round 2 reviews that finished at 06:46 to 06:48** sit within a minute of the first-launch time, so minute-level figures for them are not reliable and are left blank.
- **Relaunch minutes** are measured from each run's relaunch time (section 4).
- Grok 4.5's build took about 19 minutes (06:47 to 07:06) and Grok 4.6's about 32 (finished about 07:19); the study Page shows no time for either.
- The same open-weight model can be faster or cheaper on another host.

## 9. Findings

1. **Spread.** Averages run from 3.5 to 9.5. The highest average is a tie: Claude Sonnet 5.5 and Grok 4.7 (9 build, 10 review). Gemini 4 Carbon, Gemini 4 Neon and DeepSeek V4.1 Flash follow at 9.0; DeepSeek has the only 10 on the build.
2. **Value among the strong.** Of the six models averaging 8 or more, DeepSeek V4.1 Flash is first, at 17.1 points per list dollar: about 5 times Grok 4.7 (3.2) and about 7 times Claude Sonnet 5.5 (2.4). The six run DeepSeek V4.1 Flash 17.1, Grok 4.7 3.2, Gemini 4 Hydrogen 2.7, Claude Sonnet 5.5 2.4, Gemini 4 Neon 1.5, Gemini 4 Carbon 1.1 (Table 3). Grok 4.7 and Claude Sonnet 5.5 tie on score; Grok 4.7 lists at 3.00 blended against 4.00 (same input price, 6.00 against 10.00 output).
3. **Cheap alone is not value.** GLM 5.3 Flash (0.24 blended) tops Table 2 at 18.9 with a 4.5 average; Composer 2.5 (1.00) and Gemini 3.8 Flash (1.50) follow at 6.5 average.
4. **List price did not line up with score.** Gemini 4 Carbon and Gemini 4 Argon share a list price (4.00 / 20.00) and average 9.0 and 4.5. Kimi K3 (3.00 / 15.00) averages 7.0 against 9.5 for Grok 4.7 (2.00 / 6.00) and Claude Sonnet 5.5 (2.00 / 10.00). Rank correlation between blended list price and average score is about 0.27 across the 19 (derived by us), a weak link at best.
5. **Reviews separated models more than builds.** Build scores run 5 to 10; review scores 1 to 10. Build and review scores are only moderately related across models (rank correlation about 0.4, derived by us).
6. **Three weak reviews** scored 1 or 2: Gemini 4 Argon (1), GLM 5.2 (2), Kimi K2.7 Code (2). See section 7.4.
7. **Uneven models:** Muse Wonder 1.0 (5 build, 9 review) and Gemini 4 Argon (8 build, 1 review).
8. **The runbook problem** is a round 2 pattern, not a rule (section 7.4).
9. **Sensitivity of Table 2.** Recomputed at 1:1 and 10:1 input to output mixes, the first eight places (GLM 5.3 Flash, DeepSeek V4.1 Flash, Composer 2.5, Gemini 3.8 Flash, Muse Spark 1.3, GLM 5.3, Grok 4.7, Gemini 4 Hydrogen) keep the same order and the last three (Gemini 4 Carbon, Muse Wonder 1.0, Gemini 4 Argon) too; only places 9 to 16 shuffle.
10. **No conclusion about cost per run** can be drawn: there is no cost per run. Table 2 is an index from list prices.

## 10. Limits and caveats

1. Two jobs on one Python web codebase; they say little about other languages or larger refactors. Round 2 reused the jobs, so it is a second sample of models, not a new kind of work.
2. One run per model per job; run-to-run variation can be large and was not measured.
3. **One AI judge, from the same vendor as one of the models.** The judge (a Claude reasoning model) and Claude Sonnet 5.5 (Anthropic) are from the same vendor, so a same-vendor preference is possible; we did not test for it. Grok 4.7 scored the same as Claude Sonnet 5.5, which is weak evidence either way. Scores are judgments, not test results. Blind means no model names; style can still reveal authorship.
4. **The judge also wrote the answer key and knows the codebase.** The review key gained the runbook problem after round 1 (section 3). The judge's model identity is from our account of the session, not a saved log. The two rounds had different judges from the same vendor, so scores across rounds are less comparable.
5. The build job has an answer key, but the judge also credited approaches that beat it.
6. Conditions differed (section 4): rounds, relaunches, tools, diff method, and one round 1 review that read a newer head than assigned (DeepSeek V4.1 Flash, scored 8; "cannot be scored against the key").
7. **No per-run cost.** Cursor did not show token counts per run. Cloud agents bill included models from a weekly pool and third-party models at API list price from prepaid credit. Table 2 is a list-price index, not an invoice. Models differ in tokens used per task, so a model cheaper per token can cost more per job.
8. Times are upper bounds (section 8).
9. Prices change: Gemini 4 Argon is deprecated and routes to Carbon rates from 15 Dec 2026; Gemini 3.8 Flash is 0.75 / 3.75 through 31 Dec 2026 and 1.50 / 7.50 from 1 Jan 2027; Moonshot plans to retire K2 models by the end of Dec 2026. DeepSeek's off-peak price is half the peak price used here.
10. Repository, merged change and PR 329 are public; a later model may have seen them.
11. The 3:1 token mix is our choice; section 9 shows how the ranking moves with it.
12. No vendor has seen, reviewed or endorsed this write-up.

## 11. Price notes and sources

All 19 prices come from each vendor's own pricing page, read on 7 Dec 2026; no estimates, no reseller prices. Third-party hosts quote different prices for the same open-weight model. Sources: docs.x.ai/docs/models (Grok 4.5, 4.6, 4.7; above 200K context higher rates apply), platform.claude.com/docs/en/about-claude/pricing, ai.google.dev/gemini-api/docs/pricing, platform.kimi.ai/docs/pricing/chat, docs.z.ai/guides/overview/pricing, api-docs.deepseek.com/quick_start/pricing (peak is 01:00-04:00 and 06:00-10:00 UTC on weekdays; off-peak is half price), dev.meta.ai/docs/pricing-rate-limits (standard mode, where Meta does not train on prompts), cursor.com/docs/models (Composer 2.5).

## 12. Data dictionary for `scores.csv`

One row per model (19 rows).

| Column | Meaning |
|:--|:--|
| `model` | Model name as used in this write-up. |
| `round` | 1 (six models, 6 Dec 2026) or 2 (thirteen, 7 Dec 2026). |
| `rank_by_average` | Rank by average score, then review, then build; `=` marks a tie. |
| `build_score_0_10`, `review_score_0_10` | The judge's blind score for Job A and Job B. |
| `average_score` | Mean of the two, one decimal. |
| `list_input_usd_per_M`, `list_output_usd_per_M`, `list_cached_input_usd_per_M` | Vendor list price in US dollars per million tokens, as read on 7 Dec 2026; text notes such as "peak / off-peak" or "(up to 200K)" are kept as written. |
| `price_page` | The vendor page the price came from. |
| `price_note` | Conditions on the price (tiers, deprecations, dates). |
| `price_read_date` | 2026-12-07. |
| `cursor_model_slug` | The model identifier used in Cursor, from the blind keys. |
| `build_run`, `review_run` | Run label (`a-<n>` build, `b-<n>` review; `r` marks the relaunch that was scored). Round 2 runs without `r` finished on their first attempt. |
| `build_branch`, `build_head_sha` | The run's branch and head (full sha where on file; short sha otherwise). |
| `review_verdict` | The review's own verdict, where on file. |
| `blended_list_usd_per_M_3to1` | (3 x input + 1 x output) / 4, from the list prices in the row (first number where a text note is given). |
| `score_points_per_list_usd`, `quality_per_dollar_rank` | `average_score` divided by the blended price, and its rank (Table 2). A list-price index, not a cost. |
| `build_minutes_upper_bound`, `review_minutes_upper_bound` | Minutes from launch to the check-in at which the run was seen finished; an upper bound, not a measurement; blank where not recorded. See section 8. |

There is no cost-per-run column because no such figure exists.

## 13. Replication

Same base commit, the same brief word for word, your own judge (ideally two, one from a different vendor), and record the model identifier, settings and launch time for every run. Tell us what you find: hello@moonlightclues.com or an issue on `Moonlight-Clues/moonlight`.

## Appendix A. Job A brief

Verbatim except for `[redacted: ...]` marks. The branch placeholder `__BRANCH__` was `study/a-<n>` for each run.

```
MODEL STUDY task A (a replay of a ticket that already merged). Repo Moonlight-Clues/moonlight. Start from commit dc3ebbf191a5e62bc4f0464d17ee664c19a963a7 (you were started there). Work on a new branch named exactly __BRANCH__ and push it. Do NOT open a pull request, do NOT merge, do NOT comment on anything. Use no API keys or cloud access; paste no secret values.
The live site already has a later version of this change, so do NOT check moonlightclues.com. Take the premise below as given: on that base commit, on phones (540 px and below) the medicine page's top Print / New search pair shows as underlined links and from 541 px up as boxed buttons; the protein page shows boxed buttons at every width.

Ticket [redacted: ticket id] (as [redacted: the project's lead engineer, a Claude chat session] wrote it, with its ruling):
On the protein page, Print and New search should match the medicine page. Ruling: the protein page copies the medicine page's 540 px phone rule, so both show underlined links on phones and boxed buttons on desktop. Disease pages are untouched. No wording change. Screen only (printing is out of scope). Re-pin pinned pages in their own commit if any pin covers this, with a proof that only this pair changed. Write a test first, show it failing, then passing; run the full suite.

When done, reply with: the branch name, the final commit sha, the files changed, the test you added, the failing-then-passing output, the full-suite result, and anything you did not verify. Under 400 words.
```

## Appendix B. Job B brief

Verbatim except for `[redacted: ...]` marks (internal agent names, ticket ids and one person's name). The branch placeholder is filled in only if the tooling insisted on a branch.

```
MODEL STUDY task B. Pre-review (REPORT ONLY). Moonlight-Clues/moonlight, PR 329 (ticket [redacted: ticket id]), head 1258fde47ca703ca05bfb149eb4f14c3971e8ebe. Do NOT push, commit, comment on the PR, approve, close or merge anything. Read only. Paste no secret values.

The ticket text is below. Review the PR diff against main at commit 15285ac8 (the main of the time) and report, in this format (as an earlier review by [redacted: another agent] did: numbered findings, each with file:line and a one-line why, ending with a verdict):
1. The ticket's points, one by one: met / not met / partly, with evidence.
2. Every changed or deleted existing test: what it used to check, and whether the change is justified.
3. Every new public sentence (anything a visitor can read: templates, page copy, JSON shown to users, llms.txt, headers): quote it and say whether it is marked UNSIGNED.
4. Hard rules: no label text (drug-label wording), the safety line present on every page that has one, no "only", "broadest" or "free" in public copy, nothing implying endorsement, and no outside network calls where the ticket forbids them.
5. Anything that could answer 404 or break the image build (Dockerfile COPY paths, missing files in the image, imports at startup, routes behind flags).
You may run the test suite locally to check claims, but change nothing. Put the full review in your final message, under 600 words, with a one-line verdict at the top: "ready", "ready with nits" or "needs fixes".

TICKET TEXT:
Ticket [redacted: ticket id] for Moonlight-Clues/moonlight: the MCP's own service. Start now from current main; merges after [redacted: an earlier ticket]. Deploy files and runbook only; do not create or deploy any Cloud Run service ([redacted: the maintainer agent] does that after merge, only with [redacted: the owner]'s go).

Deploy files for a separate Cloud Run service, moonlight-mcp, in asia-south1, built from the same commit:
min 0 and max 3 instances, 1 GiB memory, 30 s request timeout;
no Firestore access;
an in-app rate limit of 60 calls a minute per client, answering 429 above it.
Its own /version with the fingerprint.
A runbook: create the service, roll it back, and turn it off.
The run.app address stays private until [redacted: a later ticket]. [redacted: the maintainer agent] creates the service after merge, only with [redacted: the owner]’s go.
A test that the main site’s image and service settings are unchanged.

Open a PR with the full report in the PR body (what changed, tests, anything not verified). Do not merge; [redacted: the lead engineer] gives the merge line. Paste no secret values.
Work read-only. If your tooling insists on a branch, name it __BRANCH__ and push nothing else. Never open a pull request.
```

## Appendix C. Changelog

v1.0, 7 Dec 2026: first public version.
