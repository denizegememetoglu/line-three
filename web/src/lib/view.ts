import type { CheckResult, Problem, ProblemType } from "../engine/types";

/** One short sentence for the aria-live region. `lineNo` maps compact index to the visible 1-based line number. */
export function announcement(result: CheckResult, lineNo: (compactIndex: number) => number): string {
  const idx = result.first_error_index;
  switch (result.final_status) {
    case "correct":
      return "All lines check out. The solution is correct.";
    case "incomplete":
      return "Every line is valid, but the solution is not finished yet.";
    case "unparseable":
      return idx === null ? "A line could not be read." : `Line ${lineNo(idx)} could not be read.`;
    case "incorrect": {
      const d = result.diagnosis;
      const what = d?.label && d.confidence >= NAMED_CONFIDENCE ? `: ${d.label.toLowerCase()}` : "";
      return idx === null ? "Something looks wrong." : `Line ${lineNo(idx)} looks wrong${what}`;
    }
  }
}

export const TYPE_LABEL: Record<ProblemType, string> = {
  simplify: "Simplify",
  expand: "Expand",
  factor: "Factor",
  solve: "Solve",
  derivative: "Differentiate",
  integral: "Integrate",
};

const TOPIC_OF: Record<ProblemType, Problem["topic"]> = {
  simplify: "algebra",
  expand: "algebra",
  factor: "algebra",
  solve: "equations",
  derivative: "derivatives",
  integral: "integrals",
};

export function buildCustomProblem(type: ProblemType, text: string): Problem | null {
  const t = text.trim();
  if (!t) return null;
  const isEq = type === "solve";
  const prompt =
    type === "derivative"
      ? `Differentiate f(x) = ${t}`
      : type === "integral"
        ? `Integrate ${t} dx`
        : type === "solve"
          ? `Solve ${t}`
          : `${TYPE_LABEL[type]}: ${t}`;
  return {
    id: "custom",
    topic: TOPIC_OF[type],
    type,
    title: "Custom problem",
    prompt,
    expr: isEq ? null : t,
    equation: isEq ? t : null,
    var: "x",
    difficulty: 1,
  };
}

/** Plain-text math to show inside the prompt line (the part after the verb). */
export function promptMath(p: Problem): string | null {
  return p.equation ?? p.expr;
}

/** Below this the engine names no cause, so nothing is made of its guess at the type. */
export const NAMED_CONFIDENCE = 0.6;

/** The hint with its maths marked, falling back to the plain text. */
export const markedHint = (r: CheckResult): string | null => r.hint_marked ?? r.hint;

/** Marked text as plain text, for speech and for the tutor. */
export const unmark = (text: string) => text.replace(/`/g, "");

/**
 * A tower of three or more powers, such as x^x^x^x. The check answers for it, but the engine's number checks
 * (probe and value_table) do not return, so they are not asked.
 */
export const hasPowerTower = (texts: string[]) => texts.some((t) => /(\^[\s(]*\w+[\s)]*){3}/.test(t.replace(/\*\*/g, "^")));
