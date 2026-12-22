import { useEffect, useRef } from "react";
import { Dialog } from "./Dialog";

const ROWS = [
  ["2x^2", "powers, no * needed"],
  ["sin(3x), sin^2(x)", "functions"],
  ["e^(2x), ln(x)", "exponential and log"],
  ["sqrt(x), abs(x)", "roots"],
  ["d/dx(x^3)", "a derivative still to do"],
  ["x = 2 or x = -3", "several solutions"],
  ["x^3/3 + C", "constant of integration"],
] as const;

export function CheatSheet({ open, onClose }: { open: boolean; onClose: () => void }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (open) requestAnimationFrame(() => ref.current?.focus());
  }, [open]);
  return (
    <Dialog open={open} onClose={onClose} title="How to type math">
      <div ref={ref} tabIndex={-1} role="region" aria-label="Syntax cheat sheet">
        <ul className="m-0 grid list-none grid-cols-[auto_1fr] gap-x-5 gap-y-2 p-0">
          {ROWS.map(([code, what]) => (
            <li key={code} className="contents">
              <code className="font-sans font-bold">{code}</code>
              <span className="text-fg2">{what}</span>
            </li>
          ))}
        </ul>
        <p className="mb-0 mt-4 text-fg2">× ÷ − ² π and √ are converted for you. Enter adds a line, Ctrl Enter checks, Alt ↑↓ reorders.</p>
      </div>
    </Dialog>
  );
}
