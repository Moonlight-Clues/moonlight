# The trials file refreshes itself every 7 days (tickets TRIALS-AUTO and SIGN1)

Authority: Shreshth, 17 Dec 2026 (the 7-day rule: ticket SIGN1, the same day). Workflow: `.github/workflows/refresh-trials.yml`.
Script: `scripts/trials_pin_pr.py` (standard library only). Tests:
`tests/test_trials_auto_fortnight.py`, `tests/test_trials_pin_pr_r7c.py`.

## What runs when

The workflow is scheduled every Monday at 03:17 UTC. It has three jobs.

1. **due** runs first. It reads `moonlight/trials_pin.json` on the default branch.
   If fewer than 7 days have passed since its `run_date`, it says so in the
   summary and the run ends green. Nothing is built or published. On a run by
   hand (`workflow_dispatch`) this rule does not apply: the run always goes on.
   With the pin of 2026-12-14, the next real run is **Monday 21 Dec 2026**.
   After that it runs every week, on Mondays.
2. **refresh** builds the trials file from the Open Targets release
   `moonlight/ot_pin.json` pins (26.12 today). Its release guard stops a
   scheduled run if those two ever differ. Then it checks every gate,
   uploads the file and `trials/latest.json` to the bucket.
3. **pin-pr** writes the new `moonlight/trials_pin.json`, opens the pull
   request `Trials pin: <date>` from branch `trials-pin-<date>`, starts
   `tests.yml` on it, merges it if every condition below holds, and then checks
   the live site.

## The gates

In refresh (unchanged): the build exit code, file size, the file opens, the run
date, the studies count within 2 % and the recruiting count within 10 % of the
last published file, and the not-found count under 1 %.

In pin-pr, before the pull request:

- The published file is fetched and checked against its new pin (size, sha256).
- **Expanded access.** The expanded access records and the decisions file are
  read by hand. They do not move with the pin. The step works out what
  `/expanded-access` shows (its shown records, waiting and left-out ids, and
  date) before and after it writes the pin. If they differ, the pin is put back,
  no pull request is opened, and the run fails. Today `/expanded-access` reads
  no part of the trials file, so this gate is a guard against that changing.

Merging itself. The pull request merges itself **only when all four hold**:

- (a) it changes `moonlight/trials_pin.json` and nothing else;
- (b) refresh's own gates all passed, with no announced jump (a jump announced
  by hand never merges itself);
- (c) `main` has at least one required check, and every required check is
  green on the pull request's head commit, with no other check there red. The
  step waits up to 90 minutes for the checks to finish;
- (d) the new file's recruiting count is within 10 % (the refresh's own limit,
  `publish_trials.RECRUITING_LIMIT`) of the last pinned file's.

If any one fails, the pull request **stays open**, the step fails with the
reasons, and the run is red so a person looks. The script never approves, never
uses an admin path, and merges only the commit it checked (the merge call
carries that commit's sha). If GitHub refuses the merge, that is a failure.
The merge is not retried.

After a merge, Cloud Build deploys as for any push to `main`. The last step reads
the live site's trials "checked" date (the PAH page's `/api/clues` recruiting
block) for up to 45 minutes. The run's summary says either that the site shows
the new `run_date`, or that it does NOT and what it last saw.

## Settings it needs (Shreshth's; nothing here changes them)

1. Settings > Actions > General > Workflow permissions > Allow GitHub Actions to create and approve pull requests.
   Without it, GitHub refuses to open the
   pin pull request. That is how the runs of 23 Nov to 14 Dec failed. The
   workflow only needs the "create" half. It never approves anything.
2. **Settings > Branches > Branch protection rules** (or **Settings > Rules >
   Rulesets**) for `main` **> Require status checks to pass before merging**,
   with the `tests` checks named (for example `suite (part 1 of 4)` to
   `suite (part 4 of 4)`, `workflow lint`, `registry check (mcp-publisher
   validate)`). On 17 Dec 2026 `main` has no required checks. Until it has some,
   condition (c) never holds, so every pin pull request stays open for a person.
   Do not turn on "Require approvals" for `main`. The workflow never approves,
   so with that rule its merge would always be refused.

**Allow auto-merge** (Settings > General > Pull Requests) is **not** needed.
The workflow waits for the checks itself and then merges through the normal
merge call. It does not use GitHub's auto-merge button. That setting is off
today. Leave it off unless another ticket wants it.

The checks `tests.yml` runs when the workflow starts it on the pin branch
(`gh workflow run tests.yml --ref trials-pin-<date>`) are attached to the pin
branch's head commit. GitHub matches required checks by name on that commit,
so they count as the pull request's required checks. This could not be tried
live from the ticket's session, because `main` has no required checks yet.

One more thing to know: a merge made by the workflow's own token does not start
other workflows. So `tests.yml` on the push to `main` and `check-deploy.yml` do
not run for that merge. Cloud Build does deploy it, and the live check above
reads the result.

## Running it by hand

Actions > **refresh trials** > **Run workflow**:

- `dry_run` true (the default): build and check only. Nothing is uploaded and
  no pull request is opened.
- `dry_run` false: a real run. It publishes, opens the pin pull request and
  merges it if (a) to (d) hold. The 7-day rule does not apply.
- `release`: leave empty to use `ot_pin.json`'s release.
- `expected_studies` and `expected_recruiting`: only for an announced jump. Such
  a run never merges itself.

## When a run fails

- **"GitHub refused to open the pull request"**: turn on setting 1 above. The
  file is already published and branch `trials-pin-<date>` was pushed. Either
  open the pull request from that branch by hand, or delete the branch
  (`git push origin --delete trials-pin-<date>`, or Code > Branches on GitHub)
  and run the workflow again by hand.
- **"Branch trials-pin-<date> already exists"**: the same branch was left by an
  earlier run, as on 14 Dec. Clear it as above.
- **"Pin pull request #N NOT merged"**: the reasons are listed, (a) to (d). The
  pull request is open. Read it. If the reason is a red check or a recruiting
  jump, find out why before anyone merges it by hand. If the reason is "main has
  no required checks", see setting 2.
- **The expanded access gate**: something now makes `/expanded-access` depend on
  the pin. Stop and ask. No pin pull request was opened.
- **A gate in refresh** (studies, recruiting, not found): nothing was uploaded.
  Read the summary line. If the jump is real and announced, run it by hand with
  `expected_studies` and `expected_recruiting`. That run's pull request then
  waits for a person.
- **"Live check ... does NOT show trials checked <date>"**: the merge happened
  but the site did not show the new date within 45 minutes. Look at the Cloud
  Build deploy for that commit.

Note: the site hides the Recruiting now block when the trials file was checked
more than 14 days ago (`api.RECRUITING_USE_BY_DAYS`). With a refresh every 7 days,
one failed run, or a pin pull request left open for a week, still leaves the block
up; it goes away from the 15th day after the last pin until a new pin is live.
