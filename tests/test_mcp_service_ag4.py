"""Ticket AG4. The MCP's own Cloud Run service, moonlight-mcp.

Deploy files and a runbook only: nothing here creates or deploys a service.
These tests read files in the repo and call the wrapper app in memory. No network.

EXAMPLE (from the ticket, and MAIN 9's amendment):
- moonlight-mcp: asia-south1, min 0 and max 3 instances, 1 GiB, 30 s timeout,
  built from the same commit (the main site's image), no Firestore access.
- 60 calls a minute per client; the 61st gets 429.
- Its own /version with the fingerprint.
- The main service settings are unchanged. (The image's fingerprint changes on every merge, by
  design; the main site's Dockerfile CMD, requirements and service snapshot do not.)
- The public address is https://mcp.moonlightclues.com/mcp. The server answers on that
  host name and on the run.app name.
- / on that host is a short plain page: what this is, the five tools, the safety line and a
  link to moonlightclues.com/add (AG7b's page; MAIN 9 moved it from /agents). No "only",
  "broadest" or "free".
- The runbook names the exact DNS record a person adds. No bot changes DNS.
"""
import hashlib
import html
import importlib
import json
import pathlib
import re
import subprocess
import sys
import textwrap

from fastapi.testclient import TestClient

from moonlight import corrections_page, mcp_service, version

ROOT = pathlib.Path(__file__).resolve().parent.parent
MCP_YAML = ROOT / "deploy" / "mcp-service.yaml"
MAIN_YAML = ROOT / "deploy" / "service.yaml"
RUNBOOK = ROOT / "docs" / "MCP_SERVICE.md"
DOCKERFILE = ROOT / "Dockerfile"

PUBLIC = "mcp.moonlightclues.com"
RUN_APP = "moonlight-mcp-1038733794937.asia-south1.run.app"
RUN_APP_OLD_STYLE = "moonlight-mcp-cmqfl7bdda-el.a.run.app"


# ---------- the service settings (deploy/mcp-service.yaml) ----------

def _yaml() -> str:
    return MCP_YAML.read_text(encoding="utf-8")


def test_mcp_service_is_its_own_service_in_asia_south1():
    text = _yaml()
    assert re.search(r"(?m)^  name: moonlight-mcp$", text)
    assert "cloud.googleapis.com/location: asia-south1" in text


def test_mcp_service_scale_memory_and_timeout():
    text = _yaml()
    assert re.search(r'autoscaling\.knative\.dev/minScale: "0"', text)
    assert re.search(r'autoscaling\.knative\.dev/maxScale: "3"', text)
    assert re.search(r"(?m)^      timeoutSeconds: 30$", text)
    assert re.search(r"(?m)^            memory: 1Gi$", text)


def test_mcp_service_runs_the_main_sites_image_from_the_same_commit():
    # Same repository path as the live site's image; only the tag differs, and the tag is
    # the commit, filled in by the runbook: main after the AG4 merge, never the live image.
    main_image = re.search(r"image: (\S+):[0-9a-f]{40}", MAIN_YAML.read_text(encoding="utf-8")).group(1)
    assert f"image: {main_image}:COMMIT_SHA" in _yaml()
    assert "moonlight.mcp_service:app" in _yaml()
    assert "moonlight.api:app" not in _yaml()


def test_mcp_service_has_no_firestore_and_no_secrets():
    text = _yaml()
    # Its own service account, given no roles. Not the default compute account (Editor).
    assert "serviceAccountName: moonlight-mcp@PROJECT_ID.iam.gserviceaccount.com" in text
    assert "compute@developer.gserviceaccount.com" not in text
    assert re.search(r'- name: MOONLIGHT_FIRESTORE_CACHE\n\s+value: "0"', text)
    assert "FIRESTORE_DB" not in text
    assert "secretKeyRef" not in text and "GEMINI_API_KEY" not in text
    assert re.search(r"AIza[0-9A-Za-z_\-]{20,}", text) is None


def test_mcp_service_counts_one_entry_from_the_end():
    # MAIN 9: mcp.* is DNS only, so Google's front end alone sits in front: 1, the code's default too.
    assert re.search(r'- name: PROXIES_IN_FRONT\n\s+value: "1"', _yaml())
    assert mcp_service._proxies_in_front(None) == 1
    assert mcp_service.PROXIES_IN_FRONT == 1


