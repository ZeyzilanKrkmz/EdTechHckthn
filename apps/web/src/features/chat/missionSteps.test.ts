import { describe, expect, it } from "vitest";
import { MISSION_STEPS, stepIndexOf } from "./missionSteps";

describe("stepIndexOf", () => {
  it("maps each simulation state to its step", () => {
    expect(stepIndexOf("misconception_present")).toBe(0);
    expect(stepIndexOf("depth_probe")).toBe(1);
    expect(stepIndexOf("density_transfer")).toBe(2);
    expect(stepIndexOf("ready_to_evaluate")).toBe(3);
  });

  it("treats completed as the last step", () => {
    expect(stepIndexOf("completed")).toBe(MISSION_STEPS.length - 1);
  });
});
