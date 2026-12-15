/**
 * Ticket HOST2. MCP Apps panel at full natural height, 390px wide, centred on a 600×500 CSS canvas, 2x PNG (1200×1000).
 */
const {chromium}=require("playwright");
const fs=require("fs");
const path=require("path");
const zlib=require("zlib");
const plan=JSON.parse(fs.readFileSync(process.argv[2],"utf8"));
const panels={};
for(const [k,v] of Object.entries(plan.panels))panels[k]=fs.readFileSync(v,"utf8");
const BG=plan.background||"#FAF9F5";
const CANVAS=plan.canvas||600;
const CANVAS_H=plan.canvasHeight||500;
const PANEL=plan.panelWidth||390;
const SCALE=plan.scale||2;
const HOST=`<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{margin:0;width:${CANVAS}px;height:${CANVAS_H}px;background:${BG}}
#shot{position:relative;width:${CANVAS}px;height:${CANVAS_H}px;box-sizing:border-box;background:${BG}}
#clip{position:absolute;left:${(CANVAS-PANEL)/2}px;width:${PANEL}px;overflow:hidden}
iframe{display:block;border:0;width:${PANEL}px;height:2000px}
</style></head><body><div id="shot"><div id="clip"><iframe id="f" scrolling="no" src="/panel.html"></iframe></div></div>
<script>
const run=JSON.parse(decodeURIComponent(location.hash.slice(1)));
const f=document.getElementById("f");
const send=(m)=>f.contentWindow.postMessage(Object.assign({jsonrpc:"2.0"},m),"*");
addEventListener("message",(e)=>{const m=e.data;if(!m||m.jsonrpc!=="2.0"||e.source!==f.contentWindow)return;
  if(m.method==="ui/initialize")send({id:m.id,result:{protocolVersion:"2026-01-26",hostInfo:{name:"host2",version:"1"},
    hostCapabilities:{openLinks:{}},hostContext:{theme:"light"}}});
  else if(m.method==="ui/notifications/initialized")send({method:"ui/notifications/tool-result",params:run.result});
  else if(m.method==="ui/open-link")send({id:m.id,result:{}});
  else if(m.id!==undefined)send({id:m.id,result:{}})});
</script></body></html>`;

function decodePng(buf){
  let pos=8,w,h,color,idat=Buffer.alloc(0);
  while(pos<buf.length){
    const n=buf.readUInt32BE(pos),typ=buf.slice(pos+4,pos+8).toString(),chunk=buf.slice(pos+8,pos+8+n);
    if(typ==="IHDR"){w=chunk.readUInt32BE(0);h=chunk.readUInt32BE(4);color=chunk[9]}
    else if(typ==="IDAT")idat=Buffer.concat([idat,chunk]);
    else if(typ==="IEND")break;
    pos+=12+n}
  const raw=zlib.inflateSync(idat),bpp={2:3,6:4}[color],stride=w*bpp,rows=[];
  let i=0,prev=Buffer.alloc(stride);
  const paeth=(a,b,c)=>{const p=a+b-c,pa=Math.abs(p-a),pb=Math.abs(p-b),pc=Math.abs(p-c);
    return pa<=pb&&pa<=pc?a:pb<=pc?b:c};
  for(let y=0;y<h;y++){
    const f=raw[i++];const row=Buffer.from(raw.slice(i,i+stride));i+=stride;
    for(let x=0;x<stride;x++){
      const a=x>=bpp?row[x-bpp]:0,b=prev[x],c=x>=bpp?prev[x-bpp]:0;
      if(f===1)row[x]=(row[x]+a)&255;else if(f===2)row[x]=(row[x]+b)&255;
      else if(f===3)row[x]=(row[x]+((a+b)>>1))&255;else if(f===4)row[x]=(row[x]+paeth(a,b,c))&255}
    prev=row;rows.push(row)}
  return {w:w,h:h,bpp:bpp,rows:rows}}

function encodeRgb(w,h,rows){
  const sig=Buffer.from([137,80,78,71,13,10,26,10]);
  const chunk=(type,data)=>{const t=Buffer.from(type),len=Buffer.alloc(4);len.writeUInt32BE(data.length);
    const body=Buffer.concat([t,data]),crc=Buffer.alloc(4);crc.writeUInt32BE(zlib.crc32(body)>>>0);
    return Buffer.concat([len,body,crc])};
  const ihdr=Buffer.alloc(13);ihdr.writeUInt32BE(w,0);ihdr.writeUInt32BE(h,4);ihdr[8]=8;ihdr[9]=2;
  const raw=Buffer.alloc(h*(w*3+1));
  for(let y=0;y<h;y++){raw[y*(w*3+1)]=0;rows[y].copy(raw,y*(w*3+1)+1)}
  return Buffer.concat([sig,chunk("IHDR",ihdr),chunk("IDAT",zlib.deflateSync(raw)),chunk("IEND",Buffer.alloc(0))])}

