"""Ticket FTR2. Proof that the footer's new words and their one CSS rule are the only change to the saved pages.

Shreshth (8 Dec, 13:12 and 13:15 IST) asked for "Paper & Dataset" and "For AI Assistants: MCP Server." in the footer,
and a tighter gap after "Contact" on a phone. On a page the server draws FTR2 changed exactly these pieces:
  1. one CSS comment marked "FTR2" and one line of rules, straight after the ".contact" line in the footer's block;
  2. Paper sits inside <span class="paper-data">, followed by " &amp; " and the Dataset link (only when there is a Paper);
  3. one line after the footer note: <div class="footer-note footer-ai">For AI Assistants: <a ...>MCP Server</a>.</div>
On the home page file the script that adds Paper (used only when the server did not draw it) also builds the span.
Here each page has exactly those pieces taken out, and must then be byte for byte as it was before FTR2: the older
proofs (FTR1, SRCH1, PRT3, NAME1, NV1) take FTR2's pieces out first and keep their old pins. Saved files only: tests/med3/disease_pages_before_ftr2.json
(and, in ..._ftr2_pins.py, OT2's and 3D1's) keep the pins as they were on main 34d242f."""

import json
import pathlib
import re

import ag7b_privacy
import test_medicine_pages_med3 as med3
from test_medicine_pages_med3 import built, site_off  # noqa: F401  (fixtures)
from moonlight import site_chrome, version

helper = med3.helper
pytestmark = med3.pytestmark
HERE = pathlib.Path(__file__).resolve().parent
PAGE_FILE = HERE.parent / "web" / "index.html"
OLD_PINS = HERE / "med3" / "disease_pages_before_ftr2.json"  # tests/med3/disease_pages_before.json on main 34d242f

CSS = ("/* FTR2: the email and the MCP link keep a 44 px tap area as padding cancelled by a negative margin, so a line "
       "adds no space. */\n"
       ".site-footer .contact a,.site-footer .footer-ai a{display:inline;min-height:0;padding:16px 0;margin:-16px 0}"
       ".site-footer .footer-ai{margin-top:4px}\n")
AI_LINE = ('  <div class="footer-note footer-ai">For AI Assistants: <a href="https://mcp.moonlightclues.com/" '
           'target="_blank" rel="noopener noreferrer">MCP Server</a>.</div>\n')
GROUP = re.compile(r'<span class="paper-data">(<a id="paper-link" href="[^"]*" target="_blank" rel="noopener noreferrer">'
                   r'Paper</a>) &amp; <a id="data-link" href="' + re.escape(version.DATA_URL)
                   + r'" target="_blank" rel="noopener noreferrer">Dataset</a></span>')
SCRIPT_OLD = '''      paper.textContent = "Paper";
      (document.querySelector(".footer-links") || document.querySelector(".footer-note")).append(" · ", paper);'''
SCRIPT_NEW = re.compile(r'      paper\.textContent = "Paper";\n      /\* Ticket FTR2: .*?\n      \(document\.querySelector'
                        r'\("\.footer-links"\) \|\| document\.querySelector\("\.footer-note"\)\)\.append\(" · ", group\);',
                        re.S)


def without_ftr2(page):
    """The page with FTR2's pieces taken out: as it was drawn before FTR2."""
    assert page.count(CSS) == 1, "FTR2's CSS, once"
    page = page.replace(CSS, "", 1)
    assert page.count(AI_LINE) == 1, "the AI line, once"
    page = page.replace(AI_LINE, "", 1)
    page, groups = GROUP.subn(r"\1", page)
    page, scripts = SCRIPT_NEW.subn(lambda _: SCRIPT_OLD, page)
    assert groups <= 1 and scripts <= 1
    assert "paper-data" not in page and "data-link" not in page, "no other piece of the group is left"
    return page


def test_taking_out_ftr2s_pieces_gives_back_the_old_hash_of_every_page(site_off, no_hidden_trials):
    old = json.loads(OLD_PINS.read_text(encoding="utf-8"))
    assert len(old) == 18 * len(helper.VIEWS)
    for address, wanted in old.items():
        page = site_off.get(address)
        assert page.status_code == 200
        assert helper.sha(ag7b_privacy.without_privacy(without_ftr2(page.text))) == wanted, address  # as MED3's own test


def test_the_pieces_are_in_the_live_page_file_once_each():
    file = PAGE_FILE.read_text(encoding="utf-8")
    assert file.count(CSS) == 1 and file.count(AI_LINE) == 1
    old = without_ftr2(file)
    assert "footer-ai" not in old and "data-link" not in old and "paper-data" not in old and "FTR2" not in old


def test_the_server_drawn_footer_loses_exactly_the_group_and_the_line():
    drawn = site_chrome.footer("0123456789ab", version.PAPER_URL, "26.12")
    back = without_ftr2(site_chrome.parts()["footer_css"] + "\n" + drawn)
    assert '<a id="paper-link" href="%s" target="_blank" rel="noopener noreferrer">Paper</a></span></div>' % version.PAPER_URL in back
    assert "Dataset" not in back and "MCP Server" not in back and "FTR2" not in back


def test_the_proof_takes_out_only_the_new_words():
    """The visible words lost are exactly Shreshth's new ones: " & Dataset" and "For AI Assistants: MCP Server."."""
    file = PAGE_FILE.read_text(encoding="utf-8")
    plain = lambda text: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", text)))  # noqa: E731
    assert plain(file).replace(" For AI Assistants: MCP Server . ", " ", 1) == plain(without_ftr2(file))
