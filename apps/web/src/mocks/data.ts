import type { ContentTwin, Recommendation, StudentTwin } from "../api/types";

export { SCENARIO_ID } from "../features/chat/scenario";

export const eceTwin: StudentTwin = {
  student_id: "stu_ece_8a",
  name: "Ece",
  grade: 8,
  learning_profile: {
    preferred_formats: ["short_video", "interactive_sim"],
    attention_span_min: 6,
    strengths: ["gorsel_yorumlama"],
    challenges: ["degisken_kontrolu"],
  },
  topic_mastery: {
    sivi_basinci: {
      assisted_score: 70,
      independent_score: 35,
      status: "needs_simulation",
      active_misconceptions: ["sivi_basinci_kap_sekline_baglidir"],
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
  topic: "sivi_basinci",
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
      duration_min: 4,
      difficulty: "medium",
      why_template: "Kap şekli yanılgısını deneyle görünür kılar.",
    },
    score: 90,
    why: "Kap şekli yanılgısını deneyle görünür kılar.",
    matched_signals: ["aktif_yanilgi_eslesmesi", "format_tercihi", "dikkat_suresi_uyumu"],
  },
  {
    content: {
      ...base,
      content_id: "cnt_sivi_02",
      title: "Derinlik ve Basınç: 3 Dakikada",
      source_platform: "Khan Akademi",
      format: "short_video",
      duration_min: 3,
      difficulty: "easy",
      why_template: "Derinliğin basıncı nasıl değiştirdiğini kısa videoda gösterir.",
    },
    score: 70,
    why: "Derinliğin basıncı nasıl değiştirdiğini kısa videoda gösterir.",
    matched_signals: ["format_tercihi", "dikkat_suresi_uyumu"],
  },
  {
    content: {
      ...base,
      content_id: "cnt_sivi_09",
      title: "Deniz Altı Basınç Kutusu",
      source_platform: "Fenigma",
      format: "interactive_sim",
      duration_min: 5,
      difficulty: "hard",
      why_template: "Derinlik ve sıvı yoğunluğunu birlikte deneyerek ayırmanı sağlar.",
    },
    score: 60,
    why: "Derinlik ve sıvı yoğunluğunu birlikte deneyerek ayırmanı sağlar.",
    matched_signals: ["aktif_yanilgi_eslesmesi", "format_tercihi"],
  },
  {
    content: {
      ...base,
      content_id: "cnt_sivi_07",
      title: "Sıvı Basıncı Konu Anlatımı (Uzun)",
      source_platform: "Okul Kaynağı",
      url: "http://example.org/old-resource",
      format: "reading",
      duration_min: 8,
      difficulty: "medium",
      why_template: "Konunun tamamını tek metinde toplar.",
    },
    score: 40,
    why: "Konunun tamamını tek metinde toplar.",
    matched_signals: ["aktif_yanilgi_eslesmesi"],
  },
];
