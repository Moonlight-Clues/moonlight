"""Ticket DOCTOR2. The privacy page's Alerts section, drawn only while DOCTOR_ALERTS_ENABLED is on.

The words are signed by Shreshth (13 Dec 2026, given in PR 482). They sit here, not in privacy_page.py, so
the section stays in one place with its switch. privacy_page.render() adds section() after "What the website
counts"; while the switch is off section() is empty and the privacy page is exactly as before.
"""

from moonlight import alerts_store
from moonlight.disease_page import esc

HEADING = "Alerts"  # signed Shreshth 2026-12-13
LINE = ("Moonlight keeps only your email address and the departments you chose, and sends the alerts through "
        "Resend. An unconfirmed address is deleted after 7 days, and pressing stop deletes yours at once. "
        "Your address is never used for anything else.")  # signed Shreshth 2026-12-13


def section() -> str:
    """The Alerts section, or nothing while DOCTOR_ALERTS_ENABLED is off."""
    if not alerts_store.enabled():
        return ""
    return f'<section class="pv-block" id="alerts"><h2>{esc(HEADING)}</h2>\n<p>{esc(LINE)}</p></section>\n'
