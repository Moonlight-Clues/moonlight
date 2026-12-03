"""DW3 design study. Draws the disease index mockups from listed.json.

    python docs/index_design/make_mockups.py

Writes, beside this file: mock.css, mock_diseases.html (the /diseases landing,
which is the letter grid), mock_letter_<x>.html (one page per letter, 27 of
them) and mock_areas.html (the body-area option, not recommended).

The look is the live site's own CSS, read from web/index.html and
moonlight/disease_page.py when this runs. Only the .ix- rules below are new.
No page here uses a script. Nothing here is site code and nothing is live.
"""
import collections
import html
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from moonlight import disease_page  # noqa: E402

LISTED = json.loads((HERE / "listed.json").read_text(encoding="utf-8"))  # already in natural order (count.py)
TOTAL = len(LISTED)
LIVE_CSS = re.search(r"<style>(.*?)</style>", (ROOT / "web" / "index.html").read_text(encoding="utf-8"), re.S).group(1)
LIVE_CSS = LIVE_CSS.replace("url(/fonts/", "url(../../web/fonts/")
SPLIT_OVER = 300  # a letter with more rows than this gets two-letter headings (today: C, P, A)

# The proposed words. All unsigned.
X_H1 = "Diseases, A to Z"
X_DEF_A = "A disease is something that goes wrong in the body and makes a person unwell."
X_DEF_B = "A disease is a sickness: a part of the body stops working the way it should."
X_SCOPE = "{n} diseases have at least one approved medicine or one trial in the database. Each has a page."
X_ALSO = "The database also files some signs, like pain, and some operations under diseases. They are on this list too."
X_PICK = "Pick a letter"
X_SEARCH = "Or search every disease by name"
X_LETTER_H1 = "Diseases: {letter}"
X_LETTER_LINE = "{n} diseases start with {letter}."
X_LETTER_LINE_ONE = "1 disease starts with {letter}."
X_DIGITS_LINE = "{n} diseases start with a number."
X_JUMP = "Jump to"
X_TOP = "Top"
X_OTHER = "Other letters"
X_SKIP = "Skip to the list"

IX_CSS = """
/* ---- DW3: the index pages. Only the new parts. No script anywhere. ---- */
.ix-def{font-size:16px;line-height:1.5;max-width:60ch;margin:0 0 8px;color:var(--navy)}
.ix-scope{font-size:13px;line-height:1.5;color:var(--muted);max-width:68ch;margin:0 0 4px}
.ix-label{font-size:12px;color:var(--muted);margin:20px 0 8px}
/* letter buttons: never smaller than 44 x 44, each with its count */
.ix-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(58px,1fr));gap:6px;list-style:none;margin:0;padding:0}
.ix-grid a{display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:60px;min-width:44px;background:var(--paper);border:1px solid var(--line);border-radius:12px;text-decoration:none;color:var(--teal-text)}
.ix-grid a:hover{border-color:var(--teal)}.ix-grid a:active{background:var(--mist)}
.ix-grid b{font-family:"Space Grotesk",system-ui,sans-serif;font-size:20px;font-weight:650;line-height:1.15}
.ix-grid small{font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums}
.ix-grid a[aria-current]{background:#287D7C;border-color:#287D7C;color:#fff}.ix-grid a[aria-current] small{color:#fff}
.ix-search{margin:18px 0 0}.ix-search a{display:inline-flex;align-items:center;min-height:44px;font-size:14px}
/* two-letter jumps on a long letter */
.ix-jump{display:flex;flex-wrap:wrap;gap:6px;list-style:none;margin:0;padding:0}
.ix-jump a{display:flex;align-items:center;justify-content:center;gap:5px;min-width:56px;min-height:44px;padding:0 10px;background:var(--paper);border:1px solid #C7D7D9;border-radius:999px;text-decoration:none;color:var(--teal-text);font-weight:650;font-size:14px}
.ix-jump small{font-weight:400;font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums}
.ix-sec{margin:22px 0 0;scroll-margin-top:70px}
.ix-head{display:flex;align-items:baseline;justify-content:space-between;gap:12px;border-bottom:2px solid var(--teal);padding:0 2px 2px}
.ix-head h2{margin:0;font-size:24px}
.ix-head h2 span{font-family:system-ui,sans-serif;font-size:12px;font-weight:400;letter-spacing:0;color:var(--muted);margin-left:6px}
.ix-head a{font-size:12px;display:inline-flex;align-items:center;justify-content:flex-end;min-height:44px;min-width:44px}
/* rows: the name only, the whole row is the link, never shorter than 56 px */
.ix-list{list-style:none;margin:0;padding:0}
.ix-list.plain{border-top:2px solid var(--teal);margin-top:18px}
.ix-list li{border-bottom:1px solid var(--line)}
.ix-list a{display:flex;align-items:center;min-height:56px;padding:10px 2px;text-decoration:none;color:var(--teal-text);font-size:16px;font-weight:500;line-height:1.35;overflow-wrap:anywhere}
.ix-list a:hover,.ix-list a:active{text-decoration:underline;text-underline-offset:3px}
.ix-step{display:flex;justify-content:space-between;gap:12px;margin:22px 0 0}
.ix-step a{display:inline-flex;align-items:center;justify-content:center;min-height:44px;min-width:44px;font-size:14px;font-weight:650}
/* the first thing Tab reaches; drawn only while it has focus */
.ix-skip{position:absolute;left:8px;top:-60px;z-index:20;display:inline-flex;align-items:center;min-height:44px;padding:0 14px;background:var(--paper);color:var(--teal-text);border:2px solid var(--teal);border-radius:9px;font-weight:650}
.ix-skip:focus{top:8px}
.ix-areas{list-style:none;margin:16px 0 0;padding:0;border-top:1px solid var(--line)}
.ix-areas li{border-bottom:1px solid var(--line)}
.ix-areas a{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:56px;padding:7px 2px;text-decoration:none;color:var(--navy)}
.ix-areas b{display:block;font-weight:500;font-size:15px;color:var(--teal-text)}
.ix-areas small{display:block;font-size:11px;color:var(--muted)}
.ix-areas i{font-style:normal;font-size:13px;color:var(--muted);font-variant-numeric:tabular-nums}
"""

