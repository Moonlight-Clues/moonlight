"""Ticket DOCTOR1b. Doctor View's pages, drawn on the server: /departments and /departments/<slug>.

Built from the v4 mockups (PREP6 design freeze: mockup-cardiology-v4.html and mockup-index-v2.html) with
Shreshth's three fixes (MAIN 13, 12 Dec 2026): no "For doctors" label; disease names start with a capital;
a gap under the hero on a phone. Every Doctor View page carries the Beta label. Ticket DOCTOR1h: each page is indexable,
with a canonical link to its clean address, and in sitemap-departments.xml. Off unless DOCTOR_VIEW_ENABLED is set (departments.enabled()); the homepage is untouched.

The rows and every count come from DOCTOR1c's builder; nothing here counts or stores a number. A department
page shows one letter at a time: the letter tiles change the list on the page, and each tile is also a plain
link (?letter=C) so the page works without its script. The chips and the Order menu need the script, so they
start hidden and the script shows them. The default order is A to Z.

Words: every word constant here is signed by Shreshth, 13 Dec 2026 (DOCTOR1g), each marked "signed Shreshth 2026-12-13"; BETA keeps
its 12 Dec 2026 mark, and so are the two ways-in lines (DOCTOR1f, signed 13 Dec 2026). British spelling for Moonlight's own
words; disease names stay as Open Targets writes them, with only the first letter made a capital.
"""

import html
import json
import re
from typing import Dict, Mapping, Optional, Sequence, Tuple

from moonlight import disease_index, disease_page, doctor_view, trials_page

esc = html.escape

PATH = "/departments"
BRAND = "Moonlight"

# ---------------------------------------------------------------- words (each marked with its signature)

BETA = "Beta: these lists are subject to review and change."  # Shreshth, signed 2026-12-12 (DOCTOR1b)
KIND = "Hospital department"  # signed Shreshth 2026-12-13
INDEX_TITLE = "Departments"  # signed Shreshth 2026-12-13
# Ticket DEPT1 (MAIN 14): /departments' heading, in the /diseases pattern ("by department" in gold). Word log L17,
# PENDING: not signed yet.
INDEX_H1 = "Diseases, by department"  # L17, pending
INDEX_LINE = ("Diseases grouped by hospital department. Each shows how many of its diseases have an "  # signed Shreshth 2026-12-13
              "approved medicine and how many have a trial recruiting.")
DEPARTMENTS = "departments"  # signed Shreshth 2026-12-13
DISEASES = "diseases"  # signed Shreshth 2026-12-13
A_LABEL = "with an approved medicine"  # signed Shreshth 2026-12-13
T_LABEL = "with a trial recruiting"  # signed Shreshth 2026-12-13
A_COL = "Approved medicines"  # signed Shreshth 2026-12-13
T_COL = "Trials recruiting"  # signed Shreshth 2026-12-13
NAME_COL = "Disease"  # signed Shreshth 2026-12-13
NOT_TITLE = "What this does not mean"  # signed Shreshth 2026-12-13
STRIP_KEY = "Each column is a disease, A to Z. Top half: " + A_LABEL + ". Bottom half: " + T_LABEL + "."  # signed Shreshth 2026-12-13
STRIP_LABEL = "{n} diseases, A to Z. {a} " + A_LABEL + ". {t} " + T_LABEL + "."  # signed Shreshth 2026-12-13
LETTERS_LABEL = "Diseases by first letter"  # signed Shreshth 2026-12-13
CHIPS_LABEL = "Show"  # signed Shreshth 2026-12-13
CHIPS = ((doctor_view.ALL, "All"), (doctor_view.APPROVED, "With an approved medicine"),  # signed Shreshth 2026-12-13
         (doctor_view.RECRUITING, "With a trial recruiting"), (doctor_view.BOTH, "Both"),
         (doctor_view.NEITHER, "Neither"))
ORDER = "Order"  # signed Shreshth 2026-12-13
ORDERS = ((doctor_view.A_TO_Z, "A to Z"), (doctor_view.MOST_APPROVED, A_COL),  # signed Shreshth 2026-12-13
          (doctor_view.MOST_RECRUITING, T_COL))
SHOWING = "Showing {n} {d} starting with {letter}."  # signed Shreshth 2026-12-13
CHIP_WORDS = {doctor_view.APPROVED: A_LABEL, doctor_view.RECRUITING: T_LABEL,  # signed Shreshth 2026-12-13
              doctor_view.BOTH: "with an approved medicine and a trial recruiting",
              doctor_view.NEITHER: "with no approved medicine and no trial recruiting", doctor_view.ALL: ""}
JOIN = ", "  # signed Shreshth 2026-12-13  # the filter words follow "Showing ..." after this, in the page and the script
GAP = "Some diseases are not in any department yet, so one may be missing here. The full list is in"  # signed Shreshth 2026-12-13
GAP_LINK = "Diseases A to Z"  # signed Shreshth 2026-12-13
INDEX_GAP = ("A disease can sit in more than one department. Some are not in any department yet; "  # signed Shreshth 2026-12-13
             "the full list is in")
