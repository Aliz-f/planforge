// Test-only viewport captures. Never use against an operator or private store.
import {mkdir,writeFile} from "node:fs/promises";
import {join} from "node:path";
import assert from "node:assert/strict";
export async function screenEvidence(cdp,evaluate,name,width=1440,height=1120){
  const dir=process.env.PLANFORGE_TEST_SCREENSHOTS;
  if(!dir)return;
  assert.match(name,/^[a-z0-9-]+$/);
  const reflow=[];
  if(process.env.PLANFORGE_TEST_COMPILED==="1"&&!name.startsWith("mobile-")){
    for(const viewport of [320,390,768,1024]){
      await cdp("Emulation.setDeviceMetricsOverride",{width:viewport,height:844,deviceScaleFactor:1,mobile:false});
      await evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(r))))");
      const measurement=await evaluate("({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})");
      assert.equal(measurement.width,viewport);
      if(measurement.scrollWidth>viewport+2){
        const overflowing=await evaluate("[...document.querySelectorAll('main *')].filter(e=>e.getBoundingClientRect().right>innerWidth+2&&getComputedStyle(e).position!=='absolute'&&!e.closest('[class*=overflow]')).slice(0,8).map(e=>[e.tagName,e.className?.baseVal??e.className,Math.round(e.getBoundingClientRect().right)])");
        throw Error(name+" reflow at "+viewport+"px: "+measurement.scrollWidth+" "+JSON.stringify(overflowing));
      }
      reflow.push(measurement);
    }
    console.log("Responsive audit: "+name+" "+reflow.map(x=>x.width+"px").join(", "));
  }
  await cdp("Emulation.setDeviceMetricsOverride",{width,height,deviceScaleFactor:1,mobile:false});
  await evaluate("document.fonts.ready.then(()=>{window.scrollTo(0,0);return new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))})");
  const layout=await evaluate("({width:innerWidth,height:innerHeight,scrollWidth:document.documentElement.scrollWidth,scrollHeight:document.documentElement.scrollHeight,path:location.pathname})");
  assert.equal(layout.width,width);assert.equal(layout.height,height);
  const captured=await cdp("Page.captureScreenshot",{format:"png",fromSurface:true,captureBeyondViewport:false});
  const data=Buffer.from(captured.data,"base64");
  assert.equal(data.readUInt32BE(16),width);assert.equal(data.readUInt32BE(20),height);
  await mkdir(dir,{recursive:true});
  await writeFile(join(dir,name+".png"),data);
  await writeFile(join(dir,name+".json"),JSON.stringify({...layout,reflow,fixture:"temporary offline browser integration; not Lehmus acceptance"},null,2)+"\n");
  console.log("Visual evidence: "+name+" "+width+"x"+height+" scroll "+layout.scrollWidth+"x"+layout.scrollHeight);
}