GLYPH = ('<svg class="g" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="5.6" fill="none" '
         'stroke="currentColor" stroke-width="2"></circle><circle cx="8" cy="8" r="1.8" fill="currentColor"></circle></svg>')
HEADER = """<header class="site-header"><div class="wrap">
  <div class="brandline"><a class="wordmark" href="/">Moonlight</a><span class="brand-dot" aria-hidden="true"></span></div>
  <p class="tagline">An open-source explorer of medicines and trials for any disease, built from public research data.</p>
</div></header>
<div class="safety" role="note"><div class="wrap safety-inner"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M12 2 21 6v6c0 5-3.4 8.2-9 10-5.6-1.8-9-5-9-10V6l9-4Z"/><path d="M12 7v6m0 3h.01"/></svg><span>For learning and research exploration, not medical advice. Never start, stop or change any medicine without a doctor.</span></div></div>"""
FOOTER = """<footer class="site-footer"><div class="wrap">
  <div class="footer-row"><span class="contact">Found something wrong or have any feedback? Contact <a href="mailto:hello@moonlightclues.com">hello@moonlightclues.com</a></span></div>
  <div class="footer-note">Moonlight · Research exploration only · Not clinical findings · Data from Open Targets and ClinicalTrials.gov · <a href="mock_diseases.html">Diseases</a> · <a href="/corrections">Corrections</a> · <a href="#">Paper</a></div>
  <div class="build-line">Data: Open Targets release 26.09</div>
</div></footer>"""

NOT_BODY = {"EFO_0000651": "phenotype", "EFO_0001444": "measurement", "GO_0008150": "biological_process",
            "EFO_0002571": "medical procedure", "MONDO_0005583": "non-human animal disease"}
