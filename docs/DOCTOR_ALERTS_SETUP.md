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
