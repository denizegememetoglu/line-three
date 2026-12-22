import { useId, useState } from "react";
import type { Problem, ProblemType } from "../engine/types";
import { buildCustomProblem, TYPE_LABEL } from "../lib/view";
import { usePreview } from "../lib/hooks";
import { MathView } from "./MathView";

export function CustomProblemForm({ onUse, ready }: { onUse: (p: Problem) => void; ready: boolean }) {
  const [type, setType] = useState<ProblemType>("simplify");
  const [text, setText] = useState("");
  const id = useId();
  const pv = usePreview(text, "x", ready);
  const isSolve = type === "solve";
  const problem = buildCustomProblem(type, text);
  const canUse = !!problem && pv.status !== "error";

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (problem && canUse) onUse(problem);
      }}
      className="space-y-4"
    >
      <div>
        <label htmlFor={`${id}-type`} className="mb-1 block text-base font-bold">
          What should be done?
        </label>
        <select id={`${id}-type`} className="field" value={type} onChange={(e) => setType(e.target.value as ProblemType)}>
          {(Object.keys(TYPE_LABEL) as ProblemType[]).map((t) => (
            <option key={t} value={t}>
              {TYPE_LABEL[t]}
            </option>
          ))}
        </select>
      </div>
      <div>
        <label htmlFor={`${id}-expr`} className="mb-1 block text-base font-bold">
          {isSolve ? "Equation" : "Expression"}
        </label>
        <input
          id={`${id}-expr`}
          className="field"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={isSolve ? "x^2 - 5x + 6 = 0" : type === "derivative" ? "sin(3x^2)" : "(x + 3)(x - 2)"}
          spellCheck={false}
          autoComplete="off"
          autoCapitalize="off"
          aria-describedby={`${id}-pv`}
        />
        <div id={`${id}-pv`} className="mt-2 min-h-8 text-sm" aria-live="off">
          {pv.status === "ok" && <MathView latex={pv.latex} plain={text} />}
          {pv.status === "error" && <span className="text-warn">{pv.error}</span>}
          {pv.status === "waiting" && <span className="text-fg2">Preview appears when the math engine is ready.</span>}
        </div>
      </div>
      <button type="submit" className="btn w-full" disabled={!canUse}>
        Use this problem
      </button>
    </form>
  );
}