# Open Targets' area name -> a plain label (proposed, unsigned), in order of size.
AREAS = [
    ("MONDO_0045024", "cancer or benign tumor", "Cancer and other tumors"),
    ("OTAR_0000018", "genetic, familial or congenital disease", "Born with it, or runs in families"),
    ("MONDO_0005071", "nervous system disorder", "Brain and nerves"),
    ("OTAR_0000006", "musculoskeletal or connective tissue disease", "Bones, muscles and joints"),
    ("EFO_0010282", "gastrointestinal disease", "Stomach and gut"),
    ("MONDO_0005151", "endocrine system disorder", "Hormones and glands"),
    ("MONDO_0005046", "immune system disorder", "The body's defences"),
    ("MONDO_0005550", "infectious disease", "Infections"),
    ("MONDO_0004995", "cardiovascular disorder", "Heart and blood vessels"),
    ("MONDO_0005570", "hematologic disorder", "Blood"),
    ("OTAR_0000020", "nutritional or metabolic disease", "Food and how the body uses it"),
    ("MONDO_0002051", "integumentary system disorder", "Skin, hair and nails"),
    ("OTAR_0000017", "reproductive system or breast disease", "Reproductive organs and breast"),
    ("MONDO_0024458", "disorder of visual system", "Eyes"),
    ("OTAR_0000010", "respiratory or thoracic disease", "Lungs and chest"),
    ("MONDO_0002118", "urinary system disorder", "Kidneys and bladder"),
    ("MONDO_0002025", "psychiatric disorder", "Mind and mood"),
    ("MONDO_0002515", "hepatobiliary disorder", "Liver and gallbladder"),
    ("OTAR_0000009", "injury, poisoning or other complication", "Injuries and poisoning"),
    ("OTAR_0000014", "pregnancy or perinatal disease", "Pregnancy and birth"),
    ("MONDO_0021205", "disorder of ear", "Ears"),
]


def esc(text):
    return html.escape(str(text), quote=True)


def letter(name):
    first = name[:1].upper()
    return first if "A" <= first <= "Z" else "0-9"


def groups():
    found = collections.OrderedDict((key, []) for key in ["0-9"] + [chr(c) for c in range(65, 91)])  # 0-9 first (DA2 measure 8)
    for d in LISTED:
        found[letter(d["name"])].append(d)
    return found


GROUPS = groups()
KEYS = [k for k, rows in GROUPS.items() if rows]


def shown(key):
    return "0–9" if key == "0-9" else key


def address(key):
    """The real address is /diseases/<letter>; the mockup's file stands in for it."""
    return f"mock_letter_{key.lower()}.html"


def grid(current=None):
    cells = []
    for key in KEYS:
        now = ' aria-current="page"' if key == current else ""
        cells.append(f'<li><a href="{address(key)}"{now}><b>{shown(key)}</b><small>{len(GROUPS[key])}</small></a></li>')
    return f'<nav aria-label="Letters"><ol class="ix-grid">{"".join(cells)}</ol></nav>'


def rows_html(rows, plain=False):
    items = "".join(f'<li><a href="/disease/{esc(d["slug"])}">{esc(d["name"])}</a></li>' for d in rows)
    return f'<ul class="ix-list{" plain" if plain else ""}">{items}</ul>'


def two_letter(rows):
    found = collections.OrderedDict()
    for d in rows:
        found.setdefault(d["name"][:1].upper() + d["name"][1:2].lower(), []).append(d)
    return found


