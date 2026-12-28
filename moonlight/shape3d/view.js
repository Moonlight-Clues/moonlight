/* Ticket 3D1. The 3D view of a protein's shape, loaded only when the visitor taps "See the shape in 3D".
   Served by Moonlight at /shape3d/view-<hash>.js, made from this file (shape3d.view_js() puts in the words, the library's
   address and the colours). Nothing here runs before the tap: the page's own small script loads this file
   on the tap, then calls window.Moonlight3D(button).
   1. The library (3Dmol.js, pinned, from Moonlight itself) and AlphaFold DB's model file (.cif) load side by
      side, with a spinner and a status line. Only the .cif (MAIN 9, 3D1 ruling): 3Dmol.js 2.5.5 misreads
      AlphaFold DB's .bcif (it stops on a missing part, reads the coordinates as text, and marks helices wrongly).
   2. The view opens in a <dialog>: the cartoon shape coloured by AlphaFold's confidence in its four standard
      bands, a key in plain words, PV-1's credit line, Close. Drag or touch to turn, pinch or scroll to zoom,
      arrow keys and + and - too. Focus starts on Close, and Tab stays inside the dialog. Escape closes it
      (the dialog's own way), and focus goes back to the button.
   3. Anything failing: the view is closed, a plain error line shows under the button, and the drawing on
      the page is never touched. A second tap tries again. */