MEDICINES_SOURCE = "Medicines from Open Targets {release}."  # signed Shreshth 2026-12-13
CRUMB_HOME = "Moonlight"  # signed Shreshth 2026-12-13
# One plain line under each department's title (DOCTOR1g, Shreshth).
PLAIN: Dict[str, str] = {  # signed Shreshth 2026-12-13
    "cardiology": "Diseases of the heart and blood vessels.",
    "neurology": "Diseases of the brain, spinal cord and nerves.",
    "psychiatry": "Conditions of mood, thought and behaviour.",
    "nephrology-urology": "Diseases of the kidneys, urinary tract and male reproductive system.",  # signed Shreshth 2026-12-13
    "haematology": "Diseases of the blood and bone marrow.",
    "immunology": "Diseases of the immune system.",
    "endocrinology-metabolism": "Diseases of the hormone glands, nutrition and metabolism.",
    "gastroenterology-hepatology": "Diseases of the digestive system, liver and bile ducts.",
    "pulmonology": "Diseases of the lungs, airways and chest.",
    "dermatology": "Diseases of the skin, hair and nails.",
    "oncology": "Cancers and benign tumours.",
    "infectious-diseases": "Infections caused by bacteria, viruses, fungi and parasites.",
    "ophthalmology": "Diseases of the eye and vision.",
    "rheumatology-orthopaedics": "Diseases of the joints, muscles, bones and connective tissue.",
    "obstetrics-gynaecology": "Diseases of pregnancy, the female reproductive system and the breast.",  # signed Shreshth 2026-12-13
    "ear-nose-throat": "Diseases of the ear, nose and throat.",
}

# "What this does not mean": the first bullet is Shreshth's, on these pages only (the disease page keeps its own);
# the other two are signed sentences reused as they stand (PREP5, section D).
NOT_FIRST = ("Approved means approved in at least one country, according to the database. "  # signed Shreshth 2026-12-13
             "Nothing here says how well any medicine works.")
NOT_LINES = (NOT_FIRST, trials_page.FOOT, disease_page.RECRUITING_CAUTION)


# ---------------------------------------------------------------- small helpers

def href(slug: str = "", letter: str = "") -> str:
    """The clean address (ticket DOCTOR1h): /<slug> for a department, /departments for the index."""
    path = ("/" + slug) if slug else PATH
    return path + (f"?letter={letter}" if letter else "")


def showing_line(n: int, letter: str, chip: str = doctor_view.ALL) -> str:
    """"Showing 3 diseases starting with C." and, under a filter, the filter words after JOIN (the script does the same)."""
    line = SHOWING.format(n=n, d="disease" if n == 1 else "diseases", letter=letter)
    what = CHIP_WORDS.get(chip, "")
    return line[:-1] + JOIN + what + "." if what else line


def _n(x: Optional[int]) -> str:
    return f"{x:,}" if x is not None else ""


def _kind(d: doctor_view.Disease) -> str:
    """Which chip a row answers to: the builder's own filters."""
    if d.has_approved and d.has_recruiting:
        return doctor_view.BOTH
    if d.has_approved:
        return doctor_view.APPROVED
    if d.has_recruiting:
        return doctor_view.RECRUITING
    return doctor_view.NEITHER


# ---------------------------------------------------------------- the pieces

