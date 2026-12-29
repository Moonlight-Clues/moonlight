"""Ticket INV1 (20 Dec 2026). The /investors gate and the page behind its password.

OFF unless INVESTORS_PAGE_ENABLED is 1, true, on or yes. Off: /investors, its two PDFs and /investors-gate/ answer
the plain 404, the home page carries no link to them, and every other page is byte for byte as before.

The repo is public, so this file holds only the gate (public words, signed by Shreshth on 2026-12-20) and the page's
layout. Nothing behind the password is in the repo or the image. It is read at run time:

- INVESTORS_PRIVATE_DIR (default /investors-private): a read-only mount of the private bucket. It holds page.json (the
  page's words), deck.pdf and study.pdf.
- INVESTORS_PASSWORD_HASH: the shared password's scrypt hash, "scrypt$N$r$p$<salt b64>$<hash b64>"
  (scripts/investors_hash.py prints one; it never takes the password as an argument). Changing the password is a new
  value of this one setting. The password itself is never printed, logged or saved here.
- INVESTORS_SESSION_SECRET: the key that signs the session cookie.
- INVESTORS_BOOKING_URL: the booking link. Without it (or if it is not https), the booking buttons are left out.

A correct password sets a signed, HttpOnly, Secure, SameSite=Lax cookie for /investors. The cookie carries its own end
and a fingerprint of the password hash, so a new password signs everyone out. Wrong attempts are limited per address
and overall, before any hashing. Every answer here is no-store and noindex, and in no sitemap. No analytics, no
tracking and no third-party script: the 3D library and the stills come from Moonlight itself. The gate's hero paints
its still first; after the page is ready, the visitor's browser asks AlphaFold DB for ERBB2's model and the protein
page's own 3D code draws it, as "Show on the shape" does (the gate's connect-src allows that one host; the page
behind the password does not). Only the film, on a tap, plays from Moonlight's public bucket. Nothing here logs who opens the page; the limiter keeps an
address in memory for 15 minutes and nothing else.

From 00:00 IST on 7 February 2027 the page shows its closed state by itself: no round, no terms, no buttons, no small
print, and the deck is no longer served.
"""

import base64
import datetime
import hashlib
import hmac
import html
import json
import os
import pathlib
import re
import threading
import time
from typing import Optional

from moonlight import shape3d

SETTING = "INVESTORS_PAGE_ENABLED"
PATH = "/investors"
GATE_ROUTE = "/investors-gate/"
HASH_SETTING = "INVESTORS_PASSWORD_HASH"
SECRET_SETTING = "INVESTORS_SESSION_SECRET"
BOOKING_SETTING = "INVESTORS_BOOKING_URL"
PRIVATE_DIR_SETTING = "INVESTORS_PRIVATE_DIR"
DEFAULT_PRIVATE_DIR = "/investors-private"

HERE = pathlib.Path(__file__).resolve().parent
GATE_DIR = HERE / "investors_gate"
_film_pin = json.loads((HERE / "investors_film_pin.json").read_text(encoding="utf-8"))

# 00:00 IST on 7 February 2027 is 18:30 UTC on 6 February.
CLOSES_AT = datetime.datetime(2027, 2, 6, 18, 30, tzinfo=datetime.timezone.utc)

COOKIE_NAME = "__Secure-moonlight-investors"
SESSION_SECONDS = 60 * 60  # ticket INV3: the signed value ends one hour after sign-in
NO_STORE = "no-store"
robots_header = "noindex, nofollow"

# Wrong attempts: at most 5 from one address in 15 minutes, and at most 60 in all in 15 minutes.
WINDOW_SECONDS = 15 * 60
PER_ADDRESS = 5
OVERALL = 60
MIN_SCRYPT_N = 16384
MAX_FORM_BYTES = 4096

# ---- the gate's words (public, signed by Shreshth 2026-12-20; every one is in words.json) ---------------------

GATE_NAME = "Moonlight"
GATE_COVER = "New uses for existing medicines, found at speed in the world\u2019s medical data."
DOOR_TITLE = "For investors"
DOOR_LABEL = "Enter your password."
DOOR_ASK = "To ask for one, write to {email}."
DOOR_BUTTON = "Enter"
# The link preview: what a shared /investors link shows in a chat or a post. On the gate only, never behind it.
PREVIEW_TITLE = "Moonlight \u00b7 For investors"
PREVIEW_DESCRIPTION = ("What is known about a medicine is scattered, and the sources disagree. "
                       "Join us in building the open record that sorts it out.")
CONTACT = "hello@moonlightclues.com"
PROTEIN_LABEL = "The protein"
PROTEIN_LINE = ("ERBB2 (HER2), a receptor tyrosine kinase. Turn it. "
                "Gold marks Asp845, the catalytic residue of its kinase domain.")
# Ticket INV2 (MAIN 16 decision, signed by Shreshth 2026-12-20): the line under Reduce Motion only, where the picture
# does not turn. The live view keeps PROTEIN_LINE.
PROTEIN_LINE_STILL = ("ERBB2 (HER2), a receptor tyrosine kinase. "
                      "Gold marks Asp845, the catalytic residue of its kinase domain.")
PROTEIN_CREDIT = ("Shape from AlphaFold DB, EMBL-EBI. CC BY 4.0. Picture drawn by Moonlight. "
                  "Active site from UniProt.")
PROTEIN_ALT = ("Moonlight\u2019s 3D view of the protein ERBB2 in the night view: dark blue ribbons with one amino acid "
               "shown as gold spheres.")
CATALOG_LABEL = "The catalog"
CATALOG_LINE = "Our dataset is listed in the U.S. National Library of Medicine's Dataset Catalog."
CATALOG_URL = "https://datasetcatalog.nlm.nih.gov/dataset?q=0003538636"
# Ticket FTR3 (words signed by Shreshth 2026-12-23): both papers, by their DOIs.
RESEARCH_LABEL = "Research"
RESEARCH_CHECKED = "We checked 4,631 of Moonlight\u2019s \u201cApproved\u201d cards against official medicine labels."
RESEARCH_CHECKED_URL = "https://doi.org/10.5281/zenodo.24549100"
# Ticket ENG1 (signed by Shreshth, 25 Dec 2026): the Engineering section on the public gate, after The readers.
ENGINEERING_LABEL = "Engineering"
ENGINEERING_TESTS = "12,100 automated tests pass before any change is merged."
ENGINEERING_RUST = ("Moonlight is being rewritten in Rust. Each Rust answer is checked against the old one, "
                    "letter for letter, before it is accepted.")
ENGINEERING_OT = "Our tech lead\u2019s reports to Open Targets led to a fix in its 26.12 release."
ENGINEERING_OT_URL = "https://community.opentargets.org/t/2106/6"
RECORD_LABEL = "The record"
# Ticket POLISH1: the numbers are never typed here. They are api.page_counts()'s, the ones moonlight_get_status answers.
RECORD_BIG = "{pages} pages:"
RECORD_REST = "{diseases} diseases \u00b7 {medicines} medicines \u00b7 {proteins} proteins."
# Ticket INV5 (words signed by Shreshth, 26 Dec 2026): the Direction section on the public gate, after The record.
# Ticket INV6 (words signed by Shreshth, 28 Dec 2026): the match figure goes; the Direction Map's size takes its place.
DIRECTION_LABEL = "Direction"
DIRECTION_LEAD = ("Some diseases come from a protein doing too much, others from too little. A medicine that pushes the "
                  "wrong way can make things worse.")