def test_mcp_service_stays_private_until_ag7():
    text = _yaml()
    assert 'run.googleapis.com/invoker-iam-disabled: "true"' not in text
    assert "allUsers" not in text
    assert "CANONICAL_HOST" not in text  # it must not redirect to the main site's domain


def test_importing_and_starting_the_mcp_service_loads_no_firestore_library():
    code = textwrap.dedent("""
        import os, sys
        os.environ["MOONLIGHT_FIRESTORE_CACHE"] = "0"
        from fastapi.testclient import TestClient
        import moonlight.mcp_service as m
        with TestClient(m.app, base_url="https://mcp.moonlightclues.com") as client:
            client.get("/version")
            client.get("/")
        print(",".join(name for name in sys.modules if "firestore" in name))
    """)
    done = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr[-3000:]
    assert done.stdout.strip() == ""


def test_the_firestore_cache_switch_reads_the_services_zero():
    from moonlight import cache
    assert cache.FIRESTORE_VARIABLE == "MOONLIGHT_FIRESTORE_CACHE"


# ---------- host names ----------

async def _stub(scope, receive, send):
    """Stands in for AG3's MCP app, so these tests check the front door alone. (AG3's app needs its
    start-up step, which the SDK allows once per app; the real app is started once, in a
    subprocess, by test_the_real_mcp_app_answers_on_both_names_and_lists_the_five_tools.)"""
    if scope["type"] == "http":
        await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"application/json")]})
        await send({"type": "http.response.body", "body": b"{}"})


def _client(host: str = PUBLIC) -> TestClient:
    mcp_service.forget_clients()
    return TestClient(mcp_service.McpService(_stub), base_url=f"https://{host}")


def test_the_public_address_is_mcp_moonlightclues_com():
    assert mcp_service.PUBLIC_HOST == PUBLIC
    assert mcp_service.PUBLIC_ADDRESS == "https://mcp.moonlightclues.com/mcp"


def test_it_answers_on_the_public_name_and_on_the_run_app_names():
    for host in (PUBLIC, RUN_APP, RUN_APP_OLD_STYLE, f"{PUBLIC}:443"):
        assert _client(host).get("/version").status_code == 200, host
        assert _client(host).post("/mcp", json={}).status_code != 421, host


def test_it_refuses_other_host_names():
    for host in ("moonlightclues.com", "evil.example", "moonlight-1038733794937.asia-south1.run.app",
                 "mcp.moonlightclues.com.evil.example", "xmoonlight-mcp-1.asia-south1.run.app"):
        answer = _client(host).post("/mcp", json={})
        assert answer.status_code == 421, host
        assert answer.json() == {"error": mcp_service.WRONG_HOST}


def test_the_mcp_app_is_built_for_every_host():
    # AG3's http_app guards against DNS rebinding with localhost names unless told otherwise; the
    # host check above replaces that guard, so the app is built with a host that turns it off.
    # Review item 4: AG3's module is moonlight/mcp_server.py and it exposes `app` (AG3 at 6cb51f0a).
    assert mcp_service.INNER_APP == "moonlight.mcp_server:app"
    # AG3 builds `app` for the host in MCP_HTTP_HOST; 0.0.0.0 turns the SDK's localhost-only guard off.
    assert (mcp_service.INNER_HOST_SETTING, mcp_service.INNER_HOST) == ("MCP_HTTP_HOST", "0.0.0.0")
    assert re.search(r'- name: MCP_HTTP_HOST\n\s+value: "0.0.0.0"', _yaml())


def test_the_mcp_app_is_mcp_servers_app(monkeypatch):
    import types
    seen = []
    module = types.SimpleNamespace(app="ready")
    monkeypatch.delenv("MCP_HTTP_HOST", raising=False)

    def load(name):
        seen.append((name, mcp_service.os.environ.get("MCP_HTTP_HOST")))
        return module

    monkeypatch.setattr(mcp_service.importlib, "import_module", load)
    assert mcp_service._load_inner() == "ready"
    assert seen == [("moonlight.mcp_server", "0.0.0.0")]  # the host is set before AG3 builds its app


