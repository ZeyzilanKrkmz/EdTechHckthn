import { describe, expect, it } from "vitest";
import { splitReasoning } from "./evidence";

describe("splitReasoning", () => {
  it("splits at the next-step marker without rewording", () => {
    expect(splitReasoning("Birinci cümle. Sonraki adım: ikinci cümle.")).toEqual({
      reasoning: "Birinci cümle.",
      nextStep: "ikinci cümle.",
    });
  });

  it("returns no next step when the marker is missing or empty", () => {
    expect(splitReasoning("Yalnız gerekçe.")).toEqual({ reasoning: "Yalnız gerekçe.", nextStep: null });
    expect(splitReasoning("Gerekçe. Sonraki adım:   ")).toEqual({ reasoning: "Gerekçe.", nextStep: null });
  });
});
