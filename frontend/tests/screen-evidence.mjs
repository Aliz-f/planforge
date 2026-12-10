// Test-only viewport captures. Never use against an operator or private store.
import {mkdir,writeFile} from "node:fs/promises";
import {join} from "node:path";
import assert from "node:assert/strict";
export async function screenEvidence(cdp,evaluate,name,width=1440,height=1120){
  const dir=process.env.PLANFORGE_TEST_SCREENSHOTS;
  if(!dir)return;
  assert.match(name,/^[a-z0-9-]+$/);
  await cdp("Emulation.setDeviceMetricsOverride",{width,height,deviceScaleFactor:1,mobile:false});
  await evaluate("document.fonts.ready.then(()=>{window.scrollTo(0,0);return new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))})");
  const layout=await evaluate("({width:innerWidth,height:innerHeight,scrollWidth:document.documentElement.scrollWidth,scrollHeight:document.documentElement.scrollHeight,path:location.pathname})");
  assert.equal(layout.width,width);assert.equal(layout.height,height);
  const captured=await cdp("Page.captureScreenshot",{format:"png",fromSurface:true,captureBeyondViewport:false});
  const data=Buffer.from(captured.data,"base64");
  assert.equal(data.readUInt32BE(16),width);assert.equal(data.readUInt32BE(20),height);
  await mkdir(dir,{recursive:true});
  await writeFile(join(dir,name+".png"),data);
  await writeFile(join(dir,name+".json"),JSON.stringify({...layout,fixture:"temporary offline browser integration; not Lehmus acceptance"},null,2)+"\n");
  console.log("Visual evidence: "+name+" "+width+"x"+height+" scroll "+layout.scrollWidth+"x"+layout.scrollHeight);
}
