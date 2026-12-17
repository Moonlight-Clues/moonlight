"""Ticket CHROME1. The one place the tests know the site's chrome: the header and the footer on every page.

Shreshth (8 Dec, 14:27 IST): "Footers will invariably change, this cannot be the process." A change to the header
or the footer (their words, links, order, CSS or the footer's script) is made in web/index.html and, in the tests,
here and in tests/test_chrome.py only. Every other test takes the chrome out first (without_chrome) or asks this
file for it, so the pages' own content is checked as strictly as before and the chrome is checked once.

What is here
    HEADER_PIECES, FOOTER_PIECES  each named piece of the header and the footer with its exact HTML, in page order.
                                  A {name} in a piece is a fact the page is drawn with (the Guide address, the build).
    THEME_BUTTON_CSS, HEADER_CSS, FOOTER_CSS, FOOTER_SCRIPT
                                  the chrome's CSS blocks and the footer's script, exactly as web/index.html has them
                                  (every page that carries web/index.html's CSS or script carries them too).
    header(...), footer(...)      the header and the footer put together from the pieces, for a page's facts.
    header_of(page), footer_of(page)
                                  a page's own header or footer, alone (there must be exactly one of each).
    without_chrome(page)          the page with the whole header and footer, their CSS and the footer's script
                                  taken out; each leaves one short marker where it was.
    check(page)                   the page's chrome is exactly the pieces' (for the facts it was drawn with).
    pinned(page), sha(page)       what a page-hash pin hashes: the page without its chrome, with the facts the chrome
                                  was drawn with, after check(page). A footer change never re-pins a page.
    VERSION_KEYS                  the one set of keys /api/version answers with (its fingerprint, Paper and
                                  Dataset addresses and release fill the footer).
    chrome_check_files()          the test files scripts/chrome_check.sh (make chrome-check) runs.
Nothing here asks the network.
"""

import ast
import hashlib
import html
import json
import pathlib
import re

# ---------------------------------------------------------------- the pieces, exactly as the pages carry them

