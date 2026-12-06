"""Ticket 3D1 follow-up (MAIN 9). The AlphaFold check has two modes.

No network: every answer is stubbed (AlphaFold DB's saved answers in fixtures/3d1/, changed per test).

- Build mode (the Dockerfile's plain `python scripts/check_alphafold.py`): fails only on a definite answer
  (the latest version is not the pinned v6, a file address moved or answers 404, the library differs).
  A timeout, a connection error, 403 or 5xx, still so after two retries, prints a warning and the build goes on,
  so an AlphaFold DB outage never blocks a deploy.
- Strict mode (`--strict`, run daily by .github/workflows/alphafold-check.yml): the same, but anything it could
  not confirm fails too.
- Every request says User-Agent: moonlight-build-check (EBI answers 403 to curl's default agent).
"""

import copy
import importlib.util
import json
import pathlib

import pytest
import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "fixtures" / "3d1"
PIN_FILE = ROOT / "moonlight" / "shape3d" / "pin.json"
PIN = json.loads(PIN_FILE.read_text(encoding="utf-8"))
AF = PIN["alphafold"]
SAMPLE = AF["sample"]
WORKFLOW = ROOT / ".github" / "workflows" / "alphafold-check.yml"


def _load():
    spec = importlib.util.spec_from_file_location("check_alphafold_modes", ROOT / "scripts" / "check_alphafold.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHECK = _load()


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    waits = []
    monkeypatch.setattr(CHECK, "_sleep", waits.append)
    return waits


def stub(monkeypatch, api=None, head=None, changes=None):
    """Replace the one network call. api(acc, attempt) / head(url, attempt) may return a status, raise, or None
    for AlphaFold DB's saved answer. Returns the list of (method, url) asked, in order."""
    asked = []
    saved = {}
    for acc in SAMPLE:
        data = json.loads((FIXTURES / f"prediction_{acc}.json").read_text(encoding="utf-8"))
        if changes:
            data = copy.deepcopy(data)
            for entry in data:
                if entry["entryId"] == f"AF-{acc}-F1":
                    entry.update(changes(acc))
        saved[AF["api"].format(acc=acc)] = (acc, data)

    def get(url, method="GET"):
        attempt = sum(1 for m, u in asked if (m, u) == (method, url)) + 1
        asked.append((method, url))
        if method == "HEAD":
            got = head(url, attempt) if head else None
            return (200 if got is None else got), None
        acc, data = saved[url]
        got = api(acc, attempt) if api else None
        return (200, data) if got is None else (got, None)

    monkeypatch.setattr(CHECK, "_get", get)
    return asked


def timeout(*_):
    raise requests.Timeout("stubbed")


def refused(*_):
    raise requests.ConnectionError("stubbed")


# ---- build mode: an outage warns, the build goes on ----------------------------------------------------

@pytest.mark.parametrize("api", [timeout, refused, lambda acc, n: 403, lambda acc, n: 500, lambda acc, n: 503],
                         ids=["timeout", "connection-error", "403", "500", "503"])
def test_build_mode_an_api_outage_warns_and_the_build_goes_on(monkeypatch, capsys, no_waiting, api):
    asked = stub(monkeypatch, api=api)
    assert CHECK.main([]) == 0
    out = capsys.readouterr()
    text = out.out + out.err
    assert "WARNING" in text and "could not confirm" in text
    for acc in SAMPLE:
        assert asked.count(("GET", AF["api"].format(acc=acc))) == 3  # the first try and two retries
    assert len(no_waiting) == 2 * len(SAMPLE)


@pytest.mark.parametrize("head", [timeout, refused, lambda url, n: 403, lambda url, n: 502],
                         ids=["timeout", "connection-error", "403", "502"])
def test_build_mode_a_file_outage_warns_and_the_build_goes_on(monkeypatch, capsys, head):
    asked = stub(monkeypatch, head=head)
    assert CHECK.main([]) == 0
    text = "".join(capsys.readouterr())
    assert "WARNING" in text
    for acc in SAMPLE:
        assert asked.count(("HEAD", AF["model"].format(acc=acc, version=6) + ".cif")) == 3


def test_a_retry_that_answers_is_no_warning(monkeypatch, capsys):
    stub(monkeypatch, api=lambda acc, n: 503 if n == 1 else None, head=lambda url, n: timeout() if n < 3 else None)
    assert CHECK.main([]) == 0
    text = "".join(capsys.readouterr())
    assert "WARNING" not in text and "check_alphafold: AlphaFold DB is at v6" in text


def test_a_definite_answer_never_retries(monkeypatch, no_waiting):
    asked = stub(monkeypatch, head=lambda url, n: 404)
    assert CHECK.main([]) == 1
    assert len(asked) == 2 * len(SAMPLE) and no_waiting == []


@pytest.mark.parametrize("strict", [[], ["--strict"]], ids=["build", "strict"])
def test_both_modes_fail_on_a_definite_answer_even_beside_an_outage(monkeypatch, capsys, strict):
    stub(monkeypatch, api=lambda acc, n: timeout() if acc == SAMPLE[0] else None,
         changes=lambda acc: {"latestVersion": 7})
    assert CHECK.main(strict) == 1
    err = capsys.readouterr().err
    assert "MOVED PAST v6" in err


@pytest.mark.parametrize("strict", [[], ["--strict"]], ids=["build", "strict"])
def test_both_modes_fail_when_a_file_answers_404(monkeypatch, capsys, strict):
    stub(monkeypatch, head=lambda url, n: 404)
    assert CHECK.main(strict) == 1
    assert "answered 404" in capsys.readouterr().err


@pytest.mark.parametrize("strict", [[], ["--strict"]], ids=["build", "strict"])
def test_both_modes_fail_when_the_library_differs(monkeypatch, tmp_path, strict):
    stub(monkeypatch, api=timeout)
    for name in PIN["library"]["licence_files"]:
        (tmp_path / name).write_bytes((PIN_FILE.parent / name).read_bytes())
    (tmp_path / PIN["library"]["file"]).write_bytes((PIN_FILE.parent / PIN["library"]["file"]).read_bytes() + b"\n")
    pin = tmp_path / "pin.json"
    pin.write_text(json.dumps(PIN), encoding="utf-8")
    assert CHECK.main(["--pin", str(pin)] + strict) == 1


# ---- strict mode: anything unconfirmed fails ---------------------------------------------------------------

def test_strict_mode_passes_on_the_saved_answers(monkeypatch):
    stub(monkeypatch)
    assert CHECK.main(["--strict"]) == 0


@pytest.mark.parametrize("api", [timeout, refused, lambda acc, n: 403, lambda acc, n: 503],
                         ids=["timeout", "connection-error", "403", "503"])
def test_strict_mode_fails_on_an_api_outage_after_two_retries(monkeypatch, capsys, api):
    asked = stub(monkeypatch, api=api)
    assert CHECK.main(["--strict"]) == 1
    assert "FAILED" in capsys.readouterr().err
    assert asked.count(("GET", AF["api"].format(acc=SAMPLE[0]))) == 3


@pytest.mark.parametrize("head", [timeout, lambda url, n: 403, lambda url, n: 500], ids=["timeout", "403", "500"])
def test_strict_mode_fails_on_a_file_outage(monkeypatch, capsys, head):
    stub(monkeypatch, head=head)
    assert CHECK.main(["--strict"]) == 1
    assert "FAILED" in capsys.readouterr().err


# ---- the request itself ------------------------------------------------------------------------------------

def test_every_request_says_moonlight_build_check(monkeypatch):
    seen = []

    class Answer:
        status_code = 200

        def json(self):
            return []

    def fake(method, url, **kwargs):
        seen.append(kwargs.get("headers", {}))
        return Answer()

    monkeypatch.setattr(CHECK.requests, "request", fake)
    CHECK._get("https://alphafold.ebi.ac.uk/api/prediction/P05067")
    CHECK._get("https://alphafold.ebi.ac.uk/files/AF-P05067-F1-model_v6.cif", "HEAD")
    assert seen == [{"User-Agent": "moonlight-build-check"}] * 2


# ---- where each mode runs --------------------------------------------------------------------------------

def test_the_image_build_runs_build_mode():
    docker = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "RUN python scripts/check_alphafold.py\n" in docker
    assert "--strict" not in docker


def test_the_daily_workflow_runs_strict_mode_privately():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "schedule:" in text and "workflow_dispatch:" in text
    cron = [line.split('"')[1] for line in text.splitlines() if line.strip().startswith("- cron:")]
    assert len(cron) == 1 and cron[0].split()[2:] == ["*", "*", "*"]  # once a day
    assert "permissions:\n  contents: read\n" in text
    assert "issues:" not in text and "write" not in text
    assert "gh issue" not in text and "gh api" not in text and "github-script" not in text
    assert "pip install -r requirements.txt -c constraints.txt" in text
    assert "python scripts/check_alphafold.py --strict" in text


@pytest.mark.parametrize("agent", ["", "curl/8.5.0", "python-requests/2.34.2"], ids=["none", "curl", "requests"])
@pytest.mark.parametrize("strict", [[], ["--strict"]], ids=["build", "strict"])
def test_the_check_refuses_to_run_without_its_own_agent(monkeypatch, capsys, agent, strict):
    asked = stub(monkeypatch)
    monkeypatch.setattr(CHECK, "USER_AGENT", agent)
    assert CHECK.main(strict) == 2
    assert asked == []  # not one request
    assert "moonlight-build-check" in capsys.readouterr().err
