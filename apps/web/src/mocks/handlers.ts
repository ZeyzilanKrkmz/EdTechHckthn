import { http, HttpResponse } from "msw";
import type {
  AssistantAnswer,
  ChatRequest,
  ChatResponse,
  ClassOutcomesResponse,
  DemoResetResponse,
  ErrorResponse,
  ExamConfirmResponse,
  ExamPreviewResponse,
  ExamPreviewRow,
  EvaluateRequest,
  EvaluateResponse,
  LearningEvidence,
  RecommendRequest,
  StudentTwin,
  TeacherDashboardResponse,
} from "../api/types";
import { KIKO_OPENING, OPENING_MESSAGE } from "../features/chat/scenario";
import { masteryOf } from "../features/twin/mastery";
import { eceTwin, mockRecommendations } from "./data";
import scenarios from "./scenarios.json";
import assistantAnswers from "./teacherAi/assistant_answers.json";
import classOverview from "./teacherAi/class_overview.json";
import sessionSummaryEce from "./teacherAi/session_summary_ece.json";

type Step = Pick<ChatResponse, "state" | "kiko_mood" | "performance_type"> & { text: string };

/** Deterministic mock of the simulation state machine (per session). */
const STEPS: readonly Step[] = [
  {
    text: "İlginç bir düşünce! Kabın şeklini ve su miktarını bir kenara bırakalım. Geniş ve dar tankta dibe doğru indikçe basınca ne olur sence?",
    kiko_mood: "thinking",
    state: "depth_probe",
    performance_type: "independent",
  },
  {
    text: "Güzel gözlem! Peki aynı derinlikte, yoğunluğu daha büyük bir sıvı olsaydı basınç nasıl değişirdi?",
    kiko_mood: "curious",
    state: "density_transfer",
    performance_type: "independent",
  },
  {
    text: "Harika, bunu kendi cümlelerinle açıkladın. Değerlendirmeye hazırız!",
    kiko_mood: "happy",
    state: "ready_to_evaluate",
    performance_type: "independent",
  },
];

const AI_DISCLAIMER =
  "AI çıkarımları öneridir; kesin öğrenme kararı öğretmen incelemesinden sonra verilir.";

const turns = new Map<string, number>();
const assistedSessions = new Set<string>();
const transcripts = new Map<string, string[]>();
let sessionCounter = 0;
const importedExams = new Set<string>();
let twin: StudentTwin = structuredClone(eceTwin);
let evidences: LearningEvidence[] = [];

/** Test/demo helper: back to Ece's initial state (mirrors POST /api/demo/reset). */
export function resetMockState(): void {
  turns.clear();
  assistedSessions.clear();
  transcripts.clear();
  sessionCounter = 0;
  importedExams.clear();
  twin = structuredClone(eceTwin);
  evidences = [];
}

/** Same error envelope as the real API (ErrorResponse in the contract). */
function errorResponse(code: ErrorResponse["error"]["code"], message: string, status: number) {
  const body: ErrorResponse = { error: { code, message, request_id: "req_mock" } };
  return HttpResponse.json(body, { status });
}

function dashboard(): TeacherDashboardResponse {
  return {
    generated_at: new Date().toISOString(),
    ai_disclaimer: AI_DISCLAIMER,
    students: [
      {
        student_id: twin.student_id,
        name: twin.name,
        grade: twin.grade,
        topic_mastery: twin.topic_mastery,
        evidences,
      },
    ],
  };
}

/** Mock preview: no Excel parsing; the file name stands in for the hash and the student name. */
async function examRows(request: Request): Promise<ExamPreviewRow[]> {
  const files = (await request.formData()).getAll("files") as File[];
  return files.map((file, index) => {
    const sha256 = [...file.name].reduce((n, c) => (n * 31 + c.charCodeAt(0)) >>> 0, 7).toString(16).padStart(64, "0");
    const done = importedExams.has(sha256);
    return {
      file_name: file.name,
      sha256,
      status: done ? "already_imported" : "ready",
      message: done ? "Bu dosya daha önce yüklendi, yeni sonuç eklenmedi." : null,
      full_name: `Örnek Öğrenci ${index + 1}`,
    };
  });
}