def page(title, main, body_attr=""):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<link rel="stylesheet" href="mock.css"></head>
<body data-page="disease"{body_attr}>
<a class="ix-skip" href="#list">{X_SKIP}</a>
{HEADER}
<main class="wrap main"><section class="results"><div id="found">
{main}
</div></section></main>
{FOOTER}
</body></html>
"""


def crumbs(*tail):
    items = ['<li><a href="/">Moonlight</a><span class="sep" aria-hidden="true">›</span></li>']
    items += [f'<li><a href="mock_diseases.html">Diseases</a><span class="sep" aria-hidden="true">›</span></li>' for _ in tail[:-1]]
    items.append(f'<li><span aria-current="page">{esc(tail[-1])}</span></li>')
    return f'<nav aria-label="Breadcrumb"><ol class="crumbs">{"".join(items)}</ol></nav>'


def landing(definition=X_DEF_A):
    body = (crumbs(X_H1) + f'<p class="kind">{GLYPH}<span>Diseases</span></p><h1>{X_H1}</h1>'
            f'<p class="ix-def">{esc(definition)}</p>'
            f'<p class="ix-scope">{X_SCOPE.format(n=f"{TOTAL:,}")} {X_ALSO}</p>'
            f'<p class="ix-label" id="pick">{X_PICK}</p><div id="list" tabindex="-1">{grid()}</div>'
            f'<p class="ix-search"><a href="/">{X_SEARCH}</a></p>')
    return page("Diseases A to Z: approved medicines and trials | Moonlight", body)


def letter_page(key):
    rows = GROUPS[key]
    h1 = X_LETTER_H1.format(letter=shown(key))
    if key == "0-9":
        line = X_DIGITS_LINE.format(n=len(rows))
    elif len(rows) == 1:
        line = X_LETTER_LINE_ONE.format(letter=key)
    else:
        line = X_LETTER_LINE.format(n=len(rows), letter=key)
    body = crumbs("Diseases", h1) + f'<p class="kind">{GLYPH}<span>Diseases</span></p><h1 id="top">{esc(h1)}</h1>'
    body += f'<p class="ix-scope">{line}</p>'
    if len(rows) > SPLIT_OVER:
        parts = two_letter(rows)
        chips = "".join(f'<li><a href="#{esc(k.lower())}">{esc(k)}<small>{len(v)}</small></a></li>' for k, v in parts.items())
        body += f'<p class="ix-label">{X_JUMP}</p><nav aria-label="{X_JUMP}"><ol class="ix-jump">{chips}</ol></nav><div id="list" tabindex="-1">'
        for k, v in parts.items():
            body += (f'<section class="ix-sec" id="{esc(k.lower())}"><div class="ix-head"><h2>{esc(k)}<span>{len(v)}</span></h2>'
                     f'<a href="#top">↑ {X_TOP}</a></div>{rows_html(v)}</section>')
    else:
        body += '<div id="list" tabindex="-1">' + rows_html(rows, plain=True)
    body += "</div>"
    at = KEYS.index(key)
    before = f'<a href="{address(KEYS[at - 1])}">← {shown(KEYS[at - 1])}</a>' if at else "<span></span>"
    after = f'<a href="{address(KEYS[at + 1])}">{shown(KEYS[at + 1])} →</a>' if at + 1 < len(KEYS) else "<span></span>"
    body += f'<div class="ix-step">{before}{after}</div><p class="ix-label">{X_OTHER}</p>{grid(current=key)}'
    title = "Diseases starting with a number | Moonlight" if key == "0-9" else f"Diseases starting with {key} | Moonlight"
    return page(title, body)


def areas_page():
    per = collections.Counter(a for d in LISTED for a in d["areas"])
    other = sum(1 for d in LISTED if not [a for a in d["areas"] if a not in NOT_BODY])
    items = "".join(f'<li><a href="#"><span><b>{esc(plain)}</b><small>Open Targets: {esc(ot)}</small></span><i>{per[key]}</i></a></li>'
                    for key, ot, plain in AREAS)
    items += (f'<li><a href="#"><span><b>Signs, operations and others</b><small>Open Targets: phenotype, biological_process, '
              f'medical procedure</small></span><i>{other}</i></a></li>')
    scope = (f'<p class="ix-scope">{X_SCOPE.format(n=f"{TOTAL:,}")} A disease can sit in more than one body area, '
             'so it is listed under each.</p>')
    body = (crumbs("Diseases, by body area") + f'<p class="kind">{GLYPH}<span>Diseases</span></p><h1>Diseases, by body area</h1>'
            f'<p class="ix-def">{esc(X_DEF_A)}</p>' + scope + f'<ul class="ix-areas">{items}</ul>')
    return page("Diseases by body area | Moonlight", body)


def main():
    for old in HERE.glob("mock_*.html"):
        old.unlink()
    out = {"mock.css": LIVE_CSS + disease_page.NEW_CSS + IX_CSS, "mock_diseases.html": landing(),
           "mock_areas.html": areas_page()}
    for key in KEYS:
        out[address(key)] = letter_page(key)
    for name, text in out.items():
        (HERE / name).write_text(text, encoding="utf-8")
    sizes = {name: len(text.encode()) for name, text in out.items() if name.startswith("mock_letter_")}
    print(len(out), "files;", "biggest letter page:", max(sizes, key=sizes.get), f"{max(sizes.values()):,} bytes")


if __name__ == "__main__":
    main()
