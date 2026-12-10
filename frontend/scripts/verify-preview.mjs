import assert from "node:assert/strict";
import { mkdtempSync, existsSync, readdirSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { build } from "vite";

const dir = mkdtempSync(join(tmpdir(), "planforge-preview-"));
try {
  await build({ build: { outDir: dir, emptyOutDir: true, rolldownOptions: { input: resolve("preview.html") } } });
  assert.ok(existsSync(join(dir, "preview.html")));
  const assets = readdirSync(join(dir, "assets")).filter(name => name.endsWith(".js"));
  assert.ok(assets.length > 0);
  assert.ok(assets.some(name => readFileSync(join(dir, "assets", name), "utf8").includes("task-manager-api")));
  console.log("Isolated design preview bundle verified.");
} finally {
  rmSync(dir, { recursive: true, force: true });
}
