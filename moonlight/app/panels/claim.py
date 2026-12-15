"""Ticket APP3 (layout: ticket APP9, after app9-mock.html). The claim panel on the shared frame, for
moonlight_check_claim.

Shows, from the claim answer's own fields and no others:
    the standing    a 44px mark (inline SVG, app9-mock.html's) and the standing's headline (24px, 700) with one small
                    line under it. The mark's aria-label is the headline. Marks: approved, a solid teal tick;
                    approved_narrower and approved_wider_group, a teal ring tick; in_trials, half gold; new_clue, a
                    gold dot in a ring; looks_like_a_mistake and no_regulator_record, a red triangle (and a red
                    headline); left_out, a grey bar; not_on_page and no_match, a dashed ring.
    three rows      Medicine and Disease (each a link where it has a page), then Sources: the row's evidence links
                    (and, in trials, its trials' records) on one line, each named by its signed short name (FDA,
                    DailyMed, EMA, PMDA), else its trial number, else its link's host; past SHOWN_LINKS the rest
                    fold behind "More links ({count})". No Sources row when there is no link.
    hand check      only when the answer has one: each hand-list row, its list, C-id, read date, link and quote.
A no_match answer shows the dashed ring, "No match" and its small line, and no rows.

The claim answer has no top-level url, so the panel names its page (frame.result_data reads "open_page"): the evidence
page (the disease page, at the tab that shows the row), else the disease's page; the footer's link opens it.

Headlines: the disease page's own short titles for approved, approved_narrower, approved_wider_group and in_trials
(disease_page.TAB_NAMES, NARROWER_TITLE, WIDER_TITLE); the other five, and every small line but in_trials' (the
answer's phase), are words/claim.json's, signed by Shreshth on 15 Dec 2026.
"""

import html
import json
from typing import Optional
from urllib.parse import urlparse

from moonlight import claim_check, data_json, disease_page, medicine_page
from moonlight.app import frame

TOOL = claim_check.TOOL  # moonlight_check_claim
URI = "ui://moonlight/app/claim-3.html"  # APP9: a new address, since hosts cache by URI
CSP: dict = {}  # the panel asks no one: every link opens through the host
WORDS_FILE = "claim.json"
WORDS = frame.load_words(WORDS_FILE)
# APP10: words waiting for a signature live in app/holding/, outside words.json (see that file's note).
HOLDING = {w["key"]: w["text"] for w in json.loads(
    (frame.HERE / "holding" / "claim_unsigned.json").read_text(encoding="utf-8"))["words"]}
CORRECTIONS_URL = data_json.SITE + "/corrections"
SHOWN_LINKS = 3  # source links shown at once; the rest fold, so the line stays one line
EMPTY_CODES = ("no_match", "no_match_choices")
NO_MATCH = "no_match"
RED = ("looks_like_a_mistake", "no_regulator_record")  # a red headline

HEADLINES = {"approved": disease_page.TAB_NAMES["approved"], "approved_narrower": disease_page.NARROWER_TITLE,
             "approved_wider_group": disease_page.WIDER_TITLE, "in_trials": disease_page.TAB_NAMES["trials"],
             "new_clue": WORDS["head_new_clue"], "looks_like_a_mistake": WORDS["head_looks_like_a_mistake"],
             "no_regulator_record": WORDS["head_no_regulator_record"], "left_out": WORDS["head_left_out"],
             "not_on_page": WORDS["head_not_on_page"], NO_MATCH: WORDS["empty_title"]}
SMALL = {"approved": WORDS["small_approved"], "new_clue": WORDS["small_new_clue"],
         "looks_like_a_mistake": WORDS["small_looks_like_a_mistake"],
         "no_regulator_record": WORDS["small_no_regulator_record"], "not_on_page": WORDS["small_not_on_page"],
         NO_MATCH: WORDS["small_no_match"]}  # in_trials' is the answer's phase; the other three have none

# The marks (app9-mock.html), 44px. Colours from the frame's palettes: --teal-text (approved), --tick (the solid
# mark's tick), --mark-gold, --red, --muted.
_TICK = '<path d="M13 22.5l6 6 12-13" style="fill:none;stroke:var({c});stroke-width:3.5;stroke-linecap:round;' \
        'stroke-linejoin:round"/>'
