import { usePreview } from "../lib/hooks";
import { MathView } from "./MathView";

/** Feedback text whose maths the engine marks with backticks: typeset when it can be read, code when not. */
export function Marked({ text, variable, ready }: { text: string; variable: string; ready: boolean }) {
  return text.split("`").map((part, i) => (i % 2 ? <Maths key={i} text={part} variable={variable} ready={ready} /> : part));
}

function Maths({ text, variable, ready }: { text: string; variable: string; ready: boolean }) {
  const pv = usePreview(text, variable, ready, 0);
  return pv.status === "ok" ? <MathView latex={pv.latex} plain={text} className="inline-math" /> : <code className="inline-math">{text}</code>;
}
