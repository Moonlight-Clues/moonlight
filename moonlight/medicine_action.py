"""Ticket MED1 step 2. What a medicine does to a protein, in one plain verb, on a disease-page card.

The verb table is the only place an Open Targets action type becomes a word. Kashish signed the verbs
on 2026-12-28. A type with no entry, and a card that holds no action type, both say "Acts on".

web/index.html is frozen, so the page script is not edited there. A disease page puts the new line into
its own copy of that script, and the facts the script needs in one JSON block, because the script draws
the cards again from /api/clues. With no Open Targets copy open, the page stays byte for byte as it was.
"""

import html
import json
import threading
from typing import Dict, Iterable, List, Optional

from moonlight import fetch, ot_copy, records

# Signed Kashish 2026-12-28. Every action type in Open Targets 26.12 is here.
VERBS = {
    "INHIBITOR": "Blocks",
    "ANTAGONIST": "Blocks",
    "BLOCKER": "Blocks",
    "ALLOSTERIC ANTAGONIST": "Blocks",
    "AGONIST": "Activates",
    "ACTIVATOR": "Activates",
    "PARTIAL AGONIST": "Partly activates",
    "POSITIVE MODULATOR": "Boosts",
    "POSITIVE ALLOSTERIC MODULATOR": "Boosts",
    "NEGATIVE MODULATOR": "Dampens",
    "NEGATIVE ALLOSTERIC MODULATOR": "Dampens",
    "ANTISENSE INHIBITOR": "Lowers",
    "RNAI INHIBITOR": "Lowers",
    "GENE EDITING NEGATIVE MODULATOR": "Lowers",
    "INVERSE AGONIST": "Lowers",
    "OPENER": "Opens",
    "DEGRADER": "Breaks down",
    "HYDROLYTIC ENZYME": "Breaks down",
    "PROTEOLYTIC ENZYME": "Breaks down",
    "STABILISER": "Stabilises",
    "DISRUPTING AGENT": "Disrupts",
    "BINDING AGENT": "Binds to",
    "MODULATOR": "Acts on",
    "OTHER": "Acts on",
    "EXOGENOUS GENE": "Acts on",
    "EXOGENOUS PROTEIN": "Acts on",
    "VACCINE ANTIGEN": "Acts on",
    "SUBSTRATE": "Acts on",
    "RELEASING AGENT": "Acts on",
    "CROSS-LINKING AGENT": "Acts on",
}
ACTS_ON = "Acts on"
LINE = "{verb} {symbol}, the {name}"
NOTE = "{symbol} is not among the 25 proteins most linked to this disease."

CSS = ".card .protein-id{font-weight:400}.card .protein-id b{font-weight:700}"

_LOCK = threading.Lock()
_INDEX: Optional[dict] = None
_INDEX_KEY = None

# The lists whose cards show a protein line. Trial-box cards show no pathway.
_CARD_LISTS = ("approved", "narrower", "wider_group", "being_studied")


def verb_for(action_types: Iterable[str]) -> str:
    """One verb for the action types held on one protein. None held, or types that
    disagree, say "Acts on". A type with no entry says "Acts on"."""
    verbs = []
    for raw in action_types or ():
        kind = str(raw or "").strip().upper()
        if not kind:
            continue
        verb = VERBS.get(kind, ACTS_ON)
        if verb not in verbs:
            verbs.append(verb)
    if len(verbs) == 1:
        return verbs[0]
    return ACTS_ON


def line(verb: str, symbol: str, name: str) -> str:
    return LINE.format(verb=verb, symbol=symbol, name=name)


def note(symbol: str) -> str:
    return NOTE.format(symbol=symbol)


def line_html(verb: str, symbol: str, name: str) -> str:
    """The card line: the verb and the symbol in bold, the rest plain. No new colour."""
    return (f"<b>{html.escape(verb)}</b> <b>{html.escape(symbol)}</b>, the {html.escape(name)}")


