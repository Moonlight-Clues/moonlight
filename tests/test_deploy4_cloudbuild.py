"""Tickets DEPLOY4 and DEPLOY5. Every merge deploys the MCP too; switches come from deploy files.

DEPLOY5: a Switches step on python:3.13-slim writes /workspace/site_switches and
/workspace/mcp_switches; Deploy and MCP read them (cloud-sdk:slim has no python3).

EXAMPLE (from the ticket):
- cloudbuild.yaml is the trigger's four inline steps word for word (Build, Push, "Is this
  main's newest commit", Deploy; image asia-south1-docker.pkg.dev/gen-lang-client-0778260408/
  cloud-run-source-deploy/moonlight/moonlight:$COMMIT_SHA, service "moonlight", region
  asia-south1), with the website's *_ENABLED switches in Deploy's own command, then a step MCP
  with the same deploy-ok guard: the same image and the MCP's switches on moonlight-mcp.
- Always --update-env-vars: never --set-env-vars, never "services replace".
- scripts/env_from_deploy.py prints exactly the *_ENABLED pairs of each file. The ticket said
  website 15, MCP 12, "check the counts against the files": the website file holds 17
  (SITEMAP_ENABLED and STRUCTURED_DATA_ENABLED as well, see test_deploy1_switches.py), the MCP 12,
  then 15 once Shreshth turned on MCP_CLAIM_CHECK, MCP_SHAPE_VIEW and MCP_SHAPE_IMAGE (18:23 IST).

No network, no gcloud, no git. PyYAML is not installed in CI, so cloudbuild.yaml is written in
YAML's JSON-style form (comment lines on top, then one {...}) and read here with json.
"""
import importlib.util
import json
import pathlib
import re
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLOUDBUILD = ROOT / "cloudbuild.yaml"
SCRIPT = ROOT / "scripts" / "env_from_deploy.py"
MAIN_YAML = ROOT / "deploy" / "service.yaml"
MCP_YAML = ROOT / "deploy" / "mcp-service.yaml"
RUNBOOK = ROOT / "docs" / "MCP_SERVICE.md"

IMAGE = ("asia-south1-docker.pkg.dev/gen-lang-client-0778260408/cloud-run-source-deploy/"
         "moonlight/moonlight:$COMMIT_SHA")

spec = importlib.util.spec_from_file_location("env_from_deploy", SCRIPT)
efd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(efd)

# The switches as the two files hold them today (same as test_deploy1_switches.py).
WEBSITE_ON = {
    "SITEMAP_ENABLED": "on", "STRUCTURED_DATA_ENABLED": "on",
    "MEDICINE_PAGES_ENABLED": "on", "ONE_SEARCH_ENABLED": "on", "PROTEIN_PAGES_ENABLED": "on",
    "GUIDE_PAGE_ENABLED": "on", "HOME_V2_ENABLED": "on", "HOME_V3_ENABLED": "on", "HOME_SKY_ENABLED": "on",
    "AGENTS_PAGE_ENABLED": "1", "TRIALS_PAGE_ENABLED": "1", "MCP_TRIALS_TOOL_ENABLED": "1",
    "CORRECTIONS_KEEP_TRIALS_ENABLED": "1", "TRIALS_SYNONYMS_ENABLED": "1", "MCP_TRIAL_DETAIL_ENABLED": "1",
    "DESCRIPTION_CREDITS_ENABLED": "1", "NARROWER_HAND_LIST_ENABLED": "1", "TRIALS_FAMILY_FIX_ENABLED": "1",
    "MCP_CLAIM_CHECK_ENABLED": "1", "MCP_SHAPE_VIEW_ENABLED": "1", "MCP_SHAPE_IMAGE_ENABLED": "1",
    "EXPANDED_ACCESS_ENABLED": "1",  # ticket EA5
    "SCIENTIST_VIEW_ENABLED": "1",  # ticket SWREC1
    "RATE_LIMIT_ENABLED": "on",  # ticket SWREC2
}
MCP_ON = {
    "DATA_JSON_ENABLED": "1", "MEDICINE_PAGES_ENABLED": "1", "ONE_SEARCH_ENABLED": "1",
    "PROTEIN_PAGES_ENABLED": "1", "MCP_TRIALS_TOOL_ENABLED": "1", "CORRECTIONS_KEEP_TRIALS_ENABLED": "1",
    "TRIALS_SYNONYMS_ENABLED": "1", "MCP_TRIAL_DETAIL_ENABLED": "1",
    "DESCRIPTION_CREDITS_ENABLED": "1", "NARROWER_HAND_LIST_ENABLED": "1", "TRIALS_FAMILY_FIX_ENABLED": "1",
    "MCP_CLIENT_NAMES_ENABLED": "1",
    "MCP_CLAIM_CHECK_ENABLED": "1", "MCP_SHAPE_VIEW_ENABLED": "1", "MCP_SHAPE_IMAGE_ENABLED": "1",
    "MCP_APP_ENABLED": "1",  # ticket APP8
    "EXPANDED_ACCESS_ENABLED": "1",  # ticket EA5
    "SCIENTIST_VIEW_ENABLED": "1",  # ticket SWREC1
}