export const handlers = [
  http.get("/api/teacher/classes/:classId/outcomes", ({ request }) => {
    if (importedExams.size === 0) return errorResponse("not_found", "Bu sınıf için sınav sonucu yok.", 404);
    const threshold = Number(new URL(request.url).searchParams.get("threshold") ?? 50);
    const stat: ClassOutcomesResponse["outcomes"][number] = {
      outcome: "Sıvı basıncını etkileyen değişkenleri deneyerek açıklar.",
      topic: "sivi_basinci",
      students_with_data: 20,
      below_threshold: 12,
      average_ratio: 0.35,
      question_count: 1,
      lost_points: 195,
      low_data: false,
      action: "class_review",
      reason: `Eşik (%${threshold}) altı: 12 / 20 öğrenci (%60); ortalama %35; 1 soruya dayanıyor.`,
      below_threshold_students: [],
    };
    const body: ClassOutcomesResponse = {
      class_id: "cls_8a",
      exam_id: "exm_mock",
      exam: { academic_year: "2026-2027", course: "Fen Bilimleri", exam_name: "1. Dönem 1. Ortak Yazılı Sınavı", grade: 8 },
      threshold,
      roster_size: 24,
      students_with_results: 20,
      coverage_text: "Sınıf: 24 öğrenci · sonucu yüklenen: 20.",
      top_struggles: [stat],
      outcomes: [stat],
      disclaimer: "Sınav sonuçları Kiko ustalık skorunu değiştirmez; tek sınav kesin teşhis değildir.",
      generated_at: new Date().toISOString(),
    };
    return HttpResponse.json(body);
  }),
  http.get("/api/teacher/students/:studentId/outcomes", ({ params }) => {
    const row = (outcome: string, points: number, max_points: number) => ({
      outcome, topic: null, points, max_points, ratio: points / max_points, question_count: 1,
    });
    return HttpResponse.json({
      student_id: String(params.studentId),
      disclaimer: "Sınav sonuçları Kiko ustalık skorunu değiştirmez; tek sınav kesin teşhis değildir.",
      exams: importedExams.size === 0 ? [] : [{
        exam_id: "exm_mock",
        exam: { academic_year: "2026-2027", course: "Fen Bilimleri", exam_name: "1. Dönem 1. Ortak Yazılı Sınavı", grade: 8 },
        total_points: 64,
        max_total: 100,
        outcomes: [row("Sıvı basıncını etkileyen değişkenleri deneyerek açıklar.", 4, 15), row("Katı basıncını etkileyen değişkenleri deneyerek keşfeder.", 14, 20)],
      }],
    });
  }),
  http.post("/api/teacher/exams/preview", async ({ request }) => {
    const rows = await examRows(request);
    const body: ExamPreviewResponse = { class_id: "cls_8a", rows, ready_count: rows.filter((r) => r.status === "ready").length };
    return HttpResponse.json(body);
  }),
  http.post("/api/teacher/exams/confirm", async ({ request }) => {
    const rows = await examRows(request);
    const saved = rows.filter((r) => r.status === "ready");
    for (const r of saved) importedExams.add(r.sha256);
    const body: ExamConfirmResponse = {
      class_id: "cls_8a",
      saved_count: saved.length,
      rows: rows.map((r) => ({ file_name: r.file_name, status: r.status === "ready" ? "saved" : r.status, message: r.message })),
    };
    return HttpResponse.json(body);
  }),
  http.get("/api/health", () =>
    HttpResponse.json({ status: "ok", contract_version: "1.0.0", components: { api: "mock" } }),
  ),
  http.get("/api/twin/:studentId", ({ params }) =>
    params.studentId === twin.student_id
      ? HttpResponse.json(twin)
      : errorResponse("not_found", "Student not found", 404),
  ),
  http.post("/api/recommend", async ({ request }) => {
    const body = (await request.json()) as RecommendRequest;
    if (body.student_id !== twin.student_id) {
      return errorResponse("not_found", "Student not found", 404);
    }
    return HttpResponse.json({
      student_id: body.student_id,
      topic: body.topic,
      recommendations: mockRecommendations,
    });
  }),
  http.post("/api/simulation/chat", async ({ request }) => {
    const body = (await request.json()) as ChatRequest;
    if (!body.message?.trim()) {
      return errorResponse("validation_error", "message must not be empty", 422);
    }
    const sessionId = body.session_id ?? `ses_mock_${++sessionCounter}`;
    // the opening request is not a student turn: it only returns Kiko's first message
    if (body.message === OPENING_MESSAGE && !body.session_id) {
      const opening: ChatResponse = {
        session_id: sessionId,
        reply: { role: "kiko", text: KIKO_OPENING },
        // like the real backend: the opening turn already moves the state on (state_machine._classify)
        state: "depth_probe",
        kiko_mood: "curious",
        performance_type: "independent",
        turn_index: 0,
        fallback_used: false,
      };
      return HttpResponse.json(opening);
    }
    if (body.performance_type === "assisted") assistedSessions.add(sessionId);
    const turn = turns.get(sessionId) ?? 0;
    const step = STEPS[Math.min(turn, STEPS.length - 1)];
    turns.set(sessionId, turn + 1);
    transcripts.set(sessionId, [...(transcripts.get(sessionId) ?? []), body.message]);
    const res: ChatResponse = {
      session_id: sessionId,
      reply: { role: "kiko", text: step.text },
      state: step.state,
      kiko_mood: step.kiko_mood,
      performance_type: assistedSessions.has(sessionId) ? "assisted" : step.performance_type,
      turn_index: turn + 1,
      fallback_used: false,
    };
    return HttpResponse.json(res);
  }),
  http.post("/api/simulation/evaluate", async ({ request }) => {
    const body = (await request.json()) as EvaluateRequest;
    const said = transcripts.get(body.session_id);
    if (!said || (turns.get(body.session_id) ?? 0) < STEPS.length) {
      return errorResponse("conflict", "Simulation is not ready to evaluate", 409);
    }
    const evidenceId = `ev_${body.session_id}`;
    const existing = evidences.find((e) => e.evidence_id === evidenceId);
    // idempotent per session; the quote is taken verbatim from the transcript
    const evidence: LearningEvidence = existing ?? {
      evidence_id: evidenceId,
      student_id: twin.student_id,
      topic: "sivi_basinci",
      scenario_id: "derin_deniz_baraj_01",
      performance_type: "independent",
      misconception_resolved: true,
      resolved_tag: "sivi_basinci_kap_sekline_baglidir",
      confidence_delta: 35,
      student_quote: said[said.length - 1],
      ai_reasoning: "Öğrenci kap genişliği ile derinliği doğru ayırdı ve yoğunluğa geçiş yaptı. Sonraki adım: farklı bir bağlamda ipucusuz kısa bir doğrulama yapın.",
      teacher_flag: "ready_for_gaz_basinci",
    };
    if (!existing) {
      evidences = [evidence, ...evidences];
      twin = {
        ...twin,
        topic_mastery: {
          ...twin.topic_mastery,
          sivi_basinci: {
            ...masteryOf(twin),
            independent_score: 70,
            status: "mastered",
            active_misconceptions: [],
          },
        },
        kiko_state: { ...twin.kiko_state, energy_level: 80, mood: "happy" },
      };
    }
    const res: EvaluateResponse = { evidence, twin, duplicate: Boolean(existing), fallback_used: false };
    return HttpResponse.json(res);
  }),
  http.get("/api/teacher/dashboard", () => HttpResponse.json(dashboard())),
  http.get("/api/scenarios", () => HttpResponse.json(scenarios)),
  // Öğretmen AI uçları backend'de henüz yok (K-030): yalnız mock modunda.
  http.get("/api/teacher/classes/:classId/overview", () => HttpResponse.json(classOverview)),
  http.post("/api/teacher/assistant/ask", async ({ request }) => {
    const { question } = (await request.json()) as { question: string };
    const answers = assistantAnswers as Record<string, AssistantAnswer>;
    return HttpResponse.json(answers[question] ?? answers["Sınıf genel olarak nasıl?"]);
  }),
  http.get("/api/teacher/sessions/:sessionId/summary", () => HttpResponse.json(sessionSummaryEce)),
  http.post("/api/demo/reset", () => {
    resetMockState();
    const res: DemoResetResponse = {
      status: "reset",
      student_id: twin.student_id,
      independent_score: masteryOf(twin).independent_score,
      evidence_count: 0,
    };
    return HttpResponse.json(res);
  }),
];
