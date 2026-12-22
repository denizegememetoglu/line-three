// The reveal: wait 120 ms, travel 520 ms with cubic-bezier(.6,0,.2,1) to 7% past, settle in 180 ms.
export const REVEAL_MS = 820;

function ease(t: number): number {
  const f = (a: number, b: number, u: number) => 3 * a * u * (1 - u) ** 2 + 3 * b * u * u * (1 - u) + u ** 3;
  let lo = 0;
  let hi = 1;
  for (let k = 0; k < 24; k++) {
    const m = (lo + hi) / 2;
    if (f(0.6, 0.2, m) < t) lo = m;
    else hi = m;
  }
  return f(0, 1, lo);
}

export function pull(ms: number): number {
  if (ms <= 120) return 0;
  if (ms <= 640) return 1.07 * ease((ms - 120) / 520);
  if (ms < REVEAL_MS) return 1.07 - 0.07 * (1 - (1 - (ms - 640) / 180) ** 2);
  return 1;
}

export const reducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Calls `step` with the elapsed time each frame until `ms` has passed. Returns a cancel function. */
export function run(ms: number, step: (elapsed: number) => void): () => void {
  const start = performance.now();
  let frame = requestAnimationFrame(function next(now) {
    const elapsed = Math.max(0, Math.min(ms, now - start));
    step(elapsed);
    if (elapsed < ms) frame = requestAnimationFrame(next);
  });
  return () => cancelAnimationFrame(frame);
}
