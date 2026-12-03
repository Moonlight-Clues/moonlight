"""DW1 mockups. Writes the 390 px mockup pages next to this file.

Run: python3 docs/dw1/build.py
Every name, count and sentence below was read on 3 Dec 2026 from the live
site (moonlightclues.com, /disease/... and /api/clues) or from the Open Targets
Platform 26.09 GraphQL API. Nothing here is built; these are pictures.
"""
from pathlib import Path

HERE = Path(__file__).parent

DIS = ('<svg class="g" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="5.6" fill="none" '
       'stroke="currentColor" stroke-width="2"/><circle cx="8" cy="8" r="1.8" fill="currentColor"/></svg>')
MED = ('<svg class="g" viewBox="0 0 16 16" aria-hidden="true"><rect x="1.6" y="4.6" width="12.8" height="6.8" rx="3.4" '
       'fill="none" stroke="currentColor" stroke-width="2"/><path d="M8 4.6v6.8" stroke="currentColor" stroke-width="2"/></svg>')
PRO = ('<svg class="g" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.6 13.6 4.8v6.4L8 14.4 2.4 11.2V4.8z" '
       'fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>')
UP = ('<span class="direction" title="The medicine turns this protein up"><svg aria-hidden="true" fill="none" '
      'stroke="currentColor" stroke-width="1.8" viewBox="0 0 16 16"><path d="M8 13V3m-4 4 4-4 4 4"/></svg>Up</span>')
DOWN = ('<span class="direction" title="The medicine turns this protein down"><svg aria-hidden="true" fill="none" '
        'stroke="currentColor" stroke-width="1.8" viewBox="0 0 16 16"><path d="M8 3v10m-4-4 4 4 4-4"/></svg>Down</span>')
UNK = '<span class="direction" title="The database does not say up or down">Unknown</span>'

SAFETY = "For learning and research exploration, not medical advice. Never start, stop or change any medicine without a doctor."
DOCTOR = '<p class="doctor-line">Talk to your doctor before changing any medicine.</p>'
CATCH = ('<div class="ending">But there is a catch. Nobody knows from our information if the disease needs this '
         'protein turned up or down. So this is a clue to read about. Never start, stop or change any medicine without a doctor.</div>')
HOW = ('<div class="how"><svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" '
       'fill="none" stroke="currentColor" stroke-width="2"/><path d="m16 16 5 5" stroke="currentColor" stroke-width="2"/></svg>'
       '<div><p><b>How we know:</b> from the Open Targets Platform 26.09, read 3 Dec 2026, and ClinicalTrials.gov, '
       'checked 3 Dec 2026. Each fact below names its source.</p><p>Hand corrections on this page: 0. '
       '<a href="#">Corrections</a></p></div></div>')


