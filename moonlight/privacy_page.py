"""Ticket AG7b (MAIN 9, D9). The privacy page at /privacy.

Live when merged, with no switch: it is a true description of what the site and the agent service already do.
Linked from the footer of every page and from the Add page. What it says:

- what the agent service records: each call counted by tool and country, and whether it succeeded (ticket AG6's
  one counting line). No question text, no addresses and no accounts are stored;
- the website's own Umami counting, in one line, as it is today (DECISIONS, 16 Nov and 4 Dec);
- the contact, hello@moonlightclues.com.

Every sentence marked UNSIGNED is new. Kashish signs them; the page is live in the meantime because it describes
what already happens, and she can change any word.
"""

from moonlight import add_page, disease_page
from moonlight.disease_page import BRAND, SITE, esc

PATH = "/privacy"
CONTACT = "hello@moonlightclues.com"

# ---------------------------------------------------------------- the words
# Every line in this block marked UNSIGNED is new words. Kashish signs them.
# AGENT_RECORDS is signed: Shreshth approved it as drafted (ticket COUNT2, 11 Dec 2026, 11:31 IST).
TITLE = "Privacy"  # UNSIGNED
DESCRIPTION = "What Moonlight counts when you visit the site, and what its agent service records."  # UNSIGNED
AGENT_HEADING = "What the agent service records"  # UNSIGNED
AGENT_RECORDS = "Each call an assistant makes through the MCP address is counted with one line: which tool was used, a two-letter country code, whether it worked, how long it took, and the day. When an assistant app opens a session, that is counted once, with the name the app gives itself when it is short and plain (letters, digits, dots and dashes), a two-letter country code and the day."
AGENT_NOT_STORED = "We never record the words asked, your address or any account."  # UNSIGNED
SITE_HEADING = "What the website counts"  # UNSIGNED
UMAMI_LINE = "The website counts visits with Umami, which sets no cookies: it receives the site's name, your screen size and language, the name of the site you came from and the first part of the page address, and it works out your country from your IP address, but it never receives the disease or anything you type."  # UNSIGNED
ADD_PAGE_LINE = "On the Add page, a tap on a copy button is counted by the button's name, with no words."  # UNSIGNED
CONTACT_HEADING = "Contact"  # UNSIGNED
CONTACT_LINE = "Questions about this page, or something you want removed or corrected:"  # UNSIGNED

EXTRA_CSS = """
.pv-block{margin:0 0 28px;max-width:68ch}
.pv-block a{display:inline-flex;align-items:center;min-height:44px}
"""


def render(fingerprint: str = "", paper_url: str = "", release: str = "") -> str:
    """The whole /privacy page. The line about the Add page is drawn only while the Add page is on."""
    add = (f'<p>{esc(ADD_PAGE_LINE)} <a href="{add_page.PATH}">{esc("Add page")}</a></p>\n'
           if add_page.enabled() else "")
    main = (
        f'<div class="intro"><h1>{esc(TITLE)}</h1></div>\n'
        f'<section class="pv-block"><h2>{esc(AGENT_HEADING)}</h2>\n<p>{esc(AGENT_RECORDS)}</p>\n'
        f'<p>{esc(AGENT_NOT_STORED)}</p></section>\n'
        f'<section class="pv-block"><h2>{esc(SITE_HEADING)}</h2>\n<p>{esc(UMAMI_LINE)}</p>\n{add}</section>\n'
        f'<section class="pv-block"><h2>{esc(CONTACT_HEADING)}</h2>\n<p>{esc(CONTACT_LINE)} '
        f'<a href="mailto:{CONTACT}">{CONTACT}</a></p></section>\n'
    )
    head = disease_page._head(f"{TITLE} | {BRAND}", DESCRIPTION, f"{SITE}{PATH}", "index", extra_css=EXTRA_CSS)
    return disease_page._shell(head, main, disease_page._footer(fingerprint, paper_url, release), ' data-page="privacy"',
                               disease_page._umami_only())
