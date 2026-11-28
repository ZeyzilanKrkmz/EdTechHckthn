import { masteryOf } from "../twin/mastery";
import { describe, expect, it } from "vitest";
import type { StudentTwin } from "../../api/types";
import { eceTwin } from "../../mocks/data";
import { PREVIEW_BADGES, deriveBadges } from "./badges";

const mastered = (): StudentTwin => ({
  ...eceTwin,
  topic_mastery: {
    ...eceTwin.topic_mastery,
    sivi_basinci: { ...masteryOf(eceTwin), status: "mastered", active_misconceptions: [] },
  },
});

describe("deriveBadges", () => {
  it("earns only what the twin proves", () => {
    const states = Object.fromEntries(deriveBadges(eceTwin).map((b) => [b.id, b.state]));
    expect(states).toEqual({
      bataklik_kasifi: "earned",
      derin_deniz_kasifi: "locked",
      zirve_tirmanicisi: "locked",
    });
  });

  it("earns the Deep Sea badge after mastery", () => {
    const b = deriveBadges(mastered()).find((x) => x.id === "derin_deniz_kasifi");
    expect(b?.state).toBe("earned");
  });

  it("vision badges are always previews, never earned", () => {
    expect(PREVIEW_BADGES.every((b) => b.state === "preview")).toBe(true);
  });
});
