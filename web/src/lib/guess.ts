// The "find it first" step: a flagged result is held back until the student picks a line or asks.
import type { CheckResult, ProbeResult } from "../engine/types";

export interface Miss {
  /** compact index of the line that was picked */
  index: number;
  probe: ProbeResult | null;
}

export interface Guess {
  /** the verdict is on screen */
  done: boolean;
  found: boolean;
  misses: Miss[];
}

export const newGuess = (): Guess => ({ done: false, found: false, misses: [] });

/** Only a result with a wrong line among two or more is worth asking about. Correct work is never hinted at. */
export function canAsk(result: CheckResult, lineCount: number): boolean {
  return result.final_status === "incorrect" && result.first_error_index !== null && lineCount >= 2;
}

export function pickLine(guess: Guess, firstError: number, index: number): Guess {
  if (guess.done) return guess;
  if (index === firstError) return { ...guess, done: true, found: true };
  if (guess.misses.some((m) => m.index === index)) return guess;
  return { ...guess, misses: [...guess.misses, { index, probe: null }] };
}

type Name = (compactIndex: number) => string;

/** What to say when the picked line is not the first wrong one. `name` gives "line 2" or "the problem". */
export function missText(miss: Miss, firstError: number, lineNo: (i: number) => number, name: Name): string {
  const n = lineNo(miss.index);
  if (miss.index > firstError) return `Not line ${n}. It already goes wrong higher up.`;
  const p = miss.probe;
  const above = p?.ok && p.above_index !== null ? name(p.above_index) : "the problem";
  if (p?.ok && p.type === "solutions") return `Line ${n} is fine. It has the same solutions as ${above}.`;
  if (p?.ok && p.type === "value") return `Line ${n} is fine. Try x = ${p.x}: it gives ${p.line}, and so does ${above}.`;
  if (p?.ok && p.type === "slope") return `Line ${n} is fine. At x = ${p.x} its slope is ${p.line}, which is what the integrand says.`;
  return `Line ${n} is fine. It follows from ${above}.`;
}

/** A number that shows the wrong line is wrong, when the engine found one that is safe to say. */
export function proofText(probe: ProbeResult | null, lineNo: number, name: Name): string | null {
  if (!probe?.ok || probe.kind !== "differ" || probe.type === "solutions") return null;
  const above = probe.above_index !== null ? name(probe.above_index) : "the problem";
  if (probe.type === "root") return `Try x = ${probe.x}. It makes line ${lineNo} true, but ${above} false.`;
  if (probe.type === "slope") return `Try x = ${probe.x}. The integrand is ${probe.above}, but the slope of line ${lineNo} is ${probe.line}.`;
  return `Try x = ${probe.x}. ${above[0]!.toUpperCase()}${above.slice(1)} gives ${probe.above}, line ${lineNo} gives ${probe.line}.`;
}
