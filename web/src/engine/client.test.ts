import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// Stand-in for the Pyodide worker: records messages and lets a test answer them.
class FakeWorker {
  static all: FakeWorker[] = [];
  onmessage: ((ev: MessageEvent) => void) | null = null;
  onerror: ((ev: ErrorEvent) => void) | null = null;
  sent: Array<{ id?: number; fn?: string; type?: string }> = [];
  terminated = false;
  constructor() {
    FakeWorker.all.push(this);
  }
  postMessage(m: { id?: number; fn?: string; type?: string }) {
    this.sent.push(m);
  }
  terminate() {
    this.terminated = true;
  }
  ready() {
    this.onmessage?.({ data: { type: "progress", stage: "ready", text: "Ready", pct: 100 } } as MessageEvent);
  }
  reply(fn: string, result: unknown) {
    const id = this.sent.find((m) => m.fn === fn)?.id;
    this.onmessage?.({ data: { id, ok: true, result } } as MessageEvent);
  }
}

describe("EngineClient timeouts", () => {
  beforeEach(() => {
    FakeWorker.all = [];
    vi.stubGlobal("Worker", FakeWorker);
    vi.useFakeTimers();
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it("restarts the worker when the call it is running gets stuck", async () => {
    const { EngineClient } = await import("./client");
    const client = new EngineClient(1_000, 60_000);
    FakeWorker.all[0].ready();
    const call = client.call("info", {});
    const failed = expect(call).rejects.toThrow(/took too long/);
    await vi.advanceTimersByTimeAsync(1_001);
    await failed;
    expect(FakeWorker.all[0].terminated).toBe(true);
    expect(FakeWorker.all).toHaveLength(2);
  });

  it("does not restart when a call only waited behind a slower one", async () => {
    const { EngineClient } = await import("./client");
    const client = new EngineClient(5_000, 60_000);
    const worker = FakeWorker.all[0];
    worker.ready();
    const slow = client.call("info", {});
    await vi.advanceTimersByTimeAsync(0);
    const queued = client.call("preview", { text: "x", var: "x" }, 1_000);
    const busy = expect(queued).rejects.toThrow(/still busy/);
    await vi.advanceTimersByTimeAsync(1_001);
    await busy;
    expect(worker.terminated).toBe(false);
    worker.reply("info", { name: "line-three-engine", version: "1.1.0", sympy: "1.14.0" });
    await expect(slow).resolves.toMatchObject({ version: "1.1.0" });
    expect(FakeWorker.all).toHaveLength(1);
  });
});
