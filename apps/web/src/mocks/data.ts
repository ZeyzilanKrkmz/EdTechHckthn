import type { StudentTwin } from "../api/types";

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
