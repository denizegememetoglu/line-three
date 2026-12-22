import { useEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import type { Board as Model } from "../lib/board";
import { at, css, FLAT, scaleFor } from "../lib/colour";
import { pull, reducedMotion, REVEAL_MS, run } from "../lib/motion";
import { MathView } from "./MathView";
import { Sign } from "./Sign";
import { useFit } from "./useFit";

export type Phase = "before" | "held" | "right";

interface Props {
  board: Model;
  phase: Phase;
  /** fractional position in board.table.xs */
  pos: number;
  /** row index of the last wrong pick */
  held: number | null;
  /** absent when there is nothing to choose */
  onPick?: (row: number) => void;
}

/** The colour of the unbroken field: what a correct line has at this x. */
export function claimColour(board: Model, pos: number): string {
  const t = board.table;
  if (!t) return css(FLAT.same);
  return css(scaleFor([...t.claim, ...t.num.flat()])(at(t.claim, pos)));
}

/** 0 before the reveal, 1 after it, with the travel in between. */
function useSlip(revealed: boolean): number {
  const [p, setP] = useState(0);
  useEffect(() => {
    if (!revealed) return setP(0);
    if (reducedMotion()) return setP(1);
    return run(REVEAL_MS, (ms) => setP(pull(ms)));
  }, [revealed]);
  return revealed ? p : 0;
}

export function Board({ board, phase, pos, held, onPick }: Props) {
  const { rows, bad, table, first, sign } = board;
  const right = phase === "right";
  const p = useSlip(right);
  const list = useRef<HTMLOListElement>(null);
  useFit(list);
  const scale = useMemo(() => (table ? scaleFor([...table.claim, ...table.num.flat()]) : null), [table]);
  const claim = claimColour(board, pos);
  const i0 = Math.max(0, Math.min((table?.xs.length ?? 1) - 1, Math.round(pos)));

  // A wrong pick: the row shakes once and stays where it was.
  useEffect(() => {
    if (held === null || reducedMotion()) return;
    const el = list.current?.querySelector<HTMLElement>(`[data-row="${held}"]`);
    el?.animate(
      [0, 26, -14, 7, 0].map((x) => ({ transform: `translateX(${x}px)` })),
      { duration: 420, easing: "ease-out" },
    );
  }, [held]);

  return (
    <ol ref={list} className="rows" aria-label="Lines" data-phase={phase} data-settled={right && p === 1 ? "" : undefined}>
      {rows.map((row, i) => {
        const isBad = right && i === bad;
        const unread = right && !table && bad !== null && i > bad;
        const beside = !!table && right && i !== bad && !table.same[i];
        const turned = p > 0.5;

        let bg = claim;
        if (right && table && scale) {
          const q = Math.min(1, Math.max(0, p));
          if (!table.same[i]) bg = css(scale(at(table.claim, pos) * (1 - q) + at(table.num[i]!, pos) * q));
        } else if (right && turned) bg = css(i === bad ? FLAT.ne : unread ? FLAT.unread : FLAT.same);

        const slipped = right && turned && i > 0 && (table ? !table.link[i] : i === bad);
        const showSign = i > 0 && i >= first && !(unread && turned);

        const picked = phase === "held" && held !== null && (i === held || (!!table && i === held - 1));
        const shown = table ? (right && p > 0.35) || picked : (right && turned) || (phase === "held" && i === held);
        let value = "?";
        let word = false;
        if (table && shown) value = table.text[i]![i0]!;
        else if (!table && row.line === null) [value, word] = ["", true];
        else if (!table && shown) [value, word] = [i === bad && right ? "slipped" : unread ? "not checked" : "holds", true];
        const known = value !== "?";

        const kind = row.line === null ? "given" : !right ? "idle" : isBad ? "wrong" : bad !== null && i > bad ? (beside || unread ? "pending" : "valid") : "valid";
        const pickable = !!onPick && !right && row.line !== null;
        const name = row.line === null ? "The problem" : `Line ${row.line}`;
        const status = right ? (isBad ? ", goes wrong here" : unread ? ", not checked" : "") : "";
        const number = table && shown ? `, equals ${value} when x is ${table.xs[i0]}` : "";
        const label = `${name}: ${row.plain}${number}${status}${pickable ? ". Pick it as the first wrong line" : ""}`;

        const style: CSSProperties = { background: bg, transform: isBad ? `translateX(calc(var(--slip) * ${p}))` : undefined };
        const inside = (
          <>
            <span className="num" aria-hidden="true">
              {row.line ?? ""}
            </span>
            <span className="sign">
              {row.line === null ? (
                <span className="sign-word">given</span>
              ) : !showSign ? null : sign === "eq" ? (
                <Sign slipped={slipped} />
              ) : (
                <span className="sign-word" data-sign={slipped ? "ne" : "eq"}>
                  {slipped ? "not so" : "so"}
                </span>
              )}
            </span>
            <span className="cell">
              <span className="m" data-fit>
                <MathView latex={row.latex} plain={row.plain} />
              </span>
            </span>
            <span
              className={`val ${word ? "val-word" : ""} ${known ? "" : "val-unknown"}`}
              style={!word && value.length > 3 ? { fontSize: `calc(var(--val) * ${Math.max(0.42, 3 / value.length)})` } : undefined}
              aria-hidden="true"
              data-testid="value"
            >
              {value}
            </span>
          </>
        );
        return (
          <li key={i} className="row-item" data-testid={row.line === null ? "given-row" : "line-row"} data-line-kind={kind} data-row={i} style={style}>
            {pickable ? (
              <button
                type="button"
                className="row"
                data-testid="pick-line"
                aria-label={label}
                onClick={() => onPick(i)}
              >
                {inside}
              </button>
            ) : (
              <div className="row">
                <span className="sr-only">{label}</span>
                {inside}
              </div>
            )}
          </li>
        );
      })}
    </ol>
  );
}
