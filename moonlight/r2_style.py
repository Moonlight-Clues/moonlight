"""Ticket R2-STYLE (MAIN 14). One shared style for the disease, medicine and protein pages.

After the REFRESH2 canvas (15 Dec 2026). Three things, used by disease_page.py, medicine_page.py and
protein_page.py, and by web/index.html's script on a disease page:

  CSS          one look each for disease rows, direction labels, fold buttons, section intros and notes, and for
               the Print, Share and New search row. Loaded last on the three pages, so it is the one that holds.
               It never names the header, the safety band or the red boxed warning: those stay exactly as they are.
  more_steps   the shared "Show {k} more" list: a list shows STEP rows, then "Show {k} more" opens the next STEP
               (or the rest). With scripts off each step is a <details> inside the step before it, and the rows
               it opens join the list above with no seam.
  script()     with scripts on, a step's rows move into the list above (one list, as a screen reader counts it)
               and keyboard focus goes to the first row it showed (ticket R4's rule).

No page lists anything new or different here: only how many rows show before a tap, and how they look.
"""

from typing import Sequence

STEP = 10  # rows a long list shows at a time
# Word L2 in MAIN's word log. words.json: signed_by "Pending V2.0", log "L2". It replaces "Show more" and
# "Show all {n}" on the lists of the disease, medicine and protein pages.
SHOW_K_MORE = "Show {k} more"


def more_steps(list_id: str, rows: Sequence[str], tag: str, cls: str, rest_id: str = "") -> str:
    """The rows after a list's first STEP, as nested steps. list_id is the id of the list the rows join;
    rest_id, when given, is the id of the first step (the old "rest" box's id, which paper rules use).
    "" when there are no rows."""
    chunks = [list(rows[at:at + STEP]) for at in range(0, len(rows), STEP)]
    out = ""
    for place in range(len(chunks) - 1, -1, -1):
        chunk = chunks[place]
        ident = f' id="{rest_id}"' if place == 0 and rest_id else ""
        out = (f'<details class="r2-more"{ident} data-list="{list_id}"><summary class="r2-more-btn">'
               f'{SHOW_K_MORE.format(k=len(chunk))}</summary><{tag} class="{cls} r2-more-rows">{"".join(chunk)}'
               f'</{tag}>{out}</details>')
    return out