def page(title, body, wide=False):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300..700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="live.css"><link rel="stylesheet" href="mock.css"></head>
<body>
<header class="site-header"><div class="wrap"><div class="brandline"><a class="wordmark" href="#">Moonlight</a><span class="brand-dot" aria-hidden="true"></span></div>
<p class="tagline">An open-source explorer of medicines and trials for any disease, built from public research data.</p></div></header>
<div class="safety" role="note"><div class="wrap safety-inner"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M12 2 21 6v6c0 5-3.4 8.2-9 10-5.6-1.8-9-5-9-10V6l9-4Z"/><path d="M12 7v6m0 3h.01"/></svg><span>{SAFETY}</span></div></div>
<main class="wrap main"><section class="results"><div id="found">
{body}
</div></section></main>
<footer class="site-footer"><div class="wrap">
<div class="footer-row"><span class="contact">Found something wrong or have any feedback? Contact <a href="#">hello@moonlightclues.com</a></span></div>
<div class="footer-note">Moonlight · Research exploration only · Not clinical findings · Data from Open Targets and ClinicalTrials.gov · <a href="#">Corrections</a> · <a href="#">Paper</a></div>
<div class="build-line">Data: Open Targets release 26.09</div></div></footer>
<script>{{
for (const bar of document.querySelectorAll('.tabs')) {{
  const tabs = [...bar.querySelectorAll('.tab')];
  for (const t of tabs) t.addEventListener('click', e => {{
    e.preventDefault();
    for (const o of tabs) {{ o.setAttribute('aria-selected', o === t); const p = document.getElementById(o.dataset.p); if (p) p.hidden = o !== t; }}
  }});
}}
for (const a of document.querySelectorAll('a[href="#"]')) a.addEventListener('click', e => e.preventDefault());
}}</script>
</body></html>"""


def crumbs(kind, name):
    return (f'<nav aria-label="Breadcrumb"><ol class="crumbs"><li><a href="#">Moonlight</a><span class="sep" aria-hidden="true">›</span></li>'
            f'<li><span>{kind}</span><span class="sep" aria-hidden="true">›</span></li><li><span aria-current="page">{name}</span></li></ol></nav>')


def tiles(items, four=False):
    cls = "tiles four" if four else "tiles"
    return f'<div class="{cls}">' + "".join(f'<a class="tile" href="#"><span class="num">{n}</span><span class="lab">{l}</span></a>' for n, l in items) + "</div>"


def tabbar(items, four=False):
    out = '<nav class="tabs%s" role="tablist">' % (" four" if four else "")
    for i, (pid, label, count, clue) in enumerate(items):
        out += (f'<a class="tab{" clue" if clue else ""}" href="#" role="tab" data-p="{pid}" aria-selected="{"true" if i == 0 else "false"}">'
                f'{label} <span class="tab-count">({count})</span></a>')
    return out + "</nav>"


def panel(pid, inner, first=False):
    return f'<section class="panel" id="{pid}" role="tabpanel"{"" if first else " hidden"}>{inner}</section>'


def link_card(glyph, name, lines, foot_left, foot_right):
    return (f'<article class="card"><div class="card-top"><div class="card-title"><div><h3 class="lk">{glyph}<a href="#">{name}</a></h3>'
            f'{lines}</div></div></div><div class="card-foot">{foot_left}<a class="go" href="#">{foot_right}</a></div></article>')


def prow(glyph, name, sub="", extra=""):
    return (f'<div class="prow"><p class="pname">{glyph}<b><a href="#">{name}</a></b>'
            f'{f"<span class=full>{sub}</span>" if sub else ""}</p>{extra}</div>')


def more(label):
    return f'<p class="more-btn"><button class="ghost-btn" type="button">{label}</button></p>'


# ---------------------------------------------------------------- medicine: Pentoxifylline (CHEMBL628)
CREDIT = '<figcaption>Drawn by Moonlight from ChEMBL data <span class="nw">(CC BY-SA 3.0)</span></figcaption>'


def mol(svg, name):
    """DW1.1. The flat drawing, a small SVG served from Moonlight's own site."""
    return f'<figure class="mol"><img src="{svg}" alt="Drawing of the {name} molecule" width="140" height="100">{CREDIT}</figure>'


PROTEIN_LABEL = '<figure class="mol mol-label"><p>Protein medicine</p></figure>'


def med_head(slug, name, lines, art, beside=True):
    """Name block with the drawing (or the Protein medicine label) beside it (A) or under it (B)."""
    words = f'<p class="kind">{MED}<span>Medicine</span></p><h1>{name}</h1>'
    if beside:
        return crumbs("Medicines", slug) + f'<div class="med-head"><div>{words}{lines}</div>{art}</div>'
    return crumbs("Medicines", slug) + words + art + lines


PENTOX_LINES = ('<p class="first-year">First approved: <a class="source-link" href="#">1984</a> (US)</p>'
                '<p class="facts-line">Small molecule</p>')
STATUS = f'<p class="status">{MED}<span>Approved for at least one disease, according to the database.</span></p>'
MED_TOP_A = med_head("pentoxifylline", "Pentoxifylline", PENTOX_LINES, mol("pentoxifylline.svg", "pentoxifylline")) + STATUS
MED_TOP_B = med_head("pentoxifylline", "Pentoxifylline", PENTOX_LINES, mol("pentoxifylline.svg", "pentoxifylline"), beside=False) + STATUS

