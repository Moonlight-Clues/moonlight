# moonlight-mcp: create it, roll it back, turn it off

Ticket AG4. The MCP's own Cloud Run service. **Nothing here has been run.**
MP runs these steps after the PR is merged, and only once Shreshth says go.

Names: `SERVICE` = `moonlight-mcp`, region `asia-south1`. The main site is the
service `moonlight`; **none of these steps touch it.** Settings: `deploy/mcp-service.yaml`.
Code at its front door: `moonlight/mcp_service.py` (`/version`, 60 calls a minute
per client, then the MCP app from ticket AG3).

**Private until AG7.** Do not add `allUsers` (or anyone else) as invoker, do not
post the run.app address anywhere, and do not map a domain to it. Only AG7 does that.

## 1. Create (once)

```bash
export PROJECT_ID=$(gcloud config get-value project)
```

1. A service account with **no roles**, so it cannot reach Firestore, secrets or buckets:

```bash
gcloud iam service-accounts create moonlight-mcp --display-name="moonlight-mcp (no roles)"
```

   Do not grant it any role. Check: this must print nothing.

```bash
gcloud projects get-iam-policy "$PROJECT_ID" --flatten=bindings[].members --filter="bindings.members:moonlight-mcp@" --format="value(bindings.role)"
```

2. The commit the live main site runs (so both run the same image):

```bash
export COMMIT_SHA=$(gcloud run services describe moonlight --region asia-south1 --format="value(spec.template.spec.containers[0].image)" | sed 's/.*://')
echo "$COMMIT_SHA"
```

   It must be 40 hex characters. The image must already exist (the main site's
   trigger built it); this service builds nothing.

3. Fill in the two words in a copy (never commit the filled copy) and apply:

```bash
sed -e "s/PROJECT_ID/$PROJECT_ID/g" -e "s/COMMIT_SHA/$COMMIT_SHA/g" deploy/mcp-service.yaml > /tmp/mcp-service.yaml
gcloud run services replace /tmp/mcp-service.yaml --region asia-south1
```

   If gcloud offers to "allow unauthenticated invocations", answer **no**.

4. Check, through a private tunnel (needs your own Google login, not the public):

```bash
gcloud run services proxy moonlight-mcp --region asia-south1 --port 8091
```

   In a second terminal:

```bash
curl -s http://localhost:8091/version
curl -s "https://moonlightclues.com/api/version?fresh=$(date +%s)"
```

   `fingerprint` must be the same in both. `service` must be `moonlight-mcp`.
   Then send 61 calls in a row to any MCP path; the 61st must answer 429.
   Without the tunnel, `curl` to the run.app address must answer 403 (private).

5. Firestore check: the service account has no roles (step 1), and the
   service sets `MOONLIGHT_FIRESTORE_CACHE` to `0`. In Firestore's usage page
   nothing new should appear after the checks above.

### Updating it to a newer commit

The main site's trigger does not deploy this service. To move it to the commit
the main site now runs, repeat steps 2 to 4. Each apply makes a new revision.

## 2. Roll back (about two minutes)

```bash
gcloud run revisions list --service moonlight-mcp --region asia-south1
```

Pick the last revision you trust, then send it all the traffic:

```bash
gcloud run services update-traffic moonlight-mcp --region asia-south1 --to-revisions REVISION_NAME=100
```

Check `/version` through the tunnel (step 4): `revision` must be the one you
picked. A rollback also rolls back the revision's settings. It changes nothing
on the main site.

## 3. Turn off

**Fast and undoable (seconds):** stop all traffic from the internet. The service
stays, with its revisions, and costs nothing at 0 instances.

```bash
gcloud run services update moonlight-mcp --region asia-south1 --ingress internal
```

Undo: the same command with `--ingress all`.

After AG7 has made it public, also take the public's invoker role away:

```bash
gcloud run services remove-iam-policy-binding moonlight-mcp --region asia-south1 --member=allUsers --role=roles/run.invoker
```

**For good:** delete the service, then its service account.

```bash
gcloud run services delete moonlight-mcp --region asia-south1
gcloud iam service-accounts delete moonlight-mcp@$PROJECT_ID.iam.gserviceaccount.com
```

Check the main site afterwards: `/api/version` on moonlightclues.com answers as before.

## What this does not cover

- The 60-a-minute count is kept in each instance's memory. With at most 3
  instances, one client could in the worst case get 180 calls a minute.
- The MCP app itself is ticket AG3. Until AG3 is in the build, every call except
  `/version` answers 503 "The MCP tools are not in this build."
