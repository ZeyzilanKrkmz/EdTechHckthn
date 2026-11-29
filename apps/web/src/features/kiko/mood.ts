import type { KikoMood } from "../../api/types";

export interface MoodInput {
  /** True once the evidence exists. */
  evidence: boolean;
  /** A request is in flight (chat or evaluation). */
  busy: boolean;
  /** The last chat or evaluation request failed. */
  simulationError: boolean;
  /** Mood from the StudentTwin (API contract). */
  twinMood?: KikoMood;
}

/** Priority: evidence > busy > error > twin mood > curious. */
export function computeKikoMood({ evidence, busy, simulationError, twinMood }: MoodInput): KikoMood {
  if (evidence) return "happy";
  if (busy) return "thinking";
  if (simulationError) return "concerned";
  return twinMood ?? "curious";
}
