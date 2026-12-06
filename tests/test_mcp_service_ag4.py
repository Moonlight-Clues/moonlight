"""Ticket AG4. The MCP's own Cloud Run service, moonlight-mcp.

Deploy files and a runbook only: nothing here creates or deploys a service.
These tests read files in the repo and call the wrapper app in memory. No network.

EXAMPLE (from the ticket):
- moonlight-mcp: asia-south1, min 0 and max 3 instances, 1 GiB, 30 s timeout,
  built from the same commit (the main site's image), no Firestore access.
- 60 calls a minute per client; the 61st gets 429.
- Its own /version with the fingerprint.
- The main site's image and service settings are unchanged.
"""
import hashlib
import pathlib
import re
import subprocess
import sys
import textwrap

from fastapi.testclient import TestClient

from moonlight import mcp_service, version

ROOT = pathlib.Path(__file__).resolve().parent.parent
MCP_YAML = ROOT / "deploy" / "mcp-service.yaml"
MAIN_YAML = ROOT / "deploy" / "service.yaml"
RUNBOOK = ROOT / "docs" / "MCP_SERVICE.md"
DOCKERFILE = ROOT / "Dockerfile"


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
    # Same repository path as the live site's image; only the tag differs, and the
    # tag is the commit, filled in by the runbook from what the live site runs.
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


def test_mcp_service_stays_private_until_ag7():
    text = _yaml()
    assert 'run.googleapis.com/invoker-iam-disabled: "true"' not in text
    assert "allUsers" not in text
    assert "CANONICAL_HOST" not in text  # it must not redirect to the live domain


def test_importing_the_mcp_service_loads_no_firestore_code():
    code = textwrap.dedent("""
        import sys
        import moonlight.mcp_service
        bad = [m for m in ("google.cloud.firestore", "moonlight.reports", "moonlight.cache", "moonlight.api")
               if m in sys.modules]
        print(",".join(bad))
    """)
    done = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == ""


# ---------- /version ----------

def _client() -> TestClient:
    mcp_service.forget_clients()
    return TestClient(mcp_service.app)


def test_version_gives_the_same_fingerprint_as_the_main_site():
    answer = _client().get("/version")
    assert answer.status_code == 200
    body = answer.json()
    assert body["service"] == "moonlight-mcp"
    assert body["fingerprint"] == version.FINGERPRINT
    assert body["revision"] == version.REVISION


# ---------- 60 calls a minute per client ----------

def _call(client, address, path="/mcp"):
    return client.post(path, json={}, headers={"x-forwarded-for": address})


def test_sixty_calls_a_minute_then_429(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(mcp_service, "_now", lambda: clock[0])
    client = _client()
    answers = [_call(client, "203.0.113.7").status_code for _ in range(60)]
    assert 429 not in answers
    over = _call(client, "203.0.113.7")
    assert over.status_code == 429
    assert over.json() == {"error": mcp_service.TOO_MANY}
    assert over.headers["retry-after"] == "60"


def test_each_client_has_its_own_count(monkeypatch):
    monkeypatch.setattr(mcp_service, "_now", lambda: 1000.0)
    client = _client()
    for _ in range(60):
        _call(client, "203.0.113.7")
    assert _call(client, "203.0.113.7").status_code == 429
    assert _call(client, "198.51.100.9").status_code != 429


def test_the_count_frees_up_after_a_minute(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(mcp_service, "_now", lambda: clock[0])
    client = _client()
    for _ in range(60):
        _call(client, "203.0.113.7")
    assert _call(client, "203.0.113.7").status_code == 429
    clock[0] += 60.01
    assert _call(client, "203.0.113.7").status_code != 429


def test_a_client_cannot_dodge_the_count_by_writing_the_start_of_the_header(monkeypatch):
    # Only the entry Google's front door adds at the end is trusted, as on the main site.
    monkeypatch.setattr(mcp_service, "_now", lambda: 1000.0)
    client = _client()
    for n in range(60):
        _call(client, f"10.0.0.{n}, 203.0.113.7")
    assert _call(client, "10.9.9.9, 203.0.113.7").status_code == 429


def test_refused_calls_are_not_counted(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(mcp_service, "_now", lambda: clock[0])
    client = _client()
    for _ in range(60):
        _call(client, "203.0.113.7")
    clock[0] += 30
    for _ in range(10):
        assert _call(client, "203.0.113.7").status_code == 429
    clock[0] += 30.01  # the first 60 are now older than a minute
    assert _call(client, "203.0.113.7").status_code != 429


def test_version_is_not_counted(monkeypatch):
    monkeypatch.setattr(mcp_service, "_now", lambda: 1000.0)
    client = _client()
    for _ in range(70):
        assert client.get("/version", headers={"x-forwarded-for": "203.0.113.7"}).status_code == 200
    assert _call(client, "203.0.113.7").status_code != 429


# ---------- the runbook ----------

def test_runbook_covers_create_roll_back_and_turn_off():
    text = RUNBOOK.read_text(encoding="utf-8")
    for needle in ("Shreshth", "Create", "Roll back", "Turn off", "deploy/mcp-service.yaml",
                   "gcloud run services replace", "update-traffic", "--ingress internal",
                   "gcloud run services delete", "/version", "fingerprint", "asia-south1",
                   "AG7", "allUsers", "Firestore", "COMMIT_SHA", "PROJECT_ID"):
        assert needle in text, needle
    assert re.search(r"AIza[0-9A-Za-z_\-]{20,}", text) is None


# ---------- the main site is unchanged ----------

# sha256 of deploy/service.yaml on main at 2a94778 (the snapshot of the live service).
MAIN_SERVICE_SHA256 = "4106dec7d2c5a260ee515c741a9f91f24ba18e0d4bc7d1679a806c4af7e3d5b5"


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


def test_main_image_is_unchanged():
    text = DOCKERFILE.read_text(encoding="utf-8")
    cmds = [line for line in text.splitlines() if line.startswith("CMD ")]
    assert cmds == ['CMD ["sh", "-c", "exec uvicorn moonlight.api:app --no-access-log '
                    '--host 0.0.0.0 --port ${PORT:-8080}"]']
    assert "FROM python:3.13-slim" in text
    assert "USER moonlight" in text and "EXPOSE 8080" in text
    assert "mcp" not in text.lower()
    requirements = sorted(line.split("==")[0] for line in
                          (ROOT / "requirements.txt").read_text(encoding="utf-8").split() if line)
    assert requirements == ["fastapi", "google-cloud-firestore", "httpx", "pytest",
                            "pytest-timeout", "requests", "uvicorn"]


def test_counted_calls_reach_the_mcp_app_and_refused_ones_do_not(monkeypatch):
    monkeypatch.setattr(mcp_service, "_now", lambda: 1000.0)
    reached = []

    async def inner(scope, receive, send):
        if scope["type"] == "http":
            reached.append(scope["path"])
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})

    mcp_service.forget_clients()
    client = TestClient(mcp_service.McpService(inner))
    for _ in range(61):
        _call(client, "203.0.113.7")
    assert reached == ["/mcp"] * 60


def test_until_ag3_is_built_calls_get_503():
    if mcp_service._load_inner() is not mcp_service._not_built:
        return  # AG3 is in the build: its own tests cover its answers
    answer = _call(_client(), "203.0.113.7")
    assert answer.status_code == 503
    assert answer.json() == {"error": mcp_service.NOT_BUILT}
