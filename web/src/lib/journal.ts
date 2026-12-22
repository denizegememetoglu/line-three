// Mistake journal: local-only record of diagnosed mistake types with a 4-box spaced-retrieval schedule.
// Pure logic plus a thin localStorage layer.

import type { Problem } from "../engine/types";

export const JOURNAL_KEY = "linethree.journal.v1";
export const SOLVED_KEY = "linethree.solved.v1";
/** days until a mistake type is due again, by box 0..3 */
export const INTERVAL_DAYS = [1, 3, 7, 14];
const DAY = 86_400_000;

export interface JournalEntry {
  type: string;
  label: string;
  count: number;
  firstSeen: number;
  lastSeen: number;
  box: number;
  due: number;
  /** times the student repaired it in the same attempt */
  repaired: number;
  /** times a similar problem was later solved cleanly */
  transferred: number;
  problemIds: string[];
  skills: string[];
  /** the student's own words about the slip, newest last, max 3 */
  notes: string[];
}

export interface Journal {
  entries: Record<string, JournalEntry>;
}

export const emptyJournal = (): Journal => ({ entries: {} });

/** Which bank skills and topics train the same idea as a diagnosis type. `unknown` is never journaled. */
const TRAINS: Record<string, { skills?: string[]; topics?: Problem["topic"][] }> = {
  sign_error: { skills: ["signs", "distribution"] },
  arithmetic_slip: { skills: ["like terms", "signs"], topics: ["algebra"] },
  distribution_error: { skills: ["distribution", "FOIL"] },
  exponent_rule_error: { skills: ["exponent rules"] },
  fraction_error: { skills: ["fractions", "common denominator", "cancelling"] },
  dropped_term: { skills: ["like terms", "distribution"], topics: ["algebra"] },
  power_rule_error: { skills: ["power rule", "negative exponents"] },
  missing_chain_rule: { skills: ["chain rule", "u-substitution"] },
  product_rule_error: { skills: ["product rule"] },
  quotient_rule_error: { skills: ["quotient rule"] },
  trig_derivative_error: { skills: ["trig derivatives", "trig integrals"] },
  exp_log_error: { skills: ["exponential derivatives", "log derivatives", "exponential integrals", "log integrals"] },
  integration_error: { topics: ["integrals"] },
  invalid_equation_step: { skills: ["linear equations", "distribution"], topics: ["equations"] },
  lost_solution: { skills: ["zero product", "factoring", "quadratics"] },
  extraneous_solution: { skills: ["extraneous solutions", "radical equations", "squaring", "excluded values"] },
};

export function isJournaled(type: string): boolean {
  return type in TRAINS;
}

export function recordMistake(j: Journal, type: string, label: string, problem: Problem, now: number): Journal {
  if (!isJournaled(type)) return j;
  const prev = j.entries[type];
  const skills = Array.from(new Set([...(prev?.skills ?? []), ...(problem.skills ?? [])])).slice(0, 8);
  const entry: JournalEntry = {
    type,
    label,
    count: (prev?.count ?? 0) + 1,
    firstSeen: prev?.firstSeen ?? now,
    lastSeen: now,
    box: 0,
    due: now + INTERVAL_DAYS[0]! * DAY,
    repaired: prev?.repaired ?? 0,
    transferred: prev?.transferred ?? 0,
    problemIds: Array.from(new Set([...(prev?.problemIds ?? []), problem.id])).slice(-12),
    skills,
    notes: prev?.notes ?? [],
  };
  return { entries: { ...j.entries, [type]: entry } };
}

export function addNote(j: Journal, type: string, text: string): Journal {
  const e = j.entries[type];
  const t = text.trim().slice(0, 240);
  if (!e || !t) return j;
  return { entries: { ...j.entries, [type]: { ...e, notes: [...e.notes, t].slice(-3) } } };
}

export function markRepaired(j: Journal, type: string): Journal {
  const e = j.entries[type];
  return e ? { entries: { ...j.entries, [type]: { ...e, repaired: e.repaired + 1 } } } : j;
}

