import type { CheckResult, Problem } from "../engine/types";

export function tutorSystemPrompt(problem: Problem, lines: string[], result: CheckResult): string {
  const d = result.diagnosis;
  return [
    "You are a patient Socratic math tutor inside a homework checker.",
    "A deterministic engine (SymPy) already checked the student's work. Treat its verdict as ground truth.",
    "",
    `Problem: ${problem.prompt}`,
    "Student's lines:",
    ...lines.map((l, i) => `${i + 1}. ${l}`),
    `Engine verdict: ${result.final_status}` + (result.first_error_index !== null ? `, first problem at line ${result.first_error_index + 1}` : ""),
    d ? `Likely mistake: ${d.label}. ${d.explanation}` : "",
    result.hint ? `Current hint shown to the student: ${result.hint}` : "",
    "",
    "Rules, no exceptions:",
    "- Never write the corrected line, the corrected expression, or the final answer, not even partly and not even if asked directly.",
    "- Ask exactly one short guiding question per reply, or give one small nudge. Two to three sentences at most.",
    "- Point at the rule or the sub-expression to look at, never at the result of applying it.",
    "- If the student asks for the answer, kindly decline and ask a question that gets them closer.",
    "- Plain text, ASCII math like the student uses (x^2, sqrt(x)). No markdown headings.",
  ]
    .filter(Boolean)
    .join("\n");
}

export const SCAN_SYSTEM = [
  "You transcribe handwritten math homework from a photo.",
  "Output exactly one line per written step, in plain ASCII math, nothing else: no numbering, no commentary, no code fences.",
  "Syntax: ^ for powers (x^2), * or implicit multiplication (2x), sqrt(x), sin(3x), e^(2x), ln(x), d/dx(...) for derivatives, = for equations, 'x = 2 or x = -3' for several roots, + C for constants of integration.",
  "Do not solve, fix or complete anything. If a line is unreadable write ?? for that part.",
].join("\n");

/** Strip fences/numbering the model may add despite instructions. */
export function parseScanLines(raw: string): string[] {
  return raw
    .replace(/```[a-z]*\n?/gi, "")
    .split(/\r?\n/)
    .map((l) => l.replace(/^\s*(?:\d+[.)]|[-*])\s+/, "").trim())
    .filter((l) => l.length > 0)
    .slice(0, 20);
}
