/* Tickets INV1, INV2 and INV4. The /investors gate's own script, served by Moonlight at /investors-gate/view-<hash>.js, made by
   investors.view_js(): the part marked SHARED below is replaced by the protein page's own 3D code from
   shape3d/view.js (loading 3Dmol.js from Moonlight and AlphaFold DB's .cif, reading the file's helices, drawing the
   ribbons, fit(), and the gold view of "Show on the shape"), as it is. Nothing loads from outside until the page is
   ready: only then the visitor's browser asks AlphaFold DB for ERBB2's model.
   1. The hero: the approved still paints first (it is in the page itself). INV4: as soon as the still has painted (not
      after the page's load event and an idle moment), the visitor's browser asks AlphaFold DB for ERBB2's model (the
      connection to it opened as the script ran), and the protein page's code draws ERBB2 with its active site at amino
      acid 845 in gold (paint, as "Show on the shape"); then (INV2) the gate sets the still's own colours (night ground,
      slate ribbons, gold spheres) and zooms the gold to the still's size. INV4: all of that is set up without drawing,
      and drawn once; a few frames are then timed behind the still, and a device that cannot turn it smoothly keeps the
      still. Otherwise it crossfades in two frames after it has drawn, then eases out over 1.5 s until the gold is two
      thirds of the still's size, still centred. It turns slowly by itself. A drag turns it (on a phone, a sideways one;
      an up-and-down swipe scrolls the page); the self-turn starts again 3 s after the person lets go. A wheel scrolls
      the page; nothing zooms it. Nothing is drawn while the page scrolls or the hero is off screen. With reduced motion
      asked for, or on any failure (the model, the library, WebGL, a lost context, a device falling behind, even after
      the hand-over), the still stays, or comes straight back with no fade, with nothing on it that suggests movement.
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

// INV4: how the live view is drawn, and how it moves.
var CAP_PHONE=1.5,CAP_OTHER=2,QUALITY=__QUALITY__,OUT=2/3,EASE=1500,FADE=800,TURN=14,REST=3000,SLOW=45,TRY=8;
function phone(){return window.matchMedia("(pointer: coarse), (max-width: 899px)").matches}
// INV4: the connection to AlphaFold DB opens as soon as the script runs (never under Reduce Motion: then nothing is
// asked of any other host). The fetch uses no credentials, so the preconnect is the anonymous one.
function preconnect(){
  var hero=doc.getElementById("inv-hero");if(!hero||!hero.getAttribute("data-model"))return;
  if(window.matchMedia("(prefers-reduced-motion: reduce)").matches)return;
  // The host is the one in the gate's data-model: the script names no address of its own.
  var at;try{at=new URL(hero.getAttribute("data-model")).origin}catch(e){return}
  var l=doc.createElement("link");l.rel="preconnect";l.href=at;l.crossOrigin="anonymous";
  doc.head.appendChild(l)}
preconnect();
// INV4: 3Dmol.js as the gate wants it: its own mouse, wheel and touch handling off (the gate turns the protein itself,
// and a wheel or a swipe scrolls the page), a lighter ribbon, the drawing's pixel ratio capped (on a phone 1.5, else
// 2), and nothing drawn while the view is set up: the ribbons are built once and drawn once, at the end.
function lighter($3D,quiet){return{createViewer:function(el,cfg){
  // On a computer the drawing stays as before: 3Dmol.js's antialiasing draws it at twice the pixels or more (here at
  // most twice). On a phone, at the screen's own pixel ratio, at most CAP_PHONE.
  var o={},k,small=phone();for(k in cfg)o[k]=cfg[k];o.nomouse=true;o.cartoonQuality=QUALITY;if(small)o.upscale=false;
  var viewer=$3D.createViewer(el,o);if(!viewer)return viewer;
  var cap=small?CAP_PHONE:CAP_OTHER,r=viewer.renderer,size=r&&r.setSize,draw=r&&r.render,render=viewer.render;
  if(size)r.setSize=function(w,h){size.call(this,w,h);var p=Math.min(this.devicePixelRatio||1,cap);
    if(p===this.devicePixelRatio||!this._canvas)return;
    this.devicePixelRatio=p;this._canvas.width=Math.round(w*p);this._canvas.height=Math.round(h*p);
    this._viewportWidth=this._canvas.width;this._viewportHeight=this._canvas.height;
    if(!this.isLost())this._gl.viewport(0,0,this._gl.drawingBufferWidth,this._gl.drawingBufferHeight);
    if(this.initFrameBuffer)this.initFrameBuffer()};
  // While quiet, a draw only updates the positions the fit reads (as 3Dmol.js's own render does first), and the view's
  // render builds nothing: styles are kept on the atoms and built when the gate draws.
  if(draw)r.render=function(scene,camera){if(!quiet.on)return draw.apply(this,arguments);
    if(scene&&scene.updateMatrixWorld)scene.updateMatrixWorld();
    if(camera&&camera.updateMatrixWorld&&camera.parent===undefined)camera.updateMatrixWorld();
    if(camera&&camera.matrixWorldInverse)camera.matrixWorldInverse.getInverse(camera.matrixWorld)};
  viewer.render=function(){if(quiet.on){if(viewer.show)viewer.show();return viewer}return render.apply(viewer,arguments)};
  if(viewer.resize)viewer.resize();
  return viewer}}}
// Quaternions as [x, y, z, w].
function qmul(a,b){return[a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],
  a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]]}
function qturn(axis,deg){var h=Math.PI*deg/360,s=Math.sin(h);return[axis[0]*s,axis[1]*s,axis[2]*s,Math.cos(h)]}
function live(){
  var hero=doc.getElementById("inv-hero"),box=doc.getElementById("inv-live");
  if(!hero||!box||!hero.getAttribute("data-model"))return;
  if(window.matchMedia("(prefers-reduced-motion: reduce)").matches)return;
  var site=+hero.getAttribute("data-site"),base=hero.getAttribute("data-model"),stage=make("div","s3d-stage");
  box.appendChild(stage);box.open=true;
  var v={dialog:box,stage:stage,viewer:null},over=false,quiet={on:true},raf=0;
  // Any failure, before or after the hand-over: the still comes back and stays, and the live view is taken away.
  function fail(){over=true;if(raf)cancelAnimationFrame(raf);raf=0;
    hero.classList.add("failed");hero.classList.remove("handed");box.textContent="";v.viewer=null}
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
  // INV4: a few drawings while the still is still shown, timed frame to frame. A device that cannot draw the turn at
  // about 22 frames a second or better keeps the still.
  function smooth(){return new Promise(function(ok){var times=[],last=0;
    (function next(t){if(over)return ok(false);if(last)times.push(t-last);last=t;
      if(times.length>=TRY){times.sort(function(a,b){return a-b});ok(times[times.length>>1]<=SLOW);return}
      v.viewer.rotate(0.35,"y");requestAnimationFrame(next)})(0)})}
  // INV4: after the hand-over, one loop draws at most once a frame, and only when something moved. The view eases
  // out to OUT of the still's size (the gold stays centred: 3Dmol.js zooms about the middle of the site), starting as
  // the crossfade ends; it turns by itself (TURN degrees a second, about the protein's own up, as before); a drag turns
  // it, and the self-turn starts again REST ms after the person lets go. Nothing is drawn while the hero is off screen
  // or the page is scrolling. A phone takes a sideways drag; an up-and-down swipe stays the page's (touch-action).
  // No pinch or wheel zoom: the gate listens to neither.
  function move(viewer){
    var CZ=viewer.CAMERA_Z||150,began=0,size=1,seen=true,scrolling=0,held=null,rest=0,
        drawn=0,turn=[0,0],slow=[];
    function wake(){if(!over&&!raf&&seen&&!scrolling&&!doc.hidden)raf=requestAnimationFrame(tick)}
    function tick(t){
      raf=0;if(over||!v.viewer)return;
      if(!seen||scrolling||doc.hidden){drawn=0;return}
      // Every time here is the frame's own time, so the turn and the ease follow the frames the device draws.
      if(!began)began=t+FADE;if(rest<0)rest=t+REST;
      var view=viewer.getView(),q=view.slice(4,8),changed=false,p,want;
      if(size!==OUT&&t>=began){p=Math.min(1,(t-began)/EASE);p=p<.5?4*p*p*p:1-Math.pow(-2*p+2,3)/2;
        want=p>=1?OUT:1+(OUT-1)*p;view[3]=CZ-(CZ-view[3])*size/want;size=want;changed=true}
      if(turn[0]||turn[1]){
        // A drag turns the protein about the screen's own axes, as 3Dmol.js's own drag did.
        if(turn[0])q=qmul(qturn([0,1,0],turn[0]),q);if(turn[1])q=qmul(qturn([1,0,0],turn[1]),q);turn=[0,0];changed=true}
      // The self-turn needs no more than 30 drawings a second.
      else if(!held&&t>=rest&&(changed||t-drawn>=32)){q=qmul(q,qturn([0,1,0],TURN*(drawn?Math.min(t-drawn,100):16)/1000));changed=true}
      if(changed){view[4]=q[0];view[5]=q[1];view[6]=q[2];view[7]=q[3];viewer.setView(view);
        if(drawn&&!held){slow.push(t-drawn);if(slow.length>=60){slow.sort(function(a,b){return a-b});
          // A device that falls behind once it is turning hands back to the still.
          if(slow[slow.length>>1]>SLOW*1.5){fail();return}slow=[]}}
        drawn=t;stage.setAttribute("data-size",size.toFixed(3))}
      raf=requestAnimationFrame(tick)}
    // The drag: a mouse turns it both ways, a finger sideways only; the browser keeps an up-and-down swipe.
    stage.addEventListener("pointerdown",function(e){
      if(over||!hero.classList.contains("handed")||(e.pointerType==="mouse"&&e.button!==0))return;
      held={id:e.pointerId,x:e.clientX,y:e.clientY,touch:e.pointerType!=="mouse",on:false};
      if(!held.touch){held.on=true;try{stage.setPointerCapture(e.pointerId)}catch(x){}}});
    stage.addEventListener("pointermove",function(e){
      if(!held||e.pointerId!==held.id)return;
      var dx=e.clientX-held.x,dy=e.clientY-held.y;
      if(!held.on){if(Math.abs(dx)<6||Math.abs(dx)<Math.abs(dy))return;held.on=true;
        try{stage.setPointerCapture(e.pointerId)}catch(x){}}
      held.x=e.clientX;held.y=e.clientY;turn[0]+=dx*0.5;if(!held.touch)turn[1]+=dy*0.5;
      stage.setAttribute("data-turned","");wake()});
    function letGo(e){if(!held||e.pointerId!==held.id)return;held=null;rest=-1;wake()}
    stage.addEventListener("pointerup",letGo);stage.addEventListener("pointercancel",letGo);
    stage.addEventListener("lostpointercapture",letGo);
    // A drag that turns the protein is not also a text selection or an image drag.
    stage.addEventListener("dragstart",function(e){e.preventDefault()});
    if("IntersectionObserver" in window)new IntersectionObserver(function(es){seen=es[0].isIntersecting;wake()}).observe(hero);
    window.addEventListener("scroll",function(){if(scrolling)clearTimeout(scrolling);
      scrolling=setTimeout(function(){scrolling=0;wake()},150)},{passive:true});
    doc.addEventListener("visibilitychange",wake);
    wake()}
  Promise.all([loadLib(),model(base)]).then(function(got){return draw(lighter(got[0],quiet),v,got[1],base)}).then(function(){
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
    if(viewer.getSlab&&viewer.setSlab){var slab=viewer.getSlab();viewer.setSlab(Math.max(slab.near,-8),slab.far)}
    // INV4: the ribbons are built and drawn once, now.
    quiet.on=false;viewer.render();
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
    var start=viewer.getView();
    return smooth().then(function(ok){
      if(over)return;if(!ok)throw new Error("too slow");
      // Back to the facing view the still shows, then the hand-over two frames after it is drawn.
      viewer.setView(start);return frames(2)}).then(function(){if(!over){hero.classList.add("handed");move(viewer)}})}).catch(fail)}
// INV4: the live view starts as soon as the still has painted (two frames after the script runs, the still being in the
// page itself), not after the page's load event and an idle moment.
function soon(){requestAnimationFrame(function(){requestAnimationFrame(live)})}
var still=doc.querySelector("#inv-hero .still img");
if(!still||still.complete)soon();else still.addEventListener("load",soon,{once:true});
})();
