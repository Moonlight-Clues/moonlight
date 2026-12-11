"""Ticket DEPLOY4. Every merge deploys the MCP too, and the switches come from the deploy files.

EXAMPLE (from the ticket):
- cloudbuild.yaml builds and deploys the site exactly as the trigger does today (image
  asia-south1-docker.pkg.dev/gen-lang-client-0778260408/cloud-run-source-deploy/moonlight/
  moonlight:$COMMIT_SHA, service "moonlight", region asia-south1), then, only after that:
  the MCP gets the same image, then each service gets the *_ENABLED switches from its file.
- Always --update-env-vars: never --set-env-vars, never "services replace".
- scripts/env_from_deploy.py prints exactly the *_ENABLED pairs of each file. The ticket said
  website 15, MCP 12, "check the counts against the files": the website file holds 17
  (SITEMAP_ENABLED and STRUCTURED_DATA_ENABLED as well, see test_deploy1_switches.py), the MCP 12.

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
    "GUIDE_PAGE_ENABLED": "on", "HOME_V2_ENABLED": "on", "HOME_SKY_ENABLED": "on",
    "AGENTS_PAGE_ENABLED": "1", "TRIALS_PAGE_ENABLED": "1", "MCP_TRIALS_TOOL_ENABLED": "1",
    "CORRECTIONS_KEEP_TRIALS_ENABLED": "1", "TRIALS_SYNONYMS_ENABLED": "1", "MCP_TRIAL_DETAIL_ENABLED": "1",
    "DESCRIPTION_CREDITS_ENABLED": "1", "NARROWER_HAND_LIST_ENABLED": "1", "TRIALS_FAMILY_FIX_ENABLED": "1",
}
MCP_ON = {
    "DATA_JSON_ENABLED": "1", "MEDICINE_PAGES_ENABLED": "1", "ONE_SEARCH_ENABLED": "1",
    "PROTEIN_PAGES_ENABLED": "1", "MCP_TRIALS_TOOL_ENABLED": "1", "CORRECTIONS_KEEP_TRIALS_ENABLED": "1",
    "TRIALS_SYNONYMS_ENABLED": "1", "MCP_TRIAL_DETAIL_ENABLED": "1",
    "DESCRIPTION_CREDITS_ENABLED": "1", "NARROWER_HAND_LIST_ENABLED": "1", "TRIALS_FAMILY_FIX_ENABLED": "1",
    "MCP_CLIENT_NAMES_ENABLED": "1",
}


# ---------- cloudbuild.yaml ----------

def _build():
    text = CLOUDBUILD.read_text(encoding="utf-8")
    body = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    return json.loads(body)


def _steps():
    return _build()["steps"]


def _ids():
    return [step["id"] for step in _steps()]


def _words(step):
    """Everything a step runs, as one string."""
    return " ".join([step.get("entrypoint", "")] + list(step.get("args", [])))


def test_cloudbuild_parses_and_every_step_has_its_own_name():
    steps = _steps()
    assert steps
    ids = _ids()
    assert all(ids) and len(ids) == len(set(ids))


def test_the_steps_run_one_after_another():
    # No waitFor anywhere: Cloud Build then runs each step after the one before has
    # succeeded, and stops at the first that fails (the build fails, naming that step).
    for step in _steps():
        assert "waitFor" not in step, step["id"]


def test_the_site_steps_build_push_and_deploy_todays_image_and_service():
    steps = {step["id"]: step for step in _steps()}
    build = steps["site-build"]
    assert build["name"] == "gcr.io/cloud-builders/docker"
    assert build["args"] == ["build", "--no-cache", "-t", IMAGE, ".", "-f", "Dockerfile"]
    push = steps["site-push"]
    assert push["name"] == "gcr.io/cloud-builders/docker"
    assert push["args"] == ["push", IMAGE]
    deploy = steps["site-deploy"]
    assert deploy["entrypoint"] == "gcloud"
    args = deploy["args"]
    assert args[:4] == ["run", "services", "update", "moonlight"]
    assert f"--image={IMAGE}" in args
    assert "--region=asia-south1" in args
    assert _build()["images"] == [IMAGE]


def test_the_build_has_time_for_the_pages_build():
    # check-deploy.yml waits up to 35 minutes; Cloud Build's own default is 10 minutes.
    seconds = int(_build()["timeout"].rstrip("s"))
    assert seconds >= 2100


def test_the_mcp_steps_come_after_the_site_deploy():
    ids = _ids()
    deploy = ids.index("site-deploy")
    for later in ("mcp-image", "site-switches", "mcp-switches"):
        assert ids.index(later) > deploy, later
    assert ids[-3:] == ["mcp-image", "site-switches", "mcp-switches"]


def test_the_mcp_gets_the_same_image():
    step = {s["id"]: s for s in _steps()}["mcp-image"]
    assert step["entrypoint"] == "gcloud"
    assert step["args"][:4] == ["run", "services", "update", "moonlight-mcp"]
    assert f"--image={IMAGE}" in step["args"]
    assert "--region=asia-south1" in step["args"]


def test_each_service_gets_the_switches_from_its_own_file():
    steps = {s["id"]: s for s in _steps()}
    read = _words(steps["read-switches"])
    assert "scripts/env_from_deploy.py deploy/service.yaml" in read
    assert "scripts/env_from_deploy.py deploy/mcp-service.yaml" in read
    site = _words(steps["site-switches"])
    mcp = _words(steps["mcp-switches"])
    assert "gcloud run services update moonlight --region asia-south1 --update-env-vars" in site
    assert "gcloud run services update moonlight-mcp --region asia-south1 --update-env-vars" in mcp
    assert "moonlight-mcp" not in site


def test_the_switches_are_read_before_anything_is_built_or_deployed():
    # A broken deploy file stops the build before the site or the MCP changes.
    assert _ids()[0] == "read-switches"


def test_no_step_sets_or_replaces():
    text = CLOUDBUILD.read_text(encoding="utf-8")
    for banned in ("--set-env-vars", "services replace", "--clear-env-vars", "--remove-env-vars",
                   "--env-vars-file", "add-iam-policy-binding", "allUsers", "--allow-unauthenticated"):
        assert banned not in text, banned
    for step in _steps():
        args = step.get("args", [])
        assert not (len(args) >= 3 and args[:3] == ["run", "services", "replace"]), step["id"]


def test_shell_variables_are_escaped_from_cloud_build():
    # Cloud Build replaces $NAME itself; a shell variable must be written $$NAME.
    allowed = {"COMMIT_SHA", "BUILD_ID", "_TRIGGER_ID"}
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


def test_website_file_gives_its_17_switches():
    line = efd.switches_line(MAIN_YAML.read_text(encoding="utf-8"))
    assert _pairs(line) == WEBSITE_ON
    assert len(line.split(",")) == 17


def test_mcp_file_gives_its_12_switches():
    line = efd.switches_line(MCP_YAML.read_text(encoding="utf-8"))
    assert _pairs(line) == MCP_ON
    assert len(line.split(",")) == 12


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
                   "mcp-image", "site-switches", "mcp-switches"):
        assert needle in text, needle
    assert ("gcloud run services update moonlight-mcp --region asia-south1 --image "
            "asia-south1-docker.pkg.dev/gen-lang-client-0778260408/cloud-run-source-deploy/"
            "moonlight/moonlight:PREVIOUS_SHA") in text
