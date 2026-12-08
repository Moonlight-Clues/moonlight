# AUDIT 1: code and build

Base: `main` at `9a59f38` (Merge pull request #257, 4 Dec 2026 11:02 IST). This is a report only. Nothing was fixed.

**Question:** after the burst of merges, what in the code and the build would hurt us first, and what is safe to leave?

**Merge count:** I count **72 first-parent commits on `main` from 2 Dec 00:00 IST to `9a59f38`**:
- 14 on 2 Dec, 49 on 3 Dec, 9 on 4 Dec (`git log --first-parent --format=%ad --date=short 9a59f38 | sort | uniq -c`).
- The ticket says 58. The difference is probably which hours are counted. The findings do not depend on the exact number.

**Severity scale (from the ticket):**
- **High:** a wrong medical fact, a broken deploy or a leaked key.
- **Medium:** a likely future break.
- **Low:** tidiness.

**How this was done:**
- I read the code myself. Four read-only helper agents (rules, security, code health, test quality) did the wider sweeps.
- I re-checked every finding that reaches the top 5, and all the High ones, against the files myself.
- One agent's "High" (the vutrisiran xfail, 3.9) is **downgraded** after I read its comment. The reason is given there.
- Commands and outputs are in section 8.

---

## 1. Build and deploy

The deploy is a **Cloud Build trigger on push to `main`**. It builds the `Dockerfile` and deploys to Cloud Run. The trigger's configuration is **not in the repo**: there is no `cloudbuild.yaml`, and `tests.yml:9` says "The Cloud Build deploy is not touched by this file". So anything about its machine, its queueing or its deploy flags was read from nothing (see Could not check).

| # | What | Where | Evidence | How bad | One-line fix |
|---|---|---|---|---|---|
| 1.1 | **Out-of-order deploys: the last build to finish wins, not the newest commit.** Builds for two pushes run at the same time. Whichever finishes last deploys and takes 100% of traffic. | The Cloud Build trigger (console). `check-deploy.yml:18-21` | `050f2cee` was merged at 09:00:33 and `e9b43739` at 09:00:40. The ticket reports that 050f2ce's build finished later and won. **In this case it was harmless:** `git diff --stat 050f2cee e9b43739` shows that e9b4373 only added `docs/DN1_display_names.md`, so the two images served the same files. Nothing stops the same race between two commits that change code. | **High** (an older build silently replaces a newer one) | In the deploy step, compare `$COMMIT_SHA` with `git ls-remote origin main` and skip the deploy unless they are equal. |
| 1.2 | **check-deploy proves "this fingerprint was seen once", not "this build is live now".** | `scripts/check_deploy.py:136-153` returns as soon as `/api/version` shows the fingerprint once. Nothing re-checks after the five checks. `check-deploy.yml:18-21` cancels the older commit's check when a newer push arrives. | In the race in 1.1, the newer commit's check can pass during the minutes its build is live. The older build then replaces it, and nothing goes red. | **High** (paired with 1.1) | Re-read `/api/version` after the five checks and fail if it changed. Add a scheduled job that compares live with `main` HEAD. |
| 1.3 | **The fingerprint does not cover everything the image serves.** It hashes only `moonlight/*.json`, `moonlight/*.py` and `web/index.html`. | `moonlight/version.py:24-29` | Not covered: `Dockerfile`, `requirements.txt`, `.dockerignore`, `scripts/build_pages.py`, `scripts/build_sitemap.py`, `scripts/build_disease_index.py` (these write pages.sqlite, the sitemap and the index), `moonlight/disease_search.sqlite` and `web/fonts/`. **34 of the 72 merges** changed no fingerprint input, so their check-deploy passes at once against the previous build. **4 of them changed the image** without changing the fingerprint: `ed0e3c9b` (Dockerfile), `b695dbd0` (Dockerfile, G10 sitemap), `134270b7` (.dockerignore) and `b7eb02d3` (build_pages.py, P4). For those, a failed build would have passed check-deploy. | **High** (a failed deploy reads as a pass) | Add the build scripts, Dockerfile, requirements.txt and `moonlight/*.sqlite` to `served_files`. Or have Cloud Build pass `$COMMIT_SHA` into the image and show it at `/api/version`. |
| 1.4 | **What check-deploy really checks:** five GETs. | `scripts/check_deploy.py:114-120` | The five: home contains "not medical advice" (3 words, not the full line); robots has `Disallow: /api/`; the DCMP search returns any match (**this asks Open Targets live**, so an Open Targets outage fails the deploy check); PAH `/api/clues` has 3 lists and a `recruiting` dict; `/corrections` holds its heading. **Not checked:** any `/disease/<slug>` page (pages.sqlite), `/diseases`, the sitemap, `/api/explain`, the full safety line, the night view, the trials or OT data release actually inside the image. | Medium | Add `/disease/pulmonary-arterial-hypertension` (status 200 and the full safety line) and `/diseases`, and check `release` in `/api/version` against `ot_pin.json`. |
| 1.5 | **No tests run on `main` after a merge.** `tests.yml` runs on `pull_request` and `workflow_dispatch` only. Each PR is tested merged onto the `main` it saw, so two PRs merged minutes apart are never tested together. | `.github/workflows/tests.yml:12-14` | With 49 merges on 3 Dec, many merges happened while other PRs were open. Cloud Build deploys whatever lands, with no test gate. | **High** (an untested combination deploys straight away) | Run `tests.yml` on `push: main`. Or turn on "require branches up to date before merging" / a merge queue. |
| 1.6 | **Dockerfile order** (NV1-FIX) is now tested. | `tests/test_dockerfile_order.py`, `tests/test_docker_context_g11.py` | `web/` is copied before `build_pages.py` runs (Dockerfile:39-41). The test checks that every `RUN python` comes after the `COPY` lines it needs. It reads text only: it does not build the image. | Low (safe to leave) | Optional: run `docker build` in CI on PRs that touch Dockerfile/scripts. |
| 1.7 | **Which pins are checked at build time.** | `moonlight/trials_fetch.py:121-158`, `moonlight/ot_fetch.py` | **Checked:** `trials_pin.json` (exact bytes, sha256, opens, run_date) and `ot_pin.json` (bytes, sha256, SQLite quick check, release inside). Any failure fails the build. **Not pinned:** `requirements.txt` is all `>=`, so every build installs the newest FastAPI, Starlette and uvicorn (today fastapi 0.165.1, starlette 1.10.0); the base image `python:3.13-slim` is a tag, not a digest; the actions in workflows are tags, not SHAs; `pip install duckdb`/`pyarrow` and `npm install -g playwright` in workflows have no versions. | Medium (a new upstream release can change the live site with no code change) | Add a `requirements.lock` with hashes, pin the base image by digest and pin actions by SHA. |
| 1.8 | **Rollback today has no runbook.** | No `rollback`, `update-traffic` or `to-revisions` in any `.md` (grep) | **Path A:** in the Cloud Run console, send traffic to an older revision. Likely about 1–2 minutes, but the next merge to `main` deploys over it, and nothing records that a rollback is in force. **Path B:** `git revert` and merge. That takes the PR suite (20 min on 4 CPUs here; CI splits it in two), then a full Cloud Build (unknown; check-deploy allows 35 min "because a pages build is long", `check-deploy.yml:35`). Roughly an hour, unmeasured. Path B **fails** for any target whose `trials_pin.json` names the overwritten 3 Dec file (see 2.1). Feature switches (`SITEMAP_ENABLED`, `STRUCTURED_DATA_ENABLED`, `DISEASE_ADDRESS_REDIRECTS`, `CANONICAL_HOST`, `PROXIES_IN_FRONT`, `FIRESTORE_DB`) live only on the Cloud Run service, not in git. | **High** (no safe, fast, documented way back) | Write a one-page runbook for Path A, and pause the trigger while a rollback is in force. Keep the switches in a checked-in `service.yaml`. |
| 1.9 | Python version drift between jobs | `Dockerfile:6` 3.13; `tests.yml` 3.13; `check-deploy.yml` / `smoke-live.yml` 3.12 | The two 3.12 jobs only run `requests` scripts. | Low | Use 3.13 everywhere. |

## 2. Data safety

| # | What | Where | Evidence | How bad | One-line fix |
|---|---|---|---|---|---|
| 2.1 | **The trials publish overwrites a dated bucket path. This has already happened.** | `scripts/publish_trials.py:332` `gcloud storage cp <file> gs://…/trials/<run_date>/trials.sqlite` (no `--no-clobber`, no `--if-generation-match=0`). The same pattern for OT: `scripts/build_ot_copy.py:741`. | Two different files were published at **the same path** `trials/2026-12-03/trials.sqlite`. Branch `trials-pin-2026-12-03` pins sha256 `a5c4871f…` (55,578,624 bytes; merged as `cbba1afa`). Branch `trials-pin-2026-12-03-b` ("run #18, by hand") pins `31125b04…` (55,169,024 bytes; merged as `ff6d788a`). **Effect:** every commit from `cbba1afa` up to (not including) `ff6d788a` now names a file that is no longer there. Rebuilding or reverting to any of them fails at `trials_fetch` (the sha256 check), unless bucket object versioning is on (could not check). Between the second upload and the merge of `ff6d788a` (the upload, at some time before the pin commit `a2a9e23c` at 18:30 UTC on 3 Dec, to the merge at 18:41 UTC), every `main` build would also have failed. Running ot-copy again for 26.09 would break **every** commit pinned to 26.09 in the same way. | **High** (broken deploys and broken rollbacks) | Upload with `--if-generation-match=0`, or put the run number in the path (`trials/<date>/<run_id>/`), and turn on bucket object versioning. |
| 2.2 | **pin-pr when the branch already exists.** | `refresh-trials.yml` pin-pr step (`git ls-remote --exit-code --heads origin "$branch"`) | If `trials-pin-<date>` exists, the job fails with a clear `::error::` and overwrites nothing. That is safe, **but the file is already published**, so 2.1 has already happened by the time this check runs. The `-b` branch on 3 Dec was made by hand for exactly this reason. Note: both `origin/trials-pin-2026-12-03` and `origin/trials-pin-2026-12-03-b` still exist, so a re-run on that date would stop again. | Medium | Check for the branch **before** uploading (in `refresh`), and use `trials-pin-<date>-<run_number>` as the branch name. |
| 2.3 | **If the bucket or a pinned file disappears.** | `trials_fetch.py:121-158`, `ot_fetch.py` | **The running site:** unaffected. Both files are baked into the image at build time, and the app never reads the bucket at run time. **The next build:** fails at `RUN python -m moonlight.trials_fetch` (or `ot_fetch`). That is the safe direction (the live site stays as it is), but **no deploy of any kind is possible**, hotfixes included, until a new file is published and pinned. The weekly job reads `trials/latest.json` over public HTTPS, and a 404 is treated as "first run" (`refresh-trials.yml` header). So an emptied bucket makes the gates compare against the old in-repo file rather than fail. | Medium | Keep a second copy (another bucket, or a GitHub release asset) and let the fetch fall back to it with the same sha256 check. Make a 404 on `latest.json` fail unless an input says "first run". |
| 2.4 | **Places that still call Open Targets live** (list only; the 26.12 path is ticket OT26). | | **App, at run time:**<br>• `fetch._send` (`fetch.py:429-433`), reached by:<br>• `/api/search` → `fetch.search_diseases` and `search_matches` (`api.py:1440-1443`). Every search.<br>• `translate.did_you_mean` → `fetch.search_matches` for each Gemini guess (`translate.py:221`).<br>• `fetch.fetch_disease` and `fetch_family` (always live, `fetch.py:32-33`), e.g. `/?disease=` og:title (`api.py:1081-1095`) and every `/api/clues`.<br>• `/api/clues` for any disease the copy does not hold: `fetch.choose` → `LIVE` (`fetch.py:710-712`), which covers targets, paths and lists.<br>• `fetch_drug_facts` outside a copy page (`fetch.py:1520-1550`).<br>• `fetch.data_version()`, re-read hourly (`fetch.py:436`).<br>**Scripts:**<br>• `scripts/build_names.py:33`<br>• `scripts/probe_schema.py:29`<br>• `scripts/source_record_study.py`<br>• `scripts/check_deploy.py` / `smoke_live.py` (indirectly, through the live site's DCMP search)<br>**Build-time bulk downloads** (ftp.ebi.ac.uk, not GraphQL): `build_ot_copy.py:56`, `build_trials.py:121-123` (hard-coded to 26.09). | Info | – |

## 3. Tests

**Total:** 6,170 tests collected in 189 `tests/test_*.py` files.

**Clean full run** (fresh full clone at `9a59f38`, Python 3.13.18, requirements installed fresh, Playwright present, outside network blocked as in CI, 4 CPUs): **6,161 passed, 2 skipped, 7 xfailed, 0 failed, in 1,218.5 s (20 min 18 s)**. The slowest steps are browser fixtures (75 s each for `test_tab_counts_g16` and `test_meta_synonyms_count_d2i` setup).

### 3a. Tests that fail or skip on a clean full clone at 9a59f38

| # | Test | Result here | Cause | How bad | One-line fix |
|---|---|---|---|---|---|
| 3.1 | `test_engine.py` parallel tests (`test_at_most_15_proteins_are_fetched_at_once`, `test_parallel_gives_the_same_clues_in_the_same_order_as_one_at_a_time`, `test_engine.py:212`) | Passed in my full run. A helper reproduced them **failing 4 of 5 runs under CPU load** (`assert 11 == 15`). | A test bug that depends on timing. `SlowOpenTargets` relies on `time.sleep(0.03–0.05)` gaps. `engine._in_lanes` (`engine.py:834-867`) starts lane n+1 only after lane n has started, so on a busy runner the early lanes finish first. The engine is correct. | Medium (flaky red trains people to re-run and ignore) | Use `threading.Barrier(n, timeout=5)` instead of sleeps. |
| 3.2 | `test_broad_groups.py::test_the_put_back_helper_gives_the_page_without_the_list[MONDO_0009061]` (`:224-229`) | Passed in my full run. A helper reproduced **8 of 16 parameters failing** once `fetch._version` was set before the test. | A test bug: state leaks between tests. `api.clues` reuses a kept answer whenever `fetch.remembered_version()` is set (`api.py:1485-1493`). Conftest clears the kept answers but not the version, so the second call (`broad=[]`) gets the first answer back. Which parameter fails depends on test order. Production is unaffected (the hand list does not change at run time). | Medium | Call `fetch.forget_version()` in the per-test conftest fixture, or `api.forget_answers()` between the two calls. |
| 3.3 | `test_source_links_2_60.py::test_only_that_one_line_of_limits_json_differs_from_c5cb017` | **Fails in a shallow clone** (I ran it: `1 failed` with `--depth 1`). Passes with full history and in CI (`fetch-depth: 0`). | It runs `git show c5cb017:moonlight/limits.json` with `check=True` (`:172-174`). Agent sessions start as shallow clones (this one did), so agents see a red test that is not real. | Low | Save the old `limits.json` as a fixture. |
| 3.4 | `test_disease_index_ix1_real.py:293` | **SKIPPED**, "needs axe-core". It skips in CI too: `tests.yml` never installs axe-core. | So the index's accessibility check has never run in CI. | Medium | Add `npm install -g axe-core` to `tests.yml`. |
| 3.5 | `test_first_approved_japan_2_69.py:225` | **SKIPPED**, "New Bot has added approval_type to vonoprazan". | The test switches itself off when the data changes, so the check it guards is no longer run. | Medium | Assert the new state instead of skipping. |
| 3.6 | 7 xfails: `test_salt_parents_pins_3_23.py:156-158` (strict) and others | XFAIL | See 3.9. | – | – |
| 3.7 | About 78 "needs node with playwright" skips in 66 files | Ran (Playwright present). | They skip silently on any machine without Playwright (most agent sessions). CI checks for Playwright first (`tests.yml`), so CI is safe. | Low | Make conftest fail instead of skip when `CI=true` and Playwright is missing. |

### 3b. Tests that pass for the wrong reason (sample of 20 old tests)

**Method:** the 20 oldest `tests/test_*.py` files by the date of the commit that added them (`git log --diff-filter=A`), and the first `def test_` in each.

**Result: 13 good, 2 good with a caveat, 4 stale, 1 wrong-reason (proven by mutation).** Extrapolating this from 20 to 6,170 would not be sound. It is a sample.

- **Wrong reason, proven:** `test_design_pass.py::test_old_medicines_new_questions_is_gone` checks only that some text is *absent*. The `page` fixture never checks the status code.
  - With the `/` route renamed in a scratch copy, this test **still passed** while its neighbours failed.
  - The same fixture shape (`TestClient(...).get("/").text` with no status check) is used in `test_guide_and_front_page`, `test_umami`, `test_condensed_guide` and `test_small_words`.
  - **Medium.** Fix: `assert response.status_code == 200` in each such fixture.
- **Stale (4):**
  - `test_cli::test_safety_line_is_in_claude_md_word_for_word`: `cli.py` is not in the image.
  - `test_family::test_the_saved_files_were_made_with_the_questions_fetch_asks` and `test_narrower_box::…same name`: they compare against an old query rebuilt inside the test (`list_question_before_2_17`). So they prove where the fixtures came from, not what the code does.
  - `test_approval_proof::test_the_list_question_asks_for_each_reports_stage_by_its_live_name`: asserts on a query constant that production no longer sends as written (it uses the copy or the `for_new_api` rewrite).
  - **Low.** Fix: rename them to say what they check, or re-record the fixtures.
- **Good with a caveat (2):** `test_engine::test_five_proteins_together_give_16_2_6_12` and `test_golden::…sildenafil…` are real checks, but only of the live-fallback setup. See 3.8.

### 3c. Gaps

| # | What | Where | Evidence | How bad | One-line fix |
|---|---|---|---|---|---|
| 3.8 | **Most tests run a different setup from the one that ships.** | `tests/conftest.py` | Every test starts with no Open Targets copy (`NO_OT_COPY`), no `pages.sqlite`, and the hand lists `approval_years`, `salt_parents`, `wider_labels` and `pmda_summaries` forced empty, unless a test turns them on. Production reads the copy and serves `/disease/` from `pages.sqlite` with every list on. Only a few newer files (`test_pages_p4`, `test_one_source_g17`, `test_disease_page_p6`) build a small copy. | Medium | Add one end-to-end test: build `pages.sqlite` from the P2 test copy with every hand list on, and compare the golden PAH page. |
| 3.9 | **Known wrong grouping parked as an expected failure** (agent said High; I downgrade it). | `tests/test_salt_parents_pins_3_23.py:131-158` | VUTRISIRAN SODIUM drops off the amyloidosis page when the page is built **with no neighbouring diseases**: its parent's own-list stage is UNKNOWN, so the "unclear link" rule leaves the family out. The comment at `:138-139` says that **"with the neighbours (the real page) vutrisiran sits in the narrower-disease box and the proof passes"**. So I found no evidence it is wrong on the live page. It is a rule edge that could bite another disease. | Medium | Decide the UNKNOWN-stage join rule with Kashish, then remove the xfail. |
| 3.10 | Medicine-selection functions with no direct test | `engine.diagnostic_by_hand`, `engine.discontinued_notes`, `engine.leave_out` | They decide which medicines show, and are only reached indirectly. | Medium | Add one direct test each, against the real JSON lists. |
| 3.11 | Things with no test at all | `scripts/check_fixtures.py`, `scripts/probe_schema.py`, `scripts/source_record_study.py` (developer tools). The deploy itself: Cloud Build config, `docker build`, the actual image. The Firestore cache against a real Firestore. | Every `moonlight/*.py` module and all 19 API routes are hit by at least one test. | Low (scripts); Medium (no image build in CI) | Build the image in CI on Dockerfile/scripts changes. |
| 3.12 | **Copy-checks without a unit test** | `disease_page.py:70` comment says "a test checks each is still there" | Box-label equality between `disease_page.py:81-94` and `index.html` is checked only by a Playwright test (`test_disease_page_p6.py:645`). | Low | Add a plain substring test. |

## 4. Code health

| # | What | Where | Evidence | How bad | One-line fix |
|---|---|---|---|---|---|
| 4.1 | **`approved_tab` is written but never read, and means something the page no longer shows.** Its docstring is stale. | `scripts/build_pages.py:37-38`, `:53`, `:127`, `:246`, `:394`, `:545`, `:584` | Computed as main + narrower + wider. The page counts the main list only since G16 (`disease_page.py:766`, `:1159`; `index.html:1886-1888`). The build proof table prints "Approved tab" as 12 for PAH while the page shows 11. Only `tests/test_pages_p4.py:261-333` read it. | Medium (a misleading build proof) | Drop the column and fix the docstring. The test change needs Kashish's OK. |
| 4.2 | Unused `datetime` import after SD1 | `moonlight/disease_page.py:37` | pyflakes. SD1 (`29705019`) removed `lastReviewed`, its last use. | Low | Delete it. |
| 4.3 | Other unused imports and locals | `scripts/build_pages.py:70` (`contextlib`), `:595` (`door`); `scripts/build_sitemap.py:23` (`shutil`); `scripts/publish_trials.py:67` (`Dict`) | pyflakes | Low | Delete them. |
| 4.4 | Dead constants | `disease_page.py:117` `CLUE_WORDS`, `:119` `LOADING`, `:338` `EU_REGISTER_COUNTRIES`; `disease_index.py:61` `X13`; `build_ot_copy.py:72` `DB_NAME` | vulture, then a grep: no reference anywhere | Low | Delete them. |
| 4.5 | Test-only code with no label | `engine.evidence_line` (`:807`), `engine.approvals_left_out` (`:1775`), `fetch.page_source` (`:728`), five `*_BOX_LABEL` constants (`engine.py:279-322`) and others | Only tests use them | Low | Add a "test-only" comment. |
| 4.6 | **Biggest functions** | `engine.sort_into_tabs` **280 lines** (`engine.py:1040`); `api._build_clues` 153 (`api.py:1512`); `engine.place_matched` 134; `fetch._list_families` 113; JS `draw()` in `index.html:1681` 249 | ast line counts | Medium (`sort_into_tabs` holds every medicine rule, so it is the riskiest edit in the repo) | Split it per tab, one rule per function, with the existing tests as the guard. |
| 4.7 | **Biggest files** | `web/index.html` 2,945; `engine.py` 2,692; `api.py` 1,836; `fetch.py` 1,573; `disease_page.py` 1,238 | `wc -l` | Low | – |
| 4.8 | **The night sheet is copied by hand in two places.** | `moonlight/corrections_page.py:250-259` (`_NIGHT`) vs `web/index.html:456-526` | The colours match today, but corrections writes literals (`#0D1626`, `#E9B45B`, `#79C7C2`) where index.html uses variables. The sun/moon script is read live from index.html (`corrections_page.py:262`), so it is a single copy. No unit test compares the two. | Medium | Read the night rules from index.html, as `disease_page.py:190` already does. |
| 4.9 | **Day CSS in /corrections has already drifted.** | `corrections_page.py` `_STYLE` vs `index.html` | `/corrections` uses `a{color:var(--teal)}` (#429D9A, about 3.2:1 on white, **below AA 4.5:1**). index.html moved to `--teal-text` (#2F7778, about 5.2:1) in G2/G3. `.wordmark`, `.safety-inner` and `body` also differ. | Medium | Use `--teal-text` for links in `_STYLE`. |
| 4.10 | Header and footer hand-copied in /corrections | `corrections_page.py:308-325` vs `index.html:894-895` | The tagline is guarded by a test (`test_corrections_page_2_66.py:356-358`). The footer has no test. | Low | Read them from index.html. |
| 4.11 | **Hand lists parsed by up to four separate loaders** | `corrections`, `approvals`, `limits`, `confirmed`, `withdrawals`, `pmda_summaries`: `engine.py` (`:1710`, `:1786`, `:1936`, `:2104`, `:2246`, `:2396`), `correction_ids.py:71`, `corrections_page.py:97`, and `build_pages.py:276` for corrections. `addresses.json` is parsed in 5 places. | Each loader filters and validates in its own way, so a test that patches one can pass while another disagrees. | Medium | Use one `load_list(name)` for everyone. |
| 4.12 | Small copies that match today | `SKIPPED` ids (`build_pages.py:97` vs `build_addresses.py:52`); the slug regex (`disease_page.py:1238`, `build_sitemap.py:37`, inline in `build_addresses.py:100`); the file-sha256 helper written 4 times; a second fingerprint routine at `build_pages.py:370` | Matching today; mostly no test compares them | Low | Import them from one place. |
| 4.13 | Safe to leave | The safety line (3 copies, all guarded by tests); evidence words (guarded by `test_gene_evidence`); the withdrawal line (one copy, `engine.py:333`); the `theme-color` meta tag (guarded); `combination_only.json`, which no code loads **on purpose** (`test_combination_only.py:107`) | | – | – |

## 5. Security and privacy

| # | What | Where | Evidence | How bad | One-line fix |
|---|---|---|---|---|---|
| 5.1 | **Keys: safe.** | `explain.py:404-421`; `Dockerfile:1-4` | `GEMINI_API_KEY` is read only from the environment and sent only as `x-goog-api-key` when it is set. It never goes in a URL, a log, an exception text, a cache key or a response. Errors carry only the status code (`explain.py:493-501`). No Gemini SDK. The model is chosen from the API's own model list (`explain.py:474-503`). No other secret env vars. Workflows use Workload Identity Federation, with no stored key. | Safe | – |
| 5.2 | **Search words reach the request logs.** | `Dockerfile:63` `exec uvicorn moonlight.api:app --host … --port …` | No `--no-access-log`, so uvicorn logs `GET /api/search?q=<what was typed>` and `/diseases/search?q=…` to Cloud Logging. Cloud Run's own request log also stores the full URL and the client IP, whatever the app does (platform behaviour; not seen, no console access). App code itself never logs the query. | Medium (privacy) | Add `--no-access-log`, and add a log exclusion or short retention for `/api/search` on Cloud Run. |
| 5.3 | **Search words are stored in the cache, in Firestore and on disk.** | `fetch.py:811-812` → `_post_json` → `cache.save("open-targets", …)` (`fetch.py:542`, `:554`); `cache.py:64` `FIRESTORE_KINDS = ("open-targets",)`; `cache.py:138` | On disk (`/tmp`, which is memory on Cloud Run) the record holds `"key": key_text`, the typed words in plain text. In Firestore the document id is a sha256 of the key, plus `saved_at` and the matches, so a common search can be recovered by hashing guesses. | Medium (privacy) | Keep the search query out of the disk and Firestore cache (memory only, with a size limit). |
| 5.4 | **What Umami receives.** | `web/index.html:2915-2943`; reused in `disease_page.py:1209`, `:1221-1225` and `disease_index.py:290` | Umami **Cloud** (`cloud.umami.is/script.js`), with `data-exclude-search`, `data-exclude-hash`, `data-do-not-track` and `data-before-send="moonlightVisit"`. The before-send hook drops custom events and sends only the first path segment (`/disease`, never the slug), the title "Moonlight" and the referrer's origin. **"No search text": true.** **"Country only": not true.** Umami Cloud receives the IP and User-Agent and works out country, region, city, browser, OS and device. The payload also carries screen size and language. The page line "No cookies. Never the disease or anything you type" (`index.html:873`) is accurate. `DECISIONS.md:58` ("which country they come from") is narrower than the truth. | Medium (the privacy claim is inaccurate) | Reword the claim, or self-host Umami with city lookup off. |
| 5.5 | Third-party script with no integrity pin and no CSP | `index.html:2943` | `crossorigin="anonymous"` but no `integrity=`. With no CSP, whatever cloud.umami.is serves runs with full access to the page. | Medium | Self-host a pinned tracker, or add SRI plus a CSP. |
| 5.6 | **No security headers at all.** | Middleware: GZip (`api.py:443`), `_HeadLikeGet` (`:470`), canonical redirect (`:483`) | No CSP, no **HSTS**, no `X-Content-Type-Options`, no `X-Frame-Options` / `frame-ancestors` (the report form can be framed), no `Permissions-Policy`. Referrer-Policy is set only as a meta tag. `docs/LOAD_BALANCER_HTTP_REDIRECT.md:3` says "written, not run", and `:147` says HSTS is not part of it. A CSP needs hashes or nonces, because index.html has inline scripts (`:511`, `:1030`, `:2918`). | Medium | Add one middleware: nosniff, `frame-ancestors 'none'`, Referrer-Policy and HSTS (1 year). Then a hash-based CSP. |
| 5.7 | Cost abuse: unchecked disease ids and per-instance limits | `api.py:1476` (`/api/clues` has no rate lane and no id check); `api.py:1081-1095` (`/?disease=`); `fetch.py:486-487` (a null disease is cached as "good"); `api.py:229` `MAX_A_MINUTE` is per instance and per IP; `api.py:1438` (every search starts a Gemini call) | Made-up ids each cost an Open Targets call and a Firestore write, and fill an unbounded `cache._memory`. N instances allow N times the limit, and there is no overall Gemini budget. | Medium | Check the id format before fetching, give `/api/clues` a rate lane, set a global Gemini cap, set Cloud Run max-instances and add a billing alert. |
| 5.8 | `/api/report` accepts any Content-Type | `api.py:1794` | A cross-site `text/plain` form can post JSON. Limited to 5 per 10 minutes per IP. No CORS middleware, which is correct. | Low | Require `application/json`. |
| 5.9 | Workflow supply chain | All workflows | Actions are pinned by tag. Unpinned `pip install duckdb requests` (`ot-copy.yml:57`) and `pyarrow` (`refresh-trials.yml:82`) run in jobs that later sign in to Google Cloud. The actionlint download **is** sha256-checked. Inputs are passed through `env:` and quoted. Permissions are minimal. | Low–Medium | Pin actions by SHA and pip/npm by version. |
| 5.10 | Dependencies with known CVEs | `requirements.txt` | `pip-audit -r requirements.txt` → "No known vulnerabilities found". The same result for the full resolved environment (fastapi 0.165.1, starlette 1.10.0, uvicorn 0.55.0, requests 2.34.2, httpx 0.29.0, google-cloud-firestore 2.34.2). **Caveat:** because nothing is pinned (1.7), this audits today's versions, not the ones inside the live image. The OS packages of `python:3.13-slim` were not scanned. | Safe today | Pin versions, then run pip-audit in CI. |
| 5.11 | Safe to leave | | SQL always uses `?` parameters. Server HTML is escaped (`disease_page.esc`). JSON-LD escapes `<`, `>` and `&`, so `</script>` cannot break out (`disease_page.py:974-978`). No `innerHTML` or `eval` in index.html. No open redirect, no path traversal (sitemap names are whitelisted). X-Forwarded-For is read from the trusted end. | Safe | – |
| 5.12 | Project id and load-balancer IP in a doc | `docs/LOAD_BALANCER_HTTP_REDIRECT.md:12-15` | Not secrets. Worth knowing if the repo is public. | Low | – |

## 6. Rules against code

| # | Rule | What the code does | How bad | One-line fix |
|---|---|---|---|---|
| 6.1 | **The known one: CLAUDE.md's older withdrawn rule, superseded by "Kashish's 4 Dec sheet".** | **I could not find the 4 Dec sheet in the repo.** `DECISIONS.md` ends on 3 Dec (`:169`). The only "4 Dec" texts are W209 (`disease_page.py:163`), SD1 and DN1, none about withdrawals. The code **matches CLAUDE.md:37-45 as written** (23/24 Nov, `DECISIONS.md:82`, `:89`): `engine.py:1013-1025` `_comes_back` returns `entry.approved and entry.regulator_record is True`; `engine.py:1162`; `engine.py:1171-1176` (the hand list never adds a withdrawn medicine); `engine.py:332-333` (the withdrawal line). So, if the 4 Dec sheet changes the rule, **neither CLAUDE.md nor the code has followed it yet**. Also, `DECISIONS.md:38` (15 Nov) is superseded but not marked as superseded. | **High if the sheet changes what is shown; otherwise Low.** Unknown which. | Record the 4 Dec sheet in DECISIONS.md, update CLAUDE.md, then a ticket to bring the code in line. |
| 6.2 | **CLAUDE.md:50-51** "Approved … in A to Z order. Never ranked." | **The default order is newest approval first.** `index.html:2081-2084` (`readOrder()` → `"newest"` unless `order=az`); `disease_page.py:706-709` (`_newest_first(main)`); the guide says "Newest approval first" (`index.html:759`). The API itself sorts A to Z (`engine.py:1033`). This came in with ticket 3.22 (`bba8880f`). No DECISIONS entry. | Medium (rule drift; date order is not a ranking, but the written rule says A to Z) | Record Kashish's decision and update CLAUDE.md, or change the default. |
| 6.3 | **CLAUDE.md:62** "Every result shows whether the medicine turns the protein up or down." | `trialBoxCard` (`index.html:2400-2407`, used for the more/new-in-trials boxes `:1724`, `:1726`) and `ctgovOnlyCard` (`:2549-2561`) remove the protein lines and the direction. The ClinicalTrials.gov-only card also removes the source. These cards may have no protein data, but the rule has no written exception. | Medium | Write the exception into CLAUDE.md, or show "Direction not recorded". |
| 6.4 | **CLAUDE.md:63** "each New clue says so once." | `dropRepeatedDirection` runs on `aboveCards` only (`index.html:1733`, comment `:2416-2418`). A clue in the folded opposite-way box can carry the unknown-direction note twice. | Low | Apply it to the box too. |
| 6.5 | **CLAUDE.md:64-65** "Gemini … never creates a disease, protein, medicine, link, ID or score", plus a grounding check. | **The grounding check is narrow.** Rule 4 (`explain.py:278-291`) only flags numbers and capitalised words in the middle of a sentence that are not in the facts. A lower-case disease or effect claim ("it is used for epilepsy", "it lowers blood pressure") passes Rules 1–7. Such text is shown and **cached** (`explain.py:699-703`). When the check fails it falls back to a code-built template, which is safe, but the template's own `problems` are never acted on (`api.py:1667-1673` drops them). No case of a wrong claim reaching the page was observed; this is what the check lets through. | **High** (it lets through exactly the kind of wrong medical fact the rule forbids) | Ground lower-case words too: every disease or effect word must come from the facts. Or allow only a fixed vocabulary outside the facts. |
| 6.6 | **CLAUDE.md:59-60** "Every page shows" the safety line. | The HTML pages all have it (home `index.html:535`; disease and index pages through `_shell`, `disease_page.py:1022-1024`; `/corrections` `corrections_page.py:63-64`). **Error responses do not:** no `exception_handler`, so `/anything-unknown`, sitemap 404s, 429, 502 and 500 return bare JSON `{"detail": …}`. | Low (JSON is not a page, but a person can land on a 404) | Add an HTML 404/500 handler for non-`/api/` paths that uses `_shell`. |
| 6.7 | **CLAUDE.md:68** "New words on the site … Kashish signs before they go live." | Words marked unsigned in the code are served on routes with no switch: `disease_page.py:130` (D-P words, "Unsigned"), `:142` (W107…), `:149-150` (W200-W208); `disease_index.py:5-11`, `:24`, `:37` ("AWAITING KASHISH", "Unsigned"). The `/disease/{slug}` and `/diseases` routes (`api.py:1284`, `:1341`) answer today. The `docs/reports/PAGE_DESIGN.md:3` status line says "W40 to W163 are still proposals, unsigned". Either the comments are stale or unsigned words are live. | Medium (a governance breach, not a medical fact) | Ask Kashish, then record the signatures and remove the markers, or hide the words. |
| 6.8 | **CLAUDE.md:82-83** the trials register is "approved, not built yet"; `:71` names only the GraphQL host. | The trials register is built and live (`trials.py`, `trials_fetch.py`, `build_trials.py`, `DECISIONS.md:117-133`). Open Targets data also comes from ftp.ebi.ac.uk parquet files and Moonlight's own copy (`ot_copy.py:3-5`). Other hosts not mentioned: storage.googleapis.com, Firestore, cloud.umami.is (allowed by `DECISIONS.md:58`). No other **fact** source was found. | Medium (it misleads every agent that reads CLAUDE.md) | Update the "Data and network" section. |
| 6.9 | **CLAUDE.md:22-28** pipeline of six modules and "one static HTML page". | Most rules live in `engine.py` (2,692 lines); `filter.py` is 65 lines. Unlisted modules: `ot_copy`, `ot_fetch`, `trials*`, `match`, `disease_page`, `disease_index`, `disease_search`, `corrections_page`, `reports`, `cache`. Three server-rendered page modules. Build artefacts `pages.sqlite` and `trials.sqlite`. Also "Sidha's designed page" (CLAUDE.md:28) vs "Mumma's designed page" (`DECISIONS.md:25`). | Low–Medium | Update the pipeline section. |
| 6.10 | **CLAUDE.md:99-100** "Each module makes its HTTP calls through one small function." | True everywhere except `cache.py`, which reaches Firestore through `reports._get_client()` (`cache.py:182`, `:190`, `:213`). | Low | Give `cache.py` its own one function. |
| 6.11 | **CLAUDE.md:108** "list them in requirements.txt". | `duckdb` (`build_addresses.py:209`, `build_ot_copy.py:810`) and `pyarrow` (`build_addresses.py:213`, `build_disease_search.py:215`, `build_trials.py:317`, `:345`) are imported lazily and listed nowhere. Only two workflows install them. | Low | Add a `requirements-build.txt`. |
| 6.12 | `docs/reports/PAGE_DESIGN.md:3` "Nothing here is live"; `:128-133` "Still open O1–O4". | `DECISIONS.md:157` (2 Dec) accepted Q1–Q9 and O1–O4, and many PAGE_DESIGN parts are live in `disease_page.py:130-170`. `docs/reports/PAGE_DESIGN.md:85` ("every medicine name links to its medicine page") is not built: there are no `/medicine` or `/protein` routes. | Low | Update the status lines. |
| 6.13 | **Operating Manual** | **There is no Operating Manual in the repo** (`grep -ril "operating manual"` finds nothing). I could not compare against it. | – | Check it in, or link to it from CLAUDE.md. |
| 6.14 | Matches (checked) | The safety line wording is exact; points appear on New clues only, with "Not how well the medicine works."; every card has a source (or the no-source line); direction chips on Approved, In trials and clue cards; the "Already being studied for this disease" box; the narrower and wider folded boxes; Approved cannot be explained (`api.py:1692-1701`); Gemini's disease guesses are confirmed by Open Targets search or dropped (`translate.py:217-241`); the key handling. | Safe | – |

## 7. Cost

| # | What | Where | Evidence | How bad | One-line fix |
|---|---|---|---|---|---|
| 7.1 | **Every push to `main` runs a full build on the big machine, including docs-only merges.** | The Cloud Build trigger (console; not in the repo) | Of the 72 merges, **16 changed only `*.md`, `docs/` or `*.csv`**. `tests.yml` skips those, but nothing in the repo suggests the Cloud Build trigger has an "included files" filter. `e9b4373` (docs only) is one that ran a deploy (1.1). | Medium (cost, and more chances for the race in 1.1) | Add an ignored-files filter (`**/*.md`, `docs/**`, `tests/**`, `fixtures/**`) to the trigger. |
| 7.2 | The page build uses every CPU it gets | `scripts/build_pages.py:721` `--workers` defaults to `os.cpu_count()` | On a 32-CPU builder that is 32 worker processes. This is why the 32-CPU machine helps. | Info | – |
| 7.3 | **Rough monthly figure: not computable from the repo.** | – | Not in the repo: the Cloud Build machine type, build minutes, the Cloud Run CPU/memory, min/max instances, concurrency and region. Only the region hint `asia-south1` (in the Umami `data-domains`) and the 35-minute check-deploy wait are visible. **Formula to fill in from the console:** builds per month × build minutes × the price per build-minute of the chosen machine, plus Cloud Run (instance-seconds × vCPU and GiB), plus Firestore writes, plus Gemini calls. As a shape only: the 72 builds in about 2.5 days, if they kept that pace, would be about 860 builds a month. At 20 minutes each, that is about 17,000 build-minutes on a 32-CPU machine. The size of that bill depends on the console's price, which I could not see. | Unknown | Read the Cloud Build history and billing report (see Could not check). |
| 7.4 | Cloud Run settings live only in the console | – | Feature switches, instance limits and memory are all outside git (see 1.8). With `min-instances` unknown, it is unknown whether an idle instance is billed. | Medium (drift, and no review) | Check in a `service.yaml` and deploy with `gcloud run services replace`. |

---

## Top 5 by harm

1. **Bucket paths are overwritten, and it has already happened (2.1).**
   - `trials/2026-12-03/trials.sqlite` was published twice with different sha256s. Every commit from `cbba1afa` up to (not including) `ff6d788a` can no longer be rebuilt or rolled back to. Re-running ot-copy for 26.09 would do the same to every current commit.
   - *Fix:* `--if-generation-match=0`, or the run number in the path, plus bucket versioning.
2. **The wrong build can stay live, and check-deploy says PASS (1.1 + 1.2 + 1.3).**
   - Builds race. The check stops at the first sighting of the fingerprint. The fingerprint ignores the Dockerfile, the build scripts and `disease_search.sqlite`, so 34 of 72 merges, 4 of which changed the image, were "checked" against the previous build.
   - *Fix:* deploy only if the commit is still `main` HEAD; re-check `/api/version` after the checks; widen the fingerprint (or serve the commit SHA).
3. **Gemini's grounding check lets through lower-case medical claims (6.5).**
   - Only numbers and capitalised words are compared with the facts. "It is used for epilepsy" would pass, be shown and be cached.
   - *Fix:* check disease and effect words against the facts too.
4. **No tests on `main` after merge, and no gate before deploy (1.5).** It sits alongside the test setup that differs from production (3.8).
   - At 49 merges a day, PRs are tested against a `main` that no longer exists, and the result deploys straight away.
   - *Fix:* run `tests.yml` on `push: main` and require up-to-date branches (or a merge queue), then add one test of the setup that ships.
5. **No rollback runbook, and the switches live only in the console (1.8).**
   - Path A is quick but the next merge undoes it. Path B takes about an hour and fails for commits caught by 2.1.
   - *Fix:* a one-page rollback runbook, with the trigger paused while a rollback is in force, and `service.yaml` in git.

**Close behind:**
- 6.1: the 4 Dec withdrawn sheet is not in the repo, and the code follows the older rule.
- 5.2 / 5.3: search words in the request logs and in the cache.
- 6.2: Approved order is newest-first against the written A-to-Z rule.

**Safe to leave for now:**
- Key handling (5.1).
- The Dockerfile order (1.6, tested).
- SQL and HTML escaping (5.11).
- pip-audit is clean today (5.10).
- The safety line on every HTML page (6.6, apart from error JSON).
- Dead imports and constants (4.2–4.5).
- Box-label and evidence-word copies (they match and are tested).

## Could not check

- **No Cloud console access.** That leaves unchecked:
  - The Cloud Build trigger (machine type, included/ignored files, queueing, deploy flags, build durations, history of `050f2ce` vs `e9b4373`).
  - Cloud Run settings (CPU, memory, min/max instances, concurrency, env switches, revisions kept).
  - Billing, so there is **no monthly cost figure**.
  - Cloud Logging retention and what it holds.
  - Whether bucket object versioning is on, which decides whether the overwritten `a5c4871f…` file can be recovered.
  - The live response headers, including anything a load balancer adds.
- **Nothing live was called.** No request went to the live site, Open Targets, Gemini or the bucket.
- **"Kashish's 4 Dec sheet"** is not in the repo, so 6.1 could not be compared rule by rule.
- **The Operating Manual** is not in the repo.
- **The full-suite failures in 3.1 and 3.2** did not show up in my one clean run. They were reproduced by a helper under CPU load and with the version pre-set. I did not reproduce the exact order that makes only `MONDO_0009061` fail.
- **The 20-test sample** is a sample, so no suite-wide "wrong reason" count is claimed.
- **Umami Cloud's server-side storage** (region and city) is from its documented behaviour, not observed.
- **The actionlint sha256** was not compared with the upstream checksums file.
- **No `docker build`** was run here, so the image itself was not built.

## 8. What was run

```
git fetch --unshallow origin; git checkout -B ccr-b3be21d1-ldkibe 9a59f38
git clone /home/user/moonlight clean && git -C clean checkout 9a59f38   # full clone, not shallow
python3 -m venv venv && pip install -r requirements.txt pip-audit
NODE_PATH=$(npm root -g) HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 \
  NO_PROXY=localhost,127.0.0.1 python3 -m pytest tests -q -rfEs --durations=25 -p no:cacheprovider
  -> 6161 passed, 2 skipped, 7 xfailed, 1 warning in 1218.52s (0:20:18)
  -> SKIPPED tests/test_disease_index_ix1_real.py:293: needs axe-core beside playwright
  -> SKIPPED tests/test_first_approved_japan_2_69.py:225: New Bot has added approval_type to vonoprazan
python3 -m pytest tests --collect-only -q     -> 6170 tests collected; ls tests/test_*.py | wc -l -> 189
git clone --depth 1 ... shallow; pytest tests/test_source_links_2_60.py tests/test_trials_pin_pr_r7c.py
  -> FAILED test_only_that_one_line_of_limits_json_differs_from_c5cb017; 1 failed, 26 passed
pip-audit -r requirements.txt   -> No known vulnerabilities found
pip-audit                       -> No known vulnerabilities found
pyflakes moonlight/*.py scripts/*.py cli.py   (5 findings, listed in 4.2-4.3)
vulture moonlight/*.py scripts/*.py cli.py --min-confidence 60   (each hit grep-checked)
git show origin/trials-pin-2026-12-03:moonlight/trials_pin.json     -> sha256 a5c4871f..., 55578624 bytes
git show origin/trials-pin-2026-12-03-b:moonlight/trials_pin.json   -> sha256 31125b04..., 55169024 bytes
git diff --stat 050f2cee e9b43739   -> docs/DN1_display_names.md only
(per first-parent merge since 2 Dec) git diff --name-only C^1 C   -> 72 merges, 16 docs-only,
  34 with no fingerprint input changed, 4 of those changing the image
```
