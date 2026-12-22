import { describe, expect, it } from "vitest";
import { initialSteps, stepsReducer, stepTexts, MAX_LINES } from "./steps";

describe("stepsReducer", () => {
  it("adds a line after the given id and focuses it", () => {
    let s = initialSteps(["a", "b"]);
    s = stepsReducer(s, { type: "addAfter", id: 1 });
    expect(s.lines.map((l) => l.text)).toEqual(["a", "", "b"]);
    expect(s.focusId).toBe(s.lines[1]!.id);
  });
  it("removes a line and focuses the previous one", () => {
    let s = initialSteps(["a", "b", "c"]);
    s = stepsReducer(s, { type: "remove", id: 3 });
    expect(s.lines.map((l) => l.text)).toEqual(["a", "b"]);
    expect(s.focusId).toBe(2);
  });
  it("never removes the last remaining line, it clears it", () => {
    let s = initialSteps(["only"]);
    s = stepsReducer(s, { type: "remove", id: 1 });
    expect(s.lines).toHaveLength(1);
    expect(s.lines[0]!.text).toBe("");
  });
  it("reorders and stops at the edges", () => {
    let s = initialSteps(["a", "b", "c"]);
    s = stepsReducer(s, { type: "move", id: 3, dir: -1 });
    expect(s.lines.map((l) => l.text)).toEqual(["a", "c", "b"]);
    const same = stepsReducer(s, { type: "move", id: 1, dir: -1 });
    expect(same.lines.map((l) => l.text)).toEqual(["a", "c", "b"]);
  });
  it("caps the number of lines", () => {
    let s = initialSteps(Array.from({ length: MAX_LINES }, () => "x"));
    s = stepsReducer(s, { type: "append" });
    expect(s.lines).toHaveLength(MAX_LINES);
  });
  it("stepTexts trims and drops empty lines", () => {
    expect(stepTexts(initialSteps([" a ", "", "  ", "b"]))).toEqual(["a", "b"]);
  });
  it("update only touches the matching line", () => {
    const s = stepsReducer(initialSteps(["a", "b"]), { type: "update", id: 2, text: "z" });
    expect(s.lines.map((l) => l.text)).toEqual(["a", "z"]);
  });
});