# Only variables the live page already has, day and night (web/index.html): --paper, --line, --muted, --navy,
# --teal, --teal-text, --mist, --radius. Every rule starts at #found (the three pages' content), so the home page,
# the header, the safety band and the footer are never reached.
CSS = """
/* ---- Ticket R2-STYLE: one shared style for disease, medicine and protein pages (REFRESH2 canvas). ---- */
/* Section intros: the words under a tab or a section heading, with the doctor line as their last line. */
body[data-page="disease"] #found :is(.tab-words,.section-desc,.order-note,.wider-first,.more-line,.trials-count){font-size:13.5px;line-height:1.45;color:var(--muted);margin:0 0 10px}
body[data-page="disease"] #found .doctor-line{background:none;border:0;border-radius:0;padding:0;margin:0 0 12px;font-size:13.5px;line-height:1.45;font-weight:600;color:var(--navy)}
body[data-page="disease"] #found .clue-intro{margin:0 0 10px}
/* Notes: How we know, and the catch under clues. A thin line above, the page's text colour, no box. */
body[data-page="disease"] #found :is(.how,.ending){display:block;background:none;border:0;border-top:1px solid var(--line);border-radius:0;box-shadow:none;padding:10px 0 0;font-size:13.5px;line-height:1.5;color:var(--navy)}
/* Each page keeps its own space above a note: the disease page keeps 40 px before each section (D2b). */
body[data-page="disease"] #found .ending{margin:24px 0 12px}
body[data-page="disease"] #found .how>svg{display:none}
body[data-page="disease"] #found .how a{display:inline-flex;align-items:center;min-height:44px;margin:-12px 0;color:var(--teal-text)}
/* Disease rows: a list is one box, its rows split by a line. The name is the row's link. */
body[data-page="disease"] #found :is(.trows,.mrows){background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);box-shadow:none}
body[data-page="disease"] #found :is(.trow,.mrow){min-height:48px;box-sizing:border-box}
body[data-page="disease"] #found .trow>a,body[data-page="disease"] #found .trow>.plain,body[data-page="disease"] #found .crow .cname,body[data-page="disease"] #found .mrow .mname>:is(a,.plain){font-size:15.5px;line-height:1.35;font-weight:500}
body[data-page="disease"] #found :is(.trow>a,.mrow .mname>a){color:var(--teal-text);text-decoration:none}
body[data-page="disease"] #found :is(.trow>a,.mrow .mname>a):hover{text-decoration:underline;text-underline-offset:3px}
body[data-page="disease"] #found :is(.tmeta,.mrow .forms,.mrow .mfor .lab){font-size:12.5px;color:var(--muted)}
body[data-page="disease"] #found .crow>a{font-size:13.5px;font-weight:600}
/* A medicine page's Approved list is a list of disease rows too: one box, the same rows, its lines quiet. */
body[data-kind="medicine"] #panel-approved .cards{display:block;gap:0;background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);padding:0 16px}
body[data-kind="medicine"] #panel-approved .cards:empty{display:none}
body[data-kind="medicine"] #panel-approved .card{background:none;border:0;border-top:1px solid var(--line);border-radius:0;box-shadow:none;padding:6px 0 10px;margin:0}
body[data-kind="medicine"] #panel-approved .card:first-child{border-top:0}
body[data-kind="medicine"] #panel-approved .card h3[data-slot="disease-name"]{font-size:15.5px;line-height:1.35;font-weight:500;margin:0}
body[data-kind="medicine"] #panel-approved .card h3[data-slot="disease-name"] a{color:var(--teal-text);text-decoration:none}
body[data-kind="medicine"] #panel-approved .card .proof-note{background:none;border:0;border-radius:0;padding:0;margin:2px 0 0;font-size:13px;line-height:1.45;color:var(--muted)}
body[data-kind="medicine"] #panel-approved .card .card-foot{margin-top:4px;font-size:13px}
/* Direction labels: up, down and mixed are one pill; Unknown (no arrow) is plain words. */
body[data-page="disease"] #found .direction{display:inline-flex;align-items:center;gap:4px;border:0;background:var(--mist);color:var(--teal-text);border-radius:999px;padding:5px 10px;font-size:12.5px;line-height:1.1;font-weight:600;white-space:nowrap}
body[data-page="disease"] #found .direction svg{width:12px;height:12px;flex:none}
body[data-page="disease"] #found .direction:not(:has(svg)){background:none;color:var(--muted);font-weight:400;padding:5px 0}
/* Fold buttons: every folded box's handle, and a group's "Show the n proteins". */
body[data-page="disease"] #found details.wider-box{border:1px solid var(--line);border-style:solid;border-radius:12px;background:var(--paper);padding:0 14px;margin:12px 0 0}
body[data-page="disease"] #found details.wider-box[open]{padding-bottom:12px}
body[data-page="disease"] #found details.wider-box>summary{display:block;position:relative;min-height:52px;box-sizing:border-box;padding:14px 0 12px 26px;font-size:15px;line-height:1.35;font-weight:650;color:var(--navy);cursor:pointer;list-style:none}
body[data-page="disease"] #found details.wider-box>summary .tri{position:absolute;left:0;top:16px;width:16px;height:16px;margin:0;color:var(--teal)}
body[data-page="disease"] #found details.wider-box>summary [data-part="tap"]{display:block;margin-top:2px;font-size:12px;line-height:1.4;font-weight:650;color:var(--teal-text)}
body[data-page="disease"] #found details.machine>summary{display:inline-flex;align-items:center;min-height:44px;font-size:14px;font-weight:650;color:var(--teal-text)}
/* The shared "Show {k} more" list. Scripts off: each step is a <details>; open, its rows join the list above. */
body[data-page="disease"] #found details.r2-more{margin:0}
body[data-page="disease"] #found .r2-more-btn{display:flex;align-items:center;justify-content:center;width:max-content;max-width:100%;box-sizing:border-box;min-height:44px;margin:10px 0 0 auto;padding:0 14px;border:1px solid var(--teal);border-radius:10px;background:transparent;color:var(--teal-text);font-family:inherit;font-size:14px;line-height:1.2;font-weight:650;white-space:nowrap;cursor:pointer;list-style:none}
body[data-page="disease"] #found .r2-more-btn::-webkit-details-marker{display:none}
body[data-page="disease"] #found .r2-more-btn:hover{background:var(--mist)}
body[data-page="disease"] #found details.r2-more[open]>summary{display:none}
body[data-page="disease"] #found :is(.trows,.mrows,.plist,.cards):has(+details.r2-more[open]){border-bottom-left-radius:0;border-bottom-right-radius:0}
body[data-page="disease"] #found details.r2-more>.r2-more-rows{margin:0;border-top:0;border-top-left-radius:0;border-top-right-radius:0}
body[data-page="disease"] #found details.r2-more>.r2-more-rows:not(.cards)>:first-child{border-top:1px solid var(--line)}
body[data-kind="medicine"] #panel-approved details.r2-more>.cards>.card:first-child{border-top:1px solid var(--line)}
body[data-page="disease"] #found .cards.r2-more-rows{margin-top:15px}
body[data-kind="medicine"] #panel-approved .cards.r2-more-rows{margin-top:0}
body[data-page="disease"] #found .r-list .r2-more-btn{margin-top:12px}
/* Print, Share and New search: one row, under the summary, the same at every width. */
body[data-page="disease"] #found .page-actions{position:static;display:flex;flex-direction:row;flex-wrap:wrap;gap:8px;align-items:center;justify-content:flex-start;margin:16px 0 0}
body[data-page="disease"] #found .page-actions .print-line{display:flex;margin:0}
body[data-page="disease"] #found .page-actions .ghost-btn{display:inline-flex;align-items:center;justify-content:center;flex:none;box-sizing:border-box;min-width:44px;min-height:44px;height:auto;margin:0;padding:0 13px;border:1px solid var(--line);border-radius:10px;background:transparent;color:var(--teal-text);font-family:inherit;font-size:12px;line-height:1.2;font-weight:600;text-decoration:none;cursor:pointer}
body[data-page="disease"] #found .page-actions .ghost-btn:hover{background:var(--mist)}
body[data-page="disease"] #found .page-actions [hidden]{display:none}
body[data-page="disease"]:has(#found .page-actions) #breadcrumb .crumbs{margin-bottom:0}
@media(max-width:340px){
  body[data-page="disease"] #found .page-actions{gap:6px}
  body[data-page="disease"] #found .page-actions .ghost-btn{padding:0 9px}
}
@media(min-width:541px){body[data-kind="protein"] #found>#page-actions{order:-3}}
@media print{body[data-page="disease"] #found .r2-more-btn,body[data-page="disease"] #found .page-actions{display:none!important}}
"""

# With scripts on: a step's rows move into the list above, the next step takes its place, and focus goes to the
# first row shown. Scripts off, the <details> open by themselves. No fetch, no outside address.
_SCRIPT = r"""
document.addEventListener("click",function(ev){
  var sum=ev.target&&ev.target.closest?ev.target.closest("summary.r2-more-btn"):null;
  if(!sum)return;var box=sum.parentNode,list=document.getElementById(box.getAttribute("data-list")||"");
  var rows=box.querySelector(":scope>.r2-more-rows");if(!list||!rows)return;
  ev.preventDefault();
  var first=rows.firstElementChild;
  while(rows.firstChild)list.appendChild(rows.firstChild);
  var next=box.querySelector(":scope>details.r2-more");
  if(next){if(box.id){next.id=box.id}box.replaceWith(next)}else{box.remove()}
  if(first){var target=first.querySelector("a[href],button")||first;
    if(target===first&&!first.hasAttribute("tabindex"))first.tabIndex=-1;target.focus()}
});
"""


def script() -> str:
    return "<script>\n(function(){\n\"use strict\";\n" + _SCRIPT + "})();\n</script>\n"
