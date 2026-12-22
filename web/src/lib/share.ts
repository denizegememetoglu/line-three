// Shareable attempts: the problem (bank id or custom problem) plus the student's lines, packed into the URL hash.
// Format: "#s1=<base64url(JSON)>". The "s1" prefix is the version, so the payload can change later without breaking old links.
// JSON shape: {"i": "<bank id>"} or {"t": "<type>", "e": "<custom expression or equation>"}, plus {"l": ["line", ...]}.
import type { Problem, ProblemType } from "../engine/types";
import { MAX_LINES } from "./steps";
import { buildCustomProblem } from "./view";

export const SHARE_PREFIX = "s1=";
export const MAX_LINE_LEN = 300;
const TYPES: ProblemType[] = ["simplify", "expand", "factor", "solve", "derivative", "integral"];

export interface SharedAttempt {
  problem: Problem;
  lines: string[];
}

interface Payload {
  i?: string;
  t?: string;
  e?: string;
  l: string[];
}

function toB64Url(s: string): string {
  const bytes = new TextEncoder().encode(s);
  let bin = "";
  bytes.forEach((b) => (bin += String.fromCharCode(b)));
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function fromB64Url(s: string): string {
  const b64 = s.replace(/-/g, "+").replace(/_/g, "/");
  const bin = atob(b64 + "=".repeat((4 - (b64.length % 4)) % 4));
  return new TextDecoder("utf-8", { fatal: true }).decode(Uint8Array.from(bin, (c) => c.charCodeAt(0)));
}

/** Hash fragment (without the leading "#") for a problem and the current lines. */
export function encodeAttempt(problem: Problem, lines: string[]): string {
  const clean = lines.slice(0, MAX_LINES).map((l) => l.slice(0, MAX_LINE_LEN));
  const payload: Payload =
    problem.id === "custom" ? { t: problem.type, e: (problem.equation ?? problem.expr ?? "").slice(0, MAX_LINE_LEN), l: clean } : { i: problem.id, l: clean };
  return SHARE_PREFIX + toB64Url(JSON.stringify(payload));
}

/** Parses a location hash. Returns null for anything that is not a valid, known attempt (never throws). */
export function decodeAttempt(hash: string, bank: Problem[]): SharedAttempt | null {
  try {
    const h = hash.replace(/^#/, "");
    if (!h.startsWith(SHARE_PREFIX)) return null;
    const data = JSON.parse(fromB64Url(h.slice(SHARE_PREFIX.length))) as Partial<Payload>;
    if (!data || !Array.isArray(data.l) || !data.l.every((x) => typeof x === "string")) return null;
    const lines = data.l.slice(0, MAX_LINES).map((x) => x.slice(0, MAX_LINE_LEN));
    let problem: Problem | null = null;
    if (typeof data.i === "string") problem = bank.find((p) => p.id === data.i) ?? null;
    else if (typeof data.t === "string" && typeof data.e === "string" && TYPES.includes(data.t as ProblemType)) {
      problem = buildCustomProblem(data.t as ProblemType, data.e.slice(0, MAX_LINE_LEN));
    }
    return problem ? { problem, lines: lines.length ? lines : [""] } : null;
  } catch {
    return null;
  }
}

export function shareUrl(problem: Problem, lines: string[], loc: Pick<Location, "origin" | "pathname" | "search"> = location): string {
  return `${loc.origin}${loc.pathname}${loc.search}#${encodeAttempt(problem, lines)}`;
}
