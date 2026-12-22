// Pure state logic for the step list. No React imports so it is unit-testable.

export interface Line {
  id: number;
  text: string;
}

export interface StepsState {
  lines: Line[];
  nextId: number;
  /** id of the line that should receive focus after the last action */
  focusId: number | null;
}

export type StepsAction =
  | { type: "reset"; texts: string[] }
  | { type: "update"; id: number; text: string }
  | { type: "addAfter"; id: number }
  | { type: "append" }
  | { type: "remove"; id: number }
  | { type: "move"; id: number; dir: -1 | 1 }
  | { type: "clearFocus" };

export const MAX_LINES = 20;

export function initialSteps(texts: string[] = [""]): StepsState {
  const list = texts.length ? texts : [""];
  return { lines: list.map((text, i) => ({ id: i + 1, text })), nextId: list.length + 1, focusId: null };
}

export function stepsReducer(state: StepsState, action: StepsAction): StepsState {
  switch (action.type) {
    case "reset":
      return initialSteps(action.texts);
    case "update":
      return { ...state, lines: state.lines.map((l) => (l.id === action.id ? { ...l, text: action.text } : l)) };
    case "addAfter": {
      if (state.lines.length >= MAX_LINES) return state;
      const i = state.lines.findIndex((l) => l.id === action.id);
      if (i < 0) return state;
      const line = { id: state.nextId, text: "" };
      const lines = [...state.lines.slice(0, i + 1), line, ...state.lines.slice(i + 1)];
      return { lines, nextId: state.nextId + 1, focusId: line.id };
    }
    case "append": {
      if (state.lines.length >= MAX_LINES) return state;
      const line = { id: state.nextId, text: "" };
      return { lines: [...state.lines, line], nextId: state.nextId + 1, focusId: line.id };
    }
    case "remove": {
      if (state.lines.length <= 1) {
        // Never leave the editor empty: just clear the only line.
        return { ...state, lines: state.lines.map((l) => ({ ...l, text: "" })), focusId: state.lines[0]?.id ?? null };
      }
      const i = state.lines.findIndex((l) => l.id === action.id);
      if (i < 0) return state;
      const lines = state.lines.filter((l) => l.id !== action.id);
      const focus = lines[Math.max(0, i - 1)];
      return { ...state, lines, focusId: focus ? focus.id : null };
    }
    case "move": {
      const i = state.lines.findIndex((l) => l.id === action.id);
      const j = i + action.dir;
      if (i < 0 || j < 0 || j >= state.lines.length) return state;
      const lines = state.lines.slice();
      [lines[i], lines[j]] = [lines[j]!, lines[i]!];
      return { ...state, lines, focusId: action.id };
    }
    case "clearFocus":
      return state.focusId === null ? state : { ...state, focusId: null };
  }
}

/** Non-empty trimmed lines, in order, as sent to the engine. */
export function stepTexts(state: StepsState): string[] {
  return state.lines.map((l) => l.text.trim()).filter((t) => t.length > 0);
}

/** Maps an index in the compacted (non-empty) list back to the line id. */
export function idsOfNonEmpty(state: StepsState): number[] {
  return state.lines.filter((l) => l.text.trim().length > 0).map((l) => l.id);
}