CSS = """
/* DOCTOR1b: Doctor View pages, from the v4 mockups. Built on /trials (TRIALS-D1). */
body[data-page="departments"] .main:has(.t-band){padding-bottom:0}
.t-sky.dv-hero{padding:16px 0 20px;gap:12px;flex-wrap:wrap}
.dv-crumb{display:flex;flex-wrap:wrap;align-items:center;gap:0 6px;margin:0;padding:0;list-style:none;font-size:13px;color:#C4D2D9}
.dv-crumb a{display:inline-flex;align-items:center;min-height:44px;min-width:44px;color:#C4D2D9}
.dv-kind{font-size:11px;font-weight:750;text-transform:uppercase;letter-spacing:.13em;color:#E9B45B;margin:0}
.t-sky p.dv-beta{margin:0;padding:6px 12px;border:1px solid #E9B45B;border-radius:10px;font-size:13px;line-height:1.4;color:#F5F0E8;align-self:flex-start;max-width:100%;box-sizing:border-box}
.t-lead{container-type:inline-size}
.t-sky h1.dv-h1,.t-sky h1.dx-h1{font-size:min(88px,calc(100cqi / 8.8));letter-spacing:-.045em;line-height:1.02;overflow-wrap:normal}
.t-sky .t-line{font-size:15px;line-height:1.45}
.dv-nums{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;width:100%;margin:0}
.dx-nums{flex:0 0 auto}
.dv-num{display:flex;flex-direction:column;gap:2px;min-width:0;margin:0}
.dv-num b{font-family:"Space Grotesk",system-ui,sans-serif;font-weight:700;font-size:28px;letter-spacing:-.04em;line-height:1;font-variant-numeric:tabular-nums;color:#F5F0E8}
.dv-num span{font-size:12px;line-height:1.3;color:#C4D2D9}
.dv-strip{flex-basis:100%;margin:0;display:flex;flex-direction:column;gap:6px;min-width:0}
.dv-strip svg{display:block;width:100%;height:28px}
.dv-strip .m-a{fill:var(--teal)}.dv-strip .m-t{fill:#E9B45B}.dv-strip .m-n{fill:#22385A}
.dv-strip figcaption{font-size:12px;line-height:1.4;color:#C4D2D9}
.dv-not{margin:20px 0;background:var(--paper);border:1px solid var(--line);border-left:4px solid var(--teal);border-radius:12px;padding:10px 14px}
.dv-not h2{font-family:"Space Grotesk",system-ui,sans-serif;font-size:16px;letter-spacing:-.01em;margin:0 0 4px}
.dv-not ul{margin:0;padding-left:16px;font-size:12.5px;line-height:1.45}
.dv-scroll{display:flex;gap:6px;overflow-x:auto;margin:0;padding:2px 0 4px;list-style:none;scrollbar-width:thin;min-width:0}
.dv-scroll li{flex:none}
.dv-letters a{display:flex;flex-direction:column;align-items:center;justify-content:center;min-width:44px;min-height:48px;padding:0 6px;border:1px solid var(--line);border-radius:10px;background:var(--paper);color:var(--teal-text);text-decoration:none;box-sizing:border-box}
.dv-letters b{font-family:"Space Grotesk",system-ui,sans-serif;font-size:17px;font-weight:650;line-height:1.1}
.dv-letters small{font-size:11px;color:var(--muted);font-variant-numeric:tabular-nums}
.dv-letters a[aria-current]{background:var(--night-fill,#287D7C);border-color:var(--night-fill,#287D7C);color:var(--night-fill-text,#fff)}
.dv-letters a[aria-current] small{color:inherit}
.dv-chip{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 14px;border-radius:999px;border:1px solid var(--line);background:var(--paper);color:var(--navy);font-size:14px;font-weight:600;white-space:nowrap}
.dv-chip .t-n{color:var(--muted);font-weight:400}
.dv-chip[aria-pressed=true]{background:var(--night-fill,#287D7C);border-color:var(--night-fill,#287D7C);color:var(--night-fill-text,#fff)}
.dv-chip[aria-pressed=true] .t-n{color:inherit}
.dv-tools{display:flex;flex-direction:column;gap:8px;min-width:0}
.dv-scroll[hidden],.dv-sort[hidden]{display:none}
.dv-listhead{display:flex;align-items:center;justify-content:space-between;gap:10px;border-bottom:2px solid var(--teal);padding:0 2px 2px}
.dv-listhead h2{margin:0;font-size:24px}
.dv-listhead h2 span{font-family:system-ui,sans-serif;font-size:12px;font-weight:400;letter-spacing:0;color:var(--muted);margin-left:6px}
.dv-sort{display:flex;align-items:center;gap:6px;font-size:12px;color:var(--muted)}
.dv-sort select{min-height:44px;border:1px solid var(--line);border-radius:9px;background:var(--paper);color:var(--navy);font-size:14px;padding:0 8px}
.dv-cols,.dv-row{display:grid;grid-template-columns:minmax(0,1fr) 68px 68px;gap:8px;align-items:center}
.dv-cols{font-size:11px;line-height:1.25;color:var(--muted);font-weight:650;padding:8px 2px 4px;text-align:right}
.dv-cols span:first-child{text-align:left}
.dv-list{list-style:none;margin:0;padding:0}
.dv-row{border-bottom:1px solid var(--line);padding:0 2px}
.dv-row[hidden]{display:none}
.dv-two .dv-cols,.dv-two .dv-row{grid-template-columns:minmax(0,1fr) 68px}
.dv-row a{display:flex;align-items:center;min-height:48px;padding:6px 0;font-size:15.5px;font-weight:500;line-height:1.3;color:var(--teal-text);text-decoration:none;overflow-wrap:anywhere}
.dv-row a:hover{text-decoration:underline;text-underline-offset:3px}
.dv-row span{text-align:right;font-variant-numeric:tabular-nums;font-size:15px;font-weight:650;color:var(--navy)}
.dv-row span.z{color:var(--muted);font-weight:400}
.dv-shown{margin:8px 0 0;font-size:13px;color:var(--muted)}
body[data-page="departments"] .main p a{display:inline;min-height:0;padding:13px 0}
.dx-grid{display:grid;grid-template-columns:minmax(0,1fr);gap:10px;list-style:none;margin:0 0 20px;padding:0}
.dx-grid+.dv-shown{margin-top:0}
.dx-card{display:flex;flex-direction:column;gap:8px;height:100%;min-height:44px;background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:14px 16px;text-decoration:none;color:var(--navy);box-sizing:border-box;min-width:0}
a.dx-card:hover{border-color:var(--teal)}a.dx-card:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.dx-top{display:flex;align-items:baseline;justify-content:space-between;gap:10px;min-width:0}
.dx-name{font-family:"Space Grotesk",system-ui,sans-serif;font-weight:650;font-size:18px;letter-spacing:-.02em;line-height:1.2;color:var(--teal-text);overflow-wrap:anywhere;min-width:0}
.dx-n{font-family:"Space Grotesk",system-ui,sans-serif;font-weight:700;font-size:30px;letter-spacing:-.04em;line-height:1;font-variant-numeric:tabular-nums;text-align:right}
.dx-n small{display:block;font-family:system-ui,sans-serif;font-size:12px;font-weight:400;letter-spacing:0;color:var(--muted)}
.dx-facts{display:flex;flex-direction:column;gap:2px;font-size:13.5px}
.dx-facts b{font-variant-numeric:tabular-nums}
@media(max-width:759px){.dv-kind{display:none}}
@media(max-width:379px){.dv-listhead{flex-direction:column;align-items:flex-start;gap:4px}}
@media(min-width:620px){.dx-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(min-width:760px){
.t-sky.dv-hero{padding:36px 0 32px;gap:20px 48px}
.dv-nums{display:flex;flex-direction:column;gap:12px;flex:0 0 300px;width:auto}
.dx-nums{flex:0 0 auto}
.dv-num{flex-direction:row;align-items:baseline;gap:12px}
.dv-num b{font-size:44px}.dv-num.big b{font-size:96px}
.dv-num span{font-size:14px}
.dv-strip svg{height:36px}
.dv-not{padding:14px 18px}.dv-not h2{font-size:18px}.dv-not ul{font-size:14px}
.dv-scroll{flex-wrap:wrap;overflow:visible}
.dv-cols,.dv-row{grid-template-columns:minmax(0,1fr) 150px 150px;gap:14px}
.dv-cols{font-size:12px}
.dv-two .dv-cols,.dv-two .dv-row{grid-template-columns:minmax(0,1fr) 150px}
}
@media(min-width:960px){.dx-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
/* DVA1-FIX: phones and the largest text size, from DA's audit as amended by MAIN 13. */
@media(max-width:759px){.t-sky.dv-hero{flex-wrap:nowrap}}
@media(max-width:759px){.dv-scroll{padding-bottom:12px}.dv-tools{margin-bottom:12px}}
@media(max-width:759px){.dv-cols,.dv-row{grid-template-columns:minmax(0,1fr) 4.4em 4.4em}.dv-two .dv-cols,.dv-two .dv-row{grid-template-columns:minmax(0,1fr) 4.4em}}
body[data-page="departments"] .site-header .brandline{flex-wrap:wrap;row-gap:4px}
body[data-page="departments"] .t-sky h1.dv-h1,body[data-page="departments"] .t-sky h1.dx-h1{overflow-wrap:break-word;hyphens:auto}
body[data-page="departments"] .dv-listhead{flex-wrap:wrap}
body[data-page="departments"] .dv-sort{flex-wrap:wrap;min-width:0;max-width:100%}
body[data-page="departments"] .dv-sort select{max-width:100%}
body[data-page="departments"] .footer-links{flex-wrap:wrap}
body[data-page="departments"] .al-row input[type=email]{min-width:0;max-width:100%}
body[data-page="departments"] .safety-inner span{text-wrap:pretty}
"""

