import { useEffect, useRef, useState, type MutableRefObject } from "react";
import { editorKeyAction } from "../lib/keys";
import { usePreview } from "../lib/hooks";
import { insertSnippet, MATH_KEYS, normalizeWithCaret, type KeySnippet } from "../lib/normalize";
import type { Line, StepsAction } from "../lib/steps";
import { MathView } from "./MathView";
import { useFit } from "./useFit";

/** What the math keys need from the rows: the line last typed in. */
export interface EditorHandle {
  inputs: Map<number, HTMLInputElement>;
  active: number | null;
}

export const newHandle = (): EditorHandle => ({ inputs: new Map(), active: null });

export interface Flag {
  id: number;
  kind: "wrong" | "unparseable";
  /** what is said under the line */
  note: string;
}

interface Props {
  lines: Line[];
  focusId: number | null;
  variable: string;
  ready: boolean;
  flag: Flag | null;
  handle: MutableRefObject<EditorHandle>;
  dispatch: (a: StepsAction) => void;
  onCheck: () => void;
  onTyping: (on: boolean) => void;
}

/** One full-width row per line: what you type, and next to it how it was read. */
export function Editor({ lines, focusId, variable, ready, flag, handle, dispatch, onCheck, onTyping }: Props) {
  const list = useRef<HTMLOListElement>(null);
  useFit(list);
  useEffect(() => {
    if (focusId === null) return;
    handle.current.inputs.get(focusId)?.focus();
    dispatch({ type: "clearFocus" });
  }, [focusId, dispatch, handle]);
  const focusAt = (i: number) => lines[i] && handle.current.inputs.get(lines[i]!.id)?.focus();

  return (
    <ol
      ref={list}
      className="rows editor"
      aria-label="Your lines"
      onBlur={(e) => !e.currentTarget.contains(e.relatedTarget as Node | null) && onTyping(false)}
    >
      {lines.map((line, i) => (
        <Row
          key={line.id}
          line={line}
          index={i}
          count={lines.length}
          variable={variable}
          ready={ready}
          flag={flag?.id === line.id ? flag : null}
          dispatch={dispatch}
          setRef={(el) => {
            if (el) handle.current.inputs.set(line.id, el);
            else handle.current.inputs.delete(line.id);
          }}
          onActive={() => {
            handle.current.active = line.id;
            onTyping(true);
          }}
          onKey={(a) => {
            if (a === "check") onCheck();
            else if (a === "add") dispatch({ type: "addAfter", id: line.id });
            else if (a === "remove") dispatch({ type: "remove", id: line.id });
            else if (a === "moveUp") dispatch({ type: "move", id: line.id, dir: -1 });
            else if (a === "moveDown") dispatch({ type: "move", id: line.id, dir: 1 });
            else if (a === "focusPrev") focusAt(i - 1);
            else if (a === "focusNext") focusAt(i + 1);
          }}
        />
      ))}
    </ol>
  );
}

interface RowProps {
  line: Line;
  index: number;
  count: number;
  variable: string;
  ready: boolean;
  flag: Flag | null;
  dispatch: (a: StepsAction) => void;
  setRef: (el: HTMLInputElement | null) => void;
  onActive: () => void;
  onKey: (a: ReturnType<typeof editorKeyAction>) => void;
}

