"""Ticket HP-8. Tonight's moon (moonlight/moon.py): the phase by plain arithmetic, and its drawing.

EXAMPLE (each line below is a test; no network, no library), as MAIN 8 set it:
- phase(when) takes a moment in time (UTC), not a date.
- NB-17's twelve USNO values (tests/fixtures/nb17_moon_reference.csv, sha256 checked; USNO API v4.0.1,
  Kochi, local noon IST = 06:30 UTC): at each row's instant the lit share is within 5 percentage points of
  USNO's, and waxing or waning is exactly right, except within 24 hours of new or full moon, where either
  is accepted. The rows hold every kind: new, thin crescent, first quarter, gibbous, full, last quarter,
  waxing and waning.
- 5 December 2026 at 06:30 UTC: a waning crescent, 13% lit within 5 points (USNO).
- Two more checks against published values: the total lunar eclipse of 3 March 2026 (full moon 11:38 UTC,
  EarthSky) is full; the total solar eclipse of 12 August 2026 (greatest eclipse 17:46 UTC, NASA and
  Eclipsewise) is new.
- Drawn as seen from the northern half of the world: waxing is lit on the right, waning on the left.
- At new moon the drawing is only the ring. Cream, not gold; the ring is the site's grey. aria-hidden,
  no label, no title.
"""

import csv
import datetime as dt
import hashlib
import pathlib
import re

import pytest

from moonlight import moon



UTC = dt.timezone.utc
NB17 = pathlib.Path(__file__).resolve().parent / "fixtures" / "nb17_moon_reference.csv"
NB17_SHA256 = "959991e3eac7d02dc904d5b49bdf595358c6983a0ae6b33584901d177171d621"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def at(text: str) -> dt.datetime:
    return dt.datetime.fromisoformat(text).replace(tzinfo=UTC)


def _nb17():
    with NB17.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_phase_takes_a_moment_not_a_date():
    with pytest.raises(TypeError):
        moon.phase(dt.date(2026, 12, 5))
    assert moon.phase(at("2026-12-05T06:30")) == moon.phase(dt.datetime(2026, 12, 5, 12, 0, tzinfo=IST))


def test_5_december_2026_at_0630_utc_is_a_waning_crescent_13_percent_lit():
    p = moon.phase(at("2026-12-05T06:30"))
    assert not p.waxing
    assert abs(p.fraction - 0.13) <= 0.05


def test_nb17_is_the_file_product_checked():
    assert hashlib.sha256(NB17.read_bytes()).hexdigest() == NB17_SHA256
    assert len(_nb17()) == 12


@pytest.mark.parametrize("row", _nb17(), ids=lambda r: r["date"] + " " + r["phase_name"])
def test_nb17_usno_values(row):
    noon_ist = dt.datetime.combine(dt.date.fromisoformat(row["date"]), dt.time(12), IST)
    p = moon.phase(noon_ist)
    assert abs(p.fraction - float(row["illuminated_fraction"])) <= 0.05, (row["date"], p)
    name = row["phase_name"].replace("Third Quarter", "Last Quarter")  # USNO uses both names
    if name not in ("New Moon", "Full Moon"):  # within 24 hours of new or full, either is accepted
        assert p.waxing is (row["waxing_waning"] == "waxing"), (row["date"], p)
    if "Crescent" in name:
        assert p.fraction < 0.5
    if "Gibbous" in name:
        assert p.fraction > 0.5


def test_nb17_holds_every_kind_of_moon():
    names = {r["phase_name"].replace("Third Quarter", "Last Quarter") for r in _nb17()}
    assert names == {"New Moon", "Waxing Crescent", "First Quarter", "Waxing Gibbous", "Full Moon",
                     "Waning Gibbous", "Last Quarter", "Waning Crescent"}


def test_3_march_2026_total_lunar_eclipse_is_full():
    assert moon.phase(at("2026-03-03T11:38")).fraction >= 0.99


def test_12_august_2026_total_solar_eclipse_is_new():
    assert moon.phase(at("2026-08-12T17:46")).fraction <= 0.01


def test_a_few_hours_move_it_a_little():
    a, b = moon.phase(at("2026-12-05T00:30")), moon.phase(at("2026-12-05T06:30"))
    assert a.fraction > b.fraction and a.fraction - b.fraction < 0.05  # waning


