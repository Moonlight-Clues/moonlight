"""Ticket HOME7 (option E of the HOME7S study): the way from the open site to the paid Direction Map.

EXAMPLE (each line is a test; saved files only, no network):
 a. PAID_TIER_URL not set, or not an https address: the home page and four other kinds of page are byte for byte as
    without it. (tests/test_home4.py's recordings hold the same pages to main.)
 b. Set: the home page has the band once, after "Or browse" and before "For example", its button to the paid site and its
    link to /sign-in there. Take the band, its CSS and the footer line out, and the page is the old one.
 c. Set: every kind of page has the footer line once, above "For AI Assistants", and nothing else on it changes.
 d. /investors never has it.
 e. No price, no "free", no other database's name in the words, and no address in the code.
 f. In a browser at 320, 390, 760 and 1440: from 760 px the button's centre is the card's; every new link is 44 px
    tall; the search box does not move; nothing scrolls sideways.
"""
import json
import pathlib
import re
import shutil
import subprocess

import pytest

import test_home3 as home3
import test_home4 as home4
from test_home4 import built, site  # noqa: F401  (fixtures)

from moonlight import add_page, api, investors, paid_tier, privacy_page, site_chrome

pytestmark = home4.pytestmark
ROOT = pathlib.Path(__file__).resolve().parent.parent
PAID = "https://paid.example.test"
LINE = ('  <div class="footer-note" style="margin-top:0">For research teams: '
        f'<a style="display:inline-flex;align-items:center;min-height:44px" href="{PAID}" rel="noopener">Direction Map</a>'
        ' · <a style="display:inline-flex;align-items:center;min-height:44px" '
        f'href="{PAID}/sign-in" rel="noopener">Customer sign in</a></div>\n')
WORDS = {"BAND_LABEL": "For research teams", "BAND_TITLE": "The Moonlight Direction Map",
         "BAND_LINE": "Direction of effect for 28,998 gene and disease pairs, for labs and companies. "
                      "Each answer says how sure it is.",
         "BAND_BUTTON": "See the Direction Map", "SIGN_IN": "Customer sign in", "FOOTER_LABEL": "For research teams:",
         "FOOTER_MAP": "Direction Map"}


@pytest.fixture
def drawn(site, monkeypatch):  # noqa: F811
    """drawn(address or None) -> {page address: page}, for nine kinds of page."""
    monkeypatch.setenv(site_chrome.AGENTS_PAGE_SETTING, "1")

    def draw(address):
        if address is None:
            monkeypatch.delenv(paid_tier.SETTING, raising=False)
        else:
            monkeypatch.setenv(paid_tier.SETTING, address)
        client = site(science=True, medicines=True)
        monkeypatch.setattr(api, "_corrections_page", None)  # it is drawn once, when the app starts
        disease = "/disease/" + api._pages.slug_of("MONDO_0004979")
        medicine = re.search(r'href="(/medicine/[^"]+)"', home3._home(client.get("/").text)).group(1)
        out = {}
        for page in ("/", disease, medicine, "/protein/erbb2", "/diseases", "/medicines", "/corrections",
                     privacy_page.PATH, add_page.PATH):
            got = client.get(page)
            assert got.status_code == 200, page
            out[page] = got.text
        return out
    return draw


# ------------------------------------------------------------------ a. off

@pytest.mark.parametrize("address", ["", "  ", "http://paid.example.test", "paid.example.test", "javascript:alert(1)",
                                     'https://x.test/"><script>', "https://"])
def test_a_off_or_not_https_every_page_is_byte_for_byte_as_before(drawn, address):
    before = drawn(None)
    assert not any("Direction Map" in page for page in before.values())
    assert drawn(address) == before


# ------------------------------------------------------------------ b and c. on

def test_b_the_band_stands_once_between_or_browse_and_for_example(drawn):
    home = drawn(PAID)["/"]
    section = home3._home(home)
    assert section.count('class="h3-card h3-map"') == 1
    assert re.findall(r'<h2 class="h3-lab[^"]*">([^<]*)</h2>', section) == ["Or browse", "For research teams", "For example"]
    band = paid_tier.band()
    assert re.findall(r'<a [^>]*href="([^"]*)" rel="noopener">([^<]*)</a>', band) == [
        (PAID + "/variants", "See the Variant Panel"),
        (PAID, "See the Direction Map"), (PAID + "/sign-in", "Customer sign in")]
    assert "target=" not in band and "<script" not in band
    assert f'<h3 class="h3-nm">{WORDS["BAND_TITLE"]}</h3><p class="h3-full">{WORDS["BAND_LINE"]}</p>' in band


def test_b_and_c_the_band_its_style_and_the_footer_line_are_all_that_is_new(drawn):
    before, after = drawn(None), drawn(PAID + "/")  # a slash at the end is dropped
    for page, text in after.items():
        assert text.count(LINE) == 1, page
        text = text.replace(LINE, "")
        if page == "/":
            for piece in (f"    {paid_tier.band()}\n", paid_tier.CSS):
                assert text.count(piece) == 1
                text = text.replace(piece, "")
        assert text == before[page], page