def forget() -> None:
    global _INDEX, _INDEX_KEY
    with _LOCK:
        _INDEX, _INDEX_KEY = None, None


def _family_of(copy) -> Dict[str, str]:
    drugs = {drug_id: name for drug_id, name in copy.rows("select id, name from drug")}
    parents = dict(copy.rows("select id, parent_id from drug"))
    found = {}
    for drug_id in drugs:
        parent_id = parents.get(drug_id)
        parent = None
        if parent_id and not fetch.own_ingredient(drug_id):
            parent = {"id": parent_id, "name": drugs.get(parent_id)}
        top = fetch._parent_of({"id": drug_id, "parentMolecule": parent})
        found[drug_id] = top["id"] if top else drug_id
    return found


def index() -> Optional[dict]:
    """Family id -> protein id -> action types, and each protein's symbol and name.
    None when no copy is open."""
    global _INDEX, _INDEX_KEY
    copy = ot_copy.current()
    if copy is None:
        return None
    key = (str(copy.path), copy.release)
    with _LOCK:
        if _INDEX is not None and _INDEX_KEY == key:
            return _INDEX
    proteins = {}
    for protein_id, symbol, name in copy.rows("select id, symbol, name from target"):
        proteins[protein_id] = {"symbol": symbol or "", "name": name or ""}
    family_of = _family_of(copy)
    actions: Dict[str, Dict[str, List[str]]] = {}
    # The 26.09 proof cut has no target_name column. Symbol and name come from the target table.
    for drug_id, action, targets in copy.rows("select drug_id, action_type, targets from moa"):
        family = family_of.get(drug_id, drug_id)
        try:
            ids = json.loads(targets or "[]")
        except json.JSONDecodeError:
            ids = []
        if not isinstance(ids, list):
            continue
        for protein_id in ids:
            if not protein_id:
                continue
            held = actions.setdefault(family, {}).setdefault(protein_id, [])
            kind = str(action or "").strip().upper()
            if kind and kind not in held:
                held.append(kind)
    built = {"proteins": proteins, "actions": actions}
    with _LOCK:
        _INDEX, _INDEX_KEY = built, key
    return built


def _protein(protein_id: str) -> Optional[dict]:
    held = index()
    if not held:
        return None
    row = held["proteins"].get(protein_id) or {}
    symbol, name = row.get("symbol") or "", row.get("name") or ""
    if not symbol or not name:
        return None
    return {"id": protein_id, "symbol": symbol, "name": name}


def actions_on(medicine_id: str, protein_id: str) -> List[str]:
    held = index()
    if not held or not medicine_id or not protein_id:
        return []
    return list((held["actions"].get(medicine_id) or {}).get(protein_id) or [])


def shown_for(medicine_id: str, symbol: str, top: List[dict]) -> Optional[dict]:
    """The top-25 protein a pathway row names, with its verb. None leaves today's line."""
    if not index() or not symbol:
        return None
    matches = [p for p in top or [] if p.get("symbol") == symbol and p.get("id")]
    if not matches:
        return None
    chosen = None
    if len(matches) == 1:
        chosen = matches[0]
    else:
        acting = [p for p in matches if actions_on(medicine_id, p["id"])]
        chosen = acting[0] if len(acting) == 1 else None
    if chosen is None:
        return None
    name = chosen.get("name") or (_protein(chosen["id"]) or {}).get("name") or ""
    if not name:
        return None
    types = actions_on(medicine_id, chosen["id"])
    return {"id": chosen["id"], "symbol": symbol, "name": name, "verb": verb_for(types),
            "direction": records.direction_from_action_types(types)}


def held_for(medicine_id: str) -> List[dict]:
    """The ENSG proteins a no-path card can name. A protein with no symbol or no name is left out,
    so a card that holds only a name stays as today."""
    held = index()
    if not held or not medicine_id:
        return []
    rows = []
    for protein_id, types in (held["actions"].get(medicine_id) or {}).items():
        protein = _protein(protein_id)
        if protein is None:
            continue
        rows.append({**protein, "verb": verb_for(types),
                     "direction": records.direction_from_action_types(types)})
    rows.sort(key=lambda row: (row["symbol"], row["id"]))
    return rows


