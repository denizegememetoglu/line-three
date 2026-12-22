import { describe, expect, it } from "vitest";
import demos from "../../../data/demo_cases.json";
import { OPENING, PUZZLE_IDS, puzzleAt, puzzleIndex } from "./puzzles";

const breaksAt = (k: number) => puzzleAt(k).results[0]!.first_error_index!;

describe("practice set", () => {
  it("holds every demo case that has a choice to make", () => {
    expect([...PUZZLE_IDS].sort()).toEqual(demos.filter((d) => d.steps.length >= 2).map((d) => d.id).sort());
  });
  it("opens on the committed example", () => {
    expect(puzzleAt(0)).toBe(OPENING);
  });
  it("never serves two puzzles in a row that break on the same line", () => {
    for (let k = 1; k < 200; k++) expect(breaksAt(k), `puzzle ${k}`).not.toBe(breaksAt(k - 1));
  });
  it("reaches every case", () => {
    const seen = new Set(Array.from({ length: 200 }, (_, k) => puzzleAt(k).id));
    for (const id of PUZZLE_IDS) {
      expect(seen).toContain(id);
      expect(puzzleAt(puzzleIndex(id)!).id).toBe(id);
    }
  });
  it("breaks where the demo case says", () => {
    for (const d of demos.filter((d) => d.steps.length >= 2)) {
      expect(puzzleAt(puzzleIndex(d.id)!).results[0]!.first_error_index).toBe(d.expected_first_error_index);
    }
  });
  it("claims a right answer only for the opening puzzle and cases whose last line is right", () => {
    for (let k = 1; k < 60; k++) if (puzzleAt(k).lastRight) expect(puzzleAt(k).results[0]!.first_error_index).not.toBeNull();
  });
});
