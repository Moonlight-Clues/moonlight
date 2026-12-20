/* Ticket INV1. The /investors gate's own script, served by Moonlight at /investors-gate/view-<hash>.js. No outside
   requests: the 3D library and the backbone come from Moonlight; only the film, on a tap, plays from Moonlight's
   public bucket.
   1. The hero: the still drawing shows first. After the page has loaded and the browser is idle, 3Dmol.js loads and
      draws the same backbone live (ERBB2, its active site at amino acid 845 in gold), turning slowly, and crossfades
      in. Dragging turns it and stops the turn (on a phone it only turns by itself, so the page still scrolls). It
      stops turning while off screen. With reduced motion asked for, or on any failure, the still stays.
   2. The door: the hero takes the screen above the door, measured here. Focusing the password field brings the
      door into view above the keyboard.
   3. The film: a tap swaps the still for the video, 720p below 760px wide and 1080p above. Pause and Close sit
      under it; Close or Escape puts the still back. */
(function(){
"use strict";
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

function pad(s,n,left){s=String(s);while(s.length<n)s=left?" "+s:s+" ";return s}
function pdb(data){
  var cut=data.indexOf(":"),res=+data.slice(0,cut),d=data.slice(cut+1).split(","),x=0,y=0,z=0,lines=[];
  for(var i=0;i+2<d.length;i+=3){x+=+d[i];y+=+d[i+1];z+=+d[i+2];
    lines.push("ATOM  "+pad(lines.length+1,5,true)+"  CA  ALA A"+pad(res,4,true)+"    "+pad((x/10).toFixed(3),8,true)+
      pad((y/10).toFixed(3),8,true)+pad((z/10).toFixed(3),8,true)+"  1.00  0.00           C");res++}
  return lines.join("\n")+"\nEND\n"}
function live(){
  var hero=doc.getElementById("inv-hero"),stage=doc.getElementById("inv-live");
  if(!hero||!stage||!hero.getAttribute("data-xyz"))return;
  if(window.matchMedia("(prefers-reduced-motion: reduce)").matches)return;
  var s=doc.createElement("script");s.src=hero.getAttribute("data-lib");s.async=true;
  s.onload=function(){try{
    var M=window.$3Dmol;if(!M)return;
    var touch=window.matchMedia("(pointer: coarse)").matches;
    var v=M.createViewer(stage,{backgroundColor:hero.getAttribute("data-bg"),antialias:true,nomouse:touch});
    var m=v.addModel(pdb(hero.getAttribute("data-xyz")),"pdb");
    var site=+hero.getAttribute("data-site");
    m.setStyle({},{cartoon:{style:"trace",color:"#5B79B8",thickness:0.6}});
    m.setStyle({resi:site},{cartoon:{style:"trace",color:"#5B79B8",thickness:0.6},sphere:{color:hero.getAttribute("data-gold"),radius:2.2}});
    v.zoomTo();v.render();
    var turning=true,seen=true,held=false;
    function spin(){v.spin(turning&&seen&&!held?"y":false,0.35)}
    spin();
    stage.addEventListener("pointerdown",function(){held=true;spin()});
    if("IntersectionObserver" in window)new IntersectionObserver(function(es){seen=es[0].isIntersecting;spin()}).observe(hero);
    requestAnimationFrame(function(){hero.classList.add("handed")});
  }catch(e){}};
  doc.head.appendChild(s)}
function idle(){if(window.requestIdleCallback)requestIdleCallback(live,{timeout:2500});else setTimeout(live,600)}
if(doc.readyState==="complete")idle();else window.addEventListener("load",idle);
})();
