/* Ticket 3D1. The 3D view of a protein's shape, loaded only when the visitor taps "See the shape in 3D".
   Served by Moonlight at /shape3d/view-<hash>.js, made from this file (shape3d.view_js() puts in the words, the library's
   address and the colours). Nothing here runs before the tap: the page's own small script loads this file
   on the tap, then calls window.Moonlight3D(button).
   1. The library (3Dmol.js, pinned, from Moonlight itself) and AlphaFold DB's model file (.bcif, or .cif if
      the .bcif fails) load side by side, with a spinner and a status line.
   2. The view opens in a <dialog>: the cartoon shape coloured by AlphaFold's confidence in its four standard
      bands, a key in plain words, PV-1's credit line, Close. Drag or touch to turn, pinch or scroll to zoom,
      arrow keys and + and - too. Escape closes it (the dialog's own way), and focus goes back to the button.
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
function get(url,binary){
  var c=window.AbortController?new AbortController():null,t=setTimeout(function(){if(c)c.abort()},TIMEOUT);
  return fetch(url,{signal:c?c.signal:undefined,credentials:"omit",referrerPolicy:"no-referrer"}).then(function(r){
    if(!r.ok)throw new Error("HTTP "+r.status);return binary?r.arrayBuffer():r.text()}).then(function(v){clearTimeout(t);return v},
    function(e){clearTimeout(t);throw e})}
/* 3Dmol.js 2.5.5 (and 3.0.0) stops reading a .bcif file that has no _pdbx_struct_oper_list part, and AlphaFold DB's
   files have none. So an empty one is added at the end, the one way this file's layout allows: AlphaFold DB's .bcif is
   {version, encoder, dataBlocks:[{header, categories:[...]}]} in that order, so the categories list runs to the file's
   end; the list's count goes up by one and the empty part goes after the last one. Anything not laid out exactly like
   that is handed over unchanged (and if 3Dmol.js cannot read it, the .cif is used). Nothing in the shape changes. */
var OPER="_pdbx_struct_oper_list";
function ascii(s){var a=[];for(var i=0;i<s.length;i++)a.push(s.charCodeAt(i));return a}
function find(bytes,pattern,from){outer:for(var i=from||0;i<=bytes.length-pattern.length;i++){
  for(var j=0;j<pattern.length;j++)if(bytes[i+j]!==pattern[j])continue outer;return i}return -1}
function withOperList(bytes){
  var key=function(s){return[0xa0+s.length].concat(ascii(s))};
  if(bytes[0]!==0x83||find(bytes,ascii(OPER))>=0)return bytes;
  var v=find(bytes,key("version")),e=find(bytes,key("encoder")),d=find(bytes,key("dataBlocks"));
  if(v!==1||e<v||d<e||find(bytes,key("dataBlocks"),d+1)>=0)return bytes;
  var i=d+11;if(bytes[i]!==0x91||bytes[i+1]!==0x82)return bytes;i+=2;
  if(find(bytes,key("header"),i)!==i)return bytes;i+=7;
  if(bytes[i]>=0xa0&&bytes[i]<=0xbf)i+=1+(bytes[i]-0xa0);else if(bytes[i]===0xd9)i+=2+bytes[i+1];else return bytes;
  if(find(bytes,key("categories"),i)!==i)return bytes;i+=11;
  var head;   // the list's count, in the same number of bytes as before
  if(bytes[i]===0xdc){var n=bytes[i+1]*256+bytes[i+2]+1;if(n>65535)return bytes;head=[0xdc,n>>8,n&255]}
  else if(bytes[i]>=0x90&&bytes[i]<0x9f)head=[bytes[i]+1];else return bytes;
  var part=[0x83].concat(key("name"),key(OPER),key("columns"),[0x90],key("rowCount"),[0x00]);
  var out=new Uint8Array(bytes.length+part.length);
  out.set(bytes);out.set(head,i);out.set(part,bytes.length);
  return out}
function cif(base){return get(base+".cif",false).then(function(text){return{data:text,format:"cif"}})}
function model(base){
  if(cache[base])return Promise.resolve(cache[base]);
  return get(base+".bcif",true).then(function(buf){return{data:withOperList(new Uint8Array(buf)),format:"bcif"}},function(){return cif(base)})}
function make(tag,cls,text){var el=document.createElement(tag);if(cls)el.className=cls;if(text!==undefined)el.textContent=text;return el}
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
  var close=make("button","s3d-close",W.close);close.type="button";close.addEventListener("click",function(){d.close()});d.appendChild(close);
  d.addEventListener("click",function(e){if(e.target===d)d.close()});
  document.body.appendChild(d);
  return{dialog:d,stage:stage,viewer:null}}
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
  return Promise.resolve().then(function(){return add(m)}).catch(function(e){
    if(m.format!=="bcif")throw e;return cif(base).then(add)}).then(function(mm){
    cache[base]=mm;
    viewer.setStyle({},{cartoon:{colorfunc:function(atom){return band(atom.b)}}});
    // How many atoms in each band, on the stage: a plain count the tests read, never shown.
    var atoms=viewer.getModel().selectedAtoms({}),count={};BANDS.forEach(function(b){count[b.colour]=0});
    atoms.forEach(function(a){count[band(a.b)]++});
    v.stage.setAttribute("data-atoms",String(atoms.length));
    v.stage.setAttribute("data-bands",BANDS.map(function(b){return count[b.colour]}).join(","));
    viewer.zoomTo();viewer.render();keys(v);
    if(window.MutationObserver)new MutationObserver(function(){viewer.setBackgroundColor(paper());viewer.render()})
      .observe(document.documentElement,{attributes:true,attributeFilter:["data-mode"]})})}
window.Moonlight3D=function(button){
  var box=button.parentNode,msg=box.querySelector(".s3d-msg"),base=button.getAttribute("data-model"),
      symbol=button.getAttribute("data-symbol")||"";
  if(button.getAttribute("aria-busy")==="true")return;
  if(view&&view.viewer){view.dialog.showModal();view.viewer.resize();view.viewer.render();view.stage.focus();return}
  function busy(on){if(on){button.setAttribute("aria-busy","true");box.classList.add("s3d-busy");msg.textContent=W.loading}
    else{button.removeAttribute("aria-busy");box.classList.remove("s3d-busy")}}
  busy(true);
  Promise.all([loadLib(),model(base)]).then(function(got){
    if(!view){view=build(symbol);view.dialog.addEventListener("close",function(){button.focus()})}
    view.dialog.showModal();
    return draw(got[0],view,got[1],base)}).then(function(){
    busy(false);msg.textContent="";view.stage.focus()}).catch(function(){
    busy(false);
    if(view){if(view.dialog.open)view.dialog.close();view.dialog.remove();view=null}
    msg.textContent=W.error;button.focus()})};
})();