# The sun/moon button (NV1), and the chrome's CSS and script, exactly as web/index.html has them.
THEME_BUTTON_CSS = (
    '.theme-btn{display:none;margin-left:auto;width:44px;height:44px;padding:0;align-items:center;'
    'justify-content:center;background:transparent;color:#F5F0E8;border:1px solid rgba(245,240,232,.45);'
    'border-radius:50%;cursor:pointer}.js .theme-btn{display:inline-flex}.theme-btn '
    '.ico-sun,html[data-mode=dark] .theme-btn .ico-moon{display:none}html[data-mode=dark] .theme-btn '
    '.ico-sun{display:block}.theme-btn:focus-visible{outline:3px solid #E9B45B;outline-offset:2px}'
    '.theme-btn{flex:none;min-width:44px;min-height:44px}/* MAIN 8 (HP-1): a full header row squeezes '
    'the words, never this 44 x 44 tap area */@media print{.theme-btn{display:none!important}}'
)
HEADER_CSS = (
    '/* Ticket HP-1: the shared header. Drawn on every page by moonlight/site_chrome.py: the wordmark '
    'links home, then "Guide", the search button (ONE_SEARCH_ENABLED) and the sun/moon button. Every '
    'target 44 px. */a.wordmark{color:#F5F0E8;text-decoration:none;display:inline-flex;'
    'align-items:center;min-height:44px}.site-nav{margin-left:auto;display:flex;align-items:center;'
    'gap:6px}.site-nav+.theme-btn{margin-left:0}.nav-link{display:inline-flex;align-items:center;'
    'justify-content:center;min-height:44px;min-width:44px;padding:0 8px;border-radius:9px;color:#F5F0E8;'
    'font-size:15px;font-weight:650;text-decoration:none}.nav-link:hover{text-decoration:underline;'
    'text-underline-offset:3px}.search-btn{display:inline-flex;width:44px;height:44px;flex:none;'
    'align-items:center;justify-content:center;color:#F5F0E8;border:1px solid rgba(245,240,232,.45);'
    'border-radius:50%}.nav-link:focus-visible,.search-btn:focus-visible,.hs :focus-visible{outline:3px '
    'solid #E9B45B;outline-offset:2px}@media print{.site-nav,.hs{display:none!important}}@media '
    '(max-width:380px){.site-header .brandline{gap:4px}.site-nav{gap:4px}.nav-link{padding:0 4px}'
    '.wordmark,a.wordmark{font-size:26px}}/* MAIN 8: at 380 px and under, tighter gaps and one wordmark '
    'size down, so the header stays one line to 320 px with every 44 x 44 target */@media '
    '(max-width:340px){.site-header .brandline{gap:2px}.site-nav{gap:2px}'
    '.wordmark,a.wordmark{font-size:24px}}/* MAIN 8: at 340 px and under, 2 px gaps and the wordmark one '
    'more size down: 16 px or more to spare at 320, as CI draws fonts a little wider */ /* SRCH1 */'
    '.hs{display:flex;gap:8px;padding-top:12px}.hs *{min-height:44px;font-size:16px;border-radius:9px}'
    '.hs input{flex:1;min-width:0;padding:0 12px;background:var(--paper);color:var(--navy);border:1px '
    'solid #F5F0E873}.hs button{padding:0 16px;font-weight:650;background:#E9B45B;color:#101F31;border:0}'
    ' /* HP-1 end */'
)
FOOTER_CSS = (
    '.footer-row{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;'
    'font-size:12px}\n'
    '.contact{color:var(--muted)}.contact a{user-select:text;-webkit-user-select:text}\n'
    '/* FTR2: the email and the MCP link keep a 44 px tap area as padding cancelled by a negative '
    'margin, so a line adds no space. */\n'
    '.site-footer .contact a,.site-footer .footer-ai a{display:inline;min-height:0;padding:16px 0;'
    'margin:-16px 0}.site-footer .footer-ai{margin-top:4px}\n'
    '.footer-note{margin-top:12px;color:var(--muted);font-size:11px}\n'
    '#paper-link{display:inline-block;min-width:44px;text-align:center}  /* MAIN 8 (HP-1): a 44 px wide '
    'tap area */\n'
    "/* Ticket FTR1 (screen only; print stays as it was). The footer's four links sit as one group on "
    'their own line under the note,\n'
    '   at every width, and wrap only as that group. One equal gap on each side of every dot: the dots '
    "are the flex gap's, and each link's\n"
    "   44 px tap area is padding cancelled by a negative margin, so it adds no space (Paper's old "
    'min-width did). Paper is centred in its 44 px like the others (it was inline-block, so its words '
    'sat at the top). */\n'
    '@media screen{.footer-links{display:flex;align-items:center;gap:0 .45em;white-space:nowrap}'
    '.footer-links a{padding:0 8px;margin:0 -8px}#paper-link{display:inline-flex;min-width:0;'
    'text-align:start}}\n'
    '.build-line{margin-top:4px;color:var(--muted);font-size:11px;min-height:0}\n'
    '.trials-checked-line{margin-top:2px;color:var(--muted);font-size:11px}'
)
FOOTER_SCRIPT = (
    "  /* Ticket 3.21. The footer's build line, filled from /api/version after load.\n"
    '     If the call fails the line stays empty: no error text. */\n'
    '  /* Ticket 3.50. The same answer carries the address of the published audit and the Open Targets '
    'release.\n'
    '     The "Paper" link is built here after "Corrections", the way the EU register link is (ticket '
    '3.41): no\n'
    '     address is written in this file. The release line (W35) shows on a disease page only, and only '
    'when a\n'
    '     release came; the home page shows nothing new. */\n'
    '  function readVersion() {\n'
    '  return fetch("/api/version").then(r => r.ok ? r.json() : null).then(v => {\n'
    '    if (v && typeof v.fingerprint === "string" && /^[0-9a-f]{12}$/.test(v.fingerprint))\n'
    '      byId("build-line").textContent = "Build " + v.fingerprint;\n'
    '    if (v && typeof v.paper_url === "string" && v.paper_url && !byId("paper-link")) {\n'
    '      const paper = document.createElement("a");\n'
    '      paper.id = "paper-link";\n'
    '      paper.href = v.paper_url;\n'
    '      paper.target = "_blank";\n'
    '      paper.rel = "noopener noreferrer";\n'
    '      paper.textContent = "Paper";\n'
    '      /* Ticket FTR2: "Paper & Dataset", one group; the Dataset link only when the answer carries '
    'its address. */\n'
    '      const group = document.createElement("span");\n'
    '      group.className = "paper-data";\n'
    '      group.append(paper);\n'
    '      if (typeof v.data_url === "string" && v.data_url) {\n'
    '        const data = document.createElement("a");\n'
    '        data.id = "data-link";\n'
    '        data.href = v.data_url;\n'
    '        data.target = "_blank";\n'
    '        data.rel = "noopener noreferrer";\n'
    '        data.textContent = "Dataset";\n'
    '        group.append(" & ", data);\n'
    '      }\n'
    '      (document.querySelector(".footer-links") || document.querySelector(".footer-note")).append(" '
    '· ", group);\n'
    '    }\n'
    '    if (v && typeof v.release === "string" && /^[0-9]{2}\\.[0-9]{2}$/.test(v.release)) '
    'openTargetsRelease = v.release;\n'
    '    paintRelease();\n'
    '  }).catch(() => {});\n'
    '  }\n'
    '  readVersion();\n'
)
THEME_BUTTON = (
    '<button type="button" class="theme-btn" aria-label="Switch to night view"><svg class="ico-moon" '
    'width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4 '
    '8 8 0 1 0 20 14.5Z"/></svg><svg class="ico-sun" width="22" height="22" viewBox="0 0 24 24" '
    'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true">'
    '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 '
    '1.4m0-14.2-1.4 1.4M6.3 17.7l-1.4 1.4"/></svg></button>'
)

