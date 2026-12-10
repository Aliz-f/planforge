import assert from "node:assert/strict";
import {readFile,readdir} from "node:fs/promises";
import {join} from "node:path";
const dir=process.env.PLANFORGE_TEST_SCREENSHOTS;
assert.ok(dir,"Test evidence directory required");
const names=["01-execution-overview","02-roadmap","03-events","04-messages","05-tools","06-changes","07-metrics","08-export","09-tasks","10-requirements","11-architecture","12-risks-review","13-save-export","14-planning","15-workspace","16-live","17-revision-comparison","mobile-execution","mobile-workspace","mobile-navigation","mobile-roadmap"];
assert.deepEqual((await readdir(dir)).sort(),names.flatMap(n=>[n+".png",n+".json"]).sort());
for(const name of names){
  const meta=JSON.parse(await readFile(join(dir,name+".json"),"utf8"));
  const png=await readFile(join(dir,name+".png"));
  const mobile=name.startsWith("mobile-"),width=mobile?390:1440,height=mobile?844:name.startsWith("01-")?1408:1120;
  assert.equal(meta.width,width);assert.equal(meta.height,height);assert.equal(png.readUInt32BE(16),width);assert.equal(png.readUInt32BE(20),height);
  assert.ok(meta.scrollWidth<=width+2,name+" horizontal viewport overflow");
  if(!mobile){assert.deepEqual(meta.reflow.map(x=>x.width),[320,390,768,1024]);for(const x of meta.reflow)assert.ok(x.scrollWidth<=x.width+2,name+" reflow "+x.width); }
}
console.log("Verified 17 approved desktop viewport captures + 4 mobile captures (temporary offline data only).");