def test_new_visitor_readable_json_words_are_marked_unsigned():
    source = (ROOT / "moonlight" / "mcp_service.py").read_text(encoding="utf-8")
    for line in ('SERVICE_NAME = "moonlight-mcp"', 'NOT_BUILT = "The MCP tools are not in this build."',
                 'WRONG_HOST = "This address does not serve Moonlight\'s MCP."'):
        found = [row for row in source.splitlines() if row.startswith(line)]
        assert found and "UNSIGNED" in found[0], line
    # The 429 sentence is api.py's, already on the site.
    from moonlight import api
    assert mcp_service.TOO_MANY == api.TOO_MANY


# ---------- /version ----------

def test_version_gives_the_same_fingerprint_as_the_main_site():
    answer = _client().get("/version")
    assert answer.status_code == 200
    body = answer.json()
    assert body["service"] == "moonlight-mcp"
    assert body["fingerprint"] == version.FINGERPRINT
    assert body["revision"] == version.REVISION


# ---------- the page at / ----------

def _page() -> str:
    answer = _client().get("/")
    assert answer.status_code == 200
    assert answer.headers["content-type"] == "text/html; charset=utf-8"
    return answer.text


def test_home_page_says_what_this_is_names_the_five_tools_and_links_the_agents_page():
    page = _page()
    assert html.escape(mcp_service.PAGE_TITLE) in page
    five = ("moonlight_search", "moonlight_get_disease", "moonlight_get_medicine", "moonlight_get_protein",
            "moonlight_list_corrections")  # AG3's names (D1)
    for tool in five:
        assert f"<code>{tool}</code>" in page, tool
    assert mcp_service.TOOLS == five
    assert '<a href="https://moonlightclues.com/add">' in page  # AG7b's address
    assert "/agents" not in page
    assert "https://mcp.moonlightclues.com/mcp" in page


def test_home_page_carries_the_safety_line_word_for_word():
    assert corrections_page.SAFETY_LINE in _page()


def test_home_page_has_no_only_broadest_or_free():
    text = re.sub(r"<[^>]+>", " ", _page()).lower()
    for word in ("only", "broadest", "free"):
        assert word not in text, word


def test_home_page_words_are_marked_unsigned():
    source = (ROOT / "moonlight" / "mcp_service.py").read_text(encoding="utf-8")
    block = source.split("# ---- the page's words (UNSIGNED", 1)[1].split("# ---- end of the page's words", 1)[0]
    for name in ("PAGE_TITLE", "PAGE_WHAT", "PAGE_ADDRESS", "PAGE_TOOLS_HEADING", "PAGE_TOOLS", "PAGE_MORE"):
        assert f"\n{name} = " in block, name


def test_home_page_tools_match_the_mcp_server_when_it_is_built():
    try:
        mcp_server = importlib.import_module("moonlight.mcp_server")
    except ModuleNotFoundError as missing:
        assert missing.name in ("moonlight.mcp_server", "mcp"), missing
        return  # AG3 is not in this build yet
    assert tuple(mcp_server.TOOL_NAMES) == mcp_service.TOOLS


def test_home_page_and_version_are_not_counted(monkeypatch):
    monkeypatch.setattr(mcp_service, "_now", lambda: 1000.0)
    client = _client()
    for _ in range(70):
        assert client.get("/", headers={"x-forwarded-for": CALLER}).status_code == 200
        assert client.get("/version", headers={"x-forwarded-for": CALLER}).status_code == 200
    assert _call(client, CALLER).status_code != 429


# ---------- 60 calls a minute per client ----------

def _call(client, forwarded, path="/mcp"):
    return client.post(path, json={}, headers={"x-forwarded-for": forwarded})


# On both names Google's front end alone sits in front (MAIN 9: mcp.* is DNS only), and it
# writes the caller's address as the last entry.
CALLER = "203.0.113.7"


def test_sixty_calls_a_minute_then_429(monkeypatch):
    monkeypatch.setattr(mcp_service, "_now", lambda: 1000.0)
    client = _client()
    answers = [_call(client, CALLER).status_code for _ in range(60)]
    assert 429 not in answers
    over = _call(client, CALLER)
    assert over.status_code == 429
    assert over.json() == {"error": mcp_service.TOO_MANY}
    assert over.headers["retry-after"] == "60"


