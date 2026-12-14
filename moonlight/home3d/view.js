/* Ticket HOME3. The protein page's 3D view, opened in the home page's ERBB2 card instead of in a dialog.
   Served by Moonlight at /home3d/view-<hash>.js, made by home_v3.view_js(): the part marked SHARED below is
   replaced by the protein page's own code from shape3d/view.js (loading 3Dmol.js and AlphaFold DB's .cif, reading
   the file's helices, colouring by AlphaFold's four bands, the arrow and + and - keys), with the same words.
   Nothing here runs before the tap: the card's small script loads this file on the tap, then calls
   window.MoonlightHome3D(button).
   1. The library and the .cif load side by side; the button shows the loading line, as on the protein page.
   2. The live model takes the still drawing's place in the card, at the same size (measured on each tap). The credit line stays under
      it; the hint, the colour key and Close take the button's place. Drag or touch to turn, pinch or scroll to
      zoom, arrow keys and + and - too. Only the live model takes touch, and only after the tap. Focus starts on
      Close. Close or Escape puts the still drawing back and focus goes back to the button.
   3. Anything failing: the still drawing stays, the error line shows under the button, and a second tap tries
      again. */
(function(){
"use strict";
/*__SHARED__*/
function buildHere(still,box,symbol){
  if(!document.getElementById("h3d-css")){var st=make("style");st.id="h3d-css";st.textContent=CSS;document.head.appendChild(st)}
  var title=W.title.replace("{symbol}",symbol);
  var live=make("div","h3d-live");live.id="home-3d-live";live.hidden=true;
  var stage=make("div","s3d-stage");stage.id="home-3d-stage";stage.tabIndex=0;stage.setAttribute("role","img");
  stage.setAttribute("aria-label",title);stage.setAttribute("aria-describedby","home-3d-hint home-3d-key");live.appendChild(stage);
  still.parentNode.insertBefore(live,still.nextSibling);
  var controls=make("div","h3d-live");controls.id="home-3d-controls";controls.hidden=true;
  var hint=make("p","s3d-hint",W.hint);hint.id="home-3d-hint";controls.appendChild(hint);
  var key=make("div","s3d-key");key.id="home-3d-key";key.appendChild(make("p","s3d-key-title",W.key));
  var list=make("ul");BANDS.forEach(function(b){var li=make("li"),sw=make("span","s3d-sw");sw.style.background=b.colour;
    sw.setAttribute("aria-hidden","true");li.appendChild(sw);li.appendChild(document.createTextNode(W[b.key]));list.appendChild(li)});
  key.appendChild(list);controls.appendChild(key);
  var close=make("button","s3d-close",W.close);close.type="button";close.id="home-3d-close";controls.appendChild(close);
  box.parentNode.insertBefore(controls,box.nextSibling);
  return{live:live,controls:controls,stage:stage,close:close,viewer:null}}
window.MoonlightHome3D=function(button){
  var box=button.parentNode,msg=box.querySelector(".s3d-msg"),base=button.getAttribute("data-model"),
      symbol=button.getAttribute("data-symbol")||"",still=document.getElementById(button.getAttribute("aria-controls"));
  if(button.getAttribute("aria-busy")==="true"||!still)return;
  // The drawing's size as it was tapped: on the first tap the card's small script read it before the loading line
  // showed (that line changes the card's height); on later taps it is read here, before anything changes.
  var pic=still.querySelector("svg"),rest=+button.getAttribute("data-w")||(pic?pic.getBoundingClientRect().width:0);
  button.removeAttribute("data-w");
  function show(v){
    if(rest){v.stage.style.width=Math.round(rest)+"px";v.stage.style.margin="0 auto"}
    still.hidden=true;box.hidden=true;v.live.hidden=false;v.controls.hidden=false;
    if(v.viewer){v.viewer.resize();v.viewer.render()}v.close.focus()}
  function hide(v){v.live.hidden=true;v.controls.hidden=true;still.hidden=false;box.hidden=false;button.focus()}
  if(view&&view.viewer){show(view);return}
  function busy(on){if(on){button.setAttribute("aria-busy","true");box.classList.add("s3d-busy");msg.textContent=W.loading}
    else{button.removeAttribute("aria-busy");box.classList.remove("s3d-busy")}}
  busy(true);
  Promise.all([loadLib(),model(base)]).then(function(got){
    if(!view){view=buildHere(still,box,symbol);var v=view;
      v.close.addEventListener("click",function(){hide(v)});
      var esc=function(e){if(e.key==="Escape"){e.preventDefault();hide(v)}};
      v.live.addEventListener("keydown",esc);v.controls.addEventListener("keydown",esc)}
    show(view);
    return draw(got[0],view,got[1],base)}).then(function(){
    busy(false);msg.textContent="";if(view&&!view.live.hidden)view.close.focus()}).catch(function(){
    busy(false);
    if(view){view.live.remove();view.controls.remove();view=null}
    still.hidden=false;box.hidden=false;msg.textContent=W.error;button.focus()})};
})();
