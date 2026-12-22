// Types mirror docs/CONTRACT.md. Keep them in sync with the engine.

export type Topic = "algebra" | "equations" | "derivatives" | "integrals";
export type ProblemType = "simplify" | "expand" | "factor" | "solve" | "derivative" | "integral";

export interface Problem {
  id: string;
  topic: Topic;
  type: ProblemType;
  title: string;
  prompt: string;
  expr: string | null;
  equation: string | null;
  var: string;
  difficulty: 1 | 2 | 3;
  reference_steps?: string[];
  answer?: string;
  skills?: string[];
}

export type FinalStatus = "correct" | "incomplete" | "incorrect" | "unparseable";
export type StepStatus = "valid" | "invalid" | "unparseable" | "not_checked" | "restatement";

export interface StepResult {
  index: number;
  input: string;
  latex: string;
  status: StepStatus;
  detail: string;
}

export interface Diagnosis {
  type: string;
  label: string;
  confidence: number;
  explanation: string;
  /** the same text with maths wrapped in backticks */
  explanation_marked?: string;
  focus?: string | null;
}

export interface Note {
  type: string;
  text: string;
}

export interface CheckResult {
  ok: boolean;
  final_status: FinalStatus;
  first_error_index: number | null;
  steps: StepResult[];
  diagnosis: Diagnosis | null;
  hint: string | null;
  hint_marked?: string | null;
  hint_level: number;
  max_hint_level: number;
  notes: Note[];
  elapsed_ms: number;
}

export interface PreviewResult {
  ok: boolean;
  latex: string;
  error: string | null;
}

export interface SpoilerResult {
  spoiler: boolean;
  matches: string[];
}

/** A concrete check of one line against the line above it (engine probe.py). */
export type ProbeResult =
  | { ok: false }
  | { ok: true; kind: "same" | "differ"; above_index: number | null; type: "solutions" }
  | { ok: true; kind: "same" | "differ"; above_index: number | null; type: "root"; x: string }
  | { ok: true; kind: "same" | "differ"; above_index: number | null; type: "value" | "slope"; x: string; above: string; line: string };

/** Every line at the same few x (engine probe.py), for problems where all lines must be equal. */
export type ValueTable =
  | { ok: false }
  | { ok: true; xs: number[]; problem: string[]; lines: string[][]; same: boolean[]; links: boolean[]; gaps: (string | null)[] };

export interface EngineInfo {
  name: string;
  version: string;
  sympy: string;
}

export interface DemoCase {
  id: string;
  problem_id: string;
  title: string;
  steps: string[];
  expected_first_error_index: number | null;
  expected_type: string | null;
  story?: string;
}

export interface CheckPayload {
  problem: Problem;
  steps: string[];
  hint_level: number;
}
export interface PreviewPayload {
  text: string;
  var: string;
}
export interface SpoilerPayload {
  problem: Problem;
  text: string;
}

export interface ProbePayload {
  problem: Problem;
  steps: string[];
  index: number;
}

export interface FnMap {
  values: { payload: { problem: Problem; steps: string[] }; result: ValueTable };
  probe: { payload: ProbePayload; result: ProbeResult };
  check: { payload: CheckPayload; result: CheckResult };
  preview: { payload: PreviewPayload; result: PreviewResult };
  spoiler: { payload: SpoilerPayload; result: SpoilerResult };
  info: { payload: Record<string, never>; result: EngineInfo };
}
export type FnName = keyof FnMap;

export type LoadStage = "runtime" | "sympy" | "engine" | "ready" | "error";

export type WorkerRequest = { [K in FnName]: { id: number; fn: K; payload: FnMap[K]["payload"] } }[FnName];

export type WorkerResponse =
  | { type: "progress"; stage: LoadStage; text: string; pct: number }
  | { type: "error"; error: string }
  | { id: number; ok: true; result: unknown }
  | { id: number; ok: false; error: string };