def test_each_client_has_its_own_count_on_the_public_name(monkeypatch):
    monkeypatch.setattr(mcp_service, "_now", lambda: 1000.0)
    client = _client()
    for _ in range(60):
        _call(client, CALLER)
    assert _call(client, CALLER).status_code == 429
    assert _call(client, "198.51.100.9").status_code != 429


def test_each_client_has_its_own_count_on_run_app(monkeypatch):
    monkeypatch.setattr(mcp_service, "_now", lambda: 1000.0)
    client = _client(RUN_APP)
    for _ in range(60):
        _call(client, "203.0.113.7")
    assert _call(client, "203.0.113.7").status_code == 429
    assert _call(client, "198.51.100.9").status_code != 429


def test_on_run_app_a_caller_cannot_dodge_the_count_by_writing_the_start_of_the_header(monkeypatch):
    monkeypatch.setattr(mcp_service, "_now", lambda: 1000.0)
    client = _client(RUN_APP)
    for n in range(60):
        _call(client, f"10.0.0.{n}, 203.0.113.7")
    assert _call(client, "10.9.9.9, 203.0.113.7").status_code == 429


def test_on_the_public_name_a_caller_cannot_dodge_the_count_either(monkeypatch):
    monkeypatch.setattr(mcp_service, "_now", lambda: 1000.0)
    client = _client()
    for n in range(60):
        _call(client, f"10.0.0.{n}, {CALLER}")
    assert _call(client, f"10.9.9.9, {CALLER}").status_code == 429


def test_the_count_frees_up_after_a_minute(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(mcp_service, "_now", lambda: clock[0])
    client = _client()
    for _ in range(60):
        _call(client, CALLER)
    assert _call(client, CALLER).status_code == 429
    clock[0] += 60.01
    assert _call(client, CALLER).status_code != 429


def test_refused_calls_are_not_counted(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(mcp_service, "_now", lambda: clock[0])
    client = _client()
    for _ in range(60):
        _call(client, CALLER)
    clock[0] += 30
    for _ in range(10):
        assert _call(client, CALLER).status_code == 429
    clock[0] += 30.01  # the first 60 are now older than a minute
    assert _call(client, CALLER).status_code != 429


def test_counted_calls_reach_the_mcp_app_and_refused_ones_do_not(monkeypatch):
    monkeypatch.setattr(mcp_service, "_now", lambda: 1000.0)
    reached = []

    async def inner(scope, receive, send):
        if scope["type"] == "http":
            reached.append(scope["path"])
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})

    mcp_service.forget_clients()
    client = TestClient(mcp_service.McpService(inner), base_url=f"https://{PUBLIC}")
    for _ in range(61):
        _call(client, CALLER)
    _call(client, CALLER).status_code  # still refused
    client.post("/mcp", json={}, headers={"host": "evil.example"})
    assert reached == ["/mcp"] * 60


def _ag3_is_built() -> bool:
    try:
        importlib.import_module("moonlight.mcp_server")
    except ModuleNotFoundError as missing:
        assert missing.name in ("moonlight.mcp_server",), missing
        return False
    return True


def test_until_ag3_is_built_calls_get_503():
    if _ag3_is_built():
        return  # AG3 is in the build: the next test calls its real app
    mcp_service.forget_clients()
    answer = _call(TestClient(mcp_service.app, base_url=f"https://{PUBLIC}"), CALLER)
    assert answer.status_code == 503
    assert answer.json() == {"error": mcp_service.NOT_BUILT}


def test_the_real_mcp_app_answers_on_both_names_and_lists_the_five_tools():
    if not _ag3_is_built():
        return  # AG3 is not in this build yet: the test above covers it
    code = textwrap.dedent("""
        import json
        import os
        os.environ.pop("MCP_HTTP_HOST", None)  # the front door sets it itself
        from fastapi.testclient import TestClient
        import moonlight.mcp_service as m
        ask = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
        seen = {}
        with TestClient(m.app, base_url="https://mcp.moonlightclues.com") as client:
            for host in ("mcp.moonlightclues.com", "moonlight-mcp-1038733794937.asia-south1.run.app",
                         "moonlightclues.com"):
                answer = client.post("/mcp", json=ask, headers={"host": host,
                                     "accept": "application/json, text/event-stream"})
                tools = [t["name"] for t in answer.json()["result"]["tools"]] if answer.status_code == 200 else []
                seen[host] = [answer.status_code, tools]
        print("RESULT " + json.dumps(seen))
    """)
    done = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr[-3000:]
    seen = json.loads(done.stdout.split("RESULT ", 1)[1])
    five = list(mcp_service.TOOLS)
    listed = five + ["moonlight_get_status"]  # MCP5-C: status is always on; the five stay first
    assert seen == {PUBLIC: [200, listed], RUN_APP: [200, listed], "moonlightclues.com": [421, []]}


