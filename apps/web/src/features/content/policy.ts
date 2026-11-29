import type { Recommendation } from "../../api/types";

/**
 * Display rules for ContentTwin recommendations (UI side).
 * The backend ranks; the UI only decides what each audience is allowed to see.
 */

/** Students see a short, focused list, never a catalogue. */
export const STUDENT_MAX_CARDS = 3;

/** Students only see https content, best score first. The contract has no duration or profile. */
export function studentRecommendations(recs: readonly Recommendation[]): Recommendation[] {
  return recs
    .filter((r) => isHttpsUrl(r.content.url))
    .toSorted((a, b) => b.score - a.score)
    .slice(0, STUDENT_MAX_CARDS);
}

export interface TeacherCheck {
  id: "https" | "misconception";
  label: string;
  ok: boolean;
  detail: string;
}

/** Teachers see everything, plus checks that explain why a student might not see an item. */
export function teacherChecks(
  rec: Recommendation,
  activeMisconceptions: readonly string[],
): TeacherCheck[] {
  const { content } = rec;
  const target = content.target_misconception;
  const targetsActive = target !== null && activeMisconceptions.includes(target);
  return [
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
      ok: targetsActive,
      detail: targetsActive
        ? "Öğrencinin aktif yanılgısını hedefliyor"
        : "Öğrencinin şu an aktif bir yanılgısını hedeflemiyor",
    },
  ];
}

/** Only https links may reach a student (blocks javascript:, data:, http:). */
export function isHttpsUrl(url: string): boolean {
  try {
    return new URL(url).protocol === "https:";
  } catch {
    return false;
  }
}

const PLACEHOLDER_HOSTS = /(^|\.)(example\.(org|com|net)|localhost|invalid|test)$/i;

/**
 * The contract has no "verified" flag, so a link counts as verified only when it is https and not a
 * placeholder host. Unverified content is shown as demo content and is never offered as a live link.
 */
export function isVerifiedSource(url: string): boolean {
  return isHttpsUrl(url) && !PLACEHOLDER_HOSTS.test(new URL(url).hostname);
}

export function hostOf(url: string): string {
  try {
    return new URL(url).host;
  } catch {
    return url;
  }
}
