/// <reference lib="webworker" />
// Web Worker that hosts Pyodide + SymPy + the checking engine.
// Pinned Pyodide: its lock file ships sympy 1.14.0, matching the engine's tests.
import type { WorkerRequest, WorkerResponse, LoadStage } from "./types";

const PYODIDE_VERSION = "314.0.8";
const PYODIDE_BASE = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`;

// Minimal typing for the bits of Pyodide we use.
interface PyodideLike {
  loadPackage(names: string | string[]): Promise<unknown>;
  runPython(code: string): unknown;
  runPythonAsync(code: string): Promise<unknown>;
  FS: {
    mkdirTree(path: string): void;
    writeFile(path: string, data: string): void;
  };
  globals: { get(name: string): unknown };
}

const ctx = self as unknown as DedicatedWorkerGlobalScope;
const post = (m: WorkerResponse) => ctx.postMessage(m);
const progress = (stage: LoadStage, text: string, pct: number) => post({ type: "progress", stage, text, pct });

let py: PyodideLike | null = null;
let booting: Promise<void> | null = null;

async function boot(base: string): Promise<void> {
  progress("runtime", "Downloading Python runtime", 5);
  const mod = (await import(/* @vite-ignore */ `${PYODIDE_BASE}pyodide.mjs`)) as {
    loadPyodide: (o: { indexURL: string }) => Promise<PyodideLike>;
  };
  const pyodide = await mod.loadPyodide({ indexURL: PYODIDE_BASE });
  progress("sympy", "Loading SymPy", 45);
  await pyodide.loadPackage("sympy");
  progress("engine", "Loading the line checker", 85);
  const manifest = (await (await fetch(`${base}engine/manifest.json`)).json()) as {
    package: string;
    files: string[];
    hash: string;
  };
  const dir = `/home/pyodide/${manifest.package}`;
  pyodide.FS.mkdirTree(dir);
  const sources = await Promise.all(
    manifest.files.map(async (f) => {
      const r = await fetch(`${base}engine/${manifest.package}/${f}?v=${manifest.hash}`);
      if (!r.ok) throw new Error(`Could not fetch engine file ${f} (${r.status})`);
      return [f, await r.text()] as const;
    }),
  );
  for (const [f, text] of sources) pyodide.FS.writeFile(`${dir}/${f}`, text);
  await pyodide.runPythonAsync(`
import sys, json
if "/home/pyodide" not in sys.path:
    sys.path.insert(0, "/home/pyodide")
from line_three_engine import api as _api

def _line_call(fn, payload):
    if fn == "check":
        return _api.check_solution_json(payload)
    if fn == "preview":
        return _api.latex_preview_json(payload)
    if fn == "probe":
        return _api.probe_json(payload)
    if fn == "values":
        return _api.value_table_json(payload)
    if fn == "spoiler":
        return _api.spoiler_check_json(payload)
    if fn == "info":
        return json.dumps(_api.engine_info())
    raise ValueError("unknown fn " + str(fn))
`);
  py = pyodide;
  progress("ready", "Ready", 100);
}

function start(base: string): Promise<void> {
  booting ??= boot(base).catch((e: unknown) => {
    const msg = e instanceof Error ? e.message : String(e);
    progress("error", `Could not load the math engine: ${msg}`, 0);
    post({ type: "error", error: msg });
    throw e;
  });
  return booting;
}

ctx.onmessage = async (ev: MessageEvent<WorkerRequest | { type: "init"; base: string }>) => {
  const data = ev.data;
  if ("type" in data && data.type === "init") {
    start(data.base).catch(() => undefined);
    return;
  }
  const req = data as WorkerRequest;
  try {
    await booting;
    if (!py) throw new Error("Engine is not ready");
    const call = py.globals.get("_line_call") as (fn: string, payload: string) => string;
    const out = call(req.fn, JSON.stringify(req.payload));
    post({ id: req.id, ok: true, result: JSON.parse(out) });
  } catch (e) {
    post({ id: req.id, ok: false, error: e instanceof Error ? e.message : String(e) });
  }
};