# ---------- the runbook ----------

def test_runbook_states_the_true_ceiling():
    assert "up to 180 calls a minute per client" in RUNBOOK.read_text(encoding="utf-8")


def test_runbook_covers_create_roll_back_and_turn_off():
    text = RUNBOOK.read_text(encoding="utf-8")
    for needle in ("Shreshth", "Create", "Roll back", "Turn off", "deploy/mcp-service.yaml",
                   "gcloud run services replace", "update-traffic", "--ingress internal",
                   "gcloud run services delete", "/version", "fingerprint", "asia-south1",
                   "AG7", "allUsers", "Firestore", "COMMIT_SHA", "PROJECT_ID"):
        assert needle in text, needle
    assert re.search(r"AIza[0-9A-Za-z_\-]{20,}", text) is None


def test_runbook_has_the_domain_steps_and_the_exact_dns_record():
    text = RUNBOOK.read_text(encoding="utf-8")
    for needle in ("https://mcp.moonlightclues.com/mcp", "domain-mappings", "serverless NEG",
                   "moonlight-map", "moonlight-https", "Google-managed certificate", "certificate-manager",
                   "moonlight-certmap", "moonlight-mcp-entry",
                   "`--ssl-certificates` must never be used", "No bot changes DNS", "Sidha"):
        assert needle in text, needle
    # The records: an A record for mcp at the main site's load-balancer address, DNS only,
    # and the certificate's _acme-challenge.mcp CNAME.
    assert re.search(r"\*\*A\*\* record, name `mcp`, pointing to the load balancer's public\s+IP `136\.81\.21\.226`", text)
    assert "DNS only" in text
    assert "`_acme-challenge.mcp` CNAME" in text


# ---------- the main service settings are unchanged ----------

# sha256 of deploy/service.yaml (the snapshot of the live service), as of ticket DEPLOY1,
# which added the 12 switches already on live (11 Dec 2026). Was 4106dec7... at 2a94778.
# Ticket DEPLOY3 added DESCRIPTION_CREDITS, NARROWER_HAND_LIST and TRIALS_FAMILY_FIX; was aec27ba5... before.
MAIN_SERVICE_SHA256 = "669ef6524c8eb3c5cd6d64f722ee3163e27edb1a0589d7a0f874f5544a8d65f6"


def test_main_service_snapshot_is_unchanged():
    assert hashlib.sha256(MAIN_YAML.read_bytes()).hexdigest() == MAIN_SERVICE_SHA256


def test_main_service_settings_are_unchanged():
    text = MAIN_YAML.read_text(encoding="utf-8")
    assert re.search(r"(?m)^  name: moonlight$", text)
    assert "run.googleapis.com/minScale: 1" in text
    assert "run.googleapis.com/maxScale: 20" in text
    assert re.search(r"(?m)^      timeoutSeconds: 300$", text)
    assert re.search(r"(?m)^            memory: 1Gi$", text)
    assert "moonlight-mcp" not in text and "mcp_service" not in text


def test_main_service_settings_unchanged_in_the_dockerfile_and_requirements():
    text = DOCKERFILE.read_text(encoding="utf-8")
    cmds = [line for line in text.splitlines() if line.startswith("CMD ")]
    assert cmds == ['CMD ["sh", "-c", "exec uvicorn moonlight.api:app --no-access-log '
                    '--host 0.0.0.0 --port ${PORT:-8080}"]']
    assert "FROM python:3.13-slim" in text
    assert "USER moonlight" in text and "EXPOSE 8080" in text
    assert "mcp_service" not in text and "moonlight-mcp" not in text
    requirements = {line.split("==")[0] for line in
                    (ROOT / "requirements.txt").read_text(encoding="utf-8").split() if line}
    # The main site's seven, untouched; AG3 may add the MCP SDK (mcp), SHAPE1 the MCP's picture library (pillow).
    # Nothing else.
    assert requirements - {"mcp", "pillow"} == {"fastapi", "google-cloud-firestore", "httpx", "pytest",
                                      "pytest-timeout", "requests", "uvicorn"}


