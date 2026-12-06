# Rollback: get the last good site back

Ticket CL4 (AUD1 1.8, 7.4). Read top to bottom. Use **Path A** first: it takes
about two minutes. Path B is the slow, tidy way and comes after.

Names used below: `SERVICE` = `moonlight` (Cloud Run, region `asia-south1`).
`TRIGGER` = `rmgpgab-moonlight-asia-south1-kashishdugar2017-moonlight--makuy`
(the Cloud Build trigger that runs on push to `main`; it may show a shorter name).
The settings are in `deploy/service.yaml` (a read-only picture, not a deploy file).

## 1. Read the live fingerprint (do this before and after)

```bash
curl -s "https://moonlightclues.com/api/version?fresh=$(date +%s)"
```

It answers `{"fingerprint": "...", "revision": "...", ...}`.

- `revision` is the Cloud Run revision serving that answer. This is the proof
  for Path A: after a rollback it must equal the revision you picked.
- `fingerprint` is 12 characters made from the files the site serves. The page
  footer shows it as "Build xxxxxxxxxxxx". To find which commit it is, check
  out a commit and run `python3 scripts/fingerprint.py`; equal means that build.
- The fingerprint does **not** cover the Dockerfile, `requirements.txt`, the
  build scripts or the `.sqlite` files (AUD1 1.3). Two different builds can show
  the same fingerprint. When in doubt, trust `revision`.

## 2. Path A: send traffic to the previous revision (Cloud Run console)

1. Open the Google Cloud console. Menu, **Cloud Run**, make sure region `asia-south1`, click `SERVICE`.
2. Click the **Revisions** tab. The top revision is the newest.
3. Find the last revision you trust (the one that was live before the bad
   change). Write its name down. Check its time against the merge.
4. Click **Manage traffic** (top right of the Revisions tab).
5. In the table set the good revision to **100%** and every other row to 0%.
   If the good revision is not listed, click **Add revisions** and pick it.
6. Click **Save**. Wait about a minute.
7. Run the curl above. `revision` must be the good revision. If not, wait a
   minute and run it again.

### Pause the trigger, or the next merge may undo this

Cloud Run may or may not give a new deploy the traffic; the deploy step lives
in the console, not in git. Pausing removes the doubt.

1. Menu, **Cloud Build**, **Triggers**.
2. On the row for `TRIGGER`, click the three dots, then **Disable**.
3. Write the time and the reason in the team channel. While it is disabled,
   **nothing merged to `main` goes live.**

### Resume the trigger (when the fix is merged and checked)

1. Merge the fix (Path B below, or a normal fix). Nothing deploys yet.
2. Cloud Build, Triggers, the three dots on `TRIGGER`, **Enable**.
3. Click **Run** on the trigger, branch `main`. Wait for the build to go green.
4. Cloud Run, `SERVICE`, Revisions, **Manage traffic**: if the new revision does
   not hold 100%, set it to 100% and Save.
5. Read the fingerprint (section 1). Run the **smoke-live** workflow in GitHub
   Actions (Actions tab, smoke-live, Run workflow).

### What Path A will not fix

- **Settings.** A revision keeps the env switches it was made with
  (`SITEMAP_ENABLED`, `STRUCTURED_DATA_ENABLED`, `DISEASE_ADDRESS_REDIRECTS`,
  `CANONICAL_HOST`, `PROXIES_IN_FRONT`, `FIRESTORE_DB`). Rolling back also rolls
  those back. Compare with `deploy/service.yaml`.
- **Data outside the image.** Firestore and bucket files are not rolled back.
- **Git.** `main` still holds the bad commit. A rollback is only a pause.
- **The domain, load balancer and certificates.** Those are not in Cloud Run.

## 3. Path B: git revert (slow, about an hour, unmeasured)

```bash
git checkout main && git pull
git revert -m 1 <merge-commit>        # a merge commit; for a plain commit leave out -m 1
git push origin HEAD:revert-<short-name>
```

Open a pull request, wait for the tests, get Kashish's word, merge. Cloud Build
then builds and deploys. Check with section 1.

### What Path B will not fix

