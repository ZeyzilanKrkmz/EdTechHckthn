import { useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";
import type { LearningEvidence } from "../../api/types";

export function useTeacherDashboard() {
  return useQuery({
    queryKey: ["teacher-dashboard"],
    queryFn: ({ signal }) => api.getTeacherDashboard(signal),
  });
}

/** AI output is only a suggestion: "validated" never means a final teacher decision. */
export type EvidenceState = "suggests_resolved" | "needs_review";

export function evidenceState(e: LearningEvidence): EvidenceState {
  const reliable =
    e.misconception_resolved && e.performance_type === "independent" && e.teacher_flag !== "needs_review";
  return reliable ? "suggests_resolved" : "needs_review";
}

export const TEACHER_FLAG_LABEL: Record<string, string> = {
  ready_for_gaz_basinci: "Gaz basıncına geçişe hazır olabilir",
  needs_review: "Öğretmen incelemesi önerilir",
};

export const MISCONCEPTION_LABEL: Record<string, string> = {
  sivi_basinci_kap_sekline_baglidir: "Sıvı basıncı kabın şekline bağlıdır",
};

export const SCENARIO_LABEL: Record<string, string> = {
  derin_deniz_baraj_01: "Derin Deniz Barajı",
};

export const TOPIC_LABEL: Record<string, string> = {
  sivi_basinci: "Sıvı basıncı",
};

export const STATUS_LABEL: Record<string, string> = {
  mastered: "Tamamlandı",
  needs_simulation: "Simülasyon gerekli",
  foggy: "Henüz başlanmadı",
};
