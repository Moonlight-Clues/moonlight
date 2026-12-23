"""Ticket 3.21. Which build is live.

The image has no .git, so there is no commit hash inside the container.
Instead: a fingerprint of the files the image is built from and serves, a
SHA-256 over them read in sorted path order, each file fed as
"<relative path>\\n<bytes>\\n". The fingerprint is the first 12 hex characters.

Ticket CL2 (AUD1 1.3). The files are:
- moonlight/*.json, moonlight/*.py and the moonlight/*.sqlite files that ship
  in git (not the three the build downloads or writes, BUILT_IN_IMAGE: a
  checkout does not have them, and their pins are moonlight/*_pin.json);
- everything under web/ (fonts included);
- everything under moonlight/drawings/ (ticket DR1: the molecule drawings and
  the skipped list, which the image ships with the rest of moonlight/);
- server.json at the repo root (ticket AG7: the MCP registry file the agents page reads);
- BUILD_FILES: the Dockerfile, .dockerignore, requirements.txt, constraints.txt and the three
  build steps the Dockerfile runs. The Dockerfile copies all of them into the
  image at the same paths, so the image and a checkout give the same value.
Caches (__pycache__, .pytest_cache, .moonlight-cache, *.pyc) are never read.
Files under tests/, docs/ and fixtures/ are not part of it.

REVISION is the Cloud Run revision (K_REVISION), or "local".
scripts/fingerprint.py prints the same 12 characters for a checkout.
"""

import hashlib
import os
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
LENGTH = 12
# Ticket 3.50. The published audit (the Zenodo DOI address in the README).
PAPER_URL = "https://doi.org/10.5281/zenodo.24549100"
# Ticket FTR2. The footer's Dataset link and its MCP Server link (Shreshth's words, 8 Dec).
# Ticket FTR3: the Dataset link goes to "Moonlight pages as data", version 2.0.0. Its readers are the footer
# (site_chrome.py) and /api/version's data_url (api.py), which web/index.html's footer script uses. Nothing else reads
# it: the ZEN1 export and CITATION.cff keep their own DOIs, and the /investors gate its own NLM catalog address.
DATA_URL = "https://doi.org/10.5281/zenodo.25391311"
MCP_PAGE_URL = "/add"


# Ticket CL2. Built into the image from the files above, never in git.
BUILT_IN_IMAGE = ("moonlight/medicines.sqlite", "moonlight/moonlight_ot.sqlite", "moonlight/pages.sqlite",
                  "moonlight/proteins.sqlite", "moonlight/trials.sqlite",  # proteins: ticket PP-1
                  "moonlight/what_changed.json", "moonlight/release_rows_26_12.json")  # ticket CHG1: built in the image (DEPLOY1)
# Ticket CL2. What the image is built from, besides moonlight/ and web/.
BUILD_FILES = ("Dockerfile", ".dockerignore", "requirements.txt", "constraints.txt",
               "scripts/build_pages.py",
               "scripts/build_sitemap.py", "scripts/build_disease_index.py",
               "scripts/build_medicines.py", "scripts/build_addresses.py",  # these two: ticket MED3
               "scripts/build_changes.py",  # ticket CHG1
               "scripts/build_proteins.py")  # ticket PP-1
# Ticket AG7. The MCP registry file at the repo root. The image copies it and the agents page
# reads the address from it. It is not a hand list (those are moonlight/*.json).
REGISTRY_FILE = "server.json"
# Ticket ZEN1. CITATION.cff at the repo root: llms.txt's "How to cite" reads the release version and
# date from it. The image copies it, so it is in the fingerprint like server.json.
CITATION_FILE = "CITATION.cff"
_CACHES = ("__pycache__", ".pytest_cache", ".moonlight-cache")


def _not_cache(rel: str) -> bool:
    return not rel.endswith(".pyc") and not any(part in _CACHES for part in rel.split("/"))


def served_files(root: pathlib.Path) -> list:
    """Relative paths (with "/"), sorted, of the files the image is built from and serves."""
    root = pathlib.Path(root)
    found = [*root.glob("moonlight/*.json"), *root.glob("moonlight/*.py"),
             *root.glob("moonlight/*.sqlite"), *(root / "web").rglob("*"),
             *(root / "moonlight" / "drawings").rglob("*"),
             *(root / name for name in (*BUILD_FILES, REGISTRY_FILE, CITATION_FILE))]
    names = {path.relative_to(root).as_posix() for path in found if path.is_file()}
    return sorted(rel for rel in names if rel not in BUILT_IN_IMAGE and _not_cache(rel))


def fingerprint(root: pathlib.Path = ROOT) -> str:
    feed = hashlib.sha256()
    for rel in served_files(root):
        feed.update(rel.encode("utf-8") + b"\n" + (pathlib.Path(root) / rel).read_bytes() + b"\n")
    return feed.hexdigest()[:LENGTH]


def release_info(root: pathlib.Path = ROOT) -> tuple:
    """Ticket ZEN1. (version, date-released) as CITATION.cff says them, e.g. ("1.5.0", "2026-12-06").
    ValueError if either line is missing: llms.txt never names a release the file does not."""
    text = (pathlib.Path(root) / CITATION_FILE).read_text(encoding="utf-8")
    found = [re.search(rf'^{key}: "([^"]+)"\s*$', text, re.M) for key in ("version", "date-released")]
    if not all(found):
        raise ValueError("CITATION.cff has no version or date-released line")
    return found[0].group(1), found[1].group(1)


def paper_doi() -> str:
    """Ticket ZEN1. The paper's DOI, read from PAPER_URL, the published audit's address."""
    return PAPER_URL.removeprefix("https://doi.org/")


def read_revision() -> str:
    return os.environ.get("K_REVISION") or "local"


FINGERPRINT = fingerprint()
REVISION = read_revision()
