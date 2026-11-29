import { describe, expect, it } from "vitest";
import type { StudentTwin } from "../../api/types";
import { eceTwin, mockRecommendations } from "../../mocks/data";
import { GUIDES, guideFor, isIdeaValid, pickGuidedContent } from "./guide";
import { PLANETS } from "./planets";
import { derivePlanets, kikoPlanetId, sealOf } from "./state";
import { deriveTreasures } from "./treasures";

const mastered = (): StudentTwin => ({
  ...eceTwin,
  topic_mastery: {
    sivi_basinci: {
      ...eceTwin.topic_mastery.sivi_basinci!,
      status: "mastered",
      active_misconceptions: [],
    },
  },
});

const byId = (twin: StudentTwin, guide: boolean) =>
  Object.fromEntries(derivePlanets(twin, guide).map((p) => [p.def.id, p]));

describe("planet catalog", () => {
  it("has a unique id per planet and only Baros is playable", () => {
    expect(new Set(PLANETS.map((p) => p.id)).size).toBe(PLANETS.length);
    expect(PLANETS.filter((p) => p.playable).map((p) => p.id)).toEqual(["baros"]);
  });
});

describe("sealOf", () => {
  it("proof beats guide, guide beats nothing", () => {
    expect(sealOf({ guide: false, proof: false })).toBe("none");
    expect(sealOf({ guide: true, proof: false })).toBe("silver");
    expect(sealOf({ guide: false, proof: true })).toBe("gold");
    expect(sealOf({ guide: true, proof: true })).toBe("gold");
  });
});

describe("derivePlanets", () => {
  it("starts with a locked door and a fogged universe", () => {
    const p = byId(eceTwin, false);
    expect(p.baros.status).toBe("current");
    expect(p.baros.doorOpen).toBe(false);
    expect(p.baros.seal).toBe("none");
    expect(p.kimara.status).toBe("locked");
  });

  it("the guide key alone opens the door with a silver seal, but not the road (K-016)", () => {
    const p = byId(eceTwin, true);
    expect(p.baros.doorOpen).toBe(true);
    expect(p.baros.seal).toBe("silver");
    expect(p.baros.keys).toEqual({ guide: true, proof: false });
    // one session is not mastery: the next planet waits for the teacher's approval
    expect(p.kimara.status).toBe("locked");
    expect(p.mekano.status).toBe("locked");
  });

  it("the road to the next planet opens only with the teacher's approval of the topic", () => {
    const views = derivePlanets(eceTwin, true, new Set(["sivi_basinci"]));
    expect(views.find((v) => v.def.id === "kimara")?.status).toBe("next");
    expect(views.find((v) => v.def.id === "mekano")?.status).toBe("locked");
  });

  it("the proof key alone opens the door with a gold seal", () => {
    const p = byId(mastered(), false);
    expect(p.baros.seal).toBe("gold");
    expect(p.baros.keys).toEqual({ guide: false, proof: true });
    expect(p.kimara.status).toBe("locked");
  });

  it("proof is derived from the twin, so the guide never counts as mastery", () => {
    const p = byId(eceTwin, true);
    expect(p.baros.keys.proof).toBe(false);
    expect(eceTwin.topic_mastery.sivi_basinci?.independent_score).toBe(35);
  });

  it("does not mutate the twin", () => {
    const snapshot = JSON.stringify(eceTwin);
    derivePlanets(eceTwin, true);
    expect(JSON.stringify(eceTwin)).toBe(snapshot);
  });
});

describe("kikoPlanetId", () => {
  it("stands on Baros until the teacher approves the road, then on the next planet", () => {
    expect(kikoPlanetId(derivePlanets(eceTwin, false))).toBe("baros");
    expect(kikoPlanetId(derivePlanets(eceTwin, true))).toBe("baros");
    expect(kikoPlanetId(derivePlanets(eceTwin, true, new Set(["sivi_basinci"])))).toBe("kimara");
  });
});

describe("deriveTreasures", () => {
  it("the playable chest is ready, the others are previews", () => {
    const states = Object.fromEntries(deriveTreasures(eceTwin).map((t) => [t.def.id, t.state]));
    expect(states).toEqual({ derin_deniz: "ready", bataklik: "soon", gol: "soon", zirve: "soon" });
  });

  it("opens the Deep Sea chest only when the twin proves it", () => {
    expect(deriveTreasures(mastered()).find((t) => t.def.id === "derin_deniz")?.state).toBe("opened");
  });

  it("an active misconception keeps the chest closed even if the status says mastered", () => {
    const odd: StudentTwin = {
      ...eceTwin,
      topic_mastery: {
        sivi_basinci: {
          ...eceTwin.topic_mastery.sivi_basinci!,
          status: "mastered",
          active_misconceptions: ["sivi_basinci_kap_sekline_baglidir"],
        },
      },
    };
    expect(deriveTreasures(odd).find((t) => t.def.id === "derin_deniz")?.state).toBe("ready");
  });
});

describe("guide scripts", () => {
  it("every script has its correct option among the options", () => {
    for (const g of GUIDES) expect(g.options.some((o) => o.id === g.correctId)).toBe(true);
  });

  it("picks the first visible recommendation that has a script", () => {
    const picked = pickGuidedContent(mockRecommendations);
    expect(picked?.rec.content.content_id).toBe("cnt_sivi_04");
    expect(guideFor("cnt_sivi_07")).toBeUndefined();
    expect(pickGuidedContent(mockRecommendations.filter((r) => r.content.content_id === "cnt_sivi_07"))).toBeNull();
  });

  it("an idea needs at least 12 real characters", () => {
    expect(isIdeaValid("kısa")).toBe(false);
    expect(isIdeaValid("            ")).toBe(false);
    expect(isIdeaValid("Derinlik arttıkça basınç artar")).toBe(true);
  });
});
