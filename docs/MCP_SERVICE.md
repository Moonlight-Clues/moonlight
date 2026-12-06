# moonlight-mcp: create it, give it its name, roll it back, turn it off, watch its cost

Ticket AG4. The MCP's own Cloud Run service. **Nothing here has been run.**
MP runs these steps after the PR is merged, and only once Shreshth says go.
**No bot changes DNS.** The one DNS record (section 2) is added by Shreshth or Sidha.

Names: `SERVICE` = `moonlight-mcp`, region `asia-south1`. The main site is the
service `moonlight`; sections 1, 3 and 4 never touch it. Section 2 adds one host
rule to the main site's load balancer and nothing else. Settings: `deploy/mcp-service.yaml`.
Code at its front door: `moonlight/mcp_service.py` (the page at `/`, `/version`, the
host check, 60 calls a minute per client, then the MCP app from ticket AG3).

**The public address is `https://mcp.moonlightclues.com/mcp`.** The service answers
on that host name and on its own run.app names, and gives 421 to any other name.

**Private until AG7 (the launch).** Do not add `allUsers` (or anyone else) as invoker, do not
post the run.app address anywhere, and do not add the DNS record before AG7's go. The page
at `/` links to `https://moonlightclues.com/add` (AG7b's address). That link works
once AG7b is merged (it is: main at 535e22d6) and `AGENTS_PAGE_ENABLED` is on for the main site; until then
`/add` answers Not found. That switch goes on with the launch, and the service is not public
before then either.

**Who counts as one client: `PROXIES_IN_FRONT` is 1.** MAIN 9's ruling: `mcp.*` is DNS only
(no proxy of ours in front), so Google's front end alone sits in front of the service, and
it writes the caller's address as the last `X-Forwarded-For` entry. The service reads that
one entry and never trusts earlier ones, which the caller can write. On run.app names it is
always 1. If a load balancer is ever put in front of `mcp.*` (section 2 below is one), that
front door writes a second entry after the caller's; then set `PROXIES_IN_FRONT` to 2 on the
service (check the count with the main site's `/api/forwarded`, which sits behind the same
load balancer), or every caller would share one count.

## 1. Create (once)

```bash
export PROJECT_ID=$(gcloud config get-value project)
```

1. A service account with **one role only**: read the image repository. No project
   role, so it cannot reach Firestore, secrets or buckets:

```bash
gcloud iam service-accounts create moonlight-mcp --display-name="moonlight-mcp (image reader only)"
```

```bash
gcloud artifacts repositories add-iam-policy-binding cloud-run-source-deploy --location=asia-south1 --member="serviceAccount:moonlight-mcp@$PROJECT_ID.iam.gserviceaccount.com" --role=roles/artifactregistry.reader
```

   That role is on the repository `cloud-run-source-deploy` alone (where the main
   site's trigger puts the image), never on the project. Grant nothing else. Check:
   this must print nothing (no project role):

```bash
gcloud projects get-iam-policy "$PROJECT_ID" --flatten=bindings[].members --filter="bindings.members:moonlight-mcp@" --format="value(bindings.role)"
```

2. The commit: **main after the AG4 merge, never the live site's image.** The live site
   can run an older commit without this service's code. In a checkout of the repo:

```bash
git fetch origin main
export COMMIT_SHA=$(git rev-parse origin/main)
git merge-base --is-ancestor AG4_MERGE_COMMIT "$COMMIT_SHA" && echo "contains AG4"
```

   Put AG4's merge commit (PR 329's merge, from GitHub) in place of `AG4_MERGE_COMMIT`.
   It must print `contains AG4`, and `COMMIT_SHA` must be 40 hex characters. The image
   must already exist (the main site's trigger builds every push to main; this service
   builds nothing). Check it is there, and note the fingerprint that commit gives:

```bash
gcloud artifacts docker images describe "asia-south1-docker.pkg.dev/gen-lang-client-0778260408/cloud-run-source-deploy/moonlight/moonlight:$COMMIT_SHA" --format="value(image_summary.digest)"
git checkout "$COMMIT_SHA" && python3 scripts/fingerprint.py && git checkout -
```

3. Fill in the two words in a copy (never commit the filled copy) and apply:

```bash
sed -e "s/PROJECT_ID/$PROJECT_ID/g" -e "s/COMMIT_SHA/$COMMIT_SHA/g" deploy/mcp-service.yaml > /tmp/mcp-service.yaml
gcloud run services replace /tmp/mcp-service.yaml --region asia-south1
```

   If gcloud offers to "allow unauthenticated invocations", answer **no**.

4. Check, through a private tunnel (needs your own Google login, not the public's):

```bash
gcloud run services proxy moonlight-mcp --region asia-south1 --port 8091
```

   In a second terminal:

```bash
curl -s http://localhost:8091/version
```

   `fingerprint` must equal what `python3 scripts/fingerprint.py` printed in step 2.
   `service` must be `moonlight-mcp`.
   `curl -s http://localhost:8091/` shows the short page. Then send 61 calls in a
   row to `/mcp`; the 61st must answer 429. Without the tunnel, `curl` to the
   run.app address must answer 403 (private).

5. Two clients, two counts. From two different networks (for example a laptop on home
   Wi-Fi and a phone hotspot or a second computer elsewhere), each with a Google login that
   may call the service, call the run.app address straight, not through the tunnel (the
   tunnel sends both from one computer):

```bash
curl -s -o /dev/null -w "%{http_code}\n" -X POST -H "Authorization: Bearer $(gcloud auth print-identity-token)" "$RUN_APP_URL/mcp"
```

   (`RUN_APP_URL` is the service's run.app address from the console; keep it private.) On
   network A, send it 61 times in a row: the 61st answers 429. Straight after, on network B,
   send it once: it must not answer 429.
   This shows the first client reaching 429 does not limit the second. If B gets 429, every caller is sharing one count: check
   `PROXIES_IN_FRONT`, then Turn off (section 4) and ask.

6. Firestore check: the service account has no project role (step 1), and the
   service sets `MOONLIGHT_FIRESTORE_CACHE` to `0`. In Firestore's usage page
   nothing new should appear after the checks above.

### Updating it to a newer commit

The main site's trigger does not deploy this service. To move it to the commit
main now has, repeat steps 2 to 4. Each apply makes a new revision.

**Why the startup probe is a TCP check, not an httpGet probe.** `deploy/mcp-service.yaml`
keeps the same `tcpSocket` startup probe as the main site. An httpGet probe is sent from
inside Cloud Run, not to `mcp.moonlightclues.com` or a run.app name, and the front door answers
any other Host with 421, so the probe could fail and the revision would never start. A TCP
check only opens the port and sends no Host at all.

## 2. The name mcp.moonlightclues.com (at AG7, with Shreshth's go)

**Why not Cloud Run domain mappings.** The ticket asked for Cloud Run's own domain
mapping (`gcloud beta run domain-mappings create`). Google's page "Mapping custom
domains" lists the regions it is offered in, and **asia-south1 is not one of them**;
the same page calls it a preview that is "not recommended for production services".
It points services in other regions to a global external Application Load Balancer.
The main site already sits behind one (`moonlight-map`, `moonlight-https`, address
`moonlight-ip` = 136.81.21.226, see `docs/LOAD_BALANCER_HTTP_REDIRECT.md`), so the
MCP gets one more host rule on it. MAIN 9 to confirm this path.

The load balancer calls the service with no Google login, so the name works only once
AG7 has made the service public (`allUsers` as invoker). Until then it answers 403.

```bash
gcloud config set project gen-lang-client-0778260408
```

**Step 0. Look first and keep a copy (read-only).**

```bash
gcloud compute url-maps export moonlight-map --global --destination=moonlight-map-before-mcp.yaml
gcloud compute target-https-proxies describe moonlight-https --global --format="value(sslCertificates,certificateMap)"
gcloud compute forwarding-rules list --global
```

Write down the certificate names (keep their order) and the port-443 rule's
`LOAD_BALANCING_SCHEME` (`EXTERNAL_MANAGED` expected). If the proxy shows a
`certificateMap` instead of certificates, stop and ask: step 4 is then different.

**Step 1. A serverless NEG for the service.**

```bash
gcloud compute network-endpoint-groups create moonlight-mcp-neg --region=asia-south1 --network-endpoint-type=serverless --cloud-run-service=moonlight-mcp
```

**Step 2. A backend service holding it** (the same scheme as the port-443 rule).

```bash
gcloud compute backend-services create moonlight-mcp-backend --global --load-balancing-scheme=EXTERNAL_MANAGED
gcloud compute backend-services add-backend moonlight-mcp-backend --global --network-endpoint-group=moonlight-mcp-neg --network-endpoint-group-region=asia-south1
```

**Step 3. One host rule on the main site's map.** Only calls to this name change
backend; every other name goes to the main site as before.

```bash
gcloud compute url-maps add-path-matcher moonlight-map --global --path-matcher-name=mcp --default-service=moonlight-mcp-backend --new-hosts=mcp.moonlightclues.com
```

**Step 4. A Google-managed SSL certificate for the name**, added beside the main
site's own (paste the names from step 0 in place of `EXISTING_CERTS`, comma-separated).

```bash
gcloud compute ssl-certificates create moonlight-mcp-cert --global --domains=mcp.moonlightclues.com
gcloud compute target-https-proxies update moonlight-https --global --ssl-certificates=EXISTING_CERTS,moonlight-mcp-cert
```

**Step 5. The DNS record. Shreshth or Sidha adds it at the domain's DNS host. No bot changes DNS.**

| Name | Type | TTL | Value |
|---|---|---|---|
| `mcp.moonlightclues.com.` | A | 300 | `136.81.21.226` |

That is all: one A record, name `mcp`, pointing at the main site's load-balancer
address. No CNAME, and nothing else on the domain changes. If the domain has CAA
records, they must allow `pki.goog`. Check from any computer:

```bash
dig +short mcp.moonlightclues.com A
```

It must print `136.81.21.226`. Then wait for the certificate (about 15 minutes,
up to 24 hours):

```bash
gcloud compute ssl-certificates describe moonlight-mcp-cert --global --format="value(managed.status,managed.domainStatus)"
```

**Step 6. Check** (after AG7 has made it public):

```bash
curl -s https://mcp.moonlightclues.com/version
curl -s https://mcp.moonlightclues.com/ | head -20
```

`fingerprint` equals the one noted in section 1, step 2. **This load balancer is a
second front door in front of `mcp.*`,** so it does not match MAIN 9's "DNS only" ruling
(`PROXIES_IN_FRONT` 1, see the top). If this section is used, check the count with the
main site's `/api/forwarded` (same load balancer); if it says 2, set `PROXIES_IN_FRONT`
to 2 on `moonlight-mcp` (`gcloud run services update moonlight-mcp --region asia-south1
--update-env-vars PROXIES_IN_FRONT=2`), or every caller would share one count.

**Undo section 2** (the main site keeps working throughout):

```bash
gcloud compute url-maps remove-path-matcher moonlight-map --global --path-matcher-name=mcp
gcloud compute target-https-proxies update moonlight-https --global --ssl-certificates=EXISTING_CERTS
gcloud compute ssl-certificates delete moonlight-mcp-cert --global
gcloud compute backend-services delete moonlight-mcp-backend --global
gcloud compute network-endpoint-groups delete moonlight-mcp-neg --region=asia-south1
```

If the map looks wrong afterwards, put the saved copy back:
`gcloud compute url-maps import moonlight-map --source=moonlight-map-before-mcp.yaml --global`.
Shreshth or Sidha removes the DNS record.

## 3. Roll back (about two minutes)

```bash
gcloud run revisions list --service moonlight-mcp --region asia-south1
```

Pick the last revision you trust, then send it all the traffic:

```bash
gcloud run services update-traffic moonlight-mcp --region asia-south1 --to-revisions REVISION_NAME=100
```

Check `/version` (through the tunnel, or on the public name after AG7): `revision`
must be the one you picked. A rollback also rolls back the revision's settings.
It changes nothing on the main site.

## 4. Turn off

**Fast and undoable (seconds):** stop all traffic from the internet. The service
stays, with its revisions, and costs nothing at 0 instances.

```bash
gcloud run services update moonlight-mcp --region asia-south1 --ingress internal
```

Undo: the same command with `--ingress all`. (`internal` also shuts the load
balancer's way in.)

After AG7 has made it public, also take the public's invoker role away:

```bash
gcloud run services remove-iam-policy-binding moonlight-mcp --region asia-south1 --member=allUsers --role=roles/run.invoker
```

**For good:** undo section 2, then delete the service, then its service account.

```bash
gcloud run services delete moonlight-mcp --region asia-south1
gcloud iam service-accounts delete moonlight-mcp@$PROJECT_ID.iam.gserviceaccount.com
```

Check the main site afterwards: `/api/version` on moonlightclues.com answers as before.

## 5. Spending alert (D6; MP sets it up only with Shreshth's go)

A Cloud billing budget that emails when the MCP's cost passes a line Shreshth picks.
**It does not stop the service or cap spending**; Google says an alerts-only budget
"doesn't automatically cap" usage. It only tells people, so they can act (section 4).
Nothing here has been created. The 60-a-minute count and the cap of 3 instances stay as ruled.

Before: Shreshth picks the monthly amount (`AMOUNT`, in the billing account's currency,
for example `20USD`; no amount is chosen in this file). The billing account's ID:

```bash
gcloud billing projects describe "$PROJECT_ID" --format="value(billingAccountName)"
```

It prints `billingAccounts/BILLING_ACCOUNT_ID`; use the part after the slash. Never
paste it into git, a PR or a chat.

Create the budget. It watches only the cost labelled `moonlight-service=mcp`
(`deploy/mcp-service.yaml` puts that label on the service and its revisions), in this
project, month by month:

```bash
gcloud billing budgets create --billing-account=BILLING_ACCOUNT_ID --display-name="moonlight-mcp monthly spend" --budget-amount=AMOUNT --calendar-period=month --filter-projects=projects/PROJECT_ID --filter-labels=moonlight-service=mcp --threshold-rule=percent=0.5 --threshold-rule=percent=0.9 --threshold-rule=percent=1.0 --threshold-rule=percent=1.0,basis=forecasted-spend
```

That is four emails at most a month: half the amount spent, nine tenths, all of it, and
when Google forecasts the month will pass it. By default they go to the billing
account's administrators and users.

Check it:

```bash
gcloud billing budgets list --billing-account=BILLING_ACCOUNT_ID --format="table(displayName,amount.specifiedAmount,thresholdRules)"
```

**When an email comes:** look at the calls (AG6's counting lines, `scripts/mcp_counts.py`)
and the instance count in the Cloud Run console. If the cost is not expected,
**Turn off** (section 4, `--ingress internal`) first, then ask. Google's cost figures can
arrive late, and a month's budget keeps counting for two days into the next.

**If the label never shows cost** (after a few days of calls the budget still shows
0 spent), labels may not be reaching billing for this service. Then replace
`--filter-labels=moonlight-service=mcp` with the Cloud Run service filter,
`--filter-services=services/CLOUD_RUN_SERVICE_ID`. Look up the ID in Google's billing
catalog (the entry whose displayName is "Cloud Run"). That budget then counts the main
site's Cloud Run cost too, so pick the amount for both.

Undo: `gcloud billing budgets delete BUDGET_ID --billing-account=BILLING_ACCOUNT_ID`
(the ID is in the list above).

## The uptime check (ticket D7)

UNSIGNED (carried over from `docs/MCP_UPTIME.md`; Kashish signs these words before they
are treated as final). A GitHub Actions check of the MCP address. It stays **off** until a
repository variable is set: every job looks at that variable first, so nothing runs while
it is unset. Nothing here turns it on.

**Turn it on**

1. Open the repository on GitHub: Settings, then Secrets and variables, then Actions.
2. Put the MCP address in the secret `MCP_CHECK_URL`, or in the variable `MCP_CHECK_URL`
   if you would rather not use a secret. When both are set, the secret is the one used.
3. Add the variable `MCP_CHECK_ENABLED` and set it to `1`.

Use the exact address that accepts POST. A redirect counts as a failure. The workflow then
runs every 10 minutes (or from the Actions tab). It asks for the tool list and fails if the
list is empty or if POST answers 405. A failure makes the scheduled run fail, and GitHub
tells the workflow's owner privately. Nothing is posted in the repository: no issue and
no comment. The address is not printed in the log.

**Turn it off**

Set `MCP_CHECK_ENABLED` to anything other than `1`, or delete the variable. Every job
checks this first, so the check stops. The address can stay in place.

## What this does not cover

- **The true ceiling:** the 60-a-minute count is kept in each instance's memory, and the
  service runs up to 3 instances, so one client can get up to 180 calls a minute per client
  across instances. 60 is the most one instance allows.
- The MCP app itself is ticket AG3. Until AG3 is in the build, every call except
  `/` and `/version` answers 503 "The MCP tools are not in this build."
- Sections 2 and 5 have not been tried; Google can still refuse a step for permissions
  or names already in use. Whether Cloud Run's labels reach the budget's filter is not
  checked (section 5 says what to do if they do not).
