// Single source of truth: src/types/generated.ts (copied from packages/contracts/generated/contracts.ts,
// owner: Zeynep). Never edit the generated file; this module only re-exports it under the names the
// UI already uses.
export type {
  ContentTwin,
  DemoResetResponse,
  ErrorResponse,
  HealthResponse,
  KikoMood,
  KikoState,
  LearningEvidence,
  MatchedSignal,
  PerformanceType,
  Recommendation,
  RecommendRequest,
  RecommendResponse,
  SignalType,
  StudentTwin,
  TeacherDashboardResponse,
  TeacherFlag,
  TeacherStudentCard,
  Topic,
  TopicMastery,
  Zone,
  SimulationChatRequest as ChatRequest,
  SimulationChatResponse as ChatResponse,
  SimulationEvaluateRequest as EvaluateRequest,
  SimulationEvaluateResponse as EvaluateResponse,
  SimulationState as SimState,
  MasteryStatus as TopicStatus,
  ClassOutcomesResponse,
  ClassOutcomeStat,
  ExamConfirmResponse,
  ExamFileStatus,
  ExamPreviewResponse,
  ExamPreviewRow,
  OutcomeScore,
  StudentExamOutcomes,
  StudentOutcomesResponse,
  ScenarioStage,
  ScenarioSummary,
} from "../types/generated";

// Öğretmen paneli AI uçlarının yanıt tipleri.
// Kaynak: services/api/app/ai/teacher/context.py ve assistant.py (Pydantic, extra=forbid).
// Zeynep uçları kontrata eklediğinde bu dosya yerine packages/contracts/generated tipleri
// kullanılır; alan adları birebir aynıdır.
// Hedef: apps/web/src/api/types.ts sonuna eklenir.

export type GroupKey = "independent" | "supported" | "not_resolved" | "no_evidence";

export interface Share {
  count: number;
  total: number;
}

export interface MisconceptionShare {
  topic: string;
  tag: string;
  share: Share;
}

export interface StudentGroup {
  key: GroupKey;
  label: string;
  student_ids: string[];
}

export interface StageDifficulty {
  stage: "depth" | "density";
  label: string;
  supported: Share;
  student_ids: string[];
}

export interface ClassNextStep {
  text: string;
  student_ids: string[];
  basis: string;
}

export interface ClassOverview {
  class_id: string;
  class_name: string;
  is_sample: boolean;
  topic: string;
  students: number;
  with_evidence: Share;
  misconceptions: MisconceptionShare[];
  groups: StudentGroup[];
  stages: StageDifficulty[];
  review_queue: string[];
  next_steps: ClassNextStep[];
}

export type QuestionType =
  | "learned"
  | "stuck"
  | "next_lesson"
  | "compare"
  | "overview"
  | "out_of_scope";

export interface CitedSentence {
  text: string;
  /** "ev_…" = öğrenme kanıtı, "f_exam…" = sınav (OYSS), diğer "f_…" = hesaplanmış sınıf verisi */
  citations: string[];
}

export interface AssistantAnswer {
  question_type: QuestionType;
  scope_student_id: string | null;
  sentences: CitedSentence[];
  refusal: string | null;
  ranking: "embedding" | "lexical";
  is_sample: boolean;
  fallback_used: boolean;
}

export interface AssistantQuestion {
  class_id: string;
  question: string; // en fazla 500 karakter
  student_id?: string;
}

export interface StageSummary {
  stage: "depth" | "density";
  label: string;
  reached_at_answer: number | null;
  support: string[];
  quote: string | null; // öğrencinin birebir cümlesi
}

export interface SessionSummary {
  session_id: string;
  student_id: string;
  student_answers: number;
  stages: StageSummary[];
  text: string;
}
