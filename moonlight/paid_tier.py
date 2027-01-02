"""Ticket HOME7 (option E of the HOME7S study): the way from the open site to the paid Moonlight Direction Map.

OFF unless PAID_TIER_URL holds the paid site's https address: then nothing here draws anything, and every page is byte
for byte as before. On:
- home_v3.py draws band() between "Or browse" and "For example", with CSS below in its style element;
- site_chrome.py draws footer_line() in every page's one footer, above the "For AI Assistants" line.
Nothing else on a disease, medicine or protein page changes, and /investors, which has its own footer, does not change.
The address is read from the setting alone: it is never typed into code or words.
"""

import html
import os
import re

SETTING = "PAID_TIER_URL"

BAND_LABEL = "For research teams"
BAND_TITLE = "The Moonlight Direction Map"
BAND_LINE = ("Direction of effect for 28,998 gene and disease pairs, for labs and companies. "
             "Each answer says how sure it is.")
BAND_BUTTON = "See the Direction Map"
VARIANT_LINE = ("New: the Variant Panel. The same gene can break two ways. "
                "See which way, for 2,201 variants.")
VARIANT_LINK = "See the Variant Panel"
SIGN_IN = "Customer sign in"  # the band's small link, and the footer's second
FOOTER_LABEL = "For research teams:"
FOOTER_MAP = "Direction Map"

# The band is the home page's own card, button and link, lit like the sky (Shreshth, 27 Dec 2026: "more luminescent so it
# stands out"): navy with moonlight from its top right corner and a soft halo, the same by day and by night, so each rule
# starts at #home to beat the night view's. On paper it is a plain card. From 760 px it is one row: the words at the left,
# the button and the link beside each other at the right, both centred on the card.
CSS = """/* Ticket HOME7 (HOME7S study, option E): the Direction Map's band. */
.h3-map .h3-nm{margin:0 0 4px}.h3-map .h3-full{margin:0 0 10px}
.h3-map-rule{border:0;border-top:1px solid #A9C6D2;margin:10px 0}
.h3-map-var{margin:8px 0 0}
.h3-map-act{display:flex;flex-wrap:wrap;align-items:center;gap:4px 16px}
.h3-map-act .h3-v3{text-decoration:none}
.h3-map-act .h3-sci-line{margin:0}
#home .h3-map{background:#152A43 radial-gradient(120% 170% at 100% 0%,#436F88 0%,#2A4C6A 38%,#152A43 78%);border-color:#A9C6D2;color:#F5F0E8;box-shadow:0 0 0 3px rgba(150,196,212,.28),0 0 34px 4px rgba(108,170,192,.5)}
#home .h3-map .h3-nm,#home .h3-map .h3-sci-line a{color:#FFFFFF}#home .h3-map .h3-full{color:#E9F0F2}
#home .h3-map .h3-v3{background:#F5F0E8;color:#101F31;box-shadow:0 0 18px rgba(245,240,232,.45)}
#home .h3-map .h3-v3:hover{background:#FFFFFF}
#home .h3-map-act a:focus-visible{outline:3px solid #FFFFFF;outline-offset:2px}
@media (min-width:760px){.h3-map{display:flex;align-items:center;justify-content:space-between;gap:24px}
.h3-map .h3-full{margin:0}.h3-map-act{flex:none}}
@media print{#home .h3-map,#home .h3-map .h3-v3{background:#FFFFFF;box-shadow:none}
#home .h3-map .h3-nm,#home .h3-map .h3-full,#home .h3-map a{color:#101F31}
#home .h3-map-rule{border-top-color:#101F31}}
"""


def url() -> str:
    """The paid site's address with no slash at its end, or "" while the setting is not an https address."""
    found = os.environ.get(SETTING, "").strip().rstrip("/")
    return found if re.fullmatch(r"https://[A-Za-z0-9.-]+(:\d+)?(/[A-Za-z0-9._~/-]*)?", found) else ""


def _link(path: str, words: str, extra: str = "") -> str:
    return f'<a{extra} href="{html.escape(url() + path)}" rel="noopener">{html.escape(words)}</a>'


_BUTTON = ' class="h3-v3"'


def band() -> str:
    """The home page's section, or ""."""
    if not url():
        return ""
    esc = html.escape
    return (f'<div class="h3-sec"><h2 class="h3-lab">{esc(BAND_LABEL)}</h2><div class="h3-card h3-map">'
            f'<div><h3 class="h3-nm">{esc(BAND_TITLE)}</h3><p class="h3-full">{esc(BAND_LINE)}</p>'
            f'<hr class="h3-map-rule">'
            f'<p class="h3-full">{esc(VARIANT_LINE)}</p>'
            f'<p class="h3-sci-line h3-map-var">{_link("/variants", VARIANT_LINK)}</p></div>'
            f'<div class="h3-map-act">{_link("", BAND_BUTTON, _BUTTON)}'
            f'<p class="h3-sci-line">{_link("/sign-in", SIGN_IN)}</p></div></div></div>')


# Written on the elements: the pages do not all carry the same footer rules, and web/index.html is frozen.
_TAP = ' style="display:inline-flex;align-items:center;min-height:44px"'


def footer_line() -> str:
    """The footer's own line, or ""."""
    if not url():
        return ""
    return (f'  <div class="footer-note" style="margin-top:0">{html.escape(FOOTER_LABEL)} {_link("", FOOTER_MAP, _TAP)}'
            f' · {_link("/sign-in", SIGN_IN, _TAP)}</div>\n')