SEARCH_GLYPH = ('<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
                'aria-hidden="true"><circle cx="11" cy="11" r="7.5"/><path d="m17 17 4.5 4.5"/></svg>')
# SRCH1: the search icon is a link home without scripts; its script opens a search box in the header. {label} is the
# box's label: SEARCH_LABELS["proteins"] while protein pages are on, otherwise SEARCH_LABELS["no_proteins"].
SEARCH_BUTTON = (
    '<a class="search-btn" href="/" aria-label="Search">' + SEARCH_GLYPH + '</a>'
    '<script>(function(){var a=document.currentScript.previousSibling,w=a.closest(".wrap"),'
    'f=document.createElement("form"),i;f.className="hs";f.action="/search";f.setAttribute("role","search");'
    "f.innerHTML='<input name=q type=search maxlength=100 aria-label=\"{label}\" placeholder=\"Type a name\">"
    "<button>Search</button>';i=f.firstChild;"
    'a.setAttribute("role","button");a.setAttribute("aria-expanded",!1);'
    'function s(x){x?w.appendChild(f):f.remove();a.setAttribute("aria-expanded",x);(x?i:a).focus()}'
    'function t(e){e.preventDefault();s(!f.isConnected)}'
    'a.onclick=t;a.onkeydown=function(e){e.key==" "&&t(e)};'
    'w.onkeydown=function(e){e.key=="Escape"&&f.isConnected&&s(!1)}})()</script>')
SEARCH_LABELS = {"proteins": "Search diseases, medicines and proteins", "no_proteins": "Search diseases and medicines"}

OLD_GUIDE, GUIDE_PAGE = "/?guide=1", "/guide"  # "Guide": today's guide, or /guide with GUIDE_PAGE_ENABLED on
SOURCES_ON_GUIDE_PAGE = "/guide#sources"       # "Sources": today's guide, or /guide#sources with GUIDE_PAGE_ENABLED on
TAGLINE = "An open-source explorer of medicines and trials for any disease, built from public research data."

# The header, piece by piece in page order. "search" is there only with ONE_SEARCH_ENABLED on and never on the home
# page (its own box is the search); "tagline" is on the home page only.
HEADER_PIECES = {
    "start": '<header class="site-header"><div class="wrap">\n  <div class="brandline">',
    "wordmark": '<a class="wordmark" href="/">Moonlight</a>',
    "dot": '<span class="brand-dot" aria-hidden="true"></span>',
    "nav": '<nav class="site-nav" aria-label="Site">',
    "guide": '<a class="nav-link" href="{guide}">Guide</a>',
    "search": SEARCH_BUTTON,
    "nav_end": "</nav>",
    "theme": THEME_BUTTON,
    "brandline_end": "</div>",
    "tagline": '\n  <p class="tagline">' + TAGLINE + "</p>",
    "end": "\n</div></header>",
}

