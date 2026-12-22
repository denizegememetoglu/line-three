import { describe, expect, it } from "vitest";
import { insertSnippet, MATH_KEYS, normalizeInput, normalizeWithCaret } from "./normalize";

describe("normalizeInput", () => {
  it("rewrites unicode math characters", () => {
    expect(normalizeInput("x² − 9")).toBe("x^2 - 9");
    expect(normalizeInput("3×x ÷ 2")).toBe("3*x / 2");
    expect(normalizeInput("2π")).toBe("2pi");
    expect(normalizeInput("√x + √(x+1)")).toBe("sqrt(x) + sqrt(x+1)");
  });
  it("leaves plain syntax alone", () => {
    expect(normalizeInput("sin(3x^2) * 6x")).toBe("sin(3x^2) * 6x");
  });
  it("keeps the caret in place", () => {
    expect(normalizeWithCaret("x² − 9", 6)).toEqual({ text: "x^2 - 9", caret: 7 });
  });
});

describe("insertSnippet", () => {
  const sqrt = MATH_KEYS.find((k) => k.name === "square root")!;
  it("inserts at the caret and places it inside the brackets", () => {
    expect(insertSnippet("2x", 2, 2, sqrt)).toEqual({ text: "2xsqrt()", caret: 7 });
  });
  it("replaces a selection", () => {
    expect(insertSnippet("abc", 1, 2, sqrt).text).toBe("asqrt()c");
  });
});
