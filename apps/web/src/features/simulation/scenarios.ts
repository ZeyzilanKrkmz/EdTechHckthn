import { MISSION_STEPS } from "../mission/fsm";
import { SCENARIO_ID } from "../chat/scenario";
import type { Step } from "../../ui";

/**
 * One simulation per planet: Kiko checks, through an everyday-life problem, how much of a
 * teacher-approved lesson topic the student has really learned. This is presentation data; the
 * state machine, the evidence and the verdict stay on the backend (AI proposes, teacher decides).
 *
 * Only Baros has a real scenario today. The other planets are defined here as previews so the map,
 * the simulation tab and the spec agree on the shape; they stay locked until a scenario exists.
 *
 * CROSS_TEAM_REQUEST (see design/simulation-spec.md): a scenario list per planet, variable steps and the
 * teacher approval flag need contract support. Until then `steps` map onto the four backend states.
 */
export interface SimulationScenario {
  planetId: string;
  scenarioId: string;
  /** The approved lesson topic this simulation verifies (shown to the student as "Konu"). */
  topicLabel: string;
  eyebrow: string;
  title: string;
  /** One short line under the title. */
  lead: string;
  /** The everyday-life problem Kiko asks, in the student's words. */
  problem: string;
  /** Steps of the flow. Their order follows the backend states; labels and hints are the student's guide. */
  steps: readonly Step[];
  /** False for previews: the scenario is described but cannot be started yet. */
  available: boolean;
}

export const SCENARIOS: Readonly<Record<string, SimulationScenario>> = {
  baros: {
    planetId: "baros",
    scenarioId: SCENARIO_ID,
    topicLabel: "Sıvı basıncı",
    eyebrow: "Simülasyon · Baros Gezegeni",
    title: "İki tank, bir tahmin",
    lead: "Kiko'nun bir tahmini var ama emin değil. Tahmini doğru mu? Onu ikna etmeye çalış!",
    problem:
      "Geniş ve dar iki tankta su 5 metre yüksekliğinde. Sence iki tankın dibindeki basınç nasıl karşılaştırılır?",
    steps: MISSION_STEPS,
    available: true,
  },
  mekano: {
    planetId: "mekano",
    scenarioId: "mekano_preview",
    topicLabel: "Basit makineler",
    eyebrow: "Simülasyon · Mekano Gezegeni",
    title: "Ağır sandığı kim kaldırır?",
    lead: "Yakında: Kiko'ya bir makinenin işi nasıl kolaylaştırdığını anlat.",
    problem: "Ağır bir sandığı kaldırmak için kısa mı, uzun bir kol mu daha çok işine yarar?",
    steps: [],
    available: false,
  },
};

export function scenarioFor(planetId: string): SimulationScenario | null {
  return SCENARIOS[planetId] ?? null;
}
