import { useEffect, useMemo, useRef, useState } from "react";
import type { DemoCase, Problem, Topic } from "../engine/types";
import { Drawer } from "./Drawer";
import { CustomProblemForm } from "./CustomProblemForm";
import { MathView } from "./MathView";
import { usePreview } from "../lib/hooks";
import { promptMath } from "../lib/view";

const TOPICS: { id: Topic | "all"; label: string }[] = [
  { id: "all", label: "All" },
  { id: "algebra", label: "Algebra" },
  { id: "equations", label: "Equations" },
  { id: "derivatives", label: "Derivatives" },
  { id: "integrals", label: "Integrals" },
];
/** The problem statement with its maths typeset. */
function PromptText({ problem, ready }: { problem: Problem; ready: boolean }) {
  const math = promptMath(problem) ?? "";
  const pv = usePreview(math, problem.var || "x", ready);
  const at = math ? problem.prompt.indexOf(math) : -1;
  if (pv.status !== "ok" || at < 0) return problem.prompt;
  return (
    <>
      {problem.prompt.slice(0, at)}
      <MathView latex={pv.latex} plain={math} />
      {problem.prompt.slice(at + math.length)}
    </>
  );
}

const DIFF_NAME: Record<number, string> = { 1: "Easy", 2: "Medium", 3: "Hard" };

interface Props {
  open: boolean;
  onClose: () => void;
  problems: Problem[];
  selectedId: string;
  solved: Set<string>;
  onSelect: (p: Problem) => void;
  onCustom: (p: Problem) => void;
  mode: "bank" | "custom";
  onMode: (m: "bank" | "custom") => void;
  ready: boolean;
  fromFallback: boolean;
  demos: DemoCase[];
  onDemo: (d: DemoCase) => void;
}

export function ProblemSheet(props: Props) {
  const { open, onClose, problems, selectedId, solved, onSelect, onCustom, mode, onMode, ready, fromFallback, demos, onDemo } = props;
  const [topic, setTopic] = useState<Topic | "all">("all");
  const [q, setQ] = useState("");
  const [tabMistakes, setTabMistakes] = useState(false);
  useEffect(() => {
    if (open) setTabMistakes(false);
  }, [open]);
  const listRef = useRef<HTMLUListElement>(null);
  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase();
    return problems.filter(
      (p) => (topic === "all" || p.topic === topic) && (!needle || `${p.title} ${p.prompt} ${(p.skills ?? []).join(" ")}`.toLowerCase().includes(needle)),
    );
  }, [problems, topic, q]);

  return (
    <Drawer open={open} onClose={onClose} title="Choose a problem">
      <div className="px-5 pt-3">
        <div role="tablist" aria-label="Problem source" className="tab-row">
          {(["bank", "custom", "mistakes"] as const).map((m) => {
            const sel = m === "mistakes" ? false : mode === m;
            return (
              <button
                key={m}
                role="tab"
                type="button"
                id={`tab-${m}`}
                aria-selected={m === "mistakes" ? tabMistakes : sel}
                aria-controls={`panel-${m}`}
                className="tab"
                onClick={() => (m === "mistakes" ? setTabMistakes(true) : (setTabMistakes(false), onMode(m)))}
              >
                {m === "bank" ? "Problem bank" : m === "custom" ? "Write your own" : "Puzzles"}
              </button>
            );
          })}
        </div>
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto px-5 pb-6 pt-4">
        {tabMistakes ? (
          <div role="tabpanel" id="panel-mistakes" aria-labelledby="tab-mistakes">
            <p className="m-0 text-base text-fg2">Each has a mistake students often make.</p>
            <ul className="m-0 mt-3 list-none divide-y-2 divide-rule p-0">
              {demos.map((d) => {
                const p = problems.find((x) => x.id === d.problem_id)!;
                return (
                  <li key={d.id}>
                    <button type="button" className="row-btn" onClick={() => (onDemo(d), onClose())}>
                      <span className="block text-xl font-semibold leading-snug" aria-hidden="true">
                        <PromptText problem={p} ready={ready} />
                      </span>
                      <span className="sr-only">{p.prompt}. </span>
                      <span className="block text-base text-fg2">{d.steps.length} lines</span>
                    </button>
                  </li>
                );
              })}
              {demos.length === 0 && <li className="py-3 text-base text-fg2">No examples loaded.</li>}
            </ul>
          </div>
        ) : mode === "bank" ? (
          <div role="tabpanel" id="panel-bank" aria-labelledby="tab-bank">
            <label className="sr-only" htmlFor="problem-search">
              Search problems
            </label>
            <input id="problem-search" type="search" className="field" placeholder="Search, for example chain rule" value={q} onChange={(e) => setQ(e.target.value)} autoComplete="off" />
            <div role="group" aria-label="Filter by topic" className="tab-row mt-3">
              {TOPICS.map((t) => (
                <button key={t.id} type="button" className="tab" aria-pressed={topic === t.id} onClick={() => setTopic(t.id)}>
                  {t.label}
                </button>
              ))}
            </div>
            <ul
              ref={listRef}
              aria-label="Problems (arrow keys move between problems)"
              className="m-0 mt-2 list-none divide-y-2 divide-rule p-0"
              onKeyDown={(e) => {
                // One tab stop for the whole list (roving tabindex), so keyboard users reach the editor quickly.
                if (e.key !== "ArrowDown" && e.key !== "ArrowUp" && e.key !== "Home" && e.key !== "End") return;
                const items = Array.from(e.currentTarget.querySelectorAll<HTMLButtonElement>("button"));
                const i = items.indexOf(document.activeElement as HTMLButtonElement);
                if (i < 0) return;
                e.preventDefault();
                const next = e.key === "Home" ? 0 : e.key === "End" ? items.length - 1 : Math.max(0, Math.min(items.length - 1, i + (e.key === "ArrowDown" ? 1 : -1)));
                items[next]?.focus();
              }}
            >
              {filtered.length === 0 && <li className="py-3 text-base text-fg2">No problems match. Try another word.</li>}
              {filtered.map((p) => {
                const sel = p.id === selectedId;
                return (
                  <li key={p.id}>
                    <button
                      type="button"
                      data-testid={`problem-${p.id}`}
                      aria-current={sel ? "true" : undefined}
                      tabIndex={sel || (!filtered.some((x) => x.id === selectedId) && p.id === filtered[0]?.id) ? 0 : -1}
                      onClick={() => onSelect(p)}
                      className="row-btn"
                    >
                      <span className="block text-xl font-semibold leading-snug" aria-hidden="true">
                        <PromptText problem={p} ready={ready} />
                      </span>
                      <span className="sr-only">{p.prompt}. </span>
                      <span className="mt-1 flex flex-wrap items-center justify-between gap-x-3 text-[0.9375rem] text-fg2">
                        <span>
                          {p.title}, {DIFF_NAME[p.difficulty]?.toLowerCase()}
                        </span>
                        {solved.has(p.id) && (
                          <strong>Solved</strong>
                        )}
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
            {fromFallback && <p className="mt-3 text-sm text-fg2">Showing the built-in sample problems.</p>}
          </div>
        ) : (
          <div role="tabpanel" id="panel-custom" aria-labelledby="tab-custom">
            <CustomProblemForm onUse={onCustom} ready={ready} />
          </div>
        )}
      </div>
    </Drawer>
  );
}
