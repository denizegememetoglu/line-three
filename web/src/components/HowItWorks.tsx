import type { ReactNode } from "react";
import heldout from "../../../eval/heldout/results/summary.json";
import guard from "../../../eval/guard/results/summary.json";
import type { EngineInfo } from "../engine/types";
import { Dialog } from "./Dialog";

// Read from the result files in eval/, so these cannot drift from what was measured.
const h = heldout.overall;
const types = Object.entries(heldout.by_type)
  .map(([name, t]) => ({ name, pct: t.diagnosis_exact_pct }))
  .sort((a, b) => a.pct - b.pct);
const PLURAL: Record<string, string> = {
  simplify: "simplifying",
  expand: "expanding",
  factor: "factoring",
  solve: "equations",
  derivative: "derivatives",
  integral: "integrals",
};
const missedUnfinished = Math.round((h.n_incomplete * (100 - h.incomplete_detection_pct)) / 100);

const RESULTS: [value: string, text: ReactNode][] = [
  [`${h.localization_pct}%`, `of ${h.n_incorrect} wrong attempts had the first wrong line found. Comparing each line with the one before makes this close to certain by design.`],
  [`${h.diagnosis_exact_pct}%`, `of the time the mistake was named correctly, ${h.diagnosis_with_alt_pct}% counting other fair names.`],
  [`${h.false_alarms} of ${h.n_correct}`, "correct solutions were marked wrong."],
  [`${guard.leaky_blocked} of ${guard.n_leaky}`, "tutor replies that state the answer were blocked, on the templates the guard was built with."],
];

const MISSES = [
  `The name is weakest on ${PLURAL[types[0]!.name]} (${types[0]!.pct}% right) and ${PLURAL[types[1]!.name]} (${types[1]!.pct}%).`,
  `${missedUnfinished} of ${h.n_incomplete} unfinished attempts were called finished.`,
  `${guard.safe_blocked} of ${guard.n_safe} harmless tutor replies was blocked.`,
];

export function HowItWorks({ open, onClose, info }: { open: boolean; onClose: () => void; info: EngineInfo | null }) {
  return (
    <Dialog open={open} onClose={onClose} title="How it works" wide>
      <ol className="steps">
        <li>You write one step per line.</li>
        <li>SymPy, a computer algebra system, compares each line with the one before it. No language model judges your maths.</li>
        <li>You guess the first wrong line. Then you get the likely mistake and up to three hints without the answer.</li>
      </ol>
      <p>It all runs in this browser. Nothing you type leaves the page unless you add your own AI key.</p>

      <section aria-labelledby="know-heading" data-testid="how-we-know">
        <h3 id="know-heading" className="say-title">
          How we know
        </h3>
        <p>
          Held-out set: {h.n} attempts written by an AI agent that could not see the checker's code, measured on engine {heldout.engine.version}. It was run once
          as a test during engine work, so it is not perfectly sealed.
        </p>
        <dl className="figures">
          {RESULTS.map(([value, text]) => (
            <div key={value}>
              <dt>{value}</dt>
              <dd>{text}</dd>
            </div>
          ))}
        </dl>
        <h4>Known misses</h4>
        <ul>
          {MISSES.map((m) => (
            <li key={m}>{m}</li>
          ))}
        </ul>
        <p>
          <strong>No classroom study has been run yet.</strong> The attempts imitate student work, so these numbers show what the checker recognises, not
          whether anyone learns more.
        </p>
      </section>
      {info && (
        <p className="text-fg2" data-testid="engine-info">
          Engine {info.version}, SymPy {info.sympy}.
        </p>
      )}
    </Dialog>
  );
}
