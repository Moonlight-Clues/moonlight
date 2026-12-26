"""Ticket INV1 (20 Dec 2026). The /investors gate and the page behind its password.

The repo is public, so nothing behind the password may be in it or in the image: the page's words, the password,
both PDFs and the booking link. These tests use a made-up page.json and made-up PDFs in a temporary folder, never the
real ones. The last part proves the private files are not in the repo or the Docker build context; with
INVESTORS_PRIVATE_CHECK_DIR pointing at a local copy of the private folder it also looks for the page's own words.
No network.
"""

import base64
import datetime
import hashlib
import html
import json
import os
import pathlib
import re
import subprocess

import pytest
from fastapi.testclient import TestClient

from moonlight import api, investors

import chrome  # noqa: E402,F401  (the footer-link tests reach the site's footer, so chrome-check runs this file)

ROOT = pathlib.Path(__file__).resolve().parent.parent
PASSWORD = "a made-up password for tests only"
SECRET = "s" * 48
SALT = b"0123456789abcdef"

FAKE = {
    "version": 1, "approved": "made up for tests",
    "top_open": "Fake round · open", "top_closed": "Fake round · closed",
    "name": "Moonlight", "cover": "Fake cover line for the page.",
    "today_heading": "Fake today", "today_live": "Fake live line.",
    "today_counts": "11 alpha · 22 beta · 33 gamma · 44 delta things",
    "today_checked": "55 fake checks so far.", "today_accuracy": "Fake accuracy line.",
    "study_link": "Read the fake study.", "who_heading": "Fake who", "who": "Fake team line.",
    "pays_heading": "Fake pays", "pays_intro_amount": "We are raising $9.", "pays_intro_rest": "Fake rest.",
    "pays": ["$1 for one fake thing.", "$2 for two fake things."],
    "round_heading": "Fake round heading", "round": ["Fake round one.", "Fake round two.", "Fake round three."],
    "book_button": "Fake book", "book_under": "Fake under book.",
    "deck_button": "Fake deck", "deck_under": "Fake under deck.",
    "readers_data": "Fake readers promise.", "small_print": ["Fake print one.", "Fake print two."],
    "closed_line": "Fake closed line.", "contact_name": "Fake Name", "contact_email": "fake@example.invalid",
    "deck_file": "deck.pdf", "deck_download_name": "Fake deck.pdf",
    "study_file": "study.pdf", "study_download_name": "fake_study.pdf",
}
DECK = b"%PDF-1.4 fake deck for tests\n%%EOF\n"
STUDY = b"%PDF-1.4 fake study for tests\n%%EOF\n"
BOOK = "https://booking.example.invalid/fake"

OPEN_AT = datetime.datetime(2027, 1, 10, tzinfo=datetime.timezone.utc)
CLOSED_AT = datetime.datetime(2027, 2, 6, 18, 30, tzinfo=datetime.timezone.utc)


def _clear():
    investors.LIMITER.clear()
    investors.clear_cache()


@pytest.fixture
def private(tmp_path):
    (tmp_path / "page.json").write_text(json.dumps(FAKE), encoding="utf-8")
    (tmp_path / "deck.pdf").write_bytes(DECK)
    (tmp_path / "study.pdf").write_bytes(STUDY)
    return tmp_path


@pytest.fixture
def on(monkeypatch, private):
    monkeypatch.setenv(investors.SETTING, "1")
    monkeypatch.setenv(investors.HASH_SETTING, investors.make_hash(PASSWORD, salt=SALT))
    monkeypatch.setenv(investors.SECRET_SETTING, SECRET)
    monkeypatch.setenv(investors.PRIVATE_DIR_SETTING, str(private))
    monkeypatch.setenv(investors.BOOKING_SETTING, BOOK)
    monkeypatch.setattr(investors, "now", lambda: OPEN_AT)
    _clear()
    yield TestClient(api.app, follow_redirects=False)
    _clear()


@pytest.fixture
def off(monkeypatch):
    for name in (investors.SETTING, investors.HASH_SETTING, investors.SECRET_SETTING, investors.BOOKING_SETTING,
                 investors.PRIVATE_DIR_SETTING):
        monkeypatch.delenv(name, raising=False)
    _clear()
    return TestClient(api.app, follow_redirects=False)


def _enter(client, password=PASSWORD, **headers):
    return client.post(investors.PATH, data={"password": password}, headers=headers)


def _signed_in(client):
    r = _enter(client)
    assert r.status_code == 303, r.text
    return {investors.COOKIE_NAME: r.cookies.get(investors.COOKIE_NAME) or _cookie_value(r)}


def _cookie_value(r):
    m = re.match(re.escape(investors.COOKIE_NAME) + r"=([^;]+);", r.headers["set-cookie"])
    return m.group(1)


def _get(client, path, cookies=None):
    client.cookies.clear()
    for k, v in (cookies or {}).items():
        client.cookies.set(k, v)
    r = client.get(path)
    client.cookies.clear()
    return r


# ---- the switch --------------------------------------------------------------------------------------------------

def test_off_every_route_is_the_plain_404(off):
    asset = next(iter(investors._found_assets))
    for path in (investors.PATH, investors.PATH + "/deck.pdf", investors.PATH + "/study.pdf",
                 investors.GATE_ROUTE + asset):
        r = off.get(path)
        assert r.status_code == 404 and r.json() == {"detail": "Not Found"}, path
    r = off.post(investors.PATH, data={"password": PASSWORD})
    assert r.status_code == 404 and r.json() == {"detail": "Not Found"}


