# Runbook: send http://moonlightclues.com to https (Ticket G7)

**Status: written, not run.** Nothing here has been run against Google Cloud.
Someone with access runs it by hand, one step at a time.

## What this does

Right now the load balancer listens on port 443 (https) only. This adds a
second door on port 80 on the same address. The door has no website behind
it. It only answers "go to the https address" with a 301 (permanent redirect).

- Project: `gen-lang-client-0778260408`
- Load balancer: global external Application Load Balancer
- Address: `moonlight-ip` (136.81.21.226)
- Existing, left alone: url-map `moonlight-map`, https proxy `moonlight-https`
- New: url-map `moonlight-http-redirect`, http proxy `moonlight-http-proxy`,
  forwarding rule `moonlight-http-rule`

The redirect uses its **own** url-map. Never add `httpsRedirect` to
`moonlight-map`: Google does not allow it on a map used by an https proxy.

## Step 0. Set the project and look first (read-only)

```bash
gcloud config set project gen-lang-client-0778260408
```

```bash
gcloud compute forwarding-rules list --global
```

Find the existing port-443 rule and note its `LOAD_BALANCING_SCHEME`
(`EXTERNAL_MANAGED` for the global external Application Load Balancer).
The new rule must use the **same** scheme. Also check the address:

```bash
gcloud compute addresses describe moonlight-ip --global --format="value(address,status)"
```

Expect `136.81.21.226` and `IN_USE`. Two rules may share one address if
their ports differ (80 and 443).

## Step 1. The redirect url-map (YAML)

Save exactly this as `moonlight-http-redirect-map.yaml`:

```yaml
name: moonlight-http-redirect
description: Port 80 only. Sends every request to https with a 301.
defaultUrlRedirect:
  httpsRedirect: true
  redirectResponseCode: MOVED_PERMANENTLY_DEFAULT
```

Rules that caused schema errors before, so do not add them:

- No `defaultService`. A map with `defaultUrlRedirect` must not also name a
  backend. Exactly one of the two.
- No `hostRules`, `pathMatchers`, `kind`, `id`, `selfLink`, `fingerprint`.
- The code must be `MOVED_PERMANENTLY_DEFAULT` (that is 301). The word
  `MOVED_PERMANENTLY` is not valid.
- `httpsRedirect` is a true/false value, not the text "https".

### How this YAML was checked (offline, nothing sent to Google)

It was run through the same JSON schema that `gcloud compute url-maps
import` uses on your computer (`googlecloudsdk/schemas/compute/v1/UrlMap.yaml`,
Google Cloud SDK 570.0.0), and the allowed `redirectResponseCode` values were
read from Google's published Compute v1 API description. Result: accepted.
As a control, the same file with `MOVED_PERMANENTLY` was rejected on
`defaultUrlRedirect.redirectResponseCode`.

This check cannot see the server side (permissions, names already in use).
The importer can still refuse for those reasons.

## Step 2. Create the map, proxy and forwarding rule

```bash
gcloud compute url-maps import moonlight-http-redirect --source=moonlight-http-redirect-map.yaml --global
```

(`import` creates the map when the name is new.)

```bash
gcloud compute target-http-proxies create moonlight-http-proxy --url-map=moonlight-http-redirect --global
```

```bash
gcloud compute forwarding-rules create moonlight-http-rule --global --load-balancing-scheme=EXTERNAL_MANAGED --address=moonlight-ip --ports=80 --target-http-proxy=moonlight-http-proxy
```

If Step 0 showed a different scheme on the port-443 rule, use that scheme.
The rule can take a few minutes to start answering.

## Step 3. Check it

```bash
curl -I http://moonlightclues.com
```

Expect:

```
HTTP/1.1 301 Moved Permanently
location: https://moonlightclues.com/
```

Also check that a path and query survive, and that https still works:

```bash
curl -I "http://moonlightclues.com/disease/test?q=1"
```

```bash
curl -I https://moonlightclues.com
```

The first should give a 301 whose `location` is `https://moonlightclues.com/disease/test?q=1`.
The second should give the normal page response (200), unchanged.

If curl cannot connect at all, wait a few minutes. If it still cannot, run the
undo below.

## Undo

Delete in this order (a rule needs its proxy, a proxy needs its map):

```bash
gcloud compute forwarding-rules delete moonlight-http-rule --global
```

```bash
gcloud compute target-http-proxies delete moonlight-http-proxy --global
```

```bash
gcloud compute url-maps delete moonlight-http-redirect --global
```

After the undo, port 443 and `moonlight-map` are exactly as before, because
none of them was touched. Browsers remember a 301, so someone who already
followed it may keep going to https for a while. That is the safe direction.

## Not covered here

- Whether a browser that cached the redirect needs clearing.
- HSTS (a header that makes browsers insist on https). Not part of this ticket.