# DEPT1 (MAIN 14): /departments only, so the department pages are drawn byte for byte as before. The band is /diseases'
# own (disease_index.IX_CSS); these lines fit the Doctor View pieces in it: the band sits under the header as /diseases'
# does, and the Beta line is one quiet line in the band's muted text, as .ix-nums, not a boxed outline. From 1100 px the
# page, header, safety line and footer are 1016 wide, as REFRESH1 makes /diseases (MAIN 14, DEPT1 round 2).
index_css = """
body[data-page="departments"] .main:has(.dx-band){padding-top:0}
.ix-band .dv-crumb{margin:0}
.ix-band p.dv-beta{margin:6px 0 0;padding:0;border:0;font-size:13px;line-height:1.5;color:#C4D2D9;max-width:40ch}
@media(min-width:1100px){body:has(.dx-band) main.wrap,body:has(.dx-band) .site-header .wrap,body:has(.dx-band) .safety-inner,body:has(.dx-band) .site-footer .wrap{max-width:1016px}}
"""

SCRIPT = """<script>(function(){
var L=document.getElementById('dv-letters');if(!L)return;
var on=L.querySelector('a[aria-current]');if(!on)return;
var cur=on.dataset.l,f='all';
var rows=[].slice.call(document.querySelectorAll('.dv-row')),ul=document.getElementById('dv-ul');
var W=JSON.parse(document.getElementById('dv-words').textContent);
[].forEach.call(document.querySelectorAll('[data-dv-js]'),function(e){e.hidden=false;});
function ok(r){var k=r.dataset.k;return f=='all'||k==f||((f=='approved'||f=='recruiting')&&k=='both');}
function draw(){
 var inL=rows.filter(function(r){return r.dataset.l==cur;}),n=0;
 rows.forEach(function(r){var s=r.dataset.l==cur&&ok(r);r.hidden=!s;if(s)n++;});
 var c={all:inL.length,approved:0,recruiting:0,both:0,neither:0};
 inL.forEach(function(r){var k=r.dataset.k;c[k]++;if(k=='both'){c.approved++;c.recruiting++;}});
 [].forEach.call(document.querySelectorAll('[data-c]'),function(e){e.textContent=c[e.dataset.c];});
 document.getElementById('dv-letter').textContent=cur;
 document.getElementById('dv-count').textContent=n+' '+(n==1?W.one:W.many);
 var what=W.chip[f]||'';
 document.getElementById('dv-shown').textContent=W.showing.replace('{n}',n).replace('{d}',n==1?W.one:W.many).replace('{letter}',cur).replace(/\\.$/,(what?W.join+what:'')+'.');
}
L.addEventListener('click',function(e){var a=e.target.closest('a');if(!a)return;e.preventDefault();
 [].forEach.call(L.querySelectorAll('a'),function(x){x.removeAttribute('aria-current');});a.setAttribute('aria-current','true');cur=a.dataset.l;draw();
 if(history.replaceState)history.replaceState(null,'',a.getAttribute('href'));});
[].forEach.call(document.querySelectorAll('.dv-chip'),function(b){b.addEventListener('click',function(){
 [].forEach.call(document.querySelectorAll('.dv-chip'),function(x){x.setAttribute('aria-pressed','false');});b.setAttribute('aria-pressed','true');f=b.dataset.f;draw();});});
var S=document.getElementById('dv-sort');
if(S)S.addEventListener('change',function(){var v=this.value;
 rows.sort(function(a,b){if(v=='a-z')return a.dataset.i-b.dataset.i;var d=(+b.dataset[v])-(+a.dataset[v]);return d||a.dataset.i-b.dataset.i;});
 rows.forEach(function(r){ul.appendChild(r);});});
draw();
})();</script>"""