# ---------- D6: a spending alert, written down only ----------

def test_runbook_has_the_budget_alert_step_for_a_person_to_run():
    text = RUNBOOK.read_text(encoding="utf-8")
    section = text.split("## 5. Spending alert", 1)[1].split("\n## ", 1)[0]
    for needle in ("gcloud billing budgets create", "--billing-account=BILLING_ACCOUNT_ID",
                   "--filter-projects=projects/PROJECT_ID", "--filter-labels=moonlight-service=mcp",
                   "--budget-amount=AMOUNT", "--calendar-period=month",
                   "--threshold-rule=percent=0.5", "--threshold-rule=percent=0.9",
                   "--threshold-rule=percent=1.0", "basis=forecasted-spend",
                   "Shreshth", "does not stop", "Turn off"):
        assert needle in section, needle
    # No amount is chosen here, and no billing account number is written down.
    assert not re.search(r"--budget-amount=[0-9]", section)
    assert not re.search(r"[0-9A-F]{6}-[0-9A-F]{6}-[0-9A-F]{6}", section)


def test_the_budget_label_is_on_the_service_and_its_revisions():
    text = _yaml()
    assert text.count("moonlight-service: mcp") == 2


# ---------- MAIN 9 fixes on 19e2506f ----------

def test_runbook_takes_a_main_commit_that_contains_ag4_never_the_live_image():
    text = RUNBOOK.read_text(encoding="utf-8")
    assert "gcloud run services describe moonlight " not in text  # the live site's image
    assert 'export COMMIT_SHA=$(git rev-parse origin/main)' in text
    assert 'git merge-base --is-ancestor AG4_MERGE_COMMIT "$COMMIT_SHA"' in text
    assert "python3 scripts/fingerprint.py" in text
    assert "LIVE main site" not in _yaml()


def test_runbook_says_why_proxies_in_front_is_one():
    text = RUNBOOK.read_text(encoding="utf-8")
    assert "`PROXIES_IN_FRONT` is 1" in text
    assert "DNS only" in text


def test_runbook_grants_the_artifact_registry_reader_role_on_the_image_repository_alone():
    text = RUNBOOK.read_text(encoding="utf-8")
    assert ("gcloud artifacts repositories add-iam-policy-binding cloud-run-source-deploy --location=asia-south1 "
            '--member="serviceAccount:moonlight-mcp@$PROJECT_ID.iam.gserviceaccount.com" '
            "--role=roles/artifactregistry.reader") in text
    assert "roles/artifactregistry.reader" in _yaml()


# ---------- MAIN 9's ruling on 3d2c562 (items 2 and 3, review text fixes) ----------

def test_runbook_checks_from_two_networks_that_one_clients_429_does_not_limit_another():
    text = RUNBOOK.read_text(encoding="utf-8")
    assert "two different networks" in text
    assert "the first client reaching 429 does not limit the second" in text


def test_runbook_says_when_the_add_link_works():
    text = RUNBOOK.read_text(encoding="utf-8")
    assert "AG7b is merged" in text and "535e22d6" in text and "AGENTS_PAGE_ENABLED" in text


def test_the_page_promises_no_example_prompts_it_does_not_show():
    text = re.sub(r"<[^>]+>", " ", mcp_service.home_page()).lower()
    assert "example prompts" not in text
    assert "UNSIGNED" in (ROOT / "moonlight" / "mcp_service.py").read_text(encoding="utf-8").split(
        "PAGE_MORE = ", 1)[0].rsplit("# ---- the page's words", 1)[1].splitlines()[0]


def test_the_page_points_to_the_setup_page_by_a_link():
    assert mcp_service.PAGE_MORE == "How to point an assistant here, with a link to the setup page:"


def test_the_startup_probe_stays_a_tcp_socket_and_the_runbook_says_why():
    assert re.search(r"startupProbe:\n(?:\s+\w+: \d+\n)*\s+tcpSocket:\n\s+port: 8080", _yaml())
    assert "httpGet" not in _yaml()
    text = RUNBOOK.read_text(encoding="utf-8")
    assert "not an httpGet probe" in text and "421" in text
