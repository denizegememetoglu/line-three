// The opening puzzle: a checked attempt that does not wait for Pyodide. The data is engine output written by
// web/scripts/make-example.py; engine/tests/test_web_example.py fails if it drifts from the engine.
import type { CheckResult, ProbeResult, Problem, ValueTable } from "../engine/types";
import example from "../data/example.json";
import promptLatex from "../data/prompt-latex.json";
import { primePreview } from "./hooks";

const previews = example.previews as Record<string, string>;

export const EXAMPLE = {
  problem: example.problem as Problem,
  lines: example.lines,
  latex: example.lines.map((l) => previews[l]!),
  /** one result per hint level */
  results: example.results as CheckResult[],
  table: example.table as unknown as ValueTable,
  /** one number check per line */
  probes: example.probes as ProbeResult[],
};

const variable = EXAMPLE.problem.var || "x";
for (const [text, latex] of Object.entries(previews)) primePreview(variable, text, latex);
for (const [key, latex] of Object.entries(promptLatex)) {
  const at = key.indexOf("|");
  primePreview(key.slice(0, at), key.slice(at + 1), latex);
}
