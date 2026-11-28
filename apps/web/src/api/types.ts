// Locked contract shapes from AGENTS.md section 6.
// TODO: replace with src/types/generated.ts once Zeynep publishes it (CROSS_TEAM_REQUEST).

export type TopicStatus = "mastered" | "needs_simulation" | "foggy";
export type KikoMood = "curious" | "thinking" | "happy" | "concerned";

export interface LearningProfile {
  preferred_formats: string[];
  attention_span_min: number;
  strengths: string[];
  challenges: string[];
}

export interface TopicMastery {
  assisted_score: number;
  independent_score: number;
  status: TopicStatus;
  active_misconceptions: string[];
}

export interface KikoState {
  energy_level: number;
  current_zone: string;
  mood: KikoMood;
}

export interface StudentTwin {
  student_id: string;
  name: string;
  grade: number;
  learning_profile: LearningProfile;
  topic_mastery: Record<string, TopicMastery>;
  kiko_state: KikoState;
}

export interface HealthResponse {
  status: "ok" | "degraded";
}
