import { describe, expect, it } from "vitest";
import type { Problem } from "../engine/types";
import { decodeAttempt, encodeAttempt, shareUrl } from "./share";
import { buildCustomProblem } from "./view";

const bank: Problem[] = [
  { id: "deriv-chain-02", topic: "derivatives", type: "derivative", title: "t", prompt: "Differentiate f(x) = sin(3x^2)", expr: "sin(3x^2)", equation: null, var: "x", difficulty: 2 },
];

describe("share links", () => {
  it("round-trips a bank problem with unicode and symbols", () => {
    const lines = ["cos(3x^2) * d/dx(3x^2)", "x = ±3 or x = 2", "6x cos(3x^2) ✓ é"];
    const h = encodeAttempt(bank[0]!, lines);
    expect(h).toMatch(/^s1=[A-Za-z0-9_-]+$/);
    const d = decodeAttempt("#" + h, bank);
    expect(d?.problem.id).toBe("deriv-chain-02");
    expect(d?.lines).toEqual(lines);
  });
  it("round-trips a custom problem", () => {
    const p = buildCustomProblem("solve", "x^2 - 5x + 6 = 0")!;
    const d = decodeAttempt(encodeAttempt(p, ["(x-2)(x-3) = 0"]), bank);
    expect(d?.problem.type).toBe("solve");
    expect(d?.problem.equation).toBe("x^2 - 5x + 6 = 0");
    expect(d?.problem.id).toBe("custom");
  });
  it("rejects junk, unknown versions, unknown problems and bad types", () => {
    expect(decodeAttempt("", bank)).toBeNull();
    expect(decodeAttempt("#s2=abc", bank)).toBeNull();
    expect(decodeAttempt("#s1=@@@", bank)).toBeNull();
    expect(decodeAttempt("#s1=e30", bank)).toBeNull(); // {}
    const unknown = encodeAttempt({ ...bank[0]!, id: "nope" }, ["x"]);
    expect(decodeAttempt(unknown, bank)).toBeNull();
    const badType = "s1=" + btoa(JSON.stringify({ t: "hack", e: "x", l: ["x"] }));
    expect(decodeAttempt(badType, bank)).toBeNull();
  });
  it("caps the number and length of lines", () => {
    const many = Array.from({ length: 40 }, () => "x".repeat(1000));
    const d = decodeAttempt(encodeAttempt(bank[0]!, many), bank)!;
    expect(d.lines.length).toBe(20);
    expect(d.lines[0]!.length).toBe(300);
  });
  it("builds an absolute URL", () => {
    const u = shareUrl(bank[0]!, ["x"], { origin: "https://a.b", pathname: "/line-three/", search: "" });
    expect(u.startsWith("https://a.b/line-three/#s1=")).toBe(true);
  });
});
