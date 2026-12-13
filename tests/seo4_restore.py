"""Ticket SEO4. Undo SEO4 disease meta descriptions in a pinned page string for older hash checks.

SEO4 changes listed disease meta and og:description to an Explore sentence. Pins taken before SEO4
cannot recompute the old bytes from the HTML alone, so tests drop those two tags before the next undo step.
"""

import re

_DESC = re.compile(r'\n<meta (?:name="description"|property="og:description") content="[^"]*">')


def restore(page: str) -> str:
    page = _DESC.sub("", page, count=2)
    page = page.replace("approved medicines and clinical trials", "approved medicines and trials")
    page = page.replace("medicines in clinical trials", "medicines in trials")
    page = page.replace('<aside class="safety-band" data-nosnippet>', '<aside class="safety-band">')
    return page