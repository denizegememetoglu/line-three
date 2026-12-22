// Keyboard helpers for the step editor (pure, so they can be tested without a DOM).

export interface KeyInfo {
  key: string;
  altKey: boolean;
  ctrlKey: boolean;
  metaKey: boolean;
  shiftKey: boolean;
}

export type EditorKeyAction = "check" | "add" | "remove" | "moveUp" | "moveDown" | "focusPrev" | "focusNext" | null;

export function editorKeyAction(e: KeyInfo, text: string): EditorKeyAction {
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) return "check";
  if (e.key === "Enter" && !e.altKey && !e.shiftKey) return "add";
  if (e.key === "Backspace" && text.length === 0 && !e.altKey && !e.ctrlKey && !e.metaKey) return "remove";
  if (e.altKey && e.key === "ArrowUp") return "moveUp";
  if (e.altKey && e.key === "ArrowDown") return "moveDown";
  if (!e.altKey && !e.ctrlKey && !e.metaKey && e.key === "ArrowUp") return "focusPrev";
  if (!e.altKey && !e.ctrlKey && !e.metaKey && e.key === "ArrowDown") return "focusNext";
  return null;
}
