"""DW3 design study. Draws the disease index mockups from listed.json.

    python docs/index_design/make_mockups.py

Writes docs/index_design/mock_*.html. The look is the live site's own CSS,
read from web/index.html and moonlight/disease_page.py when this runs. Only
the .ix- rules below are new. Nothing here is site code and nothing is live.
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

LISTED = json.loads((HERE / "listed.json").read_text(encoding="utf-8"))
TOTAL = len(LISTED)
LIVE_CSS = re.search(r"<style>(.*?)</style>", (ROOT / "web" / "index.html").read_text(encoding="utf-8"), re.S).group(1)
LIVE_CSS = LIVE_CSS.replace("url(/fonts/", "url(../../web/fonts/")

# X1..X14: the proposed words. All unsigned.
X_DEF_A = "A disease is something that goes wrong in the body and makes a person unwell."
X_DEF_B = "A disease is a sickness: a part of the body stops working the way it should."
X_SCOPE = "{n} diseases have at least one approved medicine or one trial in the database. Each has a page."
X_ALSO = "The database also files some signs, like pain, and some operations under diseases. They are on this list too."
X_KEY = "The numbers count medicines: approved for the disease, and in trials for it."
X_FILTER = "Filter this list"
X_FILTER_HINT = "Type part of a name"
X_NONE = "No name on this list has those letters."
X_ELSEWHERE = "Search every disease"
X_UP = "A to Z"

IX_CSS = """
/* ---- DW3: the index page. Only the new parts. ---- */
.ix-def{font-size:16px;line-height:1.5;max-width:60ch;margin:0 0 8px;color:var(--navy)}
.ix-scope{font-size:13px;line-height:1.5;color:var(--muted);max-width:68ch;margin:0 0 4px}
.ix-filter{margin:18px 0 0}
.ix-filter label{display:block;font-size:12px;color:var(--muted);margin:0 0 6px}
.ix-count{font-size:12px;color:var(--muted);margin:6px 0 0}.ix-count:empty{display:none}
.ix-filter{scroll-margin-top:76px}
body.ix-on .ix-letters,body.ix-on .ix-key,body.ix-on .ix-head h2 span,body.ix-on .ix-head a{display:none}
.ix-letters{display:grid;grid-template-columns:repeat(9,minmax(0,1fr));gap:4px;margin:16px 0 0;padding:4px;background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);list-style:none}
.ix-letters a{display:flex;align-items:center;justify-content:center;min-height:44px;border-radius:9px;font-family:"Space Grotesk",system-ui,sans-serif;font-weight:650;font-size:15px;text-decoration:none;color:var(--teal-text)}
.ix-letters a:hover,.ix-letters a:active{background:var(--mist)}
.ix-letters a[aria-current]{background:#287D7C;color:#fff}
.ix-key{font-size:12px;color:var(--muted);margin:14px 0 0}
.ix-sec{margin:26px 0 0;scroll-margin-top:70px}
.ix-head{display:flex;align-items:baseline;justify-content:space-between;gap:12px;border-bottom:2px solid var(--teal);padding:0 2px 2px}
.ix-head h2{margin:0;font-size:26px}
.ix-head h2 span{font-family:system-ui,sans-serif;font-size:12px;font-weight:400;letter-spacing:0;color:var(--muted);margin-left:6px}
.ix-head a{font-size:12px;display:inline-flex;align-items:center;min-height:44px}
.ix-list{list-style:none;margin:0;padding:0}
.ix-list li{border-bottom:1px solid var(--line)}
.ix-list a{display:flex;flex-direction:column;justify-content:center;min-height:44px;padding:8px 2px;text-decoration:none;color:var(--navy);line-height:1.35;overflow-wrap:anywhere}
.ix-list a:hover b,.ix-list a:active b{text-decoration:underline;text-underline-offset:3px}
.ix-list b{font-weight:500;font-size:15px;color:var(--teal-text)}
.ix-list small{font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums}
.ix-empty{background:var(--slate);border:1px solid var(--line);border-radius:9px;padding:12px 13px;font-size:13px;margin:14px 0 0}
.ix-areas{list-style:none;margin:16px 0 0;padding:0;border-top:1px solid var(--line)}
.ix-areas li{border-bottom:1px solid var(--line)}
.ix-areas a{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:52px;padding:7px 2px;text-decoration:none;color:var(--navy)}
.ix-areas b{display:block;font-weight:500;font-size:15px;color:var(--teal-text)}
.ix-areas small{display:block;font-size:11px;color:var(--muted)}
.ix-areas i{font-style:normal;font-size:13px;color:var(--muted);font-variant-numeric:tabular-nums}
.ix-note{position:relative;margin:14px 0;padding:9px 12px;border:1px dashed #B0563B;border-radius:9px;background:#FFF7F2;color:#7A2E17;font-size:12px;line-height:1.45}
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
  <div class="footer-note">Moonlight · Research exploration only · Not clinical findings · Data from Open Targets and ClinicalTrials.gov · <a href="/diseases">Diseases</a> · <a href="/corrections">Corrections</a> · <a href="#">Paper</a></div>
  <div class="build-line">Data: Open Targets release 26.09</div>
</div></footer>"""
FILTER_JS = """<script>
(function(){var box=document.getElementById('ix-box');if(!box)return;document.getElementById('ix-filter').hidden=false;
var rows=[].slice.call(document.querySelectorAll('.ix-list li')),secs=[].slice.call(document.querySelectorAll('.ix-sec')),
count=document.getElementById('ix-count'),empty=document.getElementById('ix-empty'),total=rows.length;
rows.forEach(function(r){r._n=r.querySelector('b').textContent.toLowerCase()});
function run(){var q=box.value.trim().toLowerCase(),n=0;rows.forEach(function(r){var on=!q||r._n.indexOf(q)>-1;r.hidden=!on;if(on)n++});
secs.forEach(function(s){s.hidden=!s.querySelector('li:not([hidden])')});
document.body.classList.toggle('ix-on',!!q);count.textContent=q?n.toLocaleString('en')+' of '+total.toLocaleString('en'):'';empty.hidden=n>0}
box.addEventListener('input',run);if(box.value)run()})();
</script>"""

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


def facts(d):
    parts = []
    if d["approved"]:
        parts.append(f'{d["approved"]} approved')
    if d["trials"]:
        parts.append(f'{d["trials"]:,} in trials')
    return " · ".join(parts)


def row(d, counts):
    small = f'<small>{esc(facts(d))}</small>' if counts else ""
    return f'<li><a href="/disease/{esc(d["slug"])}"><b>{esc(d["name"])}</b>{small}</a></li>'


def groups():
    found = collections.OrderedDict()
    for key in [chr(c) for c in range(65, 91)] + ["0-9"]:
        found[key] = []
    for d in LISTED:
        found[letter(d["name"])].append(d)
    return found


def letters(current=None, per_page=False):
    cells = []
    for key in groups():
        label = "0–9" if key == "0-9" else key
        anchor = "0-9" if key == "0-9" else key.lower()
        href = f"/diseases/{anchor}" if per_page else f"#{anchor}"
        now = ' aria-current="page"' if key == current else ""
        cells.append(f'<li><a href="{href}"{now}>{label}</a></li>')
    return f'<nav aria-label="Letters"><ol class="ix-letters" id="letters">{"".join(cells)}</ol></nav>'


def section(key, rows, counts, up=True):
    label = "0–9" if key == "0-9" else key
    anchor = "0-9" if key == "0-9" else key.lower()
    link = f'<a href="#letters">↑ {X_UP}</a>' if up else ""
    return (f'<section class="ix-sec" id="{anchor}"><div class="ix-head"><h2>{label}<span>{len(rows)}</span></h2>{link}</div>'
            f'<ul class="ix-list">{"".join(row(d, counts) for d in rows)}</ul></section>')


def top(definition, crumbs_tail="", h1="Diseases, A to Z"):
    crumb = ('<nav aria-label="Breadcrumb"><ol class="crumbs"><li><a href="/">Moonlight</a><span class="sep" aria-hidden="true">›</span></li>'
             f'{crumbs_tail}<li><span aria-current="page">{esc(h1)}</span></li></ol></nav>')
    return (f'{crumb}<p class="kind">{GLYPH}<span>Diseases</span></p><h1>{esc(h1)}</h1>'
            f'<p class="ix-def">{esc(definition)}</p>')


def page(title, main, script=""):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<style>{LIVE_CSS}{disease_page.NEW_CSS}{IX_CSS}</style></head>
<body data-page="disease">
{HEADER}
<main class="wrap main"><section class="results"><div id="found">
{main}
</div></section></main>
{FOOTER}
{script}
</body></html>
"""


def filter_box():
    return (f'<div class="ix-filter" id="ix-filter" hidden><label for="ix-box">{X_FILTER}</label>'
            '<div class="search-box"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
            f'<input id="ix-box" type="search" autocomplete="off" placeholder="{X_FILTER_HINT}"></div>'
            '<p class="ix-count" id="ix-count" role="status"></p></div>'
            f'<p class="ix-empty" id="ix-empty" hidden>{X_NONE} <a href="/">{X_ELSEWHERE}</a></p>')


def one_page(counts, definition=X_DEF_A):
    scope = f'<p class="ix-scope">{X_SCOPE.format(n=f"{TOTAL:,}")} {X_ALSO}</p>'
    key = f'<p class="ix-key">{X_KEY}</p>' if counts else ""
    body = top(definition) + scope + filter_box() + letters() + key
    body += "".join(section(k, rows, counts) for k, rows in groups().items() if rows)
    return page("Diseases A to Z: approved medicines and trials | Moonlight", body, FILTER_JS)


def letter_page(key, counts=True):
    rows = groups()[key]
    crumb = '<li><a href="/diseases">Diseases</a><span class="sep" aria-hidden="true">›</span></li>'
    scope = f'<p class="ix-scope">{X_SCOPE.format(n=f"{TOTAL:,}")}</p>'
    body = top(X_DEF_A, crumb, f"Diseases: {key}") + scope + letters(current=key, per_page=True)
    body += (f'<p class="ix-key">{X_KEY}</p>' if counts else "") + section(key, rows, counts, up=False)
    return page(f"Diseases starting with {key} | Moonlight", body)


def areas_page():
    per = collections.Counter(a for d in LISTED for a in d["areas"])
    other = sum(1 for d in LISTED if not [a for a in d["areas"] if a not in NOT_BODY])
    items = "".join(f'<li><a href="#"><span><b>{esc(plain)}</b><small>Open Targets: {esc(ot)}</small></span><i>{per[key]}</i></a></li>'
                    for key, ot, plain in AREAS)
    items += (f'<li><a href="#"><span><b>Signs, operations and others</b><small>Open Targets: phenotype, biological_process, '
              f'medical procedure</small></span><i>{other}</i></a></li>')
    scope = (f'<p class="ix-scope">{X_SCOPE.format(n=f"{TOTAL:,}")} A disease can sit in more than one body area, '
             'so it is listed under each.</p>')
    body = top(X_DEF_A, h1="Diseases, by body area") + scope + f'<ul class="ix-areas">{items}</ul>'
    return page("Diseases by body area | Moonlight", body)


def main():
    out = {
        "mock_az_counts.html": one_page(True),
        "mock_az_names.html": one_page(False),
        "mock_az_counts_def_b.html": one_page(True, X_DEF_B),
        "mock_letter_c.html": letter_page("C"),
        "mock_areas.html": areas_page(),
    }
    for name, text in out.items():
        (HERE / name).write_text(text, encoding="utf-8")
        print(name, f"{len(text.encode()):,} bytes")


if __name__ == "__main__":
    main()
