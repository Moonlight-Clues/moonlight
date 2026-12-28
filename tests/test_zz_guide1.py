"""Ticket GUIDE1 (MAIN 17, 26 Dec 2026). The Guide brought up to date. Words signed by Shreshth, 26 Dec 2026.

EXAMPLE (each line below is a test; no network):
- Every new line is on /guide, word for word, once, in its place.
- "Folded boxes" and "Sources" are closed folds. A page's footer link, /guide#sources, opens Sources.
- The Doxapram card shows number 4, 79 / 100 points and 5 records, as the live page does.
- Departments follow "Finding a page"; Sources follow "Changes made by hand"; "What changed" comes before it.
- No sentence of the guide before GUIDE1 is changed: the three licence lines are the only ones reworded.
- A line about a page the site has switched off is not drawn.
- /add, llms.txt and the MCP's sources keep their words; the README's Data section has the guide's.
"""
import html
import json
import pathlib
import re
import shutil
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import api, science_box  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
SWITCHES = ("GUIDE_PAGE", "MEDICINE_PAGES", "PROTEIN_PAGES", "AGENTS_PAGE", "TRIALS_PAGE", "EXPANDED_ACCESS",
            "SCIENTIST_VIEW", "DOCTOR_VIEW", "DOCTOR_ALERTS", "DESCRIPTION_CREDITS")
BEFORE = json.loads((ROOT / "tests" / "guide1" / "before.json").read_text(encoding="utf-8"))  # /guide's lines on main

KINDS = "Print this page gives a dated copy with the source of each card."
FINDING = "An AI assistant can read the same pages through Moonlight's connector. How to add it: Add."
IN_TRIALS = "The Trials page lists recruiting trials for any disease, by country."
SPONSOR = ("A row names the trial's sponsor, as the register gives it. A sponsor's name is not a recommendation.")
STOPPED = ("If a trial stopped early, was paused or was withdrawn, the row may give the reason in a few words. The "
           "sponsor wrote the reason on the register, and Open Targets' program sorted it into a group. We read every "
           "reason sorted under safety, and removed those the register's words did not support. One trial stopping "
           "says nothing certain about the medicine.")
EXPANDED = ("Some disease pages have a box with this name. Each record is a register entry saying a company or hospital "
            "may give a medicine that is still being studied to a patient outside a trial. A record is not an offer and "
            "not advice. A doctor has to ask. All records: Expanded access.")
CLUES = ("Some medicines are left out because they push the protein the wrong way for this disease. The page says how "
         "many. The full list is in Moonlight's public code.")
BOXES = ("Approved for a narrower disease: medicines approved for a kind of this disease, not for all of it.",
         "On the In trials tab, three more boxes, some open and some folded: medicines not acting on the most linked "
         "proteins; medicines not approved anywhere yet; medicines found only on ClinicalTrials.gov.",
         "On New clues: clues that push the opposite way to the approved medicines sit in a folded box at the bottom.")
PROTEIN = ("View in 3D opens the shape so you can turn it.",
           "For scientists is a tab with the protein's ids, its size, structures measured in a lab, and its "
           "binding sites.",  # SCI3c (MAIN 18, 28 Dec 2026): tab, not closed box
           "Show on the shape marks the site in gold.")
DEPARTMENTS = ("Departments groups diseases the way a hospital does, such as Cardiology. Each department page counts its "
               "diseases with an approved medicine and with a recruiting trial. A disease page says which department it "
               "is in.")
EMAIL = "You can ask for one email a week about a department."
CHANGED = ("What changed lists the differences between two releases of the database, and our own corrections. It is not "
           "news of new approvals. Every change: All changes.")
CREDITS = {("UniProt", "Protein ids, sizes and binding sites"):
           "Source: UniProt. CC BY 4.0. Ensembl id from Open Targets.",
           ("Protein Data Bank", "Lab-measured protein structures"):
           "Source: Protein Data Bank, as listed by UniProt. CC0 1.0.",
           ("FDA", "Approvals and boxed warnings, United States"):
           "openFDA: CC0 1.0. Labels read on DailyMed. Source: National Library of Medicine. "
           "Approval years also read from the FDA Purple Book."}
LINKED_LINE = "These are linked from cards as evidence. Moonlight does not copy their data."
LINKED = ["Therapeutic Target Database", "USAN drug-name finder", "eMC, the UK medicines compendium",
          "Federal Register", "Company statements"]
