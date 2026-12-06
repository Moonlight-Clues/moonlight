"""Ticket AG7b (D9). The footer gains one link, " · Privacy", on every page. Tests that compare a page with an
older recording take that one piece out first (as PRT3 does for its pieces), so each old recording still
proves what it proved: the page is what it was, apart from this one link."""

LINK = ' · <a href="/privacy">Privacy</a>'


def without_privacy(page):
    """The page as drawn before AG7b: the footer note without its Privacy link."""
    assert page.count(LINK) == 1
    return page.replace(LINK, "", 1)


def with_privacy(page):
    """An old recording with the Privacy link put in, at the end of the footer note."""
    end = ' · <a href="/corrections">Corrections</a>'
    assert page.count(end) == 1
    return page.replace(end, end + LINK, 1)