- **It fails for old commits that name an overwritten data file.** The image
  downloads the exact file in `moonlight/trials_pin.json` and checks its sha256.
  Commits from `cbba1afa` up to (not including) `ff6d788a` name a trials file
  that was overwritten on 3 Dec (AUD1 2.1). Their build stops at `trials_fetch`.
  Revert to a commit outside that range, or use Path A.
- Switches, Firestore and bucket files, as in Path A.
- Speed. Use Path A first, then Path B while the trigger is paused.

## 4. Preview

`PREVIEW_MODE` makes a copy of the site that cannot be found, counted or
written to. Off (not set, or anything but `1`, `true`, `on`, `yes`), the site is
byte for byte the live site.

**On, these change and nothing else does:**

- Every answer carries `X-Robots-Tag: noindex, nofollow`, and `/robots.txt`
  disallows everything and names no sitemap (PRV1).
- The Umami script is left out of every page, so no visit is counted (PRV1).
- The footer's build line ends with " · preview" (PRV1).
- `/api/report` answers `{"ok": true}` but saves no report, and no saved
  answer is written to Firestore. Memory and disk still keep answers (PRV1b).

**How the preview service runs.** It is a separate Cloud Run service made from
the same image, with `PREVIEW_MODE=1` set and `CANONICAL_HOST` left out, so it
answers on its own run.app address instead of redirecting to the live domain.
Give it no live domain and no Secret Manager access beyond `GEMINI_API_KEY`.
The live service never has `PREVIEW_MODE` set.

**Switch it off.** Edit the preview revision in the Cloud Run console and
delete `PREVIEW_MODE` (or set it to `0`), then deploy. Check with section 1: a
page no longer has the " · preview" word in its footer. Never set it on the
live service; if it was set there by mistake, remove it the same way, or use
Path A.

## 5. Agents registry (AG7, AG7b). Not a rollback step.
The registry listing is `com.moonlightclues/moonlight`, pointing at `https://mcp.moonlightclues.com/mcp`. The name starts with `com.moonlightclues`, so the registry wants proof that Moonlight owns `moonlightclues.com`. The proof is a DNS TXT record on the apex (the registry does not read a name under the apex). A bot does not add this record. A bot does not change DNS. A bot never runs `mcp-publisher login` or `mcp-publisher publish`: a person does, on their own computer, after Kashish has signed the words on `/add` and `/privacy`. CI runs only `mcp-publisher validate` (the registry check job in `tests.yml`); it never logs in and never publishes.

**A. Make the key (Shreshth or Sidha, on their computer, OpenSSL 3).** `key.pem` stays on that computer. It is never committed, pasted into a chat or sent to a bot.

```bash
openssl genpkey -algorithm Ed25519 -out key.pem
```

**B. Print the TXT record.**

```bash
PUBLIC_KEY="$(openssl pkey -in key.pem -pubout -outform DER | tail -c 32 | base64)"
echo "moonlightclues.com. IN TXT \"v=MCPv1; k=ed25519; p=${PUBLIC_KEY}\""
```

**C. Add it at the DNS host** as a TXT record on the apex `moonlightclues.com`, with the value the line above printed: `moonlightclues.com. IN TXT "v=MCPv1; k=ed25519; p=<public key>"`.

**D. Check it is live.** The answer must show the `v=MCPv1; k=ed25519; p=` record. DNS can take a while.

```bash
dig +short TXT moonlightclues.com
```

**E. Set the real version in `server.json`** (it says `0.0.0`, which is not a release), in a pull request Kashish has read. Then check the file.

```bash
mcp-publisher validate
```

**F. Log in with the key, then publish. This is the exact publish command.**

```bash
PRIVATE_KEY="$(openssl pkey -in key.pem -noout -text | grep -A3 "priv:" | tail -n +2 | tr -d ' :\n')"
mcp-publisher login dns --domain moonlightclues.com --private-key "$PRIVATE_KEY"
mcp-publisher publish
```

**G. Check it.** Search the registry for `com.moonlightclues/moonlight`. It must be the only listing under that name. Then, and only then, set `AGENTS_PAGE_ENABLED` on the service (Path A's Cloud Run page, as for any switch). `/add` says this is the one real listing, so it stays off until the listing exists.

To take the listing down, a person republishes with the registry's own status command; that is a decision for Kashish.
