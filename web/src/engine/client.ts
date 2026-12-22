import type {
  FnMap,
  FnName,
  LoadStage,
  CheckResult,
  CheckPayload,
  Problem,
  SpoilerResult,
  PreviewResult,
  ProbeResult,
  ValueTable,
  EngineInfo,
  WorkerResponse,
} from "./types";

export interface EngineProgress {
  stage: LoadStage;
  text: string;
  pct: number;
}

type Listener = (p: EngineProgress) => void;

interface Pending {
  resolve: (v: unknown) => void;
  reject: (e: Error) => void;
  timer: ReturnType<typeof setTimeout>;
}

export class EngineClient {
  private worker!: Worker;
  private failed = false;
  private watchdog: ReturnType<typeof setTimeout> | null = null;
  private nextId = 1;
  private pending = new Map<number, Pending>();
  private listeners = new Set<Listener>();
  private readyResolve!: () => void;
  private readyReject!: (e: Error) => void;
  private readyPromise: Promise<void>;
  progress: EngineProgress = { stage: "runtime", text: "Starting", pct: 0 };

  constructor(private timeoutMs = 30_000, private loadTimeoutMs = 150_000) {
    this.readyPromise = Promise.resolve();
    this.boot();
  }

  /** (Re)create the worker and start loading Pyodide. */
  private boot() {
    this.failed = false;
    this.readyPromise = new Promise<void>((res, rej) => {
      this.readyResolve = res;
      this.readyReject = rej;
    });
    this.readyPromise.catch(() => undefined); // avoid unhandled rejection noise
    this.worker = new Worker(new URL("./worker.ts", import.meta.url), { type: "module" });
    this.worker.onmessage = (ev: MessageEvent<WorkerResponse>) => this.onMessage(ev.data);
    this.worker.onerror = (ev) => this.fail(ev.message || "Worker crashed");
    this.worker.postMessage({ type: "init", base: import.meta.env.BASE_URL });
    this.watchdog = setTimeout(() => this.fail("It is taking too long. Check your connection."), this.loadTimeoutMs);
    this.emit({ stage: "runtime", text: "Starting", pct: 0 });
  }

  /** Try loading again after a failure (offline, CDN blocked) without reloading the page. */
  retry() {
    if (!this.failed) return;
    this.worker.terminate();
    this.boot();
  }

  ready(): Promise<void> {
    return this.readyPromise;
  }

  subscribe(fn: Listener): () => void {
    this.listeners.add(fn);
    fn(this.progress);
    return () => {
      this.listeners.delete(fn);
    };
  }

  private emit(p: EngineProgress) {
    this.progress = p;
    this.listeners.forEach((l) => l(p));
  }

  private fail(msg: string) {
    if (this.watchdog) clearTimeout(this.watchdog);
    if (this.failed) return;
    this.failed = true;
    this.emit({ stage: "error", text: `Could not load the math engine: ${msg}`, pct: 0 });
    this.readyReject(new Error(msg));
    this.pending.forEach((p) => {
      clearTimeout(p.timer);
      p.reject(new Error(msg));
    });
    this.pending.clear();
  }

  private onMessage(m: WorkerResponse) {
    if ("type" in m) {
      if (m.type === "progress") {
        this.emit({ stage: m.stage, text: m.text, pct: m.pct });
        if (m.stage === "ready") {
          if (this.watchdog) clearTimeout(this.watchdog);
          this.readyResolve();
        }
      } else {
        this.fail(m.error);
      }
      return;
    }
    const p = this.pending.get(m.id);
    if (!p) return;
    this.pending.delete(m.id);
    clearTimeout(p.timer);
    if (m.ok) p.resolve(m.result);
    else p.reject(new Error(m.error));
  }

  /**
   * A call ran past its time limit. Python cannot be interrupted inside the worker, so the worker
   * would stay busy with it and every later call would queue behind it: replace the worker instead.
   */
  private restart(reason: string) {
    if (this.watchdog) clearTimeout(this.watchdog);
    this.worker.terminate();
    this.pending.forEach((p) => {
      clearTimeout(p.timer);
      p.reject(new Error(reason));
    });
    this.pending.clear();
    this.boot();
  }

  /** Calls queue until the engine is ready; the timeout only starts once the request is actually sent. */
  async call<K extends FnName>(fn: K, payload: FnMap[K]["payload"], timeoutMs = this.timeoutMs): Promise<FnMap[K]["result"]> {
    await this.readyPromise;
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(id);
        // The worker answers calls one at a time, in order. If an older call is still open, the worker
        // is busy with that one and this call only waited in the queue: the older call's own timer
        // decides whether the worker is stuck.
        if ([...this.pending.keys()].some((k) => k < id)) {
          reject(new Error("The checker is still busy with an earlier request. Please try again."));
          return;
        }
        reject(new Error("This took too long, so I stopped it and restarted the checker. Try smaller numbers or lower powers."));
        this.restart("The checker was restarted. Please try again.");
      }, timeoutMs);
      this.pending.set(id, { resolve: resolve as (v: unknown) => void, reject, timer });
      this.worker.postMessage({ id, fn, payload });
    });
  }

  check(problem: Problem, steps: string[], hintLevel = 1): Promise<CheckResult> {
    const payload: CheckPayload = { problem, steps, hint_level: hintLevel };
    return this.call("check", payload);
  }
  preview(text: string, variable = "x"): Promise<PreviewResult> {
    return this.call("preview", { text, var: variable }, 15_000);
  }
  probe(problem: Problem, steps: string[], index: number): Promise<ProbeResult> {
    return this.call("probe", { problem, steps, index }, 15_000);
  }
  values(problem: Problem, steps: string[]): Promise<ValueTable> {
    return this.call("values", { problem, steps }, 15_000);
  }
  spoiler(problem: Problem, text: string): Promise<SpoilerResult> {
    return this.call("spoiler", { problem, text }, 15_000);
  }
  info(): Promise<EngineInfo> {
    return this.call("info", {}, 15_000);
  }

  terminate() {
    this.worker.terminate();
  }
}