DIRECTION_BIG = "28,998"
DIRECTION_REST = "pairs of gene and disease in the Moonlight Direction Map. 11,861 carry a direction."
# Ticket INV6: the Leads diagram, straight after Direction.
LEADS_LABEL = "Rapid prototyping for new therapies"
LEADS_STEPS = (
    ("Genes", "Which genes are involved?"),
    ("Direction", "Impact on protein (up or down)"),
    ("Medicines", "Which ones push that way?"),
    ("Trials", "Has it been tried in people?"),
    ("Worth testing?", "What we are building."),
)
LEADS_SMALL = "Moonlight answers the first four today."
STILLS = (
    {"name": "cystic fibrosis", "href": "/disease/cystic-fibrosis", "file": "still-cystic-fibrosis.webp",
     "alt": "The top of Moonlight\u2019s cystic fibrosis page on a phone, in the night view."},
    {"name": "ivacaftor", "href": "/medicine/ivacaftor", "file": "still-ivacaftor.webp",
     "alt": "The top of Moonlight\u2019s ivacaftor page on a phone, in the night view."},
    {"name": "ERBB2", "href": "/protein/erbb2", "file": "still-erbb2.webp",
     "alt": "The top of Moonlight\u2019s ERBB2 page on a phone, in the night view."},
)
READERS_LABEL = "The readers"
READERS_BIG = "1,187,793"
READERS_REST = "times in 30 days, someone outside our team asked Moonlight for a page or for data."
READERS_SMALL = "Counted to 18 December 2026. That includes people and automated programs."
FILM_LABEL = "The film"
FILM_TITLE = "Moonlight for scientists."
FILM_ALT = "A frame from the film: a crescent moon drawn over a human protein in dark blue ribbons."
FOOT_LINK = "Enter your password"
FOOT_LINE = "By invitation only."
HIDDEN_CLOSE = "Close"
HIDDEN_PAUSE = "Pause"
# Ticket INV2 (MAIN 16, 20 Dec 2026): the one new word, a quiet way back to the site, top right on the gate and the page.
BACK_LINK = "\u2190 Back to Moonlight"
HOME = "/"

# The protein in the hero: ERBB2 (UniProt P04626), its active site at amino acid 845 (UniProt).
ACC = "P04626"
SITE_RESIDUE = 845

# Keys page.json must hold (the private words). Lists are lists; everything else is a string.
PAGE_KEYS = ("top_open", "top_closed", "name", "cover", "today_heading", "today_live", "today_counts",
             "today_checked", "today_accuracy", "study_link", "who_heading", "who", "pays_heading",
             "pays_intro_amount", "pays_intro_rest", "pays", "round_heading", "round", "book_button", "book_under",
             "deck_button", "deck_under", "readers_data", "small_print", "closed_line", "contact_name",
             "contact_email", "deck_file", "deck_download_name", "study_file", "study_download_name")
# today_direction (ticket INV5) is optional and so not here: page_html draws it when page.json holds it.
# lead_heading and lead (ticket INV6) are optional too: both must be present for the worked-lead section to show.
PAGE_LISTS = ("pays", "round", "small_print")


def enabled_value(value) -> bool:
    return str(value or "").strip().lower() in ("1", "true", "on", "yes")


def enabled() -> bool:
    return enabled_value(os.environ.get(SETTING))


def now() -> datetime.datetime:
    """The clock the closed state reads. Tests pin it."""
    return datetime.datetime.now(datetime.timezone.utc)


def is_closed(at: Optional[datetime.datetime] = None) -> bool:
    return (at or now()) >= CLOSES_AT


# ---- the password ----------------------------------------------------------------------------------------------

def make_hash(password: str, salt: Optional[bytes] = None, n: int = MIN_SCRYPT_N, r: int = 8, p: int = 1) -> str:
    """The stored form of a password. Used by scripts/investors_hash.py and the tests."""
    salt = salt if salt is not None else os.urandom(16)
    key = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=32)
    return "scrypt${}${}${}${}${}".format(n, r, p, base64.b64encode(salt).decode("ascii"),
                                          base64.b64encode(key).decode("ascii"))


def _parse_hash(stored: str):
    parts = (stored or "").strip().split("$")
    if len(parts) != 6 or parts[0] != "scrypt":
        return None
    try:
        n, r, p = int(parts[1]), int(parts[2]), int(parts[3])
        salt = base64.b64decode(parts[4], validate=True)
        key = base64.b64decode(parts[5], validate=True)
    except (ValueError, TypeError):
        return None
    if n < MIN_SCRYPT_N or n & (n - 1) or not (1 <= r <= 32) or not (1 <= p <= 16) or len(salt) < 16 or len(key) < 32:
        return None
    return n, r, p, salt, key


def stored_hash() -> str:
    return os.environ.get(HASH_SETTING, "").strip()


def check_password(password: str, stored: Optional[str] = None) -> bool:
    """True only for the password whose scrypt hash is stored. Never raises; never logs."""
    parsed = _parse_hash(stored if stored is not None else stored_hash())
    if parsed is None or not isinstance(password, str) or not password or len(password) > 512:
        return False
    n, r, p, salt, key = parsed
    try:
        got = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=len(key),
                             maxmem=256 * 1024 * 1024)
    except (ValueError, MemoryError):
        return False
    return hmac.compare_digest(got, key)


# ---- the session -----------------------------------------------------------------------------------------------

def _secret() -> bytes:
    return os.environ.get(SECRET_SETTING, "").encode("utf-8")


def _fingerprint(stored: str) -> str:
    return hashlib.sha256(stored.encode("utf-8")).hexdigest()[:16]


def _sign(ends: int, stored: str) -> str:
    message = "v1|{}|{}".format(ends, _fingerprint(stored)).encode("ascii")
    return hmac.new(_secret(), message, hashlib.sha256).hexdigest()


def new_session(at: Optional[float] = None) -> Optional[str]:
    """A cookie value, or None when no secret or no password hash is set."""
    stored = stored_hash()
    if len(_secret()) < 32 or _parse_hash(stored) is None:
        return None
    ends = int((at if at is not None else time.time()) + SESSION_SECONDS)
    return "v1.{}.{}".format(ends, _sign(ends, stored))


def session_ok(value: Optional[str], at: Optional[float] = None) -> bool:
    stored = stored_hash()
    if not value or len(_secret()) < 32 or _parse_hash(stored) is None:
        return False
    m = re.fullmatch(r"v1\.([0-9]{9,12})\.([0-9a-f]{64})", value)
    if not m:
        return False
    ends = int(m.group(1))
    if ends <= (at if at is not None else time.time()):
        return False
    return hmac.compare_digest(m.group(2), _sign(ends, stored))


def cookie_header(value: str) -> str:
    """Ticket INV3: a session cookie, with no Max-Age or Expires, so the sign-in also ends when the browser closes."""
    return "{}={}; Path={}; HttpOnly; Secure; SameSite=Lax".format(COOKIE_NAME, value, PATH)


# ---- wrong attempts --------------------------------------------------------------------------------------------

class Limiter:
    """Wrong attempts in the last 15 minutes, per address and in all. In memory only, never written anywhere."""

    def __init__(self, per_address: int = PER_ADDRESS, overall: int = OVERALL, window: int = WINDOW_SECONDS):
        self.per_address, self.overall, self.window = per_address, overall, window
        self._lock = threading.Lock()
        self._by_address = {}
        self._all = []

    def _prune(self, at: float):
        cut = at - self.window
        self._all = [t for t in self._all if t > cut]
        for key in list(self._by_address):
            kept = [t for t in self._by_address[key] if t > cut]
            if kept:
                self._by_address[key] = kept
            else:
                del self._by_address[key]

    def blocked(self, address: str, at: Optional[float] = None) -> bool:
        at = at if at is not None else time.monotonic()
        with self._lock:
            self._prune(at)
            return len(self._all) >= self.overall or len(self._by_address.get(address, ())) >= self.per_address

    def wrong(self, address: str, at: Optional[float] = None):
        at = at if at is not None else time.monotonic()
        with self._lock:
            self._all.append(at)
            self._by_address.setdefault(address, []).append(at)

    def clear(self):
        with self._lock:
            self._by_address.clear()
            self._all = []


LIMITER = Limiter()


# ---- the private files -----------------------------------------------------------------------------------------

