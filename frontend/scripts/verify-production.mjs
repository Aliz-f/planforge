import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import assert from "node:assert/strict";
assert.ok(existsSync("dist/index.html"), "Production build is missing");
assert.ok(!existsSync("dist/preview.html"), "Preview entry leaked to production");
function* walk(dir) { for (const entry of readdirSync(dir,{withFileTypes:true})) { const p=join(dir,entry.name); if(entry.isDirectory()) yield* walk(p); else yield p; } }
const js=[...walk("dist")].filter(p=>/\.m?js$/.test(p));
assert.ok(js.length, "Production JavaScript bundle missing");
for(const p of js){const text=readFileSync(p,"utf8"); for(const marker of ["task-manager-api", "candidate-b", "synthetic preview evidence", "preview-live"]) assert.ok(!text.includes(marker), `Synthetic fixture leaked: ${p}`);}
console.log(`Production isolation verified (${js.length} JavaScript assets).`);
