"""Ticket HP-8. Tonight's moon, for the home page's night sky (HOME_SKY_ENABLED).

phase(when) takes a moment in time (UTC) and is plain arithmetic, with no network and no library: Meeus,
Astronomical Algorithms (2nd ed.), chapter 48, the moon's phase angle from its mean elongation D, the sun's
mean anomaly M and the moon's mean anomaly M' (chapter 47's polynomials), with the six largest terms. The
lit share is (1 + cos i) / 2. Against NB-17's twelve USNO values it is within half a percentage point.
(The mean lunar month alone, which the ticket first asked for, was up to 8 points off at the quarters, so
MAIN 8 asked for a standard formula instead.)

svg(when) draws it as seen from the northern half of the world: waxing is lit on the right, waning on the
left. The lit part is cream (the site's --cream), the unlit edge a thin ring in the site's grey (--muted).
At new moon it is only the ring. It is decoration: aria-hidden, no label, no title, no words.
"""

import datetime as dt
import math
from typing import NamedTuple

J2000 = dt.datetime(2000, 1, 1, 12, tzinfo=dt.timezone.utc)  # Julian day 2451545.0

CREAM = "#F5F0E8"  # --cream
GREY = "#566877"   # --muted
NEW_BELOW = 0.01   # under 1% lit (or over 99%), draw the ring alone (or the whole disc)
R = 46             # the moon's radius in a 100 x 100 box; room for the ring's stroke


class Phase(NamedTuple):
    fraction: float  # the share of the disc that is lit, 0 to 1
    waxing: bool     # True from new to full, False from full to new


def _degrees(a: float, b: float, c: float, t: float) -> float:
    return math.radians((a + b * t + c * t * t) % 360)


def phase(when: dt.datetime) -> Phase:
    """The moon at this moment (a datetime with a time zone; one without is taken as UTC)."""
    if not isinstance(when, dt.datetime):
        raise TypeError("phase() takes a moment in time (datetime), not a date")
    if when.tzinfo is None:
        when = when.replace(tzinfo=dt.timezone.utc)
    t = (when - J2000).total_seconds() / 86400 / 36525  # Julian centuries since J2000 (UTC for TT: ~1 minute)
    d = _degrees(297.8501921, 445267.1114034, -0.0018819, t)   # the moon's mean elongation
    m = _degrees(357.5291092, 35999.0502909, -0.0001536, t)    # the sun's mean anomaly
    mp = _degrees(134.9633964, 477198.8675055, 0.0087414, t)   # the moon's mean anomaly
    i = (180 - math.degrees(d) - 6.289 * math.sin(mp) + 2.100 * math.sin(m) - 1.274 * math.sin(2 * d - mp)
         - 0.658 * math.sin(2 * d) - 0.214 * math.sin(2 * mp) - 0.110 * math.sin(d))  # phase angle, degrees
    elongation = (180 - i) % 360  # how far the moon is east of the sun: under 180 while it waxes
    return Phase((1 + math.cos(math.radians(i))) / 2, elongation < 180)


def _n(x: float) -> str:
    return f"{x:.1f}".rstrip("0").rstrip(".")


def lit_path(p: Phase) -> str:
    """The lit part: half the disc on the lit side (the limb), then back along the terminator, an ellipse
    rx = R * |1 - 2 * fraction| wide, bulging toward the lit side for a crescent, away from it past half."""
    top, bottom = 50 - R, 50 + R
    limb = 1 if p.waxing else 0  # SVG sweep 1 runs clockwise: top, right, bottom
    gibbous = p.fraction > 0.5
    term = (0 if p.waxing else 1) if not gibbous else (1 if p.waxing else 0)
    rx = R * abs(1 - 2 * p.fraction)
    return (f"M50 {top}A{R} {R} 0 0 {limb} 50 {bottom}"
            f"A{_n(rx)} {R} 0 0 {term} 50 {top}Z")


def svg(when: dt.datetime) -> str:
    """One small inline drawing. Its size comes from the page's style (64 px; 180 px beside the box from 1260 px wide)."""
    p = phase(when)
    ring = (f'<circle class="home-moon-ring" cx="50" cy="50" r="{R}" fill="none" stroke="{GREY}" '
            f'stroke-width="1.5" vector-effect="non-scaling-stroke"/>')
    if p.fraction > 1 - NEW_BELOW:
        lit = f'<circle class="home-moon-lit" cx="50" cy="50" r="{R}" fill="{CREAM}"/>'
    elif p.fraction < NEW_BELOW:
        lit = ""
    else:
        lit = f'<path class="home-moon-lit" fill="{CREAM}" d="{lit_path(p)}"/>'
    return (f'<svg class="home-moon" viewBox="0 0 100 100" width="64" height="64" aria-hidden="true" '
            f'focusable="false">{ring}{lit}</svg>')