def _crumb(*links: Tuple[str, str]) -> str:
    parts = []
    for i, (url, words) in enumerate(links):
        if i:
            parts.append('<li aria-hidden="true">›</li>')
        parts.append(f'<li><a href="{esc(url)}">{esc(words)}</a></li>')
    return f'<nav aria-label="Breadcrumb"><ol class="dv-crumb">{"".join(parts)}</ol></nav>'


def _tags(kind: str = "") -> str:
    """The kind label (a department page only) and the Beta label, on every Doctor View page."""
    k = f'\n<p class="dv-kind">{esc(kind)}</p>' if kind else ""
    return f'{k}\n<p class="dv-beta">{esc(BETA)}</p>'


def _not_box() -> str:
    items = "".join(f"<li>{esc(line)}</li>" for line in NOT_LINES)
    return (f'<aside class="dv-not" aria-labelledby="dv-not"><h2 id="dv-not">{esc(NOT_TITLE)}</h2>'
            f"<ul>{items}</ul></aside>")


def _band() -> str:
    """The /trials band, only while /trials answers."""
    if not trials_page.enabled():
        return ""
    return (f'<section class="t-band"><div>{trials_page.BAND}</div><a href="{trials_page.PATH}">'
            f'{esc(trials_page.BAND_BUTTON)} <span aria-hidden="true">→</span></a></section>')


def _sources(checked: Optional[str], release: str) -> str:
    trials_line = esc(trials_page.SOURCE_LINE.format(date=disease_page.day_words(checked))) + " " if checked else ""
    return f'<p class="dv-shown">{trials_line}{esc(MEDICINES_SOURCE.format(release=release))}</p>'


# Ticket DOCTOR1h. The short names that 301 to a department's clean address (Shreshth, 13 Dec 2026).
SHORT_NAMES: Dict[str, str] = {
    "nephrology": "nephrology-urology", "urology": "nephrology-urology", "ent": "ear-nose-throat",
    "gastroenterology": "gastroenterology-hepatology", "hepatology": "gastroenterology-hepatology",
    "endocrinology": "endocrinology-metabolism", "rheumatology": "rheumatology-orthopaedics",
    "orthopaedics": "rheumatology-orthopaedics", "obstetrics": "obstetrics-gynaecology",
    "gynaecology": "obstetrics-gynaecology"}

# Descriptions, signed Shreshth 2026-12-13. The titles are the signed INDEX_TITLE and the department names.
INDEX_DESCRIPTION = ("Browse diseases by speciality, with their approved medicines and trials recruiting "
                     "now.")  # signed Shreshth 2026-12-13
DEPARTMENT_DESCRIPTION = ("Explore diseases in {name}, with their approved medicines and trials recruiting "
                          "now.")  # signed Shreshth 2026-12-13


def clean_slugs() -> Tuple[str, ...]:
    """The 16 department slugs from departments.json (the clean addresses), without reading any build file."""
    return doctor_view.department_slugs()