_RING = '<circle cx="22" cy="22" r="19.5" style="fill:none;stroke:var({c});stroke-width:3{dash}"/>'
_TRIANGLE = ('<path d="M22 4l19 34H3z" style="fill:none;stroke:var(--red);stroke-width:3;stroke-linejoin:round"/>'
             '<path d="M22 16v11M22 32v.5" style="fill:none;stroke:var(--red);stroke-width:3.5;stroke-linecap:round"/>')
_DASHED = _RING.format(c="--muted", dash=";stroke-dasharray:5 5")
MARK_SHAPES = {
    "approved": '<circle cx="22" cy="22" r="21" style="fill:var(--teal-text)"/>' + _TICK.format(c="--tick"),
    "approved_narrower": _RING.format(c="--teal-text", dash="") + _TICK.format(c="--teal-text"),
    "approved_wider_group": _RING.format(c="--teal-text", dash="") + _TICK.format(c="--teal-text"),
    "in_trials": _RING.format(c="--mark-gold", dash="")
    + '<path d="M22 2.5a19.5 19.5 0 0 1 0 39z" style="fill:var(--mark-gold)"/>',
    "new_clue": _RING.format(c="--mark-gold", dash="")
    + '<circle cx="22" cy="22" r="6" style="fill:var(--mark-gold)"/>',
    "looks_like_a_mistake": _TRIANGLE,
    "no_regulator_record": _TRIANGLE,
    "left_out": _RING.format(c="--muted", dash="")
    + '<path d="M13 22h18" style="fill:none;stroke:var(--muted);stroke-width:3.5;stroke-linecap:round"/>',
    "not_on_page": _DASHED,
    NO_MATCH: _DASHED,
}
# A source link's signed short name, by its host (data_json's source names, and the medicine panel's DailyMed).
SHORT_NAMES = (("fda.gov", data_json.FDA["name"]), ("dailymed.nlm.nih.gov", frame.load_words("medicine.json")["label_link"]),
               ("ema.europa.eu", data_json.EMA["name"]), ("pmda.go.jp", data_json.PMDA["name"]))

CSS = (
    ".cl-st{display:flex;align-items:center;gap:12px;margin:10px 0 12px}"
    ".cl-mark{flex:none;display:block;width:44px;height:44px}"
    ".cl-head{display:block;margin:0;font-size:24px;line-height:1.1;font-weight:700;letter-spacing:-.01em}"
    ".cl-red{color:var(--red)}"
    ".cl-small{display:block;margin:3px 0 0;font-size:13px;line-height:1.35;color:var(--muted)}"
    ".cl-small:empty{display:none}"
    f".cl-kv{{display:flex;gap:8px;align-items:center;min-height:{frame.TAP}px;margin:0;"
    "border-top:1px solid var(--line)}"
    ".cl-kv .lab{width:70px;flex:none;font-size:13px;color:var(--muted)}"
    ".cl-val{flex:1;min-width:0;display:flex;flex-wrap:wrap;align-items:stretch;font-weight:600}"
    f".mf a.cl-a{{display:flex;align-items:center;min-height:{frame.TAP}px;font-weight:600}}"
    ".cl-val span.cl-a{display:flex;align-items:center}"
    ".cl-val .cl-a+.cl-a::before{content:'\\00a0\\00b7\\00a0';color:var(--muted);font-weight:400}"
    ".mf .cl-more{min-height:44px;margin-left:10px;padding:0;border:0;background:transparent;"
    "color:var(--teal-text);font:inherit;font-size:13px;font-weight:650;cursor:pointer}"
    ".cl-gap{height:8px}"
    ".cl-h{margin:4px 0 0;padding-top:10px;border-top:1px solid var(--line);font-size:13px;line-height:1.45;"
    "font-weight:650;color:var(--muted)}"
    ".cl-check{padding:4px 0;border-bottom:1px solid var(--line);font-size:15px}"
    ".cl-check:last-child{border-bottom:0}"
    ".cl-check .meta{display:flex;flex-wrap:wrap;align-items:center;color:var(--muted);font-size:13px}"
    f".cl-check .meta a{{display:flex;align-items:center;min-height:{frame.TAP}px;padding:0 2px;font-weight:600}}"
    ".cl-check q{display:block;margin-top:4px}"
)


