import { describe, expect, it } from "vitest";
import { EMPTY_DRAFT, validateProfile, type ProfileDraft } from "./profileForm";

const valid: ProfileDraft = {
  name: "  Deniz   Yılmaz ",
  grade: "7",
  formats: ["short_video"],
  attention: "8",
  strengths: ["gorsel_yorumlama"],
  challenges: [],
};

describe("validateProfile", () => {
  it("accepts a valid draft and normalises the name", () => {
    const { errors, value } = validateProfile(valid);
    expect(errors).toEqual({});
    expect(value?.name).toBe("Deniz Yılmaz");
    expect(value?.grade).toBe(7);
    expect(value?.learning_profile.attention_span_min).toBe(8);
  });

  it("rejects the empty draft with a message for every required field", () => {
    const { errors, value } = validateProfile(EMPTY_DRAFT);
    expect(value).toBeNull();
    expect(Object.keys(errors).sort()).toEqual(["attention", "formats", "name"]);
  });

  it.each([
    ["1", false],
    ["2", true],
    ["20", true],
    ["21", false],
    ["6.5", false],
    ["abc", false],
    ["", false],
  ])("attention span %s -> valid %s", (attention, ok) => {
    expect(validateProfile({ ...valid, attention }).value !== null).toBe(ok);
  });

  it("limits strengths and challenges to three each", () => {
    const four = ["a", "b", "c", "d"];
    expect(validateProfile({ ...valid, strengths: four }).errors.strengths).toBeTruthy();
    expect(validateProfile({ ...valid, challenges: four }).errors.challenges).toBeTruthy();
  });

  it("rejects grades outside 5-8 and names that are too short or too long", () => {
    expect(validateProfile({ ...valid, grade: "4" }).errors.grade).toBeTruthy();
    expect(validateProfile({ ...valid, name: "A" }).errors.name).toBeTruthy();
    expect(validateProfile({ ...valid, name: "A".repeat(41) }).errors.name).toBeTruthy();
  });

  it("never mutates the draft", () => {
    const snapshot = JSON.stringify(valid);
    validateProfile(valid);
    expect(JSON.stringify(valid)).toBe(snapshot);
  });

  it("does not accept scores: mastery is not part of the form", () => {
    const keys = Object.keys(validateProfile(valid).value ?? {});
    expect(keys.sort()).toEqual(["grade", "learning_profile", "name"]);
  });
});
