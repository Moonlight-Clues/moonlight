"""Ticket SRCH1. One search, no empty page.

EXAMPLE (each line below is a test; saved files only, no network):
- Home page: the header shows no search icon (the page's own box is the search), with every switch on or off.
- Every other page (ONE_SEARCH_ENABLED on): the header's search icon opens a search box in the header itself,
  without leaving the page. The box's label is "Search diseases, medicines and proteins" and its placeholder
  "Type a name" (HP-4's signed words, H4 and H5; the label without "proteins" while protein pages are off, as
  HP-4's home does, H4_NO_PROTEINS). No new words.
- Enter or the Search button goes to /search?q=... (a plain GET form). Escape closes the box. Focus moves into
  the box on open and back to the icon on close.
- It works by keyboard and screen reader: the icon is named "Search", says whether the box is open
  (aria-expanded), the box is a role="search" form, the input has the label. Phone and desktop, day and night.
- Without JavaScript the icon is a plain link to the home page (href="/").
- /search with nothing typed (no q, q empty, q only spaces) redirects (302) to the home page.
  /search?q=... is unchanged, including its nothing-found page, which keeps a filled search box.
  With ONE_SEARCH_ENABLED off /search is still the plain 404.
- Nothing prints: PRT3's print rules hide the icon and the box.
- Weight: before the icon is tapped, a page grows by no more than 1 KB (header + header CSS, raw and gzipped).
- In a real browser (needs node with playwright): the box opens and closes, focus goes in and back,
  Escape closes, Enter and the button go to /search?q=, at 390 and 1280 px, day and night, with 44 px targets.
"""

import gzip
import json
import pathlib
import re
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from moonlight import api, home_page, one_search, site_chrome

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_header_footer_hp1 as hp1  # noqa: E402
from test_header_footer_hp1 import (built, every_page, medicines_file, switches, with_disease_pages,  # noqa: E402,F401
                                    _node, _probe, _the)
import test_one_search_hp3 as hp3  # noqa: E402
import chrome  # noqa: E402  (ticket CHROME1: tests/chrome.py)

pytestmark = hp1.pytestmark
ROOT = pathlib.Path(__file__).resolve().parent.parent
PROBE = ROOT / "tests" / "srch1" / "probe.js"
ONE = site_chrome.ONE_SEARCH_SETTING
LABEL = "Search diseases, medicines and proteins"   # HP-4's H4
LABEL_NO_PROTEINS = "Search diseases and medicines"  # HP-4's H4_NO_PROTEINS
PLACEHOLDER = "Type a name"                          # HP-4's H5
ICON = re.compile(r'<a class="search-btn" href="/" aria-label="Search">')

# What main drew for the header and its CSS with the search button on (measured at 2a94778, before SRCH1).
OLD_HEADER_BYTES, OLD_HEADER_CSS_BYTES, OLD_GZIP_BYTES = 1155, 2196, 1312


def _client(monkeypatch):
    monkeypatch.setattr(api, "_one_search", hp3.small_names())
    one_search.forget_everything()
    return TestClient(api.app, follow_redirects=False)


# ---------------------------------------------------------- the icon: where it is and where it goes

@pytest.mark.parametrize("on", [(), (ONE,), (ONE, home_page.SETTING)])
def test_the_home_page_header_has_no_search_icon(switches, monkeypatch, on):
    switches(*on)
    assert "search-btn" not in site_chrome.header(home=True)
    home = _client(monkeypatch).get("/").text
    header = _the("header", "site-header", home)
    assert "search-btn" not in header and "<script" not in header
    # HP-4's home draws its own tagline words (H1), so the tagline is set aside
    assert re.sub(r'<p class="tagline">.*?</p>', "", header) == re.sub(r'<p class="tagline">.*?</p>', "",
                                                                       site_chrome.header(home=True))


def test_the_home_page_header_is_the_file_with_the_switch_on(switches):
    """With every switch off the home page is the file byte for byte (HP-1); the icon never changes that."""
    switches(ONE)
    assert site_chrome.header(home=True) == site_chrome.parts()["header"]


def test_every_other_page_has_one_icon_with_the_switch_on_and_none_off(switches, monkeypatch):
    for name, page in every_page(monkeypatch).items():
        assert "search-btn" not in _the("header", "site-header", page), name
    switches(ONE)
    for name, page in every_page(monkeypatch).items():
        header = _the("header", "site-header", page)
        assert len(ICON.findall(header)) == (0 if name == "home" else 1), name
        assert header.count("search-btn") == (0 if name == "home" else 1), name


