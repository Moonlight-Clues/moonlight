"""Ticket CL4. Docs and config only: the rollback page and the service snapshot.

No network. These read two files in the repo.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
ROLLBACK = ROOT / "docs" / "ROLLBACK.md"
SERVICE = ROOT / "deploy" / "service.yaml"

# Every env entry on the live service (console YAML, 4 Dec 2026). FIRESTORE_DB
# and MOONLIGHT_FIRESTORE_CACHE are read by the code but not set live, so the
# code's defaults apply; the file's header says so.
SWITCHES = ("SITEMAP_ENABLED", "STRUCTURED_DATA_ENABLED", "DISEASE_ADDRESS_REDIRECTS",
            "CANONICAL_HOST", "PROXIES_IN_FRONT", "GEMINI_API_KEY")


def test_rollback_page_has_both_paths_and_the_trigger_steps():
    text = ROLLBACK.read_text(encoding="utf-8")
    for needle in ("Path A", "Path B", "Cloud Run", "previous revision", "git revert",
                   "Pause", "Resume", "/api/version", "fingerprint", "revision",
                   "scripts/fingerprint.py", "will not fix"):
        assert needle in text, needle


def test_rollback_page_is_one_page():
    assert len(ROLLBACK.read_text(encoding="utf-8").splitlines()) <= 120


def test_service_snapshot_names_every_switch():
    text = SERVICE.read_text(encoding="utf-8")
    for name in SWITCHES:
        assert name in text, name


def test_service_snapshot_holds_no_key_value():
    text = SERVICE.read_text(encoding="utf-8")
    assert re.search(r"AIza[0-9A-Za-z_\-]{20,}", text) is None  # a Google API key
    assert re.search(r"(?i)(ghp_|github_pat_|sk-[A-Za-z0-9]{20,}|BEGIN [A-Z ]*PRIVATE KEY)", text) is None
    # GEMINI_API_KEY may appear only as a reference to a secret, never a value.
    for block in re.finditer(r"- name: (\S*(KEY|TOKEN|SECRET|PASSWORD)\S*)\n((?:\s+.*\n?){0,4})", text):
        assert "secretKeyRef" in block.group(3) and "value:" not in block.group(3), block.group(1)


def test_service_snapshot_has_no_personal_email():
    assert re.search(r"[\w.+-]+@(?!developer\.gserviceaccount\.com)[\w-]+\.[\w.]+", SERVICE.read_text(encoding="utf-8")) is None
