"""Ticket NP1: a medicine with no protein row that acts on a protein of another living thing.

The line (UNSIGNED): "It acts on {name} in {organism words}. It is not a human protein, so no
protein page is shown." Its facts come from moonlight/target_organisms.json (ChEMBL_37, pinned,
no live call) and its words from moonlight/organism_words.json (UNSIGNED draft).

No network: the page reads the two files through medicine_page.target_organisms() and
medicine_page.organism_words(), which these tests replace.
"""

import hashlib
import html
import json
import pathlib
import re
from unittest import mock

from moonlight import medicine_page

ROOT = pathlib.Path(__file__).resolve().parent.parent
LINE_END = "It is not a human protein, so no protein page is shown."


def _target(medicine_id, name, chembl_id, organism, tax_id):
    return {"medicine_id": medicine_id, "target_name": name, "chembl_target_id": chembl_id,
            "organism": organism, "tax_id": tax_id}


# The hand-worked example: albendazole (CHEMBL1483). Open Targets names one target, "Tubulin", and
# ChEMBL_37's mechanisms for CHEMBL1483 point at two tubulin targets, one for each kind of worm.
ALBENDAZOLE = [_target("CHEMBL1483", "Tubulin", "CHEMBL2364704", "Taeniidae", 6208),
               _target("CHEMBL1483", "Tubulin", "CHEMBL2364705", "Nematoda", 6231)]
WORDS = {"Taeniidae": "tapeworms", "Nematoda": "roundworms",
         "Human herpesvirus 1": "cold sore viruses"}


def _row(medicine_id="CHEMBL1483", proteins=()):
    return medicine_page.row_for_tests(id=medicine_id, slug="m", name="M", proteins=list(proteins))


def _section(row, targets, words=WORDS):
    with mock.patch.object(medicine_page, "target_organisms", return_value=list(targets)), \
            mock.patch.object(medicine_page, "organism_words", return_value=dict(words)):
        return medicine_page.proteins_section(row)


def _no_proteins_words(section):
    found = re.search(r'(?s)<p class="section-desc" id="no-proteins">(.*?)</p>', section)
    assert found, section
    return html.unescape(found.group(1))


def test_one_target_name_with_two_organisms():
    words = _no_proteins_words(_section(_row(), ALBENDAZOLE))
    assert words == f"It acts on Tubulin in tapeworms and roundworms. {LINE_END}"


def test_two_target_names_are_joined_with_and():
    targets = [_target("CHEMBL184", "DNA polymerase", "CHEMBL2366", "Human herpesvirus 1", 10298),
               _target("CHEMBL184", "Thymidine kinase", "CHEMBL3347", "Human herpesvirus 1", 10298)]
    words = _no_proteins_words(_section(_row("CHEMBL184"), targets))
    assert words == ("It acts on DNA polymerase in cold sore viruses and Thymidine kinase in cold sore viruses. "
                     f"{LINE_END}")


def test_no_target_name_keeps_w114():
    words = _no_proteins_words(_section(_row("CHEMBL9"), ALBENDAZOLE))  # the file has nothing for CHEMBL9
    assert words == medicine_page.W114 == "The database names no protein for this medicine."


def test_an_organism_with_no_plain_word_falls_back_to_its_scientific_name():
    targets = [_target("CHEMBL7", "Acetylcholinesterase", "CHEMBL2095233", "Musca domestica", 7370)]
    words = _no_proteins_words(_section(_row("CHEMBL7"), targets, words={}))
    assert words == f"It acts on Acetylcholinesterase in Musca domestica. {LINE_END}"


def test_a_human_target_is_never_put_on_the_page():
    """Homo sapiens goes to the PR's separate list for review, not onto the page: W114 stays."""
    targets = ALBENDAZOLE + [_target("CHEMBL1483", "Tubulin", "CHEMBL2095182", "Homo sapiens", 9606)]
    assert _no_proteins_words(_section(_row(), targets)) == medicine_page.W114


def test_a_target_with_no_organism_is_never_put_on_the_page():
    targets = [_target("CHEMBL11359", "DNA", "CHEMBL2311221", None, None)]
    assert _no_proteins_words(_section(_row("CHEMBL11359"), targets)) == medicine_page.W114


def test_a_target_name_is_escaped():
    targets = [_target("CHEMBL1", "A <b> & B", "CHEMBL2", "Nematoda", 6231)]
    section = _section(_row("CHEMBL1"), targets)
    assert "A &lt;b&gt; &amp; B" in section and "<b>" not in section


def test_a_medicine_that_has_proteins_is_unchanged():
    proteins = [{"id": "ENSG00000095303", "symbol": "PTGS1", "direction": "down", "machine": 1,
                 "piece_of_machine": False}]
    row = _row(proteins=proteins)
    before = medicine_page.proteins_section(row)
    after = _section(row, ALBENDAZOLE)
    assert after == before
    assert "no-proteins" not in after and LINE_END not in after


def test_the_new_line_and_its_parts_are_marked_unsigned():
    source = (ROOT / "moonlight" / "medicine_page.py").read_text(encoding="utf-8")
    for name in ("W_NP1", "W_NP1_PART"):
        assert re.search(rf"^{name} = .*# UNSIGNED", source, re.M), name


# ------------------------------------------------------------- the two files

def test_target_organisms_file_is_pinned_to_chembl_37_and_its_sha256_matches():
    data = json.loads((ROOT / "moonlight" / "target_organisms.json").read_text(encoding="utf-8"))
    assert data["release"] == "ChEMBL_37"
    body = json.dumps(data["targets"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    assert data["sha256"] == hashlib.sha256(body.encode("utf-8")).hexdigest()
    for entry in data["targets"]:
        assert set(entry) == {"medicine_id", "target_name", "chembl_target_id", "organism", "tax_id"}
        assert re.fullmatch(r"CHEMBL\d+", entry["medicine_id"]) and re.fullmatch(r"CHEMBL\d+", entry["chembl_target_id"])


def test_organism_words_are_unsigned_and_cover_only_organisms_in_the_file():
    words = json.loads((ROOT / "moonlight" / "organism_words.json").read_text(encoding="utf-8"))
    assert words["status"] == "UNSIGNED"
    data = json.loads((ROOT / "moonlight" / "target_organisms.json").read_text(encoding="utf-8"))
    organisms = {e["organism"] for e in data["targets"] if e["organism"]}
    assert set(words["words"]) <= organisms
    assert "Homo sapiens" not in words["words"]
    assert all(isinstance(w, str) and w.strip() == w and w for w in words["words"].values())


def test_the_page_reads_the_real_files():
    """The loaders read the committed files: albendazole (CHEMBL1483) gets its line."""
    medicine_page.target_organisms.cache_clear()
    medicine_page.organism_words.cache_clear()
    words = _no_proteins_words(medicine_page.proteins_section(_row()))
    assert words.startswith("It acts on Tubulin in ") and words.endswith(LINE_END)
