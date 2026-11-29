import type { StudentTwin } from "../../api/types";
import { masteryOf } from "../twin/mastery";
import { PLANETS, type PlanetDef } from "./planets";

/**
 * Door rule (decided with the product owner):
 *  - two keys open a planet's door: the GUIDE key (assisted: finish the guided content)
 *    and the PROOF key (independent: the simulation evidence is validated and the topic is mastered)
 *  - either key opens the door and lets Kiko travel on
 *  - the seal records HOW it was opened: silver = with guidance, gold = on their own
 *  - only the proof key raises the independent score (AGENTS.md: assisted never does)
 */
export type Seal = "none" | "silver" | "gold";
export type PlanetStatus = "current" | "cleared" | "next" | "locked";

export interface PlanetView {
  def: PlanetDef;
  status: PlanetStatus;
  seal: Seal;
  keys: { guide: boolean; proof: boolean };
  doorOpen: boolean;
}

export function sealOf(keys: { guide: boolean; proof: boolean }): Seal {
  if (keys.proof) return "gold";
  if (keys.guide) return "silver";
  return "none";
}

export function derivePlanets(twin: StudentTwin, guideDone: boolean): PlanetView[] {
  const views: PlanetView[] = [];
  PLANETS.forEach((def, i) => {
    if (def.playable && def.focusTopic) {
      const proof = masteryOf(twin, def.focusTopic).status === "mastered";
      const keys = { guide: guideDone, proof };
      const doorOpen = keys.guide || keys.proof;
      views.push({ def, status: doorOpen ? "cleared" : "current", seal: sealOf(keys), keys, doorOpen });
      return;
    }
    // A preview planet shows "the road is open" only right after an open door.
    const previous = views[i - 1];
    const reachable = previous?.doorOpen === true && previous.def.playable;
    views.push({
      def,
      status: reachable ? "next" : "locked",
      seal: "none",
      keys: { guide: false, proof: false },
      doorOpen: false,
    });
  });
  return views;
}

/** Kiko stands on the furthest planet he can reach. */
export function kikoPlanetId(views: readonly PlanetView[]): string {
  const reachable = views.filter((v) => v.status !== "locked");
  return (reachable.at(-1) ?? views[0]).def.id;
}