def page_data(row: dict) -> Optional[dict]:
    """The JSON the disease page's own script reads. None when no copy is open."""
    if index() is None:
        return None
    facts = row.get("facts") or {}
    top = [{"id": p.get("id"), "symbol": p.get("symbol"), "name": p.get("name")}
           for p in row.get("proteins") or [] if p.get("id")]
    names, held = {}, {}
    for key in _CARD_LISTS:
        for card in facts.get(key) or []:
            medicine_id, name = card.get("id"), card.get("medicine")
            if medicine_id and name:
                names[name] = medicine_id
            if medicine_id and not card.get("proteins"):
                found = held_for(medicine_id)
                if found:
                    held[medicine_id] = found
    # Every family that acts on a top-25 protein, so a New clue drawn in the browser can be named too.
    actions = {}
    top_ids = {p["id"] for p in top}
    built = index()
    for medicine_id, by_protein in built["actions"].items():
        kept = {}
        for protein_id, types in by_protein.items():
            if protein_id in top_ids:
                kept[protein_id] = {"verb": verb_for(types),
                                    "direction": records.direction_from_action_types(types)}
        if kept:
            actions[medicine_id] = kept
    return {"top": top, "actions": actions, "held": held, "names": names,
            "actsOn": ACTS_ON, "note": NOTE}


def data_block(data: dict) -> str:
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f'<script type="application/json" id="med1-actions">{payload}</script>'


