import { describe, expect, it } from "vitest";
import { editorKeyAction, type KeyInfo } from "./keys";

const k = (key: string, o: Partial<KeyInfo> = {}): KeyInfo => ({
  key,
  altKey: false,
  ctrlKey: false,
  metaKey: false,
  shiftKey: false,
  ...o,
});

describe("editorKeyAction", () => {
  it("Enter adds a line, Ctrl/Cmd+Enter checks", () => {
    expect(editorKeyAction(k("Enter"), "x")).toBe("add");
    expect(editorKeyAction(k("Enter", { ctrlKey: true }), "x")).toBe("check");
    expect(editorKeyAction(k("Enter", { metaKey: true }), "x")).toBe("check");
  });
  it("Backspace removes only an empty line", () => {
    expect(editorKeyAction(k("Backspace"), "")).toBe("remove");
    expect(editorKeyAction(k("Backspace"), "x")).toBeNull();
  });
  it("Alt+Arrow reorders, plain arrows move focus", () => {
    expect(editorKeyAction(k("ArrowUp", { altKey: true }), "x")).toBe("moveUp");
    expect(editorKeyAction(k("ArrowDown", { altKey: true }), "x")).toBe("moveDown");
    expect(editorKeyAction(k("ArrowUp"), "x")).toBe("focusPrev");
    expect(editorKeyAction(k("ArrowDown"), "x")).toBe("focusNext");
  });
});
