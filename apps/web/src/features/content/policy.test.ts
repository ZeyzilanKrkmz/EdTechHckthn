import { describe, expect, it } from "vitest";
import { mockRecommendations } from "../../mocks/data";
import { STUDENT_MAX_CARDS, studentRecommendations, teacherChecks } from "./policy";

describe("studentRecommendations", () => {
  it("hides non-https content and sorts by score", () => {
    const shown = studentRecommendations(mockRecommendations);
    expect(shown.map((r) => r.content.content_id)).toEqual(["cnt_sivi_04", "cnt_sivi_09", "cnt_sivi_02"]);
    expect(shown.every((r) => r.content.url.startsWith("https://"))).toBe(true);
  });

  it("never shows more than the card limit", () => {
    const many = Array.from({ length: 10 }, () => mockRecommendations[0]);
    expect(studentRecommendations(many)).toHaveLength(STUDENT_MAX_CARDS);
  });

  it("shows nothing when nothing is https, and does not mutate its input", () => {
    const before = mockRecommendations.map((r) => r.content.content_id);
    const insecure = mockRecommendations.map((r) => ({ ...r, content: { ...r.content, url: "http://example.org/x" } }));
    expect(studentRecommendations(insecure)).toEqual([]);
    expect(mockRecommendations.map((r) => r.content.content_id)).toEqual(before);
  });
});

describe("teacherChecks", () => {
  const active = ["sivi_basinci_kap_sekline_baglidir"];
  const find = (id: string, rec = mockRecommendations[0]) =>
    teacherChecks(rec, active).find((c) => c.id === id)!;

  it("passes an https item that targets the active misconception", () => {
    expect(teacherChecks(mockRecommendations[0], active).every((c) => c.ok)).toBe(true);
  });

  it("flags a non-https link and a misconception that is not active", () => {
    const old = mockRecommendations.find((r) => r.content.content_id === "cnt_sivi_07")!;
    expect(find("https", old).ok).toBe(false);
    expect(teacherChecks(mockRecommendations[0], []).find((c) => c.id === "misconception")!.ok).toBe(false);
  });
});

describe("student link safety", () => {
  it("never lets a non-https url (javascript:, data:, http:) reach a student", () => {
    const first = mockRecommendations[0];
    const withUrl = (url: string) => ({ ...first, content: { ...first.content, url } });
    for (const url of ["javascript:alert(1)", "data:text/html,x", "http://example.org/a", "not a url"]) {
      expect(studentRecommendations([withUrl(url)])).toEqual([]);
    }
    expect(studentRecommendations([withUrl("https://example.org/a")])).toHaveLength(1);
  });
});
