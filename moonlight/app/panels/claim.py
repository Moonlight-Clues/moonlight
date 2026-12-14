"""Ticket APP3. The claim panel on the shared frame, for moonlight_check_claim.

Shows, from the claim answer's own fields and no others: the medicine and the disease on two lines, the standing
with the answer's meaning line, the evidence links (and the trial phase), the hand checks (or the answer's own
"No hand check on record for this pair."), and, in the frame's footer, the sources. Every standing has a row of its
own; one with no evidence links shows an empty state, and a no_match answer shows its own message and how_to_fix.

The claim answer has no top-level url, so the panel names its page (frame.result_data reads "open_page"): the evidence
page (the disease page, at the tab that shows the row), else the disease's page. The words are signed (ticket APP6).

The standing (ticket APP6): the disease page's own short title for the five it has (Approved, Approved for a narrower
disease, Approved for a wider group, In trials, New clues), then the answer's meaning line; for the other four, the
meaning line alone.
"""

import html
from typing import Optional

from moonlight import claim_check, data_json, disease_page
from moonlight.app import frame

TOOL = claim_check.TOOL  # moonlight_check_claim
URI = "ui://moonlight/app/claim-2.html"  # APP7 A2: a new address, since hosts cache by URI
CSP: dict = {}  # the panel asks no one: every link opens through the host
WORDS_FILE = "claim.json"
WORDS = frame.load_words(WORDS_FILE)
SHOWN_LINKS = 3  # evidence links shown at once; the rest fold, so the first view stays short
EMPTY_CODES = ("no_match", "no_match_choices")
# The standings the disease page has a short title for, and that title (ticket APP6). The other four have none.
TITLES = {"approved": disease_page.TAB_NAMES["approved"], "approved_narrower": disease_page.NARROWER_TITLE,
          "approved_wider_group": disease_page.WIDER_TITLE, "in_trials": disease_page.TAB_NAMES["trials"],
          "new_clue": disease_page.TAB_NAMES["clues"]}

CSS = (
    # The pair (APP7 C5): one line each, the label 13 muted, the name 15/600 (a link where it has a page).
    # The pair's 44px rows carry their own air, so no margin under them (keeps the first view under 460).
    ".cl-pair{margin:0}"
    # One line each, its link a 44px tap in its own 44px row, so the two links never cover each other (APP7 C5)
    ".cl-pair p{display:flex;flex-wrap:wrap;align-items:center;column-gap:.3em;min-height:44px;margin:0;"
    "font-size:15px;line-height:1.45}"
    ".cl-pair .lab{color:var(--muted);font-size:13px}"
    # The link fills its 44px line top to bottom, padding only sideways, so no tap box crosses into a neighbour
    ".cl-val{font-weight:600}.mf a.cl-val{align-self:stretch;display:flex;align-items:center;min-height:44px;"
    "padding:0 2px}"
    # The standing's line is the headline (16/650); with no short title, the meaning line takes its place.
    ".cl-standing{margin:0;font-size:16px;line-height:1.35;font-weight:650}"
    ".cl-means{margin:2px 0 0;font-size:15px;line-height:1.45}"
    ".cl-standing[hidden]+.cl-means{margin:0;font-size:16px;line-height:1.35;font-weight:650}"
    ".cl-h{margin:12px 0 0;font-size:13px;line-height:1.45;font-weight:500;color:var(--muted)}"
    # The phase sits at the right end of the source links' heading row, not on a line of its own.
    ".cl-hrow{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;column-gap:12px;"
    "margin:12px 0 0}.cl-hrow .cl-h{margin:0}"
    ".cl-list{list-style:none;margin:0;padding:0}.cl-list li{margin:0;padding:0}"
    ".cl-none,.cl-note,.cl-msg{margin:0;font-size:13px}.cl-none,.cl-note{color:var(--muted)}"
    ".cl-check{padding:4px 0;border-bottom:1px solid var(--line);font-size:15px}"
    ".cl-check .meta{display:block;color:var(--muted);font-size:13px}.cl-check q{display:block;margin-top:4px}"
    f".cl-more summary{{display:inline-block;padding:{(frame.TAP - 20) // 2}px 0;line-height:20px;cursor:pointer;"
    "color:var(--teal-text);font-size:14px;font-weight:650}"
    ".cl-empty h1{margin:0 0 4px}.cl-empty p{margin:4px 0 0;font-size:15px}"
)