def body_html() -> str:
    """The panel's markup: no address anywhere in it (the links get theirs from the tool result)."""
    esc = html.escape
    return (
        '<div class="cl-st"><span id="cl-mark-box"></span><div>'
        '<b class="cl-head" id="cl-head"></b><small class="cl-small" id="cl-small"></small></div></div>'
        '<div id="cl-rows">'
        f'<div class="cl-kv" id="cl-medicine"><span class="lab">{esc(medicine_page.W47)}</span>'
        '<div class="cl-val" id="cl-medicine-name"></div></div>'
        f'<div class="cl-kv" id="cl-disease"><span class="lab">{esc(disease_page.W106)}</span>'
        '<div class="cl-val" id="cl-disease-name"></div></div>'
        f'<div class="cl-kv" id="cl-sources"><span class="lab">{esc(frame.WORDS["sources"])}</span>'
        '<div class="cl-val" id="cl-links"></div></div>'
        '</div>'
        f'<div id="cl-hand" hidden><h2 class="cl-h">{esc(WORDS["hand_checks"])}</h2><div id="cl-checks"></div></div>'
        '<div class="cl-gap"></div>')


SCRIPT = r"""
const PANEL=(()=>{
const W=__WORDS__,MARKS=__MARKS__,$=kit.$;
function text(v){return typeof v==="string"?v:""}
function one(item){let e;
  if(item.url&&kit.ok(item.url,"https://")){e=document.createElement("a");kit.link(e,item.url)}
  else e=document.createElement("span");
  e.className="cl-a";e.textContent=text(item.name);return e}
function name(box,item){box.replaceChildren();if(item&&text(item.name))box.appendChild(one(item))}
function mark(standing,head){
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
  svg.setAttribute("class","cl-mark");svg.setAttribute("width","44");svg.setAttribute("height","44");
  svg.setAttribute("viewBox","0 0 44 44");svg.setAttribute("role","img");svg.setAttribute("aria-label",head);
  svg.innerHTML=MARKS[standing];$("cl-mark-box").replaceChildren(svg)}
function links(list){const box=$("cl-links");box.replaceChildren();
  const good=(Array.isArray(list)?list:[]).filter((l)=>l&&typeof l.name==="string"&&kit.ok(l.url,"https://"));
  good.slice(0,W.shown).forEach((l)=>box.appendChild(one(l)));
  if(good.length>W.shown){const b=document.createElement("button");b.type="button";b.className="cl-more";
    b.textContent=W.more.replace("{count}",String(good.length-W.shown));
    b.addEventListener("click",()=>{b.remove();good.slice(W.shown).forEach((l)=>box.appendChild(one(l)))});
    box.appendChild(b)}
  $("cl-sources").hidden=!good.length}
function when(iso){if(!iso)return"";const m=/^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso)),t=m&&new Date(Date.UTC(+m[1],+m[2]-1,+m[3]));
  const day=t&&!isNaN(t)?t.toLocaleDateString("en-GB",{day:"numeric",month:"long",year:"numeric",timeZone:"UTC"}):String(iso);
  return W.read.replace("{date}",day)}
function checks(list){const box=$("cl-checks");box.replaceChildren();
  for(const c of Array.isArray(list)?list:[]){
    if(!c||typeof c!=="object")continue;
    const div=document.createElement("div");div.className="cl-check";
    const meta=document.createElement("span");meta.className="meta";
    meta.appendChild(document.createTextNode(when(c.date)));
    if(/^C-\d+$/.test(text(c.id))){
      if(c.date)meta.appendChild(document.createTextNode(" · "));
      const a=document.createElement("a");kit.link(a,W.corrections+"#"+c.id);a.textContent=c.id;meta.appendChild(a)}
    div.appendChild(meta);
    if(c.link&&kit.ok(c.link,"https://")){const a=document.createElement("a");a.className="mf-row";
      kit.link(a,c.link);a.textContent=text(c.link_name)||c.link;div.appendChild(a)}
    if(c.quote){const q=document.createElement("q");q.textContent=c.quote;div.appendChild(q)}
    box.appendChild(div)}
  $("cl-hand").hidden=!box.children.length}
return {show(d){
  if(!d||typeof d!=="object"||!MARKS[d.standing]||typeof d.headline!=="string"||!d.headline)return false;
  mark(d.standing,d.headline);
  $("cl-head").textContent=d.headline;$("cl-head").classList.toggle("cl-red",W.red.includes(d.standing));
  $("cl-small").textContent=text(d.small);
  const empty=d.standing==="no_match";$("cl-rows").hidden=empty;
  if(empty){checks([]);return true}
  name($("cl-medicine-name"),d.medicine);name($("cl-disease-name"),d.disease);
  links(d.links);checks(d.checks);return true}};
})();
"""