function Row({ line, index, count, variable, ready, flag, dispatch, setRef, onActive, onKey }: RowProps) {
  const pv = usePreview(line.text, variable, ready);
  const latex = pv.status === "ok" ? pv.latex : pv.status === "loading" ? pv.latex : undefined;
  const noteId = `line-${line.id}-note`;
  const note = flag ? flag.note : pv.status === "error" ? pv.error : null;
  return (
    <li className={`row-item ${flag ? `flag-${flag.kind}` : ""}`} data-testid="line-row" data-line-kind={flag?.kind ?? "idle"}>
      <div className="row erow">
        <span className="num" aria-hidden="true">
          {index + 1}
        </span>
        <div className="entry">
          <input
            ref={setRef}
            data-testid="line-input"
            aria-label={`Line ${index + 1}`}
            aria-describedby={note ? noteId : undefined}
            aria-invalid={flag || pv.status === "error" ? true : undefined}
            className="line-input"
            value={line.text}
            placeholder={index === 0 ? "Your first line" : "Next line"}
            spellCheck={false}
            autoComplete="off"
            autoCapitalize="off"
            autoCorrect="off"
            enterKeyHint="next"
            onFocus={onActive}
            onChange={(e) => {
              const el = e.target;
              const { text, caret } = normalizeWithCaret(el.value, el.selectionStart ?? el.value.length);
              const changed = text !== el.value;
              dispatch({ type: "update", id: line.id, text });
              if (changed) requestAnimationFrame(() => el.setSelectionRange(caret, caret));
            }}
            onKeyDown={(e) => {
              const action = editorKeyAction(e, line.text);
              if (!action) return;
              if (action === "remove" && count <= 1) return;
              if ((action === "focusPrev" || action === "focusNext") && e.shiftKey) return;
              e.preventDefault();
              onKey(action);
            }}
          />
          {note && (
            <p id={noteId} className="row-note">
              {note}
            </p>
          )}
        </div>
        <span className="cell preview" data-testid="line-preview">
          {latex && (
            <span className="m" data-fit>
              <MathView latex={latex} plain={line.text} />
            </span>
          )}
        </span>
        <span className="tools" role="group" aria-label={`Line ${index + 1} actions`}>
          <button type="button" aria-label={`Move line ${index + 1} up`} disabled={index === 0} onClick={() => dispatch({ type: "move", id: line.id, dir: -1 })}>
            ↑
          </button>
          <button type="button" aria-label={`Move line ${index + 1} down`} disabled={index === count - 1} onClick={() => dispatch({ type: "move", id: line.id, dir: 1 })}>
            ↓
          </button>
          <button type="button" aria-label={`Remove line ${index + 1}`} onClick={() => dispatch({ type: "remove", id: line.id })}>
            ×
          </button>
        </span>
      </div>
    </li>
  );
}

interface KeysProps {
  typing: boolean;
  handle: MutableRefObject<EditorHandle>;
  lines: Line[];
  dispatch: (a: StepsAction) => void;
  onCheck: () => void;
  onHelp: () => void;
}

/** Math keys insert at the caret. On touch devices they dock above the soft keyboard while a line has focus. */
export function MathKeys({ typing, handle, lines, dispatch, onCheck, onHelp }: KeysProps) {
  const [bottom, setBottom] = useState<number | null>(null);
  useEffect(() => {
    const vv = window.visualViewport;
    if (!typing || !vv || !window.matchMedia("(pointer: coarse)").matches) return setBottom(null);
    const update = () => setBottom(Math.max(0, window.innerHeight - (vv.height + vv.offsetTop)));
    update();
    vv.addEventListener("resize", update);
    vv.addEventListener("scroll", update);
    return () => {
      vv.removeEventListener("resize", update);
      vv.removeEventListener("scroll", update);
    };
  }, [typing]);

  const insert = (snip: KeySnippet) => {
    const id = handle.current.active ?? lines[lines.length - 1]?.id;
    const el = id === undefined ? undefined : handle.current.inputs.get(id);
    if (id === undefined || !el) return;
    const start = el.selectionStart ?? el.value.length;
    const next = insertSnippet(el.value, start, el.selectionEnd ?? start, snip);
    dispatch({ type: "update", id, text: next.text });
    el.focus();
    requestAnimationFrame(() => el.setSelectionRange(next.caret, next.caret));
  };
  // a key press must not blur the line, which would close the soft keyboard
  const keep = (e: React.SyntheticEvent) => e.preventDefault();
  const docked = bottom !== null;

  return (
    <div className={`keys ${docked ? "keys-docked" : ""}`} style={docked ? { bottom } : undefined} role="toolbar" aria-label="Math keys">
      {MATH_KEYS.map((k) => (
        <button key={k.name} type="button" className="key" aria-label={/[a-z]/.test(k.label) ? `${k.label} ${k.name}` : k.name} onPointerDown={keep} onMouseDown={keep} onClick={() => insert(k)}>
          {k.label}
        </button>
      ))}
      <button type="button" className="key" aria-label="How to type math" onClick={onHelp}>
        ?
      </button>
      {docked && (
        <button type="button" className="btn" onPointerDown={keep} onMouseDown={keep} onClick={onCheck}>
          Check
        </button>
      )}
    </div>
  );
}
