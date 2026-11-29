import { beforeEach, describe, expect, it } from "vitest";
import { isGuideDone, resetGuideProgress, setGuideSteps } from "./guideProgress";

describe("guide progress store", () => {
  beforeEach(() => {
    window.localStorage.clear();
    resetGuideProgress();
  });

  it("is persisted in localStorage", () => {
    setGuideSteps("cnt_sivi_04", 2);
    expect(JSON.parse(window.localStorage.getItem("kiko.guide.v1") ?? "{}")).toEqual({ cnt_sivi_04: 2 });
  });

  it("never goes backwards and never exceeds three steps", () => {
    setGuideSteps("a", 2);
    setGuideSteps("a", 1);
    expect(JSON.parse(window.localStorage.getItem("kiko.guide.v1") ?? "{}").a).toBe(2);
    setGuideSteps("a", 99);
    expect(JSON.parse(window.localStorage.getItem("kiko.guide.v1") ?? "{}").a).toBe(3);
  });

  it("is done only when one content reaches the last step", () => {
    setGuideSteps("a", 2);
    setGuideSteps("b", 2);
    expect(isGuideDone(JSON.parse(window.localStorage.getItem("kiko.guide.v1") ?? "{}"))).toBe(false);
    setGuideSteps("b", 3);
    expect(isGuideDone(JSON.parse(window.localStorage.getItem("kiko.guide.v1") ?? "{}"))).toBe(true);
  });

  it("resets with the demo", () => {
    setGuideSteps("a", 3);
    resetGuideProgress();
    expect(JSON.parse(window.localStorage.getItem("kiko.guide.v1") ?? "{}")).toEqual({});
  });
});
