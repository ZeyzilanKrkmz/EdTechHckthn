import { masteryOf } from "../twin/mastery";
import { describe, expect, it } from "vitest";
import { eceTwin } from "../../mocks/data";
import type { StudentTwin, TopicStatus } from "../../api/types";
import { deriveZones } from "./zones";

const withSivi = (status: TopicStatus): StudentTwin => ({
  ...eceTwin,
  topic_mastery: {
    ...eceTwin.topic_mastery,
    sivi_basinci: { ...masteryOf(eceTwin), status },
  },
});

const byId = (twin: StudentTwin) =>
  Object.fromEntries(deriveZones(twin).map((z) => [z.id, z]));

describe("deriveZones", () => {
  it("derives Ece's initial state from the twin", () => {
    const z = byId(eceTwin);
    expect(z.bataklik_gecidi.status).toBe("mastered");
    expect(z.derin_deniz_ussu.status).toBe("needs_simulation");
    expect(z.derin_deniz_ussu.fog).toBe("light");
    expect(z.zirve_kampi.status).toBe("locked_foggy");
    expect(z.zirve_kampi.fog).toBe("heavy");
    expect(z.derin_deniz_ussu.isCurrent).toBe(true);
  });

  it("lifts the fog and unlocks the summit after mastery", () => {
    const z = byId(withSivi("mastered"));
    expect(z.derin_deniz_ussu.status).toBe("mastered");
    expect(z.derin_deniz_ussu.fog).toBe("none");
    expect(z.zirve_kampi.status).toBe("available");
    expect(z.zirve_kampi.fog).toBe("none");
  });

  it("does not mutate the input twin", () => {
    const snapshot = JSON.stringify(eceTwin);
    deriveZones(eceTwin);
    expect(JSON.stringify(eceTwin)).toBe(snapshot);
  });
});
