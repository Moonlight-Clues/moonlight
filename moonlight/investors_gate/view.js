/* Tickets INV1 and INV2. The /investors gate's own script, served by Moonlight at /investors-gate/view-<hash>.js, made by
   investors.view_js(): the part marked SHARED below is replaced by the protein page's own 3D code from
   shape3d/view.js (loading 3Dmol.js from Moonlight and AlphaFold DB's .cif, reading the file's helices, drawing the
   ribbons, fit(), and the gold view of "Show on the shape"), as it is. Nothing loads from outside until the page is
   ready: only then the visitor's browser asks AlphaFold DB for ERBB2's model.
   1. The hero: the approved still paints first (it is in the page itself). After the page has loaded and the browser
      is idle, the protein page's code draws ERBB2 with its active site at amino acid 845 in gold (paint, as "Show on
      the shape"); then (INV2) the gate sets the still's own colours (night ground, slate ribbons, gold spheres) and
      zooms the gold to the still's size. It turns slowly, and crossfades in two frames after it has drawn. Dragging
      turns it and stops the turn (on a phone it only turns by itself, so the page still scrolls). It stops turning
      while off screen. With reduced motion asked for, or on any failure (the model, the library, WebGL, a lost
      context, even after the hand-over), the still stays, or comes straight back with no fade, with nothing on it that suggests movement.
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
  var v={dialog:box,stage:stage,viewer:null},over=false;
  // Any failure, before or after the hand-over: the still comes back and stays, and the live view is taken away.
  function fail(){over=true;if(v.viewer)try{v.viewer.spin(false)}catch(e){}
    hero.classList.add("failed");hero.classList.remove("handed");box.textContent=""}
  // INV2: the gold's size on screen in the still (its size in the still's own pixels, times the still's scale), as a
  // share of the stage's smaller side, so the live view's gold matches the still's.
  function share(){
    var img=hero.querySelector(".still img"),r=box.getBoundingClientRect(),g=0;
    if(!img||!img.naturalWidth||!r.width||!r.height)return 1/3;
    (hero.getAttribute("data-gold")||"").split(",").forEach(function(p){var kv=p.split(":");if(+kv[0]===img.naturalWidth)g=+kv[1]});
    return g?g*Math.max(r.width/img.naturalWidth,r.height/img.naturalHeight)/Math.min(r.width,r.height):1/3}
  // INV2: turn the protein so its active site faces the reader, as in the still: the site's direction from the middle
  // of the fold round it (every atom within 20 A) is brought to point out of the screen.
  function face(viewer){
    var atoms=viewer.getModel().selectedAtoms({}),c=[0,0,0],m=[0,0,0],n=0,k=0,i,a,d,len,q,view;
    for(i=0;i<atoms.length;i++){a=atoms[i];if(a.resi===site){c[0]+=a.x;c[1]+=a.y;c[2]+=a.z;n++}}
    if(!n)return;c=[c[0]/n,c[1]/n,c[2]/n];
    for(i=0;i<atoms.length;i++){a=atoms[i];d=[a.x-c[0],a.y-c[1],a.z-c[2]];
      if(d[0]*d[0]+d[1]*d[1]+d[2]*d[2]<400){m[0]+=a.x;m[1]+=a.y;m[2]+=a.z;k++}}
    if(!k)return;d=[c[0]-m[0]/k,c[1]-m[1]/k,c[2]-m[2]/k];len=Math.sqrt(d[0]*d[0]+d[1]*d[1]+d[2]*d[2]);
    if(len<1e-6)return;d=[d[0]/len,d[1]/len,d[2]/len];
    // The turn that takes d to (0,0,1): about d x z, as a quaternion (x, y, z, w).
    q=1+d[2]<1e-6?[1,0,0,0]:[d[1],-d[0],0,1+d[2]];len=Math.sqrt(q[0]*q[0]+q[1]*q[1]+q[2]*q[2]+q[3]*q[3]);
    view=viewer.getView();if(!view||view.length<8)return;
    view[4]=q[0]/len;view[5]=q[1]/len;view[6]=q[2]/len;view[7]=q[3]/len;viewer.setView(view)}
  function frames(n){return new Promise(function(ok){(function next(k){if(!k)return ok();requestAnimationFrame(function(){next(k-1)})})(n)})}
  Promise.all([loadLib(),model(base)]).then(function(got){return draw(got[0],v,got[1],base)}).then(function(){
    paint(v,{from:site,to:site,caption:hero.getAttribute("data-alt")});
    // Only a drawing with the active site in gold takes the still's place.
    if(stage.getAttribute("data-gold")!==String(site))throw new Error("no gold");
    // INV2: the gate's own colours, as the approved still: night ground, slate ribbons, gold spheres, all solid.
    var viewer=v.viewer;
    viewer.setBackgroundColor(hero.getAttribute("data-ground"),1);
    viewer.setStyle({},{cartoon:{color:hero.getAttribute("data-ribbon")}});
    viewer.addStyle({resi:[site]},{sphere:{color:hero.getAttribute("data-sphere")}});
    if(viewer.getView&&viewer.setView)face(viewer);
    fit(v,{resi:[site]},share());
    // Nothing nearer the reader than 8 A in front of the site is drawn, so no ribbon ever covers the gold, as turning.
    if(viewer.getSlab&&viewer.setSlab){var slab=viewer.getSlab();viewer.setSlab(Math.max(slab.near,-8),slab.far);viewer.render()}
    // The drawing must have a size, and its WebGL context must be alive. 3Dmol.js draws into its own (offscreen)
    // context and copies the picture to the page's canvas, so the context is the renderer's, not the canvas's.
    var canvas=stage.querySelector("canvas"),r=viewer.renderer,gl=null;
    if(!canvas||!canvas.width||!canvas.height)throw new Error("no canvas");
    try{gl=r&&r.getContext?r.getContext():null}catch(e){}
    function lost(){try{return !!(r&&r.isLost&&r.isLost())||!!(gl&&gl.isContextLost&&gl.isContextLost())}catch(e){return true}}
    if(lost())throw new Error("context lost");
    if(gl&&gl.canvas&&gl.canvas.addEventListener)gl.canvas.addEventListener("webglcontextlost",fail);
    canvas.addEventListener("webglcontextlost",fail);
    // A context lost later (a GPU reset, a tab sent to the background) raises no error in 3Dmol.js: look once a second.
    var watch=setInterval(function(){if(over){clearInterval(watch);return}if(lost()){clearInterval(watch);fail()}},1000);
    if("ResizeObserver" in window)new ResizeObserver(function(){if(!over&&v.viewer){v.viewer.resize();v.viewer.render()}}).observe(stage);
    var turning=true,seen=true;
    function spin(){v.viewer.spin(turning&&seen?"y":false,0.35)}
    spin();
    stage.addEventListener("pointerdown",function(){turning=false;spin()});
    if("IntersectionObserver" in window)new IntersectionObserver(function(es){seen=es[0].isIntersecting;spin()}).observe(hero);
    // The still stays until the live view has drawn: two frames after the drawing, then the crossfade.
    return frames(2).then(function(){if(!over)hero.classList.add("handed")})}).catch(fail)}
function idle(){if(window.requestIdleCallback)requestIdleCallback(live,{timeout:2500});else setTimeout(live,600)}
if(doc.readyState==="complete")idle();else window.addEventListener("load",idle);
})();
