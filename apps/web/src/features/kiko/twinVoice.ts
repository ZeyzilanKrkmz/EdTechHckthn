import type { StudentTwin } from "../../api/types";
import { MISCONCEPTION_LABEL, TOPIC_LABEL } from "../teacher/evidence";

/**
 * Kiko speaks as the student's digital twin: first person, only from measured data.
 * "Öğrendim" needs status "mastered"; "kafama yatmıyor" needs an active misconception.
 * Nothing here is invented: no data, no sentence.
 */
export interface TwinStory {
  intro: string;
  learned: string[];
  puzzling: string[];
  notStarted: string[];
  /** Assisted vs independent gap, when guidance is carrying the student. */
  pace: string | null;
  /** One short sentence for Kiko's speech bubble on the map. */
  greeting: string;
}

const TOPIC_ORDER = ["kati_basinci", "sivi_basinci", "gaz_basinci"] as const;
/** Assisted this many points above independent means "I only get it with help". */
const HELP_GAP = 20;

const topicName = (topic: string): string => TOPIC_LABEL[topic] ?? topic;

export function twinStory(twin: StudentTwin): TwinStory {
  const learned: string[] = [];
  const puzzling: string[] = [];
  const notStarted: string[] = [];
  const gaps: string[] = [];

  for (const topic of TOPIC_ORDER) {
    const m = twin.topic_mastery[topic];
    if (!m) continue;
    if (m.status === "mastered") {
      learned.push(`${topicName(topic)} konusunu öğrendim: tek başıma ${m.independent_score}/100 yapıyorum.`);
    }
    for (const tag of m.active_misconceptions) {
      puzzling.push(
        `${topicName(topic)} konusunda şu fikir kafama yatmıyor: "${MISCONCEPTION_LABEL[tag] ?? tag}".`,
      );
    }
    if (m.status === "foggy" && m.active_misconceptions.length === 0) {
      notStarted.push(`${topicName(topic)} konusuna henüz başlamadım.`);
    }
    if (m.status !== "mastered" && m.assisted_score - m.independent_score >= HELP_GAP) {
      gaps.push(
        `${topicName(topic)} konusunda yardımla ${m.assisted_score}/100 yapabiliyorum ama tek başıma ${m.independent_score}/100.`,
      );
    }
  }

  const greeting = puzzling[0]
    ? `Merhaba! ${puzzling[0]}`
    : learned[0]
      ? `Merhaba! ${learned[0]}`
      : "Merhaba! Henüz yolun başındayım, birlikte keşfedelim.";

  return {
    intro: "Ben Kiko, senin dijital ikizinim. Öğrendiklerim de, takıldıklarım da senin ölçülen verinden geliyor.",
    learned,
    puzzling,
    notStarted,
    pace: gaps[0] ?? null,
    greeting,
  };
}
