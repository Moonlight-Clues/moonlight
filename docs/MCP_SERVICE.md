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

**Private until AG7.** Do not add `allUsers` (or anyone else) as invoker, do not post
the run.app address anywhere, and do not add the DNS record before AG7's go.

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

4. Check, through a private tunnel (needs your own Google login, not the public's):

```bash
gcloud run services proxy moonlight-mcp --region asia-south1 --port 8091
```

   In a second terminal:

```bash
curl -s http://localhost:8091/version
curl -s "https://moonlightclues.com/api/version?fresh=$(date +%s)"
```

   `fingerprint` must be the same in both. `service` must be `moonlight-mcp`.
   `curl -s http://localhost:8091/` shows the short page. Then send 61 calls in a
   row to `/mcp`; the 61st must answer 429. Without the tunnel, `curl` to the
   run.app address must answer 403 (private).

5. Firestore check: the service account has no roles (step 1), and the
   service sets `MOONLIGHT_FIRESTORE_CACHE` to `0`. In Firestore's usage page
   nothing new should appear after the checks above.

### Updating it to a newer commit

The main site's trigger does not deploy this service. To move it to the commit
the main site now runs, repeat steps 2 to 4. Each apply makes a new revision.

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

`fingerprint` equals the main site's. Through the load balancer the service counts
the second `X-Forwarded-For` entry from the end, as the main site does
(`PROXIES_IN_FRONT` = 2). The main site's `/api/forwarded` shows the count on the
same load balancer.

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

## What this does not cover

- **The true ceiling:** the 60-a-minute count is kept in each instance's memory, and the
  service runs up to 3 instances, so one client can get up to 180 calls a minute per client
  across instances. 60 is the most one instance allows.
- The MCP app itself is ticket AG3. Until AG3 is in the build, every call except
  `/` and `/version` answers 503 "The MCP tools are not in this build."
- Sections 2 and 5 have not been tried; Google can still refuse a step for permissions
  or names already in use. Whether Cloud Run's labels reach the budget's filter is not
  checked (section 5 says what to do if they do not).
