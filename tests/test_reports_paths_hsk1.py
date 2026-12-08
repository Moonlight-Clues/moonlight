"""Ticket HSK1: the finished reports live in docs/reports/, and no link points at an old path.

Reads files only. Never touches the network.
"""

import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAMES = ("AUDIT_N1", "AUDIT_N2", "AUDIT_N4", "AUDIT_N5", "AUDIT_N6", "AUDIT_N7", "AUDIT_N8", "AUDIT_N9",
         "AUDIT_N10", "AUDIT_N11", "AUDIT_N12", "CONTRAST_G2", "DISEASE_PAGE_POLISH", "DISEASE_PAGE_REVIEW",
         "PAGE_DESIGN", "PROTEIN_DATA_PP1", "REPORT_CANDIDATES", "TRIAL_MATCH_SAMPLE")
MOVED = [f"{n}.md" for n in NAMES] + ["AUDIT_N11.csv"]
OLD = re.compile(r"(?<![A-Za-z0-9_/.-])(" + "|".join(NAMES) + r")\.(md|csv)\b")

# Not rewritten, on purpose (ticket HSK1). moonlight/*.py, *.json and the saved pages in
# fixtures/check_deploy_cl2/ are part of the build fingerprint or of the bytes a page sends, and HSK1 changes
# neither (nor does scripts/build_pages.py, a fingerprint input). The batch outputs in docs/audit_n12 and the notes in research/ are saved records.
SKIP_PREFIXES = ("moonlight/", "fixtures/", "docs/audit_n12/", "research/", "docs/reports/",
                 "tests/test_reports_paths_hsk1.py",
                 "scripts/build_pages.py")  # a build step: in the fingerprint, so its comment stays
SKIP_EXCEPT = ("moonlight/SOURCES.md",)  # a note, not code: not part of the fingerprint


def tracked():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [p for p in out.splitlines() if (ROOT / p).is_file()]


def test_reports_are_in_docs_reports_and_not_at_the_root():
    for name in MOVED:
        assert (ROOT / "docs" / "reports" / name).is_file(), name
        assert not (ROOT / name).exists(), f"{name} is still at the root"


def test_tickets_folder_is_gone():
    assert not (ROOT / "tickets").exists()
    assert (ROOT / "docs" / "TICKET_TEMPLATE.md").is_file()


def test_no_link_points_at_an_old_report_path():
    bad = []
    for rel in tracked():
        if rel.startswith(SKIP_PREFIXES) and rel not in SKIP_EXCEPT:
            continue
        if rel.endswith((".png", ".jpg", ".sqlite", ".woff2", ".svg", ".pdf", ".ico")):
            continue
        try:
            text = (ROOT / rel).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if OLD.search(line):
                bad.append(f"{rel}:{number}: {line.strip()[:120]}")
    assert not bad, "old report paths:\n" + "\n".join(bad)


def test_reports_in_docs_reports_name_each_other_only_by_a_name_that_exists():
    here = ROOT / "docs" / "reports"
    for path in here.glob("*.md"):
        for match in OLD.finditer(path.read_text(encoding="utf-8")):
            assert (here / f"{match.group(1)}.{match.group(2)}").is_file(), (path.name, match.group(0))