# ---------- cloudbuild.yaml ----------
#
# Steps 1 to 3 are the trigger's inline steps: Build, Push, "Is this main's newest commit".
# DEPLOY4 added switches in Deploy and step MCP; DEPLOY5 adds Switches (python image) before
# Deploy so cloud-sdk:slim never calls python3.

# The trigger keeps these; the file only names them.
TRIGGER_SUBSTITUTIONS = {
    "_AR_HOSTNAME": "asia-south1-docker.pkg.dev", "_AR_PROJECT_ID": "gen-lang-client-0778260408",
    "_AR_REPOSITORY": "cloud-run-source-deploy", "_DEPLOY_REGION": "asia-south1",
    "_PLATFORM": "managed", "_SERVICE_NAME": "moonlight", "_TRIGGER_ID": "the-trigger",
}
BUILT_IN = {"COMMIT_SHA": "$COMMIT_SHA", "BUILD_ID": "$BUILD_ID", "REPO_NAME": "moonlight"}
IMAGE_WORDS = "$_AR_HOSTNAME/$_AR_PROJECT_ID/$_AR_REPOSITORY/$REPO_NAME/$_SERVICE_NAME:$COMMIT_SHA"
SDK = "gcr.io/google.com/cloudsdktool/cloud-sdk:slim"
PYTHON_SLIM = "python:3.13-slim"
GUARD = 'if [ ! -f /workspace/deploy-ok ]; then echo "Not deploying: a newer commit is on main."; exit 0; fi'
SITE_SWITCHES_CMD = ("python3 scripts/env_from_deploy.py deploy/service.yaml > "
                     "/workspace/site_switches")
MCP_SWITCHES_CMD = ("python3 scripts/env_from_deploy.py deploy/mcp-service.yaml > "
                    "/workspace/mcp_switches")
LABELS = ("--labels=managed-by=gcp-cloud-build-deploy-cloud-run,commit-sha=$COMMIT_SHA,"
          "gcb-build-id=$BUILD_ID,gcb-trigger-id=$_TRIGGER_ID")
# Ticket INV1: the investors settings set by hand on 20 Dec 2026, stated on every deploy.
INVESTORS_SETTINGS = (
    "--execution-environment=gen2"
    " --add-volume=name=investors-private,type=cloud-storage,bucket=moonlight-investors-private,readonly=true"
    " --add-volume-mount=volume=investors-private,mount-path=/investors-private"
    " --update-secrets=INVESTORS_PASSWORD_HASH=INVESTORS_PASSWORD_HASH:latest,"
    "INVESTORS_SESSION_SECRET=INVESTORS_SESSION_SECRET:latest,INVESTORS_BOOKING_URL=INVESTORS_BOOKING_URL:latest")


def _build():
    text = CLOUDBUILD.read_text(encoding="utf-8")
    body = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    return json.loads(body)


def _steps():
    return _build()["steps"]


def _step(step_id):
    return {step["id"]: step for step in _steps()}[step_id]


def _script(step_id):
    step = _step(step_id)
    assert step["entrypoint"] == "bash" and step["args"][0] == "-c" and len(step["args"]) == 2
    return step["args"][1]


def _as_cloud_build_fills_it(words):
    """Replace $NAME the way Cloud Build does with the trigger's values; $$ stays one $."""
    values = {**TRIGGER_SUBSTITUTIONS, **BUILT_IN}
    words = words.replace("$$", "\0")
    words = re.sub(r"\$([A-Za-z_][A-Za-z0-9_]*)", lambda m: values[m.group(1)], words)
    return words.replace("\0", "$")


def test_cloudbuild_parses_into_the_seven_steps_in_order():
    assert [step["id"] for step in _steps()] == [
        "Build", "Push", "Is this main's newest commit", "Switches", "Deploy", "MCP",
        "Alerts jobs"]


def test_the_steps_run_one_after_another():
    # No waitFor: each step starts when the one before has succeeded; the first failure
    # fails the build and Cloud Build names that step.
    for step in _steps():
        assert "waitFor" not in step, step["id"]


