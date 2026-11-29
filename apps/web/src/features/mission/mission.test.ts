import { describe, expect, it } from "vitest";
import { computeKikoMood } from "../kiko/mood";
import { MISSION_STAGES, MISSION_STEPS, deriveMission, toMissionStage } from "./fsm";
import { DENSITY, DEPTH_M, FRESH_AND_SALT, SAME_WATER, compare, formatUnits, relativePressure } from "./pressureModel";

describe("toMissionStage", () => {
  it("maps every backend state to the same-named stage", () => {
    for (const s of MISSION_STAGES) expect(toMissionStage(s)).toBe(s);
  });

  it("falls back to the first stage for an unknown backend value", () => {
    expect(toMissionStage("something_new")).toBe("misconception_present");
    expect(toMissionStage("")).toBe("misconception_present");
  });
});

describe("deriveMission", () => {
  it("walks the stages in order and keeps four visible steps", () => {
    const steps = MISSION_STAGES.map((s) => deriveMission(s, "idle").stepIndex);
    expect(steps).toEqual([0, 1, 2, 3, 3]);
    expect(MISSION_STEPS).toHaveLength(4);
  });

  it("the scene emphasis grows with the stage", () => {
    const at = (s: string) => deriveMission(s, "idle").scene;
    expect(at("misconception_present")).toMatchObject({ showDepthMarks: false, showPressureVectors: false, showDensity: false, showComparison: false });
    expect(at("depth_probe")).toMatchObject({ showDepthMarks: true, showPressureVectors: false, showNumbers: false, showDensity: false });
    expect(at("density_transfer")).toMatchObject({ showPressureVectors: true, showDensity: true, showNumbers: false, showComparison: false });
    expect(at("ready_to_evaluate")).toMatchObject({ showNumbers: true, showComparison: true });
  });

  it("the student may evaluate only at ready_to_evaluate and never twice", () => {
    expect(deriveMission("depth_probe", "idle").canEvaluate).toBe(false);
    expect(deriveMission("ready_to_evaluate", "idle").canEvaluate).toBe(true);
    expect(deriveMission("ready_to_evaluate", "pending").canEvaluate).toBe(false);
    expect(deriveMission("ready_to_evaluate", "error").canEvaluate).toBe(true);
  });

  it("a successful evaluation completes the mission and calms the scene", () => {
    const v = deriveMission("ready_to_evaluate", "success");
    expect(v.stage).toBe("completed");
    expect(v.completed).toBe(true);
    expect(v.canEvaluate).toBe(false);
    expect(v.scene.calm).toBe(true);
    expect(deriveMission("ready_to_evaluate", "idle").scene.calm).toBe(false);
  });
});

describe("computeKikoMood", () => {
  const base = { evidence: false, busy: false, simulationError: false };

  it("follows the priority evidence > busy > error > twin > curious", () => {
    expect(computeKikoMood({ ...base, evidence: true, busy: true, simulationError: true })).toBe("happy");
    expect(computeKikoMood({ ...base, busy: true, simulationError: true })).toBe("thinking");
    expect(computeKikoMood({ ...base, simulationError: true, twinMood: "happy" })).toBe("concerned");
    expect(computeKikoMood({ ...base, twinMood: "thinking" })).toBe("thinking");
    expect(computeKikoMood(base)).toBe("curious");
  });
});

describe("pressure model", () => {
  it("is proportional to density x depth", () => {
    expect(relativePressure(50, "fresh")).toBe(50);
    expect(relativePressure(10, "fresh")).toBe(10);
    expect(relativePressure(10, "salt")).toBeCloseTo(10 * DENSITY.salt, 10);
    expect(relativePressure(20, "fresh")).toBe(2 * relativePressure(10, "fresh"));
  });

  it("equal depth and equal water give equal pressure whatever the width", () => {
    const c = compare(SAME_WATER);
    expect(DEPTH_M.narrow).toBe(DEPTH_M.wide);
    expect(c.narrow).toBe(c.wide);
    expect(c.narrowShare).toBe(1);
    expect(c.wideShare).toBe(1);
  });

  it("with fresh and salt water at the same depth, only the denser water raises the pressure", () => {
    const c = compare(FRESH_AND_SALT);
    expect(FRESH_AND_SALT.wide).not.toBe(FRESH_AND_SALT.narrow);
    expect(c.narrow).toBeGreaterThan(c.wide);
    expect(c.narrow / c.wide).toBeCloseTo(DENSITY.salt / DENSITY.fresh, 10);
  });

  it("container shape and total water are not inputs of the model", () => {
    expect(relativePressure.length).toBe(2);
  });

  it("formats numbers with a decimal comma", () => {
    expect(formatUnits(51.5)).toBe("51,5");
    expect(formatUnits(10)).toBe("10,0");
  });
});
