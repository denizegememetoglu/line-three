import { useCallback, useEffect, useReducer, useRef, useState } from "react";
import type { CheckResult, ProbeResult, Problem } from "../engine/types";
import type { LoadStage } from "../engine/types";
import { buildBoard, givenPlain, startX, type Board as Model } from "../lib/board";
import { css, FLAT } from "../lib/colour";
import { getEngine } from "../lib/engine";
import { canAsk, missText, newGuess, pickLine, proofText, type Guess } from "../lib/guess";
import { usePreview } from "../lib/hooks";
import { isJournaled } from "../lib/journal";
import { idsOfNonEmpty, initialSteps, stepsReducer, stepTexts } from "../lib/steps";
import { announcement, hasPowerTower, markedHint, NAMED_CONFIDENCE, promptMath, TYPE_LABEL, unmark } from "../lib/view";
import type { AiSettings } from "../ai/provider";
import { Board, claimColour, type Phase } from "./Board";
import { CheatSheet } from "./CheatSheet";
import { Editor, MathKeys, newHandle, type Flag } from "./Editor";
import { Marked } from "./Marked";
import { MathView } from "./MathView";
import { Say } from "./Say";
import { ScanButton } from "./ScanButton";
import { Screen, type Nav } from "./Screen";
import { XBar } from "./XBar";

/** A fresh attempt to put on screen. A new nonce replaces what is there. */
export interface Load {
  nonce: number;
  lines: string[];
  autoCheck: boolean;
}

export const BLANK = ["", "", ""];

interface Checked {
  texts: string[];
  ids: number[];
  result: CheckResult;
  board: Model | null;
  guess: Guess;
  /** hints showing, and the text of each one fetched so far */
  level: number;
  hints: string[];
  probe: ProbeResult | null;
  pos: number;
}

interface Props {
  nav: Nav;
  active: boolean;
  problem: Problem;
  load: Load;
  ready: boolean;
  stage: LoadStage;
  stageText: string;
  ask: boolean;
  onAskOff: () => void;
  announce: (msg: string) => void;
  /** journal bookkeeping once a verdict is on screen; returns the slips repaired in this attempt */
  record: (problem: Problem, result: CheckResult) => string[];
  onReflect: (type: string, text: string) => void;
  onFound: (problem: Problem, texts: string[], found: boolean) => void;
  suggestion: { label: string; title: string; open: () => void } | null;
  next: (() => void) | null;
  onChangeProblem: (tab: "bank" | "custom") => void;
  ai: AiSettings;
  onOpenSettings: () => void;
  onTalk: (problem: Problem, lines: string[], result: CheckResult) => void;
  onCopy: (problem: Problem, lines: string[]) => void;
  copyLabel: string;
}

const EXPRESSIONS = ["simplify", "expand", "factor"];

