import type { Recommendation } from "../../api/types";

/**
 * Display rules for ContentTwin recommendations (UI side).
 * The backend ranks; the UI only decides what each audience is allowed to see.
 */

/** Students see a short, focused list, never a catalogue. */
export const STUDENT_MAX_CARDS = 3;

/** Students only see content they can finish within their attention span. */
export function studentRecommendations(
  recs: readonly Recommendation[],
  attentionSpanMin: number,
): Recommendation[] {
  return recs
    .filter((r) => r.content.duration_min <= attentionSpanMin)
    .toSorted((a, b) => b.score - a.score)
    .slice(0, STUDENT_MAX_CARDS);
}

export interface TeacherCheck {
  id: "duration" | "https" | "misconception";
  label: string;
  ok: boolean;
  detail: string;
}

/** Teachers see everything, plus checks that explain why a student might not see an item. */
export function teacherChecks(
  rec: Recommendation,
  attentionSpanMin: number,
  activeMisconceptions: readonly string[],
): TeacherCheck[] {
  const { content } = rec;
  const durationOk = content.duration_min <= attentionSpanMin;
  return [
    {
      id: "duration",
      label: "Süre uygunluğu",
      ok: durationOk,
      detail: durationOk
        ? `${content.duration_min} dk, öğrencinin ${attentionSpanMin} dk dikkat süresine sığıyor`
        : `${content.duration_min} dk, ${attentionSpanMin} dk dikkat süresini aşıyor: öğrenciye gösterilmez`,
    },
    {
      id: "https",
      label: "Güvenli bağlantı",
      ok: content.url.startsWith("https://"),
      detail: content.url.startsWith("https://")
        ? "Bağlantı https ile başlıyor"
        : "Bağlantı https değil: öğrenciye açılmadan önce kontrol edin",
    },
    {
      id: "misconception",
      label: "Yanılgı eşleşmesi",
      ok: activeMisconceptions.includes(content.target_misconception),
      detail: activeMisconceptions.includes(content.target_misconception)
        ? "Öğrencinin aktif yanılgısını hedefliyor"
        : "Öğrencinin şu an aktif bir yanılgısını hedeflemiyor",
    },
  ];
}

export function hostOf(url: string): string {
  try {
    return new URL(url).host;
  } catch {
    return url;
  }
}
