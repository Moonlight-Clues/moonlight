# Doctor View alerts: setup (tickets DOCTOR2, DOCTOR3)

Everything here stays off until `DOCTOR_ALERTS_ENABLED` is set to 1. Nothing in this file is done by the code.

## Settings (environment, on the Cloud Run service and on the weekly job)

- `DOCTOR_ALERTS_ENABLED`: 1 to switch alerts on. Off by default.
- `DOCTOR_ALERTS_FIRESTORE_PROJECT`, `DOCTOR_ALERTS_FIRESTORE_DATABASE`, `DOCTOR_ALERTS_FIRESTORE_LOCATION`:
  the Firestore database for the subscribers (collection `doctor_alerts`) and the weekly job's record
  (collection `doctor_alert_weeks`, ids only).
- `RESEND_API_KEY`: the Resend key, from Secret Manager. Never in the repo, a file or a log.

## The service account

The Cloud Run service and the weekly job sign in as their own service account. That account needs:

- read and write on documents in the alerts database (for example the role Cloud Datastore User);
- **`datastore.databases.get`** on that database. The store reads the database's location the first time it
  is used and refuses to work if the location does not match `DOCTOR_ALERTS_FIRESTORE_LOCATION` or cannot be
  read. Without this permission every sign-up answers "not working just now" and the job sends nothing.
  Give it through a role that includes it, or a custom role.

To check it as that account: `gcloud firestore databases describe --database=DATABASE --project=PROJECT`
should print the database with its `locationId`.

## Resend

The sender is "Moonlight alerts" <alerts@moonlightclues.com>, so moonlightclues.com must be verified in Resend
before the switch goes on.

## The weekly job

`python -m moonlight.alerts_job` sends each department's weekly email and runs `delete_expired`. No schedule is
set in the repo; a Cloud Scheduler job can run it later. The first run keeps what it sees and sends nothing.
The weekly job needs `DOCTOR_VIEW_ENABLED=1` on its job, as the service has.

## The daily clean-up (ticket DOCTOR3b)

`python -m moonlight.alerts_job --expire-only` runs `delete_expired` and nothing else: it sends no mail, writes
no weekly record and reads no site files. It deletes unconfirmed sign-ups older than 7 days, so the privacy
line holds even in a week the weekly job doesn't run. Set it up as a daily Cloud Scheduler run, with the same
settings and service account as the weekly job. No schedule is set in the repo. With `DOCTOR_ALERTS_ENABLED`
off it deletes nothing.

## The weekly Cloud Run job and its schedule (ticket ALERTS4)

Cloud Build moves both jobs, `moonlight-alerts-daily` and `moonlight-alerts-weekly`, to each new build's
image after the deploy (region `asia-south1`). A job that does not exist yet is skipped with a notice, so
the build never fails for it. Create the weekly job once, in Cloud Shell, as a whole copy of the daily job:
same image, service account, settings and secret reference (the secret is `resend-api-key`), with the one
difference that the weekly job has no `--expire-only` argument. Never `cat` or print `weekly.yaml`.

```
REGION=asia-south1

# 1. Export the daily job.
gcloud run jobs describe moonlight-alerts-daily --region=$REGION --format=export > weekly.yaml

# 2. Rename it and delete the "--expire-only" argument line, then check: this must print 0.
sed -i -e 's/moonlight-alerts-daily/moonlight-alerts-weekly/' -e '/expire-only/d' weekly.yaml
grep -c expire-only weekly.yaml

# 3. Create the weekly job from the copy, then remove the file.
gcloud run jobs replace weekly.yaml --region=$REGION
rm weekly.yaml
```

If the check in step 2 does not print 0, stop and do not run step 3. Nothing here sets or changes a setting by
hand, so no key is typed or printed.

Then the Cloud Scheduler entry, Mondays at 04:17 UTC. First read where the daily entry lives: run
`gcloud scheduler jobs list --location=asia-south1`; if the daily entry is not there, try
`--location=europe-west1`. Use that same location below as `SCHED_LOCATION`.

```
SCHED_LOCATION=asia-south1   # or europe-west1, whichever list showed the daily entry
PROJECT_ID=$(gcloud config get-value project)
SCHED_SA=$(gcloud scheduler jobs describe moonlight-alerts-daily --location=$SCHED_LOCATION --format="value(httpTarget.oauthToken.serviceAccountEmail)")
gcloud scheduler jobs create http moonlight-alerts-weekly --location=$SCHED_LOCATION --schedule="17 4 * * 1" --time-zone=UTC \
  --uri="https://$REGION-run.googleapis.com/apis/run.googleapis.com/v1/namespaces/$PROJECT_ID/jobs/moonlight-alerts-weekly:run" \
  --http-method=POST --oauth-service-account-email="$SCHED_SA"
```

Check: `gcloud run jobs execute moonlight-alerts-weekly --region=$REGION --wait`. The first run keeps what it
sees and sends nothing.