export function OwnView(props: Props) {
  const { nav, active, problem, load, ready, stage, ask, announce, record } = props;
  const failed = stage === "error";
  const [steps, dispatch] = useReducer(stepsReducer, BLANK, initialSteps);
  const [checked, setChecked] = useState<Checked | null>(null);
  const [onBoard, setOnBoard] = useState(false);
  const [queued, setQueued] = useState(false);
  const [busy, setBusy] = useState(false);
  const [nudge, setNudge] = useState<string | null>(null);
  const [typing, setTyping] = useState(false);
  const [cheat, setCheat] = useState(false);
  const [repaired, setRepaired] = useState<string[]>([]);
  const handle = useRef(newHandle());
  const auto = useRef(false);
  /** bumps whenever what is being checked is replaced, so late engine answers are dropped */
  const run = useRef(0);

  useEffect(() => {
    run.current++;
    dispatch({ type: "reset", texts: load.lines });
    setChecked(null);
    setOnBoard(false);
    setQueued(false);
    setBusy(false);
    setNudge(null);
    setRepaired([]);
    auto.current = load.autoCheck;
  }, [load]);

  const texts = stepTexts(steps);
  const math = promptMath(problem) ?? "";
  const prompt = usePreview(math, problem.var || "x", ready);

  const check = useCallback(async () => {
    const texts = stepTexts(steps);
    const ids = idsOfNonEmpty(steps);
    if (texts.length === 0) {
      setNudge("Write at least one line first.");
      announce("Write at least one line first.");
      return;
    }
    setNudge(null);
    // typed before Pyodide finished: keep the request and run it when the engine is ready
    if (!ready) {
      if (!failed) {
        setQueued(true);
        announce("Loading the checker. Your lines will be checked as soon as it is ready.");
      }
      return;
    }
    setQueued(false);
    setBusy(true);
    const mine = ++run.current;
    const engine = getEngine();
    const variable = problem.var || "x";
    try {
      const result = await engine.check(problem, texts, 1);
      let board: Model | null = null;
      if (result.final_status !== "unparseable") {
        const [promptTex, ...latex] = await Promise.all(
          [math, ...texts].map((t) => engine.preview(t, variable).then((r) => (r.ok ? r.latex : ""))),
        );
        const numbers = EXPRESSIONS.includes(problem.type) && !hasPowerTower([math, ...texts]);
        const values = numbers ? await engine.values(problem, texts).catch(() => null) : null;
        board = buildBoard(problem, texts, latex, promptTex || givenPlain(problem), result, values);
      }
      if (mine !== run.current) return;
      const asking = ask && canAsk(result, texts.length);
      setChecked({
        texts,
        ids,
        result,
        board,
        guess: asking ? newGuess() : { done: true, found: false, misses: [] },
        level: 0,
        hints: result.hint ? [markedHint(result)!] : [],
        probe: null,
        pos: board ? startX(board) : 0,
      });
      setOnBoard(!!board);
      // the journal waits for the reveal, so it cannot give the mistake away
      if (!asking) setRepaired(record(problem, result));
      const bad = result.first_error_index;
      if (result.final_status === "incorrect" && bad !== null && !hasPowerTower([math, ...texts]))
        void engine
          .probe(problem, texts, bad)
          .then((probe) => mine === run.current && setChecked((c) => c && { ...c, probe }))
          .catch(() => undefined);
      announce(asking ? "One of your lines is wrong. Pick the first one, or choose Show me." : announcement(result, (i) => i + 1));
    } catch (e) {
      if (mine !== run.current) return;
      setNudge(e instanceof Error ? e.message : "The checker hit a problem.");
      announce("The checker hit a problem.");
    } finally {
      if (mine === run.current) setBusy(false);
    }
  }, [steps, problem, math, ready, failed, ask, announce, record]);

  // share links check themselves, and so does a check asked for while the engine was loading
  useEffect(() => {
    if (ready && (queued || (auto.current && stepTexts(steps).length > 0))) {
      auto.current = false;
      void check();
    }
  }, [ready, queued, steps, check]);

  useEffect(() => {
    if (onBoard) window.scrollTo({ top: 0 });
  }, [onBoard]);

  const result = checked?.result;
  const bad = result?.first_error_index ?? null;
  const guess = checked?.guess;
  const done = !!guess?.done;
  const miss = guess?.misses.at(-1);
  const board = checked?.board ?? null;
  const lineName = (i: number) => `line ${i + 1}`;

  const reveal = (c: Checked, g: Guess) => {
    setChecked({ ...c, guess: g });
    props.onFound(problem, c.texts, g.found);
    setRepaired(record(problem, c.result));
    announce(`${g.found ? "You found it. " : ""}${announcement(c.result, (i) => i + 1)}`);
  };

  const pick = (row: number) => {
    if (!checked || !board || checked.guess.done || bad === null) return;
    const i = row - board.first;
    if (i < 0 || i >= checked.texts.length) return;
    let g = pickLine(checked.guess, bad, i);
    if (g.done) return reveal(checked, g);
    const say = (probe: ProbeResult | null) => announce(missText({ index: i, probe }, bad, (n) => n + 1, lineName));
    g = { ...checked.guess, misses: [...checked.guess.misses.filter((m) => m.index !== i), { index: i, probe: null }] };
    setChecked({ ...checked, guess: g });
    if (i > bad || hasPowerTower([math, ...checked.texts])) return say(null);
    const mine = run.current;
    void getEngine()
      .probe(problem, checked.texts, i)
      .catch(() => null)
      .then((probe) => {
        if (mine !== run.current) return;
        setChecked((c) => c && { ...c, guess: { ...c.guess, misses: c.guess.misses.map((m) => (m.index === i ? { ...m, probe } : m)) } });
        say(probe);
      });
  };

  useEffect(() => {
    if (!active || !onBoard) return;
    const key = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || !/^[1-9]$/.test(e.key) || !board) return;
      if ((e.target as HTMLElement).closest("input, textarea, select, dialog")) return;
      pick(Number(e.key) - 1 + board.first);
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  });

  const hintMore = async (c: Checked) => {
    const level = c.level + 1;
    let text = c.hints[level - 1];
    if (!text) {
      setBusy(true);
      const mine = run.current;
      try {
        text = markedHint(await getEngine().check(problem, c.texts, level)) ?? "";
      } catch {
        text = "";
      }
      if (mine !== run.current) return;
      setBusy(false);
      if (!text) return setNudge("The hint did not arrive. Try again.");
    }
    const hints = [...c.hints];
    hints[level - 1] = text;
    setChecked((prev) => prev && { ...prev, level, hints });
    announce(`Hint ${level}: ${unmark(text)}`);
  };

  const edit = (id?: number) => {
    setOnBoard(false);
    requestAnimationFrame(() => id !== undefined && handle.current.inputs.get(id)?.focus());
  };

  if (!active) return null;

  const dialogs = <CheatSheet open={cheat} onClose={() => setCheat(false)} />;

  if (checked && onBoard && board && result) {
    const c = checked;
    const status = result.final_status;
    const phase: Phase = done ? "right" : miss ? "held" : "before";
    const wrong = status === "incorrect" && bad !== null;
    const late = !!miss && bad !== null && miss.index > bad;
    const title = !done
      ? !miss
        ? "Which line is wrong?"
        : late
          ? "Look higher."
          : `Line ${miss.index + 1} holds.`
      : wrong
        ? `Line ${bad + 1} slipped.`
        : status === "correct"
          ? "All of it holds."
          : "Right so far.";
    let sub = "";
    if (!done) {
      if (!miss) sub = "Pick the first line that goes wrong.";
      else if (late) sub = "It starts before this one.";
      else {
        const text = missText(miss, bad!, (i) => i + 1, lineName);
        sub = text.slice(text.indexOf(".") + 2);
      }
    } else if (status === "correct") sub = "Every line follows, and the answer is finished.";
    else if (status === "incomplete") sub = "Not finished yet. Keep going.";
    else if (guess?.found) sub = "You found it.";

    const notes = result.notes.length > 0 && (
      <ul className="notes" aria-label="Notes">
        {result.notes.map((n, i) => (
          <li key={i}>{n.text}</li>
        ))}
      </ul>
    );
    const talk = (
      <button type="button" className="act" onClick={() => props.onTalk(problem, c.texts, { ...result, hint: unmark(c.hints[Math.max(0, c.level - 1)] ?? "") || result.hint })}>
        Talk it through
      </button>
    );

    return (
      <>
        <Screen
          nav={nav}
          claim={claimColour(board, c.pos)}
          title={
            <h1 className="headline" data-testid="headline">
              {title}
            </h1>
          }
          sub={<p data-testid="sub">{sub}</p>}
          aside={
            !done ? null : (
              <div data-testid="results" data-final-status={status}>
                {wrong && (
                  <Say
                    result={result}
                    proof={board.table ? null : proofText(c.probe, bad + 1, lineName)}
                    gap={board.table?.gap[board.bad!] ?? null}
                    level={c.level}
                    hint={c.level ? (c.hints[c.level - 1] ?? null) : null}
                    variable={problem.var || "x"}
                    ready={ready}
                    busy={busy}
                    takeFocus
                    onHint={() => void hintMore(c)}
                  >
                    {talk}
                    {result.diagnosis && result.diagnosis.confidence >= NAMED_CONFIDENCE && isJournaled(result.diagnosis.type) && (
                      <Reflect key={c.texts.join("\n")} onSave={(t) => props.onReflect(result.diagnosis!.type, t)} />
                    )}
                  </Say>
                )}
                {status === "correct" && (
                  <div data-testid="success-card">
                    {repaired.length > 0 && <p>You fixed the {repaired.join(" and ").toLowerCase()} yourself. It is in your journal.</p>}
                    {props.suggestion && (
                      <p>
                        {props.suggestion.label} came up before.{" "}
                        <button type="button" className="act" onClick={props.suggestion.open}>
                          Try {props.suggestion.title}
                        </button>
                      </p>
                    )}
                  </div>
                )}
                {status === "incomplete" && (
                  <div data-testid="incomplete-card">
                    {result.hint && (
                      <p>
                        <Marked text={markedHint(result)!} variable={problem.var || "x"} ready={ready} />
                      </p>
                    )}
                    <div className="say-actions">{talk}</div>
                  </div>
                )}
                {notes}
              </div>
            )
          }
          dock={
            <>
              {done && board.table && <XBar table={board.table} pos={c.pos} onPos={(pos) => setChecked((p) => p && { ...p, pos })} />}
              {!done && <p className="dock-note">Click a line, or press its number.</p>}
              <div className="dock-actions">
                <button type="button" className="btn btn-ghost" data-testid="copy-link" onClick={() => props.onCopy(problem, c.texts)}>
                  {props.copyLabel}
                </button>
                {!done ? (
                  <>
                    <button type="button" className="btn btn-ghost" onClick={() => edit()}>
                      Edit lines
                    </button>
                    <button
                      type="button"
                      className="btn btn-ghost"
                      onClick={() => {
                        props.onAskOff();
                        reveal(c, { ...c.guess, done: true });
                      }}
                    >
                      Don't ask again
                    </button>
                    <button type="button" className="btn" onClick={() => reveal(c, { ...c.guess, done: true })}>
                      Show me
                    </button>
                  </>
                ) : (
                  <>
                    <button type="button" className={`btn ${wrong ? "" : "btn-ghost"}`} data-testid="edit-lines" onClick={() => edit(wrong ? c.ids[bad] : undefined)}>
                      {wrong ? `Fix line ${bad + 1}` : "Edit lines"}
                    </button>
                    {!wrong && status === "correct" && props.next && (
                      <button type="button" className="btn" onClick={props.next} data-testid="next-problem">
                        Next problem
                      </button>
                    )}
                  </>
                )}
              </div>
            </>
          }
        >
          <Board key={run.current} board={board} phase={phase} pos={c.pos} held={miss ? miss.index + board.first : null} onPick={done || !wrong ? undefined : pick} />
        </Screen>
        {dialogs}
      </>
    );
  }

  // the line flagged by the last check stays marked until it is changed
  let flag: Flag | null = null;
  if (checked && bad !== null && done) {
    const id = checked.ids[bad]!;
    const now = steps.lines.find((l) => l.id === id)?.text.trim();
    if (now === checked.texts[bad]) {
      const unreadable = checked.result.final_status === "unparseable";
      flag = { id, kind: unreadable ? "unparseable" : "wrong", note: unreadable ? "Can't read this line." : "Goes wrong here." };
    }
  }

  const engineLine = !ready && (
    <div data-testid="engine-loading" data-stage={stage}>
      <p role="status">
        {failed ? `${props.stageText} Check your connection. You can keep typing.` : queued ? "Loading the checker, then checking." : "Loading the checker. You can type."}
      </p>
      {failed && (
        <button type="button" className="act" data-testid="engine-retry" onClick={() => getEngine().retry()}>
          Try again
        </button>
      )}
    </div>
  );

  return (
    <>
      <Screen
        nav={nav}
        claim={css(FLAT.same)}
        title={
          <h1 className="headline problem" data-testid="prompt-text">
            <span className="sr-only">{problem.prompt}</span>
            <span aria-hidden="true">
              {TYPE_LABEL[problem.type]}{" "}
              <span className="problem-math">{prompt.status === "ok" ? <MathView latex={prompt.latex} plain={math} /> : math}</span>
            </span>
          </h1>
        }
        sub={
          <p>
            <button type="button" className="act" aria-haspopup="dialog" onClick={() => props.onChangeProblem("bank")}>
              Change problem
            </button>
            <button type="button" className="act" aria-haspopup="dialog" onClick={() => props.onChangeProblem("custom")}>
              Type your own problem
            </button>
          </p>
        }
        aside={
          <>
            {flag?.kind === "unparseable" ? (
              <div data-testid="unparseable-card">
                <h2 className="say-title">I can't read line {bad! + 1}.</h2>
                <p>{result?.steps[bad!]?.detail}</p>
                <button type="button" className="act" onClick={() => setCheat(true)}>
                  Open the syntax guide
                </button>
              </div>
            ) : flag && result ? (
              <div data-testid="fix-card">
                <h2 className="say-title">Fix line {bad! + 1}.</h2>
                <p>
                  <Marked
                    text={(checked!.level ? checked!.hints[checked!.level - 1] : (result.diagnosis?.explanation_marked ?? result.diagnosis?.explanation)) ?? ""}
                    variable={problem.var || "x"}
                    ready={ready}
                  />
                </p>
              </div>
            ) : (
              <p>One step per line, as on paper.</p>
            )}
            {nudge && (
              <p role="alert" className="nudge" data-testid="nudge">
                {nudge}
              </p>
            )}
            {engineLine}
          </>
        }
        dock={
          <>
            <button type="button" className="btn btn-check" data-testid="check-button" disabled={failed || busy || queued} onClick={() => void check()} aria-keyshortcuts="Control+Enter Meta+Enter">
              {busy ? "Checking…" : queued ? "Waiting…" : "Check"}
            </button>
            <button type="button" className="btn btn-ghost" onClick={() => dispatch({ type: "append" })}>
              Add line
            </button>
            <MathKeys typing={typing} handle={handle} lines={steps.lines} dispatch={dispatch} onCheck={() => void check()} onHelp={() => setCheat(true)} />
            <div className="dock-actions">
              <ScanButton
                settings={props.ai}
                onOpenSettings={props.onOpenSettings}
                onLines={(lines) => {
                  run.current++;
                  dispatch({ type: "reset", texts: lines });
                  setChecked(null);
                }}
              />
              <button type="button" className="btn btn-ghost" data-testid="copy-link" disabled={texts.length === 0} onClick={() => props.onCopy(problem, texts)}>
                {props.copyLabel}
              </button>
            </div>
          </>
        }
      >
        <Editor
          lines={steps.lines}
          focusId={steps.focusId}
          variable={problem.var || "x"}
          ready={ready}
          flag={flag}
          handle={handle}
          dispatch={dispatch}
          onCheck={() => void check()}
          onTyping={setTyping}
        />
      </Screen>
      {dialogs}
    </>
  );
}

/** "What were you trying to do?", kept with the mistake in the journal. */
function Reflect({ onSave }: { onSave: (text: string) => void }) {
  const [state, setState] = useState<"off" | "open" | "saved">("off");
  const [words, setWords] = useState("");
  if (state === "saved") return <span>Saved to your journal.</span>;
  if (state === "off")
    return (
      <button type="button" className="act" onClick={() => setState("open")}>
        Say it in your own words
      </button>
    );
  return (
    <form
      className="reflect"
      onSubmit={(e) => {
        e.preventDefault();
        if (!words.trim()) return;
        onSave(words);
        setState("saved");
      }}
    >
      <label htmlFor="reflect-input">What were you doing on this line?</label>
      <input id="reflect-input" className="field" value={words} onChange={(e) => setWords(e.target.value)} maxLength={240} autoComplete="off" autoFocus />
      <button type="submit" className="btn" disabled={!words.trim()}>
        Save
      </button>
    </form>
  );
}