TRIAL_ROWS = [("Cirrhosis of liver", "Phase 3"), ("Diabetic kidney disease", "Phase 3"), ("Erectile dysfunction", "Phase 3"),
              ("Metabolic dysfunction-associated steatohepatitis", "Phase 3"), ("Nephrotic syndrome", "Phase 3"), ("Sepsis", "Phase 3")]
TRIALS = ('<p class="tab-words">Diseases this medicine is being tested for. Being tested does not mean it works for them.</p>'
          '<p class="order-note">Highest trial phase first, then A to Z. Showing 6 of 86.</p>'
          '<div class="plist">' + "".join(prow(DIS, n, f'{p} · Source: ClinicalTrials.gov') for n, p in TRIAL_ROWS) + '</div>'
          + more("Show all 86"))

APPROVED = ('<p class="tab-words">Diseases this medicine is approved for in at least one country, according to the database. '
            'Nothing here says how well it works.</p>' + DOCTOR
            + '<div class="cards">' + link_card(DIS, "Intermittent vascular claudication",
                                                '<p class="first-year">Approved in: United States</p>',
                                                '<a class="source-link" href="#">Source record</a>', "Open the disease page →") + '</div>'
            + '<details class="wider-box"><summary>Approved for a wide group (1) <span data-part="tap">Tap to open</span></summary>'
            + '<p class="where-label">Not listed as approved for one exact disease. The database records the approval for a whole group of diseases.</p>'
            + '<div class="cards">' + link_card(DIS, "Cardiovascular disorder", "", '<a class="source-link" href="#">Source record</a>',
                                                "Open the group's page →") + '</div></details>')

CLUES_MED = ('<p class="tab-words">Diseases whose own page lists this medicine as a New clue. Connections worth reading about, never treatments.</p>'
             '<div class="cards">' + link_card(DIS, "Fragile X syndrome",
                                               f'<div class="protein-list"><div class="protein-row"><span class="protein-id">through PDE4D</span>'
                                               f'<span class="protein-facts">{DOWN}</span></div></div>',
                                               "", "Read this clue on its page →") + '</div>' + CATCH)

PROTEINS_MED = ('<div class="plist">'
                + prow(PRO, "PDE4D, PDE5A and 21 more",
                       "23 proteins the database lists in one row: phosphodiesterases",
                       f'<p class="row-facts">{DOWN}</p><details class="mini"><summary>Show all 23</summary>'
                       '<p class="chipline">PDE1A · PDE1B · PDE1C · PDE2A · PDE3A · PDE3B · PDE4A · PDE4B · PDE4C · PDE4D · PDE5A · PDE6A · '
                       'PDE6B · PDE6C · PDE6D · PDE6G · PDE6H · PDE7A · PDE7B · PDE8A · PDE8B · PDE9A · PDE10A</p></details>')
                + prow(PRO, "ADORA2A, ADORA2B", "adenosine A2a and A2b receptors", f'<p class="row-facts">{DOWN}</p>')
                + '</div>')


def med_a():
    body = (MED_TOP_A + HOW
            + tiles([("1", "disease it is approved for"), ("86", "diseases in trials"), ("25", "proteins it acts on")])
            + tabbar([("a1", "Approved", 1, False), ("a2", "In trials", 86, False), ("a3", "New clues", 1, True)])
            + panel("a1", APPROVED, True) + panel("a2", TRIALS) + panel("a3", CLUES_MED)
            + f'<section class="section" id="proteins"><h2>Proteins it acts on</h2>'
              f'<p class="section-desc">25 proteins in 2 rows of the database. Source: Open Targets.</p>{PROTEINS_MED}</section>')
    return page("Medicine page, option A", body)


