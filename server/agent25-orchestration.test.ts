import { describe, expect, it } from "vitest";
import { buildAgent25TaskPlan } from "../shared/agent25-orchestration";

describe("Agent 25 bounded Omni task planner", () => {
  const fixedNow = new Date("2026-12-24T12:00:00.000Z");

  it("routes a broad multi-domain goal to a bounded specialist council", () => {
    const plan = buildAgent25TaskPlan(
      "Inspect GitHub code, verify evidence, test security, and plan infrastructure recovery",
      { now: fixedNow, maxSpecialists: 4 },
    );
    expect(plan.status).toBe("PROPOSED");
    expect(plan.mode).toBe("PLAN_ONLY");
    expect(plan.permission).toBe("READ_ONLY");
    expect(plan.assignments.length).toBeGreaterThan(1);
    expect(plan.assignments.length).toBeLessThanOrEqual(4);
    expect(new Set(plan.assignments.map((item) => item.agentId)).size).toBe(plan.assignments.length);
    expect(plan.externalActionsAllowed).toBe(false);
    expect(plan.humanApprovalRequired).toBe(true);
  });

  it("uses Omni Intelligence as a deterministic fallback", () => {
    const plan = buildAgent25TaskPlan("Please contemplate the horizon", { now: fixedNow });
    expect(plan.assignments).toHaveLength(1);
    expect(plan.assignments[0].agentId).toBe("25");
    expect(plan.assignments[0].matchedKeywords).toEqual([]);
  });

  it("produces stable assignment ordering for the same goal", () => {
    const goal = "GitHub repository code security evidence verification";
    const a = buildAgent25TaskPlan(goal, { now: fixedNow });
    const b = buildAgent25TaskPlan(goal, { now: fixedNow });
    expect(a.assignments).toEqual(b.assignments);
  });

  it("connects specialist reviews to intake and synthesis to every review", () => {
    const plan = buildAgent25TaskPlan("GitHub repository security verification", { now: fixedNow });
    expect(plan.assignments.every((item) => item.dependsOn.includes("intake"))).toBe(true);
    expect(plan.synthesis.dependsOn).toEqual(plan.assignments.map((item) => item.taskId));
  });

  it("rejects empty goals and unsafe specialist limits", () => {
    expect(() => buildAgent25TaskPlan("   ")).toThrow("non-empty goal");
    expect(() => buildAgent25TaskPlan("test", { maxSpecialists: 0 })).toThrow("maxSpecialists");
    expect(() => buildAgent25TaskPlan("test", { maxSpecialists: 6 })).toThrow("maxSpecialists");
  });
});