# ------------------------------------------------------------------ the drawing

# NB-17's instants (noon IST)
WANING_CRESCENT, WAXING_CRESCENT = at("2026-12-05T06:30"), at("2026-04-20T06:30")
WAXING_GIBBOUS, WANING_GIBBOUS = at("2026-06-26T06:30"), at("2026-07-04T06:30")
NEW, FULL = at("2026-03-19T06:30"), at("2026-08-28T06:30")


def _lit(svg):
    m = re.search(r'<path class="home-moon-lit" [^>]*d="([^"]+)"', svg)
    return m.group(1) if m else None


def _arcs(d):
    """M x y A r r 0 0 s x y A rx r 0 0 s x y Z -> [(rx, sweep, end_x), ...]"""
    return [(float(a), int(s), float(x)) for a, s, x in
            re.findall(r"A([\d.]+) [\d.]+ 0 0 ([01]) ([\d.]+) [\d.]+", d)]


def test_the_drawing_is_hidden_from_screen_readers_with_no_words():
    svg = moon.svg(WANING_CRESCENT)
    assert svg.startswith("<svg ") and 'aria-hidden="true"' in svg
    assert "<title" not in svg and "aria-label" not in svg and "<text" not in svg
    assert 'focusable="false"' in svg


def test_cream_not_gold_and_the_ring_is_the_sites_grey():
    svg = moon.svg(WANING_CRESCENT)
    assert 'fill="#F5F0E8"' in svg        # the site's --cream
    assert 'stroke="#566877"' in svg      # the site's --muted grey
    assert "#E9B45B" not in svg.upper()   # never the gold


def test_at_new_moon_it_is_only_the_ring():
    svg = moon.svg(NEW)
    assert '<circle class="home-moon-ring"' in svg
    assert _lit(svg) is None and "home-moon-lit" not in svg


def test_at_full_moon_the_disc_is_lit():
    svg = moon.svg(FULL)
    assert re.search(r'<circle class="home-moon-lit" cx="50" cy="50" r="46"', svg)


def test_a_waning_crescent_is_lit_on_the_left_bulging_left():
    # Limb from the top down the left side (sweep 0), terminator back up bulging LEFT (sweep 1), narrow.
    (limb_r, limb_s, _), (term_rx, term_s, _) = _arcs(_lit(moon.svg(WANING_CRESCENT)))
    p = moon.phase(WANING_CRESCENT)
    assert limb_r == 46 and limb_s == 0
    assert term_s == 1 and abs(term_rx - 46 * (1 - 2 * p.fraction)) < 0.1


def test_a_waxing_crescent_is_lit_on_the_right_bulging_right():
    (limb_r, limb_s, _), (term_rx, term_s, _) = _arcs(_lit(moon.svg(WAXING_CRESCENT)))
    assert limb_s == 1 and term_s == 0 and term_rx > 30


def test_a_waxing_gibbous_is_lit_on_the_right_with_the_terminator_on_the_left():
    (_, limb_s, _), (term_rx, term_s, _) = _arcs(_lit(moon.svg(WAXING_GIBBOUS)))
    assert limb_s == 1 and term_s == 1


def test_a_waning_gibbous_is_lit_on_the_left_with_the_terminator_on_the_right():
    (_, limb_s, _), (term_rx, term_s, _) = _arcs(_lit(moon.svg(WANING_GIBBOUS)))
    assert limb_s == 0 and term_s == 0


@pytest.mark.parametrize("day", [at(f"2026-12-{d:02d}T06:30") for d in range(1, 32)])
def test_the_lit_area_matches_the_fraction(day):
    """Half the disc plus or minus half the terminator ellipse: area / disc = fraction."""
    import math
    p = moon.phase(day)
    svg = moon.svg(day)
    d = _lit(svg)
    if d is None:
        assert p.fraction < moon.NEW_BELOW or p.fraction > 1 - moon.NEW_BELOW
        return
    (r, _, _), (rx, term_s, _) = _arcs(d)
    gibbous = (term_s == 1) == p.waxing
    lit = (math.pi * r * r / 2 + (1 if gibbous else -1) * math.pi * rx * r / 2) / (math.pi * r * r)
    assert abs(lit - p.fraction) < 0.005, (day, lit, p.fraction)


def test_it_is_small():
    assert len(moon.svg(WANING_CRESCENT).encode()) < 600