PAPER_URL = "https://doi.org/10.5281/zenodo.24549100"    # version.PAPER_URL: the study ("Paper")
DATA_URL = "https://datasetcatalog.nlm.nih.gov/dataset?q=0003538636"  # version.DATA_URL: the dataset ("Dataset"; ticket HOME4)
MCP_URL = "/add"                                         # version.MCP_PAGE_URL: "MCP Server"
EMAIL = "hello@moonlightclues.com"

# The footer's contact line and note, in the words a reader sees.
CONTACT_WORDS = "Found something wrong or have any feedback? Contact " + EMAIL   # the contact line
MAIL_LINK = f'<a href="mailto:{EMAIL}">{EMAIL}</a>'                              # its mail link
NOTE_WORDS = ("Moonlight · Research exploration only · Not clinical findings · Data from Open Targets, "
              "ClinicalTrials.gov and other public sources:")                      # the note, before its links

# The footer, piece by piece in page order. "paper" is there only when the page is drawn with a Paper address; each
# of the build and release lines is one of its two pieces (empty, or with the build's fingerprint or the release).
FOOTER_PIECES = {
    "start": '<footer class="site-footer"><div class="wrap">\n',
    "contact": '  <div class="footer-row"><span class="contact">' + CONTACT_WORDS[:-len(EMAIL)] + MAIL_LINK + "</span></div>\n",
    "note": '  <div class="footer-note">' + NOTE_WORDS + ' <span class="footer-links">',
    "sources": '<a href="{sources}">Sources</a>',
    "corrections": ' · <a href="/corrections">Corrections</a>',
    "privacy": ' · <a href="/privacy">Privacy</a>',
    "paper": (' · <span class="paper-data"><a id="paper-link" href="{paper}" target="_blank" rel="noopener noreferrer">'
              f'Paper</a> &amp; <a id="data-link" href="{DATA_URL}" target="_blank" rel="noopener noreferrer">'
              "Dataset</a></span>"),
    "note_end": "</span></div>\n",
    "ai": ('  <div class="footer-note footer-ai">For AI Assistants: '
           f'<a href="{MCP_URL}">MCP Server</a>.</div>\n'),
    "build": '  <div class="build-line" id="build-line">Build {fingerprint}</div>\n',
    "no_build": '  <div class="build-line" id="build-line"></div>\n',
    "release": '  <div class="build-line" id="release-line">Data: Open Targets release {release}</div>\n',
    "no_release": '  <div class="build-line" id="release-line" hidden></div>\n',
    "end": "</div></footer>",
}

# The words a reader sees in the footer's links group and AI line (with a Paper address): what the browser checks read.
FOOTER_LINKS_WORDS = "Sources · Corrections · Privacy · Paper & Dataset"
FOOTER_AI_WORDS = "For AI Assistants: MCP Server."
# Every outside address the chrome links to, as its exact anchor (the Paper link's address is the page's fact).
OUTSIDE_ANCHORS = ()  # ticket HUMAN1: the MCP Server link is /add on the same site

# /api/version's keys: the build's fingerprint and revision, and the footer's Paper and Dataset addresses and release.
VERSION_KEYS = frozenset({"fingerprint", "revision", "paper_url", "data_url", "release"})


# ---------------------------------------------------------------- putting the pieces together

def header(home=False, guide=OLD_GUIDE, search=None, tagline=TAGLINE):
    """The header for a page's facts. home: the home page's header, with its tagline (HP-4's home page writes its own
    words there: tagline). search: the search box's label (one of SEARCH_LABELS), or None for no icon."""
    out = []
    for name, piece in HEADER_PIECES.items():
        if name == "search" and (search is None or home):
            continue
        if name == "tagline" and not home:
            continue
        out.append(piece.replace(TAGLINE, tagline).replace("{guide}", guide).replace("{label}", html.escape(search or "")))
    return "".join(out)


def _agents_page_on() -> bool:
    import os
    return os.environ.get("AGENTS_PAGE_ENABLED", "").strip().lower() in ("1", "true", "on", "yes")


