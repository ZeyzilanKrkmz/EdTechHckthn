import { describe, expect, it } from "vitest";
import { FOG_DESC, STAGE_DESC } from "./sceneText";

// K-026 a: before the evidence the task screen must not hand the student the vocabulary of the answer.
const FORBIDDEN = /orant[ıi]l?|derinlik|yoğunluk|miktar/i;

describe("scene screen-reader descriptions (K-026 a)", () => {
  it("never use the answer vocabulary before the evidence", () => {
    for (const [stage, text] of Object.entries(STAGE_DESC)) {
      expect(text, stage).not.toMatch(FORBIDDEN);
    }
    expect(FOG_DESC).not.toMatch(FORBIDDEN);
  });
});
