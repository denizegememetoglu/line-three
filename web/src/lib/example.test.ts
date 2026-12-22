import { describe, expect, it } from "vitest";
import { EXAMPLE } from "./example";

describe("the example shown on first load", () => {
  it("is wrong first on line three, with three hint levels", () => {
    expect(EXAMPLE.results).toHaveLength(3);
    EXAMPLE.results.forEach((r, i) => {
      expect(r.first_error_index).toBe(2);
      expect(r.hint_level).toBe(i + 1);
      expect(r.steps.map((s) => s.input)).toEqual(EXAMPLE.lines);
    });
  });
});
