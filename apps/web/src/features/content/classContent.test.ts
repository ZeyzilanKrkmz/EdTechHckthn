import { describe, expect, it } from "vitest";
import { mockRecommendations } from "../../mocks/data";
import { shownContent } from "./classContent";

const rec = (id: string) => mockRecommendations.find((r) => r.content.content_id === id)!;

describe("shownContent", () => {
  it("groups what each student is shown and never lists hidden items", () => {
    const items = shownContent([
      { student: { student_id: "stu_a", name: "A" }, recs: mockRecommendations },
      { student: { student_id: "stu_b", name: "B" }, recs: [rec("cnt_sivi_02")] },
    ]);
    expect(items.map((i) => [i.rec.content.content_id, i.students.length])).toEqual([
      ["cnt_sivi_02", 2],
      ["cnt_sivi_04", 1],
      ["cnt_sivi_09", 1],
    ]);
    expect(items.some((i) => i.rec.content.content_id === "cnt_sivi_07")).toBe(false); // http
  });

  it("is empty for an empty class", () => {
    expect(shownContent([])).toEqual([]);
  });
});
