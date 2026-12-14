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

## The daily clean-up (ticket DOCTOR3b)

`python -m moonlight.alerts_job --expire-only` runs `delete_expired` and nothing else: it sends no mail, writes
no weekly record and reads no site files. It deletes unconfirmed sign-ups older than 7 days, so the privacy
line holds even in a week the weekly job doesn't run. Set it up as a daily Cloud Scheduler run, with the same
settings and service account as the weekly job. No schedule is set in the repo. With `DOCTOR_ALERTS_ENABLED`
off it deletes nothing.

## The weekly Cloud Run job and its schedule (ticket ALERTS4)

Cloud Build now moves both jobs, `moonlight-alerts-daily` and `moonlight-alerts-weekly`, to each new build's
image after the deploy (region `asia-south1`). A job that does not exist yet is skipped with a notice, so
the build never fails for it. Create the weekly job once, in Cloud Shell. Names in capitals are yours to fill in.
It copies the daily job's form: same image, service account, region and settings, with the weekly command.

```
REGION=asia-south1
PROJECT_ID=$(gcloud config get-value project)

# Read the daily job's form first (image, service account, env var NAMES). Values are not printed here.
gcloud run jobs describe moonlight-alerts-daily --region=$REGION --format="yaml(spec.template.spec.template.spec.serviceAccountName,spec.template.spec.template.spec.containers[0].image,spec.template.spec.template.spec.containers[0].env[].name)"

# Create the weekly job: the daily job's image and service account, the weekly command.
IMAGE=$(gcloud run jobs describe moonlight-alerts-daily --region=$REGION --format="value(spec.template.spec.template.spec.containers[0].image)")
SA=$(gcloud run jobs describe moonlight-alerts-daily --region=$REGION --format="value(spec.template.spec.template.spec.serviceAccountName)")
gcloud run jobs create moonlight-alerts-weekly --region=$REGION --image="$IMAGE" --service-account="$SA" \
  --command=python --args=-m,moonlight.alerts_job --max-retries=0 --task-timeout=900s
```

Give it the daily job's settings (`DOCTOR_ALERTS_ENABLED`, the Firestore project, database and location, and the
rest). Change settings with `--update-env-vars` only, never `--set-env-vars`, so nothing already there is
dropped. The Resend key comes from a secret, never typed here and never printed:

```
gcloud run jobs update moonlight-alerts-weekly --region=$REGION --update-env-vars=DOCTOR_ALERTS_ENABLED=1
gcloud run jobs update moonlight-alerts-weekly --region=$REGION --update-secrets=RESEND_API_KEY=RESEND_API_KEY:latest
```

Copy the other variable names from the first command's list the same way (`--update-env-vars=NAME=value`).
Then the Cloud Scheduler entry, Mondays at 04:17 UTC, calling the job as the daily entry's service account:

```
SCHED_SA=$(gcloud scheduler jobs describe moonlight-alerts-daily --location=$REGION --format="value(httpTarget.oauthToken.serviceAccountEmail)")
gcloud scheduler jobs create http moonlight-alerts-weekly --location=$REGION --schedule="17 4 * * 1" --time-zone=UTC \
  --uri="https://$REGION-run.googleapis.com/apis/run.googleapis.com/v1/namespaces/$PROJECT_ID/jobs/moonlight-alerts-weekly:run" \
  --http-method=POST --oauth-service-account-email="$SCHED_SA"
```

Check: `gcloud run jobs execute moonlight-alerts-weekly --region=$REGION --wait`. The first run keeps what it
sees and sends nothing.