/** A clean solve of a problem that trains this type. Only counts as transfer if it is a different problem than where it happened. */
export function markTransfer(j: Journal, type: string, problem: Problem, now: number): Journal {
  const e = j.entries[type];
  if (!e || e.problemIds.includes(problem.id) || !trains(type, problem)) return j;
  const box = Math.min(e.box + 1, INTERVAL_DAYS.length - 1);
  return { entries: { ...j.entries, [type]: { ...e, box, transferred: e.transferred + 1, due: now + INTERVAL_DAYS[box]! * DAY } } };
}

export function trains(type: string, p: Problem): boolean {
  const t = TRAINS[type];
  if (!t) return false;
  return !!(t.skills?.some((s) => p.skills?.includes(s)) || t.topics?.includes(p.topic));
}

export type Status = "due" | "later" | "steady";

export function statusOf(e: JournalEntry, now: number): Status {
  if (e.due <= now) return "due";
  return e.box >= INTERVAL_DAYS.length - 1 ? "steady" : "later";
}

export function dueEntries(j: Journal, now: number): JournalEntry[] {
  return Object.values(j.entries)
    .filter((e) => e.due <= now)
    .sort((a, b) => a.due - b.due);
}

export function allEntries(j: Journal): JournalEntry[] {
  return Object.values(j.entries).sort((a, b) => b.lastSeen - a.lastSeen);
}

export function daysUntil(e: JournalEntry, now: number): number {
  return Math.max(0, Math.ceil((e.due - now) / DAY));
}

/** Pick a practice problem for a mistake type: trains the idea, not the one it happened on, prefers unsolved and similar difficulty. */
export function suggestProblem(e: JournalEntry, bank: Problem[], solved: Set<string>, currentId: string | null): Problem | null {
  const home = bank.filter((p) => e.problemIds.includes(p.id));
  const homeDiff = home.length ? Math.max(...home.map((p) => p.difficulty)) : 2;
  const pool = bank.filter((p) => p.id !== currentId && !e.problemIds.includes(p.id) && trains(e.type, p));
  if (pool.length === 0) return null;
  const score = (p: Problem) => (solved.has(p.id) ? 10 : 0) + Math.abs(p.difficulty - homeDiff);
  return [...pool].sort((a, b) => score(a) - score(b) || a.id.localeCompare(b.id))[0]!;
}

/** The next problem after a success: same topic, not solved yet, one step up in difficulty when possible. */
export function nextProblem(current: Problem, bank: Problem[], solved: Set<string>): Problem | null {
  const rest = bank.filter((p) => p.id !== current.id && p.topic === current.topic && !solved.has(p.id));
  if (rest.length === 0) return bank.find((p) => p.id !== current.id && !solved.has(p.id)) ?? null;
  const want = Math.min(3, current.difficulty + 1);
  const score = (p: Problem) => Math.abs(p.difficulty - want) * 2 + (p.difficulty < current.difficulty ? 1 : 0);
  return [...rest].sort((a, b) => score(a) - score(b) || a.id.localeCompare(b.id))[0]!;
}

// ---------- storage ----------

export function loadJournal(): Journal {
  try {
    const raw = localStorage.getItem(JOURNAL_KEY);
    if (!raw) return emptyJournal();
    const o = JSON.parse(raw) as Journal;
    return o && typeof o === "object" && o.entries && typeof o.entries === "object" ? o : emptyJournal();
  } catch {
    return emptyJournal();
  }
}

export function saveJournal(j: Journal): void {
  try {
    localStorage.setItem(JOURNAL_KEY, JSON.stringify(j));
  } catch {
    /* private mode or full: the journal is a convenience, never an error */
  }
}

export function loadSolved(): Set<string> {
  try {
    const raw = localStorage.getItem(SOLVED_KEY);
    const a = raw ? (JSON.parse(raw) as unknown) : [];
    return new Set(Array.isArray(a) ? a.filter((x): x is string => typeof x === "string") : []);
  } catch {
    return new Set();
  }
}

export function saveSolved(s: Set<string>): void {
  try {
    localStorage.setItem(SOLVED_KEY, JSON.stringify([...s]));
  } catch {
    /* ignore */
  }
}