def body_html() -> str:
    """The panel's markup: no address anywhere in it (the links get theirs from the tool result)."""
    esc = html.escape
    return (
        '<div id="cl-claim">'
        '<div class="cl-pair">'
        f'<p id="cl-medicine"><span class="lab">{esc(WORDS["medicine"])}</span> <span id="cl-medicine-name"></span></p>'
        f'<p id="cl-disease"><span class="lab">{esc(WORDS["disease"])}</span> <span id="cl-disease-name"></span></p>'
        '</div>'
        '<p class="cl-standing" id="cl-label"></p><p class="cl-means" id="cl-means"></p>'
        f'<div class="cl-hrow"><h2 class="cl-h" id="cl-h-links">{esc(WORDS["source_links"])}</h2>'
        f'<p class="cl-phase cl-note" id="cl-phase" hidden></p></div>'
        '<ul class="cl-list" id="cl-links"></ul>'
        f'<details class="cl-more" id="cl-more" hidden><summary id="cl-more-sum"></summary>'
        '<ul class="cl-list" id="cl-links-more"></ul></details>'
        f'<p class="cl-none" id="cl-none" hidden>{esc(WORDS["no_source_links"])}</p>'
        f'<h2 class="cl-h" id="cl-h-checks">{esc(WORDS["hand_checks"])}</h2>'
        '<p class="cl-note" id="cl-note" hidden></p><div id="cl-checks"></div>'
        '</div>'
        '<div class="cl-empty" id="cl-empty" hidden>'
        f'<h1>{esc(WORDS["empty_title"])}</h1><p class="cl-msg" id="cl-msg"></p><p class="cl-msg" id="cl-fix"></p>'
        '</div>')


SCRIPT = r"""
const PANEL=(()=>{
const W=__WORDS__,$=kit.$;
function name(el,text,url){
  el.replaceChildren();
  if(url&&kit.ok(url,"https://")){const a=document.createElement("a");a.className="cl-val";kit.link(a,url);
    a.textContent=text;el.appendChild(a)}else{const s=document.createElement("span");s.className="cl-val";
    s.textContent=text;el.appendChild(s)}}
function shortName(url){
  const nct=/NCT\d{8}/.exec(url);let host="";
  try{host=new URL(url).hostname.replace(/^www\./,"")}catch(e){}
  return nct?nct[0]+(host?" · "+host:""):(host||url)}
function row(url){
  const li=document.createElement("li"),a=document.createElement("a");a.className="mf-row";
  kit.link(a,url);a.textContent=shortName(url);li.appendChild(a);return li}
function text(v){return typeof v==="string"?v:""}
function claim(d){
  name($("cl-medicine-name"),text(d.medicine&&d.medicine.name),d.medicine&&d.medicine.url);
  name($("cl-disease-name"),text(d.disease&&d.disease.name),d.disease&&d.disease.url);
  $("cl-label").textContent=text(d.label);$("cl-label").hidden=!text(d.label);$("cl-means").textContent=text(d.means);
  const phase=$("cl-phase");phase.textContent=d.phase?W.phase+" "+d.phase:"";phase.hidden=!d.phase;
  const links=(Array.isArray(d.links)?d.links:[]).filter((u)=>kit.ok(u,"https://"));
  $("cl-links").replaceChildren(...links.slice(0,W.shown).map(row));
  $("cl-links-more").replaceChildren(...links.slice(W.shown).map(row));
  const more=links.length>W.shown;$("cl-more").hidden=!more;$("cl-more").open=false;
  $("cl-more-sum").textContent=W.more.replace("{count}",String(links.length-W.shown));
  $("cl-none").hidden=links.length>0;$("cl-h-links").hidden=links.length===0;  // an empty state needs no heading
  const checks=Array.isArray(d.checks)?d.checks:[],box=$("cl-checks");box.replaceChildren();
  for(const c of checks){
    if(!c||typeof c!=="object")continue;
    const div=document.createElement("div");div.className="cl-check";
    const meta=document.createElement("span");meta.className="meta";
    meta.textContent=[text(c.list).replace(/_/g," "),text(c.id),c.date?W.read.replace("{date}",c.date):""]
      .filter(Boolean).join(" · ");
    div.appendChild(meta);
    if(c.link&&kit.ok(c.link,"https://")){const a=document.createElement("a");a.className="mf-row";
      kit.link(a,c.link);a.textContent=shortName(c.link);div.appendChild(a)}
    if(c.quote){const q=document.createElement("q");q.textContent=c.quote;div.appendChild(q)}
    box.appendChild(div)}
  const note=$("cl-note");note.textContent=checks.length?"":text(d.note);note.hidden=checks.length>0;
  $("cl-h-checks").hidden=checks.length===0}
return {show(d){
  if(!d||typeof d!=="object")return false;
  if(d.mode==="empty"){
    $("cl-claim").hidden=true;$("cl-empty").hidden=false;
    $("cl-msg").textContent=text(d.message);$("cl-fix").textContent=text(d.how_to_fix);return true}
  if(d.mode!=="claim")return false;
  $("cl-claim").hidden=false;$("cl-empty").hidden=true;claim(d);return true}};
})();
"""