def test_c_the_line_stands_between_the_links_and_the_assistants_line(drawn):
    for page, text in drawn(PAID).items():
        footer = text[text.index('<footer class="site-footer">'):]
        assert footer.index('href="/privacy"') < footer.index(LINE) < footer.index("For AI Assistants") \
            < footer.index('id="build-line"'), page


def test_c_the_line_is_there_without_the_assistants_line_too(monkeypatch):
    monkeypatch.setenv(paid_tier.SETTING, PAID)
    monkeypatch.delenv(site_chrome.AGENTS_PAGE_SETTING, raising=False)
    footer = site_chrome.footer("0123456789ab", "x", "26.12")
    assert footer.count(LINE) == 1 and footer.index(LINE) < footer.index('id="build-line"')


# ------------------------------------------------------------------ d. the investors pages

def test_d_the_investors_gate_never_has_it(monkeypatch):
    before = investors.gate_html()
    monkeypatch.setenv(paid_tier.SETTING, PAID)
    assert investors.gate_html() == before and "Customer sign in" not in before


# ------------------------------------------------------------------ e. the words

def test_e_the_words_are_the_tickets_and_say_no_price():
    assert {name: getattr(paid_tier, name) for name in WORDS} == WORDS
    said = " ".join(WORDS.values())
    assert not re.search(r"\bfree\b|[$€£₹]|\bUSD\b|price|Open Targets|ClinGen|Orphanet", said, re.I)


def test_e_the_address_is_nowhere_in_the_code():
    code = (ROOT / "moonlight" / "paid_tier.py").read_text(encoding="utf-8")
    assert "moonlightclues.com" not in code and code.count("https://") == 1  # the pattern an address must match


# ------------------------------------------------------------------ f. in a browser

BROWSER = r"""
const {chromium} = require("playwright"), fs = require("fs");
const pages = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
(async () => {
  const browser = await chromium.launch(), out = {};
  for (const w of [320, 390, 760, 1440]) for (const which of ["before", "after"]) {
    const page = await browser.newPage({viewport: {width: w, height: 900}});
    await page.route("**/*", r => r.request().url() === "https://moonlightclues.test/"
      ? r.fulfill({contentType: "text/html; charset=utf-8", body: pages[which]}) : r.abort());
    await page.goto("https://moonlightclues.test/", {waitUntil: "domcontentloaded"});
    (out[w] ??= {})[which] = await page.evaluate(() => {
      const R = q => [...document.querySelectorAll(q)].map(e => { const r = e.getBoundingClientRect();
        return {l: r.left, r: r.right, t: r.top, b: r.bottom, h: r.height}; });
      return {search: R(".search-box")[0], browse: R(".h3-br")[0], card: R(".h3-map")[0], links: R(".h3-map a"),
              foot: R('.site-footer a[rel="noopener"]'), over: document.documentElement.scrollWidth};
    });
    await page.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
"""


def test_f_in_a_browser(drawn, tmp_path):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    file = tmp_path / "pages.json"
    file.write_text(json.dumps({"before": drawn(None)["/"], "after": drawn(PAID)["/"]}), encoding="utf-8")
    run = subprocess.run([node, "-e", BROWSER, str(file)], capture_output=True, text=True, timeout=200)
    assert run.returncode == 0, run.stderr[-3000:]
    for width, got in json.loads(run.stdout).items():
        before, after = got["before"], got["after"]
        assert (after["search"], after["browse"], after["over"]) == (before["search"], before["browse"], before["over"]), width
        card, (variant, button, link) = after["card"], after["links"]
        assert all(e["h"] >= 43.9 for e in after["links"] + after["foot"]) and len(after["foot"]) == 2, width
        assert card["l"] < variant["l"] < variant["r"] < card["r"], width
        assert card["l"] < button["l"] < link["r"] < card["r"], width
        # beside the button, or whole under it where a phone's own font is wider
        assert abs(button["t"] - link["t"]) < 1 or link["t"] >= button["b"], width
        if int(width) >= 760:
            assert abs(button["t"] - link["t"]) < 1, width
            assert abs((button["t"] + button["b"]) - (card["t"] + card["b"])) < 2, width  # centred on the card


def _light(colour):
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    red, green, blue = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def test_the_lit_card_can_be_read_at_its_brightest_corner():
    """Its words stand at 4.5:1 or more on every colour of the light, the brightest first."""
    lights = re.search(r"radial-gradient\([^,]*,([^;]*)\);border", paid_tier.CSS).group(1)
    colours = re.findall(r"#[0-9A-F]{6}", lights)
    assert len(colours) == 3
    for colour in colours:
        for words in ("#FFFFFF", "#E9F0F2"):
            assert (_light(words) + 0.05) / (_light(colour) + 0.05) >= 4.5, (words, colour)
