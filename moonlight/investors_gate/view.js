/* Ticket INV1. The /investors gate's own script, served by Moonlight at /investors-gate/view-<hash>.js, made by
   investors.view_js(): the part marked SHARED below is replaced by the protein page's own 3D code from
   shape3d/view.js (loading 3Dmol.js from Moonlight and AlphaFold DB's .cif, reading the file's helices, drawing the
   ribbons, fit(), and the gold view of "Show on the shape"), as it is. Nothing loads from outside until the page is
   ready: only then the visitor's browser asks AlphaFold DB for ERBB2's model.
   1. The hero: the approved still paints first. After the page has loaded and the browser is idle, the protein page's
      code draws ERBB2 with its active site at amino acid 845 in gold (paint, as "Show on the shape"), turning slowly,
      and it crossfades in. Dragging turns it and stops the turn (on a phone it only turns by itself, so the page still
      scrolls). It stops turning while off screen. With reduced motion asked for, or on any failure, the still stays.
   2. The door: the hero takes the screen above the door, measured here. Focusing the password field brings the
      door into view above the keyboard.
   3. The film: a tap swaps the still for the video, 720p below 760px wide and 1080p above. Pause and Close sit
      under it; Close or Escape puts the still back. */
(function(){
"use strict";
/*__SHARED__*/
var doc=document,root=doc.documentElement;
function door(){var d=doc.getElementById("door");if(d&&window.matchMedia("(max-width: 899px)").matches)
  root.style.setProperty("--door",Math.round(d.getBoundingClientRect().height)+"px")}
door();window.addEventListener("resize",door);
var pw=doc.getElementById("pw");
if(pw)pw.addEventListener("focus",function(){setTimeout(function(){var d=doc.getElementById("door");
  if(d&&d.scrollIntoView)d.scrollIntoView({block:"end",behavior:"smooth"})},300)});

function film(){
  var box=doc.getElementById("inv-film");if(!box)return;
  var play=box.querySelector(".play"),still=box.querySelector("img"),tpl=doc.getElementById("film-bar"),video=null,bar=null;
  function close(){if(video){video.pause();video.removeAttribute("src");video.load();video.remove();video=null}
    if(bar){bar.remove();bar=null}box.classList.remove("on");still.hidden=false;play.hidden=false;play.focus()}
  play.addEventListener("click",function(){
    var src=window.innerWidth<760?box.getAttribute("data-small"):box.getAttribute("data-large");
    video=doc.createElement("video");video.setAttribute("playsinline","");video.preload="auto";video.src=src;
    video.setAttribute("aria-labelledby","film-title");
    bar=tpl.content.firstElementChild.cloneNode(true);
    var pause=bar.querySelector('[data-act="pause"]'),stop=bar.querySelector('[data-act="close"]'),fill=bar.querySelector(".track i");
    pause.addEventListener("click",function(){if(!video)return;if(video.paused){video.play();pause.setAttribute("aria-pressed","false")}
      else{video.pause();pause.setAttribute("aria-pressed","true")}});
    stop.addEventListener("click",close);
    video.addEventListener("timeupdate",function(){if(video&&video.duration)fill.style.width=(100*video.currentTime/video.duration)+"%"});
    video.addEventListener("ended",function(){pause.setAttribute("aria-pressed","true")});
    still.hidden=true;play.hidden=true;box.classList.add("on");box.appendChild(video);box.appendChild(bar);
    var go=video.play();if(go&&go.catch)go.catch(function(){pause.setAttribute("aria-pressed","true")});
    pause.focus()});
  box.addEventListener("keydown",function(e){if(e.key==="Escape"&&video){e.preventDefault();close()}})}
film();

function live(){
  var hero=doc.getElementById("inv-hero"),box=doc.getElementById("inv-live");
  if(!hero||!box||!hero.getAttribute("data-model"))return;
  if(window.matchMedia("(prefers-reduced-motion: reduce)").matches)return;
  var site=+hero.getAttribute("data-site"),base=hero.getAttribute("data-model"),stage=make("div","s3d-stage");
  box.appendChild(stage);box.open=true;
  var v={dialog:box,stage:stage,viewer:null};
  function fail(){if(v.viewer)try{v.viewer.spin(false)}catch(e){}hero.classList.remove("handed");box.textContent=""}
  Promise.all([loadLib(),model(base)]).then(function(got){return draw(got[0],v,got[1],base)}).then(function(){
    paint(v,{from:site,to:site,caption:hero.getAttribute("data-alt")});
    // Only a drawing with the active site in gold takes the still's place.
    if(stage.getAttribute("data-gold")!==String(site))throw new Error("no gold");
    var turning=true,seen=true;
    function spin(){v.viewer.spin(turning&&seen?"y":false,0.35)}
    spin();
    stage.addEventListener("pointerdown",function(){turning=false;spin()});
    if("IntersectionObserver" in window)new IntersectionObserver(function(es){seen=es[0].isIntersecting;spin()}).observe(hero);
    requestAnimationFrame(function(){hero.classList.add("handed")})}).catch(fail)}
function idle(){if(window.requestIdleCallback)requestIdleCallback(live,{timeout:2500});else setTimeout(live,600)}
if(doc.readyState==="complete")idle();else window.addEventListener("load",idle);
})();
