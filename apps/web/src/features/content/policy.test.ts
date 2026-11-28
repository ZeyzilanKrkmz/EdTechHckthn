import { describe, expect, it } from "vitest";
import { mockRecommendations } from "../../mocks/data";
import { STUDENT_MAX_CARDS, studentRecommendations, teacherChecks } from "./policy";

describe("studentRecommendations", () => {
  it("hides content longer than the attention span and sorts by score", () => {
    const shown = studentRecommendations(mockRecommendations, 6);
    expect(shown.map((r) => r.content.content_id)).toEqual(["cnt_sivi_04", "cnt_sivi_02", "cnt_sivi_09"]);
    expect(shown.every((r) => r.content.duration_min <= 6)).toBe(true);
  });

  it("never shows more than the card limit", () => {
    const many = Array.from({ length: 10 }, () => mockRecommendations[0]);
    expect(studentRecommendations(many, 20)).toHaveLength(STUDENT_MAX_CARDS);
  });

  it("shows nothing when nothing fits, and does not mutate its input", () => {
    const before = mockRecommendations.map((r) => r.content.content_id);
    expect(studentRecommendations(mockRecommendations, 1)).toEqual([]);
    expect(mockRecommendations.map((r) => r.content.content_id)).toEqual(before);
  });
});

describe("teacherChecks", () => {
  const active = ["sivi_basinci_kap_sekline_baglidir"];
  const find = (id: string, rec = mockRecommendations[0]) =>
    teacherChecks(rec, 6, active).find((c) => c.id === id)!;

  it("passes a short https item that targets the active misconception", () => {
    expect(teacherChecks(mockRecommendations[0], 6, active).every((c) => c.ok)).toBe(true);
  });

  it("flags content longer than the attention span", () => {
    const long = mockRecommendations.find((r) => r.content.content_id === "cnt_sivi_07")!;
    expect(find("duration", long).ok).toBe(false);
    expect(find("duration", long).detail).toMatch(/aşıyor/);
  });

  it("flags a non-https link and a misconception that is not active", () => {
    const old = mockRecommendations.find((r) => r.content.content_id === "cnt_sivi_07")!;
    expect(find("https", old).ok).toBe(false);
    expect(teacherChecks(mockRecommendations[0], 6, []).find((c) => c.id === "misconception")!.ok).toBe(false);
  });
});

describe("student link safety", () => {
  it("never lets a non-https url (javascript:, data:, http:) reach a student", () => {
    const first = mockRecommendations[0];
    const withUrl = (url: string) => ({ ...first, content: { ...first.content, url } });
    for (const url of ["javascript:alert(1)", "data:text/html,x", "http://example.org/a", "not a url"]) {
      expect(studentRecommendations([withUrl(url)], 6)).toEqual([]);
    }
    expect(studentRecommendations([withUrl("https://example.org/a")], 6)).toHaveLength(1);
  });
});
