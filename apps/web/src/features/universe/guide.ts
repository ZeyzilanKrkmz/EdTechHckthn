import type { Recommendation } from "../../api/types";

/**
 * The GUIDE path: Kiko walks the student through a recommended ContentTwin in three small steps.
 * ASSUMED mock catalog (CROSS_TEAM_REQUEST: guide scripts and mini questions should come from the content team).
 */
export type GuideStepId = "look" | "idea" | "check";

export interface GuideStep {
  id: GuideStepId;
  label: string;
}

export const GUIDE_STEPS: readonly GuideStep[] = [
  { id: "look", label: "Bak ve incele" },
  { id: "idea", label: "Bir fikir yaz" },
  { id: "check", label: "Mini soru" },
];

export interface GuideOption {
  id: string;
  text: string;
}

export interface GuideScript {
  contentId: string;
  lookPrompt: string;
  ideaPrompt: string;
  question: string;
  options: readonly GuideOption[];
  correctId: string;
  hint: string;
}

export const GUIDES: readonly GuideScript[] = [
  {
    contentId: "cnt_sivi_04",
    lookPrompt: "Deneyi aç ve aynı yükseklikteki kapları karşılaştır. Neleri değiştirebildiğine dikkat et.",
    ideaPrompt: "Sence tabandaki basınç neye bağlı? Kendi cümlenle yaz.",
    question: "İki kapta su yüksekliği aynı: biri geniş, biri dar. Tabandaki basınç nasıl olur?",
    options: [
      { id: "wide", text: "Geniş kapta daha büyük" },
      { id: "narrow", text: "Dar kapta daha büyük" },
      { id: "same", text: "İkisinde de aynı" },
    ],
    correctId: "same",
    hint: "Basıncı kabın şekli değil, derinlik belirler. Derinlikleri karşılaştırmayı dene.",
  },
  {
    contentId: "cnt_sivi_02",
    lookPrompt: "Videoyu izle ve derinlik arttıkça ne olduğunu not et.",
    ideaPrompt: "Videodan aklında kalan en önemli şeyi yaz.",
    question: "Denizde 10 m derinlikte mi, 30 m derinlikte mi basınç daha büyüktür?",
    options: [
      { id: "d10", text: "10 m derinlikte" },
      { id: "d30", text: "30 m derinlikte" },
      { id: "same", text: "İkisinde de aynı" },
    ],
    correctId: "d30",
    hint: "Derinlik arttıkça üstteki sıvı sütunu uzar. Bu basıncı nasıl etkiler?",
  },
  {
    contentId: "cnt_sivi_09",
    lookPrompt: "Kutudaki sıvıyı değiştir ve derinliği sabit tut. Ne fark ediyorsun?",
    ideaPrompt: "Sıvının cinsi basıncı değiştirir mi? Düşünceni yaz.",
    question: "Aynı derinlikte tuzlu su ile tatlı su karşılaştırılırsa basınç nasıl olur?",
    options: [
      { id: "fresh", text: "Tatlı suda daha büyük" },
      { id: "salt", text: "Tuzlu suda daha büyük" },
      { id: "same", text: "İkisinde de aynı" },
    ],
    correctId: "salt",
    hint: "Tuzlu su daha yoğundur. Yoğunluk basıncı nasıl etkiler?",
  },
];

export function guideFor(contentId: string): GuideScript | undefined {
  return GUIDES.find((g) => g.contentId === contentId);
}

/** The first student-visible recommendation that has a guide script. */
export function pickGuidedContent(
  visible: readonly Recommendation[],
): { rec: Recommendation; script: GuideScript } | null {
  for (const rec of visible) {
    const script = guideFor(rec.content.content_id);
    if (script) return { rec, script };
  }
  return null;
}

export const MIN_IDEA_CHARS = 12;

export function isIdeaValid(text: string): boolean {
  return text.trim().length >= MIN_IDEA_CHARS;
}
