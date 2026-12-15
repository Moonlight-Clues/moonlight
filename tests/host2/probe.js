/**
 * Ticket HOST2. MCP Apps panel at full natural height, 390px wide, padded on a 600px light canvas, 2x PNG.
 */
const {chromium}=require("playwright");
const fs=require("fs");
const path=require("path");
const plan=JSON.parse(fs.readFileSync(process.argv[2],"utf8"));
const panels={};
for(const [k,v] of Object.entries(plan.panels))panels[k]=fs.readFileSync(v,"utf8");
const BG=plan.background||"#FAF9F5";
const CANVAS=plan.canvas||600;
const PANEL=plan.panelWidth||390;
const SCALE=plan.scale||2;
const PAD=plan.padding!=null?plan.padding:32;
const HOST=`<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:${BG}}
#shot{width:${CANVAS}px;padding:${PAD}px;box-sizing:border-box;background:${BG}}
#clip{width:${PANEL}px;overflow:hidden}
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
    await page.evaluate((h)=>{const f=document.getElementById("f"),c=document.getElementById("clip");
      f.style.height=h+"px";c.style.height=h+"px";}, panelH);
    const box=await page.locator("#shot").boundingBox();
    const totalH=Math.ceil(box.height);
    await page.setViewportSize({width:CANVAS,height:totalH});
    await page.waitForTimeout(80);
    await page.locator("#shot").screenshot({path:run.out,type:"png"});
    await ctx.close()}
  await browser.close();
})().catch((e)=>{console.error(e&&e.stack||e);process.exit(1)});