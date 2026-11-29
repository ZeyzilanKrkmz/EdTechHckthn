import { describe, expect, it } from "vitest";
import { eceTwin } from "../../mocks/data";
import { twinStory } from "./twinVoice";

describe("twinStory (Kiko speaks as the student, from measured data only)", () => {
  const story = twinStory(eceTwin);

  it("says 'öğrendim' only for a mastered topic", () => {
    expect(story.learned).toEqual(["Katı basıncı konusunu öğrendim: tek başıma 80/100 yapıyorum."]);
    expect(story.learned.join(" ")).not.toMatch(/Sıvı|Gaz/);
  });

  it("turns an active misconception into 'kafama yatmıyor'", () => {
    expect(story.puzzling).toHaveLength(1);
    expect(story.puzzling[0]).toMatch(/Sıvı basıncı konusunda şu fikir kafama yatmıyor/);
    expect(story.puzzling[0]).toMatch(/kabın şekline bağlıdır/);
  });

  it("reports an untouched topic as not started, not as learned", () => {
    expect(story.notStarted).toEqual(["Gaz basıncı konusuna henüz başlamadım."]);
  });

  it("names the gap between assisted and independent", () => {
    expect(story.pace).toMatch(/yardımla 70\/100 .* tek başıma 35\/100/);
  });

  it("opens with the misconception, because that is what Kiko wants help with", () => {
    expect(story.greeting).toMatch(/^Merhaba! Sıvı basıncı konusunda/);
  });

  it("invents nothing for a student with no data", () => {
    const empty = twinStory({ ...eceTwin, topic_mastery: {} });
    expect(empty.learned).toEqual([]);
    expect(empty.puzzling).toEqual([]);
    expect(empty.pace).toBeNull();
    expect(empty.greeting).toMatch(/yolun başındayım/);
  });

  it("does not mutate the twin", () => {
    const before = JSON.stringify(eceTwin);
    twinStory(eceTwin);
    expect(JSON.stringify(eceTwin)).toBe(before);
  });
});