def and_spellings() -> Dict[str, str]:
    """Ticket ADDR1. A department name written with "-and-" in the address, mapped to its real slug.

    Read from departments.json only. "Obstetrics and gynaecology" is written
    obstetrics-and-gynaecology and belongs at obstetrics-gynaecology. "Ear, nose and throat"
    is written ear-nose-and-throat. A name with no separate "and" adds nothing.
    """
    from moonlight import departments as dep
    found: Dict[str, str] = {}
    for dept in dep.departments():
        written = re.sub(r"[^a-z0-9]+", "-", dept.name.casefold().replace(",", " ")).strip("-")
        if written != dept.slug and "-and-" in written:
            found[written] = dept.slug
    return found


def canonical(slug: str = "") -> str:
    return disease_page.SITE + href(slug)


def _page(title: str, main: str, extras: Mapping[str, str], script: str = "", description: str = "",
          canonical_url: str = "", css: str = "") -> str:
    head = disease_page._head(title, description or None, canonical_url or None, "index",
                              extra_css=trials_page.CSS + trials_page.NIGHT_CSS + CSS + css, share=True)
    footer = disease_page._footer(**extras)
    tail = disease_page._umami_only() + script
    return disease_page._shell(head, main, footer, ' data-page="departments"', tail)


def sitemap_text(view: doctor_view.View) -> str:
    """sitemap-departments.xml (ticket DOCTOR1h): /departments and each department's clean address."""
    slugs = sorted(view.pages)
    urls = [canonical()] + [canonical(slug) for slug in slugs]
    body = "".join(f"<url><loc>{esc(u)}</loc></url>\n" for u in urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + body + "</urlset>\n")


# "Departments · {n} specialties · A to Z" signed Shreshth 2026-12-13. The one new row, second in "Or browse", in the
# same markup as the other rows; added here so home_page.py stays untouched.
HOME_ROW = ('<li><a class="home-row" href="/departments"><span><b>Departments</b> '
            '<span class="home-count">· {n} specialties · A\u00a0to\u00a0Z</span></span></a></li>')
_HOME_ROWS = '<ul class="home-rows">'


def with_home_row(page: str, n: int) -> str:
    """The home page with the Departments row after its first row; unchanged if the rows are not there."""
    start = page.find(_HOME_ROWS)
    end = page.find("</li>", start) if start >= 0 else -1
    if end < 0:
        return page
    end += len("</li>")
    return page[:end] + HOME_ROW.format(n=disease_page.num(n)) + page[end:]


# "Browse diseases by department." signed Shreshth 2026-12-13
DISEASES_LINE = f'<p class="dv-way">Browse diseases by <a href="{PATH}">department</a>.</p>'
# REFRESH1: on the redrawn /diseases the line goes under the definition line, inside the navy band, as drawn.
_DISEASES_H1 = re.compile(r'(<h1[^>]*>.*?</h1>(?:<p class="ix-def">.*?</p>)?)', re.S)


def with_diseases_line(page: str) -> str:
    """The /diseases landing, with its one line under the heading (ticket DOCTOR1h)."""
    return _put_under(page, _DISEASES_H1, DISEASES_LINE)


# ---------------------------------------------------------------- ways in (ticket DOCTOR1f)
# Two lines in Shreshth's words, signed 13 Dec 2026. api.py adds them only while DOCTOR_VIEW_ENABLED is on; off,
# neither page is touched. The disease line is worked out from the same view the department pages use, so it can
# never name a department whose page does not list the disease.
TRIALS_LINE = (f'<p class="dv-way">Browse diseases by <a href="{PATH}">hospital department</a> (beta).</p>')
way_css = ('<style>.dv-way{margin:8px 0;font-size:15px;line-height:1.5;color:inherit}'
           '.dv-way a{color:inherit;text-decoration:underline}</style>')
_TRIALS_H1 = re.compile(r'(<h1 id="t-h1">.*?</h1>)', re.S)
_DISEASE_H1 = re.compile(r'(<h1 id="disease-title">.*?</h1>)', re.S)
_names: Dict[int, Tuple[doctor_view.View, Dict[str, Tuple[Tuple[str, str], ...]]]] = {}


def _departments_by_disease(view: doctor_view.View) -> Dict[str, Tuple[Tuple[str, str], ...]]:
    """disease id -> ((slug, name), ...) A to Z by name, from the view's own department pages (kept for a view)."""
    kept = _names.get(id(view))
    if kept is not None and kept[0] is view:
        return kept[1]
    found: Dict[str, list] = {}
    for page in view.pages.values():
        for disease in page.diseases:
            found.setdefault(disease.id, []).append((page.slug, page.name))
    made = {i: tuple(sorted(pairs, key=lambda p: (p[1].casefold(), p[0]))) for i, pairs in found.items()}
    _names.clear()
    _names[id(view)] = (view, made)
    return made


def disease_line(view: Optional[doctor_view.View], disease_id: str) -> str:
    """"In Doctor View: <names> (beta)." or "" when the disease is in no department."""
    pairs = _departments_by_disease(view).get(disease_id, ()) if view is not None else ()
    if not pairs:
        return ""
    links = ", ".join(f'<a href="{href(slug)}">{esc(name)}</a>' for slug, name in pairs)
    return f'<p class="dv-way">In Doctor View: {links} (beta).</p>'


