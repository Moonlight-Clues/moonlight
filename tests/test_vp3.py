"""Ticket VP3. The home band may name the Variant Panel, behind PAID_TIER_URL.

EXAMPLE (each line is a test; saved files, no network):
 a. PAID_TIER_URL set: the band has the new line and the link "See the Variant Panel".
 b. PAID_TIER_URL not set, or not an https address: the line and the link are absent.
 c. The link goes to PAID_TIER_URL + "/variants", with the same utm pattern as the band's Direction Map button
    (that button has none).
"""
import re

from test_home4 import built, site  # noqa: F401
from test_home7 import PAID, drawn  # noqa: F401

from moonlight import paid_tier

LINE = "New: the Variant Panel. The same gene can break two ways. See which way, for 2,201 variants."
LINK = "See the Variant Panel"


def test_a_the_new_line_is_present_when_paid_tier_url_is_on(drawn, monkeypatch):
    monkeypatch.setenv(paid_tier.SETTING, PAID)
    band = paid_tier.band()
    home = drawn(PAID)["/"]
    assert LINE in band and LINK in band
    assert LINE in home and LINK in home
    assert band.index(paid_tier.BAND_LINE) < band.index(LINE) < band.index(paid_tier.BAND_BUTTON)


def test_b_the_new_line_is_absent_when_paid_tier_url_is_off(drawn):
    assert paid_tier.band() == ""
    home = drawn(None)["/"]
    assert LINE not in home and LINK not in home
    for address in ("", "  ", "http://paid.example.test", "paid.example.test"):
        pages = drawn(address)
        assert all(LINE not in page and LINK not in page for page in pages.values()), address


def test_c_the_link_is_paid_tier_url_plus_variants_with_the_buttons_utm(monkeypatch):
    monkeypatch.setenv(paid_tier.SETTING, PAID + "/")
    band = paid_tier.band()
    button = re.search(r'<a class="h3-v3" href="([^"]*)" rel="noopener">See the Direction Map</a>', band)
    variant = re.search(rf'<a href="([^"]*)" rel="noopener">{re.escape(LINK)}</a>', band)
    assert button and variant
    assert button.group(1) == PAID
    assert variant.group(1) == PAID + "/variants"
    assert "utm_" not in button.group(1) and "utm_" not in variant.group(1)
