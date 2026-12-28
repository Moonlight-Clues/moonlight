"""Ticket SCI3c (MAIN 18, 28 Dec 2026). Ways in, and the credits.

EXAMPLE (each line below is a test; no network):
- Under "Reading a protein page", "For scientists" is a link to /protein/erbb2?box=science, and the
  text says tab, not closed box. The line still shows only while the scientist view is on.
- The Guide's Sources section carries the credit and licence for the AlphaFold shape and for
  UniProt's sentence, both CC BY 4.0.
- The protein index has one line under the heading: "Each protein page has a For scientists tab:
  lab structures, binding sites, genetics and tissue." UNSIGNED until Shreshth approves it.
- Disease and medicine indexes, and the home page, do not get that line.
"""
import json
import pathlib
import re

from moonlight import disease_index, guide_page, protein_page

ROOT = pathlib.Path(__file__).resolve().parent.parent
LINE = "Each protein page has a For scientists tab: lab structures, binding sites, genetics and tissue."
OLD = ("For scientists is a closed box with the protein's ids, its size, structures measured in a lab, and its "
       "binding sites.")
NEW = ("For scientists is a tab with the protein's ids, its size, structures measured in a lab, and its "
       "binding sites.")
EXAMPLE = "/protein/erbb2?box=science"
UNIPROT = "Written by UniProt, read through Open Targets. CC BY 4.0."
ALPHAFOLD = "Shape from AlphaFold DB, EMBL-EBI. CC BY 4.0. Picture drawn by Moonlight."
INDEX = disease_index.Index([{"slug": "erbb2", "name": "ERBB2", "also_called": [], "detail": "Receptor tyrosine-protein kinase erbB-2"}])


def _plain(markup):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", markup)).strip()


def _part(page, key):
    return re.search(rf'<section id="{key}" class="gp-part.*?</section>\s*(?=<section id|</div>)', page, re.S).group(0)


def test_for_scientists_is_a_link_to_the_example_and_says_tab(monkeypatch):
    monkeypatch.setenv("SCIENTIST_VIEW_ENABLED", "1")
    page = guide_page.render(medicines_on=True, proteins_on=True, also=frozenset({"science"}))
    part = _part(page, "protein-page")
    assert f'<a class="gp-in" href="{EXAMPLE}">For scientists</a>' in part
    assert NEW in _plain(part)
    assert OLD not in page and "closed box" not in _plain(part)
    assert part.index("Reading a protein page") < part.index(EXAMPLE)


def test_the_science_line_is_still_only_with_the_scientist_view(monkeypatch):
    monkeypatch.delenv("SCIENTIST_VIEW_ENABLED", raising=False)
    off = guide_page.render(medicines_on=True, proteins_on=True)
    assert EXAMPLE not in off and NEW not in _plain(off) and OLD not in off


def test_sources_carry_alphafold_and_uniprot_credits_with_cc_by_4():
    page = guide_page.render(medicines_on=True, proteins_on=True)
    sources = _part(page, "sources")
    text = _plain(sources).replace("\u00a0", " ").replace("\u2011", "-")
    assert UNIPROT in text
    assert ALPHAFOLD in text
    assert text.count("CC BY 4.0") >= 2
    rows = {name: credit for name, _what, credit in re.findall(
        r'<li><b>(.*?)</b> <span class="gp-what">(.*?)</span><small>(.*?)</small></li>', sources)}
    assert "CC BY 4.0" in rows["UniProt"].replace("\u00a0", " ").replace("\u2011", "-")
    assert "CC BY 4.0" in rows["AlphaFold"].replace("\u00a0", " ").replace("\u2011", "-")


def test_the_protein_index_has_the_line_under_the_heading():
    page = disease_index.landing(INDEX, kind=protein_page.INDEX_KIND)
    heading = re.search(r"<h1>.*?</h1>", page).group(0)
    assert heading in page
    after = page[page.index(heading) + len(heading):]
    assert after.lstrip().startswith(f'<p class="ix-def">{LINE}</p>')
    assert page.count(LINE) == 1


def test_the_index_line_is_unsigned_until_shreshth_approves_it():
    source = (ROOT / "moonlight" / "disease_index.py").read_text(encoding="utf-8")
    assert LINE in source.replace('"\n                      "', "")
    assert re.search(r"^SCI3C_PROTEIN_LINE = .*# UNSIGNED$", source, re.M | re.S)
    assert "UNSIGNED until Shreshth approves it" in source
    rows = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    assert rows["disease_index.SCI3C_PROTEIN_LINE"]["text"] == LINE
    assert disease_index.SCI3C_PROTEIN_LINE == LINE


def test_other_indexes_and_the_home_page_do_not_get_the_line():
    diseases = disease_index.landing(disease_index.Index([{"slug": "gout", "name": "Gout", "also_called": []}]))
    assert LINE not in diseases
    from moonlight import medicine_page
    medicines = disease_index.landing(
        disease_index.Index([{"slug": "sildenafil", "name": "Sildenafil", "also_called": []}]),
        kind=medicine_page.INDEX_KIND)
    assert LINE not in medicines
    home = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    assert LINE not in home
