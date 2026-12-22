import { useEffect, useState, useSyncExternalStore } from "react";
import type { PreviewResult } from "../engine/types";
import { getEngine } from "./engine";
import type { EngineProgress } from "../engine/client";

export function useEngineProgress(): EngineProgress {
  const engine = getEngine();
  const [p, setP] = useState<EngineProgress>(engine.progress);
  useEffect(() => engine.subscribe(setP), [engine]);
  return p;
}

export type PreviewState =
  | { status: "idle" }
  | { status: "waiting" }
  | { status: "loading"; latex?: string }
  | { status: "ok"; latex: string }
  | { status: "error"; error: string };

const cache = new Map<string, PreviewResult>();

/** Seeds the preview cache with LaTeX the engine produced at build time, so it shows before Pyodide loads. */
export function primePreview(variable: string, text: string, latex: string) {
  cache.set(`${variable}|${text}`, { ok: true, latex, error: null });
}

function fromResult(r: PreviewResult): PreviewState {
  return r.ok ? { status: "ok", latex: r.latex } : { status: "error", error: r.error ?? "I can't read that yet." };
}

/** Debounced engine preview. `ready` gates calls so editing works while Pyodide loads. */
export function usePreview(text: string, variable: string, ready: boolean, delay = 250): PreviewState {
  const [state, setState] = useState<PreviewState>(() => {
    const hit = cache.get(`${variable}|${text.trim()}`);
    return hit ? fromResult(hit) : { status: "idle" };
  });
  useEffect(() => {
    const t = text.trim();
    if (!t) {
      setState({ status: "idle" });
      return;
    }
    const key = `${variable}|${t}`;
    const hit = cache.get(key);
    if (hit) {
      setState(fromResult(hit));
      return;
    }
    if (!ready) {
      setState({ status: "waiting" });
      return;
    }
    let cancelled = false;
    setState((s) => (s.status === "ok" ? { status: "loading", latex: s.latex } : { status: "loading" }));
    const timer = setTimeout(() => {
      getEngine()
        .preview(t, variable)
        .then((r) => {
          cache.set(key, r);
          if (!cancelled) setState(fromResult(r));
        })
        .catch(() => {
          if (!cancelled) setState({ status: "error", error: "Preview is unavailable right now." });
        });
    }, delay);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [text, variable, ready, delay]);
  return state;
}

const mq = typeof window !== "undefined" ? window.matchMedia("(min-width: 1024px)") : null;
export function useIsDesktop(): boolean {
  return useSyncExternalStore(
    (cb) => {
      mq?.addEventListener("change", cb);
      return () => mq?.removeEventListener("change", cb);
    },
    () => mq?.matches ?? true,
    () => true,
  );
}
