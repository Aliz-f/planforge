import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {mkdtemp,readFile,rm,mkdir} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {createServer} from "vite";
import {screenEvidence} from "./screen-evidence.mjs";
const capture=(name,width,height)=>screenEvidence(cdp,evaluate,name,width,height);

const compiled=process.env.PLANFORGE_TEST_COMPILED==="1";
const root=compiled?"http://127.0.0.1:"+process.argv[2]:"http://127.0.0.1:5173";
process.env.PLANFORGE_UI_PORT=process.argv[2];
const server=compiled?null:await createServer({configFile:"vite.config.ts"});
const cspViolations=[];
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
  await until(async()=>await evaluate("(()=>{const e=[...document.querySelectorAll('button,a,summary')].find(x=>x.textContent.trim()==="+JSON.stringify(label)+"&&!x.disabled&&x.getClientRects().length);if(!e)return false;e.click();return true;})()"),"click "+label);
}
async function fill(label,value){
  await until(async()=>await evaluate("(()=>{const l=[...document.querySelectorAll('label')].find(x=>x.textContent.trim().startsWith("+JSON.stringify(label)+"));const e=l?.querySelector('input,textarea,select');if(!e||e.disabled)return false;const p=e instanceof HTMLTextAreaElement?HTMLTextAreaElement.prototype:e instanceof HTMLSelectElement?HTMLSelectElement.prototype:HTMLInputElement.prototype;Object.getOwnPropertyDescriptor(p,'value').set.call(e,"+JSON.stringify(value)+");e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));return true;})()"),"fill "+label);
}
async function twice(label){
  await until(async()=>await evaluate("(()=>{const e=[...document.querySelectorAll('button')].find(x=>x.textContent.trim()==="+JSON.stringify(label)+"&&!x.disabled&&x.getClientRects().length);if(!e)return false;e.click();e.click();return true;})()"),"double click "+label);
}
async function inspectAdmitted(expectedProject,clarification=false){
  await contains("Open execution");
  await click("Open execution");await contains("Recorded state:");
  const path=await evaluate("location.pathname");
  assert.match(path,expectedProject?new RegExp("^/projects/"+expectedProject+"/runs/[a-z0-9_-]+/execution$"):/^\/runs\/[a-z0-9_-]+\/execution$/);
  await until(async()=>{if((await text()).includes("Recorded state: incomplete"))return true;await evaluate("[...document.querySelectorAll('button')].find(x=>x.textContent==='Refresh recorded state')?.click()");return false;},"terminal incomplete");
  await contains(clarification?"Clarification required":"Execution incomplete");await click("Dismiss");
  await cdp("Page.reload");await contains("Recorded state: incomplete");
  assert.equal(await evaluate("location.pathname"),path);
  return path;
}
try{
  await server?.listen();
  chrome=spawn(process.env.CHROME_BIN||"google-chrome",["--headless=new","--no-sandbox","--disable-dev-shm-usage","--disable-background-networking","--no-first-run","--no-default-browser-check","--remote-debugging-port=0","--user-data-dir="+profile,"--window-size=1440,900","about:blank"],{stdio:"ignore"});
  chrome.on("error",()=>{});
  const port=await until(async()=>Number((await readFile(join(profile,"DevToolsActivePort"),"utf8")).split("\n")[0]),"Chrome launch");
  const targets=await (await fetch("http://127.0.0.1:"+port+"/json/list")).json();
  const target=targets.find(t=>t.type==="page");assert.ok(target?.webSocketDebuggerUrl);
  ws=new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve,reject)=>{ws.addEventListener("open",resolve,{once:true});ws.addEventListener("error",reject,{once:true});});
  ws.addEventListener("message",e=>{const m=JSON.parse(e.data);if(m.method==="Log.entryAdded"&&m.params.entry.source==="security"&&/content security policy|CSP/i.test(m.params.entry.text))cspViolations.push(m.params.entry.text);if(m.id&&pending.has(m.id)){const p=pending.get(m.id);pending.delete(m.id);m.error?p.reject(Error(m.error.message)):p.resolve(m.result);}});
  await cdp("Page.enable");await cdp("Runtime.enable");await cdp("Log.enable");
  const downloads=join(profile,"downloads");await mkdir(downloads);await cdp("Browser.setDownloadBehavior",{behavior:"allow",downloadPath:downloads});
  await go("/");await contains("Your projects");await contains("Synthetic project");
  // Actual server keyset pages, seeded by Python after transport test.
  await contains("Seed project 00");await contains("<img data-planforge-probe");
  assert.equal(await evaluate("document.querySelector('[data-planforge-probe]')===null&&window.__planforgeProbe===undefined"),true,"untrusted project name remains text");
  await evaluate("[...document.querySelectorAll('a')].find(a=>a.hash==='#main-content').focus()");
  await cdp("Input.dispatchKeyEvent",{type:"keyDown",key:"Enter",code:"Enter",windowsVirtualKeyCode:13});
  await cdp("Input.dispatchKeyEvent",{type:"keyUp",key:"Enter",code:"Enter",windowsVirtualKeyCode:13});
  await until(async()=>await evaluate("document.activeElement.id==='main-content'"),"keyboard skip link");
  assert.equal(await evaluate("document.querySelectorAll('#workspace-navigation [aria-current=page]').length"),1);
  await click("New plan");await contains("Goal, mandatory features and constraints");
  await until(async()=>await evaluate("document.activeElement.id==='main-content'"),"desktop route focus");
  await go("/");await contains("Seed project 00");
  assert.deepEqual(await evaluate("[...document.querySelectorAll('#workspace-navigation nav a')].map(a=>a.textContent.trim())"),["Dashboard","Settings & help"]);assert.deepEqual(await evaluate("[...document.querySelectorAll('nav[aria-label=\\\"Dashboard views\\\"] a')].map(a=>a.textContent.trim())"),["Projects","Runs","New plan"]);assert.equal(await evaluate("document.querySelector('nav[aria-label=\\\"Dashboard views\\\"] [aria-current=page]').textContent.trim()"),"Projects");await click("Runs");await contains("Recorded executions");assert.ok(!(await text()).includes("Your projects"));await click("Projects");await contains("Seed project 00");
  await until(async()=>await evaluate("(()=>{const b=document.querySelector('nav[aria-label=\\\"Projects pagination\\\"]')?.querySelectorAll('button')[1];if(!b||b.disabled)return false;b.click();return true;})()"),"next project page enabled");
  await contains("Seed project 10");
  await evaluate("[...document.querySelectorAll('nav')].find(x=>x.getAttribute('aria-label')==='Projects pagination').querySelectorAll('button')[0].click()");
  await contains("Seed project 00");
  await until(async()=>await evaluate("(()=>{const b=[...document.querySelectorAll('main article button')].find(x=>x.textContent.includes('Seed project 01'));if(!b)return false;b.click();return true;})()"),"select exact project row");await contains("Selected project · seed-01");await until(async()=>await evaluate("document.activeElement?.getAttribute('aria-label')==='Project details'"),"selected project detail focus");
  await click("Create project");await contains("Create a saved project");await fill("Project ID","browser-project");await fill("Project name","Browser project");
  await twice("Create saved project");await contains("Project operation: committed.");await click("Open project");await contains("Selected project · browser-project");await contains("Accepted run: None");await click("Dismiss");
  await click("Open saved roadmap");await contains("Browser project · revision 0");assert.equal(await evaluate("location.pathname"),"/projects/browser-project/revisions/0/roadmap");
  await click("Continue latest revision");await contains("Browser project · current revision 0");
  assert.equal(await evaluate("([...document.querySelectorAll('label')].find(x=>x.textContent.includes('Clarification')).querySelector('input')).disabled"),true);
  assert.equal(await evaluate("([...document.querySelectorAll('label')].find(x=>x.textContent.includes('Independent review')).querySelector('input')).checked"),false);
  await fill("Goal, mandatory features and constraints","Synthetic browser continuation");await fill("Available effort (hours)","10");await capture("14-planning");
  await twice("Generate plan");const projectRun=await inspectAdmitted("browser-project");
  await go("/planning/new?context=standalone");await contains("Standalone plan · not linked");
  assert.equal(await evaluate("document.querySelector('textarea').value"),"");
  await fill("Goal, mandatory features and constraints","Synthetic browser standalone");await fill("Available effort (hours)","10");
  await twice("Generate plan");const standaloneRun=await inspectAdmitted(null);
  // Real retained evidence and exact navigation: every tab consumes the same verified run.
  await go(standaloneRun+"/overview");await contains("Recorded state: incomplete");await contains("Retained settled record");await contains("Agent collaboration map");await contains("RequirementsEngineer");await contains("Agent activity");
  await click("Event stream");await contains("matching loaded records");await until(async()=>await evaluate("document.querySelector('ol button')!==null"),"retained events");
  await evaluate("document.querySelector('ol button').click()");await contains("Captured payload (inert)");await capture("03-events");
  await click("Messages");await contains("Observable message records");await contains("Selected observation");await until(async()=>await evaluate("!!document.querySelector('[data-message-boundary=agent]')"),"agent activity");
  assert.ok(!(await text()).includes("LONG_SYSTEM_FIXTURE"));assert.equal(await evaluate("document.querySelectorAll('[data-message-boundary=model]').length"),0);
  await click("Model turns");await until(async()=>await evaluate("document.querySelectorAll('[data-message-boundary=model]').length===2"),"two model turns grouped by exact span");
  await evaluate("[...document.querySelectorAll('[data-message-boundary=model]')][1].click()");await contains("Tool call: check_candidate");await contains("Repeated request prefix (2)");
  assert.ok(!(await text()).includes("LONG_SYSTEM_FIXTURE"),"repeated context is collapsed");
  await evaluate("[...document.querySelectorAll('main summary')].find(x=>x.textContent.includes('Repeated request prefix')).click()");await contains("LONG_SYSTEM_FIXTURE");await contains("Model input (user role)");
  await click("Raw evidence");await contains("Selected raw event");await fill("Search sequence, actor or event","model_request");await until(async()=>await evaluate("document.querySelectorAll('[data-message-event]').length===2"),"both exact request envelopes retained");
  await evaluate("document.querySelector('[data-message-event]').click()");await contains("LONG_SYSTEM_FIXTURE");
  await click("Agent activity");await capture("04-messages");
  console.log("Message explorer: exact model boundary grouping, collapsed repeated context, typed tool output and complete raw request access.");
  await click("Tools & knowledge");await contains("Native tool calls");await contains("Knowledge and MCP evidence");await contains("search_knowledge");await evaluate("[...document.querySelectorAll('button')].find(x=>x.textContent.includes('search_knowledge')).click()");await contains("Actual captured envelope");await contains("Read captured excerpt");await evaluate("[...document.querySelectorAll('main article')].find(a=>a.textContent.includes('Read captured excerpt')).querySelector('summary').click()");await contains("test-chunk");await click("Read captured excerpt");await contains("Captured excerpt");await contains("<img data-planforge-probe");assert.equal(await evaluate("document.querySelector('[data-planforge-probe]')===null&&window.__planforgeProbe===undefined"),true,"untrusted retrieval text remains inert");await capture("05-tools");
  await click("Changes & review");await contains("Recorded artifacts and exact references");
  const beforeArtifact=await evaluate("[...document.querySelectorAll('main select')][0].options[1].value");await fill("Before",beforeArtifact);
  await until(async()=>await evaluate("[...document.querySelectorAll('main select')][1].options.length>1"),"later same-kind artifact");
  const afterArtifact=await evaluate("[...document.querySelectorAll('main select')][1].options[1].value");await fill("After",afterArtifact);await capture("06-changes");
  await click("Metrics");await contains("Usage coverage");await contains("Charged budgets and settings");await capture("07-metrics");
  await click("Export & capture");await contains("Capture information");await capture("08-export");await until(async()=>await evaluate("[...document.querySelectorAll('button')].some(b=>b.textContent==='Download JSON'&&!b.disabled)"),"terminal export enabled");
  await click("Download JSON");const runId=standaloneRun.split("/")[2];const downloaded=await until(async()=>await readFile(join(downloads,"planforge-"+runId+".json"),"utf8"),"actual journal download");assert.equal(downloaded,await (await fetch(root+"/api/v1/runs/"+runId+"/export?format=json")).text());
  await click("Live");await contains("Execution incomplete");await contains("Recorded state: incomplete");
  assert.ok((await text()).includes("Cursor after #"));
  await cdp("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:false});
  assert.ok(await evaluate("document.documentElement.scrollWidth<=window.innerWidth+2"),"execution narrow viewport overflow");await capture("mobile-execution",390,844);
  await cdp("Emulation.clearDeviceMetricsOverride");
  await go("/history?project=browser-project");await contains("Project filter: browser-project");const historyRunId=projectRun.split("/")[4];await contains(historyRunId.slice(0,8)+"…"+historyRunId.slice(-6));await until(async()=>await evaluate("[...document.querySelectorAll('main time')].some(t=>t.dateTime&&t.textContent.includes(' · ')&&t.textContent!==t.dateTime&&!/[0-9]T[0-9]/.test(t.textContent))"),"human-readable history timestamp");await evaluate("[...document.querySelectorAll('main button[title]')].find(b=>b.title==="+JSON.stringify(historyRunId)+").click()");await contains(historyRunId);
  assert.ok(!(await text()).includes(standaloneRun.split("/")[2]));
  await go("/history/");await contains("Recorded executions");assert.equal(await evaluate("document.querySelector('nav[aria-label=\\\"Dashboard views\\\"] [aria-current=page]').textContent.trim()"),"Runs");await click("Filter this page");await fill("State","failed");await contains("No records match the filters on this page.");await click("Clear page filters");await contains("Inspect run");
  await click("Compare retained runs");await fill("Before run ID",historyRunId);await fill("After run ID",standaloneRun.split("/")[2]);await click("Compare exact runs");await contains("Recorded metric");await contains("Metrics only.");await contains("Inspect before run");await contains("Inspect after run");
  // Explicit retry, clarification and cancellation through the same shared command lifecycle.
  await go(standaloneRun+"/live");await contains("Retained settled record");await click("Prepare explicit retry");await fill("New request","Synthetic browser linked retry");await fill("Available effort (hours)","10");
  await twice("Submit linked retry");const retryPath=await inspectAdmitted(null);
  const retryDetail=await (await fetch(root+"/api/v1/runs/"+retryPath.split("/")[2])).json();assert.equal(retryDetail.run.parent_run_id,standaloneRun.split("/")[2]);
  await go("/planning/new?context=standalone");await contains("Standalone plan · not linked");
  await fill("Goal, mandatory features and constraints","Synthetic browser clarification");await fill("Available effort (hours)","10");
  await evaluate("[...document.querySelectorAll('label')].find(x=>x.textContent.includes('Clarification')).querySelector('input').click()");
  await twice("Generate plan");const questionPath=await inspectAdmitted(null,true);await click("Live");await contains("Current clarification questions");await fill("1. Which database?","SQLite");
  await twice("Submit clarification answers");const answerPath=await inspectAdmitted(null);
  const answered=await (await fetch(root+"/api/v1/runs/"+answerPath.split("/")[2])).json();assert.equal(answered.run.parent_run_id,questionPath.split("/")[2]);assert.equal(answered.run.attempt,2);
  await go("/planning/new?context=standalone");await contains("Standalone plan · not linked");await fill("Goal, mandatory features and constraints","Synthetic browser cancellation");await fill("Available effort (hours)","10");await twice("Generate plan");
  await contains("Open execution");await click("Open execution");await click("Dismiss");await click("Live");await contains("Recorded state: running");await capture("16-live");
  const cancelId=(await evaluate("location.pathname")).split("/")[2];await click("Request cancellation");await contains("Request cooperative cancellation?");await click("Confirm cancellation");await contains("Cancellation request returned.");
  await until(async()=>{const r=await (await fetch(root+"/api/v1/runs/"+cancelId)).json();return r.run.state==="cancelled";},"exact cancelled state");
  await click("Dismiss");
  console.log("Execution Studio browser passed: 8 views, exact downloaded journal, linked retry, linked clarification, cooperative cancellation.");
  const beforeSelection=await (await fetch(root+"/api/v1/runs?limit=20")).json();
  await go("/execution");await contains("No run selected");await contains("Open run history");await contains("Recent retained executions");await contains("Inspect execution");
  await go("/roadmap");await contains("No plan selected");await contains("Open saved projects");
  if(compiled){const missing=await fetch(root+"/missing-page");assert.equal(missing.status,404);assert.match(missing.headers.get("content-type"),/application\/json/);}else{await go("/missing-page");await contains("This route does not exist.");}
  assert.deepEqual(await (await fetch(root+"/api/v1/runs?limit=20")).json(),beforeSelection);
  await go("/settings");await contains("Execution limits");await contains("Journal status");assert.ok(!(await text()).includes("csrf_token"));
  await go("/projects/sample"+standaloneRun);await contains("This run does not belong to the requested project context");
  await go("/planning/new?context=project&project=missing");await contains("Data unavailable");
  // Actual maintenance in temporary fixture stores only, after all diagnostic assertions.
  await until(async()=>{const r=await (await fetch(root+"/api/v1/runs/"+cancelId)).json();return r.workspace_idle&&!r.live_pending&&!r.operation_settlement_unknown&&r.run.ended_at!==null;},"settled terminal journal");
  const priorProject=await (await fetch(root+"/api/v1/projects/browser-project")).json();
  await go("/settings");await contains("Local journal maintenance");await fill("Journal run ID",cancelId);await click("Inspect journal record");await contains("Exact journal "+cancelId);
  assert.equal(await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Delete journal record').disabled"),true);
  await fill("Type the exact run ID",cancelId);await twice("Delete journal record");await contains("Journal record deleted: "+cancelId);
  assert.equal((await fetch(root+"/api/v1/runs/"+cancelId)).status,404);
  await click("Dismiss");await fill("Type PURGE", "PURGE");await twice("Apply retention policy");await contains("Retention applied:");await click("Dismiss");
  assert.deepEqual(await (await fetch(root+"/api/v1/projects/browser-project")).json(),priorProject);
  console.log("Journal maintenance browser: exact consent, terminal deletion, explicit retention and unchanged project snapshot.");
  await go("/");await contains("Dashboard");await cdp("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:false});
  await evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(r))))");
  const mobileLayout=await evaluate("({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,overflow:[...document.querySelectorAll('main *')].filter(e=>e.getBoundingClientRect().right>innerWidth+2&&!e.closest('[class*=overflow]')).slice(0,10).map(e=>[e.tagName,e.className?.baseVal??e.className,Math.round(e.getBoundingClientRect().right)])})");
  assert.ok(mobileLayout.scrollWidth<=mobileLayout.width+2,"narrow viewport overflow "+JSON.stringify(mobileLayout));
  await until(async()=>await evaluate("document.querySelector('#workspace-navigation').inert"),"closed mobile navigation inert");
  assert.equal(await evaluate("getComputedStyle(document.querySelector('#workspace-navigation')).visibility"),"hidden");
  await capture("mobile-workspace",390,844);
  await evaluate("document.querySelector('[aria-label=\"Open navigation\"]').click()");
  await until(async()=>await evaluate("document.activeElement.id==='close-workspace-navigation'"),"mobile navigation focus");
  assert.equal(await evaluate("document.querySelector('main').inert"),true);
  assert.equal(await evaluate("document.querySelector('[aria-label=\"Open navigation\"]').getAttribute('aria-expanded')"),"true");
  await cdp("Input.dispatchKeyEvent",{type:"rawKeyDown",key:"Tab",code:"Tab",windowsVirtualKeyCode:9,modifiers:8});
  await cdp("Input.dispatchKeyEvent",{type:"keyUp",key:"Tab",code:"Tab",windowsVirtualKeyCode:9,modifiers:8});
  await until(async()=>await evaluate("document.activeElement.textContent.trim()==='Settings & help'"),"mobile reverse tab wraps");
  await cdp("Input.dispatchKeyEvent",{type:"rawKeyDown",key:"Tab",code:"Tab",windowsVirtualKeyCode:9});
  await cdp("Input.dispatchKeyEvent",{type:"keyUp",key:"Tab",code:"Tab",windowsVirtualKeyCode:9});
  await until(async()=>await evaluate("document.activeElement.id==='close-workspace-navigation'"),"mobile forward tab wraps");
  assert.ok(await evaluate("Math.abs(document.querySelector('#workspace-navigation').getBoundingClientRect().left)<1"),"open drawer fully onscreen");await capture("mobile-navigation",390,844);
  await cdp("Input.dispatchKeyEvent",{type:"rawKeyDown",key:"Escape",code:"Escape",windowsVirtualKeyCode:27});
  await cdp("Input.dispatchKeyEvent",{type:"keyUp",key:"Escape",code:"Escape",windowsVirtualKeyCode:27});
  await until(async()=>await evaluate("document.activeElement.getAttribute('aria-label')==='Open navigation'&&!document.querySelector('main').inert"),"escape restores opener focus");
  await evaluate("document.querySelector('[aria-label=\"Open navigation\"]').click()");
  await until(async()=>await evaluate("document.activeElement.id==='close-workspace-navigation'"),"reopen mobile navigation");
  await click("Settings & help");await contains("Execution limits");
  await until(async()=>await evaluate("document.activeElement.id==='main-content'&&document.querySelector('#workspace-navigation').inert"),"settings navigation closes and focuses content");
  await cdp("Emulation.setDeviceMetricsOverride",{width:1440,height:1120,deviceScaleFactor:1,mobile:false});
  await until(async()=>await evaluate("!document.querySelector('#workspace-navigation').inert"),"desktop navigation available after resize");
  console.log("Mobile keyboard navigation: hidden inert sidebar, modal focus, tab wrapping, Escape and settings navigation focus, desktop resize.");
  assert.equal(await evaluate("localStorage.length+sessionStorage.length"),0);
  console.log("Browser Workspace passed: keyset paging, real project creation, exact revision, continuation/standalone admission, duplicate-click protection, refresh/history/settings, mismatch/missing identity, narrow viewport and no persistent browser storage.");
  if(compiled){
    assert.deepEqual(cspViolations,[],"compiled browser CSP violations");
    console.log("Compiled Chromium: no recorded CSP violations during normal use.");
    // Deliberate negative tests only on this temporary local test page.
    await evaluate("(()=>{window.__policyProbe=[];document.addEventListener('securitypolicyviolation',e=>window.__policyProbe.push(e.effectiveDirective));const script=document.createElement('script');script.textContent='window.__inlineProbe=1';document.body.append(script);const frame=document.createElement('iframe');frame.src='/health';document.body.append(frame);})()");
    await until(async()=>await evaluate("window.__policyProbe.some(x=>x.startsWith('script-src'))&&window.__policyProbe.includes('frame-src')"),"CSP blocks script and frame");
    assert.equal(await evaluate("window.__inlineProbe===undefined"),true);
    console.log("Compiled Chromium security: untrusted project and RAG text inert; inline script and frame blocked by enforced CSP.");
  }
}finally{
  ws?.close();if(chrome){chrome.kill("SIGTERM");await Promise.race([new Promise(r=>chrome.once("exit",r)),pause(3000)]);if(chrome.exitCode===null)chrome.kill("SIGKILL");}
  await server?.close();await rm(profile,{recursive:true,force:true,maxRetries:3,retryDelay:100});
}
