import { useEffect, useRef } from "react";
import type { Board } from "../lib/board";
import { css, scaleFor } from "../lib/colour";
import { reducedMotion, run } from "../lib/motion";

/** One swatch per x, each in the colour a correct line has there, so the control explains the colours. */
export function XBar({ table, pos, onPos }: { table: NonNullable<Board["table"]>; pos: number; onPos: (p: number) => void }) {
  const track = useRef<HTMLDivElement>(null);
  const cancel = useRef<() => void>(() => undefined);
  const dragging = useRef(false);
  useEffect(() => () => cancel.current(), []);
  const n = table.xs.length;
  const scale = scaleFor([...table.claim, ...table.num.flat()]);
  const clamp = (p: number) => Math.max(0, Math.min(n - 1, p));
  const near = Math.round(clamp(pos));
  const from = (clientX: number) => {
    const r = track.current!.getBoundingClientRect();
    return clamp(((clientX - r.left) / r.width) * n - 0.5);
  };
  const release = () => {
    if (!dragging.current) return;
    dragging.current = false;
    const start = pos;
    const to = Math.round(pos);
    if (reducedMotion()) return onPos(to);
    cancel.current = run(140, (ms) => onPos(start + ((to - start) * ms) / 140));
  };
  return (
    <div className="xbar">
      <span className="xlab">x = {table.xs[near]}</span>
      <div
        ref={track}
        className="track"
        role="slider"
        tabIndex={0}
        aria-label="Value of x"
        aria-valuemin={table.xs[0]}
        aria-valuemax={table.xs[n - 1]}
        aria-valuenow={table.xs[near]}
        onPointerDown={(e) => {
          cancel.current();
          dragging.current = true;
          e.currentTarget.setPointerCapture(e.pointerId);
          onPos(from(e.clientX));
        }}
        onPointerMove={(e) => dragging.current && onPos(from(e.clientX))}
        onPointerUp={release}
        onPointerCancel={release}
        onKeyDown={(e) => {
          const step = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1 }[e.key];
          if (!step && e.key !== "Home" && e.key !== "End") return;
          e.preventDefault();
          cancel.current();
          onPos(step ? clamp(near + step) : e.key === "Home" ? 0 : n - 1);
        }}
      >
        {table.xs.map((x, k) => (
          <i key={x} style={{ background: css(scale(table.claim[k]!)) }} aria-hidden="true">
            {x}
          </i>
        ))}
        <span className="thumb" style={{ left: `${(clamp(pos) / n) * 100}%`, width: `${100 / n}%` }} />
      </div>
    </div>
  );
}
