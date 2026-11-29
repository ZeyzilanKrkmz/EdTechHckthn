import type { SimState } from "../../api/types";
import { deriveMission, MISSION_STEPS } from "../mission/fsm";

export { MISSION_STEPS };

/** Kept for older callers: the step index of a backend state, derived from the single FSM. */
export function stepIndexOf(state: SimState): number {
  return deriveMission(state, "idle").stepIndex;
}
