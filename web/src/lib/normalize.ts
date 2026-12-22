// Forgiving notation: rewrite characters students paste or type from a phone keyboard into the plain
// syntax the engine parser expects. Only unambiguous substitutions, nothing that changes meaning.

const SUP: Record<string, string> = { "²": "^2", "³": "^3", "⁴": "^4", "¹": "^1", "⁰": "^0" };

export function normalizeInput(raw: string): string {
  let s = raw
    .replace(/[−–—]/g, "-")
    .replace(/[×·⋅∙]/g, "*")
    .replace(/÷/g, "/")
    .replace(/[“”]/g, '"')
    .replace(/[⁰¹²³⁴]/g, (c) => SUP[c] ?? c)
    .replace(/π/g, "pi")
    .replace(/√\s*\(/g, "sqrt(")
    .replace(/√\s*([A-Za-z0-9.]+)/g, "sqrt($1)")
    .replace(/√/g, "sqrt");
  s = s.replace(/ /g, " ");
  return s;
}

/** Normalises `value` and maps the caret so typing in the middle of a line does not jump. */
export function normalizeWithCaret(value: string, caret: number): { text: string; caret: number } {
  const text = normalizeInput(value);
  if (text === value) return { text, caret };
  return { text, caret: normalizeInput(value.slice(0, caret)).length };
}

export interface KeySnippet {
  /** short label on the key */
  label: string;
  /** spoken name for assistive tech */
  name: string;
  text: string;
  /** caret position inside `text` after insertion, default: end */
  caret?: number;
}

export const MATH_KEYS: KeySnippet[] = [
  { label: "^", name: "power", text: "^" },
  { label: "x²", name: "squared", text: "^2" },
  { label: "( )", name: "parentheses", text: "()", caret: 1 },
  { label: "a/b", name: "fraction", text: "()/()", caret: 1 },
  { label: "√", name: "square root", text: "sqrt()", caret: 5 },
  { label: "sin", name: "sine", text: "sin()", caret: 4 },
  { label: "cos", name: "cosine", text: "cos()", caret: 4 },
  { label: "ln", name: "natural log", text: "ln()", caret: 3 },
  { label: "eˣ", name: "e to the power", text: "e^()", caret: 3 },
  { label: "π", name: "pi", text: "pi" },
  { label: "=", name: "equals", text: " = " },
  { label: "d/dx", name: "derivative", text: "d/dx()", caret: 5 },
];

/** Pure insertion helper: returns the new value and caret. */
export function insertSnippet(value: string, start: number, end: number, snip: KeySnippet): { text: string; caret: number } {
  const text = value.slice(0, start) + snip.text + value.slice(end);
  return { text, caret: start + (snip.caret ?? snip.text.length) };
}
