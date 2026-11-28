import type { SimState } from "../../api/types";
import type { Step } from "../../ui";

/** The story of one mission, mapped to the simulation state machine. */
export const MISSION_STEPS: readonly Step[] = [
  { id: "misconception_present", label: "Sorunu fark et" },
  { id: "depth_probe", label: "Derinliği keşfet" },
  { id: "density_transfer", label: "Yoğunluğu dene" },
  { id: "ready_to_evaluate", label: "Kanıtı topla" },
];

export function stepIndexOf(state: SimState): number {
  if (state === "completed") return MISSION_STEPS.length - 1;
  return Math.max(
    0,
    MISSION_STEPS.findIndex((s) => s.id === state),
  );
}
