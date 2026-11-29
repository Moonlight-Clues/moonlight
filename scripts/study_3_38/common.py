"""Shared paths and helpers for the ticket 3.38 study scripts.

Run every script with:  python -I scripts/study_3_38/<name>.py
Downloads go to a folder given by the environment variable OT_LOCAL
(default /tmp/ot_26_09). Nothing from there is committed.
"""
import os
import pathlib
import re
import requests

BASE = "https://ftp.ebi.ac.uk/pub/databases/opentargets/platform/26.09"
LOCAL = pathlib.Path(os.environ.get("OT_LOCAL", "/tmp/ot_26_09"))
REPO = pathlib.Path(__file__).resolve().parents[2]
EXTRACTS = REPO / "fixtures" / "local_copy_3_38"
S36 = pathlib.Path(os.environ.get("S36", "/tmp/s36")) / "fixtures" / "staging_3_36"


def listing(url):
    """(name, size_in_bytes_or_None) for each entry of an Apache index page."""
    html = requests.get(url, timeout=60).text
    out = []
    for m in re.finditer(r'<a href="([^"?/][^"]*/?)">[^<]*</a>\s*</td><td[^>]*>[^<]*</td><td[^>]*>\s*([^<]*?)\s*</td>', html):
        out.append((m.group(1), m.group(2)))
    return out