function centre(panelBuf){
  const src=decodePng(panelBuf),W=CANVAS*SCALE,H=CANVAS_H*SCALE;
  const left=(W-src.w)/2,top=(H-src.h)/2;
  if(!Number.isInteger(left)||!Number.isInteger(top)||left<1||top<1)
    throw new Error("panel "+src.w+"x"+src.h+" does not fit centred in "+W+"x"+H+" with padding on every side");
  const rows=[];
  for(let y=0;y<H;y++){
    const row=Buffer.alloc(W*3,0);
    for(let x=0;x<W;x++){row[x*3]=0xFA;row[x*3+1]=0xF9;row[x*3+2]=0xF5}
    const sy=y-top;
    if(sy>=0&&sy<src.h){const s=src.rows[sy];
      for(let x=0;x<src.w;x++){const si=x*src.bpp,di=(left+x)*3;
        if(src.bpp===4&&s[si+3]===0)continue;
        row[di]=s[si];row[di+1]=s[si+1];row[di+2]=s[si+2]}}
    rows.push(row)}
  return {png:encodeRgb(W,H,rows),panel:src.w+"x"+src.h,pad:[left,top]}}

async function mfHeight(frame){
  return frame.evaluate(()=>Math.ceil(document.getElementById("mf").getBoundingClientRect().height));
}

async function panelHeight(frame, page){
  let prev=-1,same=0;
  for(let i=0;i<60;i++){
    try{await frame.evaluate(()=>document.fonts&&document.fonts.ready);}catch(e){}
    const h=await mfHeight(frame);
    if(h===prev){same++;if(same>=4)return h;}
    else{prev=h;same=0;}
    await page.waitForTimeout(120);
  }
  return prev;
}

(async()=>{
  if(plan.nodeModules)module.paths.unshift(path.join(plan.nodeModules,"node_modules"));
  const browser=await chromium.launch();
  for(const run of plan.runs){
    const ctx=await browser.newContext({viewport:{width:CANVAS,height:2400},deviceScaleFactor:SCALE,colorScheme:"light"});
    const page=await ctx.newPage();
    await page.route("**/*",(r)=>{const u=r.request().url();
      if(u.startsWith("http://app.test/panel.html"))return r.fulfill({contentType:"text/html",body:panels[run.panel]});
      if(u.startsWith("http://app.test/"))return r.fulfill({contentType:"text/html",body:HOST});
      return r.abort()});
    await page.goto("http://app.test/host.html#"+encodeURIComponent(JSON.stringify(run)));
    const frame=page.frames().find((fr)=>fr.url().endsWith("/panel.html"));
    await frame.waitForSelector("#mf-body:not([hidden])",{timeout:20000});
    await frame.waitForSelector("#mf-foot:not([hidden])",{timeout:5000}).catch(()=>{});
    await frame.waitForSelector("#md-pic svg, #pp-still svg",{state:"visible",timeout:8000}).catch(()=>{});
    let panelH=await panelHeight(frame,page);
    await page.evaluate((h)=>{const f=document.getElementById("f"),c=document.getElementById("clip");
      f.style.height=h+"px";c.style.height=h+"px";}, panelH);
    await page.waitForTimeout(250);
    panelH=await mfHeight(frame);
    if(panelH>CANVAS_H){
      console.error(run.panel+": panel is "+panelH+" CSS px tall and does not fit in the "+CANVAS_H+" CSS px canvas");
      process.exit(1)}
    await page.evaluate((h)=>{const f=document.getElementById("f"),c=document.getElementById("clip");
      f.style.height=h+"px";c.style.height=h+"px";c.style.top="0px";}, panelH);
    await page.setViewportSize({width:CANVAS,height:Math.max(CANVAS_H,panelH+8)});
    await page.waitForTimeout(80);
    const shot=await page.locator("#clip").screenshot({type:"png"});
    const placed=centre(shot);
    fs.writeFileSync(run.out,placed.png);
    console.error(run.panel+": panel "+panelH+" CSS px, shot "+placed.panel+", pad "+placed.pad.join(","));
    await ctx.close()}
  await browser.close();
})().catch((e)=>{console.error(e&&e.stack||e);process.exit(1)});