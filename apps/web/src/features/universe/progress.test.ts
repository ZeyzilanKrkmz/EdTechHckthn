import { describe, expect, it } from "vitest";
import { eceTwin } from "../../mocks/data";
import { nextLevel } from "../twin/level";
import { universeHud } from "./progress";
import { derivePlanets } from "./state";

describe("universeHud", () => {
  it("shows Ece at the start: level 2, no keys, one planet open, no quest done", () => {
    const hud = universeHud(eceTwin, derivePlanets(eceTwin, false));
    expect(hud.level.level).toBe(2);
    expect(hud.keysEarned).toBe(0);
    expect(hud.planetsTotal).toBe(7);
    expect(hud.planetsOpen).toBe(1);
    expect(hud.questsDone).toBe(0);
    expect(hud.energy).toBe(62);
    expect(hud.seal).toBe("none");
  });

  it("the guide key completes the guide quest and gives a silver seal", () => {
    const hud = universeHud(eceTwin, derivePlanets(eceTwin, true));
    expect(hud.quests.find((q) => q.id === "guide")?.done).toBe(true);
    expect(hud.keysEarned).toBe(1);
    expect(hud.seal).toBe("silver");
    expect(hud.planetsOpen).toBe(1);
  });

  it("the proof key needs a mastered topic, and guidance alone never gives it", () => {
    const mastered = {
      ...eceTwin,
      topic_mastery: {
        ...eceTwin.topic_mastery,
        sivi_basinci: { assisted_score: 90, independent_score: 80, status: "mastered" as const, active_misconceptions: [] },
      },
    };
    const hud = universeHud(mastered, derivePlanets(mastered, false));
    expect(hud.quests.find((q) => q.id === "proof")?.done).toBe(true);
    expect(hud.seal).toBe("gold");
    expect(universeHud(eceTwin, derivePlanets(eceTwin, true)).quests.find((q) => q.id === "proof")?.done).toBe(false);
  });
});

describe("nextLevel", () => {
  it("tells how many independent points are missing and is null at the top", () => {
    expect(nextLevel(eceTwin)).toEqual({ title: "Baros Kaşifi", pointsLeft: 35 });
    const sivi = eceTwin.topic_mastery.sivi_basinci!;
    const top = { ...eceTwin, topic_mastery: { ...eceTwin.topic_mastery, sivi_basinci: { ...sivi, independent_score: 90 } } };
    expect(nextLevel(top)).toBeNull();
  });
});
