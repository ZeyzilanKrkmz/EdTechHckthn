import type { PresenceMode } from "./presence";

/**
 * Kiko's short, APPROVED expressions.
 *
 * Rules every phrase must follow (review before adding one):
 *  - 1 short sentence, warm, in Turkish, no em dash
 *  - never says whether the student's answer is right or wrong (that is the backend + teacher)
 *  - never gives the answer or a hint about it
 *  - never shames, never compares students
 * They are fixed text on purpose: the AI cannot invent them, so what Kiko says between questions is
 * predictable and safe. Only the modes below speak; typing ("hearing") stays quiet.
 */
export const APPROVED_PHRASES: Readonly<Partial<Record<PresenceMode, readonly string[]>>> = {
  listening: ["Seni dinliyorum.", "Anlat bakalım, buradayım.", "Kulağım sende."],
  thinking: ["Hmm, bir düşüneyim.", "Dur, ne dediğine bakıyorum.", "Güzel bir noktaya değindin."],
  encouraging: ["Bu iyi bir adım!", "Düşünmeye devam!", "Birlikte ilerliyoruz."],
  reassuring: ["Sorun yok, buradayım.", "Yazdığın kayıtlı, tekrar deneyelim."],
  cheering: ["Başardık!", "Kiko seninle gurur duyuyor."],
};

/**
 * Next phrase for a mode: rotates through the list and never repeats the previous one.
 * `counter` is how many times this mode has spoken so far (kept by the caller), so the result is deterministic.
 */
export function phraseFor(mode: PresenceMode, counter: number): string | null {
  const list = APPROVED_PHRASES[mode];
  if (!list || list.length === 0) return null;
  return list[counter % list.length];
}