(function(){
"use strict";
var W=__WORDS__,LIB=__LIB__,BANDS=__BANDS__,CSS=__CSS__,TIMEOUT=30000;
var lib=null,cache={},view=null;
function band(b){for(var i=0;i<BANDS.length-1;i++)if(b>BANDS[i].above)return BANDS[i].colour;return BANDS[BANDS.length-1].colour}
function paper(){return(getComputedStyle(document.body).getPropertyValue("--paper")||"").trim()||"#FFFFFF"}
function loadLib(){
  if(window.$3Dmol)return Promise.resolve(window.$3Dmol);
  if(lib)return lib;
  lib=new Promise(function(ok,bad){
    var s=document.createElement("script");s.src=LIB;s.async=true;
    s.onload=function(){window.$3Dmol?ok(window.$3Dmol):bad(new Error("library"))};
    s.onerror=function(){bad(new Error("library"))};
    document.head.appendChild(s)});
  lib.catch(function(){lib=null});
  return lib}
function get(url){
  var c=window.AbortController?new AbortController():null,t=setTimeout(function(){if(c)c.abort()},TIMEOUT);
  return fetch(url,{signal:c?c.signal:undefined,credentials:"omit",referrerPolicy:"no-referrer"}).then(function(r){
    if(!r.ok)throw new Error("HTTP "+r.status);return r.text()}).then(function(v){clearTimeout(t);return v},
    function(e){clearTimeout(t);throw e})}
/* The file's own helices and strands (MAIN 9: insulin's helices, as drawn, must match its helix records).
   3Dmol.js 2.5.5's .cif reader ignores _struct_conf and guesses the shape's parts itself, so the guess is
   replaced by the records: a right-handed helix (HELX_RH_...) is drawn as a helix, a strand (STRN) as a strand,
   and everything else (left-handed polyproline, turns, bends, no record) as a plain loop. */
function records(text){
  var at=text.indexOf("\n_struct_conf."),out=[];if(at<0)return out;
  var lines=text.slice(at+1).split("\n"),cols=[],i=0;
  for(;i<lines.length&&lines[i].indexOf("_struct_conf.")===0;i++)cols.push(lines[i].slice(13).trim());
  var c=function(n){return cols.indexOf(n)},type=c("conf_type_id"),ch=c("beg_auth_asym_id"),b=c("beg_auth_seq_id"),
      e=c("end_auth_seq_id");
  if(type<0||ch<0||b<0||e<0)return out;
  for(;i<lines.length&&lines[i].charAt(0)!=="#";i++){
    var v=lines[i].trim().split(/\s+/);if(v.length<cols.length)continue;
    var kind=v[type].indexOf("HELX_RH_")===0?"h":v[type]==="STRN"?"s":null;
    if(kind)out.push({kind:kind,chain:v[ch],from:+v[b],to:+v[e]})}
  return out}
function useRecords(atoms,text){
  var marks={};records(text).forEach(function(r){for(var k=r.from;k<=r.to;k++)marks[r.chain+":"+k]=r.kind});
  atoms.forEach(function(a){var m=marks[a.chain+":"+a.resi]||"c",before=marks[a.chain+":"+(a.resi-1)]||"c",
    after=marks[a.chain+":"+(a.resi+1)]||"c";a.ss=m;a.ssbegin=m!=="c"&&before!==m;a.ssend=m!=="c"&&after!==m})}
function cif(base){return get(base+".cif").then(function(text){return{data:text,format:"cif"}})}
function model(base){
  if(cache[base])return Promise.resolve(cache[base]);
  return cif(base)}
function make(tag,cls,text){var el=document.createElement(tag);if(cls)el.className=cls;if(text!==undefined)el.textContent=text;return el}
function focusables(root){
  var list=root.querySelectorAll("button,a[href],input,select,textarea,[tabindex]"),out=[],i,el;
  for(i=0;i<list.length;i++){el=list[i];if(el.tabIndex>=0&&!el.disabled)out.push(el)}
  return out}
function trap(d){
  d.addEventListener("keydown",function(e){
    if(e.key!=="Tab")return;
    var items=focusables(d);if(!items.length)return;
    var first=items[0],last=items[items.length-1],cur=document.activeElement;
    if(e.shiftKey&&(cur===first||!d.contains(cur))){e.preventDefault();last.focus()}
    else if(!e.shiftKey&&(cur===last||!d.contains(cur))){e.preventDefault();first.focus()}})}
function build(symbol){
  if(!document.getElementById("s3d-css")){var st=make("style");st.id="s3d-css";st.textContent=CSS;document.head.appendChild(st)}
  var d=make("dialog","s3d-view");d.id="shape-3d-view";d.setAttribute("aria-labelledby","shape-3d-title");
  var title=W.title.replace("{symbol}",symbol),h=make("h2","s3d-title",title);h.id="shape-3d-title";d.appendChild(h);
  var stage=make("div","s3d-stage");stage.id="shape-3d-stage";stage.tabIndex=0;stage.setAttribute("role","img");
  stage.setAttribute("aria-label",title);stage.setAttribute("aria-describedby","shape-3d-hint shape-3d-key");d.appendChild(stage);
  var hint=make("p","s3d-hint",W.hint);hint.id="shape-3d-hint";d.appendChild(hint);
  var key=make("div","s3d-key");key.id="shape-3d-key";key.appendChild(make("p","s3d-key-title",W.key));
  var list=make("ul");BANDS.forEach(function(b){var li=make("li"),sw=make("span","s3d-sw");sw.style.background=b.colour;
    sw.setAttribute("aria-hidden","true");li.appendChild(sw);li.appendChild(document.createTextNode(W[b.key]));list.appendChild(li)});
  key.appendChild(list);d.appendChild(key);
  d.appendChild(make("p","s3d-credit",W.credit));
  var close=make("button","s3d-close",W.close);close.type="button";close.id="shape-3d-close";
  close.addEventListener("click",function(){d.close()});d.appendChild(close);
  d.addEventListener("click",function(e){if(e.target===d)d.close()});
  trap(d);
  document.body.appendChild(d);
  var v={dialog:d,stage:stage,close:close,viewer:null};ring(v);
  return v}
/* APP10: the gold ring shows on keyboard focus only. A tap or a drag on the shape marks it (data-pointer) so the ring is
   off; the next key press clears the mark. */
function ring(v){
  v.stage.addEventListener("pointerdown",function(){v.stage.setAttribute("data-pointer","")});
  v.stage.addEventListener("keydown",function(){v.stage.removeAttribute("data-pointer")});
  v.stage.addEventListener("blur",function(){v.stage.removeAttribute("data-pointer")})}
/* Ticket FIXP (V4). 3Dmol.js's zoomTo fits the shape to the stage's height only, so on a phone (a stage taller than it is
   wide) a long shape ran off the sides. fit(v) zooms to the whole shape, then reads where its atoms land on the stage
   and zooms until every one is inside, with a margin, in both directions. fit(v, sel, share): the atoms of sel instead,
   at about share of the stage's smaller side, centred, with the rest of the shape round them (SCI1d's gold view). */
function fit(v,sel,share){
  var viewer=v.viewer,c=v.stage.querySelector("canvas");if(!viewer||!c)return;
  viewer.resize();var r=c.getBoundingClientRect(),w=r.width,h=r.height;if(!w||!h)return;
  viewer.zoomTo(sel||{});
  var atoms=viewer.getModel().selectedAtoms(sel||{}),pts=atoms;if(!atoms.length){viewer.render();return}
  // A site is measured by its spheres, not their centres: each atom with a point a sphere's radius off it each way.
  if(share)pts=[];if(share)atoms.forEach(function(a){[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]].forEach(function(d){
    pts.push({x:a.x+1.8*d[0],y:a.y+1.8*d[1],z:a.z+1.8*d[2]})})});
  for(var n=0;n<5;n++){
    r=c.getBoundingClientRect();
    var cx=r.left+window.pageXOffset+w/2,cy=r.top+window.pageYOffset+h/2,dx=0,dy=0,x1=1e9,x2=-1e9,y1=1e9,y2=-1e9;
    viewer.modelToScreen(pts).forEach(function(p){dx=Math.max(dx,Math.abs(p.x-cx));dy=Math.max(dy,Math.abs(p.y-cy));
      x1=Math.min(x1,p.x);x2=Math.max(x2,p.x);y1=Math.min(y1,p.y);y2=Math.max(y2,p.y)});
    var k=share?share*Math.min(w,h)/Math.max(x2-x1,y2-y1,1):Math.min(0.44*w/Math.max(dx,1),0.44*h/Math.max(dy,1));
    k=Math.max(0.2,Math.min(k,8));if(Math.abs(k-1)<0.01)break;viewer.zoom(k)}
  viewer.render()}/*+gold*/
/* Ticket SCI1d. This part is only in the gold view (shape3d.VIEW_GOLD_JS), which a protein page loads only when
   its "For scientists" box shows "Show on the shape". Moonlight3D(button, {from, to, caption, back, on, off}) opens the
   same view with that site's amino acids in gold (spheres and the ribbon, FIXP), and the caption under the title; called
   with no site ("View in 3D"), the view is as today. One site at a time; Close takes the gold away, calls off() and
   gives focus back to the tapped button. shape3d.view_js() leaves every /*+gold*/ part out of today's view.
   Ticket SCI3b. Moonlight3D.showAll(opener, opts) lights every listed amino acid in gold at once. opts.sites, if given,
   is the list ("start-end" or {from, to}); otherwise every [data-gold] on the page is read. Close puts the reader back
   where they were (scroll, then focus on opener). A click on [data-show-all-sites] calls showAll, once this script is
   loaded. SCI3a's "Show on the shape ->" link can call showAll, or carry that attribute. */
if(window.Moonlight3D)return;
var GOLD="#E9B45B",GREY="#A7AFBA",SEE=0.55,SHARE=1/3,gold=null;
function goldList(g){
  if(g.list&&g.list.length)return g.list;
  var list=[],k;if(g.from)for(k=g.from;k<=g.to;k++)list.push(k);return list}
function goldHas(list,resi){for(var i=0;i<list.length;i++)if(list[i]===resi)return true;return false}
function paint(v,g){
  var old=gold,viewer=v.viewer,cap=document.getElementById("shape-3d-gold");gold=g;
  if(old&&old!==g&&old.off)old.off();
  if(viewer){
    /* Ticket FIXP (V2, V5). A site shown: everything else one soft grey, a little see-through, so the site shows even
       from behind, and no confidence colours; the site's ribbon gold and its atoms gold spheres; the view zoomed to it
       (about a third of the stage, the rest round it). No site: the confidence colours, and the whole shape again.
       SCI3b: every listed site at once, the whole shape in view so each gold mark stays on the stage. */
    if(g){var list=goldList(g);
      viewer.setStyle({},{cartoon:{colorfunc:function(a){return goldHas(list,a.resi)?GOLD:GREY},opacity:SEE}});
      viewer.addStyle({resi:list},{sphere:{color:GOLD}});
      if(v.dialog.open){if(g.all)fit(v);else fit(v,{resi:list},SHARE)}else v.refit=true}
    else{viewer.setStyle({},{cartoon:{colorfunc:function(a){return band(a.b)}}});if(old)v.refit=true;
      if(v.refit&&v.dialog.open){v.refit=false;fit(v)}}
    viewer.render();
    // The amino acids the view has just drawn as gold spheres, read back from the atoms, for the tests.
    v.stage.setAttribute("data-gold",viewer.getModel().selectedAtoms({}).filter(function(a){
      return a.atom==="CA"&&a.style&&a.style.sphere}).map(function(a){return a.resi})
      .sort(function(a,b){return a-b}).join(","))}
  // V5: the confidence key is hidden while a site is shown; it comes back for "View in 3D".
  var key=document.getElementById("shape-3d-key");if(key)key.hidden=!!g;
  if(g&&g.caption){if(!cap){cap=make("p","s3d-gold");cap.id="shape-3d-gold";v.dialog.insertBefore(cap,v.stage)}
    cap.textContent="";var sw=make("span","s3d-sw");sw.setAttribute("aria-hidden","true");cap.appendChild(sw);
    cap.appendChild(document.createTextNode(g.caption));
    v.stage.setAttribute("aria-describedby","shape-3d-gold shape-3d-hint")}
  else{if(cap)cap.remove();v.stage.setAttribute("aria-describedby",g?"shape-3d-hint":"shape-3d-hint shape-3d-key")}
  if(g&&g!==old&&g.on)g.on()}
/*-gold*/
function keys(v){
  v.stage.addEventListener("keydown",function(e){
    var turn={ArrowLeft:[-10,"y"],ArrowRight:[10,"y"],ArrowUp:[-10,"x"],ArrowDown:[10,"x"]}[e.key],
        zoom={"+":1.25,"=":1.25,"-":0.8,"_":0.8}[e.key];
    if(!turn&&!zoom)return;e.preventDefault();
    if(turn)v.viewer.rotate(turn[0],turn[1]);else v.viewer.zoom(zoom);v.viewer.render()})}
function draw($3D,v,m,base){
  var viewer=$3D.createViewer(v.stage,{backgroundColor:paper(),antialias:true});
  if(!viewer)throw new Error("no WebGL");
  v.viewer=viewer;
  var add=function(mm){viewer.clear();var got=viewer.addModel(mm.data,mm.format);
    if(!got||!got.selectedAtoms({}).length)throw new Error("empty model");return mm};
  return Promise.resolve().then(function(){return add(m)}).then(function(mm){
    cache[base]=mm;
    useRecords(viewer.getModel().selectedAtoms({}),mm.data);
    viewer.setStyle({},{cartoon:{colorfunc:function(atom){return band(atom.b)}}});
    // How many atoms in each band, on the stage: a plain count the tests read, never shown.
    var atoms=viewer.getModel().selectedAtoms({}),count={};BANDS.forEach(function(b){count[b.colour]=0});
    atoms.forEach(function(a){count[band(a.b)]++});
    v.stage.setAttribute("data-atoms",String(atoms.length));
    v.stage.setAttribute("data-bands",BANDS.map(function(b){return count[b.colour]}).join(","));
    viewer.resize();viewer.zoomTo();viewer.render();keys(v);
    var canvas=v.stage.querySelector("canvas");if(canvas)canvas.tabIndex=-1;
    // The residues the cartoon has just drawn as a helix, read after drawing, for the same tests.
    v.stage.setAttribute("data-helices",atoms.filter(function(a){return a.atom==="CA"&&a.ss==="h"})
      .map(function(a){return a.resi}).join(","));
    if(window.MutationObserver)new MutationObserver(function(){viewer.setBackgroundColor(paper());viewer.render()})
      .observe(document.documentElement,{attributes:true,attributeFilter:["data-mode"]})})}
window.Moonlight3D=function(button/*+gold*/,opts/*-gold*/){
  var box=button.parentNode,msg=box.querySelector(".s3d-msg"),base=button.getAttribute("data-model"),
      symbol=button.getAttribute("data-symbol")||"";
/*+gold*/  var want=null;if(opts){if(opts.all||(opts.list&&opts.list.length))want=opts;else if(opts.from)want=opts}
/*-gold*/  if(button.getAttribute("aria-busy")==="true")return;
  function show(v){v.dialog.showModal();if(v.viewer){v.viewer.resize();v.viewer.render()}v.close.focus()}
  if(view&&view.viewer){show(view);/*+gold*/paint(view,want);/*-gold*/return}
  function busy(on){if(on){button.setAttribute("aria-busy","true");box.classList.add("s3d-busy");msg.textContent=W.loading}
    else{button.removeAttribute("aria-busy");box.classList.remove("s3d-busy")}}
  busy(true);
  Promise.all([loadLib(),model(base)]).then(function(got){
    if(!view){view=build(symbol);view.dialog.addEventListener("close",function(){/*+gold*/var back=gold&&gold.back,sx=gold&&gold.scrollX,sy=gold&&gold.scrollY;paint(view,null);if(back){if(sy!=null)window.scrollTo(sx||0,sy);if(back.focus){try{back.focus({preventScroll:true})}catch(err){back.focus()}}return}/*-gold*/button.focus()})}
    show(view);
    return draw(got[0],view,got[1],base)}).then(function(){
    fit(view);
/*+gold*/    paint(view,want);
/*-gold*/    busy(false);msg.textContent="";if(view&&view.dialog.open)view.close.focus()}).catch(function(){
    busy(false);
    if(view){if(view.dialog.open)view.dialog.close();view.dialog.remove();view=null}
    msg.textContent=W.error;/*+gold*/if(want&&want.back){want.back.focus();return}/*-gold*/button.focus()})};/*+gold*/
function listedSites(opts){
  var ranges=[],i,p,a,b,k,seen={},list=[],nodes;
  if(opts&&opts.sites){for(i=0;i<opts.sites.length;i++){
    p=opts.sites[i];
    if(typeof p==="string"||typeof p==="number"){p=String(p).split("-");ranges.push([+p[0],+(p[1]||p[0])])}
    else ranges.push([+p.from,+(p.to||p.from)])}}
  else{nodes=document.querySelectorAll("[data-gold]");
    for(i=0;i<nodes.length;i++){if(nodes[i].id==="shape-3d-stage")continue;
      p=(nodes[i].getAttribute("data-gold")||"");if(p.indexOf(",")>=0)continue;p=p.split("-");
      ranges.push([+p[0],+(p[1]||p[0])])}}
  for(i=0;i<ranges.length;i++){a=ranges[i][0];b=ranges[i][1];if(!a||!b)continue;if(b<a){k=a;a=b;b=k}
    for(k=a;k<=b;k++)if(!seen[k]){seen[k]=1;list.push(k)}}
  list.sort(function(x,y){return x-y});return list}
window.Moonlight3D.showAll=function(opener,opts){
  opts=opts||{};
  var button=document.getElementById("shape-3d-open");if(!button)return;
  var list=listedSites(opts);if(!list.length)return;
  return window.Moonlight3D(button,{all:true,list:list,caption:opts.caption||"",back:opts.back||opener||button,
    scrollX:window.pageXOffset,scrollY:window.pageYOffset,on:opts.on,off:opts.off})};
document.addEventListener("click",function(e){
  var t=e.target;while(t&&t.nodeType===1){
    if(t.hasAttribute&&t.hasAttribute("data-show-all-sites")){
      if(e.preventDefault)e.preventDefault();window.Moonlight3D.showAll(t);return}
    t=t.parentNode}});
/*-gold*/
})();
