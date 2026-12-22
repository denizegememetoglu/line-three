import { useEffect, useMemo, useState } from "react";
import type { CheckResult, Problem } from "../engine/types";
import { buildBoard, givenPlain, restates, startX } from "../lib/board";
import { missText, newGuess, pickLine, proofText, type Guess } from "../lib/guess";
import { usePreview } from "../lib/hooks";
import { puzzleAt, type Puzzle } from "../lib/puzzles";
import { announcement, markedHint, promptMath, unmark } from "../lib/view";
import { Board, claimColour, type Phase } from "./Board";
import { Say } from "./Say";
import { Screen, type Nav } from "./Screen";
import { XBar } from "./XBar";

interface Props {
  nav: Nav;
  /** place in the practice sequence */
  index: number;
  onNext: () => void;
  announce: (msg: string) => void;
  onFound: (puzzle: Puzzle, found: boolean) => void;
  ready: boolean;
  onTalk: (problem: Problem, lines: string[], result: CheckResult) => void;
  onCopy: (problem: Problem, lines: string[]) => void;
  copyLabel: string;
}

interface State {
  guess: Guess;
  level: number;
  pos: number;
}

export function PuzzleView({ nav, index, onNext, announce, onFound, ready, onTalk, onCopy, copyLabel }: Props) {
  const puzzle = puzzleAt(index);
  const result = puzzle.results[0]!;
  const first = result.first_error_index!;
  const { problem, lines } = puzzle;
  // the problem row needs its own LaTeX only when line 1 is not the problem written out
  const needsGiven = !restates(problem, lines[0]!);
  const preview = usePreview(needsGiven ? (promptMath(problem) ?? "") : "", problem.var || "x", ready);
  const promptTex = preview.status === "ok" ? preview.latex : "";
  const board = useMemo(
    () => buildBoard(problem, lines, puzzle.latex, promptTex || givenPlain(problem), result, puzzle.table),
    [puzzle, promptTex, problem, lines, result],
  );
  const fresh = (): State => ({ guess: newGuess(), level: 0, pos: startX(board) });
  const [state, setState] = useState<State>(fresh);
  useEffect(() => setState(fresh()), [index]); // eslint-disable-line react-hooks/exhaustive-deps

  const { guess, level, pos } = state;
  const miss = guess.misses.at(-1);
  const phase: Phase = guess.done ? "right" : miss ? "held" : "before";
  const offset = board.first;
  const lineName = (i: number) => `line ${i + 1}`;
  const badLine = first + 1;

  const finish = (next: Guess) => {
    setState((s) => ({ ...s, guess: next }));
    onFound(puzzle, next.found);
    announce(`${next.found ? "You found it. " : ""}${announcement(result, (i) => i + 1)}`);
  };

  const pick = (row: number) => {
    const i = row - offset;
    if (guess.done || i < 0 || i >= lines.length) return;
    let next = pickLine(guess, first, i);
    if (next.done) return finish(next);
    const probe = i < first ? (puzzle.probes[i] ?? null) : null;
    const rest = guess.misses.filter((m) => m.index !== i);
    next = { ...guess, misses: [...rest, { index: i, probe }] };
    setState((s) => ({ ...s, guess: next }));
    announce(missText({ index: i, probe }, first, (n) => n + 1, lineName));
  };

  // number keys pick a line, for a class calling out from the back of the room
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || !/^[1-9]$/.test(e.key)) return;
      if ((e.target as HTMLElement).closest("input, textarea, select, dialog")) return;
      pick(Number(e.key) - 1 + offset);
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  });

  const late = !!miss && miss.index > first;
  const title = guess.done ? `Line ${badLine} slipped.` : !miss ? "Which line is wrong?" : late ? "Look higher." : `Line ${miss.index + 1} holds.`;

  let sub: string;
  if (guess.done) {
    sub = puzzle.lastRight
      ? "The last one still lands on the right answer."
      : first < lines.length - 1
        ? "Everything built on it is off."
        : "";
    if (guess.found) sub = `You found it. ${sub}`;
  } else if (!miss) {
    sub = puzzle.lastRight ? "The answer is right. Pick the line that is not." : "Pick the first line that goes wrong.";
  } else if (late) {
    sub = "It starts before this one.";
  } else {
    const text = missText(miss, first, (i) => i + 1, lineName);
    sub = text.slice(text.indexOf(".") + 2);
  }

  const proof = board.table ? null : proofText(puzzle.probes[first] ?? null, badLine, lineName);
  const claim = claimColour(board, pos);

  return (
    <Screen
      nav={nav}
      claim={claim}
      title={
        <h1 className="headline" data-testid="headline">
          {title}
        </h1>
      }
      sub={
        <p data-testid="sub">
          {sub}
        </p>
      }
      aside={
        guess.done ? (
          <Say
            key={puzzle.id}
            result={result}
            proof={proof}
            gap={board.table?.gap[board.bad!] ?? null}
            level={level}
            hint={level ? markedHint(puzzle.results[level - 1]!) : null}
            variable={problem.var || "x"}
            ready={ready}
            busy={false}
            takeFocus
            onHint={() => {
              setState((s) => ({ ...s, level: s.level + 1 }));
              announce(`Hint ${level + 1}: ${unmark(markedHint(puzzle.results[level]!) ?? "")}`);
            }}
          >
            <button type="button" className="act" onClick={() => onTalk(problem, lines, puzzle.results[Math.max(0, level - 1)]!)}>
              Talk it through
            </button>
          </Say>
        ) : null
      }
      dock={
        guess.done ? (
          <>
            {board.table && <XBar table={board.table} pos={pos} onPos={(p) => setState((s) => ({ ...s, pos: p }))} />}
            <div className="dock-actions">
              <button type="button" className="btn btn-ghost" onClick={() => onCopy(problem, lines)} data-testid="copy-link">
                {copyLabel}
              </button>
              <button type="button" className="btn btn-ghost" onClick={() => setState(fresh())}>
                Again
              </button>
              <button type="button" className="btn" onClick={onNext} data-testid="next-puzzle">
                Next puzzle
              </button>
            </div>
          </>
        ) : (
          <>
            <p className="dock-note">Click a line, or press its number.</p>
            <div className="dock-actions">
              <button type="button" className="btn btn-ghost" onClick={onNext}>
                Skip
              </button>
              <button type="button" className="btn" onClick={() => finish({ ...guess, done: true })}>
                Show me
              </button>
            </div>
          </>
        )
      }
    >
      <Board key={puzzle.id} board={board} phase={phase} pos={pos} held={miss ? miss.index + offset : null} onPick={guess.done ? undefined : pick} />
    </Screen>
  );
}
