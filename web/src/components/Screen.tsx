import type { CSSProperties, ReactNode } from "react";
import { Mark } from "./Sign";

export interface Nav {
  view: "puzzle" | "own";
  due: number;
  onSwitch: () => void;
  onJournal: () => void;
  onHow: () => void;
  onSettings: () => void;
}

function Header({ view, due, onSwitch, onJournal, onHow, onSettings }: Nav) {
  return (
    <header className="bar">
      <p className="brand">
        <Mark />
        Line Three
      </p>
      <nav aria-label="Site">
        <button type="button" className="act" onClick={onJournal} aria-label={due > 0 ? `Journal, ${due} ready to retry` : undefined}>
          Journal{due > 0 ? ` (${due})` : ""}
        </button>
        <button type="button" className="act" onClick={onHow}>
          How it works
        </button>
        <button type="button" className="act" onClick={onSettings}>
          Settings
        </button>
        <button type="button" className="btn switch" onClick={onSwitch}>
          {view === "puzzle" ? "Check your own work" : "Puzzles"}
        </button>
      </nav>
    </header>
  );
}

interface Props {
  nav: Nav;
  claim: string;
  title: ReactNode;
  sub?: ReactNode;
  aside?: ReactNode;
  children: ReactNode;
  dock: ReactNode;
}

/** One screen: headline beside its explanation, rows across the full width, controls along the bottom. */
export function Screen({ nav, claim, title, sub, aside, children, dock }: Props) {
  return (
    <div className="screen" style={{ "--claim": claim } as CSSProperties}>
      <Header {...nav} />
      <main id="main" className="stage">
        <div className={`top ${aside ? "" : "solo"}`}>
          <div className="head">
            {title}
            {sub && <div className="sub">{sub}</div>}
          </div>
          <div className="say">{aside}</div>
        </div>
        {children}
      </main>
      <div className="dock">{dock}</div>
    </div>
  );
}
