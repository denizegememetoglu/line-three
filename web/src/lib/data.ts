import type { DemoCase, Problem } from "../engine/types";
import fallback from "../data/fallback-problems.json";

const base = import.meta.env.BASE_URL;

function isProblem(p: unknown): p is Problem {
  if (!p || typeof p !== "object") return false;
  const o = p as Record<string, unknown>;
  return typeof o.id === "string" && typeof o.prompt === "string" && typeof o.topic === "string" && typeof o.type === "string";
}

async function fetchJson(path: string): Promise<unknown> {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), 8000);
  try {
    const r = await fetch(`${base}${path}`, { signal: ctl.signal });
    if (!r.ok) return null;
    return await r.json();
  } catch {
    return null;
  } finally {
    clearTimeout(t);
  }
}

export async function loadProblems(): Promise<{ problems: Problem[]; fromFallback: boolean }> {
  const data = await fetchJson("data/problems.json");
  if (Array.isArray(data)) {
    const ok = data.filter(isProblem);
    if (ok.length > 0) return { problems: ok, fromFallback: false };
  }
  return { problems: fallback as Problem[], fromFallback: true };
}

export async function loadDemoCases(): Promise<DemoCase[]> {
  const data = await fetchJson("data/demo_cases.json");
  if (!Array.isArray(data)) return [];
  return data.filter(
    (d): d is DemoCase =>
      !!d && typeof d === "object" && typeof d.id === "string" && typeof d.problem_id === "string" && Array.isArray(d.steps),
  );
}
