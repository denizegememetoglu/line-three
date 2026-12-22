import { describe, expect, it } from "vitest";
import { buildBoard, givenPlain, restates, startX } from "./board";
import { EXAMPLE } from "./example";
import { buildCustomProblem } from "./view";

const board = buildBoard(EXAMPLE.problem, EXAMPLE.lines, EXAMPLE.latex, "", EXAMPLE.results[0]!, EXAMPLE.table);

describe("the board of an attempt", () => {
  it("needs no problem row when line 1 is the problem", () => {
    expect(board.first).toBe(0);
    expect(board.rows.map((r) => r.line)).toEqual([1, 2, 3, 4]);
    expect(board.bad).toBe(2);
  });
  it("keeps x between -2 and 6 and starts at 2", () => {
    expect(board.table!.xs).toEqual([-2, -1, 0, 1, 2, 3, 4, 5, 6]);
    expect(board.table!.xs[startX(board)]).toBe(2);
    expect(board.table!.num.map((col) => col[startX(board)])).toEqual([10, 10, 6, 10]);
    expect(board.table!.link).toEqual([true, true, false, false]);
  });
  it("puts the problem above working that does not restate it", () => {
    const lines = EXAMPLE.lines.slice(2);
    const table = { ...EXAMPLE.table, ...(EXAMPLE.table.ok && { lines: EXAMPLE.table.lines.slice(2), same: [false, true], links: [false], gaps: ["4", null] }) };
    const b = buildBoard(EXAMPLE.problem, lines, ["a", "b"], "p", { ...EXAMPLE.results[0]!, first_error_index: 0 }, table);
    expect(b.rows.map((r) => r.line)).toEqual([null, 1, 2]);
    expect(b.bad).toBe(1);
    expect(b.table!.link).toEqual([true, false, false]);
    expect(b.table!.gap).toEqual([null, "4", null]);
  });
  it("writes derivatives and integrals as what is still to be done", () => {
    const d = buildCustomProblem("derivative", "x^2")!;
    expect(givenPlain(d)).toBe("d/dx(x^2)");
    expect(restates(d, "d/dx(x^2)")).toBe(true);
    expect(restates(d, "x^2")).toBe(false);
    expect(restates(buildCustomProblem("integral", "x")!, "x")).toBe(false);
  });
  it("joins equations with so", () => {
    const p = buildCustomProblem("solve", "x^2 = 5x")!;
    expect(buildBoard(p, ["x = 5"], ["x=5"], "", EXAMPLE.results[0]!, null).sign).toBe("so");
    expect(board.sign).toBe("eq");
  });
});