def test_without_javascript_the_icon_is_a_plain_link_to_the_home_page(switches):
    switches(ONE)
    header = site_chrome.header()
    icon = ICON.search(header)
    assert icon and 'href="/"' in icon.group(0)
    anchor = re.search(r'<a class="search-btn"[^>]*>', header).group(0)
    assert "role=" not in anchor and "aria-expanded" not in anchor and "onclick" not in anchor  # the script adds them
    assert 'href="/search"' not in header
    assert header.count("<form") == 0  # the box is made when the icon is tapped, not before


def test_the_icon_keeps_its_place_after_guide_and_before_the_theme_button(switches):
    """CHROME1: the header's order is tests/chrome.py's (HEADER_PIECES: wordmark, Guide, the icon, the sun/moon
    button), checked in tests/test_chrome.py; the header drawn with the switch on is exactly those pieces."""
    switches(ONE)
    assert site_chrome.header() == chrome.header(search=chrome.SEARCH_LABELS["no_proteins"])
    assert list(chrome.HEADER_PIECES).index("guide") < list(chrome.HEADER_PIECES).index("search") \
        < list(chrome.HEADER_PIECES).index("theme")


# ---------------------------------------------------------- the box: words, keys and focus (the script's text)

def _script(header):
    found = re.findall(r"<script>(.*?)</script>", header, re.S)
    assert len(found) == 1
    return found[0]


def test_the_boxes_words_are_hp4s_signed_words_and_the_form_goes_to_search(switches, monkeypatch):
    switches(ONE)
    script = _script(site_chrome.header())
    assert LABEL_NO_PROTEINS in script and PLACEHOLDER in script  # protein pages are off here
    assert 'f.action="/search"' in script
    assert 'role' in script and 'search' in script
    assert "maxlength" in script and str(one_search.QUERY_LONGEST) in script
    assert home_page.H4 == LABEL and home_page.H5 == PLACEHOLDER and home_page.H4_NO_PROTEINS == LABEL_NO_PROTEINS
    assert home_page.H6 == "Search"  # the button's word


def test_the_label_leaves_out_proteins_while_protein_pages_are_off(switches, monkeypatch):
    switches(ONE)
    monkeypatch.delenv("PROTEIN_PAGES_ENABLED", raising=False)
    off = _script(site_chrome.header())
    assert LABEL_NO_PROTEINS in off and LABEL not in off
    monkeypatch.setenv("PROTEIN_PAGES_ENABLED", "1")
    on = _script(site_chrome.header())
    assert LABEL in on and LABEL_NO_PROTEINS not in on


def test_the_script_handles_open_close_escape_and_focus(switches):
    switches(ONE)
    script = _script(site_chrome.header())
    for piece in ("aria-expanded", "Escape", ".focus()", "preventDefault", "role"):
        assert piece in script, piece
    assert "fetch(" not in script and "XMLHttpRequest" not in script  # nothing is asked of the network by the box


def test_nothing_prints_prt3s_rules_hide_the_icon_and_the_box():
    css = site_chrome.parts()["header_css"]
    assert "@media print{.site-nav,.hs{display:none!important}}" in css    # the icon (HP-1) and the box


def test_the_box_has_its_own_44px_rules_and_a_gold_focus_ring():
    css = site_chrome.parts()["header_css"]
    assert ".hs *{min-height:44px;" in css and ".hs button{" in css and "#E9B45B" in css
    assert ".hs :focus-visible" in css and "outline:3px solid #E9B45B" in css


# ---------------------------------------------------------- weight

def test_the_page_weight_before_the_icon_is_tapped_grows_by_no_more_than_1_kb(switches):
    switches(ONE)
    header, css = site_chrome.header(), site_chrome.parts()["header_css"]
    raw = len(header.encode()) + len(css.encode())
    grown = raw - (OLD_HEADER_BYTES + OLD_HEADER_CSS_BYTES)
    assert grown <= 1024, f"header + header CSS grew by {grown} bytes"
    zipped = len(gzip.compress((header + css).encode(), 9)) - OLD_GZIP_BYTES
    assert zipped <= 1024, f"gzipped, grew by {zipped} bytes"