def script() -> str:
    return frame.fill(SCRIPT, {"__WORDS__": {"more": WORDS["more_links"], "read": HOLDING["read_by_hand"], "corrections": CORRECTIONS_URL,
                                              "shown": SHOWN_LINKS, "red": list(RED)},
                               "__MARKS__": MARK_SHAPES}).strip()


def short_name(url: str) -> str:
    """A link's name on the Sources row: its signed short name, else its trial number, else its host."""
    host = (urlparse(url).hostname or "").lower()
    for ending, name in SHORT_NAMES:
        if host == ending or host.endswith("." + ending):
            return name
    trial = claim_check.NCT_RE.search(url)
    if trial:
        return trial.group(0)
    return host[4:] if host.startswith("www.") else host


def _https(urls) -> list:
    """The https links of a list, in order, once each."""
    out: list = []
    for url in urls or []:
        if isinstance(url, str) and url.startswith("https://") and url not in out:
            out.append(url)
    return out


def named_links(urls) -> list:
    """[{name, url}] for the Sources row: a name used twice is numbered ("FDA", "FDA 2")."""
    seen: dict = {}
    out = []
    for url in _https(urls):
        name = short_name(url)
        seen[name] = seen.get(name, 0) + 1
        out.append({"name": name if seen[name] == 1 else f"{name} {seen[name]}", "url": url})
    return out


def _named(found) -> dict:
    found = found if isinstance(found, dict) else {}
    url = found.get("url") if isinstance(found.get("url"), str) and found["url"].startswith("https://") else None
    return {"name": found.get("name") or found.get("id") or "", "url": url}


def _check(found: dict) -> dict:
    out = dict(found)
    if isinstance(out.get("link"), str) and out["link"].startswith("https://"):
        out["link_name"] = short_name(out["link"])
    return out


def data(answer: dict) -> Optional[dict]:
    """The panel's data for a moonlight_check_claim answer, or None. Only fields the answer already has."""
    if not isinstance(answer, dict):
        return None
    if answer.get("error") in EMPTY_CODES:
        return {"open_page": data_json.SITE + "/", "standing": NO_MATCH, "headline": HEADLINES[NO_MATCH],
                "small": SMALL[NO_MATCH]}
    if answer.get("kind") != "claim_check":
        return None
    value = (answer.get("standing") or {}).get("value")
    if value not in claim_check.STANDINGS:
        return None
    disease = _named(answer.get("disease"))
    medicine = _named(answer.get("medicine"))
    evidence = answer.get("evidence") or {}
    trials = [t.get("url") for t in evidence.get("trials") or [] if isinstance(t, dict)]
    page = evidence.get("page") if isinstance(evidence.get("page"), str) else None
    page = page if page and page.startswith(data_json.SITE + "/") else disease["url"]
    phase = evidence.get("phase") if isinstance(evidence.get("phase"), str) else ""
    return {"open_page": page, "standing": value, "headline": HEADLINES[value],
            "small": phase if value == "in_trials" else SMALL.get(value, ""),
            "medicine": medicine, "disease": disease,
            "links": named_links(list(evidence.get("links") or []) + trials),
            "checks": [_check(c) for c in answer.get("hand_checks") or [] if isinstance(c, dict)]}


PANEL = frame.Panel(tool=TOOL, uri=URI, name="moonlight_app_claim", body=body_html(), script=script(),
                    words=WORDS_FILE, csp=CSP, data=data, css=CSS)