def _put_under(page: str, heading: "re.Pattern[str]", line: str) -> str:
    if not line or not heading.search(page):
        return page
    page = heading.sub(lambda m: m.group(1) + line, page, count=1)
    return page.replace("</head>", way_css + "</head>", 1)


def with_trials_line(page: str) -> str:
    """The /trials landing page, with its line under the heading."""
    return _put_under(page, _TRIALS_H1, TRIALS_LINE)


def with_disease_line(page: str, view: Optional[doctor_view.View], disease_id: str) -> str:
    """A disease page, with its line under the disease name; unchanged when the disease is in no department."""
    return _put_under(page, _DISEASE_H1, disease_line(view, disease_id))


# ---------------------------------------------------------------- /departments

def index_page(view: doctor_view.View, extras: Mapping[str, str]) -> str:
    """Every department, A to Z by name, each with the builder's counts."""
    index = view.index
    trials = view.checked is not None
    tiles = []
    for slug, name, counts in sorted(index.departments, key=lambda d: (d[1].casefold(), d[0])):
        t_line = (f'<span><b>{_n(counts.with_recruiting)}</b> {esc(T_LABEL)}</span>'
                  if trials and counts.with_recruiting is not None else "")
        tiles.append(
            f'<li><a class="dx-card" href="{esc(href(slug))}"><span class="dx-top">'
            f'<span class="dx-name">{esc(name)}</span>'
            f'<span class="dx-n">{_n(counts.diseases)}<small>{esc(DISEASES)}</small></span></span>'
            f'<span class="dx-facts"><span><b>{_n(counts.with_approved)}</b> {esc(A_LABEL)}</span>'
            f'{t_line}</span></a></li>')
    # DEPT1 (MAIN 14): the band is /diseases' own (disease_index's .ix-band): the heading with its gold part, the
    # line under it, one gold number with its word under it, then the Beta line as one quiet line below the count.
    main = f"""<section class="ix-band dx-band" aria-labelledby="dv-h1">
<div class="ix-lead">
{_crumb(("/", CRUMB_HOME))}
{disease_index._gold_h1(INDEX_H1, ' class="dv-h1 dx-h1" id="dv-h1"')}
<p class="ix-def">{esc(INDEX_LINE)}</p>
</div>
<div class="ix-count"><b class="ix-num">{_n(len(index.departments))}</b><p class="ix-numl">{esc(DEPARTMENTS)}</p>
<p class="dv-beta">{esc(BETA)}</p></div>
</section>
{_not_box()}
<ul class="dx-grid">{"".join(tiles)}</ul>
<p class="dv-shown">{esc(INDEX_GAP)} <a href="/diseases">{esc(GAP_LINK)}</a>.</p>
{_sources(view.checked, view.release)}
{_band()}"""
    return _page(f"{INDEX_TITLE} | {BRAND}", main, extras, description=INDEX_DESCRIPTION,
                 canonical_url=canonical(), css=disease_index.IX_CSS + index_css)


# ---------------------------------------------------------------- /departments/<slug>

def _strip(rows: Sequence[doctor_view.Disease], trials: bool) -> str:
    w = 4
    if trials:
        cols = "".join(
            f'<rect x="{i * w}" y="0" width="3" height="13" class="{"m-a" if r.has_approved else "m-n"}"/>'
            f'<rect x="{i * w}" y="15" width="3" height="13" class="{"m-t" if r.has_recruiting else "m-n"}"/>'
            for i, r in enumerate(rows))
    else:
        cols = "".join(f'<rect x="{i * w}" y="0" width="3" height="28" class="{"m-a" if r.has_approved else "m-n"}"/>'
                       for i, r in enumerate(rows))
    return (f'<svg viewBox="0 0 {max(len(rows), 1) * w} 28" preserveAspectRatio="none" aria-hidden="true">'
            f'{cols}</svg>')


def _figure(page: doctor_view.DepartmentPage) -> str:
    """The A to Z strip. With no trials index there is no bottom half, so no key is shown for it."""
    if not page.trials_known:
        return f'<figure class="dv-strip" aria-hidden="true">{_strip(page.diseases, False)}</figure>'
    c = page.counts
    label = STRIP_LABEL.format(n=_n(c.diseases), a=_n(c.with_approved), t=_n(c.with_recruiting))
    svg = _strip(page.diseases, True).replace('aria-hidden="true"', f'role="img" aria-label="{esc(label)}"', 1)
    return f'<figure class="dv-strip">{svg}<figcaption>{esc(STRIP_KEY)}</figcaption></figure>'


def start_letter(page: doctor_view.DepartmentPage, letter: Optional[str]) -> Optional[str]:
    """The letter a page opens on: the one asked for if the department has a disease under it, else the
    first letter A to Z with a disease, and 0-9 only when no letter has one."""
    have = [key for key, n in page.letters if n]
    if letter in have:
        return letter
    return next((key for key in have if key != "0-9"), have[0] if have else None)


