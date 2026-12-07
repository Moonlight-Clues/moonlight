# MCP uptime check (ticket D7)

UNSIGNED. Kashish signs these words before they are treated as final.

The service's runbook is `docs/MCP_SERVICE.md`; its section "The uptime check (ticket D7)" repeats these steps.

The check stays off until a repository variable is set. Every job looks at that variable first, so nothing runs while it is unset.

## Turn it on

1. Open the repository on GitHub: Settings, then Secrets and variables, then Actions.
2. Put the MCP address in the secret `MCP_CHECK_URL`, or in the variable `MCP_CHECK_URL` if you would rather not use a secret. When both are set, the secret is the one that is used.
3. Add the variable `MCP_CHECK_ENABLED` and set it to `1`.

Use the exact address that accepts POST. A redirect counts as a failure.

The workflow then runs every 10 minutes. You can also run it from the Actions tab. It opens one session with no sign-in, asks for the tool list, and fails if that list is empty or if POST answers 405. A failure makes the script exit non-zero, so the scheduled run fails and GitHub tells the workflow's owner privately. Nothing is posted in the repository: no issue and no comment.

The workflow installs its packages with `pip install -r requirements.txt -c constraints.txt`, so `requests` is the exact version pinned there.

The address is not printed in the log.

## Turn it off

Set `MCP_CHECK_ENABLED` to anything other than `1`, or delete the variable. Every job checks this first, so the check stops. You can leave the address in place.