def private_dir() -> pathlib.Path:
    return pathlib.Path(os.environ.get(PRIVATE_DIR_SETTING, "").strip() or DEFAULT_PRIVATE_DIR)


_page_cache = {"at": 0.0, "dir": None, "words": None}
_PAGE_CACHE_SECONDS = 300


def page_words() -> Optional[dict]:
    """page.json from the private folder, checked; None when it is missing or not in shape. Kept 5 minutes."""
    folder = private_dir()
    at = time.monotonic()
    if _page_cache["dir"] == str(folder) and _page_cache["words"] is not None and at - _page_cache["at"] < _PAGE_CACHE_SECONDS:
        return _page_cache["words"]
    try:
        words = json.loads((folder / "page.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(words, dict):
        return None
    for key in PAGE_KEYS:
        value = words.get(key)
        if key in PAGE_LISTS:
            if not isinstance(value, list) or not all(isinstance(x, str) and x for x in value):
                return None
        elif not isinstance(value, str) or not value:
            return None
    _page_cache.update(at=at, dir=str(folder), words=words)
    return words


def private_file(words: dict, which: str) -> Optional[pathlib.Path]:
    """deck or study: the PDF's path in the private folder, if it is there. Only the two names page.json gives."""
    name = words.get(which + "_file", "")
    if not re.fullmatch(r"[a-z0-9_-]+\.pdf", name):
        return None
    path = private_dir() / name
    return path if path.is_file() else None


def booking_url() -> Optional[str]:
    url = os.environ.get(BOOKING_SETTING, "").strip()
    if not re.fullmatch(r"https://[A-Za-z0-9.-]+(/[^\s\"'<>]*)?", url):
        return None
    return url


def clear_cache():
    _page_cache.update(at=0.0, dir=None, words=None)


# ---- the protein: the approved stills, then the protein page's own live view -------------------------------------

# The stills (Design Desk 2, approved): the close ribbon view of ERBB2 with the active site at 845 as gold spheres.
# The phone one below 900 px wide, the desktop one above.
HERO_PHONE = "hero-phone.webp"      # 780 x 1040
HERO_DESKTOP = "hero-desktop.webp"  # 1442 x 721
HERO_WIDE = 900
GOLD = "#F5B942"
HERO_BG = "#1B2A45"

# The live view loads ERBB2's model from AlphaFold DB in the visitor's browser, as the protein page does, and only
# after the page is ready. The gate allows that one host in connect-src; the page behind the password does not.
MODEL_HOST = "https://alphafold.ebi.ac.uk"


def model_base() -> str:
    return shape3d.model_base(ACC)


# Ticket INV2: the size of the gold cluster in each still, in the still's own pixels (its widest side, measured from
# the files), keyed by the still's width. The live view zooms its gold to the same size on screen, so the hand-over
# from the still is hard to notice.
HERO_GOLD = {1442: 304, 780: 325}
# The live view's own colours, matched to the approved stills: night ground, slate ribbons, gold spheres. The gate
# sets these itself after the protein page's paint(); the protein page's colours are not changed.
LIVE_RIBBON = "#5A6884"
LIVE_GOLD = "#F0B44E"
# Ticket INV4: the live view's ribbon quality (3Dmol.js's cartoonQuality, its own default 10): the cheapest that still
# matches the still at the hero's zoom (compared side by side, 20 Dec 2026).
LIVE_QUALITY = 6


def _data_uri(file_name: str) -> str:
    body = (GATE_DIR / file_name).read_bytes()
    return "data:image/webp;base64," + base64.b64encode(body).decode("ascii")


def hero_picture() -> str:
    """The still: a <picture> with the desktop file above HERO_WIDE and the phone file below. Ticket INV2: both stills
    are in the page itself (data: addresses, as the CSP allows), so the still paints with the page's first frame and
    the hero is never empty while a file loads."""
    return ('<picture class="still"><source media="(min-width: {}px), (orientation: landscape)" srcset="{}" '
            'width="1442" height="721">'
            '<img src="{}" alt="{}" width="780" height="1040" fetchpriority="high" decoding="sync"></picture>').format(
                HERO_WIDE, _data_uri(HERO_DESKTOP), _data_uri(HERO_PHONE), _e(PROTEIN_ALT))


# ---- the gate's own files --------------------------------------------------------------------------------------

VIEW_JS_FILE = GATE_DIR / "view.js"


def _shared_parts() -> str:
    """The protein page's own view code (shape3d/view.js), the parts that load and draw the model, as they are: from
    its first line of code to its dialog (build), its fit and its gold view (paint, with the /*+gold*/ marks taken
    out, as shape3d.view_js(gold=True) does), and from its keys to its own entry point. So the gate loads, reads and
    draws ERBB2 exactly as "Show on the shape" does on the protein page."""
    text = shape3d.VIEW_TEMPLATE.read_text(encoding="utf-8")
    start = text.index('"use strict";\n') + len('"use strict";\n')
    first = text[start:text.index("function build(symbol){")]
    gold = shape3d._GOLD_MARK.sub("", text[text.index("function fit(v,sel,share){"):text.index("function keys(v){")])
    second = text[text.index("function keys(v){"):text.index("window.Moonlight3D=")]
    return first + gold + second


def view_js() -> str:
    """The gate's script: investors_gate/view.js with the protein page's own 3D code put in where it says SHARED."""
    text = VIEW_JS_FILE.read_text(encoding="utf-8")
    assert text.count("/*__SHARED__*/") == 1
    text = text.replace("/*__SHARED__*/", _shared_parts(), 1)
    for name, value in (("__WORDS__", {}), ("__LIB__", GATE_ROUTE + shape3d.LIBRARY_FILE.name),
                        ("__BANDS__", [{"key": b["key"], "above": b["above"], "colour": b["colour"]}
                                       for b in shape3d.BANDS]),
                        ("__CSS__", ""), ("__QUALITY__", LIVE_QUALITY)):
        assert text.count(name) == 1, name
        text = text.replace(name, shape3d._js_value(value))
    return text


_media_types = {".webp": "image/webp", ".png": "image/png", ".js": "text/javascript; charset=utf-8"}


def _hashed(name: str, body: bytes) -> str:
    stem, dot, ext = name.rpartition(".")
    return "{}-{}.{}".format(stem, hashlib.sha256(body).hexdigest()[:12], ext)


def _assets() -> dict:
    """{served name: (file name, media type, bytes)}. The pictures and view.js go by hashed names; the library by its own
    pinned, versioned name."""
    found = {}
    for path in sorted(list(GATE_DIR.glob("*.webp")) + list(GATE_DIR.glob("*.png"))):
        body = path.read_bytes()
        found[_hashed(path.name, body)] = (path.name, _media_types[path.suffix], body)
    view = view_js().encode("utf-8")
    found[_hashed("view.js", view)] = ("view.js", _media_types[".js"], view)
    found[shape3d.LIBRARY_FILE.name] = (shape3d.LIBRARY_FILE.name, _media_types[".js"],
                                        shape3d.LIBRARY_FILE.read_bytes())
    return found


_found_assets = _assets()
_by_file = {file_name: name for name, (file_name, _, _) in _found_assets.items()}


def asset_url(file_name: str) -> str:
    return GATE_ROUTE + _by_file[file_name]


def asset(name: str):
    """(bytes, media type) for one of the gate's own files, or None. Only these names."""
    found = _found_assets.get(name)
    if found is None:
        return None
    _, media, body = found
    return body, media


def film_urls() -> dict:
    base = "https://storage.googleapis.com/{}/".format(_film_pin["bucket"])
    return {k: base + v["path"] for k, v in _film_pin["files"].items()}


# ---- the HTML --------------------------------------------------------------------------------------------------

_e = html.escape

FONT_FACE = ('@font-face{font-family:"Space Grotesk";font-style:normal;font-weight:300 700;font-display:swap;'
             'src:url(/fonts/space-grotesk-latin-wght-normal.woff2) format("woff2")}')

_csp = ("default-src 'self'; img-src 'self' data:; media-src https://storage.googleapis.com; "
       "style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; "
       "font-src 'self'; form-action 'self'; base-uri 'none'; object-src 'none'")
# The gate alone may ask AlphaFold DB for ERBB2's model (the live view, after the page is ready).
_gate_csp = _csp.replace("connect-src 'self';", "connect-src 'self' {};".format(MODEL_HOST))


SITE = "https://moonlightclues.com"
PREVIEW_URL = SITE + PATH
PREVIEW_IMAGE_FILE = "preview.png"  # 1200 x 630, drawn by scripts/investors_preview.py from the gate's own hero


def preview_tags() -> str:
    """The link-preview tags, for the gate alone. Only the gate's public words and picture."""
    image = SITE + asset_url(PREVIEW_IMAGE_FILE)
    rows = [("name", "description", PREVIEW_DESCRIPTION),
            ("property", "og:type", "website"),
            ("property", "og:site_name", GATE_NAME),
            ("property", "og:url", PREVIEW_URL),
            ("property", "og:title", PREVIEW_TITLE),
            ("property", "og:description", PREVIEW_DESCRIPTION),
            ("property", "og:image", image),
            ("property", "og:image:width", "1200"),
            ("property", "og:image:height", "630"),
            ("name", "twitter:card", "summary_large_image"),
            ("name", "twitter:title", PREVIEW_TITLE),
            ("name", "twitter:description", PREVIEW_DESCRIPTION),
            ("name", "twitter:image", image)]
    return "".join('<meta {}="{}" content="{}">\n'.format(a, k, _e(v)) for a, k, v in rows)


def _head(title: str, csp: str = _csp) -> str:
    return ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            '<meta name="robots" content="noindex, nofollow">\n'
            '<meta name="referrer" content="same-origin">\n'
            '<meta http-equiv="Content-Security-Policy" content="{}">\n'
            '<meta name="color-scheme" content="dark light">\n'
            '<title>{}</title>\n').format(csp, _e(title))


GATE_STYLE = """
:root{--night:#0A1628;--hero:#1B2A45;--paper:#1B2A45;--gold:#F5B942;--gold-hi:#FFD27A;--cream:#F5F0E8;--text:#FFFDF8;--muted:#C9D4E5;
--rule:#2A3B5C;--door:212px;--sans:Inter,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
--head:"Space Grotesk",Inter,"Segoe UI",Roboto,Arial,sans-serif}
*{box-sizing:border-box}
html{background:var(--night)}
body{margin:0;background:var(--night);color:var(--text);font-family:var(--sans);-webkit-text-size-adjust:100%}
a{color:var(--gold)}a:hover{color:var(--gold-hi)}
.sr{position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
.band{height:64px;padding:0 20px 0 24px;display:flex;align-items:center;background:var(--night);position:relative;z-index:2}
.band-in{width:100%;display:flex;align-items:center;justify-content:space-between;gap:12px}
.mark{margin:0;font-family:var(--head);font-size:28px;font-weight:700;letter-spacing:-.5px;line-height:1}
.mark a{display:inline-flex;align-items:flex-end;gap:4px;min-height:44px;padding:8px 0;color:var(--text);text-decoration:none}
.mark a:hover{color:var(--text)}
.mark i{width:6px;height:6px;border-radius:50%;background:var(--gold);margin-bottom:4px;flex:none}
.back{display:inline-flex;align-items:center;min-height:44px;font-size:14px;line-height:1.2;color:var(--muted);
text-decoration:none;white-space:nowrap;flex:none}
.back:hover{color:var(--text);text-decoration:underline;text-underline-offset:3px}
.mark a:focus-visible,.back:focus-visible{outline:3px solid var(--cream);outline-offset:2px}
.hero{position:relative;overflow:hidden;background:var(--hero);height:calc(100vh - 64px - var(--door));
height:calc(100svh - 64px - var(--door));min-height:220px}
.art{position:absolute;inset:0;background:var(--hero)}
.still{position:absolute;inset:0;display:block;transition:opacity .8s ease}
.still img{display:block;width:100%;height:100%;object-fit:cover}
.live{position:absolute;inset:0;opacity:0;background:var(--hero)}
.live .s3d-stage{position:absolute;inset:0;touch-action:pan-y pinch-zoom}.live .s3d-gold{display:none}
.handed .still{opacity:0;pointer-events:none}.handed .live{opacity:1}.hero.failed .still{transition:none}

.cap{position:absolute;left:12px;bottom:12px;z-index:2;width:min(300px,calc(100% - 24px));margin:0;padding:10px 12px 11px;
display:flex;flex-direction:column;gap:4px;background:rgba(10,22,40,.74);border-radius:8px;pointer-events:none}
.cap .label{font-size:12px;letter-spacing:1.3px}
.cap-line{margin:0;font-size:14px;line-height:1.38;color:var(--text)}
.cap-still{display:none}
@media (prefers-reduced-motion:reduce){.cap-live{display:none}.cap-still{display:inline}}
.door{padding:18px 20px;display:flex;flex-direction:column;gap:10px;background:var(--night);border-top:3px solid var(--gold)}
.door h2{margin:0;font-family:var(--head);font-size:26px;font-weight:700;letter-spacing:-.4px;line-height:1.15;color:var(--cream)}
.door label{font-size:15px;line-height:1.35;color:var(--cream)}
.door form{display:flex;gap:8px;margin:0}
.door input{flex:1;min-width:0;height:48px;border:2px solid var(--cream);border-radius:6px;background:var(--cream);
color:var(--night);font-size:17px;padding:0 12px;font-family:var(--sans)}
.door input:focus{outline:none;border:3px solid var(--gold)}
.door input[aria-invalid=true]{border:3px solid var(--gold)}
.door button{height:48px;padding:0 18px;border:0;border-radius:6px;background:var(--gold);color:var(--night);
font-family:var(--head);font-size:16px;font-weight:700;cursor:pointer;flex:none}
.door button:hover{background:var(--gold-hi)}
.door button:focus-visible,.door a:focus-visible{outline:3px solid var(--cream);outline-offset:2px}
.door p{margin:0;font-size:14px;line-height:1.4;color:var(--muted)}
.door p a{font-weight:600;padding:6px 0 26px}
.label{margin:0;font-family:var(--head);font-size:14px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:var(--gold)}
.credit{margin:0;padding:16px 24px 0;border-top:1px solid var(--rule);font-size:13px;line-height:1.4;color:var(--muted)}
.cover{padding:24px 24px 36px}
.cover>p{margin:0;font-family:var(--head);font-size:24px;font-weight:500;line-height:1.25;letter-spacing:-.3px;color:var(--text)}
.stack{display:flex;flex-direction:column;gap:14px}
.small{margin:0;font-size:13px;line-height:1.4;color:var(--muted)}
.rows{padding:0 24px 40px;display:flex;flex-direction:column}
.cell{padding:36px 0;border-top:1px solid var(--rule)}
.cell.follow{border-top:0;padding-top:0;margin-top:-8px}
.big{margin:0;font-family:var(--head);font-weight:700;color:var(--text);line-height:1.05}
.big b{font-size:52px;letter-spacing:-1.5px}.big span{font-size:19px;font-weight:500;line-height:1.5}
.readers b{font-size:44px;letter-spacing:-1px}.readers span{font-family:var(--sans);font-weight:400;font-size:17px;line-height:1.4}
/* INV5: Direction. Its lines use the Engineering lines' type; INV6: the map size uses the Record's big-number style.
   On a desktop, two halves of one row. */
.c-direction .stack+.stack{margin-top:22px}
/* INV6: Leads. Five stacked boxes, a small down arrow between each; the last box is gold outline, no fill. */
.leads{display:flex;flex-direction:column;align-items:stretch;gap:0;max-width:420px}
.lead-box{background:var(--paper);border:1px solid var(--rule);border-radius:8px;padding:14px 16px}
.lead-box b{display:block;font-family:var(--head);font-size:18px;font-weight:700;line-height:1.25;color:var(--text)}
.lead-box span{display:block;margin-top:4px;font-size:15px;line-height:1.35;color:var(--muted)}
.lead-box.last{background:transparent;border:2px solid var(--gold)}
.lead-box.last b{color:var(--gold)}
.lead-arrow{align-self:center;width:0;height:0;margin:6px 0;border-left:6px solid transparent;
border-right:6px solid transparent;border-top:8px solid var(--muted)}
.stills{display:flex;gap:10px}
.stills a{flex:1;min-width:0;text-decoration:none;display:flex;flex-direction:column;gap:8px}
.stills .frame{width:100%;aspect-ratio:39/50;background:#101f31;border:1px solid var(--muted);overflow:hidden}
.stills img{width:100%;height:auto;display:block}
.stills span{font-size:14px;font-weight:600;color:var(--text);text-decoration:underline;text-underline-offset:3px}
.catalog{font-family:var(--head);font-size:21px;font-weight:500;line-height:1.3;color:var(--text);
text-decoration:underline;text-decoration-color:var(--gold);text-underline-offset:5px}
.catalog.paper{font-size:18px}.rows .catalog{min-height:44px}
/* ENG1: the two plain Engineering lines use the Research lines' type, with no underline (they are not links). */
.eng-line{margin:0;font-family:var(--head);font-size:18px;font-weight:500;line-height:1.3;color:var(--text)}
/* FTR3: every link is 44 px tall. The email's and the foot link's height is padding on inline text, so no line moves; the
email's goes mostly down, away from the password field above it. */
.catalog:hover{color:var(--text);text-decoration-color:var(--gold-hi)}
.film-title{margin:0;font-family:var(--head);font-size:24px;font-weight:500;color:var(--text)}
.film{position:relative;width:100%;aspect-ratio:16/9;border:1px solid var(--muted);overflow:hidden;background:var(--night)}
.film.on{border:2px solid var(--gold)}
.film img,.film video{position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover;display:block}
.film video{object-fit:contain;background:#000}
.play{position:absolute;inset:0;width:100%;height:100%;border:0;padding:0;background:transparent;cursor:pointer}
.play i{position:absolute;right:12px;bottom:12px;width:64px;height:64px;border-radius:50%;background:var(--night);
border:2px solid var(--gold);display:flex;align-items:center;justify-content:center}
.play:focus-visible{outline:3px solid var(--gold);outline-offset:-3px}
.bar{position:absolute;left:0;bottom:0;width:100%;padding:0 8px 4px 2px;display:flex;align-items:center;gap:8px;background:var(--night)}
.bar button{width:44px;height:44px;background:transparent;border:0;padding:0;display:flex;align-items:center;justify-content:center;cursor:pointer}
.bar button:focus-visible{outline:2px solid var(--gold)}
.track{flex:1;height:4px;background:var(--rule);border-radius:2px}.track i{display:block;width:0;height:4px;background:var(--gold);border-radius:2px}
.foot{padding:24px 24px 32px;background:var(--night)}
.foot p{margin:0 0 4px}.foot a{font-size:14px;font-weight:600;padding:16px 0;text-decoration:underline;text-underline-offset:3px}
/* INV2: a short phone hero still keeps the caption off the gold. Upright, the hero is never shorter than 250 px + 37vw (the gold sits higher as the still widens); on its side,
the wide still is shown and the caption kept to the left of the gold. At 340 px and under, the wordmark one size down. */
@media (max-width:899px) and (orientation:portrait){.hero{min-height:calc(250px + 37vw)}}
@media (max-width:899px) and (orientation:landscape){.cap{width:min(300px,calc(50% - 100px))}}
@media (max-width:340px){.band{padding:0 16px}.mark{font-size:24px}.back{font-size:13px}}
@media (min-width:900px){
:root{--col:min(calc(100% - 64px),1016px);--edge:max(32px,calc((100% - 1016px) / 2));
--side:min(340px,calc(min(50% - 32px,508px) - 150px))}
.band{height:72px;padding:0}
.band-in,.credit,.cover,.rows,.foot-in{width:var(--col);margin-left:auto;margin-right:auto}
.mark{font-size:35px}.mark i{width:7px;height:7px;margin-bottom:5px}
.back{font-size:15px}
.top{position:relative;border-bottom:3px solid var(--gold)}
.hero{height:560px;min-height:0}
.art{left:50%;right:auto;width:min(100%,1120px);transform:translateX(-50%)}
.cap{left:var(--edge);bottom:32px;width:var(--side);padding:14px 16px 15px;gap:6px}
.cap .label{font-size:13px}.cap-line{font-size:15px;line-height:1.42}
.door{position:absolute;right:var(--edge);bottom:32px;width:var(--side);min-width:268px;padding:16px 18px;gap:8px;
border:1px solid var(--rule);border-radius:8px;z-index:3}
.door h2{font-size:22px}.door label{font-size:14px}.door p{font-size:13px}
.door input{height:44px;font-size:16px}.door button{height:44px;padding:0 16px}
.credit{padding:14px 0 0;border-top:0}
.cover{padding:40px 0 44px}
.cover>p{font-size:30px;line-height:1.25;letter-spacing:-.4px}
.label{font-size:13px}
.rows{padding:0 0 56px;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));align-items:start}
.cell,.cell.follow{padding:40px 0;margin-top:0;border-top:1px solid var(--rule);align-self:stretch}
.cell.follow{border-top:0;padding-top:0}.c-record,.c-filmhead{padding-bottom:24px}
.c-catalog,.c-readers{padding-right:40px}.c-research,.c-engineering{margin-right:40px}
.c-record,.c-stills,.c-filmhead,.c-film{padding-left:40px}
.c-catalog{grid-area:1/1}.c-research{grid-area:2/1}.c-record{grid-area:1/2}.c-stills{grid-area:2/2}
.c-direction{grid-area:3/1/4/3;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));align-items:start}
.c-direction .stack{padding-right:40px}.c-direction .stack+.stack{margin-top:0;padding:0 0 0 40px}
.c-leads{grid-area:4/1/5/3}
/* INV6 layout fix: from 900 px the five Leads boxes sit in one row across the full content width. */
.leads{flex-direction:row;align-items:stretch;max-width:none;width:100%}
.lead-box{flex:1 1 0;min-width:0}
.lead-box.last{padding:13px 15px}
.lead-arrow{align-self:center;margin:0 6px;border-top:6px solid transparent;border-bottom:6px solid transparent;border-left:8px solid var(--muted);border-right:0}
.c-readers{grid-area:5/1/7/2}.c-filmhead{grid-area:5/2}.c-film{grid-area:6/2/8/3}.c-engineering{grid-area:7/1}
.big b{font-size:64px;letter-spacing:-1.5px}.big span{font-size:20px;line-height:1.6}
.readers b{font-size:44px}.readers span{font-size:18px}
.stills{gap:12px}.stills span{font-size:15px}
.catalog{font-size:22px;line-height:1.3}
.film-title{font-size:30px;letter-spacing:-.4px}
.foot{padding:24px 0 32px}
}
@media (min-width:1121px){.art{-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 96px,#000 calc(100% - 96px),transparent 100%);
mask-image:linear-gradient(90deg,transparent 0,#000 96px,#000 calc(100% - 96px),transparent 100%)}}
@media (prefers-reduced-motion:reduce){.still{transition:none}}
"""


def _band(name: str, tag: str) -> str:
    """Ticket INV2: the top band of the gate and of the page behind it. The wordmark links home, and one quiet link on
    the same line, at the right, goes back to the site."""
    return ('<header class="band"><div class="band-in"><{0} class="mark"><a href="{1}">{2}<i aria-hidden="true"></i>'
            '</a></{0}><a class="back" href="{1}">{3}</a></div></header>\n').format(
                tag, HOME, _e(name), _e(BACK_LINK))


def record_line(counts: Optional[dict]) -> str:
    """Ticket POLISH1. The record's number line: the three page counts, and their sum as the big number. A count that
    is missing or 0 could not be read: no line at all, so the section never shows a wrong number."""
    kinds = ("diseases", "medicines", "proteins")
    found = {kind: (counts or {}).get(kind) for kind in kinds}
    if not all(found.values()):
        return ""
    shown = {kind: "{:,}".format(n) for kind, n in found.items()}
    return '<p class="big"><b>{}</b><br><span>{}</span></p>'.format(
        _e(RECORD_BIG.format(pages="{:,}".format(sum(found.values())))), _e(RECORD_REST.format(**shown)))


def direction_line() -> str:
    """Ticket INV6. The Direction Map's size in the Record block's big-number style."""
    return '<p class="big"><b>{}</b><br><span>{}</span></p>'.format(_e(DIRECTION_BIG), _e(DIRECTION_REST))


def leads_diagram() -> str:
    """Ticket INV6. Five stacked boxes, a small down arrow between each. Real text, no script."""
    parts = ['<div class="leads">']
    last = len(LEADS_STEPS) - 1
    for i, (word, line) in enumerate(LEADS_STEPS):
        kind = "lead-box last" if i == last else "lead-box"
        parts.append('<div class="{}"><b>{}</b><span>{}</span></div>'.format(kind, _e(word), _e(line)))
        if i != last:
            parts.append('<div class="lead-arrow" aria-hidden="true"></div>')
    parts.append("</div>")
    return "".join(parts)


def gate_html(wrong: bool = False, counts: Optional[dict] = None) -> str:
    """The gate. With wrong=True the field is marked invalid; no new words.
    counts (ticket POLISH1): api.page_counts()'s answer, or None when it could not be read (record_line).

    Ticket INV2: the protein's label and line sit on the picture, in a dark panel at its lower left (under Reduce
    Motion, the still's own line); the credit stays below the hero, small. The sections run catalog, research,
    record, direction, leads, readers, engineering, film at every width (tickets FTR3, ENG1, INV5 and INV6), so the
    eye, the keyboard and screen readers agree: on a desktop, catalog and research beside the record and its stills,
    then direction and leads across both columns, then the readers and engineering beside the film."""
    s = []
    s.append(_head("For investors \u00b7 Moonlight", _gate_csp))
    s.append(preview_tags())
    s.append("<style>" + FONT_FACE + GATE_STYLE + "</style>\n</head>\n<body>\n")
    s.append('<div class="top" id="top">\n')
    s.append(_band(GATE_NAME, "h1"))
    gold = ",".join("{}:{}".format(w, g) for w, g in sorted(HERO_GOLD.items()))
    s.append('<div class="hero" id="inv-hero" data-model="{}" data-site="{}" data-alt="{}" data-gold="{}" '
             'data-ribbon="{}" data-sphere="{}" data-ground="{}">\n'.format(
                 _e(model_base()), SITE_RESIDUE, _e(PROTEIN_ALT), gold, LIVE_RIBBON, LIVE_GOLD, HERO_BG))
    s.append('<div class="art"><div class="live" id="inv-live" aria-hidden="true"></div>{}</div>\n'.format(
        hero_picture()))
    s.append('<div class="cap"><p class="label">{}</p><p class="cap-line"><span class="cap-live">{}</span>'
             '<span class="cap-still">{}</span></p></div>\n</div>\n'.format(
                 _e(PROTEIN_LABEL), _e(PROTEIN_LINE), _e(PROTEIN_LINE_STILL)))
    invalid = ' aria-invalid="true"' if wrong else ''
    ask = _e(DOOR_ASK).replace("{email}", '<a href="mailto:{0}">{0}</a>'.format(_e(CONTACT)))
    s.append('<section class="door" id="door" aria-labelledby="door-title">\n'
             '<h2 id="door-title">{}</h2>\n'
             '<label for="pw">{}</label>\n'
             '<form method="post" action="{}">'
             '<input id="pw" name="password" type="password" autocomplete="current-password" required{}>'
             '<button type="submit">{}</button></form>\n'
             '<p>{}</p>\n</section>\n</div>\n'.format(
                 _e(DOOR_TITLE), _e(DOOR_LABEL), PATH, invalid, _e(DOOR_BUTTON), ask))
    s.append('<main>\n<p class="credit">{}</p>\n<section class="cover"><p>{}</p></section>\n'.format(
        _e(PROTEIN_CREDIT), _e(GATE_COVER)))
    s.append('<div class="rows">\n')
    s.append('<section class="cell c-catalog"><div class="stack"><p class="label">{}</p>'
             '<a class="catalog" href="{}" rel="noopener noreferrer">{}</a></div></section>\n'.format(
                 _e(CATALOG_LABEL), _e(CATALOG_URL), _e(CATALOG_LINE)))
    papers = '<a class="catalog paper" href="{}" rel="noopener noreferrer">{}</a>'.format(
        _e(RESEARCH_CHECKED_URL), _e(RESEARCH_CHECKED))
    s.append('<section class="cell c-research"><div class="stack"><p class="label">{}</p>{}</div></section>\n'.format(
        _e(RESEARCH_LABEL), papers))
    stills = "".join(
        '<a href="{}"><div class="frame"><img src="{}" alt="{}" width="300" loading="lazy" decoding="async"></div>'
        '<span>{}</span></a>'.format(st["href"], asset_url(st["file"]), _e(st["alt"]), _e(st["name"]))
        for st in STILLS)
    s.append('<section class="cell c-record"><div class="stack"><p class="label">{}</p>{}</div></section>\n'
             '<div class="cell follow c-stills"><div class="stills">{}</div></div>\n'.format(
                 _e(RECORD_LABEL), record_line(counts), stills))
    s.append('<section class="cell c-direction"><div class="stack"><p class="label">{}</p><p class="eng-line">{}</p></div>'
             '<div class="stack">{}</div></section>\n'.format(
                 _e(DIRECTION_LABEL), _e(DIRECTION_LEAD), direction_line()))
    s.append('<section class="cell c-leads"><div class="stack"><p class="label">{}</p>{}'
             '<p class="small">{}</p></div></section>\n'.format(
                 _e(LEADS_LABEL), leads_diagram(), _e(LEADS_SMALL)))
    s.append('<section class="cell c-readers"><div class="stack"><p class="label">{}</p><p class="big readers"><b>{}</b>'
             '<br><span>{}</span></p><p class="small">{}</p></div></section>\n'.format(
                 _e(READERS_LABEL), _e(READERS_BIG), _e(READERS_REST), _e(READERS_SMALL)))
    plain = "".join('<p class="eng-line">{}</p>'.format(_e(line))
                    for line in (ENGINEERING_TESTS, ENGINEERING_RUST))
    links = '<a class="catalog paper" href="{}" rel="noopener noreferrer">{}</a>'.format(
        _e(ENGINEERING_OT_URL), _e(ENGINEERING_OT))
    s.append('<section class="cell c-engineering"><div class="stack"><p class="label">{}</p>{}{}</div></section>\n'.format(
        _e(ENGINEERING_LABEL), plain, links))
    urls = film_urls()
    s.append('<section class="cell c-filmhead"><div class="stack"><p class="label">{}</p>'
             '<p class="film-title" id="film-title">{}</p></div></section>\n'
             '<div class="cell follow c-film"><div class="film" id="inv-film" data-small="{}" data-large="{}">'
             '<img src="{}" alt="{}" width="960" height="540" loading="lazy" decoding="async">'
             '<button type="button" class="play" aria-labelledby="film-title"><i aria-hidden="true">'
             '<svg width="24" height="24" viewBox="0 0 24 24" fill="#F5B942"><path d="M8 5l11 7-11 7z"/></svg></i>'
             '</button>'
             '<template id="film-bar"><div class="bar">'
             '<button type="button" data-act="pause" aria-pressed="false"><span class="sr">{}</span>'
             '<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="#F5B942">'
             '<path d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg></button>'
             '<div class="track" aria-hidden="true"><i></i></div>'
             '<button type="button" data-act="close"><span class="sr">{}</span>'
             '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" stroke="#F5B942" stroke-width="2.5" '
             'stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg></button></div></template>'
             '</div></div>\n'.format(
                 _e(FILM_LABEL), _e(FILM_TITLE), _e(urls["720p"]), _e(urls["1080p"]),
                 asset_url("film-still.webp"), _e(FILM_ALT), _e(HIDDEN_PAUSE), _e(HIDDEN_CLOSE)))
    s.append('</div>\n</main>\n')
    s.append('<footer class="foot"><div class="foot-in"><p><a href="#top">{}</a></p><p class="small">{}</p></div>'
             '</footer>\n'.format(_e(FOOT_LINK), _e(FOOT_LINE)))
    s.append('<script src="{}" defer></script>\n</body>\n</html>\n'.format(_e(asset_url("view.js"))))
    return "".join(s)


PAGE_STYLE = """
:root{--night:#0A1628;--gold:#F5B942;--gold-hi:#FFD27A;--cream:#F5F0E8;--card:#FBF8F2;--line:#D9D0C0;--navy:#0A1628;
--soft:#46536A;--label:#7A4E00;--sans:Inter,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
--head:"Space Grotesk",Inter,"Segoe UI",Roboto,Arial,sans-serif}
*{box-sizing:border-box}
html{background:var(--cream)}
body{margin:0;background:var(--cream);color:var(--navy);font-family:var(--sans);-webkit-text-size-adjust:100%}
.band{height:64px;padding:0 24px;display:flex;align-items:center;background:var(--night);border-bottom:3px solid var(--gold)}
.band-in{width:100%;display:flex;align-items:center;justify-content:space-between;gap:12px}
.mark{margin:0;font-family:var(--head);font-size:28px;font-weight:700;letter-spacing:-.5px;line-height:1}
.mark a{display:inline-flex;align-items:flex-end;gap:4px;min-height:44px;padding:8px 0;color:var(--cream);text-decoration:none}
.mark i{width:6px;height:6px;border-radius:50%;background:var(--gold);margin-bottom:3px;flex:none}
.back{display:inline-flex;align-items:center;min-height:44px;font-size:14px;line-height:1.2;color:#C9D4E5;
text-decoration:none;white-space:nowrap;flex:none}
.back:hover{color:var(--cream);text-decoration:underline;text-underline-offset:3px}
.mark a:focus-visible,.back:focus-visible{outline:3px solid var(--gold);outline-offset:2px}
.top{padding:28px 24px 36px;display:flex;flex-direction:column;gap:18px;background:var(--night);border-radius:0 0 28px 28px}
.top .when{margin:0;font-family:var(--head);font-size:15px;font-weight:700;letter-spacing:.3px;color:var(--gold)}
.top h1{margin:0;font-family:var(--head);font-size:23px;font-weight:500;line-height:1.3;color:var(--cream)}
@media (max-width:340px){.band{padding:0 16px}.mark{font-size:24px}.back{font-size:13px}}
.btn{display:block;width:100%;min-height:56px;padding:14px 16px;text-align:center;border-radius:6px;font-family:var(--head);
font-size:18px;font-weight:700;text-decoration:none;line-height:1.4}
.btn.gold{background:var(--gold);color:var(--navy)}.btn.gold:hover{background:var(--gold-hi)}
.btn.line{border:2px solid var(--navy);color:var(--navy)}
.btn:focus-visible{outline:3px solid var(--gold);outline-offset:3px}
.sec{padding:32px 24px;display:flex;flex-direction:column;gap:16px;border-top:1px solid var(--line)}
.sec.first{border-top:0}
.label{margin:0;font-family:var(--head);font-size:14px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:var(--label)}
.say{margin:0;font-family:var(--head);font-size:22px;font-weight:500;line-height:1.25}
.counts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 16px;margin:0;padding:0;list-style:none}
.counts li{border-top:2px solid var(--navy);padding-top:10px;display:flex;flex-direction:column;gap:2px}
.counts b{font-family:var(--head);font-size:34px;font-weight:700;letter-spacing:-.5px;line-height:1.05}
.counts span{font-size:15px;line-height:1.3}
.checked{display:flex;flex-direction:column;gap:4px}
.checked b{font-family:var(--head);font-size:56px;font-weight:700;letter-spacing:-1px;line-height:1}
.checked span{font-size:17px;line-height:1.4}
.checked a,.study a{color:var(--navy);font-weight:600;text-decoration:underline;text-underline-offset:3px}
.study{margin:0;font-size:17px;line-height:1.45}
.body{margin:0;font-size:17px;line-height:1.45}
.top .words{display:flex;flex-direction:column;gap:16px}
.today .counts{margin-top:12px}
.card{background:var(--card)}
.card.gold{border-top:2px solid var(--gold)}
.raise{margin:0;font-family:var(--head);font-weight:700;line-height:1.1}
.raise span{font-size:20px;font-weight:500}.raise b{font-size:54px;letter-spacing:-1.5px}
.raise em{font-style:normal;font-size:20px;font-weight:500;line-height:1.5}
.pays{display:flex;flex-direction:column;gap:18px;margin:0;padding:0;list-style:none}
.pays li{display:flex;flex-direction:column;gap:4px}
.pays b{font-family:var(--head);font-size:38px;font-weight:700;letter-spacing:-.5px;line-height:1.05}
.pays span{font-size:16px;line-height:1.4}
.round{margin:0;padding:0 0 0 22px;display:flex;flex-direction:column;gap:12px}
.round li{font-size:17px;line-height:1.35}
.under{margin:0;font-size:14px;line-height:1.4;color:var(--soft)}
.gap{height:8px}
.promise{margin:0;font-family:var(--head);font-size:22px;font-weight:700;line-height:1.3}
.closed{margin:0;font-family:var(--head);font-size:28px;font-weight:700;letter-spacing:-.5px}
.fine p{margin:0;font-size:13px;line-height:1.5;color:var(--soft)}
.room{height:40px}
.sign{margin:0;font-family:var(--head);font-size:16px;font-weight:700}
.sign a{color:var(--navy)}
@media (min-width:900px){
:root{--edge:max(32px,calc((100% - 1016px) / 2))}
.band{height:104px;padding:0 var(--edge)}
.mark{font-size:35px}.mark i{width:7px;height:7px;margin-bottom:5px}.back{font-size:15px}
.top{padding:64px var(--edge) 72px;border-radius:0 0 48px 48px;display:grid;grid-template-columns:repeat(12,minmax(0,1fr));column-gap:32px;align-items:end}
.top .words{grid-column:span 8;display:flex;flex-direction:column;gap:20px}.top .act{grid-column:span 4}
.top .when{font-size:18px}.top h1{font-size:40px;line-height:1.2;letter-spacing:-.5px}
.today{margin:0 var(--edge);padding:56px 0 48px;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:80px}
.today>div{display:flex;flex-direction:column;gap:20px}
.today .say{font-size:30px}
.counts{grid-template-columns:repeat(4,minmax(0,1fr))}
.sec{margin:0 var(--edge);padding:40px 0}
.money{margin:0 var(--edge);border:1px solid var(--line);border-top:2px solid var(--gold);border-radius:0 0 8px 8px;padding:48px;
display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:80px}
.money>div{display:flex;flex-direction:column;gap:20px}
.raise b{font-size:88px}
.acts{padding:48px var(--edge);display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:80px}
.acts>div{display:flex;flex-direction:column;gap:12px}
.fine{margin:0 var(--edge);padding:32px 0 48px;border-top:1px solid var(--line);display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:80px;align-items:start}
.fine .sign{justify-self:end}
}
@media (max-width:899px){.today>div{display:flex;flex-direction:column;gap:16px}.today{padding:32px 24px;display:flex;flex-direction:column;gap:16px}
.money>div{display:flex;flex-direction:column;gap:16px}.money{padding:32px 24px;display:flex;flex-direction:column;gap:32px}
.acts{padding:32px 24px;border-top:1px solid var(--line);display:flex;flex-direction:column;gap:20px}.acts>div{display:flex;flex-direction:column;gap:12px}
.fine{padding:28px 24px 36px;border-top:1px solid var(--line);display:flex;flex-direction:column;gap:16px}
.fine>div{display:flex;flex-direction:column;gap:16px}}
"""


def _split_first(text: str):
    head, _, rest = text.partition(" ")
    return head, rest


def _study_line(words: dict) -> str:
    link = words["study_link"]
    tail = ""
    if link.endswith("."):
        link, tail = link[:-1], "."
    return '{} <a href="{}/study.pdf">{}</a>{}'.format(_e(words["today_accuracy"]), PATH, _e(link), tail)


_FIGURE = re.compile(r"\d[\d,.]*%?")


def _accuracy(words: dict) -> str:
    """Ticket INV3: the accuracy figure as a headline number, as the corrections figure above it: when today_accuracy
    starts with a figure ("95% That's about ..."), the figure big and the rest under it with the study link; no shaded
    box. Any other wording is one plain line with the link."""
    head, rest = _split_first(words["today_accuracy"])
    if _FIGURE.fullmatch(head) and rest:
        line = _study_line(dict(words, today_accuracy=rest))
        return '<div class="checked accuracy"><b>{}</b><span>{}</span></div>'.format(_e(head), line)
    return '<p class="study">{}</p>'.format(_study_line(words))


def _direction(words: dict) -> str:
    """Ticket INV5, restyled by INV6: today_direction, under the accuracy figure as a big number with a line under it,
    like the 601 and 95% items. Optional: missing, empty or not a string, nothing is drawn."""
    line = words.get("today_direction")
    if not isinstance(line, str) or not line.strip():
        return ""
    head, rest = _split_first(line.strip())
    return '<div class="checked direction"><b>{}</b><span>{}</span></div>'.format(_e(head), _e(rest))


def _lead(words: dict) -> str:
    """Ticket INV6: optional lead_heading and lead. When both are present and well formed, a section whose heading is a
    label, the first list entry in the lead-paragraph style, and the rest as body paragraphs. Otherwise nothing."""
    heading, lead = words.get("lead_heading"), words.get("lead")
    if not isinstance(heading, str) or not heading.strip():
        return ""
    if not isinstance(lead, list) or not lead or not all(isinstance(x, str) and x.strip() for x in lead):
        return ""
    parts = ['<section class="sec lead"><p class="label">{}</p><p class="say">{}</p>'.format(
        _e(heading), _e(lead[0]))]
    parts.extend('<p class="body">{}</p>'.format(_e(p)) for p in lead[1:])
    parts.append("</section>\n")
    return "".join(parts)


def page_html(words: dict, closed: bool, booking: Optional[str]) -> str:
    """The page behind the password, from page.json. Open, or closed from 7 February 2027."""
    w = {k: v for k, v in words.items()}
    s = [_head(w["name"]), "<style>" + FONT_FACE + PAGE_STYLE + "</style>\n</head>\n<body>\n"]
    s.append(_band(w["name"], "p"))  # ticket INV2: the wordmark links home, and the way back
    book = None if closed else booking
    s.append('<div class="top"><div class="words"><p class="when">{}</p><h1>{}</h1></div>'.format(
        _e(w["top_closed"] if closed else w["top_open"]), _e(w["cover"])))
    if book:
        s.append('<div class="act"><a class="btn gold" href="{}" target="_blank" rel="noopener noreferrer">{}</a></div>'
                 .format(_e(book), _e(w["book_button"])))
    s.append('</div>\n<main>\n')
    counts = "".join('<li><b>{}</b><span>{}</span></li>'.format(_e(a), _e(b))
                     for a, b in (_split_first(c.strip()) for c in w["today_counts"].split("\u00b7")))
    n, rest = _split_first(w["today_checked"])
    s.append('<section class="today sec first"><div><p class="label">{}</p><p class="say">{}</p>'
             '<ul class="counts">{}</ul></div><div><div class="checked"><b>{}</b><span>{}</span></div>'
             '{}{}</div></section>\n'.format(
                 _e(w["today_heading"]), _e(w["today_live"]), counts, _e(n), _e(rest), _accuracy(w),
                 _direction(w)))
    s.append(_lead(w))
    s.append('<section class="sec"><p class="label">{}</p><p class="say">{}</p></section>\n'.format(
        _e(w["who_heading"]), _e(w["who"])))
    if closed:
        s.append('<section class="sec card gold"><p class="closed">{}</p></section>\n'.format(_e(w["closed_line"])))
        s.append('<section class="sec"><p class="promise">{}</p></section>\n'.format(_e(w["readers_data"])))
        s.append('<section class="sec"><p class="sign">{0} \u00b7 <a href="mailto:{1}">{1}</a></p></section>\n'.format(
            _e(w["contact_name"]), _e(w["contact_email"])))
        s.append('</main>\n</body>\n</html>\n')
        return "".join(s)
    lead, _, amount = w["pays_intro_amount"].rpartition(" ")
    pays = "".join('<li><b>{}</b><span>{}</span></li>'.format(_e(a), _e(b))
                   for a, b in (_split_first(p) for p in w["pays"]))
    rounds = []
    for line in w["round"]:  # ticket INV3: every line in the same weight and size
        rounds.append('<li>{}</li>'.format(_e(line)))
    s.append('<section class="money card gold"><div><p class="label">{}</p><p class="raise"><span>{}</span><br>'
             '<b>{}</b><br><em>{}</em></p><ul class="pays">{}</ul></div>'
             '<div><p class="label">{}</p><ul class="round">{}</ul></div></section>\n'.format(
                 _e(w["pays_heading"]), _e(lead), _e(amount), _e(w["pays_intro_rest"]), pays,
                 _e(w["round_heading"]), "".join(rounds)))
    s.append('<section class="acts">')
    if book:
        s.append('<div><a class="btn gold" href="{}" target="_blank" rel="noopener noreferrer">{}</a>'
                 '<p class="under">{}</p></div>'.format(_e(book), _e(w["book_button"]), _e(w["book_under"])))
    s.append('<div><a class="btn line" href="{}/deck.pdf">{}</a><p class="under">{}</p></div></section>\n'.format(
        PATH, _e(w["deck_button"]), _e(w["deck_under"])))
    s.append('<section class="sec"><p class="promise">{}</p></section>\n'.format(_e(w["readers_data"])))
    fine = "".join("<p>{}</p>".format(_e(p)) for p in w["small_print"])
    s.append('<section class="fine"><div>{}<div class="room" aria-hidden="true"></div></div>'
             '<p class="sign">{} \u00b7 <a href="mailto:{}">{}</a></p></section>\n'.format(
                 fine, _e(w["contact_name"]), _e(w["contact_email"]), _e(w["contact_email"])))
    s.append('</main>\n</body>\n</html>\n')
    return "".join(s)


# ---- the home page's footer link --------------------------------------------------------------------------------

FOOTER_WORD = "For investors"
_privacy_link = '<a href="/privacy">Privacy</a>'


def with_footer_link(text: str) -> str:
    """The home page with one quiet link after Privacy in its footer. Nothing else changes."""
    start = text.find('<span class="footer-links">')
    if start < 0:
        return text
    at = text.find(_privacy_link, start)
    if at < 0:
        return text
    at += len(_privacy_link)
    return text[:at] + ' \u00b7 <a href="{}">{}</a>'.format(PATH, FOOTER_WORD) + text[at:]