ORDER = ["idea", "kinds", "finding", "departments", "tabs", "disease-page", "medicine-page", "protein-page", "limits",
         "missing", "typed", "what-changed", "corrections", "sources", "contact"]

pytestmark = helper.MARKS  # the real hand lists: Sildenafil's first-approved year is read


def words(markup):
    markup = re.sub(r"<(style|script)\b.*?</\1>", " ", markup, flags=re.S)
    text = html.unescape(re.sub(r"<[^>]+>", "\x00", markup)).replace("\u00a0", " ").replace("\u2011", "-")
    return re.sub(r"\s+([.,;:])", r"\1", re.sub(r"[\s\x00]+", " ", text)).strip()


def lines(markup):
    """The text of each block, in page order."""
    body = markup[markup.index("<main"):markup.index("</main>")]
    return [t for t in (words(b) for b in re.split(r"</?(?:p|li|h1|h2|h3|ul|ol|div|section|details|summary|article|small)\b[^>]*>",
                                                   body)) if t]


@pytest.fixture
def on(monkeypatch):
    for name in SWITCHES:
        monkeypatch.setenv(f"{name}_ENABLED", "1")
    return monkeypatch


@pytest.fixture
def page(on):
    answer = TestClient(api.app).get("/guide")
    assert answer.status_code == 200
    return answer.text


def part(page, key):
    return re.search(rf'<section id="{key}" class="gp-part.*?</section>\s*(?=<section id|</div>)', page, re.S).group(0)


def test_every_new_line_is_there_once_and_in_its_place(page):
    for key, found in (("kinds", (KINDS,)), ("finding", (FINDING,)), ("tabs", (CLUES,)),
                       ("disease-page", (IN_TRIALS, SPONSOR, STOPPED, EXPANDED, *BOXES)), ("protein-page", PROTEIN),
                       ("departments", (f"{DEPARTMENTS} {EMAIL}",)), ("what-changed", (CHANGED,)),
                       ("sources", (*CREDITS.values(), LINKED_LINE, *LINKED))):
        for line in found:
            assert words(part(page, key)).count(line) == 1 and words(page).count(line) == 1, line
            assert line in lines(page), line  # a line of its own
    assert lines(part_as_page(page, "kinds"))[-1] == KINDS
    assert lines(part_as_page(page, "finding"))[-1] == FINDING


def part_as_page(page, key):
    return f"<main>{part(page, key)}</main>"


def test_the_disease_part_is_in_the_tickets_order(page):
    text = words(part(page, "disease-page"))
    wanted = ["On the In trials tab", "Being listed is not advice to join a trial.", IN_TRIALS, "A trial row",
              "Role says whether this medicine was the one tested", SPONSOR, STOPPED, "Expanded access records", EXPANDED,
              "Folded boxes", *BOXES]
    places = [text.index(w) for w in wanted]
    assert places == sorted(places)


def test_the_new_clues_line_is_under_new_clues(page):
    note = re.findall(r'<div class="tab-note">.*?</div>', part(page, "tabs"), re.S)[2]
    assert words(note) == f"New clues No recorded link yet. Worth reading about. {CLUES}"


def test_the_parts_and_their_headings(page):
    assert re.findall(r'<section id="([a-z-]+)" class="gp-part', page) == ORDER
    for key, title in (("departments", "Browsing by hospital department (beta)"), ("what-changed", "What changed"),
                       ("sources", "Sources")):
        assert re.search(rf'<h2 id="{key}-title">{re.escape(title)}</h2>', part(page, key))
    assert '<h3 class="guide-part-title">Expanded access records</h3>' in page
    assert '<h3>Records we link to</h3>' in page


def test_the_links_go_where_they_say(page):
    for href, name in (("/add", "Add"), ("/trials", "Trials"), ("/expanded-access", "Expanded access"),
                       ("/departments", "Departments"), ("/changes", "All changes"),
                       ("/protein/erbb2?box=science", "For scientists")):  # SCI3c
        assert page.count(f'<a class="gp-in" href="{href}">{name}</a>') == 1


def test_the_two_folds_are_closed(page):
    assert len(re.findall(r"<details\b", page[page.index("<main"):page.index("</main>")])) == 2
    for key, heading in (("disease-page", "Folded boxes"), ("sources", "Sources")):
        fold = re.search(r"<details([^>]*)><summary>(.*?)</summary>", part(page, key), re.S)
        assert " open" not in fold.group(1) and heading in words(fold.group(2))


