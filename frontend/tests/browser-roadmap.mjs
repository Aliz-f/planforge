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
async function checked(label,value){
  await until(async()=>await evaluate("(()=>{const l=[...document.querySelectorAll('label')].find(x=>x.textContent.trim().includes("+JSON.stringify(label)+"));const e=l?.querySelector('input[type=checkbox]');if(!e||e.disabled)return false;if(e.checked!=="+JSON.stringify(value)+")e.click();return true;})()"),"check "+label);
}
async function read(path){const r=await fetch(root+"/api/v1"+path);assert.equal(r.status,200);return await r.json();}
async function plan(critic){
  await contains("Native browser project · current revision");await fill("Goal, mandatory features and constraints",critic?"Plan a task manager project":"Add search tasks to the saved project");await fill("Available effort (hours)","10");
  await checked("Independent review",critic);
  await twice("Generate plan");await contains("Open execution");await click("Open execution");const path=await evaluate("location.pathname"),rid=path.split("/")[4];
  await until(async()=>{const r=await read("/runs/"+rid);return r.result?.status==="complete"&&!r.live_pending&&r.save_available;},"native accepted result",30000);
  await contains("Plan generated successfully");
  assert.ok(!(await text()).includes("Admission is not a completed plan."),"completed admission notice replaces stale text");
  await click("Open roadmap");await contains("Live accepted result");
  const beforeNavigation=await read("/runs?limit=20"),projectBefore=await read("/projects/native-browser");
  await click("Save & export");await contains("Save accepted project plan");await contains("Plan generated successfully");
  await checked("I explicitly approve saving",true);assert.equal(await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Save approved plan').disabled"),false);
  await checked("I explicitly approve saving",false);await click("Overview");
  await evaluate("[...document.querySelectorAll('#workspace-navigation a')].find(a=>a.getAttribute('href')==='/').click()");
  await contains("Dashboard");await click("Runs");await contains("Recorded executions");
  const exact="/projects/native-browser/runs/"+rid+"/roadmap";
  await until(async()=>await evaluate("[...document.querySelectorAll('main a')].some(a=>a.getAttribute('href')==="+JSON.stringify(exact)+"&&a.textContent==='Open roadmap')"),"exact completed run roadmap link after history loads");
  await evaluate("[...document.querySelectorAll('main a')].find(a=>a.getAttribute('href')==="+JSON.stringify(exact)+").click()");
  await contains("Live accepted result");await contains("Development roadmap");await contains("Critical path:");
  assert.equal(await evaluate("location.pathname"),exact);
  assert.deepEqual(await read("/runs?limit=20"),beforeNavigation,"navigation does not create runs");
  assert.deepEqual(await read("/projects/native-browser"),projectBefore,"navigation does not save revisions");
  assert.equal(await evaluate("document.querySelectorAll('main pre').length"),0,"overview has no raw JSON display");
  console.log("Completed admission banner and exact dashboard run selection passed without new runs or saves.");
  return rid;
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
  const mode=process.argv[3];
  if(mode==="first"){
    await go("/");await contains("Your projects");await click("Create project");await contains("Create a saved project");await fill("Project ID","native-browser");await fill("Project name","Native browser project");
    await twice("Create saved project");await contains("Project operation: committed.");await click("Open project");await contains("Selected project · native-browser");await click("Dismiss");await click("Open saved roadmap");await contains("Empty initial revision");await click("Continue latest revision");
  }else if(mode==="continuation"){
    const old=await read("/projects/native-browser/revisions/1");assert.ok(old.run_id);
    const oldRun=await read("/runs/"+old.run_id);assert.equal(oldRun.result,null);assert.equal(oldRun.save_available,false);
    await go("/projects/native-browser/runs/"+old.run_id+"/roadmap/save");
    await contains("Recorded diagnostic copy");await contains("Read-only source; no save authority.");
    assert.equal(await evaluate("[...document.querySelectorAll('button')].some(b=>b.textContent==='Save approved plan'&&!b.disabled)"),false);
    await go("/projects/native-browser/revisions/1/roadmap");await contains("Saved immutable revision");await contains("Development roadmap");await click("Continue latest revision");
  }else throw Error("unknown mode");
  const rid=await plan(mode==="first");
  if(mode==="first"){
    await go("/projects/native-browser/runs/"+rid+"/execution/overview");await contains("Recorded state: completed");await contains("Agent activity");await contains("RequirementsEngineer");await contains("ProjectPlanner");await capture("01-execution-overview",1440,1408);
    await go("/projects/native-browser/runs/"+rid+"/roadmap");await contains("Live accepted result");await contains("Development roadmap");
    await until(async()=>await evaluate("!!document.querySelector('[data-critical=true]')"),"critical schedule bar");
    assert.equal(await evaluate("getComputedStyle(document.querySelector('[data-critical=true]')).backgroundColor"),"rgb(209, 139, 49)");await capture("02-roadmap");
  }
  const current=await read("/projects/native-browser");const revision=current.revision;
  assert.equal(revision,mode==="first"?0:1);
  await click("Task planner");await contains("Task details");assert.equal(await evaluate("document.querySelectorAll('main pre').length"),0,"task planner has no raw JSON display");await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent.includes('T1')&&b.getAttribute('aria-pressed')!==null).click()");await contains("Acceptance criteria");if(mode==="first")await capture("09-tasks");await click("Task table");await contains("Start / finish");await click("Dependency graph");await contains("Exact prerequisite");await until(async()=>await evaluate("!!document.querySelector('[data-graph-task]')"),"graph nodes");assert.ok(await evaluate("Array.from(document.querySelectorAll('[data-dependency-edge]')).every(e=>{const [a,b]=e.getAttribute('data-dependency-edge').split('->');const nodes=[...document.querySelectorAll('[data-graph-task]')];return Number(nodes.find(n=>n.dataset.graphTask===a).dataset.layer)<Number(nodes.find(n=>n.dataset.graphTask===b).dataset.layer)})"));await evaluate("document.querySelector('[data-graph-task]').click()");await contains("Acceptance criteria");await click("Selected task and neighbors");await click("All matching tasks");await click("Dependency waves");
  await click("Requirements");await contains("Requirement coverage matrix");await contains("Scheduled");assert.equal(await evaluate("document.querySelectorAll('main pre').length"),0,"requirements do not render raw JSON");if(mode==="first"){
    const observed=await read("/runs/"+rid),req=observed.result.requirements[0].id,task=observed.result.tasks.find(t=>t.requirement_ids.includes(req));
    assert.ok(task);
    const label="Requirement "+req+" mapped to "+task.id;
    assert.ok(await evaluate("[...document.querySelectorAll('td span[aria-label]')].some(s=>s.getAttribute('aria-label')==="+JSON.stringify(label)+")"));
    await capture("10-requirements");
  }
  await click("Architecture");await contains("Component responsibilities");assert.equal(await evaluate("document.querySelectorAll('main pre').length"),0,"roadmap does not render raw JSON");await contains("Alternatives considered");const requirementRef=await evaluate("document.querySelector('[data-plan-reference][aria-label^=\\\"Open requirement\\\"]')?.getAttribute('data-plan-reference')");assert.ok(requirementRef);await evaluate("[...document.querySelectorAll('[data-plan-reference]')].find(b=>b.dataset.planReference==="+JSON.stringify(requirementRef)+").click()");await contains("Requirement "+requirementRef);await until(async()=>await evaluate("document.activeElement?.getAttribute('aria-label')==='Selected architecture reference'"),"reference panel focus");await click("Close reference");assert.equal(await evaluate("document.activeElement?.getAttribute('data-plan-reference')"),requirementRef);
  const referenceResult=await read("/runs/"+rid),sourceId=referenceResult.result.architecture.source_ids[0];assert.ok(sourceId,"native fixture retrieved source");
  assert.ok(referenceResult.result.architecture.rationale.includes("["+sourceId+"]"));assert.ok(referenceResult.result.knowledge_sources.some(s=>s.id===sourceId));
  const sourceButton="[data-plan-reference="+JSON.stringify(sourceId)+"]";
  await until(async()=>await evaluate("document.querySelector("+JSON.stringify(sourceButton)+")?.textContent==='[1]'"),"numbered exact source reference");
  assert.ok(!(await text()).includes(sourceId),"technical chunk ID not shown by default");
  await evaluate("document.querySelector("+JSON.stringify(sourceButton)+").click()");await contains("Knowledge reference [1]");await contains("Captured excerpt");
  const sourcePanel="[aria-label='Selected architecture reference']";
  await evaluate("document.querySelector("+JSON.stringify(sourcePanel)+").querySelector('summary').click()");await contains(sourceId);
  await click("Close reference");assert.equal(await evaluate("document.activeElement?.getAttribute('data-plan-reference')"),sourceId);
  await evaluate("[...document.querySelectorAll('main summary')].find(e=>e.textContent==='Original recorded rationale').click()");await contains(referenceResult.result.architecture.rationale);
  await evaluate("[...document.querySelectorAll('main summary')].find(e=>e.textContent==='Original recorded rationale').click()");
  assert.deepEqual((await read("/runs/"+rid)).result,referenceResult.result,"reference display does not change plan");
  console.log("Architecture references: native retrieved chunk, numbered citation, exact excerpt and identifier, original rationale, keyboard focus return and unchanged plan.");
  if(mode==="first")await capture("11-architecture");
  await click("Risks & review");await contains("Validation and independent review");assert.equal(await evaluate("document.querySelectorAll('main pre').length"),0,"risk/review has no raw JSON display");await contains("Risk register");if(mode==="first"){await contains("Critic verdict: approve");const observed=await read("/runs/"+rid);assert.equal(await evaluate("[...document.querySelectorAll('[data-risk-count]')].reduce((n,c)=>n+Number(c.dataset.riskCount),0)"),observed.result.risk_register.length);await capture("12-risks-review");}
  await click("Save & export");await contains("Save accepted project plan");assert.equal(await evaluate("document.querySelectorAll('main pre').length"),0,"save/export has no raw JSON display");await contains("Current saved revision: "+revision);if(mode==="first")await capture("13-save-export");
  assert.equal(await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Save approved plan').disabled"),true);
  await click("Download plan JSON");const exported=JSON.parse(await until(async()=>await readFile(join(downloads,"planforge-"+rid+".json"),"utf8"),"plan JSON download"));
  const observed=await read("/runs/"+rid);assert.equal(exported.provenance,"live");assert.deepEqual(exported.plan,observed.result);
  await click("Download task CSV");const csv=await until(async()=>await readFile(join(downloads,"planforge-"+rid+"-tasks.csv"),"utf8"),"CSV download");assert.ok(csv.includes('"T1"'));assert.ok(csv.startsWith('"id","title"'));
  await click("Download Markdown");assert.ok((await until(async()=>await readFile(join(downloads,"planforge-"+rid+".md"),"utf8"),"Markdown download")).includes("live accepted result"));
  assert.deepEqual(await read("/projects/native-browser"),current);
  if(mode==="continuation")await contains("Plan generated successfully");
   await checked("I explicitly approve saving",true);await twice("Save approved plan");await contains("Project operation: committed.");await contains("Revision "+(revision+1)+".");
  const saved=await read("/projects/native-browser/revisions/"+(revision+1));assert.equal(saved.run_id,rid);assert.deepEqual(saved.tasks,observed.result.tasks);
  await click("Open saved revision");await contains("Native browser project · revision "+(revision+1));await contains("Saved immutable revision");await click("Dismiss");
  await click("Save & export");await contains("Read-only source; no save authority.");await click("Compare saved revisions");await contains("Changes between saved snapshots");assert.equal(await evaluate("document.querySelectorAll('main pre').length"),0,"revision comparison uses readable fields");await contains("Revision "+revision+" → "+(revision+1));if(mode==="continuation")await capture("17-revision-comparison");
  assert.deepEqual(await read("/projects/native-browser/revisions/"+revision),current);
  await cdp("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:false});assert.ok(await evaluate("document.documentElement.scrollWidth<=window.innerWidth+2"),"roadmap narrow viewport overflow");if(mode==="continuation")await capture("mobile-roadmap",390,844);
  if(mode==="continuation"){await go("/?project=native-browser");await contains("Selected project · native-browser");await contains("Accepted run: "+rid.slice(0,8)+"…"+rid.slice(-6));await evaluate("[...document.querySelectorAll('main button[title]')].find(b=>b.title==="+JSON.stringify(rid)+"&&b.parentElement.textContent.startsWith('Accepted run:')).click()");await contains("Accepted run: "+rid);await evaluate("[...document.querySelectorAll('main button[title]')].find(b=>b.title==="+JSON.stringify(rid)+"&&b.parentElement.textContent.startsWith('Accepted run:')).click()");await capture("15-workspace");await go("/history?project=native-browser");await contains("Recorded executions");await click("Compare retained runs");await fill("Before run ID",current.run_id);await fill("After run ID",rid);await click("Compare exact runs");await contains("Recorded plan field changes");await contains("Search tasks");assert.equal(await evaluate("document.querySelectorAll('main pre').length"),0);assert.deepEqual(await read("/projects/native-browser/revisions/1"),current);await contains("Download recorded plan JSON");console.log("Native retained run comparison: exact recorded plan changes, immutable saved revision.");}
  assert.equal(await evaluate("localStorage.length+sessionStorage.length"),0);
  console.log("Native loopback Roadmap browser passed: "+mode+" revision "+(revision+1)+", all seven views, explicit save, exact plan exports, immutable prior snapshot.");
  if(compiled){assert.deepEqual(cspViolations,[],"compiled browser CSP violations");console.log("Compiled Chromium: no recorded CSP violations.");}
}finally{
  ws?.close();if(chrome){chrome.kill("SIGTERM");await Promise.race([new Promise(r=>chrome.once("exit",r)),pause(3000)]);if(chrome.exitCode===null)chrome.kill("SIGKILL");}
  await server?.close();await rm(profile,{recursive:true,force:true,maxRetries:3,retryDelay:100});
}
