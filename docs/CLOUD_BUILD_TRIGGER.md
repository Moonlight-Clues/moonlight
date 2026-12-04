# The Cloud Build trigger: two console changes (ticket CL2, AUD1 1.1 and 7.1)

The trigger that builds and deploys Moonlight on every push to `main` lives in
the Google Cloud console, not in this repo. Nothing in this PR changes it.
**Shreshth applies these two changes by hand.** Until he does, two builds can
still race, and the older one can win.

Where: Google Cloud console > Cloud Build > Triggers > the trigger that
deploys Moonlight on push to `main` > **Edit**.

Before you change anything, copy the trigger's whole current setup
(Configuration and Advanced) into a private note, so it can be put back.

---

## Change 1. Ignored files

Docs-only and test-only merges should not build or deploy.

1. In the edit page, open **Show included and ignored files filters**.
2. Leave **Included files filter (glob)** empty.
3. In **Ignored files filter (glob)**, add these four lines, one per entry:

   - `**/*.md`
   - `docs/**`
   - `tests/**`
   - `fixtures/**`

4. Save.

What this means: a push in which *every* changed file matches one of these
lines does not start a build. A push that also changes any other file still
builds as now.

Why it is safe: none of these files go into the fingerprint
(`moonlight/version.py`). The one overlap to watch: if someone ever adds a
`.md` file under `web/`, the fingerprint changes but no build starts, and
`live-vs-main` goes red after 45 minutes. Today `web/` has no `.md` file.

---

## Change 2. Deploy only if this build is still main's newest commit

Today, when two pushes land close together, both builds run, and whichever
**finishes last** deploys. That can be the older commit. The fix: just before
the deploy, ask GitHub for main's HEAD. Deploy only if it equals
`$COMMIT_SHA`, the commit this build was made from. Otherwise skip the deploy
and end the build green. The newer commit's own build deploys instead.

This needs the trigger's build to be a list of steps:

- If **Configuration > Type** is **Cloud Build configuration file** with
  **Location: Inline** (the trigger Cloud Run's "continuous deployment" makes
  looks like this, with steps called Build, Push and Deploy), click
  **Open editor** and go to step 2 below.
- If **Type** is **Dockerfile**, there is no place for an extra step. Switch
  **Type** to **Cloud Build configuration file**, **Location: Inline**, and
  write the three steps out: the same `docker build` and `docker push` the
  trigger does now, and the same deploy. Copy the image name and the deploy
  flags from the current setup, character for character.

Step 2. In the inline YAML, put this new step **between the push step and
the deploy step**. It writes a marker file only when this build is main's
HEAD. (`$COMMIT_SHA` is filled in by Cloud Build. `$$` is a plain `$` inside
the shell.)

```yaml
  - id: Is this main's newest commit
    name: gcr.io/cloud-builders/git
    entrypoint: bash
    args:
      - -c
      - |
        head=$$(git ls-remote https://github.com/Moonlight-Clues/moonlight.git refs/heads/main | cut -f1)
        if [ -z "$$head" ]; then
          echo "Could not read main's HEAD from GitHub. Not deploying."
          exit 1
        fi
        if [ "$$head" = "$COMMIT_SHA" ]; then
          echo "This build ($COMMIT_SHA) is main's HEAD. Deploying."
          touch /workspace/deploy-ok
        else
          echo "Skipping the deploy: this build is $COMMIT_SHA, main is now $$head. The newer build deploys."
        fi
```

Step 3. Change the **deploy step** so it runs only when the marker is there.
Keep its `name:` (the cloud-sdk image) and its `id:`. Replace its
`entrypoint` and `args` with the shape below. In place of
`<THE DEPLOY COMMAND AS IT IS NOW>`, paste the step's current command on one
line, unchanged: `gcloud` and every argument it has now, in the same order.

```yaml
    entrypoint: bash
    args:
      - -c
      - |
        if [ ! -f /workspace/deploy-ok ]; then
          echo "Not deploying: a newer commit is on main."
          exit 0
        fi
        <THE DEPLOY COMMAND AS IT IS NOW>
```

Save the trigger.

Notes:

- The repo is public, so `git ls-remote` needs no key.
- If GitHub cannot be reached, the build fails and nothing deploys. The live
  site stays as it is, and `check-deploy` and `live-vs-main` go red, which is
  what we want.
- A skipped deploy ends green in Cloud Build. The image is still pushed, but
  it is never sent traffic.
- There is still a gap of a few seconds between the HEAD check and the end of
  the deploy. A newer build cannot finish its own deploy inside that gap,
  because a build takes many minutes. So the newest commit still deploys last.

## How to check it worked

1. Merge a PR that only changes a `.md` file. No new build should start in
   Cloud Build > History.
2. Merge two code PRs a minute apart. In Cloud Build > History, the older
   build's log should say "Skipping the deploy", and the newer one "Deploying".
   `check-deploy` on the newer commit should pass, and the next
   `live-vs-main` run should pass.

## Undo

Edit the trigger again: remove the four ignored-files lines, remove the new
step, and put the deploy step back as it was (from the note you saved first).