@pytest.mark.parametrize("home_v3", ["", "1"])
def test_home_page_off_is_unchanged_and_on_adds_one_footer_link_only(monkeypatch, home_v3):
    if home_v3:
        monkeypatch.setenv("HOME_V3_ENABLED", home_v3)
    else:
        monkeypatch.delenv("HOME_V3_ENABLED", raising=False)
    client = TestClient(api.app, follow_redirects=False)
    monkeypatch.delenv(investors.SETTING, raising=False)
    off_page = client.get("/").text
    monkeypatch.setenv(investors.SETTING, "0")
    assert client.get("/").text == off_page
    assert "/investors" not in off_page
    monkeypatch.setenv(investors.SETTING, "1")
    on_page = client.get("/").text
    link = ' \u00b7 <a href="/investors">For investors</a>'
    assert on_page.count(link) == 1
    assert on_page.replace(link, "", 1) == off_page  # byte for byte, but for the one link
    footer = on_page[on_page.index('<span class="footer-links">'):]
    assert footer.index('<a href="/privacy">Privacy</a>' + link) == footer.index('<a href="/privacy">Privacy</a>')


def test_footer_link_is_added_by_the_home_route_only():
    src = (ROOT / "moonlight" / "api.py").read_text(encoding="utf-8")
    assert src.count("investors.with_footer_link(") == 1
    home = src[src.index('@app.get("/", response_class=HTMLResponse)'):]
    home = home[:home.index("\n@app.", 10)]
    assert "investors.with_footer_link(" in home


# ---- the gate ----------------------------------------------------------------------------------------------------

GATE_WORDS = [investors.GATE_NAME, investors.GATE_COVER, investors.DOOR_TITLE, investors.DOOR_LABEL,
              investors.DOOR_BUTTON, investors.PROTEIN_LABEL, investors.PROTEIN_LINE, investors.PROTEIN_CREDIT,
              investors.PROTEIN_ALT, investors.CATALOG_LABEL, investors.CATALOG_LINE, investors.RESEARCH_LABEL,
              investors.RESEARCH_CHECKED, investors.RESEARCH_RETRACED, investors.RECORD_LABEL,
              investors.READERS_LABEL, investors.READERS_BIG,
              investors.READERS_REST, investors.READERS_SMALL, investors.FILM_LABEL, investors.FILM_TITLE,
              investors.FILM_ALT, investors.FOOT_LINK, investors.FOOT_LINE, investors.HIDDEN_CLOSE,
              investors.HIDDEN_PAUSE] + [s["name"] for s in investors.STILLS] + [s["alt"] for s in investors.STILLS]


def test_gate_words_are_the_tickets_words_exactly():
    assert investors.GATE_COVER == "An open record of diseases, medicines and proteins, and what is known about each."
    assert investors.DOOR_ASK.format(email=investors.CONTACT) == "To ask for one, write to hello@moonlightclues.com."
    # Ticket POLISH1: the numbers come from api.page_counts() (tests/test_zz_polish1.py); the words are as they were.
    assert investors.RECORD_BIG + " " + investors.RECORD_REST == (
        "{pages} pages: {diseases} diseases \u00b7 {medicines} medicines \u00b7 {proteins} proteins.")
    # MAIN 16 (20 Dec 2026, ticket INV4): the readers' two lines in new words, signed by Shreshth.
    assert investors.READERS_BIG + " " + investors.READERS_REST == ("1,187,793 times in 30 days, someone outside our team"
                                                                    " asked Moonlight for a page or for data.")
    assert investors.READERS_SMALL == "Counted to 18 December 2026. That includes people and automated programs."
    assert investors.PROTEIN_CREDIT == ("Shape from AlphaFold DB, EMBL-EBI. CC BY 4.0. Picture drawn by Moonlight. "
                                        "Active site from UniProt.")
    assert [s["href"] for s in investors.STILLS] == ["/disease/cystic-fibrosis", "/medicine/ivacaftor",
                                                     "/protein/erbb2"]


def test_gate_shows_every_word_and_the_contact(on):
    r = on.get(investors.PATH)
    assert r.status_code == 200
    import html
    for w in GATE_WORDS:
        assert html.escape(w) in r.text, w
    assert '<a href="mailto:hello@moonlightclues.com">hello@moonlightclues.com</a>' in r.text
    assert 'name="password" type="password"' in r.text and 'aria-invalid="true"' not in r.text
    assert 'action="/investors"' in r.text and 'method="post"' in r.text


def test_gate_is_no_store_noindex_and_in_no_sitemap(on):
    r = on.get(investors.PATH)
    assert r.headers["cache-control"] == "no-store"
    assert r.headers["x-robots-tag"] == "noindex, nofollow"
    assert '<meta name="robots" content="noindex, nofollow">' in r.text
    assert '<meta name="referrer" content="same-origin">' in r.text
    for path in ("/sitemap.xml", "/robots.txt"):
        got = on.get(path)
        if got.status_code == 200:
            assert "/investors" not in got.text, path
    for path in (ROOT / "scripts" / "build_sitemap.py",):
        assert "investors" not in path.read_text(encoding="utf-8")


def test_gate_loads_nothing_from_outside_and_no_tracking(on):
    text = on.get(investors.PATH).text
    # INV2 (MAIN 16): the hero's two stills are in the page itself, as data: addresses, so they paint at once.
    inline = {investors._data_uri(investors.HERO_PHONE), investors._data_uri(investors.HERO_DESKTOP)}
    for src in re.findall(r'\ssrcs?e?t?="([^"]*)"', text):
        assert src.startswith("/") or src in inline, src[:60]
    assert "<link" not in text and "@import" not in text and "<iframe" not in text
    for word in ("umami", "analytics", "gtag", "googletagmanager", "plausible", "segment", "hotjar"):
        assert word not in text.lower(), word
    assert "<video" not in text  # the film loads only on a tap
    # The script names no address of its own. It asks for one thing from outside, ERBB2's model, at the address the
    # gate carries in data-model, through the protein page's own get(), and only after the page has loaded.
    view = investors.view_js()
    assert "http://" not in view and "https://" not in view and "XMLHttpRequest" not in view
    assert view.count("fetch(") == 1 and "function get(url){" in view
    assert 'data-model="{}"'.format(investors.model_base()) in text
    assert investors.model_base().startswith(investors.MODEL_HOST + "/files/AF-P04626-F1-model_v")
    assert "default-src 'self'" in text and "script-src 'self';" in text


