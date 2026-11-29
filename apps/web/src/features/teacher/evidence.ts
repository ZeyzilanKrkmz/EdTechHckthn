import { useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";
import type { LearningEvidence } from "../../api/types";
import { DEMO_STUDENT_ID } from "../twin/useTwin";

export function useTeacherDashboard(studentId: string = DEMO_STUDENT_ID) {
  return useQuery({
    queryKey: ["teacher-dashboard", studentId],
    queryFn: ({ signal }) => api.getTeacherDashboard(studentId, signal),
  });
}

/** The whole class (no student filter). Shares its key with the content review, so both stay in sync. */
export function useClassDashboard() {
  return useQuery({
    queryKey: ["teacher-dashboard", "class"],
    queryFn: ({ signal }) => api.getClassDashboard(signal),
  });
}

/** AI output is only a suggestion: "validated" never means a final teacher decision. */
export type EvidenceState = "suggests_resolved" | "needs_review";

export function evidenceState(e: LearningEvidence): EvidenceState {
  const reliable =
    e.misconception_resolved && e.performance_type === "independent" && e.teacher_flag === "ready_for_gaz_basinci";
  return reliable ? "suggests_resolved" : "needs_review";
}

export const TEACHER_FLAG_LABEL: Record<string, string> = {
  ready_for_gaz_basinci: "Gaz basıncına geçişe hazır olabilir",
  needs_more_practice: "Biraz daha pratik önerilir",
  needs_teacher_review: "Öğretmen incelemesi önerilir",
};

export const MISCONCEPTION_LABEL: Record<string, string> = {
  sivi_basinci_kap_sekline_baglidir: "Sıvı basıncı kabın şekline bağlıdır",
  sivi_basinci_sivi_miktarina_baglidir: "Sıvı basıncı sıvı miktarına bağlıdır",
  kati_basinci_sadece_agirliga_baglidir: "Katı basıncı yalnız ağırlığa bağlıdır",
  gaz_basinci_sadece_yukari_etki_eder: "Gaz basıncı yalnız yukarı etki eder",
};

export const SCENARIO_LABEL: Record<string, string> = {
  derin_deniz_baraj_01: "Derin Deniz: İki tank, bir tahmin",
  derin_deniz_destekli_01: "Derin Deniz: İki tank, bir tahmin (destekli)",
  dalgic_gol_01: "Dalgıç: Gölün iki derinliği",
  bataklik_kar_ayakkabisi_01: "Bataklık Geçidi: Bot mu, kar ayakkabısı mı?",
  zirve_balon_01: "Zirve Kampı: Balon nasıl şişer?",
};

export const TOPIC_LABEL: Record<string, string> = {
  kati_basinci: "Katı basıncı",
  sivi_basinci: "Sıvı basıncı",
  gaz_basinci: "Gaz basıncı",
};

export const STATUS_LABEL: Record<string, string> = {
  mastered: "Tamamlandı",
  needs_simulation: "Simülasyon gerekli",
  in_progress: "Devam ediyor",
  foggy: "Henüz başlanmadı",
};

const NEXT_STEP_MARKER = "Sonraki adım:";

/**
 * The backend writes the AI reasoning and the suggested next step in one string
 * ("... Sonraki adım: ..."). The card shows them in two boxes; nothing is added or reworded.
 */
export function splitReasoning(text: string): { reasoning: string; nextStep: string | null } {
  const at = text.indexOf(NEXT_STEP_MARKER);
  if (at < 0) return { reasoning: text.trim(), nextStep: null };
  const next = text.slice(at + NEXT_STEP_MARKER.length).trim();
  return { reasoning: text.slice(0, at).trim(), nextStep: next.length > 0 ? next : null };
}
