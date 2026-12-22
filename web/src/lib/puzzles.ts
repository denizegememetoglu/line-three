// The practice set. All of it is engine output committed by scripts/make-example.py, so no puzzle waits
// for Pyodide.
import type { CheckResult, ProbeResult, Problem, ValueTable } from "../engine/types";
import data from "../data/puzzles.json";
import { EXAMPLE } from "./example";
import { primePreview } from "./hooks";

export interface Puzzle {
  id: string;
  problem: Problem;
  lines: string[];
  latex: string[];
  /** LaTeX for the maths inside the feedback texts */
  math?: Record<string, string>;
  /** one result per hint level */
  results: CheckResult[];
  table: ValueTable;
  probes: ProbeResult[];
  /** the last line on its own is a finished, correct answer */
  lastRight: boolean;
}

export const OPENING: Puzzle = {
  id: "opening",
  problem: EXAMPLE.problem,
  lines: EXAMPLE.lines,
  latex: EXAMPLE.latex,
  results: EXAMPLE.results,
  table: EXAMPLE.table,
  probes: EXAMPLE.probes,
  lastRight: true,
};

const CASES = data as unknown as Puzzle[];
for (const p of CASES) for (const [text, latex] of Object.entries(p.math ?? {})) primePreview(p.problem.var || "x", text, latex);
const breaksAt = (p: Puzzle) => p.results[0]!.first_error_index!;

/**
 * Two puzzles in a row never break on the same line. Most demo cases break on line 2, so the others take
 * every second place and the line 2 cases fill the places between them.
 */
function split(all: Puzzle[]): [others: Puzzle[], twos: Puzzle[]] {
  const by = (line: number) => all.filter((p) => breaksAt(p) === line);
  const ones = by(0);
  const threes = [OPENING, ...by(2)];
  const others: Puzzle[] = [];
  while (ones.length || threes.length) {
    const t = threes.shift();
    if (t) others.push(t);
    const o = ones.shift();
    if (o) others.push(o);
  }
  // start the line 2 places with ones that read quickly
  const easy = ["demo-lost-x", "demo-distribution", "demo-chain-factor", "demo-dropped-foil"];
  const rank = (p: Puzzle) => (easy.indexOf(p.id) + 1 || easy.length + 1) - 1;
  return [others, by(1).sort((a, b) => rank(a) - rank(b))];
}

const [OTHERS, TWOS] = split(CASES);

export const PUZZLE_IDS = new Set(CASES.map((p) => p.id));

export function puzzleAt(k: number): Puzzle {
  const half = Math.floor(k / 2);
  return k % 2 === 0 ? OTHERS[half % OTHERS.length]! : TWOS[half % TWOS.length]!;
}

/** Where a named case sits in the sequence, or null. */
export function puzzleIndex(id: string): number | null {
  const o = OTHERS.findIndex((p) => p.id === id);
  if (o >= 0) return o * 2;
  const t = TWOS.findIndex((p) => p.id === id);
  return t >= 0 ? t * 2 + 1 : null;
}
