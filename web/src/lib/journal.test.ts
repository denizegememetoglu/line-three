import { describe, expect, it } from "vitest";
import type { Problem } from "../engine/types";
import { dueEntries, emptyJournal, INTERVAL_DAYS, markTransfer, nextProblem, recordMistake, statusOf, suggestProblem } from "./journal";

const P = (id: string, topic: Problem["topic"], skills: string[], difficulty: 1 | 2 | 3 = 2): Problem => ({
  id, topic, type: "derivative", title: id, prompt: id, expr: "x", equation: null, var: "x", difficulty, skills,
});
const bank = [P("a", "derivatives", ["chain rule"]), P("b", "derivatives", ["chain rule"], 3), P("c", "derivatives", ["power rule"]), P("d", "algebra", ["signs"], 1)];
const DAY = 86_400_000;

describe("journal", () => {
  it("records once per call and schedules the first retry in a day", () => {
    const j = recordMistake(emptyJournal(), "missing_chain_rule", "Missing chain rule", bank[0]!, 1000);
    const e = j.entries.missing_chain_rule!;
    expect(e.count).toBe(1);
    expect(e.due).toBe(1000 + INTERVAL_DAYS[0]! * DAY);
    expect(statusOf(e, 1000)).toBe("later");
    expect(dueEntries(j, 1000 + 2 * DAY)).toHaveLength(1);
  });
  it("ignores unknown types", () => {
    expect(recordMistake(emptyJournal(), "unknown", "Something changed", bank[0]!, 1).entries).toEqual({});
  });
  it("moves a box up only on a different, matching problem", () => {
    let j = recordMistake(emptyJournal(), "missing_chain_rule", "x", bank[0]!, 0);
    expect(markTransfer(j, "missing_chain_rule", bank[0]!, 5).entries.missing_chain_rule!.box).toBe(0);
    expect(markTransfer(j, "missing_chain_rule", bank[2]!, 5).entries.missing_chain_rule!.box).toBe(0);
    j = markTransfer(j, "missing_chain_rule", bank[1]!, 5);
    expect(j.entries.missing_chain_rule!.box).toBe(1);
    expect(j.entries.missing_chain_rule!.due).toBe(5 + 3 * DAY);
  });
  it("a repeat mistake resets the box", () => {
    let j = recordMistake(emptyJournal(), "missing_chain_rule", "x", bank[0]!, 0);
    j = markTransfer(j, "missing_chain_rule", bank[1]!, 5);
    j = recordMistake(j, "missing_chain_rule", "x", bank[0]!, 10);
    expect(j.entries.missing_chain_rule!.box).toBe(0);
    expect(j.entries.missing_chain_rule!.count).toBe(2);
  });
  it("suggests a similar problem that is not where it happened", () => {
    const j = recordMistake(emptyJournal(), "missing_chain_rule", "x", bank[0]!, 0);
    expect(suggestProblem(j.entries.missing_chain_rule!, bank, new Set(), "a")?.id).toBe("b");
    expect(suggestProblem(j.entries.missing_chain_rule!, [bank[0]!, bank[2]!], new Set(), null)).toBeNull();
  });
  it("nextProblem prefers the same topic and unsolved", () => {
    expect(nextProblem(bank[0]!, bank, new Set(["c"]))?.id).toBe("b");
  });
});
