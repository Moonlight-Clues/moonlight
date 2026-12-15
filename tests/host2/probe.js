/**
 * Ticket HOST2. One MCP Apps host screenshot per fixture: 390px panel centred on a 600px light canvas, 2x PNG.
 * plan.json: {panels: {claim: path, ...}, runs: [{panel, result, out}], nodeModules: path}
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
const HOST=`<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:${BG}}
body{width:${CANVAS}px;min-height:0;display:flex;justify-content:center;align-items:flex-start}
iframe{display:block;border:0;width:${PANEL}px;flex:none}
</style></head><body><iframe id="f" src="/panel.html"></iframe>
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
(async()=>{
  if(plan.nodeModules)module.paths.unshift(path.join(plan.nodeModules,"node_modules"));
  const browser=await chromium.launch();
  for(const run of plan.runs){
    const ctx=await browser.newContext({viewport:{width:CANVAS,height:900},deviceScaleFactor:SCALE,colorScheme:"light"});
    const page=await ctx.newPage();
    await page.route("**/*",(r)=>{const u=r.request().url();
      if(u.startsWith("http://app.test/panel.html"))return r.fulfill({contentType:"text/html",body:panels[run.panel]});
      if(u.startsWith("http://app.test/"))return r.fulfill({contentType:"text/html",body:HOST});
      return r.abort()});
    await page.goto("http://app.test/host.html#"+encodeURIComponent(JSON.stringify(run)));
    const frame=page.frames().find((fr)=>fr.url().endsWith("/panel.html"));
    await frame.waitForSelector("#mf-body:not([hidden])",{timeout:15000});
    await page.waitForTimeout(300);
    const height=Math.ceil(await frame.evaluate(()=>document.getElementById("mf").getBoundingClientRect().height))+2;
    await page.setViewportSize({width:CANVAS,height:Math.max(120,height)});
    await page.screenshot({path:run.out,type:"png"});
    await ctx.close()}
  await browser.close();
})().catch((e)=>{console.error(e&&e.stack||e);process.exit(1)});