def test_the_box_rules_are_in_every_page_once(switches, monkeypatch, with_disease_pages):
    switches(ONE)
    for name, page in every_page(monkeypatch).items():
        assert page.count("/* SRCH1 */") == 1, name


# ---------------------------------------------------------- /search with nothing typed

@pytest.mark.parametrize("address", ["/search", "/search?q=", "/search?q=%20%20", "/search?q=+&all=diseases",
                                     "/search?all=medicines"])
def test_search_with_nothing_typed_redirects_with_302_to_the_home_page(switches, monkeypatch, address):
    switches(ONE)
    answer = _client(monkeypatch).get(address)
    assert answer.status_code == 302, address
    assert answer.headers["location"] == "/"


def test_search_with_nothing_typed_is_still_the_404_while_the_switch_is_off(switches, monkeypatch):
    answer = _client(monkeypatch).get("/search")
    assert answer.status_code == 404
    assert _client(monkeypatch).get("/search?q=").status_code == 404


def test_search_with_words_is_unchanged_including_the_nothing_found_page(switches, monkeypatch):
    switches(ONE)
    client = _client(monkeypatch)
    found = client.get("/search?q=insulin")
    assert found.status_code == 200 and 'value="insulin"' in found.text
    none = client.get("/search?q=zzzz")
    assert none.status_code == 200
    assert 'value="zzzz"' in none.text            # the nothing-found page keeps a filled search box
    assert 'id="ix-q"' in none.text and 'action="/search"' in none.text
    assert "zzzz" in re.search(r'<p class="ix-none"[^>]*>(.*?)</p>', none.text).group(1)
    assert one_search.answer_page(hp3.small_names(), "") .count('id="ix-q"') == 1  # the page function is untouched


def test_the_search_page_carries_the_header_icon_too(switches, monkeypatch):
    switches(ONE)
    page = _client(monkeypatch).get("/search?q=zzzz").text
    assert ICON.search(_the("header", "site-header", page))


# ---------------------------------------------------------- in a real browser

def _browse(tmp_path, pages, widths=(390, 1280)):
    node = _node()
    files = {}
    for name, page in pages.items():
        f = tmp_path / f"{name}.html"
        f.write_text(page, encoding="utf-8")
        files[name] = str(f)
    cfg = tmp_path / "srch1.json"
    cfg.write_text(json.dumps({"pages": files, "widths": list(widths), "shots": None}))
    run = subprocess.run([node, str(PROBE), str(cfg)], capture_output=True, text=True, timeout=600, cwd=str(ROOT))
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_in_a_real_browser_the_box_opens_closes_and_goes_to_search(switches, monkeypatch, with_disease_pages, tmp_path):
    switches(ONE, home_page.SETTING)
    pages = every_page(monkeypatch)
    assert "disease" in pages
    seen = _browse(tmp_path, {"disease": pages["disease"], "medicine": pages["medicine"], "home": pages["home"]})
    for name, widths in seen.items():
        for width, modes in widths.items():
            for mode, m in modes.items():
                where = (name, width, mode)
                if name == "home":
                    assert m["icon"] is None, where
                    continue
                assert m["icon"]["width"] >= 44 and m["icon"]["height"] >= 44, where
                assert m["closedNoForm"], where                      # nothing drawn before the tap
                assert m["roleAfterLoad"] == "button" and m["expandedBefore"] == "false", where
                assert m["opened"]["expanded"] == "true" and m["opened"]["focusInInput"], where
                assert m["opened"]["label"] == LABEL_NO_PROTEINS and m["opened"]["placeholder"] == PLACEHOLDER, where
                assert m["opened"]["input"]["height"] >= 44 and m["opened"]["button"]["height"] >= 44, where
                assert m["opened"]["byEnterKey"] and m["opened"]["bySpaceKey"], where   # keyboard: Enter and Space
                assert m["opened"]["fits"] and m["opened"]["sameUrl"], where   # no leaving the page
                assert m["escape"]["closed"] and m["escape"]["focusOnIcon"] and m["escape"]["expanded"] == "false", where
                assert m["tapAgain"]["closed"] and m["tapAgain"]["focusOnIcon"], where
                assert m["enter"]["url"].endswith("/search?q=insulin"), where
                assert m["button"]["url"].endswith("/search?q=insulin"), where
                assert m["empty"]["url"].endswith("/search?q="), where  # the server answers that with its 302
                assert m["printHidden"], where