def test_options_and_timeout_are_the_triggers_plus_one_hour():
    build = _build()
    assert build["options"] == {"machineType": "E2_HIGHCPU_32", "logging": "CLOUD_LOGGING_ONLY",
                                "substitutionOption": "ALLOW_LOOSE"}
    assert build["timeout"] == "3600s"
    # The trigger keeps its substitutions; the file does not override them.
    assert "substitutions" not in build


def test_build_and_push_are_the_triggers_steps():
    assert _step("Build") == {"id": "Build", "name": "gcr.io/cloud-builders/docker",
                              "args": ["build", "--no-cache", "-t", IMAGE_WORDS, ".", "-f", "Dockerfile"]}
    assert _step("Push") == {"id": "Push", "name": "gcr.io/cloud-builders/docker",
                             "args": ["push", IMAGE_WORDS]}


def test_the_image_is_todays_path_and_tag():
    assert _as_cloud_build_fills_it(IMAGE_WORDS) == IMAGE


def test_the_switches_step_writes_both_switch_files_on_python_slim():
    step = _step("Switches")
    assert step["name"] == PYTHON_SLIM
    lines = _script("Switches").strip().splitlines()
    assert lines == [
        "set -euo pipefail",
        SITE_SWITCHES_CMD,
        MCP_SWITCHES_CMD,
    ]


def test_the_newest_commit_step_writes_deploy_ok_only_for_mains_newest_commit():
    step = _step("Is this main's newest commit")
    assert step["name"] == "gcr.io/cloud-builders/git"
    script = _script("Is this main's newest commit")
    assert ("head=$$(git ls-remote https://github.com/Moonlight-Clues/moonlight.git refs/heads/main "
            "| cut -f1)") in script
    assert re.search(r'if \[ -z "\$\$head" \]; then echo "[^"]*"; exit 1; fi', script)
    assert re.search(r'if \[ "\$\$head" = "\$COMMIT_SHA" \]; then\n\s+touch /workspace/deploy-ok\nelse\n'
                     r'\s+echo "Skipping the deploy[^"]*The newer build deploys\."\nfi', script)


def test_deploy_is_the_triggers_command_with_the_websites_switches_in_it():
    step = _step("Deploy")
    assert step["name"] == SDK
    script = _script("Deploy")
    lines = script.strip().splitlines()
    assert lines[0] == "set -euo pipefail"
    assert lines[1] == GUARD
    assert lines[2] == "SWITCHES=$$(cat /workspace/site_switches)"
    assert lines[3] == ("gcloud run services update $_SERVICE_NAME --platform=managed --image=" + IMAGE_WORDS
                        + " " + LABELS + ' --update-env-vars="$$SWITCHES" ' + INVESTORS_SETTINGS
                        + ' --region=$_DEPLOY_REGION --quiet')
    assert len(lines) == 4  # one gcloud command: one revision, not two
    assert _as_cloud_build_fills_it(lines[3]).startswith("gcloud run services update moonlight --platform")
    assert "--region=asia-south1" in _as_cloud_build_fills_it(lines[3])


def test_the_mcp_step_comes_after_deploy_with_the_same_guard_and_image():
    step = _step("MCP")
    assert step["name"] == SDK
    lines = _script("MCP").strip().splitlines()
    assert lines == [
        "set -euo pipefail",
        GUARD,
        "SWITCHES=$$(cat /workspace/mcp_switches)",
        "gcloud run services update moonlight-mcp --platform=managed --image=" + IMAGE_WORDS
        + ' --update-env-vars="$$SWITCHES" --region=$_DEPLOY_REGION --quiet',
    ]
    assert f"--image={IMAGE}" in _as_cloud_build_fills_it(lines[3])


def test_no_step_sets_or_replaces():
    text = CLOUDBUILD.read_text(encoding="utf-8")
    for banned in ("--set-env-vars", "services replace", "--clear-env-vars", "--remove-env-vars",
                   "--env-vars-file", "add-iam-policy-binding", "allUsers", "--allow-unauthenticated",
                   "volumes"):
        assert banned not in text, banned
    for step in _steps():
        args = step.get("args", [])
        assert not (len(args) >= 3 and args[:3] == ["run", "services", "replace"]), step["id"]


def test_every_substitution_is_the_triggers_or_cloud_builds_own():
    # Cloud Build replaces $NAME itself; a shell variable must be written $$NAME.
    allowed = set(TRIGGER_SUBSTITUTIONS) | set(BUILT_IN)
    text = CLOUDBUILD.read_text(encoding="utf-8").replace("$$", "")
    for name in re.findall(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)", text):
        assert name in allowed, name


