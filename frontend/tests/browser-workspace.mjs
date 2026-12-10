import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {mkdtemp,readFile,rm} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {createServer} from "vite";

const root="http://127.0.0.1:5173";
process.env.PLANFORGE_UI_PORT=process.argv[2];
const server=await createServer({configFile:"vite.config.ts"});
const profile=await mkdtemp(join(tmpdir(),"planforge-chrome-"));
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
let chrome,ws;
const pending=new Map();let sequence=0;
async function until(fn,label,timeout=20000){
  const end=Date.now()+timeout;
  while(Date.now()<end){try{const result=await fn();if(result)return result;}catch{}await pause(100);}
  throw Error("Browser timeout: "+label);
}
function cdp(method,params={}){
  return new Promise((resolve,reject)=>{
    const id=++sequence;
    const timer=setTimeout(()=>{pending.delete(id);reject(Error("CDP timeout: "+method));},15000);
    pending.set(id,{resolve:res=>{clearTimeout(timer);resolve(res);},reject:err=>{clearTimeout(timer);reject(err);}});
    ws.send(JSON.stringify({id,method,params}));
  });
}
async function evaluate(expression){
  const result=await cdp("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});
  if(result.exceptionDetails)throw Error("Browser evaluation failed: "+expression.slice(0,100));
  return result.result.value;
}
const text=async()=>await evaluate("document.body.innerText");
const contains=async(value)=>until(async()=>String(await text()).includes(value),value);
async function go(path){await cdp("Page.navigate",{url:root+path});await until(async()=>await evaluate("location.href")==root+path,"navigate "+path);}
async function click(label){
  await until(async()=>await evaluate("(()=>{const e=[...document.querySelectorAll('button,a')].find(x=>x.textContent.trim()==="+JSON.stringify(label)+"&&!x.disabled&&x.getClientRects().length);if(!e)return false;e.click();return true;})()"),"click "+label);
}
async function fill(label,value){
  await until(async()=>await evaluate("(()=>{const l=[...document.querySelectorAll('label')].find(x=>x.textContent.trim().startsWith("+JSON.stringify(label)+"));const e=l?.querySelector('input,textarea,select');if(!e||e.disabled)return false;const p=e instanceof HTMLTextAreaElement?HTMLTextAreaElement.prototype:e instanceof HTMLSelectElement?HTMLSelectElement.prototype:HTMLInputElement.prototype;Object.getOwnPropertyDescriptor(p,'value').set.call(e,"+JSON.stringify(value)+");e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));return true;})()"),"fill "+label);
}
async function twice(label){
  await until(async()=>await evaluate("(()=>{const e=[...document.querySelectorAll('button')].find(x=>x.textContent.trim()==="+JSON.stringify(label)+"&&!x.disabled&&x.getClientRects().length);if(!e)return false;e.click();e.click();return true;})()"),"double click "+label);
}
async function inspectAdmitted(expectedProject){
  await contains("Request admitted. Run ");
  await click("Open execution");await contains("Recorded state:");
  const path=await evaluate("location.pathname");
  assert.match(path,expectedProject?new RegExp("^/projects/"+expectedProject+"/runs/[a-z0-9_-]+/execution$"):/^\/runs\/[a-z0-9_-]+\/execution$/);
  await until(async()=>{if((await text()).includes("Recorded state: incomplete"))return true;await evaluate("[...document.querySelectorAll('button')].find(x=>x.textContent==='Refresh recorded state')?.click()");return false;},"terminal incomplete");
  await click("Dismiss");
  await cdp("Page.reload");await contains("Recorded state: incomplete");
  assert.equal(await evaluate("location.pathname"),path);
  return path;
}
try{
  await server.listen();
  chrome=spawn(process.env.CHROME_BIN||"google-chrome",["--headless=new","--no-sandbox","--disable-dev-shm-usage","--disable-background-networking","--no-first-run","--no-default-browser-check","--remote-debugging-port=0","--user-data-dir="+profile,"--window-size=1440,900","about:blank"],{stdio:"ignore"});
  chrome.on("error",()=>{});
  const port=await until(async()=>Number((await readFile(join(profile,"DevToolsActivePort"),"utf8")).split("\n")[0]),"Chrome launch");
  const targets=await (await fetch("http://127.0.0.1:"+port+"/json/list")).json();
  const target=targets.find(t=>t.type==="page");assert.ok(target?.webSocketDebuggerUrl);
  ws=new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve,reject)=>{ws.addEventListener("open",resolve,{once:true});ws.addEventListener("error",reject,{once:true});});
  ws.addEventListener("message",e=>{const m=JSON.parse(e.data);if(m.id&&pending.has(m.id)){const p=pending.get(m.id);pending.delete(m.id);m.error?p.reject(Error(m.error.message)):p.resolve(m.result);}});
  await cdp("Page.enable");await cdp("Runtime.enable");
  await go("/");await contains("Your projects");await contains("Synthetic project");
  // Actual server keyset pages, seeded by Python after transport test.
  await contains("Seed project 00");
  await evaluate("[...document.querySelectorAll('nav')].find(x=>x.getAttribute('aria-label')==='Projects pagination').querySelectorAll('button')[1].click()");
  await contains("Seed project 10");
  await evaluate("[...document.querySelectorAll('nav')].find(x=>x.getAttribute('aria-label')==='Projects pagination').querySelectorAll('button')[0].click()");
  await contains("Seed project 00");
  await click("Create project");await contains("Create a saved project");await fill("Project ID","browser-project");await fill("Project name","Browser project");
  await twice("Create saved project");await contains("Project operation: committed.");await click("Open project");await contains("Selected project · browser-project");await contains("No accepted planning run");await click("Dismiss");
  await click("Open saved roadmap");await contains("Browser project · revision 0");assert.equal(await evaluate("location.pathname"),"/projects/browser-project/revisions/0/roadmap");
  await click("Continue latest revision");await contains("Browser project · current revision 0");
  assert.equal(await evaluate("([...document.querySelectorAll('label')].find(x=>x.textContent.includes('Clarification')).querySelector('input')).disabled"),true);
  assert.equal(await evaluate("([...document.querySelectorAll('label')].find(x=>x.textContent.includes('Independent review')).querySelector('input')).checked"),false);
  await fill("Goal, mandatory features and constraints","Synthetic browser continuation");await fill("Available effort (hours)","10");
  await twice("Generate plan");const projectRun=await inspectAdmitted("browser-project");
  await go("/planning/new?context=standalone");await contains("Standalone plan · not linked");
  assert.equal(await evaluate("document.querySelector('textarea').value"),"");
  await fill("Goal, mandatory features and constraints","Synthetic browser standalone");await fill("Available effort (hours)","10");
  await twice("Generate plan");const standaloneRun=await inspectAdmitted(null);
  // Real retained evidence and exact navigation: every tab consumes the same verified run.
  await go(standaloneRun+"/overview");await contains("Recorded state: incomplete");await contains("Retained settled record");await contains("Agent collaboration map");
  await click("Event stream");await contains("matching loaded records");await until(async()=>await evaluate("document.querySelector('ol button')!==null"),"retained events");
  await evaluate("document.querySelector('ol button').click()");await contains("Captured payload (inert)");
  await click("Messages");await contains("Observable message records");
  await click("Tools & knowledge");await contains("Native tool calls");await contains("Knowledge and MCP evidence");
  await click("Changes & review");await contains("Recorded artifacts and exact references");
  await click("Metrics");await contains("Usage coverage");await contains("Charged budgets and settings");
  await click("Export & capture");await contains("Capture information");await until(async()=>await evaluate("[...document.querySelectorAll('button')].some(b=>b.textContent==='Download JSON'&&!b.disabled)"),"terminal export enabled");
  await click("Live");await contains("Live execution observation");await contains("Recorded state: incomplete");
  assert.ok((await text()).includes("Cursor after #"));
  await cdp("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:false});
  assert.ok(await evaluate("document.documentElement.scrollWidth<=window.innerWidth+2"),"execution narrow viewport overflow");
  await cdp("Emulation.clearDeviceMetricsOverride");
  await go("/history?project=browser-project");await contains("Project filter: browser-project");await contains(projectRun.split("/")[4]);
  assert.ok(!(await text()).includes(standaloneRun.split("/")[2]));
  await go("/settings");await contains("Execution limits");await contains("Journal status");assert.ok(!(await text()).includes("csrf_token"));
  await go("/projects/sample"+standaloneRun);await contains("This run does not belong to the requested project context");
  await go("/planning/new?context=project&project=missing");await contains("Data unavailable");
  await go("/");await contains("Workspace overview");await cdp("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:false});
  assert.ok(await evaluate("document.documentElement.scrollWidth<=window.innerWidth+2"),"narrow viewport overflow");
  assert.equal(await evaluate("localStorage.length+sessionStorage.length"),0);
  console.log("Browser Workspace passed: keyset paging, real project creation, exact revision, continuation/standalone admission, duplicate-click protection, refresh/history/settings, mismatch/missing identity, narrow viewport and no persistent browser storage.");
}finally{
  ws?.close();if(chrome){chrome.kill("SIGTERM");await Promise.race([new Promise(r=>chrome.once("exit",r)),pause(3000)]);if(chrome.exitCode===null)chrome.kill("SIGKILL");}
  await server.close();await rm(profile,{recursive:true,force:true,maxRetries:3,retryDelay:100});
}