def med_b():
    relay = ('<p class="card-subhead">How it reaches a disease</p>'
             '<div class="path relay"><span class="path-node">Pentoxifylline</span><span class="path-arrow" aria-hidden="true">→</span>'
             '<span class="path-node protein-node">25 proteins</span><span class="path-arrow" aria-hidden="true">→</span>'
             '<span class="path-node">diseases</span></div>'
             '<p class="relay-note">Like a relay: the medicine hands on to proteins, and proteins are linked to diseases.</p>')
    body = (MED_TOP_B + relay + HOW
            + tabbar([("b1", "Approved", 1, False), ("b2", "In trials", 86, False),
                      ("b3", "Proteins", 25, False), ("b4", "New clues", 1, True)], four=True)
            + panel("b1", APPROVED, True) + panel("b2", TRIALS)
            + panel("b3", '<p class="tab-words">The proteins this medicine acts on, and which way it turns them. Source: Open Targets.</p>' + PROTEINS_MED)
            + panel("b4", CLUES_MED))
    return page("Medicine page, option B", body)


def med_tops():
    def top(slug, name, forms, year, art, extra="", kind_line=""):
        lines = ((f'<p class="forms">Forms: {forms}</p>' if forms else "")
                 + f'<p class="first-year">First approved: <a class="source-link" href="#">{year}</a> (US)</p>' + kind_line)
        return f'<div class="topcase">' + med_head(slug, name, lines, art) + STATUS + extra + '</div>'
    body = (top("asfotase-alfa", "Asfotase Alfa", "", "2015", PROTEIN_LABEL, kind_line='<p class="facts-line">Enzyme</p>')
            + top("sildenafil", "Sildenafil", "Sildenafil, Sildenafil Citrate", "1998", mol("sildenafil.svg", "sildenafil"))
            + top("tobramycin", "Tobramycin", "", "1975", mol("tobramycin.svg", "tobramycin"),
                  '<p class="proof-note">The database records a withdrawal for this medicine in some country or region.</p>'))
    return page("Medicine page tops", body)


# ---------------------------------------------------------------- protein: CFTR (ENSG00000001626)
PRO_TOP = (crumbs("Proteins", "CFTR")
           + f'<p class="kind">{PRO}<span>Protein</span></p><h1>CFTR</h1>'
           + '<p class="facts-line">CF transmembrane conductance regulator</p>'
           + '<div class="about-box"><p>Epithelial ion channel that plays an important role in the regulation of epithelial ion and water '
             'transport and fluid homeostasis.</p><p class="fine muted">Source: UniProt, through Open Targets</p></div>'
           + '<figure class="shape"><div class="shape-ph" aria-hidden="true">' + PRO + '</div><figcaption>Its shape: a computer prediction '
             '(AlphaFold). It was not measured in a lab.</figcaption></figure>')

MEDS_ROWS = [("Crofelemer", "", DOWN), ("Elexacaftor", "", UP), ("Ivacaftor", "Forms: Ivacaftor, Deutivacaftor", UP),
             ("Lumacaftor", "", UNK), ("Tezacaftor", "", UP), ("Vanzacaftor", "Forms: Vanzacaftor, Vanzacaftor Calcium", UP)]
NOT_APPROVED = ('<details class="wider-box"><summary>Not approved for any disease (6) <span data-part="tap">Tap to open</span></summary>'
                '<p class="section-desc">Named only. They have no page, because Moonlight shows approved medicines only.</p>'
                '<p class="chipline">Bamocaftor · Galicaftor · Icenticaftor · IOWH-032 · Navocaftor · Olacaftor</p></details>')
MEDS_A = ('<p class="tab-words">Approved medicines that act on this protein, A to Z. Up or down is what the medicine does to the protein. '
          'It is not good or bad.</p>' + DOCTOR
          + '<div class="plist">' + "".join(prow(MED, n, f, f'<p class="row-facts">{d}</p>') for n, f, d in MEDS_ROWS) + '</div>'
          + NOT_APPROVED)