SCRIPT = r"""<script>
/* Ticket MED1. The frozen page script draws each protein as its symbol alone.
   This copy of the disease page writes the signed line, and gives a no-path card
   that holds a protein the same layout plus the note. */
(function(){
"use strict";
var block=document.getElementById("med1-actions");
if(!block||!window.MutationObserver)return;
var data=JSON.parse(block.textContent);
var byName=data.names||{};
var answers=null;
function remember(answer){
  if(!answer)return;
  answers=answer;
  var lists=["approved","narrower","wider_group","being_studied","new_clues","more_in_trials","new_in_trials"];
  for(var i=0;i<lists.length;i++){
    var cards=answer[lists[i]]||[];
    for(var j=0;j<cards.length;j++){
      if(cards[j]&&cards[j].medicine&&cards[j].id)byName[cards[j].medicine]=cards[j].id;
    }
  }
  paint();
}
if(window.fetch){
  var orig=window.fetch;
  window.fetch=function(){
    var url=String(arguments[0]&&arguments[0].url||arguments[0]||"");
    return orig.apply(this,arguments).then(function(response){
      if(url.indexOf("/api/clues")>=0&&response&&response.ok){
        response.clone().json().then(remember).catch(function(){});
      }
      return response;
    });
  };
}
function topFor(symbol, medicineId){
  var matches=[];
  for(var i=0;i<data.top.length;i++)if(data.top[i].symbol===symbol)matches.push(data.top[i]);
  if(matches.length===1)return matches[0];
  var acting=[];
  var held=(data.actions||{})[medicineId]||{};
  for(var j=0;j<matches.length;j++)if(held[matches[j].id])acting.push(matches[j]);
  return acting.length===1?acting[0]:null;
}
function verbOf(medicineId, proteinId){
  var held=((data.actions||{})[medicineId]||{})[proteinId];
  return held&&held.verb?held.verb:data.actsOn;
}
function writeLine(node, verb, symbol, name){
  node.replaceChildren();
  var a=document.createElement("b");a.textContent=verb;
  var b=document.createElement("b");b.textContent=symbol;
  node.append(a,document.createTextNode(" "),b,document.createTextNode(", the "+name));
}
function badge(direction){
  var template=document.getElementById("direction-"+(direction||"unknown"))||document.getElementById("direction-unknown");
  return template?template.content.firstElementChild.cloneNode(true):null;
}
function paintCard(card){
  if(card.getAttribute("data-med1")==="1")return;
  var head=card.querySelector('[data-slot="medicine-name"]');
  if(!head)return;
  var medicineId=byName[(head.textContent||"").trim()];
  if(!medicineId)return;
  var rows=card.querySelectorAll('[data-slot="protein"]');
  if(rows.length){
    var ok=true;
    for(var i=0;i<rows.length;i++){
      var idNode=rows[i].querySelector(".protein-id");
      if(!idNode){ok=false;break}
      var symbol=(idNode.textContent||"").trim();
      if(symbol.indexOf(", the ")>=0)continue;
      var protein=topFor(symbol, medicineId);
      if(!protein||!protein.name){ok=false;break}
      writeLine(idNode, verbOf(medicineId, protein.id), protein.symbol, protein.name);
    }
    if(ok)card.setAttribute("data-med1","1");
    return;
  }
  var held=(data.held||{})[medicineId];
  var noPath=card.querySelector('[data-part="no-path"]');
  if(!held||!held.length||!noPath)return;
  var disease=(document.getElementById("disease-title")||{}).textContent||"";
  var symbols=held.map(function(p){return p.symbol});
  var headLine=card.querySelector('[data-part="path-head"]');
  if(!headLine){
    headLine=document.createElement("p");
    headLine.className="card-subhead";
    headLine.setAttribute("data-part","path-head");
    noPath.parentNode.insertBefore(headLine, noPath);
  }
  headLine.textContent=symbols.length>1?"Research pathways":"Research pathway";
  var path=card.querySelector('[data-slot="path"]');
  if(!path){
    path=document.createElement("div");
    path.className="path";
    path.setAttribute("data-slot","path");
    headLine.after(path);
  }
  path.replaceChildren();
  var bits=[(head.textContent||"").trim(), symbols.join(" / "), disease.trim()];
  for(var b=0;b<bits.length;b++){
    if(b){
      var arrow=document.createElement("span");
      arrow.className="path-arrow";
      arrow.setAttribute("aria-hidden","true");
      arrow.textContent="→";
      path.append(arrow);
    }
    var node=document.createElement("span");
    node.className="path-node"+(b===1?" protein-node":"");
    node.textContent=bits[b];
    path.append(node);
  }
  var list=card.querySelector('[data-part="proteins"]');
  if(!list){
    list=document.createElement("div");
    list.className="protein-list";
    list.setAttribute("data-part","proteins");
    path.after(list);
  }
  list.replaceChildren();
  path.after(list);
  var machines=card.querySelector('[data-part="machines"]');
  if(machines)list.after(machines);
  var notes=document.createElement("div");
  for(var h=0;h<held.length;h++){
    var row=document.createElement("div");
    row.className="protein-row";
    row.setAttribute("data-slot","protein");
    var id=document.createElement("span");
    id.className="protein-id";
    writeLine(id, held[h].verb, held[h].symbol, held[h].name);
    var facts=document.createElement("span");
    facts.className="protein-facts";
    var mark=badge(held[h].direction);
    if(mark)facts.append(mark);
    row.append(id, facts);
    list.append(row);
    var note=document.createElement("p");
    note.className="machine-note no-path";
    note.textContent=data.note.replace("{symbol}", held[h].symbol);
    notes.append(note);
  }
  noPath.replaceWith(notes);
  card.dataset.proteins=symbols.join(",");
  card.setAttribute("data-med1","1");
}
function paint(){
  var cards=document.querySelectorAll(".card[data-slot='card']");
  for(var i=0;i<cards.length;i++)paintCard(cards[i]);
}
var found=document.getElementById("found")||document.body;
new MutationObserver(paint).observe(found,{childList:true,subtree:true});
paint();
})();
</script>
"""
