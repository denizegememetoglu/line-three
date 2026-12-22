// Copies the Python engine and the data files into public/ so Vite serves them.
// Generated output is git-ignored; run via `npm run sync` (also predev/prebuild).
import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const web = resolve(here, "..");
const root = resolve(web, "..");
const srcEngine = join(root, "engine", "line_three_engine");
const outEngine = join(web, "public", "engine", "line_three_engine");
const srcData = join(root, "data");
const outData = join(web, "public", "data");

if (!existsSync(srcEngine)) {
  console.error(`sync-engine: missing ${srcEngine}`);
  process.exit(1);
}

rmSync(join(web, "public", "engine"), { recursive: true, force: true });
mkdirSync(outEngine, { recursive: true });

const files = readdirSync(srcEngine)
  .filter((f) => f.endsWith(".py"))
  .sort();
const hash = createHash("sha256");
for (const f of files) {
  const buf = readFileSync(join(srcEngine, f));
  hash.update(f).update(buf);
  cpSync(join(srcEngine, f), join(outEngine, f));
}
const manifest = { package: "line_three_engine", files, hash: hash.digest("hex").slice(0, 16) };
writeFileSync(join(web, "public", "engine", "manifest.json"), JSON.stringify(manifest, null, 2));

rmSync(outData, { recursive: true, force: true });
let dataCount = 0;
if (existsSync(srcData)) {
  mkdirSync(outData, { recursive: true });
  for (const f of readdirSync(srcData).filter((f) => f.endsWith(".json"))) {
    cpSync(join(srcData, f), join(outData, f));
    dataCount++;
  }
}
console.log(`sync-engine: ${files.length} engine files (hash ${manifest.hash}), ${dataCount} data files`);
