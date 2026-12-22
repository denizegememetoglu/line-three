// What the rows of one checked attempt show: the problem (unless line 1 already restates it), the lines,
// where it goes wrong and, for expression problems, every row's number at a few values of x.
import type { CheckResult, Problem, ValueTable } from "../engine/types";
import { parseValue } from "./colour";
import { promptMath } from "./view";

export interface BoardRow {
  /** 1-based number of the student's line, null for the problem row */
  line: number | null;
  latex: string;
  plain: string;
}

export interface Table {
  xs: number[];
  /** the problem's value at each x: the claim every correct line shares */
  claim: number[];
  /** per row */
  text: string[][];
  num: number[][];
  /** per row: equivalent to the problem */
  same: boolean[];
  /** per row: equivalent to the row above */
  link: boolean[];
  /** per row: distance from the problem when it is the same for every x */
  gap: (string | null)[];
}

export interface Board {
  rows: BoardRow[];
  /** row index of line 1 */
  first: number;
  /** row index of the first wrong line */
  bad: number | null;
  table: Table | null;
  /** equations are joined by "so", expressions by "=" */
  sign: "eq" | "so";
}

const squash = (s: string) => s.replace(/[\s*]/g, "");

/** True when line 1 is the problem written out again, so it needs no row of its own. */
export function restates(problem: Problem, line: string): boolean {
  const math = promptMath(problem) ?? "";
  if (problem.type === "derivative") return squash(line) === squash(`d/dx(${math})`);
  if (problem.type === "integral") return false;
  return squash(line) === squash(math);
}

export function givenLatex(problem: Problem, latex: string): string {
  const v = problem.var || "x";
  if (problem.type === "derivative") return `\\frac{d}{d${v}}\\left(${latex}\\right)`;
  if (problem.type === "integral") return `\\int ${latex}\\,d${v}`;
  return latex;
}

export function givenPlain(problem: Problem): string {
  const math = promptMath(problem) ?? "";
  if (problem.type === "derivative") return `d/d${problem.var || "x"}(${math})`;
  if (problem.type === "integral") return `integral of ${math}`;
  return math;
}

/** The x shown in the control: a short window of whole numbers around the small ones. */
function windowOf(xs: number[]): number[] {
  const near = xs.map((x, i) => [x, i] as const).filter(([x]) => x >= -2 && x <= 6);
  return (near.length >= 3 ? near.map(([, i]) => i) : xs.map((_, i) => i)).slice(0, 9);
}

export function buildBoard(
  problem: Problem,
  lines: string[],
  latex: string[],
  promptTex: string,
  result: CheckResult,
  values: ValueTable | null,
): Board {
  const first = lines.length > 0 && restates(problem, lines[0]!) ? 0 : 1;
  const rows: BoardRow[] = lines.map((plain, i) => ({ line: i + 1, plain, latex: latex[i] ?? "" }));
  if (first) rows.unshift({ line: null, plain: givenPlain(problem), latex: givenLatex(problem, promptTex) });
  const bad = result.final_status === "incorrect" && result.first_error_index !== null ? result.first_error_index + first : null;

  let table: Table | null = null;
  if (values?.ok) {
    const keep = windowOf(values.xs);
    const pick = (col: string[]) => keep.map((i) => col[i]!);
    const text = [...(first ? [values.problem] : []), ...values.lines].map(pick);
    const num = text.map((col) => col.map(parseValue));
    const claim = pick(values.problem).map(parseValue);
    if (keep.length >= 2 && num.every((col) => col.every(Number.isFinite)) && claim.every(Number.isFinite)) {
      const same = [...(first ? [true] : []), ...values.same];
      // the link from the problem row to line 1 is line 1's own equivalence
      const link = [true, ...(first ? [values.same[0]!] : []), ...values.links];
      const gap = [...(first ? [null] : []), ...values.gaps];
      table = { xs: keep.map((i) => values.xs[i]!), claim, text, num, same, link, gap };
    }
  }
  return { rows, first, bad, table, sign: problem.type === "solve" ? "so" : "eq" };
}

/** Where the x control starts: x = 2, unless the wrong row happens to agree there. */
export function startX(board: Board): number {
  const t = board.table;
  if (!t) return 0;
  const two = Math.max(0, t.xs.indexOf(2));
  if (board.bad === null || t.num[board.bad]![two] !== t.claim[two]) return two;
  const i = t.claim.findIndex((v, k) => t.num[board.bad!]![k] !== v);
  return i < 0 ? two : i;
}
