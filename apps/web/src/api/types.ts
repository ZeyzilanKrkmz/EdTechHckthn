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

// ---- ZILAN-GAM-04: ASSUMED shapes (AGENTS.md locks only ContentTwin). ----
// CROSS_TEAM_REQUEST (Zeynep): confirm or replace with generated contracts.

export interface ContentTwin {
  content_id: string;
  title: string;
  source_platform: string;
  url: string;
  topic: string;
  target_misconception: string;
  format: string;
  duration_min: number;
  difficulty: string;
  why_template: string;
}

export interface Recommendation {
  content: ContentTwin;
  score: number;
  why: string;
  matched_signals: string[];
}

export interface RecommendRequest {
  student_id: string;
  topic: string;
}

export interface RecommendResponse {
  recommendations: Recommendation[];
}

export type SimState =
  | "misconception_present"
  | "depth_probe"
  | "density_transfer"
  | "ready_to_evaluate"
  | "completed";

export type PerformanceType = "assisted" | "independent";

export interface ChatRequest {
  session_id: string;
  student_id: string;
  scenario_id: string;
  message: string;
}

export interface ChatResponse {
  session_id: string;
  kiko_message: string;
  mood: KikoMood;
  state: SimState;
  performance_type: PerformanceType;
  /** True when the deterministic fallback answered instead of the model. */
  fallback_used: boolean;
}

// ---- ZILAN-GAM-05: LearningEvidence is locked; dashboard/evaluate shapes are ASSUMED. ----

export interface LearningEvidence {
  evidence_id: string;
  student_id: string;
  topic: string;
  scenario_id: string;
  performance_type: PerformanceType;
  misconception_resolved: boolean;
  resolved_tag: string;
  confidence_delta: number;
  student_quote: string;
  ai_reasoning: string;
  teacher_flag: string;
}

export interface TeacherStudentSummary {
  student_id: string;
  name: string;
  topic: string;
  assisted_score: number;
  independent_score: number;
  status: TopicStatus;
  active_misconceptions: string[];
  evidences: LearningEvidence[];
}

export interface TeacherDashboardResponse {
  students: TeacherStudentSummary[];
}

export interface EvaluateRequest {
  session_id: string;
  student_id: string;
  scenario_id: string;
}

export interface EvaluateResponse {
  evidence: LearningEvidence;
  twin: StudentTwin;
}
