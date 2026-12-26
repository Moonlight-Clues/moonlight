"""Ticket AG7b (MAIN 9, D9). The privacy page at /privacy.

Live when merged, with no switch: it is a true description of what the site and the agent service already do.
Linked from the footer of every page and from the Add page. What it says:

- what the agent service records: each call counted by tool and country, and whether it succeeded (ticket AG6's
  one counting line). No question text, no addresses and no accounts are stored;
- the website's own Umami counting, in one line, as it is today (DECISIONS, 16 Nov and 4 Dec);
- the contact, hello@moonlightclues.com.

Every line is signed by Shreshth (ticket PRIV2, 12 Dec 2026; Kashish's sheets are retired). The page describes
what already happens, and a word changes only with his signature.

Ticket DOCTOR2: alerts_privacy.section() adds an Alerts section only while DOCTOR_ALERTS_ENABLED is on; its
words live in alerts_privacy.py until Shreshth signs them. Off, the page is exactly as before.
"""

from moonlight import add_page, alerts_privacy, api_counts, disease_page, site_chrome
from moonlight.disease_page import BRAND, SITE, esc

PATH = "/privacy"
CONTACT = "hello@moonlightclues.com"

# ---------------------------------------------------------------- the words
# Every line in this block is signed by Shreshth, 2026-12-12 (ticket PRIV2).
# AGENT_RECORDS is signed: Shreshth approved it as drafted (ticket COUNT2, 11 Dec 2026, 11:31 IST).
TITLE = "Privacy and terms"  # signed Shreshth 2026-12-12
DESCRIPTION = "What Moonlight counts when you visit the site, and what its agent service records."  # signed Shreshth 2026-12-12
AGENT_HEADING = "What the agent service records"  # signed Shreshth 2026-12-12
AGENT_RECORDS = "Each call an assistant makes through the MCP address is counted with one line: which tool was used, a two-letter country code, whether it worked, how long it took, and the day. When an assistant app opens a session, that is counted once, with the name the app gives itself when it is short and plain (letters, digits, dots and dashes), a two-letter country code and the day."
AGENT_NOT_STORED = "We never record the words asked, your address or any account."  # signed Shreshth 2026-12-12
RETENTION_LINE = "Each line the agent service writes is deleted after 30 days. Umami keeps its visit counts under its own privacy policy."  # signed Shreshth 2026-12-12
RETENTION_LINK_TEXT = "privacy policy"
RETENTION_LINK_URL = "https://umami.is/privacy"
SITE_HEADING = "What the website counts"  # signed Shreshth 2026-12-12
UMAMI_LINE = "The website counts visits with Umami, which sets no cookies: it receives the site's name, your screen size and language, the name of the site you came from and the first part of the page address, and it works out your country from your IP address, but it never receives the disease or anything you type."  # signed Shreshth 2026-12-12
ADD_PAGE_LINE = "On the Add page, a tap on a copy button is counted by the button's name, with no words."  # signed Shreshth 2026-12-12
# Ticket METER1 (MAIN 18): drawn only while API_COUNTS_ENABLED is on. Pending Shreshth's signature (words.json).
API_LINE = "Calls to the site's data addresses are counted with one line each: which address pattern, a two-letter country code, whether it worked, how long it took, the kind of caller, and the day. No search words, addresses or accounts are recorded."
CONTACT_HEADING = "Contact"  # signed Shreshth 2026-12-12
CONTACT_LINE = "Questions about this page, or something you want removed or corrected:"  # signed Shreshth 2026-12-12

# Ticket TERMS1: Shreshth signed these words on 2026-12-12 (each line carries its mark).
CONTENTS_PRIVACY = "Privacy"  # signed Shreshth 2026-12-12
CONTENTS_TERMS = "Terms"  # signed Shreshth 2026-12-12
CONTENTS_SEPARATOR = "\u00b7"  # signed Shreshth 2026-12-12
LAST_CHANGED = "Last changed 12 December 2026"  # signed Shreshth 2026-12-12
TERMS_HEADING = "Terms of use"  # signed Shreshth 2026-12-12
TERMS_1 = "Moonlight is a site for research and learning. It is not medical advice. Never start, stop or change any medicine without a doctor."  # signed Shreshth 2026-12-12
TERMS_2 = "Moonlight reads public data from Open Targets, ClinicalTrials.gov and medicine regulators, and corrects it by hand where it can. It may still contain mistakes, so check each source before relying on it."  # signed Shreshth 2026-12-12
TERMS_3 = "You may use the website and the agent service for any lawful purpose. Please don't overload the service; very heavy use is slowed down."  # signed Shreshth 2026-12-12
TERMS_4 = "Moonlight's code is open source under the MIT licence. The data keeps the licence of its source, listed on the Sources page."  # signed Shreshth 2026-12-12
TERMS_4_LINK_TEXT = "Sources page"
TERMS_5 = "Moonlight is provided as it is, with no promise that it is complete, correct or always available. As far as the law allows, Moonlight is not responsible for any loss that comes from using it."  # signed Shreshth 2026-12-12
TERMS_6 = "These terms may change, and the date at the top shows the current version."  # signed Shreshth 2026-12-13
TERMS_PATH = "/terms"  # answers 301 to /privacy#terms
TERMS_PATHS = (TERMS_PATH, "/term")  # both answer 301 to /privacy#terms

