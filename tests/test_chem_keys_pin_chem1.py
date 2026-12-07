"""Ticket CHEM1. The key file's own pin: moonlight/medicine_inchikeys_pin.json names the file's sha256 and
byte count (and the new, never-overwritten bucket object it is published as). Any change to the key file
must re-pin, in its own commit. No network."""

import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE = ROOT / "moonlight" / "medicine_inchikeys.json"
PIN = json.loads((ROOT / "moonlight" / "medicine_inchikeys_pin.json").read_text(encoding="utf-8"))


def test_the_key_file_is_the_pinned_file():
    data = FILE.read_bytes()
    assert hashlib.sha256(data).hexdigest() == PIN["sha256"]
    assert len(data) == PIN["bytes"]


def test_the_pin_says_the_release_and_key_count_of_the_file_and_names_a_new_object_under_chem():
    found = json.loads(FILE.read_text(encoding="utf-8"))
    facts = json.loads((ROOT / "moonlight" / "medicine_facts.json").read_text(encoding="utf-8"))
    assert PIN["release"] == found["release"] == facts["release"] == "26.12"
    assert PIN["keys"] == len(found["keys"])
    assert PIN["bucket"] == "moonlight-clues-data" and PIN["path"] == "chem/26.12/medicine_inchikeys.json"
