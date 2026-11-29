import type { Step } from "../../ui";

/**
 * The single mission state machine of the frontend.
 * The backend sends its own simulation state; this module maps it, and everything on the
 * mission screen (stepper, scene emphasis, evaluate action) is derived from the result.
 * No second set of booleans may describe the same progress.
 */
export type MissionStage =
  | "misconception_present"
  | "depth_probe"
  | "density_transfer"
  | "ready_to_evaluate"
  | "completed";

export const MISSION_STAGES: readonly MissionStage[] = [
  "misconception_present",
  "depth_probe",
  "density_transfer",
  "ready_to_evaluate",
  "completed",
];

/** Four visible steps: "completed" shares the last step with "ready_to_evaluate". */
export const MISSION_STEPS: readonly Step[] = [
  { id: "misconception_present", label: "Sorunu fark et", description: "Sahneye bak: iki su kütlesini karşılaştır." },
  { id: "depth_probe", label: "Derinliği keşfet", description: "Derinliğin basınca etkisini düşün." },
  { id: "density_transfer", label: "Yoğunluğu dene", description: "Suyun türünü değiştir, farkı gözle." },
  { id: "ready_to_evaluate", label: "Kanıtı topla", description: "Kiko kanıtını hazırlasın." },
];

/** Unknown backend values fall back to the first stage instead of breaking the screen. */
export function toMissionStage(backendState: string): MissionStage {
  return MISSION_STAGES.find((s) => s === backendState) ?? "misconception_present";
}

export type EvaluationStatus = "idle" | "pending" | "success" | "error";

export interface MissionView {
  stage: MissionStage;
  /** Index into MISSION_STEPS. */
  stepIndex: number;
  /** True once the evidence has been created. */
  completed: boolean;
  /** The student may ask Kiko to evaluate: only at ready_to_evaluate, never twice. */
  canEvaluate: boolean;
  /** Scene emphasis, all derived from the stage. */
  scene: {
    showDepthMarks: boolean;
    showNumbers: boolean;
    showPressureVectors: boolean;
    showDensity: boolean;
    showComparison: boolean;
    calm: boolean;
  };
}

export function deriveMission(backendState: string, evaluation: EvaluationStatus): MissionView {
  const mapped = toMissionStage(backendState);
  const stage: MissionStage = evaluation === "success" ? "completed" : mapped;
  const index = MISSION_STAGES.indexOf(stage);
  return {
    stage,
    stepIndex: Math.min(index, MISSION_STEPS.length - 1),
    completed: stage === "completed",
    canEvaluate: stage === "ready_to_evaluate" && evaluation !== "pending",
    scene: {
      showDepthMarks: index >= 1,
      // one step later than the depth ruler: no arrows before the depth answer, no numbers before the density answer
      showPressureVectors: index >= 2,
      showDensity: index >= 2,
      showNumbers: index >= 3,
      showComparison: index >= 3,
      calm: stage === "completed",
    },
  };
}
