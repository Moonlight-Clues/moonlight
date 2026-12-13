"""Ticket DOCTOR2. The privacy page's Alerts section, drawn only while DOCTOR_ALERTS_ENABLED is on.

The words are the ticket's own, UNSIGNED until Shreshth signs them. They sit here, not in privacy_page.py,
because every line in that file is signed. privacy_page.render() adds section() after "What the website
counts"; while the switch is off section() is empty and the privacy page is exactly as before.
"""

from moonlight import alerts_store
from moonlight.disease_page import esc

HEADING = "Alerts"  # UNSIGNED
LINE = ("If you sign up for a weekly alert, Moonlight keeps your email address and the departments you chose, "
        "nothing else. An address you never confirm is deleted after 7 days. Pressing stop in any alert "
        "deletes your address straight away. Moonlight never shares your address. Because a department "
        "you follow can hint at a health condition, we keep nothing more than this.")  # UNSIGNED


def section() -> str:
    """The Alerts section, or nothing while DOCTOR_ALERTS_ENABLED is off."""
    if not alerts_store.enabled():
        return ""
    return f'<section class="pv-block" id="alerts"><h2>{esc(HEADING)}</h2>\n<p>{esc(LINE)}</p></section>\n'