def script() -> str:
    return frame.fill(SCRIPT, {"__WORDS__": {"phase": WORDS["phase"], "more": WORDS["more_links"],
                                              "read": WORDS["read_on"], "shown": SHOWN_LINKS}}).strip()


def _https(urls) -> list:
    """The https links of a list, in order, once each."""
    out: list = []
    for url in urls or []:
        if isinstance(url, str) and url.startswith("https://") and url not in out:
            out.append(url)
    return out


def _named(found) -> dict:
    found = found if isinstance(found, dict) else {}
    url = found.get("url") if isinstance(found.get("url"), str) and found["url"].startswith("https://") else None
    return {"name": found.get("name") or found.get("id") or "", "url": url}


def data(answer: dict) -> Optional[dict]:
    """The panel's data for a moonlight_check_claim answer, or None. Only fields the answer already has."""
    if not isinstance(answer, dict):
        return None
    if answer.get("error") in EMPTY_CODES:
        return {"mode": "empty", "open_page": data_json.SITE + "/", "message": str(answer.get("message") or ""),
                "how_to_fix": str(answer.get("how_to_fix") or "")}
    if answer.get("kind") != "claim_check":
        return None
    standing = answer.get("standing") or {}
    value = standing.get("value")
    if value not in claim_check.STANDINGS:
        return None
    disease = _named(answer.get("disease"))
    medicine = _named(answer.get("medicine"))
    evidence = answer.get("evidence") or {}
    trials = [t.get("url") for t in evidence.get("trials") or [] if isinstance(t, dict)]
    page = evidence.get("page") if isinstance(evidence.get("page"), str) else None
    page = page if page and page.startswith(data_json.SITE + "/") else disease["url"]
    return {"mode": "claim", "open_page": page, "medicine": medicine, "disease": disease,
            "standing": value, "label": TITLES.get(value, ""), "means": standing.get("means") or "",
            "phase": evidence.get("phase") if isinstance(evidence.get("phase"), str) else None,
            "links": _https(list(evidence.get("links") or []) + trials),
            "checks": [c for c in answer.get("hand_checks") or [] if isinstance(c, dict)],
            "note": answer.get("hand_checks_note") or None,
            "follow_up": WORDS["follow_up"].format(medicine=medicine["name"], disease=disease["name"])}


PANEL = frame.Panel(tool=TOOL, uri=URI, name="moonlight_app_claim", body=body_html(), script=script(),
                    words=WORDS_FILE, csp=CSP, data=data, css=CSS)
