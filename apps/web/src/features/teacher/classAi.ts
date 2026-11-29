// İstemci: mevcut `request<T>` (api/client.ts). Uçlar Zeynep'ten: worklog "Öğretmen paneli AI
// servisleri ve RAG" CROSS_TEAM_REQUEST. Uç yokken MSW mock'ları (mocks.md) aynı şekli döndürür.
import { useMutation, useQuery } from "@tanstack/react-query";
import { request } from "../../api/client";
import type {
  AssistantAnswer,
  AssistantQuestion,
  ClassOverview,
  SessionSummary,
} from "../../api/types";

export const DEMO_CLASS_ID = "cls_8a";

/** Sınıf analizi; yeni kanıt geldikçe ikinci ekranda kendiliğinden yenilenir (Y5 ile aynı süre). */
export function useClassOverview(classId: string = DEMO_CLASS_ID) {
  return useQuery({
    queryKey: ["class-overview", classId],
    queryFn: ({ signal }) =>
      request<ClassOverview>(`/api/teacher/classes/${encodeURIComponent(classId)}/overview`, {
        signal,
      }),
    refetchInterval: 5000,
  });
}

/** Kanıta dayalı asistan. Model cevabı 5–30 sn sürebilir; arayüz "düşünüyor" durumu gösterir. */
export function useAskAssistant() {
  return useMutation({
    mutationFn: (body: AssistantQuestion) =>
      request<AssistantAnswer>("/api/teacher/assistant/ask", {
        method: "POST",
        body,
        timeoutMs: 40000,
      }),
  });
}

export function useSessionSummary(sessionId: string | null) {
  return useQuery({
    queryKey: ["session-summary", sessionId],
    queryFn: ({ signal }) =>
      request<SessionSummary>(
        `/api/teacher/sessions/${encodeURIComponent(sessionId ?? "")}/summary`,
        { signal },
      ),
    enabled: sessionId !== null,
  });
}

/** Atıf türü: ekranda çip etiketi. Kanıt ve sınav ayrı kaynaktır (OYSS: tek sınav teşhis değil). */
export function citationKind(id: string): "evidence" | "exam" | "class" {
  if (id.startsWith("ev_")) return "evidence";
  if (id.startsWith("f_exam") || id === "f_student_exam") return "exam";
  return "class";
}

export const CITATION_LABEL = {
  evidence: "Öğrenme kanıtı",
  exam: "Sınav sonucu",
  class: "Sınıf verisi",
} as const;

export const SUGGESTED_QUESTIONS = [
  "Sınıf genel olarak nasıl?",
  "Yoğunluk sorusunda kimler takıldı?",
  "Yarın derse nasıl başlayayım?",
  "Ece ne öğrendi?",
] as const;
