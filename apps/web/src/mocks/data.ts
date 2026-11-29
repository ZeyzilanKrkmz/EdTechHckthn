import type { ContentTwin, MatchedSignal, Recommendation, StudentTwin } from "../api/types";

const sig = (signal: MatchedSignal["signal"], points: number, detail: string): MatchedSignal => ({
  signal,
  points,
  detail,
});

export { SCENARIO_ID } from "../features/chat/scenario";

export const eceTwin: StudentTwin = {
  student_id: "stu_ece_8a",
  name: "Ece",
  grade: 8,
  topic_mastery: {
    kati_basinci: {
      assisted_score: 85,
      independent_score: 80,
      status: "mastered",
      active_misconceptions: [],
    },
    sivi_basinci: {
      assisted_score: 70,
      independent_score: 35,
      status: "needs_simulation",
      active_misconceptions: ["sivi_basinci_kap_sekline_baglidir"],
    },
    gaz_basinci: {
      assisted_score: 0,
      independent_score: 0,
      status: "foggy",
      active_misconceptions: [],
    },
  },
  kiko_state: {
    energy_level: 62,
    current_zone: "derin_deniz_ussu",
    mood: "curious",
  },
};

const base = {
  url: "https://example.org/resource",
  topic: "sivi_basinci" as const,
  target_misconception: "sivi_basinci_kap_sekline_baglidir",
} satisfies Partial<ContentTwin>;

export const mockRecommendations: Recommendation[] = [
  {
    content: {
      ...base,
      content_id: "cnt_sivi_04",
      title: "Aynı Yükseklik, Farklı Kap",
      source_platform: "Fenigma",
      format: "interactive_sim",
      difficulty: "medium",
      why_template: "Kap şekli yanılgısını deneyle görünür kılar.",
    },
    score: 100,
    why: "Kap şekli yanılgısını deneyle görünür kılar.",
    matched_signals: [
      sig("base", 10, "Konu eşleşmesi"),
      sig("misconception_match", 50, "sivi_basinci_kap_sekline_baglidir"),
      sig("difficulty_fit", 25, "medium"),
      sig("active_format", 15, "interactive_sim"),
    ],
  },
  {
    content: {
      ...base,
      content_id: "cnt_sivi_02",
      title: "Derinlik ve Basınç: 3 Dakikada",
      source_platform: "Khan Akademi",
      format: "short_video",
      difficulty: "easy",
      why_template: "Derinliğin basıncı nasıl değiştirdiğini kısa videoda gösterir.",
    },
    score: 50,
    why: "Derinliğin basıncı nasıl değiştirdiğini kısa videoda gösterir.",
    matched_signals: [
      sig("base", 10, "Konu eşleşmesi"),
      sig("difficulty_fit", 25, "easy"),
      sig("active_format", 15, "short_video"),
    ],
  },
  {
    content: {
      ...base,
      content_id: "cnt_sivi_09",
      title: "Deniz Altı Basınç Kutusu",
      source_platform: "Fenigma",
      format: "interactive_sim",
      difficulty: "hard",
      why_template: "Derinlik ve sıvı yoğunluğunu birlikte deneyerek ayırmanı sağlar.",
    },
    score: 75,
    why: "Derinlik ve sıvı yoğunluğunu birlikte deneyerek ayırmanı sağlar.",
    matched_signals: [
      sig("base", 10, "Konu eşleşmesi"),
      sig("misconception_match", 50, "sivi_basinci_kap_sekline_baglidir"),
      sig("active_format", 15, "interactive_sim"),
    ],
  },
  {
    content: {
      ...base,
      content_id: "cnt_sivi_07",
      title: "Sıvı Basıncı Konu Anlatımı (Uzun)",
      source_platform: "Okul Kaynağı",
      url: "http://example.org/old-resource",
      format: "reading",
      difficulty: "medium",
      why_template: "Konunun tamamını tek metinde toplar.",
    },
    score: 60,
    why: "Konunun tamamını tek metinde toplar.",
    matched_signals: [
      sig("base", 10, "Konu eşleşmesi"),
      sig("misconception_match", 50, "sivi_basinci_kap_sekline_baglidir"),
    ],
  },
];
