# 19 coding models on two real jobs

**Best score, and best score per list-price dollar.** By Shreshth Dugar and Kashish Dugar, 7 Dec 2026. Kashish builds Moonlight with her father; her builder log: https://kashishdugar2017.github.io/moonlight/

We run fleets of coding agents on a real codebase and wanted to know which models give the most for the money. We gave the same two jobs (a build and a pull-request review) to 19 models in Cursor cloud agents. The study was designed with Claude Fable 5.2. The judge was a Claude reasoning model: Claude Fable 5.2 in round 1 and Claude Opus 5.5 in round 2, which scored blind from letter labels. AI agents did the runs and the scoring.

**No per-run cost was measured.** Cursor showed no token counts per run, so the dollar ranking uses vendor list prices (read 7 Dec 2026). The judge is a Claude model and Claude Sonnet 5.5 is one of the 19 models: a same-vendor preference is possible and was not tested. The two rounds had different judges from the same vendor, so scores across rounds are less comparable.

## Overall quality

Build and Review are out of 10; Average is their mean; ties share a rank.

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

## Score points per list-price dollar

Average divided by blended list price, where blended = (3 x input + 1 x output) / 4 in US dollars per million tokens. A list-price index, not a cost per run.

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

## Read

| Version | File |
|:--|:--|
| One-page synopsis | [synopsis.pdf](synopsis.pdf), [synopsis.md](synopsis.md) |
| Paper (4 pages) | [paper.pdf](paper.pdf), [paper.md](paper.md) |
| Full technical version (every run, rubric, briefs) | [full.pdf](full.pdf), [full.md](full.md) |
| Data | [scores.csv](scores.csv), [blind_key.md](blind_key.md) |
| Changes | [CHANGELOG.md](CHANGELOG.md) |

## The testbed

Moonlight ([moonlightclues.com](https://moonlightclues.com)) is an open-source (MIT) site that puts public research on diseases, medicines and proteins on one readable page, with the source behind every card. It is for learning, never treatment advice. It has about 7,600 tests that CI runs as four parallel jobs with the network blocked, real-browser tests, and data built into checksum-pinned SQLite files.

## Licence and contact

Text and data in this folder: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Code in this repository: MIT. No vendor has seen or endorsed this. Corrections: hello@moonlightclues.com or an issue on this repository.