def test_no_line_of_the_guide_before_is_changed(page):
    now = lines(page)
    # The card's number and its records, and the three licence lines the ticket rewords ("CC0 1.0." is still HGNC's own).
    assert [line for line in BEFORE if line not in now] == [
        "6", "Source record H 8 records in the database I", "CC BY 4.0.", "openFDA: CC0 1.0. Labels read on DailyMed. Source: National Library of Medicine."]


def test_the_doxapram_card_has_the_live_pages_figures(page):
    assert '<span class="score">79 / 100 points</span>' in page
    assert '<span class="reports">5 records in the database ' in page and "8 records in the database" not in page
    assert '<span class="rank">4</span><div><h3>Doxapram' in page and '<span class="rank">6</span>' not in page


def test_a_line_about_a_page_that_is_off_is_not_drawn(on):
    client = TestClient(api.app)
    for switch, gone in (("AGENTS_PAGE", (FINDING,)), ("TRIALS_PAGE", (IN_TRIALS,)),
                         ("EXPANDED_ACCESS", (EXPANDED, "Expanded access records")), ("SCIENTIST_VIEW", PROTEIN[1:]),
                         ("DOCTOR_VIEW", (DEPARTMENTS, EMAIL, "Browsing by hospital department")),
                         ("DOCTOR_ALERTS", (EMAIL,))):
        on.delenv(f"{switch}_ENABLED")
        text = words(client.get("/guide").text)
        for line in gone:
            assert line not in text, switch
        if switch == "DOCTOR_ALERTS":
            assert DEPARTMENTS in text
        on.setenv(f"{switch}_ENABLED", "1")


def test_the_licence_lines_are_the_pages_own(page):
    rows = {(n, w): words(c) for n, w, c in re.findall(
        r'<li><b>(.*?)</b> <span class="gp-what">(.*?)</span><small>(.*?)</small></li>', page)}
    for key, credit in CREDITS.items():
        assert rows[key] == credit
    assert CREDITS[("UniProt", "Protein ids, sizes and binding sites")] == science_box.SOURCE_UNIPROT
    assert CREDITS[("Protein Data Bank", "Lab-measured protein structures")] == science_box.SOURCE_PDB


def test_add_and_llms_keep_their_words(on):
    client = TestClient(api.app)
    for path in ("/add", "/llms.txt"):
        text = words(client.get(path).text)
        assert "Purple Book" not in text and "Records we link to" not in text and "as listed by UniProt" not in text, path


def test_the_readme_has_the_same_sources():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    data = text[text.index("## Data"):text.index("## Connect an AI")]
    for (name, what), credit in CREDITS.items():
        assert f"- **{name}**: {what}. {credit}\n" in data
    assert "Records we link to" in data and LINKED_LINE in data
    assert re.findall(r"^- ([^*].*)$", data, re.M) == LINKED


def test_the_corrections_page_does_not_list_left_out_pairs():
    """Why the New clues line names the public code: /corrections does not read left_out.json."""
    source = (ROOT / "moonlight" / "corrections_page.py").read_text(encoding="utf-8")
    assert "left_out.json" not in source and "left_out_by_hand" not in source and "pushes_wrong_way" not in source


# ------------------------------------------------------------------ in a real browser

@pytest.fixture
def seen(page, tmp_path):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    file = tmp_path / "guide.html"
    file.write_text(page, encoding="utf-8")
    run = subprocess.run([node, str(ROOT / "tests" / "guide1" / "probe.js"), str(file)], capture_output=True, text=True,
                         timeout=120, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


def test_browser_folds(seen):
    assert seen["plain"] == {"boxes": False, "sources": False}
    assert seen["fromAnotherPage"] == {"boxes": False, "sources": True, "top": True}
    assert seen["footerTap"] == {"boxes": False, "sources": True, "top": True}
    assert seen["closedThenFooterTapAgain"] == {"boxes": False, "sources": True, "top": True}
    assert seen["noScriptRows"] is True  # scripts off: /guide#sources still shows the rows


def test_browser_nothing_runs_off_the_page_and_every_new_link_is_a_44_px_tap(seen):
    assert seen["sideways"] == {"320": False, "390": False, "1280": False}
    assert min(seen["taps"]) >= 44 and len(seen["taps"]) == 6  # SCI3c: For scientists is a sixth Guide link
    assert seen["errors"] == []
