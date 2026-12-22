import { useEffect, useRef, useState, type ReactNode } from "react";
import type { CheckResult } from "../engine/types";
import { Marked } from "./Marked";

interface Props {
  result: CheckResult;
  /** a number that shows the line is wrong, when one is safe to say */
  proof: string | null;
  /** the wrong line's distance from the problem when it never changes */
  gap: string | null;
  /** how many hints are showing */
  level: number;
  /** text of the hint at that level, maths marked */
  hint: string | null;
  variable: string;
  ready: boolean;
  busy: boolean;
  onHint: () => void;
  /** move focus here: it replaced the row the student just used */
  takeFocus: boolean;
  children?: ReactNode;
}

/** What kind of slip, in a sentence or two, and the hint ladder. */
export function Say({ result, proof, gap, level, hint, variable, ready, busy, onHint, takeFocus, children }: Props) {
  const title = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (takeFocus) title.current?.focus({ preventScroll: true });
  }, [takeFocus]);
  // A ladder you climb on purpose: the next hint unlocks two seconds after the last one is shown.
  const [settled, setSettled] = useState(true);
  useEffect(() => {
    if (level === 0) return setSettled(true);
    setSettled(false);
    const t = window.setTimeout(() => setSettled(true), 2000);
    return () => window.clearTimeout(t);
  }, [level]);
  const max = result.max_hint_level;
  const why = result.diagnosis?.explanation_marked ?? result.diagnosis?.explanation;
  return (
    <div data-testid="diagnosis-card">
      <h2 ref={title} tabIndex={-1} className="say-title" data-testid="diagnosis-label">
        {result.diagnosis?.label ?? "Something changed"}
      </h2>
      {why && (
        <p data-testid="explanation">
          <Marked text={why} variable={variable} ready={ready} />
        </p>
      )}
      {proof ? <p data-testid="proof">{proof}</p> : gap && level === 0 ? <p className="gap">Always {gap} apart.</p> : null}
      {level > 0 && hint && (
        <p className="hint" data-testid="hint-text">
          <strong>
            Hint {level} of {max}.
          </strong>{" "}
          <Marked text={hint} variable={variable} ready={ready} />
        </p>
      )}
      <div className="say-actions">
        {result.hint && level < max && (
          <button type="button" className="act" data-testid="more-hint" disabled={busy || !settled} onClick={onHint}>
            {level === 0 ? "Hint" : "Another hint"}
          </button>
        )}
        {children}
      </div>
    </div>
  );
}
