import { describe, expect, it } from "vitest";
import { parseScanLines } from "./prompts";

describe("parseScanLines", () => {
  it("strips fences, numbering and blank lines", () => {
    expect(parseScanLines("```\n1. x^2 + 1\n\n- 2x\n```")).toEqual(["x^2 + 1", "2x"]);
  });
});
