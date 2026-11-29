import type { StudentTwin, Topic, TopicStatus } from "../../api/types";

export type ZoneStatus = "mastered" | "needs_simulation" | "locked_foggy" | "available";

export interface ZoneView {
  id: string;
  name: string;
  topic: Topic;
  status: ZoneStatus;
  /** Mist overlay: warning haze on the active zone, thick fog on a locked one. */
  fog: "none" | "light" | "heavy";
  isCurrent: boolean;
}

interface ZoneDef {
  id: string;
  name: string;
  topic: Topic;
}

/** Ordered learning path: each zone is the prerequisite of the next one. */
export const ZONE_DEFS: readonly ZoneDef[] = [
  { id: "bataklik_gecidi", name: "Bataklık Geçidi", topic: "kati_basinci" },
  { id: "derin_deniz_ussu", name: "Derin Deniz Üssü", topic: "sivi_basinci" },
  { id: "zirve_kampi", name: "Zirve Kampı", topic: "gaz_basinci" },
];

const FROM_TOPIC: Record<TopicStatus, ZoneStatus> = {
  mastered: "mastered",
  needs_simulation: "needs_simulation",
  in_progress: "needs_simulation",
  foggy: "locked_foggy",
};

const FOG: Record<ZoneStatus, ZoneView["fog"]> = {
  mastered: "none",
  available: "none",
  needs_simulation: "light",
  locked_foggy: "heavy",
};

/**
 * Derives zone states from the StudentTwin only (no hard-coded states).
 * Topics with data use their own status; topics without data are inferred
 * from the learning path: before the furthest known zone = mastered,
 * after it = available only when the previous zone is mastered.
 */
export function deriveZones(twin: StudentTwin): ZoneView[] {
  const mastery = twin.topic_mastery;
  const furthestKnown = ZONE_DEFS.reduce(
    (acc, def, i) => (def.topic in mastery ? i : acc),
    -1,
  );

  const statuses: ZoneStatus[] = [];
  ZONE_DEFS.forEach((def, i) => {
    const known = mastery[def.topic];
    if (known) {
      // A not-yet-started topic opens once its prerequisite zone is mastered.
      const opened = known.status === "foggy" && statuses[i - 1] === "mastered";
      statuses.push(opened ? "available" : FROM_TOPIC[known.status]);
    } else if (i < furthestKnown) {
      statuses.push("mastered");
    } else {
      statuses.push(statuses[i - 1] === "mastered" ? "available" : "locked_foggy");
    }
  });

  return ZONE_DEFS.map((def, i) => ({
    id: def.id,
    name: def.name,
    topic: def.topic,
    status: statuses[i],
    fog: FOG[statuses[i]],
    isCurrent: def.id === twin.kiko_state.current_zone,
  }));
}