def test_only_the_gate_may_reach_alphafold_and_only_alphafold(on):
    gate = on.get(investors.PATH).text
    csp = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]*)">', gate).group(1)
    assert "connect-src 'self' https://alphafold.ebi.ac.uk;" in csp
    assert re.findall(r"https://[^ ;]+", csp) == ["https://storage.googleapis.com", "https://alphafold.ebi.ac.uk"]
    page = _get(on, investors.PATH, _signed_in(on)).text
    assert FAKE["cover"] in page and "alphafold" not in page and "connect-src 'self';" in page


def test_gate_pictures_are_under_100_kb_in_all():
    pictures = sum(p.stat().st_size for p in investors.GATE_DIR.glob("*.webp"))
    assert pictures < 100_000, pictures


def test_gate_files_are_served_by_their_hashed_names_only(on):
    for name, (file_name, media, body) in investors._found_assets.items():
        r = on.get(investors.GATE_ROUTE + name)
        assert r.status_code == 200 and r.content == body and r.headers["content-type"].startswith(
            media.split(";")[0])
        assert "immutable" in r.headers["cache-control"]
        if file_name == investors.shape3d.LIBRARY_FILE.name:
            assert body == investors.shape3d.LIBRARY_FILE.read_bytes()  # the protein page's own pinned copy
        elif file_name != "view.js":
            assert body == (investors.GATE_DIR / file_name).read_bytes()
    for name in ("view.js", "still-erbb2.webp", "hero-desktop-source.jpg", "../investors.py", "%2e%2e%2fapi.py",
                 "page.json", "deck.pdf"):
        assert on.get(investors.GATE_ROUTE + name).status_code == 404, name


# ---- the link preview (on the gate only) ------------------------------------------------------------------------

_META = re.compile(r'<meta (name|property)="([^"]+)" content="([^"]*)">')
PREVIEW_KEYS = ("description", "og:", "twitter:")


def _preview_meta(text):
    return {k: html.unescape(v) for _, k, v in _META.findall(text) if k.startswith(PREVIEW_KEYS)}




def _png_size(body):
    assert body[:8] == b"\x89PNG\r\n\x1a\n" and body[12:16] == b"IHDR"
    return int.from_bytes(body[16:20], "big"), int.from_bytes(body[20:24], "big")


def test_link_preview_tags_are_on_the_gate_exactly(on):
    wanted_words = {"PREVIEW_TITLE": "Moonlight \u00b7 For investors",
                    "PREVIEW_DESCRIPTION": ("What is known about a medicine is scattered, and the sources disagree. "
                                            "Join us in building the open record that sorts it out.")}
    for name, text in wanted_words.items():
        assert getattr(investors, name) == text, name
    signed = {r["key"]: r for r in json.loads((ROOT / "moonlight" / "words.json").read_text(encoding="utf-8"))}
    for name, text in wanted_words.items():
        row = signed["investors." + name]
        assert (row["text"], row["signed_by"], row["signed_on"]) == (text, "Shreshth", "2026-12-20"), name
    for r in (_get(on, investors.PATH), _enter(on, password="not it")):
        tags = _preview_meta(r.text)
        image = tags.get("og:image", "")
        assert re.fullmatch(r"https://moonlightclues\.com/investors-gate/preview-[0-9a-f]{12}\.png", image), image
        assert tags == {
            "description": wanted_words["PREVIEW_DESCRIPTION"],
            "og:type": "website", "og:site_name": "Moonlight", "og:url": "https://moonlightclues.com/investors",
            "og:title": wanted_words["PREVIEW_TITLE"], "og:description": wanted_words["PREVIEW_DESCRIPTION"],
            "og:image": image, "og:image:width": "1200", "og:image:height": "630",
            "twitter:card": "summary_large_image", "twitter:title": wanted_words["PREVIEW_TITLE"],
            "twitter:description": wanted_words["PREVIEW_DESCRIPTION"], "twitter:image": image}, tags
        assert '<meta name="robots" content="noindex, nofollow">' in r.text
        assert r.headers["x-robots-tag"] == "noindex, nofollow"
        # The picture is public: a preview service fetches it with no session.
        pic = _get(on, image[len("https://moonlightclues.com"):])
        assert pic.status_code == 200 and pic.headers["content-type"] == "image/png"
        assert _png_size(pic.content) == (1200, 630)


def test_page_behind_the_password_has_no_preview_tags(on):
    jar = _signed_in(on)
    r = _get(on, investors.PATH, jar)
    assert r.status_code == 200 and FAKE["cover"] in r.text
    assert _preview_meta(r.text) == {}
    assert "og:" not in r.text and "twitter:" not in r.text and "preview-" not in r.text
    assert '<meta name="robots" content="noindex, nofollow">' in r.text
    assert r.headers["x-robots-tag"] == "noindex, nofollow"