def footer(fingerprint="", paper="", release="", sources=OLD_GUIDE, omit_contact=False, agents_page=None):
    """The footer for a page's facts: the build's fingerprint, the Paper address, the release, the Sources address."""
    skip = {"no_build" if fingerprint else "build", "no_release" if release else "release"}
    if omit_contact:
        skip.add("contact")
    if agents_page is None:
        agents_page = _agents_page_on()
    if not agents_page:
        skip.add("ai")
    if not paper:
        skip.add("paper")
    return "".join(piece.replace("{sources}", html.escape(sources)).replace("{paper}", html.escape(paper))
                   .replace("{fingerprint}", html.escape(fingerprint)).replace("{release}", html.escape(release))
                   for name, piece in FOOTER_PIECES.items() if name not in skip)


# ---------------------------------------------------------------- finding the chrome in a page

HEADER_RE = re.compile(r'<header class="site-header">.*?</header>', re.S)
FOOTER_RE = re.compile(r'<footer class="site-footer"[^>]*>.*?</footer>', re.S)
# The CSS blocks and the script, found by where they start and end (as moonlight/site_chrome.py finds them).
REGIONS = (
    ("theme button CSS", THEME_BUTTON_CSS,
     re.compile(r"\.theme-btn\{display:none.*?@media print\{\.theme-btn\{display:none!important\}\}", re.S)),
    ("header CSS", HEADER_CSS, re.compile(r"/\* Ticket HP-1: the shared header\..*?/\* HP-1 end \*/", re.S)),
    ("footer CSS", FOOTER_CSS, re.compile(r"\.footer-row\{.*?\n\.trials-checked-line\{[^}]*\}", re.S)),
    ("footer script", FOOTER_SCRIPT,
     re.compile(r"  /\* Ticket 3\.21\. The footer's build line.*?\n  readVersion\(\);\n", re.S)),
)


def _one(pattern, page, what):
    found = pattern.findall(page)
    assert len(found) == 1, f"a page has exactly one {what} (found {len(found)})"
    return found[0]


def header_of(page):
    """The page's own header, alone."""
    return _one(HEADER_RE, page, "header")


def footer_of(page):
    """The page's own footer, alone."""
    return _one(FOOTER_RE, page, "footer")


def without_chrome(page):
    """The page with the whole header and footer taken out, and with them their CSS blocks and the footer's script
    (where the page carries them). Each leaves one short marker, so what is around it stays where it was."""
    page = HEADER_RE.sub("<!-- chrome: header -->", page, count=1) if header_of(page) else page
    page = FOOTER_RE.sub("<!-- chrome: footer -->", page, count=1) if footer_of(page) else page
    for name, _piece, pattern in REGIONS:
        assert len(pattern.findall(page)) <= 1, f"the {name} at most once"
        page = pattern.sub(lambda _m, name=name: f"/* chrome: {name} */", page, count=1)
    return page


def _found(pattern, text, default=""):
    match = re.search(pattern, text)
    return html.unescape(match.group(1)) if match else default


def facts_of(page):
    """The facts a page's chrome was drawn with, read from the page."""
    head, foot = header_of(page), footer_of(page)
    label = _found(r'aria-label=\\?"(Search [^"\\]*)\\?" placeholder', head, None) if 'class="search-btn"' in head else None
    return {"tagline": _found(r'<p class="tagline">([^<]*)</p>', head, None), "guide": _found(r'class="nav-link" href="([^"]*)"', head),
            "search": label, "fingerprint": _found(r'id="build-line">Build ([0-9a-f]{12})<', foot),
            "paper": _found(r'id="paper-link" href="([^"]*)"', foot),
            "release": _found(r'id="release-line">Data: Open Targets release ([^<]*)<', foot),
            "sources": _found(r'<a href="([^"]*)">Sources</a>', foot)}