def test_no_key_in_the_build_file():
    text = CLOUDBUILD.read_text(encoding="utf-8")
    assert "GEMINI_API_KEY" not in text
    assert re.search(r"AIza[0-9A-Za-z_\-]{20,}", text) is None


# ---------- scripts/env_from_deploy.py ----------

def _pairs(line):
    return dict(item.split("=", 1) for item in line.split(","))


def test_website_file_gives_its_24_switches():  # ticket SWREC2 added RATE_LIMIT_ENABLED (was 23)
    line = efd.switches_line(MAIN_YAML.read_text(encoding="utf-8"))
    assert _pairs(line) == WEBSITE_ON
    assert len(line.split(",")) == 24


def test_mcp_file_gives_its_18_switches():  # ticket SWREC1 added SCIENTIST_VIEW_ENABLED (was 17)
    line = efd.switches_line(MCP_YAML.read_text(encoding="utf-8"))
    assert _pairs(line) == MCP_ON
    assert len(line.split(",")) == 18


def test_only_enabled_names_are_printed():
    for path in (MAIN_YAML, MCP_YAML):
        for name in _pairs(efd.switches_line(path.read_text(encoding="utf-8"))):
            assert name.endswith("_ENABLED"), name
    # Never the other settings or the key.
    line = efd.switches_line(MAIN_YAML.read_text(encoding="utf-8"))
    for other in ("CANONICAL_HOST", "PROXIES_IN_FRONT", "GEMINI_API_KEY", "DISEASE_ADDRESS_REDIRECTS"):
        assert other not in line


def test_the_script_prints_the_line_from_the_command_line():
    out = subprocess.run([sys.executable, str(SCRIPT), str(MCP_YAML)], capture_output=True,
                         text=True, check=True).stdout
    assert out == efd.switches_line(MCP_YAML.read_text(encoding="utf-8")) + "\n"


SMALL = """\
        env:
        - name: A_ENABLED
          value: "1"
        - name: OTHER
          value: x
        - name: B_ENABLED
          value: on
"""


def test_quoted_and_unquoted_values_keep_the_file_order():
    assert efd.switches_line(SMALL) == "A_ENABLED=1,B_ENABLED=on"


@pytest.mark.parametrize("text, why", [
    ("env:\n- name: OTHER\n  value: x\n", "no *_ENABLED"),
    ("- name: A_ENABLED\n  value: \"1\"\n- name: A_ENABLED\n  value: \"1\"\n", "twice"),
    ("- name: A_ENABLED\n  value: \"a,b\"\n", "comma"),
    ("- name: A_ENABLED\n  valueFrom:\n    secretKeyRef:\n", "no value"),
    ("- name: A_ENABLED\n  value: \"\"\n", "empty"),
])
def test_a_file_it_cannot_trust_is_refused(text, why):
    with pytest.raises(ValueError):
        efd.switches_line(text)


def test_a_refused_file_exits_non_zero(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("- name: OTHER\n  value: x\n", encoding="utf-8")
    run = subprocess.run([sys.executable, str(SCRIPT), str(bad)], capture_output=True, text=True)
    assert run.returncode != 0 and run.stdout == ""


# ---------- the runbook ----------

def test_runbook_says_how_it_works_now_and_has_the_one_command_rollback():
    text = RUNBOOK.read_text(encoding="utf-8")
    assert "### Updating it to a newer commit" not in text
    assert "The main site's trigger does not deploy this service." not in text
    for needle in ("cloudbuild.yaml", "scripts/env_from_deploy.py", "--update-env-vars",
                   "deploy-ok", "Is this main's newest commit", "`MCP`", "one revision"):
        assert needle in text, needle
    assert ("gcloud run services update moonlight-mcp --region asia-south1 --image "
            "asia-south1-docker.pkg.dev/gen-lang-client-0778260408/cloud-run-source-deploy/"
            "moonlight/moonlight:PREVIOUS_SHA") in text


def test_alerts_jobs_step_updates_both_jobs_and_skips_a_missing_one():
    # ALERTS4: after MCP, same guard, image only (no env changes); a missing job is a notice.
    script = _script("Alerts jobs")
    assert [step["id"] for step in _steps()][-1] == "Alerts jobs"
    assert GUARD in script
    for job in ("moonlight-alerts-daily", "moonlight-alerts-weekly"):
        assert job in script
    assert "gcloud run jobs describe $$job --region=asia-south1" in script
    assert "gcloud run jobs update $$job --image=" + IMAGE_WORDS in script
    assert "NOTICE" in script and "skipped" in script
    assert "env-vars" not in script
