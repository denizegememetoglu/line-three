import { describe, expect, it } from "vitest";
import type { CheckResult } from "../engine/types";
import { canAsk, missText, newGuess, pickLine, proofText } from "./guess";
import { parseFinds } from "./finds";

const result = (final_status: CheckResult["final_status"], first: number | null) => ({ final_status, first_error_index: first }) as CheckResult;
const no = (i: number) => i + 1;
const name = (i: number) => `line ${i + 1}`;

describe("find it first", () => {
  it("asks only when one of two or more lines is wrong", () => {
    expect(canAsk(result("incorrect", 1), 3)).toBe(true);
    expect(canAsk(result("incorrect", 0), 1)).toBe(false);
    for (const s of ["correct", "incomplete", "unparseable"] as const) expect(canAsk(result(s, null), 3)).toBe(false);
  });

  it("keeps the verdict back until the right line is picked", () => {
    const miss = pickLine(newGuess(), 2, 1);
    expect(miss).toMatchObject({ done: false, misses: [{ index: 1 }] });
    expect(pickLine(miss, 2, 1)).toBe(miss);
    expect(pickLine(miss, 2, 2)).toMatchObject({ done: true, found: true });
  });

  it("does not call a line after the mistake fine", () => {
    expect(missText({ index: 3, probe: null }, 2, no, name)).toBe("Not line 4. It already goes wrong higher up.");
    expect(missText({ index: 1, probe: { ok: true, kind: "same", above_index: 0, type: "solutions" } }, 2, no, name)).toBe(
      "Line 2 is fine. It has the same solutions as line 1.",
    );
  });

  it("states a proof only for a line that differs", () => {
    expect(proofText({ ok: true, kind: "differ", above_index: 1, type: "root", x: "10/3" }, 3, name)).toBe("Try x = 10/3. It makes line 3 true, but line 2 false.");
    expect(proofText({ ok: false }, 3, name)).toBeNull();
    expect(proofText({ ok: true, kind: "differ", above_index: null, type: "value", x: "2", above: "25", line: "13" }, 1, name)).toBe(
      "Try x = 2. The problem gives 25, line 1 gives 13.",
    );
  });

  it("reads a damaged counter as zero", () => {
    expect(parseFinds("{oops")).toEqual({ found: 0, shown: 0 });
    expect(parseFinds('{"found":2,"shown":-1}')).toEqual({ found: 2, shown: 0 });
  });
});