def check(page):
    """The page's header, footer, chrome CSS and footer script are exactly the pieces', for the facts the page was
    drawn with. Returns those facts."""
    facts = facts_of(page)
    home = facts["tagline"] is not None
    assert header_of(page) == header(home, facts["guide"], facts["search"], facts["tagline"] if home else TAGLINE), \
        "the header is not the pieces'"
    omit_contact = 'data-page="privacy"' in page
    agents_page = 'class="footer-note footer-ai"' in footer_of(page)
    assert footer_of(page) == footer(facts["fingerprint"], facts["paper"], facts["release"], facts["sources"],
                                    omit_contact=omit_contact, agents_page=agents_page), "the footer is not the pieces'"
    for name, piece, pattern in REGIONS:
        for found in pattern.findall(page):
            assert found == piece, f"the {name} is not tests/chrome.py's"
    return facts


def pinned(page):
    """What a page-hash pin hashes: the page without its chrome, followed by the facts the chrome was drawn with.
    The chrome itself is checked against the pieces first, so a pin still fails on a wrong header or footer."""
    facts = check(page)
    return without_chrome(page) + "\n<!-- chrome facts: " + json.dumps(facts, sort_keys=True) + " -->"


def sha(page):
    """A page-hash pin: sha256 of pinned(page)."""
    return hashlib.sha256(pinned(page).encode("utf-8")).hexdigest()


def plain(text):
    """The words of some HTML as a reader sees them, one space apart."""
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip())


# ---------------------------------------------------------------- which tests chrome-check runs

TESTS = pathlib.Path(__file__).resolve().parent
# A test that imports this file, picks the header or footer by class, or picks a page's links by one of the chrome's
# own addresses (ADD1's browser test measures every Privacy and mailto: link on /add, the footer's among them).
USES_CHROME = re.compile(r"^\s*(?:import|from)\s+chrome\b|site-header|site-footer"
                         r"""|a\[href\^?=["'](?:/privacy|/corrections|/guide|/\?guide=1|mailto:)""", re.M)


def _helpers(tree, source):
    """The top-level functions and constants of a test module that use the chrome: they name chrome., site-header
    or site-footer, or another of them."""
    found, names = {}, set()
    for node in tree.body:
        targets = [node.name] if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) else [
            t.id for t in getattr(node, "targets", []) if isinstance(t, ast.Name)]
        for name in targets:
            found[name] = ast.get_source_segment(source, node) or ""
    while True:
        more = {name for name, text in found.items() if name not in names and (
            USES_CHROME.search(text) or re.search(r"\bchrome\.", text) or any(re.search(r"\b%s\b" % n, text) for n in names))}
        if not more:
            return names
        names |= more


def _borrowed(tree):
    """(module, name) for every name a test file takes from another test module: from M import a, and M.a or x.a
    after import M as x."""
    taken, alias = set(), {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("test_"):
            taken |= {(node.module, item.name) for item in node.names}
        elif isinstance(node, ast.Import):
            alias.update({item.asname or item.name: item.name for item in node.names if item.name.startswith("test_")})
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in alias:
            taken.add((alias[node.value.id], node.attr))
    return taken


def chrome_check_files():
    """The test files scripts/chrome_check.sh runs: tests/test_chrome.py, every test file that imports this file or
    reaches the chrome by its class names (site-header, site-footer) or its links' addresses, and every test file
    that borrows such a file's chrome helper (test_umami.py uses test_api.py's without_the_chrome), or runs a picked file by its name
    (test_leak_cl3b.py runs test_umami.py). A file that only borrows test_api.py's saved answers is not picked."""
    sources = {path.stem: path.read_text(encoding="utf-8") for path in TESTS.glob("test_*.py")}
    trees = {name: ast.parse(text) for name, text in sources.items()}
    picked = {"test_chrome"} | {name for name, text in sources.items() if USES_CHROME.search(text)}
    helpers = {name: _helpers(trees[name], sources[name]) for name in picked}
    borrowed = {name: _borrowed(tree) for name, tree in trees.items()}
    while True:
        more = {name for name, taken in borrowed.items() if name not in picked
                and (any(name_ in helpers.get(module, ()) for module, name_ in taken)
                     or any(re.search(r"""["']tests/%s\.py["']""" % file, sources[name]) for file in picked))}  # runs a picked file (test_leak_cl3b)
        if not more:
            return ["tests/%s.py" % name for name in sorted(picked)]
        picked |= more
        helpers.update({name: _helpers(trees[name], sources[name]) for name in more})