G, A, P, L = "inherited gene changes", "studies in animals", "a body process the gene is part of", "found together in research papers"
DIS_ROWS = [("Cystic fibrosis", [G, A, P, L]),
            ("Congenital bilateral aplasia of vas deferens from CFTR mutation", [G, A, L]),
            ("Hereditary chronic pancreatitis", [G, A, L]),
            ("Bronchiectasis with or without elevated sweat chloride 1", [G, A]),
            ("Congenital bilateral absence of vas deferens", [G, A, L]),
            ("Bronchiectasis", [G, L])]
DISEASES = ('<p class="tab-words">Diseases the database links to this protein. Strongest link first. A link is not a cure.</p>'
            '<p class="order-note">Showing 6 of 1,883.</p>'
            '<div class="plist">' + "".join(prow(DIS, n, "", f'<p class="protein-evidence"><span class="evidence-start">Linked to this disease by:</span> {", ".join(e)}.</p>')
                                            for n, e in DIS_ROWS) + '</div>'
            + more("Show 25 more")
            + '<details class="wider-box"><summary>Wide groups (6) <span data-part="tap">Tap to open</span></summary>'
              '<p class="section-desc">Big groups are kept here, so the exact diseases come first.</p>'
              '<p class="chipline">heart disorder · hereditary disease · immune system disorder · kidney disorder · lung disorder · respiratory system disorder</p></details>')

CLUES_PRO = ('<p class="tab-words">Diseases whose own page lists a medicine that acts on this protein as a New clue. '
             'Connections worth reading about, never treatments.</p>'
             '<div class="cards">' + link_card(DIS, "Cystic fibrosis",
                                               f'<div class="protein-list"><div class="protein-row"><span class="protein-id">Crofelemer</span>'
                                               f'<span class="protein-facts">{DOWN}</span>'
                                               '<p class="opposite-way">Opposite way to the approved medicines for this disease.</p></div></div>',
                                               "", "Read this clue on its page →") + '</div>' + CATCH)


def pro_a():
    body = (PRO_TOP + HOW
            + tiles([("6", "approved medicines act on it"), ("1,883", "diseases linked to it"), ("1", "New clue, on 1 disease page")])
            + tabbar([("p1", "Medicines", 6, False), ("p2", "Diseases", "1,883", False), ("p3", "New clues", 1, True)])
            + panel("p1", MEDS_A, True) + panel("p2", DISEASES) + panel("p3", CLUES_PRO))
    return page("Protein page, option A", body)


def pro_b():
    def lane(title, icon_dir, rows, note=""):
        return (f'<div class="lane"><p class="lane-head">{icon_dir}<b>{title}</b> <span class="muted">({len(rows)})</span></p>'
                + "".join(f'<p class="lane-row">{MED}<a href="#">{n}</a></p>' for n in rows) + note + '</div>')
    lanes = ('<section class="section"><h2>Medicines that act on it</h2>'
             '<p class="section-desc">Approved medicines, in lanes by what they do to the protein. Up or down is not good or bad. Source: Open Targets.</p>'
             + DOCTOR
             + lane("Turn it up", UP.replace(">Up<", "><"), ["Elexacaftor", "Ivacaftor", "Tezacaftor", "Vanzacaftor"])
             + lane("Turn it down", DOWN.replace(">Down<", "><"), ["Crofelemer"])
             + lane("The database does not say", "", ["Lumacaftor"])
             + NOT_APPROVED + '</section>')
    body = (PRO_TOP + HOW
            + tiles([("6", "approved medicines act on it"), ("1,883", "diseases linked to it")])
            + lanes
            + f'<section class="section"><h2>Diseases linked to it</h2>{DISEASES}</section>'
            + f'<details class="wider-box clue-box"><summary>New clues (1) <span data-part="tap">Tap to open</span></summary>{CLUES_PRO}</details>')
    return page("Protein page, option B", body)


for name, fn in [("m-med-a.html", med_a), ("m-med-b.html", med_b), ("m-med-tops.html", med_tops),
                 ("m-pro-a.html", pro_a), ("m-pro-b.html", pro_b)]:
    (HERE / name).write_text(fn())
    print("wrote", name)