def department_page(view: doctor_view.View, page: doctor_view.DepartmentPage, letter: Optional[str],
                    extras: Mapping[str, str]) -> str:
    """One department, open on one letter. Every row is on the page; rows under other letters start hidden,
    so the letter tiles, the chips and the Order menu work without asking the server again."""
    trials = page.trials_known
    start = start_letter(page, letter)
    tiles = "".join(
        f'<li><a href="{esc(href(page.slug, key))}#dv-list" data-l="{esc(key)}"'
        + (' aria-current="true"' if key == start else "")
        + f'><b>{esc(key)}</b><small>{n}</small></a></li>'
        for key, n in page.letters if n)
    here = page.counts_under(start) if start else page.counts_under(None)
    shown_counts = {doctor_view.ALL: here.diseases, doctor_view.APPROVED: here.with_approved,
                    doctor_view.RECRUITING: here.with_recruiting, doctor_view.BOTH: here.both,
                    doctor_view.NEITHER: here.neither}
    chips = "".join(
        f'<li><button type="button" class="dv-chip" data-f="{f}" '
        f'aria-pressed="{"true" if f == doctor_view.ALL else "false"}">{esc(w)} '
        f'<span class="t-n" data-c="{f}">{shown_counts[f]}</span></button></li>'
        for f, w in CHIPS if trials or f in (doctor_view.ALL, doctor_view.APPROVED))
    orders = "".join(
        f'<option value="{v}"' + (" selected" if v == doctor_view.DEFAULT_ORDER else "") + f'>{esc(w)}</option>'
        for v, w in ORDERS if trials or v != doctor_view.MOST_RECRUITING)

    def num(v: Optional[int]) -> str:
        return f'<span class="{"" if v else "z"}">{v}</span>'

    items = "".join(
        f'<li class="dv-row" data-l="{esc(d.letter)}" data-k="{_kind(d)}" data-approved="{d.approved}" '
        f'data-recruiting="{d.recruiting or 0}" data-i="{i}"' + ("" if d.letter == start else " hidden") + '>'
        f'<a href="/disease/{esc(d.slug)}">{esc(d.name)}</a>{num(d.approved)}'
        + (num(d.recruiting) if trials else "") + '</li>'
        for i, d in enumerate(page.diseases))
    one, many = "disease", "diseases"
    n_here = here.diseases
    showing = showing_line(n_here, start or "")
    words = {"one": one, "many": many, "showing": SHOWING, "chip": CHIP_WORDS, "join": JOIN}
    words_json = json.dumps(words, ensure_ascii=False).replace("<", "\\u003c")
    plain = PLAIN.get(page.slug)
    plain_line = f'\n<p class="t-line">{esc(plain)}</p>' if plain else ""
    c = page.counts
    t_num = (f'\n<p class="dv-num"><b>{_n(c.with_recruiting)}</b><span>{esc(T_LABEL)}</span></p>'
             if trials else "")
    t_col = f"<span>{esc(T_COL)}</span>" if trials else ""
    two = "" if trials else " dv-two"
    main = f"""<section class="t-sky dv-hero" aria-labelledby="dv-h1">
<div class="t-lead">
{_crumb(("/", CRUMB_HOME), (PATH, INDEX_TITLE))}
{_tags(KIND)}
<h1 class="dv-h1" id="dv-h1">{esc(page.name)}</h1>{plain_line}
</div>
<div class="dv-nums">
<p class="dv-num big"><b>{_n(c.diseases)}</b><span>{esc(DISEASES)}</span></p>
<p class="dv-num"><b>{_n(c.with_approved)}</b><span>{esc(A_LABEL)}</span></p>{t_num}
</div>
{_figure(page)}
</section>
{_not_box()}
<div class="dv-tools">
<nav aria-label="{esc(LETTERS_LABEL)}"><ul class="dv-scroll dv-letters" id="dv-letters">{tiles}</ul></nav>
<ul class="dv-scroll" aria-label="{esc(CHIPS_LABEL)}" data-dv-js hidden>{chips}</ul>
</div>
<section id="dv-list" class="{two.strip()}" aria-labelledby="dv-lh">
<div class="dv-listhead"><h2 id="dv-lh"><b id="dv-letter">{esc(start or "")}</b><span id="dv-count">{n_here} {one if n_here == 1 else many}</span></h2>
<label class="dv-sort" data-dv-js hidden>{esc(ORDER)} <select id="dv-sort">{orders}</select></label></div>
<div class="dv-cols" aria-hidden="true"><span>{esc(NAME_COL)}</span><span>{esc(A_COL)}</span>{t_col}</div>
<ul class="dv-list" id="dv-ul">{items}</ul>
<p class="dv-shown" id="dv-shown" aria-live="polite">{esc(showing)}</p>
<p class="dv-shown">{esc(GAP)} <a href="/diseases">{esc(GAP_LINK)}</a>.</p>
{_sources(view.checked, view.release)}
</section>
{_band()}
<script type="application/json" id="dv-words">{words_json}</script>"""
    return _page(f"{page.name} | {INDEX_TITLE} | {BRAND}", main, extras, SCRIPT,
                 DEPARTMENT_DESCRIPTION.format(name=page.name), canonical(page.slug))