def test_preview_tags_carry_nothing_from_behind_the_password(on):
    tags = " ".join(_preview_meta(_get(on, investors.PATH).text).values())
    assert tags == " ".join(_preview_meta(investors.gate_html()).values())  # the same with or without the folder

    def strings(v):
        if isinstance(v, str):
            yield v
        elif isinstance(v, list):
            for x in v:
                yield from strings(x)
        elif isinstance(v, dict):
            for x in v.values():
                yield from strings(x)
    for s in strings(FAKE):
        if s not in ("Moonlight", "deck.pdf", "study.pdf") and len(s) > 3:
            assert s not in tags, s
    for leak in (BOOK, "deck.pdf", "study.pdf", investors.PRIVATE_DIR_SETTING, "/investors-private"):
        assert leak not in tags, leak
    assert not BOOKING_PATTERNS.search(tags)
    # Built only from the gate's own words and fixed values.
    source = (ROOT / "moonlight" / "investors.py").read_text(encoding="utf-8")
    body = source[source.index("def preview_tags"):source.index("def _head")]
    for name in ("page_words", "private_dir", "private_file", "booking_url", "environ", "session"):
        assert name not in body, name


def test_preview_picture_is_the_gate_hero_with_the_wordmark_1200_by_630():
    from PIL import Image, ImageChops, ImageStat
    import importlib.util
    path = investors.GATE_DIR / investors.PREVIEW_IMAGE_FILE
    assert _png_size(path.read_bytes()) == (1200, 630)
    assert path.stat().st_size < 100_000
    spec = importlib.util.spec_from_file_location("investors_preview", ROOT / "scripts" / "investors_preview.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    drawn = script.draw()
    saved = Image.open(path).convert("RGB")
    assert drawn.size == saved.size == (1200, 630)
    diff = ImageStat.Stat(ImageChops.difference(drawn, saved)).mean
    assert max(diff) < 2.0, diff  # the file is what the script draws from the gate's own hero
    # The gold cluster from the approved still is there, and clear of the wordmark.
    from PIL import ImageDraw
    left, top, right, bottom = script.wordmark_box(ImageDraw.Draw(drawn), script._font())
    sphere = (237, 189, 107)  # the lit gold of the active site in the approved still
    gold_rows = [y for y in range(630) for x in range(0, 1200, 3)
                 if all(abs(saved.getpixel((x, y))[i] - sphere[i]) < 30 for i in range(3)) and not (
                     left <= x <= right + 40 and top <= y <= bottom)]
    assert len(gold_rows) > 600, len(gold_rows)
    assert max(gold_rows) < top - 40, (max(gold_rows), top)
    words = saved.crop((left, top, right, bottom)).convert("L")
    assert ImageStat.Stat(words).extrema[0][1] > 240  # the wordmark is drawn in near-white


HERO_FILES = {  # MAIN 16's approved stills, 20 Dec 2026, with the sha256s that came with them
    "hero-phone.webp": "04080100ae8364f03d4f2ac46af86d678d4ea2842b36002fd10b79ec2bdd6fbc",
    "hero-desktop.webp": "4296ebb7037f7edbbae32497a56d84cdeef9b8cb3a85071638d813ab3e485e3c",
    "hero-desktop-source.jpg": "cde946e8c9aede782c5c3f48cae027e2bf0955934a2f13bd0b770cc101b32a56",
}


def test_hero_is_the_approved_still_for_phone_and_desktop(on):
    for name, digest in HERO_FILES.items():
        assert hashlib.sha256((investors.GATE_DIR / name).read_bytes()).hexdigest() == digest, name
    from PIL import Image
    assert Image.open(investors.GATE_DIR / investors.HERO_PHONE).size == (780, 1040)
    assert Image.open(investors.GATE_DIR / investors.HERO_DESKTOP).size == (1442, 721)
    text = on.get(investors.PATH).text
    hero = re.search(r'<picture class="still">(.*?)</picture>', text, re.S).group(1)
    # INV2 (MAIN 16): the same approved files, carried in the page itself so the still paints with the page.
    desktop = investors._data_uri(investors.HERO_DESKTOP)
    phone = investors._data_uri(investors.HERO_PHONE)
    # INV2: the wide still also on a phone held on its side, so the caption stays off the gold there.
    assert ('<source media="(min-width: 900px), (orientation: landscape)" srcset="{}" width="1442" height="721">'
            .format(desktop)) in hero
    assert '<img src="{}" alt="{}"'.format(phone, html.escape(investors.PROTEIN_ALT, quote=True)) in hero
    assert 'width="780" height="1040"' in hero
    assert "inv-still" not in text and "data-backbone" not in text  # no drawn still and no backbone line
    assert re.search(r'<div class="live" id="inv-live" aria-hidden="true"></div>', text)


def _hero_attrs():
    """The hero's data-* attributes as the gate draws them (INV2: the live view's colours and the gold's size)."""
    tag = re.search(r'<div class="hero" id="inv-hero"([^>]*)>', investors.gate_html()).group(1)
    return {k: html.unescape(v) for k, v in re.findall(r'\s(data-[a-z]+)="([^"]*)"', tag)}


def _harness(mode, tmp_path):
    import shutil
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    script = tmp_path / "view.js"
    script.write_text(investors.view_js(), encoding="utf-8")
    run = subprocess.run([node, str(ROOT / "tests" / "investors_gate_harness.js"), str(script), mode,
                          json.dumps(_hero_attrs())],
                         capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_live_view_is_the_protein_pages_own_drawing_of_erbb2_with_845_in_gold(tmp_path):
    got = _harness("ok", tmp_path)
    assert got["beforeLoad"] == {"requests": 0, "scripts": 0}  # the still paints first; nothing outside before
    assert got["requests"] == [investors.model_base() + ".cif"]
    assert got["scripts"] == [investors.GATE_ROUTE + investors.shape3d.LIBRARY_FILE.name]
    assert got["format"] == "cif" and got["background"] == investors.HERO_BG
    assert got["cartoon"] == {"opacity": 0.55, "site": "#E9B45B", "rest": "#A7AFBA"}  # "Show on the shape"
    assert got["sphere"] == {"resi": [investors.SITE_RESIDUE], "color": "#E9B45B"}
    # INV2 (MAIN 16): then the gate's own colours, as the approved still, solid: these are what the reader sees.
    assert got["finalCartoon"] == {"color": investors.LIVE_RIBBON}
    assert got["finalSphere"] == {"resi": [investors.SITE_RESIDUE], "color": investors.LIVE_GOLD}
    assert got["ground"] == [investors.HERO_BG, 1]
    assert got["gold"] == str(investors.SITE_RESIDUE) and got["handed"] is True
    # INV4 (MAIN 16, 20 Dec 2026): it turns by itself in the gate's own frame loop, no longer 3Dmol.js's spin().
    assert got["spin"] == [] and len(got["views"]) > 10
    # One drawing: the gate's script carries the protein page's code, not a second one.
    view = investors.view_js()
    for part in ("function paint(v,g){", "function draw(", "function fit(v,sel,share){"):
        assert view.count(part) == 1 and part in investors.shape3d.VIEW_TEMPLATE.read_text(encoding="utf-8"), part


def test_if_the_model_fails_the_still_stays(tmp_path):
    got = _harness("fail", tmp_path)
    assert got["handed"] is False and got["liveLeft"] == 0


def test_reduced_motion_keeps_the_still_and_asks_for_nothing(tmp_path):
    got = _harness("reduce", tmp_path)
    assert got["requests"] == [] and got["scripts"] == [] and got["handed"] is False


def test_film_is_served_from_the_public_bucket_with_the_pinned_files(on):
    pin = investors._film_pin
    assert pin["bucket"] == "moonlight-clues-data"
    assert pin["files"]["720p"]["sha256"] == "b9aaea1c7e9ffa5c7f5e93dab5e40db005d3248210f522a0b346d028e9fb94f5"
    assert pin["files"]["1080p"]["sha256"] == "ca637470344279d71a10e6aee35ecfb91b50bc761c9250e3019573e0d3ad5340"
    text = on.get(investors.PATH).text
    assert ('data-small="https://storage.googleapis.com/moonlight-clues-data/investors/film/for-scientists-720p.mp4"'
            in text)
    assert ('data-large="https://storage.googleapis.com/moonlight-clues-data/investors/film/for-scientists-1080p.mp4"'
            in text)
    view = (investors.GATE_DIR / "view.js").read_text(encoding="utf-8")
    assert "innerWidth<760" in view and "playsinline" in view


# ---- the password ------------------------------------------------------------------------------------------------

def test_hash_is_salted_scrypt_and_only_the_right_password_matches():
    stored = investors.make_hash(PASSWORD)
    assert stored.startswith("scrypt$16384$8$1$")
    assert stored != investors.make_hash(PASSWORD)  # a new salt each time
    assert investors.check_password(PASSWORD, stored)
    assert not investors.check_password(PASSWORD + " ", stored)
    assert not investors.check_password("", stored)
    assert not investors.check_password(PASSWORD, "")
    assert not investors.check_password(PASSWORD, hashlib.sha256(PASSWORD.encode()).hexdigest())  # plain SHA-256
    weak = "scrypt$1024$8$1${}${}".format(base64.b64encode(SALT).decode(), base64.b64encode(b"x" * 32).decode())
    assert not investors.check_password(PASSWORD, weak)  # too cheap to stand


def test_hash_script_takes_no_argument_and_prompts_hidden(tmp_path):
    src = (ROOT / "scripts" / "investors_hash.py").read_text(encoding="utf-8")
    assert "getpass.getpass(" in src and "argparse" not in src
    r = subprocess.run(["python3", str(ROOT / "scripts" / "investors_hash.py"), "secret"], capture_output=True,
                       text=True, timeout=60)
    assert r.returncode == 2 and r.stdout == ""
    import importlib.util
    spec = importlib.util.spec_from_file_location("investors_hash", ROOT / "scripts" / "investors_hash.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert investors.check_password(PASSWORD, mod.make_hash(PASSWORD))


def test_right_password_sets_a_signed_http_only_secure_cookie(on):
    r = _enter(on)
    assert r.status_code == 303 and r.headers["location"] == investors.PATH
    cookie = r.headers["set-cookie"]
    assert cookie.startswith("__Secure-moonlight-investors=v1.")
    for part in ("HttpOnly", "Secure", "SameSite=Lax", "Path=/investors"):  # INV3: no Max-Age, a session cookie
        assert part in cookie, part
    assert r.headers["cache-control"] == "no-store"
    assert PASSWORD not in r.text and PASSWORD not in str(r.headers)


def test_wrong_password_shows_the_gate_again_with_no_new_words(on):
    r = _enter(on, password="not it")
    assert r.status_code == 401 and "set-cookie" not in r.headers
    assert 'aria-invalid="true"' in r.text
    assert r.text.replace(' aria-invalid="true"', "") == investors.gate_html()
    assert "not it" not in r.text


def test_wrong_attempts_are_limited_before_any_hashing(on, monkeypatch):
    for _ in range(investors.PER_ADDRESS):
        assert _enter(on, password="wrong").status_code == 401
    calls = []
    real = investors.check_password
    monkeypatch.setattr(investors, "check_password", lambda *a: calls.append(1) or real(*a))
    r = _enter(on)  # even the right one, from this address, for 15 minutes
    assert r.status_code == 429 and not calls and "set-cookie" not in r.headers


def test_limiter_counts_per_address_and_in_all_and_forgets_after_15_minutes():
    lim = investors.Limiter(per_address=2, overall=3, window=900)
    lim.wrong("a", at=0)
    lim.wrong("a", at=1)
    assert lim.blocked("a", at=2) and not lim.blocked("b", at=2)
    lim.wrong("b", at=3)
    assert lim.blocked("c", at=4)  # three in all
    assert not lim.blocked("a", at=905) and not lim.blocked("c", at=905)


def test_gate_referrer_lets_browsers_send_the_sites_own_origin(on):
    # With "no-referrer", browsers send "Origin: null" on the form's POST and the strict check refuses every sign-in
    # (Sidha found this on Android, iPhone and desktop Chrome, 20 Dec 2026). "same-origin" sends the site's own
    # origin to the site and nothing to anyone else.
    for text in (on.get(investors.PATH).text, _enter(on, password="not it").text):
        policies = re.findall(r'<meta name="referrer" content="([^"]*)">', text)
        assert policies == ["same-origin"], policies


def test_a_form_with_a_null_origin_is_still_refused(on):
    r = _enter(on, origin="null")
    assert r.status_code == 403 and "set-cookie" not in r.headers


def test_a_form_from_the_sites_own_origin_signs_in(on):
    r = _enter(on, origin="https://moonlightclues.com", host="moonlightclues.com")
    assert r.status_code == 303 and investors.COOKIE_NAME in r.headers["set-cookie"]


def test_outside_links_still_send_no_referrer(on):
    gate = on.get(investors.PATH).text
    assert '<a class="catalog" href="{}" rel="noopener noreferrer">'.format(
        html.escape(investors.CATALOG_URL, quote=True)) in gate
    page = _get(on, investors.PATH, _signed_in(on)).text
    for text in (gate, page):
        for tag in re.findall(r'<a [^>]*href="https?://[^"]*"[^>]*>', text):
            assert 'rel="noopener noreferrer"' in tag, tag
    assert BOOK in page


def test_a_form_from_another_site_or_too_big_is_refused(on):
    assert _enter(on, origin="https://elsewhere.example").status_code == 403
    assert _enter(on, origin="http://testserver").status_code == 303
    r = on.post(investors.PATH, data={"password": "x" * 5000})
    assert r.status_code == 400 and "set-cookie" not in r.headers


def test_without_a_session_secret_nobody_comes_in(on, monkeypatch):
    monkeypatch.delenv(investors.SECRET_SETTING)
    r = _enter(on)
    assert r.status_code == 503 and "set-cookie" not in r.headers


# ---- the session and the page ------------------------------------------------------------------------------------

def test_page_shows_only_with_a_good_session(on):
    jar = _signed_in(on)
    r = _get(on, investors.PATH, jar)
    assert r.status_code == 200 and FAKE["cover"] in r.text and investors.DOOR_TITLE not in r.text
    assert r.headers["cache-control"] == "no-store" and r.headers["x-robots-tag"] == "noindex, nofollow"
    gate = _get(on, investors.PATH)
    assert FAKE["cover"] not in gate.text and investors.DOOR_TITLE in gate.text
    value = jar[investors.COOKIE_NAME]
    for bad in (value[:-1] + ("0" if value[-1] != "0" else "1"), "v1.9999999999." + "0" * 64, "", "nonsense"):
        assert FAKE["cover"] not in _get(on, investors.PATH, {investors.COOKIE_NAME: bad}).text


def test_session_ends_after_one_hour():  # INV3 (MAIN 16): one hour, was seven days
    os.environ[investors.SECRET_SETTING] = SECRET
    os.environ[investors.HASH_SETTING] = investors.make_hash(PASSWORD, salt=SALT)
    try:
        value = investors.new_session(at=1_000_000_000)
        assert investors.session_ok(value, at=1_000_000_000 + 59 * 60)
        assert not investors.session_ok(value, at=1_000_000_000 + 60 * 60)
    finally:
        del os.environ[investors.SECRET_SETTING], os.environ[investors.HASH_SETTING]


def test_a_new_password_or_a_new_secret_signs_everyone_out(on, monkeypatch):
    jar = _signed_in(on)
    monkeypatch.setenv(investors.HASH_SETTING, investors.make_hash("another made-up password"))
    assert FAKE["cover"] not in _get(on, investors.PATH, jar).text
    monkeypatch.setenv(investors.HASH_SETTING, investors.make_hash(PASSWORD, salt=SALT))
    assert FAKE["cover"] in _get(on, investors.PATH, jar).text
    monkeypatch.setenv(investors.SECRET_SETTING, "t" * 48)
    assert FAKE["cover"] not in _get(on, investors.PATH, jar).text


def test_pdfs_and_page_return_the_gate_without_a_session(on):
    for path in (investors.PATH + "/deck.pdf", investors.PATH + "/study.pdf"):
        r = _get(on, path)
        assert r.status_code == 401 and r.headers["content-type"].startswith("text/html")
        assert investors.DOOR_TITLE in r.text and b"%PDF" not in r.content
        assert r.headers["cache-control"] == "no-store"


def test_pdfs_with_a_session(on):
    jar = _signed_in(on)
    deck = _get(on, investors.PATH + "/deck.pdf", jar)
    assert deck.status_code == 200 and deck.content == DECK and deck.headers["content-type"] == "application/pdf"
    assert deck.headers["content-disposition"] == 'attachment; filename="Fake deck.pdf"'
    assert deck.headers["cache-control"] == "no-store"
    study = _get(on, investors.PATH + "/study.pdf", jar)
    assert study.status_code == 200 and study.content == STUDY
    assert study.headers["content-disposition"] == 'inline; filename="fake_study.pdf"'


def test_open_page_has_every_part_and_the_booking_link_from_the_environment(on):
    text = _get(on, investors.PATH, _signed_in(on)).text
    for key in ("top_open", "cover", "today_heading", "today_live", "who", "pays_heading", "round_heading",
                "book_button", "book_under", "deck_button", "deck_under", "readers_data", "contact_name"):
        assert FAKE[key] in text, key
    for line in FAKE["round"] + FAKE["small_print"]:
        assert line in text
    assert text.count('href="{}" target="_blank" rel="noopener noreferrer"'.format(BOOK)) == 2
    assert 'href="/investors/deck.pdf"' in text and 'href="/investors/study.pdf"' in text
    assert FAKE["top_closed"] not in text and FAKE["closed_line"] not in text


@pytest.mark.parametrize("value", ["", "http://booking.example.invalid/x", "javascript:alert(1)", "https://a b"])
def test_without_a_good_booking_link_there_are_no_booking_buttons(on, monkeypatch, value):
    monkeypatch.setenv(investors.BOOKING_SETTING, value)
    text = _get(on, investors.PATH, _signed_in(on)).text
    assert FAKE["book_button"] not in text and 'target="_blank"' not in text
    assert FAKE["deck_button"] in text


def test_closed_from_7_february_ist(on, monkeypatch):
    assert investors.CLOSES_AT.isoformat() == "2027-02-06T18:30:00+00:00"
    jar = _signed_in(on)
    monkeypatch.setattr(investors, "now", lambda: CLOSED_AT - datetime.timedelta(seconds=1))
    assert FAKE["top_open"] in _get(on, investors.PATH, jar).text
    monkeypatch.setattr(investors, "now", lambda: CLOSED_AT)
    text = _get(on, investors.PATH, jar).text
    for key in ("top_closed", "cover", "today_heading", "who", "closed_line", "readers_data", "contact_email"):
        assert FAKE[key] in text, key
    for key in ("top_open", "book_button", "deck_button", "pays_heading", "round_heading"):
        assert FAKE[key] not in text, key
    for line in FAKE["round"] + FAKE["small_print"] + FAKE["pays"]:
        assert line not in text
    assert BOOK not in text and "deck.pdf" not in text
    assert _get(on, investors.PATH + "/deck.pdf", jar).status_code == 404
    assert _get(on, investors.PATH + "/study.pdf", jar).status_code == 200


def test_missing_or_broken_page_json_shows_the_gate(on, private):
    jar = _signed_in(on)
    (private / "page.json").write_text("{not json", encoding="utf-8")
    investors.clear_cache()
    r = _get(on, investors.PATH, jar)
    assert investors.DOOR_TITLE in r.text
    (private / "page.json").unlink()
    investors.clear_cache()
    assert investors.DOOR_TITLE in _get(on, investors.PATH, jar).text
    assert _get(on, investors.PATH + "/deck.pdf", jar).status_code == 401


def test_only_the_two_named_pdfs_can_be_served(on, private):
    words = dict(FAKE, deck_file="../page.json")
    assert investors.private_file(words, "deck") is None
    assert investors.private_file(dict(FAKE, study_file="page.json"), "study") is None
    assert investors.private_file(FAKE, "study") == private / "study.pdf"


# ---- nothing private in the repo or the image (Shreshth's condition 4) ---------------------------------------------

# sha256 of the private files as approved on 20 Dec 2026. A digest says nothing of what a file holds.
PRIVATE_SHA256 = {
    "cc5bc44c7403d85314fae2cdeb376dff84b7b6bada0da9921959f132f00244c0",  # page.json
    "8ca663b9cd5b13c36a116a35fd47ee647685c997823661f5429bec30c4fffd8b",  # deck.pdf
    "8e080ed6c2a28b4c598df2583b0fe53e7527d103196535a340df82945857dbe8",  # study.pdf
}
FILM_SHA256 = {f["sha256"] for f in investors._film_pin["files"].values()}
FILM_BYTES = {f["bytes"] for f in investors._film_pin["files"].values()}
BOOKING_PATTERNS = re.compile(r"calendar\.app\.google|calendar\.google\.com/calendar/(u/\d+/)?appointments|"
                              r"calendly\.com/|cal\.com/[a-z]|zcal\.co/|savvycal\.com/", re.I)


def _tracked():
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True, check=True).stdout
    return [ROOT / p for p in out.decode("utf-8").split("\0") if p]


def _docker_context():
    """The files a docker build sends: .dockerignore starts with * and lets named paths back in."""
    rules = []
    for line in (ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            rules.append(line)
    import fnmatch

    def kept(rel):
        keep = True
        for rule in rules:
            back = rule.startswith("!")
            pat = rule[1:] if back else rule
            pat = pat.strip("/")
            hit = fnmatch.fnmatch(rel, pat) or fnmatch.fnmatch(rel, pat + "/*") or rel.startswith(pat + "/")
            if hit:
                keep = back
        return keep
    return [p for p in _tracked() if p.is_file() and kept(p.relative_to(ROOT).as_posix())]


def test_no_private_file_is_in_the_repo_or_the_build_context():
    files = [p for p in _tracked() if p.is_file()]
    context = set(_docker_context())
    assert context, "the build context came out empty"
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        assert not (re.search(r"investor", rel, re.I) and p.name in ("page.json", "deck.pdf", "study.pdf")), rel
        if p.name.lower().endswith((".mp4", ".mov", ".m4v", ".webm")):  # the film lives in the bucket, not here
            assert "for-scientists" not in p.name and p.stat().st_size not in FILM_BYTES, rel
            assert hashlib.sha256(p.read_bytes()).hexdigest() not in FILM_SHA256, rel
        if p.stat().st_size < 60_000_000:
            assert hashlib.sha256(p.read_bytes()).hexdigest() not in PRIVATE_SHA256, rel


def test_the_image_never_reads_the_private_bucket():
    # The build never touches the bucket: the Dockerfile and .dockerignore do not name it, and
    # the only place cloudbuild.yaml names it is the Deploy step's mount (see the next test).
    for name in ("Dockerfile", ".dockerignore", "deploy/cloudbuild.yaml"):
        path = ROOT / name
        if path.exists():
            text = path.read_text(encoding="utf-8")
            assert "investors-private" not in text and "moonlight-investors" not in text, name
    build = _cloudbuild()
    for step in build["steps"]:
        words = " ".join(step.get("args", []))
        if step["id"] != "Deploy":
            assert "investors" not in words.lower(), step["id"]
        assert "gsutil" not in words and "gcloud storage" not in words and "gcsfuse" not in words, step["id"]


INVESTORS_FLAGS = (
    "--execution-environment=gen2",
    "--add-volume=name=investors-private,type=cloud-storage,bucket=moonlight-investors-private,readonly=true",
    "--add-volume-mount=volume=investors-private,mount-path=/investors-private",
    "--update-secrets=INVESTORS_PASSWORD_HASH=INVESTORS_PASSWORD_HASH:latest,"
    "INVESTORS_SESSION_SECRET=INVESTORS_SESSION_SECRET:latest,INVESTORS_BOOKING_URL=INVESTORS_BOOKING_URL:latest",
)


def _cloudbuild():
    text = (ROOT / "cloudbuild.yaml").read_text(encoding="utf-8")
    return json.loads("\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#")))


def _deploy_command():
    step = {s["id"]: s for s in _cloudbuild()["steps"]}["Deploy"]
    lines = [line for line in step["args"][1].splitlines() if line.startswith("gcloud ")]
    assert len(lines) == 1  # one command, so one revision
    return lines[0].split()


def test_every_deploy_states_the_mount_and_the_three_secrets():
    # Shreshth, 20 Dec 2026: the Cloud Build deploy keeps the mount and the three secret
    # settings on every future deploy. Each flag adds or replaces by name (gcloud keys a volume
    # by its name and a mount by its path), so a deploy that finds them in place changes
    # nothing, and one that finds them gone puts them back, in the same single revision.
    words = _deploy_command()
    assert words[:5] == ["gcloud", "run", "services", "update", "$_SERVICE_NAME"]
    for flag in INVESTORS_FLAGS:
        assert words.count(flag) == 1, flag
    # The mount uses the volume it names, read-only, at the folder the code reads.
    assert investors.DEFAULT_PRIVATE_DIR == "/investors-private"
    assert "readonly=true" in INVESTORS_FLAGS[1] and "mount-path=" + investors.DEFAULT_PRIVATE_DIR in INVESTORS_FLAGS[2]
    secrets = dict(pair.split("=", 1) for pair in INVESTORS_FLAGS[3].split("=", 1)[1].split(","))
    assert set(secrets) == {investors.HASH_SETTING, investors.SECRET_SETTING, investors.BOOKING_SETTING}
    assert all(secrets[name] == name + ":latest" for name in secrets)


def test_no_deploy_takes_them_away_or_turns_the_page_on():
    text = (ROOT / "cloudbuild.yaml").read_text(encoding="utf-8")
    for banned in ("--clear-volumes", "--remove-volume", "--clear-volume-mounts", "--remove-volume-mount",
                   "--clear-secrets", "--remove-secrets", "--set-secrets", "--execution-environment=gen1",
                   "services replace", "--set-env-vars", investors.SETTING):
        assert banned not in text, banned
    for name in ("deploy/service.yaml", "deploy/mcp-service.yaml"):
        assert investors.SETTING not in (ROOT / name).read_text(encoding="utf-8"), name
    # The MCP service and the alerts jobs get no investors settings.
    for step in _cloudbuild()["steps"]:
        if step["id"] != "Deploy":
            assert "INVESTORS_" not in " ".join(step.get("args", [])), step["id"]


def test_no_booking_link_is_in_the_repo():
    for p in _tracked():
        if not p.is_file() or p.stat().st_size > 5_000_000 or p.suffix in (".sqlite", ".webp", ".png", ".pdf",
                                                                             ".woff2", ".gz", ".parquet"):
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        assert not BOOKING_PATTERNS.search(text), p.relative_to(ROOT).as_posix()


CHECK_DIR = os.environ.get("INVESTORS_PRIVATE_CHECK_DIR", "").strip()


def _private_shingles(words, size=6):
    """Every run of `size` words in the page's own text, less any run that is also in the gate's public words
    (the cover sentence is on both, by design)."""
    public = " ".join(GATE_WORDS).lower()
    out = set()

    def strings(v):
        if isinstance(v, str):
            yield v
        elif isinstance(v, list):
            for x in v:
                yield from strings(x)
        elif isinstance(v, dict):
            for x in v.values():
                yield from strings(x)
    for s in strings(words):
        toks = re.findall(r"\S+", s.lower())
        for i in range(len(toks) - size + 1):
            run = " ".join(toks[i:i + size])
            if run not in public:
                out.add(run)
    return out


@pytest.mark.skipif(not CHECK_DIR, reason="set INVESTORS_PRIVATE_CHECK_DIR to a local copy of the private folder")
def test_the_page_words_are_nowhere_in_the_repo_or_the_build_context():
    folder = pathlib.Path(CHECK_DIR)
    words = json.loads((folder / "page.json").read_text(encoding="utf-8"))
    runs = _private_shingles(words)
    assert len(runs) > 50
    digests = {hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir() if p.is_file()}
    found = []
    for p in _tracked():
        if not p.is_file() or p.stat().st_size > 60_000_000:
            continue
        body = p.read_bytes()
        assert hashlib.sha256(body).hexdigest() not in digests, p
        try:
            text = " ".join(re.findall(r"\S+", body.decode("utf-8").lower()))
        except UnicodeDecodeError:
            continue
        hits = [r for r in runs if r in text]
        if hits:
            found.append((p.relative_to(ROOT).as_posix(), hits[:3]))
    assert not found, found
