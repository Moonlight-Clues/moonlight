"""Ticket TITLE3. Undo TITLE3's words on a drawn disease page, so older "taking X out gives the old hash" proofs still hold.

TITLE3 (TITLE2's Option W) and TITLE4 give listed disease pages their own title and search description, read from
moonlight/title_overrides.json. Nothing else on a page changes. Like FIRST1, the undo cannot be read back from the
page text alone (the old words depend on the page's own numbers), so:

  off(monkeypatch)  draws pages as before TITLE3: no override is read, every page gets the standard words.
  restore(page)     the text step in a pin chain. It returns the page as it is, and fails loudly if a page that
                    still carries an override description reaches it, which means off() was not called first.

It is the newest change's undo, so it is applied first, before the undo of any older change (FIRST1's, CHG2's,
TITLE1's and the rest).
"""

from moonlight import disease_page

# TITLE3/TITLE4 overrides before SEO4 used this tail in override meta descriptions.
OLD_SIGNATURE = ", per Open Targets and ClinicalTrials.gov. Not medical advice."
# Short custom titles (IPEX, medicines-only stems, and the like) that standard words do not use.
OVERRIDE_TITLE_MARKERS = ("<title>IPEX:", ": medicines | Moonlight</title>")


def off(monkeypatch) -> None:
    """Draw pages as before TITLE3: the overrides file reads as empty."""
    monkeypatch.setattr(disease_page, "_read_title_overrides", lambda: {})


def restore(page: str) -> str:
    """The page as it is. A page that still carries an override description is a mistake in the test."""
    assert OLD_SIGNATURE not in page, "draw the page with title3_restore.off(monkeypatch) first"
    assert not any(marker in page for marker in OVERRIDE_TITLE_MARKERS), (
        "draw the page with title3_restore.off(monkeypatch) first")
    return page