EXTRA_CSS = """
.pv-block{margin:0 0 28px;max-width:68ch}
.pv-block a{display:inline-flex;align-items:center;min-height:44px}
[data-page="privacy"] main .wrap{max-width:760px}
[data-page="privacy"] main.wrap{max-width:760px}
.pv-block p a{display:inline;min-height:0;padding:13px 0}
#terms{scroll-margin-top:96px}
.pv-contents{display:flex;flex-direction:row;flex-wrap:wrap;align-items:center;gap:0 .45em;margin:0 0 6px}
.pv-contents a{display:inline-flex;align-items:center;min-height:44px}
.pv-contents a{padding:0 6px;margin:0 -6px}
.pv-date{margin:0 0 24px}
"""


def _retention() -> str:
    """RETENTION_LINE, with its words 'privacy policy' linked to Umami's own page."""
    before, after = esc(RETENTION_LINE).split(esc(RETENTION_LINK_TEXT))
    return f'{before}<a href="{RETENTION_LINK_URL}">{esc(RETENTION_LINK_TEXT)}</a>{after}'


def _linked(text: str, link_text: str, href: str) -> str:
    """One paragraph with its words link_text linked to href."""
    before, after = esc(text).split(esc(link_text))
    return f'{before}<a href="{esc(href)}">{esc(link_text)}</a>{after}'


def _terms() -> str:
    """The Terms of use section, id "terms": six signed paragraphs; the Sources page and the email are links."""
    from moonlight import site_chrome
    return (f'<section class="pv-block" id="terms"><h2>{esc(TERMS_HEADING)}</h2>\n<p>{esc(TERMS_1)}</p>\n'
            f'<p>{esc(TERMS_2)}</p>\n<p>{esc(TERMS_3)}</p>\n'
            f'<p>{_linked(TERMS_4, TERMS_4_LINK_TEXT, site_chrome.sources_href())}</p>\n'
            f'<p>{esc(TERMS_5)}</p>\n<p>{esc(TERMS_6)}</p></section>\n')


def render(fingerprint: str = "", paper_url: str = "", release: str = "") -> str:
    """The whole /privacy page. The line about the Add page is drawn only while the Add page is on."""
    add = (f'<p>{esc(ADD_PAGE_LINE)} <a href="{add_page.PATH}">{esc("Add page")}</a></p>\n'
           if add_page.enabled() else "")
    data = f"<p>{esc(API_LINE)}</p>\n" if api_counts.enabled() else ""  # ticket METER1
    main = (
        f'<div class="intro"><h1>{esc(TITLE)}</h1>\n'
        f'<nav class="pv-contents" aria-label="Contents"><a href="#privacy">{esc(CONTENTS_PRIVACY)}</a>'
        f'<span aria-hidden="true">{CONTENTS_SEPARATOR}</span><a href="#terms">{esc(CONTENTS_TERMS)}</a></nav>\n'
        f'<p class="pv-date">{esc(LAST_CHANGED)}</p></div>\n'
        f'<section class="pv-block" id="privacy"><h2>{esc(AGENT_HEADING)}</h2>\n<p>{esc(AGENT_RECORDS)}</p>\n'
        f'<p>{esc(AGENT_NOT_STORED)}</p>\n<p>{_retention()}</p></section>\n'
        f'<section class="pv-block"><h2>{esc(SITE_HEADING)}</h2>\n<p>{esc(UMAMI_LINE)}</p>\n{add}{data}</section>\n'
        f'{alerts_privacy.section()}'
        f'{_terms()}'
        f'<section class="pv-block"><h2>{esc(CONTACT_HEADING)}</h2>\n<p>{esc(CONTACT_LINE)} '
        f'<a href="mailto:{CONTACT}">{CONTACT}</a></p></section>\n'
    )
    head = disease_page._head(f"{TITLE} | {BRAND}", DESCRIPTION, f"{SITE}{PATH}", "index", extra_css=EXTRA_CSS)
    return disease_page._shell(head, main, site_chrome.footer(fingerprint, paper_url, release, omit_contact=True),
                               ' data-page="privacy"', disease_page._umami_only())
